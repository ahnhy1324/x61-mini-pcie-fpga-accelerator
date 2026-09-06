from pathlib import Path
import json
import subprocess
import re
import xml.etree.ElementTree as ET
import pcbnew as pcb
ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/'hardware/x61_accel'
BUILD=ROOT/'build/a2'
LIB=Path('C:/Program Files/KiCad/9.0/share/kicad')
parts=json.loads((BUILD/'parts.json').read_text())
def base_file(name):
    return subprocess.check_output(['git','show','e7494a8:hardware/x61_accel/'+name],cwd=ROOT)
# Actual PCB footprint population; retain A1 edge geometry and rule areas.
basepath=BUILD/'a1.kicad_pcb'
base_text=base_file('x61_accel.kicad_pcb').decode()
if 'U30' in parts:
    from card_layout_rules import board_text
    base_text=board_text(base_text)
# Avoid BOARD.Remove on this KiCad build: removing drawings corrupts SWIG wrappers.
for m in list(re.finditer(r'\t\(gr_(?:text|line|rect)\b.*?\n\t\)',base_text,re.S))[::-1]:
    if '(layer "Dwgs.User")' in m.group():
        base_text=base_text[:m.start()]+base_text[m.end():]
basepath.write_text(base_text)
b=pcb.LoadBoard(str(basepath))
print('Board loaded',len(list(b.GetFootprints())),flush=True)
def pos(x,y): return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
if 'U30' in parts:
    notch=json.loads((BUILD/'a3-settings.json').read_text())['connector_notch']
    cx=notch['center_x'];left=cx-notch['width']/2;right=cx+notch['width']/2
    front=notch['front_y'];rear=notch['rear_y'];radius=.25  # Proposed tool radius; assembly-clearance verification required.
    top=next(d for d in b.GetDrawings() if d.GetLayer()==pcb.Edge_Cuts and d.GetShape()==pcb.SHAPE_T_SEGMENT and
             d.GetStart()==pos(100,70) and d.GetEnd()==pos(130,70))
    top.SetEnd(pos(left,front))
    def edge_line(a,z):
        d=pcb.PCB_SHAPE(b);d.SetShape(pcb.SHAPE_T_SEGMENT);d.SetStart(pos(*a));d.SetEnd(pos(*z));d.SetLayer(pcb.Edge_Cuts);d.SetWidth(pcb.FromMM(.05));b.Add(d)
    def edge_arc(a,m,z):
        d=pcb.PCB_SHAPE(b);d.SetShape(pcb.SHAPE_T_ARC);d.SetArcGeometry(pos(*a),pos(*m),pos(*z));d.SetLayer(pcb.Edge_Cuts);d.SetWidth(pcb.FromMM(.05));b.Add(d)
    k=radius*(1-2**-.5)
    edge_line((left,front),(left,rear-radius))
    edge_arc((left,rear-radius),(left+k,rear-k),(left+radius,rear))
    edge_line((left+radius,rear),(right-radius,rear))
    edge_arc((right-radius,rear),(right-k,rear-k),(right,rear-radius))
    edge_line((right,rear-radius),(right,front));edge_line((right,front),(130,70))
jtag_text = '(footprint "JTAG_Pogo_2x03_P1.27_A2" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)\n'
for i in range(6):
    x,y=(i%2)*1.27-0.635,(i//2)*1.27-1.27
    jtag_text += f'(pad "{i+1}" smd roundrect (at {x} {y}) (size 0.8 0.8) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.2))\n'
jtag_text += '(fp_rect (start -1.2 -1.9) (end 1.2 1.9) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd")))'
custom_folder=BUILD/'custom.pretty'; custom_folder.mkdir(exist_ok=True)
(custom_folder/'JTAG_Pogo_2x03_P1.27_A2.kicad_mod').write_text(jtag_text)
# Consume KiCad's netlist, including its unique no-connect net names.
netlist=ET.parse(BUILD/'net.xml')
for net in netlist.findall('.//nets/net'):
    for node in net.findall('node'):
        ref,pin=node.get('ref'),node.get('pin')
        if ref in parts and pin in parts[ref]['pins']:
            expected=parts[ref]['pins'][pin]
            assert expected is None or expected==net.get('name').rsplit('/',1)[-1],(ref,pin,expected,net.get('name'))
            parts[ref]['pins'][pin]=net.get('name')
netobjects={}
for p in parts.values():
    for net in p['pins'].values():
        if net and net not in netobjects:
            obj=pcb.NETINFO_ITEM(b,net); b.Add(obj); netobjects[net]=obj
print('Nets added',len(netobjects),len(list(b.GetFootprints())),flush=True)
for ref,p in parts.items():
    if ref.startswith('#'): continue
    if ref=='J1': f=next(f for f in b.GetFootprints() if f.GetReference()=='J1')
    else:
        lib,name=p['footprint'].split(':')
        folder=(custom_folder if (custom_folder/(name+'.kicad_mod')).exists() else CAD/'x61.pretty') if lib=='x61' else LIB/'footprints'/(lib+'.pretty')
        f=pcb.FootprintLoad(str(folder),name)
        if not f: raise RuntimeError(p['footprint'])
        f.SetFPID(pcb.LIB_ID(lib,name))
        f.SetReference(ref); f.SetValue(p['value'])
        x,y,angle,side=p['place']
        f.SetPosition(pos(x,y)); f.SetOrientationDegrees(angle)
        b.Add(f)
        if side=='B': f.Flip(f.GetPosition(),False)
    f.SetValue(p['value'])
    for name,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('Datasheet','datasheet'),('HeightMax_mm','component_height_max_mm')]:
        if key in p:
            field=f.GetFieldByName(name)
            if not field:
                field=f.AddField(pcb.PCB_FIELD(f,f.GetNextFieldId(),name))
            field.SetText(str(p[key]));field.SetVisible(False)
    path=pcb.KIID_PATH()
    for item in p['path'].strip('/').split('/'): path.push_back(pcb.KIID(item))
    f.SetPath(path)
    for pad in f.Pads():
        n=pad.GetNumber()
        if n and n not in p['pins']: raise RuntimeError((ref,'unexpected pad',n))
        net=p['pins'].get(n)
        pad.SetNet(netobjects[net] if net else b.FindNet(0))
    f.SetAttributes(f.GetAttributes() & ~pcb.FP_EXCLUDE_FROM_BOM)
    if p.get('exclude_from_bom'):f.SetAttributes(f.GetAttributes() | pcb.FP_EXCLUDE_FROM_BOM)
    if p.get('exclude_from_pos_files'):f.SetAttributes(f.GetAttributes() | pcb.FP_EXCLUDE_FROM_POS_FILES)
    f.SetDNP(bool(p.get('dnp')))
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
footprints={f.GetReference():f for f in b.GetFootprints()}

if 'U30' in parts:
    from place_card_a3 import arrange
    arrange(b,parts)
    for f in b.GetFootprints():
        for field in f.GetFields():
            field.SetMirrored(f.IsFlipped())
def pad_at(ref,number): return next(p for p in footprints[ref].Pads() if p.GetNumber()==number)
def track(a,z,net,layer,width=0.2):
    t=pcb.PCB_TRACK(b); t.SetStart(a); t.SetEnd(z); t.SetNet(net); t.SetLayer(layer); t.SetWidth(pcb.FromMM(width)); b.Add(t)
for u,l in ([] if 'U30' in parts else [('U4','L1'),('U3','L2'),('U5','L3')]):
    switch_pin=next(pin for pin,net in parts[u]['pins'].items() if net and net.rsplit('/',1)[-1]=='SW_'+u)
    a,z=pad_at(u,switch_pin),pad_at(l,'1')
    mid=pos(pcb.ToMM(z.GetPosition().x)-0.25,pcb.ToMM(a.GetPosition().y))
    track(a.GetPosition(),mid,a.GetNet(),pcb.F_Cu)
    track(mid,z.GetPosition(),a.GetNet(),pcb.F_Cu)
for ref in (() if 'U30' in parts else ('C7','C11','C16')):
    pad=pad_at(ref,'2'); origin=pad.GetPosition()
    end=pos(pcb.ToMM(origin.x)+1.0,pcb.ToMM(origin.y))
    via=pcb.PCB_VIA(b); via.SetPosition(end); via.SetWidth(pcb.FromMM(0.5)); via.SetDrill(pcb.FromMM(0.3)); via.SetViaType(pcb.VIATYPE_THROUGH)
    via.SetLayerPair(pcb.F_Cu,pcb.B_Cu); via.SetNet(pad.GetNet()); b.Add(via)
    track(origin,end,pad.GetNet(),pcb.F_Cu)
for layer in (pcb.In1_Cu,pcb.In4_Cu):
    zone=pcb.ZONE(b); zone.SetLayer(layer); zone.SetNet(netobjects['GND'])
    zone.SetLocalClearance(pcb.FromMM(0.2)); zone.SetMinThickness(pcb.FromMM(0.15)); zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    outline=zone.Outline(); outline.NewOutline()
    # Mini Card CEM 1.2 section3.4.2 requires a plane void beneath fingers.
    # Finger copper starts y118.4; end the return planes 0.35mm before that.
    ground_end=118.05 if 'U33' in parts else 116.3
    for x,y in [(100.4,70.4),(129.6,70.4),(129.6,ground_end),(100.4,ground_end)]: outline.Append(pcb.FromMM(x),pcb.FromMM(y))
    b.Add(zone)
# Assembly/debug legends are actual silkscreen, not Fab-layer annotations.
# Keep text outside pads, package bodies, mounting keepouts and previous text.
def bounds(item):
    r=item.GetEffectiveTextShape().BBox() if hasattr(item,'GetEffectiveTextShape') else item.GetBoundingBox()
    return tuple(pcb.ToMM(v) for v in (r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()))

def overlap(a,z,gap=0.17):
    return not (a[2]+gap<z[0] or z[2]+gap<a[0] or a[3]+gap<z[1] or z[3]+gap<a[1])

obstacles={pcb.F_SilkS:[],pcb.B_SilkS:[]}
for f in footprints.values():
    side=pcb.B_SilkS if f.GetLayer()==pcb.B_Cu else pcb.F_SilkS
    courtyard=pcb.B_CrtYd if side==pcb.B_SilkS else pcb.F_CrtYd
    edges=[bounds(g) for g in f.GraphicalItems() if g.GetLayer()==courtyard]
    if edges and not f.GetReference().startswith('TP'):
        obstacles[side].append((min(r[0] for r in edges),min(r[1] for r in edges),max(r[2] for r in edges),max(r[3] for r in edges)))
    for pad in f.Pads():
        for layer,mask in ((pcb.F_SilkS,pcb.F_Mask),(pcb.B_SilkS,pcb.B_Mask)):
            if pad.IsOnLayer(mask): obstacles[layer].append(bounds(pad))
    for g in f.GraphicalItems():
        if g.GetLayer() in obstacles: obstacles[g.GetLayer()].append(bounds(g))

def silk_fits(text,side):
    r=bounds(text)
    if r[0]<100.6 or r[2]>129.4 or r[1]<70.6 or r[3]>116.4: return False
    if 'U30' in parts and overlap(r,(left,front,right,rear),gap=.15): return False
    for hx in (102.9,127.1):
        # Mounting head/washer keepout, not merely the drill diameter.
        x=max(r[0],min(hx,r[2])); y=max(r[1],min(72.9,r[3]))
        if (x-hx)**2+(y-72.9)**2<2.6**2: return False
    return not any(overlap(r,o) for o in obstacles[side])

silk_labels=[]
def silk(label,x,y,side=pcb.F_SilkS,angle=0,size=0.8):
    t=pcb.PCB_TEXT(b); t.SetText(label); t.SetPosition(pos(x,y)); t.SetLayer(side)
    t.SetTextSize(pos(size,size)); t.SetTextThickness(pcb.FromMM(0.1)); t.SetTextAngleDegrees(angle)
    t.SetMirrored(side==pcb.B_SilkS)
    if not silk_fits(t,side): raise RuntimeError(('silkscreen legend collision',label,bounds(t),[o for o in obstacles[side] if overlap(bounds(t),o)]))
    b.Add(t); obstacles[side].append(bounds(t)); silk_labels.append(label)

unplaced_legends=[]
if 'U30' not in parts:
    for label,x,y in [('PWR',108,76.1),('PG',111,76.1),('DONE',119,76.1),('1',113.25,71.7)]: silk(label,x,y)
    silk('X61 FPGA A2',127.5,98.5,angle=90,size=1)
    silk('J2 1V8',115,76.1)
    silk('PCIE x1',112,115.4)
    for ref,label in [('TP1','PRG#'),('TP2','INIT#'),('TP3','DONE'),('TP4','PGIO'),('TP5','PGA'),('TP6','FLT#'),('TP7','VIN'),('TP8','1V1'),('TP9','1V8'),('TP10','2V5'),('TP11','GND')]:
        x,y,_,_=parts[ref]['place']
        if ref=='TP1': x,y=109.7,74.4
        if ref=='TP2': x=107.0
        if ref=='TP5': x=119.5
        silk(label,x,y-1.5,pcb.B_SilkS)
    for label,y in [('J2 FRONT 1V8',110.5),('1 VTREF 2 GND',111.8),('3 TCK 4 TMS',113.1),('5 TDI 6 TDO',114.4)]:
        silk(label,121.2,y,pcb.B_SilkS)
else:
    short_labels=['PRG','INI','DON','PGI','ALL','FLT','VIN','1V1','1V8','2V5','GND','VB5','3V3','CC1','CC2','PWE','ARM','SEL','OEN','UEN','UFL','UB3','SRC','SLT','VOK','IOK','COK','AOK']
    test_refs=sorted((r for r in footprints if r.startswith('TP')),key=lambda r:int(r[2:]))
    assert len(test_refs)==len(short_labels)
    for i,(ref,label) in enumerate(zip(test_refs,short_labels)):
        x=103.9 if i<14 else 126.1;y=86.5+(i%14)*2.15
        silk(label,x,y,size=.8)
    for label,x in [('PWR',109),('PG',115),('DONE',121)]:silk(label,x,89)
    silk('USB PROG',115,78.6)
    silk('JTAG 1V8',125.0,115.6,pcb.B_SilkS)
    def near_label(ref,label):
        f=footprints[ref];x,y=pcb.ToMM(f.GetPosition().x),pcb.ToMM(f.GetPosition().y)
        side=pcb.B_SilkS if f.GetLayer()==pcb.B_Cu else pcb.F_SilkS
        for distance in (1.3,1.8,2.3,2.8,3.4,4.0,4.8):
            for dx,dy in [(0,-distance),(0,distance),(-distance,0),(distance,0)]:
                t=pcb.PCB_TEXT(b);t.SetText(label);t.SetPosition(pos(x+dx,y+dy));t.SetLayer(side)
                t.SetTextSize(pos(.8,.8));t.SetTextThickness(pcb.FromMM(.1));t.SetMirrored(side==pcb.B_SilkS)
                if silk_fits(t,side):
                    b.Add(t);obstacles[side].append(bounds(t));silk_labels.append(label);return
        unplaced_legends.append({'ref':ref,'label':label,'reason':'No clear nearby silk location; assembly map required'})
    aliases={'PROGRAM_N':'PRG#','INIT_N':'INIT#','INPUT_FAULT_N':'FLT#','CORE_1V1':'CORE','IO_1V8':'IO','RAW_2V5':'AUX','VIN_PROTECTED':'VIN','USB_MAIN_EN':'USBEN','USB_MAIN_FAULT_N':'UFLT#','USB_MAIN_3V3':'U3V3','SELECTED_3V3':'SRC','SLOT_SELECTED':'SLOT'}

# Reference fields stay linked to their footprints. A dense 0402 array cannot
# always fit every reference; omitted ones remain on Fab/assembly outputs.
visible_refs=[]; hidden_refs=[]
for ref,f in sorted(footprints.items(),key=lambda kv:(not kv[0].startswith(('U','J','TP','D','L','FB')),kv[0])):
    if ref=='J1' or ref.startswith('NT'): hidden_refs.append(ref); continue
    side=pcb.B_SilkS if f.GetLayer()==pcb.B_Cu else pcb.F_SilkS
    t=f.Reference(); t.SetLayer(side); t.SetTextSize(pos(0.8,0.8)); t.SetTextThickness(pcb.FromMM(0.1))
    t.SetTextAngleDegrees(0); t.SetMirrored(side==pcb.B_SilkS)
    x,y=pcb.ToMM(f.GetPosition().x),pcb.ToMM(f.GetPosition().y)
    candidate_offsets=[]
    distances=(1.15,1.5,1.9,2.3,2.8,3.4) if ref.startswith(('U','J','TP','L','FB')) else (1.15,1.5,1.9,2.3)
    for d in distances:
        candidate_offsets.extend([(0,-d),(0,d),(-d,0),(d,0)])
    if ref=='U1': candidate_offsets=[(-11.8,0),(0,-9.65),(-10,0),(10,0)]
    for dx,dy in candidate_offsets:
        t.SetPosition(pos(x+dx,y+dy))
        if silk_fits(t,side):
            t.SetVisible(True); obstacles[side].append(bounds(t)); visible_refs.append(ref); break
    else: t.SetVisible(False); hidden_refs.append(ref)
(BUILD/'silkscreen-audit.json').write_text(json.dumps({'minimum_text_mm':0.8,'stroke_mm':0.1,'named_legends':silk_labels,'unplaced_functional_legends':unplaced_legends,'visible_references':visible_refs,'references_only_on_assembly':hidden_refs},indent=2)+'\n')
print('Silkscreen:',len(silk_labels),'legends,',len(visible_refs),'visible references;',len(hidden_refs),'references retained on assembly only',flush=True)
b.BuildConnectivity()
pcb.ZONE_FILLER(b).Fill(b.Zones())
title=b.GetTitleBlock(); title.SetRevision('A3' if 'U30' in parts else 'A2'); title.SetTitle('X61 FPGA - hardware placement review')
title.SetComment(0,'NOT FOR FABRICATION - initial GND/SW routing only; remaining routing pending')
txt=pcb.PCB_TEXT(b); txt.SetText(('A3' if 'U30' in parts else 'A2')+' PCB HARDWARE REVIEW\nNOT FOR FABRICATION'); txt.SetPosition(pos(115,65)); txt.SetLayer(pcb.Dwgs_User); txt.SetTextSize(pos(1,1)); b.Add(txt)
from audit_3d import attach_models
attach_models(b,'card')
from card_vendor_models import attach_models as attach_reviewed_package_models
attach_reviewed_package_models(b)
pcb.SaveBoard(str(BUILD/'x61_accel.kicad_pcb'),b)
