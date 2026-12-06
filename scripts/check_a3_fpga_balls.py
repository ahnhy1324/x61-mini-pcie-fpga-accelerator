"""Audit A3 U1 against Lattice pin tables, KiCad XML and the saved copper."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pcbnew as pcb

from pcb_supply_connectivity import audit_supplies
from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from shapely.strtree import STRtree


PART = 'LFE5UM-25F-8BG381C'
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
    require(component.findtext('value') == footprint.GetValue() == PART, f'U1 must be {PART}')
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
    return {'part': PART, 'pcb_sha256': digest(board_path), 'netlist_sha256': digest(netlist_path),
            'vendor_csv_sha256': {kind: digest(path) for kind, path in zip(('pinout_50490', 'migration_50488', 'migration_52309'), sources)},
            'source_sheets_sha256': {path.name: digest(path) for path in sorted(board_path.parent.glob('*.kicad_sch'))},
            'top_view_origin_mm': origin, 'pitch_mm': .8, 'ball_count': len(balls),
            'open_land_count': len(open_balls), 'ball_categories': categories,
            'bonded_io_bank_power_counts': dict(Counter(row['function'] for row in balls if row['function'].startswith('VCCIO'))),
            'rails': rails, 'balls': balls}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pcb', type=Path, required=True)
    parser.add_argument('--netlist', type=Path, required=True, help='Export using kicad-cli sch export netlist --format kicadxml')
    parser.add_argument('--pinout', type=Path, required=True, help='Lattice CSV 50490')
    parser.add_argument('--migration-um', type=Path, required=True, help='Lattice CSV 50488')
    parser.add_argument('--migration-um5g', type=Path, required=True, help='Lattice CSV 52309')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.pcb, args.netlist, (args.pinout, args.migration_um, args.migration_um5g))
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f"{result['ball_count']} balls matched, {result['open_land_count']} isolated lands, {len(result['rails'])} copper source checks")


if __name__ == '__main__':
    main()
