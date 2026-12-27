"""Cross-check assembled A3 R4.10 against M1.2 and generate host inspection files."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_first_article_fit import analyze
from check_a3_x61_insertion import (
    M1,
    ROOT,
    Flash,
    GerberFile,
    examine,
    render,
    write_stations,
    write_step,
)
from gerbonara.utils import MM

FOLDER = ROOT / "review/a3-ntc-push-pull"
BASE = "A3-NTC-RAMP-R4"
CARD = FOLDER / (BASE + ".zip")


def setbacks(report, card=CARD):
    """Group flashes by reference, not traces running away from the part."""
    tip = report["datum_STEP_laminate_mm"][1]
    with ZipFile(card) as archive:
        for side, face in [("B", "bottom"), ("F", "top")]:
            rows = {r["ref"]: r for r in report["mouth"] if r["face"] == face}
            for layer in ("Cu", "Mask", "Paste"):
                film = GerberFile.from_string(
                    archive.read(f"CAM/x61_accel-{side}_{layer}.gbr").decode("ascii")
                )
                if layer in ("Mask", "Paste"):
                    candidates = [
                        (round(o.bounding_box(MM)[0][1] - tip, 6), o.attrs[".C"][0])
                        for o in film.objects
                        if isinstance(o, Flash) and o.attrs.get(".C") != ("J1",)
                    ]
                    nearest = min(candidates)
                    assert nearest == ((5.795, "R120") if side == "B" else (5.29, "Q1"))
                    report.setdefault("nearest_nonfinger_mm", {})[
                        side + "_" + layer
                    ] = nearest
                for ref, row in rows.items():
                    pads = [
                        obj
                        for obj in film.objects
                        if isinstance(obj, Flash)
                        and (obj.attrs.get(".P") or obj.attrs.get(".C") or [""])[0]
                        == ref
                    ]
                    assert len(pads) == {"U22": 14, "Q1": 3}.get(ref, 2)
                    assert all(obj.polarity_dark for obj in pads)
                    distance = min(obj.bounding_box(MM)[0][1] for obj in pads) - tip
                    row.setdefault("cam_setback_mm", {})[layer] = round(distance, 6)
            for row in rows.values():
                assert len(set(row["cam_setback_mm"].values())) == 1
                if side == "B":
                    distance = row["cam_setback_mm"]["Mask"]
                    row["mask_to_F1_mm"] = round(distance - 5.10, 6)
                    row["mask_to_example_lip_mm"] = round(distance - 5.60, 6)
                    assert row["mask_to_F1_mm"] > 0


def build(kicad_python):
    with TemporaryDirectory() as directory, ZipFile(M1) as probe:
        folder = Path(directory)
        data = folder / "fit.json"
        q = analyze(kicad_python, data, engineering_package=CARD)
        report = examine(folder, CARD, data)
        report["revision"] = "A3 NTC R4.10"
        report["probe_revision"] = json.loads(probe.read("Checks/Validation.json"))[
            "revision"
        ]
        assert report["probe_revision"] == "M1.2"
        assert q["fitted"] == report["step_models_compared"] == 294
        assert q["J3_laminate_intersection_mm3"] == 0
        assert all(
            area == 0
            for hole in q["copper_area_in_hold_downs_mm2"]
            for area in hole.values()
        )
        assert all(
            r["s0_mm"] >= (5.1 if r["face"] == "bottom" else 4.2)
            for r in report["stations"]
        )
        report["assembly"] = {
            k: v for k, v in q.items() if k not in ("parts", "outline", "silk")
        }
        report["silk"] = [
            {k: v for k, v in row.items() if k != "plot_segments"} for row in q["silk"]
        ]
        setbacks(report)
        step = folder / (BASE + "-clearance.step")
        write_step(step, report)
        assert (
            report["inspection_STEP_solids_reimported"]
            == len(report["stations"])
            == 295
        )
        (FOLDER / step.name).write_bytes(step.read_bytes())
        (FOLDER / (BASE + "-fit.svg")).write_text(
            render(report), encoding="utf-8", newline="\n"
        )
        write_stations(ROOT / "docs/manufacturing/a3-ntc-r4-clearance.csv", report)
        (ROOT / "docs/data/a3-ntc-r4-fit.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        print(
            report["revision"],
            report["probe_revision"],
            len(report["stations"]),
            "stations",
        )
        for row in report["mouth"]:
            print(row["ref"], row["inspection_body_start_mm"], row["cam_setback_mm"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-python", type=Path, required=True)
    build(parser.parse_args().kicad_python)
