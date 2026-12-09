"""Check A3 surface-mount copper lands against J3's plated shell slots.

Slots are mechanical openings even when the nearby SMT pad and USB shell
share GND. KiCad's electrical clearance check can allow the same-net overlap.
"""
import argparse
import json
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import copper, drill_geometry


def scan(board, minimum_gap_mm):
    results = []
    connector = board.FindFootprintByReference('J3')
    for pad in connector.Pads():
        if pad.GetNumber() != 'SH' or pad.GetDrillShape() != pcb.PAD_DRILL_SHAPE_OBLONG:
            continue
        slot = drill_geometry(pad)
        if not slot.is_empty:
            results.append(slot)
    if len(results) != 4:
        raise ValueError(f'Expected four plated J3 shell slots, found {len(results)}')

    violations = []
    nearest = None
    for pad in board.GetPads():
        if pad.GetAttribute() != pcb.PAD_ATTRIB_SMD or not pad.GetNumber():
            continue
        side = pcb.B_Cu if pad.IsOnLayer(pcb.B_Cu) else pcb.F_Cu
        land = copper(pad, side)
        if land.is_empty:
            continue
        slot = min(results, key=land.distance)
        gap = land.distance(slot)
        row = {
            'ref': pad.GetParentFootprint().GetReference(),
            'pad': pad.GetNumber(),
            'net': pad.GetNetname(),
            'side': board.GetLayerName(side),
            'slot_center_mm': [round(value, 6) for value in slot.centroid.coords[0]],
            'gap_mm': round(gap, 6),
            'copper_in_slot_mm2': round(land.intersection(slot).area, 6),
        }
        if nearest is None or gap < nearest['gap_mm']:
            nearest = row
        if gap < minimum_gap_mm:
            violations.append(row)
    return {
        'minimum_gap_mm': minimum_gap_mm,
        'basis': 'Native copper land polygon and physical oblong drill opening. Net identity does not exempt a land.',
        'slot_count': len(results),
        'nearest_land': nearest,
        'violations': violations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--minimum-gap-mm', type=float, required=True)
    args = parser.parse_args()
    if args.minimum_gap_mm <= 0:
        parser.error('Supply a positive land-to-slot clearance.')
    report = scan(pcb.LoadBoard(str(args.board.resolve())), args.minimum_gap_mm)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'J3 slot-to-SMT-land violations: {len(report["violations"])}')
    raise SystemExit(bool(report['violations']))


if __name__ == '__main__':
    main()
