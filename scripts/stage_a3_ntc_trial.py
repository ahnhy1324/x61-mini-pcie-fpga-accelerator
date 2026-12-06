"""Stage the A3 NTC window / hot inhibit trial in build/."""
import argparse
import re
import shutil
from pathlib import Path

from stage_a3_fast_thermal import ROOT, SOURCE, label
from stage_card_core_monitor_candidate import trial_values
from stage_card_direct_monitor import note, symbol, uid, wire
from sync_card_metadata import _expression

VIN = 'VIN_PROTECTED'
BYPASS_MPN = 'GRM155R71A104KA01D'
BYPASS_DATASHEET = 'https://www.murata.com/en-us/products/productdetail?partno=' + BYPASS_MPN
GND = 'GND'
SENSE = 'THERM_NTC'
HOT_REF = 'THERM_HOT_REF'
OPEN_REF = 'THERM_OPEN_REF'
HOT_OK = 'THERM_COOL'
OPEN_OK = 'THERM_SENSOR_PRESENT'
CMP = 'TLV7012_WINDOW'
DIRECT_CMP = 'TLV9022_WINDOW'
DIRECT_DATASHEET = 'https://www.ti.com/lit/ds/symlink/tlv9022.pdf'
CMP_LAND = 'Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm'
GATE = 'SN74LVC1G09B_THERMAL_GATE'
CMP_DATASHEET = 'https://www.ti.com/lit/ds/symlink/tlv7011.pdf'
GATE_DATASHEET = 'https://www.ti.com/lit/ds/symlink/sn74lvc1g09b-q1.pdf'
NTC_DATASHEET = 'https://www.murata.com/en-us/products/productdetail?partno=NCU15WF104F6SRC'
RESISTOR = 'Resistor_SMD:R_0402_1005Metric'
CAP = 'Capacitor_SMD:C_0402_1005Metric'
RESISTORS = (
    ('R167', '180k 0.1%', 'RT0402BRD07180KL', VIN, SENSE),
    ('R168', '620k 1%', 'RC0402FR-07620KL', HOT_OK, SENSE),
    ('R169', '63.4k 0.1%', 'RT0402BRD0763K4L', VIN, HOT_REF),
    ('R170', '10k 0.1%', 'RT0402BRD0710KL', HOT_REF, GND),
    ('R171', '5.6k 0.1%', 'RT0402BRD075K6L', VIN, OPEN_REF),
    ('R172', '100k 0.1%', 'RT0402BRD07100KL', OPEN_REF, GND),
)
DIRECT_RESISTORS = (
    RESISTORS[0],
    ('R168', '620k 1%', 'RC0402FR-07620KL', 'INPUT_OK', SENSE),
    RESISTORS[2],
    RESISTORS[3],
    ('R171', '100k 0.1%', 'RT0402BRD07100KL', VIN, OPEN_REF),
    ('R172', '698k 0.1%', 'RT0402BRD07698KL', OPEN_REF, GND),
    ('R173', '267k 0.1%', 'RT0402BRD07267KL', 'INPUT_OK', OPEN_REF),
)
COMPARATOR_PINS = (
    (3, 'A+', 'input', 'L', 3.81, SENSE),
    (2, 'A-', 'input', 'L', 7.62, HOT_REF),
    (5, 'B+', 'input', 'L', 13.97, OPEN_REF),
    (6, 'B-', 'input', 'L', 17.78, SENSE),
    (1, 'A OUT', 'output', 'R', 3.81, HOT_OK),
    (7, 'B OUT', 'output', 'R', 7.62, OPEN_OK),
    (8, 'VCC', 'power_in', 'R', 12.70, VIN),
    (4, 'VEE', 'power_in', 'R', 16.51, GND),
    (9, 'EP', 'passive', 'R', 20.32, GND),
)
DIRECT_PINS = tuple((n, pin, 'open_collector', side, y, 'INPUT_OK')
                    if n in (1, 7) else (n, pin, kind, side, y, net)
                    for n, pin, kind, side, y, net in COMPARATOR_PINS)
GATE_PINS = (
    (1, 'A', 'input', 'L', 3.81, HOT_OK),
    (2, 'B', 'input', 'L', 7.62, OPEN_OK),
    (4, 'Y', 'open_collector', 'R', 3.81, 'INPUT_OK'),
    (5, 'VCC', 'power_in', 'R', 8.89, VIN),
    (3, 'GND', 'power_in', 'R', 12.70, GND),
)


def device_symbol(name, pins, height, qualified=False):
    pin_nodes = []
    for num, pin, kind, side, y, _ in pins:
        x, angle = (-19.05, 0) if side == 'L' else (19.05, 180)
        pin_nodes.append(f'(pin {kind} line (at {x:g} {-y:g} {angle}) (length 2.54) '
                         f'(name "{pin}" (effects (font (size 1 1)))) '
                         f'(number "{num}" (effects (font (size .85 .85)))))')
    prefix = 'x61_hw:' if qualified else ''
    return (f'(symbol "{prefix}{name}" (pin_names (offset .60)) (in_bom yes) (on_board yes) '
            '(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1)))) '
            f'(property "Value" "{name}" (at 0 2.54 0) (effects (font (size 1 1)))) '
            f'(symbol "{name}_1_1" (rectangle (start -16.51 0) (end 16.51 {-height:g}) '
            f'(stroke (width .254) (type default)) (fill (type background))) {" ".join(pin_nodes)}))')


def connect_x(x, y, direction, net, name):
    offset = -6.35 if direction == 'L' else 6.35
    return (wire(x, y, x + offset, y, name + '-wire'),
            label(net, x + offset, y, 180 if direction == 'L' else 0, name + '-label'))


def place_device(ref, name, value, footprint, datasheet, height, x, y, pins, sheet_path):
    data = {'Manufacturer': 'Texas Instruments', 'MPN': value, 'HeightMax': height, 'Datasheet': datasheet}
    nodes = [symbol(ref, 'x61_hw:' + name, value, footprint, x, y,
                    (f'{x:g} {y-5.08:g} 0', f'{x:g} {y-2.54:g} 0'),
                    data, [pin[0] for pin in pins], sheet_path)]
    for number, _, _, side, offset, net in pins:
        nodes.extend(connect_x(x + (-19.05 if side == 'L' else 19.05), y+offset,
                               side, net, f'ntc-{ref}-{number}'))
    return nodes


def place_passive(ref, lib, value, footprint, x, y, fields, upper, lower, sheet_path):
    nodes = [symbol(ref, lib, value, footprint, x, y,
                    (f'{x+9:g} {y-1.27:g} 0', f'{x+9:g} {y+1.27:g} 0'),
                    fields, (1, 2), sheet_path)]
    for number, dy, net in ((1, -1, upper), (2, 1, lower)):
        name = f'ntc-{ref}-{number}'
        nodes.append(wire(x, y+dy*3.81, x, y+dy*8.89, name + '-wire'))
        nodes.append(label(net, x, y+dy*8.89, 90 if dy < 0 else 270, name + '-label'))
    return nodes


def replace_sensor(sheet, stdlib, direct):
    source = sheet.read_text(encoding='utf-8')
    match, = re.finditer(r'\(symbol\s+\(lib_id\s+"x61_hw:TMP302A_THERMAL_INHIBIT"', source)
    old = _expression(source, match.start())
    sheet_path = re.search(r'\(path "([^"]+)"', old)[1]
    # Discard only the six stubs belonging to the removed U42.
    count = 0
    for token in reversed(list(re.finditer(r'\((?:wire|global_label)\s', source))):
        expr = _expression(source, token.start())
        coord = re.search(r'\((?:xy|at) ([\d.]+) ([\d.]+)', expr)
        if coord and 63 <= float(coord[1]) <= 105 and 182 <= float(coord[2]) <= 196:
            source = source[:token.start()] + source[token.start() + len(expr):]
            count += 1
    assert count == 12
    source = source.replace(old, '', 1)
    marker = '(symbol "Thermistor_NTC"'
    stock = stdlib.read_text(encoding='utf-8')
    thermistor = _expression(stock, stock.index(marker)).replace(marker, '(symbol "Device:Thermistor_NTC"', 1)
    cached = _expression(source, source.index('(lib_symbols'))
    comparator = DIRECT_CMP if direct else CMP
    comparator_pins = DIRECT_PINS if direct else COMPARATOR_PINS
    new_symbols = device_symbol(comparator, comparator_pins, 24.13, True)
    if not direct:
        new_symbols += device_symbol(GATE, GATE_PINS, 16.51, True)
    source = source.replace(cached, cached[:-1] + thermistor + new_symbols + ')', 1)
    body = [note('THERMAL WINDOW / A3 ENGINEERING TRIAL', 20.32, 140.97, 'ntc-title')]
    body += place_device('U44', comparator, 'TLV9022DSGR' if direct else 'TLV7012DSGR', CMP_LAND,
                         DIRECT_DATASHEET if direct else CMP_DATASHEET,
                         '0.80', 224.79, 177.80, comparator_pins, sheet_path)
    if not direct:
        body += place_device('U45', GATE, 'SN74LVC1G09BDCKRQ1', 'Package_TO_SOT_SMD:SOT-353_SC-70-5',
                             GATE_DATASHEET, '1.10', 345.44, 177.80, GATE_PINS, sheet_path)
    body += place_passive('TH1', 'Device:Thermistor_NTC', '100k NTC 4250K', RESISTOR, 40.64, 185.42,
                          {'Manufacturer': 'Murata', 'MPN': 'NCU15WF104F6SRC',
                           'Datasheet': NTC_DATASHEET, 'HeightMax': '0.55'}, SENSE, GND, sheet_path)
    placements = [(92.71, 185.42), (92.71, 223.52), (40.64, 223.52),
                  (144.78, 223.52), (210.82, 223.52), (274.32, 223.52)]
    if direct:
        placements.append((332.74, 223.52))
    resistors = DIRECT_RESISTORS if direct else RESISTORS
    for (ref, value, mpn, hi, lo), (x, y) in zip(resistors, placements, strict=True):
        fields = {'Manufacturer': 'YAGEO', 'MPN': mpn, 'HeightMax': '0.40',
                  'Datasheet': 'https://yageogroup.com/component-documentation/download/specsheet/' + mpn}
        body += place_passive(ref, 'Device:R', value, RESISTOR, x, y, fields, hi, lo, sheet_path)
    common_cap = {'Manufacturer': 'Murata', 'MPN': BYPASS_MPN,
                  'HeightMax': '0.55', 'Datasheet': BYPASS_DATASHEET}
    if not direct:
        body += place_passive('C167', 'Device:C', '100n 10V X7R', CAP, 332.74, 223.52, common_cap, VIN, GND, sheet_path)
    body += place_passive('C168', 'Device:C', '1n 50V C0G 1%', CAP, 375.92, 223.52,
                          {'Manufacturer': 'Murata', 'MPN': 'GRM1555C1H102FA01D', 'HeightMax': '0.55',
                           'Datasheet': 'https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H102FA01D/2543860'},
                          SENSE, GND, sheet_path)
    for old_y, new_y in ((251.46, 259.08), (261.62, 264.16), (215.9, 247.65),
                         (226.06, 251.46), (236.22, 255.27)):
        source = source.replace(f'(at 20 {old_y:g} 0)', f'(at 20 {new_y:g} 0)', 1)
    if direct:
        fault_note = 'TH1 short or overtemperature: U44A sinks INPUT_OK. TH1 open: U44B sinks INPUT_OK.'
    else:
        fault_note = 'TH1 short or overtemperature: A low. TH1 open: B low. U45 sinks INPUT_OK for either fault.'
    source = source.replace('U42: local 60C inhibit, nominal 50C auto-restart. INPUT_OK also reports input undervoltage.',
                            fault_note)
    source = source.replace('No delay on fault path is intentionally added. CT delays apply only to recovery / turn-on qualification.',
                            'C168 filters the NTC input. CT delays qualify rail recovery and turn-on.')
    source = source.replace('U20 CT2 uses C147 + C166 (12.4 nF nominal).',
                            'U20 CT2 uses C147 (2.2 nF nominal), C166 DNP.')
    # Move the retained C151 drawing clear of the new resistors, preserving its connection coordinates as a group.
    for token in reversed(list(re.finditer(r'\((?:wire|global_label|symbol \(lib_id "Device:C"\))\s',source))):
        expr = _expression(source, token.start())
        coord = re.search(r'\((?:xy|at) ([\d.]+) ([\d.]+)', expr)
        if coord and 157 <= float(coord[1]) <= 163 and 179 <= float(coord[2]) <= 197:
            new = re.sub(r'(\((?:at|xy) )([\d.]+)( [\d.]+)', lambda m: f'{m[1]}{float(m[2])+6.35:g}{m[3]}',expr)
            source = source[:token.start()] + new + source[token.start()+len(expr):]
    sheet.write_text(source.rstrip()[:-1] + '\n' + '\n'.join(body) + '\n)\n', encoding='utf-8')
    trial_values(sheet, {'R116': ('39k 0.1%', 'RT0402BRD0739KL'),
                         'C151': ('100n 10V X7R', BYPASS_MPN)})
    source = sheet.read_text(encoding='utf-8')
    metadata = {
        'R116': ('YAGEO', 'https://www.digikey.com/en/products/detail/yageo/RT0402BRD0739KL/1069244'),
        'C151': ('Murata', BYPASS_DATASHEET),
    }
    for ref, (manufacturer, datasheet) in metadata.items():
        match, = re.finditer(r'\(symbol \(lib_id "Device:[RC]"\)(?:(?!\(symbol \(lib_id).){0,600}?'
                             rf'\(property "Reference" "{ref}"', source, re.S)
        original = _expression(source, match.start())
        fields = ''.join(f'(property "{key}" "{value}" (at 0 0 0) '
                         '(effects (font (size 1 1)) (hide yes)))'
                         for key, value in (('Manufacturer', manufacturer), ('Datasheet', datasheet)))
        source = source.replace(original, original[:-1] + fields + ')', 1)
    sheet.write_text(source, encoding='utf-8')


def change_timer(folder):
    analog = folder/'power_sense_analog.kicad_sch'
    trial_values(analog, {'C147': ('2.2n 50V C0G 2%', 'GRM1555C1H222GA01D')})
    source = analog.read_text(encoding='utf-8')
    for ref in ('C147', 'C166'):
        pattern = r'\(symbol \(lib_id "Device:C"\)(?:(?!\(symbol \(lib_id).){0,600}?\(property "Reference" "'+ref+'"'
        original = _expression(source,re.search(pattern,source,re.S).start())
        if ref == 'C166':
            edited = original.replace('(dnp no)', '(dnp yes)', 1)
        else:
            edited = re.sub(r'(\(property "Datasheet" ")[^"]*"',r'\g<1>https://www.digikey.com.au/en/products/detail/murata-electronics/GRM1555C1H222GA01D/16719162"',original,count=1)
        assert edited != original
        source=source.replace(original,edited,1)
    source=source.replace('C147 + C166: 12.4 nF for protected-input startup delay.',
                          'C147: 2.2 nF for the NTC inhibit trial. C166 is DNP.')
    analog.write_text(source, encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--kicad-symbols',type=Path,
                        default=Path('C:/Program Files/KiCad/9.0/share/kicad/symbols'))
    parser.add_argument('--direct-open-drain', action='store_true')
    args=parser.parse_args()
    output=args.output.resolve()
    assert output.is_relative_to(ROOT/'build'), 'Trial must stay under build/'
    output.mkdir(parents=True,exist_ok=True)
    for src in SOURCE.iterdir():
        if src.suffix in ('.kicad_sch','.kicad_sym','.kicad_pro','.kicad_dru') or src.name.endswith('-lib-table'):
            shutil.copyfile(src,output/src.name)
    shutil.copytree(SOURCE/'x61.pretty',output/'x61.pretty',dirs_exist_ok=True)
    replace_sensor(output/'power_sequence.kicad_sch', args.kicad_symbols/'Device.kicad_sym', args.direct_open_drain)
    change_timer(output)
    lib=output/'x61_hw.kicad_sym'
    original=lib.read_text(encoding='utf-8').rstrip()
    if args.direct_open_drain:
        symbols = device_symbol(DIRECT_CMP, DIRECT_PINS, 24.13)
    else:
        symbols = device_symbol(CMP, COMPARATOR_PINS, 24.13) + '\n' + device_symbol(GATE, GATE_PINS, 16.51)
    lib.write_text(original[:-1] + '\n' + symbols + '\n)\n', encoding='utf-8')


if __name__ == '__main__':
    main()
