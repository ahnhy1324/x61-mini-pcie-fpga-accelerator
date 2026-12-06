"""Check the routed A3 input feed using its fitted parts and saved copper.

Run with KiCad's Python. The calculation reads the PCB and simulates positive
copper and bounded loads. It requires separate measurements of host impedance,
inrush and regulator startup to verify the installed card.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree

from pcb_pdn_trace_network import solve, stack
from pcb_supply_connectivity import audit as audit_supply
import numpy as np
import pcbnew as pcb

from calculate_card_input_eight import CONDITIONS, LOADS, loaded
from card_power_design import INPUT_RESISTOR_ERRORS, design_limits, regulator_limits, threshold_limits


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
PORTS = [('U3', '6'), ('U4', '6'), ('U5', '6'), ('NT8', '1')]
INPUT_TOP = {
    'TNPW040257K6BEED': (57600, .0002, .01),
    'RN73R1ETTP5832B25': (58300, .0005, .05),
}


def check_input(source, netlist, sheet_receipt=None):
    digest = sha256(source.read_bytes()).hexdigest()
    board = pcb.LoadBoard(str(source))
    layers = stack(source, board)

    xml = ElementTree.fromstring(netlist.read_bytes())
    assert source.with_suffix('.kicad_sch').name == xml.findtext('./design/source').replace('\\', '/').rsplit('/', 1)[-1]
    components = {node.get('ref'): node for node in xml.findall('./components/comp')}
    top_mpn = components['R114'].findtext("./fields/field[@name='MPN']")
    top_ohm, solder_fraction, solder_ohm = INPUT_TOP[top_mpn]
    fitted = {'U2': 'TPS2553DBVR', 'U33': 'TPS2117DRLR', 'R13': 'RC0402FR-0730K1L',
              'R114': top_mpn, 'R115': 'RNCF0402TKY10K0'}
    for ref, mpn in fitted.items():
        component = components[ref]
        footprint = board.FindFootprintByReference(ref)
        assert component.findtext("./fields/field[@name='MPN']") == mpn, ref
        assert component.findtext('value') == footprint.GetValue(), ref

    selected = solve(board, 'SELECTED_3V3', ('U33', '2'), [('U2', '1')], layers)
    assert components['R114'].findtext('value').split()[0] == f'{top_ohm / 1000:g}k'
    if sheet_receipt is None:
        if any(zone.GetNetname() == 'VIN_PROTECTED' and not zone.GetIsRuleArea() for zone in board.Zones()):
            raise ValueError('VIN_PROTECTED has copper zones. Supply the matching VIN sheet extraction.')
        vin = solve(board, 'VIN_PROTECTED', ('U2', '6'), PORTS, layers)
        assert vin['all_net_pad_nodes_in_resistor_model']
        assert vin['native_source_connected'] == vin['native_total']
        transfer_mohm = np.asarray(vin['transfer_mOhm'])
    else:
        assert sheet_receipt['board_sha256'] == digest
        assert sheet_receipt['net'] == 'VIN_PROTECTED' and sheet_receipt['source'] == ['U2', '6']
        assert sheet_receipt['ports'] == [list(port) for port in PORTS]
        grids = sorted(sheet_receipt['meshes'], key=lambda row: row['max_triangle_area_mm2'])
        assert len(grids) >= 2 and grids[0]['max_triangle_area_mm2'] < grids[1]['max_triangle_area_mm2']
        assert all(row['KCL_residual_A'] < 1e-5 for row in grids)
        transfer_mohm = np.asarray(grids[0]['transfer_mOhm'])
        assert transfer_mohm.shape == (len(PORTS), len(PORTS)) and np.isfinite(transfer_mohm).all()
        np.testing.assert_allclose(transfer_mohm, transfer_mohm.T, atol=2e-5, rtol=0)
        np.linalg.cholesky(transfer_mohm)
        connected = audit_supply(board, 'VIN_PROTECTED', ('U2', '6'), include_groups=False)
        assert connected['pass'], connected['disconnected_pads']
    transfer = transfer_mohm * .001
    selected_copper = selected['transfer_mOhm'][0][0]
    threshold = threshold_limits(top_ohm, top_error=.001 + 65 * 25e-6 + solder_fraction + solder_ohm / top_ohm,
                                 bottom_error=INPUT_RESISTOR_ERRORS['R115'])
    regulators = design_limits()['regulators']
    regulators['CORE'] = regulator_limits(8724.9, 10000, .004,
                                          (8660 * .00215 + 64.9 * .028 + .05) / 8724.9, .001)
    required_aux = regulators['AUX']['maximum_dc'] + .008 + .12066 * (.100 + .04 * (1 + .00393 * 65))
    powers = np.array([regulators[rail]['maximum_dc'] * LOADS[rail] / CONDITIONS['efficiency_floor']
                       + CONDITIONS['overhead_W'] / 4 for rail in ('CORE', 'IO', 'AUX')]
                      + [CONDITIONS['overhead_W'] / 4])
    cases = {}
    sources = [('X61_three_power_contacts', ('2', '24', '52')),
               ('B1_five_power_contacts', ('2', '24', '39', '41', '52'))]
    for name, pins in sources:
        contacts = [('J1', pin) for pin in pins]
        slot = solve(board, 'SLOT_3V3', contacts[0], [('U33', '3')], layers,
                     source_ports=contacts, contact_ohm=CONDITIONS['contact_per_pin_ohm'])
        for network in (slot, selected):
            assert network['all_net_pad_nodes_in_resistor_model']
            assert network['native_source_connected'] == network['native_total']
        slot_copper = slot['transfer_mOhm'][0][0]
        common = (slot_copper + selected_copper) * .001 + .050 + .135
        point = loaded(transfer + common, powers, threshold, required_aux)
        # The legacy solver labels port four C11. This board senses it at NT8.
        point['VIN_V']['NT8.1'] = point['VIN_V'].pop('C11.1')
        cases[name] = {'contact_ports': contacts, 'slot_contact_and_copper_mOhm': slot_copper, 'loads': point}

    bank = {'C7': 22., 'C11': 22., 'C16': 22., 'C20': 10., 'C148': .1, 'C149': .22,
            'C150': .1, 'C151': .1}
    for ref, capacitance in bank.items():
        footprint = board.FindFootprintByReference(ref)
        number = footprint.GetValue().split()[0]
        actual = float(number[:-1]) * {'u': 1., 'n': .001}[number[-1]]
        assert abs(actual - capacitance) < 1e-10
        assert footprint.FindPadByNumber('1').GetNetname() == 'VIN_PROTECTED'
    nominal_uF = sum(bank.values())
    limit_A = .786
    full_load_A = max(case['loads']['total_A'] for case in cases.values())
    mismatch = float(.7 * max(transfer[2] - transfer[3]))
    assert sha256(source.read_bytes()).hexdigest() == digest
    # Hash the input pin assignments, independent of the XML export timestamp and path.
    net_pins = sorted((net.get('name'), sorted((node.get('ref'), node.get('pin')) for node in net.findall('node')))
                      for net in xml.findall('./nets/net'))
    return {
        'board_sha256': digest, 'net_connectivity_sha256': sha256(json.dumps(net_pins).encode()).hexdigest(),
        'fitted_input_parts': fitted, 'supply_corners': CONDITIONS,
        'regulator_voltage_corners': regulators, 'uv_thresholds_V': threshold, 'transfer_ports': PORTS,
        'constant_power_load_W': powers.tolist(),
        'VIN_positive_copper_transfer_mOhm': transfer_mohm.tolist(),
        'VIN_distribution_model': 'copper_sheet_with_via_barrels' if sheet_receipt is not None else 'track_centerline',
        'SELECTED_3V3_copper_mOhm': selected_copper, 'cases': cases,
        'maximum_0p70A_pickup_to_U5_drop_mV': mismatch * 1000,
        'minimum_U5_VIN_for_modeled_AUX_load_V': required_aux,
        'minimum_falling_dropout_margin_mV': (threshold['minimum_fall'] - mismatch - .005 - .000010
                                              - required_aux) * 1000,
        'inrush_comparison': {
            'fitted_bank_nominal_uF': bank, 'comparison_capacitance_uF': [nominal_uF, 1.2 * nominal_uF],
            'minimum_switch_limit_A': limit_A, 'full_steady_load_A': full_load_A,
            'slew_mV_per_us_at_limit_plus_steady_load': [(limit_A - full_load_A) * 1000 / cap
                                                        for cap in (nominal_uF, 1.2 * nominal_uF)],
            'ideal_charge_ms_to_3p3V_at_minimum_limit_no_other_load': 3.3 * nominal_uF / limit_A / 1000,
            'scope': 'C*dV/dt sensitivity only. The bank starts charging before the bucks enable. '
                     'Effective capacitance, switch current, overlap with other loads and host impedance are unmeasured.',
        },
        'scope': ('VIN sheet extraction when supplied, otherwise trace centerlines. Slot and mux use trace centerlines. '
                 'Both models idealize pad and annulus contacts and use bounded static constant-power loads and '
                  'allocated return and ripple drops. These are calculated host scenarios.'),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', type=Path, required=True, help='KiCad XML export of the paired A3 schematic')
    parser.add_argument('--sheet-receipt', required=True, type=Path,
                        help='DC sheet extraction matching the routed A3 board and VIN ports')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    receipt = json.loads(args.sheet_receipt.read_bytes())
    result = check_input(SOURCE, args.netlist, receipt)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
