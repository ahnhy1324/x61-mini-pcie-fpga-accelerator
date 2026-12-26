"""Cross-check the A3 contact edge against KiCad and the Gerber review package."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from math import radians, tan
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import copper, drill_geometry, polyset, positive_copper, xy
from card_stack_display import read_stack

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
from gerbonara import GerberFile
from gerbonara.apertures import RectangleAperture
from gerbonara.graphic_objects import Arc, Flash, Line
from gerbonara.utils import MM
from shapely import union_all
from shapely.geometry import MultiLineString, box

BOARD = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
REVIEW = ROOT / 'review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip'


def cam_member(archive, suffix):
    factory = 'CAM/x61_accel-PTH.drl' in archive.namelist()
    return ('CAM/x61_accel-' if factory else 'CAM-REVIEW-ONLY/REVIEW_ONLY_x61_accel-') + suffix


def fill_member(archive):
    return ('CAM/' if 'CAM/x61_accel-PTH.drl' in archive.namelist() else 'Evidence/') + 'A3-via-in-pad.csv'


def fabrication_evidence(archive):
    """Read source, CAM inventory and fill count from either engineering package."""
    members = archive.namelist()
    if 'Checks/A3-NTC-process-review.json' in members and 'CAM/A3-via-in-pad.csv' in members:
        proof = json.loads(archive.read('Checks/A3-NTC-process-review.json'))
        fill_count = proof['type_vii_sites']
    elif 'Checks/A3-SPI-bias-verification.json' in members:
        proof = json.loads(archive.read('Checks/A3-SPI-bias-verification.json'))
        fill_count = proof['filled_vias']
    else:
        fill_count = None
    if fill_count is not None:
        board = archive.read('Hardware/Card/' + BOARD.name)
        hashes = {Path(name).name: sha256(archive.read(name)).hexdigest() for name in archive.namelist()
                  if name.startswith('CAM/') and Path(name).suffix in ('.gbr', '.drl')}
        return sha256(board).hexdigest(), hashes, fill_count
    if 'Evidence/fabrication.json' in archive.namelist():
        report = json.loads(archive.read('Evidence/fabrication.json'))
        summary = json.loads(archive.read('Evidence/summary.json'))
        hashes = {Path(row['path']).name: row['sha256'] for row in report['outputs']
                  if Path(row['path']).suffix in ('.gbr', '.drl')}
        return report['source_sha256'], hashes, summary['fabrication']['fill_and_cap_positions']
    report = json.loads(archive.read('Evidence/a3-routed-review.json'))
    fill = archive.read('Evidence/A3-via-in-pad.csv')
    assert sha256(fill).hexdigest() == report['output_sha256']['A3-via-in-pad.csv']
    return report['board_sha256'], report['CAM']['gerber_drill_sha256'], report['via_filling']['current_total']


def cam_outline(archive, folder, hashes):
    member = cam_member(archive, 'Edge_Cuts.gbr')
    name = Path(member).name
    data = archive.read(member)
    assert sha256(data).hexdigest() == hashes[name]
    path = folder / name
    path.write_bytes(data)
    return [item.converted(MM) for item in GerberFile.open(path).objects]


def rounded_point(x, y):
    return (round(x, 6), round(y, 6))


def check_key(objects, spans, edge_y):
    """Check the actual profile, in CAM coordinates and using stroke centers."""
    intersection_x = spans[0][1], spans[1][0]
    cap = next(item for item in objects if isinstance(item, Arc)
               and {round(item.x1, 6), round(item.x2, 6)} == set(intersection_x))
    assert cap.clockwise and cap.y1 == cap.y2 and cap.cy == 0
    radius = round(abs(cap.cx), 6)
    straight_ends = {(x, -edge_y) for x in intersection_x}
    sidewalls = [
        {rounded_point(item.x1, item.y1), rounded_point(item.x2, item.y2)}
        for item in objects if isinstance(item, Line)
        and round(item.x1, 6) == round(item.x2, 6) in intersection_x
    ]
    for x, y in straight_ends:
        assert {(x, y), rounded_point(x, cap.y1)} in sidewalls
    gerber_edges = [
        sorted([round(item.x1, 6), round(item.x2, 6)])
        for item in objects if isinstance(item, Line) and round(item.y1, 6) == round(item.y2, 6) == -edge_y
    ]
    assert sorted(gerber_edges) == spans
    return {
        'center_cam_x_mm': round(sum(intersection_x) / 2, 6),
        'arc_center_cam_y_mm': round(cap.y1, 6),
        'root_radius_mm': radius,
        'depth_from_leading_edge_mm': round(cap.y1 + radius + edge_y, 6),
    }


def cut_budget(faces, thickness, inner):
    """Model symmetric straight bevels; confirm cut and recession on first articles."""
    target, tolerance = .15, .05
    max_setback = .25
    finish_allowance = .05
    a_min, a_max = 38, 52
    a_min_tan, a_max_tan = [tan(radians(a)) for a in (a_min, a_max)]
    h_min, h_max = round(target - tolerance, 6), round(target + tolerance, 6)
    min_flat = thickness[0] - 2 * h_max * a_max_tan
    public_tol = .127
    usable_window = max_setback - finish_allowance
    worst_track = min(row['clearance_mm'] for row in inner.values())
    assert min_flat > .25 and worst_track > h_max
    assert public_tol * 2 > max_setback
    assert all(row['tip_setback_mm'] <= h_max for side in faces.values() for row in side['fingers'])
    return {
        'angle_from_board_face_deg': [a_min, a_max],
        'finished_setback_max_mm': max_setback,
        'project_bevel_run_target_mm_each_face': target,
        'project_bevel_run_tolerance_mm_each_face': tolerance,
        'project_bevel_run_screen_mm_each_face': [h_min, h_max],
        'remaining_recession_budget_after_0p20_mm_cut_mm': finish_allowance,
        'before_cut_tip_to_finished_edge_budget_mm':
            round(max_setback - max(row['tip_setback_mm'] for side in faces.values() for row in side['fingers']), 6),
        'depth_into_board_thickness_per_face_mm': [round(h_min * a_min_tan, 6), round(h_max * a_max_tan, 6)],
        'minimum_symmetric_nose_thickness_mm': round(min_flat, 6),
        'minimum_inner_copper_clearance_to_leading_edge_mm': worst_track,
        'minimum_inner_copper_clearance_beyond_full_project_bevel_run_mm': round(worst_track - h_max, 6),
        'PCBWay_public_chamfer_height_tolerance_mm': public_tol,
        'PCBWay_public_chamfer_angle_tolerance_deg': 5,
        'PCBWay_public_jump_chamfer_minimum_mm': 5,
        'PCBWay_public_tolerance_nominal_run_lower_and_upper_bounds_with_zero_reserve_mm':
            [public_tol, round(max_setback - public_tol, 6)],
        'PCBWay_public_tolerance_nominal_run_lower_and_upper_bounds_with_recession_reserve_mm':
            [public_tol, round(usable_window - public_tol, 6)],
        'PCBWay_public_tolerance_cannot_guarantee_both_positive_bevel_and_setback': True,
        'basis': 'Straight symmetric cuts on both faces, angle relative to board face. '
                 'Project run and recession allowance require CAM confirmation; measure finished setback directly.',
    }


def contact_mask_checks(archive, hashes, folder, board, faces, spans, edge_y, pads, tracks):
    """Compare exact CAM apertures and screen an optional continuous mask rebate."""
    mask = {}
    for cu, layer_pair in ((pcb.F_Cu, ('F_Mask', 'F_Paste')), (pcb.B_Cu, ('B_Mask', 'B_Paste'))):
        name = board.GetLayerName(cu)
        lands = faces[name]['fingers']
        banks = (lands[:8], lands[8:])
        area = box(spans[0][0], -edge_y, spans[1][1], -edge_y + 2.55)
        expected = sorted((round(f['cam_x_mm'] - f['width_mm']/2, 6),
                           round(f['cam_y_mm'] - f['length_mm']/2, 6),
                           round(f['cam_x_mm'] + f['width_mm']/2, 6),
                           round(f['cam_y_mm'] + f['length_mm']/2, 6)) for f in lands)
        apertures = {}
        for cam_layer in layer_pair:
            member = cam_member(archive, cam_layer + '.gbr')
            file = Path(member).name
            data = archive.read(member)
            assert sha256(data).hexdigest() == hashes[file]
            path = folder / file
            path.write_bytes(data)
            bounds = []
            for item in GerberFile.open(path).objects:
                (x0, y0), (x1, y1) = item.bounding_box(MM)
                if not area.intersects(box(x0, y0, x1, y1)):
                    continue
                assert isinstance(item, Flash) and isinstance(item.aperture, RectangleAperture)
                bounds.append(tuple(round(v, 6) for v in (x0, y0, x1, y1)))
            apertures[cam_layer] = sorted(bounds)
        assert apertures[layer_pair[0]] == expected and not apertures[layer_pair[1]]
        material = []
        for item in [*tracks, *pads]:
            if item.IsOnLayer(cu):
                geom = positive_copper(item, cu)
                if not geom.is_empty:
                    material.append((item, geom))
        zones = [polyset(z.GetFilledPolysList(cu)) for z in board.Zones()
                 if z.IsOnLayer(cu) and not z.GetIsRuleArea()]
        windows = []
        for bank in banks:
            x0 = bank[0]['cam_x_mm'] - bank[0]['width_mm']/2 - .10
            x1 = bank[-1]['cam_x_mm'] + bank[-1]['width_mm']/2 + .10
            bank_pins = {str(f['pin']) for f in bank}
            landed = union_all([geom for item, geom in material if item.Type() == pcb.PCB_PAD_T
                                and item.GetParentFootprint().GetReference() == 'J1' and item.GetNumber() in bank_pins])
            largest = box(x0 - .05, edge_y - 2.60, x1 + .05, edge_y)
            extra = [(item.GetNetname() or 'unnamed', geom.intersection(largest).difference(landed))
                     for item, geom in material if geom.intersects(largest)]
            extra += [('filled zone', geom.intersection(largest).difference(landed))
                      for geom in zones if geom.intersects(largest)]
            cases = []
            for depth in (2.55, 2.10, 1.60):
                expanded = box(x0 - .05, edge_y - depth - .05, x1 + .05, edge_y)
                overlaps = [(net, geom.intersection(expanded)) for net, geom in extra if geom.intersects(expanded)]
                exposed = union_all([geom for _, geom in overlaps])
                cases.append({'cam_xy_mm': [round(v, 6) for v in (x0, -edge_y, x1, -edge_y + depth)],
                              'depth_from_leading_edge_mm': depth, 'screen_margin_mm': .05,
                              'extra_copper_exposure_mm2': round(exposed.area, 6),
                              'affected_nets': sorted({net for net, geom in overlaps if geom.area > 1e-8})})
            windows.append({'pin_count': len(bank), 'cases': cases})
        mask[name] = {'individual_mask_openings': len(apertures[layer_pair[0]]),
                      'minimum_intra_bank_mask_web_mm': round(min(b[0] - a[2] for a,b in zip(expected, expected[1:])), 6),
                      'paste_openings': len(apertures[layer_pair[1]]), 'optional_cam_windows': windows}
    return mask


def audit(package, pcb_path=BOARD):
    board = pcb.LoadBoard(str(pcb_path))
    stack = read_stack(pcb_path)
    outline_set = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline_set)
    outline = polyset(outline_set)
    edge_y = outline.bounds[3]
    spans = sorted([sorted([xy(item.GetStart())[0], xy(item.GetEnd())[0]])
                    for item in board.GetDrawings() if item.GetLayer() == pcb.Edge_Cuts
                    and item.GetShapeStr() == 'Line'
                    and xy(item.GetStart())[1] == xy(item.GetEnd())[1] == edge_y])
    assert len(spans) == 2
    leading_edge = MultiLineString([[(x0, edge_y), (x1, edge_y)] for x0, x1 in spans])
    notch_x = (spans[0][1] + spans[1][0]) / 2
    finger = board.FindFootprintByReference('J1')
    layers = list(board.GetEnabledLayers().CuStack())
    pads = list(board.GetPads())
    tracks = list(board.GetTracks())
    faces = {}
    with ZipFile(package) as archive, TemporaryDirectory() as temp:
        source, hashes, expected_fill = fabrication_evidence(archive)
        assert stack['source_sha256'] == source
        assert pcb_path.read_bytes() == archive.read(f'Hardware/Card/{pcb_path.name}')
        key = check_key(cam_outline(archive, Path(temp), hashes), spans, edge_y)
        assert key == {'center_cam_x_mm': 111.15, 'arc_center_cam_y_mm': -117.7,
                       'root_radius_mm': .75, 'depth_from_leading_edge_mm': 4.0}
        for layer in (pcb.F_Cu, pcb.B_Cu):
            name = board.GetLayerName(layer)
            member = cam_member(archive, name.replace('.', '_') + '.gbr')
            filename = Path(member).name
            contents = archive.read(member)
            assert sha256(contents).hexdigest() == hashes[filename]
            imported = Path(temp) / filename
            imported.write_bytes(contents)
            gerber = GerberFile.open(imported)
            flashes = {}
            for shape in gerber.objects:
                if not isinstance(shape, Flash):
                    continue
                attributes = shape.attrs.get('.P', ())
                if not attributes or attributes[0] != 'J1':
                    continue
                assert attributes[1] not in flashes
                assert isinstance(shape.aperture, RectangleAperture)
                flash = shape.converted(MM)
                flashes[attributes[1]] = (round(flash.x, 6), round(-flash.y, 6),
                                          flash.aperture.w, flash.aperture.h)
            lands = []
            for pad in finger.Pads():
                pin = pad.GetNumber()
                if not pin or not pad.IsOnLayer(layer):
                    continue
                geom = copper(pad, layer)
                ux, uy = xy(pad.GetPosition())
                width, length = map(pcb.ToMM, pad.GetSize())
                assert flashes[pin] == (ux, uy, width, length)
                x0, y0, x1, y1 = geom.bounds
                assert outline.covers(geom)
                setback = round(edge_y - y1, 6)
                from_edge = round(edge_y - y0, 6)
                assert width == .6 and from_edge == 2.55 and setback <= .25
                lands.append({'pin': int(pin), 'cam_x_mm': ux, 'cam_y_mm': -uy,
                              'width_mm': width, 'length_mm': length, 'tip_setback_mm': setback,
                              'heel_from_board_edge_mm': from_edge})
            lands.sort(key=lambda row: row['cam_x_mm'])
            assert len(flashes) == len(lands) == 26
            left = [row['cam_x_mm'] for row in lands if row['cam_x_mm'] < notch_x]
            right = [row['cam_x_mm'] for row in lands if row['cam_x_mm'] > notch_x]
            steps = [round(b - a, 6) for bank in (left, right) for a, b in zip(bank, bank[1:])]
            assert len(left) == 8 and len(right) == 18 and set(steps) == {.8}
            assert round(right[0] - left[-1], 6) == 4.0
            faces[name] = {'left_count': len(left), 'right_count': len(right), 'pitch_mm': .8,
                           'across_key_centers_mm': 4.0, 'fingers': lands}

        csv_data = archive.read(fill_member(archive))
        filled = list(csv.DictReader(StringIO(csv_data.decode('utf-8'))))
        vias = {(round(xy(via.GetPosition())[0], 6), round(xy(via.GetPosition())[1], 6)):
                (pcb.ToMM(via.GetDrillValue()), pcb.ToMM(via.GetWidth(pcb.F_Cu)))
                for via in (pcb.Cast_to_PCB_VIA(t) for t in tracks if t.Type() == pcb.PCB_VIA_T)}
        listed = {(float(row['CAD X mm']), float(row['CAD Y mm'])): (float(row['CAD hole mm']), float(row['Cu OD mm'])) for row in filled}
        for row in filled:
            assert abs(float(row['CAD X mm']) - float(row['CAM X mm'])) <= .00051
            assert abs(float(row['CAD Y mm']) + float(row['CAM Y mm'])) <= .00051
        assert len(filled) == len(listed) == expected_fill
        # Identify the same sense via by the covered land across artwork revisions.
        sense = [(float(r['CAD X mm']), float(r['CAD Y mm'])) for r in filled
                 if 'B.Cu U43.15' in r['SMT lands'].split(' / ')]
        assert len(sense) == 1 and listed[sense[0]][0] == .15
        assert all(vias[pos] == drill for pos, drill in listed.items())
        mask = contact_mask_checks(archive, hashes, Path(temp), board, faces, spans, edge_y, pads, tracks)

    inner = {}
    for layer in layers[1:-1]:
        minimum = []
        for item in [*tracks, *pads]:
            if item.IsOnLayer(layer):
                g = positive_copper(item, layer)
                if not g.is_empty:
                    minimum.append((g.distance(leading_edge), item.GetNetname()))
        for zone in board.Zones():
            if zone.IsOnLayer(layer) and not zone.GetIsRuleArea():
                g = polyset(zone.GetFilledPolysList(layer))
                if not g.is_empty:
                    minimum.append((g.distance(leading_edge), zone.GetNetname()))
        distance, net = min(minimum)
        inner[board.GetLayerName(layer)] = {'clearance_mm': round(distance, 6), 'net': net}

    nominal_plated = round(stack['metal_to_metal_mm'] + 2 * (30 + 120) * .0000254, 6)
    usb = board.FindFootprintByReference('J3')
    slot_sizes = []
    for pad in usb.Pads():
        if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH:
            slot_sizes.append(sorted(round(pcb.ToMM(size), 6) for size in pad.GetDrillSize()))
    slot_sizes.sort()
    assert Counter(map(tuple, slot_sizes)) == {(.5, 1.8): 2, (.5, 2.05): 2}, slot_sizes
    heel = MultiLineString([[(x0, edge_y - 2.55), (x1, edge_y - 2.55)] for x0, x1 in spans])
    via_heel = min((geom.distance(heel), geom.distance(leading_edge), t.GetNetname(), xy(t.GetPosition()))
                   for t in tracks if t.Type() == pcb.PCB_VIA_T and not (geom := drill_geometry(t)).is_empty)
    lead_heel = min((geom.distance(heel), p.GetParentFootprint().GetReference(),
                     p.GetNumber(), board.GetLayerName(layer))
                    for p in pads if p.GetParentFootprint().GetReference() != 'J1'
                    for layer in (pcb.F_Cu, pcb.B_Cu)
                    if p.IsOnLayer(layer) and not (geom := positive_copper(p, layer)).is_empty)
    bank_clearance = {'left_shoulder': [], 'left_key_wall': [], 'right_key_wall': [], 'right_shoulder': []}
    for side in faces.values():
        first, left, right, last = [side['fingers'][i] for i in (0, 7, 8, 25)]
        bank_clearance['left_shoulder'].append(first['cam_x_mm'] - first['width_mm'] / 2 - spans[0][0])
        bank_clearance['left_key_wall'].append(spans[0][1] - left['cam_x_mm'] - left['width_mm'] / 2)
        bank_clearance['right_key_wall'].append(right['cam_x_mm'] - right['width_mm'] / 2 - spans[1][0])
        bank_clearance['right_shoulder'].append(spans[1][1] - last['cam_x_mm'] - last['width_mm'] / 2)
    return {
        'source_PCB_sha256': stack['source_sha256'],
        'outline_mm': [outline.bounds[2] - outline.bounds[0], round(outline.bounds[3] - outline.bounds[1], 6)],
        'leading_edge_cam_Y_mm': -edge_y, 'bevel_spans_cam_X_mm': spans,
        'key_opening_mm': round(spans[1][0] - spans[0][1], 6),
        'key_profile_cam': key,
        'contact_mask_cam': mask,
        'continuous_bevel_before_key_routing': {
            'cam_x_mm': [spans[0][0], spans[-1][1]],
            'cam_y_mm': -edge_y,
            'continuous_span_mm': round(spans[-1][1] - spans[0][0], 6),
            'passes_per_face': 1,
            'success_condition': 'Route the final key and shoulders through the beveled edge. Verify both banks, key geometry and complete plating-lead removal.',
            'status': 'Geometric process alternative for CAM review; no machine path or fabrication approval.',
        },
        'minimum_lateral_clearance_from_bevel_end_to_nearest_finger_edge_mm':
            {label: round(min(widths), 6) for label, widths in bank_clearance.items()},
        'bevel_process_screen': cut_budget(faces, [.9, 1.1], inner),
        'nearest_nonfinger_land_to_heel_lines':
            {'clearance_mm': round(lead_heel[0], 6), 'ref': lead_heel[1], 'pin': lead_heel[2], 'layer': lead_heel[3]},
        'nearest_plated_via_hole_to_heel_lines':
            {'clearance_mm': round(via_heel[0], 6), 'distance_to_leading_edge_mm': round(via_heel[1], 6),
             'net': via_heel[2], 'kicad_xy_mm': via_heel[3]},
        'faces': faces, 'inner_copper_to_unbeveled_leading_edge': inner,
        'Cu_and_dielectric_mm': stack['metal_to_metal_mm'],
        'body_with_mask_mm': stack['mask_inclusive_model_mm'],
        'nominal_contact_with_minimum_Au_Ni_mm': nominal_plated,
        'contact_finished_acceptance_mm': [.9, 1.1],
        'body_symmetric_tolerance_above_nominal_pct_at_minimum_Au_Ni':
            round(100 * (1.1 - nominal_plated) / stack['metal_to_metal_mm'], 6),
        'filled_vias_CAD_drill_mm': dict(sorted(Counter(drill for drill, _ in listed.values()).items())),
        'plated_USB_slots_CAD_mm': slot_sizes,
        'theoretical_opening_mm_if_KiCad_hole_is_tool_and_wall_is_16um': round(min(drill for drill, _ in vias.values()) - 2 * .016, 6),
        'factory_status': 'CAM engineering confirmation pending. Dimensions are from the checked design.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--package', type=Path, default=REVIEW)
    parser.add_argument('--pcb', type=Path, default=BOARD)
    args = parser.parse_args()
    result = audit(args.package, args.pcb)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
