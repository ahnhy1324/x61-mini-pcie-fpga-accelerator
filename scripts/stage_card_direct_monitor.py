"""Stage the A3 independent 1.1 V supervisor on the compact-filter review board."""

import argparse
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree
from zipfile import ZipFile

import pcbnew as pcb

import stage_card_core_monitor_candidate as schematic
from stage_card_serdes_compact_filter import mm, update_schematic
from sync_card_metadata import _expression


ROOT = schematic.ROOT
SOURCE = ROOT / 'review/a3-compact-filter/A3-compact-filter-TX-bypass-review.zip'
ADI = 'https://www.analog.com/media/en/technical-documentation/data-sheets/LTC2962-2963-2964.pdf'
STACKPOLE = 'https://seielect.com/Catalog/SEI-RNCF.pdf'
SUSUMU = 'https://www.susumu.co.jp/common/pdf/n_catalog_partition23_en.pdf'
MPN = 'LTC2962HUD#PBF'
LAND = 'ADI_UD16_QFN-16-1EP_3x3_P0p5'
STOCK_LAND = 'QFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm'
CAP_0201 = 'Capacitor_SMD:C_0201_0603Metric'
CAP_0402 = 'x61:C_0402_1005Metric_Timer'
TIMERS = {
    'C140': (108.40, 97.83, CAP_0201),
    'C143': (108.55, 94.10, CAP_0201),
    'C146': (108.55, 95.10, CAP_0201),
    'C147': (108.70, 96.06, CAP_0402),
    'C166': (108.70, 97.00, CAP_0402),
}
DIVIDERS = {
    'power_sense_main': [],
    'power_sense_analog': [('RX_1V1', 215.9, 53.34, 'R108', 'R109', 'R164', 118)],
}
PAIR_PARTS = {
    'R102': ('1.13k 0.1% 25ppm', 'YAGEO', 'RT0402BRD071K13L',
             'https://www.digikey.com/en/products/detail/yageo/RT0402BRD071K13L/1069090', '0.35'),
    'R103': ('1k 0.01% 5ppm', 'Stackpole Electronics', 'RNCF0402TKY1K00', STACKPOLE, '0.35'),
    **dict.fromkeys(('R104', 'R110'), ('2.40k 0.02% 5ppm', 'Susumu', 'RG1005V-242-P-T1', SUSUMU, '0.40')),
    **dict.fromkeys(('R105', 'R111'), ('2.15k 0.02% 5ppm', 'Susumu', 'RG1005V-2151-P-T1', SUSUMU, '0.40')),
}
PAIR_CHANNELS = {
    'power_sense_main': (('CORE_1V1', '1.065', 'R102', 'R103'), ('SERDES_1V1', '1.058', 'R104', 'R105')),
    'power_sense_analog': (('TX_1V1', '1.058', 'R110', 'R111'),),
}
PIN_ROWS = [
    (4, 'VCC', 'power_in', 'L', -2.54, 'VIN_PROTECTED'),
    (1, 'RDIS', 'input', 'L', -6.35, 'VIN_PROTECTED'),
    (2, 'MR_N', 'input', 'L', -10.16, 'VIN_PROTECTED'),
    (3, 'DVCC', 'power_in', 'L', -13.97, 'GND'),
    (16, 'V1', 'input', 'L', -20.32, 'SENSE_CORE_1V1'),
    (15, 'V2', 'input', 'L', -24.13, 'SENSE_SERDES_1V1'),
    (14, 'V3', 'input', 'L', -27.94, 'SENSE_RX_1V1'),
    (13, 'V4', 'input', 'L', -31.75, 'SENSE_TX_1V1'),
    (6, 'GND', 'power_in', 'L', -38.10, 'GND'),
    (17, 'EP', 'passive', 'L', -41.91, 'GND'),
    (5, 'RST_N', 'open_collector', 'R', -2.54, 'CORE_GROUP_OK'),
    (7, 'RT', 'passive', 'R', -6.35, 'CT_CORE_GROUP'),
    (12, 'REF', 'output', 'R', -16.51, 'MONITOR_PG_REF'),
    (11, 'PG1', 'input', 'R', -20.32, 'MONITOR_PG_REF'),
    (10, 'PG2', 'input', 'R', -24.13, 'MONITOR_PG_REF'),
    (9, 'PG3', 'input', 'R', -27.94, 'MONITOR_PG_REF'),
    (8, 'PG4', 'input', 'R', -31.75, 'MONITOR_PG_REF'),
]


def uid(key):
    return schematic.uid('direct/' + key)


def substitute(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)


def strip_cell(source, bounds, count):
    left, top, right, bottom = bounds
    kept = 0
    for match in reversed(list(re.finditer(r'\((?:symbol\s+\(lib_id|wire\s|global_label\s|no_connect\s)', source))):
        item = _expression(source, match.start())
        vertices = re.findall(r'\(xy ([\d.]+) ([\d.]+)\)', item)
        if not vertices:
            vertices = [re.search(r'\(at ([\d.]+) ([\d.]+)', item).groups()]
        if all(left <= float(x) <= right and top <= float(y) <= bottom for x, y in vertices):
            source = source[:match.start()] + source[match.start()+len(item):]
            kept += 1
    assert kept == count, (bounds, kept)
    return source


def wire(x1, y1, x2, y2, key):
    return (f'(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})) '
            f'(stroke (width 0) (type default)) (uuid "{uid(key)}"))')


def symbol(ref, lib, value, footprint, x, y, positions, fields, pins, sheet_path):
    properties = [f'(property "Reference" "{ref}" (at {positions[0]}) (effects (font (size 1 1))))',
                  f'(property "Value" "{value}" (at {positions[1]}) (effects (font (size 1 1))))']
    properties.extend(f'(property "{key}" "{content}" (at {x:g} {y:g} 0) '
                      '(effects (font (size 1 1)) (hide yes)))'
                      for key, content in {'Footprint': footprint, **fields}.items())
    return (f'(symbol (lib_id "{lib}") (at {x:g} {y:g} 0) (unit 1) (in_bom yes) (on_board yes) '
            f'(dnp no) (uuid "{uid(ref)}") ' + ' '.join(properties)
            + ''.join(f'(pin "{number}" (uuid "{uid(ref+str(number))}"))' for number in pins)
            + f'(instances (project "x61_accel" (path "{sheet_path}" (reference "{ref}") (unit 1)))))')


def note(message, x, y, key):
    return (f'(text "{message}" (at {x:g} {y:g} 0) (effects (font (size 1.1 1.1)) '
            f'(justify left)) (uuid "{uid(key)}"))')


def add_divider_trim(source, spec, sheet_path):
    rail, x, y, _, _, trim, ohms = spec
    source = substitute(source, f'(xy {x:g} {y+3.81:g}) (xy {x:g} {y+8.89:g})',
                        f'(xy {x:g} {y+3.81:g}) (xy {x:g} {y+6.35:g})')
    source = substitute(source, f'(xy {x:g} {y+8.89:g}) (xy {x:g} {y+17.78:g})',
                        f'(xy {x:g} {y+13.97:g}) (xy {x:g} {y+17.78:g})')
    source = substitute(source, f'{rail}  1.068 V UV (nom.)', f'{rail}  {(1 + ohms/2000):.3f} V UV (nom.)')
    trim_y = y + 10.16
    trim_fields = {'Manufacturer': 'Susumu', 'MPN': f'RG1005P-{ohms}0-B-T5',
                   'Datasheet': SUSUMU, 'HeightMax': '0.40'}
    addition = symbol(trim, 'Device:R', f'{ohms}R 0.1% 25ppm', schematic.RF, x, trim_y,
                      (f'{x+5.08:g} {trim_y-1.27:g} 0', f'{x+13.97:g} {trim_y+1.27:g} 0'),
                      trim_fields, (1, 2), sheet_path)
    return source, addition


def library_symbol(qualified=False):
    name = f'x61_hw:{MPN}' if qualified else MPN
    pins = []
    for number, name_at_pin, kind, side, y, _ in PIN_ROWS:
        x, angle = (-16.51, 0) if side == 'L' else (16.51, 180)
        pins.append(f'(pin {kind} line (at {x} {y} {angle}) (length 2.54) '
                    f'(name "{name_at_pin}" (effects (font (size 1 1)))) '
                    f'(number "{number}" (effects (font (size 1 1)))))')
    return (f'(symbol "{name}" (pin_names (offset 0.5)) (in_bom yes) (on_board yes) '
            '(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1)))) '
            f'(property "Value" "{MPN}" (at 0 2.54 0) (effects (font (size 1 1)))) '
            f'(property "Footprint" "x61:{LAND}" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) '
            f'(symbol "{MPN}_1_1" (rectangle (start -13.97 0) (end 13.97 -44.45) '
            '(stroke (width .254) (type default)) (fill (type background)))\n' + '\n'.join(pins) + '))')


def add_supervisor(source, sheet_path):
    lib = _expression(source, source.index('(lib_symbols'))
    source = substitute(source, lib, lib[:-1] + '\n' + library_symbol(True) + ')')
    x, y = 83.82, 45.72
    parts = [symbol('U43', f'x61_hw:{MPN}', MPN, f'x61:{LAND}', x, y,
                    (f'{x} {y-5.08:g} 0', f'{x} {y-2.54:g} 0'),
                    {'Manufacturer': 'Analog Devices', 'MPN': MPN, 'Datasheet': ADI, 'HeightMax': '0.80'},
                    [row[0] for row in PIN_ROWS], sheet_path)]
    for number, _, _, side, dy, net in PIN_ROWS:
        direction = -1 if side == 'L' else 1
        px, py = x + direction * 16.51, y - dy
        end = px + direction * 5.08
        angle, justify = (180, 'right') if side == 'L' else (0, 'left')
        key = f'U43-{number}'
        parts.extend((wire(px, py, end, py, key+'-wire'),
                      f'(global_label "{net}" (shape passive) (at {end:g} {py:g} {angle}) '
                      f'(effects (font (size .85 .85)) (justify {justify})) (uuid "{uid(key+"-label")}"))'))
    parts.append(note('PG1-4 tied to local REF to select +ADJ. No capacitance on PG.', 33.02, 100.33, 'pg-note'))
    parts.append(note('Independent internal 0.500 V thresholds; DVCC grounded for open-drain RST.', 33.02, 105.41,
                      'rst-note'))
    return source, parts


def timer_fields(ref):
    specification = {
        'C147': ('5.6n 50V C0G 2%', 'GRM1555C1H562GE01D', '16033494', '0.65'),
        'C166': ('6.8n 50V C0G 2%', 'GRM1555C1H682GE01D', '16033407', '0.65'),
    }
    value, mpn, order_id, height = specification.get(ref, ('1n 50V C0G 5%', 'GRM0335C1H102JE01D', '16033845', '0.33'))
    return {'Value': value, 'Footprint': TIMERS[ref][2], 'Manufacturer': 'Murata', 'MPN': mpn,
            'Datasheet': f'https://www.digikey.com/en/products/detail/murata-electronics/{mpn}/{order_id}',
            'HeightMax': height}


def parallel_timer(sheet_path):
    x, y = 355.60, 228.60
    fields = timer_fields('C166')
    value = fields.pop('Value')
    footprint = fields.pop('Footprint')
    parts = [symbol('C166', 'Device:C', value, footprint, x, y,
                    ('364.49 227.33 0', '368.30 229.87 0'), fields, (1, 2), sheet_path)]
    for pin, net, pad_y, label_y in ((1, 'CT_VIN_MONITOR', 224.79, 219.71), (2, 'GND', 232.41, 237.49)):
        key = f'C166-{pin}'
        parts += [wire(x, pad_y, x, label_y, key+'-vertical'), wire(x, label_y, x-5.08, label_y, key+'-horizontal'),
                  f'(global_label "{net}" (shape passive) (at {x-5.08:g} {label_y:g} 180) '
                  f'(effects (font (size .85 .85)) (justify right)) (uuid "{uid(key+"-label")}"))']
    parts.append(note('C147 + C166: 12.4 nF for protected-input startup delay.', 306.07, 247.65, 'vin-ct-note'))
    return parts


def edit_sheets(output):
    for sheet, dividers in DIVIDERS.items():
        path = output / f'{sheet}.kicad_sch'
        source = path.read_text(encoding='utf-8')
        sheet_path = re.search(r'\(instances \(project "x61_accel" \(path "([^"]+)"', source)[1]
        elements = []
        fields = {}
        if sheet == 'power_sense_main':
            fields.update({ref: timer_fields(ref) for ref in ('C140', 'C143')})
            source = strip_cell(source, (139.6, 219.6, 144.9, 237.6), 7)
            source = strip_cell(source, (228.5, 219.6, 233.8, 237.6), 7)
            label_changes = [('CT_U20_2', 'CT_VIN_MONITOR', 104.14, 55.88),
                             ('CT_U20_3', 'CT_SERDES_AUX_MONITOR', 63.5, 53.34),
                             ('SENSE_CORE_1V1', 'SENSE_VIN_PROTECTED', 63.5, 68.58),
                             ('SENSE_SERDES_1V1', 'SENSE_SERDES_2V5', 104.14, 66.04),
                             ('CORE_GROUP_OK', 'INPUT_OK', 104.14, 86.36),
                             ('CORE_GROUP_OK', 'AUX_GROUP_OK', 63.5, 88.9)]
            for old, new, x, y in label_changes:
                source = substitute(source, f'(global_label "{old}" (shape input) (at {x:g} {y:g}',
                                    f'(global_label "{new}" (shape input) (at {x:g} {y:g}')
        else:
            source = strip_cell(source, (63.4, 45.6, 104.3, 99.2), 41)
            source = strip_cell(source, (139.6, 219.6, 144.9, 237.6), 7)
            for old, new in [('CT_U21_1', 'CT_CORE_GROUP'), ('CT_U21_3', 'CT_SERDES_AUX_MONITOR'),
                             ('CT_U21_4', 'CT_VIN_MONITOR')]:
                source = substitute(source, f'(global_label "{old}"', f'(global_label "{new}"')
            fields['C144'] = {'Value': '470p C0G 1%', 'Manufacturer': 'Murata', 'MPN': 'GRT1555C1H471FA02D',
                              'Datasheet': 'https://www.digikey.com/en/products/detail/murata-electronics/GRT1555C1H471FA02D/16033935',
                              'HeightMax': '0.55'}
            fields['C149'] = {'Value': '220n 16V X7R', 'Manufacturer': 'Murata', 'MPN': 'GRT155R71C224KE01D',
                              'Datasheet': 'https://www.digikey.com/en/products/detail/murata-electronics/GRT155R71C224KE01D/16707433',
                              'HeightMax': '0.55'}
            source, elements = add_supervisor(source, sheet_path)
            fields.update({ref: timer_fields(ref) for ref in ('C146', 'C147')})
            elements.extend(parallel_timer(sheet_path))
            source = re.sub(r'\(text "SENSE4H and WDI grounded[^"]+"', '(text "C149 bypasses U43 VCC. C144 sets U43 reset release delay."', source)
        source = source.replace('0.400 V comparator reference. Nominal undervoltage thresholds shown at each Kelvin divider.',
                                'U20: 0.400 V. U43: independent 0.500 V. Nominal falling thresholds shown at Kelvin dividers.')
        for rail, nominal, upper, lower in PAIR_CHANNELS[sheet]:
            source = substitute(source, f'{rail}  1.068 V UV (nom.)', f'{rail}  {nominal} V UV (nom.)')
            for ref in (upper, lower):
                fields[ref] = dict(zip(('Value', 'Manufacturer', 'MPN', 'Datasheet', 'HeightMax'), PAIR_PARTS[ref]))
        for spec in dividers:
            source, trim = add_divider_trim(source, spec, sheet_path)
            elements.append(trim)
            for ref in spec[3:5]:
                fields[ref] = {'Value': '1k 0.01% 5ppm', 'Manufacturer': 'Stackpole Electronics',
                               'MPN': 'RNCF0402TKY1K00', 'Datasheet': STACKPOLE, 'HeightMax': '0.35'}
        path.write_text(substitute(source, '(embedded_fonts no))',
                                   '\n' + '\n'.join(elements) + '\n(embedded_fonts no))'),
                        encoding='utf-8', newline='\n')
        update_schematic(path, fields)

    path = output / 'power_sequence.kicad_sch'
    source = path.read_text(encoding='utf-8')
    source = substitute(source, 'U20/U21/U22 use VIN_PROTECTED, independent of the monitored IO rail.',
                        'U20/U43/U22 use VIN_PROTECTED, independent of the monitored IO rail.')
    source = substitute(source, 'C147=12n C0G1%: input qualification >38ms; U8 CT130pF.',
                        'U20 CT2 uses C147 + C166 (12.4 nF nominal). U8 CT uses C152 (130 pF).')
    path.write_text(source, encoding='utf-8', newline='\n')

    path = output / 'usb_bridge.kicad_sch'
    source = path.read_text(encoding='utf-8')
    bypass_note = note('VPHY and VPLL: fit 100 nF after each bead. Check both rails during USB HS enumeration.',
                       20, 32, 'ft232h-filter-bringup')
    path.write_text(substitute(source, '(embedded_fonts no))', '\n' + bypass_note + '\n(embedded_fonts no))'),
                    encoding='utf-8', newline='\n')


def add_library(output, footprints):
    path = output / 'x61_hw.kicad_sym'
    source = path.read_text(encoding='utf-8').rstrip()
    path.write_text(source[:-1] + '\n' + library_symbol() + '\n)\n', encoding='utf-8', newline='\n')
    path = footprints / 'Package_DFN_QFN.pretty' / (STOCK_LAND + '.kicad_mod')
    source = path.read_text(encoding='utf-8').replace('"' + STOCK_LAND + '"', '"' + LAND + '"', 1)
    source = re.sub(r'\(descr "[^"]+"\)', '(descr "Analog Devices UD16 recommended solder land, drawing 05-08-1691")', source)
    source = source.replace('1.4375', '1.4').replace('0.875', '0.7')
    source = source.replace('(roundrect_rratio 0.25)', '(roundrect_rratio 0.12)')
    source = source.replace(STOCK_LAND + '.step', 'QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step')
    for match in reversed(list(re.finditer(r'\(fp_poly\s', source))):
        shape = _expression(source, match.start())
        if '(layer "F.SilkS")' in shape:
            source = source[:match.start()] + source[match.start()+len(shape):]
    mark = '(fp_circle (center -2.02 -0.60) (end -1.92 -0.60) (stroke (width 0.10) (type solid)) (fill solid) (layer "F.SilkS"))'
    source = source.rstrip()[:-1] + mark + '\n)\n'
    (output / 'x61.pretty' / (LAND + '.kicad_mod')).write_text(source, encoding='utf-8', newline='\n')
    name = CAP_0402.split(':')[1]
    timer = (footprints/'Capacitor_SMD.pretty'/'C_0402_1005Metric.kicad_mod').read_text(encoding='utf-8')
    timer = timer.replace('"C_0402_1005Metric"', f'"{name}"', 1)
    timer = timer.replace('(layer "F.SilkS")', '(layer "F.Fab")')
    (output/'x61.pretty'/f'{name}.kicad_mod').write_text(timer, encoding='utf-8', newline='\n')


REMOVED = {'U21', 'C141', 'C142', 'C145'}
PLACEMENT = {
    'U43': (123.4, 97.6, 0),
    'R164': (120.7, 98.85, 90),
}
DELETED_NETS = {'CT_U20_2', 'CT_U20_3', 'CT_U21_1', 'CT_U21_2', 'CT_U21_3', 'CT_U21_4'}
LOCAL_BRANCHES = {
    'VIN_PROTECTED': [(121.6, 96.5), (125.4, 96.0)],
    'GND': [(121.6, 98.0), (121.6, 97.5), (124.5, 98.9), (123.5, 97.0), (124.5, 95.1), (127.68, 97.55),
            (127.68, 96.45)],
    'AUX_GROUP_OK': [(123.0, 95.1)],
    'INPUT_OK': [(123.5, 95.1)],
    'CORE_GROUP_OK': [(104.0, 93.85), (104.5, 93.85), (121.6, 96.0), (122.5, 95.1)],
}
SENSE_TAILS = {
    'SENSE_CORE_1V1': {(104.45, 100.06), (104.45, 100.55), (104.45, 101.04)},
    'SENSE_SERDES_1V1': {(105.55, 100.06), (105.55, 100.55), (105.55, 101.04)},
    'SENSE_RX_1V1': set(),
    'SENSE_TX_1V1': set(),
    'SENSE_SERDES_2V5': {(124.05, 101.31), (124.05, 101.8), (124.05, 102.29)},
    'SENSE_VIN_PROTECTED': {(125.15, 101.31), (125.15, 101.8), (125.15, 102.29)},
}


def coords(point):
    return round(pcb.ToMM(point.x), 6), round(pcb.ToMM(point.y), 6)


def set_board_field(component, name, value):
    field = component.GetFieldByName(name)
    if not field:
        field = component.AddField(pcb.PCB_FIELD(component, component.GetNextFieldId(), name))
        field.SetLayer(pcb.B_Fab if component.IsFlipped() else pcb.F_Fab)
        field.SetPosition(component.GetPosition())
        field.SetVisible(False)
        field.SetMirrored(component.IsFlipped())
    field.SetText(value)


def draw(board, net, layer, width, *points):
    for start, end in zip(points, points[1:]):
        trace = pcb.PCB_TRACK(board)
        trace.SetLayer(layer)
        trace.SetWidth(pcb.FromMM(width))
        trace.SetNet(board.FindNet(net))
        trace.SetStart(mm(start))
        trace.SetEnd(mm(end))
        board.Add(trace)


def reroute_input_kelvin_pickup(board):
    # Rotate NT8 around its power-side pad. This steers the sense-side pad
    # north, away from U3's switching node, while retaining the C11 pickup.
    tie = board.FindFootprintByReference('NT8')
    power_pad = tie.FindPadByNumber('1')
    assert coords(power_pad.GetPosition()) == (116.495, 80.225)
    assert tie.GetOrientationDegrees() == -45
    tie.SetOrientationDegrees(45)
    assert coords(power_pad.GetPosition()) == (116.495, 80.225)

    net = 'KELVIN_VIN_PROTECTED'
    join = (117.318553, 79.628553)
    old_elbow = (116.848553, 80.098553)
    old_pickup = (116.848553, 80.578553)
    obsolete = {frozenset((old_pickup, old_elbow)), frozenset((old_elbow, join))}
    for track in list(board.GetTracks()):
        if track.Type() != pcb.PCB_TRACE_T or track.GetNetname() != net or track.GetLayer() != pcb.F_Cu:
            continue
        endpoints = frozenset((coords(track.GetStart()), coords(track.GetEnd())))
        if endpoints in obsolete:
            board.Delete(track)
            obsolete.remove(endpoints)
    assert not obsolete
    pickup = coords(tie.FindPadByNumber('2').GetPosition())
    assert pickup == (116.848553, 79.871447)
    draw(board, net, pcb.F_Cu, .125, pickup, (117.091447, 79.628553), join)


def widen_input_feed(board):
    # Shift the narrow In5 run 0.08 mm east around the ground via. The
    # initial vertical lead preserves the separation from the USB 5 V via.
    net = 'VIN_PROTECTED'
    existing = ((107.65, 91.35), (107.65, 91.75), (107.65, 92.55), (107.65, 92.949999))
    obsolete = {frozenset((a, z)) for a, z in zip(existing, existing[1:])}
    for track in list(board.GetTracks()):
        if track.Type() != pcb.PCB_TRACE_T or track.GetNetname() != net or track.GetLayer() != pcb.In5_Cu:
            continue
        endpoints = frozenset((coords(track.GetStart()), coords(track.GetEnd())))
        if endpoints in obsolete:
            board.Delete(track)
            obsolete.remove(endpoints)
    assert not obsolete
    draw(board, net, pcb.In5_Cu, .50, existing[0], (107.65, 91.45),
         (107.73, 91.53), (107.73, 92.869999), existing[-1])


def regularize_input_via_branches(board):
    # Keep the two ends of the wide feed and its tap via. Give each approach
    # a constant width through the local constriction at the adjacent GND via.
    net = 'VIN_PROTECTED'
    via = (106.9, 94.35)
    west = ((105.72, 94.626), (105.956, 94.5708), (106.192, 94.5156), (106.428, 94.4604), via)
    east = (via, (107.107143, 94.483929), (107.314286, 94.617857), (107.521428, 94.751786))
    obsolete = {frozenset((a, z)) for path in (west, east) for a, z in zip(path, path[1:])}
    for track in list(board.GetTracks()):
        if track.Type() != pcb.PCB_TRACE_T or track.GetNetname() != net or track.GetLayer() != pcb.In3_Cu:
            continue
        endpoints = frozenset((coords(track.GetStart()), coords(track.GetEnd())))
        if endpoints in obsolete:
            board.Delete(track)
            obsolete.remove(endpoints)
    assert not obsolete
    draw(board, net, pcb.In3_Cu, .45, west[0], (106.624, 94.626), via)
    draw(board, net, pcb.In3_Cu, .45, via, (107.301786, 94.751786), east[-1])


def regularize_slot_and_core_feeds(board):
    # Move the In3 corner away from the card key before removing its 0.80 mm neck.
    slot = 'SLOT_3V3'
    original = ((109.254167, 117.6), (109.5, 117.6), (109.5, 117.366667),
                (109.5, 116.9), (109.5, 116.666667), (109.5, 116.2), (109.5, 115.966667))
    old_slot = {frozenset((start, end)) for start, end in zip(original, original[1:])}
    core_joint = frozenset(((118.203333, 85.456667), (117.91, 85.75)))
    core_updated = False
    for track in list(board.GetTracks()):
        if track.Type() != pcb.PCB_TRACE_T:
            continue
        endpoints = frozenset((coords(track.GetStart()), coords(track.GetEnd())))
        if track.GetLayer() == pcb.In3_Cu and track.GetNetname() == slot and endpoints in old_slot:
            board.Delete(track)
            old_slot.remove(endpoints)
        elif track.GetLayer() == pcb.In5_Cu and track.GetNetname() == 'CORE_1V1' and endpoints == core_joint:
            assert track.GetWidth() == pcb.FromMM(1.0) and not core_updated
            track.SetWidth(pcb.FromMM(1.1))
            core_updated = True
    assert not old_slot and core_updated
    draw(board, slot, pcb.In3_Cu, 1.0, original[0], (109.34, 117.6), (109.34, 116.36), original[-2])
    draw(board, slot, pcb.In3_Cu, .8, original[-2], original[-1])


def connect_local(board):
    draw(board, 'MONITOR_PG_REF', pcb.B_Cu, .125, (124.15, 96.2), (124.15, 95.95),
         (124.30, 95.80), (124.40, 95.80), (125.10, 96.50), (125.10, 98.05), (124.80, 98.35))
    for y in (96.85, 97.35, 97.85):
        draw(board, 'MONITOR_PG_REF', pcb.B_Cu, .125, (124.80, y), (125.10, y))
    draw(board, 'VIN_PROTECTED', pcb.B_Cu, .15, (120.1, 96.98), (120.25, 96.83), (121.98, 96.83), (122., 96.85))
    draw(board, 'VIN_PROTECTED', pcb.B_Cu, .15, (122., 97.85), (122., 98.35))
    draw(board, 'VIN_PROTECTED', pcb.B_Cu, .15, (122., 96.85), (121.63, 96.85), (121.29, 97.19),
         (121.29, 97.51), (121.63, 97.85), (122., 97.85))
    draw(board, 'GND', pcb.B_Cu, .15, (123.15, 96.20), (123.15, 97.35), (123.40, 97.60))
    draw(board, 'GND', pcb.B_Cu, .15, (122., 97.35), (123.15, 97.35))
    draw(board, 'GND', pcb.B_Cu, .125, (123.15, 96.2), (123.15, 95.95), (121.75, 94.55),
         (121.55, 94.55), (121.4, 94.4))
    draw(board, 'AUX_GROUP_OK', pcb.B_Cu, .125, (104.5, 93.85), (105., 93.85))
    draw(board, 'CORE_GROUP_OK', pcb.B_Cu, .125, (121.4, 95.2), (121.98, 95.2), (122.65, 95.87), (122.65, 96.2))
    draw(board, 'INPUT_OK', pcb.In4_Cu, .125, (103.16, 93.67), (103.79, 93.67), (103.97, 93.85), (104., 93.85))
    draw(board, 'CT_CORE_GROUP', pcb.B_Cu, .125, (123.65, 96.2), (123.65, 95.96), (124.07, 95.54),
         (124.53, 95.54), (125.53, 96.54), (125.53, 97.98), (126.2, 98.65), (126.72, 98.65))
    draw(board, 'Net-(R108-Pad2)', pcb.B_Cu, .125, (120.7, 99.36), (121.32, 99.98),
         (121.32, 100.78), (121.85, 101.31))
    rx_junction = (122.45, 99.60)
    draw(board, 'SENSE_RX_1V1', pcb.B_Cu, .125, (123.65, 99.), (123.65, 99.28), (123.33, 99.60), rx_junction)
    draw(board, 'SENSE_RX_1V1', pcb.B_Cu, .125, rx_junction, (122.43, 99.62), (122.43, 101.71), (121.85, 102.29))
    draw(board, 'SENSE_RX_1V1', pcb.B_Cu, .125, rx_junction, (121.55, 98.70), (121.06, 98.70), (120.7, 98.34))
    draw(board, 'SENSE_TX_1V1', pcb.B_Cu, .125, (124.15, 99.), (124.15, 99.4), (123.53, 100.02),
         (123.53, 101.71), (122.95, 102.29), (122.95, 101.31))


def remove_unused_branches(board):
    # Cut the old U20 RESET branches behind their nearest retained junction.
    legacy_core = {}
    for t in board.GetTracks():
        if t.GetNetname() == 'CORE_GROUP_OK' and t.GetLayer() == pcb.In4_Cu:
            for point in (t.GetStart(), t.GetEnd()):
                legacy_core.setdefault(coords(point), []).append(t)
    point = (100.7, 98.55)
    visited = set()
    while point != (112.62, 117.73):
        track, = [t for t in legacy_core[point] if t.m_Uuid.AsString() not in visited]
        visited.add(track.m_Uuid.AsString())
        start, end = coords(track.GetStart()), coords(track.GetEnd())
        point = end if point == start else start
    assert len(visited) == 48

    obsolete_vias = {('INPUT_OK', (125.35, 103.95)), ('VIN_PROTECTED', (125.4, 95.6)),
                     ('CORE_GROUP_OK', (100.7, 98.55))}
    obsolete_paths = {
        ('INPUT_OK', pcb.In5_Cu): [(125.35, 103.95), (125.35, 104.475), (124.625, 105.2),
                                  (119.85, 105.2), (117.175, 107.875), (116.725, 107.875),
                                  (116.6, 108.)],
        ('VIN_PROTECTED', pcb.In3_Cu): [(125.4, 95.6), (124.46087, 96.53913),
                                      (121.025217, 96.53913), (119.81, 96.8)],
    }
    obsolete_segments = {key: {frozenset((a, z)) for a, z in zip(points, points[1:])}
                         for key, points in obsolete_paths.items()}
    for track in list(board.GetTracks()):
        key = track.GetNetname(), track.GetLayer()
        a, z = coords(track.GetStart()), coords(track.GetEnd())
        if (track.m_Uuid.AsString() in visited
                or frozenset((a, z)) in obsolete_segments.get(key, set())
                or isinstance(track, pcb.PCB_VIA) and (key[0], a) in obsolete_vias):
            board.Delete(track)


def connect_timers(board):
    dc_via = (110.2, 94.399999)
    traces = (
        ('CT_U20_4', ((106.9, 95.25), (107.27, 95.25), (108.23, 94.29), (108.23, 94.10))),
        ('CT_SERDES_AUX_MONITOR', ((106.9, 95.75), (107.58, 95.75), (108.23, 95.10))),
        ('CT_VIN_MONITOR', ((106.9, 96.25), (107.35, 96.25), (107.54, 96.06), (108.22, 96.06), (108.22, 97.00))),
        ('CT_U20_1', ((106.9, 96.75), (107.98, 97.83), (108.08, 97.83))),
        ('GND', ((108.87, 94.10), (109.900001, 94.10), dc_via)),
        ('GND', ((108.87, 94.10), (108.87, 95.10), (108.87, 95.75), (109.18, 96.06), (109.18, 97.00))),
        ('GND', ((108.72, 97.83), (109.18, 97.37), (109.18, 97.00))),
    )
    for net, points in traces:
        draw(board, net, pcb.B_Cu, .125, *points)


def remove_timer_branches(board):
    ground_endpoints = {(128.574999, 95.), (109.18, 95.20), (109.18, 94.10), (109.18, 97.40),
                        (109.18, 97.54), (108.395, 97.99), (108.185, 98.20), (109.378867, 95.474114)}
    timer_nets = {'CT_SERDES_AUX_MONITOR', 'CT_U20_4', 'CT_U20_1'}
    for track in list(board.GetTracks()):
        if track.GetLayer() != pcb.B_Cu or isinstance(track, pcb.PCB_VIA):
            continue
        net = track.GetNetname()
        if net in timer_nets or net == 'GND' and {coords(track.GetStart()), coords(track.GetEnd())} & ground_endpoints:
            board.Delete(track)


def reset_timer_footprints(board, output, footprints, parts):
    for ref, (x, y, part_id) in TIMERS.items():
        current = board.FindFootprintByReference(ref)
        if current:
            board.Delete(current)
        lib, name = part_id.split(':')
        folder = output/'x61.pretty' if lib == 'x61' else footprints/(lib+'.pretty')
        component = pcb.FootprintLoad(str(folder), name)
        assert component is not None, part_id
        component.SetFPID(pcb.LIB_ID(lib, name))
        part = parts[ref]
        sheet = part.find('sheetpath').get('tstamps').strip('/').split('/')[-1]
        component.SetPath(pcb.KIID_PATH('/'+sheet+'/'+part.findtext('tstamps').split()[0]))
        board.Add(component)
        component.Flip(component.GetPosition(), False)
        component.SetPosition(mm((x, y)))
        component.SetOrientationDegrees(0)
        component.SetReference(ref)
        component.Reference().SetVisible(False)
        component.Value().SetVisible(False)


def stage_layout(output, footprints, netlist):
    file = output / 'x61_accel.kicad_pcb'
    board = pcb.LoadBoard(str(file))
    for ref in REMOVED:
        board.Delete(board.FindFootprintByReference(ref))
    for track in list(board.GetTracks()):
        name = track.GetNetname()
        if name in DELETED_NETS:
            board.Delete(track)
            continue
        via = isinstance(track, pcb.PCB_VIA)
        endpoints = {coords(track.GetStart()), coords(track.GetEnd())}
        if name == 'GND' and track.GetLayer() == pcb.B_Cu and (109.18, 95.49) in endpoints:
            board.Delete(track)
            continue
        if name == 'CORE_GROUP_OK' and ((104., 93.85) in endpoints or
                                       track.GetLayer() == pcb.F_Cu and endpoints.intersection(
                                           {(104.36, 94.21), (104.36, 95.57), (105.47, 96.68),
                                            (105.47, 97.38), (104.74, 98.11), (101.14, 98.11)})):
            if via:
                track.SetNet(board.FindNet('INPUT_OK'))
                continue
            board.Delete(track)
            continue
        if name == 'INPUT_OK' and (123.5, 94.9) in endpoints:
            board.Delete(track)
            continue
        if via or track.GetLayer() != pcb.B_Cu:
            continue
        if endpoints.intersection(LOCAL_BRANCHES.get(name, ())):
            board.Delete(track)
        elif name in SENSE_TAILS and not endpoints.issubset(SENSE_TAILS[name]):
            board.Delete(track)

    root = ElementTree.parse(netlist)
    assigned = {}
    for element in root.findall('./nets/net'):
        name = element.get('name')
        net = board.FindNet(name)
        if net is None or net.GetNetname() != name:
            net = pcb.NETINFO_ITEM(board, name)
            board.Add(net)
        for node in element.findall('node'):
            assigned[node.get('ref'), node.get('pin')] = net

    parts = {part.get('ref'): part for part in root.findall('./components/comp')}
    reset_timer_footprints(board, output, footprints, parts)
    for ref, part in parts.items():
        component = board.FindFootprintByReference(ref)
        lib, name = part.findtext('footprint').split(':')
        if component is None:
            if ref not in PLACEMENT:
                continue
            folder = output/'x61.pretty' if lib == 'x61' else footprints/(lib+'.pretty')
            component = pcb.FootprintLoad(str(folder), name)
            assert component is not None, (ref, lib, name)
            component.SetFPID(pcb.LIB_ID(lib, name))
            component.SetReference(ref)
            sheet = part.find('sheetpath').get('tstamps').strip('/').split('/')[-1]
            component.SetPath(pcb.KIID_PATH('/'+sheet+'/'+part.findtext('tstamps').split()[0]))
            board.Add(component)
            component.Flip(component.GetPosition(), False)
            component.Reference().SetVisible(False)
            component.Value().SetVisible(False)
        if ref in PLACEMENT:
            x, y, angle = PLACEMENT[ref]
            component.SetPosition(mm((x, y)))
            component.SetOrientationDegrees(angle)
        if ref in PLACEMENT or ref in TIMERS or ref in PAIR_PARTS or ref in {'R9', 'C144', 'C149', 'R108', 'R109'}:
            component.SetValue(part.findtext('value'))
            for field in part.findall('./fields/field'):
                if field.get('name') in ('MPN', 'Manufacturer', 'Datasheet', 'HeightMax') and field.text:
                    key = field.get('name')
                    set_board_field(component, 'HeightMax_mm' if key == 'HeightMax' else key, field.text)
        for pad in component.Pads():
            key = (ref, pad.GetNumber())
            if key in assigned and pad.GetNetname() != assigned[key].GetNetname():
                pad.SetNet(assigned[key])
    for item in board.GetDrawings():
        if isinstance(item, pcb.PCB_TEXT) and item.GetLayer() == pcb.F_SilkS:
            if item.GetText() == 'UFL' and coords(item.GetPosition()) == (101.725, 96.75):
                item.SetPosition(mm((101.4, 97.75)))
            if item.GetText() == 'ALL' and coords(item.GetPosition()) == (103.9, 95.1):
                item.SetLayer(pcb.F_Fab)
    connect_local(board)
    remove_unused_branches(board)
    remove_timer_branches(board)
    connect_timers(board)
    reroute_input_kelvin_pickup(board)
    widen_input_feed(board)
    regularize_input_via_branches(board)
    regularize_slot_and_core_feeds(board)
    assert board.GetCopperLayerCount() == 8
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(file), board)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--footprints', required=True, type=Path)
    parser.add_argument('--layout', type=Path, metavar='NETLIST', help='Stage layout against the exported KiCad XML')
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('output must stay in build/')
    if args.layout:
        stage_layout(output, args.footprints, args.layout)
        return
    with ZipFile(SOURCE) as source:
        for item in source.namelist():
            if item.startswith('KiCad/') and not item.endswith('/'):
                target = output / Path(item).relative_to('KiCad')
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(item) as reader, target.open('wb') as writer:
                    shutil.copyfileobj(reader, writer)
    edit_sheets(output)
    add_library(output, args.footprints)
    update_schematic(output/'power.kicad_sch', {
        'R9': {'Value': '8.66k 0.05% 10ppm', 'MPN': 'ERA-2VRW8661X', 'Manufacturer': 'Panasonic'},
        'U2': {'Manufacturer': 'Texas Instruments', 'MPN': 'TPS2553DBVR',
               'Datasheet': 'https://www.ti.com/lit/ds/symlink/tps2553.pdf'},
        'R13': {'Manufacturer': 'YAGEO', 'MPN': 'RC0402FR-0730K1L'},
        'C6': {'Manufacturer': 'Murata', 'MPN': 'GRM1555C1H122JA01D'},
        'C10': {'Manufacturer': 'Murata', 'MPN': 'GRM1555C1H122JA01D'},
        'C15': {'Manufacturer': 'Murata', 'MPN': 'GRM1555C1H332GE01D'},
    })
    update_schematic(output/'x61_accel.kicad_sch', {
        'U1': {'Manufacturer': 'Lattice Semiconductor', 'MPN': 'LFE5UM-25F-8BG381C'},
    })


if __name__ == '__main__':
    main()
