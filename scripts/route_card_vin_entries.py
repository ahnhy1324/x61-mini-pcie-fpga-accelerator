"""Local VIN entries for low-current monitors, reset logic and LED pullups.

Only these named loads use .125mm surface escapes, normally <=3.5mm.
R32 is a 1kohm LED branch with a separately checked <=4mm fallback. This
is not a narrow substitute for the main VIN power distribution. Every
candidate still needs source continuity, return-loop review and native DRC.
"""
from pathlib import Path
import sys, math, json, collections
sys.path.insert(0,'scripts')
import pcbnew as p
from route_card_support import Support,xy,name,pad_layer,one_bend_paths
from route_card_u1_escape import ViaGeometry,native_via
from route_card_local_sense import _path,_length
from route_card_a3 import save,sha,pad_keys,track_key,count
from pcb_drill_geometry import has_drilled_hole
from shapely.geometry import Point,LineString
ROOT=Path(__file__).resolve().parents[1];W=ROOT/'build/card-vin-entries'
WIDTH=.125

def prepare(b):
 r=Support(b);pads={(f.GetReference(),d.GetNumber()):d for f in b.GetFootprints() for d in f.Pads() if d.GetNumber()}
 report={'status':'VIN_MONITOR_AND_LED_LOCAL_ENTRIES_FULL_TRUNK_REMAINS','full_VIN_network_completed':False,'connections':[],'failed':[],'filled_capped_via_in_pad':[],'local_bypass':[],'already_connected':[]}
 for first,last in [(('U20','14'),('C148','1')),(('U21','14'),('C149','1')),(('U22','14'),('C150','1')),(('U8','6'),('C21','1'))]:
  a,z=pads[first],pads[last];assert a.GetNetname()==z.GetNetname()=='VIN_PROTECTED' and pad_layer(a)==pad_layer(z)==p.B_Cu
  b.BuildConnectivity();conn=b.GetConnectivity()
  # Native traversal through a same-net track is checked before adding paths.
  seen={a.m_Uuid.AsString()};pending=[a]
  while pending:
   cur=pending.pop()
   for q in list(conn.GetConnectedPads(cur))+list(conn.GetConnectedTracks(cur)):
    if q.GetNetname()==a.GetNetname() and q.m_Uuid.AsString() not in seen:seen.add(q.m_Uuid.AsString());pending.append(q)
  if z.m_Uuid.AsString() in seen:continue
  obs=r.obstacles('VIN_PROTECTED')[p.B_Cu];path=_path(xy(a.GetPosition()),xy(z.GetPosition()),obs,step=.025)
  if path is None or _length(path)>3.5:report['failed'].append({'pair':[first,last],'kind':'bypass'});continue
  r.track_path(a,path,WIDTH);report['local_bypass'].append({'pads':[first,last],'width_mm':WIDTH,'length_mm':_length(path),'points_mm':path})
 targets=[('C148','1'),('C149','1'),('C150','1'),('C21','1'),('U20','1'),('U21','1'),('R116','1'),('R117','1'),('R118','1'),('R119','1'),('R32','1'),('R33','1')]
 for key in targets:
  pad=pads[key];assert pad.GetNetname()=='VIN_PROTECTED';q=xy(pad.GetPosition());v=native_via(b,pad)
  if v is not None:report['already_connected'].append({'pad':key,'via_mm':xy(v.GetPosition())});continue
  obs=r.obstacles('VIN_PROTECTED')[pad_layer(pad)];check=ViaGeometry(b,r,'VIN_PROTECTED');choice=None
  candidates=[]
  for v in b.GetTracks():
   if v.Type()==p.PCB_VIA_T and v.GetNetname()=='VIN_PROTECTED' and math.dist(q,xy(v.GetPosition()))<=2.5:candidates.append((math.dist(q,xy(v.GetPosition())),xy(v.GetPosition()),False))
  for i in range(-50,51):
   for j in range(-50,51):
    d=math.hypot(i*.05,j*.05)
    if not .35<=d<=2.5:continue
    dst=(round(q[0]+i*.05,6),round(q[1]+j*.05,6))
    if Point(*dst).distance(r.all_pads)<.255 or not check.legal(dst):continue
    candidates.append((d,dst,True))
  candidates.sort()
  for _,dst,new in candidates:
   path=next((v for v in one_bend_paths(q,dst) if LineString(v).distance(obs)>=.128+WIDTH/2),None)
   if path is None:continue
   if _length(path)>3.5 or not r.region.covers(LineString(path).buffer(WIDTH/2)):continue
   choice=(dst,new,path);break
  if choice is None:
   for _,dst,new in candidates[:20]:
    path=_path(q,dst,obs,step=.025)
    if path is not None and _length(path)<=3.5 and r.region.covers(LineString(path).buffer(WIDTH/2)):choice=(dst,new,path);break
  if choice is None and key in [('C149','1'),('R32','1')]:
   # Explicit fallback sites previously checked by native KiCad DRC. They
   # still undergo current-board copper, hole and path checks on every call.
   sites=[(119.81,96.8),(119.8,96.81),(119.8,96.8)] if key[0]=='C149' else [(111.76,90.2),(108.86,85),(108.76,85.1),(108.66,85.3)]
   fallback=[]
   for dst in sites:
    if not check.legal(dst):continue
    path=_path(q,dst,obs,step=.01)
    limit=1.0 if key[0]=='C149' else 4.0
    if path is not None and _length(path)<=limit and r.region.covers(LineString(path).buffer(WIDTH/2)):fallback.append((_length(path),dst,path))
   if fallback:
    _,dst,path=min(fallback);choice=(dst,True,path)
  if choice is None:report['failed'].append({'pad':key,'kind':'via_entry','legal_new_sites':len(candidates)});print('FAIL',key,flush=True);continue
  dst,new,path=choice
  if new:
   r.via(pad.GetNet(),dst)
   overlaps=[{'ref':d.GetParentFootprint().GetReference(),'pad':d.GetNumber()} for d,shape in r.pad_shapes if not has_drilled_hole(d) and Point(*dst).distance(shape)<.201]
   if overlaps:report['filled_capped_via_in_pad'].append({'ref':key[0],'pad':key[1],'net':'VIN_PROTECTED','xy_mm':dst,'drill_mm':.2,'copper_diameter_mm':.4,'overlapping_pads':overlaps})
  r.track_path(pad,path,WIDTH)
  report['connections'].append({'pad':key,'net':'VIN_PROTECTED','width_mm':WIDTH,'length_mm':_length(path),'layer':b.GetLayerName(pad_layer(pad)),'points_mm':path,'via_mm':dst,'new_via':new,'via_in_pad':any(math.dist(dst,x['xy_mm'])<.000001 for x in report['filled_capped_via_in_pad'])})
  print('ENTRY',key,round(_length(path),4),new,dst,flush=True)
 report['audit']=audit(b,report)
 return report


def audit(board,report):
 """Local supply entry continuity only; no source/trunk/PDN approval."""
 pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
 targets=[('U20','1'),('U20','14'),('U21','1'),('U21','14'),('U22','14'),('U8','6'),('C148','1'),('C149','1'),('C150','1'),('C21','1'),('R116','1'),('R117','1'),('R118','1'),('R119','1'),('R32','1'),('R33','1')]
 rows=[]
 for key in targets:
  d=pads[key];assert d.GetNetname()=='VIN_PROTECTED'
  v=native_via(board,d);rows.append({'pad':key,'same_net_via_reachable':v is not None,'via_mm':xy(v.GetPosition()) if v else None})
 return {'pass':not report['failed'] and all(r['same_net_via_reachable'] for r in rows),'pads':rows,'full_VIN_network_completed':False,'requires':'Native all-severity DRC; local bypass/ground-loop and full supply-trunk review.'}

if __name__=='__main__':
 src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'build/card-routing/prerouted.kicad_pcb'
 out=Path(sys.argv[2]) if len(sys.argv)>2 else W/'candidate.kicad_pcb'
 out.parent.mkdir(parents=True,exist_ok=True)
 before=sha(src);b=p.LoadBoard(str(src));old=collections.Counter(track_key(t) for t in b.GetTracks());pads=pad_keys(b);r=prepare(b)
 assert pad_keys(b)==pads and not(old-collections.Counter(track_key(t) for t in b.GetTracks()))
 save(b,out,src);b=p.LoadBoard(str(out));r.update({'input_sha256':before,'output_sha256':sha(out),'counts':count(b),'source_unchanged':sha(src)==before,'original_copper_and_pads_exact':True})
 out.with_suffix('.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(r['counts'],r['failed'],flush=True)
