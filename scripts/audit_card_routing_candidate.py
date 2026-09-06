"""Audit a saved routing candidate without writing to CAD.

Checks every numbered pad object (including repeated USB shell numbers), direct
plated-pad and pad-to-pad ground paths, FPGA rails, and protected local routes.
Run from the repository root with KiCad Python and Shapely on PYTHONPATH.
"""
from pathlib import Path
import sys,json,collections,math,argparse
sys.path.insert(0,'scripts')
import pcbnew as p
from route_card_a3 import sha,count,track_key
from route_card_support import name,xy,LOCAL_SUPPLY_NETS
from route_card_thermal_supply import _connected,audit as thermal_audit
from route_card_vin_entries import audit as vin_audit
from route_card_power import audit_kelvin
from route_card_local_sense import audit as local_audit
from route_card_monitor_sense import audit as pickup_audit,CHANNELS
from route_card_reset_ct import audit as reset_audit
from route_card_usb import verify as usb_audit
from audit_card_environment import Measurements,polyset,copper
from card_stack_profiles import card_profile
from pcb_supply_connectivity import audit_supplies
from shapely.geometry import Point,LineString
from shapely import union_all
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('board',nargs='?',type=Path,default=Path('hardware/x61_accel/x61_accel-routing-review.kicad_pcb'))
parser.add_argument('output',nargs='?',type=Path,default=Path('build/card-routing-current/integrated-audit.json'))
parser.add_argument('drc',nargs='?',type=Path)
parser.add_argument('--reference-board',type=Path,default=Path('hardware/x61_accel/x61_accel.kicad_pcb'))
args=parser.parse_args()
W=Path('build/card-integrated-next');src=args.board;b=p.LoadBoard(str(src));orig=p.LoadBoard(str(args.reference_board));pad_objects=[d for f in b.GetFootprints() for d in f.Pads() if d.GetNumber()];pads={(d.GetParentFootprint().GetReference(),d.GetNumber()):d for d in pad_objects};m=Measurements(b)
profile=card_profile(b,require_power_planes=True);ground_layers=profile.ids(b,profile.ground);core_layer=b.GetLayerID(profile.core);io_layer=b.GetLayerID(profile.io)
initial_nets={t.m_Uuid.AsString():t.GetNetname() for t in list(b.GetTracks())+pad_objects}
r={'source_sha256':sha(src),'counts':count(b),'status':'PARTIAL_ROUTING_INTEGRATED_CANDIDATE_NOT_FOR_FABRICATION'}
r.update(reference_board=str(args.reference_board),reference_sha256=sha(args.reference_board),stack_profile=profile.name)
assert initial_nets=={t.m_Uuid.AsString():t.GetNetname() for t in list(b.GetTracks())+pad_objects},'Native count changed a copper/pad net'
def nets(board):return {(d.m_Uuid.AsString(),f.GetReference(),d.GetNumber()):d.GetNetname() for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
assert nets(b)==nets(orig);r['pad_net_parity']={'numbered_pads':len(nets(b)),'errors':0}
regions={}
for net,layer in [('GND',l) for l in ground_layers]+[('CORE_1V1',core_layer),('IO_1V8',io_layer)]:
 g=m.reference_supported[layer] if net=='GND' else union_all([polyset(z.GetFilledPolysList(layer)) for z in b.Zones() if name(z)==net and z.IsOnLayer(layer)])
 polys=list(g.geoms) if g.geom_type=='MultiPolygon' else [g];regions[net,layer]=max(polys,key=lambda g:g.area)
 r.setdefault('largest_plane_region_area_mm2',{})[net+' '+b.GetLayerName(layer)]=regions[net,layer].area
def main_contact(v,net):
 layers=ground_layers if net=='GND' else [core_layer if net=='CORE_1V1' else io_layer]
 return all(copper(v,layer).intersection(regions[net,layer]).area>1e-6 for layer in layers)
before_nets={t.m_Uuid.AsString():t.GetNetname() for t in b.GetTracks()}
b.BuildConnectivity()
assert before_nets=={t.m_Uuid.AsString():t.GetNetname() for t in b.GetTracks()},'Native connectivity changed a copper net'
native=b.GetConnectivity()
r['regulator_source_connectivity']=audit_supplies(b,include_groups=False)
source_pad_uids={net:{q['uuid'] for q in row['source_connected_pad_objects']} for net,row in r['regulator_source_connectivity'].items()}
def connected_objects(seed):
 pending=[seed];seen=set();found_pads=[];vias=[]
 while pending:
  item=pending.pop();uid=item.m_Uuid.AsString()
  if uid in seen or item.GetNetCode()!=seed.GetNetCode():continue
  seen.add(uid)
  if item.Type()==p.PCB_VIA_T:vias.append(p.Cast_to_PCB_VIA(item))
  elif item.Type()==p.PCB_PAD_T:found_pads.append(item)
  pending.extend(native.GetConnectedTracks(item));pending.extend(native.GetConnectedPads(item))
 return found_pads,vias
r['GND']={'total':0,'main_both_planes':0,'failed':[]}
for pad in pad_objects:
 key=(pad.GetParentFootprint().GetReference(),pad.GetNumber(),pad.m_Uuid.AsString())
 if name(pad)!='GND':continue
 r['GND']['total']+=1;connected_pads,vias=connected_objects(pad);conductors=vias+[d for d in connected_pads if d.GetAttribute()==p.PAD_ATTRIB_PTH];good=any(main_contact(v,'GND') for v in conductors)
 if good:r['GND']['main_both_planes']+=1
 else:r['GND']['failed'].append(key)
r['U1_power_and_GND']=[]
for key,pad in pads.items():
 net=name(pad)
 if key[0]!='U1' or net not in ('GND','CORE_1V1','IO_1V8')+LOCAL_SUPPLY_NETS:continue
 _,vias=_connected(b,pad);row={'pad':key[1],'net':net,'same_net_via_reachable':bool(vias)}
 if net in ('GND','CORE_1V1','IO_1V8'):row['largest_plane_contact']=any(main_contact(v,net) for v in vias)
 if net in source_pad_uids:row['actual_regulator_source_connected']=pad.m_Uuid.AsString() in source_pad_uids[net]
 r['U1_power_and_GND'].append(row)
r['source_network_connectivity']={}
for key,net in [(('U33','3'),'SLOT_3V3'),(('U2','1'),'SELECTED_3V3'),(('U2','6'),'VIN_PROTECTED')]:
 reached,_=connected_objects(pads[key]);uids={d.m_Uuid.AsString() for d in reached};expected=[d for d in pad_objects if name(d)==net];missing=[(d.GetParentFootprint().GetReference(),d.GetNumber()) for d in expected if d.m_Uuid.AsString() not in uids]
 r['source_network_connectivity'][net]={'expected_pad_objects':len(expected),'connected_pad_objects':len(expected)-len(missing),'failed':missing,'pass':not missing}
r['regulator_source_plane_contact']={}
r['regulator_source_direct_largest_plane_contact']={}
for key,net in [(('L2','2'),'CORE_1V1'),(('L1','2'),'IO_1V8')]:
 _,vias=_connected(b,pads[key]);r['regulator_source_direct_largest_plane_contact'][net]=any(main_contact(v,net) for v in vias)
 expected=profile.core if net=='CORE_1V1' else profile.io
 r['regulator_source_plane_contact'][net]=any(q['layer']==expected and q['area_mm2']>1e-5 for q in r['regulator_source_connectivity'][net]['source_connected_regions'])
r['regulator_source_plane_contact_method']='Actual selected regulator source component reaches positive saved power-plane copper. The separate direct_largest field excludes intermediate plane regions and is diagnostic only; largest area does not define the electrical source.'
r['local_rail_source_connectivity']={}
sources={'AUX_2V5':('FB1','2'),'SERDES_1V1':('FB3','2'),'RX_1V1':('FB4','2'),'TX_1V1':('FB5','2'),'SERDES_2V5':('FB2','2'),
 'RAW_2V5':('L3','2'),'USB_MAIN_3V3':('L4','2'),'USB_AUX3V3':('U13','1'),'USB_BRIDGE_5V':('U40','6'),
 'USB_FT3V3':('U11','39'),'USB_VPHY3V3':('FB20','2'),'USB_VPLL3V3':('FB21','2'),'USB_FT_VCCA1V8':('U11','37'),'USB_FT_CORE1V8':('U11','38')}
for net,key in sources.items():
 assert name(pads[key])==net,('Local supply source pin changed',key,net)
 assert not any(name(z)==net for z in b.Zones()),('Local supply audit requires a composite zone graph for this net',net)
 reached,_=connected_objects(pads[key]);uids={d.m_Uuid.AsString() for d in reached};expected=[d for d in pad_objects if name(d)==net];missing=[(d.GetParentFootprint().GetReference(),d.GetNumber()) for d in expected if d.m_Uuid.AsString() not in uids]
 r['local_rail_source_connectivity'][net]={'source_pad':key,'expected_pad_objects':len(expected),'connected_pad_objects':len(expected)-len(missing),'failed':missing,'pass':not missing,'scope':'Same-net tracks/vias/pads only; bead/regulator transfer and operating voltage are not inferred across nets'}
base=json.loads(Path('docs/data/card-routing-audit-inputs.json').read_text(encoding='utf8'));local=base['local_sense']
r['protected']={'regulator_kelvin':audit_kelvin(b,base['power']),'local_16':local_audit(b,local),'pickups_8':pickup_audit(b),'reset_CT':reset_audit(b),'USB':usb_audit(b)}
r['kelvin_channels']=[]
for nt,rail,top,*_ in CHANNELS:
 net='KELVIN_'+rail;connected,vias=_connected(b,pads[nt,'2']);row={'net':net,'pad_to_pad_connected':(top,'1') in connected,'via_count':len(vias),'layers':[]}
 used_layers={t.GetLayer() for t in b.GetTracks() if name(t)==net and t.Type()!=p.PCB_VIA_T}
 assert used_layers<=set(m.reference_map),('Unclassified Kelvin routing layer',net,used_layers)
 for layer in profile.ids(b,profile.routing):
  ts=[t for t in b.GetTracks() if name(t)==net and t.Type()!=p.PCB_VIA_T and t.GetLayer()==layer];lines=[LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in ts];line=union_all(lines)
  if line.is_empty:continue
  launch=union_all([Point(xy(v.GetPosition())).buffer(.55) for v in vias]);ref=m.reference_map[layer];outside=line.difference(m.reference_copper[ref]).difference(launch)
  row['layers'].append({'layer':b.GetLayerName(layer),'reference_layer':b.GetLayerName(ref),'reference_relationship':'adjacent_ground' if layer in profile.reference_ids(b) else 'nonadjacent_ground_projection','duplicate_centerline_mm':sum(x.length for x in lines)-line.length,'reference_centerline_gap_outside_launch_mm':outside.length})
 r['kelvin_channels'].append(row)
r['thermal']=thermal_audit(b,base['thermal']);r['VIN_local_entries']=vin_audit(b,base['VIN_local_entries'])
drc_path=args.drc or src.with_name(src.stem+'-drc.json')
if drc_path.exists():
 drc=json.loads(drc_path.read_text(encoding='utf8'));r['native_DRC_counts']=dict(collections.Counter(v['severity']+':'+v['type'] for v in drc['violations']))
else:r['native_DRC_counts']='not supplied for this snapshot'
r['known_open_items']=['Routing completion depends on the reported actual source graph and native unconnected count','Final routed power voltage drop/current/thermal checks must use this same PCB SHA','Signal reference continuity requires the separate saved-fill environment and HS audits for this same SHA','Final whole-board visual review of KiCad layers and reimported Gerbers must reference this same PCB SHA']
assert initial_nets=={t.m_Uuid.AsString():t.GetNetname() for t in list(b.GetTracks())+pad_objects},'An audit changed a copper/pad net'
assert sha(src)==r['source_sha256'],'Input PCB changed during audit'
out=args.output
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2),encoding='utf8')
print({k:r[k] for k in ['source_sha256','counts','pad_net_parity','GND','regulator_source_plane_contact','native_DRC_counts']},flush=True)
print('Source connected',{net:(row['source_connected_pad_count'],row['total_pads']) for net,row in r['regulator_source_connectivity'].items()},flush=True)
print('U1 failed',[x for x in r['U1_power_and_GND'] if not x['same_net_via_reachable'] or x.get('actual_regulator_source_connected') is False],flush=True)
