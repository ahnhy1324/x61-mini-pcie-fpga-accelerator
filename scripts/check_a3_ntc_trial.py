"""Verify connectivity and electrical budgets for the A3 NTC window trial."""

import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from math import exp, log
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from check_a3_fast_thermal import pin_map
from check_card_direct_monitor import startup_timing
from stage_a3_fast_thermal import ROOT, SOURCE


def verify_netlist(candidate, current):
    expected = {net: {pin for pin in pins if pin[0] != 'U42'} for net, pins in current.items()}
    additions = {
        'GND': 'TH1.2 R170.2 R172.2 U44.4 U44.9 U45.3 C167.2 C168.2',
        'VIN_PROTECTED': 'R167.1 R169.1 R171.1 U44.8 U45.5 C167.1',
        'INPUT_OK': 'U45.4',
        'THERM_NTC': 'TH1.1 U44.3 U44.6 C168.1 R167.2 R168.2',
        'THERM_COOL': 'U44.1 R168.1 U45.1',
        'THERM_SENSOR_PRESENT': 'U44.7 U45.2',
        'THERM_HOT_REF': 'U44.2 R169.2 R170.1',
        'THERM_OPEN_REF': 'U44.5 R171.2 R172.1',
    }
    for net, pins in additions.items():
        expected.setdefault(net, set()).update(tuple(pin.split('.')) for pin in pins.split())
    actual = pin_map(candidate)
    assert actual == expected, sorted(name for name in actual.keys() | expected.keys()
                                      if actual.get(name) != expected.get(name))
    return actual, additions


def check_assembly(candidate, bom_path):
    parts = {c.get('ref'): c for c in ET.fromstring(candidate).findall('./components/comp')}
    mpns = {'TH1': 'NCU15WF104F6SRC', 'U44': 'TLV7012DSGR', 'U45': 'SN74LVC1G09BDCKRQ1',
            'R116': 'RT0402BRD0739KL', 'R167': 'RT0402BRD07180KL', 'R168': 'RC0402FR-07620KL',
            'R169': 'RT0402BRD0763K4L', 'R170': 'RT0402BRD0710KL', 'R171': 'RT0402BRD075K6L',
            'R172': 'RT0402BRD07100KL', 'C167': 'GRM155R71A104KA01D', 'C168': 'GRM1555C1H102FA01D',
            'C147': 'GRM1555C1H222GA01D', 'C151': 'GRM155R71A104KA01D'}
    assert 'U42' not in parts
    with bom_path.open(encoding='utf-8-sig', newline='') as source:
        rows = {row['Reference']: row for row in csv.DictReader(source)}
    for ref, mpn in mpns.items():
        assert parts[ref].findtext('fields/field[@name="MPN"]') == mpn
        rows_for_part = [row for row in rows.values() if row['MPN'] == mpn and not row['DNP']]
        assert len(rows_for_part) == 1 and ref in rows_for_part[0]['Reference'].split(',')
    assert parts['C166'].find('property[@name="dnp"]') is not None
    assert rows['C166']['DNP'] == 'DNP'
    return mpns


def limits(value, tolerance):
    return value * (1 - tolerance), value * (1 + tolerance)


def thermal_window():
    vin_limits = (2.667, 3.600)
    precision = .0035  # 0.1% initial + 25 ppm/degC over 100 degC
    feedback_tol = .0165  # 1% initial + 100 ppm/degC over 65 degC
    beta_limits = (4207.5, 4354.11)  # B25/50 lower and B25/85 with allowance, not a guaranteed R(T) envelope
    r25_limits = limits(100_000, .01)
    offset = .008  # including at low and near-rail common mode as an engineering allocation
    max_hyst = .015
    output_error = .350  # carry the 5 V test limit as an allocation at 2.667-3.6 V
    leakage = .1e-6
    cooling_trip = []
    heating_trip = []
    hysteresis = []
    for vs, bias, feedback, hi, lo, beta, r25, voffset, hyst, high_loss, low, leak in product(
            vin_limits, limits(180_000, precision), limits(620_000, feedback_tol),
            limits(63_400, precision), limits(10_000, precision), beta_limits, r25_limits,
            (-offset, offset), (.002, max_hyst), (0, output_error), (0, output_error), (-leakage, leakage)):
        threshold = vs * lo / (hi + lo) + voffset
        temperatures = []
        for vth, out in ((threshold - hyst / 2, vs - high_loss), (threshold + hyst / 2, low)):
            conductance = (vs / bias + out / feedback + leak) / vth - 1 / bias - 1 / feedback
            temperature = 1 / (1 / 298.15 + log(1 / (conductance * r25)) / beta) - 273.15
            temperatures.append(temperature)
        heating_trip.append(temperatures[0])
        cooling_trip.append(temperatures[1])
        hysteresis.append(temperatures[0] - temperatures[1])

    open_margin, cold_margin, short_margin, open_delay = [], [], [], []
    r0 = max(r25_limits) * exp(max(beta_limits) * (1 / 273.15 - 1 / 298.15))
    for vs, bias, feedback, hi, lo in product(
            vin_limits, limits(180_000, precision), limits(620_000, feedback_tol),
            limits(5_600, precision), limits(100_000, precision)):
        upper = vs * lo / (hi + lo) + offset + max_hyst / 2
        lower = vs * lo / (hi + lo) - offset - max_hyst / 2
        thevenin = 1 / (1 / bias + 1 / feedback)
        open_voltage = (vs / bias + (vs - output_error) / feedback - leakage) * thevenin
        cold_voltage = (vs / bias + vs / feedback + leakage) / (1 / thevenin + 1 / r0)
        open_margin.append(open_voltage - upper)
        cold_margin.append(lower - cold_voltage)
        threshold_hot_min = vs * min(limits(10_000, precision)) / (
            max(limits(63_400, precision)) + min(limits(10_000, precision))) - offset - max_hyst / 2
        short_margin.append(threshold_hot_min)  # ideal sensor short clamps sense to ground
        open_delay.append(-thevenin * 1.10e-9 * log(1 - upper / open_voltage))

    # Upper bound using two ideal rail outputs and the lowest parallel resistance.
    min_rt = 1 / (1 / min(limits(180_000, precision)) + 1 / min(limits(620_000, feedback_tol)))
    max_current = max(vin_limits) / min_rt + leakage
    max_power = max(vin_limits) ** 2 / (4 * min_rt) + max(vin_limits) * leakage
    assert min(open_margin) > 0 and min(cold_margin) > 0 and min(short_margin) > 0
    assert min(hysteresis) > 0 and max_current < 31e-6
    return {'vin_range_V': vin_limits,
            'heating_trip_model_C': [min(heating_trip), max(heating_trip)],
            'cooling_rearm_model_C': [min(cooling_trip), max(cooling_trip)],
            'hysteresis_model_C': [min(hysteresis), max(hysteresis)],
            'sense_leakage_allocation_uA': leakage * 1e6,
            'open_sensor_margin_min_mV': min(open_margin) * 1000,
            'healthy_sensor_at_0C_margin_min_mV': min(cold_margin) * 1000,
            'short_sensor_margin_min_mV': min(short_margin) * 1000,
            'open_step_settling_model_ms': max(open_delay) * 1000,
            'sensor_current_upper_uA': max_current * 1e6,
            'sensor_power_upper_uW': max_power * 1e6}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trial', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    board = SOURCE / 'x61_accel.kicad_pcb'
    board_hash = sha256(board.read_bytes()).hexdigest()
    with ZipFile(ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip') as current_zip:
        evidence = json.loads(current_zip.read('Evidence/a3-routed-review.json'))
        assert evidence['board_sha256'] == board_hash
        current = pin_map(current_zip.read('Evidence/net.xml'))
    candidate = (args.trial / 'net.xml').read_bytes()
    actual, changes = verify_netlist(candidate, current)
    mpns = check_assembly(candidate, args.trial / 'bom.csv')
    erc = sum(len(sheet['violations']) for sheet in json.loads((args.trial / 'erc.json').read_bytes())['sheets'])
    assert erc == 0
    previous = startup_timing(current)
    variation = .02 + 60 * 30e-6
    ct_min_max = (2.2 * (1 - variation) * 1.180 / .365, 2.2 * (1 + variation) * 1.299 / .235)
    before = previous['serial_subtotal_with_u43_estimate_ms']
    after = before - previous['u20_input_model_max_ms'] + ct_min_max[1]
    local = args.trial / 'LocalPlacement'
    local_drc = json.loads((local / 'drc.json').read_bytes())
    local_counts = {key: len(local_drc[key]) for key in ('violations', 'unconnected_items')}
    assert local_counts == {'violations': 0, 'unconnected_items': 0}
    window = thermal_window()
    assert window['open_step_settling_model_ms'] < ct_min_max[0]
    data = {'status': 'SCHEMATIC_TRIAL_WITH_LOCAL_SENSOR_PLACEMENT_CHECK',
            'parent_pcb_sha256': board_hash, 'candidate_netlist_sha256': sha256(candidate).hexdigest(),
            'erc_violations': erc, 'net_count_parent': len(current), 'net_count_candidate': len(actual),
            'added_pins_by_net': changes, 'removed_component': 'U42', 'selected_mpns': mpns,
            'local_placement': {'board_sha256': sha256((local / 'local-placement.kicad_pcb').read_bytes()).hexdigest(),
                                'TH1_center_mm': [114.75, 100.50], 'prior_U42_center_mm': [115, 100],
                                'displacement_mm': .5590169944, 'drc_counts': local_counts,
                                'scope': 'TH1 single-pad sense node is an intentionally unconnected endpoint in this mechanical PCB specimen.'},
            'thermal': window,
            'logic': {'pullup_ohm': 39_000, 'pullup_tolerance_allocation': .0035,
                      'load_leakage_budget_uA': 17.4,
                      'input_ok_high_floor_at_2p667_V': 2.667 - 39000 * 1.0035 * 17.4e-6,
                      'input_ok_low_sink_at_3p6_uA': 3.6 / (39000 * .9965) * 1e6 + 2.4,
                      'u45_vol_limit_at_100uA_V': .15,
                      'u22_threshold_interpolated_engineering_max_V': 1.37 + (2.667 - 2) * (2.66 - 1.37) / 2.5},
            'startup_ms': {'ct2_min_max': ct_min_max, 'parent_external_subtotal_max': before,
                           'trial_external_subtotal_max': after, 'gain': before - after,
                           'tlv7012_typical_por_only': .020},
            'limits': 'Electrical engineering allocations require vendor temperature data and actual cold/hot/brownout measurements. PCB position trial only. Does not include FPGA loading or link setup.'}
    args.output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'nets': len(actual), 'thermal': window, 'startup_ms': data['startup_ms']}, indent=2))


if __name__ == '__main__':
    main()
