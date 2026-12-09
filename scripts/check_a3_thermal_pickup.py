"""Verify that the A3 thermal monitor picks up the sensor-side supply.

Run with KiCad's Python. The test removes the load-side feed in memory
and checks copper connectivity. It never saves or modifies the source board.
"""
import argparse
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree
import json

import pcbnew as pcb

from pcb_supply_connectivity import audit


NET = 'THERMAL_1V8'
COPPER_RESISTIVITY_20C = 1.724e-8  # ohm*m at 20 C
POINTS = {
    'ldo': ('U45', '1'),
    'output_cap': ('C171', '1'),
    'sensor': ('U42', '5'),
    'sensor_cap': ('C151', '1'),
    'pullup': ('R167', '1'),
    'monitor': ('R168', '1'),
}
FEED_VIA = (129.0, 94.64)
SENSOR_VIA = (115.8, 100.0)
MONITOR_VIA = (129.02, 96.15)


def at(point):
    return tuple(round(value, 6) for value in pcb.ToMM(point))


def verify(board_path, netlist):
    board = pcb.LoadBoard(str(board_path))
    points = {role: board.FindFootprintByReference(ref).FindPadByNumber(pin)
              for role, (ref, pin) in POINTS.items()}
    schematic = ElementTree.parse(netlist)
    pins = {(part.attrib['ref'], part.attrib['pin']): row.attrib['name']
            for row in schematic.findall('nets/net') for part in row.findall('node')}
    assert all(points[role].GetNetname() == pins[terminal] == NET
               for role, terminal in POINTS.items())
    assert not any(zone.GetNetname() == NET for zone in board.Zones())
    vias = {at(track.GetPosition()): track for track in board.GetTracks()
            if track.Type() == pcb.PCB_VIA_T and track.GetNetname() == NET}
    assert {FEED_VIA, SENSOR_VIA, MONITOR_VIA} <= vias.keys()
    tracks = [track for track in board.GetTracks()
              if track.Type() == pcb.PCB_TRACE_T and track.GetNetname() == NET]
    inner = [track for track in tracks if track.GetLayer() == pcb.In1_Cu]
    edges = defaultdict(list)
    for track in inner:
        ends = at(track.GetStart()), at(track.GetEnd())
        for node, other in (ends, ends[::-1]):
            edges[node].append((other, track))

    def path(start, finish):
        route = []
        coordinates = [start]
        previous = None
        while start != finish:
            choices = [(point, track) for point, track in edges[start] if point != previous]
            assert len(choices) == 1, (start, choices)
            point, track = choices[0]
            assert point not in coordinates, (start, point)
            route.append(track)
            coordinates.append(point)
            previous, start = start, point
        return route, coordinates

    feed, feed_points = path(FEED_VIA, SENSOR_VIA)
    sense, sense_points = path(MONITOR_VIA, SENSOR_VIA)
    assert len(inner) == len(feed) + len(sense)
    assert all(pcb.ToMM(track.GetWidth()) == .125 for track in inner)
    # The two branches approach one barrel without another same-net copper
    # contact. Drill geometry and plane changes are independently reviewed.
    def reached_from_ldo():
        connected = audit(board, NET, POINTS['ldo'], include_groups=False)
        reached = set(connected['source_connected_pads'])
        return {role for role, terminal in POINTS.items() if terminal in reached}

    assert reached_from_ldo() == POINTS.keys()
    feed_length = sum(pcb.ToMM(track.GetLength()) for track in feed)
    sense_length = sum(pcb.ToMM(track.GetLength()) for track in sense)
    nominal_ohms = COPPER_RESISTIVITY_20C * (sense_length * 1e-3) / (.125e-3 * 35e-6)
    cases = {}
    for name, path_to_open, expected_reach in (
        ('feed_open', feed, {'ldo', 'output_cap'}),
        ('sense_open', sense, {'ldo', 'sensor', 'sensor_cap', 'pullup', 'output_cap'}),
    ):
        cuts = []
        for segment in path_to_open:
            removed = sorted((at(segment.GetStart()), at(segment.GetEnd())))
            board.Remove(segment)
            reached = reached_from_ldo()
            board.Add(segment)
            assert reached == expected_reach, (name, removed, reached)
            cuts.append(removed)
        cases[name] = {'removed_segments_mm': cuts, 'still_connected_to_U45': sorted(expected_reach)}
    return {'pickup_at_sensor_via_mm': SENSOR_VIA, 'feed_launch_mm': FEED_VIA,
            'sense_termination_mm': MONITOR_VIA, 'feed_length_mm': round(feed_length, 5),
            'sense_length_mm': round(sense_length, 5), 'uniform_inner_width_mm': .125,
            'feed_path_mm': feed_points, 'sense_path_mm': sense_points,
            'sense_resistance_estimate_35um_20c_ohm': round(nominal_ohms, 5),
            'sense_drop_estimate_at_44uA_uV': round(nominal_ohms * 44, 3),
            'physical_open_checks': cases}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    parser.add_argument('netlist', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = verify(args.pcb, args.netlist)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
