"""Explicit load-side Kelvin net ties for the eight A3 voltage monitors.

Independent integration proposal: nothing runs on import and no live CAD is
saved. add_to_design(c) is a schematic hook for the guarded generator; prepare
and audit operate only on a caller-supplied in-memory PCB. Use --input for a
read-only actual-pad mapping and placement feasibility report.
"""
from pathlib import Path
import argparse, hashlib, json, math, sys

ROOT=Path(__file__).resolve().parents[1]
FOOTPRINT='x61:NetTie_2_Kelvin_0.15mm_P0.5mm'
CHANNELS=(
    ('NT1','IO_1V8','R100','R101','U20','10','U1','P9'),
    ('NT2','CORE_1V1','R102','R103','U20','9','U1','N9'),
    ('NT3','SERDES_1V1','R104','R105','U20','8','U1','U6'),
    ('NT4','AUX_2V5','R106','R107','U20','7','U1','P15'),
    ('NT5','RX_1V1','R108','R109','U21','10','U1','T8'),
    ('NT6','TX_1V1','R110','R111','U21','9','U1','T10'),
    ('NT7','SERDES_2V5','R112','R113','U21','8','U1','V11'),
    ('NT8','VIN_PROTECTED','R114','R115','U21','7','C11','1'),
)

def footprint():
    """Copper only, no height, mask opening, paste, courtyard or bought part.

    Based on the stock NetTie-2_SMD topology. Its 0.5mm lands/1mm pitch are
    too large inside the 0.8mm BGA. This derivative uses 0.15mm circles at
    0.5mm pitch and a 0.125mm continuous copper bridge.
    """
    return '''(footprint "NetTie_2_Kelvin_0.15mm_P0.5mm" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "Copper-only Kelvin tie, 0.15mm pads, 0.5mm pitch, 0.125mm neck; rail pad 1 at load")
 (attr exclude_from_pos_files exclude_from_bom allow_missing_courtyard)
 (net_tie_pad_groups "1, 2")
 (property "Reference" "NT?" (at 0 -0.5 0) (layer "F.Fab") (hide yes) (effects (font (size .5 .5) (thickness .08))))
 (property "Value" "Kelvin copper tie" (at 0 .5 0) (layer "F.Fab") (hide yes) (effects (font (size .5 .5) (thickness .08))))
 (fp_poly (pts (xy 0 -.0625) (xy .5 -.0625) (xy .5 .0625) (xy 0 .0625)) (stroke (width 0) (type solid)) (fill yes) (layer "F.Cu"))
 (pad "1" smd circle (at 0 0) (size .15 .15) (layers "F.Cu"))
 (pad "2" smd circle (at .5 0) (size .15 .15) (layers "F.Cu"))
)'''

def add_to_design(c):
    """Proposed generator hook after card_power_design.add_to_design.

    Adds eight copper ties and detaches only each Rtop.1 leaf. All existing
    loads retain their rail net; Rtop.2/SENSE/bottom/IC connections are intact.
    PCB placement must call prepare after other footprints are final.
    """
    from card_power_design import _retarget_terminal
    c['save']('x61.pretty/'+FOOTPRINT.split(':')[1]+'.kicad_mod',footprint()+'\n')
    key=c['stock']('Device','NetTie_2')
    pg=c['page']('power_kelvin','Load-side voltage sense pickups')
    c['note'](pg,'Eight copper ties: the supervisor measures the selected physical load point',20,17,1.5)
    c['note'](pg,'KELVIN nets feed only the divider tops. They never carry other loads or connect to a supply plane.',20,26,1.0)
    for i,(nt,rail,top,bottom,ic,pin,load,ball) in enumerate(CHANNELS):
        assert top in c['parts'] and c['parts'][top]['pins']['1']==rail
        net='KELVIN_'+rail;_retarget_terminal(c,top,'1',net)
        x=101.6+(i%2)*177.8;y=63.5+(i//2)*53.34
        c['add'](pg,key,nt,{'1':rail,'2':net},x,y,value='Load Kelvin tie',fp=FOOTPRINT,
                 place=(0,0,0,'F'),purpose=f'Copper-only Kelvin pickup at {load}.{ball}; no populated component')
        c['parts'][nt]['exclude_from_bom']=True;c['parts'][nt]['exclude_from_pos_files']=True
        # The stock symbol itself is excluded; the generator otherwise emits
        # in_bom yes at every ordinary instance, so correct this instance too.
        for j,item in enumerate(c['pages'][pg]['body']):
            if f'(property "Reference" "{nt}"' in item:
                c['pages'][pg]['body'][j]=item.replace('(in_bom yes)','(in_bom no)')
        c['note'](pg,f'{nt}: {load}.{ball} load pickup -> {top}.1 divider input',x-55, y-12, 1)
        c['note'](pg,'Copper only; no fitted component. Check ground offset and remaining load-ball IR drop.',x-75, y+14, .8)

def _imports():
    import pcbnew as p
    sys.path.insert(0,str(ROOT/'build/routing-deps'))
    from shapely.geometry import Point,LineString,box
    from shapely import union_all
    from route_card_support import pad_geometry,xy,pos,name
    return p,Point,LineString,box,union_all,pad_geometry,xy,pos,name

def plan(board):
    """Map actual pins and propose copper-tie placement without mutations."""
    p,Point,LineString,box,union_all,pad_geometry,xy,pos,name=_imports()
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    rows=[];placed=[]
    for nt,rail,top,bottom,ic,pin,load,ball in CHANNELS:
        source=pads[load,ball];q=xy(source.GetPosition());sense='SENSE_'+rail;kelvin='KELVIN_'+rail
        assert source.GetNetname()==rail
        assert pads[top,'1'].GetNetname() in (rail,kelvin)
        assert pads[top,'2'].GetNetname()==pads[bottom,'1'].GetNetname()==pads[ic,pin].GetNetname()==sense
        own=pad_geometry(source);foreign=[]
        for key,d in pads.items():
            if key[0].startswith('NT'):continue
            if d.IsOnLayer(p.F_Cu) and key!=(load,ball):foreign.append(pad_geometry(d))
        for t in board.GetTracks():
            shape=None
            if isinstance(t,p.PCB_VIA):shape=Point(*xy(t.GetPosition())).buffer(max(p.ToMM(t.GetWidth(p.F_Cu))/2,p.ToMM(t.GetDrillValue())/2+.255-.128))
            elif t.GetLayer()==p.F_Cu:shape=LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2)
            if shape is not None:foreign.append(shape.difference(own.buffer(.005)) if name(t)==rail else shape)
        obs=union_all(foreign+placed)
        anchors=[q]
        if load!='U1':
            a,b,z,w=own.bounds
            anchors += [(a+.08,q[1]),(z-.08,q[1]),(q[0],b+.08),(q[0],w-.08)]
        choices=[]
        for anchor in anchors:
            for deg in (45,135,225,315,0,90,180,270):
                angle=math.radians(deg);end=(anchor[0]+.5*math.cos(angle),anchor[1]+.5*math.sin(angle))
                shape=union_all([Point(*anchor).buffer(.075),Point(*end).buffer(.075),LineString([anchor,end]).buffer(.0625,cap_style='flat')])
                if not own.covers(Point(*anchor).buffer(.074)):continue
                if Point(*end).buffer(.075).distance(own)<.128:continue
                if shape.distance(obs)<.128:continue
                choices.append((math.dist(end,xy(pads[top,'1'].GetPosition())),anchor,deg,end,shape))
        # C11's fixed SW_U3 path runs immediately below the capacitor. Its
        # audited launch is from the right land edge at -45deg KiCad; retain
        # that choice even in the placement-only stage where SW is not drawn.
        def rank(choice):
            preferred=load=='C11' and abs(choice[1][0]-(own.bounds[2]-.08))<1e-6 and abs(choice[1][1]-q[1])<1e-6 and choice[2]==45
            return (0 if preferred else 1,choice[0])
        choices.sort(key=rank);best=choices[0] if choices else None
        if best:placed.append(best[4])
        rows.append({'net_tie':nt,'rail':rail,'kelvin_net':kelvin,'top':[top,'1'],'divider_junction':[top,'2',bottom,'1',ic,pin],
                     'load':[load,ball],'load_pad_mm':q,'load_ground_reference':'Board GND; remote ground offset must be bounded separately',
                     'top_position_mm':xy(pads[top,'1'].GetPosition()),'status':'candidate' if best else 'no placement found',
                     'position_mm':best[1] if best else None,'kicad_angle_deg':-best[2]%360 if best else None,'kelvin_pad_mm':best[3] if best else None,
                     'physical_note':'F.Cu only under existing land/package; no added component height, mask or paste opening',
                     'single_pickup_limit':'This location does not prove all other balls on a shared rail satisfy the voltage limit.'})
    return {'status':'KELVIN_PICKUP_GEOMETRY_PROPOSAL','channels':rows,'all_placed':all(x['status']=='candidate' for x in rows)}

def prepare(board,allow_netlist_change=False):
    """Place existing NT1..8; optionally stage explicit netlist deltas in memory.

    allow_netlist_change is for an isolated candidate only. Production use
    requires the schematic hook first and checks every expected net identity.
    """
    p,Point,LineString,box,union_all,pad_geometry,xy,pos,name=_imports()
    proposal=plan(board);assert proposal['all_placed'],proposal
    fps={f.GetReference():f for f in board.GetFootprints()}
    for row in proposal['channels']:
        nt=row['net_tie'];rail=row['rail'];kelvin=row['kelvin_net']
        if nt not in fps:
            assert allow_netlist_change,('Schematic hook not integrated',nt)
            f=p.Cast_to_FOOTPRINT(p.PCB_IO_KICAD_SEXPR().Parse(footprint()));f.SetReference(nt);board.Add(f);fps[nt]=f
        f=fps[nt]
        if f.IsFlipped():f.Flip(f.GetPosition(),False)
        f.SetPosition(pos(row['position_mm']));f.SetOrientationDegrees(row['kicad_angle_deg'])
        net=board.FindNet(kelvin)
        if net is None or net.GetNetCode()==0:
            assert allow_netlist_change,('Missing Kelvin net',kelvin)
            net=p.NETINFO_ITEM(board,kelvin);board.Add(net)
        for d in f.Pads():d.SetNet(board.FindNet(rail) if d.GetNumber()=='1' else net)
        top=next(d for d in fps[row['top'][0]].Pads() if d.GetNumber()=='1')
        if top.GetNetname()!=kelvin:
            assert allow_netlist_change;top.SetNet(net)
        f.SetLocked(True)
    board.BuildConnectivity()
    proposal['status']='PLACED_KELVIN_PICKUPS_SENSE_ROUTING_AUDIT_REQUIRED'
    return proposal

def audit(board):
    """Reject arbitrary rail attachment by enforcing each two-pad Kelvin net.

    KiCad DRC must additionally reject copper shorts outside the net ties.
    No geometry tolerance can turn a different net identity into a pass.
    """
    p,Point,LineString,box,union_all,pad_geometry,xy,pos,name=_imports()
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    rows=[]
    for nt,rail,top,bottom,ic,pin,load,ball in CHANNELS:
        net='KELVIN_'+rail;expected={(nt,'2'),(top,'1')};actual={k for k,d in pads.items() if d.GetNetname()==net}
        source=pads.get((nt,'1'));dest=pads.get((nt,'2'));anchor=pads[load,ball]
        contact=source is not None and source.GetNetname()==rail and pad_geometry(source).intersection(pad_geometry(anchor)).area>.001
        zones=[z.m_Uuid.AsString() for z in board.Zones() if z.GetNetname()==net]
        rows.append({'net':net,'expected_pad_members':sorted(expected),'actual_pad_members':sorted(actual),'membership_pass':actual==expected,
                     'load_pickup_overlap_pass':contact,'forbidden_zone_uuids':zones,'pass':actual==expected and contact and not zones})
    return {'status':'NETLIST_AND_PICKUP_AUDIT_ONLY','channels':rows,'pass':all(q['pass'] for q in rows),
            'required_followup':['Native ERC and complete schematic/PCB parity','Native all-severity DRC after routing and zone fill','Check no unintended KELVIN zones/net ties','Sense path continuity and ground-reference IR bound']}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb');ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    import pcbnew as p
    initial=hashlib.sha256(args.input.read_bytes()).hexdigest();b=p.LoadBoard(str(args.input));report=plan(b);report['input_sha256']=initial
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    assert hashlib.sha256(args.input.read_bytes()).hexdigest()==initial
    print(json.dumps({'all_placed':report['all_placed'],'output':str(args.output)}))
