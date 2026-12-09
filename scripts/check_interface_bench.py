"""Independent B1 netlist, physical routing and connector-contract checks; not a fabrication pass."""
from pathlib import Path
import json,sys,math,collections,heapq,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"build/routing-deps"))
from shapely.geometry import Polygon,LineString,Point
from shapely import union_all
import xml.etree.ElementTree as ET
import pcbnew as pcb

root = Path(__file__).resolve().parents[1]
cad = root / 'hardware/pcie_interface_bench'
board = pcb.LoadBoard(str(cad / 'pcie_interface_bench.kicad_pcb'))
fps = {f.GetReference(): f for f in board.GetFootprints()}
tree = ET.parse(root / 'build/bench/net.xml')
expected = {(n.get('ref'), n.get('pin')): net.get('name')
            for net in tree.findall('.//nets/net') for n in net.findall('node')}
checked = 0
for ref, f in fps.items():
    for p in f.Pads():
        if not p.GetNumber():
            continue
        assert p.GetNetname() == expected.get((ref, p.GetNumber()), ''), (ref, p.GetNumber())
        checked += 1

def net(ref, pin):
    # Local labels are scoped by the functional sheet; the physical net contract is unchanged.
    return next(p.GetNetname().rsplit('/',1)[-1] for p in fps[ref].Pads() if p.GetNumber() == pin)

def check(ref, mapping):
    for pin, name in mapping.items():
        assert net(ref, pin) == name, (ref, pin, name, net(ref, pin))

check('JM1', {'33':'M_HOST_TX_P', '31':'M_HOST_TX_N', '25':'M_HOST_RX_P',
             '23':'M_HOST_RX_N', '13':'M_CLK_P', '11':'M_CLK_N',
             '22':'M_PERST_N', '7':'M_CLKREQ_N', '1':'M_DUT_WAKE_N',
             '6':'M_1V5', '28':'M_1V5', '48':'M_1V5',
             '36':'M_USB_N', '38':'M_USB_P'})
check('JC1', {'B14':'C_HOST_TX_P', 'B15':'C_HOST_TX_N', 'A16':'C_HOST_RX_P',
             'A17':'C_HOST_RX_N', 'A13':'C_CLK_P', 'A14':'C_CLK_N',
             'A11':'C_PERST_N', 'B11':'C_DUT_WAKE_N', 'A1':'GND',
             'B17':'C_PRSNT_N', 'B31':'C_PRSNT_N', 'B48':'C_PRSNT_N', 'B81':'C_PRSNT_N',
             'A9':'C_3V3', 'A10':'C_3V3', 'B8':'C_3V3', 'B10':'C_AUX',
             'A2':'C_12V', 'A3':'C_12V', 'B1':'C_12V', 'B2':'C_12V', 'B3':'C_12V'})
# Visual Figure 1, official Pi 5 connector specification; host-perspective TX/RX.
for ref, prefix in [('JH1','M'), ('JH2','C')]:
    check(ref, {'3':'GND', '6':'GND', '9':'GND', '12':'GND',
                '4':prefix+'_CLK_P', '5':prefix+'_CLK_N',
                '7':prefix+'_HOST_RX_P', '8':prefix+'_HOST_RX_N',
                '10':prefix+'_HOST_TX_P', '11':prefix+'_HOST_TX_N',
                '13':prefix+'_PWR_EN', '14':prefix+'_DET_WAKE',
                '15':prefix+'_CLKREQ_N', '16':prefix+'_PI_PERST_N'})
    check(ref, {'1':'PI5V_'+prefix,'2':'PI5V_'+prefix})
for top,bottom,prefix in [('R2','R14','M'),('R4','R15','C')]:
    check(top, {'1':'PI5V_'+prefix,'2':prefix+'_DET_WAKE'})
    check(bottom, {'1':prefix+'_DET_WAKE','2':'GND'})
    assert fps[top].GetValue() == '3.6k 1%'
    assert fps[bottom].GetValue() == '6.8k 1%'
assert net('JU1','1').startswith('unconnected-')
assert net('JC1','B12').startswith('unconnected-'), 'CEM uses explicit static host clock request'
assert len([p for p in fps['JC1'].Pads() if p.GetNumber()]) == 164
assert {p.GetNumber() for p in fps['JM1'].Pads() if p.GetNumber()} == {str(n) for n in range(1,53)} | {'MP'}
assert len(fps) == 67
assert len(tree.findall('.//design/sheet')) == 5
assert all(fps[r].GetValue()=='0.01 1% 1W' for r in ['R7','R8','R9','R10','R11'])
assert len(list(board.GetTracks())) > 0, 'B1 requires actual routed copper'
assert len([r for r in fps if r.startswith('H')]) == 6
for prefix in ('M','C'):
    for signal in ('HOST_TX_P','HOST_TX_N','HOST_RX_P','HOST_RX_N','CLK_P','CLK_N'):
        nodes = [n for n in tree.findall('.//nets/net') if n.get('name').rsplit('/',1)[-1] == prefix+'_'+signal][0].findall('node')
        assert len(nodes) == 2, 'No raw high-speed testpoint stub or passive fanout'
# Compare complete pin membership, including all supply/ground and intended NC pins.
contracts=json.loads((cad/'connectivity.json').read_text())['parts']
groups={};actual={}
for part in contracts:
    for pin,name in part['pins'].items():
        key=(part['ref'],pin)
        if name is None:
            assert expected[key].startswith('unconnected-'), ('NC became connected',key)
            continue
        groups.setdefault(name,set()).add(key)
for key,name in expected.items():
    if not name.startswith('unconnected-'):actual.setdefault(name,set()).add(key)
assert {frozenset(v) for v in groups.values()} == {frozenset(v) for v in actual.values()}, 'Physical pin partition changed'
wake_paths = []
for prefix, host, socket, pin, top, bottom, probe, buffer, pull, cap, rail in (
    ('M', 'JH1', 'JM1', '1', 'R2', 'R14', 'TP3', 'U1', 'R16', 'C6', 'M_3V3'),
    ('C', 'JH2', 'JC1', 'B11', 'R4', 'R15', 'TP6', 'U2', 'R17', 'C7', 'C_AUX'),
):
    host_wake = prefix + '_DET_WAKE'
    dut_wake = prefix + '_DUT_WAKE_N'
    assert groups['PI5V_' + prefix] == {(host, '1'), (host, '2'), (top, '1')}
    assert groups[host_wake] == {(host, '14'), (top, '2'), (bottom, '1'), (probe, '1'), (buffer, '4')}
    assert groups[dut_wake] == {(socket, pin), (buffer, '2'), (pull, '2')}
    assert net(buffer, '1').startswith('unconnected-')
    check(buffer, {'3': 'GND', '5': rail})
    check(pull, {'1': rail})
    check(cap, {'1': rail, '2': 'GND'})
    assert fps[pull].GetValue() == '10k 1%'
    assert fps[cap].GetValue() == '100nF 50V X7R'
    assert tree.findtext(f'.//components/comp[@ref="{buffer}"]/fields/field[@name="MPN"]') == '74LVC1G07GV,125'
    wake_paths.append({'host': host, 'socket': socket, 'socket_pin': pin,
                       'host_net': host_wake, 'dut_net': dut_wake, 'bias_rail': rail,
                       'buffer': buffer, 'pullup': pull, 'bypass': cap, 'host_probe': probe})
reset_paths = []
for prefix, host, socket, pin, gate, input_pull, output_pull, cap, probe, en_probe, en_pull in (
    ('M', 'JH1', 'JM1', '22', 'U3', 'R18', 'R19', 'C8', 'TP2', 'TP1', 'R1'),
    ('C', 'JH2', 'JC1', 'A11', 'U4', 'R20', 'R21', 'C9', 'TP5', 'TP4', 'R3'),
):
    host_reset, dut_reset, enable, supply = (
        prefix + suffix for suffix in ('_PI_PERST_N', '_PERST_N', '_PWR_EN', '_3V3'))
    assert groups[host_reset] == {(host, '16'), (input_pull, '1'), (gate, '1')}
    assert groups[dut_reset] == {(socket, pin), (output_pull, '1'), (gate, '4'), (probe, '1')}
    assert groups[enable] == {(host, '13'), (en_pull, '1'), (en_probe, '1'), (gate, '6')}
    check(gate, {'2': 'GND', '3': 'GND', '5': supply})
    check(cap, {'1': supply, '2': 'GND'})
    for resistor in (input_pull, output_pull):
        check(resistor, {'2': 'GND'})
        assert fps[resistor].GetValue() == '10k 1%'
    assert fps[cap].GetValue() == '100nF 50V X7R'
    assert tree.findtext(f'.//components/comp[@ref="{gate}"]/fields/field[@name="MPN"]') == 'SN74LVC1G57DBVR'
    reset_paths.append({'host': host, 'socket': socket, 'socket_pin': pin,
                        'host_net': host_reset, 'dut_net': dut_reset, 'enable': enable,
                        'supply': supply, 'gate': gate, 'bypass': cap, 'dut_probe': probe,
                        'input_pulldown': input_pull, 'output_pulldown': output_pull})
mm=pcb.ToMM
def xy(p):return (mm(p.x),mm(p.y))
def short(t):return t.GetNetname().rsplit('/',1)[-1]
tracks=list(board.GetTracks());vias=[t for t in tracks if isinstance(t,pcb.PCB_VIA)]
planes={}
for layer in [pcb.In1_Cu,pcb.In2_Cu]:
    polys=[]
    for z in board.Zones():
        if not z.IsOnLayer(layer):continue
        assert z.GetNetname()=='GND'
        shape=z.GetFilledPolysList(layer)
        for i in range(shape.OutlineCount()):
            o=shape.COutline(i);holes=[]
            for k in range(shape.HoleCount(i)):
                h=shape.CHole(i,k);holes.append([xy(h.CPoint(j)) for j in range(h.PointCount())])
            polys.append(Polygon([xy(o.CPoint(j)) for j in range(o.PointCount())],holes).buffer(0))
    planes[layer]=union_all(polys)
    assert planes[layer].geom_type=='Polygon','Reference plane split'
assert all(t.GetLayer() in [pcb.F_Cu,pcb.B_Cu] for t in tracks if not isinstance(t,pcb.PCB_VIA))
pair_reports=[];ground_vias=[v for v in vias if short(v)=='GND']
for name in ['M_HOST_TX','M_HOST_RX','M_CLK','C_HOST_TX','C_HOST_RX','C_CLK','M_USB']:
    report={'name':name,'nets':[]}
    for pol in ['P','N']:
        n=name+'_'+pol;ts=[t for t in tracks if short(t)==n];vs=[t for t in ts if isinstance(t,pcb.PCB_VIA)];ls=[t for t in ts if not isinstance(t,pcb.PCB_VIA)]
        # Graph uses physical copper endpoints on each layer, with vias/PTH barrels.
        graph=collections.defaultdict(list)
        def key(q,l):return(l,round(q[0],5),round(q[1],5))
        def edge(a,z):graph[a].append(z);graph[z].append(a)
        for t in ls:edge(key(xy(t.GetStart()),t.GetLayer()),key(xy(t.GetEnd()),t.GetLayer()))
        for v in vs:edge(key(xy(v.GetPosition()),pcb.F_Cu),key(xy(v.GetPosition()),pcb.B_Cu))
        assert sum(len(v)==1 for v in graph.values())==2,(n,'unexpected stub/branch ends')
        assert max(map(len,graph.values()))==2,(n,'branched high-speed copper')
        reached=set();todo=[next(iter(graph))]
        while todo:
            q=todo.pop()
            if q in reached:continue
            reached.add(q);todo+=graph[q]
        assert len(reached)==len(graph),(n,'disconnected copper island')
        near=[min(math.dist(xy(v.GetPosition()),xy(g.GetPosition())) for g in ground_vias) for v in vs]
        assert not near or max(near)<2.2,(n,'missing nearby return via')
        # Connector PTH launch region is reported separately, never asserted as SI-qualified.
        exclusions=[Point(*xy(v.GetPosition())).buffer(.8) for v in vs]
        for p in board.GetPads():
            if short(p)==n:exclusions.append(Point(*xy(p.GetPosition())).buffer(1.6))
        excluded=union_all(exclusions);missing=[]
        for t in ls:
            line=LineString([xy(t.GetStart()),xy(t.GetEnd())]);layer=pcb.In1_Cu if t.GetLayer()==pcb.F_Cu else pcb.In2_Cu
            gap=line.difference(excluded).difference(planes[layer])
            if gap.length>.0001:missing.append({'length_mm':gap.length,'geometry':gap.wkt})
        assert not missing,(n,'reference gap outside the documented launch regions')
        report['nets'].append({'name':n,'length_mm':sum(mm(t.GetLength()) for t in ls),'via_count':len(vs),'maximum_return_via_distance_mm':max(near,default=0),'connector_launch_reference_gap':missing,'copper_graph':'single unbranched path with exactly two ends'})
    report['skew_mm']=abs(report['nets'][0]['length_mm']-report['nets'][1]['length_mm'])
    assert report['skew_mm']<=.127
    assert report['nets'][0]['via_count']==report['nets'][1]['via_count']
    pair_reports.append(report)
# Vias must be outside solderable pads; exact pad bounding boxes are conservative for roundrects.
for v in vias:
    q=Point(*xy(v.GetPosition()));radius=mm(v.GetWidth(pcb.F_Cu))/2
    for p in board.GetPads():
        bb=p.GetBoundingBox()
        from shapely.geometry import box
        geom=Point(*xy(p.GetPosition())).buffer(mm(p.GetSize().x)/2) if p.GetShape()==pcb.PAD_SHAPE_CIRCLE else box(mm(bb.GetX()),mm(bb.GetY()),mm(bb.GetRight()),mm(bb.GetBottom()))
        assert q.distance(geom)>=radius+.149,(short(v),xy(v.GetPosition()),'via overlaps solderable pad clearance',p.GetParentFootprint().GetReference(),p.GetNumber())

def power_paths(net,src_ref,src_pin,dst_ref,dst_pins):
    ts=[t for t in tracks if short(t)==net];graph=collections.defaultdict(list)
    # Conservative DC estimate: 35um Cu at 20C, narrowest overlapping segment,
    # 20um barrel plating assumption. Reports do not replace thermal testing.
    def key(q,l):return(l,round(q[0],5),round(q[1],5))
    def edge(a,z,w):graph[a].append((z,w));graph[z].append((a,w))
    for layer in [pcb.F_Cu,pcb.B_Cu]:
        layer_ts=[t for t in ts if not isinstance(t,pcb.PCB_VIA) and t.GetLayer()==layer]
        segments=[(LineString([xy(t.GetStart()),xy(t.GetEnd())]),mm(t.GetWidth())) for t in layer_ts]
        joined=union_all([g for g,w in segments])
        for line in joined.geoms if hasattr(joined,'geoms') else [joined]:
            points=list(line.coords)
            for a,z in zip(points,points[1:]):
                mid=Point((a[0]+z[0])/2,(a[1]+z[1])/2);width=min(w for g,w in segments if g.distance(mid)<.00002)
                edge(key(a,layer),key(z,layer),.01724*(math.dist(a,z)/1000)/(width*.035))
    for t in ts:
        if isinstance(t,pcb.PCB_VIA):
            q=xy(t.GetPosition());edge(key(q,pcb.F_Cu),key(q,pcb.B_Cu),.01724*.0016/(math.pi*.3*.020))
    pads=[p for p in board.GetPads() if short(p)==net]
    for p in pads:
        q=xy(p.GetPosition());keys=[k for k in list(graph) if p.IsOnLayer(k[0]) and math.dist(q,k[1:])<min(mm(p.GetSize().x),mm(p.GetSize().y))/2+.02]
        for k in keys[1:]:edge(keys[0],k,0)
    source=next(p for p in fps[src_ref].Pads() if p.GetNumber()==src_pin);q=xy(source.GetPosition())
    starts=[k for k in graph if source.IsOnLayer(k[0]) and math.dist(q,k[1:])<min(mm(source.GetSize().x),mm(source.GetSize().y))/2+.02]
    cost={k:0 for k in starts};todo=[(0,k) for k in starts];heapq.heapify(todo)
    while todo:
        g,a=heapq.heappop(todo)
        if cost[a]!=g:continue
        for z,w in graph[a]:
            if g+w<cost.get(z,math.inf):cost[z]=g+w;heapq.heappush(todo,(g+w,z))
    out=[]
    for p in fps[dst_ref].Pads():
        if p.GetNumber() not in dst_pins:continue
        q=xy(p.GetPosition());r=min([g for k,g in cost.items() if p.IsOnLayer(k[0]) and math.dist(q,k[1:])<min(mm(p.GetSize().x),mm(p.GetSize().y))/2+.02],default=math.inf)
        assert math.isfinite(r),(net,'power path missing',p.GetNumber())
        out.append({'pin':p.GetNumber(),'copper_resistance_20C_ohm':r})
    return out
power=[]
for n,r,jp,jpin,dut,pins,current in [('M_3V3','R7','JP1','2','JM1',['2','24','39','41','52'],1),('M_1V5','R8','JP1','3','JM1',['6','28','48'],.375),('C_3V3','R9','JP2','2','JC1',['A9','A10','B8'],1),('C_12V','R10','JP2','3','JC1',['A2','A3','B1','B2','B3'],.5),('C_AUX','R11','JP2','4','JC1',['B10'],.075)]:
    upstream=power_paths(n+'_IN',jp,jpin,r,['1'])[0]['copper_resistance_20C_ohm'];downstream=power_paths(n,r,'2',dut,pins)
    worst=upstream+max(v['copper_resistance_20C_ohm'] for v in downstream)
    power.append({'rail':n,'profile_current_A':current,'input_copper_20C_ohm':upstream,'socket_paths':downstream,'worst_copper_20C_ohm':worst,'worst_forward_drop_60C_V':current*(worst*(1+.00393*40)+.0101303),'worst_forward_drop_60C_30um_V':current*(worst*(35/30)*(1+.00393*40)+.0101303),'basis':'All rail current assigned to worst socket pin; Cu35um/20um barrel plating assumed; shunt10mR+1%+75ppm/K@60C; forward PCB only; excludes ground, cable, contacts.'})

# Sense traces are distinct from load copper until the actual resistor pad.
kelvin_report=[]
from shapely.geometry import box
for shunt,lo,hi in [('R7','TP8','TP9'),('R8','TP10','TP11'),('R9','TP12','TP13'),('R10','TP14','TP15'),('R11','TP16','TP17')]:
    for pin,tp in [('1',lo),('2',hi)]:
        p=next(p for p in fps[shunt].Pads() if p.GetNumber()==pin);n=short(p)
        # Start at the probe to distinguish its trace from other 0.20 mm rail branches.
        def at(point):
            return tuple(round(value,5) for value in xy(point))
        narrow = {}
        for track in tracks:
            if isinstance(track,pcb.PCB_VIA) or short(track)!=n or abs(mm(track.GetWidth())-.2)>=.0001:
                continue
            a,z=at(track.GetStart()),at(track.GetEnd())
            narrow.setdefault(a,[]).append((z,track))
            narrow.setdefault(z,[]).append((a,track))
        key=at(next(iter(fps[tp].Pads())).GetPosition())
        target=at(p.GetPosition())
        sense=[]
        while key!=target:
            next_steps=[(point,track) for point,track in narrow.get(key,[]) if track not in sense]
            assert len(next_steps)==1,(shunt,pin,tp,key,'Kelvin sense is open or branched')
            key,track=next_steps[0]
            sense.append(track)
        sense_shape=union_all([LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(.1) for t in sense]);bb=p.GetBoundingBox();pad_shape=box(mm(bb.GetX()),mm(bb.GetY()),mm(bb.GetRight()),mm(bb.GetBottom()))
        other=[t for t in tracks if not isinstance(t,pcb.PCB_VIA) and short(t)==n and t not in sense]
        load=union_all([LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(mm(t.GetWidth())/2) for t in other]);overlap=sense_shape.intersection(load).difference(pad_shape)
        assert overlap.area<.000001,(shunt,pin,'Kelvin sense shares load copper outside pad',overlap.area)
        kelvin_report.append({'shunt':shunt,'pad':pin,'testpoint':tp,'separate_until_shunt_pad':True,'trace_width_mm':.2})
# DC return-plane estimate on actual filled copper plus ground pads, two parallel inner planes.
# A 4-neighbour resistor mesh includes real antipad voids; 0.25/0.20mm convergence is reported.
def return_plane(step,source,target):
    import numpy as np
    from shapely import contains_xy
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse.linalg import spsolve
    xs=np.arange(60.25,210,step);ys=np.arange(60.25,168,step);xx,yy=np.meshgrid(xs,ys,indexing='ij');shape=planes[pcb.In1_Cu].intersection(planes[pcb.In2_Cu])
    contacts=[Point(*xy(v.GetPosition())).buffer(mm(v.GetWidth(pcb.F_Cu))/2) for v in vias if short(v)=='GND']
    contacts += [Point(*xy(p.GetPosition())).buffer(min(mm(p.GetSize().x),mm(p.GetSize().y))/2) for p in board.GetPads() if short(p)=='GND' and p.HasDrilledHole()]
    shape=union_all([shape]+contacts);mask=contains_xy(shape,xx,yy)
    ids=np.full(mask.shape,-1,dtype=int);ids[mask]=np.arange(mask.sum());rows=[];cols=[]
    for dx,dy in [(1,0),(0,1)]:
        a=(slice(0,-1),slice(None)) if dx else (slice(None),slice(0,-1));z=(slice(1,None),slice(None)) if dx else (slice(None),slice(1,None))
        valid=mask[a]&mask[z]&contains_xy(shape,(xx[a]+xx[z])/2,(yy[a]+yy[z])/2);aa=ids[a][valid];zz=ids[z][valid];rows.extend([aa,zz]);cols.extend([zz,aa])
    rows=np.concatenate(rows);cols=np.concatenate(cols);A=coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(mask.sum(),mask.sum())).tocsr();count,labels=connected_components(A,directed=False);main=np.argmax(np.bincount(labels));keep=np.flatnonzero(labels==main);A=A[keep][:,keep]
    coords=np.column_stack([xx[mask],yy[mask]])[keep]
    source_ids=np.flatnonzero(np.sum((coords-np.array(source))**2,axis=1)<=1.05**2);target_ids=np.flatnonzero(np.sum((coords-np.array(target))**2,axis=1)<=.32**2)
    if not len(target_ids):target_ids=np.array([np.argmin(np.sum((coords-np.array(target))**2,axis=1))])
    assert len(source_ids)>0
    from scipy.sparse import diags
    L=(diags(np.asarray(A.sum(axis=1)).ravel())-A).tolil();L[source_ids,:]=0;L[:,source_ids]=0
    for k in source_ids:L[k,k]=1
    rhs=np.zeros(len(coords));rhs[target_ids]=1/len(target_ids)
    # Conservative finished inner Cu13um each at60C (nominal15.2um each).
    square_R=.01724*(1+.00393*40)/(2*.013*1000)
    volts=spsolve(L.tocsr(),rhs)*square_R
    return {'grid_mm':step,'nodes':len(coords),'plane_resistance_60C_ohm':float(volts[target_ids].mean()),'source_mesh_mm':coords[source_ids].mean(axis=0).tolist(),'target_mesh_mm':coords[target_ids].mean(axis=0).tolist()}
returns=[]
for dut,jp,total in [('JM1','JP1',1.375),('JC1','JP2',1.575)]:
    sp=next(p for p in fps[jp].Pads() if p.GetNumber()=='1');source=xy(sp.GetPosition());gps=[p for p in fps[dut].Pads() if short(p)=='GND' and p.GetNumber()!='MP'];target_pad=max(gps,key=lambda p:math.dist(source,xy(p.GetPosition())));target=xy(target_pad.GetPosition())
    if not target_pad.HasDrilledHole():target=min([xy(v.GetPosition()) for v in ground_vias],key=lambda q:math.dist(q,target))
    values=[return_plane(step,source,target) for step in [.25,.2]]
    plane_bound=max(v['plane_resistance_60C_ohm'] for v in values)*1.5 # mesh/point placement margin
    lead_lengths=[]
    for p in gps:
        if p.HasDrilledHole():lead_lengths.append(0);continue
        attached=[t for t in tracks if not isinstance(t,pcb.PCB_VIA) and short(t)=='GND' and (math.dist(xy(t.GetStart()),xy(p.GetPosition()))<.001 or math.dist(xy(t.GetEnd()),xy(p.GetPosition()))<.001)]
        assert attached,(dut,p.GetNumber(),'missing ground escape')
        lead_lengths.append(max(mm(t.GetLength()) for t in attached))
    lead_R=.01724*(1+.00393*40)*(max(lead_lengths)/1000)/(.25*.030)
    barrel_R=.01724*(1+.00393*40)*.0016/(math.pi*.3*.020)
    bound=(plane_bound+lead_R+barrel_R)*total
    assert max(v['plane_resistance_60C_ohm'] for v in values)/min(v['plane_resistance_60C_ohm'] for v in values)<1.2,'Ground mesh not converged within20%'
    assert bound<.013,(dut,'return allocation exceeded')
    returns.append({'dut':dut,'aggregate_profile_A':total,'farthest_ground_pin':target_pad.GetNumber(),'plane_mesh':values,'plane_R_upper_ohm':plane_bound,'maximum_ground_escape_mm':max(lead_lengths),'bound_total_ground_drop_V':bound,'basis':'Conservative full aggregate current to farthest ground; 1.5x max mesh R; 13um per inner plane/30um outer at60C; max0.25mm ground escape plus full1.6mm barrel,20um plating. Engineering DC estimate; excludes connector/cable contacts.'})
# Enforce the complete PCB forward-and-return allocation, including 5% width reduction.
for p in power:
    ground_drop=next(v['bound_total_ground_drop_V'] for v in returns if v['dut']==('JM1' if p['rail'].startswith('M') else 'JC1'))
    shunt=.0101303*p['profile_current_A'];forward=(p['worst_forward_drop_60C_30um_V']-shunt)/.95+shunt
    p['pcb_drop_60C_min_copper_5pct_width_V']=forward+ground_drop
    if p['rail'] in ['M_3V3','C_3V3']:assert p['pcb_drop_60C_min_copper_5pct_width_V']<.100,(p['rail'],'PCB100mV allocation exceeded')
# Actual KiCad DRC is essential because the script's candidate router is not an SI tool.
import subprocess
drc_path=root/'build/bench-routing/drc.json';pcb_path=cad/'pcie_interface_bench.kicad_pcb'
if not drc_path.exists() or drc_path.stat().st_mtime<pcb_path.stat().st_mtime:
    subprocess.run(['C:/Program Files/KiCad/9.0/bin/kicad-cli.exe','pcb','drc','--format','json','--severity-all','--all-track-errors','--schematic-parity','-o',str(drc_path),str(pcb_path)],check=True)
drc=json.loads(drc_path.read_text(encoding='utf-8'))
assert not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'],'KiCad DRC or parity failed'
report={'status':'B1_2_ROUTED_ENGINEERING_REVIEW_SI_UNQUALIFIED','parts':len(fps),'sheets':5,'pads_compared':checked,'tracks':len(tracks)-len(vias),'vias':len(vias),'host_links':2,'simultaneous_duts':1,'electrical_lanes_per_port':1,'source_sha256':hashlib.sha256((cad/'pcie_interface_bench.kicad_pcb').read_bytes()).hexdigest(),'pairs':pair_reports,'wake_paths':wake_paths,'reset_paths':reset_paths,'ground_planes':{board.GetLayerName(k):{'connected_regions':1,'filled_area_mm2':v.area} for k,v in planes.items()},'power':power,'kelvin':kelvin_report,'return_plane':returns,'drc':{'violations':0,'unconnected':0,'schematic_parity':0},'remaining_qualification':['Supplier final impedance/stackup/coupon confirmation','Connector launch/barrel and FFC channel SI','Physical load/thermal/inrush and PERST# timing tests']}
(root/'build/bench/check.json').write_text(json.dumps(report,indent=2)+'\n')
(cad/'routing-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ['pairs','power','return_plane']},indent=2))
print(json.dumps(power,indent=2));print(json.dumps(returns,indent=2))
