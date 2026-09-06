"""Read-only audit of a saved PCIe/USB/power/support candidate and its report."""
from pathlib import Path
import argparse,hashlib,json,math,sys
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/routing-deps'))
from shapely.geometry import Point
from shapely import union_all
import route_card_highspeed as hs
import route_card_usb as usb
import route_card_power as power
from card_stack_profiles import card_profile


def pending_preroute_vias(board,route_report,violations):
    """Recognise only reported local-supply fanout vias awaiting interconnect.

    This is a pre-route exception, never a fabrication/fully-routed DRC pass.
    Match the native DRC item UUID, actual via net and reported coordinates;
    any other warning/error still fails the gate.
    """
    from route_card_support import LOCAL_SUPPLY_NETS
    sites=[(row['net'],tuple(row['via_mm']))
           for row in route_report['stages']['support']['connections']
           if row['net'] in LOCAL_SUPPLY_NETS]
    thermal=route_report['stages'].get('thermal_supply')
    if thermal:
        assert thermal['net']=='VIN_PROTECTED' and thermal['full_VIN_network_completed'] is False
        sites.append((thermal['net'],tuple(thermal['via_mm'])))
    vias={t.m_Uuid.AsString():t for t in board.GetTracks() if isinstance(t,p.PCB_VIA)}
    pending=[];unexpected=[]
    for violation in violations:
        items=violation.get('items',[])
        item=items[0] if len(items)==1 else {}
        via=vias.get(item.get('uuid'))
        if violation['type']=='via_dangling' and violation['severity']=='warning' and via is not None:
            site=(via.GetNetname(),tuple(round(p.ToMM(n),6) for n in (via.GetPosition().x,via.GetPosition().y)))
            # pcbnew quantises helper floats onto its integer-nanometre grid.
            if any(net==site[0] and math.dist(q,site[1])<=.000003 for net,q in sites):
                pending.append({'uuid':item['uuid'],'net':site[0],'xy_mm':site[1],'type':'via_dangling'});continue
        unexpected.append(violation)
    assert not unexpected,('Unexpected pre-route DRC violations',unexpected[:3],len(unexpected))
    return pending

def audit(candidate,route_report,drc):
    report=json.loads(route_report.read_text(encoding='utf-8'))
    digest=hashlib.sha256(candidate.read_bytes()).hexdigest()
    assert digest==report['candidate_sha256'],'Candidate and routing report hashes differ'
    b=p.LoadBoard(str(candidate));r=hs.Routes(b)
    prefixes=('FPGA_TX_','HOST_RX_','HOST_TX_','CLK_AC_','REFCLK_')
    def signal(t):return t.GetNetname().rsplit('/',1)[-1].startswith(prefixes)
    r.segments=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and signal(t)]
    r.vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and signal(t)]
    ground=[hs.xy(t.GetPosition()) for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetNetname()=='GND']
    copper=hs.audit(r,ground);usb_result=usb.verify(b)
    kelvin=power.audit_kelvin(b,report['stages']['power'])
    profile=card_profile(b)
    planes={layer:union_all([hs.polygon_set(z.GetFilledPolysList(layer)) for z in b.Zones() if z.IsOnLayer(layer) and z.GetNetname()=='GND']) for layer in profile.ids(b,profile.ground)}
    power_vias={tuple(q) for row in report['stages']['power']['ground_returns'] for q in row['via_centres_mm']}
    power_vias|={tuple(row['xy_mm']) for row in report['stages']['power']['filled_capped_via_in_pad'] if row['ref']=='U32'}
    contacts=[]
    for q in sorted(power_vias):
        for layer,plane in planes.items():
            area=Point(*q).buffer(.2,quad_segs=24).intersection(plane).area
            assert area>.001,('Local power via has no connected GND-plane copper contact',q,b.GetLayerName(layer),area)
            contacts.append({'via_mm':q,'plane':b.GetLayerName(layer),'copper_contact_area_mm2':area})
    checks=json.loads(drc.read_text(encoding='utf-8'))
    pending=pending_preroute_vias(b,report,checks['violations'])
    additional={}
    if 'reset_ct' in report['stages']:
        from route_card_reset_ct import audit as audit_reset_ct
        additional['reset_ct']=audit_reset_ct(b)
        assert additional['reset_ct']['pass']
    if 'thermal_supply' in report['stages']:
        from route_card_thermal_supply import audit as audit_thermal_supply
        additional['thermal_supply']=audit_thermal_supply(b,report['stages']['thermal_supply'])
        assert additional['thermal_supply']['pass']
    return {'source_sha256':report['source_sha256'],'candidate_sha256':digest,
        'status':'PREROUTE_GEOMETRY_PASS_FULL_ROUTING_AND_PHYSICAL_QUALIFICATION_REMAIN',
        'counts':report['counts'],'drc':{'all_severity_violations':len(checks['violations']),
            'unexpected_violations':0,'pending_fanout_via_warnings':len(pending),
            'pending_fanout_vias':pending,'unconnected_items':len(checks['unconnected_items']),
            'scope':'Preroute only; all dangling vias and unconnected items must clear before final routing approval.'},
        'highspeed':{'metrics':hs.metrics(r),'copper_audit':copper},'usb':usb_result,'power_kelvin':kelvin,'additional_local_routes':additional,
        'power_ground_vias':{'distinct_vias':len(power_vias),'contact_basis':'Nonzero ring-copper contact with each single connected filled GND plane; not a thermal or uniform-neck proof.','contacts':contacts},
        'junctions':report['stages'].get('native_junctions',{})}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--route-report',type=Path,required=True)
    ap.add_argument('--drc',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    result=audit(args.candidate,args.route_report,args.drc)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'counts':result['counts'],'drc':{k:v for k,v in result['drc'].items() if k!='pending_fanout_vias'},'power_ground_vias':result['power_ground_vias']['distinct_vias']}))
