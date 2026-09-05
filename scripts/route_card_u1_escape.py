"""Bounded U1-only escape repair using separate copper/hole via checks.

No source file is changed. prepare(board) appends only local 0.125mm F.Cu
routes and explicitly reported 0.4/0.2mm through vias. The existing support
helper remains untouched; native DRC and rail IR checks are still required.
"""
from pathlib import Path
import argparse,collections,hashlib,json,math,sys
import pcbnew as p
from pcb_drill_geometry import has_drilled_hole
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/routing-deps'))
from shapely.geometry import Point,LineString
from shapely import union_all
from route_card_support import Support,xy,pos,name,pad_geometry,one_bend_paths
from route_card_local_sense import _path as grid_path,_length

TARGETS=('K6','H13','J13','H7','L6','L7','M6','P6','T8','T10','T7')
WIDTH=.125
RAIL_CURRENT={'CORE_1V1':.9,'IO_1V8':.1,'AUX_2V5':.08,'RX_1V1':.03,'TX_1V1':.06,'SERDES_1V1':.1,'SERDES_2V5':.04}

def native_via(board,pad):
    board.BuildConnectivity();c=board.GetConnectivity();pending=list(c.GetConnectedTracks(pad));seen=set()
    while pending:
        t=pending.pop();key=t.m_Uuid.AsString()
        if key in seen or t.GetNetCode()!=pad.GetNetCode():continue
        seen.add(key)
        # GetConnectedTracks returns PCB_TRACK wrappers even for real vias.
        if t.Type()==p.PCB_VIA_T:return p.Cast_to_PCB_VIA(t)
        pending.extend(c.GetConnectedTracks(t))
        for d in c.GetConnectedPads(t):
            if d.GetNetCode()==pad.GetNetCode():pending.extend(c.GetConnectedTracks(d))
    return None

class ViaGeometry:
    def __init__(self,board,router,net):
        self.b=board;self.r=router;self.net=net;foreign=[];holes=[]
        for pad,shape in router.pad_shapes:
            if name(pad)!=net:foreign.append(shape)
            if has_drilled_hole(pad):
                # THT/NPTH obstacles include their actual hole envelope.
                d=pad.GetDrillSize();holes.append((xy(pad.GetPosition()),max(p.ToMM(d.x),p.ToMM(d.y))/2,name(pad)))
        for nets,layer,shape in router.footprint_copper:
            if net not in nets:foreign.append(shape)
        for t in board.GetTracks():
            if isinstance(t,p.PCB_VIA):
                holes.append((xy(t.GetPosition()),p.ToMM(t.GetDrillValue())/2,name(t)))
                if name(t)!=net:foreign.append(Point(*xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(p.F_Cu))/2,quad_segs=24))
            elif name(t)!=net:
                foreign.append(LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2,quad_segs=16))
        self.foreign=union_all(foreign);self.holes=holes
    def legal(self,q):
        pt=Point(*q)
        # New drill radius .1 + hole-to-foreign-copper .255 dominates
        # new copper radius .2 + copper clearance .128.
        if pt.distance(self.foreign)<.355:return False
        for center,radius,net in self.holes:
            # Existing foreign drill to NEW copper, plus hole-to-hole for all.
            limit=radius+(.455 if net!=self.net else .355)
            if math.dist(q,center)<limit:return False
        if not self.r.region.covers(pt.buffer(.2)):return False
        return True

def prepare(board,targets=TARGETS,max_lead_mm=6.4,max_new_via_radius_mm=2.0):
    assert 0.1<=max_new_via_radius_mm<=4.0
    pads={d.GetNumber():d for f in board.GetFootprints() if f.GetReference()=='U1' for d in f.Pads()}
    router=Support(board);report={'status':'U1_ESCAPE_CANDIDATE','connections':[],'already_connected':[],'failed':[],'filled_capped_via_in_pad':[],'width_mm':WIDTH,'max_search_path_mm':max_lead_mm,'max_new_via_radius_mm':max_new_via_radius_mm}
    for pin in targets:
        pad=pads[pin];net=name(pad);q=xy(pad.GetPosition());existing=native_via(board,pad)
        if existing is not None:
            report['already_connected'].append({'pad':pin,'net':net,'via_mm':xy(existing.GetPosition())});continue
        obs=router.obstacles(net)[p.F_Cu];check=ViaGeometry(board,router,net)
        own=sorted([t for t in board.GetTracks() if isinstance(t,p.PCB_VIA) and name(t)==net],key=lambda v:math.dist(q,xy(v.GetPosition())))
        choices=[];legal_new=[]
        def propose(dst,kind,search=False):
            paths=one_bend_paths(q,dst)
            path=next((v for v in paths if LineString(v).distance(obs)>=.128+WIDTH/2),None) if math.dist(q,dst)>1e-7 else [q,dst]
            if path is None and search:path=grid_path(q,dst,obs,step=.01)
            if path is not None and _length(path)<=max_lead_mm and router.region.covers(LineString(path).buffer(WIDTH/2)):
                choices.append((_length(path),dst,kind,path))
        # First exhaust sub-millimetre via-in-pad/near-pad choices. This avoids
        # choosing a multi-mm shared via merely to save one drill.
        for v in own:
            dst=xy(v.GetPosition())
            if math.dist(q,dst)<=.8:propose(dst,'shared via')
        offsets=[(0.,0.)]+sorted([(i*.01,j*.01) for i in range(-9,10) for j in range(-9,10) if 0<i*i+j*j<=81],key=lambda q:math.hypot(*q))
        steps=math.ceil(max_new_via_radius_mm/.05)
        offsets+=sorted([(i*.05,j*.05) for i in range(-steps,steps+1) for j in range(-steps,steps+1) if .09<math.hypot(i*.05,j*.05)<=max_new_via_radius_mm],key=lambda q:math.hypot(*q))
        for dx,dy in offsets:
            dst=(round(q[0]+dx,6),round(q[1]+dy,6))
            if not check.legal(dst):continue
            legal_new.append(dst)
            propose(dst,'new via')
            if choices and min(v[0] for v in choices)<=math.hypot(dx,dy)+1e-7:break
        if not choices:
            # Several post-decoupling openings are narrower than the coarse
            # 50um search grid. Refine nearby candidates without relaxing any
            # physical clearance or moving an existing object.
            fine=sorted([(i*.01,j*.01) for i in range(-120,121) for j in range(-120,121) if .09<math.hypot(i*.01,j*.01)<=1.2],key=lambda q:math.hypot(*q))
            for dx,dy in fine:
                dst=(round(q[0]+dx,6),round(q[1]+dy,6))
                if not check.legal(dst):continue
                legal_new.append(dst);propose(dst,'new via')
                if choices:break
        if not choices:
            for dst in legal_new[:24]:
                propose(dst,'new via',search=True)
                if choices:break
        if not choices:
            # A multi-bend local path can traverse the .8mm BGA channels.
            for v in own:
                dst=xy(v.GetPosition())
                if math.dist(q,dst)>max_lead_mm:break
                propose(dst,'shared via multi-bend',search=True)
                if choices:break
        else:
            # A new via requiring a detour can be longer than a nearby shared
            # via with a multi-bend escape. Compare those lower-bound choices.
            for v in own:
                dst=xy(v.GetPosition())
                if math.dist(q,dst)>min(c[0] for c in choices):break
                propose(dst,'shared via multi-bend',search=True)
        if not choices:
            report['failed'].append({'pad':pin,'net':net,'pad_mm':q});print('U1 escape failed',pin,net,flush=True);continue
        length,dst,kind,path=min(choices,key=lambda row:row[0])
        if kind=='new via':
            router.via(pad.GetNet(),dst)
            overlap=[(d.GetParentFootprint().GetReference(),d.GetNumber()) for d,shape in router.pad_shapes if Point(*dst).distance(shape)<.201 and not has_drilled_hole(d)]
            if overlap:
                report['filled_capped_via_in_pad'].append({'ref':'U1','pad':pin,'net':net,'xy_mm':dst,'drill_mm':.2,'copper_diameter_mm':.4,'overlapping_SMT_pads':overlap})
        router.track_path(pad,path,WIDTH)
        rho=1.724e-8*(1+.00393*65);resistance=length*rho*.001/(.125e-3*.035e-3)
        current=RAIL_CURRENT.get(net);drop=None if current is None else resistance*current*1000
        report['connections'].append({'ref':'U1','pad':pin,'net':net,'kind':kind,'pad_mm':q,'via_mm':dst,'waypoints_mm':path,'lead_mm':length,'width_mm':WIDTH,
          'ir_model':{'temperature_C':85,'copper_um':35,'resistance_mohm':resistance*1000,'whole_rail_branch_current_A':current,'drop_mV':drop,'equal_ball_sharing_assumed':False,'excludes':'via/plane/GND/contact/transient impedance'},
          'core_rising_margin_warning':net=='CORE_1V1' and drop>4.542,'exceeds_original_3p2mm_local_limit':length>3.2})
        print('U1 escape',pin,net,kind,round(length,4),'mm',flush=True)
    report['native_connected']=[{'pad':pin,'pass':native_via(board,pads[pin]) is not None} for pin in targets]
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    from route_card_a3 import track_key,pad_keys,save,sha
    before=sha(a.input);b=p.LoadBoard(str(a.input));copper=collections.Counter(track_key(t) for t in b.GetTracks());pads=pad_keys(b)
    report=prepare(b);assert not(copper-collections.Counter(track_key(t) for t in b.GetTracks()));assert pads==pad_keys(b)
    save(b,a.output,a.input);assert sha(a.input)==before
    report['input_sha256']=before;report['output_sha256']=sha(a.output);report['original_copper_preserved']=True;report['pads_unchanged']=True
    a.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
