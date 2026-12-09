"""Screen quote-only resistor options against the A3 XML netlist and saved PDN."""

import argparse
import json
from pathlib import Path

from card_power_design import regulator_limits
from check_card_core_monitor_connectivity import read_netlist
from check_card_direct_monitor import resistance_corner, threshold_from_resistances


ROOT = Path(__file__).resolve().parents[1]
PDN = ROOT / 'docs/data/a3-u46-pdn.json'
MONITOR = ROOT / 'docs/data/a3-routed-review.json'
ORIGINAL_R9 = ('ERA-2VRW8661X', .05, 10, .10)
STOCK_R9 = ('ERA-2ARB8661X', .10, 10, .10)
STACKPOLE_R9 = ('RNCF0402AKY8K66', .05, 5, .05)
WIDE_TCR_R9 = ('ERA-2AEB8661X', .10, 25, .10)
ORIGINAL_PAIR = ('RG1005V-242-P-T1', 'RG1005V-2151-P-T1', .02, 5)
STACKPOLE_PAIR = ('RNCF0402AKY2K40', 'RNCF0402AKY2K15', .05, 5)


def check_connectivity(netlist):
    nets, parts = read_netlist(netlist)
    fitted = {
        'R9': 'ERA-2VRW8661X', 'R139': 'RC0201FR-0764R9L', 'R10': 'RNCF0402TKY10K0',
        'R104': ORIGINAL_PAIR[0], 'R105': ORIGINAL_PAIR[1],
        'R110': ORIGINAL_PAIR[0], 'R111': ORIGINAL_PAIR[1], 'U43': 'LTC2962HUD#PBF',
        'FB3': 'MPZ1608S121ATDH5', 'FB4': 'MPZ1608S121ATDH5', 'FB5': 'MPZ1608S121ATDH5',
    }
    assert all(parts[ref][2] == mpn for ref, mpn in fitted.items()), 'A3 fitted parts changed'
    for ref in ('R9', 'R10', 'R104', 'R105', 'R110', 'R111'):
        assert parts[ref][1] == 'Resistor_SMD:R_0402_1005Metric', ref
    assert {('R139', '1'), ('C12', '1'), ('FB5', '1')} <= nets['CORE_1V1']
    assert nets['/power/CORE_FB_TRIM'] == {('R139', '2'), ('R9', '1')}
    assert nets['/power/FB_U3'] == {('C10', '2'), ('R9', '2'), ('R10', '1'), ('U3', '3')}
    assert {('R10', '2'), ('R105', '2'), ('R111', '2')} <= nets['GND']
    for rail, upper, lower, pin, tie, bead, decoupler in (
        ('SERDES_1V1', 'R104', 'R105', '15', 'NT3', 'FB3', 'C81'),
        ('TX_1V1', 'R110', 'R111', '13', 'NT6', 'FB5', 'C80'),
    ):
        assert {(tie, '1'), (bead, '2'), (decoupler, '1')} <= nets[rail]
        assert nets[f'KELVIN_{rail}'] == {(tie, '2'), (upper, '1')}
        assert nets[f'SENSE_{rail}'] == {(upper, '2'), (lower, '1'), ('U43', pin)}
    assert ('C161', '1') in nets['TX_1V1']
    return fitted


def regulator(r9):
    _, tolerance_pct, tcr_ppm, solder_pct = r9
    top = 8660 + 64.9
    top_deviation = 8660 * ((tolerance_pct + solder_pct) / 100 + 65 * tcr_ppm * 1e-6)
    top_deviation += 64.9 * .028 + .05  # R139 budget from the saved PDN
    return regulator_limits(top, 10000, .004, top_deviation / top, .001)


def thresholds(pair):
    _, _, tolerance_pct, tcr_ppm = pair
    return [threshold_from_resistances(
        resistance_corner(2400, tolerance_pct, tcr_ppm, sign),
        resistance_corner(2150, tolerance_pct, tcr_ppm, -sign), sign) for sign in (-1, 1)]


def analyze(netlist):
    fitted = check_connectivity(netlist)
    pdn = json.loads(PDN.read_bytes())
    dc = json.loads(MONITOR.read_bytes())['dc_monitor_margin']['rails']
    baseline_regulator = regulator(ORIGINAL_R9)
    assert baseline_regulator == pdn['regulator_corners_v']
    baseline_threshold = thresholds(ORIGINAL_PAIR)
    groups = pdn['profiles']['c161-sensitivity-lower']['source_cap_groups']
    group_by_source = {entry['source_mOhm']: entry for entry in groups}
    assert set(group_by_source) == {5, 35, 45}
    assert all(entry['reservoir_uF'] == 19.19 for entry in groups)
    data = {
        'fitted_mpn_verified_against_netlist': fitted,
        'source_pdn': str(PDN.relative_to(ROOT).as_posix()),
        'source_pdn_board': pdn['board'],
        'slow_detection_reference': str(MONITOR.relative_to(ROOT).as_posix()),
        'model_scope': (
            'Hold the saved passive PDN and ground allowances fixed. Shift each voltage envelope by '
            'the U3 DC corner delta and each applicable monitor margin by its U43 high threshold delta. '
            'Positive margins qualify a sourcing comparison only. Active loop, actual copper and '
            'PDN test uncertainty, and service-life drift are outside this sensitivity calculation.'
        ),
        'comparison_source_mOhm': [5, 35],
        'stress_source_mOhm': 45,
        'reservoir_uF': 19.19,
        'variants': {},
    }
    for name, r9, serdes_pair, tx_pair in (
        ('fitted', ORIGINAL_R9, ORIGINAL_PAIR, ORIGINAL_PAIR),
        ('panasonic_R9_10ppm', STOCK_R9, ORIGINAL_PAIR, ORIGINAL_PAIR),
        ('stackpole_R9', STACKPOLE_R9, ORIGINAL_PAIR, ORIGINAL_PAIR),
        ('stackpole_SERDES_pair', ORIGINAL_R9, STACKPOLE_PAIR, ORIGINAL_PAIR),
        ('stackpole_both_pairs', ORIGINAL_R9, STACKPOLE_PAIR, STACKPOLE_PAIR),
        ('panasonic_R9_with_stackpole_both_pairs', STOCK_R9, STACKPOLE_PAIR, STACKPOLE_PAIR),
        ('stackpole_R9_with_stackpole_both_pairs', STACKPOLE_R9, STACKPOLE_PAIR, STACKPOLE_PAIR),
        ('panasonic_R9_25ppm', WIDE_TCR_R9, ORIGINAL_PAIR, ORIGINAL_PAIR),
    ):
        corners = regulator(r9)
        shift_min = 1000 * (corners['minimum_dc'] - baseline_regulator['minimum_dc'])
        shift_max = 1000 * (corners['maximum_dc'] - baseline_regulator['maximum_dc'])
        pairs = {'SERDES_1V1': serdes_pair, 'TX_1V1': tx_pair}
        result = {'R9': r9[0], 'R9_parameters': dict(zip(
            ('tolerance_pct', 'TCR_ppm_per_C', 'solder_shift_pct'), r9[1:])),
            'regulator_corners_v': corners,
            'divider_pairs': {}, 'margins_mV': {}}
        for index, rail in enumerate(pdn['rail_order']):
            threshold_shift = 0.0
            if rail in pairs:
                pair = pairs[rail]
                low, high = thresholds(pair)
                threshold_shift = 1000 * (high - baseline_threshold[1])
                result['divider_pairs'][rail] = {
                    'upper_mpn': pair[0], 'lower_mpn': pair[1],
                    'tolerance_pct': pair[2], 'TCR_ppm_per_C': pair[3],
                    'threshold_min_v': low, 'threshold_max_v': high,
                    'prior_slow_detection_margin_with_fixed_return_mV':
                        dc[rail]['slow_detection_margin_mV'] + 1000 * (low - baseline_threshold[0]),
                }
            result['margins_mV'][rail] = {
                'upper_5_35_mOhm': min(group_by_source[s]['upper_margin_mV'][index]
                                       for s in (5, 35)) - shift_max,
                'monitor_5_35_mOhm': min(group_by_source[s]['monitor_margin_mV'][index]
                                         for s in (5, 35)) + shift_min - threshold_shift,
                'monitor_45_mOhm': group_by_source[45]['monitor_margin_mV'][index]
                                    + shift_min - threshold_shift,
            }
        data['variants'][name] = result
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = analyze(args.netlist)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
