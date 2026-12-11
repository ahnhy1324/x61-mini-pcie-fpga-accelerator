"""Audit the B1.10 reset release prerequisites and calculate timing examples."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from check_b1_perst_release import POWER_DELAY_NS, CLOCK_DELAY_NS
from build_b1_12v_monitor_schematic import U13_MPN, U13_URL


ROOT = Path(__file__).resolve().parents[1]
NETLIST = ROOT / 'review/b1-12v-monitor/net.xml'
OUTPUT = ROOT / 'docs/data/b1-10-perst-release.json'

GATES = {
    'U3': 'SN74LVC1G11DBVR', 'U4': 'SN74LVC1G11DBVR',
    'U5': 'LTC2962HUD#PBF', 'U6': 'LTC2962HUD#PBF',
    'U11': 'SN74LVC1G11DBVR', 'U12': 'TPS3808G01DBVR',
    'U13': U13_MPN, 'U14': 'SN74LVC1G07DBVR',
    'U15': 'SN74LVC1G126DBVR', 'U17': '74LVC1G08GV,125', 'U19': 'SN74LVC1G08DBVR',
}
EXACT = {
    'C_FAST_RAILS_OK': 'U12.3 U13.1 U17.4',
    'C_SLOT_RAILS_OK': 'U11.4 U17.1',
    'C_SOURCE_OK': 'R59.2 U16.1 U17.2',
    'C_FAST_OK_12V': 'U11.3 U19.4',
    'C_FAST_OK_3V3': 'U11.1 U8.8',
    'C_AUX_INTERLOCK': 'R46.2 R47.2 R48.1 U11.6',
    'C_FAST_OK_AUX': 'R47.1 U9.7',
    'C_RESTART_CT': 'R51.2 U12.4',
    'C_PI5_SENSE': 'R49.2 R50.1 U12.5',
    'C_RESTART_OK': 'R52.2 U12.1 U13.6',
    'C_FAST_RELEASE': 'R53.1 U13.4 U14.2 U15.1',
    'C_RAILS_OK': 'R22.2 U4.3 U5.5',
    'C_RESET_SLOW_OK': 'U15.2 U4.4',
    'C_RESET_FEED': 'R36.1 U15.4',
    'C_PERST_N': 'JC1.A11 R21.1 R36.2 TP5.1 U14.4',
    'C_PI_PERST_N': 'JH2.16 R20.1 U4.1',
    'C_PWR_EN': 'JH2.13 R3.1 TP4.1 U4.6',
    'C_CLKREQ_N': 'JH2.15 R5.1',
    'C_CLK_P': 'JC1.A13 JH2.4',
    'C_CLK_N': 'JC1.A14 JH2.5',
    'M_RAILS_OK': 'R27.2 U3.3 U6.5',
    'M_RST_DELAY': 'C12.1 U6.7',
    'M_PI_PERST_N': 'JH1.16 R18.1 U3.1',
    'M_PWR_EN': 'JH1.13 R1.1 TP1.1 U3.6',
    'M_PERST_N': 'JM1.22 R19.1 TP2.1 U3.4',
    'M_CLK_P': 'JH1.4 JM1.13',
    'M_CLK_N': 'JH1.5 JM1.11',
}
REQUIRED = {
    'M_3V3': 'U3.5 U6.1 U6.2 U6.3 U6.4',
    'C_3V3': 'U4.5 U5.1 U5.2 U5.3 U5.4 U5.7 U15.5',
    'PI5V_C': 'R49.1 R51.1 R52.1 U12.6 U13.3 U13.5 U14.5',
    'GND': 'C12.2 R5.2 R22.1 R27.1 R50.2 R53.2 U13.2',
}


def audit(netlist, data_dir):
    tree = ET.parse(netlist)
    nets = {net.get('name').rsplit('/', 1)[-1]: {n.get('ref') + '.' + n.get('pin') for n in net.findall('node')}
            for net in tree.findall('./nets/net')}
    parts = {node.get('ref'): node for node in tree.findall('./components/comp')}
    for name, pins in EXACT.items():
        assert nets[name] == set(pins.split()), (name, nets[name])
    for name, pins in REQUIRED.items():
        assert set(pins.split()) <= nets[name], name
    for ref, mpn in GATES.items():
        assert parts[ref].findtext("fields/field[@name='MPN']") == mpn, ref
    # TI truth table with IN0 (pin 3) tied high. Inputs in physical pin order 6, 1.
    and_truth = {'00': 0, '01': 0, '10': 0, '11': 1}
    for ref, nominal in {'R5': '0', 'R49': '95.3k', 'R50': '10.2k', 'R51': '100k',
                         'R52': '10k', 'R22': '22k', 'R27': '22k', 'C12': '1500pF'}.items():
        assert parts[ref].findtext('value').split()[0] == nominal, ref
    for ref in ('R32', 'R33', 'R47'):
        assert parts[ref].find("property[@name='dnp']") is not None, ref
    for ref in ('R30', 'R35', 'R46'):
        assert parts[ref].find("property[@name='dnp']") is None, ref

    def prior(name):
        return json.loads((data_dir / (name + '.json')).read_bytes())

    power_min = POWER_DELAY_NS['cem'] / 1e6
    local_12 = prior('b1-12v-monitor-timing')['rising_trip_V'][0]
    pairs = ((2.90, 3.003, .002), (local_12, 11.04, .001))
    # If the final monitor triggers before the rail enters the specified band,
    # that early credit subtracts from the required 100 ms.
    slow_33, slow_12 = ((valid - trip) / slope for trip, valid, slope in pairs)

    def example(rail, clock, host, slow_start, fast_start, flow='cem'):
        slow_delay, fast_delay = ((160, 180) if flow == 'cem' else (11.4, 0))
        perst = max(host, slow_start + slow_delay, fast_start + fast_delay)
        power_ms, clock_us = perst - rail, 1000 * (perst - clock)
        return {'profile': flow, 'last_socket_rail_valid_ms': rail, 'REFCLK_valid_ms': clock,
                'host_requests_release_ms': host, 'U5_or_U6_start_ms': slow_start,
                'U12_start_ms': fast_start if flow == 'cem' else None, 'first_PERST_high_ms': perst,
                'power_setup_ms': round(power_ms, 6), 'clock_setup_us': round(clock_us, 6),
                'power_meets_minimum': power_ms >= POWER_DELAY_NS[flow] / 1e6,
                'clock_meets_minimum': clock_us >= CLOCK_DELAY_NS / 1000}

    return {
        'board': 'B1.10', 'timers_ms': {'CEM_U5': [160, 240], 'CEM_U12': [180, 420],
                                     'Mini_U6_1500pF_test': [12, 24],
                                     'Mini_U6_5pct_cap_linear_screen': [11.4, 25.2]},
        'checked_connections': EXACT,
        'Pi5_U12_SENSE_nominal_rising_using_1p5pct_hysteresis_V': .405 * 1.015 * (1 + 95.3 / 10.2),
        'early_start_credit_ms_at_latest_allowed_CEM_release': {
            'U5_when_it_controls_release': 160 - power_min, 'U12_when_it_controls_release': 180 - power_min},
        'all_rails_must_be_measured_at_the_connector': True,
        'REFCLK_connections_are_point_to_point_without_clock_valid_path': True,
        'U5_U6_local_push_pull_rst': {
            'DVCC_connections': {'U5.3': 'C_3V3', 'U6.3': 'M_3V3'},
            'receiving_pin': {'U5': 'U4.3', 'U6': 'U3.3'},
            'pulldown_ohm': 22000,
            'maximum_dc_pull_load_uA_at_3p597V_2pct': round(3.597 / (22000 * .98) * 1e6, 2),
            'old_47k_ideal_pullup_at_2V_ns_per_V_by_pF': {
                str(c): round(47000 * c * .001 / (3.3 - 2), 2) for c in (5, 15)},
            'receiver_requirement_ns_per_V_at_3p3V': 10,
            'scope': 'The old ideal RC screen excludes the weak internal pull but clearly exceeds the receiver limit. '
                     'Measure the new push-pull edges at both receivers before qualification.'},
        'U13_truth_IN0_high_inputs_IN2_IN1': and_truth,
        'R52_open_drain_rise_screen': {
            'supply_V': 5, 'pullup_ohm': 10000, 'illustrative_total_load_pF': [5, 15],
            'instantaneous_dt_dv_at_0p7VDD_ns_per_V': [round(10000 * c * .001 / 1.5, 3) for c in (5, 15)],
            'previous_Nexperia_U13_input_transition_limit_ns_per_V_at_5V': 10,
            'fitted_U13_datasheet_max_propagation_ns_at_50pF_fast_input_125C': 6.1,
            'scope': 'Prior ideal RC screen. Fitted Schmitt input accepts slow signals. Use a low-C probe at U13.6.'},
        'illustrative_cases_ms_from_test_trigger': {
            'CEM_power_first_clock_valid_early': example(0, 550, 551, -4, 0),
            'CEM_clock_50us_before_host_release': example(0, 550.950, 551, -4, 0),
            'CEM_12V_slow_from_U18_low_rising_corner': example(slow_12, 170, 171, -200, 0),
            'CEM_3V3_slow_start_illustrative_2p90V': example(slow_33, 175, 176, -200, 0),
            'mini_host_releases_40us_after_clock': example(2, 39.96, 40, 2.5, 0, 'mini'),
        },
        'sources': {
            'CEM': 'https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=36',
            'Mini': 'https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=44',
            'U5_U6': 'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3',
            'U12': 'https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7',
            'prior_U13': 'https://assets.nexperia.com/documents/data-sheet/74LVC1G08.pdf#page=4',
            'U13': U13_URL,
            'Pi': 'https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/pci/controller/pcie-brcmstb.c#L1644',
        },
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--netlist', type=Path, default=NETLIST)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    report = audit(args.netlist, ROOT / 'docs/data')
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
