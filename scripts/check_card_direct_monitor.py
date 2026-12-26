"""Check the independent BGA supply monitor's net assignments and threshold budget."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from check_card_core_monitor_connectivity import read_netlist


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'docs/data/card-monitor-ground.json'
CHANNELS = (
    ('CORE_1V1', 'R102', None, 'R103', '16', None),
    ('SERDES_1V1', 'R104', None, 'R105', '15', None),
    ('RX_1V1', 'R108', 'R164', 'R109', '14', 118),
    ('TX_1V1', 'R110', None, 'R111', '13', None),
)
PAIR_RESISTORS = {
    'CORE_1V1': ((1130, .1, 25, 'RT0402BRD071K13L'), (1000, .01, 5, 'RNCF0402TKY1K00')),
    'SERDES_1V1': ((2400, .02, 5, 'RG1005V-242-P-T1'), (2150, .02, 5, 'RG1005V-2151-P-T1')),
}
PAIR_RESISTORS['TX_1V1'] = PAIR_RESISTORS['SERDES_1V1']


def read_json(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def divider_resistances(trim, sign):
    main_error = 0.0001 + 65 * 5e-6 + 0.0005
    trim_error = 0.001 + 65 * 25e-6 + 0.0005
    upper = 1000 * (1 + sign * main_error) + trim * (1 + sign * trim_error) + sign * 0.10
    lower = 1000 * (1 - sign * main_error) - sign * 0.05
    return upper, lower


def two_resistor_corners(upper, lower, tolerance_pct, tcr_ppm, sign):
    return (resistance_corner(upper, tolerance_pct, tcr_ppm, sign),
            resistance_corner(lower, tolerance_pct, tcr_ppm, -sign))


def resistance_corner(ohms, tolerance_pct, tcr_ppm, sign):
    error = tolerance_pct / 100 + 65 * tcr_ppm * 1e-6 + .0005
    return ohms * (1 + sign * error) + sign * .05


def installed_resistances(rail, trim, sign):
    if trim is not None:
        return divider_resistances(trim, sign)
    upper, lower = PAIR_RESISTORS[rail]
    return resistance_corner(*upper[:3], sign), resistance_corner(*lower[:3], -sign)


def threshold_from_resistances(upper, lower, sign):
    return (0.5 + sign * .0025) * (1 + upper / lower) + sign * 15e-9 * upper


def check_review_nets(nets):
    jtag = {'TCK': ('3', '16', '2', 'T5'), 'TMS': ('4', '3', '5', 'U5'),
            'TDI': ('5', '9', '7', 'R5'), 'TDO': ('6', '12', '10', 'V4')}
    reports = {}
    for signal, (header, mux_in, mux_out, ball) in jtag.items():
        header_net = f'J2_{signal}'
        fpga_net = f'JTAG_{signal}'
        assert nets[header_net] == {('J2', header), ('U16', mux_in)}
        assert ('U1', ball) in nets[fpga_net] and not nets[header_net] & nets[fpga_net]
        if signal == 'TDO':
            assert ('R59', '1') in nets[fpga_net]
            assert nets['JTAG_TDO_MUX'] == {('R59', '2'), ('U16', mux_out)}
        else:
            assert ('U16', mux_out) in nets[fpga_net]
        reports[signal] = {'header': header_net, 'mux_in': f'U16.{mux_in}',
                           'mux_out': f'U16.{mux_out}', 'fpga': f'U1.{ball}'}
    assert nets['JTAG_ISOLATE_N'] == {('R61', '2'), ('U16', '13'), ('U19', '4')}
    assert nets['USB_DM'] == {('R45', '2'), ('U11', '6')}
    assert {('R45', '1'), ('J3', 'A7'), ('J3', 'B7')} <= nets['USB_DM_PORT']
    assert not (nets['USB_DM'] | nets['USB_DM_PORT']) & nets['USB_VBUS_5V']
    assert {('U12', '7'), ('U30', '1')} <= nets['USB_CC_HIGH_N']
    assert ('U12', '8') in nets['USB_CC_OUT2'] and all(ref != 'U30' for ref, _ in nets['USB_CC_OUT2'])
    assert ('U30', '6') in nets['USB_PWREN_N']
    assert ('U30', '4') in nets['USB_MAIN_EN']
    main_gate = nets['USB_MAIN_EN'] & {('U31', '3'), ('U31', '4')}
    assert len(main_gate) == 1
    assert ({('U31', '4'), ('U31', '3')} - main_gate) <= nets['USB_MAIN_FAULT_N']
    assert ('R15', '1') in nets['SELECTED_3V3']
    assert nets['INPUT_FAULT_N'] == {('U2', '4'), ('R15', '2'), ('TP6', '1')}
    return {'jtag_mux_paths': reports, 'jtag_enable': 'JTAG_ISOLATE_N',
            'usb_data_minus_vbus_separate': True, 'usb_cc_gate': 'U12.7 OUT1 and USB_PWREN_N',
            'input_fault_pullup': 'R15.1 SELECTED_3V3'}


def startup_timing(nets, supervisor_mr_pin='3', *, input_nominal_nF=12.4,
                   downstream_nominal_nF=1, downstream_tolerance=.05, rt_pf=470):
    # TI TPS386000 CT2/3/4 charge current (uA) and threshold (V).
    temperature_fraction = 60 * 30e-6
    input_min_ms = input_nominal_nF * (1 - .02 - temperature_fraction) * 1.180 / .365
    input_max_ms = input_nominal_nF * (1 + .02 + temperature_fraction) * 1.299 / .235
    downstream_max_nF = downstream_nominal_nF * (1 + downstream_tolerance + temperature_fraction)
    u20_ct1_max_ms = downstream_max_nF * 1.299 / .245
    aux_group_max_ms = downstream_max_nF * 1.299 / .235
    u8_max_ms = 1.750
    # Scale the ADI 1.5 nF test maximum and include C144 tolerance and temperature.
    u43_estimate_max_ms = math.ceil(100 * 24 * rt_pf / 1500 * (1 + .01 + temperature_fraction)) / 100
    # U22 gates AUX_EN with CORE_GROUP_OK. U20 merges its two AUX resets.
    assert {('U22', '5'), ('U43', '5')} <= nets['CORE_GROUP_OK']
    assert {('U22', '6'), ('U22', '9'), ('U5', '1')} <= nets['AUX_EN']
    assert {('U20', '17'), ('U20', '18'), ('U22', '10')} <= nets['AUX_GROUP_OK']
    assert {('U22', '8'), ('U8', supervisor_mr_pin)} <= nets['ALL_RAILS_OK']
    serial_without_u43_ms = input_max_ms + u20_ct1_max_ms + aux_group_max_ms + u8_max_ms
    return {'u20_protected_input_C_nF': input_nominal_nF, 'u20_input_model_min_ms': input_min_ms,
            'u20_input_model_max_ms': input_max_ms, 'tmp302_typical_startup_ms': 35,
            'u20_io_ct1_model_max_ms': u20_ct1_max_ms, 'u20_aux_group_ct_model_max_ms': aux_group_max_ms,
            'u8_max_ms': u8_max_ms,
            'u43_estimated_max_ms': u43_estimate_max_ms,
            'serial_subtotal_without_u43_ms': serial_without_u43_ms,
            'serial_subtotal_with_u43_estimate_ms': serial_without_u43_ms + u43_estimate_max_ms}


def validate(candidate, original):
    nets, parts = read_netlist(candidate)
    old, _ = read_netlist(original)
    assert not (parts.keys() & {'U21', 'R162', 'R163', 'R165'}) and parts['U43'][2] == 'LTC2962HUD#PBF'
    assert nets['MONITOR_PG_REF'] == {('U43', str(pin)) for pin in (8, 9, 10, 11, 12)}
    assert nets['CORE_GROUP_OK'] == {row for row in old['CORE_GROUP_OK'] if row[0] not in ('U20', 'U21')} | {('U43', '5')}
    assert nets['INPUT_OK'] == old['INPUT_OK'] - {('U21', '18')} | {('U20', '16')}
    assert nets['AUX_GROUP_OK'] == old['AUX_GROUP_OK'] - {('U21', '17')} | {('U20', '17')}
    assert nets['IO_OK'] == old['IO_OK']
    assert {('U43', str(pin)) for pin in (1, 2, 4)} <= nets['VIN_PROTECTED']
    assert {('U43', str(pin)) for pin in (3, 6, 17)} <= nets['GND']
    assert nets['CT_CORE_GROUP'] == {('U43', '7'), ('C144', '1')}
    assert nets['CT_SERDES_AUX_MONITOR'] == {('U20', '3'), ('C146', '1')}
    assert nets['CT_VIN_MONITOR'] == {('U20', '4'), ('C147', '1'), ('C166', '1')}
    assert {('C147', '2'), ('C166', '2')} <= nets['GND']
    assert parts['C147'][2] == 'GRM1555C1H562GE01D' and parts['C166'][2] == 'GRM1555C1H682GE01D'
    assert ('U20', '8') in nets['SENSE_SERDES_2V5'] and ('U20', '9') in nets['SENSE_VIN_PROTECTED']
    for rail, upper, trim, lower, pin, resistance in CHANNELS:
        assert nets['KELVIN_' + rail] == old['KELVIN_' + rail]
        assert (lower, '2') in nets['GND']
        if trim is None:
            assert f'Net-({upper}-Pad2)' not in nets
            assert nets['SENSE_' + rail] == {(upper, '2'), (lower, '1'), ('U43', pin)}
            assert [parts[ref][2] for ref in (upper, lower)] == [row[3] for row in PAIR_RESISTORS[rail]]
        else:
            assert nets[f'Net-({upper}-Pad2)'] == {(upper, '2'), (trim, '1')}
            assert nets['SENSE_' + rail] == {(trim, '2'), (lower, '1'), ('U43', pin)}
            assert parts[upper][2] == parts[lower][2] == 'RNCF0402TKY1K00'
            assert parts[trim][2] == f'RG1005P-{resistance}0-B-T5'
    fpga_before = {(name, tuple(sorted(row for row in nodes if row[0] == 'U1')))
                   for name, nodes in old.items() if any(row[0] == 'U1' for row in nodes)}
    fpga_after = {(name, tuple(sorted(row for row in nodes if row[0] == 'U1')))
                  for name, nodes in nets.items() if any(row[0] == 'U1' for row in nodes)}
    assert fpga_before == fpga_after
    return {'candidate_nets': len(nets), 'fpga_pin_nodes': sum(len(nodes) for _, nodes in fpga_after),
            'unchanged_nets': sum(old.get(net) == members for net, members in nets.items()),
            'review_nets': check_review_nets(nets)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--original-netlist', type=Path, required=True)
    parser.add_argument('--layout', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    path = args.evidence
    nets = validate(path/'net.xml', args.original_netlist)
    erc = read_json(path/'erc.json')
    drc = read_json(path/'placement-drc.json')
    assert len(erc['sheets']) == 17 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert not drc['schematic_parity']
    violations = Counter(f'{row["severity"]}/{row["type"]}' for row in drc['violations'])
    assert not any(key.startswith('error/') for key in violations), violations
    prior = read_json(BASELINE)['positive_transient_pickup_min_V']
    budgets = {}
    for rail, _, _, _, _, trim in CHANNELS:
        low, high = (threshold_from_resistances(*installed_resistances(rail, trim, sign), sign) for sign in (-1, 1))
        nominal = installed_resistances(rail, trim, 0)
        budgets[rail] = {'trip_nominal_V': threshold_from_resistances(*nominal, 0), 'trip_min_V': low, 'trip_max_V': high,
                         'trip_headroom_over_1p045_mV_before_spatial_error': (low - 1.045) * 1000,
                         'previous_positive_transient_pickup_min_V': prior[rail],
                         'conditional_recovery_headroom_mV_with_1mV_allowance': (prior[rail] - high) * 1000 - 1}
    timing = startup_timing(read_netlist(path/'net.xml')[0])
    report = {
        'kicad_version': erc['kicad_version'], 'erc_sheets': len(erc['sheets']), 'erc_violations': 0,
        'pcb_schematic_mismatches': len(drc['schematic_parity']), 'layout_violations': dict(violations),
        'unconnected_items': len(drc['unconnected_items']), 'pcb_layers': 8,
        'connectivity': nets, 'thresholds': budgets,
        'reset_timer': {'C_pF': 470, 'nominal_ms': 5.64, 'scaled_estimate_upper_ms': timing['u43_estimated_max_ms'],
                        'datasheet_max_test_capacitance_pF': 1500},
        'startup_timing': timing,
        'transient_margin_model': {'basis': 'Prior positive copper and filter model at the Kelvin pickup',
                                   'additional_provisional_allowance_mV': 1.0},
        'sha256': {item.name: digest(item) for item in (path/'net.xml', path/'erc.json',
                                                       path/'placement-drc.json', args.layout, BASELINE)},
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
