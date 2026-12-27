"""Build a conservative U46 fit envelope and compare the populated STEP to the AUX trial."""

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_step_drills import measure
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer


def build(root, cli):
    folder = root / "step"
    board = folder / "Hardware/Card/x61_accel.kicad_pcb"
    board.parent.mkdir(parents=True, exist_ok=True)
    for ext in ("kicad_pcb", "kicad_pro"):
        shutil.copyfile(root / "local" / board.with_suffix("." + ext).name, board.with_suffix("." + ext))
    with ZipFile("review/a3-ntc-push-pull/A3-NTC-AUX-ENGINEERING.zip") as z:
        for k in z.namelist():
            if k.startswith("review/3d/vendor/"):
                z.extract(k, folder)
        (folder / "aux.step").write_bytes(z.read("Assembly/AUX-trial.step"))
    # RYZ0010A 4226834/B. The pocket denotes pin one. Z=0 is the seating plane.
    body = BRepPrimAPI_MakeBox(gp_Pnt(-0.8, -1.05, 0), 1.6, 2.1, 0.8).Shape()
    marker = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-0.52, 0.75, 0.76), gp_Dir(0, 0, 1)), 0.105, 0.06).Shape()
    envelope = BRepAlgoAPI_Cut(body, marker).Shape()
    w = STEPControl_Writer()
    w.Transfer(envelope, STEPControl_AsIs)
    assert w.Write(str(folder / "review/3d/vendor/RYZ0010A-envelope.step")) == IFSelect_RetDone
    gated = b"R4.10 evaluation" in board.read_bytes()
    if gated:
        body = BRepPrimAPI_MakeBox(gp_Pnt(-0.525, -0.325, 0), 1.05, 0.65, 0.40).Shape()
        stripe = BRepPrimAPI_MakeBox(gp_Pnt(-0.42, -0.33, 0.38), 0.08, 0.66, 0.03).Shape()
        w = STEPControl_Writer()
        w.Transfer(BRepAlgoAPI_Cut(body, stripe).Shape(), STEPControl_AsIs)
        assert w.Write(str(folder / "review/3d/vendor/CST3-envelope.step")) == IFSelect_RetDone
    subprocess.run(
        [
            cli,
            "pcb",
            "export",
            "step",
            "--force",
            "--cut-vias-in-body",
            "--no-dnp",
            "--subst-models",
            "-o",
            folder / "ramp.step",
            board,
        ],
        check=True,
    )
    a, b = [measure(folder / (k + ".step")) for k in ("aux", "ramp")]
    extra = {"U46", "R183", "C172"}
    if b"TPS22997RYZR" in board.read_bytes():
        extra = {"U46", "U47", "C172", "C173", "C174"}
    assert len(a[1]) == 289
    if gated:
        a[1].pop("R3")
        extra.add("Q1")
    assert b[1].keys() == a[1].keys() | extra and a[0] == b[0]
    moved = {r for r in a[1] if a[1][r][1] != b[1][r][1]}
    expected = {"C17", "C18"}
    if b"R4.10 evaluation" in board.read_bytes():
        expected.update({"R4", "R5", "C32", "R22", "R120", "R23", "R25", "R26", "R112", "R113", "R171", "R182"})
    assert moved == expected, moved
    report = {
        "count": len(b[1]),
        "laminate_mm": b[0],
        "U46": "TI 4226834/B maximum package envelope with a pin-one marker. No lead geometry.",
        "parts": {},
    }
    if gated:
        report["Q1"] = "Toshiba CST3 maximum envelope. Stripe marks gate/source side. No leads."
    # Check part locations and conservative bottom-side body envelopes separately.
    tolerance = {"C24": 0.15, "C147": 0.05}
    if "C173" in extra:
        tolerance.update(C144=0.05, C172=0.03, C174=0.03, C173=0.15)
    for ref in sorted(extra | moved | set(tolerance)):
        _, bb = b[1][ref]

        def gap(z, bb=bb):
            return math.hypot(*(max(0, bb[j] - z[j + 3], z[j] - bb[j + 3]) for j in range(2)))

        nearest = min((gap(z), k) for k, (_, z) in b[1].items() if k != ref and (bb[2] < 0) == (z[2] < 0))
        assert nearest[0] > 0.05, (ref, bb, nearest)
        entry = {"bounds_mm": bb, "nearest": nearest[1], "gap_mm": round(nearest[0], 6)}
        if ref in tolerance:
            assert (bb[5] < 0) == (ref != "C173")
            t = tolerance[ref]
            x, y = ((bb[j] + bb[j + 3]) / 2 for j in (0, 1))
            w, h = (0.6, 0.3) if ref in {"C172", "C174"} else (1, 0.5)
            dx, dy = (w + t) / 2, (h + t) / 2
            if bb[3] - bb[0] < bb[4] - bb[1]:
                dx, dy = dy, dx
            zlo, zhi = (bb[5] - h - t, bb[5]) if bb[5] < 0 else (bb[2], bb[2] + 0.5 + t)
            bounds = [x - dx, y - dy, zlo, x + dx, y + dy, zhi]
            tight = min(
                (gap(z, bounds), k) for k, (_, z) in b[1].items() if k != ref and (bb[2] < 0) == (z[2] < 0)
            )
            entry.update(max_body_mm=bounds, gap_to_nominal_mm=round(tight[0], 6), adjacent=tight[1])
            assert tight[0] > 0, (ref, tight)
        report["parts"][ref] = entry
    print(report)
    (folder / "step-check.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf8")
    for side in ["top", "bottom"]:
        render(folder, board, cli, side)
        if "R112" in moved:
            render(folder, board, cli, side, divider=True)
        if "R23" in moved:
            render(folder, board, cli, side, spi=True)


def render(folder, board, cli, side, divider=False, spi=False):
    width, height, zoom, pivot, prefix = ("1500", "940", "4.2", "0.84,1.23,0", "")
    if divider:
        width, zoom, pivot, prefix = "1350", "5.25", " -1.03,-0.05,0", "sense-"
    if spi:
        width, height, zoom, pivot, prefix = ("1560", "910", "3.1", " -0.65,-1.27,0", "spi-")
    subprocess.run(
        [
            cli,
            "pcb",
            "render",
            "--side",
            side,
            "--width",
            width,
            "--height",
            height,
            "--quality",
            "high",
            "--zoom",
            zoom,
            "--pivot",
            pivot,
            "-o",
            folder / (prefix + side + ".png"),
            board,
        ],
        check=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    args = p.parse_args()
    build(args.root, args.cli)
