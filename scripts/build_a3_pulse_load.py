"""Build the external A3 single-channel transient load and its schematic."""

import argparse
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb

from build_card_damper_fixture import embedded, line
from build_cn10_probe_card import LIB, mark, track, vector, via


NAME = 'a3_pulse_load'
RESISTOR = 'Device:R'
MOSFET = 'Transistor_FET:Q_NMOS_GSD'
PROBE = 'Connector:TestPoint'
R1206 = 'Resistor_SMD:R_1206_3216Metric'
R0603 = 'Resistor_SMD:R_0603_1608Metric'
SOT23 = 'Package_TO_SOT_SMD:SOT-23'
LAND = 'TestPoint:TestPoint_Pad_D1.0mm'
# value, schematic symbol, footprint, MPN, position, rotation, nets by pin
PARTS = {
    'R1': ('42.2R 1%', RESISTOR, R1206, 'RC1206FR-0742R2L', (105.3, 103.5), 0, ('DUT_1V1', 'DRAIN')),
    'Q1': ('AO3400A', MOSFET, SOT23, 'AO3400A', (110, 104.45), 180, ('GATE', 'SENSE_HI', 'DRAIN')),
    'R2': ('1R 1%', RESISTOR, R1206, 'RC1206FR-071RL', (114.55, 103.5), 0, ('SENSE_HI', 'GND')),
    'R3': ('100R', RESISTOR, R0603, 'RC0603FR-07100RL', (110.9375, 107.9), 90, ('PULSE', 'GATE')),
    'R4': ('10k', RESISTOR, R0603, 'RC0603FR-0710KL', (114.25, 106.6), 0, ('GATE', 'GND')),
    'TP1': ('DUT+', PROBE, LAND, '', (101.9, 103.5), 0, ('DUT_1V1',)),
    'TP2': ('DUT GND', PROBE, LAND, '', (101.9, 106.0), 0, ('GND',)),
    'TP3': ('PULSE', PROBE, LAND, '', (110.9375, 110.8), 0, ('PULSE',)),
    'TP4': ('I+', PROBE, LAND, '', (113.0875, 101.2), 0, ('SENSE_HI',)),
    'TP5': ('I-', PROBE, LAND, '', (116.0125, 101.2), 0, ('GND',)),
    'TP6': ('PULSE GND', PROBE, LAND, '', (108.3, 110.05), 0, ('GND',)),
}


def uid(key):
    return str(uuid5(NAMESPACE_URL, f'{NAME}/{key}'))


def save_board(folder):
    board = pcb.BOARD()
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.0))
    board.GetTitleBlock().SetTitle('A3 external rail load step')
    board.GetTitleBlock().SetRevision('L1')
    nets = {}
    for net in ('DUT_1V1','DRAIN','GATE','SENSE_HI','PULSE','GND'):
        item = pcb.NETINFO_ITEM(board, '/'+net)
        board.Add(item)
        nets[net] = item
    placed = {}
    for ref, (value, _, footprint, mpn, center, rotation, pin_nets) in PARTS.items():
        lib, name = footprint.split(':')
        item = pcb.FootprintLoad(str(LIB/'footprints'/f'{lib}.pretty'), name)
        assert item is not None, footprint
        item.SetFPID(pcb.LIB_ID(lib, name))
        item.SetReference(ref)
        item.SetValue(value)
        item.SetPath(pcb.KIID_PATH(f'/{uid("root")}/{uid(ref)}'))
        item.Reference().SetVisible(False)
        item.Value().SetVisible(False)
        item.SetExcludedFromBOM(not mpn)
        item.SetExcludedFromPosFiles(not mpn)
        board.Add(item)
        item.SetPosition(vector(*center))
        item.SetOrientationDegrees(rotation)
        for number, net in enumerate(pin_nets, 1):
            pad = item.FindPadByNumber(str(number))
            assert pad is not None
            pad.SetNet(nets[net])
            placed[f'{ref}.{number}'] = tuple(pcb.ToMM(v) for v in pad.GetPosition())

    profile = ((100.4,100),(117.6,100),(118,100.4),(118,111.65),
               (117.6,112.05),(100.4,112.05),(100,111.65),(100,100.4))
    for a,b in zip(profile, profile[1:]+profile[:1]):
        line(board, a, b, pcb.Edge_Cuts, .05)

    def route(net, width, *path):
        track(board, nets[net], pcb.F_Cu, width,
              *(placed[node] if isinstance(node,str) else node for node in path))

    route('DUT_1V1', .65, 'TP1.1', 'R1.1')
    route('DRAIN', .60, 'R1.2', (108.1125,103.5), 'Q1.3')
    route('SENSE_HI', .60, 'Q1.2', 'R2.1')
    route('SENSE_HI', .25, 'R2.1', 'TP4.1')
    route('GND', .25, 'R2.2', 'TP5.1')
    route('GND', .65, 'R2.2', (116.8,103.5), (117.1,103.8))
    route('GND', .55, (116.8,103.5), (116.8,104.55))
    route('GATE', .25, 'Q1.1', 'R3.2')
    route('GATE', .25, (110.9375,106.6), 'R4.1')
    route('PULSE', .25, 'R3.1', 'TP3.1')
    route('GND', .35, 'R4.2', (116.2,106.6))
    route('GND', .60, 'TP2.1', (101.9,107.0))
    route('GND', .45, 'TP6.1', (108.3,109.15))
    for at in ((117.1,103.8),(116.8,104.55),(116.2,106.6),(101.9,107),(108.3,109.15)):
        via(board, nets['GND'], at)

    zone = pcb.ZONE(board)
    zone.SetLayer(pcb.B_Cu)
    zone.SetNet(nets['GND'])
    zone.SetLocalClearance(pcb.FromMM(.20))
    zone.SetMinThickness(pcb.FromMM(.25))
    zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for point in ((100.5,100.5),(117.5,100.5),(117.5,111.1),(100.5,111.1)):
        outline.Append(vector(*point))
    board.Add(zone)
    for label, x, y, size in (
        ('A3 LOAD L1',105.8,101.16,.93), ('I+',111.45,101.24,.93), ('I-',114.55,101.24,.93),
        ('+',101.9,102.3,.94), ('G',101.9,107.65,.94), ('R1',105.3,105.3,.92),
        ('Q1',108.6,106.55,.92), ('R2',114.55,105.32,.92), ('R4',114.25,107.94,.92),
        ('R3',109.4,107.85,.92), ('PULSE',113.82,110.75,.92), ('G',107.0,110.05,.92),
    ):
        mark(board,label,x,y,size)
    destination = folder/f'{NAME}.kicad_pcb'
    pcb.SaveBoard(str(destination), board)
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
        (copper_finish "ENIG"))'''
    native = destination.read_text(encoding='utf-8')
    destination.write_text(native.replace('(setup', '(setup\n'+stack, 1), encoding='utf-8', newline='\n')
    pcb.GetSettingsManager().LoadProject(str(destination.with_suffix('.kicad_pro')))
    board = pcb.LoadBoard(str(destination))
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(destination), board)


def save_schematic(folder):
    symbols = [embedded(LIB/'symbols'/f'{lib}.kicad_sym', name, key)
               for key in (RESISTOR, MOSFET, PROBE) for lib, name in [key.split(':')]]
    body = []
    coordinates = {
        'TP1':(72.39,62.23,0), 'R1':(99.06,62.23,90), 'Q1':(124.46,80.01,0),
        'R2':(127,104.14,0), 'TP2':(144.78,123.19,0),
        'TP3':(72.39,80.01,0), 'R3':(99.06,80.01,90), 'R4':(110.49,104.14,0),
        'TP4':(151.13,92.71,0), 'TP5':(168.91,123.19,0), 'TP6':(91.44,123.19,0),
    }

    def wire(*points):
        for a,b in zip(points,points[1:]):
            assert a[0] == b[0] or a[1] == b[1]
            body.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]}))'
                        f' (stroke (width 0) (type default)) (uuid "{uid(("wire",a,b))}"))')

    def label(name, x, y):
        body.append(f'(label "{name}" (at {x} {y} 0) (effects (font (size 1.27 1.27))'
                    f' (justify left bottom)) (uuid "{uid(("label",name,x,y))}"))')

    for ref, (x,y,rotation) in coordinates.items():
        value, lib, fp, mpn, *_, pins = PARTS[ref]
        visible = [(ref,x,y-6.35,''),(value,x,y-3.81,'')]
        if ref in ('Q1','R2','R4'):
            offset = 7.62 if ref == 'Q1' else 3.81
            visible = [(ref,x+offset,y-1.27,'(justify left)'),(value,x+offset,y+1.27,'(justify left)')]
        if ref.startswith('TP'):
            visible = [(ref,x+2.54,y-5.08,'(justify left)'),(value,x+2.54,y-2.54,'(justify left)')]
        properties = []
        for field,(text,fx,fy,align) in zip(('Reference','Value'),visible):
            fields_angle = rotation if rotation == 90 else 0
            properties.append(f'(property "{field}" "{text}" (at {fx:.3f} {fy:.3f} {fields_angle})'
                              f' (effects (font (size 1.27 1.27)) {align}))')
        for field,text in (('Footprint',fp),('MPN',mpn)):
            properties.append(f'(property "{field}" "{text}" (at {x} {y} 0)'
                              ' (effects (font (size 1 1)) (hide yes)))')
        lib_pins = ''.join(f'(pin "{n}" (uuid "{uid((ref,n))}"))' for n in range(1,len(pins)+1))
        body.append(f'(symbol (lib_id "{lib}") (at {x} {y} {rotation}) (unit 1)'
                    f' (in_bom {"yes" if mpn else "no"}) (on_board yes) (dnp no) (uuid "{uid(ref)}")'
                    f' {"".join(properties)} {lib_pins} (instances (project "{NAME}"'
                    f' (path "/{uid("root")}" (reference "{ref}") (unit 1)))))')

    wire((72.39,62.23),(95.25,62.23))
    label('DUT_1V1',72.39,62.23)
    wire((102.87,62.23),(127,62.23),(127,74.93))
    label('DRAIN',127,62.23)
    wire((72.39,80.01),(95.25,80.01))
    label('PULSE',72.39,80.01)
    wire((102.87,80.01),(110.49,80.01),(119.38,80.01))
    wire((110.49,80.01),(110.49,100.33))
    label('GATE',110.49,80.01)
    wire((127,85.09),(127,92.71),(127,100.33))
    wire((127,92.71),(151.13,92.71))
    label('SENSE_HI',151.13,92.71)
    ground_x = (85.09,91.44,110.49,127,144.78,168.91)
    wire(*((x,127) for x in ground_x))
    label('GND',85.09,127)
    for x,y in ((91.44,123.19),(110.49,107.95),(127,107.95),(144.78,123.19),(168.91,123.19)):
        wire((x,y),(x,127))
    for x,y in ((110.49,80.01),(127,92.71),*((x,127) for x in ground_x[1:-1])):
        body.append(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid "{uid(("join",x,y))}"))')
    notes = (
        (44.45,40.64,1.8,'A3 1.1 V rail transient load'),
        (44.45,47,1.35,'Default R1 = 42.2 ohm. Check the rail current budget before fitting any other value.'),
        (44.45,144.78,1.35,'TP3: 0 to 3.3 V from the pulse generator. Tie its return to TP6.'),
        (44.45,151.13,1.35,'Read TP4-TP5 with a differential probe. I = (TP4-TP5) / measured R2.'),
        (44.45,157.48,1.35,'TP1/TP2: short pair to the DUT. Leave the DUT decoupling fitted.'),
    )
    for x,y,size,text in notes:
        body.append(f'(text "{text}" (at {x} {y} 0) (effects (font (size {size} {size}))'
                    f' (justify left)) (uuid "{uid(text)}"))')
    document = (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("root")}") (paper "A4")'
                ' (title_block (title "A3 external rail load step") (rev "L1"))\n'
                f'(lib_symbols {" ".join(symbols)})\n'+'\n'.join(body)+'\n(embedded_fonts no))\n')
    (folder/f'{NAME}.kicad_sch').write_text(document, encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    folder = parser.parse_args().output.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    project = folder/f'{NAME}.kicad_pro'
    settings = {'meta':{'filename':project.name,'version':1},'board':{'design_settings':{
        'rules':{'min_clearance':.15,'min_track_width':.20,'min_copper_edge_clearance':.30,
                 'min_hole_clearance':.25,'min_hole_to_hole':.25,'min_via_annular_width':.125,
                 'min_via_diameter':.6,'min_through_hole_diameter':.30,'min_silk_clearance':.14,
                 'min_text_height':.75,'min_text_thickness':.12}}}}
    project.write_text(json.dumps(settings, indent=2)+'\n', encoding='utf-8', newline='\n')
    save_schematic(folder)
    save_board(folder)
    saved = json.loads(project.read_bytes())
    saved['board']['design_settings']['rules']['min_copper_edge_clearance'] = .30
    project.write_text(json.dumps(saved, indent=2)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
