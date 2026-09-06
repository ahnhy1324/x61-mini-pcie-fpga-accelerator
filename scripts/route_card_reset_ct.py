"""Short U8 reset-CT route; no live CAD I/O occurs on import.

prepare(board) changes only CT_U8_RESET copper in the caller's in-memory
board. audit(board) checks its fixed two-pad membership and native graph.
The CLI writes diagnostic candidates only below build/card-reset-ct.
"""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import json
import math
import sys

import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/routing-deps'))
from shapely.geometry import LineString, Point
from shapely import union_all
from route_card_support import Support, one_bend_paths, xy, pad_layer
from route_card_local_sense import _path, _length
from audit_card_environment import Measurements, copper

NET = 'CT_U8_RESET'
PADS = (('U8', '4'), ('C152', '1'))
WIDTH = .125
CLEARANCE = .128
# Local routing bound only, not a manufacturer capacitance/length guarantee.
MAX_LENGTH = 3.0


def managed_pads():
    return [list(q) for q in PADS]


def _pads(board):
    selected = {}
    members = []
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetname() == NET:
                key = (f.GetReference(), pad.GetNumber())
                members.append(key)
                selected[key] = pad
    if sorted(members) != sorted(PADS):
        raise ValueError(f'{NET} must have exactly U8.4/C152.1: {members}')
    if not all(pad_layer(pad) == p.B_Cu for pad in selected.values()):
        raise ValueError('U8 CT terminals must both remain on B.Cu')
    if any(z.GetNetname() == NET for z in board.Zones()):
        raise ValueError('A CT net must not have a copper zone')
    return selected


def _octilinear(path):
    for a, z in zip(path, path[1:]):
        dx, dy = abs(z[0] - a[0]), abs(z[1] - a[1])
        if min(dx, dy) > .000002 and abs(dx - dy) > .000002:
            return False
    return True


def prepare(board):
    """Add an atomic, short zero-via path; fail if placement obstructs it."""
    pads = _pads(board)
    previous = [t for t in board.GetTracks() if t.GetNetname() == NET]
    if previous:
        existing = audit(board)
        if not existing['pass']:
            raise ValueError('Existing CT copper fails audit; do not duplicate or overwrite it')
        return {'status': 'U8_CT_ALREADY_ROUTED', 'managed_pads': managed_pads(),
                'added_segments': 0, 'audit': existing}

    a, z = (xy(pads[key].GetPosition()) for key in PADS)
    router = Support(board)
    obstacle = router.obstacles(NET)[p.B_Cu]
    options = [q for q in one_bend_paths(a, z)
               if _octilinear(q) and _length(q) <= MAX_LENGTH
               and LineString(q).distance(obstacle) >= CLEARANCE + WIDTH / 2]
    if not options:
        # Reuse the bounded local-grid search; still reject non-45-degree
        # smoothing and long board detours instead of silently rerouting them.
        found = _path(a, z, obstacle)
        if found is not None and _octilinear(found) and _length(found) <= MAX_LENGTH:
            options.append(found)
    if not options:
        raise ValueError('No short 45-degree B.Cu U8 CT route; placement review required')
    path = min(options, key=_length)
    before = {t.m_Uuid.AsString() for t in board.GetTracks()}
    router.track_path(pads[PADS[0]], path, WIDTH)
    result = audit(board)
    if not result['pass']:
        for item in list(board.GetTracks()):
            if item.m_Uuid.AsString() not in before:
                board.Remove(item)
        raise ValueError(f'U8 CT route failed audit and was rolled back: {result}')
    return {'status': 'U8_RESET_CT_PREROUTE', 'managed_pads': managed_pads(),
            'net': NET, 'layer': 'B.Cu', 'width_mm': WIDTH,
            'points_mm': path, 'length_mm': _length(path),
            'added_segments': len(path) - 1, 'via_count': 0,
            'minimum_obstacle_edge_clearance_mm':
                LineString(path).distance(obstacle) - WIDTH / 2,
            'audit': result}


def audit(board):
    """Read back native connectivity, no external load/stub and saved reference."""
    pads = _pads(board)
    tracks = [t for t in board.GetTracks() if t.GetNetname() == NET]
    face = bool(tracks) and all(not isinstance(t, p.PCB_VIA)
                               and t.GetClass() == 'PCB_TRACK'
                               and t.GetLayer() == p.B_Cu for t in tracks)
    if not face:
        return {'pass': False, 'net': NET, 'reason': 'Missing or non-B.Cu CT tracks'}
    board.BuildConnectivity()
    connectivity = board.GetConnectivity()
    pending = list(connectivity.GetConnectedTracks(pads[PADS[0]]))
    seen, reached = set(), {PADS[0]}
    while pending:
        t = pending.pop()
        identity = t.m_Uuid.AsString()
        if identity in seen or t.GetNetname() != NET:
            continue
        seen.add(identity)
        pending.extend(connectivity.GetConnectedTracks(t))
        for pad in connectivity.GetConnectedPads(t):
            key = (pad.GetParentFootprint().GetReference(), pad.GetNumber())
            if key in pads:
                reached.add(key)
                pending.extend(connectivity.GetConnectedTracks(pad))
    all_connected = reached == set(PADS) and seen == {t.m_Uuid.AsString() for t in tracks}
    degree = Counter()
    for t in tracks:
        for q in (t.GetStart(), t.GetEnd()):
            degree[(q.x, q.y)] += 1
    ends = [q for q, n in degree.items() if n == 1]
    terminal_regions = [copper(pads[key], p.B_Cu).buffer(.000002) for key in PADS]
    endpoint_membership = [[i for i, g in enumerate(terminal_regions)
                            if g.covers(Point(p.ToMM(x), p.ToMM(y)))] for x, y in ends]
    simple = (len(ends) == 2 and all(n in (1, 2) for n in degree.values())
              and sorted(endpoint_membership) == [[0], [1]])
    lines = [LineString([xy(t.GetStart()), xy(t.GetEnd())]) for t in tracks]
    centerline = union_all(lines)
    length = sum(p.ToMM(t.GetLength()) for t in tracks)
    width_pass = all(t.GetWidth() == p.FromMM(WIDTH) for t in tracks)
    obstacle = Support(board).obstacles(NET)[p.B_Cu]
    clearance = min(q.distance(obstacle) for q in lines) - WIDTH / 2
    legal = clearance >= CLEARANCE - .000002
    measurement = Measurements(board)
    ground = measurement.planes[board.GetLayerID(Support(board).profile.ground[-1])]
    gap = centerline.difference(ground).length
    noise = []
    for net in ('USB_BUCK_SW', 'USB_XI', 'USB_XO', 'USB_DP_PORT',
                'USB_DM_PORT', 'REFCLK_P', 'REFCLK_N'):
        row = measurement.distance(NET, net, p.B_Cu)
        if row is not None:
            noise.append(row)
    octilinear = all(_octilinear(list(q.coords)) for q in lines)
    return {
        'pass': all((all_connected, simple, width_pass, legal, octilinear,
                     length <= MAX_LENGTH)),
        'net': NET, 'expected_pad_members': managed_pads(),
        'connected_pad_members': sorted(reached),
        'all_net_copper_native_connected': all_connected,
        'simple_unbranched_path': simple, 'single_B_Cu_face': face,
        'width_mm': WIDTH, 'width_pass': width_pass, 'via_count': 0,
        'segment_count': len(tracks), 'trace_length_mm': length,
        'minimum_obstacle_edge_clearance_mm': clearance,
        'octilinear_pass': octilinear,
        'saved_In4_GND_centerline_gap_mm': gap,
        'saved_plane_continuity_pass': not ground.is_empty and gap <= .000002,
        'same_layer_noise_source_clearances': noise,
        'capacitance_allocation': {
            'C152_nominal_pf': 130, 'C152_tolerance_fraction': .01,
            'C0G_60K_temperature_fraction': .0018,
            'C152_screen_upper_pf': 130 * 1.01 * 1.0018,
            'external_CT_total_project_allocation_pf': 140,
            'pad_trace_and_other_parasitic_remaining_pf': 140 - 130 * 1.01 * 1.0018,
            'actual_parasitic_pf': None,
            'meaning': 'Existing engineering allocation only. Geometry does not '
                       'guarantee capacitance or reset delay; include pad/trace, '
                       'leakage and probe loading in measurement or extraction.'},
        'requires_native_DRC_and_final_refill_audit': True,
        'limitations': ['No noise-voltage, EMI or timing measurement.',
                        'Saved ground fill is inspected without refilling here.',
                        'Different-layer aggressor coupling is not computed.']}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'build/card-power-first/power-first-u1-repaired.kicad_pcb')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/card-reset-ct/reset-ct.kicad_pcb')
    args = parser.parse_args()
    source, target = args.input.resolve(), args.output.resolve()
    work = (ROOT / 'build/card-reset-ct').resolve()
    if not target.is_relative_to(work) or source == target:
        parser.error('CLI candidates must be distinct files below build/card-reset-ct')
    target.parent.mkdir(parents=True, exist_ok=True)
    from route_card_a3 import pad_keys, track_key, count, save
    source_sha = _sha(source)
    board = p.LoadBoard(str(source))
    before_pads = pad_keys(board)
    before_tracks = Counter(track_key(t) for t in board.GetTracks())
    before_count = count(board)
    stage = prepare(board)
    save(board, target, source)
    readback = p.LoadBoard(str(target))
    after_tracks = Counter(track_key(t) for t in readback.GetTracks())
    validation = audit(readback)
    preserved = before_pads == pad_keys(readback) and not (before_tracks - after_tracks)
    extras = after_tracks - before_tracks
    only_ct_added = all(key[0] == 'track' and key[1] == NET for key in extras)
    assert _sha(source) == source_sha, 'Source changed during candidate operation'
    assert preserved and only_ct_added and validation['pass']
    report = {'source': str(source), 'source_sha256': source_sha,
              'candidate': str(target), 'candidate_sha256': _sha(target),
              'before_count': before_count, 'after_count': count(readback),
              'stage': stage, 'audit_after_refill_readback': validation,
              'existing_pads_and_routes_preserved': preserved,
              'only_CT_tracks_added': only_ct_added,
              'native_DRC_status': 'RUN_OFFICIAL_CLI_SEPARATELY'}
    target.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('candidate_sha256', 'before_count', 'after_count',
                                           'existing_pads_and_routes_preserved', 'only_CT_tracks_added')}))


if __name__ == '__main__':
    main()
