"""Materialize the D.2 C25 + R139 experiment from the one released KiCad tree."""

import argparse
import re
import shutil
from pathlib import Path

PCB = "Hardware/Card/x61_accel.kicad_pcb"
SITES = {
    PCB: ("C25", "R139"),
    "Hardware/Card/filters.kicad_sch": ("C25",),
    "Hardware/Card/power.kicad_sch": ("R139",),
}
CHANGE = {
    "R139": {
        "Value": ("64.9R 1%", "100R 1%"),
        "MPN": ("RC0201FR-0764R9L", "RC0201FR-07100RL"),
        "Datasheet": (
            "https://www.digikey.com/en/resources/datasheets/yageo/rc-series-l-suffix-datasheet",
            "https://www.yageogroup.com/component-documentation/download/specsheet/RC0201FR-07100RL",
        ),
    },
    "C25": {
        "Value": ("47u 6.3V X5R", "22u 10V X5R"),
        "MPN": ("GRM188R60J476ME15D", "GRM187R61A226ME15D"),
        "Datasheet": (
            "https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf",
            "https://www.digikey.com/en/products/detail/murata-electronics/GRM187R61A226ME15D/5877406",
        ),
        "HeightMax": ("1.00", "0.80"),
        "HeightMax_mm": ("1.00", "0.80"),
    },
}


def change(name, raw):
    blocks = re.split(rb'(?=\(property\s+"Reference"\s+")', raw)
    done = []
    for i, block in enumerate(blocks):
        match = re.match(rb'\(property\s+"Reference"\s+"([CR]\d+)"', block)
        if not match or match[1].decode() not in SITES[name]:
            continue
        ref = match[1].decode()
        done.append(ref)
        for prop, (old, new) in CHANGE[ref].items():
            key = rb'(\(property\s+"' + prop.encode() + rb'"\s+")' + re.escape(old.encode()) + rb'"'
            block, n = re.subn(key, lambda m, new=new: m[1] + new.encode() + b'"', block)
            if n != 1:
                raise ValueError(f"Check {name} {ref} {prop}")
        blocks[i] = block
    if sorted(done) != sorted(SITES[name]):
        raise ValueError("Check population " + name)
    result = b"".join(blocks)
    if name != PCB:
        note = b"PCB HARDWARE REVIEW - NOT FOR FABRICATION"
        if result.count(note) != 1:
            raise ValueError("Unexpected sheet issue")
        result = result.replace(note, b"D.2 CORE TRIAL - NOT FOR FABRICATION")
        if name.endswith("/power.kicad_sch"):
            if result.count(b"1.12349 V nominal") != 1:
                raise ValueError("Check feedback text")
            result = result.replace(b"1.12349 V nominal", b"1.12560 V nominal")
    return result


def materialize(source, dest):
    if dest.exists() or dest.resolve().is_relative_to(source.resolve()):
        raise ValueError("Use a new sibling folder")
    if b'(rev "A3 R4.10-P2D Artwork D.2' not in (source / PCB).read_bytes():
        raise ValueError("Expected P2D")
    updates = {k: change(k, (source / k).read_bytes()) for k in SITES}
    for tree in ("Hardware/Card", "review/3d"):
        shutil.copytree(source / tree, dest / tree)
    for k, raw in updates.items():
        (dest / k).write_bytes(raw)
    (dest / "CORE-TRIAL.txt").write_text(
        "D.2 bench only. C25 22u and R139 100R. All other sites as X7R. Do not release for production.\n",
        encoding="utf8",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    materialize(args.source, args.destination)
