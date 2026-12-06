"""Model the A3 NTC window with a shared open-drain output; verify its CAD trial."""

import argparse
from collections import Counter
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

OFFSET = .006
VIN_LIMITS = (2.667, 3.6)
V_OL = .175


def limits(value, variation=.0035):
    return value * (1 - variation), value * (1 + variation)


def node_voltages(vin, ntc, resistors, sense_leak, output_leak, low=None):
    # Express the sense and upper reference nodes as affine functions of INPUT_OK.
    bias, feedback, pullup, upper, lower, upper_feedback = resistors
    sense_g = 1 / bias + 1 / feedback + (0 if ntc is None else 1 / ntc)
    ref_g = 1 / upper + 1 / lower + 1 / upper_feedback
    sense_base, sense_gain = (vin / bias + sense_leak) / sense_g, 1 / feedback / sense_g
    ref_base, ref_gain = vin / upper / ref_g, 1 / upper_feedback / ref_g
    output = low
    if output is None:
        output = ((vin / pullup + sense_base / feedback + ref_base / upper_feedback - output_leak)
                  / (1 / pullup + (1 - sense_gain) / feedback + (1 - ref_gain) / upper_feedback))
    return sense_base + sense_gain * output, ref_base + ref_gain * output, output


def resistance_at_trip(vin, threshold, resistors, sense_leak, output_leak, low):
    bias, feedback, pullup, upper, lower, upper_feedback = resistors
    output = low
    if output is None:
        ref_g = 1 / upper + 1 / lower + 1 / upper_feedback
        output = ((vin / pullup + threshold / feedback + vin / upper / ref_g / upper_feedback - output_leak)
                  / (1 / pullup + 1 / feedback + (1 - 1 / upper_feedback / ref_g) / upper_feedback))
    conductance = (vin / bias + output / feedback + sense_leak) / threshold - 1 / bias - 1 / feedback
    assert conductance > 0
    return 1 / conductance


def thermal_model():
    resistor_limits = (limits(180e3), limits(620e3, .0165), limits(39e3),
                       limits(100e3), limits(698e3), limits(267e3))
    beta_limits = (4207.5, 4354.11)
    r25_limits = (99e3, 101e3)
    r0 = max(r25_limits) * exp(max(beta_limits) * (1 / 273.15 - 1 / 298.15))
    margins, times, temperatures, logic = [], [], [], []
    for vin, resistors, sense_leak, output_leak, low in product(
            VIN_LIMITS, tuple(product(*resistor_limits)), (-.1e-6, .1e-6), (0, 5e-6), (0, V_OL)):
        args = vin, None, resistors, sense_leak, output_leak
        open_high = node_voltages(*args)
        open_low = node_voltages(*args, low)
        args = vin, r0, resistors, sense_leak, output_leak
        cold_high = node_voltages(*args)
        cold_low = node_voltages(*args, low)
        margins.append((open_high[0] - open_high[1], open_low[0] - open_low[1],
                        cold_high[1] - cold_high[0], cold_low[1] - cold_low[0]))
        bias, feedback, pullup, top, bottom, upper_feedback = resistors
        # The two thresholds follow INPUT_OK. Charging from zero in each fixed
        # output state, then summing the bounds, covers a single low-to-high edge
        # during settling on a stationary rail. This excludes brownout chatter.
        # The pull-up can feed part of a sense-voltage step back through R168.
        # Ignoring the parallel upper-divider loading gives the slower RC bound.
        rt = 1 / (1 / bias + 1 / (feedback + pullup))
        corner_times = []
        for sense, reference, _ in (open_low, open_high):
            threshold = reference + OFFSET
            assert sense > threshold
            corner_times.append(-rt * 1.10e-9 * log(1 - threshold / sense) * 1e3)
        times.append(sum(corner_times))
        logic.append((node_voltages(vin, 23e3, resistors, sense_leak, output_leak)[2],
                      vin / pullup + vin / feedback + vin / upper_feedback + 2.4e-6))
        for top_hot, bottom_hot, offset, beta, r25 in product(limits(63.4e3), limits(10e3), (-OFFSET, OFFSET),
                                                            beta_limits, r25_limits):
            threshold = vin * bottom_hot / (top_hot + bottom_hot) + offset
            trip = []
            for output in (None, low):
                resistance = resistance_at_trip(vin, threshold, resistors, sense_leak, output_leak, output)
                trip.append(1 / (1 / 298.15 + log(resistance / r25) / beta) - 273.15)
            temperatures.append((*trip, trip[0] - trip[1]))
    trip, rearm, hysteresis = ((min(column), max(column)) for column in zip(*temperatures))
    margin_mv = [(min(column) - OFFSET) * 1000 for column in zip(*margins)]
    short_margin_mv = (min(VIN_LIMITS) * min(limits(10e3)) /
                       (max(limits(63.4e3)) + min(limits(10e3))) - OFFSET) * 1000
    assert min(margin_mv) > 0 and min(hysteresis) > 0 and short_margin_mv > 0
    return {
        'heating_trip_C': trip, 'cooling_rearm_C': rearm, 'hysteresis_C': hysteresis,
        'residual_margin_mV': dict(zip(('open_high', 'open_low', 'valid_0C_high', 'valid_0C_low'), margin_mv)),
        'ideal_short_margin_mV': short_margin_mv, 'open_fixed_supply_RC_upper_ms': max(times),
        'input_ok_high_min_at_NTC_23k_V': min(row[0] for row in logic),
        'input_ok_low_sink_upper_uA': max(row[1] for row in logic) * 1e6,
        'supply_V': VIN_LIMITS, 'offset_allocation_mV': OFFSET * 1000,
        'output_low_allocation_V': V_OL, 'sense_leakage_allocation_uA': .1, 'output_leakage_allocation_uA': 5,
        'conditions': 'Stationary supply and beta model. PCB parasitics, ramp, actual R(T) and comparator POR require validation.',
    }


def verify_netlist(current, trial):
    expected = {net: {pin for pin in members if pin[0] != 'U42'} for net, members in current.items()}
    changed = {
        'GND': 'TH1.2 U44.4 U44.9 R170.2 R172.2 C168.2',
        'VIN_PROTECTED': 'U44.8 R167.1 R169.1 R171.1',
        'INPUT_OK': 'U44.1 U44.7 R168.1 R173.1',
        'THERM_NTC': 'TH1.1 U44.3 U44.6 C168.1 R167.2 R168.2',
        'THERM_HOT_REF': 'U44.2 R169.2 R170.1',
        'THERM_OPEN_REF': 'U44.5 R171.2 R172.1 R173.2',
    }
    for net, pins in changed.items():
        expected.setdefault(net, set()).update(tuple(pin.split('.')) for pin in pins.split())
    actual = pin_map(trial)
    assert actual == expected
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trial', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    folder = args.trial
    parent_hash = sha256((SOURCE / 'x61_accel.kicad_pcb').read_bytes()).hexdigest()
    with ZipFile(ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip') as baseline:
        assert json.loads(baseline.read('Evidence/a3-routed-review.json'))['board_sha256'] == parent_hash
        current = pin_map(baseline.read('Evidence/net.xml'))
    netlist = (folder / 'net.xml').read_bytes()
    count = verify_netlist(current, netlist)
    parts = {c.get('ref'): c for c in ET.fromstring(netlist).findall('./components/comp')}
    expected_parts = {'U44': 'TLV9022DSGR', 'TH1': 'NCU15WF104F6SRC', 'R116': 'RT0402BRD0739KL',
                      'R167': 'RT0402BRD07180KL', 'R168': 'RC0402FR-07620KL', 'R169': 'RT0402BRD0763K4L',
                      'R170': 'RT0402BRD0710KL', 'R171': 'RT0402BRD07100KL', 'R172': 'RT0402BRD07698KL',
                      'R173': 'RT0402BRD07267KL', 'C151': 'GRM155R71A104KA01D',
                      'C147': 'GRM1555C1H222GA01D', 'C168': 'GRM1555C1H102FA01D'}
    with (folder / 'bom.csv').open(encoding='utf-8-sig', newline='') as source:
        bom = {row['Reference']: row for row in csv.DictReader(source)}
    for ref, mpn in expected_parts.items():
        assert parts[ref].findtext('fields/field[@name="MPN"]') == mpn
        assert any(row['MPN'] == mpn and not row['DNP'] and ref in refs.split(',') for refs, row in bom.items())
    assert 'U42' not in parts and 'U45' not in parts and bom['C166']['DNP'] == 'DNP'
    erc = json.loads((folder / 'erc.json').read_bytes())
    assert not any(sheet['violations'] for sheet in erc['sheets'])
    drc = json.loads((folder / 'progress-drc.json').read_bytes())
    assert not drc['violations'] and not drc['schematic_parity'] and drc['unconnected_items']
    unconnected_pin_mentions = Counter(item['description'].split('[', 1)[-1].split(']', 1)[0]
                                         for group in drc['unconnected_items'] for item in group['items'])
    assert set(unconnected_pin_mentions) <= {
        'GND', 'INPUT_OK', 'VIN_PROTECTED', 'THERM_NTC', 'THERM_HOT_REF', 'THERM_OPEN_REF'}

    thermal = thermal_model()
    old = startup_timing(current)
    c_tol = .02 + 60 * 30e-6
    ct = (2.2 * (1 - c_tol) * 1.180 / .365, 2.2 * (1 + c_tol) * 1.299 / .235)
    assert thermal['open_fixed_supply_RC_upper_ms'] < ct[0]
    data = {
        'status': 'PLACED_PARTIALLY_ROUTED_ENGINEERING_TRIAL',
        'parent_board_sha256': parent_hash, 'net_count': count, 'erc_violations': 0,
        'trial_board_sha256': sha256((folder / 'x61_accel.kicad_pcb').read_bytes()).hexdigest(),
        'netlist_sha256': sha256(netlist).hexdigest(), 'parts': expected_parts,
        'drc_geometry_violations': len(drc['violations']), 'drc_schematic_parity': len(drc['schematic_parity']),
        'drc_unconnected': len(drc['unconnected_items']),
        'drc_unconnected_net_endpoint_mentions': dict(unconnected_pin_mentions),
        'thermal_model': thermal,
        'ct2_model_ms': ct, 'external_subtotal_model_max_ms': (
            old['serial_subtotal_with_u43_estimate_ms'] - old['u20_input_model_max_ms'] + ct[1]),
        'tlv9022_typical_power_on_us': 20, 'tlv9022_power_on_guaranteed_max_us': None,
    }
    args.output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(data, indent=2))


if __name__ == '__main__':
    main()
