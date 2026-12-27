"""Screen the local U7 supply from the P1 PCB copper, using static loads only."""

import json
import sys
from pathlib import Path

import numpy as np
import pcbnew
from a3_reset_limits import evaluate
from check_card_core_monitor_connectivity import read_netlist
from check_x61_slot import RET, Bus
from extract_a3_ntc_aux import MODELS, ground_rows, solve


def screen(root):
    path = root / "Hardware/Card/x61_accel.kicad_pcb"
    xml = path.with_name("net.xml")
    board = pcbnew.LoadBoard(str(path))
    nets, parts = read_netlist(xml)
    balls = [r for r in ground_rows(xml.read_bytes()) if r.startswith("U1.")]
    io = sorted(r + "." + p for r, p in nets["IO_1V8"] if r == "U1")
    plus = ["U7.1", "U9.5", "R6.1", "TP9.1", *io]
    minus = ["J1." + p for p in RET[1:]] + [
        "U7.2",
        "U4.4",
        "U3.4",
        "U5.4",
        "U9.2",
        "R7.2",
        "R138.2",
        "R4.2",
        *balls,
    ]
    dc = evaluate(parts, nets)
    reports = {}
    for level, (area, tol) in MODELS.items():
        g = solve(board, path, "GND", "J1.4", " ".join(minus), area, tol)
        p = solve(board, path, "IO_1V8", "L1.2", " ".join(plus), area)
        data = {
            "ground_vertices": g["vertices"],
            "supply_vertices": p["vertices"],
            "area_mm2": area,
            "boundary_tol_mm": tol,
            "io_balls": io,
            "max_residual_A": max(g["residual_A"], p["residual_A"]),
            "cases": [],
        }
        for load in (0.1, 0.2):
            iq = 0.0001
            # 300 mA core, 90 mA 2.5 V, 5 mA support, 70% efficiency, buck input 2.8 V.
            currents = np.array([0.300, load + 0.005 + iq, 0.090])
            inputs = currents * np.array([1.138, 1.8535, 2.56]) / (0.70 * 2.8)
            for rc in (0, 0.05, 0.10):
                ground = Bus(g, RET, rc)
                vec = ground.vec(
                    {
                        "U7.2": iq,
                        "U9.2": 0.005,
                        **dict(zip(("U3.4", "U4.4", "U5.4"), inputs - currents)),
                        **{q: (0.390 + load) / len(balls) for q in balls},
                    }
                )
                assert abs(vec.sum() - inputs.sum()) < 1e-10
                mV = ground.v @ vec * 1000

                def at(pin, mV=mV, ground=ground):
                    return float(mV[ground.idx[pin]])

                diff = at("U7.2") - at("U4.4")
                # Include both lower feedback resistors and the two distinct return taps.
                delta = 2.05 * (at("U4.4") - at("R7.2")) + (20.5 / 523) * (at("U4.4") - at("R138.2"))
                for focus in ["all", *io]:
                    vec = [iq, 0.005, 0, 0] + [
                        (load / len(io) if focus == "all" else load * float(q == focus)) for q in io
                    ]
                    losses = np.array(p["mOhm"]) @ vec
                    droop = losses[0] - losses[2] + diff - delta
                    data["cases"].append(
                        {
                            "io_mA": round(load * 1000),
                            "contact_mOhm": round(rc * 1000),
                            "focus": focus,
                            "u7_local_loss_mV": round(float(droop), 6),
                            "u7_gnd_host_mV": round(at("U7.2"), 6),
                            "u7_gnd_contact_mV": round(
                                max(abs(at("U7.2") - at("J1." + s)) for s in RET), 6
                            ),
                            "r4_gnd_delta_mV": round(at("R4.2") - at("U7.2"), 6),
                            "u7_max_V": round(dc["U4_PWM_V"][1] - float(droop) / 1000, 7),
                            "u7_min_V": round(dc["U4_PWM_V"][0] - float(droop) / 1000, 7),
                        }
                    )
        reports[level] = data
        print(level, len(io), data["cases"][0], min(r["u7_min_V"] for r in data["cases"]), flush=True)
    reports["max_delta_mV"] = max(
        abs(a["u7_min_V"] - b["u7_min_V"]) * 1000
        for a, b in zip(reports["coarse"]["cases"], reports["fine"]["cases"])
    )
    (root / "local.json").write_text(json.dumps(reports, indent=1, allow_nan=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    screen(Path(sys.argv[1]))
