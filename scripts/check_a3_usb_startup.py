"""Check the active A3 USB interlock and size the first-article startup captures."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

from a3_usb_charge_overlap import charging_screen
from check_card_capacitors import interpolate


ROOT = Path(__file__).resolve().parents[1]
INPUT_CAPS = ('C132', 'C137', 'C139')
OUTPUT_CAPS = ('C133', 'C135', 'C138')
CC = (
    ('unattached', 1, 1),
    ('default', 1, 0),
    ('1.5 A', 0, 1),
    ('3.0 A', 0, 0),
)
EXACT_NETS = {
    'USB_CC_HIGH_N': 'R41.2 TP14.1 U12.7 U30.1',
    'USB_CC_OUT2': 'R42.2 TP15.1 U12.8',
    'FT_PWREN_N': 'R52.2 U11.32 U41.2',
    'USB_PWREN_N': 'R55.2 TP16.1 U30.6 U41.4',
    'USB_SLEEP_N': 'R53.1 U11.33 U17.6',
    'USB_MAIN_EN': 'R130.1 TP30.1 U30.4 U31.4',
    'USB_DM_PORT': 'D4.2 D4.9 J3.A7 J3.B7 R45.1',
    'USB_DM': 'R45.2 U11.6',
    'USB_DP_PORT': 'D4.1 D4.10 J3.A6 J3.B6 R44.1',
    'USB_DP': 'R44.2 U11.7',
    'USB_EECS': 'R51.2 U11.45 U14.1',
    'USB_EECLK': 'R50.2 U11.44 U14.2',
    'USB_EEDATA': 'R48.2 U11.43 U14.3',
    'USB_EEDO': 'R48.1 R49.2 U14.4',
    'USB_SWITCHED_5V': 'C132.1 C137.1 C139.1 U31.1 U32.2 U32.3',
    'USB_BUCK_SW': 'L4.1 U32.7',
    'USB_MAIN_3V3': 'C133.1 C135.1 C138.1 L4.2 R137.1 TP32.1 U32.6 U33.6',
    'USB_MAIN_FAULT_N': 'R132.2 TP31.1 U31.3',
    'USB_ILIM': 'R131.1 U31.2',
}
REQUIRED_NETS = {
    'GND': 'R130.2 R131.2 R137.2 U12.3 U12.10 U12.11 U14.5 U14.9 U30.2 U31.5 U31.7 U41.3',
    'USB_VBUS_5V': 'C90.1 C93.1 C131.1 D5.1 J3.A4 J3.A9 J3.B4 J3.B9 TP12.1 U31.6 U40.1 U40.3',
    'USB_AUX3V3': 'R41.1 R42.1 R55.1 U12.12 U30.3 U30.5',
    'USB_FT3V3': 'C109.1 R49.1 R50.1 R51.1 R52.1 U14.8 U41.5',
    'SELECTED_3V3': 'C136.1 C168.1 C19.1 TP33.1 U2.1 U2.5 U33.2 U33.7',
    'VIN_PROTECTED': 'C7.1 C11.1 C16.1 C20.1 C21.1 C148.1 C149.1 C150.1 C151.1 C169.1 NT8.1 TP7.1 U2.6',
    '/power/U2_DVDT': 'C167.1 U2.7',
}
MPNS = {
    'U11': 'FT232HQ', 'U12': 'TUSB320LAIRWBR', 'U14': '93LC56BT-E/MNY',
    'U30': 'SN74LVC1G98DCKR', 'U31': 'TPS2553DRVT', 'U32': 'TPS62162DSGR',
    'U33': 'TPS2117DRLR', 'U40': 'TPS22919DCKR', 'U41': 'SN74LVC1G07DCKR',
    'U2': 'TPS259470ARPWR',
}


def check_connections(root):
    nets = {n.get('name'): {'{}.{}'.format(p.get('ref'), p.get('pin')) for p in n.findall('node')}
            for n in root.findall('nets/net')}
    for name, pins in EXACT_NETS.items():
        if nets.get(name) != set(pins.split()):
            raise ValueError(f'{name}: unexpected connections {sorted(nets.get(name, ()))!r}')
    for name, pins in REQUIRED_NETS.items():
        missing = set(pins.split()) - nets.get(name, set())
        if missing:
            raise ValueError(f'{name}: missing {sorted(missing)!r}')
    for pin in ('U12.5', 'U14.6', 'U14.7'):
        if not any(name.startswith('unconnected-') and connected == {pin}
                   for name, connected in nets.items()):
            raise ValueError(f'{pin}: expected an explicit NC')


def dynamic_cap(voltage, parts, allowance=1):
    return allowance * sum(part['nominal_uf'] * (1 + interpolate(points, voltage) / 100)
                           for part, points in parts)


def charge(voltage, parts, allowance=1):
    # Integrate differential capacitance over the bias excursion.
    knots = sorted({0, voltage} | {v for _, points in parts for v, _ in points if 0 < v < voltage})
    c = [dynamic_cap(v, parts, allowance) for v in knots]
    return sum((b-a)*(lo+hi)/2 for a,b,lo,hi in zip(knots, knots[1:], c, c[1:]))


def capacitor_bank(components, cap_curves, refs):
    parts = [cap_curves[components[ref].findtext("fields/field[@name='MPN']")] for ref in refs]
    return [(part, next(curve['points'] for curve in part['curves'] if curve['kind'] == 'DCBias'))
            for part in parts]


def run(netlist, cap_curves, *, include_overlap=False):
    root = ElementTree.parse(netlist).getroot()
    components = {c.get('ref'): c for c in root.findall('components/comp')}
    def mpn(ref):
        comp = components[ref]
        if comp.find("property[@name='dnp']") is not None:
            raise ValueError(f'{ref}: device must be fitted')
        return comp.findtext("fields/field[@name='MPN']") or comp.findtext('value')

    for ref, expected in MPNS.items():
        if mpn(ref) != expected:
            raise ValueError(f'{ref}: expected {expected}, observed {mpn(ref)}')
    check_connections(root)
    fitted_r131 = '30.1k'
    for ref, value in {'R130': '4.7k', 'R131': fitted_r131, 'R137': '10k',
                       'R48': '2k', 'R49': '10k', 'R50': '10k', 'R51': '10k',
                       'R52': '10k', 'R55': '10k'}.items():
        if components[ref].findtext('value').split()[:2] != [value, '1%']:
            raise ValueError(f'{ref}: unexpected resistance or tolerance')

    for ref in (*INPUT_CAPS, *OUTPUT_CAPS):
        mpn(ref)
    cin, cout = (capacitor_bank(components, cap_curves, refs) for refs in (INPUT_CAPS, OUTPUT_CAPS))
    if mpn('C167') != 'GRM1555C1H681JA01D' or mpn('L4') != 'DFE201610P-2R2M=P2':
        raise ValueError('Revisit dV/dt and dropout assumptions after changing C167 or L4')
    r131_kohm = float(fitted_r131.removesuffix('k'))
    design_limit_min = 25.230 / (r131_kohm * 1.01)**1.016
    slope_v_per_us = 0.025
    gate = [
        {'cc_state': mode, 'OUT1': out1, 'OUT2': out2, 'PWREN_N': pwren,
         'expected_U31_EN': int(not (out1 or pwren))}
        for mode, out1, out2 in CC for pwren in (0, 1)
    ]
    input_cases = []
    for vin in (3.0, 3.4, 3.8, 4.2, 4.55, 4.75):
        q_in = charge(vin, cin)
        input_cases.append({
            'U32_VIN_V': vin,
            'Cin_typical_uF': dynamic_cap(vin, cin),
            'Cin_charge_from_0_uC': q_in,
            'Cin_ideal_charge_time_at_min_ILIM_us': q_in / design_limit_min,
        })
    output_cases = []
    for vout in (.5, 1.0, 1.6, 2.0, 2.7, 3.0, 3.3):
        cap_out = dynamic_cap(vout, cout)
        capacitor_current = cap_out * slope_v_per_us
        output_cases.append({
            'U32_VOUT_V': vout,
            'Cout_typical_uF': cap_out,
            'Cout_typical_current_A_at_25mV_per_us': capacitor_current,
            'Cout_illustrative_upper_current_A_with_part_tolerance':
                sum(dynamic_cap(vout, [entry], 1 + entry[0]['tolerance']) for entry in cout)
                * slope_v_per_us,
            'U31_current_A_for_Cout_only_eta75_at_U32_VIN_3V': vout * capacitor_current / (3.0 * .75),
            'U31_current_A_for_Cout_only_eta75_at_U32_VIN_4p2V': vout * capacitor_current / (4.2 * .75),
        })
    report = {
        'test_scope': 'KiCad XML pin and part checks plus separate capacitor charging calculations.',
        'model_assumptions': [
            'Manufacturer typical differential capacitance vs DC voltage. Tolerance case scales typical curves.',
            '25 mV/us is a TPS62162 typical output ramp. The converter supplies the actual ramp and load current.',
            'Input charge time assumes zero buck draw and constant U31 current. It does not predict U31 timing.',
            'Output-side model ignores U33/U2 loading and the simultaneous charging of U32 input caps.',
            '3.0 V input rows at VOUT >= 3.0 V are arithmetic only; dropout prevents normal conversion there.',
            'Efficiency 75% is a sensitivity at fixed switch input. Record actual waveform and current on hardware.',
        ],
        'gate_states': gate,
        'verified_exact_nets': EXACT_NETS,
        'U31_min_A_with_R131_tolerance': design_limit_min,
        'U32_Cin': input_cases,
        'U32_Cout': output_cases,
        'U32_Cout_typical_charge_from_0_to_3p3V_uC': charge(3.3, cout),
    }
    if include_overlap:
        data, traces = charging_screen(lambda v: dynamic_cap(v, cin),
                                       lambda v: dynamic_cap(v, cout), r131_kohm)
        return report, data, traces
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--overlap-output', type=Path, help='Write the averaged startup comparison as JSON')
    args = parser.parse_args()
    caps = json.loads((ROOT / 'docs/data/card-capacitor-characteristics.json').read_bytes())['parts']
    result = run(args.netlist, caps, include_overlap=args.overlap_output is not None)
    if args.overlap_output:
        result, overlap, _ = result
        args.overlap_output.write_text(json.dumps(overlap, indent=2, allow_nan=False) + '\n',
                                       encoding='utf-8', newline='\n')
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
