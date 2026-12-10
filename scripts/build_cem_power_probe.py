"""Build a passive x1 card for loading and probing the B1 CEM socket."""

import argparse
import json
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb

from build_cn10_probe_card import LIB, mark, track, vector, via
from sync_card_metadata import _expression


NAME = 'cem_slot_power_probe'
EDGE = 'BUS_PCIexpress_x1'
EDGE_ID = 'cem_probe:PCIe_CEM_x1_3p91'
PINS = [f'{side}{n}' for side in ('A', 'B') for n in range(1, 19)]
RAILS = {
    'SLOT_12V': ('A2', 'A3', 'B1', 'B2', 'B3'),
    'SLOT_3V3': ('A9', 'A10', 'B8'),
    'SLOT_AUX': ('B10',),
    'PERST_N': ('A11',),
    'WAKE_N': ('B11',),
    'PRSNT_LOOP': ('A1', 'B17'),
    'GND': ('A4', 'A12', 'A15', 'A18', 'B4', 'B7', 'B13', 'B16', 'B18'),
}
TEST = 'TestPoint_Pad_D1.5mm'
WIRE = 'TestPoint_THTPad_D2.5mm_Drill1.2mm'
TERMINALS = (
    ('TP1', 'SLOT_12V', '12V', 97.5, 75.8, False),
    ('TP2', 'GND', 'GND', 102.3, 75.8, False),
    ('TP3', 'SLOT_3V3', '3V3', 107.1, 75.8, False),
    ('TP4', 'GND', 'GND', 111.9, 75.8, False),
    ('TP5', 'SLOT_AUX', 'AUX', 116.7, 75.8, False),
    ('TP6', 'GND', 'GND', 121.5, 75.8, False),
    ('TP7', 'PERST_N', 'PERST#', 110.2, 87.3, True),
    ('TP8', 'WAKE_N', 'WAKE#', 116.7, 89, False),
    ('TP9', 'GND', 'GND', 120.65, 88.9, False),
)
ORIGIN = (100, 100)
P2_RAILS = {**RAILS, 'REFCLK_P': ('A13',), 'REFCLK_N': ('A14',)}
P2_TERMINALS = TERMINALS + (
    ('TP10', 'REFCLK_P', '+', 113.75, 92.2, True),
    ('TP11', 'REFCLK_N', '-', 115.25, 92.2, True),
    ('TP12', 'GND', 'G', 116.75, 92.2, True),
    ('TP13', 'SLOT_12V', 'K+', 101.75, 94.05, True),
    ('TP14', 'GND', 'K-', 103.8, 94.05, True),
)
PROBE_TIP = 'cem_probe:Scope_tip_D1mm'
COMPACT_TIPS = ('TP10','TP11','TP12','TP13','TP14')


def uid(key):
    return str(uuid5(NAMESPACE_URL, f'{NAME}/{key}'))


def net_name(pin, rails=RAILS):
    return next((name for name, fingers in rails.items() if pin in fingers), None)


def place(board, lib, name, ref, value, at, flipped=False, library_root=LIB/'footprints'):
    item = pcb.FootprintLoad(str(library_root/f'{lib}.pretty'), name)
    assert item is not None, (lib, name)
    item.SetFPID(pcb.LIB_ID(lib, name))
    item.SetReference(ref)
    item.SetValue(value)
    board.Add(item)
    item.SetPosition(vector(*at))
    if flipped:
        item.Flip(item.GetPosition(), False)
    item.SetPath(pcb.KIID_PATH(f'/{uid("sheet")}/{uid(ref)}'))
    item.SetExcludedFromBOM(True)
    item.SetExcludedFromPosFiles(True)
    for field in (item.Reference(), item.Value()):
        field.SetVisible(False)
    return item


def edge_shape(board, path):
    for start, end in zip(path, path[1:]):
        item = pcb.PCB_SHAPE(board)
        item.SetShape(pcb.SHAPE_T_SEGMENT)
        item.SetStart(vector(*start))
        item.SetEnd(vector(*end))
        item.SetWidth(pcb.FromMM(.10))
        item.SetLayer(pcb.Edge_Cuts)
        board.Add(item)


def copper(board, net, layer, path):
    area = pcb.ZONE(board)
    area.SetLayer(layer)
    area.SetNet(net)
    area.SetLocalClearance(pcb.FromMM(.22))
    area.SetMinThickness(pcb.FromMM(.25))
    area.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    outline = area.Outline()
    outline.NewOutline()
    for point in path:
        outline.Append(vector(*point))
    board.Add(area)


def make_edge_library(folder, revision):
    """Adapt the KiCad legacy profile to CEM Rev 4 Figure 37."""
    base = LIB/'footprints'/'Connector_PCBEdge.pretty'/f'{EDGE}.kicad_mod'
    native = base.read_text(encoding='utf-8')
    lib, name = EDGE_ID.split(':')
    native = native.replace(f'(footprint "{EDGE}"', f'(footprint "{name}"', 1)
    native = native.replace(f'(property "Value" "{EDGE}"', f'(property "Value" "{name}"', 1)
    for pin in set(PINS) - {'A1', 'B17'}:
        pad = _expression(native, native.index(f'(pad "{pin}"'))
        updated, count = re.subn(r'\(at ([-\d.]+) 0\)\s+\(size 0.7 4.3\)',
                                  r'(at \1 -0.195)\n\t\t(size 0.7 3.91)', pad)
        assert count == 1, pin
        native = native.replace(pad, updated, 1)
    for x in ('-0.65', '19.65'):
        old = f'(start {x} -4.95)'
        assert native.count(old) == 1, old
        native = native.replace(old, f'(start {x} -5.2)')
    directory = folder/f'{lib}.pretty'
    directory.mkdir(exist_ok=True)
    (directory/f'{name}.kicad_mod').write_text(native, encoding='utf-8', newline='\n')
    if revision == 'P2':
        (directory/'Scope_tip_D1mm.kicad_mod').write_text(
            '(footprint "Scope_tip_D1mm" (version 20241229) (generator "pcbnew")\n'
            '  (layer "F.Cu") (attr exclude_from_bom exclude_from_pos_files)\n'
            '  (property "Reference" "REF**" (at 0 -1 0) (layer "F.SilkS")'
            ' (effects (font (size 1 1) (thickness .15)) (hide yes)))\n'
            '  (fp_circle (center 0 0) (end .64 0) (stroke (width .05) (type solid))'
            ' (fill no) (layer "F.CrtYd"))\n'
            '  (pad "1" smd circle (at 0 0) (size 1 1) (layers "F.Cu" "F.Mask")))\n',
            encoding='utf-8', newline='\n')
    (folder/'fp-lib-table').write_text(
        f'(fp_lib_table (version 7) (lib (name "{lib}") (type "KiCad")'
        f' (uri "${{KIPRJMOD}}/{lib}.pretty") (options "") (descr "")))\n',
        encoding='utf-8', newline='\n')


def make_pcb(folder, revision):
    rails, terminals = (P2_RAILS, P2_TERMINALS) if revision == 'P2' else (RAILS, TERMINALS)
    board = pcb.BOARD()
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.57))
    board.GetTitleBlock().SetTitle('PCIe CEM x1 socket power probe')
    board.GetTitleBlock().SetRevision(revision)
    nets = {}
    for name in rails:
        nets[name] = pcb.NETINFO_ITEM(board, '/' + name)
        board.Add(nets[name])
    edge = place(board, *EDGE_ID.split(':'), 'J1', 'PCIe x1 CEM EDGE', ORIGIN,
                 library_root=folder)
    for pin in PINS:
        name = net_name(pin, rails)
        if name is not None:
            entry = nets[name]
        else:
            entry = pcb.NETINFO_ITEM(board, f'unconnected-(J1-Pad{pin})')
            board.Add(entry)
        edge.FindPadByNumber(pin).SetNet(entry)
    # Finish the retained CEM key and tongue with an instrument body.
    edge_shape(board, [(99.35,94.8),(94.65,90.1),(94.65,70.9),(96.15,69.4),
                       (122.85,69.4),(124.35,70.9),(124.35,90.1),(119.65,94.8)])

    for ref, name, caption, x, y, flipped in terminals:
        if ref in COMPACT_TIPS:
            item = place(board, *PROBE_TIP.split(':'), ref, name, (x,y), flipped, library_root=folder)
        else:
            item = place(board, 'TestPoint', WIRE if int(ref[2:]) <= 6 else TEST, ref, name, (x,y), flipped)
        item.FindPadByNumber('1').SetNet(nets[name])
        if flipped:
            if ref in ('TP10', 'TP11', 'TP12'):
                continue
            mark(board, caption, x, y-1.65, .9)
            label = next(t for t in board.GetDrawings() if isinstance(t,pcb.PCB_TEXT) and t.GetText()==caption)
            label.SetLayer(pcb.B_SilkS)
            label.SetMirrored(True)
        else:
            mark(board, caption, x, y-1.95 if int(ref[2:]) <= 6 else y-1.6, .86)

    f,b = pcb.F_Cu,pcb.B_Cu
    def route(name, layer, width, *path):
        track(board,nets[name],layer,width,*path)
    def join(name, at):
        via(board,nets[name],at)

    # Pin groups are intentionally common within each CEM rail.
    route('SLOT_12V',b,.60,(101,98.5),(101,97.55),(102,96.55))
    route('SLOT_12V',b,.60,(102,98.5),(102,96.55))
    join('SLOT_12V',(102,96.55))
    route('SLOT_12V',f,.25,(100,98.5),(100.4,98.1))
    route('SLOT_12V',f,.60,(100.4,98.1),(100.4,96.9),(102,95.3),(102,94.65))
    route('SLOT_12V',f,.60,(101,98.5),(101,95.65))
    route('SLOT_12V',f,.65,(102,98.5),(102,94.65))
    route('SLOT_12V',f,.90,(102,94.65),(102,92.9),(97.5,88.4),(97.5,75.8))

    route('SLOT_3V3',b,.55,(108,98.5),(108,97.5),(107,96.5))
    route('SLOT_3V3',b,.55,(109,98.5),(109,97.55),(107.95,96.5),(107,96.5))
    join('SLOT_3V3',(107,96.5))
    route('SLOT_3V3',f,.65,(107,98.5),(107,94.3))
    route('SLOT_3V3',f,.85,(107,94.3),(107,82.4),(107.1,82.3),(107.1,75.8))

    route('SLOT_AUX',f,.45,(109,98.5),(109,96.65),(108.75,96.4),(108.75,93.95),(112,90.7),(112,84),(116.7,79.3),(116.7,75.8))
    route('WAKE_N',f,.25,(110,98.5),(110,98.15),(109.72,97.87),(109.72,94.08),(113.45,90.35),(116.7,90.35),(116.7,89))
    route('PERST_N',b,.25,(110,98.5),(110,98.15),(109.7,97.85),(109.7,90),(110.2,89.5),(110.2,87.3))
    route('PRSNT_LOOP',b,.25,(100,98.5),(100,91.8),(105.9,85.9),(112.1,85.9),
          (117.7,91.5),(117.7,95.1))
    join('PRSNT_LOOP',(117.7,95.1))
    route('PRSNT_LOOP',f,.25,(117.7,95.1),(117.7,96.05),(118,96.35),(118,98.5))
    join('GND',(120.65,90.7))
    route('GND',f,.35,(120.65,90.7),(120.65,88.9))
    join('GND',(105,83.5))
    route('GND',f,.65,(105,83.5),(105,91.5))
    join('GND',(105,91.5))

    rear = ((95.3,70.1),(123.7,70.1),(123.7,90.05),(119.23,94.52),
            (119.23,96.27),(118.6,96.9),(100.1,96.9),(99.8,96.3),(99.8,94.65),(95.3,90.15))
    copper(board,nets['GND'],b,rear)
    for pin in RAILS['GND']:
        pad=edge.FindPadByNumber(pin)
        x=pcb.ToMM(pad.GetPosition().x)
        if pad.IsOnLayer(f):
            if pin == 'B18':
                route('GND',f,.30,(x,98.5),(x,96.87),(118.48,96.35),(118.48,95.65))
                join('GND',(118.48,95.65))
            elif revision == 'P2' and pin == 'B13':
                # Return via sits left of the B.Cu clock pair and out of the edge mask.
                route('GND',f,.30,(x,98.5),(x,96.1),(113.35,95.45))
                join('GND',(113.35,95.45))
            else:
                route('GND',f,.30,(x,98.5),(x,96.25))
                join('GND',(x,96.25))
        elif pin == 'A12':
            route('GND',b,.30,(x,98.5),(x,98.15),(113.27,97.88),(113.27,96.25))
        else:
            route('GND',b,.30,(x,98.5),(x,96.25))
    mark(board,'PCIe CEM x1',109.5,80.7,1.30)
    if revision == 'P2':
        # Probe lands terminate both clock traces, without a branch or termination.
        route('REFCLK_P', b, .25, (114,98.5), (114,93.8), (113.75,93.55), (113.75,92.2))
        route('REFCLK_N', b, .25, (115,98.5), (115,93.8), (115.25,93.55), (115.25,92.2))
        route('GND', b, .30, (116,96.25), (116,92.95), (116.75,92.2))
        # High-impedance voltage taps tee directly at two distinct fingers.
        route('SLOT_12V', b, .25, (101,98.5), (101,95.3), (101.75,94.55), (101.75,94.05))
        route('GND', b, .25, (103,98.5), (103,94.85), (103.8,94.05))
        for caption, x, y in (('+',113.75,90.55), ('-',115.25,90.55),
                              ('G',116.75,90.55), ('P2 REFCLK',115.3,89.15)):
            mark(board,caption,x,y,.87)
            label = next(t for t in board.GetDrawings() if isinstance(t,pcb.PCB_TEXT) and t.GetText()==caption)
            label.SetLayer(pcb.B_SilkS)
            label.SetMirrored(True)
    mark(board,'SLOT POWER PROBE '+revision,109.5,83.1,.95)
    mark(board,'LOAD ONLY / POWER OFF TO INSERT',109.5,85.45,.81)
    mark(board,'JC1',118.4,93.4,.8)
    mark(board,'B SIDE',102.5,91,.8)
    target=folder/f'{NAME}.kicad_pcb'
    pcb.SaveBoard(str(target),board)
    native=target.read_text(encoding='utf-8')
    stack='''(stackup
        (layer "F.SilkS" (type "Top Silk Screen"))
        (layer "F.Paste" (type "Top Solder Paste"))
        (layer "F.Mask" (type "Top Solder Mask") (thickness 0.012))
        (layer "F.Cu" (type "copper") (thickness 0.035))
        (layer "dielectric 1" (type "core") (thickness 1.50) (material "FR4"))
        (layer "B.Cu" (type "copper") (thickness 0.035))
        (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.012))
        (layer "B.Paste" (type "Bottom Solder Paste"))
        (layer "B.SilkS" (type "Bottom Silk Screen"))
        (copper_finish "Selective hard gold fingers; ENIG body"))'''
    target.write_text(native.replace('(setup', f'(setup\n{stack}',1),encoding='utf-8',newline='\n')
    manager=pcb.GetSettingsManager()
    manager.LoadProject(str(target.with_suffix('.kicad_pro')))
    board=pcb.LoadBoard(str(target))
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(target),board)

    # KiCad normalizes the project on SaveBoard. Keep explicit routed-edge rule.
    project = target.with_suffix('.kicad_pro')
    config = json.loads(project.read_bytes())
    config['board']['design_settings']['rules']['min_copper_edge_clearance'] = .35
    project.write_text(json.dumps(config, indent=2)+'\n', encoding='utf-8', newline='\n')


def make_schematic(folder, revision):
    rails, terminals = (P2_RAILS, P2_TERMINALS) if revision == 'P2' else (RAILS, TERMINALS)
    lib='pcie_probe:PCIe_x1_Contacts'
    pins={p:(-25.4 if p[0]=='A' else 25.4,22.86-2.54*(int(p[1:])-1)) for p in PINS}
    symbol=[f'(symbol "{lib}" (pin_names hide) (in_bom no) (on_board yes)',
            '(property "Reference" "J" (at 0 26.67 0) (effects (font (size 1.27 1.27))))',
            '(property "Value" "PCIe x1 CEM EDGE" (at 0 24.13 0) (effects (font (size 1.27 1.27))))',
            '(symbol "PCIe_x1_Contacts_0_1" (rectangle (start -20.32 25.4) (end 20.32 -22.86)'
            ' (stroke (width 0.254) (type default)) (fill (type background))))',
            '(symbol "PCIe_x1_Contacts_1_1"']
    for pin,(x,y) in pins.items():
        symbol.append(f'(pin passive line (at {x} {y:.2f} {0 if x<0 else 180}) (length 5.08)'
                      f' (name "{pin}" (effects (font (size 1 1))))'
                      f' (number "{pin}" (effects (font (size 1 1)))))')
    connector='\n'.join(symbol+[')',')'])
    (folder/'pcie_probe.kicad_sym').write_text(
        '(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'
        +connector.replace(lib,'PCIe_x1_Contacts',1)+'\n)\n',encoding='utf-8',newline='\n')
    raw=(LIB/'symbols/Connector.kicad_sym').read_text(encoding='utf-8')
    tp=_expression(raw,raw.index('(symbol "TestPoint"')).replace('(symbol "TestPoint"',
                                                               '(symbol "Connector:TestPoint"',1)
    parts=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("sheet")}") (paper "A4")'
           f' (title_block (title "PCIe CEM x1 socket power probe") (rev "{revision}"))',
           f'(lib_symbols {connector} {tp})']

    def use(ref, lib_id, value, fp, x, y, numbers, connector=False):
        if connector:
            props = [('Reference', ref, x, y-29.21, '', ''),
                     ('Value', value, x, y-26.67, '', '')]
        else:
            props = [('Reference', ref, x+2.54, y-2.54, '(justify left)', ''),
                     ('Value', value, x, y, '', '(hide yes)')]
        props.append(('Footprint', fp, x, y, '', '(hide yes)'))
        fields = ''.join(f'(property "{key}" "{val}" (at {a:.2f} {b:.2f} 0)'
                         f' (effects (font (size 1.27 1.27)) {align} {hide}))'
                         for key, val, a, b, align, hide in props)
        pad_ids=''.join(f'(pin "{pin}" (uuid "{uid(ref+pin)}"))' for pin in numbers)
        parts.append(f'(symbol (lib_id "{lib_id}") (at {x} {y} 0) (unit 1) (in_bom no) (on_board yes)'
                     f' (dnp no) (uuid "{uid(ref)}") {fields} {pad_ids} (instances (project "{NAME}"'
                     f' (path "/{uid("sheet")}" (reference "{ref}") (unit 1)))))')

    def connect(net, a,b,key):
        x,y=a
        ex,ey=b
        parts.append(f'(wire (pts (xy {x:.2f} {y:.2f}) (xy {ex:.2f} {ey:.2f}))'
                     f' (stroke (width 0) (type default)) (uuid "{uid(key+"wire")}"))')
        parts.append(f'(label "{net}" (at {ex:.2f} {ey:.2f} 0)'
                     f' (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid(key+"label")}"))')

    jx,jy=86.36,85.09
    use('J1',lib,'PCIe x1 CEM EDGE',EDGE_ID,jx,jy,PINS,connector=True)
    for pin,(x,y) in pins.items():
        a,b=jx+x,jy-y
        if name:=net_name(pin, rails):
            connect(name,(a,b),(a+(-20.32 if x<0 else 7.62),b),f'J1-{pin}')
        else:
            parts.append(f'(no_connect (at {a:.2f} {b:.2f}) (uuid "{uid("NC-"+pin)}"))')
    for i,(ref,name,*_) in enumerate(terminals):
        if i < 6:
            x, y = 157.48 + 35.56 * (i % 2), 69.85 + 17.78 * (i // 2)
        elif i < 9:
            x, y = 231.14, 69.85 + 17.78 * (i - 6)
        else:
            x, y = 157.48 + 26.67 * ((i - 9) % 3), 142.24 + 16.51 * ((i - 9) // 3)
        footprint = PROBE_TIP if ref in COMPACT_TIPS else 'TestPoint:'+(WIRE if i < 6 else TEST)
        use(ref,'Connector:TestPoint',name,footprint,x,y,['1'])
        connect(name,(x,y),(x,y+5.08),ref)
    notes = [('A side', 40.64, 57.15, 1.40), ('B side', 111.76, 57.15, 1.40),
             ('DC load pairs', 157.48, 57.15, 1.65),
             ('High-impedance probes', 231.14, 57.15, 1.65),
             (('A1 and B17 close the x1 presence loop. Data contacts are open.' if revision == 'P2'
               else 'A1 and B17 close the x1 presence loop. The link and reference clock contacts are open.'), 25.4, 130.81, 1.4),
             ('Use TP1/TP2 for 12 V, TP3/TP4 for 3.3 V, and TP5/TP6 for AUX.', 25.4, 138.43, 1.4),
             ('All returns share GND. TP7 is on the rear. Feed power at the carrier, with per-rail current limits.', 25.4, 146.05, 1.4)]
    if revision == 'P2':
        notes.extend((
            ('Rear contact probes', 157.48, 132.08, 1.65),
            ('TP10 + / TP11 -: low-capacitance differential probe.', 25.4, 157.48, 1.25),
            ('TP13 / TP14: 12 V contact voltage. Connect loads to TP1 / TP2.', 25.4, 165.1, 1.25),
        ))
    for txt,x,y,size in notes:
        parts.append(f'(text "{txt}" (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size}))'
                     f' (justify left)) (uuid "{uid(txt)}"))')
    (folder/f'{NAME}.kicad_sch').write_text('\n'.join(parts+['(embedded_fonts no))','']),
                                            encoding='utf-8',newline='\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--revision', choices=('P1','P2'), default='P1')
    args=parser.parse_args()
    folder=args.output.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'sym-lib-table').write_text(
        '(sym_lib_table (version 7) (lib (name "pcie_probe") (type "KiCad")'
        ' (uri "${KIPRJMOD}/pcie_probe.kicad_sym") (options "") (descr "")))\n',
        encoding='utf-8',newline='\n')
    config={'meta':{'filename':f'{NAME}.kicad_pro','version':1},'board':{'design_settings':{
        'rules':{'min_clearance':.15,'min_track_width':.20,'min_copper_edge_clearance':.35,
                 'min_hole_clearance':.25,'min_hole_to_hole':.25,'min_through_hole_diameter':.30,
                 'min_via_annular_width':.125,'min_via_diameter':.60,'min_silk_clearance':.14,
                 'min_text_height':.75,'min_text_thickness':.12},
        'rule_severities':{'missing_courtyard':'ignore'}}}}
    (folder/f'{NAME}.kicad_pro').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8',newline='\n')
    make_schematic(folder, args.revision)
    make_edge_library(folder, args.revision)
    make_pcb(folder, args.revision)


if __name__=='__main__':
    main()
