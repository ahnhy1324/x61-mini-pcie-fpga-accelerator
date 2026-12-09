"""Calculate the external USB power budget from the A3 XML netlist and copper receipt."""
import argparse
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from xml.etree import ElementTree


def nominal_uf(components, refs):
    total = 0.0
    for ref in refs:
        value = components[ref].findtext('value').split()[0]
        total += float(value[:-1]) * {'u': 1.0, 'n': .001}[value[-1]]
    return total


def calculate(board, netlist, copper):
    digest = sha256(board.read_bytes()).hexdigest()
    assert copper['board_sha256'] == digest
    xml = ElementTree.parse(netlist).getroot()
    components = {x.get('ref'): x for x in xml.findall('components/comp')}
    nets = {x.get('name'): {(p.get('ref'), p.get('pin')) for p in x.findall('node')}
            for x in xml.findall('nets/net')}
    switch = components['U31'].findtext('value')
    if switch == 'TPS2553DBVR':
        pin_in, pin_out, pin_en, pin_ilim, pin_fault, pin_gnd = '1', '6', '3', '5', '4', '2'
        switch_ron = .135
    else:
        assert switch in {'TPS2553DRVR', 'TPS2553DRVT'}, switch
        pin_in, pin_out, pin_en, pin_ilim, pin_fault, pin_gnd = '6', '1', '4', '2', '3', '5'
        switch_ron = .150
        assert ('U31', '7') in nets['GND']
    assert components['U32'].findtext('value') == 'TPS62162DSGR'
    assert components['U33'].findtext('value') == 'TPS2117DRLR'
    for name, connections in {
        'USB_CC_HIGH_N': [('U12', '7'), ('U30', '1')],
        'USB_PWREN_N': [('U41', '4'), ('U30', '6')],
        'USB_VBUS_5V': [('U31', pin_in)],
        'USB_MAIN_EN': [('U30', '4'), ('U31', pin_en)],
        'USB_MAIN_FAULT_N': [('U31', pin_fault)],
        'USB_ILIM': [('R131', '1'), ('U31', pin_ilim)],
        'USB_SWITCHED_5V': [('U31', pin_out), ('U32', '2'), ('U32', '3'),
                            ('C132', '1'), ('C137', '1'), ('C139', '1')],
        'USB_MAIN_3V3': [('L4', '2'), ('U32', '6'), ('U33', '6'),
                        ('C133', '1'), ('C138', '1')],
    }.items():
        assert set(connections) <= nets[name], name
    assert {('R131', '2'), ('U31', pin_gnd)} <= nets['GND']
    resistance, tolerance = components['R131'].findtext('value').split()[:2]
    r_kohm = float(resistance.removesuffix('k'))
    fraction = float(tolerance.removesuffix('%')) / 100
    assert .01 >= fraction >= 0 and 15 <= r_kohm * (1 - fraction) <= r_kohm * (1 + fraction) <= 232
    limit_min = 25.230 / (r_kohm * (1 + fraction))**1.016
    limit_max = 22.980 / (r_kohm * (1 - fraction))**.94
    limit_nom = 23.950 / r_kohm**.977

    output_current = .70
    output_nominal = 3.3
    output_min = output_nominal * .97
    output_max = output_nominal * 1.03
    bridge_reserve = .100
    return_reserve = .040
    output_r = min(copper['mesh'], key=lambda x: x['mesh_area_mm2'])['effective_U32_VOS_to_U33_6_mOhm'] / 1000
    matrix = copper['VBUS_connector_to_main_and_aux_mOhm']
    upstream_r = (matrix[0][0] + copper['switched_5V_mOhm']) / 1000 + switch_ron
    # Place the separate bridge/CC allocation on the larger shared forward drop.
    upstream_misc_drop = bridge_reserve * max(matrix[0][1:]) / 1000
    main_cap = nominal_uf(components, ('C132', 'C137', 'C139'))
    output_cap = nominal_uf(components, ('C133', 'C135', 'C138'))
    direct_attach = ('C90', 'C131')
    bridge_switch = components['U40'].findtext('value')
    bridge_details = {}
    if bridge_switch == 'TPS22919DCKR':
        assert {('U40', '1'), ('U40', '3'), ('C93', '1')} <= nets['USB_VBUS_5V']
        assert {('U40', '2'), ('C93', '2')} <= nets['GND']
        assert {('U40', '5'), ('R43', '2')} == nets['USB_BRIDGE_QOD']
        assert {('U40', '6'), ('U11', '40'), ('R43', '1')} <= nets['USB_BRIDGE_5V']
        assert any(name.startswith('unconnected-') and pins == {('U40', '4')}
                   for name, pins in nets.items())
        direct_attach += ('C93',)
        # Use the larger of the two datasheet RON limits at 5.0 V and 3.6 V.
        bridge_ron = .250
        bridge_copper = (matrix[1][1] + copper['U40_output_to_FT232H_VREGIN_mOhm']) / 1000
        bridge_cap = nominal_uf(components, ('C94', 'C95'))
        bridge_details = {
            'U40_orderable_mpn': bridge_switch,
            'U40_Ron_screen_ohm': bridge_ron,
            'U40_typical_5V_slew_V_per_ms': 3.2,
            'U40_typical_capacitor_charge_A': .0032 * bridge_cap,
            'R43_QOD_ohm': 100,
            'U40_typical_QOD_ohm': 24,
            'U40_nominal_powered_QOD_90_to_10_ms': 2.2 * 124 * bridge_cap / 1000,
        }
    else:
        assert bridge_switch == 'TPS22918DBVR', bridge_switch
    cases = []
    for vbus in (4.4, 4.5, 4.75, 5.0):
        available = vbus - return_reserve - upstream_misc_drop
        for efficiency in (.75, .80, .85):
            power = output_max * output_current / efficiency
            discriminant = available**2 - 4 * upstream_r * power
            assert discriminant > 0
            current = 2 * power / (available + sqrt(discriminant))
            vin = available - current * upstream_r
            case = {'J3_VBUS_V': vbus, 'assumed_buck_efficiency': efficiency,
                          'buck_input_V': vin, 'U31_input_branch_A': current,
                          'port_with_bridge_allocation_A': current + bridge_reserve,
                          'U31_minimum_limit_margin_A': limit_min - current,
                          'U32_PWM_accuracy_condition_met': vin >= output_max + 1.0,
                          'U33_VIN2_screen_V': output_min - output_current * output_r - return_reserve}
            if bridge_details:
                case['FT232H_VREGIN_screen_V'] = (vbus - return_reserve
                    - bridge_reserve * (bridge_copper + bridge_ron)
                    - current * matrix[1][0] / 1000)
            cases.append(case)
    return {
        'board_sha256': digest, 'output_allocation_A': output_current,
        'U31_orderable_mpn': switch, 'U31_max_Ron_ohm': switch_ron,
        'bridge_and_CC_allocation_A': bridge_reserve, 'return_and_ripple_allowance_each_side_V': return_reserve,
        'U31_IOS_A': [limit_min, limit_nom, limit_max], 'U31_fault_limit_plus_bridge_allocation_A': limit_max + bridge_reserve,
        'U32_output_voltage_PWM_screen_V': [output_min, output_max], 'U32_PWM_accuracy_required_input_V': output_max + 1.0,
        'direct_attach_nominal_uF': nominal_uf(components, direct_attach),
        **bridge_details,
        'bridge_after_U40_nominal_uF': nominal_uf(components, ('C94', 'C95')),
        'main_after_U31_nominal_uF': main_cap, 'buck_output_nominal_uF': output_cap,
        'typical_U32_capacitor_only_charge_demand_A': output_cap * .025,
        'scope': 'Static copper and efficiency sensitivity. The switch limit plus bridge allocation is a static sum. '
                 'The 25 mV/us typical output ramp demands C*dV/dt at the output; it does not predict USB inrush. '
                 'Measure cable droop, current-limit overshoot, U32 startup, native USB current and JTAG operation.',
        'cases': cases,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('board', 'netlist', 'copper', 'output'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    copper = json.loads(args.copper.read_bytes())
    if 'USB_copper' in copper:
        copper = copper['USB_copper'][1]
    result = calculate(args.board, args.netlist, copper)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
