"""Stage and measure localized NTC via-land changes from the current RFQ."""

import argparse
from collections import Counter
import csv
from io import StringIO
import json
from math import dist
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

from check_a3_drill_envelope import ANNULUS, ILLUSTRATIVE_RADIAL_LOSS, foreign_copper
from audit_card_environment import drill_geometry, ground_reference_copper, polyset, xy
from check_a3_ntc_routes import HIGH_SPEED, high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key
from shapely import Point, STRtree


ROOT = Path(__file__).resolve().parents[1]
RFQ = ROOT / 'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'
NATIVE = 'Hardware/Card/'
MIN_COPPER_CLEARANCE = .130
TOOL_COMPENSATION = .032


def propose(board, rows, *, ground_reference_lands=False):
    layers = [(layer, board.GetLayerName(layer)) for layer in board.GetEnabledLayers().CuStack()]
    vias = {xy(v.GetPosition()): v for v in board.GetTracks() if isinstance(v, pcb.PCB_VIA)}
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline)
    edge = polyset(outline).boundary
    holes = [(drill, xy(item.GetPosition())) for item in [*vias.values(), *board.GetPads()]
             if not (drill := drill_geometry(item)).is_empty]
    hole_index = STRtree([hole for hole, _ in holes])
    targets = {}
    for row in rows:
        if row['Type VII'] != 'True' or float(row['ring + 32um']) >= ANNULUS + ILLUSTRATIVE_RADIAL_LOSS - 1e-9:
            continue
        center = float(row['CAD x mm']), float(row['CAD y mm'])
        via = vias[center]
        if via.GetNetname().rsplit('/', 1)[-1] in HIGH_SPEED:
            continue
        targets[center] = via.GetNetname()
    diagnostics = Counter()
    by_site = {center: [] for center in targets}
    limiting = {center: [] for center in targets}
    for layer, name in layers:
        copper = foreign_copper(board, [(layer, name)], targets, search_radius=1.5, include_zones=False)
        outer = name in ('F.Cu', 'B.Cu')
        reference = name in ('In1.Cu', 'In6.Cu')
        ground = ground_reference_copper(board, layer)[0] if reference and ground_reference_lands else None
        for center, net in targets.items():
            point = Point(center)
            via = vias[center]
            bore = pcb.ToMM(via.GetDrillValue())
            old_width = pcb.ToMM(via.GetWidth(layer))
            # Worst nominal Excellon coordinate quantization, confirmed by the RFQ audit.
            if (old_width - bore - TOOL_COMPENSATION) / 2 >= ANNULUS + ILLUSTRATIVE_RADIAL_LOSS + .00071:
                continue
            reason = 'outer_or_reference_layer'
            for allowance in (.235, .230):
                width = round(bore + allowance, 3)
                radius = width / 2
                local_ground = ground is not None and net == 'GND' and ground.covers(
                    point.buffer(radius, quad_segs=64).difference(drill_geometry(via)))
                if outer or (reference and not local_ground):
                    continue
                near_hole = any(center != holes[index][1] for index in
                                hole_index.query(point, 'dwithin', distance=radius + .252))
                if near_hole or point.distance(edge) < radius + .502:
                    reason = 'drill_or_edge'
                    continue
                if copper[center][0] < radius + MIN_COPPER_CLEARANCE:
                    reason = 'fixed_copper'
                    continue
                reason = ''
                by_site[center].append((layer, name, old_width, width, copper[center][0] - radius))
                break
            if reason:
                limiting[center].append([name, reason])
                diagnostics[reason] += 1

    selected = {}
    for center, choices in sorted(by_site.items(), key=lambda item: (
            bool(limiting[item[0]]), -len(item[1]),
            -min((entry[-1] for entry in item[1]), default=0), item[0])):
        for layer, name, old_width, width, _ in choices:
            if any(other_layer == layer and targets[other] != targets[center]
                   and dist(center, other) < (width + other_width) / 2 + MIN_COPPER_CLEARANCE
                   for (other_layer, other), other_width in selected.items()):
                limiting[center].append([name, 'other_expanded_land'])
                diagnostics['other_expanded_land'] += 1
                continue
            selected[layer, center] = width

    changes = []
    for center, choices in by_site.items():
        edits = {name: [old_width, width] for layer, name, old_width, width, _ in choices
                 if (layer, center) in selected}
        if not edits:
            continue
        via = vias[center]
        widths = {layer: pcb.FromMM(edits[name][1]) if name in edits else via.GetWidth(layer)
                  for layer, name in layers}
        via.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for layer, width in widths.items():
            via.SetWidth(layer, width)
        changes.append({'xy_mm': center, 'net': targets[center], 'layers': edits})
    return {'changes': changes, 'layer_limits': diagnostics,
            'remaining_limits': [{'xy_mm': center, 'net': targets[center], 'limits': limits}
                                 for center, limits in limiting.items() if limits]}


def stage(output, source, *, ground_reference_lands=False):
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(NATIVE) and not name.endswith('/'):
                archive.extract(name, output)
        rows = list(csv.DictReader(StringIO(archive.read('CAM/A3-NTC-all-via-process.csv').decode('utf-8'))))
    path = output / NATIVE / 'x61_accel.kicad_pcb'
    project = path.with_suffix('.kicad_pro')
    project_bytes = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(path))
    routes = Counter(track_key(t) for t in board.GetTracks())
    pads, controlled = pad_keys(board), high_speed(board)
    report = propose(board, rows, ground_reference_lands=ground_reference_lands)
    assert report['changes']
    fill_zones_guarded(board)
    assert routes == Counter(track_key(t) for t in board.GetTracks())
    assert pads == pad_keys(board) and controlled == high_speed(board)
    pcb.SaveBoard(str(path), board)
    project.write_bytes(project_bytes)
    (output / 'via-land-edits.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(len(report['changes']), Counter(layer for row in report['changes'] for layer in row['layers']),
          report['layer_limits'])
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--source', type=Path, default=RFQ)
    parser.add_argument('--ground-reference-lands', action='store_true',
                        help='Also consider GND lands already enclosed in their saved reference pour')
    args = parser.parse_args()
    assert args.output.resolve().is_relative_to(ROOT / 'build')
    stage(args.output.resolve(), args.source, ground_reference_lands=args.ground_reference_lands)
