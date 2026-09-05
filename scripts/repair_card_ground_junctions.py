"""Bounded proposed geometry repair, not an autorouter or live-board updater.
Eight existing F.Cu GND fanout branches keep both endpoints, width and net.
Use apply(board) on a derivative. Exact branch list came from the five
KiCad9.0.7 sliver coordinates in e417d537 baseline; refuse a missing/duplicate
branch so a changed placement cannot receive these coordinates silently.
"""
from pathlib import Path
import json
import pcbnew as p
BASE=Path(__file__).resolve().parents[1]

def apply(board,variant='ground-first'):
 changes=json.loads((BASE/'docs/data/card-ground-junction-repair.json').read_text(encoding='utf-8'))
 assert variant in ('ground-first','power-first'),variant
 if variant=='power-first':
  changes=[c for c in changes if c['z']==[115.0,99.2] and c['a'] in ([114.6,100.4],[113.8,101.2])]
  assert len(changes)==2
 tracks=list(board.GetTracks());selected=[]
 for change in changes:
  a=tuple(p.FromMM(x) for x in change['a']);z=tuple(p.FromMM(x) for x in change['z'])
  found=[]
  for t in tracks:
   if isinstance(t,p.PCB_VIA) or t.GetLayer()!=p.F_Cu or t.GetNetname().rsplit('/',1)[-1]!='GND' or t.GetWidth()!=p.FromMM(.125):continue
   aa=(t.GetStart().x,t.GetStart().y);zz=(t.GetEnd().x,t.GetEnd().y)
   if (aa,zz)==(a,z):found.append(t)
  assert len(found)==1,('GND sliver branch mismatch',change,len(found));selected.append((found[0],change))
 def key(t):
  return (t.GetNetname(),t.GetLayer(),t.GetWidth(),*sorted(((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y))))
 for old,_ in selected:board.Remove(old)
 existing={key(t) for t in board.GetTracks() if not isinstance(t,p.PCB_VIA)};added=0
 for old,change in selected:
  points=[p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1])) for q in (change['a'],change['bend'],change['z'])]
  for a,z in zip(points,points[1:]):
   t=p.PCB_TRACK(board);t.SetStart(a);t.SetEnd(z);t.SetWidth(old.GetWidth());t.SetLayer(old.GetLayer());t.SetNet(old.GetNet());t.SetLocked(old.IsLocked())
   if key(t) not in existing:board.Add(t);existing.add(key(t));added+=1
 return {'variant':variant,'old_branches':len(selected),'replacement_segments':added,'width_mm':.125,'net':'GND','layer':'F.Cu','all_original_endpoints_retained':True,'new_vias':0}
