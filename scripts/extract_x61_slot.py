"""Extract the X61 input pins and return path from the published A3 board."""

import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

CARD = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip")
GND = "4 9 15 18 21 26 27 29 34 35 37 40 43 50".split()
VCC = "2 24 39 41 52".split()
RAILS = {"CORE": ["CORE_1V1", "SERDES_1V1", "RX_1V1", "TX_1V1"],
         "IO": ["IO_1V8"], "U5": ["RAW_2V5"], "U46": ["AUX_2V5", "SERDES_2V5", "RAMP_2V5"]}
FIXED = "U3.4 U4.4 U5.4 U7.3 U20.12 U20.21 U20.6 U20.11 U20.20 U33.1 R115.2 R135.2 D1.1 Q1.2 R5.2 U6.4 U9.2 U10.2 U8.5 U15.8 U16.6 U18.2".split()
SLOT = ["J1."+s for s in VCC] + "R134.1 C134.1 U7.5 Q1.1 C5.1".split()


def caps(nets):
    return {s: sorted({r for n in ns for r, p in nets[n] if r.startswith("C") and p == "1" and (r, "2") in nets["GND"]})
            for s, ns in RAILS.items()}


def extract(folder):
    import pcbnew
    from extract_a3_ntc_aux import ground_rows, solve, MODELS
    from check_card_core_monitor_connectivity import read_netlist
    from check_a3_ntc_slot import GROUND, FINGERS

    assert list(GROUND) == GND and list(FINGERS) == VCC
    with ZipFile(CARD) as f, TemporaryDirectory() as td:
        path = Path(td) / "a3.kicad_pcb"
        path.write_bytes(f.read("Hardware/Card/x61_accel.kicad_pcb"))
        path.with_suffix(".kicad_pro").write_bytes(f.read("Hardware/Card/x61_accel.kicad_pro"))
        b = pcbnew.LoadBoard(str(path))
        xml = f.read("Checks/net.xml")
        nets, _ = read_netlist(BytesIO(xml))
        balls = [r for r in ground_rows(xml) if r.startswith("U1.")]
        pads = ["J1."+p for p in GND[1:]] + FIXED + balls
        pads.extend(r+".2" for group in caps(nets).values() for r in group)
        assert len(set(pads)) == len(pads)
        for n, group in (("GND", pads), ("SLOT_3V3", SLOT)):
            missing = [s for s in group if tuple(s.split(".")) not in nets[n]]
            assert not missing, missing
        folder.mkdir(parents=True, exist_ok=True)
        for level, (area, tol) in MODELS.items():
            data = {"revision": json.loads(f.read("Checks/power-check.json"))["revision"]}
            for name, src, dst, bt in [("SLOT_3V3", "U33.3", SLOT, 0), ("GND", "J1.4", pads, tol),
                                        ("PERST_N", "J1.22", ["U7.2", "R5.1"], 0)]:
                data[name] = solve(b, path, name, src, " ".join(dst), area, bt)
            (folder / (level+".json")).write_text(json.dumps(data, allow_nan=False))
            print(level, len(pads), flush=True)


if __name__ == "__main__":
    import argparse
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("folder", type=Path)
    extract(cmd.parse_args().folder)
