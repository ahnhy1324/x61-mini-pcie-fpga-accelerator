"""Deterministic collision-aware placement for the A3 onboard programmer.

This is a placement stage, not a signal/power-integrity or routing sign-off.
Keep the card edge and FPGA fixed. Reserve the mid-mount connector on both
faces. Place remaining packages within the board and mounting-head keepouts.
"""
import json
import math
import sys
from pathlib import Path
import pcbnew as p
from pcb_drill_geometry import has_drilled_hole
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'build/routing-deps'))
from shapely.geometry import Polygon
from shapely import union_all


def arrange(board, parts):
    mm=p.ToMM
    def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
    def bounds(item):
        b=item.GetBoundingBox()
        return tuple(mm(v) for v in (b.GetLeft(),b.GetTop(),b.GetRight(),b.GetBottom()))
    def union(rects):return (min(r[0] for r in rects),min(r[1] for r in rects),max(r[2] for r in rects),max(r[3] for r in rects))
    def envelope(f):
        layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
        items=[bounds(g) for g in f.GraphicalItems() if g.GetLayer()==layer]
        if not items:items=[bounds(a) for a in f.Pads()]
        return union(items)
    def intersects(a,b,gap=0.04):
        return not(a[2]+gap<b[0] or b[2]+gap<a[0] or a[3]+gap<b[1] or b[3]+gap<a[1])
    fps={f.GetReference():f for f in board.GetFootprints()}
    occupied={p.F_Cu:[],p.B_Cu:[]}
    mask_geometry={p.F_SilkS:[],p.B_SilkS:[]}
    silk_geometry={p.F_SilkS:[],p.B_SilkS:[]}
    def actual_shape(item,layer,margin=0):
        poly=p.SHAPE_POLY_SET();item.TransformShapeToPolygon(poly,layer,margin,p.FromMM(.001),p.ERROR_OUTSIDE)
        def points(chain):return [(mm(chain.CPoint(i).x),mm(chain.CPoint(i).y)) for i in range(chain.PointCount())]
        return union_all([Polygon(points(poly.COutline(i)),[points(poly.CHole(i,j)) for j in range(poly.HoleCount(i))]) for i in range(poly.OutlineCount())])
    def graphic_shapes(f):
        masks={p.F_SilkS:[],p.B_SilkS:[]};silks={p.F_SilkS:[],p.B_SilkS:[]}
        for pad in f.Pads():
            for face,mask in [(p.F_SilkS,p.F_Mask),(p.B_SilkS,p.B_Mask)]:
                if not pad.IsOnLayer(mask):continue
                masks[face].append(actual_shape(pad,p.F_Cu if mask==p.F_Mask else p.B_Cu,pad.GetSolderMaskExpansion(mask)))
        for g in f.GraphicalItems():
            if g.GetLayer() in silks and not isinstance(g,p.PCB_TEXT):silks[g.GetLayer()].append(actual_shape(g,g.GetLayer()))
        return masks,silks
    def power_escape_safe(f):
        # These four CORE balls previously needed long, resistive necks because
        # unrelated back-side capacitor lands obstructed their through vias.
        # Reserve .36mm from the via centre to foreign B.Cu pads (.2mm drill,
        # .25mm hole/copper clearance plus margin), while allowing CORE lands.
        sites=[a for a in fps['U1'].Pads() if a.GetNumber() in ('N8','N9','N10','M13')]
        assert len(sites)==4 and all(a.GetNetname()=='CORE_1V1' for a in sites)
        for pad in f.Pads():
            if not pad.IsOnLayer(p.B_Cu) or pad.GetNetname()=='CORE_1V1':continue
            l,t,r,b=bounds(pad)
            for site in sites:
                x,y=mm(site.GetPosition().x),mm(site.GetPosition().y)
                if math.hypot(max(l-x,0,x-r),max(t-y,0,y-b))<.36:return False
        return True
    def silk_safe(f):
        if not power_escape_safe(f):return False
        masks,silks=graphic_shapes(f)
        for side in silks:
            if any(a.distance(z)<.155 for a in silks[side] for z in mask_geometry[side]+silk_geometry[side]):return False
            if any(a.distance(z)<.155 for a in masks[side] for z in silk_geometry[side]):return False
        return True
    # Rear screw/washer envelopes and the connector keepout are actual
    # mechanical restrictions, even though a bare pad DRC may not flag them.
    for side in occupied:
        for rect in [(100,70,105.8,75.8),(124.2,70,130,75.8)]:
            occupied[side].append((rect,'mounting rule area'))
    moves=[]
    def set_side(f,side):
        if f.GetLayer()!=side:f.Flip(f.GetPosition(),False)
    def record(f,old):
        ref=f.GetReference();x,y=mm(f.GetPosition().x),mm(f.GetPosition().y)
        parts[ref]['place']=[x,y,f.GetOrientationDegrees(),'B' if f.GetLayer()==p.B_Cu else 'F']
        moves.append({'ref':ref,'old':old,'new':parts[ref]['place'],'envelope':envelope(f)})
        masks,silks=graphic_shapes(f)
        for side in masks:
            mask_geometry[side].extend(masks[side]);silk_geometry[side].extend(silks[side])
    fixed={
        'U1':(115,100,p.F_Cu),
        'J2':(122.5,112.5,p.B_Cu),
        'U6':(109.8,112,p.B_Cu),
        'C1':(109.4,110.6,p.F_Cu), 'C2':(110.65,110.6,p.F_Cu),
        'C3':(115.4,110.6,p.F_Cu), 'C4':(116.65,110.6,p.F_Cu),
        'R1':(115.865,113,p.F_Cu), 'R2':(117.9,112.69,p.F_Cu),
        'R122':(108.8,114.2,p.F_Cu),
        'D4':(114.25,78.55,p.B_Cu),
        'R44':(115.55,80.55,p.B_Cu), 'R45':(114.45,80.55,p.B_Cu),
        'Y1':(110.5,79.70,p.B_Cu),
        'C107':(109.25,82.5,p.B_Cu), 'C108':(113.18,80.55,p.B_Cu),
    }
    from route_card_power import placements as power_placements, reservations as power_reservations
    power_fixed=power_placements()
    for ref,(x,y,angle,side) in power_fixed.items():
        fixed[ref]=(x,y,p.F_Cu if side=='F' else p.B_Cu)
    # Probe pads occupy two accessible edge columns. Reserve readable function
    # labels before packing components; silkscreen is part of the layout.
    test_refs=sorted((r for r in fps if r.startswith('TP')),key=lambda r:int(r[2:]))
    for i,ref in enumerate(test_refs):
        column,row=divmod(i,14)
        fixed[ref]=(101.65 if column==0 else 128.35,86.5+row*2.15,p.F_Cu)
        lx=103.9 if column==0 else 126.1;ly=86.5+row*2.15
        occupied[p.F_Cu].append(((lx-1.30,ly-.65,lx+1.30,ly+.65),'legend '+ref))
    for ref,x in [('D1',109),('D2',115),('D3',121)]:
        fixed[ref]=(x,87.2,p.F_Cu)
        occupied[p.F_Cu].append(((x-1.65,88.35,x+1.65,89.65),'legend '+ref))
    occupied[p.F_Cu].append(((111,77.9,119,79.3),'USB PROG legend'))
    occupied[p.B_Cu].append(((121.3,114.9,128.7,116.3),'JTAG legend'))
    for ref,f in fps.items():
        if f.GetValue().startswith('FT232H'):fixed[ref]=(115,86.55,p.B_Cu)
    # The USB footprint's source module defines its mouth/PCB-cutout datum.
    usb=[ref for ref,f in fps.items() if 'CX90M' in f.GetValue() or 'CX90M' in str(f.GetFPID().GetLibItemName())]
    for ref in ['U1',*usb,*[r for r in fixed if r!='U1']]:
        f=fps[ref];old=list(parts[ref].get('place') or [])
        if ref in fixed:
            x,y,side=fixed[ref];set_side(f,side);f.SetPosition(xy(x,y))
        if ref in ['C1','C2']:f.SetOrientationDegrees(270)
        if ref in ['C3','C4']:f.SetOrientationDegrees(90)
        if ref=='R1':f.SetOrientationDegrees(180)
        if ref=='R2':f.SetOrientationDegrees(90)
        if ref=='R122':f.SetOrientationDegrees(0)
        if ref=='D2':f.SetOrientationDegrees(180)
        if ref in ['D4','Y1']:f.SetOrientationDegrees(90)
        if ref in ['U11','R44','R45','C108']:f.SetOrientationDegrees(270)
        if ref=='C107':f.SetOrientationDegrees(180)
        if ref in power_fixed:f.SetOrientationDegrees(power_fixed[ref][2])
        env=envelope(f)
        if not silk_safe(f):raise RuntimeError(('Fixed silkscreen / mask collision',ref))
        sides=occupied.keys() if ref in usb else [f.GetLayer()]
        for side in sides:
            conflicts=[r for rect,r in occupied[side] if r!='legend '+ref and intersects(env,rect)]
            if conflicts:raise RuntimeError(('Fixed placement collision',ref,conflicts,env))
            occupied[side].append((env,ref))
        record(f,old)
    # Reserve short, paired transceiver/clock routing corridors next to the
    # card edge. These are routing reservations, not copper keepout zones.
    occupied[p.F_Cu].append(((108,109.1,121.0,116.35),'PCIe / REFCLK routing corridor'))
    occupied[p.F_Cu].append(((106.65,115.15,108.4,116.35),'REFCLK left via escape corridor'))
    occupied[p.B_Cu].append(((108.8,106.7,111,108.65),'SERDES escape corridor'))
    occupied[p.B_Cu].append(((110.8,108.7,119.5,109.6),'SERDES / clock crossing corridor'))
    occupied[p.B_Cu].append(((106.7,115.2,108.5,116.4),'REFCLK edge return corridor'))
    occupied[p.B_Cu].append(((106.7,115.45,117.15,116.4),'REFCLK lower paired return corridor'))
    occupied[p.B_Cu].append(((113.7,77.45,116.3,82.5),'USB ESD routing corridor'))
    occupied[p.B_Cu].append(((109.2,78.1,113.65,82.6),'USB crystal routing corridor'))
    occupied[p.F_Cu].append(((113.85,76.95,116.0,77.9),'USB connector fanout corridor'))
    for side,rect,label in power_reservations():
        occupied[p.F_Cu if side=='F' else p.B_Cu].append((rect,label))
    from place_card_configuration import arrange_fixed as arrange_flash, arrange_reset
    configuration=arrange_flash(board,parts,occupied,envelope,intersects,record,silk_safe=silk_safe)
    from place_card_usb_local import arrange as arrange_usb_local, arrange_extra_logic
    usb_local=arrange_usb_local(board,parts,occupied,envelope,intersects,record,silk_safe=silk_safe)
    from place_card_monitors import arrange as arrange_monitors, references as monitor_references
    monitors=arrange_monitors(board,parts,occupied,envelope,intersects,record,silk_safe=silk_safe)
    monitor_refs=set(monitor_references())
    from place_card_sources import arrange as arrange_sources, references as source_references
    sources=arrange_sources(board,parts,occupied,envelope,intersects,record,silk_safe=silk_safe)
    source_refs=set(source_references())
    # The large Schmitt AND package must precede the per-ball capacitor search;
    # reserve it as one IC/bypass group, then place the smaller logic later.
    from place_card_usb_local import LocalPlacer, EXTRA_LOGIC
    thermal_local=[]
    if 'U42' in fps:
        thermal=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
        thermal.group('U42',(115.,100.,0.,'B'),[('C151','5','1')],search_radius=3)
        thermal_local=list(thermal.rows)
    early_logic=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
    early_logic.group('U22',(117.35,112.43,0,'B'),[('C150','14','1')],search_radius=.5)
    logic_local=list(early_logic.rows)
    from place_card_decoupling import arrange as arrange_decoupling
    decoupling=arrange_decoupling(board,parts,occupied,envelope,intersects,record,extra_check=power_escape_safe)
    local_caps={row['ref'] for row in decoupling}
    late_logic=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
    for ic,anchor,caps in EXTRA_LOGIC:
        if ic=='U22':continue
        try:late_logic.group(ic,anchor,caps,search_radius=15)
        except RuntimeError:
            # Small logic may use either face; keep the local bypass atomic.
            late_logic.group(ic,(112.,87.5,90,'F'),caps,search_radius=30)
    logic_local+=late_logic.rows
    configuration+=arrange_reset(board,parts,occupied,envelope,intersects,record,silk_safe=silk_safe)
    companion_refs={row['ref'] for row in usb_local+logic_local+configuration+thermal_local}|source_refs
    anchors={
        'U4':(104.5,81.8,p.F_Cu),'U3':(114.5,82,p.F_Cu),'U5':(124.5,82,p.F_Cu),
        'U20':(114,88,p.B_Cu),'U21':(121,88,p.B_Cu),
        'U32':(104,82,p.B_Cu),'L4':(104,85,p.B_Cu),
    }
    offsets=[(i*.25,j*.25) for i in range(-116,117) for j in range(-184,185)]
    offsets.sort(key=lambda q:q[0]*q[0]+q[1]*q[1])
    def area(f):
        r=envelope(f);return (r[2]-r[0])*(r[3]-r[1])
    movable=[f for ref,f in fps.items() if ref not in fixed and ref not in usb and ref!='J1' and not ref.startswith('NT') and ref not in local_caps and ref not in monitor_refs and ref not in companion_refs]
    # Large ICs first; power inductors before their nearby small components.
    movable.sort(key=lambda f:(0 if f.GetReference().startswith('U') else 1 if f.GetReference().startswith(('L','FB')) else 2 if f.GetReference().startswith('C') else 3,-area(f),f.GetReference()))
    failed=[]
    for f in movable:
        ref=f.GetReference();old=list(parts[ref].get('place') or [])
        ox,oy=mm(f.GetPosition().x),mm(f.GetPosition().y)
        original_side=f.GetLayer()
        if ref in anchors:ox,oy,original_side=anchors[ref]
        # Passives follow the source's starting region; flipping sides is a
        # last placement fallback, reported explicitly in the movement table.
        sides=[original_side, p.B_Cu if original_side==p.F_Cu else p.F_Cu]
        found=False
        for side in sides:
            set_side(f,side)
            angles=[f.GetOrientationDegrees()]
            if ref.startswith(('R','C','FB')):angles.append((angles[0]+90)%360)
            for dx,dy in offsets:
                x,y=ox+dx,oy+dy
                if not(100.5<x<129.5 and 70.5<y<116.4):continue
                for angle in angles:
                    f.SetOrientationDegrees(angle);f.SetPosition(xy(x,y));r=envelope(f)
                    if r[0]<100.5 or r[2]>129.5 or r[1]<70.5 or r[3]>116.4:continue
                    if any(intersects(r,b) for b,_ in occupied[side]):continue
                    if not silk_safe(f):continue
                    # Through-hole copper/stakes occupy both faces.
                    other=p.B_Cu if side==p.F_Cu else p.F_Cu
                    if any(has_drilled_hole(a) for a in f.Pads()) and any(intersects(r,b) for b,_ in occupied[other]):continue
                    occupied[side].append((r,ref))
                    if any(has_drilled_hole(a) for a in f.Pads()):occupied[other].append((r,ref))
                    found=True;break
                if found:break
            if found:break
        if not found:failed.append(ref)
        else:record(f,old)
    if failed:raise RuntimeError(('No collision-free position',failed))
    from route_card_monitor_sense import prepare as place_kelvin_pickups, audit as audit_kelvin_pickups
    kelvin=place_kelvin_pickups(board)
    for row in kelvin['channels']:record(fps[row['net_tie']],list(parts[row['net_tie']]['place']))
    assert audit_kelvin_pickups(board)['pass']
    root=Path(__file__).resolve().parents[1]
    (root/'build/a2/a3-kelvin-placement.json').write_text(json.dumps(kelvin,indent=2)+'\n')
    (root/'build/a2/a3-placement.json').write_text(json.dumps({'status':'PLACEMENT_ONLY_ROUTING_REMAINS','moves':moves,'failed':failed,'decoupling':decoupling,'monitors':monitors,'sources':sources,'usb_local':usb_local,'logic_local':logic_local,'configuration':configuration,'thermal_local':thermal_local,'core_via_reserved_balls':['N8','N9','N10','M13']},indent=2)+'\n')
    print('A3 placement:',len(moves),'parts; fixed edge/USB/FPGA/flash/JTAG; no envelope overlap',flush=True)
