"""Centreline resistor network, actual saved copper; no CAD modifications."""
from pathlib import Path
from collections import defaultdict
import sys,json,math,hashlib
import pcbnew as p
W=Path(__file__).resolve().parent
ROOT=next(q for q in (W,*W.parents) if (q/'scripts/card_power_design.py').is_file())
sys.path.insert(0,str(ROOT/'scripts'))
from route_card_support import xy,pad_geometry,pad_layer
from shapely.geometry import Point,LineString
from shapely.ops import nearest_points
import numpy as np
NET='VIN_PROTECTED';rho=1.724e-8*(1+.00393*65)
Z={p.F_Cu:.0175,p.In1_Cu:.1420,p.In2_Cu:.4072,p.In3_Cu:.6252,p.In4_Cu:.8904,p.B_Cu:1.0149}
def solve(board,include_spreading_connections=True):
    tracks=[t for t in board.GetTracks()if t.GetNetname()==NET and t.Type()!=p.PCB_VIA_T]
    vias=[p.Cast_to_PCB_VIA(t)for t in board.GetTracks()if t.GetNetname()==NET and t.Type()==p.PCB_VIA_T]
    pads=[q for q in board.GetPads()if q.GetNetname()==NET];lines=[LineString([xy(t.GetStart()),xy(t.GetEnd())])for t in tracks];cuts=[{0.,line.length}for line in lines];unions=[];spread=[]
    def key(layer,point):return(layer,*(round(v,5)for v in point))
    def cut(i,d):
        d=max(0,min(lines[i].length,d));cuts[i].add(d);pt=lines[i].interpolate(d);return key(tracks[i].GetLayer(),(pt.x,pt.y))
    def allpoints(g):
        if g.is_empty:return[]
        if g.geom_type=='Point':return[g]
        if g.geom_type=='LineString':return[Point(g.coords[0]),Point(g.coords[-1])]
        return[q for child in g.geoms for q in allpoints(child)]
    # Exact centreline intersections are real same-net junctions. No inferred
    # shortcuts are added between merely adjacent parallel copper regions.
    for i,line in enumerate(lines):
        for j in range(i):
            if tracks[i].GetLayer()!=tracks[j].GetLayer():continue
            for point in allpoints(line.intersection(lines[j])):unions.append((cut(i,line.project(point)),cut(j,lines[j].project(point))))
    padnodes={}
    for q in pads:
        label=(q.GetParentFootprint().GetReference(),q.GetNumber());layer=pad_layer(q);node=key(layer,xy(q.GetPosition()));padnodes[label]=node;geom=pad_geometry(q)
        for i,line in enumerate(lines):
            if not include_spreading_connections:continue
            if tracks[i].GetLayer()!=layer:continue
            if line.distance(geom)>p.ToMM(tracks[i].GetWidth())/2+1e-7:continue
            nearest=nearest_points(line,geom)[0];target=cut(i,line.project(nearest));unions.append((node,target));spread.append({'kind':'pad spreading excluded','pad':label,'layer':board.GetLayerName(layer),'endpoint_offset_mm':Point(xy(q.GetPosition())).distance(nearest)})
        for v in vias:
            if not include_spreading_connections:continue
            if Point(xy(v.GetPosition())).distance(geom)<=p.ToMM(v.GetWidth(layer))/2+1e-7:unions.append((node,key(layer,xy(v.GetPosition()))))
    for v in vias:
        vp=Point(xy(v.GetPosition()))
        for i,line in enumerate(lines):
            layer=tracks[i].GetLayer();radius=p.ToMM(v.GetWidth(layer))/2
            if line.distance(vp)>(radius+p.ToMM(tracks[i].GetWidth())/2+1e-7 if include_spreading_connections else 1e-5):continue
            target=cut(i,line.project(vp));unions.append((key(layer,xy(v.GetPosition())),target))
    edges=[];segment_rows=[]
    for i,t in enumerate(tracks):
        layer=t.GetLayer();width=p.ToMM(t.GetWidth());thick=.035 if layer in(p.F_Cu,p.B_Cu)else .0152;positions=sorted(cuts[i]);parts=[]
        for a,z in zip(positions,positions[1:]):
            if z-a<1e-8:continue
            na,nz=cut(i,a),cut(i,z);r=rho*(z-a)*.001/(width*.001*thick*.001);edges.append((na,nz,r));parts.append({'length_mm':z-a,'R_mohm':r*1000})
        segment_rows.append({'uuid':t.m_Uuid.AsString(),'layer':board.GetLayerName(layer),'start_mm':xy(t.GetStart()),'end_mm':xy(t.GetEnd()),'width_mm':width,'length_mm':lines[i].length,'R_mohm':sum(x['R_mohm']for x in parts)})
    for v in vias:
        drill=p.ToMM(v.GetDrillValue())*.001;wall=.00002;area=math.pi*((drill/2+wall)**2-(drill/2)**2);ordered=sorted(Z,key=Z.get)
        for a,z in zip(ordered,ordered[1:]):edges.append((key(a,xy(v.GetPosition())),key(z,xy(v.GetPosition())),rho*(Z[z]-Z[a])*.001/area))
    parent={}
    def root(q):
        parent.setdefault(q,q)
        if parent[q]!=q:parent[q]=root(parent[q])
        return parent[q]
    for a,z in unions:
        a,z=root(a),root(z)
        if a!=z:parent[z]=a
    adjacency=defaultdict(set)
    for a,z,_ in edges:
        a,z=root(a),root(z)
        if a!=z:adjacency[a].add(z);adjacency[z].add(a)
    source=root(padnodes['U2','6']);connected=set();stack=[source]
    while stack:
        q=stack.pop()
        if q in connected:continue
        connected.add(q);stack.extend(adjacency[q])
    missing=[label for label,node in padnodes.items()if root(node)not in connected]
    nodes=sorted(connected-{source});index={q:i for i,q in enumerate(nodes)};G=np.zeros((len(nodes),len(nodes)))
    for a,z,r in edges:
        a,z=root(a),root(z)
        if a==z or a not in connected:continue
        g=1/r
        if a!=source:G[index[a],index[a]]+=g
        if z!=source:G[index[z],index[z]]+=g
        if a!=source and z!=source:G[index[a],index[z]]-=g;G[index[z],index[a]]-=g
    wanted=[('U3','6'),('U4','6'),('U5','6'),('C11','1'),('U20','14'),('U21','14'),('U22','14'),('U8','6'),('U42','5')]
    active=[key for key in wanted if root(padnodes[key])in connected];I=np.zeros((len(nodes),len(active)))
    for j,label in enumerate(active):I[index[root(padnodes[label])],j]=1.
    volts=np.linalg.solve(G,I);residual=float(np.max(np.abs(G@volts-I)));assert residual<1e-7,residual
    transfer=[[float(volts[index[root(padnodes[a])],j]*1000)for j in range(len(active))]for a in active]
    assert np.max(np.abs(np.asarray(transfer)-np.asarray(transfer).T))<1e-6
    labels=['.'.join(q)for q in active]
    return {'net':NET,'source':'U2.6','temperature_C':85,'rho_ohm_m':rho,'outer_Cu_um_nominal':35,'inner_Cu_um_nominal':15.2,'via_wall_um_assumed':20,'copper_layer_center_depth_mm':{board.GetLayerName(l):v for l,v in Z.items()},
      'model':('DC centreline resistor network including exact line intersections, shared pad/via metal as zero spreading resistance, and physical series segments of every via barrel.' if include_spreading_connections else 'Conservative explicit-centreline network: omit pad/annulus shortcut conductance and retain trace resistance inside pads; require exact via-centre intersections. Some monitor pads may be absent from this reduced network, while native connectivity is checked independently.')+' No ideal duplicated full-barrel branches are used for parallel In2/In3 paths. Contact, GND return, pad/current spreading, dynamic effects and process minimum thickness remain outside this model.',
      'equation':'drop_mV[row] = sum(transfer_mOhm[row][column] * load_current_A[column]); currents are at VIN input pads, not FPGA output rails.',
      'targets':labels,'transfer_mOhm':transfer,'numerical_node_quantum_um':.01,'via_center_tolerance_um':.01,'all_native_VIN_pad_targets_in_network':not missing,'missing_pad_nodes':missing,'network_nodes':len(nodes),'KCL_max_residual_A':residual,
      'single_target_0p7A_drop_mV':{label:transfer[i][i]*.7 for i,label in enumerate(labels)},'segments':segment_rows,'zero_spreading_connections':spread}
if __name__=='__main__':
    path=W/(sys.argv[1]if len(sys.argv)>1 else 'candidate.kicad_pcb');b=p.LoadBoard(str(path));r=solve(b);r['source_pcb_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();r['conservative_reduced_network']=solve(b,False);(W/'network-ir.json').write_text(json.dumps(r,indent=2)+'\n');print(r['single_target_0p7A_drop_mV'],r['missing_pad_nodes'],r['KCL_max_residual_A'],flush=True);print('CONSERVATIVE',r['conservative_reduced_network']['single_target_0p7A_drop_mV'],flush=True)
