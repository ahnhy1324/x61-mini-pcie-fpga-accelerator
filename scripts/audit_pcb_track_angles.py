"""Inventory straight KiCad tracks that depart from horizontal, vertical or 45-degree routing."""
import argparse
from collections import Counter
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--tolerance-mm', type=float, default=0.002)
    args = parser.parse_args()
    if args.tolerance_mm < 0:
        parser.error('Select a nonnegative coordinate tolerance.')
    board = pcbnew.LoadBoard(str(args.pcb))
    tracks = sorted(off_angle_tracks(board, args.tolerance_mm), key=lambda row: (-row['length_mm'], row['id']))
    report = {
        'coordinate_tolerance_mm': args.tolerance_mm,
        'off_angle_by_layer': dict(sorted(Counter(row['layer'] for row in tracks).items())),
        'off_angle_count': len(tracks),
        'tracks': tracks,
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
