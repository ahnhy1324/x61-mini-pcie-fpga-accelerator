"""Stage and validate the A3 independent temperature-sensor supply."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess

from stage_a3_thermal_rail import EXISTING, SENSOR, SOURCE, VIN, connect, pin_nets
from stage_card_core_monitor_candidate import ROOT
from stage_card_direct_monitor import note, substitute, symbol
from sync_card_metadata import _expression


REGULATOR = 'LP5912Q1.8DRVRQ1'
LAND = 'TI_DRV0006A_WSON-6-1EP_2x2mm_P0.65mm'
STOCK_LAND = 'WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm'
CAP_COMPACT = 'C_0402_1005Metric_NoSideSilk'
TI = 'https://www.ti.com/lit/ds/symlink/lp5912-q1.pdf'
PINS = (
    (6, 'IN', 'power_in', -1, 3.81, VIN),
    (4, 'EN', 'input', -1, 8.89, VIN),
    (1, 'OUT', 'power_out', 1, 3.81, SENSOR),
    (3, 'PG', 'open_collector', 1, 8.89, 'INPUT_OK'),
    (2, 'NC', 'passive', -1, 17.78, 'GND'),
    (5, 'GND', 'power_in', 1, 17.78, 'GND'),
    (7, 'EP', 'passive', 1, 22.86, 'GND'),
)
EXPECTED = {
    **dict.fromkeys(EXISTING, SENSOR),
    **{('U45', str(pin)): net for pin, _, _, _, _, net in PINS},
    ('C170', '1'): VIN, ('C170', '2'): 'GND',
    ('C171', '1'): SENSOR, ('C171', '2'): 'GND',
}


def library_symbol(qualified=False):
    lib_id = f'x61_hw:{REGULATOR}' if qualified else REGULATOR
    pins = []
    for num, name, kind, side, y, _ in PINS:
        pins.append(f'(pin {kind} line (at {16.51*side:g} {-y:g} {0 if side < 0 else 180}) (length 2.54) '
                    f'(name "{name}" (effects (font (size 1 1)))) '
                    f'(number "{num}" (effects (font (size 1 1)))))')
    return (f'(symbol "{lib_id}" (pin_names (offset .5)) (in_bom yes) (on_board yes) '
            '(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1)))) '
            f'(property "Value" "{REGULATOR}" (at 0 2.54 0) (effects (font (size 1 1)))) '
            f'(property "Footprint" "x61:{LAND}" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) '
            f'(symbol "{REGULATOR}_1_1" (rectangle (start -13.97 0) (end 13.97 -25.4) '
            '(stroke (width .254) (type default)) (fill (type background))) '
            + ' '.join(pins) + '))')


def edit_sequence(path):
    source = path.read_text(encoding='utf-8')
    for x, y in ((62.23, 127), (62.23, 132.08), (62.23, 137.16), (139.7, 124.46), (163.83, 180.34)):
        old = re.search(rf'\(global_label "{VIN}" \(shape \w+\) \(at {x:g} {y:g} ', source)[0]
        source = substitute(source, old, old.replace(VIN, SENSOR))
    source = substitute(source, '(at 198.12 190.5 0)', '(at 211.455 161.29 0)')
    # Move the three existing default-low branches together, preserving connectivity.
    for match in reversed(list(re.finditer(r'\((?:symbol\s+\(lib_id|wire\s|global_label\s|text\s)', source))):
        obj = _expression(source, match.start())
        anchors = re.findall(r'\((?:at|xy) ([\d.]+) ([\d.]+)', obj)
        if not anchors or not all(198 <= float(x) <= 365 and 189 <= float(y) <= 219 for x, y in anchors):
            continue
        shifted = re.sub(r'(\((?:at|xy) [\d.]+ )([\d.]+)',
                         lambda m: f'{m[1]}{float(m[2])-31.75:g}', obj)
        source = source[:match.start()] + shifted + source[match.start()+len(obj):]
    sheet_path = re.search(r'\(path "([^"]+)" \(reference "U42"\)', source)[1]
    cached = _expression(source, source.index('(lib_symbols'))
    source = substitute(source, cached, cached[:-1] + '\n' + library_symbol(True) + '\n)')
    x, y = 261.62, 205.74
    body = [note('Independent thermal-sensor supply', 207.01, 194.31, 'thermal-rail-heading'),
            symbol('U45', f'x61_hw:{REGULATOR}', REGULATOR, f'x61:{LAND}', x, y,
                   ('261.62 200.66 0', '261.62 203.2 0'),
                   {'Manufacturer': 'Texas Instruments', 'MPN': REGULATOR, 'Datasheet': TI, 'HeightMax': '0.80'},
                   [row[0] for row in PINS], sheet_path)]
    for pin, _, _, side, dy, net in PINS:
        body.extend(connect(x + side * 16.51, y + dy, x + side * 22.86, y + dy,
                            net, f'thermal-rail-U45-{pin}'))
    for ref, px, vnet in (('C170', 320.04, VIN), ('C171', 358.14, SENSOR)):
        body.append(symbol(ref, 'Device:C', '10u 10V X5R', ('Capacitor_SMD:C_0402_1005Metric' if ref == 'C170' else f'x61:{CAP_COMPACT}'),
                           px, 220.98,
                           (f'{px+6.35:g} 219.71 0', f'{px+10.16:g} 222.25 0'),
                           {'Manufacturer': 'Murata', 'MPN': 'GRM155R61A106ME21D', 'HeightMax': '0.65',
                            'Datasheet': 'https://xonstorage.z8.web.core.windows.net/pdf/murata_grm155r61a106me21d_apr22_xonlink.pdf'},
                           ('1', '2'), sheet_path))
        body.extend(connect(px, 217.17, px, 210.82, vnet, 'thermal-rail-' + ref + '-1'))
        body.extend(connect(px, 224.79, px, 231.14, 'GND', 'thermal-rail-' + ref + '-2'))
    body.extend((note('U45 integrates reverse-current blocking.',
                      311.15, 237.49, 'thermal-rail-reverse-note'),
                 note('Open-drain PG shares INPUT_OK with U20 and U44.',
                      223.52, 238.76, 'thermal-rail-pg-note'),
                 note('R167 provides an open-output fault pull-up from THERMAL_1V8.',
                      223.52, 243.84, 'thermal-rail-fault-note')))
    path.write_text(source.rstrip()[:-1] + '\n' + '\n'.join(body) + '\n)\n', encoding='utf-8')


def write_footprint(project, stock_footprints):
    stock = stock_footprints / 'Package_SON.pretty' / (STOCK_LAND + '.kicad_mod')
    data = stock.read_text(encoding='utf-8')
    data = substitute(data, f'(footprint "{STOCK_LAND}"', f'(footprint "{LAND}"')
    # DRV0006A copper dimensions with 82% split stencil coverage.
    assert data.count('(size 0.375 0.4)') == 6
    data = data.replace('(size 0.375 0.4)', '(size 0.45 0.3)').replace('0.8875', '0.975')
    data = data.replace('(size 0.81 0.64)', '(size 0.94 0.70)')
    data = data.replace('(roundrect_rratio 0.25)', '(roundrect_rratio 0.1666667)')
    data = re.sub(r'\(descr "[^"]*"\)',
                  f'(descr "TI DRV0006A fixed LDO, land and stencil per {TI}")', data, count=1)
    (project / 'x61.pretty' / (LAND + '.kicad_mod')).write_text(data, encoding='utf-8')


def validate_netlist(path):
    connected = pin_nets(path)
    assert all(connected.get(pin) == net for pin, net in EXPECTED.items()), {
        pin: (connected.get(pin), net) for pin, net in EXPECTED.items() if connected.get(pin) != net
    }
    assert {pin for pin, net in connected.items() if net == SENSOR} == {
        pin for pin, net in EXPECTED.items() if net == SENSOR
    }
    assert {pin for pin, net in connected.items() if net == 'THERMAL_FAULT_H'} == {
        ('U42', '3'), ('U44', '3'), ('R167', '2')
    }
    assert {('U20', '16'), ('U44', '4'), ('U45', '3'), ('U4', '1'), ('TP35', '1')} <= {
        pin for pin, net in connected.items() if net == 'INPUT_OK'
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--cli', required=True, type=Path)
    args = parser.parse_args()
    project = args.output.resolve()
    assert project.is_relative_to(ROOT / 'build'), 'Stage under build/'
    project.mkdir(parents=True, exist_ok=True)
    for path in SOURCE.iterdir():
        if path.suffix in ('.kicad_sch', '.kicad_sym', '.kicad_pro', '.kicad_dru') or path.name.endswith('-lib-table'):
            shutil.copyfile(path, project / path.name)
    shutil.copytree(SOURCE / 'x61.pretty', project / 'x61.pretty', dirs_exist_ok=True)
    share = args.cli.resolve().parent.parent / 'share/kicad'
    edit_sequence(project / 'power_sequence.kicad_sch')
    lib = project / 'x61_hw.kicad_sym'
    lib.write_text(lib.read_text(encoding='utf-8').rstrip()[:-1] + '\n' + library_symbol() + '\n)\n', encoding='utf-8')
    write_footprint(project, share / 'footprints')
    cap_stock = share / 'footprints/Capacitor_SMD.pretty/C_0402_1005Metric.kicad_mod'
    cap = substitute(cap_stock.read_text(encoding='utf-8'),
                     '(footprint "C_0402_1005Metric"', f'(footprint "{CAP_COMPACT}"')
    for match in reversed(list(re.finditer(r'\(fp_line\s', cap))):
        line = _expression(cap, match.start())
        if '(layer "F.SilkS")' in line:
            cap = cap[:match.start()] + cap[match.start()+len(line):]
    (project / 'x61.pretty' / (CAP_COMPACT+'.kicad_mod')).write_text(cap, encoding='utf-8')
    # Prevent a separately staged KiCad hierarchy from showing the live-board status.
    pro = project / 'x61_accel.kicad_pro'
    pro.write_text(substitute(pro.read_text(encoding='utf-8'),
                              'A3_ROUTED_REVIEW_ONLY', 'A3_THERMAL_RAIL_LP5912_TRIAL'),
                   encoding='utf-8')
    sch = project / 'x61_accel.kicad_sch'
    report = project.parent / 'sensor-rail-erc.json'
    netlist = project.parent / 'sensor-rail.xml'
    subprocess.run([args.cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', netlist, sch], check=True)
    validate_netlist(netlist)
    baseline = project.parent / 'sensor-rail-baseline.xml'
    subprocess.run([args.cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o',
                    baseline, SOURCE / sch.name], check=True)
    before, after = map(pin_nets, (baseline, netlist))
    assert set(before) <= set(after)
    assert {pin for pin in before if before[pin] != after[pin]} == EXISTING
    assert set(after) - set(before) == set(EXPECTED) - EXISTING
    subprocess.run([args.cli, 'sch', 'erc', '--exit-code-violations', '--format', 'json', '-o', report, sch], check=True)
    subprocess.run([args.cli, 'sch', 'export', 'pdf', '--pages', '16', '-o',
                    project.parent / 'A3-LP5912-sheet16.pdf', sch], check=True)


if __name__ == '__main__':
    main()
