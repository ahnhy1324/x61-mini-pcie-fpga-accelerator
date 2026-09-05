"""Short, single-face SENSE-divider and CT routes for A3 U20/U21.

No live file is loaded or saved on import. prepare(board) adds only the
16 named local nets to the caller's in-memory PCB. Never routes Kelvin rail
inputs, output-stage logic, or power/GND here. Native DRC remains mandatory.
"""
from pathlib import Path
import heapq,json,math,sys
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/routing-deps'))
import numpy as np
from shapely.geometry import Point,LineString
from shapely import contains_xy
from route_card_support import Support,one_bend_paths,xy,pos,pad_layer

WIDTH=.125
CLEARANCE=.128

def _length(path):return sum(math.dist(a,z) for a,z in zip(path,path[1:]))

def _simplify(path):
    out=[]
    for q in path:
        if out and math.dist(q,out[-1])<1e-7:continue
        while len(out)>1:
            a,b=out[-2],out[-1];u=(b[0]-a[0],b[1]-a[1]);v=(q[0]-b[0],q[1]-b[1])
            if abs(u[0]*v[1]-u[1]*v[0])>1e-8 or u[0]*v[0]+u[1]*v[1]<0:break
            out.pop()
        out.append(q)
    return out

def _smooth(path,obstacle):
    """Remove grid stair steps only when the exact copper remains legal."""
    out=[path[0]];i=0
    while i<len(path)-1:
        found=None
        for j in range(len(path)-1,i,-1):
            budget=_length(path[i:j+1])+.000001
            for candidate in one_bend_paths(path[i],path[j]):
                if _length(candidate)<=budget and LineString(candidate).distance(obstacle)>=CLEARANCE+WIDTH/2:
                    found=(j,candidate);break
            if found:break
        if found is None:raise RuntimeError('Exact-clearance grid path lost during smoothing')
        i,candidate=found;out.extend(candidate[1:])
    return _simplify(out)

def _path(a,z,obstacle,step=.025):
    required=CLEARANCE+WIDTH/2
    for path in one_bend_paths(a,z):
        if LineString(path).distance(obstacle)>=required:return _simplify(path)
    # Search only the local rectangular group, never an unbounded board detour.
    left=min(a[0],z[0])-1.5;top=min(a[1],z[1])-1.5
    right=max(a[0],z[0])+1.5;bottom=max(a[1],z[1])+1.5
    xs=np.arange(left,right+step/2,step);ys=np.arange(top,bottom+step/2,step)
    xx,yy=np.meshgrid(xs,ys)
    # Half a grid diagonal of extra clearance makes endpoint-only search
    # conservative around polygon corners; exact copper is checked afterwards.
    blocked=contains_xy(obstacle.buffer(required+step*.71),xx,yy)
    h,w=blocked.shape
    def closest(q):
        ix=int(round((q[0]-left)/step));iy=int(round((q[1]-top)/step));options=[]
        for dy in range(-2,3):
            for dx in range(-2,3):
                x,y=ix+dx,iy+dy
                if 0<=x<w and 0<=y<h and not blocked[y,x]:
                    pt=(float(xs[x]),float(ys[y]));line=LineString([q,pt])
                    if line.distance(obstacle)>=required:options.append((math.dist(q,pt),(x,y)))
        return min(options)[1] if options else None
    start=closest(a);goal=closest(z)
    if start is None or goal is None:return None
    dist={start:0};parent={};queue=[(math.dist(start,goal),0,start)];visited=set()
    directions=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,math.sqrt(2)),(1,-1,math.sqrt(2)),(-1,1,math.sqrt(2)),(-1,-1,math.sqrt(2))]
    while queue:
        _,cost,q=heapq.heappop(queue)
        if q in visited:continue
        visited.add(q)
        if q==goal:
            seq=[goal]
            while seq[-1]!=start:seq.append(parent[seq[-1]])
            path=_simplify([a]+[(float(xs[x]),float(ys[y])) for x,y in reversed(seq)]+[z])
            return _smooth(path,obstacle) if LineString(path).distance(obstacle)>=required else None
        for dx,dy,length in directions:
            nxt=(q[0]+dx,q[1]+dy);x,y=nxt
            if not(0<=x<w and 0<=y<h) or blocked[y,x]:continue
            if dx and dy and (blocked[q[1],x] or blocked[y,q[0]]):continue
            new=cost+length
            if new<dist.get(nxt,math.inf):
                dist[nxt]=new;parent[nxt]=q
                heapq.heappush(queue,(new+math.dist(nxt,goal),new,nxt))
    return None

def prepare(board):
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    router=Support(board);report={'status':'LOCAL_SENSE_CT_PREROUTE','width_mm':WIDTH,'paths':[],'failed':[],'nets':[],'managed_pads':[]}
    for group in range(2):
        ic='U'+str(20+group)
        # The outermost divider is displaced farthest from its IC pin.
        # Reserve that escape before the inner, shorter parallel channels.
        for channel in (3,2,1,0):
            idx=group*4+channel;top='R'+str(100+idx*2);bottom='R'+str(101+idx*2);cap='C'+str(140+idx)
            sense_pin=str(10-channel if channel<3 else 7);ct_pin=str(5-channel)
            jobs=[('SENSE',[(top,'2'),(bottom,'1'),(ic,sense_pin)]),('CT',[(ic,ct_pin),(cap,'1')])]
            for kind,keys in jobs:
                net=pads[keys[0]].GetNetname();assert all(pads[k].GetNetname()==net for k in keys)
                assert all(pad_layer(pads[k])==p.B_Cu for k in keys),('Monitor face changed',keys)
                obs=router.obstacles(net)[p.B_Cu]
                if kind=='SENSE':
                    a,z=(xy(pads[k].GetPosition()) for k in keys[:2]);junction=((a[0]+z[0])/2,(a[1]+z[1])/2)
                    routes=[(a,junction),(junction,z),(xy(pads[keys[2]].GetPosition()),junction)]
                else:routes=[tuple(xy(pads[k].GetPosition()) for k in keys)]
                candidates=[_path(a,z,obs) for a,z in routes]
                if any(q is None for q in candidates):
                    report['failed'].append({'net':net,'kind':kind,'pads':keys,'reason':'No legal B.Cu path inside local search bounds'});continue
                # Atomic per net: no half-finished local divider if one leg fails.
                for path in candidates:
                    router.track_path(pads[keys[0]],path,WIDTH)
                    report['paths'].append({'net':net,'kind':kind,'layer':'B.Cu','width_mm':WIDTH,'points_mm':path,'length_mm':_length(path),'minimum_copper_clearance_mm':LineString(path).distance(obs)-WIDTH/2})
                report['nets'].append({'net':net,'kind':kind,'pads':keys,'total_length_mm':sum(_length(q) for q in candidates),'via_count':0})
                report['managed_pads'].extend(keys)
    return report

def audit(board,report):
    """Check local net membership, same-face copper and native continuity."""
    board.BuildConnectivity();connectivity=board.GetConnectivity()
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    rows=[]
    for record in report['nets']:
        net=record['net'];expected={tuple(q) for q in record['pads']};actual={q for q,d in pads.items() if d.GetNetname()==net}
        tracks=[t for t in board.GetTracks() if t.GetNetname()==net]
        face=all(not isinstance(t,p.PCB_VIA) and t.GetLayer()==p.B_Cu for t in tracks)
        seed=next(iter(expected));pending=list(connectivity.GetConnectedTracks(pads[seed]));seen=set();reached={seed}
        while pending:
            t=pending.pop();uuid=t.m_Uuid.AsString()
            if uuid in seen or t.GetNetname()!=net:continue
            seen.add(uuid);pending.extend(connectivity.GetConnectedTracks(t))
            for d in connectivity.GetConnectedPads(t):
                key=(d.GetParentFootprint().GetReference(),d.GetNumber())
                if key in expected:reached.add(key);pending.extend(connectivity.GetConnectedTracks(d))
        connected=reached==expected
        rows.append({'net':net,'membership_pass':actual==expected,'single_B_Cu_face_pass':face,'native_pad_connectivity_pass':connected,'connected_pad_members':sorted(reached),'pass':actual==expected and face and connected})
    return {'pass':not report['failed'] and len(rows)==16 and all(q['pass'] for q in rows),'nets':rows,'requires_native_DRC':True}
