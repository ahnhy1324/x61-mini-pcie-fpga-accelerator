"""A3 fixed power clusters and reviewed local power routing.

Placement coordinates are consumed by the root placement generator. This
module never saves the live PCB. TPS62825 data: TI SLVSEF9I 8.4.1/Fig8-49;
TPS62162 data: TI SLVSAM2 11.1/Fig42. No generic autorouter sign-off is implied.
"""
from pathlib import Path
import collections, hashlib, itertools, json, math, sys
import pcbnew as p

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'build/card-power'
sys.path.insert(0,str(ROOT/'build/routing-deps'))

GROUPS=[
    {'u':'U4','xy':(104.5,80.5),'cin':'C7','l':'L1','cout':['C8','C9'],'rt':'R6','rb':'R7','cff':'C6','out':'IO_1V8'},
    {'u':'U3','xy':(114.0,81.0),'cin':'C11','l':'L2','cout':['C12','C13','C14'],'rt':'R9','rb':'R10','cff':'C10','out':'CORE_1V1'},
    {'u':'U5','xy':(123.5,80.5),'cin':'C16','l':'L3','cout':['C17','C18'],'rt':'R11','rb':'R12','cff':'C15','out':'RAW_2V5'},
]

def placements():
    """ref -> (x_mm, y_mm, angle_degrees, 'F'|'B')."""
    out={}
    for g in GROUPS:
        x,y=g['xy'];out[g['u']]=(x,y,0,'F')
        out[g['cin']]=(x+2.10,y,270,'F')
        out[g['l']]=(x+4.45,y,0,'F')
        for i,ref in enumerate(g['cout']):out[ref]=(x+1.3+1.60*i,y+3.20,270,'F')
        out[g['rt']]=(x-1.55,y+2.55,90,'F')
        out[g['rb']]=(x-2.45,y+.6,180,'F')
        out[g['cff']]=(x-.2,y+2.55,90,'F')
    out.update({
        'U32':(102.85,79.0,180,'B'),
        'L4':(101.95,81.65,270,'B'),
        'C132':(105.55,79.0,90,'B'),
        'C137':(107.65,77.9,90,'B'),
        'C139':(105.75,82.55,90,'B'),
        'C133':(101.51,84.7,270,'B'),
        'C138':(103.61,84.7,270,'B'),
    })
    return out

def reservations():
    """Local copper/sense areas, separate from physical courtyard envelopes."""
    return [
        ('F',(101.0,78.95,110.3,85.3),'U4 IO regulator local power and feedback'),
        ('F',(110.5,79.45,119.8,85.8),'U3 CORE regulator local power and feedback'),
        ('F',(120.0,78.95,129.3,85.3),'U5 AUX regulator local power and feedback'),
        ('B',(100.5,76.15,108.75,86.6),'U32 USB regulator local power and VOS'),
    ]

def xy(q):return(p.ToMM(q.x),p.ToMM(q.y))
def pos(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def short(d):return d.GetNetname().rsplit('/',1)[-1]

def placement_audit(board):
    """Euclidean pad distances are lower bounds, not already-routed lengths."""
    fps={f.GetReference():f for f in board.GetFootprints()}
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    def dist(a,z):return math.dist(xy(pads[a].GetPosition()),xy(pads[z].GetPosition()))
    out=[]
    for g in GROUPS:
        u=g['u'];c=g['cin'];l=g['l']
        out.append({'ic':u,'input_capacitor':c,
            'input_vin_distance_mm':dist((u,'6'),(c,'1')),
            'input_ground_distance_mm':dist((u,'4'),(c,'2')),
            'input_two_lead_lower_bound_mm':dist((u,'6'),(c,'1'))+dist((u,'4'),(c,'2')),
            'sw_to_inductor_mm':dist((u,'5'),(l,'1')),
            'fb_to_top_resistor_mm':dist((u,'3'),(g['rt'],'2')),
            'fb_to_bottom_resistor_mm':dist((u,'3'),(g['rb'],'1')),
            'fb_to_feedforward_mm':dist((u,'3'),(g['cff'],'2')),
            'output_capacitors':[{'ref':ref,'inductor_out_mm':dist((l,'2'),(ref,'1')),'ic_ground_mm':dist((u,'4'),(ref,'2'))} for ref in g['cout']]})
    out.append({'ic':'U32','input_capacitor':'C132',
        'input_vin_distance_mm':dist(('U32','2'),('C132','1')),
        'input_ground_distance_mm':dist(('U32','1'),('C132','2')),
        'input_two_lead_lower_bound_mm':dist(('U32','2'),('C132','1'))+dist(('U32','1'),('C132','2')),
        'sw_to_inductor_mm':dist(('U32','7'),('L4','1')),
        'vos_to_primary_output_cap_mm':dist(('U32','6'),('C133','1'))})
    return {'basis':'Euclidean pad-centre distance lower bounds on current placement; no maximum mm limit is invented from TI guidelines.',
        'regulators':out,'sources':['https://www.ti.com/lit/ds/symlink/tps62825.pdf','https://www.ti.com/lit/ds/symlink/tps62160.pdf']}

class PowerRoutes:
    def __init__(self,b):
        self.b=b;self.pads={(f.GetReference(),d.GetNumber()):d for f in b.GetFootprints() for d in f.Pads() if d.GetNumber()}
        self.nets={short(d):d.GetNet() for d in b.GetPads() if d.GetNetname()};self.paths=[];self.tracks=[];self.keys=set()
    def pad(self,ref,pin):return xy(self.pads[ref,str(pin)].GetPosition())
    def via(self,net,q):
        v=p.PCB_VIA(self.b);v.SetNet(self.nets[net]);v.SetPosition(pos(q))
        v.SetWidth(p.FromMM(.4));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu)
        self.b.Add(v);return v
    def path(self,net,qs,layer,width=.3,kind='power'):
        for a,z in zip(qs,qs[1:]):
            if math.dist(a,z)<1e-6:continue
            key=(net,layer,width,tuple(sorted([tuple(a),tuple(z)])))
            if key in self.keys:continue
            self.keys.add(key)
            t=p.PCB_TRACK(self.b);t.SetNet(self.nets[net]);t.SetLayer(layer);t.SetWidth(p.FromMM(width));t.SetStart(pos(a));t.SetEnd(pos(z));self.b.Add(t)
            self.tracks.append(t)
            self.paths.append({'net':net,'layer':self.b.GetLayerName(layer),'width_mm':width,'points_mm':[a,z],'kind':kind})
    def split_at_junctions(self):
        """Make intermediate pad/trace/via contacts explicit DSN vertices."""
        nodes=collections.defaultdict(set)
        for pad in self.b.GetPads():
            for layer in (p.F_Cu,p.B_Cu):
                if pad.IsOnLayer(layer):nodes[short(pad),layer].add(xy(pad.GetPosition()))
        for t in self.b.GetTracks():
            if isinstance(t,p.PCB_VIA):
                for layer in (p.F_Cu,p.B_Cu):nodes[short(t),layer].add(xy(t.GetPosition()))
            else:
                nodes[short(t),t.GetLayer()].update([xy(t.GetStart()),xy(t.GetEnd())])
        old=list(zip(self.tracks,self.paths));self.tracks=[];self.paths=[];self.keys=set()
        for t,item in old:
            a=xy(t.GetStart());z=xy(t.GetEnd());dx=z[0]-a[0];dy=z[1]-a[1];length2=dx*dx+dy*dy;cuts=[(0,a),(1,z)]
            for q in nodes[item['net'],t.GetLayer()]:
                fraction=((q[0]-a[0])*dx+(q[1]-a[1])*dy)/length2
                if 1e-7<fraction<1-1e-7 and abs((q[0]-a[0])*dy-(q[1]-a[1])*dx)/math.sqrt(length2)<.000002:cuts.append((fraction,q))
            self.b.Remove(t);t.thisown=False
            self.path(item['net'],[q for _,q in sorted(set(cuts))],t.GetLayer(),item['width_mm'],item['kind'])

def prepare(board):
    """Add the local loops, leaving global power feed/distribution to root.

    Source board positions must come from placements(). Validate candidate DRC
    before integrating. No existing copper, pad, footprint or zone is removed.
    """
    r=PowerRoutes(board);fps={f.GetReference():f for f in board.GetFootprints()}
    for ref,(x,y,rot,side) in placements().items():
        assert ref in fps,('Missing power component',ref)
        assert math.dist(xy(fps[ref].GetPosition()),(x,y))<.001,('Power placement changed',ref)
        assert fps[ref].IsFlipped()==(side=='B'),('Power face changed',ref)
        assert abs((fps[ref].GetOrientationDegrees()-rot+180)%360-180)<.001,('Power rotation changed',ref)
    for g in GROUPS:
        expected={(g['u'],'4'):'GND',(g['u'],'5'):'SW_'+g['u'],(g['u'],'6'):'VIN_PROTECTED',
            (g['u'],'3'):'FB_'+g['u'],(g['cin'],'1'):'VIN_PROTECTED',(g['cin'],'2'):'GND',
            (g['l'],'1'):'SW_'+g['u'],(g['l'],'2'):g['out'],(g['rt'],'1'):g['out'],(g['rt'],'2'):'FB_'+g['u'],
            (g['rb'],'1'):'FB_'+g['u'],(g['rb'],'2'):'GND',(g['cff'],'1'):g['out'],(g['cff'],'2'):'FB_'+g['u']}
        for ref in g['cout']:expected[ref,'1']=g['out'];expected[ref,'2']='GND'
        for pad,net in expected.items():assert short(r.pads[pad])==net,('Changed power net',pad,net)
    for pin,net in {1:'GND',2:'USB_SWITCHED_5V',3:'USB_SWITCHED_5V',4:'GND',5:'GND',6:'USB_MAIN_3V3',7:'USB_BUCK_SW',9:'GND'}.items():
        assert short(r.pads['U32',str(pin)])==net,('Changed USB buck net',pin,net)
    assert not any(short(t) in {'SW_U3','SW_U4','SW_U5','USB_BUCK_SW'} for t in board.GetTracks()),'Power routes already exist; start before local power stage'
    managed=[]
    for g in GROUPS:
        u=g['u'];x,y=g['xy'];c=g['cin'];l=g['l'];out=g['out'];rt=g['rt'];rb=g['rb'];cff=g['cff']
        def q(dx,dy):return(x+dx,y+dy)
        # Input VIN and GND close around the switch pin. The SW trace traverses
        # the clear gap between the two input-capacitor copper lands.
        for net,pin,cp,sign in [('VIN_PROTECTED',6,1,-1),('GND',4,2,1)]:
            r.path(net,[r.pad(u,pin),q(1.05,.7*sign)],p.F_Cu,.3)
            r.path(net,[q(1.05,.7*sign),r.pad(c,cp)],p.F_Cu,.6)
        r.path('SW_'+u,[r.pad(u,5),r.pad(l,1)],p.F_Cu,.3,'switch node')
        first=r.pad(g['cout'][0],1);last=r.pad(g['cout'][-1],1);ind=r.pad(l,2)
        r.path(out,[ind,(ind[0],first[1]),first],p.F_Cu,.8)
        # Sense joins only the first output-capacitor pad. Mark those R/C pads
        # as managed so a later plane fanout does not bypass the Kelvin lead.
        sense=r.pad(cff,1)
        r.path(out,[r.pad(rt,1),sense,q(.55,3.03),q(.55,3.2-.775),first],p.F_Cu,.15,'output-capacitor Kelvin sense')
        managed.extend([(rt,'1'),(cff,'1')])
        fb='FB_'+u
        node=q(-.65,1.2)
        r.path(fb,[r.pad(u,3),node,r.pad(rt,2),r.pad(cff,2)],p.F_Cu,.15,'feedback')
        r.path(fb,[r.pad(rb,1),q(-1.45,.6),node],p.F_Cu,.15,'feedback')
        # Local capacitor ground row; the existing ground-plane fanout stage
        # supplies the short return barrels after these reviewed traces.
        grounds=[r.pad(ref,2) for ref in g['cout']]
        r.path('GND',grounds,p.F_Cu,.8)
    # TPS62162, mirrored B-side pinout. Input-bank power and ground columns
    # are separate; the high-current SW loop runs left of the sensitive VOS.
    r.path('USB_SWITCHED_5V',[r.pad('U32',2),r.pad('U32',3)],p.B_Cu,.25)
    r.path('USB_SWITCHED_5V',[r.pad('U32',2),(104.45,79.3),r.pad('C132',1)],p.B_Cu,.3)
    r.path('GND',[r.pad('U32',1),(104.4,78.05),r.pad('C132',2)],p.B_Cu,.3,'input hot-loop ground')
    spine=107.1
    for ref in ('C132','C137','C139'):
        a=r.pad(ref,1);r.path('USB_SWITCHED_5V',[a,(spine,a[1])],p.B_Cu,.6)
    r.path('USB_SWITCHED_5V',[(spine,r.pad('C137',1)[1]),(spine,r.pad('C139',1)[1])],p.B_Cu,.6)
    # Route around the VOS return at y=80.15 rather than diagonally toward it.
    # The old diagonal passed within 0.128mm of sense copper outside the IC.
    # Keep this node on B.Cu and near the edge; verify its area and spacing
    # in the environmental audit instead of claiming a simulated EMI result.
    r.path('USB_BUCK_SW',[r.pad('U32',7),(100.7,78.75),(100.7,r.pad('L4',1)[1]),r.pad('L4',1)],p.B_Cu,.3,'switch node')
    a=r.pad('L4',2);first=r.pad('C133',1);last=r.pad('C138',1)
    r.path('USB_MAIN_3V3',[a,(a[0],first[1]-.5),first,last],p.B_Cu,.8)
    r.path('GND',[r.pad('C133',2),r.pad('C138',2)],p.B_Cu,.8,'output capacitor ground row')
    r.path('USB_MAIN_3V3',[r.pad('U32',6),(101.3,79.25),(101.3,80.15),(103.3,80.15),(103.3,last[1]),last],p.B_Cu,.15,'VOS Kelvin sense')
    managed.append(('U32','6'))
    # AGND, fixed-output FB and PGND return separately to the exposed-pad star.
    star=r.pad('U32',9)
    for pin in (1,4,5):
        a=r.pad('U32',pin);r.path('GND',[a,(star[0],a[1]),star],p.B_Cu,.2,'local ground star')
        managed.append(('U32',str(pin)))
    # Dedicated wide capacitor-return leads and two parallel ground barrels.
    # Every chosen location is checked against both-side pads and all existing
    # copper, using the same hole-to-copper envelope as the support stage.
    from route_card_support import Support,pad_layer,pad_geometry
    from shapely.geometry import Point,LineString
    from shapely import union_all
    s=Support(board);obs=s.obstacles('GND');all_other=union_all(list(obs.values()));ground_returns=[];thermal=[]
    for ref in [g['cin'] for g in GROUPS]+[q for g in GROUPS for q in g['cout']]+['C132','C137','C139','C133','C138']:
        pad=r.pads[ref,'2'];a=r.pad(ref,2);layer=pad_layer(pad);selected=[]
        # Candidates are outside SMT lands; no open via is silently put in a
        # capacitor land. Lower current C14 has the same return treatment.
        for distance in (.8,.85,.9,1.0,1.2,1.5,1.8,2.2):
            for i in range(32):
                q=(a[0]+distance*math.cos(i*math.pi/16),a[1]+distance*math.sin(i*math.pi/16));pt=Point(*q)
                if not s.region.covers(pt.buffer(.2)) or pt.distance(s.all_pads)<.255 or pt.distance(all_other)<.355:continue
                if any(math.dist(q,xy(v.GetPosition()))<.455 for v in board.GetTracks() if isinstance(v,p.PCB_VIA)):continue
                if LineString([a,q]).distance(obs[layer])<.128+.25:continue
                r.path('GND',[a,q],layer,.5,'parallel capacitor ground return');r.via('GND',q);selected.append(q)
                if len(selected)==2:break
            if len(selected)==2:break
        if len(selected)<2:
            candidates=[]
            for dx,dy in [(0,0)]+[(dx,dy) for dx in [-.25,0,.25] for dy in [-.25,0,.25] if dx or dy]:
                q=(a[0]+dx,a[1]+dy);pt=Point(*q)
                if not pad_geometry(pad).covers(pt.buffer(.201)) or pt.distance(all_other)<.355:continue
                if any(math.dist(q,xy(v.GetPosition()))<.455 for v in board.GetTracks() if isinstance(v,p.PCB_VIA)):continue
                candidates.append(q)
            # Do not greedily put a via at the land centre when that blocks
            # the required second barrel. Evaluate valid symmetric pairs
            # first; the same manufacturing filling/capping requirement holds.
            pairs=[qs for qs in itertools.combinations(candidates,2) if math.dist(*qs)>=.455] if not selected else []
            if pairs:chosen=min(pairs,key=lambda qs:sum(math.dist(a,q) for q in qs))
            else:chosen=sorted(candidates,key=lambda q:math.dist(a,q))[:1]
            for q in chosen:
                r.via('GND',q);selected.append(q)
                thermal.append({'ref':ref,'pad':'2','net':'GND','xy_mm':q,'drill_mm':.2,'copper_diameter_mm':.4,'required_process':'filled and copper capped via in capacitor ground land'})
        # U3 Cin has one valid barrel between the B-side USB differential
        # pair and PLL supply pad. Its input ground loop is direct/wide;
        # borrowing the PLL ground land would be a worse noise-return choice.
        required=2 if ref in [g['cin'] for g in GROUPS] and ref!='C11' else 1
        assert len(selected)>=required,('Required parallel ground returns cannot fit',ref,selected,required)
        ground_returns.append({'ref':ref,'pad':'2','pad_mm':a,'via_centres_mm':selected,'lead_width_mm':.5,'via_mm':{'copper':.4,'drill':.2},
            'single_input_barrel_exception':ref=='C11' and len(selected)==1})
        managed.append((ref,'2'))
    # Soldered exposed pad with two filled/capped thermal ground vias. This is
    # an explicit fabrication requirement, recorded separately from dogbones.
    ep_vias=[]
    for dx,dy in [(0,-.4),(0,.4)]+[(dx,dy) for dy in [-.5,-.25,0,.25,.5] for dx in [0,-.2,.2]]:
        q=(star[0]+dx,star[1]+dy)
        if Point(*q).distance(all_other)<.355:continue
        if any(math.dist(q,xy(v.GetPosition()))<.455 for v in board.GetTracks() if isinstance(v,p.PCB_VIA)):continue
        r.via('GND',q);ep_vias.append(q);thermal.append({'ref':'U32','pad':'9','net':'GND','xy_mm':q,'drill_mm':.2,'copper_diameter_mm':.4,'required_process':'filled and copper capped via in soldered exposed pad'})
        if len(ep_vias)==2:break
    assert len(ep_vias)==2,('U32 requires two exposed-pad thermal vias',ep_vias)
    managed.append(('U32','9'))
    managed.extend((g['u'],'4') for g in GROUPS)
    r.split_at_junctions()
    lengths=collections.defaultdict(float)
    for path in r.paths:lengths[path['net']+' | '+path['kind']]+=math.dist(*path['points_mm'])
    return {'status':'LOCAL_POWER_ROUTING_CANDIDATE_DRC_REVIEW_REQUIRED',
        'managed_pads':managed,'paths':r.paths,'ground_returns':ground_returns,'filled_capped_via_in_pad':thermal,
        'routed_lengths_mm':dict(lengths),'dsn_junctions':'Every intermediate same-net pad centre, track endpoint and via centre on a local segment is explicitly split before fixed DSN export.',
        'single_input_barrel_model':{'ref':'C11','basis':'Conservative DC barrel-only estimate; not an inductance/transient qualification.',
            'length_mm':1.1,'minimum_plating_um_assumed':20,'temperature_c':85,'copper_resistivity_ohm_m':1.724e-8*(1+.00393*65),
            'resistance_mohm':1.724e-8*(1+.00393*65)*.0011/(math.pi*((.0001+.00002)**2-.0001**2))*1000,
            'fabrication_condition':'Confirm >=20um barrel plating; maintain the direct 0.6mm Cin-to-IC ground lead and the output-bank parallel returns.'},
        'remaining':['Global VIN/USB feed and current budget','Filled exposed-pad thermal connection and capacitor ground return vias','Final DRC/FB Kelvin topology and physical startup/load/thermal validation']}

def audit_kelvin(board,report):
    """Read-only physical check, repeat after every general-router import.

    A sense lead may join load copper only inside the selected output cap
    land. Extra same-net tracks/vias/loads touching its remaining copper are
    violations even when KiCad's net-level connectivity reports success.
    """
    from shapely.geometry import Point,LineString
    from shapely import union_all
    from route_card_support import pad_geometry
    pads={(f.GetReference(),d.GetNumber()):d for f in board.GetFootprints() for d in f.Pads() if d.GetNumber()}
    records=[]
    groups=[(g['out'],'output-capacitor Kelvin sense',p.F_Cu,[(g['rt'],'1'),(g['cff'],'1')],(g['cout'][0],'1')) for g in GROUPS]
    groups.append(('USB_MAIN_3V3','VOS Kelvin sense',p.B_Cu,[('U32','6')],('C138','1')))
    for net,kind,layer,managed,attachment in groups:
        paths=[q for q in report['paths'] if q['net']==net and q['kind']==kind]
        assert paths,('Missing Kelvin geometry',net)
        sensitive=union_all([LineString(q['points_mm']).buffer(q['width_mm']/2,quad_segs=16) for q in paths]+[pad_geometry(pads[q]) for q in managed])
        allowed=pad_geometry(pads[attachment]).buffer(.002)
        other=[]
        for t in board.GetTracks():
            if short(t)!=net:continue
            if isinstance(t,p.PCB_VIA):other.append(Point(*xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(p.F_Cu))/2,quad_segs=16));continue
            if t.GetLayer()!=layer:continue
            ends=[xy(t.GetStart()),xy(t.GetEnd())]
            matched=any(abs(p.ToMM(t.GetWidth())-q['width_mm'])<.000001 and all(LineString(q['points_mm']).distance(Point(*end))<.0002 for end in ends) for q in paths)
            if not matched:other.append(LineString(ends).buffer(p.ToMM(t.GetWidth())/2,quad_segs=16))
        for key,pad in pads.items():
            if short(pad)==net and pad.IsOnLayer(layer) and key not in managed:other.append(pad_geometry(pad))
        overlap=sensitive.difference(allowed).intersection(union_all(other)).area
        records.append({'net':net,'kind':kind,'attachment':list(attachment),'sense_endpoint_pads':[list(q) for q in managed],
            'copper_overlap_outside_selected_cap_land_mm2':overlap,'pass':overlap<.000001})
    assert all(q['pass'] for q in records),('Kelvin lead carries another copper branch',records)
    return records

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb')
    ap.add_argument('--route',action='store_true');ap.add_argument('--integrated',action='store_true',help='Include current high-speed/USB and support stages in candidate only')
    args=ap.parse_args()
    BUILD.mkdir(parents=True,exist_ok=True);b=p.LoadBoard(str(args.input));report=placement_audit(b)
    report['source_sha256']=hashlib.sha256(args.input.read_bytes()).hexdigest()
    report['proposed_placements']=placements();report['reservations']=reservations()
    (BUILD/'power-placement-audit-current.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if args.route or args.integrated:
        import route_card_a3 as pipeline
        stages={}
        if args.integrated:
            from route_card_highspeed import apply as hs
            from route_card_usb import prepare as usb
            stages['highspeed']=hs(b);stages['usb']=usb(b)
        stages['power']=prepare(b)
        if args.integrated:
            from route_card_support import prepare as support
            stages['support']=support(b,skip_pads=stages['power']['managed_pads'])
            from split_card_junctions import split_junctions
            stages['native_junctions']=split_junctions(b)
        stages['power']['kelvin_audit']=audit_kelvin(b,stages['power'])
        candidate=BUILD/('integrated.kicad_pcb' if args.integrated else 'candidate.kicad_pcb')
        pipeline.save(b,candidate,args.input)
        report={'source_sha256':report['source_sha256'],'candidate':str(candidate),'candidate_sha256':pipeline.sha(candidate),'stages':stages,'counts':pipeline.count(b)}
        (BUILD/('integrated-report.json' if args.integrated else 'routing-report.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'candidate':report['candidate'],'counts':report['counts']}))
    else:print(json.dumps(report,indent=2))
