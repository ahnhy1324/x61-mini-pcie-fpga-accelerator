"""Compare A3 NTC cards and B1 bench socket and power connections in KiCad."""

import argparse
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb

from check_a3_pcie_startup import B1_11, B1_PREFIX, dnp_refs, require_pins
from check_card_core_monitor_connectivity import read_netlist


ROOT = Path(__file__).resolve().parents[1]
A3 = ROOT / 'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'
B1 = ROOT / 'review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip'
MINI_GROUND = {4, 9, 15, 18, 21, 26, 27, 29, 34, 35, 37, 40, 43, 50}
MINI_3V3 = {2, 24, 39, 41, 52}
MINI_1V5 = {6, 28, 48}


def checked_release(work, cli, package, source, project, netlist, cpl):
    with ZipFile(package) as archive:
        archive.extractall(work, [name for name in archive.namelist() if name.startswith(source + '/')])
        net_xml = archive.read(netlist)
        placement = {row['Ref'] for row in csv.DictReader(StringIO(archive.read(cpl).decode('utf-8-sig')))}
    schematic = work / source / (project + '.kicad_sch')
    xml = work / (project + '.xml')
    subprocess.run([str(cli), 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(xml),
                    str(schematic)], check=True)
    nets, parts = read_netlist(BytesIO(net_xml))
    assert (nets, parts) == read_netlist(xml) and dnp_refs(net_xml) == dnp_refs(xml.read_bytes()), package.name
    board = pcb.LoadBoard(str(schematic.with_suffix('.kicad_pcb')))
    pads = {(foot.GetReference(), pad.GetNumber()): pad.GetNetname() for foot in board.GetFootprints()
            for pad in foot.Pads() if pad.GetNumber()}
    return nets, parts, dnp_refs(net_xml), pads, placement


def check_ports(release, connectors):
    nets, _, _, pads, _ = release
    by_pin = {pin: net for net, pins in nets.items() for pin in pins}
    names = {}
    for ref in connectors:
        pin_names = {pin: net for (part, pin), net in pads.items() if part == ref}
        assert pin_names and all(by_pin.get((ref, pin)) == net for pin, net in pin_names.items()), ref
        names[ref] = {pin: net.rsplit('/', 1)[-1] for pin, net in pin_names.items()}
    return names


def end_to_end(card, bench, *, mini_3v3=False, cem_aux=False):
    a3n, a3p, a3dnp, _, a3fitted = card
    b1n, b1p, b1dnp, _, b1fitted = bench
    a3ports = check_ports(card, ('J1',))
    ports = check_ports(bench, ('JH1', 'JM1', 'JH2', 'JC1', 'JP1', 'JP2'))
    j1, jm1 = a3ports['J1'], ports['JM1']
    pins = {str(pin) for pin in range(1, 53)}
    assert set(j1) == pins and set(jm1) == pins | {'MP'}
    assert {pin for pin in pins if j1[pin] == jm1[pin] == 'GND'} == set(map(str, MINI_GROUND))
    assert {pin for pin in pins if (j1[pin], jm1[pin]) == ('SLOT_3V3', 'M_3V3')} == set(map(str, MINI_3V3))
    assert {pin for pin in pins if jm1[pin] == 'M_1V5'} == set(map(str, MINI_1V5))
    assert all(j1[str(pin)].startswith('unconnected-') for pin in MINI_1V5 | {1, 36, 38})
    assert {pin for pin, net in j1.items() if not net.startswith('unconnected-')} == (
        set(map(str, MINI_GROUND | MINI_3V3 | {7, 11, 13, 22, 23, 25, 31, 33})))

    def bench_pair(host_ref, host_pin, socket, socket_pin, net):
        host_net = next(name for name in b1n if (host_ref, host_pin) in b1n[name])
        assert ports[host_ref][host_pin] == ports[socket][socket_pin] == net
        require_pins(b1n, host_net, {f'{host_ref}.{host_pin}', f'{socket}.{socket_pin}'}, exact=True)

    mini, cem = {}, {}
    for signal, host, socket, cem_pin, bnet, card_net, endpoint, couple in (
        ('Host TX+', '10', '33', 'B14', 'HOST_TX_P', 'HOST_TX_P', 'U1.Y5', None),
        ('Host TX−', '11', '31', 'B15', 'HOST_TX_N', 'HOST_TX_N', 'U1.Y6', None),
        ('Host RX+', '7', '25', 'A16', 'HOST_RX_P', 'HOST_RX_P', 'U1.W4', 'C1'),
        ('Host RX−', '8', '23', 'A17', 'HOST_RX_N', 'HOST_RX_N', 'U1.W5', 'C2'),
        ('REFCLK+', '4', '13', 'A13', 'CLK_P', 'REFCLK_P', 'U1.Y11', 'C3'),
        ('REFCLK−', '5', '11', 'A14', 'CLK_N', 'REFCLK_N', 'U1.Y12', 'C4'),
    ):
        bench_pair('JH1', host, 'JM1', socket, 'M_' + bnet)
        bench_pair('JH2', host, 'JC1', cem_pin, 'C_' + bnet)
        assert j1[socket] == card_net
        endpoint_net = next(net for net in a3n if tuple(endpoint.split('.')) in a3n[net])
        if couple is None:
            require_pins(a3n, '/' + card_net, {f'J1.{socket}', endpoint}, exact=True)
        else:
            edge_pad, fpga_pad = ('2', '1') if couple in ('C1', 'C2') else ('1', '2')
            require_pins(a3n, '/' + card_net, {f'J1.{socket}', f'{couple}.{edge_pad}'})
            require_pins(a3n, endpoint_net, {endpoint, f'{couple}.{fpga_pad}'}, exact=True)
            assert couple not in a3dnp and couple in a3fitted
        mini[signal] = [f'JH1.{host}', f'JM1.{socket}', f'J1.{socket}', *([couple] if couple else []), endpoint]
        cem[signal] = [f'JH2.{host}', f'JC1.{cem_pin}']

    bench_pair('JH1', '15', 'JM1', '7', 'M_CLKREQ_N')
    p1 = a3p['U7'][2] == 'TLV4041R5DBVR'
    if p1:
        assert 'C173' in a3p
        assert {'U7', 'C5', 'R4', 'R5', 'R183'} <= a3fitted
        require_pins(a3n, 'PERST_N', 'J1.22 R5.1', exact=True)
        require_pins(a3n, 'PERST_BIAS', 'R5.2 R4.1 R183.2 U7.4', exact=True)
        require_pins(a3n, 'PERST_1V8_N', 'U7.5 U1.R1', exact=True)
        require_pins(a3n, 'IO_1V8', 'U7.1 C5.1 R183.1')
        require_pins(a3n, 'GND', 'U7.2 C5.2 R4.2')
    if 'C173' in a3p:
        require_pins(a3n, '/CLKREQ_N', 'J1.7 Q1.3', exact=True)
        require_pins(a3n, 'GND', 'Q1.2 U43.3')
        require_pins(a3n, 'SLOT_3V3', 'Q1.1')
        if not p1:
            require_pins(a3n, 'SLOT_3V3', 'U7.5 C5.1')
            require_pins(a3n, 'PERST_N', 'J1.22 R5.1 U7.2', exact=True)
            require_pins(a3n, 'IO_1V8', 'R4.1')
            assert a3p['U7'][2] == '74AUP1G07GW,125' and a3p['R5'][2] == 'RC0402FR-07560KL'
        assert 'Q1' in a3fitted and 'R3' not in a3p and a3p['Q1'][2] == 'SSM3K15ACT,L3F'
    else:
        require_pins(a3n, '/CLKREQ_N', {'J1.7', 'R3.1'}, exact=True)
        require_pins(a3n, 'GND', 'R3.2 U43.3')
        assert 'R3' in a3fitted and a3p['R3'][0] == '0'
    require_pins(a3n, 'VIN_PROTECTED', 'U43.4 R118.1')
    require_pins(a3n, 'CORE_GROUP_OK', 'U43.5 R118.2 TP37.1')
    if not p1:
        require_pins(a3n, 'PERST_N', 'J1.22 U7.2')
        require_pins(a3n, 'PERST_1V8_N', 'U7.4 U1.R1 R4.2', exact=True)
    require_pins(a3n, 'SLOT_3V3', 'C134.1')
    require_pins(a3n, 'GND', 'C134.2')
    assert {'R1', 'R2'} <= a3dnp and not {'R1', 'R2'} & a3fitted
    assert ports['JH1']['16'] == 'M_PI_PERST_N' and ports['JH2']['16'] == 'C_PI_PERST_N'
    require_pins(b1n, next(net for net in b1n if net.endswith('/M_PI_PERST_N')), 'JH1.16 U3.1')
    require_pins(b1n, next(net for net in b1n if net.endswith('/M_PERST_N')), 'U3.4 JM1.22 TP2.1')
    require_pins(b1n, next(net for net in b1n if net.endswith('/C_PI_PERST_N')), 'JH2.16 U4.1')
    require_pins(b1n, 'C_PERST_N', 'U14.4 JC1.A11 TP5.1')
    require_pins(b1n, 'M_3V3', 'R7.2 TP9.1 R32.1')
    require_pins(b1n, 'M_1V5', 'R30.1')
    require_pins(b1n, 'M_SENSE_1V5', 'R30.2 R32.2 U6.15')
    assert b1p['R32'][0].startswith('10k ')
    fitted_mini = {'R32'} if mini_3v3 else {'R30'}
    unfitted_mini = {'R30', 'R32'} - fitted_mini
    assert fitted_mini <= b1fitted and unfitted_mini <= b1dnp and not unfitted_mini & b1fitted
    if cem_aux:
        assert {'R33', 'R47'} <= b1fitted and {'R35', 'R46'} <= b1dnp
        assert not {'R35', 'R46'} & b1fitted
        require_pins(b1n, next(net for net in b1n if ('JC1', 'B10') in b1n[net]),
                     'JC1.B10 TP17.1 R33.1')
    assert ports['JP1'] == {'1': 'GND', '2': 'M_3V3_IN', '3': 'M_1V5_IN'}
    b1_3v3_in = next(net for net in b1n if ('JP1', '2') in b1n[net])
    require_pins(b1n, b1_3v3_in, 'JP1.2 R7.1 TP8.1')
    assert ports['JP2'] == {'1': 'GND', '2': 'C_3V3_IN', '3': 'C_12V_IN', '4': 'C_AUX_IN'}
    cem_power_pins = {'C_3V3': ['A9', 'A10', 'B8'], 'C_12V': ['A2', 'A3', 'B1', 'B2', 'B3'], 'C_AUX': ['B10']}
    for net, contacts in cem_power_pins.items():
        assert {pin for pin, pin_net in ports['JC1'].items() if pin_net == net} == set(contacts)
    result = {'A3_edge_contacts_verified': len(j1), 'B1_socket_and_power_pads_verified': sum(map(len, ports.values())),
            'mini_lane0_and_refclk': mini, 'cem_lane0_and_refclk': cem,
            'cem_power_contacts': cem_power_pins,
            'mini_power_contacts': sorted(MINI_3V3), 'mini_ground_contacts': sorted(MINI_GROUND),
            'mini_1v5_contacts': sorted(MINI_1V5), 'A3_unused_1v5_wake_usb_pins': [1, 6, 28, 36, 38, 48],
            'probes': {'mini_PERST_N': ['TP2.1', 'JM1.22', 'A3 U7.2'], 'cem_PERST_N': ['TP5.1', 'JC1.A11'],
                       'mini_3v3_current': ['TP8.1', 'TP9.1'], 'A3_input': ['C134.1', 'C134.2']},
            'B1_Mini_default': 'R30 fitted, R32 DNP, both DUT rails required for reset release.',
            'B1_Mini_3v3_only': 'Remove R30, fit 10 kΩ R32. A3 has no load on the three 1.5 V contacts.',
            'scope': 'Live schematic export, quote CPL, and native KiCad pad membership. Signal integrity, timing, insertion and electrical operation require measured hardware.'}
    if p1:
        result['probes'].update(mini_PERST_N=['TP2.1', 'JM1.22', 'A3 J1.22', 'A3 R5.1'],
                                mini_PERST_BIAS=['A3 R5.2', 'A3 U7.4'],
                                mini_PERST_1V8_N=['A3 U7.5', 'A3 U1.R1'])
    if mini_3v3:
        result['B1_Mini_assembled'] = {'fitted': 'R32', 'dnp': 'R30'}
    if cem_aux:
        result['B1_CEM_AUX_assembled'] = {'fitted': ['R33', 'R47'], 'dnp': ['R35', 'R46']}
    return result


def compare_populations(work, cli):
    benches = {}
    for name, prefix, package in (
        ('1.5nF', B1_PREFIX, B1_11), ('10nF', '', B1_11.with_name('B1.11-MINI-10NF-TRIAL.zip')),
    ):
        benches[name] = checked_release(
            work / name, cli, package, prefix + 'hardware/b1-cem-release-timer', 'pcie_interface_bench',
            prefix + 'Verification/net.xml', prefix + 'Assembly/CPL.csv')
    rfq_cpl = 'Assembly/A3-NTC-CPL-QUOTATION.csv'
    pairs = []
    reference = None
    for option, package, cpl in (
        ('ramp-r2', A3.with_name('A3-NTC-RAMP-EVAL.zip'), 'Assembly/RAMP-CPL.csv'),
        ('standard', A3, rfq_cpl),
        ('fast', A3.with_name('A3-NTC-330PF-TIMING-TRIAL.zip'), rfq_cpl),
        ('rework', A3.with_name('A3-NTC-R173-71K5-REWORK.zip'), 'Rework/CPL-after.csv'),
    ):
        card = checked_release(work / option, cli, package, 'Hardware/Card', 'x61_accel', 'Checks/net.xml', cpl)
        if option == 'ramp-r2':
            assert len(card[-1]) == 292 and len(card[0]) == 431
            assert card[1]['C24'][2] == 'GRM155R60J156ME15D'
            assert card[1]['C147'][2] == 'GRM1555C1H102GA01D'
            assert 'U46' in card[-1] and 'C166' not in card[-1]
        for name, bench in benches.items():
            ports = end_to_end(card, bench, mini_3v3=True, cem_aux=True)
            if reference is None:
                reference = ports
            if ports != reference:
                raise ValueError(f'{option} / {name} changed the connector mapping')
            pairs.append({'card': package.name, 'R173': card[1]['R173'][0],
                          'A3_timing': {ref: card[1][ref][0] for ref in ('C140', 'C143', 'C146', 'C147')},
                          'B1_C12': bench[1]['C12'][0], 'card_nets': len(card[0]), 'bench_nets': len(bench[0]),
                          'card_fitted': len(card[-1]), 'bench_fitted': len(bench[-1])})
    if len({(p['R173'], p['A3_timing']['C140'], p['A3_timing']['C147'], p['B1_C12']) for p in pairs}) != 8:
        raise ValueError('Eight different card and bench population pairs are required')
    return {'verified_assemblies': pairs, 'shared_interface': reference, 'hardware_measured': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument('--b1-11-options', type=Path,
                        help='Compare the combined B1.11 population instead of the B1.10 base.')
    choices.add_argument('--all-ntc-pairs', action='store_true',
                         help='Compare four NTC card assemblies with both B1.11 Mini timer assemblies.')
    parser.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Interface validation requires assertions')
    with TemporaryDirectory() as temp:
        work = Path(temp)
        if args.all_ntc_pairs:
            report = compare_populations(work, args.kicad_cli)
        else:
            card = checked_release(work, args.kicad_cli, A3, 'Hardware/Card', 'x61_accel',
                                   'Checks/net.xml', 'Assembly/A3-NTC-CPL-QUOTATION.csv')
            if args.b1_11_options:
                bench = checked_release(work, args.kicad_cli, args.b1_11_options,
                                        B1_PREFIX + 'hardware/b1-cem-release-timer', 'pcie_interface_bench',
                                        B1_PREFIX + 'Verification/net.xml', B1_PREFIX + 'Assembly/CPL.csv')
                report = end_to_end(card, bench, mini_3v3=True, cem_aux=True)
            else:
                bench = checked_release(work, args.kicad_cli, B1, 'hardware/b1-12v-monitor', 'pcie_interface_bench',
                                        'Verification/net.xml', 'Assembly/CPL.csv')
                report = end_to_end(card, bench)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
