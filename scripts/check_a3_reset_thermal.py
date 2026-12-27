"""Verify on the P2 netlist that the thermal option requires only R173 rework."""

import csv
import json
import sys
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from check_a3_pcie_startup import A3_NETS, NTC_ONLY_NETS, check_ntc, dnp_refs, pin_names
from check_card_core_monitor_connectivity import read_netlist
from stage_a3_ntc_c24 import check, generate


def audit(root, cli, count=295, *, net_count=435):
    base = root / "Hardware/Card"
    result = {"measured": False}
    with TemporaryDirectory(dir=root) as tmp:
        candidate = Path(tmp) / "Hardware/Card"
        copytree(
            base,
            candidate,
            ignore=lambda _, names: [
                n for n in names if n.endswith((".json", ".xml", ".csv", ".ipc", ".pdf")) or n == "CAM"
            ],
        )
        for name in ("thermal_window.kicad_sch", "x61_accel.kicad_pcb"):
            path = candidate / name
            data = path.read_bytes()
            assert data.count(b"RT0402BRD0757K6L") == 2 and data.count(b"57.6k 0.1%") == 1
            data = data.replace(b"RT0402BRD0757K6L", b"RT0402BRD0771K5L").replace(
                b"57.6k 0.1%", b"71.5k 0.1%"
            )
            path.write_bytes(
                data.replace(
                    b"Default R173: 59.8 C trip / 49.8 C restart (TH1).",
                    b"R173 trial only. TH1 trip 65.6 C / restart 55.5 C.",
                )
            )
        board = candidate / "x61_accel.kicad_pcb"
        check(board, cli)
        generate(board, cli)
        for src, option in [(base, False), (candidate, True)]:
            nets, parts = read_netlist(src / "net.xml")
            positions = {
                r["Ref"]: r
                for r in csv.DictReader((src / "positions.csv").read_text(encoding="utf8").splitlines())
                if r["Ref"] not in ("J1", "J2")
            }
            for name, pins in NTC_ONLY_NETS.items():
                assert pin_names(nets[name]) == set(pins.split())
            assert ("R173", "1") in nets["VIN_PROTECTED"] and ("TH1", "2") in nets["GND"]
            th = check_ntc(
                parts, dnp_refs((src / "net.xml").read_bytes()), dict(A3_NETS), r173_rework=option
            )
            result["71k5" if option else "57k6"] = {
                "mpn": parts["R173"][2],
                "model": th,
                "dynamic_allowance_to_75_C": 75 - th["temperatures"]["hot_off"]["max_C"],
            }
            if not option:
                original, devices, placed = nets, parts, positions
        assert devices.keys() == parts.keys() and {r for r in devices if parts[r] != devices[r]} == {"R173"}
        assert nets == original and len(nets) == net_count and len(placed) == count
        assert positions == {**placed, "R173": dict(placed["R173"], Val="71.5k 0.1%")}

        def data(path):
            return [
                l
                for l in path.read_bytes().splitlines()
                if not l.startswith(
                    (b"G04 Created by", b"%TF.CreationDate,", b"; DRILL file ", b"; #@! TF.CreationDate,")
                )
            ]

        artwork = sorted(p.name for p in (base / "CAM").iterdir() if p.suffix in (".drl", ".gbr"))
        assert len(artwork) == 17
        for name in artwork:
            assert data(base / "CAM" / name) == data(candidate / "CAM" / name), name
        result.update(
            erc=0,
            drc=0,
            parity=0,
            unconnected=0,
            matching_CAM=artwork,
            matching_nets=len(nets),
            matching_positions=len(placed),
            rework=positions["R173"],
        )
        (root / "thermal.json").write_text(
            json.dumps(result, indent=1, allow_nan=False) + "\n", encoding="utf8"
        )
        print(positions["R173"], result["71k5"]["dynamic_allowance_to_75_C"])


if __name__ == "__main__":
    audit(Path(sys.argv[1]), sys.argv[2])
