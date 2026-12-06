"""Cross-check the A3 contact edge against KiCad and the Gerber review package."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import copper, polyset, positive_copper, xy
from card_stack_display import read_stack

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
from gerbonara import GerberFile
from gerbonara.apertures import RectangleAperture
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM
from shapely.geometry import MultiLineString

BOARD = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
REVIEW = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'


def audit():
    board = pcb.LoadBoard(str(BOARD))
    stack = read_stack(BOARD)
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
    with ZipFile(REVIEW) as archive, TemporaryDirectory() as temp:
        evidence = json.loads(archive.read('Evidence/a3-routed-review.json'))
        assert stack['source_sha256'] == evidence['board_sha256']
        for layer in (pcb.F_Cu, pcb.B_Cu):
            name = board.GetLayerName(layer)
            filename = 'REVIEW_ONLY_x61_accel-' + name.replace('.', '_') + '.gbr'
            contents = archive.read('CAM-REVIEW-ONLY/' + filename)
            assert sha256(contents).hexdigest() == evidence['CAM']['gerber_drill_sha256'][filename]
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

        csv_data = archive.read('Evidence/A3-via-in-pad.csv')
        assert sha256(csv_data).hexdigest() == evidence['output_sha256']['A3-via-in-pad.csv']
        filled = list(csv.DictReader(StringIO(csv_data.decode('utf-8'))))
        vias = {(round(xy(via.GetPosition())[0], 6), round(xy(via.GetPosition())[1], 6)):
                (pcb.ToMM(via.GetDrillValue()), pcb.ToMM(via.GetWidth(pcb.F_Cu)))
                for via in (pcb.Cast_to_PCB_VIA(t) for t in tracks if t.Type() == pcb.PCB_VIA_T)}
        listed = {(float(row['CAD X mm']), float(row['CAD Y mm'])): (float(row['CAD hole mm']), float(row['Cu OD mm'])) for row in filled}
        for row in filled:
            assert float(row['CAD X mm']) == float(row['CAM X mm'])
            assert float(row['CAD Y mm']) == -float(row['CAM Y mm'])
        assert len(filled) == len(listed) == 166
        assert listed[(123.101, 99.232)] == (.15, .35)
        assert all(vias[pos] == drill for pos, drill in listed.items())
        assert Counter(vias.values()) == {(.20,.40): 513, (.15,.35): 138}
        assert Counter(drill for drill, _ in listed.values()) == {.20: 126, .15: 40}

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
    return {
        'source_PCB_sha256': stack['source_sha256'],
        'outline_mm': [outline.bounds[2] - outline.bounds[0], round(outline.bounds[3] - outline.bounds[1], 6)],
        'leading_edge_cam_Y_mm': -edge_y, 'bevel_spans_cam_X_mm': spans,
        'key_opening_mm': round(spans[1][0] - spans[0][1], 6),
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
    args = parser.parse_args()
    result = audit()
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
