"""Stage the A3 CORE monitor circuit for ERC and design review under build/."""

import argparse
import json
from pathlib import Path
import re
import shutil
from uuid import NAMESPACE_URL, uuid5

from sync_card_metadata import _expression


ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / 'hardware/x61_accel'
AMP = 'OPA2387DSGR'
REFERENCE = 'REF35120QDBVR'
INTERLOCK = 'TPS3808G01DBVR'
SMALL_REFERENCE = 'REF35120YBHR'
SMALL_INTERLOCK = 'TPS3808G01DRVR'
RF = 'Resistor_SMD:R_0402_1005Metric'
CF = 'Capacitor_SMD:C_0402_1005Metric'
DF = 'Package_TO_SOT_SMD:SOT-23-6'
AF = 'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'
SYMBOLS = {
    AMP: (AF, [('4', 'V−', 'power_in', 'L'), ('8', 'V+', 'power_in', 'R'),
               ('3', 'INA+', 'input', 'L'), ('1', 'OUTA', 'output', 'R'),
               ('2', 'INA−', 'input', 'L'), ('7', 'OUTB', 'output', 'R'),
               ('5', 'INB+', 'input', 'L'), ('9', 'EP', 'power_in', 'R'),
               ('6', 'INB−', 'input', 'L')]),
    REFERENCE: (DF, [('4','VIN','power_in','L'), ('6','VREF','output','R'),
                     ('3','EN','input','L'), ('5','NR','passive','R'),
                     ('1','GND1','power_in','L'), ('2','GND2','power_in','R')]),
    INTERLOCK: (DF, [('6','VDD','power_in','L'), ('1','RESET_N','open_collector','R'),
                     ('3','MR_N','input','L'), ('4','CT','passive','R'),
                     ('5','SENSE','input','L'), ('2','GND','power_in','R')]),
    SMALL_REFERENCE: ('x61:TI_YBH0004_DSBGA-4_0p84x0p84_P0p4',
                      [('A2','VIN','power_in','L'), ('A1','VREF','output','R'),
                       ('B2','EN','input','L'), ('B1','GND','power_in','R')]),
    SMALL_INTERLOCK: ('x61:TI_DRV0006_WSON-6-1EP_2x2_P0p65',
                      [('1','VDD','power_in','L'), ('6','RESET_N','open_collector','R'),
                       ('4','MR_N','input','L'), ('3','CT','passive','R'),
                       ('2','SENSE','input','L'), ('5','GND','power_in','R'), ('7','EP','power_in','R')]),
}
REUSE = {
    'power_sense_main': [('CORE_1V1', 'R102', 'R103'), ('SERDES_1V1', 'R104', 'R105')],
    'power_sense_analog': [('RX_1V1', 'R108', 'R109'), ('TX_1V1', 'R110', 'R111')],
}
TRIAL_VALUES = {
    'power': {'R9': ('8.66k 0.05% 10ppm', 'ERA-2VRW8661X')},
    'filters': {
        **{ref: ('BLM18SG260TN1D', 'BLM18SG260TN1D') for ref in ('FB3', 'FB4', 'FB5')},
        'C25': ('47u 6.3V X5R', 'GRM188R60J476ME15D'),
        **{ref: ('22u 6.3V X5R', 'GRM155R60J226ME11D') for ref in ('C26', 'C27')},
    },
}


def uid(name):
    return str(uuid5(NAMESPACE_URL, 'x61-a3-core-monitor/' + name))


def pins_for(name):
    return [(pin, func, kind, side, -(2.54 + 3.81 * row))
            for row, (pin, func, kind, side) in enumerate(SYMBOLS[name][1])]


def library_symbol(name, qualified=False):
    footprint, _ = SYMBOLS[name]
    pin_rows = pins_for(name)
    pins = []
    for pin, func, kind, side, y in pin_rows:
        x, angle = (-16.51, 0) if side == 'L' else (16.51, 180)
        pins.append(f'(pin {kind} line (at {x} {y} {angle}) (length 2.54) '
                    f'(name "{func}" (effects (font (size 1 1)))) (number "{pin}" (effects (font (size 1 1)))))')
    prefix = 'x61_hw:' if qualified else ''
    return (f'(symbol "{prefix}{name}" (in_bom yes) (on_board yes) (pin_names (offset .5))\n'
            f'(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1))))\n'
            f'(property "Value" "{name}" (at 0 2.54 0) (effects (font (size 1 1))))\n'
            f'(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))\n'
            f'(symbol "{name}_1_1" (rectangle (start -13.97 0) (end 13.97 {pin_rows[-1][-1]-2.54}) '
            '(stroke (width .254) (type default)) (fill (type background)))\n'
            + '\n'.join(pins) + '))')


def trial_values(path, changes):
    source = path.read_text(encoding='utf-8')
    applied = set()
    for match in reversed(list(re.finditer(r'\(symbol\s+\(lib_id\s+"', source))):
        block = _expression(source, match.start())
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref not in changes:
            continue
        value, mpn = changes[ref]
        revised = re.sub(r'(\(property "Value" ")[^"]+"', r'\g<1>' + value + '"', block, count=1)
        if '(property "MPN"' in revised:
            revised = re.sub(r'(\(property "MPN" ")[^"]*"', r'\g<1>' + mpn + '"', revised, count=1)
        else:
            revised = revised.replace('(instances', f'(property "MPN" "{mpn}" (at 0 0 0) '
                                      '(effects (font (size 1 1)) (hide yes))) (instances', 1)
        source = source[:match.start()] + revised + source[match.start()+len(block):]
        applied.add(ref)
    assert applied == set(changes)
    path.write_text(source, encoding='utf-8', newline='\n')


def remove_divider(text, rail, upper, lower, x, y):
    """Remove just the divider cell while leaving the comparator's SENSE label."""
    refs = set()
    wires = labels = junctions = notes = 0
    for match in reversed(list(re.finditer(
            r'\((?:symbol\s+\(lib_id\s+"Device:R"|wire\s|global_label\s|junction\s|text\s)', text))):
        part = _expression(text, match.start())
        if part.startswith('(symbol'):
            ref = re.search(r'\(property "Reference" "([^"]+)"', part)[1]
            if ref not in (upper, lower):
                continue
            refs.add(ref)
        elif part.startswith('(wire'):
            vertices = re.findall(r'\(xy ([\d.]+) ([\d.]+)\)', part)
            if not all(x - .01 <= float(px) <= x + 5.09 and y - 11.44 <= float(py) <= y + 44.46
                       for px, py in vertices):
                continue
            wires += 1
        else:
            px, py = map(float, re.search(r'\(at ([\d.-]+) ([\d.-]+)', part).groups())
            if part.startswith('(global_label'):
                if not (x - .01 <= px <= x + 5.09 and y - 11.44 <= py <= y + 44.46):
                    continue
                label = re.search(r'\(global_label "([^"]+)"', part)[1]
                assert label in ('KELVIN_' + rail, 'SENSE_' + rail, 'GND'), label
                labels += 1
            elif part.startswith('(junction'):
                if abs(px - x) > .01 or abs(py - y - 17.78) > .01:
                    continue
                junctions += 1
            else:
                if not part.startswith(f'(text "{rail}  1.068 V UV (nom.)"'):
                    continue
                notes += 1
        text = text[:match.start()] + text[match.start()+len(part):]
    assert (refs, wires, labels, junctions, notes) == ({upper, lower}, 8, 3, 1, 1), rail
    return text


def page_text(source, small_packages=False):
    name = source.stem
    text = source.read_text(encoding='utf-8')
    lib = _expression(text, text.index('(lib_symbols'))
    path = re.search(r'\(instances \(project "x61_accel" \(path "([^"]+)"', text).group(1)
    reference, interlock = (SMALL_REFERENCE, SMALL_INTERLOCK) if small_packages else (REFERENCE, INTERLOCK)
    symbols = [AMP, reference, interlock] if name == 'power_sense_main' else [AMP]
    parts = []
    body = []

    def symbol(ref, value, footprint, x, y, connections, lib_id, pin_positions, mpn=None):
        pos = f'{x:.3f} {y:.3f} 0'
        field_x = x + 3.81 if lib_id.startswith('Device:') else x
        field_y = (y-1.27, y+1.27) if field_x != x else (y-5.08, y-2.54)
        justify = '(justify left)' if field_x != x else ''
        properties = [f'(property "Reference" "{ref}" (at {field_x:.3f} {field_y[0]:.3f} 0) (effects (font (size 1 1)) {justify}))',
                      f'(property "Value" "{value}" (at {field_x:.3f} {field_y[1]:.3f} 0) (effects (font (size 1 1)) {justify}))',
                      f'(property "Footprint" "{footprint}" (at {pos}) (effects (font (size 1 1)) (hide yes)))']
        if mpn:
            properties.append(f'(property "MPN" "{mpn}" (at {pos}) (effects (font (size 1 1)) (hide yes)))')
        sid = uid(ref)
        body.append(f'(symbol (lib_id "{lib_id}") (at {pos}) (unit 1) (in_bom yes) (on_board yes) '
                    f'(dnp no) (uuid "{sid}") ' + ' '.join(properties) +
                    ''.join(f'(pin "{pin}" (uuid "{uid(ref+pin)}"))' for pin in connections) +
                    f'(instances (project "x61_accel" (path "{path}" (reference "{ref}") (unit 1)))))')
        for pin, net in connections.items():
            px, py, dx, dy, angle = pin_positions[pin]
            start, end = f'{x+px:.3f} {y+py:.3f}', f'{x+px+dx:.3f} {y+py+dy:.3f}'
            if net is None:
                body.append(f'(no_connect (at {start}) (uuid "{uid(ref+pin+"nc")}"))')
                continue
            body.append(f'(wire (pts (xy {start}) (xy {end})) (stroke (width 0) (type default)) (uuid "{uid(ref+pin+"wire")}"))')
            label_justify = 'right' if angle in (180, 270) else 'left'
            body.append(f'(global_label "{net}" (shape passive) (at {end} {angle}) '
                        f'(effects (font (size .85 .85)) (justify {label_justify})) (uuid "{uid(ref+pin+"net")}"))')
        parts.append({'ref': ref, 'path': '/' + path.split('/')[-1] + '/' + sid,
                      'footprint': footprint, 'value': value, 'mpn': mpn, 'pins': connections})

    def ic(ref, value, x, y, nets):
        pos = {p: (-16.51, -py, -5.08, 0, 180) if side == 'L' else (16.51, -py, 5.08, 0, 0)
               for p, _, _, side, py in pins_for(value)}
        symbol(ref, value, SYMBOLS[value][0], x, y, nets, f'x61_hw:{value}', pos, value)

    def passive(ref, value, x, y, one, two, mpn=None):
        unit = ref[0]
        symbol(ref, value, RF if unit == 'R' else CF, x, y, {'1': one, '2': two}, f'Device:{unit}',
               {'1': (0, -3.81, 0, -5.08, 90), '2': (0, 3.81, 0, 5.08, 270)}, mpn)

    def note(content, x, y):
        body.append(f'(text "{content}" (at {x} {y} 0) (effects (font (size 1.1 1.1)) (justify left)) '
                    f'(uuid "{uid(name+content)}"))')

    main = name == 'power_sense_main'
    installed = REUSE[name]
    for index, (rail, top, bottom) in enumerate(installed):
        x, y = ((304.8, 53.34), (215.9, 144.78))[index] if main else ((215.9, 53.34), (304.8, 53.34))[index]
        text = remove_divider(text, rail, top, bottom, x, y)
    rails = [r for r, _, _ in installed]
    ic('U43' if main else 'U44', AMP, 139.7, 129.54,
       {'4':'GND','8':'VIN_PROTECTED','3':'KELVIN_'+rails[0],'1':'SENSE_'+rails[0],
        '2':'AMP_FB_'+rails[0],'7':'SENSE_'+rails[1],'5':'KELVIN_'+rails[1],
        '9':'GND','6':'AMP_FB_'+rails[1]})
    for index, (rail, top, bottom) in enumerate(installed):
        x = (252.73 + 74.93 * index) if main else (213.36 + 76.2 * index)
        note(rail + ' gain resistors', x + 5.08, 40.64)
        passive(top, '45.3k 0.05%', x, 67.31, 'SENSE_'+rail, 'AMP_FB_'+rail, 'ERA-2VRW4532X')
        passive(bottom, '10k 0.01%', x+31.75, 67.31, 'AMP_FB_'+rail, 'CORE_REF_1V2', 'RNCF0402TKY10K0')
    passive('C153' if main else 'C154', '100n 16V X7R', 162.56, 184.15, 'VIN_PROTECTED', 'GND', 'GRM155R71C104KA88D')
    if main:
        ref_pins = {'A2':'VIN_PROTECTED','A1':'CORE_REF_1V2','B2':'VIN_PROTECTED','B1':'GND'} if small_packages else {
            '4':'VIN_PROTECTED','6':'CORE_REF_1V2','3':'VIN_PROTECTED','5':None,'1':'GND','2':'GND'}
        interlock_pins = {
            '1':'VIN_PROTECTED','6':'INPUT_OK','4':'VIN_PROTECTED','3':'CT_REF_OK','2':'REF_OK_SENSE','5':'GND','7':'GND'
        } if small_packages else {
            '6':'VIN_PROTECTED','1':'INPUT_OK','3':'VIN_PROTECTED','4':'CT_REF_OK','5':'REF_OK_SENSE','2':'GND'}
        ic('U45', reference, 213.36, 124.46, ref_pins)
        ic('U46', interlock, 373.38, 124.46, interlock_pins)
        passive('C155', '470n 16V X7R', 182.88, 196.85, 'VIN_PROTECTED', 'GND', 'GRM155R71C474KE01D')
        passive('C156', '470n 16V X7R', 223.52, 196.85, 'CORE_REF_1V2', 'GND', 'GRM155R71C474KE01D')
        passive('C157', '130p C0G 1%', 370.84, 180.34, 'CT_REF_OK', 'GND', 'GRT1555C1H131FA02D')
        passive('R153', '17.4k 0.05%', 275.59, 196.85, 'CORE_REF_1V2', 'REF_OK_SENSE', 'ERA-2VRW1742X')
        passive('R154', '10k 0.01%', 322.58, 196.85, 'REF_OK_SENSE', 'GND', 'RNCF0402TKY10K0')
    note('Review candidate: 5.53 V/V, shared 1.2 V reference, 1.0553 V nominal falling threshold.', 125.73, 214.63)
    text = text.replace(lib, lib[:-1] + '\n' + '\n'.join(library_symbol(n, True) for n in symbols) + ')', 1)
    tail = '(embedded_fonts no))'
    assert tail in text
    return text.replace(tail, '\n' + '\n'.join(body) + '\n' + tail, 1), parts


def add_polymer_dampers(path, symbols_path):
    source = path.read_text(encoding='utf-8')
    device = symbols_path.read_text(encoding='utf-8')
    symbol_match = re.search(r'\(symbol "C_Polarized"\s', device)
    assert symbol_match
    polarized = _expression(device, symbol_match.start()).replace('(symbol "C_Polarized"',
                                                                   '(symbol "Device:C_Polarized"', 1)
    lib = _expression(source, source.index('(lib_symbols'))
    source = source.replace(lib, lib[:-1] + '\n' + polarized + ')', 1)
    sheet_path = re.search(r'\(instances \(project "x61_accel" \(path "([^"]+)"', source)[1]
    body = ['(text "Variant E: parallel polymer dampers at C81/C79/C80; external bench only." '
            '(at 20.32 207.01 0) (effects (font (size 1.1 1.1)) (justify left)) '
            f'(uuid "{uid("variant-e-note")}"))']
    for ref, x, rail in [('C158', 43.18, 'SERDES_1V1'), ('C159', 119.38, 'RX_1V1'),
                         ('C160', 195.58, 'TX_1V1')]:
        body.append(f'(symbol (lib_id "Device:C_Polarized") (at {x} 228.6 0) (unit 1) '
                    f'(in_bom yes) (on_board no) (dnp no) (uuid "{uid(ref)}") '
                    f'(property "Reference" "{ref}" (at {x+3.81:g} 227.33 0) '
                    '(effects (font (size 1 1)) (justify left))) '
                    f'(property "Value" "100u 6.3V Polymer" (at {x+3.81:g} 229.87 0) '
                    '(effects (font (size 1 1)) (justify left))) '
                    f'(property "MPN" "T58A0107M6R3C0200" (at {x} 228.6 0) '
                    '(effects (font (size 1 1)) (hide yes))) '
                    f'(pin "1" (uuid "{uid(ref+"1")}")) (pin "2" (uuid "{uid(ref+"2")}")) '
                    f'(instances (project "x61_accel" (path "{sheet_path}" (reference "{ref}") (unit 1)))))')
        for n, net, a, y, end in [('1', rail, 90, 224.79, 219.71), ('2', 'GND', 270, 232.41, 237.49)]:
            body.append(f'(wire (pts (xy {x} {y}) (xy {x} {end})) (stroke (width 0) (type default)) '
                        f'(uuid "{uid(ref+n+"wire")}")) '
                        f'(global_label "{net}" (shape passive) (at {x} {end} {a}) '
                        f'(effects (font (size .9 .9)) (justify {"left" if n == "1" else "right"})) '
                        f'(uuid "{uid(ref+n+"net")}"))')
    tail = '(embedded_fonts no))'
    assert tail in source
    # The source's lower note started at y240 and shares the bench annotation area.
    source = source.replace('(at 20 240 0)', '(at 20 251.46 0)')
    path.write_text(source.replace(tail, '\n' + '\n'.join(body) + '\n' + tail, 1), encoding='utf-8', newline='\n')


def stage_project(output):
    output.mkdir(parents=True, exist_ok=True)
    for source in list(CARD.glob('*.kicad_sch')) + list(CARD.glob('*.kicad_sym')) + [CARD/'sym-lib-table', CARD/'fp-lib-table']:
        shutil.copyfile(source, output/source.name)
    shutil.copytree(CARD/'x61.pretty', output/'x61.pretty', dirs_exist_ok=True)
    for suffix in ('kicad_pro','kicad_dru'):
        shutil.copyfile(CARD/f'x61_accel-manual-review.{suffix}', output/f'x61_accel.{suffix}')


def write_monitor_sheets(output, small_packages=False):
    parts = []
    for name in REUSE:
        path = output/f'{name}.kicad_sch'
        text, placed = page_text(path, small_packages=small_packages)
        path.write_text(text, encoding='utf-8', newline='\n')
        parts.extend(placed)
    symbols = (AMP, SMALL_REFERENCE, SMALL_INTERLOCK) if small_packages else (AMP, REFERENCE, INTERLOCK)
    lib = output/'x61_hw.kicad_sym'
    source = lib.read_text(encoding='utf-8').rstrip()
    lib.write_text(source[:-1] + '\n' + '\n'.join(library_symbol(n) for n in symbols) + '\n)\n',
                   encoding='utf-8', newline='\n')
    (output/'monitor-parts.json').write_text(json.dumps(parts, indent=2)+'\n', encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--polymer-120ohm', type=Path, metavar='Device.kicad_sym',
                        help='Stage the 120 ohm, 100 uF external bench variant using the KiCad Device library')
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('output must stay in build/')
    stage_project(output)
    write_monitor_sheets(output)
    trial = TRIAL_VALUES
    if args.polymer_120ohm:
        trial = {'power': {**TRIAL_VALUES['power'], 'R139': ('24.9R 1%', 'RC0201FR-0724R9L')},
                 'filters': {ref: value for ref, value in TRIAL_VALUES['filters'].items() if ref.startswith('C')}}
    for sheet, values in trial.items():
        trial_values(output/f'{sheet}.kicad_sch', values)
    if args.polymer_120ohm:
        add_polymer_dampers(output/'filters.kicad_sch', args.polymer_120ohm)


if __name__ == '__main__':
    main()
