"""Check R173 rework against the current AUX trial. Keep one build and one BOM in the ZIP."""

import argparse
import csv
import json
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from check_a3_pcie_startup import dnp_refs, inspect_a3
from check_card_core_monitor_connectivity import read_netlist


def geometry(root, ramp=False):
    # Run under Python 3.12 with OpenCASCADE. Use the current trial STEP and Gerbers.
    import sys

    sys.path.insert(0, str(Path("build/fabrication-deps").resolve()))
    from zipfile import ZipFile

    from build_a3_r173_rework import CPL_NAME, diagram, measurement

    with ZipFile(root / ("review.zip" if ramp else "local/CAM-review.zip")) as z:
        files = {k: z.read(k) for k in z.namelist() if k.endswith(".gbr")}
        files[CPL_NAME] = z.read("Assembly/RAMP-CPL.csv" if ramp else "Assembly/C24-trial-CPL.csv")
    files["Assembly/A3-NTC-assembly.step"] = (
        root / ("step/ramp.step" if ramp else "step/trial.step")
    ).read_bytes()
    work = root / "thermal-check"
    dims, masks = measurement(files, work)
    r4 = ramp and b"TPS22997RYZR" in files[CPL_NAME]
    assert dims["STEP_unchanged_bounds"] == (294 if r4 else 292 if ramp else 289)
    assert dims["B_Mask_aperture_gap_mm"] == {"C151": 0.48, "U45": 0.645}
    if r4:
        from draw_a3_ntc_c167 import locator

        gaps, drawing = locator(root / "step/ramp.step", files)
        (work / "C167.svg").write_bytes(drawing)
        (work / "C167.json").write_text(json.dumps(gaps, indent=2) + "\n", encoding="utf8")
    (work / "geometry.json").write_text(json.dumps(dims, indent=2) + "\n", encoding="utf8")
    (work / "location.svg").write_bytes(
        diagram(dims, masks).replace(b"A3 NTC   /", b"A3 NTC RAMP   /" if ramp else b"A3 NTC AUX 330 pF   /")
    )


def validate(root, cli, python, ramp=False):
    from check_a3_ntc_inrush import timing_example
    from stage_a3_ntc_c24 import check, generate

    base = root / "local"
    r4 = ramp and b"TPS22997RYZR" in (base / "net.xml").read_bytes()
    proof = root / "thermal-check"
    proof.mkdir(exist_ok=True)

    def commands(p):
        return [
            row
            for row in p.read_bytes().splitlines()
            if not row.startswith(
                (b"G04 Created by", b"%TF.CreationDate,", b"; DRILL file ", b"; #@! TF.CreationDate,")
            )
        ]

    def positions(src):
        with (src / "positions.csv").open(encoding="utf-8-sig") as f:
            return {row["Ref"]: row for row in csv.DictReader(f)}

    report = {
        "scope": "NTC-AUX-EVAL with three 330 pF timers. Post-assembly comparison only. No measured data."
    }
    if ramp:
        report["scope"] = (
            ("NTC-RAMP-R4.10" if r4 else "NTC-RAMP-R2")
            + ". Timer comparison covers the common supervisor chain only. See power-check.json for the U46 delay."
        )
    with TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp) / "Hardware/Card"
        work.mkdir(parents=True)
        from shutil import copyfile, copytree

        copytree(base / "x61.pretty", work / "x61.pretty")
        for name in ("fp-lib-table", "sym-lib-table"):
            copyfile(base / name, work / name)
        for path in base.glob("*.kicad_*"):
            if path.suffix not in (".kicad_pro", ".kicad_pcb", ".kicad_sch", ".kicad_sym", ".kicad_dru"):
                continue
            data = path.read_bytes()
            if path.name in ("thermal_window.kicad_sch", "x61_accel.kicad_pcb"):
                assert data.count(b"RT0402BRD0757K6L") == 2 and data.count(b"57.6k 0.1%") == 1
                data = data.replace(b"RT0402BRD0757K6L", b"RT0402BRD0771K5L").replace(
                    b"57.6k 0.1%", b"71.5k 0.1%"
                )
                data = data.replace(
                    b"Default R173: 59.8 C trip / 49.8 C restart (TH1).",
                    b"R173 trial only. TH1 trip 65.6 C / restart 55.5 C.",
                )
            (work / path.name).write_bytes(data)
        board = work / "x61_accel.kicad_pcb"
        check(board, cli)
        generate(board, cli)
        report["erc"] = report["drc"] = report["parity"] = report["unconnected"] = 0
        pins = None
        populations = []
        timers = []
        for folder, change in [(base, False), (work, True)]:
            xml = (folder / "net.xml").read_bytes()
            nets, parts = read_netlist(BytesIO(xml))
            assert len(nets) == (434 if r4 else 431 if ramp else 429) and (pins is None or pins == nets)
            pins = nets
            populations.append(parts)
            audit = inspect_a3(nets, parts, dnp_refs(xml), r173_rework=change, aux_trim=True, aux_ramp=ramp)
            timers.append(timing_example(audit))
            th = audit["ntc_thermal_window"]
            report["71k5" if change else "57k6"] = {
                "MPN": parts["R173"][2],
                "temperatures": th["temperatures"],
                "fault_margin_mV": th["residual_differential_margin_mV"],
                "corners": th["corners"],
                "dynamic_allowance_to_75_C": 75 - th["temperatures"]["hot_off"]["max_C"],
            }
        if ramp:
            # R173 changes the sensor RC time, even though CT2 still dominates IO release.
            for profile, timer in zip(("57k6", "71k5"), timers, strict=True):
                ct = timer["CT2"]
                assert ct["aligned_guard_ms"] > 1.0
                report[profile]["CT2"] = ct
            assert {k for k in timers[0] if timers[0][k] != timers[1][k]} == {"CT2"}
            assert {k for k in timers[0]["CT2"] if timers[0]["CT2"][k] != timers[1]["CT2"][k]} == {
                "thermal_path_ms",
                "aligned_guard_ms",
            }
        else:
            assert timers[0] == timers[1]
        report["matched_timer"] = {k: v for k, v in timers[0].items() if k != "CT2"}
        a, b = populations
        assert a.keys() == b.keys() and [r for r in a if a[r] != b[r]] == ["R173"]
        a, b = positions(base), positions(work)
        assert len(a) == (296 if r4 else 294 if ramp else 291) and b == {
            **a,
            "R173": dict(a["R173"], Val="71.5k 0.1%"),
        }
        from io import StringIO
        from zipfile import ZipFile

        with ZipFile(root / "review.zip" if ramp else base / "CAM-review.zip") as z:
            placed = {
                r["Ref"]: r
                for r in csv.DictReader(
                    StringIO(
                        z.read("Assembly/RAMP-CPL.csv" if ramp else "Assembly/C24-trial-CPL.csv").decode(
                            "utf-8-sig"
                        )
                    )
                )
            }
        assert len(placed) == (294 if r4 else 292 if ramp else 289) and placed == {
            k: v for k, v in a.items() if k not in ("J1", "J2")
        }
        files = [p.name for p in (base / "CAM").iterdir() if p.suffix in (".drl", ".gbr")]
        assert len(files) == 17
        for name in files:
            assert commands(base / "CAM" / name) == commands(work / "CAM" / name), name
        report.update(matching_nets=len(pins), matching_positions=len(placed), matching_CAM=sorted(files))
        # The sole rework row is deliberately not an alternative pick and place list.
        (proof / "only.csv").write_text(
            "Reference,Remove,Fit,Side,PosX_mm,PosY_mm,Usage\nR173,RT0402BRD0757K6L,RT0402BRD0771K5L,bottom,128.940,-95.740,post assembly only\n",
            encoding="utf8",
        )
        assert (
            a["R173"]["Side"] == "bottom"
            and float(a["R173"]["PosX"]) == 128.94
            and float(a["R173"]["PosY"]) == -95.74
        )
        copytree(root / "step/review", Path(tmp) / "review")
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
                proof / "reworked.step",
                board,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    subprocess.run([python, Path(__file__), root, "--geometry", *(["--ramp"] if ramp else [])], check=True)
    report["physical"] = json.loads((proof / "geometry.json").read_bytes())
    (proof / "R173.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
    print("R173 verified", report["physical"]["B_Mask_aperture_gap_mm"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    ap.add_argument("--geometry", action="store_true")
    ap.add_argument("--step-python", type=Path)
    ap.add_argument("--ramp", action="store_true")
    args = ap.parse_args()
    if args.geometry:
        geometry(args.root, args.ramp)
    else:
        validate(args.root, args.cli, args.step_python, args.ramp)
