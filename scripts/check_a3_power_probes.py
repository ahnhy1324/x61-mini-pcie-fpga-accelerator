"""Audit assembled A3/B1 probe locations and the eight A3 sense networks."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import positive_copper, xy
from check_a3_pcie_startup import DIVIDERS, PROJECTS
from pcb_supply_connectivity import audit_supplies


PROBES = {
    'A3': (
        ('C134.1', 'SLOT_3V3'), ('C134.2', 'GND'),
        ('TP33.1', 'SELECTED_3V3'), ('TP34.1', 'SLOT_SELECTED'),
        ('TP7.1', 'VIN_PROTECTED'), ('TP11.1', 'GND'), ('TP6.1', 'INPUT_FAULT_N'),
        ('C151.1', 'VIN_PROTECTED'), ('C151.2', 'GND'),
        ('R167.2', 'THERMAL_FAULT_H'), ('U44.4', 'INPUT_OK'),
        ('TP35.1', 'INPUT_OK'), ('U4.1', 'INPUT_OK'),
        ('C147.1', 'CT_VIN_MONITOR'), ('TP8.1', 'CORE_1V1'), ('TP9.1', 'IO_1V8'), ('TP10.1', 'RAW_2V5'),
        ('TP36.1', 'IO_OK'), ('TP37.1', 'CORE_GROUP_OK'), ('TP38.1', 'AUX_GROUP_OK'), ('TP5.1', 'ALL_RAILS_OK'),
        ('TP1.1', 'PROGRAM_N'), ('TP2.1', 'INIT_N'), ('TP3.1', 'DONE'),
        ('U6.8', 'IO_1V8'), ('C22.1', 'IO_1V8'), ('C22.2', 'GND'),
        ('U6.1', 'SPI_CS_N'), ('R23.2', 'SPI_CS_N'), ('R4.2', 'PERST_1V8_N'),
        ('C74.1', 'IO_1V8'), ('C74.2', 'GND'), ('C71.1', 'CORE_1V1'), ('C71.2', 'GND'),
        ('C81.1', 'SERDES_1V1'), ('C81.2', 'GND'), ('C79.1', 'RX_1V1'), ('C79.2', 'GND'),
        ('C80.1', 'TX_1V1'), ('C80.2', 'GND'), ('C161.1', 'TX_1V1'), ('C161.2', 'GND'),
        ('C73.1', 'AUX_2V5'), ('C73.2', 'GND'), ('C83.1', 'SERDES_2V5'), ('C83.2', 'GND'),
    ),
    'B1': (
        ('JP1.1', 'GND'), ('JP1.2', 'M_3V3_IN'),
        ('TP8.1', 'M_3V3_IN'), ('TP9.1', 'M_3V3'), ('TP18.1', 'GND'),
        ('TP1.1', 'M_PWR_EN'), ('TP2.1', 'M_PERST_N'), ('JM1.22', 'M_PERST_N'),
    ),
}
LOADS = {
    'NT1': 'U1.P9', 'NT3': 'U1.U6', 'NT4': 'U1.P15',
    'NT5': 'U1.T8', 'NT6': 'U1.T10', 'NT7': 'U1.V11',
}
BRANCHES = {
    'CORE_1V1': ('R102.1', 'C71.1', (121.4, 104.8)),
    'VIN_PROTECTED': ('NT8.1', 'TP7.1', (102.35, 99.3)),
}


def pad_inventory(board):
    return {f'{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}': pad
            for pad in board.GetPads() if pad.GetNumber()}


def probe_geometry(board, pads, expected):
    rows = {}
    for ref, net in expected:
        pad = pads[ref]
        assert pad.GetNetname().rsplit('/', 1)[-1] == net, ref
        footprint = pad.GetParentFootprint()
        face = footprint.GetLayer()
        assert face in (pcb.F_Cu, pcb.B_Cu)
        assert pad.IsOnLayer(pcb.F_Mask if face == pcb.F_Cu else pcb.B_Mask), ref
        rows[ref] = {'net': net, 'face': board.GetLayerName(face), 'xy_mm': xy(pad.GetPosition()),
                     'footprint': str(footprint.GetFPID().GetLibItemName())}
    return rows


def branch_geometry(board, pads, net, start, end, via):
    """Verify the copper branch between two known pads without traversing planes."""
    source, target = pads[start], pads[end]
    assert source.GetNetname() == target.GetNetname() == net
    adjacency = defaultdict(set)
    for item in board.GetTracks():
        if item.GetNetname() != net:
            continue
        if item.Type() == pcb.PCB_VIA_T:
            point = xy(item.GetPosition())
            nodes = [(layer, point) for layer in board.GetEnabledLayers().CuStack()
                     if item.IsOnLayer(layer)]
            for node in nodes:
                adjacency[node].update(other for other in nodes if other != node)
        else:
            a, b = ((item.GetLayer(), xy(pos)) for pos in (item.GetStart(), item.GetEnd()))
            adjacency[a].add(b)
            adjacency[b].add(a)
    first, last = ((item.GetParentFootprint().GetLayer(), xy(item.GetPosition())) for item in (source, target))
    previous = {first: None}
    pending = [first]
    for point in pending:
        for neighbor in sorted(adjacency.get(point, ())):
            if neighbor not in previous:
                previous[neighbor] = point
                pending.append(neighbor)
        if point == last:
            break
    assert last in previous, (net, start, end)
    path = []
    while last is not None:
        layer, at = last
        path.append({'layer': board.GetLayerName(layer), 'xy_mm': at})
        last = previous[last]
    assert any(row['xy_mm'] == via for row in path)
    assert any(t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net and xy(t.GetPosition()) == via
               for t in board.GetTracks())
    return list(reversed(path))


def sense_geometry(board, pads):
    expected = {}
    for rail, tie, pin, upper, lower in DIVIDERS:
        expected[f'SENSE_{rail}'] = {f'{upper[-1]}.2', f'{lower}.1', pin}
        if tie:
            expected[f'KELVIN_{rail}'] = {f'{tie}.2', f'{upper[0]}.1'}
        if len(upper) > 1:
            expected[f'Net-({upper[0]}-Pad2)'] = {f'{upper[0]}.2', f'{upper[1]}.1'}
    actual = audit_supplies(board, {net: min(refs).split('.') for net, refs in expected.items()},
                            include_groups=False)
    assert {ref for ref in pads if ref.startswith('NT')} == {
        f'{tie}.{pin}' for _, tie, *_ in DIVIDERS if tie for pin in ('1', '2')}
    routes = {}
    for net, refs in expected.items():
        result = actual[net]
        connected = {'.'.join(pad) for pad in result['source_connected_pads']}
        assert result['pass'] and result['total_pads'] == len(refs) and connected == refs, (net, connected)
        assert not result['source_connected_regions'], net
        tracks = [t for t in board.GetTracks() if t.GetNetname() == net and t.Type() != pcb.PCB_VIA_T]
        length = Counter()
        for track in tracks:
            length[board.GetLayerName(track.GetLayer())] += pcb.ToMM(track.GetLength())
        routes[net] = {'pads': sorted(refs), 'via_count': len(result['via_spans']),
                       'track_lengths_mm': {layer: round(total, 6) for layer, total in sorted(length.items())}}
    pickups = {}
    for tie, load in LOADS.items():
        source, target = pads[f'{tie}.1'], pads[load]
        assert source.GetNetname() == target.GetNetname()
        overlap = positive_copper(source, pcb.F_Cu).intersection(positive_copper(target, pcb.F_Cu)).area
        assert overlap > .015, (tie, load, overlap)
        pickups[tie] = {'load': load, 'xy_mm': xy(source.GetPosition()), 'copper_overlap_mm2': round(overlap, 6)}
    branches = {
        net: {'from': start, 'to': end, 'via_xy_mm': via,
              'copper_path': branch_geometry(board, pads, net, start, end, via)}
        for net, (start, end, via) in BRANCHES.items()
    }
    return {'precision_signal_routes': routes, 'bga_kelvin_pickups': pickups, 'direct_supply_branches': branches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    sources = {name: project.with_suffix('.kicad_pcb') for name, project in PROJECTS.items()}
    boards = {name: pcb.LoadBoard(str(path)) for name, path in sources.items()}
    pads = {name: pad_inventory(board) for name, board in boards.items()}
    report = {
        'scope': 'Saved KiCad copper connectivity and nominal probe locations. Fixture clearance and measured voltages are separate.',
        'source_pcbs': {name: {'file': path.relative_to(Path(__file__).resolve().parents[1]).as_posix(),
                               'sha256': sha256(path.read_bytes()).hexdigest()}
                        for name, path in sources.items()},
        'probes': {name: probe_geometry(board, pads[name], PROBES[name]) for name, board in boards.items()},
        **sense_geometry(boards['A3'], pads['A3']),
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
