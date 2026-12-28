"""Read-only EMI/noise geometry measurements from a specified saved KiCad PCB.

Run using KiCad Python; Shapely is available in ignored build/routing-deps.
This is not an electromagnetic/thermal simulation or an EMC compliance test.
No board, zone, net, rule, placement or router helper is modified or refilled.
"""
from pathlib import Path
from datetime import datetime
import argparse,collections,hashlib,heapq,json,math,re,sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
NTC_RFQ = 'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'
NTC_PCB = 'Hardware/Card/x61_accel.kicad_pcb'
sys.path.insert(0,str(ROOT/'build/routing-deps'))
from shapely import union_all
from shapely.geometry import Point,LineString,Polygon,box,mapping
from shapely.ops import nearest_points
from card_stack_profiles import card_profile
from pcb_drill_geometry import has_drilled_hole

SOURCES={
 'tps62825a':{'url':'https://www.ti.com/lit/ds/symlink/tps62825a.pdf','section':'8.4.1 / Figure8-49, SLVSEF9I p22-23','basis':'Close capacitors/inductor, short wide power copper, FB away from SW and sensed at output capacitor.'},
 'tps62162':{'url':'https://www.ti.com/lit/ds/symlink/tps62162.pdf','section':'11.1 / Figure42, SLVSAM2E p26','basis':'Minimize high-di/dt loop area; short wide power paths; VOS away from inductor; AGND/PGND meet soldered exposed pad.'},
 'ftdi_usb':{'url':'https://www.ftdichip.com/Documents/AppNotes/AN_146_USB_Hardware_Design_Guidelines_for_FTDI_ICs.pdf','section':'USB DP/DM PCB layout and ground-plane guidance','basis':'Route DP/DM together with controlled impedance over USB signal ground. Do not infer a numeric SW isolation limit.'},
 'ft232h':{'url':'https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf','section':'6.3 / Figure6.4 and8.1 / Figure8.1','basis':'12MHz crystal/load network and QFN exposed pad grounded; package height max0.90mm.'},
 'esd':{'url':'https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf','section':'7.4.1, SLVSBO7O p16','basis':'TVS close to connector; avoid coupling from connector-side traces into downstream traces; direct routing.'},
 'serdes':{'url':'https://media.latticesemi.com/-/media/LatticeSemi/Documents/ApplicationNotes/EH/High-SpeedPCBDesignConsiderations.ashx?la=en','section':'PCB routing, stack-up and Lattice SERDES special layout considerations','basis':'Use continuous reference planes and controlled transmission-line geometry; layer transitions require return paths.'},
}
OUTER=(p.F_Cu,p.B_Cu)
# Historical six-layer import compatibility. New audits use the board profile.
REFERENCE={p.F_Cu:p.In1_Cu,p.B_Cu:p.In4_Cu,p.In2_Cu:p.In1_Cu,p.In3_Cu:p.In4_Cu}
SW_NAMES=('SW_U4','SW_U3','SW_U5','USB_BUCK_SW')

def mm(v):return p.ToMM(v)
def xy(v):return (round(mm(v.x),7),round(mm(v.y),7))
def short(item):return item.GetNetname().rsplit('/',1)[-1]
def rounded(v):return round(v,7) if v is not None and math.isfinite(v) else None
def polyset(shape):
    out=[]
    for i in range(shape.OutlineCount()):
        line=shape.COutline(i);holes=[]
        for j in range(shape.HoleCount(i)):
            hole=shape.CHole(i,j);holes.append([xy(hole.CPoint(k)) for k in range(hole.PointCount())])
        out.append(Polygon([xy(line.CPoint(k)) for k in range(line.PointCount())],holes).buffer(0))
    return union_all(out)
def copper(item,layer):
    shape=p.SHAPE_POLY_SET();item.TransformShapeToPolygon(shape,layer,0,p.FromMM(.0005),p.ERROR_INSIDE)
    return polyset(shape)

def drill_geometry(item):
    """Physical hole interior, including KiCad oblong plated/NPTH slots."""
    if item.Type()==p.PCB_VIA_T:
        via=p.Cast_to_PCB_VIA(item)
        return Point(*xy(via.GetPosition())).buffer(mm(via.GetDrillValue())/2,quad_segs=64)
    if item.Type()==p.PCB_PAD_T and has_drilled_hole(item):
        shape=p.SHAPE_POLY_SET();item.TransformHoleToPolygon(shape,0,p.FromMM(.0005),p.ERROR_OUTSIDE)
        return polyset(shape)
    return Polygon()

def positive_copper(item,layer):
    if not item.IsOnLayer(layer):return Polygon()
    if item.Type()==p.PCB_VIA_T:
        via=p.Cast_to_PCB_VIA(item)
        shape=Point(*xy(via.GetPosition())).buffer(mm(via.GetWidth(layer))/2,quad_segs=64)
    else:shape=copper(item,layer)
    return shape.difference(drill_geometry(item))

def ground_reference_copper(board,layer):
    """Return saved-zone-only and actual positive same-layer GND copper.

    Subtract all physical holes after the union as well: a same-net trace ending
    at a via center must not fill the drilled interior back into the model.
    Connectivity, minimum neck width, inductance and impedance are separate.
    """
    zones=union_all([polyset(z.GetFilledPolysList(layer)) for z in board.Zones()
                     if not z.GetIsRuleArea() and z.IsOnLayer(layer) and z.GetNetname()=='GND'])
    items=[*board.GetTracks(),*board.GetPads()]
    extra=[positive_copper(t,layer) for t in items if t.GetNetname()=='GND' and t.IsOnLayer(layer)]
    holes=union_all([drill_geometry(t) for t in items if t.IsOnLayer(layer)])
    return zones,union_all([zones,*extra]).difference(holes)

def polygon_parts(geometry):
    if geometry.is_empty:return []
    return [geometry] if geometry.geom_type=='Polygon' else [g for g in geometry.geoms if g.geom_type=='Polygon']
def group_name(net):
    if net.startswith(('REFCLK_','CLK_AC_')):return 'REFCLK'
    if net in ('USB_XI','USB_XO'):return 'crystal'
    if net in ('USB_DP','USB_DM','USB_DP_PORT','USB_DM_PORT'):return 'USB2'
    if net.startswith('FB_U'):return 'feedback'
    if net.startswith(('SENSE_','KELVIN_')) or net=='SLOT_PRIORITY_SENSE':return 'supervisor_sense'
    if net.startswith('CT_'):return 'supervisor_timing'
    if net.startswith(('FPGA_TX_','HOST_RX_','HOST_TX_')):return 'PCIe_data'
    return None

class Measurements:
    def __init__(self,board):
        self.b=board;self.layers=list(board.GetEnabledLayers().CuStack())
        # The generic measurement class is also used by the independent 4L bench.
        self.profile=card_profile(board) if board.GetCopperLayerCount() in (6,8) else None
        self.reference_map=self.profile.reference_ids(board,include_nonadjacent=True) if self.profile else dict(REFERENCE)
        self.pads=collections.defaultdict(list);self.items=collections.defaultdict(list);self.tracks=[];self.vias=[]
        for f in board.GetFootprints():
            for pad in f.Pads():
                if not pad.GetNumber() or not pad.IsOnCopperLayer():continue
                self.pads[(f.GetReference(),pad.GetNumber())].append(pad)
                for layer in self.layers:
                    if pad.IsOnLayer(layer):self.items[short(pad),layer].append((f'{f.GetReference()}.{pad.GetNumber()}',copper(pad,layer)))
        for t in board.GetTracks():
            if t.Type()==p.PCB_VIA_T:
                t=p.Cast_to_PCB_VIA(t)
                self.vias.append(t)
                for layer in self.layers:
                    if t.IsOnLayer(layer):self.items[short(t),layer].append(('via@'+str(xy(t.GetPosition())),Point(*xy(t.GetPosition())).buffer(mm(t.GetWidth(layer))/2,quad_segs=32)))
            else:
                if t.GetClass()=='PCB_ARC':raise ValueError('Arc centerline measurement is not implemented; use a segmented review copy, never silently measure an arc chord.')
                self.tracks.append(t)
                self.items[short(t),t.GetLayer()].append(('track@'+str(xy(t.GetStart())),copper(t,t.GetLayer())))
        self.geometries={key:union_all([v for _,v in values]) for key,values in self.items.items()}
        refs={layer:ground_reference_copper(board,layer) for layer in self.layers
              if any(not z.GetIsRuleArea() and z.GetNetname()=='GND' and z.IsOnLayer(layer) for z in board.Zones())}
        self.planes={layer:refs.get(layer,(Polygon(),Polygon()))[0] for layer in self.layers}
        self.reference_copper={layer:refs.get(layer,(Polygon(),Polygon()))[1] for layer in self.layers}
        # An isolated annular ring cannot qualify by intersecting itself.
        self.reference_supported={layer:union_all([g for g in polygon_parts(shape)
            if g.intersection(self.planes[layer]).area>.00001]) for layer,shape in self.reference_copper.items()}
        self.graph_cache={}
    def pad(self,ref,pin):return self.pads[(ref,str(pin))][0]
    def geometry(self,net,layer):return self.geometries.get((net,layer),Polygon())
    def distance(self,a,b,layer):
        g,h=self.geometry(a,layer),self.geometry(b,layer)
        if g.is_empty or h.is_empty:return None
        q,r=nearest_points(g,h)
        return {'net1':a,'net2':b,'layer':self.b.GetLayerName(layer),'edge_clearance_mm':rounded(g.distance(h)),
                'nearest_points_mm':[list(q.coords[0]),list(r.coords[0])]}
    def graph(self,net,layer):
        """Actual same-layer centerlines split at pad centers and via contacts.

        Pad copper is conductive: endpoints within one real pad get a straight
        in-pad connection. Filled planes are not replaced by straight graph edges.
        """
        if (net,layer) in self.graph_cache:return self.graph_cache[net,layer]
        tracks=[t for t in self.tracks if short(t)==net and t.GetLayer()==layer]
        endpoints={xy(q) for t in tracks for q in (t.GetStart(),t.GetEnd())}
        pads=[a for group in self.pads.values() for a in group if short(a)==net and a.IsOnLayer(layer)]
        nodes=endpoints|{xy(a.GetPosition()) for a in pads}|{xy(v.GetPosition()) for v in self.vias if short(v)==net and v.IsOnLayer(layer)}
        graph=collections.defaultdict(list)
        def edge(a,b,width,kind):
            length=math.dist(a,b)
            if length<1e-8:return
            graph[a].append((b,length,width,kind));graph[b].append((a,length,width,kind))
        for t in tracks:
            a,z=xy(t.GetStart()),xy(t.GetEnd());dx,dy=z[0]-a[0],z[1]-a[1];ll=dx*dx+dy*dy
            if ll<1e-12:continue
            candidates=[]
            for q in nodes:
                k=((q[0]-a[0])*dx+(q[1]-a[1])*dy)/ll
                if -1e-6<=k<=1+1e-6 and abs((q[0]-a[0])*dy-(q[1]-a[1])*dx)/math.sqrt(ll)<.000002:candidates.append((k,q))
            candidates.sort()
            for (_,a),(_,z) in zip(candidates,candidates[1:]):edge(a,z,mm(t.GetWidth()),'track')
        for pad in pads:
            region=copper(pad,layer).buffer(.000002);a=xy(pad.GetPosition())
            for q in nodes:
                if region.covers(Point(*q)):edge(a,q,None,'within_pad')
        self.graph_cache[net,layer]=graph;return graph
    def path(self,net,layer,start,ends):
        graph=self.graph(net,layer);queue=[(0,start)];dist={start:0};prev={};ends=set(ends)
        while queue:
            d,q=heapq.heappop(queue)
            if d!=dist[q]:continue
            if q in ends:
                end=q;path=[q];widths=[];kinds=[]
                while q!=start:
                    q,w,kind=prev[q];path.append(q);widths.extend([w] if w is not None else []);kinds.append(kind)
                return {'length_mm':rounded(d),'points_mm':list(reversed(path)),'end_mm':list(end),
                        'minimum_track_width_mm':min(widths) if widths else None,'edge_types':list(reversed(kinds))}
            for other,length,width,kind in graph.get(q,[]):
                nd=d+length
                if nd<dist.get(other,math.inf):dist[other]=nd;prev[other]=(q,width,kind);heapq.heappush(queue,(nd,other))
        return None
    def ground_return(self,pad):
        layer=p.B_Cu if pad.IsOnLayer(p.B_Cu) else p.F_Cu;refplane=self.reference_map[layer];plane=self.reference_supported[refplane]
        connected=[]
        for via in self.vias:
            if short(via)!='GND' or not via.IsOnLayer(layer) or not via.IsOnLayer(refplane):continue
            q=xy(via.GetPosition());ring=Point(*q).buffer(mm(via.GetWidth(refplane))/2,quad_segs=24).difference(Point(*q).buffer(mm(via.GetDrillValue())/2,quad_segs=24))
            if ring.intersection(plane).area>.00001:connected.append(q)
        path=self.path('GND',layer,xy(pad.GetPosition()),connected)
        return {'ref':pad.GetParentFootprint().GetReference(),'pin':pad.GetNumber(),'pad_mm':xy(pad.GetPosition()),'layer':self.b.GetLayerName(layer),
                'reference_plane':self.b.GetLayerName(refplane),'track_path_to_connected_plane_via':path,
                'nearest_plane_via_euclidean_mm':rounded(min((math.dist(xy(pad.GetPosition()),q) for q in connected),default=math.inf)),
                'meaning':'Saved copper graph to a via with positive ring contact to a same-layer GND copper component supported by saved fill. Includes physical GND tracks/pads/vias and excludes drilled interiors; no inductance or ESD-current rating inferred.'}

def audit(path, *, e1=False):
    def classify(net):
        if e1 and net in ("THERM_NTC", "THERM_HOT_REF", "THERM_COLD_REF", "RUN_SENSE", "PG_AUX"):
            return "supervisor_sense"
        if e1 and net in ("AUX_CT", "AUX_GATE", "U2_DVDT", "CARD_RUN"):
            return "supervisor_timing"
        return group_name(net)
    raw=path.read_bytes();b=p.LoadBoard(str(path));profile=card_profile(b);m=Measurements(b);findings=[]
    # Read the actual stack dielectric values; no global guessed separation.
    dielectric={int(i):float(t) for i,t in re.findall(r'\(layer "dielectric (\d+)"\s*\(type "[^"]+"\)\s*\(thickness ([0-9.]+)\)',raw.decode())}
    adjacent=profile.reference_ids(b);references=profile.reference_ids(b,include_nonadjacent=True)
    order=profile.copper_order;h={layer:dielectric.get(max(order.index(b.GetLayerName(layer)),order.index(b.GetLayerName(ref)))) for layer,ref in adjacent.items()}
    assert all(v is not None and v>0 for v in h.values()),'Missing adjacent dielectric in saved stack'
    planes=[{'layer':b.GetLayerName(l),'area_mm2':rounded(g.area),'connected_regions':0 if g.is_empty else 1 if g.geom_type=='Polygon' else len(g.geoms),
             'holes':len(g.interiors) if g.geom_type=='Polygon' else sum(len(q.interiors) for q in g.geoms if q.geom_type=='Polygon')}
            for l,g in m.planes.items() if not g.is_empty]
    for row in planes:
        shape=m.reference_copper[b.GetLayerID(row['layer'])]
        row.update(positive_ground_copper_area_mm2=rounded(shape.area),positive_ground_copper_regions=len(polygon_parts(shape)),
                   ground_copper_outside_saved_zone_mm2=rounded(shape.difference(m.planes[b.GetLayerID(row['layer'])]).area))
    sw=[];distances=[]
    sensitive=sorted({net for net,_ in m.items if classify(net)})
    for net in SW_NAMES:
        rows=[]
        for layer in m.layers:
            g=m.geometry(net,layer)
            if g.is_empty:continue
            tracks=[t for t in m.tracks if short(t)==net and t.GetLayer()==layer]
            rows.append({'layer':b.GetLayerName(layer),'copper_area_mm2':rounded(g.area),'copper_bounds_mm':list(g.bounds),
                         'track_length_mm':rounded(sum(mm(t.GetLength()) for t in tracks)),'track_widths_mm':sorted({mm(t.GetWidth()) for t in tracks}),
                         'geometry':mapping(g)})
            for s in sensitive:
                d=m.distance(net,s,layer)
                if d:d['sensitive_group']=classify(s);distances.append(d)
        u={'SW_U4':'U4','SW_U3':'U3','SW_U5':'U5','USB_BUCK_SW':'U32'}[net];f=b.FindFootprintByReference(u)
        own_fb=None
        if u!='U32':
            cx,cy=xy(f.GetPosition());body=box(cx-.75,cy-.75,cx+.75,cy+.75)
            a=m.geometry(net,p.F_Cu).difference(body);z=m.geometry('FB_'+u,p.F_Cu).difference(body)
            if not a.is_empty and not z.is_empty:own_fb={'net':'FB_'+u,'package_body_exclusion_mm':[cx-.75,cy-.75,cx+.75,cy+.75],'outside_body_clearance_mm':rounded(a.distance(z))}
        sw.append({'net':net,'layers':rows,'via_count':sum(short(v)==net for v in m.vias),'own_feedback_outside_package':own_fb})
    distances.sort(key=lambda q:q['edge_clearance_mm'])
    if e1:
        pg=m.geometry("PG_AUX",p.F_Cu)
        sw5=m.geometry("SW_U5",p.F_Cu)
        x,y=xy(b.FindFootprintByReference("U5").GetPosition())
        region=box(x-.75,y-.75,x+.75,y+.75)
        ports=[copper(m.pad("U5",i),p.F_Cu) for i in ("2","5")]
        rec=next(row for row in distances if row["net2"]=="PG_AUX" and row["net1"]=="SW_U5")
        assert all(pad.buffer(1e-6).covers(Point(*pt)) for pad,pt in zip(ports[::-1],rec["nearest_points_mm"]))
        rec["pin_gap_mm"]=rounded(ports[0].distance(ports[1]))
        rec["package_exclusion_mm"]=list(region.bounds)
        rec["outside_body_clearance_mm"]=rounded(pg.difference(region).distance(sw5.difference(region)))
    loops=[]
    for u,cin,vin,gnd in [('U4','C7','6','4'),('U3','C11','6','4'),('U5','C16','6','4'),('U32','C132','2','1')]:
        vp,gp,cp,cg=m.pad(u,vin),m.pad(u,gnd),m.pad(cin,'1'),m.pad(cin,'2');layer=p.B_Cu if vp.IsOnLayer(p.B_Cu) else p.F_Cu
        a=m.path(short(vp),layer,xy(vp.GetPosition()),[xy(cp.GetPosition())]);z=m.path('GND',layer,xy(cg.GetPosition()),[xy(gp.GetPosition())])
        poly=Polygon(a['points_mm']+z['points_mm']) if a and z else None
        loops.append({'ic':u,'input_capacitor':cin,'layer':b.GetLayerName(layer),'vin_path':a,'ground_path':z,
                      'external_pad_center_enclosure_mm2':rounded(poly.area) if poly is not None and poly.is_valid else None,
                      'enclosure_geometry':mapping(poly) if poly is not None and poly.is_valid else None,
                      'meaning':'External centerline enclosure; closed by straight in-capacitor and IC pin-to-pin chords. Not actual die loop area, flux, inductance or output-inductor loop.'})
    kelvin=[]
    core_supply_pickup=('R139','1') if ('R139','1') in m.pads else ('R9','1')
    for u,start,cap,net,sw_net,half in [('U4',('R6','1'),('C8','1'),'IO_1V8','SW_U4',.75),
                                     ('U3',core_supply_pickup,('C12','1'),'CORE_1V1','SW_U3',.75),
                                     ('U5',('R11','1'),('C17','1'),'RAW_2V5','SW_U5',.75),
                                     ('U32',('U32','6'),('C138','1'),'USB_MAIN_3V3','USB_BUCK_SW',1.)]:
        a,z=m.pad(*start),m.pad(*cap);layer=p.B_Cu if a.IsOnLayer(p.B_Cu) else p.F_Cu
        pathinfo=m.path(net,layer,xy(a.GetPosition()),[xy(z.GetPosition())]);f=b.FindFootprintByReference(u);cx,cy=xy(f.GetPosition());body=box(cx-half,cy-half,cx+half,cy+half)
        route=LineString(pathinfo['points_mm']).buffer(.075,quad_segs=24) if pathinfo and len(pathinfo['points_mm'])>1 else Polygon()
        swg=m.geometry(sw_net,layer);outside=route.difference(body);outside_sw=swg.difference(body)
        witness=[list(q.coords[0]) for q in nearest_points(swg,route)] if not route.is_empty else None
        kelvin.append({'ic':u,'net':net,'from_pad':list(start),'output_capacitor_pad':list(cap),'copper_path':pathinfo,
                       'route_width_used_mm':.15,'switch_net':sw_net,'same_layer_sw_clearance_mm':rounded(route.distance(swg)) if not route.is_empty else None,
                       'sw_clearance_outside_both_package_bodies_mm':rounded(outside.distance(outside_sw)) if not outside.is_empty and not outside_sw.is_empty else None,
                       'sense_route_geometry':mapping(route),'package_exclusion_box_mm':[cx-half,cy-half,cx+half,cy+half],
                       'nearest_switch_and_sense_points_mm':witness,
                       'meaning':'Readback shortest copper centerline to the selected Cout; 0.15mm route envelope. Kelvin branch/load exclusion is separately checked by route_card_power.audit_kelvin.'})
        if u=='U32' and not outside.is_empty and outside.distance(outside_sw)<.3:
            external_witness=[list(q.coords[0]) for q in nearest_points(outside_sw,outside)]
            findings.append({'priority':'layout_improvement_review','topic':'VOS_near_switching_inductor','ref':u,'edge_clearance_mm':rounded(outside.distance(outside_sw)),
                             'position_pair_mm':external_witness,'detail':'TI TPS62162 11.1 asks VOS away from inductor/noise sources. These coordinates compare copper after excluding the nominal package body, including the pin escape at its boundary. 0.3mm is a project review trigger, not a TI pass threshold; assess the longer board route separately from unavoidable pin spacing.'})
    # Reference windows retain raw gaps and separately identify via/card launches.
    reference=[]
    coplanar=[]
    for net in sensitive:
        used_layers={t.GetLayer() for t in m.tracks if short(t)==net}
        plane_layers = used_layers & set(profile.ids(b, profile.ground))
        assert used_layers <= references.keys() | plane_layers, (
            'Sensitive routing layer has no explicit reference classification', net,
            [b.GetLayerName(l) for l in used_layers - references.keys() - plane_layers])
        for layer in sorted(plane_layers):
            tracks = [t for t in m.tracks if short(t) == net and t.GetLayer() == layer]
            line = union_all([LineString([xy(t.GetStart()), xy(t.GetEnd())]) for t in tracks])
            copper_shape = union_all([positive_copper(t, layer) for t in tracks])
            ground_shape = m.reference_supported[layer]
            near_ground = ground_shape.intersection(line.buffer(.5))
            low_clearance = None if near_ground.is_empty else rounded(copper_shape.distance(near_ground))
            coplanar.append({
                'net': net, 'layer': b.GetLayerName(layer), 'trace_length_mm': rounded(line.length),
                'same_layer_GND_minimum_copper_gap_mm': low_clearance,
                'same_layer_GND_within_0p5_mm_mm2': rounded(near_ground.area),
                'centerline_without_GND_within_0p5_mm_mm': rounded(line.difference(near_ground.buffer(.5)).length),
                'route_centerline_geometry': mapping(line),
                'qualification': 'SAME_LAYER_GEOMETRY_ONLY_NO_ADJACENT_REFERENCE_OR_IMPEDANCE_CLAIM',
            })
        for layer in references:
            tracks=[t for t in m.tracks if short(t)==net and t.GetLayer()==layer]
            if not tracks:continue
            line=union_all([LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tracks]);ref=references[layer];plane=m.reference_copper[ref];zone=m.planes[ref]
            own_vias=union_all([Point(*xy(v.GetPosition())).buffer(.55) for v in m.vias if short(v)==net])
            # Explicit Mini Card edge-launch review window from existing HS design.
            edge=box(99,118.05,131,122) if classify(net) in ('PCIe_data','REFCLK') else Polygon()
            launches=union_all([own_vias,edge]);outside=line.difference(plane).difference(launches)
            is_adjacent=layer in adjacent;spacing=h.get(layer)
            width=max(mm(t.GetWidth()) for t in tracks);window=line.buffer(width/2+(3*spacing if is_adjacent else 0)).difference(launches)
            missing=window.difference(plane)
            row={'net':net,'group':classify(net),'signal_layer':b.GetLayerName(layer),'reference_layer':b.GetLayerName(ref),
                 'reference_relationship':'adjacent_ground' if is_adjacent else 'nonadjacent_ground_projection',
                 'reference_geometry':'Saved GND fill + physical same-layer GND track/pad/via copper, with all drilled interiors subtracted.',
                 'dielectric_mm':spacing,'trace_length_mm':rounded(line.length),'raw_centerline_without_plane_mm':rounded(line.difference(plane).length),
                 'centerline_gap_outside_explicit_launches_mm':rounded(outside.length),'comparison_window_area_mm2':rounded(window.area),
                 'comparison_window_without_plane_mm2':rounded(missing.area),'comparison_window_coverage_fraction':rounded(1-missing.area/window.area) if window.area else None,
                 'zone_only_raw_centerline_gap_mm':rounded(line.difference(zone).length),
                 'zone_only_centerline_gap_outside_explicit_launches_mm':rounded(line.difference(zone).difference(launches).length),
                 'zone_only_comparison_window_without_plane_mm2':rounded(window.difference(zone).area),
                 'ground_track_or_pad_closes_zone_gap_mm':rounded(line.difference(zone).difference(launches).intersection(plane).length),
                 'window_definition':('Trace copper width +3x actual adjacent dielectric each side; spatial screening only, not an EMI or impedance pass threshold.' if is_adjacent else 'Actual trace-width projection only. Another copper layer intervenes; no adjacent 3h reference or impedance pass is assigned.'),
                 'excluded_launches':'Own signal via radius0.55mm; PCIe/REFCLK Mini Card edge Y>=118.05mm. Raw gaps above are not hidden.',
                 'missing_centerline_geometry':mapping(outside),'missing_window_geometry':mapping(missing)}
            if e1 and is_adjacent and outside.length>1e-6:
                # Project the actual non-ground shapes on the reference layer.
                # No clearance or electrical connectivity is inferred between layers.
                row['nearby_reference_copper']=[
                    dict(net=name,kind=tag.partition('@')[0],distance_mm=rounded(outside.distance(g)),geometry=mapping(g.intersection(outside.buffer(.9))))
                    for (name,l),items in m.items.items() if l==ref and name!='GND'
                    for tag,g in items if outside.distance(g)<.235]
            if not is_adjacent:
                a,z=sorted((order.index(b.GetLayerName(layer)),order.index(b.GetLayerName(ref))));intervening=order[a+1:z];screen=[]
                for name in intervening:
                    middle=b.GetLayerID(name);overlaps=[]
                    for (other,l),shape in m.geometries.items():
                        if l==middle and shape.intersects(window):overlaps.append({'net':other,'projected_overlap_area_mm2':rounded(shape.intersection(window).area)})
                    for zone_item in b.Zones():
                        if not zone_item.GetIsRuleArea() and zone_item.IsOnLayer(middle):
                            area=polyset(zone_item.GetFilledPolysList(middle)).intersection(window).area
                            if area>0:overlaps.append({'net':zone_item.GetNetname(),'object':'saved_zone','projected_overlap_area_mm2':rounded(area)})
                    screen.append({'layer':name,'copper_overlaps':overlaps})
                row['intervening_copper_spatial_screen']=screen
                row['qualification']='NONADJACENT_PROJECTION_ONLY_NOT_REFERENCE_OR_IMPEDANCE_PASS'
            reference.append(row)
            if outside.length>.0001:findings.append({'priority':'inspect','topic':'reference_centerline_gap' if is_adjacent else 'nonadjacent_ground_projection_gap','net':net,'layer':b.GetLayerName(layer),'length_mm':rounded(outside.length),'detail':'Inspect actual GND copper void at the recorded coordinates; no pass/fail frequency-domain conclusion. A nonadjacent projection does not establish an adjacent reference.'})
    ground=[m.ground_return(m.pad(ref,pin)) for ref,pin in [('D4','3'),('D4','8'),('Y1','2'),('Y1','4'),('C107','2'),('C108','2'),('U11','49'),('U13','5'),('U32','9')]]
    for row in ground:
        if not row['track_path_to_connected_plane_via']:findings.append({'priority':'resolve_before_final_routing' if row['ref'] in ('D4','C108') else 'inspect','topic':'ground_connection_not_resolved','ref':row['ref'],'pin':row['pin'],'position_mm':row['pad_mm'],'detail':'No same-side copper graph to a GND-plane-contacting via resolved; inspect actual tracks, filled zone and through-pad connectivity. Do not claim ESD/crystal ground completion from Euclidean proximity alone.'})
    esd_dist=[]
    for group1,group2 in [('crystal','USB2'),('crystal','REFCLK')]:
        rows=[m.distance(a,z,l) for a in sensitive if classify(a)==group1 for z in sensitive if classify(z)==group2 for l in m.layers]
        rows=[q for q in rows if q]
        if rows:esd_dist.append({'group1':group1,'group2':group2,**min(rows,key=lambda q:q['edge_clearance_mm'])})
    shells=[]
    for pad in m.pads.get(('J3','SH'),[]):
        hole=p.SHAPE_POLY_SET();pad.TransformHoleToPolygon(hole,0,p.FromMM(.0005),p.ERROR_INSIDE);drill=polyset(hole)
        shells.append({'position_mm':xy(pad.GetPosition()),'net':short(pad),'drill_mm':[mm(pad.GetDrillSize().x),mm(pad.GetDrillSize().y)],
                       'reference_plane_ring_contact_mm2':{b.GetLayerName(l):rounded(copper(pad,l).difference(drill).intersection(m.reference_supported[l]).area) for l in profile.ids(b,profile.ground)}})
    esd_approach=[]
    for jpin,dpin in [('A6','1'),('B6','1'),('A7','2'),('B7','2'),('A5','4'),('B5','5')]:
        a, z = m.pad('J3', jpin), m.pad('D4', dpin)
        net = short(a)
        assert short(z) == net
        via_layers = {xy(v.GetPosition()): {layer for layer in m.layers if v.IsOnLayer(layer)}
                      for v in m.vias if short(v) == net}
        upper = {q: leg for q, layers in via_layers.items()
                 if p.F_Cu in layers and (leg := m.path(net, p.F_Cu, xy(a.GetPosition()), [q]))}
        lower = {q: leg for q, layers in via_layers.items()
                 if p.B_Cu in layers and (leg := m.path(net, p.B_Cu, q, [xy(z.GetPosition())]))}
        options = []
        for x, entry in upper.items():
            for y, exit_path in lower.items():
                if x == y:
                    options.append(([x], [(p.F_Cu, entry), (p.B_Cu, exit_path)]))
                else:
                    for layer in sorted((via_layers[x] & via_layers[y]) - set(OUTER)):
                        if middle := m.path(net, layer, x, [y]):
                            options.append(([x, y], [(p.F_Cu, entry), (layer, middle), (p.B_Cu, exit_path)]))
        paths = [{'planar_copper_length_mm': rounded(sum(row['length_mm'] for _, row in legs)),
                  'via_centers_mm': points,
                  'layers': [{'layer': b.GetLayerName(layer), **row} for layer, row in legs]}
                 for points, legs in options]
        esd_approach.append({'connector_pad': jpin, 'active_tvs_pad': dpin, 'net': net,
                             'path': min(paths, key=lambda row: row['planar_copper_length_mm'], default=None),
                             'meaning': 'Copper centerline through one outer-to-outer via or two vias and an inner leg. '
                                        'Permitted NC-pad flow-through is included. Via barrel length and TVS dynamics are excluded.'})
    thermal=[]
    for ref,pin in [('U11','49'),('U13','5'),('U32','9')]:
        pad=m.pad(ref,pin);layer=p.B_Cu if pad.IsOnLayer(p.B_Cu) else p.F_Cu;shape=copper(pad,layer)
        vias=[{'xy_mm':xy(v.GetPosition()),'copper_diameter_mm':mm(v.GetWidth(layer)),'drill_mm':mm(v.GetDrillValue())}
              for v in m.vias if short(v)=='GND' and shape.covers(Point(*xy(v.GetPosition()))) and v.IsOnLayer(layer)]
        thermal.append({'ref':ref,'pad':pin,'ground_land_area_mm2':rounded(shape.area),'ground_vias_with_center_in_land':vias,
                        'meaning':'Geometry only: soldered EP and filled/capped via process must be checked separately. Via count/area does not establish junction temperature or thermal resistance.'})
    unrouted=[{'net':net,'group':classify(net),'pad_count':sum(len(v) for (ref,pin),v in m.pads.items() if short(v[0])==net)}
              for net in sensitive if not any(short(t)==net for t in m.tracks)]
    if unrouted:findings.append({'priority':'final_route_audit_pending','topic':'sense_routes_not_present','nets':[x['net'] for x in unrouted],
                                'detail':'Pads can be measured, but complete routed isolation/reference continuity cannot yet be assessed.'})
    metadata=[]
    for ref in ['U1','U3','U4','U5','U11','U12','U13','U15','U16','U20','U21','U32','U42','U44','U45','TH1','L1','L2','L3','L4','C132','C133','C147','C152']:
        f=b.FindFootprintByReference(ref)
        if not f:continue
        field=f.GetFieldByName('HeightMax_mm');raw_height=field.GetText() if field else ''
        value=float(raw_height) if re.fullmatch(r'\d+(?:\.\d+)?',raw_height.strip()) else None
        limit=1.35 if f.IsFlipped() else 2.4
        metadata.append({'ref':ref,'value':f.GetValue(),'side':'B' if f.IsFlipped() else 'F','height_max_field_mm':raw_height,
                         'mini_card_component_limit_mm':limit,'nominal_remaining_height_mm':rounded(limit-value) if value is not None else None,
                         'meaning':'Saved BOM/PCB maximum package-height field only. Solder, X61 bay, insulation, tolerance and temperature are excluded; missing values are not inferred.'})
    counts={'tracks':len(m.tracks),'vias':len(m.vias),'footprints':len(b.GetFootprints()),'copper_layers':b.GetCopperLayerCount()}
    outline=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline),'Board outline cannot be polygonized'
    board_shape=polyset(outline)
    visible_copper=[{'net':net,'group':classify(net),'layer':b.GetLayerName(layer),
                     'track_count':sum(short(t)==net and t.GetLayer()==layer for t in m.tracks),'geometry':mapping(m.geometry(net,layer))}
                    for net in sensitive for layer in m.layers if not m.geometry(net,layer).is_empty]
    overview_refs={'U1','U3','U4','U5','U11','U12','U13','U20','U21','U32','U42','U44','U45','TH1','J3','D4','Y1','C107','C108','L1','L2','L3','L4'}
    if e1: overview_refs.update(("R173", "R174", "U46","U47","U48", "D6", "U2", "R185"))
    anchors=[{'ref':f.GetReference(),'value':f.GetValue(),'position_mm':xy(f.GetPosition()),
              'layer':'B.Cu' if f.IsFlipped() else 'F.Cu'} for f in b.GetFootprints() if f.GetReference() in overview_refs]
    result={'schema_version':2,'date':datetime.now().astimezone().date().isoformat(),'status':'GEOMETRY_SCREEN_ONLY_NOT_EMC_OR_THERMAL_QUALIFICATION',
            'read_only':True,'saved_zone_fill_used_without_refill':True,
            'stack_profile':{'name':profile.name,'copper_order':profile.copper_order,'ground':profile.ground,'core':profile.core,'io':profile.io,
                             'adjacent_reference':profile.adjacent_reference,'nonadjacent_projection':profile.nonadjacent_projection,
                             'dielectric_thicknesses_mm':dielectric,'board_thickness_mm':mm(b.GetDesignSettings().GetBoardThickness()),'factory_stack_approval_inferred':False},
            'candidate':str(path.resolve()),'candidate_sha256':hashlib.sha256(raw).hexdigest(),'counts':counts,
            'measurement_resolution_mm':.0005,'sources':SOURCES,'switching_nodes':sw,'input_commutation_enclosures':loops,
            'pcb_overlay':{'outline_geometry':mapping(board_shape),'bounds_mm':list(board_shape.bounds),
                           'component_centers':anchors,'sensitive_copper':visible_copper,
                           'reference_planes':[{'layer':b.GetLayerName(l),'geometry':mapping(m.reference_copper[l]),'zone_only_geometry':mapping(m.planes[l])} for l in profile.ids(b,profile.ground)],
                           'meaning':'Actual saved PCB coordinates and copper/outline polygons; component anchors are footprint centers, not guessed body dimensions.'},
            'switch_to_sensitive_clearance':distances,'saved_ground_planes':planes,'sensitive_reference_plane_windows':reference,
            'sensitive_coplanar_ground_windows':coplanar,'kelvin_sense_paths':kelvin,
            'local_ground_returns':ground,'connector_shell_ground':shells,'connector_to_esd_paths':esd_approach,'selected_signal_group_clearances':esd_dist,
            'package_height_metadata':metadata,'thermal_ground_land_geometry':thermal,'sensitive_nets_without_tracks':unrouted,'findings':findings,
            'limitations':['No current waveform, E/H field, crosstalk voltage, radiated/conducted emissions, eye/jitter or thermal solver.',
                           'General signal routing may be incomplete. Zero measured copper length is not proof a signal is connected.',
                           'Planar enclosure excludes internal die geometry and 3D current spreading. No inductance or emission limit derived.',
                           'Saved zone fill is inspected without recomputation. Refill and native DRC remain separate required checks.',
                           'Positive via/plane contact does not bound neck width, impedance, ESD current sharing or thermal resistance.',
                           'Eight-layer In3/In4 project toward nonadjacent GND through an intervening copper layer; their spatial screen is not an adjacent reference or impedance qualification.',
                           'The operating environment needs measured rail ripple, startup/load steps, USB/PCIe traffic, temperature and ESD/EMI validation.']}
    assert path.read_bytes()==raw,'Input board changed while reading; repeat on a stable snapshot'
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path, help='Audit another saved PCB instead of the current NTC RFQ')
    ap.add_argument('--output', type=Path, default=ROOT/'docs/emi-noise-layout.json')
    ap.add_argument('--p2e', action='store_true', help='Use E.1 artwork and include thermal and sequencing nodes')
    args=ap.parse_args()
    if args.p2e:
        NTC_RFQ = 'review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip'
        if args.output == ROOT/'docs/emi-noise-layout.json':
            args.output = ROOT/'docs/data/a3-p2e-emi.json'
    if args.candidate:
        data = audit(args.candidate, e1=args.p2e)
    else:
        with TemporaryDirectory(prefix='a3-ntc-emi-') as folder:
            native = Path(folder) / Path(NTC_PCB).name
            with ZipFile(ROOT / NTC_RFQ) as archive:
                native.write_bytes(archive.read(NTC_PCB))
            data = audit(native, e1=args.p2e)
        data['candidate'] = NTC_RFQ + '!/' + NTC_PCB
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=None if args.p2e else 2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'candidate_sha256':data['candidate_sha256'],'counts':data['counts'],'findings':data['findings'],
                      'nearest_sw_sensitive':data['switch_to_sensitive_clearance'][:4],'local_ground_returns':[{k:q[k] for k in ['ref','pin','track_path_to_connected_plane_via']} for q in data['local_ground_returns']]},indent=2))
