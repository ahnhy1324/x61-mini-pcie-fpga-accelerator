"""Audit A3 U1 against Lattice pin tables, KiCad XML and the saved copper."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pcbnew as pcb

from pcb_supply_connectivity import audit_supplies
from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from shapely.strtree import STRtree


PARTS = {'LFE5UM-25F-8BG381C', 'LFE5UM-25F-7BG381I', 'LFE5UM-25F-8BG381I'}
PCB = 'Hardware/Card/x61_accel.kicad_pcb'
P2_PAGES = (4, 7, 8, 14, 15)
ROWS = 'ABCDEFGHJKLMNPRTUVWY'
RAILS = {
    'VCC': 'CORE_1V1', 'VCCAUX': 'AUX_2V5', 'VCCA0': 'SERDES_1V1',
    'VCCAUXA0': 'SERDES_2V5', 'VCCHRX0_D0CH0': 'RX_1V1',
    'VCCHTX0_D0CH0': 'TX_1V1', 'VCCHTX1_D0CH1': 'TX_1V1',
    **{f'VCCIO{bank}': 'IO_1V8' for bank in (0, 1, 2, 3, 6, 7, 8)},
}
SOURCES = {
    'GND': ('TP11', '1'), 'CORE_1V1': ('L2', '2'), 'IO_1V8': ('L1', '2'),
    'AUX_2V5': ('FB1', '2'), 'SERDES_1V1': ('FB3', '2'), 'SERDES_2V5': ('FB2', '2'),
    'RX_1V1': ('FB4', '2'), 'TX_1V1': ('FB5', '2'),
}
DECOUPLERS = {
    'CORE_1V1': 'C71', 'IO_1V8': 'C74', 'AUX_2V5': 'C73', 'SERDES_1V1': 'C81',
    'SERDES_2V5': 'C83', 'RX_1V1': 'C79', 'TX_1V1': 'C80',
}
UNUSED_SERDES = {
    'T9': 'VCCHRX1_D0CH1', 'W8': 'HDTXP0_D0CH1', 'W9': 'HDTXN0_D0CH1',
    'Y7': 'HDRXP0_D0CH1', 'Y8': 'HDRXN0_D0CH1',
}
SIGNALS = {
    'T5': 'JTAG_TCK', 'U5': 'JTAG_TMS', 'R5': 'JTAG_TDI', 'V4': 'JTAG_TDO',
    'U4': 'CFG0', 'T4': 'CFG1', 'R4': 'CFG2', 'W3': 'PROGRAM_N',
    'V3': 'INIT_N', 'Y3': 'DONE', 'U3': 'SPI_CLK_SRC', 'R2': 'SPI_CS_N',
    'W2': '/configuration/SPI_IO0', 'V2': '/configuration/SPI_IO1',
    'Y2': 'SPI_IO2', 'W1': 'SPI_IO3', 'R1': 'PERST_1V8_N',
    'W4': '/FPGA_TX_P', 'W5': '/FPGA_TX_N', 'Y5': '/HOST_TX_P',
    'Y6': '/HOST_TX_N', 'Y11': '/CLK_AC_P', 'Y12': '/CLK_AC_N',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pin_table(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = list(csv.reader(source))
    header = next(i for i, row in enumerate(rows) if row and row[0] == 'PAD')
    headings = rows[header]
    package_col = headings.index('CABGA381')
    properties = ('Pin/Ball Function', 'Bank', 'Dual Function', 'Differential')
    property_cols = [headings.index(name) for name in properties]
    pins = [(row[package_col], tuple(row[col] for col in property_cols))
            for row in rows[header + 1:] if len(row) == len(headings)
            and re.fullmatch(r'[A-Y][0-9]{1,2}', row[package_col])]
    require(len(pins) == len(dict(pins)) == 381, f'{path}: expected 381 distinct CABGA381 balls')
    return dict(pins)


def migration_table(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = list(csv.reader(source))
    require(any(row[:1] == ['LFE5UM-25'] for row in rows), f'{path}: wrong device column')
    pins = [(r[0], tuple(r[1:5])) for r in rows if len(r) >= 5 and re.fullmatch(r'[A-Y][0-9]{1,2}', r[0])]
    require(len(pins) == len(dict(pins)) == 381, f'{path}: expected 381 distinct LFE5UM-25 balls')
    return dict(pins)


def classify(ball, function):
    if function in RAILS:
        return 'supply', RAILS[function], 'power_in'
    if function == 'GND':
        return 'ground', 'GND', 'power_in'
    if ball in UNUSED_SERDES:
        require(function == UNUSED_SERDES[ball], f'{ball}: unexpected SERDES function {function}')
        if ball in ('Y7', 'Y8'):
            return 'unused_serdes_rx_ground', 'GND', 'input'
        return ('unused_serdes_open', None,
                'power_in+no_connect' if ball == 'T9' else 'output+no_connect')
    if function == 'NC':
        return 'dedicated_nc', None, 'no_connect'
    if function == 'RESERVED':
        return 'reserved', None, 'passive+no_connect'
    if ball in SIGNALS:
        return 'signal', SIGNALS[ball], None
    require(function.startswith(('PL', 'PR', 'PT', 'PB')), f'{ball}: unclassified Lattice function {function}')
    return 'unused_io', None, 'bidirectional+no_connect'


def check_open_lands(board, pads, open_balls):
    open_ids = {pads[k].m_Uuid.AsString() for k in open_balls}
    copper, names = [], []
    for item in [*board.GetPads(), *board.GetTracks()]:
        uid = item.m_Uuid.AsString()
        if uid in open_ids or not item.IsOnLayer(pcb.F_Cu):
            continue
        for shape in (positive_copper(item, pcb.F_Cu), drill_geometry(item)):
            if not shape.is_empty:
                copper.append(shape)
                names.append(uid)
    for zone in board.Zones():
        if not zone.GetIsRuleArea() and zone.IsOnLayer(pcb.F_Cu):
            copper.append(polyset(zone.GetFilledPolysList(pcb.F_Cu)))
            names.append(zone.m_Uuid.AsString())
    spatial = STRtree(copper)
    for ball in open_balls:
        shape = positive_copper(pads[ball], pcb.F_Cu)
        hits = spatial.query(shape, predicate='intersects')
        require(not len(hits), f'U1.{ball}: NC land touches other top copper or drill: '
                               f'{[names[i] for i in hits]}')


def audit(board_path, netlist_path, sources):
    board = pcb.LoadBoard(str(board_path))
    vendor = pin_table(sources[0])
    for path in sources[1:]:
        current = migration_table(path)
        mismatches = sorted(ball for ball in vendor.keys() | current.keys() if vendor.get(ball) != current.get(ball))
        require(not mismatches, f'{path}: device pin table differs at {mismatches}')
    root = ET.parse(netlist_path).getroot()
    component = root.find("./components/comp[@ref='U1']")
    footprint = board.FindFootprintByReference('U1')
    require(component is not None and footprint is not None, 'U1 is missing from the PCB or XML')
    part = component.findtext('value')
    require(part in PARTS and part == footprint.GetValue(), f'U1 has an unverified part or a PCB mismatch: {part}')
    require(component.findtext('footprint') == footprint.GetFPIDAsString(), 'U1 footprint differs from XML')
    pads = {pad.GetNumber(): pad for pad in footprint.Pads()}
    require(len(pads) == len(footprint.Pads()) == 381 and pads.keys() == vendor.keys(), 'U1 PCB numbering differs from Lattice')

    net_by_pad = {}
    nodes_by_net = {}
    for net in root.findall('./nets/net'):
        name = net.attrib['name']
        nodes = net.findall('node')
        nodes_by_net[name] = nodes
        for node in nodes:
            pad = (node.attrib['ref'], node.attrib['pin'])
            require(pad not in net_by_pad, f'Duplicate net assignment at {pad}')
            net_by_pad[pad] = (name, node)
    require({pin for ref, pin in net_by_pad if ref == 'U1'} == vendor.keys(), 'U1 XML numbering differs from Lattice')
    pcb_counts = Counter(pad.GetNetname() for pad in board.GetPads())
    non_pad_nets = {item.GetNetname() for item in [*board.GetTracks(), *board.Zones()]}
    require(footprint.GetLayer() == pcb.F_Cu and footprint.GetOrientationDegrees() == 0, 'Review the U1 top-view orientation')
    origin = xy(footprint.GetPosition())
    balls, rail_balls, open_balls = [], defaultdict(list), []
    for ball in sorted(vendor, key=lambda k: (ROWS.index(k[0]), int(k[1:]))):
        function, bank, dual, differential = vendor[ball]
        category, expected_net, expected_type = classify(ball, function)
        pad = pads[ball]
        net, node = net_by_pad['U1', ball]
        require(function == node.get('pinfunction'), f'U1.{ball}: pin name differs from Lattice')
        require(net == pad.GetNetname(), f'U1.{ball}: XML net {net} differs from PCB net {pad.GetNetname()}')
        kind = node.get('pintype')
        require(expected_type is None or kind == expected_type, f'U1.{ball}: expected {expected_type}, found {kind}')
        point = xy(pad.GetPosition())
        expected_point = (origin[0] + (int(ball[1:]) - 10.5) * .8, origin[1] + (ROWS.index(ball[0]) - 9.5) * .8)
        require(all(abs(a - b) < .000001 for a, b in zip(point, expected_point)), f'U1.{ball}: land off its package grid')
        require(pad.GetShape() == pcb.PAD_SHAPE_CIRCLE and pad.GetSize() == pcb.VECTOR2I(400000, 400000)
                and pad.GetDrillSize() == pcb.VECTOR2I(0, 0), f'U1.{ball}: expected the 0.40 mm undrilled land')
        if expected_net is None:
            require(net.startswith('unconnected-') and len(nodes_by_net[net]) == pcb_counts[net] == 1
                    and net not in non_pad_nets, f'U1.{ball}: expected an isolated land, found {net}')
            open_balls.append(ball)
        else:
            require(net == expected_net and 'no_connect' not in kind, f'U1.{ball}: expected {expected_net}, found {net}')
            if net in SOURCES:
                rail_balls[net].append(ball)
        balls.append({'ball': ball, 'function': function, 'bank': bank, 'dual_function': dual,
                      'differential': differential, 'category': category, 'net': expected_net,
                      'xml_pin_type': kind, 'pcb_top_center_mm': point})

    check_open_lands(board, pads, open_balls)
    connected = audit_supplies(board, SOURCES, include_groups=False)
    rails = {}
    for net, result in connected.items():
        source = SOURCES[net]
        require(net_by_pad[source][0] == net, f'{source}: XML source is not on {net}')
        found = {pin for ref, pin in result['source_connected_pads'] if ref == 'U1'}
        require(found == set(rail_balls[net]), f'{net}: U1 balls away from source {source}: {sorted(set(rail_balls[net]) - found)}')
        regions = dict(Counter(region['layer'] for region in result['source_connected_regions']))
        decoupler = DECOUPLERS.get(net)
        if decoupler:
            require(net_by_pad[decoupler, '1'][0] == net and net_by_pad[decoupler, '2'][0] == 'GND'
                    and (decoupler, '1') in result['source_connected_pads']
                    and (decoupler, '2') in connected['GND']['source_connected_pads'],
                    f'{decoupler}: representative {net} bypass path is incomplete')
        rails[net] = {'source_or_probe_pad': '.'.join(source), 'fpga_balls': rail_balls[net],
                      'all_connected_pads': result['source_connected_pad_count'],
                      'positive_connected_zone_islands_by_layer': regions, 'verified_bypass': decoupler}
    require({'In1.Cu', 'In6.Cu'} <= rails['GND']['positive_connected_zone_islands_by_layer'].keys(),
            'U1 ground component must reach both adjacent main ground planes')
    categories = dict(Counter(row['category'] for row in balls))
    require(categories.get('signal') == len(SIGNALS), 'A3 active signal ball inventory differs from the expected mapping')
    require({row['ball'] for row in balls if row['category'] == 'reserved'} == {'W10', 'W11'},
            'The exact LFE5UM-25 caBGA381 RESERVED pair is W10/W11')
    return {'part': part, 'pcb_sha256': digest(board_path), 'netlist_sha256': digest(netlist_path),
            'vendor_csv_sha256': {kind: digest(path) for kind, path in zip(('pinout_50490', 'migration_50488', 'migration_52309'), sources)},
            'source_sheets_sha256': {path.name: digest(path) for path in sorted(board_path.parent.glob('*.kicad_sch'))},
            'top_view_origin_mm': origin, 'pitch_mm': .8, 'ball_count': len(balls),
            'open_land_count': len(open_balls), 'ball_categories': categories,
            'bonded_io_bank_power_counts': dict(Counter(row['function'] for row in balls if row['function'].startswith('VCCIO'))),
            'rails': rails, 'balls': balls}


def check_ntc_cam(archive, balls):
    from check_a3_stencil import GerberFile, MM
    from gerbonara.apertures import CircleAperture
    from gerbonara.graphic_objects import Flash

    by_name = {row['ball']: tuple(row['pcb_top_center_mm']) for row in balls}
    layers = {}
    for layer, attribute, diameter in (('F_Cu', '.P', .40), ('F_Mask', '.C', .30), ('F_Paste', '.C', .30)):
        name = f'CAM/x61_accel-{layer}.gbr'
        artwork = GerberFile.from_string(archive.read(name).decode('ascii'))
        centers = {}
        for original in artwork.objects:
            if not isinstance(original, Flash):
                continue
            ref, *pins = original.attrs.get(attribute, ('',))
            if ref != 'U1':
                continue
            obj = original.converted(MM)
            require(obj.polarity_dark and isinstance(obj.aperture, CircleAperture)
                    and abs(obj.aperture.diameter - diameter) < 1e-6 and obj.aperture.hole_dia in (None, 0),
                    f'{layer}: U1 expects a positive, solid Ø{diameter:.2f} mm circular flash')
            center = (round(obj.x, 6), round(-obj.y, 6))
            require(center not in centers, f'{layer}: duplicate U1 CAM center at {center}')
            centers[center] = pins
        require(centers.keys() == set(by_name.values()), f'{layer}: U1 CAM and PCB centers differ')
        if layer == 'F_Cu':
            require(all(centers[center] == [ball] for ball, center in by_name.items()),
                    'F.Cu: U1 X2 ball names are shifted')
        layers[layer] = {'matched': len(centers), 'diameter_mm': diameter}
    return layers


def check_ntc_review_paths(netlist, nets, archive, *, bare_test='Checks/A3-NTC-bare-board-test.json'):
    from check_a3_pcie_startup import dnp_refs, require_pins
    from check_a3_usb_startup import check_connections
    from check_card_direct_monitor import check_review_nets

    connections = check_review_nets(nets)
    check_connections(ET.parse(netlist).getroot())
    connections['separate_voltage_domain_pins'] = {
        name: require_pins(nets, name, pins) for name, pins in {
            'GND': 'U43.3',
            'VIN_PROTECTED': 'U43.4 R118.1',
            'USB_AUX3V3': 'C110.1 U13.1 U15.13',
            'USB_FT3V3': 'U11.12 U11.24 U11.39 U11.46',
        }.items()
    }
    connections['supervisor_open_drain'] = require_pins(
        nets, 'CORE_GROUP_OK', 'R118.2 TP37.1 U22.5 U43.5', exact=True)
    dnp = dnp_refs(netlist.read_bytes())
    require(dnp == {'R1', 'R2', 'C166'}, f'Unexpected A3 NTC DNP list: {dnp}')
    connections['DNP'] = sorted(dnp)
    bare_board = json.loads(archive.read(bare_test))
    kelvin = bare_board['net_ties']
    require({row['net_tie'] for row in kelvin} == {'NT1', 'NT3', 'NT4', 'NT5', 'NT6', 'NT7', 'NT8'}
            and len(kelvin) == 7, 'Unexpected Kelvin bridge list in the electrical test output')
    connections['kelvin_links'] = []
    for row in kelvin:
        ref, rail, sense = (row[key] for key in ('net_tie', 'logical_rail', 'logical_sense'))
        require_pins(nets, rail, f'{ref}.1')
        require_pins(nets, sense, f'{ref}.2')
        connections['kelvin_links'].append({'ref': ref, 'rail': rail, 'sense': sense})
    require_pins(nets, 'CORE_1V1', 'C71.1 R102.1')
    return connections


def audit_ntc_release(package, cli, sources, p2_pdf):
    from check_a3_pcie_startup import dnp_refs
    from check_card_core_monitor_connectivity import read_netlist

    with ZipFile(package) as archive, TemporaryDirectory() as directory:
        require(archive.testzip() is None, f'{package.name}: corrupt archive')
        work = Path(directory)
        results = []
        shared_nets = None
        for prefix, part in (('', 'LFE5UM-25F-8BG381C'), ('Small-Lot/', 'LFE5UM-25F-7BG381I')):
            member = prefix + PCB
            archive.extractall(work, [name for name in archive.namelist() if name.startswith(prefix + 'Hardware/Card/')])
            board = work / member
            schematic = board.with_suffix('.kicad_sch')
            netlist = board.with_suffix('.xml')
            subprocess.run([str(cli), 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(netlist),
                            str(schematic)], check=True, capture_output=True)
            erc_path, drc_path = board.parent / 'erc.json', board.parent / 'drc.json'
            subprocess.run([str(cli), 'sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations',
                            '-o', str(erc_path), str(schematic)], check=True, capture_output=True)
            subprocess.run([str(cli), 'pcb', 'drc', '--format', 'json', '--severity-all', '--all-track-errors',
                            '--schematic-parity', '--exit-code-violations', '-o', str(drc_path), str(board)],
                           check=True, capture_output=True)
            erc, drc = json.loads(erc_path.read_bytes()), json.loads(drc_path.read_bytes())
            require(len(erc['sheets']) == 18 and not any(sheet['violations'] for sheet in erc['sheets']),
                    f'{member}: ERC report differs from the expected clean 18-sheet hierarchy')
            require(all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity')),
                    f'{member}: DRC or schematic parity violations')
            packaged = archive.read(prefix + 'Checks/net.xml')
            live_nets, live_parts = read_netlist(netlist)
            require((live_nets, live_parts) == read_netlist(BytesIO(packaged))
                    and dnp_refs(netlist.read_bytes()) == dnp_refs(packaged), f'{member}: shipped netlist differs from live export')
            require(len(live_nets) == 429 and (shared_nets is None or live_nets == shared_nets),
                    f'{member}: unexpected change to connection membership')
            shared_nets = live_nets
            for basename, key in (('BOM', 'Reference'), ('CPL', 'Ref')):
                data = archive.read(prefix + 'Assembly/A3-NTC-' + basename + '-QUOTATION.csv')
                rows = list(csv.DictReader(data.decode('utf-8-sig').splitlines()))
                entries = [row for row in rows if row[key] == 'U1']
                require(len(rows) == 286 and len(entries) == 1
                        and entries[0]['Quote MPN' if basename == 'BOM' else 'Val'] == part,
                        f'{member}: U1 ordering part differs in {basename}')
            result = audit(board, netlist, sources)
            require(result['part'] == part, f'{member}: U1 value disagrees with the assembly')
            if not prefix:
                result.update(source=package.name, net_count=len(live_nets), schematic_sheets=18,
                              packed_and_live_netlists_agree=True, u1_gerber=check_ntc_cam(archive, result['balls']),
                              reviewed_paths=check_ntc_review_paths(netlist, live_nets, archive),
                              erc=0, drc=0, unconnected=0, schematic_parity=0)
                if p2_pdf:
                    subprocess.run([str(cli), 'sch', 'export', 'pdf', '--pages', ','.join(map(str, P2_PAGES)),
                                    '-o', str(p2_pdf.resolve()), str(schematic)], check=True, capture_output=True)
            results.append(result)
    standard, small_lot = results
    for key in ('ball_count', 'balls', 'rails', 'top_view_origin_mm', 'bonded_io_bank_power_counts'):
        require(standard[key] == small_lot[key], f'Small-lot {key} differs from the standard assembly')
    standard['small_lot'] = {'part': small_lot['part'], 'fitted_bom_and_cpl_verified': True,
                             'copper_and_ball_connection_check_matches': True, 'erc': 0, 'drc': 0,
                             'unconnected': 0, 'schematic_parity': 0}
    if p2_pdf:
        standard['P2_extracted_schematic_sheets'] = P2_PAGES
    return standard


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--pcb', type=Path)
    source.add_argument('--rfq', type=Path, help='A3 NTC first-article archive with standard and small-lot KiCad projects')
    parser.add_argument('--netlist', type=Path, help='Export using kicad-cli sch export netlist --format kicadxml')
    parser.add_argument('--kicad-cli', type=Path, default=Path('kicad-cli'))
    parser.add_argument('--p2-pdf', type=Path, help='Export the five P2 schematic sheets from the RFQ')
    parser.add_argument('--pinout', type=Path, required=True, help='Lattice CSV 50490')
    parser.add_argument('--migration-um', type=Path, required=True, help='Lattice CSV 50488')
    parser.add_argument('--migration-um5g', type=Path, required=True, help='Lattice CSV 52309')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    sources = (args.pinout, args.migration_um, args.migration_um5g)
    if args.rfq and not args.netlist:
        result = audit_ntc_release(args.rfq, args.kicad_cli, sources, args.p2_pdf)
    elif args.pcb and args.netlist and not args.p2_pdf:
        result = audit(args.pcb, args.netlist, sources)
    else:
        parser.error('provide --rfq or both --pcb and --netlist; --p2-pdf requires --rfq')
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f"{result['ball_count']} balls matched, {result['open_land_count']} isolated lands, {len(result['rails'])} copper source checks")


if __name__ == '__main__':
    main()
