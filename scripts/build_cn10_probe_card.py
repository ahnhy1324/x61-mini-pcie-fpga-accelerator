"""Build the passive CN10 Mini Card. Run with KiCad Python."""

import argparse
import json
from pathlib import Path
import shutil
import sys
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb

from sync_card_metadata import _expression


ROOT = Path(__file__).resolve().parents[1]
A3 = ROOT / 'hardware/x61_accel_a3'
NAME = 'cn10_probe_card'
EDGE = 'Mini_PCIe_Full_CardEdge_A1'
EDGE_ID = f'card_edge:{EDGE}'
TEST = 'TestPoint_Pad_D1.5mm'
TEST_ID = f'TestPoint:{TEST}'
GROUND = (4, 9, 15, 18, 21, 26, 27, 29, 34, 35, 40, 50)
# Probe ref, connector pin, physical label, CAD X, CAD Y.
MEASURE = (
    ('TP1', 2, 'P02 3V3', 103.6, 104),
    ('TP2', 7, 'P07 CLKREQ#', 107.04, 95),
    ('TP3', 6, 'P06 1V5', 106.9, 112.4),
    ('TP4', 22, 'P22 PERST#', 114.8, 99),
    ('TP5', 24, 'P24 3V3', 115.6, 111),
    ('TP6', 39, 'P39', 120.4, 106),
    ('TP7', 41, 'P41', 123.6, 106),
    ('TP8', 52, 'P52 3V3', 126.8, 95),
    ('TP12', 37, 'P37', 117.2, 106),
    ('TP13', 43, 'P43', 126.8, 106),
    ('TP14', 48, 'P48 1V5', 121.72, 95),
    ('TP15', 28, 'P28 1V5', 117.2, 90.8),
)
RETURNS = (('TP9', 104.5, 95), ('TP10', 112.26, 99), ('TP11', 124.26, 95), ('TP16', 114.66, 90.8))
OPTIONS = (37, 39, 41, 43)
REVISION = 'M1.2'
LIB = Path(sys.executable).resolve().parents[1] / 'share/kicad'


def uid(key):
    return str(uuid5(NAMESPACE_URL, f'{NAME}/{key}'))


def vector(x, y):
    return pcb.VECTOR2I(round(x * 1_000_000), round(y * 1_000_000))


def terminal_net(pin):
    if pin in GROUND:
        return 'GND'
    return next((f'CN10_{p:02d}' for _, p, _, _, _ in MEASURE if p == pin), None)


def footprint(board, library, name, library_name, ref, value, at):
    item = pcb.FootprintLoad(str(library), name)
    item.SetFPID(pcb.LIB_ID(library_name, name))
    item.SetReference(ref)
    item.SetValue(value)
    item.SetPosition(vector(*at))
    item.SetPath(pcb.KIID_PATH(f'/{uid("sheet")}/{uid(ref)}'))
    for field in (item.Reference(), item.Value()):
        field.SetVisible(False)
    board.Add(item)
    return item


def track(board, net, layer, width, *path):
    for a, b in zip(path, path[1:]):
        item = pcb.PCB_TRACK(board)
        item.SetStart(vector(*a))
        item.SetEnd(vector(*b))
        item.SetLayer(layer)
        item.SetWidth(pcb.FromMM(width))
        item.SetNet(net)
        board.Add(item)


def via(board, net, at):
    item = pcb.PCB_VIA(board)
    item.SetViaType(pcb.VIATYPE_THROUGH)
    item.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    item.SetPosition(vector(*at))
    item.SetWidth(pcb.FromMM(.65))
    item.SetDrill(pcb.FromMM(.30))
    item.SetNet(net)
    board.Add(item)


def mark(board, text, x, y, size=.83):
    item = pcb.PCB_TEXT(board)
    item.SetText(text)
    item.SetLayer(pcb.F_SilkS)
    item.SetTextSize(vector(size, size))
    item.SetTextThickness(pcb.FromMM(.13))
    item.SetPosition(vector(x, y))
    board.Add(item)


def build_pcb(folder):
    board = pcb.BOARD()
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(pcb.FromMM(1))
    board.GetTitleBlock().SetTitle('X61 CN10 passive socket probe')
    board.GetTitleBlock().SetRevision(REVISION)
    nets = {}
    for name in ['GND', *(terminal_net(pin) for _, pin, *_ in MEASURE)]:
        nets[name] = pcb.NETINFO_ITEM(board, '/' + name)
        board.Add(nets[name])

    # The key, shoulders, insertion datum and screw holes are from the A3.
    # Complete the top edge across the position occupied by the A3 USB notch.
    source = pcb.LoadBoard(str(A3 / 'x61_accel.kicad_pcb'))
    for shape in source.GetDrawings():
        if shape.GetLayer() != pcb.Edge_Cuts:
            continue
        if max(shape.GetStartY(), shape.GetEndY()) <= pcb.FromMM(75.72):
            continue
        copy = pcb.PCB_SHAPE(board)
        copy.SetShape(shape.GetShape())
        if shape.GetShape() == pcb.SHAPE_T_ARC:
            copy.SetArcGeometry(shape.GetStart(), shape.GetArcMid(), shape.GetEnd())
        else:
            copy.SetStart(shape.GetStart())
            copy.SetEnd(shape.GetEnd())
        copy.SetWidth(shape.GetWidth())
        copy.SetLayer(pcb.Edge_Cuts)
        board.Add(copy)
    top = pcb.PCB_SHAPE(board)
    top.SetShape(pcb.SHAPE_T_SEGMENT)
    top.SetStart(vector(100, 70))
    top.SetEnd(vector(130, 70))
    top.SetWidth(pcb.FromMM(.05))
    top.SetLayer(pcb.Edge_Cuts)
    board.Add(top)

    library = folder / 'card_edge.pretty'
    library.mkdir(exist_ok=True)
    edge_file = A3 / 'x61.pretty' / (EDGE + '.kicad_mod')
    shutil.copyfile(edge_file, library / edge_file.name)
    edge = footprint(board, library, EDGE, 'card_edge', 'J1', 'MINI PCIe EDGE', (115, 120.95))
    edge.SetExcludedFromBOM(True)
    edge.SetExcludedFromPosFiles(True)
    pads = {int(pad.GetNumber()): pad for pad in edge.Pads() if pad.GetNumber()}
    for pin in pads:
        if name := terminal_net(pin):
            pads[pin].SetNet(nets[name])
        else:
            # KiCad creates a separate net for each explicit sheet NC.
            name = f'unconnected-(J1-P{pin:02d}-Pad{pin})'
            entry = pcb.NETINFO_ITEM(board, name)
            board.Add(entry)
            pads[pin].SetNet(entry)

    for ref, pin, caption, x, y in MEASURE:
        name = terminal_net(pin)
        tp = footprint(board, LIB / 'footprints/TestPoint.pretty', TEST, 'TestPoint', ref, name, (x, y))
        tp.FindPadByNumber('1').SetNet(nets[name])
        launch_x = pcb.ToMM(pads[pin].GetPosition().x)
        if pin in OPTIONS:
            assert pads[pin].IsOnLayer(pcb.F_Cu)
            # Keep the same launch and splay the outer contacts at 45 degrees.
            track(board, nets[name], pcb.F_Cu, .25, (launch_x,119.6),
                  (launch_x,115.0), (x,115.0-abs(x-launch_x)), (x,y))
        elif pads[pin].IsOnLayer(pcb.B_Cu):
            landing = (x, y+1.8)
            if launch_x == x:
                track(board, nets[name], pcb.B_Cu, .25, (x,119.6), landing)
            else:
                track(board,nets[name],pcb.B_Cu,.25,
                      (launch_x,119.6),(launch_x,landing[1]+abs(x-launch_x)),landing)
            via(board, nets[name], (x, y+1.8))
            track(board, nets[name], pcb.F_Cu, .25, (x, y+1.8), (x, y))
        else:
            if launch_x == x:
                track(board,nets[name],pcb.F_Cu,.25,(x,119.6),(x,y))
            else:
                track(board,nets[name],pcb.F_Cu,.25,(launch_x,119.6),
                      (launch_x,y+1.8+abs(x-launch_x)),(x,y+1.8),(x,y))
        if pin in (48, 52):
            label, voltage = caption.split()
            label_x = x + (-.55 if pin == 48 else .55)
            mark(board, label, label_x, y-1.7)
            mark(board, voltage, label_x, y-3.15)
        else:
            mark(board, caption, min(126.9, max(104.0, x)), y-1.7)
    for ref, x, y in RETURNS:
        tp = footprint(board, LIB / 'footprints/TestPoint.pretty', TEST, 'TestPoint', ref, 'GND', (x,y))
        tp.FindPadByNumber('1').SetNet(nets['GND'])
        via(board, nets['GND'], (x,y+1.8))
        track(board, nets['GND'], pcb.F_Cu, .25, (x,y+1.8), (x,y))
        if ref == 'TP11':
            mark(board, 'GND', x, y-1.7)
        else:
            mark(board, 'GND', x-2.55, y)
    for pin in GROUND:
        x = pcb.ToMM(pads[pin].GetPosition().x)
        layer = pcb.F_Cu if pads[pin].IsOnLayer(pcb.F_Cu) else pcb.B_Cu
        if layer == pcb.F_Cu:
            # The pin 21 ground transition is offset away from PERST on the back.
            path = [(x, 119.6), (x, 116.1)]
            if pin == 21:
                path.append((113.95, 115.65))
            if pin in (27, 29):
                # Give the P28 track room between the two ground transitions.
                path = [(x,119.6),(x,116.55),(x+(-.4 if pin==27 else .4),116.15)]
            track(board, nets['GND'], layer, .25, *path)
            via(board, nets['GND'], path[-1])
        else:
            track(board,nets['GND'],layer,.25,(x,119.6),(x,116.1))

    # The bottom reference plane stops short of the exposed contact lands.
    plane = pcb.ZONE(board)
    plane.SetLayer(pcb.B_Cu)
    plane.SetNet(nets['GND'])
    plane.SetLocalClearance(pcb.FromMM(.20))
    plane.SetMinThickness(pcb.FromMM(.2))
    plane.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    polygon = plane.Outline()
    polygon.NewOutline()
    for x,y in ((101,78),(129,78),(129,116.4),(128.4,117),(101.6,117),(101,116.4)):
        polygon.Append(vector(x,y))
    board.Add(plane)
    mark(board, 'X61 CN10', 115, 76, 1.4)
    mark(board, 'PASSIVE PROBE  ' + REVISION, 115, 79, .98)
    mark(board, 'POWER OFF TO INSERT', 115, 81.6)
    mark(board, 'NO EXTERNAL POWER', 115, 84.2)
    mark(board, 'HIGH Z ONLY', 115, 86.6)
    mark(board, 'ISOLATED OPTIONS', 122, 102.1, .8)

    target = folder / f'{NAME}.kicad_pcb'
    pcb.SaveBoard(str(target), board)
    data = target.read_text(encoding='utf-8')
    stack = '''(stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.012))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "core") (thickness 0.93) (material "FR4"))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.012))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "Selective hard gold fingers; ENIG body")
    )'''
    assert '(stackup' not in data
    target.write_text(data.replace('(setup', f'(setup\n{stack}', 1), encoding='utf-8', newline='\n')
    # Load the project settings and then fill the native zone.
    manager = pcb.GetSettingsManager()
    manager.LoadProject(str(target.with_suffix('.kicad_pro')))
    board = pcb.LoadBoard(str(target))
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(target), board)


def schematic(folder):
    # Passive pin types reflect the test board. Only map ports that this fixture exposes.
    lib_sym = 'cn10:Mini_Card_Contacts'
    pins = {i: ((-25.4 if i <= 26 else 25.4), 31.75-2.54*((i-1)%26)) for i in range(1,53)}
    fields = [
        f'(symbol "{lib_sym}" (pin_names (offset 1.27)) (in_bom no) (on_board yes)',
        '(property "Reference" "J" (at 0 36.83 0) (effects (font (size 1.27 1.27))))',
        '(property "Value" "MINI PCIe EDGE" (at 0 34.29 0) (effects (font (size 1.27 1.27))))',
        '(symbol "Mini_Card_Contacts_0_1" (rectangle (start -22.86 34.29) (end 22.86 -34.29)'
        ' (stroke (width 0.254) (type default)) (fill (type background))))',
        '(symbol "Mini_Card_Contacts_1_1"',
    ]
    names = {p: caption.replace('P%02d ' % p, '') for _,p,caption,*_ in MEASURE}
    names[24]='3V3 AUX'
    names.update({p:'GND' for p in GROUND})
    names.update({p:'OPT_%02d' % p for p in OPTIONS})
    for pin,(x,y) in pins.items():
        title = names.get(pin, 'P%02d' % pin)
        fields.append(f'(pin passive line (at {x} {y:.2f} {0 if x<0 else 180}) (length 2.54)'
                      f' (name "{title}" (effects (font (size 1 1))))'
                      f' (number "{pin}" (effects (font (size 1 1)))))')
    connector = '\n'.join(fields + [')',')'])
    (folder/'cn10.kicad_sym').write_text(
        '(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'
        + connector.replace(f'"{lib_sym}"','"Mini_Card_Contacts"',1) + '\n)\n',encoding='utf-8',newline='\n')
    raw = (LIB/'symbols/Connector.kicad_sym').read_text(encoding='utf-8')
    tp = _expression(raw, raw.index('(symbol "TestPoint"'))
    tp = tp.replace('(symbol "TestPoint"', '(symbol "Connector:TestPoint"', 1)
    parts = [f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("sheet")}")'
             f' (paper "A4") (title_block (title "X61 CN10 passive socket probe") (rev "{REVISION}"))',
             f'(lib_symbols {connector} {tp})']

    def use(ref, lib, value, fp, x, y, pin_numbers):
        data = [
            ('Reference',ref,x+3.81,y-3.81,''), ('Value',value,x+3.81,y-1.27,''),
            ('Footprint',fp,x,y,'(hide yes)')]
        if ref == 'J1':
            data[0] = ('Reference',ref,x-7.62,y-39.37,'')
            data[1] = ('Value',value,x-7.62,y-36.83,'')
        else:
            data[1] = ('Value',value,x,y,'(hide yes)')
        prop = ''.join(f'(property "{k}" "{v}" (at {a} {b} 0) (effects (font (size 1 1))'
                       f' (justify left) {hide}))' for k,v,a,b,hide in data)
        terminals = ''.join(f'(pin "{pin}" (uuid "{uid(ref+str(pin))}"))' for pin in pin_numbers)
        parts.append(f'(symbol (lib_id "{lib}") (at {x} {y} 0) (unit 1) (in_bom no) (on_board yes)'
                     f' (dnp no) (uuid "{uid(ref)}") {prop} {terminals} (instances (project "{NAME}"'
                     f' (path "/{uid("sheet")}" (reference "{ref}") (unit 1)))))')

    def connect(net, at, end, key):
        x,y = at
        ex,ey = end
        parts.append(f'(wire (pts (xy {x:.2f} {y:.2f}) (xy {ex:.2f} {ey:.2f}))'
                     f' (stroke (width 0) (type default)) (uuid "{uid(key+"wire")}"))')
        parts.append(f'(label "{net}" (at {ex:.2f} {ey:.2f} 0)'
                     f' (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid(key+"label")}"))')

    jx,jy=86.36,80.01
    use('J1',lib_sym,'MINI PCIe EDGE',EDGE_ID,jx,jy,range(1,53))
    for pin,(x,y) in pins.items():
        a,b = jx+x,jy-y
        net = terminal_net(pin)
        if net:
            connect(net,(a,b),(a+(-15.24 if x<0 else 6.35),b),f'edge-{pin}')
        else:
            parts.append(f'(no_connect (at {a:.2f} {b:.2f}) (uuid "{uid(f"NC-{pin}")}"))')
    def note(txt, x, y, size=1.27, bold=False):
        weight = '(bold yes)' if bold else ''
        parts.append(f'(text "{txt}" (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size}) {weight})'
                     f' (justify left)) (uuid "{uid(txt+str(x)+str(y))}"))')

    note('X61   /   CN10   /   PASSIVE SOCKET PROBE',24.13,20.32,2.15,True)
    note('High-impedance measurements only. Remove power before insertion or removal.',24.13,29.21,1.4)
    note('01    CARD EDGE',24.13,40.64,1.45,True)
    for x, title in [(144.78,'02    SUPPLY AND CONTROL'),(196.85,'03    AKITA OPTIONS'),(242.57,'04    RETURN')]:
        note(title,x,40.64,1.38,True)
    layout = {ref: (pin, terminal_net(pin)) for ref,pin,*_ in MEASURE}
    layout.update({ref:(None,'GND') for ref,*_ in RETURNS})
    groups = [
        (147.32, [(1,'3V3'),(5,'3V3 AUX'),(8,'3V3'),(3,'1V5'),(2,'CLKREQ#'),(4,'PERST#')]),
        (199.39, [(12,'Check GND'),(6,'Check 3V3'),(7,'Check 3V3'),(13,'Check GND')]),
        (245.11, [(9,'GND'),(10,'GND'),(11,'GND'),(16,'GND')]),
    ]
    for x, group in groups:
        for i,(n,caption) in enumerate(group):
            ref='TP%d' % n
            pin,net=layout.pop(ref)
            y=55.88+15.24*i
            use(ref,'Connector:TestPoint',net,TEST_ID,x,y,[1])
            connect(net,(x,y),(x,y+2.54),ref)
            note(('P%02d  ' % pin if pin else '') + caption, x+12.7, y-3.81,1.22)
    note('05    INDEPENDENT 1V5',242.57,111.76,1.38,True)
    for n,y in ((14,121.92),(15,137.16)):
        ref = f'TP{n}'
        pin, net = layout.pop(ref)
        use(ref,'Connector:TestPoint',net,TEST_ID,245.11,y,[1])
        connect(net,(245.11,y),(245.11,y+2.54),ref)
        note('P48  E.1 sense' if pin==48 else 'P28  1V5',257.81,y-3.81,1.22)
    assert not layout
    note('MEASUREMENT ONLY',196.85,116.84,1.38,True)
    note('P37 and P43 are isolated from GND.',196.85,124.46)
    note('P39 and P41 are isolated from 3V3.',196.85,130.81)
    note('Check all four before inserting the A3.',196.85,137.16)
    note('P06, P28 and P48 are separate. Check P48 before using the E.1 card.',24.13,143.51)
    note('REFCLK and PCIe data contacts are open on this card.',24.13,151.13)
    note('No external supply. Only the twelve fixed ground fingers share a net.',24.13,158.75)
    note('See motherboard drawing 06216-1, sheets 23, 42 and 78.',24.13,166.37)
    (folder/f'{NAME}.kicad_sch').write_text('\n'.join(parts+['(embedded_fonts no))','']),
                                            encoding='utf-8',newline='\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    folder=args.output.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    for kind, typ, name, lib in (('fp','fp_lib_table','card_edge','card_edge.pretty'),
                                  ('sym','sym_lib_table','cn10','cn10.kicad_sym')):
        (folder/f'{kind}-lib-table').write_text(
            f'({typ} (version 7) (lib (name "{name}") (type "KiCad")'
            f' (uri "${{KIPRJMOD}}/{lib}") (options "") (descr "")))\n', encoding='utf-8',newline='\n')
    config={'meta':{'filename':f'{NAME}.kicad_pro','version':1},'board':{'design_settings':{
        'rules':{'min_clearance':.15,'min_track_width':.20,'min_copper_edge_clearance':.14,
                 'min_hole_clearance':.25,'min_hole_to_hole':.25,'min_through_hole_diameter':.30,
                 'min_via_annular_width':.125,'min_via_diameter':.60,
                 'min_silk_clearance':.14,'min_text_height':.8,'min_text_thickness':.12},
        'rule_severities':{'missing_courtyard':'ignore'}}}}
    (folder/f'{NAME}.kicad_pro').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8',newline='\n')
    schematic(folder)
    build_pcb(folder)


if __name__=='__main__':
    main()
