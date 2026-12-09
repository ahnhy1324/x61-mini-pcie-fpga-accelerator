"""Validate the P1 PCB STEP solid and Excellon hole centers independently."""

import argparse
import json
from pathlib import Path
import warnings

from check_cn10_probe_step import (
    Bnd_Box, BRepAdaptor_Surface, BRepBndLib, BRepCheck_Analyzer, ExcellonFile,
    GeomAbs_Cylinder, IFSelect_RetDone, MM, STEPControl_Reader, TopAbs_FACE,
    TopAbs_SOLID, TopoDS, faces,
)


def verify(step_path, drill_path):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(step_path)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    model = reader.OneShape()
    assert BRepCheck_Analyzer(model).IsValid()
    assert sum(1 for _ in faces(model, TopAbs_SOLID)) == 1
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(model, box, False, False)
    bounds = tuple(round(value, 6) for value in box.Get())
    assert bounds == (-5.35, -3.45, 0, 24.35, 30.6, 1.5), bounds
    cylinders = set()
    for face in faces(model, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surface.GetType() == GeomAbs_Cylinder:
            cylinder = surface.Cylinder()
            at = cylinder.Location()
            cylinders.add((round(at.X(), 6), round(at.Y(), 6), round(cylinder.Radius(), 6)))
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','.*G90 header statement found after end of header',SyntaxWarning)
        holes = ExcellonFile.open(drill_path).objects
    drills = {(round(obj.x-100, 6), round(obj.y+100, 6), round(obj.tool.diameter/2, 6))
              for obj in (hole.converted(MM) for hole in holes)}
    assert len(drills) == 17
    assert {row for row in cylinders if row[2] in (.15, .60)} == drills
    return dict(reader='Open CASCADE STEPControl', valid=True, solid_count=1, bounds_mm=bounds,
                plated_holes_matched_to_excellon=len(drills), board_outline_mm=[29.7, 34.05],
                nominal_thickness_across_copper_mm=1.57,
                step_body='FR-4 body, 1.50 mm. Apply plated fingers and insertion bevel per fabrication notes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', type=Path)
    parser.add_argument('drill', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.step, args.drill)))


if __name__ == '__main__':
    main()
