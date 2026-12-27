"""Solve DC copper loss for the 5 DUT feeds using actual footprints and via walls."""

import json

import numpy as np
import pcbnew as pcb
from check_a3_ntc_slot import B1_COPPER, MESHES, solve_sheet
from stage_b1_14 import RAILS, TIMER_NATIVE


def loads(root):
    path = (root / TIMER_NATIVE).with_suffix(".kicad_pcb")
    board = pcb.LoadBoard(str(path))
    data = {}
    cases = (
        ("JP1", "2", "JM1", "2 24 39 41 52", 0.50),
        ("JP1", "3", "JM1", "6 28 48", 0.375),
        ("JP2", "2", "JC1", "A9 A10 B8", 3),
        ("JP2", "3", "JC1", "A2 A3 B1 B2 B3", 2.1),
        ("JP2", "4", "JC1", "B10", 0.375),
    )
    for i, (source, pin, slot, pins, amps) in enumerate(cases):
        rail = RAILS[i]
        sh = "R" + str(7 + i)
        inp = board.FindFootprintByReference(sh).FindPadByNumber("1").GetNetname()
        taps = [(slot, k) for k in pins.split()]
        data[rail] = {"A": amps, "pins": [p[1] for p in taps], "cases": {}}
        for area in MESHES:
            a = solve_sheet(
                board,
                path,
                inp,
                [(source, pin)],
                [(sh, "1"), ("TP" + str(8 + i * 2), "1")],
                area,
                **B1_COPPER,
            )
            z = solve_sheet(
                board, path, rail, [(sh, "2")], taps + [("TP" + str(9 + i * 2), "1")], area, **B1_COPPER
            )
            mat = z["matrix"][:-1, :-1]
            one = np.ones(len(taps))
            v = np.linalg.solve(mat, one)
            req = float(1 / v.sum())
            equal = mat @ (one / len(taps))
            front = float(a["matrix"][0, 0])
            total = front + req
            result = {
                "source_mohm": front,
                "slot_common_mohm": req,
                "source_to_slot_mohm": total,
                "common_mV": amps * total,
                "common_mW": amps**2 * total,
                "equal_A_mV": (amps * (front + equal)).tolist(),
                "pickup_mohm": [
                    float(front - a["matrix"][1, 0]),
                    float(np.max(np.abs(z["matrix"][-1, :-1]))),
                ],
                "max_residual_A": max(a["residual"], z["residual"]),
            }
            data[rail]["cases"][str(area)] = result
            print(rail, area, round(total, 3), result["pickup_mohm"], flush=True)
    (root / "loss.json").write_text(json.dumps(data, indent=2), encoding="utf8")
    return data
