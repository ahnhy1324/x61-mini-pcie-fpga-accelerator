"""Locate A3 small-via drill and land margins on the current CAM artwork."""
import argparse
from collections import Counter
import csv
from html import escape
from io import StringIO
import json
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
import warnings
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from build_card_rfq import csv_bytes, digest
from check_a3_fabrication_edge import BOARD, REVIEW, cam_member, fabrication_evidence, fill_member
from gerbonara import ExcellonFile, GerberFile
from gerbonara.apertures import CircleAperture
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import MM
from shapely import LineString, Point, STRtree
from shapely.affinity import rotate


SMALL = .150
TOOLS = (.150, .182, .190, .200)
COPPER_GAP = .1524  # PCBWay published advanced hole-to-conductor spacing.
ANNULUS = .0762  # PCBWay published advanced via annular ring.
PROJECT_COPPER_GAP = .130
PROJECT_DRILL_GAP = .250
PCBWAY_VIA_SPACING = 11 * .0254
ILLUSTRATIVE_RADIAL_LOSS = .020  # Combined registration and land/tool allowance.
CAD_ANNULUS = .100


def label(item):
    if item.Type() == pcb.PCB_PAD_T:
        return f'{item.GetParentFootprint().GetReference()}.{item.GetNumber()}'
    return item.m_Uuid.AsString()


def at(x, y):
    return round(x, 6), round(y, 6)


def compensated_diameter(diameter, tool, compensate_large_vias):
    if diameter == SMALL or compensate_large_vias and diameter == .200:
        return diameter + (tool - SMALL)
    return diameter


def read_cam(folder, archive, hashes, expected_fill, layers, targets, land_sizes, native_holes):
    """Read tool geometry and flash sizes without using the PCB via geometry."""
    factory = 'CAM/x61_accel-PTH.drl' in archive.namelist()
    def checked(name):
        member = cam_member(archive, name)
        data = archive.read(member)
        basename = Path(member).name
        assert digest(data) == hashes[basename]
        path = folder / basename
        path.write_bytes(data)
        return path

    holes = []
    for plated in (True, False):
        kind = 'PTH' if plated else 'NPTH'
        path = checked(kind + '.drl')
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
            objects = ExcellonFile.open(path).objects
        for source in objects:
            obj = source.converted(MM)
            width = obj.aperture.equivalent_width(MM)
            if isinstance(obj, Flash):
                center = at(obj.x, -obj.y)
                axis = Point(center)
            else:
                assert isinstance(obj, Line), type(obj)
                axis = LineString([at(obj.x1, -obj.y1), at(obj.x2, -obj.y2)])
                center = at(*axis.centroid.coords[0])
            holes.append((center, width, kind, axis))

    assert Counter((kind, axis.geom_type) for _, _, kind, axis in holes) == Counter(
        (kind, axis.geom_type) for _, kind, axis in native_holes.values())
    matched = {}
    residuals = []
    matched_small = set()
    for center, width, kind, axis in holes:
        choices = [native for native in native_holes if dist(center, native) <= .002]
        assert len(choices) == 1 and choices[0] not in matched, (center, choices)
        native = choices[0]
        native_width, native_kind, native_axis = native_holes[native]
        assert abs(width - native_width) < .000001 and kind == native_kind
        assert axis.hausdorff_distance(native_axis) <= .002, (center, axis, native_axis)
        matched[native] = (center, width, kind, axis)
        residuals.append(dist(center, native))
        if width == SMALL and kind == 'PTH' and axis.geom_type == 'Point':
            matched_small.add(native)
    assert matched_small == set(targets)
    for index, layer in enumerate(layers, start=1):
        path = checked(layer.replace('.', '_') + '.gbr')
        gerber = GerberFile.open(path)
        assert gerber.file_attrs['.FileFunction'][:2] == ('Copper', f'L{index}')
        flashes = {}
        for source in gerber.objects:
            if not isinstance(source, Flash) or not isinstance(source.aperture, CircleAperture):
                continue
            flash = source.converted(MM)
            center = at(flash.x, -flash.y)
            if (center in targets and flash.polarity_dark
                    and dict(flash.aperture.attrs or ()).get('.AperFunction') == ('ViaPad',)):
                assert center not in flashes
                assert round(flash.aperture.diameter, 6) == land_sizes[center][layer], (layer, center, flash.aperture)
                flashes[center] = flash.attrs['.N'][0]
        assert flashes == targets, (layer, len(flashes), len(targets))

    via_in_pad = archive.read(fill_member(archive))
    fill_rows = list(csv.DictReader(StringIO(via_in_pad.decode('utf8'))))
    assert len(fill_rows) == expected_fill
    filled = {}
    for row in fill_rows:
        center = (float(row['CAD X mm']), float(row['CAD Y mm']))
        assert center in native_holes and center not in filled
        exported = (float(row['CAM X mm']), -float(row['CAM Y mm']))
        assert exported == (matched[center][0] if factory else center)
        assert float(row['CAD hole mm']) == native_holes[center][0]
        assert row['operation'] == 'IPC-4761 Type VII'
        if float(row['CAD hole mm']) == SMALL:
            assert center in targets
            assert float(row['Cu OD mm']) == land_sizes[center]['F.Cu']
        filled[center] = row['SMT lands']
    return matched, filled, max(residuals)


def foreign_copper(board, layers, targets, *, search_radius=.7, include_zones=True):
    """Find nearest foreign copper within the search radius on each copper layer.

    At the default, include saved zones and require a finite minimum.
    Exclude zones only to evaluate fixed lands and tracks before a refill.
    """
    items = [*board.GetPads(), *board.GetTracks()]
    minima = {center: (float('inf'), '', '', '') for center in targets}
    for layer, layer_name in layers:
        copper = [(geom, item.GetNetname(), label(item)) for item in items
                  if item.IsOnLayer(layer) and not (geom := positive_copper(item, layer)).is_empty]
        if include_zones:
            copper.extend((geom, zone.GetNetname(), label(zone)) for zone in board.Zones()
                          if zone.IsOnLayer(layer) and not zone.GetIsRuleArea()
                          and not (geom := polyset(zone.GetFilledPolysList(layer))).is_empty)
        spatial = STRtree([geom for geom, _, _ in copper])
        for center, net in targets.items():
            point = Point(center)
            for i in spatial.query(point.buffer(search_radius)):
                geom, other_net, other_label = copper[i]
                if other_net != net:
                    minima[center] = min(minima[center], (point.distance(geom), layer_name, other_net, other_label))
    if include_zones:
        assert all(distance < search_radius for distance, *_ in minima.values())
    return minima


def board_hole_pairs(holes):
    """Check all via-involved pairs when both via diameters get the same allowance."""
    axes = [axis for _, _, _, axis in holes]
    tree = STRtree(axes)
    cases = {tool: [] for tool in TOOLS}
    minima = {tool: (float('inf'),) for tool in TOOLS}
    for i, (center, diameter, kind, axis) in enumerate(holes):
        for j in tree.query(axis, predicate='dwithin', distance=PCBWAY_VIA_SPACING + 2.6):
            if int(j) <= i:
                continue
            other, other_od, other_kind, other_axis = holes[j]
            is_via = kind == 'PTH' and diameter in (SMALL, .200) and axis.geom_type == 'Point'
            other_is_via = other_kind == 'PTH' and other_od in (SMALL, .200) and other_axis.geom_type == 'Point'
            if not (is_via or other_is_via):
                continue
            raw_gap = axis.distance(other_axis) - (diameter + other_od) / 2
            for tool in TOOLS:
                gap = raw_gap - (tool - SMALL) * (is_via + other_is_via) / 2
                pair = (gap, center, other, diameter, other_od)
                minima[tool] = min(minima[tool], pair)
                if gap < PCBWAY_VIA_SPACING - 1e-9:
                    cases[tool].append(pair)
    return {tool: (minima[tool], sorted(pairs)) for tool, pairs in cases.items()}


def board_copper_screen(board, layers, vias, holes, filled):
    """Use the six inner layers for isolation and all via lands for ring limits."""
    names = {center: via.GetNetname() for center, via in vias.items()}
    # Some ground vias are far from the nearest foreign net when outer layers are omitted.
    inner = foreign_copper(board, layers[1:-1], names, search_radius=12)
    centered = []
    for center, via in vias.items():
        tool_radius = pcb.ToMM(via.GetDrillValue()) / 2
        inner_radius = min(pcb.ToMM(via.GetWidth(layer)) for layer, _ in layers[1:-1]) / 2
        outer_radius = min(pcb.ToMM(via.GetWidth(layer)) for layer, _ in (layers[0], layers[-1])) / 2
        center_delta = dist(center, holes[center][0])
        centered.append((inner[center][0] - tool_radius - center_delta,
                         inner_radius - tool_radius - center_delta,
                         outer_radius - tool_radius - center_delta, center in filled))

    def below(field, limit):
        failing = [row for row in centered if row[field] < limit - 1e-9]
        return {'count': len(failing), 'type_vii_count': sum(row[3] for row in failing)}

    def ring_screen(tool_offset, limit, loss, use_finished_outer_bore):
        failing = [row for row in centered
                   if min(row[1] - tool_offset, row[2] - (0 if use_finished_outer_bore else tool_offset))
                   < limit + loss - 1e-9]
        return {'count': len(failing), 'type_vii_count': sum(row[3] for row in failing)}

    return [{
        'additional_tool_diameter_um': round(1000 * (tool - SMALL)),
        'minimum_inner_hole_to_foreign_copper_mm': round(min(centered)[0] - (tool - SMALL) / 2, 8),
        'inner_hole_to_foreign_copper': [
            {'minimum_gap_mm': limit, **below(0, limit + (tool - SMALL) / 2)}
            for limit in (.1524, .1778, .2286)
        ],
        'via_annular_ring': [
            {'minimum_ring_mm': limit, 'radial_process_loss_mm': loss,
             **ring_screen((tool - SMALL) / 2, limit, loss, False)}
            for limit, loss in ((ANNULUS, ILLUSTRATIVE_RADIAL_LOSS), (.1016, 0), (.127, 0))
        ],
        'via_annular_ring_finished_outer_bore': {
            'minimum_ring_mm': ANNULUS, 'radial_process_loss_mm': ILLUSTRATIVE_RADIAL_LOSS,
            **ring_screen((tool - SMALL) / 2, ANNULUS, ILLUSTRATIVE_RADIAL_LOSS, True),
        },
    } for tool in TOOLS]


def write_all_via_screen(board, cam_report, filled, output):
    centers = {tuple(row['native']['center_mm']): tuple(row['imported']['center_mm'])
               for row in cam_report['cam']['drill_geometry_comparison']['matches']}
    write_all_via_screen_from_centers(board, centers, filled, output)


def write_all_via_screen_from_centers(board, centers, filled, output):
    layers = [(layer, board.GetLayerName(layer)) for layer in board.GetEnabledLayers().CuStack()]
    vias = {xy(via.GetPosition()): via for via in board.GetTracks() if via.Type() == pcb.PCB_VIA_T}
    nearest = foreign_copper(board, layers, {center: via.GetNetname() for center, via in vias.items()},
                             search_radius=1.1)
    rows = []
    for center, via in sorted(vias.items()):
        cam_x, cam_y = centers[center]
        diameter = pcb.ToMM(via.GetDrillValue())
        lands = {name: pcb.ToMM(via.GetWidth(layer)) for layer, name in layers}
        inner_land = min(lands[name] for _, name in layers[1:-1])
        outer_land = min(lands[layers[0][1]], lands[layers[-1][1]])
        smallest_layer = min(lands, key=lands.get)
        distance, layer, net, feature = nearest[center]
        center_error = dist(center, (cam_x, cam_y))
        row = {'CAD x mm': center[0], 'CAD y mm': center[1], 'CAM x mm': cam_x, 'CAM y mm': -cam_y,
               'via': label(via), 'net': via.GetNetname(), 'design d mm': diameter, 'land d mm': lands['F.Cu'],
               'minimum inner land mm': inner_land, 'minimum outer land mm': outer_land,
               'smallest land layer': smallest_layer, **{f'{name} land mm': size for name, size in lands.items()},
               'Type VII': center in filled, 'layer': layer, 'foreign net': net, 'feature': feature}
        for tool in TOOLS:
            added = tool - SMALL
            factor = f'+ {round(added * 1000)}um'
            radius = (diameter + added) / 2
            ring = min(inner_land, outer_land) / 2 - radius - center_error
            row.update({
                f'gap {factor}': round(distance - radius, 8),
                f'ring {factor}': round(ring, 8),
                f'ring finished outer {factor}': round(
                    min(inner_land / 2 - radius, (outer_land - diameter) / 2) - center_error, 8),
                f'land room {factor}': round(distance - radius - ANNULUS - ILLUSTRATIVE_RADIAL_LOSS
                                             - center_error - PROJECT_COPPER_GAP, 8),
                f'remaining manufacturing loss {factor}': round(ring - ANNULUS, 8),
            })
        rows.append(row)
    with output.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def measure(board, pcb_sha, package=REVIEW, *, all_via_output=None):
    assert board.GetCopperLayerCount() == 8
    layers = [(layer, board.GetLayerName(layer)) for layer in board.GetEnabledLayers().CuStack()]
    tracks = list(board.GetTracks())
    vias = [pcb.Cast_to_PCB_VIA(item) for item in tracks if item.Type() == pcb.PCB_VIA_T]
    small = {xy(via.GetPosition()): via for via in vias if pcb.ToMM(via.GetDrillValue()) == SMALL}
    land_sizes = {center: {name: pcb.ToMM(via.GetWidth(layer)) for layer, name in layers}
                  for center, via in small.items()}
    targets = {center: via.GetNetname() for center, via in small.items()}
    via_by_center = {xy(via.GetPosition()): via for via in vias}
    native_holes = {center: (pcb.ToMM(via.GetDrillValue()), 'PTH', Point(center))
                    for center, via in via_by_center.items()}
    pad_holes = [pad for pad in board.GetPads() if not drill_geometry(pad).is_empty]
    hole_labels = {center: (via.GetNetname(), label(via)) for center, via in via_by_center.items()}
    for pad in pad_holes:
        center = xy(pad.GetPosition())
        width, length = sorted(pcb.ToMM(v) for v in pad.GetDrillSize())
        if length == width:
            axis = Point(center)
        else:
            # The saved circular-end slot has a mechanically defined axis.
            half = (length - width) / 2
            vertical = pad.GetDrillSize().y > pad.GetDrillSize().x
            axis = LineString([(center[0] - half, center[1]), (center[0] + half, center[1])])
            axis = rotate(axis, (90 if vertical else 0) - pad.GetOrientationDegrees(), origin=center)
        kind = 'PTH' if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH else 'NPTH'
        assert center not in native_holes
        native_holes[center] = (width, kind, axis)
        hole_labels[center] = (pad.GetNetname(), label(pad))
    with ZipFile(package) as archive, TemporaryDirectory() as temp:
        source, hashes, expected_fill = fabrication_evidence(archive)
        assert pcb_sha == source == digest(archive.read('Hardware/Card/' + BOARD.name))
        evidence = {'board_sha256': source, 'CAM': {'gerber_drill_sha256': hashes}}
        holes, filled, residual = read_cam(Path(temp), archive, hashes, expected_fill, [name for _, name in layers],
                                           targets, land_sizes, native_holes)
    if all_via_output is not None:
        write_all_via_screen_from_centers(board, {pos: hole[0] for pos, hole in holes.items()}, filled, all_via_output)
    copper = foreign_copper(board, layers, targets)
    rows = []
    pairs = {tool: {'small_class_only': {}, 'both_via_classes': {}} for tool in TOOLS}
    for center, via in sorted(small.items()):
        distance, layer, net, feature = copper[center]
        drill_center = holes[center][0]
        delta = dist(center, drill_center)
        row = {'via_uuid': label(via), 'net': via.GetNetname(), 'cam_x_mm': center[0], 'cam_y_mm': -center[1],
               'excellon_x_mm': drill_center[0], 'excellon_y_mm': -drill_center[1],
               'nominal_gerber_to_drill_center_delta_mm': round(delta, 6),
               'type_vii_lands': filled.get(center, ''), 'land_od_mm': land_sizes[center]['F.Cu'],
               'minimum_inner_land_od_mm': min(land_sizes[center][name] for _, name in layers[1:-1]),
               'foreign_copper_layer': layer, 'foreign_copper_net': net, 'foreign_copper_feature': feature,
               'center_to_foreign_copper_mm': round(distance, 6),
               'max_land_od_at_0p130mm_foreign_copper_gap_mm': round(2 * (distance - PROJECT_COPPER_GAP), 6)}
        point = Point(drill_center)
        adjacent = [(center2, diameter, point.distance(axis)) for center2, (_, diameter, _, axis) in holes.items()
                    if center2 != center and point.distance(axis) < 2]
        for tool in TOOLS:
            suffix = f'{round(tool * 1000):03d}um'
            # Subtract the full nominal center delta, a conservative bound even
            # when the exact drill displacement points away from the obstacle.
            row[f'foreign_copper_gap_at_{suffix}_mm'] = round(distance - tool / 2 - delta, 6)
            for compensate_large, mode in ((False, 'small_class_only'), (True, 'both_via_classes')):
                distances = [(axis_gap - (compensated_diameter(diameter, tool, compensate_large) + tool) / 2, center2)
                             for center2, diameter, axis_gap in adjacent]
                gap, neighbor = min(distances)
                prefix = f'{suffix}_{mode}'
                row[f'hole_gap_at_{prefix}_mm'] = round(gap, 6)
                other = holes[neighbor][0]
                row[f'nearest_hole_at_{prefix}_excellon_x_mm'] = other[0]
                row[f'nearest_hole_at_{prefix}_excellon_y_mm'] = -other[1]
                row[f'nearest_hole_at_{prefix}_net'], row[f'nearest_hole_at_{prefix}_feature'] = hole_labels[neighbor]
                for other_gap, other_center in distances:
                    if other_gap < PROJECT_DRILL_GAP - 1e-9:
                        pair = tuple(sorted((drill_center, holes[other_center][0])))
                        pairs[tool][mode][pair] = round(other_gap, 6)
        rows.append(row)
    copper_cases = board_copper_screen(board, layers, via_by_center, holes, filled)
    return rows, evidence, residual, pairs, board_hole_pairs(list(holes.values())), copper_cases, len(holes)


def summary(rows, evidence, csv_sha, residual, pairs, board_pairs, copper_cases, hole_count):
    cases = []
    land_counts = Counter(row['land_od_mm'] for row in rows)
    for tool in TOOLS:
        suffix = f'{round(tool * 1000):03d}um'
        copper_gap = f'foreign_copper_gap_at_{suffix}_mm'
        needed_land = round(tool + 2 * (ANNULUS + ILLUSTRATIVE_RADIAL_LOSS), 6)
        diameter_col = 'max_land_od_at_0p130mm_foreign_copper_gap_mm'
        below_gap = [row for row in rows if row[copper_gap] < COPPER_GAP]
        minimum_copper = min(rows, key=lambda row: row[copper_gap])
        hole_cases = {}
        for mode, pair_list in pairs[tool].items():
            prefix = f'{suffix}_{mode}'
            hole_gap = f'hole_gap_at_{prefix}_mm'
            minimum_hole = min(rows, key=lambda row: row[hole_gap])
            hole_cases[mode] = {
                'minimum_hole_gap_mm': minimum_hole[hole_gap],
                'limiting_excellon_pair_mm': [[minimum_hole['excellon_x_mm'], minimum_hole['excellon_y_mm']],
                                             [minimum_hole[f'nearest_hole_at_{prefix}_excellon_x_mm'],
                                              minimum_hole[f'nearest_hole_at_{prefix}_excellon_y_mm']]],
                'pairs_below_project_0p250mm': len(pair_list),
                'pair_details': [{'excellon_xy_pair_mm': [[x, -y] for x, y in pair], 'gap_mm': gap}
                                 for pair, gap in sorted(pair_list.items(), key=lambda item: (item[1], item[0]))],
            }
        whole_board_minimum, whole_board_pairs = board_pairs[tool]
        smallest_gap, center_a, center_b, _, _ = whole_board_minimum
        project_pairs = [pair for pair in whole_board_pairs if pair[0] < PROJECT_DRILL_GAP - 1e-9]
        vendor_via_pairs = [pair for pair in whole_board_pairs if all(width in (SMALL, .200) for width in pair[3:])]
        cases.append({
            'tool_diameter_mm': tool,
            'open_bore_for_16_20_25um_wall_mm': [round(tool - 2 * wall, 6) for wall in (.016, .020, .025)],
            'land_classes': [{
                'land_od_mm': land, 'positions': land_counts[land],
                'type_vii_positions': sum(row['land_od_mm'] == land and bool(row['type_vii_lands']) for row in rows),
                'nominal_tool_reference_ring_mm': round((land - tool) / 2, 6),
                'positions_below_project_0p100mm_ring': land_counts[land] if (land - tool) / 2 < CAD_ANNULUS - 1e-9 else 0,
                'minimum_remaining_ring_loss_budget_after_nominal_excellon_delta_mm': round(
                    (land - tool) / 2 - ANNULUS - max(row['nominal_gerber_to_drill_center_delta_mm']
                                                        for row in rows if row['land_od_mm'] == land), 6),
            } for land in sorted(land_counts)],
            'land_od_required_with_illustrative_radial_loss_mm': needed_land,
            'positions_without_space_for_that_land_at_0p130mm_copper_gap': sum(row[diameter_col] < needed_land for row in rows),
            'type_vii_positions_without_space_for_that_land': sum(
                row[diameter_col] < needed_land and bool(row['type_vii_lands']) for row in rows),
            'positions_below_0p1524mm_copper_gap': len(below_gap),
            'positions_below_0p1524mm_copper_gap_type_vii': sum(bool(row['type_vii_lands']) for row in below_gap),
            'minimum_foreign_copper_gap_mm': minimum_copper[copper_gap],
            'minimum_foreign_copper_cam_xy_mm': [minimum_copper['cam_x_mm'], minimum_copper['cam_y_mm']],
            'minimum_foreign_copper_layer': minimum_copper['foreign_copper_layer'],
            'hole_spacing': hole_cases,
            'whole_board_both_via_classes': {
                'minimum_hole_gap_mm': round(smallest_gap, 6),
                'limiting_excellon_pair_mm': [[x, -y] for x, y in (center_a, center_b)],
                'pairs_below_project_0p250mm': len(project_pairs),
                'pairs_by_nominal_size_mm': dict(sorted(Counter(
                    ' / '.join(f'{v:.3f}' for v in sorted((diameter, other_od)))
                    for _, _, _, diameter, other_od in project_pairs).items())),
                'pair_details': [{'gap_mm': round(gap, 6), 'excellon_xy_pair_mm': [[x, -y] for x, y in (center, other)],
                                  'nominal_sizes_mm': [diameter, other_od]}
                                 for gap, center, other, diameter, other_od in project_pairs],
                'pcbway_via_spacing_screen': {
                    'minimum_gap_mm': PCBWAY_VIA_SPACING,
                    'pairs_below_screen': len(vendor_via_pairs),
                    'pair_details': [{'gap_mm': round(gap, 6), 'excellon_xy_pair_mm': [[x, -y] for x, y in (center, other)],
                                      'nominal_sizes_mm': [diameter, other_od]}
                                     for gap, center, other, diameter, other_od in vendor_via_pairs],
                },
            },
        })
    return {'source_PCB_sha256': evidence['board_sha256'], 'csv_sha256': csv_sha,
            'source_CAM_sha256': {name: sha for name, sha in evidence['CAM']['gerber_drill_sha256'].items()
                                  if name.endswith(('_Cu.gbr', '.drl'))},
            'cam_coordinate_convention': 'KiCad absolute X, negated KiCad Y, millimeters',
            'small_via_count': len(rows), 'type_vii_count': sum(bool(row['type_vii_lands']) for row in rows),
            'cam_copper_layers_cross_checked': 8, 'excellon_holes_and_slots': hole_count,
            'largest_native_to_excellon_center_delta_mm': round(residual, 6),
            'illustrative_radial_loss_mm': ILLUSTRATIVE_RADIAL_LOSS,
            'source_capability': 'https://www.pcbway.com/advanced-pcb-capabilities.html',
            'source_detailed_via_spacing': 'https://www.pcbway.com/capabilities.html',
            'scope': ('X2 confirms the centered land on all eight layers. Excellon hole/slot axes determine hole spacing. '
                      'Foreign-copper distances use fixed KiCad tracks, lands and saved zone fills, with the whole '
                      'nominal Excellon center delta deducted. Hole spacing compares with the nominal 0.250 mm project target. '
                      'The small-via table covers pairs with at least one small via. The whole-board summary also covers '
                      '0.200 mm via pairs when both via classes receive the same diameter increment. Slots and mounting holes '
                      'keep the exported size in both cases. The 11 mil screen applies only to pairs of vias '
                      'and compares tool-edge gaps with PCBWay’s separately published via spacing figure. '
                      'The small-via land classes and fill register report the front flash. '
                      'The board copper scenarios use the smallest land on each side of the outer/inner split. '
                      'The 0.1524 mm copper gap and 0.0762 mm ring screens use public capability values. '
                      'The finished-outer-bore sensitivity uses CAD hole diameters on the external layers and '
                      'compensated tools internally. '
                      'Tool reference, process tolerances and Type VII acceptance require CAM confirmation.'),
            'scenarios': cases, 'board_copper_scenarios': copper_cases}


def render_map(board, rows, report):
    """Draw the physical locations of the 0.182/0.232 mm scenario."""
    case = next(row for row in report['scenarios'] if row['tool_diameter_mm'] == .182)
    board_case = case['whole_board_both_via_classes']
    pairs = board_case['pair_details']
    needed = case['land_od_required_with_illustrative_radial_loss_mm']
    tight = case['positions_without_space_for_that_land_at_0p130mm_copper_gap']
    filled = case['type_vii_positions_without_space_for_that_land']
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline)
    perimeter = polyset(outline)
    left, top, _, _ = perimeter.bounds
    scale = 12

    def place(x, cam_y):
        return (78 + scale * (x - left), 132 + scale * (-cam_y - top))

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1210 820" role="img" '
           'aria-labelledby="title desc">',
           '<title id="title">A3 비아 드릴 보정 검토</title>',
           '<desc id="desc">0.182 및 0.232 mm 공구의 제조 민감 위치를 A3 기판 좌표에 표시합니다.</desc>',
           '<style>text{font-family:Malgun Gothic,Arial,sans-serif;fill:#163247}'
           '.title{font-size:31px;font-weight:bold}.head{font-size:21px;font-weight:bold}'
           '.body{font-size:17px}.small{font-size:15px}.index{font-size:13px;font-weight:bold;fill:#8c2030}'
           '</style><rect width="1210" height="820" fill="#f1f5f8"/>'
           '<rect x="45" y="107" width="425" height="665" rx="8" fill="#fff" stroke="#c1d0dc"/>'
           '<rect x="490" y="107" width="676" height="665" rx="8" fill="#fff" stroke="#c1d0dc"/>']

    def label(x, y, value, style='body'):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{style}">{escape(value)}</text>')

    label(45, 49, 'A3 비아 드릴 보정 검토', 'title')
    label(45, 82, f'Ø0.182 / Ø0.232 mm 공구 가정   ·   양쪽 비아 클래스 +32 µm   ·   PCB {report["source_PCB_sha256"][:12]}')
    coords = ' '.join(f'{x:.3f},{y:.3f}' for x, y in (place(x, -y) for x, y in perimeter.exterior.coords))
    svg.append(f'<polygon points="{coords}" fill="#edf3f7" stroke="#526c80" stroke-width="1.5"/>')
    for row in rows:
        x, y = place(row['cam_x_mm'], row['cam_y_mm'])
        limited = row['max_land_od_at_0p130mm_foreign_copper_gap_mm'] < needed
        color = '#b5650d' if limited else '#297050' if row['land_od_mm'] >= needed else '#275c84'
        tooltip = f'{row["net"]} · {row["cam_x_mm"]:.3f}, {row["cam_y_mm"]:.3f}'
        tag = (f'<rect x="{x-2.5:.2f}" y="{y-2.5:.2f}" width="5" height="5" fill="{color}">'
               if row['type_vii_lands'] else f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.3" fill="{color}">')
        svg.append(tag + f'<title>{escape(tooltip)}</title>' + ('</rect>' if row['type_vii_lands'] else '</circle>'))
    label(511, 146, '구리 랜드를 확대할 때 이격이 부족한 위치', 'head')
    label(511, 176, f'Ø{needed:.4f} mm 원형 랜드 · 다른 동박까지 0.130 mm 기준')
    label(511, 208, f'{tight}곳 중 Type VII {filled}곳 · 반경 손실 20 µm 가정')
    svg.append('<circle cx="519" cy="239" r="5" fill="#b5650d"/>'
               '<circle cx="764" cy="239" r="5" fill="#297050"/>'
               '<rect x="973" y="234" width="10" height="10" fill="#275c84"/>')
    label(533, 245, '주황색 · 랜드 확대 여유 부족', 'small')
    label(779, 245, '녹색 · 확대 적용', 'small')
    label(991, 245, '사각형 · Type VII', 'small')
    label(511, 295, '0.250 mm 기준보다 가까운 홀 쌍', 'head')
    label(511, 324, 'Excellon 절대좌표 (X, Y) · mm', 'small')
    if not pairs:
        a, z = board_case['limiting_excellon_pair_mm']
        label(511, 375, '0쌍', 'head')
        label(511, 411, f'최소 홀 간격 {board_case["minimum_hole_gap_mm"]:.5f} mm')
        label(511, 448, f'({a[0]:.3f}, {a[1]:.3f})  ↔  ({z[0]:.3f}, {z[1]:.3f})', 'small')
        supplier = board_case['pcbway_via_spacing_screen']
        label(511, 479, f'같은 공구 조건에서 PCBWay 11 mil 미만 비아 쌍 {supplier["pairs_below_screen"]}곳', 'small')
        if len(case['land_classes']) > 1:
            label(511, 517, '현행 팔층의 소구경 비아 랜드', 'head')
            for index, land in enumerate(case['land_classes']):
                label(511, 552 + index * 30, f'Ø{land["land_od_mm"]:.3f} mm · {land["positions"]}개 · Type VII {land["type_vii_positions"]}개')
    for index, pair in enumerate(pairs, start=1):
        a, z = pair['excellon_xy_pair_mm']
        (x0, y0), (x1, y1) = place(*a), place(*z)
        x, y = (x0+x1)/2, (y0+y1)/2
        dx, dy = {2: (-25, -12), 6: (9, 16)}.get(index, (8, -6))
        svg.append(f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="#8c2030" stroke-width="2.5"/>'
                   f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6.3" fill="none" stroke="#8c2030" stroke-width="1.5"/>')
        label(x+dx, y+dy, str(index), 'index')
        entry_y = 334 + index*39
        label(511, entry_y, str(index), 'index')
        label(543, entry_y, f'({a[0]:.3f}, {a[1]:.3f})  ↔  ({z[0]:.3f}, {z[1]:.3f})', 'small')
        label(1042, entry_y, f'{pair["gap_mm"]:.5f}', 'small')
    label(511, 663, 'Ø0.182 mm 공구에서 3 mil 링까지 남는 반경 여유', 'head')
    at_each_land = '  /  '.join(f'Ø{row["land_od_mm"]:.3f} mm 랜드 {row["minimum_remaining_ring_loss_budget_after_nominal_excellon_delta_mm"]*1000:.1f} µm'
                               for row in case['land_classes'])
    label(511, 696, at_each_land)
    label(511, 740, '공구, 도금, 내층 등록 공차 및 수지 충전 조건은 제작사 확인 대상입니다.', 'small')
    svg.append('</svg>')
    return ('\n'.join(svg) + '\n').encode('utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', required=True, type=Path)
    parser.add_argument('--json', required=True, type=Path)
    parser.add_argument('--svg', required=True, type=Path)
    parser.add_argument('--pcb', type=Path, default=BOARD)
    parser.add_argument('--package', type=Path, default=REVIEW)
    parser.add_argument('--all-via-csv', type=Path, help='Write the coordinate-level all-via process screen')
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.pcb))
    rows, evidence, residual, pairs, board_pairs, copper_cases, hole_count = measure(
        board, digest(args.pcb.read_bytes()), args.package)
    table = csv_bytes(list(rows[0]), rows)
    args.csv.write_bytes(table)
    report = summary(rows, evidence, digest(table), residual, pairs, board_pairs, copper_cases, hole_count)
    diagram = render_map(board, rows, report)
    args.svg.write_bytes(diagram)
    report['diagram_sha256'] = digest(diagram)
    args.json.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8', newline='\n')
    if args.all_via_csv:
        with ZipFile(args.package) as archive:
            cam_report = json.loads(archive.read('Evidence/fabrication.json'))
            filled = {(float(row['CAD X mm']), float(row['CAD Y mm'])) for row in csv.DictReader(
                StringIO(archive.read('Evidence/A3-via-in-pad.csv').decode('utf-8-sig')))}
        write_all_via_screen(board, cam_report, filled, args.all_via_csv)
    print(f"{len(rows)} vias, {report['type_vii_count']} Type VII, {report['cam_copper_layers_cross_checked']} copper layers")


if __name__ == '__main__':
    main()
