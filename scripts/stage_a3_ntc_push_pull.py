"""Build and verify the A3 push-pull NTC thermal window schematic trial."""
import argparse
from itertools import product
import json
from math import exp, log
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from stage_a3_fast_thermal import ROOT, label
from stage_a3_ntc_trial import (CAP, CMP_LAND as STOCK_CMP_LAND, COMPARATOR_PINS, GND, HOT_OK, HOT_REF,
                                NTC_DATASHEET, RESISTOR, SENSE, VIN,
                                device_symbol, place_device, place_passive)
from stage_card_direct_monitor import note, strip_cell, substitute, uid, wire
from sync_card_metadata import _expression

BASE = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
TI = 'https://www.ti.com/lit/ds/symlink/'
CMP = 'TLV1812DSGR'
CMP_LAND = 'x61:TI_DSG0008A_TLV1812'
MON = 'TPS3897ADRYR'
COLD_REF = 'THERM_COLD_REF'
COLD_OK = 'THERM_WARM'
THERMISTOR = 'NCU15WF104F6SRC'
FILTER_MPN = 'GRM1555C1H331FA01D'
FILTER_DATA = 'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM1555C1H331FA01-01.pdf'
C_U44 = 'CT_THERMAL_OK'
CMP_PINS = tuple((n, name, kind, side, y, {5: COLD_REF, 7: COLD_OK}.get(n, net))
                 for n, name, kind, side, y, net in COMPARATOR_PINS)
RESISTORS = {
    'R167': ('180k', 'RT0402BRD07180KL', 180e3, VIN, SENSE),
    'R172': ('464k', 'ERJ-2RKF4643X', 464e3, HOT_OK, SENSE),
    'R173': ('57.6k', 'RT0402BRD0757K6L', 57.6e3, VIN, HOT_REF),
    'R174': ('10k', 'RT0402BRD0710KL', 10e3, HOT_REF, GND),
    'R175': ('20k', 'RT0402BRD0720KL', 20e3, VIN, COLD_REF),
    'R176': ('174k', 'RT0402BRD07174KL', 174e3, COLD_REF, GND),
    'R177': ('237k', 'RT0402BRD07237KL', 237e3, COLD_OK, COLD_REF),
    'R178': ('10k', 'RC0402FR-0710KL', 10e3, HOT_OK, GND),
    'R179': ('10k', 'RC0402FR-0710KL', 10e3, COLD_OK, GND),
}


def edit_schematic(folder, stock_symbols):
    sheet = folder / 'power_sequence.kicad_sch'
    source = sheet.read_text(encoding='utf-8')
    old_u44 = _expression(source, source.index('(symbol (lib_id "x61_hw:TPS3898ADRYR"'))
    sheet_path = re.search(r'\(path "([^"]+)"', old_u44)[1]
    # Keep the KIID and layout position for the pin-compatible monitor.
    new_u44 = old_u44.replace('TPS3898ADRYR', MON).replace('tps3898.pdf', 'tps3897.pdf')
    source = substitute(source, old_u44, new_u44)
    source = strip_cell(source, (47, 120, 120, 138), 13)
    source = strip_cell(source, (155, 180, 172, 199), 5)
    source = substitute(source, '(xy 147.32 151.13) (xy 118.11 151.13)',
                        '(xy 147.32 151.13) (xy 142.24 151.13)')
    relay = _expression(source, source.index('(wire (pts (xy 118.11 151.13) (xy 118.11 127)'))
    source = substitute(source, relay, '')
    source = substitute(source, '(global_label "GND" (shape passive) (at 142.24 156.21',
                        f'(global_label "{COLD_OK}" (shape passive) (at 142.24 156.21')
    source = substitute(source, 'U42 holds OUT high through its first temperature conversion.',
                        'TH1: see sheet 18. U44 releases INPUT_OK only when both comparator outputs are high.')
    source = substitute(source, 'Board sensor thresholds: 60 C trip, 50 C recovery. Cold window: -20 C / -10 C.',
                        'R178 and R179 hold the U44 inputs low if a comparator output opens.')
    source = substitute(source, 'CT open. U44 sinks INPUT_OK if SENSE exceeds 0.5 V.',
                        'C171 delays thermal permission through sensor settling at power-up and recovery.')
    no_connect = _expression(source, source.index('(no_connect (at 180.34 161.29)'))
    source = substitute(source, no_connect, '')
    old_bypass = _expression(source, source.index('(symbol (lib_id "Device:C") (at 134.62 133.35'))
    source = strip_cell(source, (134.5, 123, 141, 143), 7)
    old_lib_marker = '(symbol "x61_hw:TPS3898ADRYR"'
    old_lib = _expression(source, source.index(old_lib_marker))
    new_lib = (old_lib.replace('TPS3898ADRYR', MON).replace('EN_N', 'EN')
               .replace('OUT_N', 'OUT').replace('tps3898.pdf', 'tps3897.pdf'))
    source = substitute(source, old_lib, new_lib)
    sensor_symbol = _expression(source, source.index('(symbol "x61_hw:TMP303CDRLR"'))
    source = source.replace(sensor_symbol, '', 1)
    # Reposition the two local input pull-downs on the enable-chain sheet.
    nodes = [label(HOT_OK, 142.24, 151.13, 180, 'thermal-hot-ok-U44'),
             wire(180.34, 161.29, 185.42, 161.29, 'U44-ct'),
             label(C_U44, 185.42, 161.29, 0, 'U44-ct-net')]
    for ref, x in (('R178', 44.45), ('R179', 92.71)):
        value, mpn, _, high, low = RESISTORS[ref]
        nodes += place_passive(ref, 'Device:R', value + ' 1%', RESISTOR, x, 128.27,
                               resistor_fields(mpn), high, low, sheet_path)
    nodes += place_passive('C171', 'Device:C', '330p 50V C0G 1%', CAP, 177.80, 190.50,
                           {'Manufacturer': 'Murata', 'MPN': FILTER_MPN, 'HeightMax': '0.55',
                            'Datasheet': FILTER_DATA}, C_U44, GND, sheet_path)
    sheet.write_text(source.rstrip()[:-1] + '\n'.join(nodes) + '\n)\n', encoding='utf-8')

    root = folder / 'x61_accel.kicad_sch'
    diagram = root.read_text(encoding='utf-8')
    thermal_uuid = uid('a3-thermal-window-sheet')
    therm_path = sheet_path.rsplit('/', 1)[0] + '/' + thermal_uuid
    title = (
        f'(sheet (at 508 248) (size 55 12) (stroke (width 0) (type default)) '
        f'(fill (color 0 0 0 0.0000)) (uuid "{thermal_uuid}")\n'
        '(property "Sheetname" "thermal_window" (at 508 247 0) '
        '(effects (font (size 1 1)) (justify left bottom)))\n'
        '(property "Sheetfile" "thermal_window.kicad_sch" (at 508 261 0) '
        '(effects (font (size .8 .8)) (justify left top)))\n'
        f'(instances (project "x61_accel" (path "{sheet_path.rsplit("/", 1)[0]}" (page "18")))))')
    root.write_text(diagram.rstrip()[:-1] + title + '\n)\n', encoding='utf-8')

    stock = stock_symbols.read_text(encoding='utf-8')
    passive_symbols = []
    for name in ('R', 'C', 'Thermistor_NTC'):
        marker = f'(symbol "{name}"'
        passive_symbols.append(_expression(stock, stock.index(marker)).replace(marker, f'(symbol "Device:{name}"', 1))
    lib = folder / 'x61_hw.kicad_sym'
    before = lib.read_text(encoding='utf-8')
    # Preserve other local symbols used by the reference package.
    additions = (device_symbol(CMP, CMP_PINS, 22.86), new_lib.replace('x61_hw:', '', 1))
    lib.write_text(before.rstrip()[:-1] + '\n'.join(additions) + '\n)\n', encoding='utf-8')

    nodes = [
        heading('Thermal window and sensor continuity', 25.4, 21.59, 'thermal-heading', 2.05),
        note('TH1 is on the back of U1. A detects heating or a short. B detects cooling or an open.',
             25.4, 29.21, 'thermal-description'),
        note('U44 on sheet 16 requires both outputs high. U20 independently qualifies VIN.',
             25.4, 34.29, 'thermal-U44'),
        '(polyline (pts (xy 25.4 40.64) (xy 393.7 40.64)) (stroke (width .2) (type default)) '
        f'(fill (type none)) (uuid "{uid("a3-thermal-rule")}"))',
        heading('Thermistor divider and filter', 25.4, 50.8, 'thermal-divider'),
        heading('Dual comparator', 190.5, 50.8, 'thermal-comparator'),
        heading('Local bypass', 307.34, 50.8, 'thermal-bypass'),
        heading('Upper temperature limit', 25.4, 150.0, 'thermal-upper'),
        heading('Lower temperature limit', 190.5, 150.0, 'thermal-lower'),
        note('Nominal 60 C trip, 50 C restart.', 25.4, 156.21, 'thermal-high-set'),
        note('Nominal -20 C trip, -10 C restart.', 190.5, 156.21, 'thermal-low-set'),
    ]
    nodes += place_device('U45', CMP, CMP, CMP_LAND, TI + 'tlv1812.pdf', '0.80',
                          218.44, 64.77, CMP_PINS, therm_path)
    nodes += place_passive('TH1', 'Device:Thermistor_NTC', '100k NTC 4250K 1%', RESISTOR,
                           40.64, 114.30, {'Manufacturer': 'Murata', 'MPN': THERMISTOR, 'HeightMax': '0.55',
                                          'Datasheet': NTC_DATASHEET}, SENSE, GND, therm_path)[:1]
    nodes += place_passive('C170', 'Device:C', '330p 50V C0G 1%', CAP,
                           88.90, 114.30, {'Manufacturer': 'Murata', 'MPN': FILTER_MPN,
                                          'HeightMax': '0.55', 'Datasheet': FILTER_DATA},
                           SENSE, GND, therm_path)[:1]
    bypass = old_bypass.replace(sheet_path, therm_path)
    bypass = bypass.replace('(property "Footprint"', '(property "MPN" "GRM155R71A104KA01D" '
                            '(at 134.62 133.35 0) (effects (font (size 1 1)) (hide yes))) '
                            '(property "Manufacturer" "Murata" (at 134.62 133.35 0) '
                            '(effects (font (size 1 1)) (hide yes))) (property "Footprint"', 1)
    bypass = bypass.replace('(at 134.62 133.35 0)', '(at 309.88 76.2 0)').replace(
        '(at 138.43 132.08 0)', '(at 313.69 74.93 0)').replace(
        '(at 138.43 134.62 0)', '(at 313.69 77.47 0)')
    nodes += horizontal_label(VIN, 309.88, 72.39, 66.04, 'compare-bypass-vin')
    nodes += horizontal_label(GND, 309.88, 80.01, 88.90, 'compare-bypass-gnd')
    nodes.append(bypass)
    placements = {'R167': (40.64, 76.20), 'R172': (88.90, 76.20), 'R173': (40.64, 175.26),
                  'R174': (40.64, 213.36), 'R175': (203.20, 175.26),
                  'R176': (203.20, 213.36), 'R177': (251.46, 175.26)}
    for ref, (x, y) in placements.items():
        value, mpn, _, high, low = RESISTORS[ref]
        tolerance = ' 1%' if ref == 'R172' else ' 0.1%'
        nodes += place_passive(ref, 'Device:R', value + tolerance, RESISTOR, x, y,
                               resistor_fields(mpn), high, low, therm_path)[:1]
    # Draw the actual divider connections, including the feedback branches.
    nodes += horizontal_label(VIN, 40.64, 72.39, 66.04, 'thermistor-bias')
    nodes += horizontal_label(HOT_OK, 88.90, 72.39, 66.04, 'thermistor-feedback')
    nodes += horizontal_label(GND, 40.64, 118.11, 127.00, 'thermistor-gnd')
    nodes += horizontal_label(GND, 88.90, 118.11, 127.00, 'filter-gnd')
    nodes += divider_bus(SENSE, 40.64, 88.90, 95.25, 80.01, 110.49, 'thermistor')
    nodes += horizontal_label(VIN, 40.64, 171.45, 165.10, 'hot-divider-supply')
    nodes += horizontal_label(GND, 40.64, 217.17, 224.79, 'hot-divider-gnd')
    nodes += divider_bus(HOT_REF, 40.64, None, 194.31, 179.07, 209.55, 'hot-divider')
    nodes += horizontal_label(VIN, 203.20, 171.45, 165.10, 'cold-divider-supply')
    nodes += horizontal_label(COLD_OK, 251.46, 171.45, 165.10, 'cold-divider-feedback')
    nodes += horizontal_label(GND, 203.20, 217.17, 224.79, 'cold-divider-gnd')
    nodes += divider_bus(COLD_REF, 203.20, 251.46, 194.31, 179.07, 209.55, 'cold-divider')
    thermal = folder / 'thermal_window.kicad_sch'
    thermal.write_text(
        '(kicad_sch (version 20250114) (generator "eeschema") '
        f'(uuid "{uid("a3-thermal-window-file")}") (paper "A3") '
        '(title_block (title "Thermal window") (rev "A3 NTC trial") '
        '(comment 1 "ENGINEERING SCHEMATIC TRIAL")) '
        '(lib_symbols ' + '\n'.join([*passive_symbols, device_symbol(CMP, CMP_PINS, 22.86, True)])
        + ')\n' + '\n'.join(nodes) + '\n)\n', encoding='utf-8')


def heading(message, x, y, key, size=1.45):
    return note(message, x, y, key).replace('(size 1.1 1.1)', f'(size {size} {size}) (bold yes)')


def horizontal_label(net, x, y, row, key):
    return [wire(x, y, x, row, key + '-stem'), wire(x, row, x+7.62, row, key + '-tail'),
            label(net, x+7.62, row, 0, key + '-label')]


def divider_bus(net, left, right, row, top, bottom, key):
    nodes = [wire(left, top, left, row, key + '-top'), wire(left, row, left, bottom, key + '-bottom')]
    for x in (left, right) if right else (left,):
        nodes.append(f'(junction (at {x:g} {row:g}) (diameter 0) (color 0 0 0 0) '
                     f'(uuid "{uid(key + "-junction-" + str(x))}"))')
    if right:
        nodes.extend((wire(left, row, right, row, key + '-bus'),
                      wire(right, top, right, row, key + '-right-top')))
    if right and net == SENSE:
        nodes.append(wire(right, row, right, bottom, key + '-filter'))
    end = right or left
    nodes += [wire(end, row, end+10.16, row, key + '-tail'),
              label(net, end+10.16, row, 0, key + '-label')]
    return nodes


def resistor_fields(mpn):
    if mpn == 'ERJ-2RKF4643X':
        return {'Manufacturer': 'Panasonic', 'MPN': mpn, 'HeightMax': '0.40',
                'Datasheet': 'https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ2RKF4643X'}
    return {'Manufacturer': 'YAGEO', 'MPN': mpn, 'HeightMax': '0.40',
            'Datasheet': 'https://yageogroup.com/component-documentation/download/specsheet/' + mpn}


def resistance_at(t, beta, r25):
    return r25 * exp(beta * (1 / (273.15 + t) - 1 / 298.15))


def temperature_at(r, beta, r25):
    return 1 / (1 / 298.15 + log(r / r25) / beta) - 273.15


def solve_corner(vin, resistors, low_drop, high_drop, errors, beta, r25):
    bias, hot_fb, hot_top, hot_bottom, cold_top, cold_bottom, cold_fb = resistors
    hot_offset, cold_offset, sensor_leak, hot_leak, cold_leak = errors
    high, low = vin - high_drop, low_drop
    conductance = 1 / bias + 1 / hot_fb
    hot_ref = (vin / hot_top + hot_leak) / (1 / hot_top + 1 / hot_bottom) + hot_offset

    def cold_ref(out):
        return ((vin / cold_top + out / cold_fb + cold_leak) /
                (1 / cold_top + 1 / cold_bottom + 1 / cold_fb)) + cold_offset

    def current(hot_out):
        return vin / bias + hot_out / hot_fb + sensor_leak

    def at_temp(t, hot_out):
        return current(hot_out) / (conductance + 1 / resistance_at(t, beta, r25))

    def trip(threshold, hot_out):
        return temperature_at(1 / (current(hot_out) / threshold - conductance), beta, r25)

    # A stays high at the two cold thresholds and is independent of output B.
    thresholds = (trip(hot_ref, high), trip(hot_ref, low),
                  trip(cold_ref(high), high), trip(cold_ref(low), high))
    open_voltage = current(high) / conductance
    margin = (at_temp(25, low) - hot_ref, cold_ref(low) - at_temp(25, high),
              open_voltage - cold_ref(high), hot_ref)
    # For a rail step with TH1 open, A may first switch high before B goes low.
    # Sum two zero-to-threshold RC intervals after and before that transition.
    c = 330e-12 * 1.013 + 30e-12
    settling = [-c / conductance * log(1 - threshold * conductance / current(out))
                for threshold, out in ((hot_ref, low), (cold_ref(high), high))]
    return thresholds, margin, sum(settling) * 1000


def analyze(*, hot_feedback_ohms=RESISTORS['R172'][2], hot_divider_top_ohms=RESISTORS['R173'][2]):
    voltages = (2.667, 3.597)
    nominal_resistors = {ref: RESISTORS[ref][2] for ref in tuple(RESISTORS)[:7]}
    nominal_resistors.update(R172=hot_feedback_ohms, R173=hot_divider_top_ohms)
    tolerances = {ref: .017 if ref == 'R172' else .0035 for ref in nominal_resistors}
    limits = [(value * (1-tolerances[ref]), value * (1+tolerances[ref]))
              for ref, value in nominal_resistors.items()]
    ntc_beta, ntc_r = (4207.5, 4354.11), (99e3, 101e3)
    input_errors = tuple(product((-.006, .006), (-.006, .006),
                                 (-2.4e-9, 2.4e-9), (-1.2e-9, 1.2e-9), (-1.2e-9, 1.2e-9)))
    corners = [solve_corner(vin, r, vlow, vdrop, error, beta, r25)
               for vin, r, vlow, vdrop, error, beta, r25 in product(
                   voltages, product(*limits), (0, .25), (0, .25), input_errors, ntc_beta, ntc_r)]
    nominal = solve_corner(3.3, list(nominal_resistors.values()),
                           0, 0, (0, 0, 0, 0, 0), 4250, 100e3)[0]
    temperatures = dict(zip(('hot_off', 'hot_rearm', 'cold_off', 'cold_rearm'), [
        {'nominal_C': center, 'min_C': min(column), 'max_C': max(column)}
        for center, column in zip(nominal, zip(*(row[0] for row in corners)))]))
    assert all(s[0] > s[1] and s[2] < s[3] for s, _, _ in corners)
    margins = [min(column) for column in zip(*(row[1] for row in corners))]
    assert min(margins) > 0
    # Either comparator output left open, with its feedback resistor still
    # driven by the rest of the divider. An open V+ land is screened by
    # pessimistically adding both feedback currents to one input pulldown.
    feedback_current = voltages[1] / limits[1][0] + voltages[1] / limits[6][0]
    pd_max = 10e3 * 1.0165
    logic_open_v = (feedback_current + 100e-9 + 15e-9) * pd_max
    assert logic_open_v < .4 and voltages[0] - .25 > 1.4
    # NTC current is greatest for a very hot sensor / sensor short.
    bias_short_ua = (voltages[1] / limits[0][0] + voltages[1] / limits[1][0]) * 1e6
    assert bias_short_ua < 31
    open_rc = max(row[2] for row in corners)
    ct_min_ms = 330e-12 * .987 * 1.18 / 360e-9 * 1000
    ct_max_ms = (330e-12 * 1.013 + 30e-12) * 1.299 / 260e-9 * 1000
    assert open_rc + .2 < ct_min_ms
    return {'input_range_V': voltages, 'corners': len(corners), 'temperatures': temperatures,
            'residual_differential_margin_mV': dict(zip(
                ('room_hot_gate', 'room_cold_gate', 'sensor_open', 'sensor_short'),
                [margin * 1e3 for margin in margins])),
            'bias_short_max_uA': bias_short_ua, 'one_pulldown_both_feedback_currents_V': logic_open_v,
            'open_sensor_fixed_rail_rc_screen_ms': open_rc,
            'u44_ct_charge_screen_ms': [ct_min_ms, ct_max_ms],
            'comparator_por_after_2p4_V_ms': .2,
            'supervisor_enable_high_min_V': 1.4, 'supervisor_enable_low_max_V': .4,
            'screen_assumptions': {'comparator_offset_and_low_v_uncertainty_V': .006,
                                   'comparator_output_loss_each_rail_at_12V_datasheet_test_V': .25,
                                   'parasitic_capacitance_F': 30e-12, 'relative_resistor_variations': tolerances,
                                   'ntc_beta_extrapolation_K': ntc_beta}}


def timing_comparison(thermal):
    trim = json.loads((ROOT / 'docs/data/a3-fast-ct-trial.json').read_text(encoding='utf-8'))
    # Take the larger of the parallel CT2 and thermal paths on an aligned
    # stationary rail. This screen excludes comparator overdrive propagation
    # and actual supply ramp. Keep the previous U20 timing sensitivity.
    thermal_path = (thermal['comparator_por_after_2p4_V_ms'] +
                    thermal['open_sensor_fixed_rail_rc_screen_ms'] + thermal['u44_ct_charge_screen_ms'][1])
    result = {}
    for name, entry in (('1_nF', trim['control_timer_model_ms']), ('330_pF', trim['trial_timer_model_ms'])):
        analog = max(thermal_path, entry['u20_input_model_max_ms']) + entry['stages_after_input_ok_model_ms'] + 1
        payload = [analog + period for period in entry['flash_payload_only_example_ms']]
        result[name] = {'analog_screen_ms': analog, 'analog_plus_spi_payload_ms': payload,
                        'mini_21ms_example_remaining_ms': [21-payload[1], 21-payload[0]]}
    return {'aligned_stationary_rail_thermal_path_screen_ms': thermal_path, 'ct_population': result,
            'not_included': ['actual VIN ramp', 'comparator and supervisor transition delays',
                             'configuration startup and link Detect']}


def run(cli, *args):
    subprocess.run([str(cli), *map(str, args)], check=True)


def connections(raw):
    return {net.get('name'): {(p.get('ref'), p.get('pin')) for p in net.findall('node')}
            for net in ET.fromstring(raw).findall('./nets/net')}


def align_nets(original, candidate):
    removed = {'U42', 'U44', 'R167'}
    edited = {net: {pin for pin in pins if pin[0] not in removed} for net, pins in original.items()}
    additions = [(net, 'U45', pin) for pin, _, _, _, _, net in CMP_PINS]
    additions += [(net, ref, pin) for ref, spec in RESISTORS.items()
                  for pin, net in enumerate(spec[-2:], start=1)]
    additions += [(net, ref, pin) for ref in ('TH1', 'C170') for pin, net in [(1, SENSE), (2, GND)]]
    additions += [(net, 'U44', pin) for pin, net in enumerate(
        (COLD_OK, GND, HOT_OK, 'INPUT_OK', C_U44, VIN), 1)]
    additions += [(C_U44, 'C171', 1), (GND, 'C171', 2)]
    for net, ref, pin in additions:
        edited.setdefault(net, set()).add((ref, str(pin)))
    expected = {net: pins for net, pins in edited.items() if pins}
    bad = {net for net in expected.keys() | candidate.keys() if expected.get(net) != candidate.get(net)}
    if bad:
        raise ValueError({net: {'expected': sorted(expected.get(net, ())),
                                'exported': sorted(candidate.get(net, ()))} for net in sorted(bad)})
    return sorted(net for net in candidate.keys() | original.keys() if candidate.get(net) != original.get(net))


def stage_land(folder, kicad):
    stock_lib, stock_name = STOCK_CMP_LAND.split(':')
    _, name = CMP_LAND.split(':')
    stock = kicad / 'footprints' / (stock_lib + '.pretty') / (stock_name + '.kicad_mod')
    source = stock.read_text(encoding='utf-8').replace(f'(footprint "{stock_name}"', f'(footprint "{name}"', 1)
    source = re.sub(r'\(descr "[^"]+"\)', '(descr "TI DSG0008A, 4218900/E, no paste vias")', source, count=1)
    assert source.count('(size 0.6 0.25)') == 8 and source.count('(size 0.73 0.64)') == 2
    source = source.replace('(size 0.6 0.25)', '(size 0.5 0.25)')
    source = source.replace('(size 0.73 0.64)', '(size 0.9 0.7)').replace('(at 0 -0.4)', '(at 0 -0.45)')
    source = source.replace('(at 0 0.4)', '(at 0 0.45)').replace('(roundrect_rratio 0.25)', '(roundrect_rratio 0.2)')
    generic_model = 'Package_SON.3dshapes/' + stock_name.removeprefix('Texas_DSG0008A_') + '.step'
    if not (kicad / '3dmodels' / generic_model).is_file():
        raise ValueError('Install the KiCad WSON-8 3D model before exporting the placement trial')
    source = source.replace(stock_name + '.step', Path(generic_model).name)
    land = folder / 'x61.pretty' / (name + '.kicad_mod')
    land.write_text(source, encoding='utf-8')
    return land



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--placement', action='store_true', help='Check the new land against the reference PCB')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'build'):
        raise ValueError('Use a trial output directory beneath build/')
    folder = out / 'Hardware/Card'
    checks = out / 'Checks'
    checks.mkdir(parents=True, exist_ok=True)
    kicad = args.cli.parent.parent / 'share/kicad'
    with ZipFile(BASE) as package:
        for member in package.namelist():
            if member.startswith('Hardware/Card/') and not member.endswith('.kicad_pcb'):
                package.extract(member, out)
        if args.placement:
            reference = Path(package.extract('Hardware/Card/x61_accel.kicad_pcb', out / 'Reference'))
        original = connections(package.read('Checks/net.xml'))
    edit_schematic(folder, kicad / 'symbols/Device.kicad_sym')
    land = stage_land(folder, kicad)
    schematic = folder / 'x61_accel.kicad_sch'
    run(args.cli, 'sch', 'erc', '--format', 'json', '--exit-code-violations', '-o', checks / 'erc.json', schematic)
    run(args.cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', checks / 'net.xml', schematic)
    run(args.cli, 'sch', 'export', 'bom', '--fields', 'Reference,Value,Footprint,Manufacturer,MPN,${QUANTITY},${DNP}',
        '--labels', 'Reference,Value,Footprint,Manufacturer,MPN,Qty,DNP', '-o', checks / 'bom.csv', schematic)
    run(args.cli, 'sch', 'export', 'pdf', '--pages', '16,18', '-o', out / 'A3-Thermal-Sheets.pdf', schematic)
    netlist = (checks / 'net.xml').read_bytes()
    candidate = connections(netlist)
    nets = align_nets(original, candidate)
    data = {**analyze(), 'nets': {'before': len(original), 'after': len(candidate), 'changed': nets},
            'erc_violations': 0}
    data['timing_comparison'] = timing_comparison(data)
    (checks / 'thermal-analysis.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    if args.placement:
        from check_a3_ntc_push_pull_fit import check_positions

        placement = check_positions(reference, land)
        (checks / 'placement.json').write_text(json.dumps(placement, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
