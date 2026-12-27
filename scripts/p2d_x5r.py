"""Materialize the trial from one extracted P2D CAD tree. Standard library, Python 3.10+."""

import argparse
import re
import shutil
from pathlib import Path

BOARD = "Hardware/Card/x61_accel.kicad_pcb"
SHEETS = {"power": "C7 C8 C9 C11 C16 C17 C18", "filters": "C23 C24", "power_sense_analog": "C147"}
SITES = {"Hardware/Card/" + file + ".kicad_sch": set(refs.split()) for file, refs in SHEETS.items()}
SMALL = "GRM188R61A475KAAJD"
MEDIUM = "GRM188R60J106ME84D"
LARGE = "GRM187R61A226ME15D"
TIMER = "GRM1555C1H821FA01D"
PARTS = {
    **dict.fromkeys("C7 C11 C16 C17 C23 C24".split(), MEDIUM),
    "C8": SMALL,
    "C9": LARGE,
    "C18": LARGE,
    "C147": TIMER,
}
SITES[BOARD] = set(PARTS)
SPECS = {
    SMALL: ("4.7u 10V X5R", "0.95"),
    MEDIUM: ("10u 6V3 X5R", "0.95"),
    LARGE: ("22u 10V X5R", "0.80"),
    TIMER: ("820p 50V C0G 1%", "0.55"),
}
DOCS = "https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/"
BEFORE = ("10u 10V X7R", "GRM188Z71A106KA73D", "1.0", DOCS + "GRM188Z71A106KA73-01A.pdf")
CT2 = (
    "1n 50V C0G 2%",
    "GRM1555C1H102GA01D",
    "0.55",
    "https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H102GA01D/4380474",
)


def population(name, raw):
    """Only replace exact property values on the original, fully identified symbols."""
    blocks = re.split(rb'(?=\(property\s+"Reference"\s+")', raw)
    found = []
    for i, block in enumerate(blocks):
        m = re.match(rb'\(property\s+"Reference"\s+"(C[0-9]+)"', block)
        if not m or m[1].decode() not in SITES[name]:
            continue
        ref = m[1].decode()
        found.append(ref)
        part = PARTS[ref]
        val, height = SPECS[part]
        old = CT2 if ref == "C147" else BEFORE
        url = (
            DOCS + part[:-1] + "-01A.pdf"
            if part != LARGE
            else "https://www.digikey.com/en/products/detail/murata-electronics/GRM187R61A226ME15D/5877406"
        )
        fields = ("Value", "MPN", "HeightMax_mm" if name == BOARD else "HeightMax", "Datasheet")
        if len(re.findall(rb'\(property\s+"HeightMax(?:_mm)?"', block)) != 1:
            raise ValueError(f"Resolve {ref} height in the P2D base before substitution")
        for key, before, after in zip(fields, old, (val, part, height, url), strict=True):
            pattern = rb'(\(property\s+"' + key.encode() + rb'"\s+")' + re.escape(before.encode()) + rb'"'
            block, n = re.subn(pattern, lambda m, after=after: m[1] + after.encode() + b'"', block)
            if n != 1:
                raise ValueError(f"{name} {ref} {key} differs from P2D")
        blocks[i] = block
    if sorted(found) != sorted(SITES[name]):
        raise ValueError("Check references in " + name)
    result = b"".join(blocks)
    if name != BOARD:
        note = b"PCB HARDWARE REVIEW - NOT FOR FABRICATION"
        if result.count(note) != 1:
            raise ValueError("Check the original sheet title")
        result = result.replace(note, b"P2D-X5R TRIAL - NOT FOR FABRICATION")
    return result


def make_project(source, dest):
    source, dest = source.resolve(), dest.resolve()
    if dest.exists() or dest.is_relative_to(source):
        raise ValueError("Use a new directory outside the package")
    if b'(rev "R4.10-P2D")' not in (source / "Hardware/Card/x61_accel.kicad_sch").read_bytes():
        raise ValueError("Expected P2D")
    trial = {name: population(name, (source / name).read_bytes()) for name in SITES}
    dest.mkdir(parents=True, exist_ok=False)
    for tree in ("Hardware/Card", "review/3d"):
        shutil.copytree(source / tree, dest / tree)
    for name, raw in trial.items():
        (dest / name).write_bytes(raw)
    (dest / "P2D-X5R-TRIAL.txt").write_text(
        "Bench trial only. R173 = 57.6k. Use P2D-X5R-BOM.csv and P2D-X5R-CPL.csv together. Fabrication on hold.\n",
        encoding="utf8",
    )
    print("P2D X5R trial", dest / "Hardware/Card/x61_accel.kicad_pro")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    make_project(Path(__file__).resolve().parents[2], parser.parse_args().destination)
