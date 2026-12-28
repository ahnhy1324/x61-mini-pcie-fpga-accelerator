"""E.1h / S2 assembly. No copper, paste aperture, or mechanical edits."""

from pathlib import Path
import re

VISHAY = "https://www.vishay.com/docs/28758/tnpw_e3.pdf"
SLEW = dict(slew_nf=8.2, slew_tol=0.02)
FILTER = {
    "FB1": ("MPZ1608Y600BTD25", "MPZ1608Y600BTD25", "TDK",
            "https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608Y600BTD25"),
    "C173": ("8.2n 50V C0G 2%", "GRM1555C1H822GE01D", "Murata",
             "https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H822GE01D/16033819"),
}
FIT = {}
for refs, val, code in [
    ("R9", "8.66k", "8K66"),
    ("R12", "3.09k", "3K09"),
    ("R100", "47k", "47K0"),
    ("R101", "14k", "14K0"),
    ("R102", "1.13k", "1K13"),
    ("R103 R108 R109", "1k", "1K00"),
    ("R105 R111", "2.15k", "2K15"),
    ("R115", "10k", "10K0"),
]:
    for ref in refs.split():
        FIT[ref] = (val + " 0.1% 25ppm", "TNPW0402" + code + "BEED", "Vishay Dale", VISHAY)
for ref in ("R104", "R110"):
    FIT[ref] = ("2.40k 0.1% 10ppm", "TNPW04022K40BYEP", "Vishay Dale", VISHAY)
FIT["R6"] = ("20k 0.1% 10ppm", "TNPW040220K0BYEP", "Vishay Dale", VISHAY)
for ref in ("R7", "R106", "R112"):
    FIT[ref] = ("10k 0.1% 10ppm", "TNPW040210K0BYEP", "Vishay Dale", VISHAY)
for ref, val, code in [
    ("R139", "120R", "120R"),
    ("R180", "309k", "309K"),
    ("R138", "226k", "226K"),
]:
    FIT[ref] = (val + " 1%", "RC0201FR-07" + code + "L", "YAGEO", None)
RETAIN = {
    "R114": "RN73R1ETTP5832B25",
    "R164": "RG1005P-1180-B-T5",
    "R181": "RC0201FR-07332KL",
    "R182": "RC0201FR-07332KL",
    **dict.fromkeys(("R10", "R11"), "RNCF0402TKY10K0"),
    **dict.fromkeys(("R107", "R113"), "RNCF0402TKY2K00"),
}
EXPECTED = {r: t[1] for r, t in FIT.items()} | RETAIN


# R181/R182 return to the original D.2 value. Include them in incremental edits from S1.
ASSEMBLY = FIT | FILTER | {
    r: ("332k 1%", RETAIN[r], "YAGEO", None) for r in ("R181", "R182")
}


def verify(parts):
    for r, (v, m, _, _) in ASSEMBLY.items():
        assert parts[r][::2] == (v, m), r
    assert parts["FB2"][2] == "MPZ1608S121ATDH5"
    for ref, mpn in EXPECTED.items():
        v, fp, m = parts[ref]
        assert m == mpn and fp.startswith(
            "Resistor_SMD:R_" + ("0201" if m.startswith("RC0201") else "0402")
        ), ref
        if ref in FIT:
            assert v == FIT[ref][0], ref


def apply(folder):
    counts = dict.fromkeys(ASSEMBLY, 0)
    folder = Path(folder)
    for path in [folder / "x61_accel.kicad_pcb", *sorted(folder.glob("*.kicad_sch"))]:
        name = path.name
        source, count = re.subn(r'\(date "\d{4}-\d{2}-\d{2}"\)', '(date "2026-12-29")', path.read_bytes().decode())
        if not count and name == "thermal_window.kicad_sch":
            source, count = re.subn(r'\(rev "R4.10-P2E"\)', '(date "2026-12-29") (rev "R4.10-P2E")', source)
        assert count == 1, name
        if name.endswith(".kicad_sch"):
            source = source.replace("Artwork E.1h - switched slot", "Artwork E.1h / S2 - switched slot")
        else:
            source = source.replace('(comment 1 "HARDWARE REVIEW', '(comment 1 "S2 HARDWARE REVIEW')
        for ref, (val, code, maker, url) in ASSEMBLY.items():
            start = '(property "Reference" "' + ref + '"'
            if start not in source:
                continue
            first, fields = source.split(start)
            fields, mark, rest = fields.partition('(property "Reference"')
            props = {"Value": val, "MPN": code, "Manufacturer": maker}
            if url:
                props["Datasheet"] = url
                if url == VISHAY:
                    props["HeightMax(?:_mm)?"] = "0.40"
            for key, val in props.items():
                fields, n = re.subn(
                    r'(\(property "' + key + r'" ")[^"]*"', lambda m: m[1] + val + '"', fields
                )
                assert n == 1, (ref, key, n)
            source = first + start + fields + mark + rest
            counts[ref] += 1
        if name.endswith(".kicad_sch"):
            for a, b in [
                ("1.12349 V nominal", "1.12680 V nominal"),
                ("2.55899 V /", "2.56117 V /"),
                ("2.55713 V /", "2.56117 V /"),
                ("1.854 V nominal", "1.853 V nominal"),
                ("2.409 V UV", "2.412 V UV"),
                ("C173 sets slew (50 V C0G).", "C173 sets slew (8.2 nF)."),
                ("1.744 V UV", "1.743 V UV"),
            ]:
                source = source.replace(a, b)
        path.write_bytes(source.encode())
    assert set(counts.values()) == {2}, counts


def update_model(x):
    from p2e_resistance import limits, S2

    reg, mon = limits(**S2)
    x["PWM_V"].update(reg)
    for rail, q in mon.items():
        x["monitor_V"][rail].update(q)
    return x


def attach(files):
    for name, file in [
        ("P2E-resistors.md", "manufacturing/a3-p2e-resistors.md"),
        ("Assembly/P2E-resistors.csv", "manufacturing/p2e-resistors.csv"),
        ("Checks/S2.json", "data/p2e-resistance.json"),
        ("Checks/S2-load.json", "data/p2e-s2-checks.json"),
    ]:
        files[name] = Path("docs", file).read_bytes()
