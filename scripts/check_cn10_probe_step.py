"""Read the M1 mechanical STEP and check the drill and insertion datums."""

import argparse
import json
from pathlib import Path
import sys
import warnings

ROOT = Path(__file__).resolve().parents[1]
for folder in ('fabrication-deps', 'ocpdeps'):
    sys.path.insert(0, str(ROOT / 'build' / folder))

from gerbonara import ExcellonFile
from gerbonara.utils import MM
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def faces(shape, kind):
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def verify(step, cam):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(step)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    shape = reader.OneShape()
    assert BRepCheck_Analyzer(shape).IsValid()
    assert sum(1 for _ in faces(shape, TopAbs_SOLID)) == 1
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    bounds = tuple(round(v, 6) for v in box.Get())
    assert bounds == (0, -50.95, 0, 30, 0, .93)
    cylinders = set()
    for face in faces(shape, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surface.GetType() == GeomAbs_Cylinder:
            hole = surface.Cylinder()
            at = hole.Location()
            cylinders.add((round(at.X(), 6), round(at.Y(), 6), round(hole.Radius(), 6)))

    holes = {}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        for plating, radius in (('PTH', .15), ('NPTH', 1.30)):
            drill = ExcellonFile.open(cam / f'cn10_probe_card-{plating}.drl')
            actual = {(x, y) for x, y, r in cylinders if r == radius}
            expected = {(round(obj.x - 100, 6), round(obj.y + 70, 6))
                        for obj in (o.converted(MM) for o in drill.objects)}
            assert actual == expected, plating
            holes[plating] = len(actual)
    assert holes == {'PTH': 14, 'NPTH': 2}
    return {
        'reader': 'Open CASCADE STEPControl', 'valid': True, 'solids': 1, 'bounds_mm': bounds,
        'hole_centers_matched_to_excellon': holes, 'step_core_thickness_mm': .93,
        'board_thickness_mm_before_mask_and_finish': 1.00,
        'note': 'Board-only body. Add 35 um copper per face. Bevel and plating require fabrication CAD.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', type=Path)
    parser.add_argument('cam', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.step, args.cam)))


if __name__ == '__main__':
    main()
