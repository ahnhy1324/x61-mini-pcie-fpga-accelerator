"""Read copper from the NTC trial and compare it with the A3 review board."""

import argparse
from collections import Counter
import json
from math import atan2, degrees
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import ground_reference_copper, polyset, positive_copper, xy
from route_card_a3 import track_key
from shapely import LineString, Point, box, line_merge, union_all

HIGH_SPEED = {'HOST_RX_P', 'HOST_RX_N', 'HOST_TX_P', 'HOST_TX_N', 'FPGA_TX_P', 'FPGA_TX_N',
              'REFCLK_P', 'REFCLK_N', 'CLK_AC_P', 'CLK_AC_N', 'USB_DP', 'USB_DM',
              'USB_DP_PORT', 'USB_DM_PORT'}
SENSOR = 'THERM_NTC'
LAUNCHES = {(113.40, 98.40), (126.45, 97.85)}
NORTH_SENSOR_VIA = (126.75, 94.90)
NEW_POWER_VIA = (125.265, 95.285)
COLD_REFERENCE_VIA = (125.80, 95.30)
COLD_DIVIDER_VIA = (123.98, 94.90)
HOT_DIVIDER_RETURN = (128.38, 99.551)
HOT_PERMIT = 'THERM_COOL'
HOT_PERMIT_LAUNCHES = {(105.57, 102.69), (128.60, 97.50)}
COLD_PERMIT = 'THERM_WARM'
COLD_PERMIT_LAUNCHES = {(103.65, 103.65), (127.68, 94.55)}
MOVED_RETURN = (112.38, 102.83)


def high_speed(board):
    return Counter(track_key(item) for item in board.GetTracks()
                   if item.GetNetname().rsplit('/', 1)[-1] in HIGH_SPEED)


def traces(board, net, layer):
    items = [item for item in board.GetTracks()
             if not isinstance(item, pcb.PCB_VIA) and item.GetLayer() == layer and item.GetNetname() == net]
    return union_all([LineString([xy(item.GetStart()), xy(item.GetEnd())]) for item in items])


def clearances(signal, copper):
    return [{'net': net, 'distance_mm': round(distance, 6)}
            for distance, net in sorted((signal.distance(shape), name) for name, shape in copper.items())[:5]]


def fixed_foreign_copper(board, layer, net):
    group = {}
    for obj in [*board.GetTracks(), *board.GetPads()]:
        if obj.IsOnLayer(layer) and obj.GetNetname() != net:
            shape = positive_copper(obj, layer)
            if not shape.is_empty:
                group.setdefault(obj.GetNetname(), []).append(shape)
    return {name: union_all(shapes) for name, shapes in group.items()}


def sensor_geometry(board):
    line = traces(board, SENSOR, pcb.In1_Cu)
    outer = traces(board, SENSOR, pcb.B_Cu)
    merged = line_merge(line)
    far = (113.40, 98.40)
    junction = (126.45, 97.85)
    assert merged.geom_type == 'LineString' and {merged.coords[0], merged.coords[-1]} == {far, NORTH_SENSOR_VIA}
    assert Point(junction).distance(merged) < .000001
    assert all(outer.distance(Point(via)) < .000001 for via in LAUNCHES | {NORTH_SENSOR_VIA})
    comparator = board.FindFootprintByReference('U45')
    for pin in ('3', '6'):
        pad = comparator.FindPadByNumber(pin)
        assert pad.GetNetname() == SENSOR and outer.intersects(positive_copper(pad, pcb.B_Cu))
    sensor_pads = {}
    for ref, pin in (('TH1', '1'), ('C170', '1'), ('R167', '2')):
        part = board.FindFootprintByReference(ref)
        pad = part.FindPadByNumber(pin)
        assert part.GetLayer() == pcb.B_Cu and pad.GetNetname() == SENSOR
        assert outer.intersects(positive_copper(pad, pcb.B_Cu))
        sensor_pads[ref] = xy(pad.GetPosition())
    r167 = board.FindFootprintByReference('R167')
    bias_pad = r167.FindPadByNumber('1')
    assert bias_pad.GetNetname() == 'VIN_PROTECTED'
    assert traces(board, 'VIN_PROTECTED', pcb.B_Cu).intersects(positive_copper(bias_pad, pcb.B_Cu))
    length_to_junction = merged.project(Point(junction))
    if merged.coords[0] == far:
        length_to_junction = merged.length - length_to_junction
    actual = fixed_foreign_copper(board, pcb.In1_Cu, SENSOR)
    conductor = line.buffer(.125/2)
    projected = {}
    for layer in (pcb.F_Cu, pcb.In2_Cu):
        overlaps = {}
        for z in board.Zones():
            if z.IsOnLayer(layer) and not z.GetIsRuleArea():
                area = conductor.intersection(polyset(z.GetFilledPolysList(layer))).area
                if area > 1e-6:
                    overlaps[z.GetNetname()] = overlaps.get(z.GetNetname(), 0.) + area
        projected[board.GetLayerName(layer)] = {name: round(area, 6) for name, area in sorted(overlaps.items())}
    _, ground = ground_reference_copper(board, pcb.In1_Cu)
    nearby = ground.intersection(line.buffer(.5))
    assert not nearby.is_empty
    return {
        'sensor_and_bias_pad_positions_mm': sensor_pads,
        'bias_supply_pad_position_mm': xy(bias_pad.GetPosition()),
        'length_In1_mm': round(line.length, 6),
        'length_B_mm': round(outer.length, 6),
        'length_In1_between_comparator_vias_mm': round(length_to_junction, 6),
        'nearest_fixed_same_layer_copper': clearances(conductor, actual),
        'centerline_farther_than_0p5mm_from_coplanar_ground_mm': round(line.difference(nearby.buffer(.5)).length, 6),
        'neighbor_layer_zone_overlap_mm2': projected,
        'scope': 'Projected geometry only. Coupled noise and circuit switching margins are not simulated.',
    }


def permit_geometry(board, net, launches, pins):
    inner = line_merge(traces(board, net, pcb.In1_Cu))
    outer = traces(board, net, pcb.B_Cu)
    assert inner.geom_type == 'LineString' and {inner.coords[0], inner.coords[-1]} == launches
    assert all(outer.distance(Point(via)) < .000001 for via in launches)
    for ref, pin in pins:
        pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
        assert pad.GetNetname() == net
        assert outer.intersects(positive_copper(pad, pcb.B_Cu))

    widths = set()
    for t in board.GetTracks():
        if t.GetNetname() != net or isinstance(t, pcb.PCB_VIA):
            continue
        widths.add(pcb.ToMM(t.GetWidth()))
        dx, dy = xy(t.GetEnd() - t.GetStart())
        assert min(abs(dx), abs(dy), abs(abs(dx) - abs(dy))) < .0000015
    assert widths == {.10}
    directions = [degrees(atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(inner.coords, inner.coords[1:])]
    bends = [abs((b - a + 180) % 360 - 180) for a, b in zip(directions, directions[1:])]
    assert max(bends) <= 45.001
    clearance = {}
    for layer, line in ((pcb.In1_Cu, inner), (pcb.B_Cu, outer)):
        clearance[board.GetLayerName(layer)] = clearances(
            line.buffer(.05), fixed_foreign_copper(board, layer, net))
    # The outer launches and their paired holes are also covered by KiCad DRC.
    return {'trace_width_mm': .10, 'maximum_inner_bend_deg': round(max(bends), 3),
            'length_In1_mm': round(inner.length, 6), 'length_B_mm': round(outer.length, 6),
            'nearest_fixed_foreign_copper': clearance}


def pulldown_geometry(board):
    records = {}
    for ref, net, layer, endpoint, ground_via in (
        ('R178', HOT_PERMIT, pcb.F_Cu, (128.60, 97.50), (128.234327, 98.420389)),
        ('R179', 'THERM_WARM', pcb.B_Cu, (104.80, 103.295), (101.9125, 104.96)),
    ):
        part = board.FindFootprintByReference(ref)
        pin = part.FindPadByNumber('1')
        gnd = part.FindPadByNumber('2')
        assert part.GetLayer() == layer and pin.GetNetname() == net and gnd.GetNetname() == 'GND'
        merged = line_merge(traces(board, net, layer))
        paths = merged.geoms if merged.geom_type == 'MultiLineString' else [merged]
        pin_center = xy(pin.GetPosition())
        path, = (path for path in paths if pin_center in (path.coords[0], path.coords[-1])
                 and endpoint in path.coords)
        length = abs(path.project(Point(endpoint)) - path.project(Point(pin_center)))
        assert traces(board, 'GND', layer).intersects(positive_copper(gnd, layer))
        assert any(isinstance(t, pcb.PCB_VIA) and t.GetNetname() == 'GND' and xy(t.GetPosition()) == ground_via
                   for t in board.GetTracks())
        records[ref] = {'layer': board.GetLayerName(layer), 'net': net, 'signal_length_mm': round(length, 6),
                        'placement_mm': xy(part.GetPosition()), 'ground_via_mm': ground_via}
    return records


def via_geometry(board):
    layers = list(board.GetEnabledLayers().CuStack())
    all_vias = [item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)]
    targets = {**dict.fromkeys(LAUNCHES | {NORTH_SENSOR_VIA}, SENSOR), NEW_POWER_VIA: 'VIN_PROTECTED',
               **dict.fromkeys(HOT_PERMIT_LAUNCHES, HOT_PERMIT),
               **dict.fromkeys(COLD_PERMIT_LAUNCHES, COLD_PERMIT), MOVED_RETURN: 'GND',
               COLD_REFERENCE_VIA: 'THERM_COLD_REF', COLD_DIVIDER_VIA: 'THERM_COLD_REF',
               HOT_DIVIDER_RETURN: 'GND'}
    selected = [via for via in all_vias if xy(via.GetPosition()) in targets]
    assert len(selected) == len(targets)
    items = [*board.GetTracks(), *board.GetPads()]
    result = []
    for via in sorted(selected, key=lambda part: xy(part.GetPosition())):
        assert via.GetDrillValue() == pcb.FromMM(.15)
        position = xy(via.GetPosition())
        net = via.GetNetname()
        assert net == targets[position]
        land = [pcb.ToMM(via.GetWidth(layer)) for layer in layers]
        assert min(land) == .39
        tool = Point(position).buffer(.182/2, quad_segs=64)
        near = [item for item in items if item.m_Uuid.AsString() != via.m_Uuid.AsString() and
                item.GetBoundingBox().Inflate(pcb.FromMM(.65)).Contains(via.GetPosition())]
        gaps = {}
        for layer in layers:
            copper = [shape for item in near if item.IsOnLayer(layer) and item.GetNetname() != net
                      and not (shape := positive_copper(item, layer)).is_empty]
            for zone in board.Zones():
                if zone.IsOnLayer(layer) and zone.GetNetname() != net and not zone.GetIsRuleArea():
                    shape = polyset(zone.GetFilledPolysList(layer))
                    if not shape.is_empty:
                        copper.append(shape)
            gaps[board.GetLayerName(layer)] = round(min(tool.distance(shape) for shape in copper), 6)
        hole_gaps = []
        for other in all_vias:
            if other.m_Uuid.AsString() != via.m_Uuid.AsString():
                center = Point(xy(other.GetPosition()))
                # Screen both holes with the same 32 um addition to the finished hole diameter.
                radius = (pcb.ToMM(other.GetDrillValue()) + .032)/2
                hole_gaps.append(tool.distance(center) - radius)
        result.append({'net': net, 'xy_mm': position, 'diameters_mm': land,
                       'minimum_ring_with_0p182mm_tool_and_0p020mm_radial_allowance_mm':
                           round((min(land)-.182)/2-.020, 6),
                       'tool_to_foreign_copper_clearance_mm': gaps,
                       'tool_to_nearest_via_tool_edge_mm': round(min(hole_gaps), 6)})
    return result


def cold_feedback_geometry(board):
    front, rear = pcb.F_Cu, pcb.B_Cu
    r177 = board.FindFootprintByReference('R177')
    assert r177.GetLayer() == front
    ref, out = r177.FindPadByNumber('2'), r177.FindPadByNumber('1')
    u45 = board.FindFootprintByReference('U45').FindPadByNumber('5')
    net = 'THERM_COLD_REF'
    assert ref.GetNetname() == u45.GetNetname() == net
    assert out.GetNetname() == COLD_PERMIT
    upper, lower = traces(board, net, front), traces(board, net, rear)
    assert upper.distance(Point(COLD_REFERENCE_VIA)) < .000001
    assert lower.distance(Point(COLD_REFERENCE_VIA)) < .000001
    assert upper.intersects(positive_copper(ref, front))
    assert lower.intersects(positive_copper(u45, rear))
    assert traces(board, COLD_PERMIT, front).intersects(positive_copper(out, front))
    link = line_merge(traces(board, net, pcb.In2_Cu))
    assert link.geom_type == 'LineString'
    assert {link.coords[0], link.coords[-1]} == {COLD_REFERENCE_VIA, COLD_DIVIDER_VIA}
    r175 = board.FindFootprintByReference('R175')
    r176 = board.FindFootprintByReference('R176')
    assert r175.GetLayer() == rear and r176.GetLayer() == front
    assert lower.distance(Point(COLD_DIVIDER_VIA)) < .000001
    pads = ((r175, '1', 'VIN_PROTECTED'), (r175, '2', net), (r176, '1', net), (r176, '2', 'GND'))
    for resistor, number, expected_net in pads:
        pad = resistor.FindPadByNumber(number)
        layer = resistor.GetLayer()
        assert pad.GetNetname() == expected_net
        assert traces(board, expected_net, layer).intersects(positive_copper(pad, layer))
    return {'R177_xy_mm': xy(r177.GetPosition()), 'via_xy_mm': COLD_REFERENCE_VIA,
            'R175_xy_mm': xy(r175.GetPosition()), 'R176_xy_mm': xy(r176.GetPosition()),
            'divider_via_xy_mm': COLD_DIVIDER_VIA, 'divider_In2_length_mm': round(link.length, 6),
            'reference_track_length_F_mm': round(upper.length, 6),
            'reference_track_length_B_mm': round(lower.length, 6),
            'output_branch_mm': round(traces(board, COLD_PERMIT, front).length, 6)}


def hot_feedback_geometry(board):
    layer = pcb.F_Cu
    part = board.FindFootprintByReference('R172')
    assert part.GetLayer() == layer
    measurements = {}
    courtyard = polyset(part.GetCourtyard(layer))
    neighbors = [(courtyard.distance(polyset(other.GetCourtyard(layer))), other.GetReference())
                 for other in board.GetFootprints()
                 if other != part and other.GetLayer() == layer and not other.GetCourtyard(layer).IsEmpty()]
    distance, neighbor = min(neighbors)
    assert distance >= .15, (distance, neighbor)
    for pin, net, launch in (('1', HOT_PERMIT, (128.60, 97.50)), ('2', SENSOR, (126.45, 97.85))):
        pad = part.FindPadByNumber(pin)
        assert pad.GetNetname() == net
        paths = line_merge(traces(board, net, layer))
        paths = paths.geoms if paths.geom_type == 'MultiLineString' else [paths]
        end = xy(pad.GetPosition())
        path, = (path for path in paths if end in (path.coords[0], path.coords[-1]) and launch in path.coords)
        coordinates = list(path.coords)
        if coordinates[0] != end:
            coordinates.reverse()
        branch = coordinates[:coordinates.index(launch) + 1]
        directions = [degrees(atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(branch, branch[1:])]
        assert all(abs((b - a + 180) % 360 - 180) <= 45.001 for a, b in zip(directions, directions[1:]))
        for item in board.GetTracks():
            if not isinstance(item, pcb.PCB_VIA) and item.GetLayer() == layer and item.GetNetname() == net:
                assert pcb.ToMM(item.GetWidth()) == .10
        measurements[pin] = {'net': net, 'length_mm': round(LineString(branch).length, 6), 'via_xy_mm': launch,
                             'pad_xy_mm': end}
    return {'position_mm': xy(part.GetPosition()), 'trace_width_mm': .10, 'pin_branches': measurements,
            'nearest_component_courtyard': neighbor, 'courtyard_clearance_mm': round(distance, 6)}


def rear_body_outline(part):
    segments = [item.GetBoundingBox() for item in part.GraphicalItems()
                if isinstance(item, pcb.PCB_SHAPE) and item.GetLayer() == pcb.B_Fab]
    return union_all([box(*xy(segment.GetOrigin()), *xy(segment.GetEnd())) for segment in segments])


def hot_divider_geometry(board):
    rear = pcb.B_Cu
    upper = board.FindFootprintByReference('R173')
    lower = board.FindFootprintByReference('R174')
    assert upper.GetLayer() == lower.GetLayer() == rear
    reference = 'THERM_HOT_REF'
    vin = 'VIN_PROTECTED'
    comparator = board.FindFootprintByReference('U45')
    junction = (127.35, 97.46)
    endpoints = (('U45.2', comparator.FindPadByNumber('2')), ('R173.2', upper.FindPadByNumber('2')),
                 ('R174.1', lower.FindPadByNumber('1')))
    linework = line_merge(traces(board, reference, rear))
    assert linework.geom_type == 'MultiLineString' and len(linework.geoms) == len(endpoints)
    branches = {}
    for name, pad in endpoints:
        assert pad.GetNetname() == reference
        branch, = (path for path in linework.geoms if {path.coords[0], path.coords[-1]} == {xy(pad.GetPosition()), junction})
        directions = [degrees(atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(branch.coords, branch.coords[1:])]
        assert all(abs((b - a + 180) % 360 - 180) <= 45.001 for a, b in zip(directions, directions[1:]))
        branches[name] = round(branch.length, 6)
    items = [item for item in board.GetTracks() if not isinstance(item, pcb.PCB_VIA)
             and item.GetNetname() == reference]
    assert all(item.GetLayer() == rear and pcb.ToMM(item.GetWidth()) == .10 for item in items)
    upper_supply = upper.FindPadByNumber('1')
    assert upper_supply.GetNetname() == vin
    supply_pad = comparator.FindPadByNumber('8')
    supply_route = line_merge(traces(board, vin, rear))
    assert any(xy(upper_supply.GetPosition()) in (path.coords[0], path.coords[-1])
               and xy(supply_pad.GetPosition()) in path.coords for path in supply_route.geoms)
    cap = board.FindFootprintByReference('C151')
    ground = traces(board, 'GND', rear)
    for pin, net, geometry in (('1', vin, supply_route), ('2', 'GND', ground)):
        pad = cap.FindPadByNumber(pin)
        assert pad.GetNetname() == net and geometry.intersects(positive_copper(pad, rear))
    return_pad = lower.FindPadByNumber('2')
    assert return_pad.GetNetname() == 'GND'
    assert ground.distance(Point(HOT_DIVIDER_RETURN)) < .000001
    assert ground.distance(Point(xy(return_pad.GetPosition()))) < .000001
    courtyard = polyset(upper.GetCourtyard(rear))
    neighbors = [(courtyard.distance(polyset(other.GetCourtyard(rear))), other)
                 for other in board.GetFootprints()
                 if other != upper and other.GetLayer() == rear and not other.GetCourtyard(rear).IsEmpty()]
    distance, neighbor = min(neighbors, key=lambda row: row[0])
    assert distance >= .12, (distance, neighbor.GetReference())
    body = rear_body_outline(upper)
    nearby_clearance = {other.GetReference(): round(body.distance(rear_body_outline(other)), 6)
                        for gap, other in neighbors if gap < .40}
    assert nearby_clearance and min(nearby_clearance.values()) > .40, nearby_clearance
    return {'R173_xy_mm': xy(upper.GetPosition()), 'R174_xy_mm': xy(lower.GetPosition()),
            'R173_nearest_component_courtyard': neighbor.GetReference(), 'R173_courtyard_clearance_mm': round(distance, 6),
            'R173_nearby_nominal_body_clearance_mm': nearby_clearance,
            'C151_xy_mm': xy(cap.GetPosition()), 'reference_junction_xy_mm': junction,
            'reference_branch_lengths_mm': branches, 'reference_width_mm': .10,
            'return_via_xy_mm': HOT_DIVIDER_RETURN,
            'nearest_fixed_foreign_copper': clearances(linework.buffer(.05), fixed_foreign_copper(board, rear, reference))}


def timer_geometry(board):
    layer = pcb.B_Cu
    net = 'CT_THERMAL_OK'
    timer = board.FindFootprintByReference('C171')
    u44 = board.FindFootprintByReference('U44')
    ends = {xy(u44.FindPadByNumber('5').GetPosition()), xy(timer.FindPadByNumber('1').GetPosition())}
    route = line_merge(traces(board, net, layer))
    assert route.geom_type == 'LineString' and {route.coords[0], route.coords[-1]} == ends
    tracks = [item for item in board.GetTracks() if item.GetNetname() == net]
    assert all(item.GetLayer() == layer and not isinstance(item, pcb.PCB_VIA)
               and item.GetWidth() == pcb.FromMM(.10) for item in tracks)
    bypass = board.FindFootprintByReference('C169')
    supply_pad = bypass.FindPadByNumber('1')
    supply = line_merge(traces(board, 'VIN_PROTECTED', layer))
    assert supply.intersects(positive_copper(supply_pad, layer))
    return_via = (104.0375, 104.51)
    ground = traces(board, 'GND', layer)
    for cap in (timer, bypass):
        pad = cap.FindPadByNumber('2')
        assert pad.GetNetname() == 'GND' and ground.intersects(positive_copper(pad, layer))
    assert ground.intersects(Point(return_via))
    assert xy(bypass.GetPosition()) == (104.20, 105.94)
    return {'C171_xy_mm': xy(timer.GetPosition()), 'C169_xy_mm': xy(bypass.GetPosition()),
            'timer_trace_length_mm': round(route.length, 6), 'timer_trace_width_mm': .10,
            'capacitor_return_via_xy_mm': return_via}


def compare_environment(before, after):
    key = 'sensitive_reference_plane_windows'
    baseline = {(row['net'], row['signal_layer']): row for row in before[key]}
    candidate = {(row['net'], row['signal_layer']): row for row in after[key]}
    assert not baseline.keys() - candidate.keys()
    added = candidate.keys() - baseline.keys()
    assert added <= {('CT_THERMAL_OK', 'B.Cu')}
    timer = candidate.get(('CT_THERMAL_OK', 'B.Cu'))
    assert timer and timer['reference_layer'] == 'In6.Cu'
    assert timer['raw_centerline_without_plane_mm'] == 0
    changed = []
    for name, old in baseline.items():
        row = candidate[name]
        if old == row:
            continue
        changed.append({'net': name[0], 'signal_layer': name[1],
                        'reference_layer': row['reference_layer'],
                        'centerline_gap_before_after_mm': [old['raw_centerline_without_plane_mm'],
                                                           row['raw_centerline_without_plane_mm']],
                        'area_without_ground_before_after_mm2': [old['comparison_window_without_plane_mm2'],
                                                                row['comparison_window_without_plane_mm2']]})
    assert not any(row['net'] in HIGH_SPEED for row in changed), changed
    switch_key = 'switch_to_sensitive_clearance'
    assert before[switch_key] == [row for row in after[switch_key] if row['net2'] != 'CT_THERMAL_OK']
    return {'existing_reference_windows': len(baseline), 'changed_windows': changed,
            'timer_reference_window': timer,
            'existing_switch_clearances_identical': len(before[switch_key])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('before_environment', type=Path)
    args = parser.parse_args()
    trial = args.trial.resolve()
    board = pcb.LoadBoard(str(trial/'x61_accel.kicad_pcb'))
    old = pcb.LoadBoard(str(args.reference.resolve()))
    assert board.GetCopperLayerCount() == old.GetCopperLayerCount() == 8
    assert high_speed(board) == high_speed(old)
    drc = json.loads((trial/'drc.json').read_bytes())
    assert not drc['violations'] and not drc['unconnected_items']
    assert not drc['schematic_parity'], drc['schematic_parity']
    probe = board.FindFootprintByReference('TP30').FindPadByNumber('1')
    assert probe.GetNetname() == 'USB_MAIN_EN' and xy(probe.GetSize()) == (.50, .50)
    assert probe.IsOnLayer(pcb.F_Mask) and not probe.IsOnLayer(pcb.F_Paste)
    evidence = {
        'copper_layers': board.GetCopperLayerCount(), 'geometry_violations': len(drc['violations']),
        'unconnected_items': len(drc['unconnected_items']),
        'missing_footprints': len(drc['schematic_parity']),
        'high_speed_route_objects_matching': sum(high_speed(board).values()), 'sensor': sensor_geometry(board),
        'hot_permit': permit_geometry(board, HOT_PERMIT, HOT_PERMIT_LAUNCHES, (('U44', '3'), ('U45', '1'))),
        'cold_permit': permit_geometry(board, COLD_PERMIT, COLD_PERMIT_LAUNCHES, (('U44', '1'), ('U45', '7'))),
        'usb_probe_xy_mm': xy(probe.GetPosition()),
        'permit_pulldowns': pulldown_geometry(board),
        'timer': timer_geometry(board),
        'cold_feedback': cold_feedback_geometry(board),
        'hot_feedback': hot_feedback_geometry(board),
        'hot_divider': hot_divider_geometry(board),
        'new_vias': via_geometry(board),
        'environment': compare_environment(json.loads(args.before_environment.read_bytes()),
                                           json.loads((trial/'env.json').read_bytes())),
    }
    (trial/'routing-evidence.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    main()
