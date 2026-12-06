"""Check B1 Mini power delivery to the routed A3 card, using KiCad Python."""
import argparse
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pcbnew as pcb

from calculate_card_input_eight import loaded
from check_routed_card_input import ROOT, SOURCE, check_input
from pcb_pdn_trace_network import solve, stack


BENCH = ROOT / 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb'
PINS = ('2', '24', '39', '41', '52')
TEMPERATURE_C = 60
SHUNT_TCR_PER_K = 75e-6
CONTACT_OHM = .055
AGED_CONTACT_OHM = .075
MAX_CONTACT_A = .50
LED_A = .002
A3_ALLOCATION_A = .70
JP1_TARGET_V = 3.35
JP1_TOLERANCE = .01


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_bench(a3_netlist, sheet_receipt=None):
    card = check_input(SOURCE, a3_netlist, sheet_receipt)
    bench_digest = digest(BENCH)
    report_path = BENCH.with_name('routing-report.json')
    report = json.loads(report_path.read_bytes())
    assert report['source_sha256'] == bench_digest
    assert all(report['drc'][key] == 0 for key in ('violations', 'unconnected', 'schematic_parity'))

    bench = pcb.LoadBoard(str(BENCH))
    shunt = bench.FindFootprintByReference('R7')
    with BENCH.with_name('bom.csv').open(encoding='utf-8-sig') as f:
        parts = {row['Reference']: row for row in csv.DictReader(f)}
    assert parts['R7']['MPN'] == 'WSLP1206R0100FEA'
    assert shunt.GetValue() == parts['R7']['Value'] == '0.01 1% 1W'
    assert bench.FindFootprintByReference('JM1').GetValue() == parts['JM1']['Value'] == 'TE_2041262-1'
    assert bench.FindFootprintByReference('R12').GetValue() == '2.2k'
    shunt_input_net = shunt.FindPadByNumber('1').GetNetname()
    for ref, number in [('JP1', '2'), ('TP8', '1')]:
        assert bench.FindFootprintByReference(ref).FindPadByNumber(number).GetNetname() == shunt_input_net
    for ref, pins in [('JM1', PINS), ('TP9', ('1',)), ('R7', ('2',)), ('R12', ('1',))]:
        assert all(bench.FindFootprintByReference(ref).FindPadByNumber(pin).GetNetname() == 'M_3V3' for pin in pins)

    # Existing report uses JP1's plated land and already budgets the full return
    # path to the worst JM1 solder land. Reuse it with a matching source PCB.
    forward = next(row for row in report['power'] if row['rail'] == 'M_3V3')
    ground = next(row for row in report['return_plane'] if row['dut'] == 'JM1')
    assert {row['pin'] for row in forward['socket_paths']} == set(PINS)
    copper_scale = (1 + .00393 * (TEMPERATURE_C - 20)) * (35 / 30) / .95
    jp1_ohm = forward['input_copper_20C_ohm'] * copper_scale
    conservative_led_ohm = forward['worst_copper_20C_ohm'] * copper_scale
    ground_copper_ohm = ground['bound_total_ground_drop_V'] / ground['aggregate_profile_A']
    shunt_hot_ohm = .01 * (1 + .01 + SHUNT_TCR_PER_K * (TEMPERATURE_C - 25))
    shunt_heat_shift_ohm = .01 * .005 + .0005  # Vishay solder-heat test limit, sensitivity allowance
    shunt_budget_ohm = shunt_hot_ohm + shunt_heat_shift_ohm
    bench_out = solve(bench, 'M_3V3', ('R7', '2'), [('JM1', n) for n in PINS], stack(BENCH, bench),
                      rho=1.724e-8 * (1 + .00393 * (TEMPERATURE_C - 20)), outer_copper_mm=.030,
                      inner_copper_mm=.013, via_wall_m=.000020)
    a3 = pcb.LoadBoard(str(SOURCE))
    pickup = a3.FindFootprintByReference('C134')
    assert pickup.FindPadByNumber('1').GetNetname() == 'SLOT_3V3'
    assert pickup.FindPadByNumber('2').GetNetname() == 'GND'
    card_ports = [('J1', n) for n in PINS] + [('C134', '1')]
    edge = solve(a3, 'SLOT_3V3', ('U33', '3'), card_ports,
                 stack(SOURCE, a3))
    for network in (bench_out, edge):
        assert network['all_net_pad_nodes_in_resistor_model']
        assert network['native_source_connected'] == network['native_total']

    bench_transfer = np.array(bench_out['transfer_mOhm']) * .001
    card_transfer = np.array(edge['transfer_mOhm']) * .001
    # Z maps each pin's current to the drop through both positive copper
    # networks plus that pin's mating resistance. Each active branch has the
    # same end-to-end voltage. Inactive pins carry zero mating current.
    copper_transfer = bench_transfer + card_transfer[:len(PINS), :len(PINS)]
    vin_transfer = np.array(card['VIN_positive_copper_transfer_mOhm']) * .001
    conditions = card['supply_corners']
    selected_ohm = (conditions['TPS2117_Ron_engineering_ceiling_ohm']
                    + conditions['TPS2553_DBV_maximum_Ron_ohm']
                    + card['SELECTED_3V3_copper_mOhm'] * .001)
    b1_copper_and_shunt_ohm = jp1_ohm + shunt_budget_ohm + ground_copper_ohm
    led_drop_V = LED_A * (conservative_led_ohm + shunt_budget_ohm + ground_copper_ohm)

    def evaluate(pins, terminal_V, ground_contact_ohm=CONTACT_OHM, pin_contact_ohm=None):
        contacts = pin_contact_ohm if pin_contact_ohm is not None else [ground_contact_ohm] * len(pins)
        b1_series_ohm = b1_copper_and_shunt_ohm + ground_contact_ohm
        pending = [PINS.index(pin) for pin in pins]
        branches = copper_transfer[np.ix_(pending, pending)] + np.diag(contacts)
        conductance = np.linalg.solve(branches, np.ones(len(pins)))
        effective_ohm = 1 / sum(conductance)
        proportions = conductance * effective_ohm
        assert min(proportions) >= 0 and np.allclose(branches @ proportions, effective_ohm)
        base = terminal_V - conditions['separate_GND_ripple_other_V'] - led_drop_V
        point = loaded(vin_transfer + selected_ohm + b1_series_ohm + effective_ohm,
                       np.array(card['constant_power_load_W']), card['uv_thresholds_V'],
                       card['minimum_U5_VIN_for_modeled_AUX_load_V'], available_V=base)
        amps = point['total_A']
        card_pickup_r = effective_ohm - card_transfer[-1, pending] @ proportions
        # At .70 A the LED can add shunt current, though it does not use
        # the Mini Card mating contacts.
        return {
            'active_power_pins': pins,
            'JP1_V': terminal_V,
            'power_contact_resistance_ohm_by_pin': dict(zip(pins, contacts)),
            'ground_contact_resistance_ohm': ground_contact_ohm,
            'positive_route_and_mating_mOhm': effective_ohm * 1000,
            'A3_load_A': amps,
            'R7_A_including_LED_upper_allowance': amps + LED_A,
            'R7_drop_mV_at_hot_and_solder_heat_budget': (amps + LED_A) * shunt_budget_ohm * 1000,
            'C134_1_V_with_A3_global_reserve': float(base - amps * (b1_series_ohm + card_pickup_r)),
            'modeled_NT8_1_V': point['VIN_V']['C11.1'],
            'NT8_recovery_margin_mV': point['loaded_recovery_margin_mV'],
            'peak_Pin_A_at_0p70A_card_allocation': float(max(proportions) * A3_ALLOCATION_A),
            'pin_fractions': dict(zip(pins, proportions.tolist())),
        }

    low_V = JP1_TARGET_V * (1 - JP1_TOLERANCE)
    healthy = evaluate(PINS, low_V)
    aged = evaluate(PINS, low_V, AGED_CONTACT_OHM)
    single_open = [evaluate(pins, low_V) for pins in combinations(PINS, 4)]
    only_one = [evaluate((pin,), low_V) for pin in PINS]
    # Maximize any one branch's share by minimizing that branch resistance
    # while raising every other active contact to the aged budget.
    unequal = [evaluate(pins, low_V, AGED_CONTACT_OHM, [0.0 if pin == low_pin else AGED_CONTACT_OHM for pin in pins])
               for pins in [PINS, *combinations(PINS, 4)] for low_pin in pins]
    unequal_worst = max(unequal, key=lambda case: case['peak_Pin_A_at_0p70A_card_allocation'])
    assert max(case['peak_Pin_A_at_0p70A_card_allocation'] for case in [healthy, aged, *single_open]) < MAX_CONTACT_A
    assert min(case['NT8_recovery_margin_mV'] for case in [healthy, aged, *single_open]) > 0
    assert min(case['peak_Pin_A_at_0p70A_card_allocation'] for case in only_one) > MAX_CONTACT_A
    assert unequal_worst['peak_Pin_A_at_0p70A_card_allocation'] > MAX_CONTACT_A
    assert healthy['R7_A_including_LED_upper_allowance'] < MAX_CONTACT_A
    assert digest(BENCH) == bench_digest
    assert digest(SOURCE) == card['board_sha256']
    return {
        'A3_PCB_sha256': card['board_sha256'],
        'A3_schematic_connectivity_sha256': card['net_connectivity_sha256'],
        'A3_VIN_distribution_model': card['VIN_distribution_model'],
        'B1_PCB_sha256': bench_digest,
        'B1_routing_report_sha256': digest(report_path),
        'R7_MPN': parts['R7']['MPN'],
        'JM1_value': parts['JM1']['Value'],
        'assumptions': {
            'JP1_measurement': 'JP1.2 to JP1.1 on the carrier PCB, at the terminal block solder lands under load',
            'JP1_3V3_target_V': JP1_TARGET_V, 'JP1_relative_tolerance': JP1_TOLERANCE,
            'B1_temperature_C': TEMPERATURE_C, 'B1_inner_Cu_um': 13, 'B1_outer_Cu_um': 30,
            'B1_via_wall_um': 20, 'width_factor': .95,
            'hot_shunt_ohm': shunt_hot_ohm, 'added_shunt_solder_heat_shift_ohm': shunt_heat_shift_ohm,
            'B1_JP1_to_R7_copper_ohm': jp1_ohm, 'B1_ground_copper_ohm': ground_copper_ohm,
            'mating_resistance_per_power_contact_ohm': CONTACT_OHM,
            'ground_budget_basis': 'One equivalent contact for voltage accounting. All grounds are required for operation.',
            'contact_current_rating_A': MAX_CONTACT_A, 'B1_LED_upper_current_A': LED_A,
            'initial_B1_Mini_measured_R7_current_ceiling_A': MAX_CONTACT_A,
            'A3_load_model_power_W': card['constant_power_load_W'],
            'A3_GND_ripple_other_reserve_V': conditions['separate_GND_ripple_other_V'],
        },
        'all_pins': healthy, 'all_pins_aged_contact_sensitivity': aged,
        'one_open_power_pin': single_open, 'only_one_power_pin': only_one,
        'unequal_contact_worst': unequal_worst,
        'unequal_contact_cases_evaluated': len(unequal),
        'JP1_3p003V_DC_stress': evaluate(PINS, 3.003),
        'scope': 'Static only. A3 and B1 copper networks idealize pad spreading. The large return budget '
                 'uses one ground contact and the B1 worst modeled return copper path. Cable/PSU dynamics, '
                 'contact wear and unequal contact resistance beyond the modeled cases require measurement.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a3-netlist', required=True, type=Path)
    parser.add_argument('--a3-sheet-receipt', type=Path, help='DC sheet extraction matching the A3 PCB')
    parser.add_argument('--output', required=True, type=Path)
    options = parser.parse_args()
    receipt = json.loads(options.a3_sheet_receipt.read_bytes()) if options.a3_sheet_receipt else None
    data = check_bench(options.a3_netlist, receipt)
    options.output.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')
