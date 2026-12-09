"""Stage the independently powered thermal-rail window on the A3 LP5912 trial."""

import argparse
import json
import re
import shutil
import subprocess
from itertools import product
from pathlib import Path

from stage_a3_fast_thermal import label
from stage_card_core_monitor_candidate import ROOT
from stage_a3_lp5912_trial import SENSOR, VIN, pin_nets, validate_netlist
from stage_card_direct_monitor import note, substitute, symbol, uid, wire
from sync_card_metadata import _expression


MONITOR = 'TPS3700DSER'
TI = 'https://www.ti.com/lit/ds/symlink/tps3700.pdf'
LAND = 'Package_SON:WSON-6_1.5x1.5mm_P0.5mm'
LOW = 'THERMAL_UV_SENSE'
HIGH = 'THERMAL_OV_SENSE'
PINS = (
    (1, 'OUTB', 'open_collector', 1, 8.89, 'INPUT_OK'),
    (2, 'VDD', 'power_in', 1, 3.81, VIN),
    (3, 'INB-', 'input', -1, 8.89, HIGH),
    (4, 'INA+', 'input', -1, 3.81, LOW),
    (5, 'GND', 'power_in', -1, 13.97, 'GND'),
    (6, 'OUTA', 'open_collector', 1, 13.97, 'INPUT_OK'),
)
RESISTORS = (
    ('R168', 30900, 'RC0402FR-0730K9L'),
    ('R169', 1910, 'RC0402FR-071K91L'),
    ('R170', 8060, 'RC0402FR-078K06L'),
)
LOADED_RESISTORS = (
    ('R168', 1130, 'RC0402FR-071K13L'),
    ('R169', 69.8, 'RC0402FR-0769R8L'),
    ('R170', 294, 'RC0402FR-07294RL'),
)
EXPECTED = {
    **{('U46', str(n)): net for n, _, _, _, _, net in PINS},
    ('R168', '1'): SENSOR, ('R168', '2'): LOW, ('R169', '1'): LOW,
    ('R169', '2'): HIGH, ('R170', '1'): HIGH, ('R170', '2'): 'GND',
    ('C172', '1'): VIN, ('C172', '2'): 'GND',
}


def monitor_symbol(qualified=False):
    name = f'x61_hw:{MONITOR}' if qualified else MONITOR
    pins = ''.join(
        f'(pin {kind} line (at {16.51 * side:g} {-y:g} {0 if side < 0 else 180}) (length 2.54) '
        f'(name "{pin}" (effects (font (size 0.95 0.95)))) '
        f'(number "{num}" (effects (font (size 0.95 0.95)))))'
        for num, pin, kind, side, y, _ in PINS
    )
    return (
        f'(symbol "{name}" (pin_names (offset .5)) (in_bom yes) (on_board yes) '
        '(property "Reference" "U" (at 0 5.08 0) (effects (font (size 1 1)))) '
        f'(property "Value" "{MONITOR}" (at 0 2.54 0) (effects (font (size 1 1)))) '
        f'(property "Footprint" "{LAND}" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) '
        f'(symbol "{MONITOR}_1_1" (rectangle (start -13.97 0) (end 13.97 -17.78) '
        '(stroke (width .254) (type default)) (fill (type background))) '
        + pins + '))'
    )


def edit_sequence(path):
    source = path.read_text(encoding='utf-8')
    sheet = re.search(r'\(path "([^"]+)" \(reference "U42"\)', source)[1]
    cached = _expression(source, source.index('(lib_symbols'))
    source = substitute(source, cached, cached[:-1] + '\n' + monitor_symbol(True) + '\n)')
    x, y = 355.6, 48.26
    items = [
        note('Thermal supply window', 330.2, 33.02, 'thermal-window-heading'),
        symbol('U46', f'x61_hw:{MONITOR}', MONITOR, LAND, x, y,
               ('355.6 43.18 0', '355.6 45.72 0'),
               {'Manufacturer': 'Texas Instruments', 'MPN': MONITOR,
                'Datasheet': TI, 'HeightMax': '0.80'},
               [row[0] for row in PINS], sheet),
    ]

    def line(x1, y1, x2, y2, key):
        items.append(wire(x1, y1, x2, y2, 'thermal-window-' + key))

    def tag(net, tx, ty, angle, key):
        items.append(label(net, tx, ty, angle, 'thermal-window-' + key))

    def tie(tx, ty, key):
        items.append(f'(junction (at {tx:g} {ty:g}) (diameter 0) (color 0 0 0 0) '
                     f'(uuid "{uid("thermal-window-junction-" + key)}"))')

    # Independent VDD comes from the protected input, before U45.
    line(372.11, 52.07, 381, 52.07, 'vdd')
    tag(VIN, 381, 52.07, 0, 'vdd-label')
    line(339.09, 62.23, 328.93, 62.23, 'ic-ground')
    tag('GND', 328.93, 62.23, 180, 'ic-ground-label')

    # The comparator outputs share the system's open-drain permit.
    line(372.11, 57.15, 378.46, 57.15, 'ov-out')
    line(372.11, 62.23, 378.46, 62.23, 'uv-out')
    line(378.46, 57.15, 378.46, 62.23, 'output-link')
    line(378.46, 62.23, 381, 62.23, 'output-label-wire')
    tie(378.46, 62.23, 'output')
    tag('INPUT_OK', 381, 62.23, 0, 'output-label')

    # Draw the divider as a single current path, with short labeled tap wires.
    rx = 312.42
    for (ref, ohms, mpn), ry in zip(RESISTORS, (46.99, 57.15, 67.31)):
        items.append(symbol(ref, 'Device:R', f'{ohms / 1000:g}k 1%', 'Resistor_SMD:R_0402_1005Metric', rx, ry,
                            (f'{rx + 5.08:g} {ry - 1.27:g} 0', f'{rx + 5.08:g} {ry + 1.27:g} 0'),
                            {'Manufacturer': 'Yageo', 'MPN': mpn, 'HeightMax': '0.45'},
                            ('1', '2'), sheet))
    line(rx, 38.1, rx, 43.18, 'divider-source')
    tag(SENSOR, rx, 38.1, 90, 'divider-source-label')
    line(rx, 50.8, rx, 52.07, 'upper-divider')
    line(rx, 52.07, rx, 53.34, 'middle-divider-top')
    line(rx, 60.96, rx, 62.23, 'middle-divider-bottom')
    line(rx, 62.23, rx, 63.5, 'lower-divider')
    line(rx, 71.12, rx, 73.66, 'divider-ground')
    tag('GND', rx, 73.66, 0, 'divider-ground-label')
    for tap_y, ic_y, net in ((52.07, 52.07, LOW), (62.23, 57.15, HIGH)):
        line(rx, tap_y, 308.61, tap_y, net + '-tap')
        tie(rx, tap_y, net)
        tag(net, 308.61, tap_y, 180, net + '-tap-label')
        line(339.09, ic_y, 336.55, ic_y, net + '-input')
        tag(net, 336.55, ic_y, 180, net + '-input-label')

    cx, cy = 393.7, 74.93
    items.append(symbol('C172', 'Device:C', '100n 10V X7R', 'Capacitor_SMD:C_0402_1005Metric', cx, cy,
                        ('400.05 73.66 0', '400.05 76.2 0'),
                        {'Manufacturer': 'KEMET', 'MPN': 'C0402C104K8RACTU', 'HeightMax': '0.55'},
                        ('1', '2'), sheet))
    line(cx, 71.12, cx, 68.58, 'bypass-supply')
    tag(VIN, cx, 68.58, 90, 'bypass-supply-label')
    line(cx, 78.74, cx, 81.28, 'bypass-ground')
    tag('GND', cx, 81.28, 270, 'bypass-ground-label')
    items.append(note('U46 blocks INPUT_OK if the sensor supply is lost or rises out of range.',
                      310, 83.82, 'thermal-window-purpose'))
    items.append(note('Route R168 separately to the sensor supply at U42.5 / C151.1.',
                      310, 88.9, 'thermal-window-pickup'))
    # Leave a clear gap between the enable chain and the divider ground label.
    source = source.replace('(xy 276.86 77.47) (xy 299.72 77.47)',
                            '(xy 276.86 77.47) (xy 292.10 77.47)')
    source = source.replace('(at 299.72 77.47 0)', '(at 292.10 77.47 0)')
    path.write_text(source.rstrip()[:-1] + '\n' + '\n'.join(items) + '\n)\n', encoding='utf-8')


def thresholds(resistors=RESISTORS):
    # Initial tolerance and 65 K at 100 ppm/K, added conservatively.
    # The INA+/INB- input-current allowances use the table's endpoint limits.
    tolerance = 0.0165
    corners = {key: [] for key in ('uv_fall', 'uv_rise', 'ov_rise', 'ov_fall_conservative')}
    for factors in product((1 - tolerance, 1 + tolerance), repeat=3):
        top, mid, low = [ohms * f for (_, ohms, _), f in zip(resistors, factors)]
        total = top + mid + low
        for input_a, input_b in product((-1, 1), repeat=2):
            ia, ib = input_a * 25e-9, input_b * 15e-9
            drop_a = (ia * top * (mid + low) + ib * top * low) / total
            drop_b = (ia * top * low + ib * (top + mid) * low) / total
            for key, limits, tap, drop in (
                ('uv_fall', (.387, .400), mid + low, drop_a),
                ('uv_rise', (.396, .404), mid + low, drop_a),
                ('ov_rise', (.396, .404), low, drop_b),
                ('ov_fall_conservative', (.384, .404), low, drop_b),
            ):
                corners[key].extend((level + drop) * total / tap for level in limits)
    results = {key: [round(min(values), 6), round(max(values), 6)] for key, values in corners.items()}
    assert results['uv_fall'][0] > 1.4 and results['uv_rise'][1] < 1.746
    assert results['ov_fall_conservative'][0] > 1.854 and results['ov_rise'][1] < 3.6
    report = {
        'device': MONITOR,
        'resistance_ohms': {ref: ohms for ref, ohms, _ in resistors},
        'datasheet': TI,
        'resistor_relative_error_model': tolerance,
        'bias_current_allowance_amps': {'INA+': 25e-9, 'INB-': 15e-9},
        'thermal_rail_thresholds_v': results,
        'input_ok_low_limiting_v': 0.4,
        'window_open_drain_max_v': 0.25,
        'window_ready_after_power_valid_max_ms': 0.45,
        'review_limitations': [
            'DC corners. Bias-current allowances use the datasheet test points.',
            'Overvoltage comparator inhibits FPGA power. It does not clamp the sensor rail.',
            'Ripple, faults, power ramps and PCIe need physical capture.',
        ],
    }
    if resistors == LOADED_RESISTORS:
        # Allow 1 ohm in the complete divider path. This includes both remote
        # signal legs, the ground return and contacts, beyond the two modeled
        # inner traces (approximately 0.14 ohm total at 20 C and 35 um).
        vin_max, series_ohm = 3.597, 1.
        total = sum(ohms for _, ohms, _ in resistors)
        minimum = 1.746 / (total * (1 + tolerance) + series_ohm) - 40e-9
        maximum = 1.854 / (total * (1 - tolerance)) + 40e-9
        assert minimum > .001
        # Budget up to the maximum healthy divider current times path R.
        drop = maximum * series_ohm
        assert 1.746 - drop > results['uv_rise'][1]
        assert 1.854 + drop < results['ov_fall_conservative'][0]
        report['lp5912_load'] = {
            'guaranteed_output_limits_v_at_vin_2p3_to_6p5': [1.746, 1.854],
            'minimum_datasheet_current_mA': 1.,
            'divider_only_current_mA': [round(1000 * minimum, 6), round(1000 * maximum, 6)],
            'divider_path_resistance_budget_ohm': series_ohm,
            'divider_path_drop_budget_mV': round(1000 * drop, 6),
            'uv_release_margin_after_path_drop_mV': round(1000 * (1.746 - drop - results['uv_rise'][1]), 6),
            'ov_release_margin_after_path_drop_mV': round(
                1000 * (results['ov_fall_conservative'][0] - 1.854 - drop), 6),
            'divider_only_input_power_ceiling_mW_at_3p597_v': round(1000 * maximum * vin_max, 6),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Routed LP5912 review project folder')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cli', required=True, type=Path)
    args = parser.parse_args()
    project = args.output.resolve()
    if not project.is_relative_to(ROOT / 'build'):
        parser.error('Stage the window review under build/.')
    if project.exists():
        parser.error('Use a new output directory for the window review.')
    project.mkdir(parents=True)
    for path in args.source.iterdir():
        if path.suffix in ('.kicad_sch', '.kicad_sym', '.kicad_pro', '.kicad_dru', '.kicad_pcb') or path.name.endswith('-lib-table'):
            shutil.copyfile(path, project / path.name)
    shutil.copytree(args.source / 'x61.pretty', project / 'x61.pretty')
    edit_sequence(project / 'power_sequence.kicad_sch')
    lib = project / 'x61_hw.kicad_sym'
    lib.write_text(lib.read_text(encoding='utf-8').rstrip()[:-1] + '\n' + monitor_symbol() + '\n)\n', encoding='utf-8')

    # Export an authoritative before/after netlist from the two hierarchies.
    before_xml, after_xml = (project.parent / f'thermal-window-{kind}.xml' for kind in ('baseline', 'trial'))
    for directory, dest in ((args.source, before_xml), (project, after_xml)):
        subprocess.run([args.cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o',
                        dest, directory / 'x61_accel.kicad_sch'], check=True)
    validate_netlist(before_xml)
    before, after = map(pin_nets, (before_xml, after_xml))
    assert before == {pin: after[pin] for pin in before}
    assert {pin: net for pin, net in after.items() if pin not in before} == EXPECTED
    report = thresholds()
    report['retained_pin_memberships'] = len(before)
    report['new_pin_memberships'] = {'.'.join(pin): net for pin, net in sorted(EXPECTED.items())}
    (project.parent / 'thermal-window-corners.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    sch = project / 'x61_accel.kicad_sch'
    subprocess.run([args.cli, 'sch', 'erc', '--exit-code-violations', '--format', 'json',
                    '-o', project.parent / 'thermal-window-erc.json', sch], check=True)
    subprocess.run([args.cli, 'sch', 'export', 'pdf', '--pages', '16',
                    '-o', project.parent / 'A3-thermal-window-sheet16.pdf', sch], check=True)


if __name__ == '__main__':
    main()
