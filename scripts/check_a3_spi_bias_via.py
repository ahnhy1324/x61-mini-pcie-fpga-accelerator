"""Check the A3 SPI bias supply via on every copper layer and generate its process row."""

import argparse
import csv
import json
from math import dist
from pathlib import Path
import warnings

import pcbnew as pcb

from audit_card_environment import positive_copper, polyset, xy
from check_a3_drill_envelope import foreign_copper, write_all_via_screen
from gerbonara import ExcellonFile
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM
from shapely.geometry import Point


VIA = (110.2, 114.6)
NEW_REFS = ('R170', 'R171')
NET = 'IO_1V8'


def verify(board):
    layers = [(layer, board.GetLayerName(layer)) for layer in board.GetEnabledLayers().CuStack()]
    assert len(layers) == 8
    vias = {xy(via.GetPosition()): via for via in board.GetTracks() if via.Type() == pcb.PCB_VIA_T}
    via = vias[VIA]
    assert via.GetNetname() == NET
    assert pcb.ToMM(via.GetDrillValue()) == .20
    assert all(pcb.ToMM(via.GetWidth(layer)) == .45 for layer, _ in layers)
    assert via.IsTented(pcb.F_Mask) and via.IsTented(pcb.B_Mask)
    distance, layer_name, net, feature = foreign_copper(board, layers, {VIA: NET}, search_radius=1.1)[VIA]
    assert distance >= .3999, (distance, layer_name, net)
    plane = next(z for z in board.Zones() if not z.GetIsRuleArea()
                 and z.GetNetname() == NET and z.IsOnLayer(pcb.In4_Cu))
    overlap = positive_copper(via, pcb.In4_Cu).intersection(polyset(plane.GetFilledPolysList(pcb.In4_Cu))).area
    assert overlap > .03
    drills = sorted((dist(VIA, center) - (pcb.ToMM(other.GetDrillValue()) + .20) / 2, center)
                    for center, other in vias.items() if center != VIA)
    hole_gap, nearest = drills[0]
    assert hole_gap >= .25
    pads = {}
    new_parts = {}
    for ref in NEW_REFS:
        fp = board.FindFootprintByReference(ref)
        outline = fp.GetBoundingBox(False, False)
        backset = pcb.ToMM(board.GetBoardEdgesBoundingBox().GetEnd().y - outline.GetEnd().y)
        assert backset >= 5.60
        for pad in fp.Pads():
            pads[f'{ref}.{pad.GetNumber()}'] = positive_copper(pad, pcb.B_Cu)
        new_parts[ref] = {'placement_mm': xy(fp.GetPosition()), 'assembly_backset_mm': round(backset, 6),
                          'silk_reference_xy_mm': xy(fp.Reference().GetPosition())}
    land = pads.pop('R171.1')
    bore = Point(VIA).buffer(.10, quad_segs=96)
    cap_margin = land.boundary.distance(bore)
    assert land.covers(bore) and cap_margin > .07
    assert not any(bore.intersects(pad) for pad in pads.values())
    # Process allowance matches the existing A3 first-article sensitivity case.
    widened_bore = .232
    ring = (.45 - widened_bore) / 2
    assert ring - .020 >= .0762
    return {'via_xy_mm': VIA, 'via_net': NET, 'finished_bore_mm': .20, 'land_mm': .45,
            'type_vii': True, 'bottom_cap_land': 'R171.1',
            'top_mask_opening': False, 'In4_plane_overlap_mm2': round(overlap, 6),
            'minimum_foil_to_finished_hole_mm': round(distance - .10, 6),
            'nearest_foreign_copper': {'layer': layer_name, 'net': net, 'item': feature},
            'minimum_finished_hole_to_via_hole_mm': round(hole_gap, 6), 'nearest_via_hole_xy_mm': nearest,
            'finished_hole_to_bottom_land_boundary_mm': round(cap_margin, 6),
            'nominal_ring_with_0p232mm_tool_mm': round(ring, 6),
            'ring_after_20um_radial_allowance_mm': round(ring - .020, 6),
            'remaining_ring_above_3mil_after_allowance_mm': round(ring - .020 - .0762, 6),
            'new_parts': new_parts}


def verify_process_table(board, drill_path, filled_path, output):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        drill = ExcellonFile.open(drill_path)
    holes = {(round(f.x, 6), round(-f.y, 6)): f.tool.diameter
             for item in drill.objects if isinstance(item, Flash) for f in (item.converted(MM),)}
    matches = []
    for via in board.GetTracks():
        if via.Type() != pcb.PCB_VIA_T:
            continue
        center = xy(via.GetPosition())
        plotted = min(holes, key=lambda at: dist(center, at))
        diameter = pcb.ToMM(via.GetDrillValue())
        assert max(abs(a-b) for a,b in zip(center, plotted)) <= .00051, (center, plotted)
        assert abs(holes.pop(plotted) - diameter) < .000001, (center, diameter)
        matches.append({'native': {'center_mm': center}, 'imported': {'center_mm': plotted}})
    assert not holes
    with filled_path.open(encoding='utf-8-sig', newline='') as source:
        filled = {(float(row['CAD X mm']), float(row['CAD Y mm'])) for row in csv.DictReader(source)}
    assert len(filled) == 166 and VIA in filled
    write_all_via_screen(board, {'cam': {'drill_geometry_comparison': {'matches': matches}}}, filled, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cam', type=Path, help='Write the full via process screen for this CAM folder')
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.board))
    report = verify(board)
    if args.cam:
        verify_process_table(board, args.cam / 'x61_accel-PTH.drl',
                             args.cam / 'A3-via-in-pad.csv', args.cam / 'A3-all-via-process-screen.csv')
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
