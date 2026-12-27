"""Reopen the published boards with normally ignored DRC checks enabled on disposable copies."""

import argparse
import csv
import json
import subprocess
from collections import Counter
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import Flash, drill_data, shape
from gerbonara import GerberFile

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {
    "A3": "a3-ntc-push-pull/A3-NTC-RAMP-R4.zip",
    "B1": "b1-cem-release-timer/B1.12-MINI-DELAY.zip",
    "M1": "x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip",
}


def connector(archive):
    def flashes(file):
        objects = GerberFile.from_string(archive.read(file).decode("ascii")).objects
        return [o for o in objects if isinstance(o, Flash)]

    def pads(face):
        return [
            o
            for o in flashes(f"CAM/x61_accel-{face}_Cu.gbr")
            if o.attrs.get(".P", ("",))[0] == "J3"
        ]

    def lands(objects):
        return Counter(tuple(round(v, 5) for v in shape(o).bounds) for o in objects)

    top, bottom = pads("F"), pads("B")
    tabs = [o for o in top if o.attrs[".P"][1] == "SH"]
    smt = [o for o in top if o.attrs[".P"][1] != "SH"]
    assert len(tabs) == 4 and len(smt) == 18
    assert lands(tabs) == lands(bottom)
    assert all(o.attrs[".N"] == ("GND",) for o in tabs + bottom)
    for face, items in (("F", top), ("B", bottom)):
        mask = flashes(f"CAM/x61_accel-{face}_Mask.gbr")
        assert lands([o for o in mask if o.attrs.get(".C") == ("J3",)]) == lands(items)
        for f in (
            f"CAM/x61_accel-{face}_Paste.gbr",
            f"Assembly/Stencil-Review/RAMP-{face}_Paste.gbr",
        ):
            paste = flashes(f)
            assert lands([o for o in paste if o.attrs.get(".C") == ("J3",)]) == (
                lands(smt) if face == "F" else Counter()
            )
            for pad in tabs:
                assert not any(shape(o).intersects(shape(pad)) for o in paste)
    plated = [h for h, p in drill_data(archive) if p]
    slots = []
    for pad in tabs:
        (slot,) = [h for h in plated if shape(pad).contains(h)]
        x0, y0, x1, y1 = slot.bounds
        assert slot.centroid.distance(shape(pad).centroid) < 0.001
        slots.append([round(x1 - x0, 4), round(y1 - y0, 4)])
    assert sorted(slots) == [[0.5, 1.8]] * 2 + [[0.5, 2.05]] * 2
    for kind, key in (("BOM", "Reference"), ("CPL", "Ref")):
        rows = csv.DictReader(
            StringIO(archive.read(f"Assembly/RAMP-{kind}.csv").decode("utf-8-sig"))
        )
        refs = Counter(row[key] for row in rows)
        assert refs["J3"] == 1 and not refs["J1"]
    return {
        "J3_top_stencil": len(smt),
        "J3_shield_stencil_both_faces": 0,
        "J3_plated_slots_mm": sorted(slots),
    }


def inspect(name, archive, cli, folder):
    archive.extractall(folder)
    (project,) = folder.rglob("*.kicad_pro")
    config = json.loads(project.read_bytes())
    settings = config["board"]["design_settings"]
    rules = settings["rule_severities"]
    extra = sorted(k for k, v in rules.items() if v == "ignore")
    assert not settings.get("drc_exclusions")
    for key in extra:
        rules[key] = "warning"
    project.write_text(json.dumps(config, indent=2), encoding="utf8")
    target = folder / "supplementary.json"
    subprocess.run(
        [
            cli,
            "pcb",
            "drc",
            "--schematic-parity",
            "--all-track-errors",
            "--format",
            "json",
            "-o",
            str(target),
            str(project.with_suffix(".kicad_pcb")),
        ],
        check=True,
        capture_output=True,
    )
    d = json.loads(target.read_bytes())
    assert not d["unconnected_items"] and not d["schematic_parity"]
    warnings = []
    for item in d["violations"]:
        assert item["severity"] == "warning", item
        (part,) = item["items"]
        warnings.append([item["type"], part["description"].split()[-1]])
    expected = [] if name == "B1" else [["missing_courtyard", "J1"]]
    if name == "A3":
        expected.append(["footprint_type_mismatch", "J3"])
    assert sorted(warnings) == sorted(expected), warnings
    return {
        "package": PROJECTS[name],
        "KiCad": d["kicad_version"],
        "enabled": extra,
        "warnings": sorted(warnings),
        "errors": 0,
        "unconnected": 0,
        "parity": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="kicad-cli")
    args = parser.parse_args()
    proof = {}
    for name, src in PROJECTS.items():
        with ZipFile(ROOT / "review" / src) as archive, TemporaryDirectory() as folder:
            proof[name] = inspect(name, archive, args.cli, Path(folder))
            if name == "A3":
                proof[name].update(connector(archive))
            print(name, proof[name]["warnings"])
    (ROOT / "docs/data/a3-b1-m1-supplementary-drc.json").write_text(
        json.dumps(proof, indent=2) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    main()
