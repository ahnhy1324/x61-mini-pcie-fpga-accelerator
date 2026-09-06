"""Fixed USB2 and crystal pre-routes; operates on an in-memory board only.

USB-C has interleaved duplicated contacts. Two DM escape vias and one common
DP via resolve the crossing, with equal active paths for either insertion.
No live PCB is loaded or saved by this module.
"""
import math
import heapq
import json
from pathlib import Path
import pcbnew as p

FIXED_PLACEMENTS = {
    'U11': (115.0, 86.55, 270, 'B'),
    'D4': (114.25, 78.55, 90, 'B'),
    'R44': (115.55, 80.55, 270, 'B'),
    'R45': (114.45, 80.55, 270, 'B'),
    'Y1': (110.5, 79.7, 90, 'B'),
    'C107': (109.25, 82.5, 180, 'B'),
    'C108': (113.18, 80.55, 270, 'B'),
}
RESERVED_CORRIDORS = [
    ('B', (113.7, 77.45, 116.3, 82.5), 'USB ESD and paired route'),
    ('B', (109.2, 78.1, 113.65, 82.6), 'USB crystal loop'),
    ('F', (113.85, 76.95, 116.0, 77.9), 'USB-C duplicated-contact fanout'),
]
OWNED_NETS = {'USB_DP_PORT', 'USB_DM_PORT', 'USB_DP', 'USB_DM', 'USB_XI', 'USB_XO'}
WIDTH = .143
GAP = .150
VIA_DIA = .4
VIA_DRILL = .2


def point(q):
    return p.VECTOR2I(p.FromMM(q[0]), p.FromMM(q[1]))


def length(points):
    return sum(math.dist(a,b) for a,b in zip(points, points[1:]))


def prepare(board):
    traversal=p.ToMM(board.GetDesignSettings().GetBoardThickness())
    report = {'geometry': 'USB2 90 ohm target, outer width .143 / edge gap .150 mm',
              'fixed_placements': FIXED_PLACEMENTS, 'paths': [], 'vias': [],
              'connector_stub_definition': f'PCB contact-pad center to branch point, including nominal {traversal:.6f} mm through-via traversal; connector internal contact length excluded'}
    fps={f.GetReference():f for f in board.GetFootprints()}
    def pad(ref,num):
        return next(a for a in fps[ref].Pads() if a.GetNumber()==str(num))
    def padxy(ref,num):
        v=pad(ref,num).GetPosition();return (p.ToMM(v.x),p.ToMM(v.y))
    for ref,(x,y,angle,side) in FIXED_PLACEMENTS.items():
        f=fps[ref]
        if math.dist((p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y)),(x,y))>1e-5 or abs((f.GetOrientationDegrees()-angle+180)%360-180)>1e-5 or f.GetLayer()!=p.B_Cu:
            raise ValueError(f'USB fixed placement required: {ref} {(x,y,angle,side)}')
    for pin,net in [(10,'USB_DP_PORT'),(9,'USB_DM_PORT'),(7,'USB_CC1'),(6,'USB_CC2')]:
        if pad('D4',pin).GetNetname()!=net:
            raise ValueError(f'D4 optional flow-through pad {pin} must be passive and connected to {net} in schematic and PCB')
    if any(t.GetNetname() in OWNED_NETS for t in board.GetTracks()):
        raise ValueError('USB-owned copper already exists; rerun only on the clean staged board')
    def route(net, pts, layer=p.B_Cu, width=WIDTH, label=''):
        pts=[tuple(q) for q in pts]
        for a,b in zip(pts,pts[1:]):
            if math.dist(a,b)<1e-7:continue
            t=p.PCB_TRACK(board);t.SetStart(point(a));t.SetEnd(point(b));t.SetWidth(p.FromMM(width));t.SetLayer(layer);t.SetNet(board.FindNet(net));board.Add(t)
        report['paths'].append({'net':net,'label':label,'layer':board.GetLayerName(layer),'width_mm':width,'points_mm':pts,'length_mm':length(pts)})
        return length(pts)
    def via(net,q,label):
        v=p.PCB_VIA(board);v.SetPosition(point(q));v.SetWidth(p.FromMM(VIA_DIA));v.SetDrill(p.FromMM(VIA_DRILL));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(board.FindNet(net));board.Add(v)
        report['vias'].append({'net':net,'xy_mm':q,'diameter_mm':VIA_DIA,'drill_mm':VIA_DRILL,'label':label})
    # Each connector polarity has a symmetric branch. The two DM vias sit
    # wholly beyond the end of the SMT pad; these are dogbones, not via-in-pad.
    dp_branch={}
    dp_branch['A6']=route('USB_DP_PORT',[padxy('J3','A6'),(115.75,77.35),(115.40,77.70),(115.25,77.70)],p.F_Cu,label='A6 branch')
    dp_branch['B6']=route('USB_DP_PORT',[padxy('J3','B6'),(114.75,77.35),(115.10,77.70),(115.25,77.70)],p.F_Cu,label='B6 branch')
    via('USB_DP_PORT',(115.25,77.70),'Common DP F-to-B')
    dp_common=route('USB_DP_PORT',[(115.25,77.70),padxy('D4',10)],label='DP ESD approach')
    dm_branch={}
    for pin,x,bend_x in [('A7',114.25,114.40),('B7',115.25,115.10)]:
        a=route('USB_DM_PORT',[padxy('J3',pin),(x,77.13)],p.F_Cu,label=pin+' dogbone')
        via('USB_DM_PORT',(x,77.13),pin+' F-to-B')
        c=route('USB_DM_PORT',[(x,77.13),(bend_x,77.13),(114.75,77.48)],label=pin+' branch')
        dm_branch[pin]=a+c
    dm_common=route('USB_DM_PORT',[(114.75,77.48),padxy('D4',9)],label='DM ESD approach')
    via('GND',(113.7,77.50),'USB connector return stitch')
    via('GND',(116.15,77.55),'USB connector return stitch')
    through={}
    for n,a,z in [('USB_DP_PORT',10,1),('USB_DM_PORT',9,2),('USB_CC1',7,4),('USB_CC2',6,5)]:
        through[n]=route(n,[padxy('D4',a),padxy('D4',z)],label='TI permitted ESD flow-through')
    # The resistor fanouts are mirror images. Coupled sections use the
    # specified 0.293 mm center spacing; SMT launches necessarily spread.
    post={}
    for net,r,esd,sign in [('USB_DP_PORT','R44',1,1),('USB_DM_PORT','R45',2,-1)]:
        q=lambda dx,y:(115+sign*dx,y)
        post[net]=route(net,[padxy('D4',esd),q(.25,79.10),q(.1465,79.2035),q(.1465,79.35),q(.55,79.7535),padxy(r,1)],label='ESD to optional zero-ohm link')
    downstream={}
    for net,r,ftpin,sign in [('USB_DP','R44',7,1),('USB_DM','R45',6,-1)]:
        q=lambda dx,y:(115+sign*dx,y)
        downstream[net]=route(net,[padxy(r,2),q(.55,81.20),q(.1465,81.6035),q(.1465,82.00),q(.25,82.1035),padxy('U11',ftpin)],label='Link to FT232H differential input')
    # Use route through each pad's actual center, counting the component span
    # separately from copper so resistor body/pad discontinuities are explicit.
    bridge=math.dist(padxy('R44',1),padxy('R44',2))
    pair={}
    for ori,dp,dm in [('A','A6','A7'),('B','B6','B7')]:
        lp=dp_branch[dp]+traversal+dp_common+through['USB_DP_PORT']+post['USB_DP_PORT']+bridge+downstream['USB_DP']
        lm=dm_branch[dm]+traversal+dm_common+through['USB_DM_PORT']+post['USB_DM_PORT']+bridge+downstream['USB_DM']
        pair[ori]={'DP_pad':dp,'DM_pad':dm,'DP_mm':lp,'DM_mm':lm,'skew_mm':abs(lp-lm),'vias_each_active_path':1}
    report['active_orientation_paths']=pair
    report['inactive_contact_stubs_mm']={'DP':dp_branch,'DM':{k:v+traversal for k,v in dm_branch.items()}}
    if any(v['skew_mm']>.127 for v in pair.values()):raise ValueError(('USB insertion-path skew exceeds .127 mm',pair))
    # 12 MHz oscillator loop: separate from the USB differential channel.
    route('USB_XI',[padxy('Y1',1),(109.65,82.05),(112.25,82.05),padxy('U11',1)],width=.15,label='12 MHz XI')
    route('USB_XI',[(109.65,82.05),(109.73,82.13),padxy('C107',1)],width=.15,label='XI load-cap branch')
    # Explicitly split the fixed trace at the capacitor T-junction: Specctra
    # import must see a common endpoint as well as the coincident copper.
    route('USB_XO',[padxy('Y1',3),(112.60,78.60),(112.60,80.07),(112.60,82.00),(112.75,82.15),padxy('U11',2)],width=.15,label='12 MHz XO')
    route('USB_XO',[(112.60,80.07),padxy('C108',1)],width=.15,label='XO load-cap branch')
    if str(fps['Y1'].GetFPID().GetLibItemName())!='Crystal_ABM8N_3225_USB':
        raise ValueError('Y1 must use the reviewed local crystal outline derivative')
    report['crystal_copper_lengths_mm']={n:sum(v['length_mm'] for v in report['paths'] if v['net']==n) for n in ('USB_XI','USB_XO')}
    return report


def verify(board):
    """Independent shortest-path readback of actual saved copper and pad coordinates.

    Does not reuse prepare()'s waypoint lists or its reported lengths. Copper
    centerlines are split at every same-net endpoint; through vias contribute
    the board thickness and each zero-ohm link contributes its pad-center span.
    """
    fps={f.GetReference():f for f in board.GetFootprints()}
    thickness=p.ToMM(board.GetDesignSettings().GetBoardThickness())
    from card_stack_profiles import card_profile
    profile=card_profile(board)
    if not .9<=thickness<=1.1:raise ValueError('USB nominal through-via path is outside the card thickness envelope')
    def xy(q):return (round(p.ToMM(q.x),6),round(p.ToMM(q.y),6))
    def pad(ref,n):return next(a for a in fps[ref].Pads() if a.GetNumber()==str(n))
    def pn(ref,n):
        a=pad(ref,n);return (a.GetNetname(),*xy(a.GetPosition()),p.B_Cu if a.IsOnLayer(p.B_Cu) else p.F_Cu)
    allowed={'USB_DP_PORT','USB_DM_PORT','USB_DP','USB_DM'}
    segments=[];vias=[];nodes=set();graph={}
    for t in board.GetTracks():
        net=t.GetNetname()
        if net not in allowed:continue
        if isinstance(t,p.PCB_VIA):
            assert t.GetViaType()==p.VIATYPE_THROUGH and t.TopLayer()==p.F_Cu and t.BottomLayer()==p.B_Cu,'USB path requires the reviewed F/B through-via span'
            q=xy(t.GetPosition());a=(net,*q,p.F_Cu);z=(net,*q,p.B_Cu);vias.append((a,z));nodes|={a,z}
        else:
            assert t.GetLayer() in (p.F_Cu,p.B_Cu),'USB active path moved to an unreviewed inner layer'
            a=(net,*xy(t.GetStart()),t.GetLayer());z=(net,*xy(t.GetEnd()),t.GetLayer());segments.append((a,z));nodes|={a,z}
    for ref,numbers in [('J3',['A6','B6','A7','B7']),('D4',[1,2,9,10]),('R44',[1,2]),('R45',[1,2]),('U11',[6,7])]:
        for n in numbers:nodes.add(pn(ref,n))
    def edge(a,z,d,kind):
        graph.setdefault(a,[]).append((z,d,kind));graph.setdefault(z,[]).append((a,d,kind))
    for a,z in segments:
        dx,dy=z[1]-a[1],z[2]-a[2];ll=dx*dx+dy*dy
        if ll<1e-16:continue
        on=[]
        for q in nodes:
            if q[0]!=a[0] or q[3]!=a[3]:continue
            tx,ty=q[1]-a[1],q[2]-a[2];u=(tx*dx+ty*dy)/ll
            if -.000001<=u<=1.000001 and abs(tx*dy-ty*dx)/math.sqrt(ll)<.000002:on.append((u,q))
        on.sort()
        for (_,v),(_,w) in zip(on,on[1:]):edge(v,w,math.dist(v[1:3],w[1:3]),'copper')
    for a,z in vias:edge(a,z,thickness,'via')
    for ref in ['R44','R45']:
        a,z=pn(ref,1),pn(ref,2);edge(a,z,math.dist(a[1:3],z[1:3]),'component')
    def shortest(a,z):
        queue=[(0,a)];dist={a:0};prev={}
        while queue:
            d,n=heapq.heappop(queue)
            if d!=dist[n]:continue
            if n==z:
                kinds=[]
                while n!=a:
                    n,k=prev[n];kinds.append(k)
                return d,kinds.count('via')
            for v,w,k in graph.get(n,[]):
                nd=d+w
                if nd<dist.get(v,math.inf):dist[v]=nd;prev[v]=(n,k);heapq.heappush(queue,(nd,v))
        raise ValueError(f'USB copper path is disconnected: {a} -> {z}')
    result={'method':'Independent graph from loaded PCB tracks/vias and pad coordinates',
            'measurement':'Pad-center copper centerline, nominal via traversal and zero-ohm component span; no connector internal lengths',
            'board_thickness_mm':thickness,'stack_profile':profile.name,
            'via_model_scope':'Nominal geometric board-thickness traversal, equal one through-via per active DP/DM path; not a propagation-delay or impedance qualification.',
            'orientations':{},'inactive_stubs_mm':{}}
    for ori,positive,negative in [('A','A6','A7'),('B','B6','B7')]:
        lp,vp=shortest(pn('J3',positive),pn('U11',7));lm,vm=shortest(pn('J3',negative),pn('U11',6))
        result['orientations'][ori]={'DP_mm':lp,'DM_mm':lm,'skew_mm':abs(lp-lm),'DP_vias':vp,'DM_vias':vm}
        if abs(lp-lm)>.127 or vp!=vm or vp!=1:raise ValueError(('USB active path mismatch',result))
    for n in ['A6','B6','A7','B7']:
        q=('USB_DP_PORT',115.25,77.7,p.F_Cu) if n.endswith('6') else ('USB_DM_PORT',114.75,77.48,p.B_Cu)
        result['inactive_stubs_mm'][n]=shortest(pn('J3',n),q)[0]
    result['status']='USB_CENTRELINE_GRAPH_PASS'
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Read-only USB copper graph verification; routing uses prepare(board) from the parent pipeline.')
    parser.add_argument('--verify',type=Path,required=True,help='Existing routed PCB to inspect')
    parser.add_argument('--report',type=Path,required=True,help='JSON result path')
    args=parser.parse_args()
    data=verify(p.LoadBoard(str(args.verify)))
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data,indent=2))
