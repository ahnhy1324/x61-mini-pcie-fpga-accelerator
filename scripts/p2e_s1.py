"""E.1h / S1 assembly. No copper, paste aperture, or mechanical edits."""

from pathlib import Path
import re

VISHAY = "https://www.vishay.com/docs/28758/tnpw_e3.pdf"
PANASONIC = "https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/AOA0000C307.pdf"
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
FIT["R6"] = ("20.5k 0.1% 25ppm", "ERA-2AEB2052X", "Panasonic Industry", PANASONIC)
for ref, val, code in [
    ("R139", "120R", "120R"),
    ("R180", "390k", "390K"),
    ("R181", "430k", "430K"),
    ("R182", "430k", "430K"),
]:
    FIT[ref] = (val + " 1%", "RC0201FR-07" + code + "L", "YAGEO", None)
RETAIN = {
    "R114": "RN73R1ETTP5832B25",
    "R164": "RG1005P-1180-B-T5",
    "R138": "RC0201FR-07523KL",
    **dict.fromkeys(("R7", "R10", "R11", "R106", "R112"), "RNCF0402TKY10K0"),
    **dict.fromkeys(("R107", "R113"), "RNCF0402TKY2K00"),
}
EXPECTED = {r: t[1] for r, t in FIT.items()} | RETAIN


def verify(parts):
    for ref, mpn in EXPECTED.items():
        v, fp, m = parts[ref]
        assert m == mpn and fp.startswith(
            "Resistor_SMD:R_" + ("0201" if m.startswith("RC0201") else "0402")
        ), ref
        if ref in FIT:
            assert v == FIT[ref][0], ref


def apply(folder):
    counts = dict.fromkeys(FIT, 0)
    for name in (
        "x61_accel.kicad_pcb",
        "power.kicad_sch",
        "power_sense_main.kicad_sch",
        "power_sense_analog.kicad_sch",
    ):
        path = Path(folder) / name
        source = path.read_bytes().decode()
        for ref, (val, code, maker, url) in FIT.items():
            start = '(property "Reference" "' + ref + '"'
            if start not in source:
                continue
            first, fields = source.split(start)
            fields, mark, rest = fields.partition('(property "Reference"')
            props = {"Value": val, "MPN": code, "Manufacturer": maker}
            if url:
                props.update({"Datasheet": url, "HeightMax(?:_mm)?": "0.40"})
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
                ("2.55899 V /", "2.55713 V /"),
                ("1.744 V UV", "1.743 V UV"),
                ("2.412 V UV", "2.409 V UV"),
            ]:
                source = source.replace(a, b)
        path.write_bytes(source.encode())
    assert set(counts.values()) == {2}, counts


def update_model(x):
    from p2e_resistance import limits, NEW

    reg, mon = limits(**NEW)
    x["PWM_V"].update(reg)
    for rail, q in mon.items():
        x["monitor_V"][rail].update(q)
    return x


def attach(files):
    for name, file in [
        ("P2E-resistors.md", "manufacturing/a3-p2e-resistors.md"),
        ("Assembly/P2E-resistors.csv", "manufacturing/p2e-resistors.csv"),
        ("Checks/S1.json", "data/p2e-resistance.json"),
    ]:
        files[name] = Path("docs", file).read_bytes()
