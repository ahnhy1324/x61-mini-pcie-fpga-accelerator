"""Check A3 surface-mount copper lands against J3's plated shell slots.

The slot is a mechanical opening even when it shares a net with an SMT pad.
This inspection runs on KiCad's pad and drill polygons, without a Python
package beyond KiCad's own API.
"""
import argparse
import json
import math
from pathlib import Path

import pcbnew as pcb


def scan(board, minimum_gap_mm):
    connector = board.FindFootprintByReference('J3')
    if connector is None:
        raise ValueError('Missing USB-C connector J3')

    tolerance = pcb.FromMM(0.0005)
    clearance = pcb.FromMM(minimum_gap_mm)
    slots = []
    for pad in connector.Pads():
        if pad.GetNumber() != 'SH' or pad.GetDrillShape() != pcb.PAD_DRILL_SHAPE_OBLONG:
            continue
        hole = pcb.SHAPE_POLY_SET()
        if pad.TransformHoleToPolygon(hole, 0, tolerance, pcb.ERROR_OUTSIDE):
            center = pad.GetPosition()
            slots.append((hole, [pcb.ToMM(center.x), pcb.ToMM(center.y)]))
    if len(slots) != 4:
        raise ValueError(f'Expected four plated J3 shell slots, found {len(slots)}')

    violations = []
    for pad in board.GetPads():
        if pad.GetAttribute() != pcb.PAD_ATTRIB_SMD or not pad.GetNumber():
            continue
        layer = pcb.B_Cu if pad.IsOnLayer(pcb.B_Cu) else pcb.F_Cu
        land = pcb.SHAPE_POLY_SET()
        pad.TransformShapeToPolygon(land, layer, 0, tolerance, pcb.ERROR_OUTSIDE)
        for hole, center in slots:
            if land.Collide(hole, clearance):
                violations.append({
                    'ref': pad.GetParentFootprint().GetReference(),
                    'pad': pad.GetNumber(),
                    'net': pad.GetNetname(),
                    'side': board.GetLayerName(layer),
                    'slot_center_mm': center,
                    'touches_or_enters_slot': land.Collide(hole),
                })
    return {
        'minimum_gap_mm': minimum_gap_mm,
        'slot_count': len(slots),
        'violations': sorted(violations, key=lambda row: (row['ref'], row['pad'], row['slot_center_mm'])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--minimum-gap-mm', type=float, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.minimum_gap_mm) or args.minimum_gap_mm <= 0:
        parser.error('Supply a positive finite land-to-slot clearance.')
    report = scan(pcb.LoadBoard(str(args.board.resolve())), args.minimum_gap_mm)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'J3 slot-to-SMT-land violations: {len(report["violations"])}')
    raise SystemExit(bool(report['violations']))


if __name__ == '__main__':
    main()
