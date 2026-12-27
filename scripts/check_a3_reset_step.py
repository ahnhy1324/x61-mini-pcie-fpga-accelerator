"""Inspect the P2 mechanical assembly with Open Cascade."""

import csv
import json
import math
import sys
from pathlib import Path

from check_a3_ntc_step_drills import measure


def dbv(root):
    """TI 4214839/K maximum body and span, simplified gull wings, marked pin 1."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer

    def box(x, y, z, w, d, h):
        return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), w, d, h).Shape()

    body = box(-0.875, -1.525, 0.10, 1.75, 3.05, 1.35)
    mark = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-0.5, 0.95, 1.39), gp_Dir(0, 0, 1)), 0.15, 0.08).Shape()
    body = BRepAlgoAPI_Cut(body, mark).Shape()
    for side, y in [(-1, 0.95), (-1, 0), (-1, -0.95), (1, -0.95), (1, 0.95)]:
        for a, b, z, h in [(0.84, 1.15, 0.56, 0.18), (0.97, 1.15, 0.11, 0.49), (0.97, 1.50, 0, 0.18)]:
            body = BRepAlgoAPI_Fuse(body, box(a if side > 0 else -b, y - 0.25, z, b - a, 0.5, h)).Shape()
    w = STEPControl_Writer()
    w.Transfer(body, STEPControl_AsIs)
    root.mkdir(parents=True, exist_ok=True)
    assert w.Write(str(root / "DBV0005A-maximum.step")) == IFSelect_RetDone


def main(root, count=295, extra=()):
    source = root / "Hardware/Card/positions.csv"
    fitted = {
        row["Ref"]: row
        for row in csv.DictReader(source.read_text(encoding="utf-8").splitlines())
        if row["Ref"] not in ("J1", "J2")
    }
    board, models, volume = measure(root / "P2.step")
    print(len(fitted), len(models), board, models["U7"])
    assert len(fitted) == count and models.keys() == fitted.keys()
    report = {"pcb_bounds_mm": board, "board_mm3": volume, "installed": len(models), "parts": {}}
    for ref, (name, box) in models.items():
        assert (box[2] + box[5] > board[2] + board[5]) == (fitted[ref]["Side"] == "top"), ref
        report["parts"][ref] = {"model": name, "bounds_mm": box}
    report["nearest_same_side"] = {}
    for ref in ("U7", "R5", "R4", "R183", "C5", "R122", *extra):
        bb = models[ref][1]

        def gap(other, bb=bb):
            return math.hypot(*(max(0, bb[i] - other[i + 3], other[i] - bb[i + 3]) for i in (0, 1)))

        d, k = min((gap(s), r) for r, (_, s) in models.items() if r != ref and fitted[r]["Side"] == "top")
        report["nearest_same_side"][ref] = {"ref": k, "xy_mm": round(d, 6)}
        assert d > 0.05, (ref, k, d)
    print(report["nearest_same_side"])
    lo = models["U7"][1]
    assert abs(lo[5] - lo[2] - 1.45) < 0.00001 and abs(lo[0] + lo[3] - 206.72) < 0.00001
    (root / "step.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf8")


if __name__ == "__main__":
    (dbv if "--model" in sys.argv else main)(Path(sys.argv[1]))
