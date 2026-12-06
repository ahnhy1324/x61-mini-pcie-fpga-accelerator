"""Stage the fast thermal-inhibit candidate from the current A3 KiCad hierarchy."""

import argparse
import re
import shutil
from pathlib import Path

from stage_card_core_monitor_candidate import trial_values
from stage_card_direct_monitor import note, symbol, uid, wire
from sync_card_metadata import _expression


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'hardware/x61_accel_a3'
MPN = 'LM57BISDX-10/NOPB'
SYMBOL = 'LM57_NGR0008B_THERMAL_INHIBIT'
LAND = 'x61:TI_NGR0008B_WSON-8-1EP_2.5x2.5mm'
TI = 'https://www.ti.com/lit/ds/symlink/lm57.pdf'
THERMAL_PINS = (
    (1, 'GND', 'power_in', 'L', 'GND'),
    (2, 'SENSE1', 'passive', 'L', 'THERMAL_SET_1'),
    (3, 'SENSE2', 'passive', 'L', 'THERMAL_SET_2'),
    (4, 'VDD', 'power_in', 'L', 'VIN_PROTECTED'),
    (5, 'TRIP_TEST', 'input', 'R', 'GND'),
    (6, 'TOVER_N', 'open_collector', 'R', 'INPUT_OK'),
    (7, 'TOVER', 'output', 'R', None),
    (8, 'VTEMP', 'output', 'R', None),
    (9, 'EP', 'passive', 'L', 'GND'),
)


def library(qualified=False):
    pins = []
    for index, (number, name, kind, side, _) in enumerate(THERMAL_PINS):
        x, angle = (-16.51, 0) if side == 'L' else (16.51, 180)
        y = -3.81 * (index % 4 + 1 if number != 9 else 5)
        pins.append(f'(pin {kind} line (at {x} {y:g} {angle}) (length 2.54) '
                    f'(name "{name}" (effects (font (size .9 .9)))) '
                    f'(number "{number}" (effects (font (size .9 .9)))))')
    lib_id = 'x61_hw:' + SYMBOL if qualified else SYMBOL
    return (f'(symbol "{lib_id}" (in_bom yes) (on_board yes) (pin_names (offset .5)) '
            '(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1)))) '
            f'(property "Value" "{SYMBOL}" (at 0 2.54 0) (effects (font (size 1 1)))) '
            f'(property "Footprint" "{LAND}" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) '
            f'(symbol "{SYMBOL}_1_1" (rectangle (start -13.97 0) (end 13.97 -21.59) '
            '(stroke (width .254) (type default)) (fill (type background))) '
            + ' '.join(pins) + '))')


def label(net, x, y, angle, key):
    align = 'right' if angle in (180, 270) else 'left'
    return (f'(global_label "{net}" (shape passive) (at {x:g} {y:g} {angle}) '
            f'(effects (font (size .85 .85)) (justify {align})) (uuid "{uid(key)}"))')


def edit_sequence(path):
    source = path.read_text(encoding='utf-8')
    old_symbol, = re.finditer(r'\(symbol\s+\(lib_id\s+"x61_hw:TMP302A_THERMAL_INHIBIT"', source)
    old = _expression(source, old_symbol.start())
    sheet_path = re.search(r'\(path "([^"]+)"', old)[1]
    removed = 0
    for node in reversed(list(re.finditer(r'\((?:wire|global_label)\s', source))):
        expr = _expression(source, node.start())
        coord = re.search(r'\((?:xy|at) ([\d.]+) ([\d.]+)', expr)
        if coord and 63 <= float(coord[1]) <= 105 and 182 <= float(coord[2]) <= 196:
            source = source[:node.start()] + source[node.start() + len(expr):]
            removed += 1
    assert removed == 12 and source.count(old) == 1
    source = source.replace(old, '', 1)
    cached = _expression(source, source.index('(lib_symbols'))
    source = source.replace(cached, cached[:-1] + library(True) + ')', 1)

    x, y = 83.82, 180.34
    body = [symbol('U42', 'x61_hw:' + SYMBOL, MPN, LAND, x, y, ('83.82 172.72 0', '83.82 175.26 0'),
                   {'Manufacturer': 'Texas Instruments', 'MPN': MPN, 'Datasheet': TI, 'HeightMax': '0.80'},
                   [row[0] for row in THERMAL_PINS], sheet_path)]
    for index, (number, _, _, side, net) in enumerate(THERMAL_PINS):
        px = x - 16.51 if side == 'L' else x + 16.51
        py = y + 3.81 * (index % 4 + 1 if number != 9 else 5)
        key = f'fast-thermal-U42-{number}'
        if net is None:
            body.append(f'(no_connect (at {px:g} {py:g}) (uuid "{uid(key)}"))')
            continue
        stop, angle = (px - 5.08, 180) if side == 'L' else (px + 5.08, 0)
        body.extend((wire(px, py, stop, py, key+'-wire'), label(net, stop, py, angle, key+'-label')))
    for index, (ref, value, mpn, net) in enumerate((
        ('R167', '226k 1%', 'RC0402FR-07226KL', 'THERMAL_SET_1'),
        ('R168', '499k 1%', 'RC0402FR-07499KL', 'THERMAL_SET_2'),
    )):
        px, py = 218.44 + index * 55.88, 224.79
        body.append(symbol(ref, 'Device:R', value, 'Resistor_SMD:R_0402_1005Metric', px, py,
                           (f'{px+7.62:g} {py-1.27:g} 0', f'{px+7.62:g} {py+1.27:g} 0'),
                           {'Manufacturer': 'YAGEO', 'MPN': mpn, 'HeightMax': '0.40'}, (1, 2), sheet_path))
        for pin, end_net, dy, angle in ((1, net, -1, 90), (2, 'GND', 1, 270)):
            key = f'fast-thermal-{ref}-{pin}'
            body.extend((wire(px, py+dy*3.81, px, py+dy*8.89, key+'-wire'),
                         label(end_net, px, py+dy*8.89, angle, key+'-label')))
    body.append(note('U42 shares the INPUT_OK open-drain inhibit with the U20 input-voltage supervisor.',
                     20.32, 245.11, 'fast-thermal-note'))
    source = source.replace('U42: local 60C inhibit, nominal 50C auto-restart. INPUT_OK also reports input undervoltage.',
                            'U42: local 60.27 C nominal inhibit and 10 C nominal hysteresis. Sensor valid within 2.9 ms.')
    source = source.replace('C147 + C166 (12.4 nF nominal)', 'C147 (2.2 nF nominal), C166 DNP')
    path.write_text(source.rstrip()[:-1] + '\n' + '\n'.join(body) + '\n)\n', encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / 'build'), 'Stage candidate under build/'
    output.mkdir(parents=True, exist_ok=True)
    for source in SOURCE.iterdir():
        if source.suffix in ('.kicad_sch', '.kicad_sym', '.kicad_pro', '.kicad_dru') or source.name.endswith('-lib-table'):
            shutil.copyfile(source, output / source.name)
    shutil.copytree(SOURCE / 'x61.pretty', output / 'x61.pretty', dirs_exist_ok=True)
    trial_land = ROOT / 'hardware/a3_fast_thermal/x61.pretty'
    shutil.copytree(trial_land, output / 'x61.pretty', dirs_exist_ok=True)
    edit_sequence(output / 'power_sequence.kicad_sch')
    analog = output / 'power_sense_analog.kicad_sch'
    trial_values(analog, {'C147': ('2.2n 50V C0G 2%', 'GRM1555C1H222GA01D')})
    source = analog.read_text(encoding='utf-8')
    for ref, fields in (('C147', {'Datasheet': 'https://www.digikey.com.au/en/products/detail/murata-electronics/GRM1555C1H222GA01D/16719162'}),
                        ('C166', {})):
        pattern = r'\(symbol \(lib_id "Device:C"\)(?:(?!\(symbol \(lib_id).){0,600}?\(property "Reference" "' + ref + r'"'
        original = _expression(source, re.search(pattern, source, re.S).start())
        changed = original.replace('(dnp no)', '(dnp yes)', 1) if ref == 'C166' else original
        for key, value in fields.items():
            changed = re.sub(r'(\(property "' + key + r'" ")[^"]*"', r'\g<1>' + value + '"', changed, count=1)
        assert original != changed
        source = source.replace(original, changed, 1)
    source = source.replace('C147 + C166: 12.4 nF for protected-input startup delay.',
                            'C147: 2.2 nF for fast thermal inhibit. C166 is DNP.')
    analog.write_text(source, encoding='utf-8', newline='\n')
    lib = output / 'x61_hw.kicad_sym'
    text = lib.read_text(encoding='utf-8').rstrip()
    lib.write_text(text[:-1] + '\n' + library() + '\n)\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
