"""Confirm the L1 assembly STEP contains the core and all five placed bodies."""

import json
from pathlib import Path
import sys

from check_cn10_probe_step import (
    Bnd_Box, BRepAdaptor_Surface, BRepBndLib, BRepCheck_Analyzer,
    GeomAbs_Cylinder, IFSelect_RetDone, STEPControl_Reader, TopAbs_FACE,
    TopAbs_SOLID, TopoDS, faces,
)


def verify(path):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    assembly = reader.OneShape()
    assert BRepCheck_Analyzer(assembly).IsValid()
    solids = []
    for shape in faces(assembly, TopAbs_SOLID):
        box = Bnd_Box()
        BRepBndLib.AddOptimal_s(shape, box, False, False)
        solids.append((tuple(round(v, 6) for v in box.Get()), shape))
    assert len(solids) == 6
    core = (0, -12.05, 0, 18, 0, .93)
    substrate, = (s for box, s in solids if box == core)
    holes = set()
    for f in faces(substrate, TopAbs_FACE):
        s = BRepAdaptor_Surface(TopoDS.Face_s(f))
        if s.GetType() == GeomAbs_Cylinder:
            c = s.Cylinder()
            at = c.Location()
            holes.add((round(at.X(), 6), round(at.Y(), 6), round(c.Radius(), 6)))
    assert holes == {(17.1,-3.8,.15),(16.8,-4.55,.15),(16.2,-6.6,.15),
                     (1.9,-7,.15),(8.3,-9.15,.15)}
    footprints = {
        'Q1': (10, -4.45, 2.50, 3.00, 1.20),
        'R1': (5.3, -3.5, 3.20, 1.60, .55),
        'R2': (14.55, -3.5, 3.20, 1.60, .55),
        'R3': (10.9375, -7.9, .80, 1.60, .45),
        'R4': (14.25, -6.6, 1.60, .80, .45),
    }
    measured = {}
    for box, _ in solids:
        if box == core:
            continue
        x1, y1, z1, x2, y2, z2 = box
        facts = tuple(round(v, 6) for v in ((x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1, z2-z1))
        ref, = (ref for ref, expected in footprints.items() if expected == facts)
        assert z1 > .93
        measured[ref] = facts
    assert set(measured) == set(footprints)
    return dict(reader='Open CASCADE STEPControl', core_bounds_mm=core, bodies=measured,
                via_hole_centers_mm=sorted(holes), component_geometry='KiCad standard package models')


if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1]))))
