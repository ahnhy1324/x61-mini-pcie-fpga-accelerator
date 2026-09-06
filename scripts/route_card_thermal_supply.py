"""Local TMP302 supply/bypass routing for the reviewed A3 placement.

prepare(board) adds only VIN_PROTECTED B.Cu tracks and one .4/.2 through
via to the caller's memory board. No source board is loaded or saved on import.
The new via is a future VIN trunk connection, not a completed power supply.
"""
from pathlib import Path
import argparse
import collections
import json
import math
import sys

import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/routing-deps'))
from shapely.geometry import Point, LineString
from route_card_support import Support, xy, name, pad_layer
from route_card_u1_escape import ViaGeometry
from card_stack_profiles import card_profile

NET = 'VIN_PROTECTED'
SUPPLY_PADS = (('U42', '4'), ('U42', '5'), ('U42', '6'), ('C151', '1'))
GROUND_PADS = (('U42', '1'), ('U42', '2'), ('C151', '2'))
LOCAL_WIDTH = .15
FEED_WIDTH = .125


def _pads(board):
    return {(f.GetReference(), d.GetNumber()): d for f in board.GetFootprints()
            for d in f.Pads() if d.GetNumber()}


def _connected(board, seed):
    """Native copper graph; SWIG track wrappers may hold a real PCB_VIA."""
    board.BuildConnectivity()
    c = board.GetConnectivity()
    pending = list(c.GetConnectedTracks(seed))
    pads = {(seed.GetParentFootprint().GetReference(), seed.GetNumber())}
    seen, vias = set(), []
    while pending:
        t = pending.pop()
        key = t.m_Uuid.AsString()
        if key in seen or t.GetNetCode() != seed.GetNetCode():
            continue
        seen.add(key)
        if t.Type() == p.PCB_VIA_T:
            vias.append(p.Cast_to_PCB_VIA(t))
        pending.extend(c.GetConnectedTracks(t))
        for d in c.GetConnectedPads(t):
            if d.GetNetCode() == seed.GetNetCode():
                pads.add((d.GetParentFootprint().GetReference(), d.GetNumber()))
                pending.extend(c.GetConnectedTracks(d))
    return pads, vias


def prepare(board):
    pads = _pads(board)
    assert all(name(pads[k]) == NET and pad_layer(pads[k]) == p.B_Cu for k in SUPPLY_PADS)
    assert all(name(pads[k]) == 'GND' for k in GROUND_PADS)
    assert name(pads['U42', '3']) == 'INPUT_OK'
    q4, q5, q6, cap = [xy(pads[k].GetPosition()) for k in SUPPLY_PADS]
    # Reviewed placement relationship; an altered placement needs a new local
    # review instead of silently accepting an arbitrary long bypass route.
    for actual, expected in [(q4, (q5[0], q5[1]-.5)), (q6, (q5[0], q5[1]+.5)),
                             (cap, (q5[0]+1.05, q5[1]))]:
        assert math.dist(actual, expected) < .000003, ('Thermal local placement changed', actual, expected)
    via_xy = (round(cap[0]-2.6, 6), round(cap[1]+1.6, 6))
    launch = (cap[0], round(cap[1]+.6, 6))
    jobs = [('HYSTSET4_to_VS5', [q4, q5], LOCAL_WIDTH),
            ('VS5_to_TRIPSET1_6', [q5, q6], LOCAL_WIDTH),
            ('VS5_to_C151_1', [q5, cap], LOCAL_WIDTH),
            ('C151_1_to_future_VIN_entry', [cap, launch, via_xy], FEED_WIDTH)]
    report = {'status': 'THERMAL_LOCAL_SUPPLY_PREROUTE', 'net': NET,
              'managed_pads': list(SUPPLY_PADS), 'paths': [], 'failed': [],
              'via_mm': via_xy, 'via_diameter_mm': .4, 'via_drill_mm': .2,
              'full_VIN_network_completed': False,
              'incomplete_connection': 'The new through-via is an intentionally unfinished VIN trunk entry. No VIN plane or source path is added here.',
              'scope': 'U42.4 HYSTSET, .5 VS, .6 TRIPSET1 and C151.1. U42.3 INPUT_OK and existing ground copper are unchanged.'}
    existing = [p.Cast_to_PCB_VIA(t) for t in board.GetTracks()
                if t.Type() == p.PCB_VIA_T and name(t) == NET
                and math.dist(xy(t.GetPosition()), via_xy) < .000002]
    reached, connected_vias = _connected(board, pads['U42', '5'])
    if existing and set(SUPPLY_PADS) <= reached and any(v.m_Uuid.AsString() == existing[0].m_Uuid.AsString() for v in connected_vias):
        report['already_connected'] = True
        report['new_tracks'] = report['new_vias'] = 0
        return report
    assert not existing, 'Partial thermal route already exists; inspect before adding duplicate copper'
    router = Support(board)
    obstacle = router.obstacles(NET)[p.B_Cu]
    # Preflight every object before mutating memory, including all-layer via
    # copper and drill clearances. This fails closed if fixed routes change.
    via_check = ViaGeometry(board, router, NET)
    assert via_check.legal(via_xy), ('Thermal VIN via blocked', via_xy)
    off_pad_gap = Point(*via_xy).distance(router.all_pads)-.2
    assert off_pad_gap >= .025, ('Thermal VIN via overlaps a component land', off_pad_gap)
    for kind, path, width in jobs:
        line = LineString(path)
        gap = line.distance(obstacle)-width/2
        assert gap >= .128, ('Thermal supply path blocked', kind, gap)
        assert router.region.covers(line.buffer(width/2)), ('Thermal route outside reviewed routing area', kind)
        report['paths'].append({'kind': kind, 'layer': 'B.Cu', 'width_mm': width,
                                'points_mm': path, 'length_mm': line.length,
                                'minimum_foreign_copper_clearance_mm': gap})
    for _, path, width in jobs:
        router.track_path(pads['U42', '5'], path, width)
    router.via(pads['U42', '5'].GetNet(), via_xy)
    report.update({'new_tracks': sum(len(path)-1 for _, path, _ in jobs),
                   'new_vias': 1, 'via_annulus_to_nearest_pad_mm': off_pad_gap,
                   'filled_capped_via_in_pad': [],
                   'already_connected': False})
    return report


def audit(board, report):
    """Native local continuity and saved-plane ground-return measurements.

    The loop has two existing ground vias. We report their real copper paths
    and common filled-plane contact, without replacing the plane with a wire
    or claiming its current distribution/inductance was measured.
    """
    from audit_card_environment import Measurements, copper
    pads = _pads(board)
    reached, connected_vias = _connected(board, pads['U42', '5'])
    entry = tuple(report['via_mm'])
    via_reached = any(math.dist(xy(v.GetPosition()), entry) < .000002 for v in connected_vias)
    native_pass = set(SUPPLY_PADS) <= reached and via_reached
    m = Measurements(board)
    vs, cap = pads['U42', '5'], pads['C151', '1']
    supply = m.path(NET, p.B_Cu, xy(vs.GetPosition()), [xy(cap.GetPosition())])
    feed = m.path(NET, p.B_Cu, xy(cap.GetPosition()), [entry])
    grounds = [m.ground_return(pads[k]) for k in GROUND_PADS]
    ground_pass = all(g['track_path_to_connected_plane_via'] is not None for g in grounds)
    paths = {tuple((g['ref'], g['pin'])): g['track_path_to_connected_plane_via'] for g in grounds}
    ic_ground, cap_ground = paths['U42', '2'], paths['C151', '2']
    shared = []
    if ic_ground and cap_ground:
        a, z = ic_ground['end_mm'], cap_ground['end_mm']
        profile = card_profile(board)
        for layer in profile.ids(board, profile.ground):
            plane = m.planes[layer]
            polygons = [plane] if plane.geom_type == 'Polygon' else list(plane.geoms)
            rings = [Point(*q).buffer(.2, quad_segs=24).difference(Point(*q).buffer(.1, quad_segs=24)) for q in (a, z)]
            if any(all(ring.intersection(poly).area > .00001 for ring in rings) for poly in polygons):
                shared.append(board.GetLayerName(layer))
    input_tracks = list(board.GetConnectivity().GetConnectedTracks(pads['U42', '3']))
    local_paths_pass = supply is not None and feed is not None
    return {'pass': native_pass and local_paths_pass and ground_pass and bool(shared),
            'native_supply_to_all_pads_and_entry_via_pass': native_pass,
            'connected_local_pad_members': sorted(k for k in reached if k in SUPPLY_PADS),
            'supply_entry_via_reached': via_reached,
            'bypass_supply_path': supply, 'bypass_to_future_trunk_entry_path': feed,
            'VS5_to_C151_1_pad_center_mm': math.dist(xy(vs.GetPosition()), xy(cap.GetPosition())),
            'VS5_to_C151_1_pad_edge_gap_mm': copper(vs, p.B_Cu).distance(copper(cap, p.B_Cu)),
            'existing_ground_returns': grounds, 'ground_return_pass': ground_pass,
            'both_bypass_ground_vias_share_filled_GND_regions': shared,
            'GND_via_center_separation_lower_bound_mm': math.dist(ic_ground['end_mm'], cap_ground['end_mm']) if ic_ground and cap_ground else None,
            'loop_interpretation': 'Actual B.Cu supply path, two actual B.Cu ground leads and two GND through-vias meeting a common saved filled plane. The plane return path, IC/cap internals and high-frequency loop area/inductance are not modeled; the via separation is only a geometric lower bound.',
            'INPUT_OK_U42_3_has_existing_track': bool(input_tracks),
            'intentional_unfinished_VIN_entry': report['incomplete_connection'],
            'requires_native_all_severity_DRC': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    from route_card_a3 import track_key, pad_keys, save, sha, count
    output = args.output.resolve()
    allowed = (ROOT / 'build/card-thermal-supply').resolve()
    assert output.is_relative_to(allowed), 'Candidate output is restricted to build/card-thermal-supply'
    assert output != args.input.resolve(), 'Never overwrite the input PCB'
    output.parent.mkdir(parents=True, exist_ok=True)
    before = sha(args.input)
    board = p.LoadBoard(str(args.input))
    original_copper = collections.Counter(track_key(t) for t in board.GetTracks())
    original_pads = pad_keys(board)
    original_footprints = sorted((f.GetReference(), xy(f.GetPosition()), f.GetOrientationDegrees(), f.GetLayer(),
                                  f.m_Uuid.AsString()) for f in board.GetFootprints())
    report = prepare(board)
    assert not (original_copper - collections.Counter(track_key(t) for t in board.GetTracks()))
    assert pad_keys(board) == original_pads
    assert original_footprints == sorted((f.GetReference(), xy(f.GetPosition()), f.GetOrientationDegrees(), f.GetLayer(),
                                         f.m_Uuid.AsString()) for f in board.GetFootprints())
    save(board, output, args.input)
    saved = p.LoadBoard(str(output))
    report['audit'] = audit(saved, report)
    assert report['audit']['pass'], report['audit']
    assert sha(args.input) == before
    report.update({'input_sha256': before, 'output_sha256': sha(output),
                   'original_copper_preserved': True, 'footprints_and_pads_unchanged': True,
                   'counts': count(saved)})
    output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('new_tracks', 'new_vias', 'counts', 'output_sha256')}, indent=2))
