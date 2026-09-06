"""Deterministic A3 PCIe/REFCLK candidate. Never writes the live PCB.

Use apply(board) from the final routing pipeline. Standalone use copies the
current PCB to build/card-highspeed/candidate.kicad_pcb and records checks.
Controlled-impedance launch/crossover regions remain engineering SI review.
"""
from pathlib import Path
import argparse, collections, hashlib, json, math, shutil, subprocess, sys
import pcbnew as pcb
from card_stack_profiles import card_profile

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/card-highspeed'
SOURCE=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb'
CLI=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
sys.path.insert(0,str(ROOT/'build/routing-deps'))
F=pcb.F_Cu;B=pcb.B_Cu;WIDTH=.125;GAP=.200

def xy(v):return (pcb.ToMM(v.x),pcb.ToMM(v.y))
def pos(q):return pcb.VECTOR2I(pcb.FromMM(q[0]),pcb.FromMM(q[1]))
def norm(q):
    d=math.hypot(*q);return(q[0]/d,q[1]/d)
def offset(points,d):
    normals=[]
    for a,z in zip(points,points[1:]):
        t=norm((z[0]-a[0],z[1]-a[1]));normals.append((-t[1],t[0]))
    out=[]
    for i,q in enumerate(points):
        if i==0:n=normals[0];out.append((q[0]+d*n[0],q[1]+d*n[1]))
        elif i==len(points)-1:n=normals[-1];out.append((q[0]+d*n[0],q[1]+d*n[1]))
        else:
            n,m=normals[i-1],normals[i];den=1+n[0]*m[0]+n[1]*m[1]
            assert abs(den)>1e-9
            out.append((q[0]+d*(n[0]+m[0])/den,q[1]+d*(n[1]+m[1])/den))
    return out
def chamfer(points,r=.4):
    out=[points[0]]
    for a,q,z in zip(points,points[1:],points[2:]):
        u=norm((a[0]-q[0],a[1]-q[1]));v=norm((z[0]-q[0],z[1]-q[1]));c=min(r,math.dist(a,q)/3,math.dist(q,z)/3)
        out.extend([(q[0]+u[0]*c,q[1]+u[1]*c),(q[0]+v[0]*c,q[1]+v[1]*c)])
    out.append(points[-1]);return out

class Routes:
    def __init__(self,b):
        self.b=b;self.fps={f.GetReference():f for f in b.GetFootprints()}
        self.pads={(f.GetReference(),p.GetNumber()):p for f in b.GetFootprints() for p in f.Pads()}
        self.nets={p.GetNetname().rsplit('/',1)[-1]:p.GetNet() for p in b.GetPads() if p.GetNetname()}
        self.segments=[];self.vias=[];self.stitches=[]
    def pad(self,ref,n):return xy(self.pads[ref,str(n)].GetPosition())
    def path(self,net,points,layer=F):
        for a,z in zip(points,points[1:]):
            if math.dist(a,z)<1e-6:continue
            t=pcb.PCB_TRACK(self.b);t.SetStart(pos(a));t.SetEnd(pos(z));t.SetWidth(pcb.FromMM(WIDTH));t.SetLayer(layer);t.SetNet(self.nets[net]);self.b.Add(t)
            self.segments.append(t)
    def via(self,net,q):
        v=pcb.PCB_VIA(self.b);v.SetPosition(pos(q));v.SetWidth(pcb.FromMM(.4));v.SetDrill(pcb.FromMM(.2));v.SetViaType(pcb.VIATYPE_THROUGH);v.SetLayerPair(F,B);v.SetNet(self.nets[net]);self.b.Add(v);self.vias.append(v)
    def pair(self,prefix,center,start,end,layer=F,p_side=1,chamfer_radius=.4):
        for pol,side in [('P',p_side),('N',-p_side)]:
            q=offset(chamfer(center,chamfer_radius),side*(WIDTH+GAP)/2)
            self.path(prefix+'_'+pol,[start[pol]]+q+[end[pol]],layer)
    def crossover(self,prefix,left_x):
        # Local two-layer over/under crossing. Both polarities use two equal
        # through vias and identical total copper length, symmetric stackup.
        x=left_x;y=116.85
        for pol,q in [('P',(x,y)),('P',(x,y+.6)),('N',(x+.8,y)),('N',(x,y+1.2))]:self.via(prefix+'_'+pol,q)
        self.path(prefix+'_P',[(x,y),(x,y+.6)],B)
        self.path(prefix+'_P',[(x,y+.6),(x+.8,y+1.4),(x+.8,119.6)],F)
        self.path(prefix+'_N',[(x+.8,y),(x+.8,y+.4),(x,y+1.2)],B)
        self.path(prefix+'_N',[(x,y+1.2),(x,119.6)],F)

def candidate_moves(r):
    """Review-only positions, root must accept into its placement generator."""
    for ref,q,rot in [('R1',(115.865,113),180),('R2',(117.9,112.69),90)]:
        f=r.fps[ref];f.SetPosition(pos(q));f.SetOrientationDegrees(rot)
    f=r.fps['R122']
    if f.IsFlipped():f.Flip(f.GetPosition(),False)
    f.SetPosition(pos((108.8,114.2)));f.SetOrientationDegrees(0)
    for field in (r.fps['R1'].Reference(),r.fps['R2'].Reference(),f.Reference()):field.SetVisible(False)
    r.fps['R5'].Reference().SetVisible(False)

def route(r):
    # W4/W5 share a matched through-via escape under the vacant Y4 channel.
    for pol,ball,vi,vo,cap in [('P','W4',(109.4,107.2),(109.625,108.4),'C1'),('N','W5',(110.2,107.2),(110.425,108.4),'C2')]:
        net='FPGA_TX_'+pol;r.path(net,[r.pad('U1',ball),vi]);r.via(net,vi);r.via(net,vo)
        r.path(net,[vi,(vi[0],107.9),(vo[0],108.125),vo],B)
    r.pair('FPGA_TX',[(110.025,109.0),(110.025,109.4)],
        {'P':(109.625,108.4),'N':(110.425,108.4)},
        {'P':r.pad('C1',1),'N':r.pad('C2',1)})
    # PCIe transmit after source AC caps. Contact-side polarity reversal is
    # explicit; no polarity inversion is delegated to unconfigured FPGA IP.
    r.pair('HOST_RX',[(110.025,112.1),(110.025,113.0),(115.6,114.4),(115.6,116.25)],
        {'P':r.pad('C1',2),'N':r.pad('C2',2)},
        {'P':(115.2,116.85),'N':(116,116.85)})
    r.crossover('HOST_RX',115.2)
    # Receiver changes to B.Cu at the outer ball row, bypasses CLK_AC, and
    # reverses its exit direction. This U-turn gives the required contact
    # polarity order with two vias per net and no contact-side extra crossing.
    for pol,ball,q in [('P','Y5',(110.8,108.82)),('N','Y6',(111.6,108.82))]:
        sx=r.pad('U1',ball)[0];r.path('HOST_TX_'+pol,[r.pad('U1',ball),(sx+.3,107.9),(sx+.3,108.5),q]);r.via('HOST_TX_'+pol,q)
    r.pair('HOST_TX',[(111.2,109.1),(111.2,109.4),(119,109.4),(119,108.65)],
        {'P':(110.8,108.82),'N':(111.6,108.82)},
        {'P':(119.4,108.4),'N':(118.6,108.4)},B,p_side=1,chamfer_radius=.15)
    for pol,q in [('P',(119.4,108.4)),('N',(118.6,108.4))]:r.via('HOST_TX_'+pol,q)
    r.pair('HOST_TX',[(118.8,110),(118.8,117.6)],
        {'P':(119.4,108.4),'N':(118.6,108.4)},
        {'P':r.pad('J1',33),'N':r.pad('J1',31)},p_side=-1)
    r.pair('CLK_AC',[(115.8,108.5),(116.025,109.3)],
        {'P':r.pad('U1','Y11'),'N':r.pad('U1','Y12')},
        {'P':r.pad('C3',2),'N':r.pad('C4',2)})
    # DNP termination pads lie inline on the pair, without dangling traces.
    r.path('REFCLK_P',[r.pad('C3',1),r.pad('R1',1)])
    r.path('REFCLK_N',[r.pad('C4',1),(116.65,111.8),r.pad('R2',1)])
    r.pair('REFCLK',[(117,114.2),(117,115.3)],
        {'P':r.pad('R1',1),'N':r.pad('R2',1)},
        {'P':(116.6,115.85),'N':(117.4,116.65)})
    for pol,q in [('P',(116.6,115.85)),('N',(117.4,116.65)),('P',(108,115.7)),('N',(107.2,115.7))]:r.via('REFCLK_'+pol,q)
    r.pair('REFCLK',[(116.0,116.225),(107.6,116.225),(107.6,115.85)],
        {'P':(116.6,115.85),'N':(117.4,116.65)},
        {'P':(108,115.7),'N':(107.2,115.7)},B,p_side=1,chamfer_radius=.15)
    for pol,x in [('P',108),('N',107.2)]:r.path('REFCLK_'+pol,[(x,115.7),(x,119.6)])

def replace(r,t,points):
    uid=t.m_Uuid.AsString();net=t.GetNetname().rsplit('/',1)[-1];layer=t.GetLayer()
    r.segments=[v for v in r.segments if v.m_Uuid.AsString()!=uid]
    r.b.Remove(t);t.thisown=False;r.path(net,points,layer)

def tune(r):
    """Planned continuous-copper compensation, not testpoint/antenna stubs."""
    m=metrics(r)['lengths_mm']
    delta=m['REFCLK_N']-m['REFCLK_P'];assert delta>0
    a=r.pad('C3',1);z=r.pad('R1',1)
    t=next(t for t in r.segments if t.GetNetname().endswith('/REFCLK_P') and math.dist(xy(t.GetStart()),a)<1e-5 and math.dist(xy(t.GetEnd()),z)<1e-5)
    target=pcb.ToMM(t.GetLength())+delta
    def path(x):return chamfer([a,(x,a[1]),(x,111.6),(z[0],111.6),z],.2)
    def length(q):return sum(math.dist(a,z) for a,z in zip(q,q[1:]))
    lo=112.0;hi=115.3
    assert length(path(lo))>target>length(path(hi))
    for _ in range(60):
        mid=(lo+hi)/2
        if length(path(mid))>target:lo=mid
        else:hi=mid
    replace(r,t,path((lo+hi)/2))
    # Receiver N is compensated away from P on the clear long front leg.
    m=metrics(r)['lengths_mm'];delta=m['HOST_TX_P']-m['HOST_TX_N'];assert delta>0
    t=next(t for t in r.segments if t.GetNetname().endswith('/HOST_TX_N') and t.GetLayer()==F and pcb.ToMM(t.GetLength())>7)
    a=xy(t.GetStart());z=xy(t.GetEnd());x=a[0];amp=delta/(6*(math.sqrt(2)-1));span=2*amp+.3
    points=[a]
    for mid in (110.9,114.4,116.3):
        assert z[1]>mid+span/2 and a[1]<mid-span/2
        points.extend([(x,mid-span/2),(x-amp,mid-.15),(x-amp,mid+.15),(x,mid+span/2)])
    replace(r,t,points+[z])

def polygon_set(shape):
    from shapely.geometry import Polygon
    from shapely import union_all
    polys=[]
    for i in range(shape.OutlineCount()):
        o=shape.COutline(i);holes=[]
        for k in range(shape.HoleCount(i)):
            h=shape.CHole(i,k);holes.append([xy(h.CPoint(j)) for j in range(h.PointCount())])
        polys.append(Polygon([xy(o.CPoint(j)) for j in range(o.PointCount())],holes).buffer(0))
    return union_all(polys)

def stitch(r):
    """Nearby GND barrels connect both reference planes at every transition.

    This uses open through vias, never an unrequested via-in-SMD-pad process.
    Check the larger 0.25 mm drill-to-copper constraint as well as copper DRC.
    """
    from shapely.geometry import Point,LineString,box
    from shapely import union_all
    shape=pcb.SHAPE_POLY_SET();assert r.b.GetBoardPolygonOutlines(shape)
    region=polygon_set(shape).buffer(-.701)
    pad_shapes=[]
    for p in r.b.GetPads():
        bb=p.GetBoundingBox()
        g=Point(*xy(p.GetPosition())).buffer(pcb.ToMM(p.GetSize().x)/2,quad_segs=16) if p.GetShape()==pcb.PAD_SHAPE_CIRCLE else box(*[pcb.ToMM(v) for v in (bb.GetX(),bb.GetY(),bb.GetRight(),bb.GetBottom())])
        pad_shapes.append(g)
    pads=union_all(pad_shapes)
    foreign=union_all([LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in r.segments])
    all_signal_vias=[xy(v.GetPosition()) for v in r.vias]
    existing=[xy(v.GetPosition()) for v in r.b.GetTracks() if isinstance(v,pcb.PCB_VIA) and v.GetNetname()=='GND']
    for source in all_signal_vias:
        if existing and min(math.dist(source,q) for q in existing)<=1.8:continue
        candidates=[]
        for dx in range(-20,21):
            for dy in range(-20,21):
                q=(round(source[0]+dx*.1,3),round(source[1]+dy*.1,3));d=math.dist(source,q)
                if .55<=d<=2:candidates.append((d,q))
        choice=None
        for _,q in sorted(candidates):
            p=Point(*q)
            if not region.covers(p) or p.distance(pads)<.351 or p.distance(foreign)<.413:continue
            if min(math.dist(q,v) for v in all_signal_vias)<.551:continue
            if existing and min(math.dist(q,v) for v in existing)<.451:continue
            choice=q;break
        assert choice is not None,('No legal return via within 2 mm',source)
        r.via('GND',choice);r.stitches.append(choice);existing.append(choice)
    return existing

def audit(r,ground):
    """Independent graph and physical GND reference checks for 6L/8L cards.

    Both zone-only gaps and positive GND copper results are retained. A narrow
    same-layer GND bridge may close a zone-only gap but is not an impedance or
    return-inductance qualification. No additional launch exceptions are added.
    """
    from shapely.geometry import Point,LineString
    from shapely import union_all
    from audit_card_environment import ground_reference_copper,polygon_parts
    profile=card_profile(r.b);reference=profile.reference_ids(r.b);planes={};zones={}
    for layer in profile.ids(r.b,profile.ground):
        zones[layer],planes[layer]=ground_reference_copper(r.b,layer)
        assert planes[layer].geom_type=='Polygon',('Reference plane split',r.b.GetLayerName(layer))
    out=[]
    for name in ['FPGA_TX','HOST_RX','HOST_TX','CLK_AC','REFCLK']:
        for pol in ('P','N'):
            net=name+'_'+pol
            ls=[t for t in r.segments if t.GetNetname().rsplit('/',1)[-1]==net]
            vs=[v for v in r.vias if v.GetNetname().rsplit('/',1)[-1]==net]
            assert ls,(net,'No routed signal tracks; this is not a routed high-speed fixture')
            assert all(t.GetLayer() in (F,B) for t in ls),(net,'High-speed route outside reviewed outer layers')
            graph=collections.defaultdict(set)
            def key(q,layer):return(layer,round(q[0],6),round(q[1],6))
            def edge(a,z):graph[a].add(z);graph[z].add(a)
            for t in ls:edge(key(xy(t.GetStart()),t.GetLayer()),key(xy(t.GetEnd()),t.GetLayer()))
            for v in vs:edge(key(xy(v.GetPosition()),F),key(xy(v.GetPosition()),B))
            assert len([v for v in graph.values() if len(v)==1])==2,(net,'stub/extra end')
            assert max(map(len,graph.values()))==2,(net,'branch')
            reached=set();todo=[next(iter(graph))]
            while todo:
                q=todo.pop()
                if q in reached:continue
                reached.add(q);todo.extend(graph[q])
            assert len(reached)==len(graph),(net,'disconnected island')
            near=[min(math.dist(xy(v.GetPosition()),q) for q in ground) for v in vs]
            assert max(near,default=0)<=2.0
            # The known via antipads and edge fingers are the launch regions;
            # do not hide a general route gap with a large endpoint exclusion.
            launches=[Point(*xy(v.GetPosition())).buffer(.55) for v in vs]
            from shapely.geometry import box
            launches.append(box(99,118.05,131,122))
            excluded=union_all(launches);missing=[];all_missing=0;zone_missing=[];zone_all_missing=0
            for t in ls:
                line=LineString([xy(t.GetStart()),xy(t.GetEnd())]);layer=reference[t.GetLayer()]
                zone_gap=line.difference(zones[layer]);zone_all_missing+=zone_gap.length
                outside_zone=zone_gap.difference(excluded)
                if outside_zone.length>.0001:zone_missing.append({'length_mm':outside_zone.length,'geometry':outside_zone.wkt})
                gap=line.difference(planes[layer]);all_missing+=gap.length
                gap=gap.difference(excluded)
                if gap.length>.0001:missing.append({'length_mm':gap.length,'geometry':gap.wkt})
            assert not missing,(net,'Reference gap outside launch',missing)
            out.append({'net':net,'graph':'one unbranched continuous path, exactly two ends','maximum_return_via_distance_mm':max(near,default=0),
                        'reference_gap_outside_launch_mm':0,'total_launch_reference_gap_mm':all_missing,
                        'zone_only_reference_gap_outside_launch_mm':sum(q['length_mm'] for q in zone_missing),
                        'zone_only_total_reference_gap_mm':zone_all_missing,'zone_only_gap_geometry':zone_missing,
                        'ground_track_or_pad_closes_zone_gap_mm':sum(q['length_mm'] for q in zone_missing)})
    return {'nets':out,'ground_stitch_vias_mm':r.stitches,'stack_profile':profile.name,
        'reference_method':'Saved fill plus actual same-layer GND tracks/pads/vias; all physical drill interiors subtracted. Zone-only gaps retained separately; no new pad launch exception.',
        'limitations':['Narrow GND copper can be topologically connected without providing a qualified broadband return. No impedance, eye, jitter or EM simulation is performed.',
                       'Eight-layer In3/In4 are not adjacent to GND and are not permitted by this outer-layer high-speed audit.'],
        'reference_planes':{r.b.GetLayerName(k):{'connected_regions':len(polygon_parts(v)),'filled_area_mm2':zones[k].area,
                            'zone_only_connected_regions':len(polygon_parts(zones[k])),'positive_ground_copper_area_mm2':v.area,
                            'ground_copper_outside_saved_zone_mm2':v.difference(zones[k]).area} for k,v in planes.items()}}

def audit_board(board):
    """Read-only audit of an already routed board, preserving the audit(r,ground) API."""
    from types import SimpleNamespace
    names={n+'_'+s for n in ('FPGA_TX','HOST_RX','HOST_TX','CLK_AC','REFCLK') for s in ('P','N')}
    items=[t for t in board.GetTracks() if t.GetNetname().rsplit('/',1)[-1] in names]
    ground=[xy(t.GetPosition()) for t in board.GetTracks() if t.Type()==pcb.PCB_VIA_T and t.GetNetname()=='GND']
    r=SimpleNamespace(b=board,segments=[t for t in items if t.Type()!=pcb.PCB_VIA_T],
                      vias=[pcb.Cast_to_PCB_VIA(t) for t in items if t.Type()==pcb.PCB_VIA_T],stitches=[])
    return audit(r,ground)

def metrics(r):
    lengths=collections.defaultdict(float);vias=collections.Counter()
    for t in r.segments:lengths[t.GetNetname().rsplit('/',1)[-1]]+=pcb.ToMM(t.GetLength())
    for v in r.vias:vias[v.GetNetname().rsplit('/',1)[-1]]+=1
    return {'lengths_mm':dict(lengths),'via_counts':dict(vias),
        'pairs':[{ 'name':s,'length_p_mm':lengths[s+'_P'],'length_n_mm':lengths[s+'_N'],'skew_mm':abs(lengths[s+'_P']-lengths[s+'_N'])} for s in ['FPGA_TX','HOST_RX','HOST_TX','CLK_AC','REFCLK']],
        'trace_width_mm':WIDTH,'coupled_gap_mm':GAP,'model_differential_ohm':99.5700602392,
        'status':'CANDIDATE_NOT_VALIDATED','signal_tracks':len(r.segments),'signal_vias':len(r.vias)-len(r.stitches),
        'limits':['Via/connector launches and local crossing/tuning are not measured SI results.','Reference exclusions: 0.55 mm radius around signal vias, edge launch y >= 118.05 mm.']}

def apply(board,propose_moves=False):
    from route_card_a3 import fill_zones_guarded
    r=Routes(board)
    if propose_moves:candidate_moves(r)
    for ref,pin,q in [('U1','W4',(109.8,106.8)),('U1','W5',(110.6,106.8)),('U1','Y5',(110.6,107.6)),('U1','Y6',(111.4,107.6)),('U1','Y11',(115.4,107.6)),('U1','Y12',(116.2,107.6)),('R1','1',(116.375,113)),('R2','1',(117.9,113.2)),('C1','1',(109.4,110.12)),('C2','1',(110.65,110.12)),('C3','2',(115.4,110.12)),('C4','2',(116.65,110.12))]:
        assert math.dist(r.pad(ref,pin),q)<.0001,('Fixed routing anchor changed',ref,pin,r.pad(ref,pin),q)
    for ref,pin,net in [('U1','W4','FPGA_TX_P'),('U1','W5','FPGA_TX_N'),('U1','Y5','HOST_TX_P'),('U1','Y6','HOST_TX_N'),('U1','Y11','CLK_AC_P'),('U1','Y12','CLK_AC_N'),('C1','1','FPGA_TX_P'),('C1','2','HOST_RX_P'),('C2','1','FPGA_TX_N'),('C2','2','HOST_RX_N'),('C3','1','REFCLK_P'),('C3','2','CLK_AC_P'),('C4','1','REFCLK_N'),('C4','2','CLK_AC_N'),('J1','25','HOST_RX_P'),('J1','23','HOST_RX_N'),('J1','33','HOST_TX_P'),('J1','31','HOST_TX_N'),('J1','13','REFCLK_P'),('J1','11','REFCLK_N'),('R1','1','REFCLK_P'),('R2','1','REFCLK_N')]:
        assert r.pads[ref,pin].GetNetname().rsplit('/',1)[-1]==net,('Pin mapping changed',ref,pin,net)
    assert not any(t.GetNetname().rsplit('/',1)[-1].startswith(('FPGA_TX_','HOST_TX_','HOST_RX_','CLK_AC_','REFCLK_')) for t in board.GetTracks()),'HS copper already exists; do not duplicate routes'
    route(r);tune(r)
    ground=stitch(r);fill_zones_guarded(board)
    report=metrics(r);report['independent_audit']=audit(r,ground)
    report['status']='ROUTED_CANDIDATE_SI_UNQUALIFIED'
    return report

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--propose-moves',action='store_true')
    ap.add_argument('--verify',type=Path,help='Read-only audit of an existing 6/8-layer card')
    ap.add_argument('--report',type=Path,help='JSON output for --verify; no CAD is written');args=ap.parse_args()
    if args.report and not args.verify:ap.error('--report requires --verify')
    if args.verify and args.propose_moves:ap.error('--verify cannot be combined with --propose-moves')
    if args.verify:
        if not args.report:ap.error('--verify requires --report')
        raw=args.verify.read_bytes();board=pcb.LoadBoard(str(args.verify));result=audit_board(board)
        assert args.verify.read_bytes()==raw,'Input board changed during read-only audit'
        result.update(source=str(args.verify.resolve()),source_sha256=hashlib.sha256(raw).hexdigest(),read_only=True,saved_fill_not_refilled=True)
        args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'source_sha256':result['source_sha256'],'stack_profile':result['stack_profile'],'nets':len(result['nets'])}));return
    BUILD.mkdir(parents=True,exist_ok=True);dest=BUILD/'candidate.kicad_pcb'
    assert args.source.resolve()!=dest.resolve()
    b=pcb.LoadBoard(str(args.source));report=apply(b,args.propose_moves)
    from route_card_a3 import fill_zones_guarded
    fill_zones_guarded(b);pcb.SaveBoard(str(dest),b)
    for ext in ('.kicad_pro','.kicad_dru'):
        src=args.source.with_suffix(ext)
        if src.exists():shutil.copy2(src,dest.with_suffix(ext))
    table=SOURCE.parent/'fp-lib-table'
    if table.exists():
        content=table.read_text(encoding='utf-8').replace('${KIPRJMOD}',SOURCE.parent.as_posix())
        (BUILD/'fp-lib-table').write_text(content,encoding='utf-8')
    report['source_sha256']=hashlib.sha256(args.source.read_bytes()).hexdigest()
    subprocess.run([str(CLI),'pcb','drc','--format','json','--severity-all','-o',str(BUILD/'drc.json'),str(dest)],check=False)
    drc=json.loads((BUILD/'drc.json').read_text(encoding='utf-8'))
    highspeed=[v for v in drc['unconnected_items'] if any(any('/'+n in i['description'] for n in report['lengths_mm']) for i in v['items'])]
    report['candidate_drc']={'violations':len(drc['violations']),'unconnected_total':len(drc['unconnected_items']),'high_speed_unconnected':len(highspeed),'schematic_parity_checked':False}
    (BUILD/'routing-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    assert not drc['violations'] and not highspeed,report['candidate_drc']
if __name__=='__main__':main()
