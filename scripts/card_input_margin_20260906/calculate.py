"""Integrated, frozen-board SOURCE + VIN DC network; no CAD mutation.

KiCad Python. Geometry and shared serial via model follow Pauli's
build/card-vin-trunk-priority/calculate_network.py. SOURCE is a multi-boundary
network; VIN transfer is solved independently and composed through common
series switches (not five complete path resistances placed in parallel).
"""
from pathlib import Path
from collections import defaultdict
import importlib.util
import hashlib
import json
import math
import sys
import pcbnew as p

W=Path(__file__).resolve().parent
ROOT=next(q for q in (W,*W.parents) if (q/'scripts/card_power_design.py').is_file())
sys.path.insert(0,str(ROOT/'scripts'))
from route_card_support import xy,pad_layer,pad_geometry
from card_power_design import design_limits,threshold_limits
from shapely.geometry import Point,LineString
from shapely.ops import nearest_points
import numpy as np

EXPECTED='2c6270d03ae7550dba685ab7d08698d7fbec938b258c296622ba0b065d90ea8b'
PATH=W/'input.kicad_pcb'
assert hashlib.sha256(PATH.read_bytes()).hexdigest()==EXPECTED
HELPER=W/'shared_vin_network.py'
spec=importlib.util.spec_from_file_location('shared_vin_network',HELPER)
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
B=p.LoadBoard(str(PATH))
PADS={(f.GetReference(),q.GetNumber()):q for f in B.GetFootprints() for q in f.Pads()}
rho=shared.rho
Z=shared.Z

def node(layer,point):return (layer,*(round(v,5) for v in point))

def source_graph(net,spreading):
    tracks=[t for t in B.GetTracks() if t.GetNetname()==net and t.Type()!=p.PCB_VIA_T]
    vias=[p.Cast_to_PCB_VIA(t) for t in B.GetTracks() if t.GetNetname()==net and t.Type()==p.PCB_VIA_T]
    pads=[q for q in B.GetPads() if q.GetNetname()==net]
    assert not [z for z in B.Zones() if z.GetNetname()==net], 'Unexpected SOURCE zone must be modeled'
    lines=[LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tracks]
    cuts=[{0.,line.length} for line in lines]; unions=[]
    def cut(i,d):
        d=max(0,min(lines[i].length,d));cuts[i].add(d);q=lines[i].interpolate(d)
        return node(tracks[i].GetLayer(),(q.x,q.y))
    def points(g):
        if g.is_empty:return []
        if g.geom_type=='Point':return [g]
        if g.geom_type=='LineString':return [Point(g.coords[0]),Point(g.coords[-1])]
        return [q for sub in g.geoms for q in points(sub)]
    for i,line in enumerate(lines):
        for j in range(i):
            if tracks[i].GetLayer()!=tracks[j].GetLayer():continue
            for q in points(line.intersection(lines[j])):
                unions.append((cut(i,line.project(q)),cut(j,lines[j].project(q))))
    padnodes={}
    for q in pads:
        label=(q.GetParentFootprint().GetReference(),q.GetNumber());layer=pad_layer(q)
        pn=node(layer,xy(q.GetPosition()));padnodes[label]=pn
        if not spreading:continue
        shape=pad_geometry(q)
        for i,line in enumerate(lines):
            if tracks[i].GetLayer()!=layer:continue
            if line.distance(shape)>p.ToMM(tracks[i].GetWidth())/2+1e-7:continue
            closest=nearest_points(line,shape)[0]
            unions.append((pn,cut(i,line.project(closest))))
        for via in vias:
            if Point(xy(via.GetPosition())).distance(shape)<=p.ToMM(via.GetWidth(layer))/2+1e-7:
                unions.append((pn,node(layer,xy(via.GetPosition()))))
    for via in vias:
        vp=Point(xy(via.GetPosition()))
        for i,line in enumerate(lines):
            layer=tracks[i].GetLayer()
            maxdist=p.ToMM(via.GetWidth(layer))/2+p.ToMM(tracks[i].GetWidth())/2+1e-7 if spreading else 1e-5
            if line.distance(vp)<=maxdist:
                unions.append((node(layer,xy(via.GetPosition())),cut(i,line.project(vp))))
    # Pad/via cuts can subdivide only one of two overlapping source tracks.
    # Propagate every existing cut to all coincident centrelines before physical
    # segment deduplication so partial overlaps are not left as parallel copper.
    cut_points=[(tracks[i].GetLayer(),line.interpolate(d))
                for i,line in enumerate(lines) for d in list(cuts[i])]
    for layer,q in cut_points:
        for i,line in enumerate(lines):
            if tracks[i].GetLayer()==layer and line.distance(q)<1e-7:
                cut(i,line.project(q))
    edges=[];segments=[];physical_track_edges={};deduplicated=[]
    for i,t in enumerate(tracks):
        layer=t.GetLayer();width=p.ToMM(t.GetWidth());thick=.035 if layer in (p.F_Cu,p.B_Cu) else .0152
        distances=sorted(cuts[i])
        for a,z in zip(distances,distances[1:]):
            if z-a<1e-8:continue
            res=rho*(z-a)*.001/(width*.001*thick*.001)
            na,nz=cut(i,a),cut(i,z)
            physical_key=tuple(sorted((na,nz)))
            if physical_key in physical_track_edges:
                old=physical_track_edges[physical_key]
                # One volume of copper, not two parallel copies. If collinear
                # widths differ, the geometric union takes the wider section.
                physical_track_edges[physical_key]=min(old,res)
                deduplicated.append({'layer':B.GetLayerName(layer),
                    'start_mm':na[1:],'end_mm':nz[1:],
                    'previous_R_mohm':old*1000,'overlapping_R_mohm':res*1000,
                    'one_physical_section_R_mohm':min(old,res)*1000})
            else:physical_track_edges[physical_key]=res
        segments.append({'uuid':t.m_Uuid.AsString(),'layer':B.GetLayerName(layer),
                         'start_mm':xy(t.GetStart()),'end_mm':xy(t.GetEnd()),'width_mm':width,
                         'length_mm':lines[i].length,'resistance_mohm_85C':rho*lines[i].length*.001/(width*.001*thick*.001)*1000})
    edges=[(a,z,res) for (a,z),res in physical_track_edges.items()]
    via_rows=[]
    for via in vias:
        drill=p.ToMM(via.GetDrillValue())*.001;wall=.00002
        area=math.pi*((drill/2+wall)**2-(drill/2)**2)
        # Through-via only in this source. Reject blind/buried vias rather than
        # accidentally joining layers they do not physically span.
        assert via.GetViaType()==p.VIATYPE_THROUGH
        ordered=sorted(Z,key=Z.get);segs=[]
        for a,z in zip(ordered,ordered[1:]):
            res=rho*(Z[z]-Z[a])*.001/area
            edges.append((node(a,xy(via.GetPosition())),node(z,xy(via.GetPosition())),res))
            segs.append({'from':B.GetLayerName(a),'to':B.GetLayerName(z),'R_mohm':res*1000})
        via_rows.append({'xy_mm':xy(via.GetPosition()),'hole_mm':drill*1000,'serial_barrel_segments':segs})
    parent={}
    def root(q):
        parent.setdefault(q,q)
        if parent[q]!=q:parent[q]=root(parent[q])
        return parent[q]
    for a,z in unions:
        a,z=root(a),root(z)
        if a!=z:parent[z]=a
    normalized=[(root(a),root(z),res) for a,z,res in edges if root(a)!=root(z)]
    return normalized,{label:root(q) for label,q in padnodes.items()},segments,via_rows,deduplicated

def source_solve(graph,ports,sink,contacts=0.):
    edges,padnodes,*_=graph;edges=list(edges)
    selected={pin:padnodes[pin] for pin in ports};fixed=set(selected.values())
    if contacts:
        fixed={('HOST',)}
        edges += [(('HOST',),q,contacts) for q in selected.values()]
    sink=padnodes[sink]
    adj=defaultdict(list)
    for a,z,res in edges:adj[a].append((z,res));adj[z].append((a,res))
    component=set();todo=[sink]
    while todo:
        q=todo.pop()
        if q in component:continue
        component.add(q);todo.extend(z for z,_ in adj[q])
    assert set(selected.values()).issubset(component)
    nodes=sorted(component-fixed,key=str);index={q:i for i,q in enumerate(nodes)}
    G=np.zeros((len(nodes),len(nodes)));curr=np.zeros(len(nodes));curr[index[sink]]=1.
    for a in nodes:
        i=index[a]
        for z,res in adj[a]:
            g=1/res;G[i,i]+=g
            if z not in fixed:G[i,index[z]]-=g
    solution=np.linalg.solve(G,curr);v={q:float(solution[i]) for q,i in index.items()};v.update({q:0. for q in fixed})
    kcl=float(np.max(np.abs(G@solution-curr)));assert kcl<1e-7
    shares={'.'.join(pin):(v[q]/contacts if contacts else sum((v[z]-v[q])/res for z,res in adj[q])) for pin,q in selected.items()}
    assert abs(sum(shares.values())-1)<1e-7
    loss=sum((v[a]-v[z])**2/res for a,z,res in edges if a in component)
    assert abs(loss-v[sink])<1e-7
    return {'equivalent_R_mohm':v[sink]*1000,'drop_mV_at_0p7A':v[sink]*700,
            'terminal_current_fraction':shares,'each_contact_ohm':contacts,'KCL_residual_A':kcl,
            'energy_residual_W_at_1A':abs(loss-v[sink]),'nodes':len(nodes)}

def main():
    overlap_audit=[]
    for net in ('SLOT_3V3','SELECTED_3V3','VIN_PROTECTED'):
        tracks=[t for t in B.GetTracks() if t.GetNetname()==net and t.Type()!=p.PCB_VIA_T]
        lines=[LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tracks]
        for i,line in enumerate(lines):
            for j,other in enumerate(lines[:i]):
                if tracks[i].GetLayer()!=tracks[j].GetLayer():continue
                common=line.intersection(other)
                if common.length>1e-6:
                    overlap_audit.append({'net':net,'length_mm':common.length,'geometry':common.wkt,
                        'widths_mm':[p.ToMM(tracks[i].GetWidth()),p.ToMM(tracks[j].GetWidth())]})
    assert not [x for x in overlap_audit if x['net']=='VIN_PROTECTED'], 'Shared VIN helper would need overlap deduplication'
    (W/'overlap-audit.json').write_text(json.dumps(overlap_audit,indent=2)+'\n',encoding='utf8')
    wanted={'U2','U33','R114','R115','U3','U4','U5','L3'}
    bindings={f.GetReference():{'value':f.GetValue(),'pads':{q.GetNumber():q.GetNetname() for q in f.Pads()}}
              for f in B.GetFootprints() if f.GetReference() in wanted}
    (W/'reviewed-component-bindings.json').write_text(json.dumps(bindings,indent=2)+'\n',encoding='utf8')
    result={'source_pcb_sha256':EXPECTED,'shared_VIN_helper_sha256':hashlib.sha256(HELPER.read_bytes()).hexdigest(),
            'status':'REVIEW_ONLY_NO_CAD_CHANGE_NO_HARDWARE_QUALIFICATION','temperature_C':85,
            'copper_um_nominal':{'outer':35,'inner':15.2},'via_wall_um_assumed':20,
            'copper_layer_center_depth_mm':{B.GetLayerName(l):v for l,v in Z.items()},
            'source_control_current_note':'Tiny upstream U33 MODE / U2 EN bias is omitted; load/control overhead is conservatively modeled downstream. Not a host-current waveform guarantee.',
            'models':{}}
    for name,spreading in [('basic',True),('reduced',False)]:
        slot=source_graph('SLOT_3V3',spreading);selected=source_graph('SELECTED_3V3',spreading)
        allpins=[('J1',pin) for pin in ('2','24','39','41','52')]
        slot_results=[source_solve(slot,allpins,('U33','3'),x) for x in (0.,.01,.03,.05)]
        selected_result=source_solve(selected,[('U33','2'),('U33','7')],('U2','1'))
        single={pin[1]:source_solve(slot,[pin],('U33','3')) for pin in allpins}
        vin=shared.solve(B,spreading)
        result['models'][name]={'basis':('Zero spreading resistance at contacting pad/annulus metal' if spreading else 'Explicit centreline only; no pad/annulus shortcut conductance'),
            'slot':slot_results,'selected':selected_result,'single_slot_contact':single,'VIN':vin,
            'SLOT_segments':slot[2],'SLOT_vias':slot[3],'SELECTED_segments':selected[2],'SELECTED_vias':selected[3],
            'physical_overlap_deduplicated':slot[4]+selected[4]}
    assert hashlib.sha256(PATH.read_bytes()).hexdigest()==EXPECTED
    (W/'network.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    for name,m in result['models'].items():
        i=m['VIN']['targets'].index('C11.1')
        print(name,'SLOT',m['slot'][0]['drop_mV_at_0p7A'],'SELECTED',m['selected']['drop_mV_at_0p7A'],
              'C11 transfer mOhm',m['VIN']['transfer_mOhm'][i],flush=True)

if __name__=='__main__':main()
