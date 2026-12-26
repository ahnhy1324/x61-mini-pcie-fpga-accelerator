"""Package the current AUX trial, superseding the C24-only comparison. Do not replace the RFQ."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_slot import RFQ
from render_a3_ntc_aux_trim import OUTPUT, plot
from render_a3_ntc_c24 import DEST, draw

SOURCE = "Hardware/Card/"
TARGET = RFQ.parent / "A3-NTC-AUX-ENGINEERING.zip"


def models(root, cli, python, trim=False):
    step = root / "step"
    src = root / "local"
    with ZipFile(RFQ) as z:
        for k in z.namelist():
            if k.startswith("review/3d/vendor/"):
                z.extract(k, step)
        (step / "old.step").write_bytes(z.read("Assembly/A3-NTC-assembly.step"))
    local = step / SOURCE
    local.mkdir(exist_ok=True, parents=True)
    for ext in ("kicad_pcb", "kicad_pro"):
        fn = src / ("x61_accel." + ext)
        shutil.copyfile(fn, local / fn.name)
    board = local / "x61_accel.kicad_pcb"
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
            step / "trial.step",
            board,
        ],
        check=True,
    )
    subprocess.run(
        [python, "scripts/check_a3_ntc_c24_step.py", step, *(["--trim"] if trim else [])], check=True
    )
    subprocess.run(
        [
            cli,
            "pcb",
            "render",
            "--side",
            "bottom",
            "--width",
            "1400",
            "--height",
            "920",
            "--quality",
            "high",
            "--pivot",
            "0.04,-1.11,0",
            "--zoom",
            "4.1",
            "-o",
            step / "c24.png",
            board,
        ],
        check=True,
    )


def compare_artwork(out, *, reflow=False):
    from collections import Counter

    from check_a3_ntc_cam_connectivity import Flash, GerberFile, shape

    def lands(raw):
        plot = GerberFile.from_string(raw.decode("ascii"))
        return sorted(
            (q.x, q.y, round(shape(q).area, 7))
            for q in plot.objects
            if isinstance(q, Flash)
            and isinstance(q.attrs, dict)
            and q.attrs.get(".P", q.attrs.get(".C", [""]))[0] == "U1"
        )

    def profile(raw):
        return [
            s
            for s in raw.decode("ascii").splitlines()
            if not s.startswith(("%TF.CreationDate", "%TF.ProjectId", "G04 Created"))
        ]

    def signals(raw):
        return Counter(
            (q.attrs.get(".P"), str(q.attrs), tuple(round(v, 6) for pt in q.bounding_box() for v in pt))
            for q in GerberFile.from_string(raw.decode("ascii")).objects
            if isinstance(q.attrs, dict)
            and q.attrs.get(".N", ("",))[0].startswith(("/HOST_", "/FPGA_", "/REFCLK", "/CLK_AC_"))
        )

    checks = {}
    with ZipFile(RFQ) as old:
        for suffix in ("F_Cu", "F_Mask", "F_Paste", "Edge_Cuts", "B_Cu", *[f"In{i}_Cu" for i in range(1, 7)]):
            k = "CAM/x61_accel-" + suffix + ".gbr"
            before, after = old.read(k), out[k]
            if suffix == "Edge_Cuts":
                assert profile(before) == profile(after)
                checks["profile_centerline_unchanged"] = True
            if suffix.startswith("F_"):
                actual = lands(after)
                assert len(actual) == 381 and actual == lands(before)
                checks["U1_" + suffix + "_matched_centers_areas"] = len(actual)
            if suffix.endswith("_Cu"):
                current = signals(after)
                expected = signals(before)
                if reflow and suffix == "F_Cu":
                    # The board comparison includes both sides of each coupling capacitor.
                    # Replace exactly eight old flashes in the reference, then match the entire counter.
                    for ref, x in zip(("C1", "C2", "C3", "C4"), (109.4, 110.65, 115.4, 116.65), strict=True):
                        for pin in ("1", "2"):
                            sign = 1 if (ref in ("C1", "C2")) == (pin == "1") else -1

                            def bounds(offset, width, height, x=x, sign=sign):
                                y = -110.60 + sign * offset
                                return tuple(
                                    round(v, 6)
                                    for v in (x - width / 2, y - height / 2, x + width / 2, y + height / 2)
                                )

                            (old_key,) = [k for k in expected if k[0] == (ref, pin)]
                            assert expected[old_key] == 1 and old_key[2] == bounds(0.48, 0.62, 0.56)
                            del expected[old_key]
                            expected[(old_key[0], old_key[1], bounds(0.45, 0.58, 0.45))] += 1
                    checks["reflowed_signal_flashes_C1_C4"] = 8
                assert current == expected, suffix
                checks["signal_primitives_" + suffix] = sum(current.values())
    assert checks["signal_primitives_F_Cu"] > 0 and checks["signal_primitives_B_Cu"] > 0
    out["Checks/C24-artwork.json"] = (json.dumps(checks, indent=2) + "\n").encode()


def dfm(root, files):
    import csv
    from io import StringIO

    import pcbnew as pcb
    from build_a3_ntc_signal_drills import proximity
    from check_a3_drill_envelope import digest, measure
    from check_a3_ntc_aux_vias import verify
    from check_a3_ntc_process import csv_text, via_bores_in_lands

    files["Checks/A3-NTC-process-review.json"] = json.dumps(
        {"type_vii_sites": json.loads(files["Checks/cam-check.json"])["type_vii"]}
    ).encode()
    with ZipFile(root / "process.zip", "w", compression=8) as z:
        for k, v in files.items():
            if k.startswith("CAM/") or k in (
                "Hardware/Card/x61_accel.kicad_pcb",
                "Checks/A3-NTC-process-review.json",
            ):
                z.writestr(k, v)
    board = pcb.LoadBoard(str(root / "local/x61_accel.kicad_pcb"))
    table = root / "vias.csv"
    via, ol = via_bores_in_lands(board)
    _, _, _, _, _, _, count = measure(
        board, digest(files["Hardware/Card/x61_accel.kicad_pcb"]), root / "process.zip", all_via_output=table
    )
    assert count == 662
    records = list(csv.DictReader(StringIO(table.read_text(encoding="utf-8-sig"))))
    evidence, added = proximity(files, records, ol)
    assert len(records) == len(via) == 656
    coords = {
        (float(r["CAD X mm"]), float(r["CAD Y mm"]))
        for r in csv.DictReader(StringIO(files["CAM/A3-via-in-pad.csv"].decode()))
    }
    assert set(ol) | set(added) == coords and len(added) == 18
    minimum = min(float(r["ring + 32um"]) for r in records)
    gap = min(float(r["gap + 32um"]) for r in records)
    print("Min ring, gap", minimum, gap, flush=True)
    assert minimum - 0.020 >= 0.0762 and gap >= 0.1524
    verify(root, files, records)
    files["Checks/C24-trial-via-process.csv"] = table.read_bytes()
    files["Checks/C24-trial-mask.csv"] = csv_text(evidence)


def package(root, cli=Path("kicad-cli")):
    from render_a3_ntc_aux_vias import ART
    from render_a3_ntc_aux_vias import draw as draw_vias

    draw_vias(root, cli)
    src = root / "local"
    step = root / "step"
    draw(src / "CAM-review.zip")
    plot(src / "CAM-review.zip")
    pic = RFQ.parent / "A3-NTC-C24-bottom.png"
    shutil.copyfile(step / "c24.png", pic)
    out = {}
    with ZipFile(RFQ) as orig, ZipFile(src / "CAM-review.zip") as z:
        meter = "Checks/check_a3_ntc_inrush_capture.py"
        original_meter = orig.read(meter)
        assert original_meter == Path("scripts/check_a3_ntc_inrush_capture.py").read_bytes()
        assert original_meter.count(b"1.123, 2.574,") == 1
        out[meter] = original_meter.replace(b"1.123, 2.574,", b"1.123494, 2.558989,").replace(
            b"B1.11 / A3 NTC cold-start", b"B1.11 / NTC-AUX-EVAL cold-start"
        )
        out["Checks/AUX-inrush-capture.csv"] = orig.read("Checks/A3-NTC-inrush-capture.csv")
        for key in orig.namelist():
            if key.startswith(SOURCE) and not key.endswith("/"):
                out[key] = (src / key[len(SOURCE) :]).read_bytes()
            if key.startswith("review/3d/vendor/"):
                out[key] = orig.read(key)
        for key in z.namelist():
            out[key] = z.read(key)
    for k in ("erc.json", "drc.json", "net.xml"):
        assert out["Checks/" + k] == (src / k).read_bytes()
    assert (src / "x61_accel.kicad_pcb").read_bytes() == (step / SOURCE / "x61_accel.kicad_pcb").read_bytes()
    assert sum(k.endswith(".kicad_sch") for k in out) == 18
    assert all(b"NTC-AUX-EVAL" in v for k, v in out.items() if k.endswith(".kicad_sch"))
    assert sum(k.startswith("CAM/") and k.endswith(".gbr") for k in out) == 15
    assert sum(k.endswith(".drl") for k in out) == 2
    for path, member in (
        (step / "trial.step", "Assembly/C24-trial.step"),
        (step / "step-check.json", "Checks/step-check.json"),
        (src / "cam-check.json", "Checks/cam-check.json"),
        (src / "trial-input.json", "Checks/trial-input.json"),
        (src / "trial-mesh.json", "Checks/trial-mesh.json"),
        (Path("docs/data/a3-ntc-aux-pdn.json"), "Checks/a3-ntc-aux-pdn.json"),
        (Path("docs/data/a3-ntc-aux-trim.json"), "Checks/a3-ntc-aux-trim.json"),
        (Path("docs/data/a3-ntc-aux-bias.json"), "Checks/a3-ntc-aux-bias.json"),
        (Path("docs/manufacturing/a3-ntc-aux-pdn.md"), "docs/manufacturing/a3-ntc-aux-pdn.md"),
        (src / "A3-NTC-C24-trial.pdf", "Drawings/C24-trial.pdf"),
        (DEST, "Drawings/" + DEST.name),
        (pic, "Drawings/" + pic.name),
        (OUTPUT, "Drawings/" + OUTPUT.name),
        (ART, "Drawings/" + ART.name),
    ):
        out[member] = path.read_bytes()
    stats = json.loads(out["Checks/cam-check.json"])
    assert stats["opens"] == stats["shorts"] == 0 and stats["ipc_contacts"] == 1990 and stats["smt"] == 289
    assert not any(a["apertures_under_0p66_at_80um"] for a in stats["stencil"].values())
    assert all(
        not json.loads(out["Checks/drc.json"])[k]
        for k in ("violations", "unconnected_items", "schematic_parity")
    )
    assert not any(q["violations"] for q in json.loads(out["Checks/erc.json"])["sheets"])
    compare_artwork(out)
    dfm(root, out)
    out = {
        k.replace("C24-trial", "AUX-trial").replace("C24-artwork", "AUX-artwork"): v for k, v in out.items()
    }
    assert json.loads(out["Checks/step-check.json"])["total"] == 289
    assert json.loads(out["Checks/a3-ntc-aux-trim.json"])["revision"] == "NTC-AUX-EVAL"
    thermal = root / "thermal-check"
    evidence = json.loads((thermal / "R173.json").read_bytes())
    assert evidence["matched_timer"] == json.loads(out["Checks/a3-ntc-aux-trim.json"])["startup"]["timer"]
    assert evidence["matching_positions"] == 289 and len(evidence["matching_CAM"]) == 17
    assert (thermal / "original.step").read_bytes() == out["Assembly/AUX-trial.step"]
    out["Checks/AUX-R173.json"] = (thermal / "R173.json").read_bytes()
    out["Rework/R173-location.svg"] = (thermal / "location.svg").read_bytes()
    out["Rework/R173-only.csv"] = (thermal / "only.csv").read_bytes()
    with ZipFile(RFQ) as orig:
        for name in (
            "A3-NTC-thermal-temperatures.csv",
            "A3-NTC-thermal-inhibit-waveform.csv",
            "check_a3_thermal_captures.py",
        ):
            out["Checks/" + name] = orig.read("Checks/" + name)
    out["README.txt"] = b"""A3 NTC AUX ENGINEERING EVALUATION ONLY / NOT RELEASED FOR FABRICATION
R12 RNCF0402TKW3K09. C140/C143/C146 all 330 pF. C147 unchanged.
Via revision 2. See Checks/a3-ntc-aux-vias.json and Checks/AUX-via-changes.csv.
Fit R173 at 57.6k. Rework/ is an optional post-assembly study only. Check thermal margin first.
Use ntc_57k6 for baseline captures, ntc_71k5 only after the single-part rework.
Base assembly only. Do not mix with the A3 NTC RFQ, the small-lot option or timing trials.
Unpack the whole archive before opening Hardware/Card/x61_accel.kicad_pro in KiCad 9.
Use Drawings/AUX-trial.pdf sheets 2, 5, 6, 14 and 15. See Checks/a3-ntc-aux-trim.json.
FB1 and FB2 use the same 1608 mechanical envelope as FB3. Buy S121 for FB1 and FB2.
The legacy C24-only circuit is comparison data only. Do not use its BOM.
CAM contains native artwork and the physical IPC-D-356 test netlist. Raw paste includes DNP.
Assembly/Stencil-Review excludes R1, R2 and C166. Review openings before tooling.
The Type VII register includes 18 preventive sites. No process coupon is released here.
Checks/logical.ipc has the via mask codes reconstructed from the board. Use CAM for test.
Checks/AUX-inrush-capture.csv is an empty template for check_a3_ntc_inrush_capture.py.
Its thresholds use the base CORE and trimmed AUX targets for edge identification.
The 0.50 A bench limit and dynamic rail requirements remain open. No order authorization.
See docs/manufacturing/a3-ntc-aux-pdn.md for analysis. Repository links require the source tree.
"""
    with ZipFile(root / TARGET.name, "w", compression=8) as z:
        for k, v in sorted(out.items()):
            z.writestr(k, v)
    with ZipFile(root / TARGET.name) as z:
        assert z.testzip() is None and all(z.read(k) == v for k, v in out.items())
    shutil.copyfile(root / TARGET.name, TARGET)
    print(TARGET, len(out), TARGET.stat().st_size)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    ap.add_argument("--step-python", type=Path)
    args = ap.parse_args()
    if args.step_python:
        from check_a3_ntc_aux_rework import validate

        models(args.root, args.cli, args.step_python, trim=True)
        validate(args.root, args.cli, args.step_python)
    package(args.root, args.cli)
