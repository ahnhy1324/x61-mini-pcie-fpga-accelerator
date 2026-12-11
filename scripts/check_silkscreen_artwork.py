"""Compare KiCad legend strokes with the solder mask and ink in a CAM folder."""

import argparse
from collections import Counter
import json
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import polyset, xy
from check_a3_stencil import GerberFile, MM, flash_polygon, geometry
from gerbonara.graphic_objects import Arc, Flash, Line, Region
from shapely import LineString, Polygon, union_all
from shapely.affinity import scale


MASK_CLEARANCE = 0.15
PLOT_ERROR_MM = 0.001


def printed_shape(item):
    if isinstance(item, Region):
        assert item.unit == MM and not any(item.arc_centers)
        return Polygon(item.outline).buffer(0)
    item = item.converted(MM)
    if isinstance(item, Flash):
        return flash_polygon(item, *geometry(item)[:2])
    if isinstance(item, Arc):
        lines = item.approximate(PLOT_ERROR_MM)
        return LineString([(lines[0].x1, lines[0].y1), *((line.x2, line.y2) for line in lines)]).buffer(
            item.aperture.diameter / 2)
    if not isinstance(item, Line):
        raise ValueError(type(item))
    return LineString(((item.x1, item.y1), (item.x2, item.y2))).buffer(item.aperture.diameter / 2)


def read_artwork(path):
    """Apply Gerber polarity in order, then convert to KiCad absolute XY."""
    shapes = []
    art = Polygon()
    last_polarity = True
    for item in GerberFile.open(path).objects:
        if item.polarity_dark != last_polarity:
            chunk = union_all(shapes)
            art = art.union(chunk) if last_polarity else art.difference(chunk)
            shapes.clear()
            last_polarity = item.polarity_dark
        shapes.append(printed_shape(item))
    chunk = union_all(shapes)
    art = art.union(chunk) if last_polarity else art.difference(chunk)
    return scale(art, 1, -1, origin=(0, 0))


def text_shape(item):
    polys = pcb.SHAPE_POLY_SET()
    item.TransformTextToPolySet(polys, 0, pcb.FromMM(PLOT_ERROR_MM), pcb.ERROR_INSIDE)
    return polyset(polys)


def board_text(board, layer):
    for item in board.GetDrawings():
        if isinstance(item, pcb.PCB_TEXT) and item.GetLayer() == layer and item.IsVisible():
            yield 'legend', item
    for fp in board.GetFootprints():
        for item in (fp.Reference(), fp.Value(), *fp.GraphicalItems()):
            if isinstance(item, pcb.PCB_TEXT) and item.GetLayer() == layer and item.IsVisible():
                yield fp.GetReference(), item


def audit(board_path, cam):
    board = pcb.LoadBoard(str(board_path))
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline)
    profile = polyset(outline)
    report = {}
    for side, layer in (('F', pcb.F_SilkS), ('B', pcb.B_SilkS)):
        mask = read_artwork(cam / f'{board_path.stem}-{side}_Mask.gbr')
        ink = read_artwork(cam / f'{board_path.stem}-{side}_Silkscreen.gbr')
        distance_zone = mask.buffer(MASK_CLEARANCE)
        rows = []
        ink_with_tolerance = ink.buffer(PLOT_ERROR_MM)
        for owner, item in board_text(board, layer):
            shape = text_shape(item)
            if shape.is_empty:
                continue
            rows.append({'owner': owner, 'text': item.GetShownText(True), 'xy_mm': xy(item.GetPosition()),
                         'height_mm': pcb.ToMM(item.GetTextHeight()), 'stroke_mm': pcb.ToMM(item.GetTextThickness()),
                         'plotted_coverage_pct': round(100 * shape.intersection(ink_with_tolerance).area / shape.area, 2),
                         'at_risk_of_clipping_pct': round(100 * shape.intersection(distance_zone).area / shape.area, 2),
                         'mask_gap_mm': round(shape.distance(mask), 5),
                         'board_edge_gap_mm': round(shape.distance(profile.boundary), 5)})
        rows.sort(key=lambda row: (row['xy_mm'][1], row['xy_mm'][0], row['owner']))
        sizes = Counter((row['height_mm'], row['stroke_mm']) for row in rows)
        report[side] = {
            'visible_text_objects': len(rows),
            'nominal_text_size_mm': [{'height': height, 'stroke': stroke, 'count': count}
                                     for (height, stroke), count in sorted(sizes.items())],
            'printed_ink_on_mask_openings_mm2': round(ink.intersection(mask).area, 5),
            'printed_ink_outside_profile_mm2': round(ink.difference(profile).area, 5),
            'text': rows,
        }
    return {'clearance_screen_mm': MASK_CLEARANCE, 'plot_geometry_tolerance_mm': PLOT_ERROR_MM, 'sides': report}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('board', type=Path)
    cli.add_argument('cam', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    args.output.write_text(json.dumps(audit(args.board, args.cam), indent=2, ensure_ascii=False) + '\n',
                           encoding='utf-8')
