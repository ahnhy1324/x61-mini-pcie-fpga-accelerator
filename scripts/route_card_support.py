"""Ground/plane fanout for A3, using actual copper geometry and net identities.

This module adds no high-speed signal routing. Call after reviewed PCIe/USB
paths are installed. Every fallback filled via-in-pad is recorded for the
fabrication drawing; the exported PCB still needs KiCad DRC and plane checks.
"""
from pathlib import Path
import collections, json, math, sys
import pcbnew as p
from pcb_drill_geometry import has_drilled_hole
from card_stack_profiles import card_profile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/routing-deps'))
from shapely.geometry import Point,LineString,Polygon,box
from shapely import union_all

def mm(x):return p.ToMM(x)
def xy(q):return(mm(q.x),mm(q.y))
def pos(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def name(item):return item.GetNetname().rsplit('/',1)[-1]
def pad_layer(pad):return p.B_Cu if pad.IsOnLayer(p.B_Cu) else p.F_Cu
LAYERS=(p.F_Cu,p.In2_Cu,p.In3_Cu,p.B_Cu)
PLANE_NETS=('GND','CORE_1V1','IO_1V8')
# These rails get local pad-to-via escapes only. The general router connects
# the remaining vias with their explicit LOCAL_SUPPLY width; no plane is made.
LOCAL_SUPPLY_NETS=('AUX_2V5','SERDES_1V1','RX_1V1','TX_1V1','SERDES_2V5',
                   'USB_AUX3V3','USB_BRIDGE_5V','USB_FT3V3','USB_VPHY3V3',
                   'USB_VPLL3V3','USB_FT_VCCA1V8','USB_FT_CORE1V8')
FANOUT_ORDER=('CORE_1V1','IO_1V8')+LOCAL_SUPPLY_NETS+('GND',)

def pad_geometry(pad):
    """Native pad copper in board coordinates, including custom/rotated lands.

    Bounding boxes can close real escape channels around the DQN custom
    ground pad. ERROR_OUTSIDE keeps the 0.5um polygon approximation on the
    conservative side. NPTH pads contribute their actual mechanical hole.
    """
    shape=p.SHAPE_POLY_SET()
    if pad.GetAttribute()==p.PAD_ATTRIB_NPTH:
        assert pad.TransformHoleToPolygon(shape,0,p.FromMM(.0005),p.ERROR_OUTSIDE)
    else:
        pad.TransformShapeToPolygon(shape,pad_layer(pad),0,p.FromMM(.0005),p.ERROR_OUTSIDE)
    def points(chain):return [xy(chain.CPoint(i)) for i in range(chain.PointCount())]
    regions=[Polygon(points(shape.COutline(i)),[points(shape.CHole(i,j)) for j in range(shape.HoleCount(i))]) for i in range(shape.OutlineCount())]
    result=union_all(regions)
    assert not result.is_empty and result.is_valid,('Invalid native pad geometry',pad.GetParentFootprint().GetReference(),pad.GetNumber())
    return result

def one_bend_paths(a,z):
    """Straight/one-bend routes, plus adjacent BGA channel doglegs."""
    dx,dy=z[0]-a[0],z[1]-a[1];d=min(abs(dx),abs(dy))
    sx=1 if dx>=0 else -1;sy=1 if dy>=0 else -1
    bends=[None,(a[0],z[1]),(z[0],a[1]),
           (a[0]+sx*d,a[1]+sy*d),(z[0]-sx*d,z[1]-sy*d)]
    seen=set();out=[]
    for bend in bends:
        points=[a]+([] if bend is None else [bend])+[z]
        points=[q for i,q in enumerate(points) if not i or math.dist(q,points[i-1])>1e-7]
        key=tuple((round(q[0],6),round(q[1],6)) for q in points)
        if key not in seen and len(points)>1:seen.add(key);out.append(points)
    # Aligned balls can have foreign balls directly between them. Enter the
    # half-pitch channel with 45-degree corners instead of crossing those lands.
    if abs(dx)<1e-7 and abs(dy)>.8:
        for offset in [-.4,.4]:out.append([a,(a[0]+offset,a[1]+sy*.4),(z[0]+offset,z[1]-sy*.4),z])
    if abs(dy)<1e-7 and abs(dx)>.8:
        for offset in [-.4,.4]:out.append([a,(a[0]+sx*.4,a[1]+offset),(z[0]-sx*.4,z[1]+offset),z])
    return sorted(out,key=lambda path:sum(math.dist(a,z) for a,z in zip(path,path[1:])))

class Support:
    def __init__(self,b,skip_pads=()):
        self.b=b;self.skip_pads=set(tuple(q) for q in skip_pads)
        self.profile=card_profile(b)
        self.layers=self.profile.ids(b,self.profile.routing)
        # Net-tie rail lands already overlap their reviewed physical load
        # pickup. A second via/branch here would change that sensing geometry.
        self.skip_pads.update((f.GetReference(),d.GetNumber()) for f in b.GetFootprints() if f.GetReference().startswith('NT') for d in f.Pads())
        self.report={'connections':[],'failed':[],'filled_capped_via_in_pad':[],'managed_pads_excluded':sorted(self.skip_pads)}
        self.pad_shapes=[(pad,pad_geometry(pad)) for pad in b.GetPads() if pad.IsOnCopperLayer() or has_drilled_hole(pad)]
        self.footprint_copper=[]
        for f in b.GetFootprints():
            nets={name(d) for d in f.Pads() if d.GetNumber()}
            for g in f.GraphicalItems():
                if g.GetLayer() not in self.layers or not isinstance(g,p.PCB_SHAPE):continue
                poly=p.SHAPE_POLY_SET();g.TransformShapeToPolygon(poly,g.GetLayer(),0,p.FromMM(.001),p.ERROR_OUTSIDE)
                def points(chain):return [xy(chain.CPoint(i)) for i in range(chain.PointCount())]
                shapes=[Polygon(points(poly.COutline(i)),[points(poly.CHole(i,j)) for j in range(poly.HoleCount(i))]) for i in range(poly.OutlineCount())]
                self.footprint_copper.append((nets,g.GetLayer(),union_all(shapes)))
        self.all_pads=union_all([s for _,s in self.pad_shapes])
        # Conservative routing region. Contact escape leads may start outside
        # this region, but via centres and new plane copper may not.
        self.region=box(100.5,70.5,129.5,116.3).difference(box(109.975,69,120.025,76.07))
        for r in [(100,70,105.8,75.8),(124.2,70,130,75.8),(110.05,116.6,112.25,121)]:
            self.region=self.region.difference(box(*r).buffer(.15))
    def track(self,pad,q,w):
        self.track_path(pad,[xy(pad.GetPosition()),q],w)
    def track_path(self,pad,path,w):
        for a,z in zip(path,path[1:]):
            if math.dist(a,z)<.000001:continue
            t=p.PCB_TRACK(self.b);t.SetStart(pos(a));t.SetEnd(pos(z));t.SetWidth(p.FromMM(w));t.SetLayer(pad_layer(pad));t.SetNet(pad.GetNet());self.b.Add(t)
    def via(self,net,q):
        v=p.PCB_VIA(self.b);v.SetPosition(pos(q));v.SetWidth(p.FromMM(.4));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);self.b.Add(v)
        return v
    def obstacles(self,net):
        out={l:[] for l in self.layers}
        for nets,layer,shape in self.footprint_copper:
            if net not in nets:out[layer].append(shape)
        for pad,s in self.pad_shapes:
            if name(pad)==net:continue
            if pad.GetAttribute()==p.PAD_ATTRIB_NPTH:
                # Track clearance is subsequently added as .128mm. Retain
                # .255mm to the actual NPTH hole rather than only .128mm.
                s=s.buffer(.255-.128)
            for layer in out:
                if pad.IsOnLayer(layer) or pad.GetAttribute()==p.PAD_ATTRIB_NPTH:out[layer].append(s)
        for t in self.b.GetTracks():
            if name(t)==net:continue
            if isinstance(t,p.PCB_VIA):
                # A lead must meet both copper clearance .128 and the board's
                # drill-to-foreign-copper minimum .25mm. Via copper alone is
                # too small an obstacle for .4/.2mm vias at that drill rule.
                radius=max(mm(t.GetWidth(p.F_Cu))/2,mm(t.GetDrillValue())/2+.255-.128)
                s=Point(*xy(t.GetPosition())).buffer(radius,quad_segs=24)
                for layer in out:out[layer].append(s)
            elif t.GetLayer() in out:out[t.GetLayer()].append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(mm(t.GetWidth())/2,quad_segs=8))
        return {l:union_all(s) for l,s in out.items()}
    def usb_ground_returns(self):
        """Explicit short returns for the reviewed fixed USB/oscillator layout.

        D4's centre via overlaps its two GND lands with the annulus. Its drill
        has only 10um nominal clearance to the lands, so it is deliberately
        recorded as a filled/capped under-package feature, not an open via.
        """
        pads={(f.GetReference(),d.GetNumber()):d for f in self.b.GetFootprints() for d in f.Pads()}
        routes=[(('D4','3'),(114.25,78.55),[(114.25,78.935),(114.25,78.55)]),
                (('D4','8'),(114.25,78.55),[(114.25,78.165),(114.25,78.55)]),
                (('C108','2'),(113.8,79.61),[(113.18,81.03),(113.8,80.41),(113.8,79.61)])]
        obs=self.obstacles('GND');all_other=union_all(list(obs.values()))
        for key,dst,path in routes:
            pad=pads[key];pt=Point(*dst)
            assert name(pad)=='GND' and math.dist(xy(pad.GetPosition()),path[0])<.000002,('USB ground placement changed',key)
            assert LineString(path).distance(obs[pad_layer(pad)])>=.203,('USB ground lead blocked',key)
            assert pt.distance(all_other)>=.355 and self.region.covers(pt.buffer(.2)),('USB ground via blocked',key)
            vias=[v for v in self.b.GetTracks() if isinstance(v,p.PCB_VIA)]
            existing=[v for v in vias if name(v)=='GND' and math.dist(dst,xy(v.GetPosition()))<.000002]
            if not existing:
                assert all(math.dist(dst,xy(v.GetPosition()))>=.455 for v in vias),('USB ground drill conflict',key)
                if key[0]=='C108':assert pt.distance(self.all_pads)>=.255
                self.via(pad.GetNet(),dst)
                if key[0]=='D4':self.report['filled_capped_via_in_pad'].append({'ref':'D4','pads':['3','8'],'net':'GND','xy_mm':dst,'drill_mm':.2,'copper_diameter_mm':.4,'reason':'Under-package annulus overlaps both ground lands; only 10um nominal drill-edge gap to each land; fill and copper cap required.'})
            self.track_path(pad,path,.15)
            self.report['connections'].append({'ref':key[0],'pad':key[1],'net':'GND','kind':'explicit USB ground return','pad_mm':path[0],'via_mm':dst,'lead_mm':LineString(path).length,'width_mm':.15,'waypoints_mm':path})
            self.skip_pads.add(key)
        self.report['managed_pads_excluded']=sorted(self.skip_pads)
    def reserved_core_vias(self):
        """Use the four through-via sites reserved by the component placer.

        Seed them before GND fanout so neighbouring ground escapes cannot
        occupy the sites. No thin surface lead is required at these balls;
        finished hole/plating and the actual plane drop still need review.
        """
        pads={(f.GetReference(),d.GetNumber()):d for f in self.b.GetFootprints() for d in f.Pads()}
        from route_card_u1_escape import ViaGeometry
        for number in ('N8','N9','N10','M13'):
            key=('U1',number);pad=pads[key];dst=xy(pad.GetPosition());pt=Point(*dst)
            assert name(pad)=='CORE_1V1'
            assert pad_geometry(pad).covers(pt.buffer(.101)) and self.region.covers(pt.buffer(.2))
            vias=[v for v in self.b.GetTracks() if isinstance(v,p.PCB_VIA)]
            existing=[v for v in vias if math.dist(dst,xy(v.GetPosition()))<.000001]
            assert len(existing)<=1,('Multiple vias at reserved CORE site',key)
            if existing:
                v=existing[0]
                assert name(v)=='CORE_1V1' and v.GetWidth(p.F_Cu)==p.FromMM(.4) and v.GetDrillValue()==p.FromMM(.2) and v.TopLayer()==p.F_Cu and v.BottomLayer()==p.B_Cu,('Incompatible via at reserved CORE site',key)
            check=ViaGeometry(self.b,self,'CORE_1V1')
            # The retained via is not an obstacle to itself. All other
            # copper and hole envelopes retain their ordinary checks.
            if existing:check.holes=[item for item in check.holes if math.dist(dst,item[0])>=.000001]
            assert check.legal(dst),('Reserved CORE via site blocked',key,pt.distance(check.foreign))
            if not existing:self.via(pad.GetNet(),dst)
            self.report['filled_capped_via_in_pad'].append({'ref':'U1','pad':number,'net':'CORE_1V1','xy_mm':dst,'drill_mm':.2,'copper_diameter_mm':.4,'offset_from_pad_mm':[0,0],'reason':'Reserved direct CORE plane entry; replaces high-resistance surface neck.'})
            self.report['connections'].append({'ref':'U1','pad':number,'net':'CORE_1V1','kind':'reserved filled capped via-in-pad','existing_via_retained':bool(existing),'pad_mm':dst,'via_mm':dst,'lead_mm':0.,'width_mm':0.,'waypoints_mm':[dst]})
            self.skip_pads.add(key)
        self.report['managed_pads_excluded']=sorted(self.skip_pads)
    def fanout(self,net,only_pads=None):
        obs=self.obstacles(net);all_other=union_all(list(obs.values()))
        pads=[pad for pad,_ in self.pad_shapes if name(pad)==net and not has_drilled_hole(pad) and (pad.GetParentFootprint().GetReference(),pad.GetNumber()) not in self.skip_pads]
        if only_pads is not None:pads=[pad for pad in pads if (pad.GetParentFootprint().GetReference(),pad.GetNumber()) in only_pads]
        pads.sort(key=lambda a:(a.GetParentFootprint().GetReference()!='U1',a.GetParentFootprint().GetReference(),a.GetNumber()))
        for pad in pads:
            ref=pad.GetParentFootprint().GetReference();q=xy(pad.GetPosition());w=.125 if ref=='U1' else (.15 if net=='GND' else .18)
            layer=pad_layer(pad);accepted=None;kind=None;path=None
            # Ø0.4 lands at 0.8 pitch leave 0.4mm between pads. With the
            # conservative 0.128mm clearance, legal channel width is 0.144mm.
            # U1's 0.125mm neck is limited to a 3.2mm local via escape.
            max_lead=3.2 if ref=='U1' else math.inf
            max_shared=3.2 if ref=='U1' else 1.5
            def route_to(dst,allow_bend=False):
                if math.dist(q,dst)<1e-7:return [q,dst]
                paths=one_bend_paths(q,dst) if allow_bend else [[q,dst]]
                for points in paths:
                    if sum(math.dist(a,z) for a,z in zip(points,points[1:]))>max_lead+1e-7:continue
                    line=LineString(points)
                    if line.distance(obs[layer])<.128+w/2:continue
                    if ref=='U1' and not self.region.covers(line.buffer(w/2)):continue
                    return points
                return None
            vias=[v for v in self.b.GetTracks() if isinstance(v,p.PCB_VIA)]
            own=sorted([v for v in vias if name(v)==net],key=lambda v:math.dist(q,xy(v.GetPosition())))
            for v in own:
                dst=xy(v.GetPosition())
                if math.dist(q,dst)>max_shared+1e-7:break
                candidate=route_to(dst,ref=='U1')
                if candidate is not None:
                    accepted=dst;path=candidate;kind={2:'shared via',3:'shared via one-bend'}.get(len(path),'shared via BGA channel');break
            if accepted is None:
                candidates=[]
                if ref=='U1':
                    candidates=[(q[0]+dx,q[1]+dy) for dx,dy in [(-.4,-.4),(.4,-.4),(-.4,.4),(.4,.4)]]
                for d in [.6,.8,1,1.2,1.5,1.8,2.2,2.6]:
                    for i in range(16):candidates.append((q[0]+d*math.cos(i*math.pi/8),q[1]+d*math.sin(i*math.pi/8)))
                if ref=='J1':
                    for d in [3.6,3.8,4.0,4.2]:candidates.append((q[0],q[1]-d))
                for dst in candidates:
                    pt=Point(*dst)
                    if not self.region.covers(pt.buffer(.2)):continue
                    if pt.distance(self.all_pads)<.255:continue
                    if pt.distance(all_other)<.355:continue
                    if any(math.dist(dst,xy(v.GetPosition()))<.455 for v in vias):continue
                    candidate=route_to(dst,ref=='U1')
                    if candidate is None:continue
                    accepted=dst;path=candidate;kind={2:'dogbone',3:'dogbone one-bend'}.get(len(path),'dogbone BGA channel');self.via(pad.GetNet(),dst);break
            if accepted is None:
                # A copper-filled and capped via is an explicit manufacturing
                # feature, never an unreported open drill in an SMT land.
                offsets=[(0,0)]
                if ref=='U1':offsets.extend(sorted([(i*.01,j*.01) for i in range(-9,10) for j in range(-9,10) if 0<i*i+j*j<=81],key=lambda v:math.hypot(*v)))
                for dx,dy in offsets:
                    dst=(q[0]+dx,q[1]+dy);pt=Point(*dst)
                    if not(pad_geometry(pad).covers(pt.buffer(.101)) and self.region.covers(pt.buffer(.2)) and pt.distance(all_other)>=.355 and all(math.dist(dst,xy(v.GetPosition()))>=.455 for v in vias)):continue
                    candidate=[q,dst] if math.dist(q,dst)<1e-7 else route_to(dst)
                    if candidate is None:continue
                    accepted=dst;path=candidate;kind='filled capped via-in-pad';self.via(pad.GetNet(),dst)
                    self.report['filled_capped_via_in_pad'].append({'ref':ref,'pad':pad.GetNumber(),'net':net,'xy_mm':dst,'drill_mm':.2,'copper_diameter_mm':.4,'offset_from_pad_mm':[dx,dy]})
                    break
            if accepted is None:
                self.report['failed'].append({'ref':ref,'pad':pad.GetNumber(),'net':net,'xy_mm':q});continue
            if math.dist(q,accepted)>.0001:self.track_path(pad,path,w)
            self.report['connections'].append({'ref':ref,'pad':pad.GetNumber(),'net':net,'kind':kind,'pad_mm':q,'via_mm':accepted,'lead_mm':sum(math.dist(a,z) for a,z in zip(path,path[1:])),'width_mm':w,'waypoints_mm':path})
        print('Plane fanout',net,'total connections',len(self.report['connections']),'failures',len(self.report['failed']),flush=True)

    def classify_failed(self):
        """Separate a failed local attempt from pads joined by another branch.

        A reachable same-net via is a copper-connectivity observation; it does
        not qualify the filled plane, IR drop or RF return-path inductance.
        """
        self.b.BuildConnectivity();connectivity=self.b.GetConnectivity()
        pads={(f.GetReference(),pad.GetNumber()):pad for f in self.b.GetFootprints() for pad in f.Pads() if pad.GetNumber()}
        remaining=[]
        for item in self.report['failed']:
            pad=pads[(item['ref'],item['pad'])];pending=list(connectivity.GetConnectedTracks(pad));seen=set();found=None
            while pending:
                track=pending.pop();key=track.m_Uuid.AsString()
                if key in seen or track.GetNetCode()!=pad.GetNetCode():continue
                seen.add(key)
                # Connectivity can return a via wrapped as PCB_TRACK in KiCad 9.
                if track.Type()==p.PCB_VIA_T:found=p.Cast_to_PCB_VIA(track);break
                pending.extend(connectivity.GetConnectedTracks(track))
            if found is None:remaining.append(item)
            else:self.report.setdefault('connected_indirectly',[]).append({**item,'via_mm':xy(found.GetPosition()),'classification':'native same-net copper path reaches a via'})
        self.report['failed']=remaining

    def retry_failed(self,refs=('U1',),passes=2):
        """Revisit early U1 failures after later pads have gained local vias."""
        for attempt in range(passes):
            self.classify_failed()
            selected=[item for item in self.report['failed'] if item['ref'] in refs]
            if not selected:break
            self.report['failed']=[item for item in self.report['failed'] if item not in selected]
            targets={(item['ref'],item['pad']) for item in selected};before=len(self.report['connections'])
            for net in FANOUT_ORDER:self.fanout(net,targets)
            self.report.setdefault('retry_passes',[]).append({'pass':attempt+1,'targets':len(selected),'new_connections':len(self.report['connections'])-before})
            if len(self.report['connections'])==before:break
        self.classify_failed()

def prepare(board,skip_pads=(),before_ground=None):
    s=Support(board,skip_pads)
    s.usb_ground_returns()
    s.reserved_core_vias()
    for net in FANOUT_ORDER:
        if net=='GND' and before_ground is not None:
            extra=before_ground(board)
            s.report['before_ground']=extra
            for field in ('connections','filled_capped_via_in_pad'):
                s.report[field]+=extra[field]
        s.fanout(net)
    s.retry_failed()
    for net,layer in [('CORE_1V1',board.GetLayerID(s.profile.core)),('IO_1V8',board.GetLayerID(s.profile.io))]:
        if any(z.GetNetname()==net and z.GetLayer()==layer for z in board.Zones()):continue
        z=p.ZONE(board);z.SetLayer(layer);z.SetNet(board.FindNet(net));z.SetLocalClearance(p.FromMM(.2));z.SetMinThickness(p.FromMM(.15));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        outline=z.Outline();outline.NewOutline()
        for x,y in [(100.4,70.4),(129.6,70.4),(129.6,116.3),(100.4,116.3)]:outline.Append(p.FromMM(x),p.FromMM(y))
        board.Add(z)
    return s.report

if __name__=='__main__':
    import argparse
    from route_card_a3 import fill_zones_guarded
    a=argparse.ArgumentParser();a.add_argument('--input',required=True);a.add_argument('--output',required=True);args=a.parse_args()
    b=p.LoadBoard(args.input);report=prepare(b);fill_zones_guarded(b);p.SaveBoard(args.output,b)
    import shutil
    for ext in ['.kicad_pro','.kicad_dru']:
        src=Path(args.input).with_suffix(ext)
        if src.exists():shutil.copy2(src,Path(args.output).with_suffix(ext))
    Path(args.output).with_suffix('.support.json').write_text(json.dumps(report,indent=2)+'\n')
