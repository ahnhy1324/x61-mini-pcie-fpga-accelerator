"""Create a separate P2C X6S trial project from the unpacked P2C set. Python 3.10+."""

import argparse
import re
import shutil
from pathlib import Path

ORIGINAL = "GRM188Z71A106KA73D"
SMALL = "GRM188C81A106KA73D"
LARGE = "GRM188C80J226ME01D"
PARTS = {"C8": SMALL, "C9": LARGE, "C17": SMALL, "C18": LARGE}
VALUE = {SMALL: "10u 10V X6S", LARGE: "22u 6V3 X6S"}
CARD = "Hardware/Card/x61_accel.kicad_pcb"
POWER = "Hardware/Card/power.kicad_sch"


def population(raw):
    # Keep original whitespace, UUIDs, library symbols, pad stacks and fills.
    blocks = re.split(rb'(?=\(property\s+"Reference"\s+")', raw)
    found = []
    for i, block in enumerate(blocks):
        m = re.match(rb'\(property\s+"Reference"\s+"(C[0-9]+)"', block)
        if not m or m[1].decode() not in PARTS:
            continue
        ref = m[1].decode()
        found.append(ref)
        for key, old, new in [
            ("Value", "10u 10V X7R", VALUE[PARTS[ref]]),
            ("MPN", ORIGINAL, PARTS[ref]),
            ("Datasheet", ORIGINAL[:-1] + "-01A.pdf", PARTS[ref][:-1] + "-01A.pdf"),
        ]:
            pattern = (
                rb'(\(property\s+"' + key.encode() + rb'"\s+"[^"]*?)' + re.escape(old.encode()) + rb'"'
            )
            block, n = re.subn(pattern, lambda m, new=new: m[1] + new.encode() + b'"', block)
            if n != 1:
                raise ValueError(f"{ref} {key}: expected the original R4.10-P2C data")
        blocks[i] = block
    if sorted(found) != sorted(PARTS):
        raise ValueError("Expected exactly four P2C sites")
    return b"".join(blocks)


def make_project(source, dest):
    source, dest = source.resolve(), dest.resolve()
    if dest.exists() or dest.is_relative_to(source):
        raise ValueError("Specify a new folder outside the extracted package")
    if b"R4.10-P2C" not in (source / "Hardware/Card/x61_accel.kicad_sch").read_bytes():
        raise ValueError("Use the original P2C package")
    trial = {name: population((source / name).read_bytes()) for name in (CARD, POWER)}
    for tree in ("Hardware/Card", "review/3d"):
        shutil.copytree(source / tree, dest / tree)
    for name, raw in trial.items():
        (dest / name).write_bytes(raw)
    print("P2C X6S trial, fabrication on hold", dest / "Hardware/Card/x61_accel.kicad_pro")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    make_project(Path(__file__).resolve().parents[2], parser.parse_args().destination)
