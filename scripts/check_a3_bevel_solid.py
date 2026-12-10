"""Model the A3 C3 bevel on the independently checked CAM profile."""
import argparse
import csv
from io import StringIO
import json
from math import radians, tan
from pathlib import Path
from zipfile import ZipFile

from build_bench_mechanics import (
    BRepAlgoAPI_Common, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_MakeEdge, BRepCheck_Analyzer, BRepGProp, BRepPrimAPI_MakePrism,
    GProp_GProps, ROOT, bbox, box, cut, fuse, gp_Pnt, gp_Vec, read_step, write_step,
)

COUPON = ROOT / 'review/A3-C3-edge-coupon.zip'
AUDIT = ROOT / 'docs/data/a3-tps3898-fabrication-edge.json'


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def wedge(x0, x1, edge, run, depth, surface, direction):
    """A cut wedge, with slight external stock to clear the modeled face."""
    points = [gp_Pnt(x0, edge - .01, surface - direction * (depth + .01)),
              gp_Pnt(x0, edge, surface - direction * depth),
              gp_Pnt(x0, edge + run, surface),
              gp_Pnt(x0, edge + run, surface + direction * .01),
              gp_Pnt(x0, edge - .01, surface + direction * .01)]
    wire = BRepBuilderAPI_MakeWire()
    for a, b in zip(points, points[1:] + points[:1]):
        wire.Add(BRepBuilderAPI_MakeEdge(a, b).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(x1-x0, 0, 0)).Shape()


def model(output):
    output.mkdir(parents=True, exist_ok=True)
    audit = json.loads(AUDIT.read_bytes())
    run_min, run_max = audit['bevel_process_screen']['project_bevel_run_screen_mm_each_face']
    angle_min, angle_max = audit['bevel_process_screen']['angle_from_board_face_deg']
    half_gap = audit['key_opening_mm'] / 2
    with ZipFile(COUPON) as archive:
        layout = json.loads(archive.read('Checks/C3-geometry.json'))
        offset_x, offset_y = layout['product_kicad_xy_of_coupon_origin_mm']
        lead = output/'C3-original-step.step'
        lead.write_bytes(archive.read('Preview/C3-board.step'))
        datums = list(csv.DictReader(StringIO(archive.read('Checks/C3-contact-datums.csv').decode())))
    left, right = [(round(a-offset_x, 6), round(b-offset_x, 6))
                   for a,b in audit['bevel_spans_cam_X_mm']]
    edge = round(audit['leading_edge_cam_Y_mm'] + offset_y, 6)
    assert (left, right, edge) == ((2.15,10.4), (11.9,27.85), -15.)
    assert abs(right[0] - left[1] - 2*half_gap) < 1e-9
    laminate = read_step(lead)
    x0, y0, z0, x1, y1, z1 = bbox(laminate)
    assert (x0,y0,z0,x1,y1) == (0.,edge,0.,30.,0.)
    outer_x = (left[0], right[1])
    panel_stock = box(left[1], edge, z0, 2*half_gap, 4., z1-z0)
    key_stock = cut(panel_stock, laminate)
    intermediate = fuse(laminate, key_stock)
    assert BRepCheck_Analyzer(intermediate).IsValid()
    assert volume(key_stock) > 5.

    samples = [row for row in datums if row['Bank endpoint sample'] == 'yes']
    assert sorted(int(row['Pin']) for row in samples) == layout['inspection_contact_numbers']
    cases = {}
    for label, run, angle in (
        ('min_run_min_angle', run_min, angle_min), ('nominal', .15, 45.), ('max_run_max_angle', run_max, angle_max)
    ):
        # The STEP is the real coupon laminate profile. The plated thickness
        # range is a separate dimensional check in the metrology sheet.
        depth = run * tan(radians(angle))
        nose = (z1-z0) - 2*depth
        assert nose > 0
        full_top = wedge(*outer_x, edge, run, depth, z1, 1)
        full_bottom = wedge(*outer_x, edge, run, depth, z0, -1)
        finished = cut(cut(laminate, full_top), full_bottom)
        assert BRepCheck_Analyzer(finished).IsValid()
        assert bbox(finished) == bbox(laminate)
        beveled_blank = cut(cut(intermediate, full_top), full_bottom)
        routed = cut(beveled_blank, key_stock)
        assert BRepCheck_Analyzer(routed).IsValid()
        assert bbox(routed) == bbox(finished)
        assert abs(volume(cut(routed, finished))) + abs(volume(cut(finished, routed))) < 1e-7
        expected_stock_cut = (left[1]-left[0]+right[1]-right[0])*run*depth
        removed = volume(laminate) - volume(finished)
        assert abs(removed - expected_stock_cut) < 1e-7
        split_removed = 0.
        for span in (left, right):
            for surface, direction in ((z1, 1),(z0,-1)):
                bevel = wedge(*span, edge, run, depth, surface, direction)
                split_removed += volume(BRepAlgoAPI_Common(laminate, bevel).Shape())
        assert abs(removed-split_removed) < 1e-7
        # The section through each sample must see the same remaining nose.
        for row in samples:
            x = float(row['CAM X mm'])
            width, length = .04, .0002
            probe = box(x-width/2, edge, z0, width, length, z1-z0)
            section = BRepAlgoAPI_Common(finished, probe).Shape()
            expected_average = nose+length*tan(radians(angle))
            assert abs(volume(section)/(width*length)-expected_average) < 1e-6
        result = {'run_mm_each_face':run, 'angle_deg':angle,
                  'depth_mm_each_face':round(depth,6), 'coupon_dielectric_nose_mm':round(nose,6),
                  'volume_removed_mm3':round(removed,6)}
        if label == 'nominal':
            step = output/'A3-C3-bevel-nominal.step'
            write_step(step,finished)
            reimported = read_step(step)
            assert BRepCheck_Analyzer(reimported).IsValid() and bbox(reimported) == bbox(finished)
            assert abs(volume(reimported)-volume(finished)) < 1e-6
            result['reimported_STEP_verified'] = True
        cases[label] = result

    # Maximum remaining metal tip, including separately allowed finish recession.
    tip = max(float(r['CAM Y nominal copper tip mm']) - edge for r in datums)
    recession = audit['bevel_process_screen']['remaining_recession_budget_after_0p20_mm_cut_mm']
    limit = audit['bevel_process_screen']['finished_setback_max_mm']
    setback = round(max(tip,run_max)+recession,6)
    assert setback <= limit and len(datums) == 52
    inner = audit['bevel_process_screen']['minimum_inner_copper_clearance_to_leading_edge_mm']
    summary = {
        'scope':'Nominal 3D tool envelope on the existing C3 dielectric and project machining corners.',
        'dielectric_thickness_mm':z1-z0, 'finished_plated_thickness_requirement_mm':audit['contact_finished_acceptance_mm'],
        'coupon_cam_spans_mm':[left,right], 'coupon_cam_Y_mm':edge,
        'straight_pass_length_mm':round(outer_x[1]-outer_x[0],6),
        'equivalent_cut_volume_after_final_key_for_straight_and_split_passes':True,
        'straight_bevel_before_key_machining_matches_finished_geometry':True,
        'sampled_contact_sections':len(samples),
        'minimum_inner_copper_margin_after_longest_run_mm':round(inner-run_max,6),
        'CAM_copper_tip_setback_mm':round(tip,6), 'finish_recession_budget_mm':recession,
        'maximum_finished_contact_setback_mm':setback, 'finished_setback_limit_mm':limit,
        'cut_cases':cases,
    }
    with (output/'A3-C3-bevel-measurement.csv').open('w',encoding='utf-8',newline='') as target:
        rows = csv.writer(target,lineterminator='\n')
        rows.writerow(('Article type','Lot','Panel position','Part ID','Face','Pin',
                       'Bank','C3 CAM X mm','Finished run mm','Run uncertainty mm',
                       'Angle from board face deg','Angle uncertainty deg','Contact setback mm',
                       'Setback uncertainty mm','Plated thickness mm','Thickness uncertainty mm',
                       'Au um','Au uncertainty um','Ni um','Ni uncertainty um',
                       'Burr free','Image ID','Result','Notes'))
        rows.writerows(('', '', '', '', row['Face'], row['Pin'],
                        'short' if int(row['Pin']) <= 16 else 'long', row['CAM X mm'], *(['']*16))
                       for row in samples)
    (output/'A3-C3-bevel-geometry.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    model(parser.parse_args().output)
