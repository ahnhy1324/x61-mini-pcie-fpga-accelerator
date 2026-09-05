"""B1 bench routing, KiCad 9 Python. Deterministic planned high-speed paths.

Never runs the obsolete B0 bootstrap. Preserves footprints/models/pin assignments.
Routing is electrically unqualified until the recorded DRC/SI checks are complete.
"""
from pathlib import Path
import argparse, collections, hashlib, json, math, re, subprocess, sys, heapq
import pcbnew as pcb

ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/'hardware/pcie_interface_bench'; BUILD=ROOT/'build/bench-routing';BUILD.mkdir(exist_ok=True,parents=True)
BOARD=CAD/'pcie_interface_bench.kicad_pcb'; PROJECT=BOARD.with_suffix('.kicad_pro')
CLI=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
sys.path.insert(0,str(ROOT/'build/routing-deps'))

def mm(v):return pcb.ToMM(v)
def pos(xy):return pcb.VECTOR2I(pcb.FromMM(xy[0]),pcb.FromMM(xy[1]))
def xy(p):return (mm(p.x),mm(p.y))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def extract(text,start):
    depth=0;quote=False;esc=False
    for i in range(start,len(text)):
        c=text[i]
        if quote:
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':quote=False
        elif c=='"':quote=True
        elif c=='(':depth+=1
        elif c==')':
            depth-=1
            if not depth:return text[start:i+1]
    raise ValueError('Unbalanced S-expression')

def stackup(text):
    if '(stackup' in text:
        start=text.index('(stackup');text=text[:start]+text[start+len(extract(text,start)):]
    s='''(stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.0152) (epsilon_r 3.8) )
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) )
      (layer "In1.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 2" (type "core") (thickness 1.265) (material "FR4") (epsilon_r 4.42) )
      (layer "In2.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 3" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1) )
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.0152) (epsilon_r 3.8) )
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG") (dielectric_constraints yes))'''
    return text.replace('(setup','(setup\n'+s,1)

def norm(v):
    d=math.hypot(*v);return(v[0]/d,v[1]/d)
def offset(points,d):
    """Parallel mitered centerline, with explicit 45 degree corner chamfers."""
    normals=[]
    for a,b in zip(points,points[1:]):
        t=norm((b[0]-a[0],b[1]-a[1]));normals.append((-t[1],t[0]))
    out=[]
    for i,q in enumerate(points):
        if i==0:n=normals[0];out.append((q[0]+d*n[0],q[1]+d*n[1]))
        elif i==len(points)-1:n=normals[-1];out.append((q[0]+d*n[0],q[1]+d*n[1]))
        else:
            n,m=normals[i-1],normals[i];den=1+n[0]*m[0]+n[1]*m[1]
            assert abs(den)>1e-9
            out.append((q[0]+d*(n[0]+m[0])/den,q[1]+d*(n[1]+m[1])/den))
    return out

def chamfer(points,r=.8):
    out=[points[0]]
    for a,q,z in zip(points,points[1:],points[2:]):
        u=norm((a[0]-q[0],a[1]-q[1]));v=norm((z[0]-q[0],z[1]-q[1]));c=min(r,math.dist(a,q)/3,math.dist(q,z)/3)
        out.extend([(q[0]+u[0]*c,q[1]+u[1]*c),(q[0]+v[0]*c,q[1]+v[1]*c)])
    out.append(points[-1]);return out

class Router:
    def __init__(self,b):
        self.b=b;self.fps={f.GetReference():f for f in b.GetFootprints()};self.pairs=[];self.kelvin={};self.kelvin_pads=set()
        self.pads={(f.GetReference(),p.GetNumber()):p for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()}
        self.nets={p.GetNetname().rsplit('/',1)[-1]:p.GetNet() for p in b.GetPads() if p.GetNetname()}
    def pad(self,r,p):return self.pads[r,str(p)]
    def track(self,net,points,layer,width=.2):
        for a,z in zip(points,points[1:]):
            if math.dist(a,z)<1e-6:continue
            t=pcb.PCB_TRACK(self.b);t.SetStart(pos(a));t.SetEnd(pos(z));t.SetWidth(pcb.FromMM(width));t.SetLayer(layer);t.SetNet(self.nets[net]);self.b.Add(t)
    def via(self,net,q):
        for old in self.b.GetTracks():
            if isinstance(old,pcb.PCB_VIA) and old.GetNetname().rsplit('/',1)[-1]==net and math.dist(xy(old.GetPosition()),q)<.001:return
        v=pcb.PCB_VIA(self.b);v.SetPosition(pos(q));v.SetWidth(pcb.FromMM(.55));v.SetDrill(pcb.FromMM(.3));v.SetViaType(pcb.VIATYPE_THROUGH);v.SetLayerPair(pcb.F_Cu,pcb.B_Cu);v.SetNet(self.nets[net]);self.b.Add(v)
    def pair(self,name,source,target,center,layer,p_side,width=.143,gap=.15,source_vias=None,target_vias=None):
        paths={};ends={};points=chamfer(center)
        for pol,sign in [('P',p_side),('N',-p_side)]:
            net=name+'_'+pol;src=xy(self.pad(*source[pol]).GetPosition());dst=xy(self.pad(*target[pol]).GetPosition())
            q=offset(points,sign*(width+gap)/2)
            if source_vias:
                via=source_vias[pol];self.track(net,[src,via],pcb.F_Cu,width);self.via(net,via);q=[via]+q
            else:q=[src]+q
            if target_vias:
                via=target_vias[pol];q=q+[via];self.via(net,via);self.track(net,[via,dst],pcb.F_Cu,width)
            else:
                if target[pol][0]=='JC1':
                    direction=1 if center[-1][1]>center[-2][1] else -1
                    q=q+[(dst[0],center[-1][1]+direction*.4),dst]
                else:q=q+[dst]
            self.track(net,q,layer,width);paths[pol]=q;ends[pol]=(src,dst)
        self.pairs.append({'name':name,'layer':self.b.GetLayerName(layer),'width_mm':width,'gap_mm':gap,'planned_centerline_mm':points,'paths_mm':paths,'endpoints_mm':ends,'source_vias':source_vias,'target_vias':target_vias})

def high_speed(r):
    r.pair('M_CLK',{'P':('JH1',4),'N':('JH1',5)},{'P':('JM1',13),'N':('JM1',11)},
           [(80,152.2),(80,156),(68.7,156),(68.7,140),(74.6,140),(74.6,137.6)],pcb.F_Cu,1,.125,.20)
    r.pair('M_HOST_TX',{'P':('JH1',10),'N':('JH1',11)},{'P':('JM1',33),'N':('JM1',31)},
           [(83,152.2),(83,156),(96,156),(96,140),(85.8,140),(85.8,137.6)],pcb.F_Cu,1,.125,.20)
    r.pair('M_HOST_RX',{'P':('JH1',7),'N':('JH1',8)},{'P':('JM1',25),'N':('JM1',23)},
           [(81.5,154),(81.5,158),(92,158),(92,140.4),(82.6,140.4),(82.6,139)],pcb.B_Cu,1,.125,.20,
           source_vias={'P':(81.1,153.3),'N':(81.9,153.3)},target_vias={'P':(83,138.1),'N':(82.2,138.1)})
    r.pair('C_HOST_RX',{'P':('JH2',7),'N':('JH2',8)},{'P':('JC1','A16'),'N':('JC1','A17')},
           [(173.5,152.2),(173.5,156),(190,156),(190,145),(177.5,145),(177.5,142)],pcb.F_Cu,1)
    r.pair('C_CLK',{'P':('JH2',4),'N':('JH2',5)},{'P':('JC1','A13'),'N':('JC1','A14')},
           [(172,154),(172,157),(166,157),(166,144),(180.5,144),(180.5,142)],pcb.B_Cu,1,.125,.20,
           source_vias={'P':(171.6,153.3),'N':(172.4,153.3)})
    r.pair('M_USB',{'P':('JU1',3),'N':('JU1',2)},{'P':('JM1',38),'N':('JM1',36)},
           [(103,113.81),(87.8,113.81),(87.8,126.5)],pcb.F_Cu,-1)
    r.pair('C_HOST_TX',{'P':('JH2',10),'N':('JH2',11)},{'P':('JC1','B14'),'N':('JC1','B15')},
           [(175,148.2),(175,145),(200,145),(200,129),(179.5,129),(179.5,131.9)],pcb.B_Cu,-1,
           source_vias={'P':(174.6,149),'N':(175.4,149)})

def tune_pairs(r):
    """One explicit 45-degree skew-compensation trapezoid on an open vertical leg.
    This is continuous copper, not a stub. It remains an SI review item.
    """
    from shapely.geometry import LineString,Point
    from shapely import union_all
    for pair in r.pairs:
        name=pair['name'];tracks={p:[t for t in r.b.GetTracks() if not isinstance(t,pcb.PCB_VIA) and t.GetNetname().rsplit('/',1)[-1]==name+'_'+p] for p in ('P','N')}
        lengths={p:sum(mm(t.GetLength()) for t in ts) for p,ts in tracks.items()}
        short=min(lengths,key=lengths.get);other='N' if short=='P' else 'P';delta=lengths[other]-lengths[short]
        if delta<.01:continue
        amplitude=delta/(2*(math.sqrt(2)-1));span=2*amplitude+.6
        candidates=[t for t in tracks[short] if abs(t.GetStart().x-t.GetEnd().x)<10 and mm(t.GetLength())>span+2]
        t=max(candidates,key=lambda t:t.GetLength());a=xy(t.GetStart());z=xy(t.GetEnd());u=norm((z[0]-a[0],z[1]-a[1]));n=(-u[1],u[0]);mid=((a[0]+z[0])/2,(a[1]+z[1])/2)
        mate=union_all([LineString([xy(v.GetStart()),xy(v.GetEnd())]) for v in tracks[other] if v.GetLayer()==t.GetLayer()])
        from shapely.ops import nearest_points
        near=nearest_points(Point(*mid),mate)[1];away=(mid[0]-near.x,mid[1]-near.y)
        if n[0]*away[0]+n[1]*away[1]<0:n=(-n[0],-n[1])
        q0=(mid[0]-span/2*u[0],mid[1]-span/2*u[1]);q1=(q0[0]+amplitude*(u[0]+n[0]),q0[1]+amplitude*(u[1]+n[1]));q2=(q1[0]+.6*u[0],q1[1]+.6*u[1]);q3=(q2[0]+amplitude*(u[0]-n[0]),q2[1]+amplitude*(u[1]-n[1]));points=[a,q0,q1,q2,q3,z]
        layer=t.GetLayer();width=mm(t.GetWidth());r.b.Remove(t);t.thisown=False;r.track(name+'_'+short,points,layer,width)
        pair['skew_tuning']={'polarity':short,'added_length_mm':delta,'amplitude_mm':amplitude,'points_mm':points,'untuned_lengths_mm':lengths}

def configure_project():
    j=json.loads(PROJECT.read_text());defaults=j['net_settings']['classes'][0]
    classes=[defaults]
    for name,width,gap,clearance in [('PCIE90',.143,.15,.2),('PCIE100',.125,.20,.2),('REFCLK100',.125,.20,.2),('POWER',.8,.2,.25)]:
        c=dict(defaults);c.update(name=name,track_width=width,diff_pair_width=width,diff_pair_gap=gap,clearance=clearance,via_diameter=.55,via_drill=.3);classes.append(c)
    j['net_settings']['classes']=classes;j['net_settings']['netclass_patterns']=[{'netclass':'PCIE100','pattern':'*M_HOST_*'},{'netclass':'PCIE90','pattern':'*C_HOST_*'},{'netclass':'PCIE90','pattern':'*USB_*'},{'netclass':'REFCLK100','pattern':'*_CLK_[PN]'},{'netclass':'POWER','pattern':'*3V3*'},{'netclass':'POWER','pattern':'*1V5*'},{'netclass':'POWER','pattern':'*12V*'},{'netclass':'POWER','pattern':'*AUX*'}]
    rules=j['board']['design_settings']['rules'];rules.update(min_clearance=.125,min_track_width=.125,min_silk_clearance=.15,min_via_diameter=.55,min_via_annular_width=.125,min_through_hole_diameter=.3)
    j['text_variables']['DESIGN_STATUS']='B1_ROUTED_ENGINEERING_REVIEW_SI_UNQUALIFIED'
    PROJECT.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
    dru='''(version 1)
(rule "Intentional differential pair gap" (condition "AB.isCoupledDiffPair()") (constraint clearance (min 0.145mm)))
(rule "PCIe length and skew target" (condition "A.inDiffPair('*HOST*')")
 (constraint length (max 100mm)) (constraint skew (max 0.127mm) (within_diff_pairs)))
(rule "USB differential skew target" (condition "A.inDiffPair('*USB*')")
 (constraint length (max 100mm)) (constraint skew (max 0.127mm) (within_diff_pairs)))
(rule "Reference clock skew target" (condition "A.inDiffPair('*CLK*')")
 (constraint length (max 100mm)) (constraint skew (max 0.127mm) (within_diff_pairs)))
'''
    BOARD.with_suffix('.kicad_dru').write_text(dru,encoding='utf-8')

def pad_geometry(p):
    from shapely.geometry import box,Point
    bb=p.GetBoundingBox()
    if p.GetShape()==pcb.PAD_SHAPE_CIRCLE:
        return Point(*xy(p.GetPosition())).buffer(mm(p.GetSize().x)/2,quad_segs=12)
    return box(mm(bb.GetX()),mm(bb.GetY()),mm(bb.GetRight()),mm(bb.GetBottom()))

def obstacles(r,net,clearance=.2):
    from shapely.geometry import LineString,Point
    obs={pcb.F_Cu:[],pcb.B_Cu:[]}
    for p in r.b.GetPads():
        if p.GetNetname().rsplit('/',1)[-1]==net:continue
        g=pad_geometry(p)
        for layer in obs:
            if p.IsOnLayer(layer) or p.GetAttribute()==pcb.PAD_ATTRIB_NPTH:obs[layer].append(g)
    for t in r.b.GetTracks():
        if t.GetNetname().rsplit('/',1)[-1]==net:continue
        if isinstance(t,pcb.PCB_VIA):
            g=Point(*xy(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu))/2,quad_segs=10)
            for layer in obs:obs[layer].append(g)
        else:obs[t.GetLayer()].append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(mm(t.GetWidth())/2,quad_segs=8))
    # Kelvin sense conductors must not become a parallel load-current path.
    for t in r.b.GetTracks():
        k=t.m_Uuid.AsString()
        if k in r.kelvin and t.GetNetname().rsplit('/',1)[-1]==net:
            shunt=r.kelvin[k]
            shape=LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(mm(t.GetWidth())/2).difference(pad_geometry(shunt))
            if not shape.is_empty:obs[t.GetLayer()].append(shape)
    for ref in r.kelvin_pads:
        p=r.pad(ref,'1')
        if p.GetNetname().rsplit('/',1)[-1]==net:obs[pcb.F_Cu].append(pad_geometry(p))
    return obs

def ground(r):
    from shapely.geometry import Point,LineString,box
    from shapely import union_all
    obs=obstacles(r,'GND');merged={k:union_all(v) for k,v in obs.items()};edge=box(60.6,60.6,209.4,167.4)
    pad_area=union_all([pad_geometry(p) for p in r.b.GetPads()])
    failed=[];added=0
    for pad in r.b.GetPads():
        if pad.GetNetname()!='GND' or pad.HasDrilledHole():continue
        q=xy(pad.GetPosition());found=False
        for distance in [.8,1.1,1.5,2.0,2.5,3.0]:
            for i in range(16):
                angle=math.pi*i/8;c=(q[0]+distance*math.cos(angle),q[1]+distance*math.sin(angle))
                disk=Point(*c).buffer(.275+.205);lead=LineString([q,c]).buffer(.125+.205) if q!=c else Point(*q).buffer(.125+.205)
                if edge.covers(disk) and not Point(*c).buffer(.275+.15).intersects(pad_area) and not any(disk.intersects(v) for v in merged.values()) and not lead.intersects(merged[pad.GetLayer()]):
                    r.via('GND',c);r.track('GND',[q,c],pad.GetLayer(),.25);added+=1;found=True;break
            if found:break
        if not found:failed.append((pad.GetParentFootprint().GetReference(),pad.GetNumber(),q))
    stitches=[]
    ground_centers=[xy(t.GetPosition()) for t in r.b.GetTracks() if isinstance(t,pcb.PCB_VIA) and t.GetNetname()=='GND']
    for pair in r.pairs:
        for field in ('source_vias','target_vias'):
            vv=pair[field]
            if not vv:continue
            cx=sum(v[0] for v in vv.values())/2;cy=sum(v[1] for v in vv.values())/2
            for d in [1.0,1.3,1.6]:
                accepted=[]
                for dx,dy in [(d*math.cos(math.pi*i/8),d*math.sin(math.pi*i/8)) for i in range(16)]:
                    q=(cx+dx,cy+dy);disk=Point(*q).buffer(.275+.205)
                    if not any(disk.intersects(v) for v in merged.values()) and not Point(*q).buffer(.275+.15).intersects(pad_area) and all(math.dist(q,g)>=.56 for g in ground_centers):accepted.append(q)
                if len(accepted)>=1:
                    for q in accepted:
                        if all(math.dist(q,g)>=.56 for g in ground_centers):r.via('GND',q);stitches.append(q);ground_centers.append(q)
                        if sum(math.dist(q2,(cx,cy))<1.7 for q2 in stitches)>=2:break
                    break
    remaining=[]
    for ref,pin,q in failed:
        layer=r.pad(ref,pin).GetLayer();found=False
        choices=sorted([xy(v.GetPosition()) for v in r.b.GetTracks() if isinstance(v,pcb.PCB_VIA) and v.GetNetname()=='GND'],key=lambda p:math.dist(p,q))
        for g in choices[:8]:
            if math.dist(q,g)>4:continue
            for corner in [(q[0],g[1]),(g[0],q[1])]:
                path=[q,corner,g]
                if not LineString(path).buffer(.1+.205).intersects(merged[layer]):r.track('GND',path,layer,.2);found=True;break
            if found:break
        if not found:remaining.append((ref,pin,q))
    failed=remaining
    return {'smd_ground_vias':added,'ground_escape_failures':failed,'transition_stitch_vias':stitches}

def route_low_speed(r):
    """Obstacle-aware candidate routing; all results remain subject to actual KiCad DRC.
    PCIe and REFCLK are excluded and always retain explicit paired paths above.
    """
    import numpy as np
    from shapely import contains_xy
    from shapely.geometry import LineString,Point
    step=.2;nx=751;ny=541;origin=(60.,60.)
    def cell(q):return(int(round((q[0]-60)/step)),int(round((q[1]-60)/step)))
    def point(q):return(60+q[0]*step,60+q[1]*step)
    def raster(obs,radius):
        arr=np.zeros((2,nx,ny),dtype=bool)
        arr[:,:3,:]=True;arr[:,-3:,:]=True;arr[:,:,:3]=True;arr[:,:,-3:]=True
        for li,layer in enumerate((pcb.F_Cu,pcb.B_Cu)):
            for shape in obs[layer]:
                g=shape.buffer(radius,quad_segs=6);a,b,c,d=g.bounds
                x0=max(0,int((a-60)/step)-1);x1=min(nx,int((c-60)/step)+2)
                y0=max(0,int((b-60)/step)-1);y1=min(ny,int((d-60)/step)+2)
                if x0>=x1 or y0>=y1:continue
                xs=60+np.arange(x0,x1)[:,None]*step;ys=60+np.arange(y0,y1)[None,:]*step
                arr[li,x0:x1,y0:y1]|=contains_xy(g,xs,ys)
        return arr
    grouped=collections.defaultdict(list)
    for p in r.b.GetPads():
        n=p.GetNetname().rsplit('/',1)[-1]
        if not n or n=='GND' or n.startswith('unconnected') or 'HOST_TX' in n or 'HOST_RX' in n or n.endswith(('_CLK_P','_CLK_N','USB_P','USB_N')):continue
        if p.GetParentFootprint().GetReference() not in r.kelvin_pads:grouped[n].append(p)
    # Power first, then control. USB is explicitly only a routing candidate.
    order=sorted(grouped,key=lambda n:(not any(x in n for x in ('3V3','1V5','12V','AUX')),n))
    failures=[];routes=[];pad_via_cache={}
    moves=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,math.sqrt(2)),(1,-1,math.sqrt(2)),(-1,1,math.sqrt(2)),(-1,-1,math.sqrt(2))]
    for net in order:
        pads=grouped[net]
        if len(pads)<2:continue
        is_power=any(x in net for x in ('3V3','1V5','12V','AUX'))
        width=.5 if is_power else .2
        step=.2 if is_power else .25;nx=round(150/step)+1;ny=round(108/step)+1
        if step not in pad_via_cache:
            ps=[pad_geometry(p) for p in r.b.GetPads()];pad_via_cache[step]=raster({pcb.F_Cu:ps,pcb.B_Cu:ps},.275+.15).any(axis=0)
        obs=obstacles(r,net);blocked=raster(obs,.205+width/2);via_blocked=raster(obs,.205+.275).any(axis=0)|pad_via_cache[step]
        connected=[pads[0]];todo=pads[1:]
        while todo:
            a,z=min(((a,z) for a in connected for z in todo),key=lambda az:math.dist(xy(az[0].GetPosition()),xy(az[1].GetPosition())))
            src=cell(xy(a.GetPosition()));dst=cell(xy(z.GetPosition()));sl=[0,1] if a.HasDrilledHole() else [0 if a.GetLayer()==pcb.F_Cu else 1];tl=[0,1] if z.HasDrilledHole() else [0 if z.GetLayer()==pcb.F_Cu else 1]
            live_vias=[t for t in r.b.GetTracks() if isinstance(t,pcb.PCB_VIA)]
            via_keepout=raster({pcb.F_Cu:[Point(*xy(t.GetPosition())) for t in live_vias],pcb.B_Cu:[]},.56).any(axis=0)
            active_via_blocked=via_blocked|via_keepout
            for t in live_vias:
                if t.GetNetname().rsplit('/',1)[-1]==net:
                    v=cell(xy(t.GetPosition()))
                    if math.dist(point(v),xy(t.GetPosition()))<.001:active_via_blocked[v]=False
            starts=[(l,*src) for l in sl if not blocked[l,*src]];ends={(l,*dst) for l in tl if not blocked[l,*dst]}
            def h(s):return math.hypot(s[1]-dst[0],s[2]-dst[1])
            heap=[];cost={};parent={}
            for s in starts:cost[s]=0;heapq.heappush(heap,(h(s),0,s))
            final=None;visited=0
            while heap and visited<220000:
                _,g,s=heapq.heappop(heap)
                if g!=cost.get(s):continue
                if s in ends:final=s;break
                visited+=1;l,x,y=s
                for dx,dy,w in moves:
                    xx=x+dx;yy=y+dy
                    if not(0<=xx<nx and 0<=yy<ny) or blocked[l,xx,yy]:continue
                    if dx and dy and (blocked[l,x+dx,y] or blocked[l,x,y+dy]):continue
                    q=(l,xx,yy);ng=g+w
                    if ng<cost.get(q,math.inf):cost[q]=ng;parent[q]=s;heapq.heappush(heap,(ng+h(q),ng,q))
                if not active_via_blocked[x,y]:
                    q=(1-l,x,y);ng=g+28
                    if ng<cost.get(q,math.inf):cost[q]=ng;parent[q]=s;heapq.heappush(heap,(ng+h(q),ng,q))
            if final is None:
                failures.append({'net':net,'source':a.GetParentFootprint().GetReference()+'.'+a.GetNumber(),'target':z.GetParentFootprint().GetReference()+'.'+z.GetNumber(),'visited':visited,'source_clear':bool(starts),'target_clear':bool(ends)})
            else:
                path=[final]
                while path[-1] in parent:path.append(parent[path[-1]])
                path.reverse();layer=path[0][0];points=[xy(a.GetPosition()),point(path[0][1:])];lastdir=None
                for prev,nxt in zip(path,path[1:]):
                    if prev[0]!=nxt[0]:
                        points.append(point(prev[1:]));r.track(net,points,(pcb.F_Cu,pcb.B_Cu)[layer],width);r.via(net,point(prev[1:]));points=[point(prev[1:])];layer=nxt[0];lastdir=None
                    else:
                        d=(nxt[1]-prev[1],nxt[2]-prev[2])
                        if lastdir is not None and d!=lastdir:points.append(point(prev[1:]))
                        lastdir=d
                points.extend([point(final[1:]),xy(z.GetPosition())]);r.track(net,points,(pcb.F_Cu,pcb.B_Cu)[layer],width)
                routes.append({'net':net,'width_mm':width,'source':a.GetParentFootprint().GetReference()+'.'+a.GetNumber(),'target':z.GetParentFootprint().GetReference()+'.'+z.GetNumber(),'estimated_route_cost_mm':cost[final]*step})
            connected.append(z);todo.remove(z)
        if is_power:widen_power(r,net)
        print('Low-speed net',net,'remaining failures',len(failures),flush=True)
    return {'candidate_routes':routes,'failures':failures,'grid_mm':{'power':.2,'low_speed':.25},'high_speed_autorouted':False}

def widen_power(r,net):
    """Widen DC copper in free area, retaining narrow connector escapes.
    Checks full segment copper against other nets before each enlargement.
    """
    from shapely.geometry import LineString
    from shapely import union_all
    other={layer:union_all(shapes) for layer,shapes in obstacles(r,net).items()}
    for t in list(r.b.GetTracks()):
        if isinstance(t,pcb.PCB_VIA) or t.GetNetname().rsplit('/',1)[-1]!=net or t.m_Uuid.AsString() in r.kelvin:continue
        a=xy(t.GetStart());z=xy(t.GetEnd());n=max(1,math.ceil(math.dist(a,z)/1.0));layer=t.GetLayer();old=mm(t.GetWidth())
        r.b.Remove(t);t.thisown=False
        for i in range(n):
            q=(a[0]+(z[0]-a[0])*i/n,a[1]+(z[1]-a[1])*i/n);v=(a[0]+(z[0]-a[0])*(i+1)/n,a[1]+(z[1]-a[1])*(i+1)/n)
            available=2*(LineString([q,v]).distance(other[layer])-.255)
            width=max([old]+[w for w in [.6,.8,1.0,1.2,1.5,2.0,2.5] if w<=available])
            r.track(net,[q,v],layer,width)

def kelvin_routes(r):
    for shunt,lo,hi in [('R7','TP8','TP9'),('R8','TP10','TP11'),('R9','TP12','TP13'),('R10','TP14','TP15'),('R11','TP16','TP17')]:
        for pin,tp in [('1',lo),('2',hi)]:
            p=r.pad(shunt,pin);a=xy(p.GetPosition());z=xy(r.pad(tp,'1').GetPosition());n=p.GetNetname().rsplit('/',1)[-1]
            before={t.m_Uuid.AsString() for t in r.b.GetTracks()}
            r.track(n,[a,(a[0],92.5),z],pcb.F_Cu,.2)
            for t in r.b.GetTracks():
                if t.m_Uuid.AsString() not in before:r.kelvin[t.m_Uuid.AsString()]=p
            r.kelvin_pads.add(tp)

def configure_shunts(r,save_library=True):
    # Vishay30122p2 WSLP1206 6-50mOhm recommended land a1.65,b1.93,l1.80mm.
    # Existing stock1206 model is package representation; exactland is library-owned.
    source='C:/Program Files/KiCad/9.0/share/kicad/footprints/Resistor_SMD.pretty'
    f=pcb.FootprintLoad(source,'R_1206_3216Metric')
    f.SetFPID(pcb.LIB_ID('bench','R_Vishay_WSLP1206_10mOhm'));f.SetLibDescription('Vishay30122p2 WSLP1206 6-50mOhm; a1.65 b1.93 l1.80 mm; https://www.vishay.com/docs/30122/wslp.pdf')
    for p in f.Pads():p.SetPosition(pos((-1.725 if p.GetNumber()=='1' else 1.725,0)));p.SetSize(pos((1.65,1.93)))
    for g in list(f.GraphicalItems()):
        if g.GetLayer()==pcb.F_CrtYd:f.Remove(g);g.thisown=False
    for a,z in zip([(-2.8,-1.22),(2.8,-1.22),(2.8,1.22),(-2.8,1.22)],[ (2.8,-1.22),(2.8,1.22),(-2.8,1.22),(-2.8,-1.22)]):
        g=pcb.PCB_SHAPE();g.SetShape(pcb.SHAPE_T_SEGMENT);g.SetLayer(pcb.F_CrtYd);g.SetWidth(pcb.FromMM(.05));g.SetStart(pos(a));g.SetEnd(pos(z));f.Add(g)
    if save_library:
        pcb.FootprintSave(str(CAD/'bench.pretty'),f)
        library_file=CAD/'bench.pretty/R_Vishay_WSLP1206_10mOhm.kicad_mod'
        library_file.write_text(library_file.read_text(encoding='utf-8'),encoding='utf-8',newline='\n')
    for ref in ['R7','R8','R9','R10','R11']:
        fp=r.fps[ref];x,y=xy(fp.GetPosition());fp.SetFPID(pcb.LIB_ID('bench','R_Vishay_WSLP1206_10mOhm'));fp.SetValue('0.01 1% 1W')
        assert fp.GetOrientationDegrees()==0
        for p in fp.Pads():p.SetPosition(pos((x+(-1.725 if p.GetNumber()=='1' else 1.725),y)));p.SetSize(pos((1.65,1.93)))
        for g in list(fp.GraphicalItems()):
            if g.GetLayer()==pcb.F_CrtYd:fp.Remove(g);g.thisown=False
        for src in f.GraphicalItems():
            if src.GetLayer()==pcb.F_CrtYd:
                g=src.Duplicate();g.SetStart(pos((x+xy(src.GetStart())[0],y+xy(src.GetStart())[1])));g.SetEnd(pos((x+xy(src.GetEnd())[0],y+xy(src.GetEnd())[1])));fp.Add(g)

def verify_jlc_impedance():
    """Use the public SI9000-backed calculator protocol delivered by JLC's own JS.
    Only public geometry/stackup numbers and ephemeral correlation UUIDs are sent.
    """
    from urllib.request import Request,urlopen
    from datetime import datetime,timezone
    import uuid,websocket
    out=CAD/'jlc-primary-sources';out.mkdir(exist_ok=True)
    for label,width,gap in [('data90_143_150',.143,.150),('data100_125_200',.125,.200)]:
        identifier=str(uuid.uuid4());socket=websocket.create_connection('wss://tools.jlc.com/jlcTools/webSocket/'+identifier,timeout=30,origin='https://jlcpcb.com')
        parameters={'dCalculateMode':3,'H1':.0994/.0254,'Er1':4.1,'W1':width/.0254,'W2':round(width/.0254-.5,2),'S1':gap/.0254,'T1':1.6,'C1':1.,'C2':.6,'C3':1.,'CEr':3.8,'isLinkComputingMode':False,'W2LinkW1Incr':.5,'ZoTol':.5}
        payload={'accessId':str(uuid.uuid4()),'impedance_calc_mark':'DiffEdgeCoupledCoatedMicrostrip1B','paramMd5':hashlib.md5(json.dumps(parameters,separators=(',',':')).encode()).hexdigest(),'impedance_calc_arg':parameters,'uuid':identifier}
        request=Request('https://jlcpcb.com/api/jlcTools/impedance/calc',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Origin':'https://jlcpcb.com','Referer':'https://jlcpcb.com/pcb-impedance-calculator'})
        try:ack=json.loads(urlopen(request,timeout=30).read());response=json.loads(socket.recv())
        finally:socket.close()
        assert ack.get('result')=='success' and response['impedance_calc_status']==0 and response['impedance_calc_result']['dResultValid']==1
        record={'source':'https://jlcpcb.com/pcb-impedance-calculator','retrieved_utc':datetime.now(timezone.utc).isoformat(),'width_mm':width,'gap_mm':gap,'request':payload,'ack':ack,'response':response}
        (out/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
        print(label,response['impedance_calc_result']['dImpedance'])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--dry-run',action='store_true');parser.add_argument('--verify-impedance',action='store_true');args=parser.parse_args()
    if args.verify_impedance:verify_jlc_impedance();return
    stamps=json.loads((CAD/'generated-sha256.json').read_text());assert sha(BOARD)==stamps[BOARD.name],'Unrecorded PCB edits: inspect before regeneration'
    if not args.dry_run:configure_project()
    b=pcb.LoadBoard(str(BOARD));r=Router(b)
    # B0.1 contained no routed copper. Subsequent script outputs are hash protected.
    for t in list(b.GetTracks()):
        b.Remove(t);t.thisown=False
    configure_shunts(r,not args.dry_run)
    high_speed(r)
    tune_pairs(r)
    r.track('M_PERST_N',[(81.8,127.9),(81.8,125.5)],pcb.F_Cu,.2)
    kelvin_routes(r)
    # Keep control-pin escape available through the connector fanout region.
    r.track('C_PWR_EN',[(176.25,151.15),(176.25,154.5)],pcb.F_Cu,.2)
    grounds=ground(r)
    lows=route_low_speed(r)
    # The reset escape reserved a clear corridor while routing other nets.
    # Remove that temporary reservation: actual A* tracks already connect all reset pads.
    for t in list(b.GetTracks()):
        if not isinstance(t,pcb.PCB_VIA) and t.GetNetname().endswith('/M_PERST_N') and xy(t.GetStart())==(81.8,127.9) and xy(t.GetEnd())==(81.8,125.5):
            b.Remove(t);t.thisown=False
    for t in list(b.GetTracks()):
        if not isinstance(t,pcb.PCB_VIA) and t.GetNetname().endswith('/C_PWR_EN') and xy(t.GetStart())==(176.25,151.15) and xy(t.GetEnd())==(176.25,154.5):
            b.Remove(t);t.thisown=False
    b.BuildConnectivity();pcb.ZONE_FILLER(b).Fill(b.Zones())
    b.GetTitleBlock().SetRevision('B1 routing');pcb.SaveBoard(str(BUILD/'candidate.kicad_pcb'),b)
    # Give existing caption the 0.15mm silk clearance now explicitly required.
    for drawing in b.GetDrawings():
        if isinstance(drawing,pcb.PCB_TEXT) and 'LOW POWER COLD BOOT' in drawing.GetText():
            drawing.SetPosition(pos((155,110.5)));drawing.SetText('B1: LOW POWER COLD BOOT TEST ONLY')
        if isinstance(drawing,pcb.PCB_TEXT) and 'PCIe INTERFACE BENCH' in drawing.GetText():drawing.SetText('PCIe INTERFACE BENCH B1')
    pcb.SaveBoard(str(BUILD/'candidate.kicad_pcb'),b)
    candidate=re.sub(r'(?m)[ \t]+$','',stackup((BUILD/'candidate.kicad_pcb').read_text()))
    (BUILD/'candidate.kicad_pcb').write_text(candidate,encoding='utf-8',newline='\n')
    (BUILD/'planned-pairs.json').write_text(json.dumps(r.pairs,indent=2)+'\n')
    (BUILD/'routing-progress.json').write_text(json.dumps({'ground':grounds,'low_speed':lows},indent=2)+'\n')
    if not args.dry_run:
        BOARD.write_text(candidate,encoding='utf-8',newline='\n');configure_project()
        for path in [BOARD,PROJECT,BOARD.with_suffix('.kicad_dru')]:stamps[path.name]=sha(path)
        stamps['bench.pretty/R_Vishay_WSLP1206_10mOhm.kicad_mod']=sha(CAD/'bench.pretty/R_Vishay_WSLP1206_10mOhm.kicad_mod')
        (CAD/'generated-sha256.json').write_text(json.dumps(stamps,indent=2)+'\n')
    print('Planned paired paths',len(r.pairs),'track items',len(b.GetTracks()))

if __name__=='__main__':main()



