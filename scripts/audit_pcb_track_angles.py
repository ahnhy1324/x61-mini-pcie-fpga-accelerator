"""Inventory straight KiCad tracks that depart from horizontal, vertical or 45-degree routing."""
import argparse
from collections import Counter, defaultdict
import hashlib
from math import atan2, degrees
from pathlib import Path
import json

import pcbnew


def off_angle_tracks(board, tolerance_mm):
    for track in board.GetTracks():
        if track.Type() != pcbnew.PCB_TRACE_T:
            continue
        start, end = track.GetStart(), track.GetEnd()
        dx, dy = abs(end.x - start.x), abs(end.y - start.y)
        deviation = pcbnew.ToMM(min(dx, dy, abs(dx - dy)))
        if deviation <= tolerance_mm:
            continue
        yield {
            'id': track.m_Uuid.AsString(),
            'net': track.GetNetname(),
            'layer': track.GetLayerName(),
            'start_mm': [pcbnew.ToMM(start.x), pcbnew.ToMM(start.y)],
            'end_mm': [pcbnew.ToMM(end.x), pcbnew.ToMM(end.y)],
            'width_mm': pcbnew.ToMM(track.GetWidth()),
            'length_mm': pcbnew.ToMM(track.GetLength()),
            'angle_in_first_quadrant_deg': degrees(atan2(dy, dx)),
            'coordinate_deviation_mm': deviation,
        }


def sharp_track_joins(board, maximum_turn_deg=45.1):
    """Measure exact two-track centerline joins away from terminals and branches."""
    connections = defaultdict(list)
    terminals = set()
    copper_layers = tuple(board.GetEnabledLayers().CuStack())
    for item in [*board.GetPads(), *board.GetTracks()]:
        net = item.GetNetname()
        if item.Type() == pcbnew.PCB_TRACE_T:
            layer = item.GetLayerName()
            start, end = item.GetStart(), item.GetEnd()
            if start == end:
                continue
            identity = item.m_Uuid.AsString()
            for point, other in ((start, end), (end, start)):
                angle = degrees(atan2(other.y - point.y, other.x - point.x))
                connections[layer, net, point.x, point.y].append((angle, identity))
        elif item.Type() in (pcbnew.PCB_PAD_T, pcbnew.PCB_VIA_T):
            point = item.GetPosition()
            terminals.update((board.GetLayerName(layer), net, point.x, point.y)
                             for layer in copper_layers if item.IsOnLayer(layer))
    for key, edges in sorted(connections.items()):
        if key in terminals or len(edges) != 2:
            continue
        (first, first_id), (second, second_id) = edges
        turn = 180 - abs((second - first + 180) % 360 - 180)
        if turn > maximum_turn_deg:
            layer, net, x, y = key
            yield {
                'layer': layer,
                'net': net,
                'point_mm': [pcbnew.ToMM(x), pcbnew.ToMM(y)],
                'turn_deg': round(turn, 6),
                'track_ids': sorted((first_id, second_id)),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--tolerance-mm', type=float, default=0.002)
    parser.add_argument('--baseline', type=Path,
                        help='Fail if an off-angle track was added or changed relative to this PCB.')
    parser.add_argument('--corners', action='store_true',
                        help='Also measure turns over 45.1 degrees at two-track joins. With a baseline, fail on new or sharper joins.')
    args = parser.parse_args()
    if args.tolerance_mm < 0:
        parser.error('Select a nonnegative coordinate tolerance.')
    board = pcbnew.LoadBoard(str(args.pcb))
    tracks = sorted(off_angle_tracks(board, args.tolerance_mm), key=lambda row: (-row['length_mm'], row['id']))
    report = {
        'board_sha256': hashlib.sha256(args.pcb.read_bytes()).hexdigest(),
        'coordinate_tolerance_mm': args.tolerance_mm,
        'off_angle_by_layer': dict(sorted(Counter(row['layer'] for row in tracks).items())),
        'off_angle_count': len(tracks),
        'tracks': tracks,
    }
    if args.corners:
        corners = list(sharp_track_joins(board))
        report['sharp_joins'] = {'maximum_turn_deg': 45.1, 'count': len(corners), 'joins': corners}
    changed = []
    new_or_sharper = []
    if args.baseline:
        baseline = pcbnew.LoadBoard(str(args.baseline))
        previous = {row['id']: row for row in off_angle_tracks(baseline, args.tolerance_mm)}
        changed = [row['id'] for row in tracks if previous.get(row['id']) != row]
        current_ids = {row['id'] for row in tracks}
        report['baseline'] = {
            'board_sha256': hashlib.sha256(args.baseline.read_bytes()).hexdigest(),
            'off_angle_count': len(previous),
            'off_angle_removed_ids': sorted(previous.keys() - current_ids),
            'off_angle_added_or_changed_ids': changed,
        }
        if args.corners:
            def join_key(row):
                return row['layer'], row['net'], *row['point_mm']

            previous_turns = {join_key(row): row['turn_deg'] for row in sharp_track_joins(baseline)}
            new_or_sharper = [row for row in corners
                              if row['turn_deg'] > previous_turns.get(join_key(row), 45.1) + 0.000001]
            report['sharp_joins']['baseline_count'] = len(previous_turns)
            report['sharp_joins']['new_or_sharper_joins'] = new_or_sharper
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    if changed or new_or_sharper:
        parser.exit(1, f'{len(changed)} new or changed off-angle tracks and {len(new_or_sharper)} new or sharper joins. '
                       f'See {args.output}.\n')


if __name__ == '__main__':
    main()
