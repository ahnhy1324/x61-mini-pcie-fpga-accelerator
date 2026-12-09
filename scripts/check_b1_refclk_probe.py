
"""Verify B1.2's inline REFCLK probe windows against the PCB and plotted artwork."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import copper, polyset, short, xy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))

from gerbonara import ExcellonFile, GerberFile
from gerbonara.utils import MM
from shapely import affinity, union_all
from shapely.geometry import LineString, Polygon, box

WINDOWS = (
    ('Mini', 'M_CLK_N', (68.5375, 143.4), pcb.F_Cu, pcb.F_Mask),
    ('Mini', 'M_CLK_P', (68.8625, 143.4), pcb.F_Cu, pcb.F_Mask),
    ('CEM', 'C_CLK_N', (173.1, 143.8375), pcb.B_Cu, pcb.B_Mask),
    ('CEM', 'C_CLK_P', (173.1, 144.1625), pcb.B_Cu, pcb.B_Mask),
)
REGISTRATION_ALLOWANCE_MM = .05


def primitives(doc):
    return Counter(tuple(map(repr, obj.to_primitives(unit=MM))) for obj in doc.objects)


def same_plots(raw_before, current, expected):
    changes = {}
    for path in sorted(current.glob('*.gbr')):
        layer = path.stem.removeprefix('REVIEW_ONLY_pcie_interface_bench-')
        old = GerberFile.from_string(raw_before.read('CAM-REVIEW-ONLY/' + path.name).decode())
        new = GerberFile.open(path)
        assert {k: v for k, v in old.file_attrs.items() if k != '.CreationDate'} == {
            k: v for k, v in new.file_attrs.items() if k != '.CreationDate'}, path
        old_geometry, new_geometry = primitives(old), primitives(new)
        if old_geometry == new_geometry:
            continue
        added = new_geometry - old_geometry
        assert not old_geometry - new_geometry
        changes[layer] = sum(added.values())
        if layer in ('F_Mask', 'B_Mask'):
            outlines = []
            for obj in new.objects:
                for shape in obj.to_primitives(unit=MM):
                    if (repr(shape),) in added:
                        assert shape.polarity_dark
                        outlines.append(Polygon((x, -y) for x, y in shape.outline))
            assert len(outlines) == 2 and len(expected[layer]) == 2
            assert union_all(outlines).symmetric_difference(union_all(expected[layer])).area < .000003
    assert len(list(current.glob('*.gbr'))) == 11
    assert changes.keys() == {'F_Mask', 'B_Mask', 'F_Silkscreen', 'B_Silkscreen'}, changes
    return changes


def verify(board_file, current, previous):
    board = pcb.LoadBoard(str(board_file))
    result = []
    expected = {'F_Mask': [], 'B_Mask': []}
    for mode, name, center, layer, mask in WINDOWS:
        x, y = center
        dx, dy = (.10, .40) if mode == 'Mini' else (.40, .10)
        window = box(x-dx, y-dy, x+dx, y+dy)
        expected[board.GetLayerName(mask).replace('.', '_')].append(window)
        saved = [drawing for drawing in board.GetDrawings()
                 if drawing.GetLayer() == mask and drawing.GetShape() == pcb.SHAPE_T_RECT
                 and box(*xy(drawing.GetStart()), *xy(drawing.GetEnd())).symmetric_difference(window).area < .000003]
        assert len(saved) == 1 and saved[0].IsFilled()
        # Both contacts must lie wholly on single straight sections, with no
        # additional pad, branch copper or nearby mask exposure across nets.
        pads = [item for item in board.GetPads() if item.IsOnLayer(layer)]
        tracks = [item for item in board.GetTracks()
                  if (item.IsOnLayer(layer) if item.Type() == pcb.PCB_VIA_T else item.GetLayer() == layer)]
        items = pads + tracks
        matches = []
        foreign_shapes = []
        point = pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))
        for item in items:
            if item.Type() == pcb.PCB_TRACE_T and short(item) == name:
                geom = LineString((xy(item.GetStart()), xy(item.GetEnd()))).buffer(
                    pcb.ToMM(item.GetWidth()) / 2)
                if geom.intersects(window):
                    matches.append((item, geom))
            elif short(item) != name:
                bounds = item.GetBoundingBox()
                bounds.Inflate(pcb.FromMM(1.5))
                if bounds.Contains(point):
                    foreign_shapes.append(copper(item, layer))
        assert len(matches) == 1, (name, len(matches))
        item, contact = matches[0]
        width = pcb.ToMM(item.GetWidth())
        assert width == .125
        a, b = (xy(v) for v in (item.GetStart(), item.GetEnd()))
        assert (a[0] == b[0] == x) if mode == 'Mini' else (a[1] == b[1] == y)
        foreign_shapes.extend(
            polyset(zone.GetFilledPolysList(layer))
            for zone in board.Zones()
            if zone.IsOnLayer(layer) and not zone.GetIsRuleArea() and short(zone) != name
        )
        foreign = union_all(foreign_shapes)
        assert not foreign.is_empty
        offset = REGISTRATION_ALLOWANCE_MM
        offsets = [(u, v) for u in (-offset, offset) for v in (-offset, offset)]
        shifted = [affinity.translate(window, u, v) for u, v in offsets]
        min_area = min(shape.intersection(contact).area for shape in shifted)
        min_clearance = min(shape.distance(foreign) for shape in shifted)
        assert min_area >= .07499 and min_clearance >= .09999, (name, min_area, min_clearance)
        result.append({
            'path': mode, 'signal': name, 'center_mm': center,
            'layer': board.GetLayerName(layer), 'window_mm': [2*dx, 2*dy],
            'inline_trace_width_mm': width,
            'worst_exposed_target_area_mm2': round(min_area, 6),
            'min_shifted_mask_to_other_copper_mm': round(min_clearance, 6),
        })
    with ZipFile(previous) as before:
        plots = same_plots(before, current, expected)
        drills = {}
        for path in sorted(current.glob('*.drl')):
            old = ExcellonFile.from_string(before.read('CAM-REVIEW-ONLY/' + path.name).decode())
            new = ExcellonFile.open(path)
            assert primitives(old) == primitives(new), path
            kind = 'NPTH' if '-NPTH' in path.name else 'PTH'
            drills[kind] = len(new.objects)
        assert drills == {'PTH': 310, 'NPTH': 10}
    return {
        'contacts': result,
        'mask_registration_sensitivity_mm_per_axis': REGISTRATION_ALLOWANCE_MM,
        'mask_web_within_each_pair_mm': .125,
        'artwork_changes': plots,
        'layers_with_identical_geometry': 11-len(plots),
        'drills_matching_geometry_and_plating_file': drills,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pcb', type=Path, required=True)
    parser.add_argument('--cam', type=Path, required=True)
    parser.add_argument('--previous-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.pcb, args.cam, args.previous_package)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
