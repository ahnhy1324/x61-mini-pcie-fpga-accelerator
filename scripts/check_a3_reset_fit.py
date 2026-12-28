"""Compare the P2 card with M1.2 using the actual P2 STEP, KiCad and CAM."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_first_article_fit import analyze
from check_a3_r4_fit import CARD, FOLDER, setbacks
from check_a3_x61_fit import rows
from check_a3_x61_insertion import M1, ROOT, examine, render, write_stations, write_step

P2 = FOLDER / "A3-NTC-RAMP-R4-P2.zip"


def retained_envelopes(card=P2, prefix='P2'):
    with ZipFile(CARD) as ref, ZipFile(card) as new:
        prior = rows(ref.read("Assembly/RAMP-CPL.csv"), "Ref")
        fresh = rows(new.read(f"Assembly/{prefix}-CPL.csv"), "Ref")
        old_bom = rows(ref.read("Assembly/RAMP-BOM.csv"), "Reference")
        parts = rows(new.read(f"Assembly/{prefix}-BOM.csv"), "Reference")
        dims = json.loads(ref.read("Checks/step-check.json"))["parts"]
        same = {r: d for r, d in dims.items() if "max_body_mm" in d}
        assert len(same) == 6
        assert parts["C24"]["MPN"] == "GRM188Z71A106KA73D"
        del same["C24"]  # Use the rotated GRM188 maximum body from the fitted P2B BOM.
        assert parts["C144"]["MPN"] == "GRM1555C1H101FA01D"
        assert old_bom["C144"]["MPN"] == "GRM1555C1H221FA01D"
        assert prior["C144"] == dict(fresh["C144"], Val=prior["C144"]["Val"])
        # Same GRM1555C1H 0402 case drawing and unchanged centre/rotation.
        # GRM0335C1H in both populations. Preserve the 0201 maximum envelope.
        assert old_bom["C172"]["MPN"] == "GRM0335C1H101GA01D"
        assert parts["C172"]["MPN"] == "GRM0335C1H221GA01D"
        assert prior["C172"] == dict(fresh["C172"], Val=prior["C172"]["Val"])
        for ref in same.keys() - {"C144", "C172"}:
            assert old_bom[ref]["MPN"] == parts[ref]["MPN"]
            assert prior[ref] == fresh[ref]
        return same


def build(kicad_python, *, d2=False, e1=False):
    prefix = "P2E" if e1 else "P2D" if d2 else "P2"
    path = P2.with_name(f"A3-NTC-RAMP-R4-{prefix}.zip")
    family = "a3-p2e" if e1 else "a3-p2d" if d2 else "a3-reset-p2"
    count = 300 if e1 else 296 if d2 else 295
    if d2 or e1:
        with ZipFile(path) as z:
            cam=json.loads(z.read("Checks/CAM.json"))
            assert cam["artwork"] == ("E.1" if e1 else "D.2")
            if e1:
                assert cam["layout_revision"]=="E.1f"
    with TemporaryDirectory() as directory, ZipFile(M1) as probe:
        folder = Path(directory)
        data = folder / "native.json"
        q = analyze(kicad_python, data, engineering_package=path)
        report = examine(folder, path, data, unchanged_maxima=retained_envelopes(path, prefix))
        report["revision"] = "A3 R4.10-P2E · E.1f" if e1 else "A3 R4.10-P2D · D.2" if d2 else "A3 R4.10-P2C"
        report["probe_revision"] = json.loads(probe.read("Checks/Validation.json"))["revision"]
        assert report["probe_revision"] == "M1.2"
        assert q["fitted"] == report["step_models_compared"] == count
        assert q["J3_laminate_intersection_mm3"] == 0
        assert all(x == 0 for hole in q["copper_area_in_hold_downs_mm2"] for x in hole.values())
        assert all(r["s0_mm"] >= (5.6 if r["face"] == "bottom" else 4.2) for r in report["stations"])
        report["assembly"] = {k: v for k, v in q.items() if k not in ("parts", "outline", "silk")}
        report["silk"] = [{k: v for k, v in row.items() if k != "plot_segments"} for row in q["silk"]]
        assert min(r["ink_margin_to_circle_mm"] for r in report["silk"]) > 0.15
        setbacks(report, path)
        step = folder / "P2-clearance.step"
        write_step(step, report)
        assert report["inspection_STEP_solids_reimported"] == len(report["stations"]) == count + 1
        (FOLDER / (path.stem + "-clearance.step")).write_bytes(step.read_bytes())
        (FOLDER / (path.stem + "-fit.svg")).write_text(render(report), encoding="utf8", newline="\n")
        write_stations(ROOT / f"docs/manufacturing/{family}-clearance.csv", report)
        (ROOT / f"docs/data/{family}-fit.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        print(report["mounts"], report["silk"], report["nearest_nonfinger_mm"])
        print([r for r in report["stations"] if r["ref"] in ["J3", "U7", "U1", "R4", "R5", "R183"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-python", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--d2", action="store_true")
    mode.add_argument("--e1", action="store_true")
    args = parser.parse_args()
    build(args.kicad_python, d2=args.d2, e1=args.e1)
