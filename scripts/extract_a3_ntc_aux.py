"""Extract A3 NTC 2.5 V branch, feedback, and return impedances from the RFQ."""

import argparse
import csv
import json
import math
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
from check_a3_ntc_slot import GROUND, RFQ
from check_a3_ntc_west_dc import solve_sheet
from check_a3_pcie_startup import require_pins
from check_card_core_monitor_connectivity import read_netlist

PCB = "Hardware/Card/x61_accel.kicad_pcb"
DATA = Path("docs/data")
RAILS = {
    "RAW_2V5": ("L3.2", "C17.1 C18.1 R11.1 FB1.1 FB2.1"),
    "AUX_2V5": ("FB1.2", "C23.1 C35.1 C40.1 C73.1 C76.1 U1.F6 U1.F15 U1.P6 U1.P15"),
    "SERDES_2V5": ("FB2.2", "C24.1 C82.1 C83.1 U1.V10 U1.V11"),
}
PICKS = {"AUX_2V5": ("P15", "NT4", "R106", "R107", "7"), "SERDES_2V5": ("V11", "NT7", "R112", "R113", "8")}
FIXED = "U3.4 U4.4 U5.4 R10.2 R7.2 R12.2 R107.2 R113.2 U20.12 U20.21 U20.6 U20.11 U20.20 R138.2 C17.2 C18.2 C23.2 C35.2 C40.2 C73.2 C76.2 C24.2 C82.2 C83.2"
MODELS = {"coarse": (0.08, 0.002), "fine": (0.02, 0.001)}


def pins(s):
    return [tuple(k.split(".")) for k in s.split()]


def ground_rows(raw):
    xml = ElementTree.fromstring(raw)
    balls = [
        q.get("pin")
        for q in xml.findall('.//net[@name="GND"]/node')
        if q.get("ref") == "U1" and q.get("pinfunction") == "GND"
    ]
    assert len(balls) == len(set(balls)) == 85
    return FIXED.split() + ["U1." + s for s in sorted(balls)]


def solve(board, path, rail, src, dst, area, tol=0):
    p = solve_sheet(board, path, rail, pins(src), pins(dst), area, boundary_tol_mm=tol)
    a = p["matrix"]
    assert np.max(abs(a - a.T)) < 1e-5 and np.all(a.diagonal() > 0)
    return {
        "source": src.split(),
        "targets": dst.split(),
        "mOhm": a.round(7).tolist(),
        "vertices": p["vertices"],
        "residual_A": p["residual"],
        "area_mm2": area,
        "boundary_tol_mm": tol,
    }


def extract(label, mode):
    area, tol = MODELS[label]
    with TemporaryDirectory() as tmp, ZipFile(RFQ) as z:
        path = Path(z.extract(PCB, tmp))
        b = pcb.LoadBoard(str(path))
        raw = z.read("Checks/net.xml")
        if mode == "ground":
            ground = ground_rows(raw)
            return {
                "GND": solve(b, path, "GND", " ".join("J1." + k for k in GROUND), " ".join(ground), area, tol)
            }
        return {rail: solve(b, path, rail, src, dst, area / 2) for rail, (src, dst) in RAILS.items()}


def sense_routes(board, n):
    links = {}
    for prefix in ("KELVIN_", "SENSE_"):
        routes = [q for q in board.GetTracks() if q.GetNetname() == prefix + n]
        tracks = [q for q in routes if q.Type() != pcb.PCB_VIA_T]
        # Conservative series length bound. Include pin escape and
        # tee stubs. 3 mOhm per via covers a full 1 mm barrel.
        length = sum(q.GetLength() / 1e6 for q in tracks)
        ohm = sum(q.GetLength() / q.GetWidth() * 2.1643958e-8 / (0.95 * 24.9e-6) for q in tracks)
        vias = len(routes) - len(tracks)
        links[prefix.rstrip("_")] = {"mm": length, "vias": vias, "route_mOhm": 1000 * ohm + 3 * vias}
    return links


def verify(board, z):
    meta = {}
    for prefix in ("", "Small-Lot/"):
        raw = z.read(prefix + "Checks/net.xml")
        nets, parts = read_netlist(BytesIO(raw))
        assert len(nets) == 429
        rows = csv.DictReader(
            StringIO(z.read(prefix + "Assembly/A3-NTC-BOM-QUOTATION.csv").decode("utf-8-sig"))
        )
        bom = {r["Reference"]: r["Quote MPN"] for r in rows if not r["DNP"]}
        for ref, mpn in {
            "FB1": "BLM18SG121TN1D",
            "FB2": "BLM18SG121TN1D",
            "C17": "CL10A226MPCNUBE",
            "C18": "CL10A226MPCNUBE",
            "C23": "GRM188Z71A106KA73D",
            "C24": "GRM188Z71A106KA73D",
            "U5": "TPS62825ADMQR",
            "U20": "TPS386000RGPR",
            "R11": "RN73R1ETTP1292B25",
            "R12": "ERA2VRW3921X",
            "R106": "RNCF0402TKY10K0",
            "R112": "RNCF0402TKY10K0",
            "R107": "RN73R1ETTP1981B25",
            "R113": "RN73R1ETTP1981B25",
            **dict.fromkeys(["C35", "C40", "C73", "C76", "C82", "C83"], "GRM155R71A104KA01D"),
        }.items():
            assert bom[ref] == mpn and (not parts[ref][2] or parts[ref][2] == mpn)
        require_pins(nets, "GND", ground_rows(raw))
        require_pins(nets, "GND", " ".join("J1." + x for x in GROUND))
        require_pins(nets, "GND", "C17.2 C18.2 C23.2 C24.2 C35.2 C40.2 C73.2 C76.2 C82.2 C83.2")
        require_pins(nets, "/power/FB_U5", "C15.2 R11.2 R12.1 U5.3", exact=True)
        for n, (src, dst) in RAILS.items():
            require_pins(
                nets,
                n,
                src + " " + dst + " " + ("C15.1 TP10.1" if n == "RAW_2V5" else PICKS[n][1] + ".1"),
                exact=True,
            )
            if n == "RAW_2V5":
                continue
            ball, tie, top, bot, pin = PICKS[n]
            require_pins(nets, "KELVIN_" + n, f"{tie}.2 {top}.1", exact=True)
            require_pins(nets, "SENSE_" + n, f"U20.{pin} {top}.2 {bot}.1", exact=True)

    def xy(port):
        ref, pin = port.split(".")
        return pcb.ToMM(board.FindFootprintByReference(ref).FindPadByNumber(pin).GetPosition())

    for n, (ball, tie, top, bot, pin) in PICKS.items():
        anchor = "U1." + ball
        assert xy(anchor) == xy(tie + ".1")
        body = RAILS[n][1].split()
        load = [q for q in body if q.startswith("U1.")]
        distance = {q: {t: math.dist(xy(q), xy(t)) for t in load} for q in body if q.startswith("C")}
        links = sense_routes(board, n)
        meta[n] = {"tap": anchor, "nt": tie, "pad_distances_mm": distance, "sense": links}
    return meta


def assemble(folder):
    with TemporaryDirectory() as tmp, ZipFile(RFQ) as z:
        path = Path(z.extract(PCB, tmp))
        b = pcb.LoadBoard(str(path))
        meta = verify(b, z)
        raw = z.read("Checks/net.xml")
        for q in ground_rows(raw):
            r, pin = q.split(".")
            assert b.FindFootprintByReference(r).FindPadByNumber(pin).GetNetname() == "GND"
        meshes = {}
        change = {}
        for label in MODELS:
            data = {}
            for mode in ("ground", "positive"):
                data.update(json.loads((folder / (mode + "-" + label + ".json")).read_bytes()))
            assert data["GND"]["targets"] == ground_rows(raw)
            assert data["GND"]["source"] == ["J1." + k for k in GROUND]
            for n, (src, tgt) in RAILS.items():
                assert data[n]["source"] == src.split() and data[n]["targets"] == tgt.split()
            meshes[label] = data
        for n in meshes["fine"]:
            a, c = [np.array(meshes[k][n]["mOhm"]) for k in ("fine", "coarse")]
            change[n] = float(np.abs(a - c).max())
        return {"ports": meta, "meshes": meshes, "matrix_max_change_mOhm": change}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("mode", choices=("ground", "positive", "combine", "all"))
    args = ap.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    modes = ["ground", "positive"] if args.mode == "all" else [] if args.mode == "combine" else [args.mode]
    for mode in modes:
        for label in MODELS:
            output = args.folder / (mode + "-" + label + ".json")
            content = extract(label, mode)
            output.write_text(json.dumps(content, allow_nan=False), encoding="utf8")
            print(output, flush=True)
    if args.mode in ("combine", "all"):
        data = assemble(args.folder)
        (DATA / "a3-ntc-aux-ports.json").write_text(
            json.dumps(data, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8", newline="\n"
        )
        print(data["matrix_max_change_mOhm"])
