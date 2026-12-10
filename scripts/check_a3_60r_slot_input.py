"""Recheck the 60-ohm A3 slot input with the extracted VIN sheet and KiCad netlist.

Run with KiCad Python and the repo's NumPy, SciPy and Shapely dependencies.
The saved report also carries the VIN sheet meshes for replay of the DC analysis.
"""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pcbnew

from calculate_card_input_eight import loaded
from check_card_core_monitor_connectivity import read_netlist
from check_routed_card_input import check_input
from pcb_pdn_trace_network import solve, stack


MUX_RON_OHM = .050
EFUSE_RECOMMENDED_INPUT_V = 2.700
SENSE_TRACE_ALLOWANCE_V = .000010
# TPS2117 Table 6.5, with the installed 150k/100k ±1% divider and
# 50 nA maximum PR1 leakage drawn from the divider.
MUX_PRIORITY_SLOT_MIN_V = 1.08 * (1 + 151500 / 99000) + .05e-6 * 151500


def threshold_boundary(margin, low, high):
    """Find the zero of a monotonic margin across a valid model interval."""
    assert margin(low) <= 0 <= margin(high)
    while high - low > 1e-8:
        middle = (low + high) / 2
        if margin(middle) < 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def audit(source, xml, archived_xml, receipt, erc, drc):
    nets, parts = read_netlist(xml)
    assert (nets, parts) == read_netlist(archived_xml) and len(nets) == 425
    assert all(parts[ref][2] == 'MPZ1608Y600BTD25' for ref in ('FB3', 'FB4', 'FB5'))
    assert len(erc['sheets']) == 17 and all(not sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    assert parts['R134'][0].startswith('150k 1%') and parts['R135'][0].startswith('100k 1%')
    for name, pins in {
        'SLOT_3V3': {('C134', '1'), ('U33', '3'), ('U33', '5'), ('R134', '1')},
        'SLOT_PRIORITY_SENSE': {('R134', '2'), ('R135', '1'), ('U33', '4')},
        'SELECTED_3V3': {('TP33', '1'), ('R15', '1'), ('U2', '1'), ('U2', '5'), ('U33', '2')},
        'VIN_PROTECTED': {('TP7', '1'), ('NT8', '1'), ('U2', '6'), ('U5', '6')},
        'KELVIN_VIN_PROTECTED': {('NT8', '2'), ('R114', '1')},
        'SENSE_VIN_PROTECTED': {('R114', '2'), ('R115', '1'), ('U20', '9')},
        'INPUT_OK': {('TP35', '1'), ('U20', '16'), ('U4', '1')},
        'INPUT_FAULT_N': {('TP6', '1'), ('R15', '2'), ('U2', '4')},
        'GND': {('C134', '2'), ('R135', '2'), ('U2', '2'), ('U2', '8')},
    }.items():
        assert pins <= nets[name], name

    model = check_input(source, xml, receipt)
    corners = model['supply_corners'].copy()
    corners['relative_NT8_U5_GND_other_V'] = corners.pop('relative_C11_U5_GND_other_V')
    assert corners['TPS2117_Ron_engineering_ceiling_ohm'] == MUX_RON_OHM
    assert corners['sense_wire_allocation_V'] == SENSE_TRACE_ALLOWANCE_V
    assert model['fitted_input_parts']['U2'] == 'TPS259470ARPWR'
    transfer = np.array(model['VIN_positive_copper_transfer_mOhm']) * .001
    powers = np.array(model['constant_power_load_W'])
    thresholds = model['uv_thresholds_V']
    required_aux = model['minimum_U5_VIN_for_modeled_AUX_load_V']
    board = pcbnew.LoadBoard(str(source))
    layers = stack(source, board)
    assert board.GetCopperLayerCount() == 8

    def assess(pins, contact_ohm):
        contacts = [('J1', pin) for pin in pins]
        slot = solve(board, 'SLOT_3V3', contacts[0], [('U33', '3')], layers,
                     source_ports=contacts, contact_ohm=contact_ohm)
        assert slot['all_net_pad_nodes_in_resistor_model']
        slot_resistance = slot['transfer_mOhm'][0][0] * .001
        selected_resistance = slot_resistance + MUX_RON_OHM + model['SELECTED_3V3_copper_mOhm'] * .001
        common_resistance = selected_resistance + corners['input_switch_maximum_Ron_ohm']

        def point(source_V):
            available = source_V - corners['separate_GND_ripple_other_V']
            result = loaded(transfer + common_resistance, powers, thresholds,
                            required_aux, available_V=available)
            current = result['total_A']
            nt8 = result['VIN_V']['C11.1']
            u33 = available - current * slot_resistance
            u2 = available - current * selected_resistance
            u5 = result['VIN_V']['U5.6']
            return {
                'source_V': source_V,
                'load_A': current, 'U33_VIN1_V': u33, 'U2_IN_V': u2,
                'NT8_V': nt8, 'U5_VIN_V': u5,
                'margins_mV': {
                    'U33_priority': (u33 - MUX_PRIORITY_SLOT_MIN_V) * 1000,
                    'U2_min_recommended': (u2 - EFUSE_RECOMMENDED_INPUT_V) * 1000,
                    'U5_dropout': (u5 - required_aux) * 1000,
                    'NT8_hold': result['hold_margin_mV'] - SENSE_TRACE_ALLOWANCE_V * 1000,
                    'NT8_loaded_recovery': result['loaded_recovery_margin_mV'],
                },
            }

        baseline = point(corners['source_V'])
        baseline['positive_contact_A'] = {
            branch['port'][1]: abs(branch['transfer_current_A_per_target_A'][0]) * baseline['load_A']
            for branch in slot['branches'] if branch['kind'] == 'contact'
        }
        assert abs(sum(baseline['positive_contact_A'].values()) - baseline['load_A']) < 1e-7
        def recovery_margin(voltage):
            return point(voltage)['margins_mV']['NT8_loaded_recovery']

        source_floor = threshold_boundary(recovery_margin, 2.83, 3.2)
        at_recovery = point(source_floor)
        assert all(at_recovery['margins_mV'][gate] > 0
                   for gate in ('U33_priority', 'U2_min_recommended', 'U5_dropout', 'NT8_hold'))
        # At fixed downstream voltage the constant-power load draws the same
        # current. Adding upstream R shifts the boundary by exactly I * R.
        recovery_current = at_recovery['load_A']
        resistance_ceiling = max(0, corners['source_V'] - source_floor) / recovery_current * 1000
        return {
            'pins': pins, 'per_positive_contact_mOhm': contact_ohm * 1000,
            'slot_copper_and_contacts_mOhm': slot_resistance * 1000,
            'baseline': baseline, 'at_loaded_recovery_boundary': at_recovery,
            'upstream_source_floor_by_extra_series_mOhm': {
                str(resistance): source_floor + recovery_current * resistance / 1000
                for resistance in (0, 25, 50, 75, 100)
            },
            'max_extra_shared_series_mOhm_at_baseline_V': resistance_ceiling,
        }

    cases = {
        'X61_3_pins': assess(['2', '24', '52'], .05),
        'B1_5_pins': assess(['2', '24', '39', '41', '52'], .05),
        'X61_3_pins_aged_contact_sensitivity': assess(['2', '24', '52'], .10),
        **{f'X61_open_pin_{pin}': assess([other for other in ('2', '24', '52') if other != pin], .05)
           for pin in ('2', '24', '52')},
    }
    for case, key in [('X61_3_pins', 'X61_three_power_contacts'), ('B1_5_pins', 'B1_five_power_contacts')]:
        assert abs(cases[case]['baseline']['NT8_V'] - model['cases'][key]['loads']['VIN_V']['NT8.1']) < 1e-9

    components = {c.get('ref'): c for c in ElementTree.parse(xml).findall('./components/comp')}
    direct_caps = {
        ref: float(value[:-1]) * {'u': 1., 'n': .001}[value[-1]]
        for ref, pin in sorted(nets['VIN_PROTECTED'])
        if ref.startswith('C') and pin == '1' and (ref, '2') in nets['GND']
        and components[ref].find("./property[@name='dnp']") is None
        for value in [parts[ref][0].split()[0]]
    }
    nominal_uF = sum(direct_caps.values())
    slew = model['inrush_comparison']['TI_typical_Slew_V_per_ms']
    grids = receipt['meshes']
    mesh_difference = float(np.max(np.abs(np.array(grids[0]['transfer_mOhm'])
                                           - np.array(grids[1]['transfer_mOhm']))))
    return {
        'assembly': 'A3 60-ohm first article, baseline quote BOM',
        'checks': {'sheets': 17, 'erc': 0, 'drc': 0, 'unconnected': 0, 'schematic_parity': 0,
                   'archived_nets_and_fitted_part_metadata_matched': len(nets)},
        'components': model['fitted_input_parts'],
        'load_A_by_regulator_output': {'U3_CORE': .30, 'U4_IO': .10, 'U5_AUX': .12},
        'conditions': corners,
        'limits_V': {**thresholds, 'U33_VIN1_priority_min': MUX_PRIORITY_SLOT_MIN_V,
                     'U2_IN_min_recommended': EFUSE_RECOMMENDED_INPUT_V, 'U5_VIN_min': required_aux},
        'U5_margin_at_latest_NT8_DC_trip_mV': model['minimum_falling_dropout_margin_mV'],
        'load_W_by_VIN_target': model['constant_power_load_W'],
        'selected_copper_mOhm': model['SELECTED_3V3_copper_mOhm'],
        'vin_sheet': receipt,
        'vin_mesh_transfer_max_difference_mOhm': mesh_difference,
        'cases': cases,
        'inrush': {
            'direct_fitted_VIN_to_GND_capacitors_nominal_uF': direct_caps,
            'direct_VIN_nominal_uF': nominal_uF,
            'TI_approximate_slew_V_per_ms': slew,
            'nominal_capacitor_A': nominal_uF * slew / 1000,
            'cap_only_A_with_Cout_plus_20pct_CdVdt_minus_5pct': 1.2 * nominal_uF * slew / .95 / 1000,
            'R13_nominal_current_limit_A': model['inrush_comparison']['current_limit_nominal_A'],
        },
        'scope': ('Steady DC, constant-power load and positive contact paths. A separate 40 mV '
                  'return, ripple and other loss budget is applied once. Extra series resistance is common '
                  'and upstream of all contacts. The zero margin is a loaded recovery sizing corner, '
                  'not a cold-start, transient, sustained current or firmware qualification.'),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('source', 'netlist', 'archive-netlist', 'sheet-receipt', 'erc', 'drc', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.sheet_receipt.read_bytes())
    result = audit(args.source, args.netlist, args.archive_netlist, receipt.get('vin_sheet', receipt),
                   json.loads(args.erc.read_bytes()), json.loads(args.drc.read_bytes()))
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
