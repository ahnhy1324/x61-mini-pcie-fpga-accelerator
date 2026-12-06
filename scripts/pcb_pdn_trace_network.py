"""Read-only resistor network of saved tracks, pads and shared via barrels.

Minimum process copper/width at 85 C. Pad and annulus spreading is idealized;
Planes, bead DCR, return GND and ripple are separate. Optional contacts are explicit.
spreading=False removes transverse pad/annulus shortcuts; report missing ports
as model limitations, never native disconnects. The stack is read from the PCB.
Collinear duplicate physical copper is counted once, never as parallel copper.
"""
from pathlib import Path
import sys, json, math, hashlib, re
from collections import defaultdict
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'scripts'),str(R/'build/routing-deps')]
import pcbnew as p
import numpy as np
from shapely.geometry import Point,LineString
from shapely.ops import nearest_points
from route_card_support import xy,pad_geometry,pad_layer
from pcb_supply_connectivity import audit
RHO=1.724e-8*(1+.00393*65)

def stack(path,b):
 text=path.read_text();start=text.index('(stackup');end=text.index('(copper_finish',start);text=text[start:end]
 depth=0.;z={};active=False
 for name,thick in re.findall(r'\(layer\s+"([^"]+)"\s+\(type\s+"[^"]+"\)\s+\(thickness\s+([0-9.]+)\)',text):
  if name=='F.Cu':active=True
  if not active:continue
  thick=float(thick)
  if name.endswith('.Cu'):z[b.GetLayerID(name)]=depth+thick/2
  depth+=thick
  if name=='B.Cu':break
 assert len(z)==b.GetCopperLayerCount(),z
 return z

def solve(b,net,source,targets,z,loads=None,source_ports=None,contact_ohm=0.,return_model=False,spreading=True,
          *, rho=RHO, outer_copper_mm=.028, inner_copper_mm=.0249, via_wall_m=.000016, width_factor=.95):
 assert not [q for q in b.Zones() if q.GetNetname()==net and not q.GetIsRuleArea()], 'Use sheet solver for actual filled-plane resistance'
 ts=[t for t in b.GetTracks() if t.GetNetname()==net and t.Type()!=p.PCB_VIA_T]
 vs=[p.Cast_to_PCB_VIA(t) for t in b.GetTracks() if t.GetNetname()==net and t.Type()==p.PCB_VIA_T]
 pads=[q for q in b.GetPads() if q.GetNetname()==net]
 lines=[LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in ts];cuts=[{0.,g.length} for g in lines];joins=[];padnodes={};edges=[]
 def key(l,q):return (l,*(round(v,5) for v in q))
 def cut(i,d):
  d=max(0.,min(lines[i].length,d));cuts[i].add(d);a=lines[i].interpolate(d);return key(ts[i].GetLayer(),(a.x,a.y))
 def points(g):
  if g.is_empty:return []
  if g.geom_type=='Point':return [g]
  if g.geom_type=='LineString':return [Point(g.coords[0]),Point(g.coords[-1])]
  return [q for c in g.geoms for q in points(c)]
 for i,g in enumerate(lines):
  for j in range(i):
   if ts[i].GetLayer()!=ts[j].GetLayer():continue
   inter=g.intersection(lines[j])
   for q in points(inter):joins.append((cut(i,g.project(q)),cut(j,lines[j].project(q))))
   if spreading and inter.is_empty and g.distance(lines[j])<(p.ToMM(ts[i].GetWidth())+p.ToMM(ts[j].GetWidth()))/2-1e-7:
    # Positive actual-width contact whose two centrelines do not intersect.
    # Transverse pad/annulus/overlap spreading is idealized, never omitted
    # connectivity or two complete parallel copies of collinear metal.
    a,d=nearest_points(g,lines[j]);joins.append((cut(i,g.project(a)),cut(j,lines[j].project(d))))
 for d in pads:
  label=(d.GetParentFootprint().GetReference(),d.GetNumber());l=pad_layer(d);node=key(l,xy(d.GetPosition()));padnodes[label]=node;geom=pad_geometry(d)
  for i,g in enumerate(lines):
   if not spreading:continue
   if ts[i].GetLayer()!=l or g.distance(geom)>p.ToMM(ts[i].GetWidth())/2+1e-7:continue
   q=nearest_points(g,geom)[0];joins.append((node,cut(i,g.project(q))))
  for v in vs:
   if spreading and Point(xy(v.GetPosition())).distance(geom)<=p.ToMM(v.GetWidth(l))/2+1e-7:joins.append((node,key(l,xy(v.GetPosition()))))
 for v in vs:
  q=Point(xy(v.GetPosition()))
  for i,g in enumerate(lines):
   l=ts[i].GetLayer()
   if g.distance(q)<=(p.ToMM(v.GetWidth(l))/2+p.ToMM(ts[i].GetWidth())/2+1e-7 if spreading else 1e-5):joins.append((key(l,xy(v.GetPosition())),cut(i,g.project(q))))
 # Propagate every cut through collinear duplicated geometry before de-dup.
 for layer,q in [(ts[i].GetLayer(),g.interpolate(d)) for i,g in enumerate(lines) for d in list(cuts[i])]:
  for i,g in enumerate(lines):
   if ts[i].GetLayer()==layer and g.distance(q)<1e-7:cut(i,g.project(q))
 # Same physical collinear copper segment can appear in multiple saved tracks.
 # Split first, then retain only the widest segment's resistance at that key.
 copper={};duplicates=[]
 for i,t in enumerate(ts):
  l=t.GetLayer();width=p.ToMM(t.GetWidth())*width_factor;thick=outer_copper_mm if l in (p.F_Cu,p.B_Cu) else inner_copper_mm
  for a,d in zip(sorted(cuts[i]),sorted(cuts[i])[1:]):
   if d-a<1e-7:continue
   u,v=cut(i,a),cut(i,d);k=tuple(sorted((u,v)));ohm=rho*(d-a)*.001/(width*.001*thick*.001)
   row={'a':u,'b':v,'R_ohm':ohm,'kind':'track','uuid':t.m_Uuid.AsString(),'layer':b.GetLayerName(l),'width_mm_drawn':p.ToMM(t.GetWidth()),'length_mm':d-a}
   if k in copper:duplicates.append({'key':k,'uuids':[copper[k]['uuid'],row['uuid']]})
   if k not in copper or ohm<copper[k]['R_ohm']:copper[k]=row
 edges.extend(copper.values())
 order=sorted(z,key=z.get)
 for v in vs:
  drill=p.ToMM(v.GetDrillValue())*.001;wall=via_wall_m;area=math.pi*((drill/2+wall)**2-(drill/2)**2)
  for l,n in zip(order,order[1:]):
   edges.append({'a':key(l,xy(v.GetPosition())),'b':key(n,xy(v.GetPosition())),'R_ohm':rho*(z[n]-z[l])*.001/area,'kind':'barrel','uuid':v.m_Uuid.AsString(),'xy_mm':xy(v.GetPosition()),'span':[b.GetLayerName(l),b.GetLayerName(n)],'length_mm':z[n]-z[l]})
 parent={}
 def root(a):
  parent.setdefault(a,a)
  if parent[a]!=a:parent[a]=root(parent[a])
  return parent[a]
 for a,d in joins:
  a,d=root(a),root(d)
  if a!=d:parent[d]=a
 adj=defaultdict(set)
 for e in edges:
  a,d=root(e['a']),root(e['b'])
  if a!=d:adj[a].add(d);adj[d].add(a)
 source_ports=source_ports or [source]
 for label in source_ports:assert label in padnodes,(net,label)
 if contact_ohm:
  src=('SOURCE',net)
  for label in source_ports:edges.append({'a':src,'b':padnodes[label],'R_ohm':contact_ohm,'kind':'contact','port':label})
 else:
  src=root(padnodes[source_ports[0]])
  for label in source_ports:parent[root(padnodes[label])]=src
 # Rebuild normalized graph after source-port boundaries/contact insertion.
 adj=defaultdict(set)
 for e in edges:
  a,d=root(e['a']),root(e['b'])
  if a!=d:adj[a].add(d);adj[d].add(a)
 src=root(src);conn=set();todo=[src]
 while todo:
  q=todo.pop()
  if q in conn:continue
  conn.add(q);todo.extend(adj[q])
 missing=[list(label) for label,n in padnodes.items() if root(n) not in conn]
 assert not any(list(label) in missing for label in targets),(net,missing)
 if return_model:return {'edges':edges,'roots':{q:root(q) for q in parent},'padnodes':padnodes,'missing':missing}
 nodes=sorted(conn-{src},key=str);idx={q:i for i,q in enumerate(nodes)};G=np.zeros((len(nodes),len(nodes)));I=np.zeros((len(nodes),len(targets)))
 for e in edges:
  a,d=root(e['a']),root(e['b'])
  if a==d or a not in conn:continue
  g=1/e['R_ohm']
  if a!=src:G[idx[a],idx[a]]+=g
  if d!=src:G[idx[d],idx[d]]+=g
  if a!=src and d!=src:G[idx[a],idx[d]]-=g;G[idx[d],idx[a]]-=g
 for j,label in enumerate(targets):
  node=root(padnodes[label])
  if node!=src:I[idx[node],j]=1
 v=np.linalg.solve(G,I);res=float(np.max(np.abs(G@v-I)));assert res<1e-7,res
 def voltage(node):return np.zeros(len(targets)) if node==src else v[idx[node]]
 transfer=[(voltage(root(padnodes[a]))*1000).tolist() for a in targets]
 branches=[]
 for e in edges:
  a,d=root(e['a']),root(e['b'])
  if a==d or a not in conn:continue
  branch={**e,'transfer_current_A_per_target_A':((voltage(a)-voltage(d))/e['R_ohm']).tolist()}
  if loads is not None:
   amps=float(np.dot((voltage(a)-voltage(d))/e['R_ohm'],loads));branch.update(current_A=amps,voltage_drop_mV=abs(amps)*e['R_ohm']*1000,power_loss_mW=amps*amps*e['R_ohm']*1000)
  branches.append(branch)
 if loads is not None:branches.sort(key=lambda e:e['power_loss_mW'],reverse=True)
 native=audit(b,net,source)
 return {'net':net,'source':source,'source_ports':source_ports,'contact_ohm_per_port':contact_ohm,'targets':targets,'transfer_mOhm':transfer,'loads_A':loads,'target_drop_mV':None if loads is None else (np.array(transfer)@loads).tolist(),'all_net_pad_nodes_in_resistor_model':not missing,'missing_pad_nodes':missing,'native_source_connected':native['source_connected_pad_count'],'native_total':native['total_pads'],'KCL_residual_A':res,'nodes':len(nodes),'deduplicated_collinear_segments':duplicates,'branches':branches}
