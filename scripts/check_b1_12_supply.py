"""B1.12 Mini-only supply and reset comparison using extracted card and B1.12 copper."""

import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
from check_a3_ntc_aux_trim import DIV, LOADS, settings
from check_a3_ntc_slot import (
    B1_COPPER,
    B1_SHUNT,
    EFF,
    FINGERS,
    MESHES,
    OTHER_V,
    OVERHEAD,
    contact_stress,
    ground_budget,
    network,
    solve_sheet,
)
from stage_b1_12 import TIMER_NATIVE

RAMP = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-EVAL.zip")
LOCAL = [0.002, 0.002, 0.001, 0.001]  # R12, U6 neighborhood, U3, additional allowance at U23


def extract(folder):
    path = (folder / TIMER_NATIVE).with_suffix(".kicad_pcb")
    b = pcb.LoadBoard(str(path))
    targets = [("JM1", n) for n in FINGERS] + [("R12", "1"), ("U6", "4"), ("U3", "5"), ("U23", "5")]
    inp = b.FindFootprintByReference("R7").FindPadByNumber("1").GetNetname()
    meshes = {}
    for area in MESHES:
        front = solve_sheet(b, path, inp, [("JP1", "2")], [("R7", "1")], area, **B1_COPPER)
        # Open-circuit observations are two extra ports with zero imposed load.
        taps = [("R28", "1"), ("TP9", "1")]
        card = solve_sheet(b, path, "M_3V3", [("R7", "2")], targets + taps, area, **B1_COPPER)
        meshes[str(area)] = {
            "JP1_to_R7_mOhm": float(front["matrix"][0, 0]),
            "R7_to_JM1_mOhm": card["matrix"][:-2, :-2].tolist(),
            "sense_mOhm": {
                ".".join(k): card["matrix"][i, :-2].tolist() for i, k in enumerate(taps, len(targets))
            },
            "max_residual_A": max(front["residual"], card["residual"]),
        }
    returns = {str(step): ground_budget(b, step) for step in (0.25, 0.2)}
    return {
        "targets": targets,
        "local_ports_A": LOCAL,
        "meshes": meshes,
        "ground": returns,
        "metal": B1_COPPER,
        "shunt_ohm": B1_SHUNT,
        "ground_budget_mOhm": max(p["allowance_mOhm"] for r in returns.values() for p in r.values()),
    }


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1]).resolve()
    (folder / "mesh.json").write_text(json.dumps(extract(folder), indent=2))


def windows(power, r4=False):
    key = "R4" if r4 else "R2"
    # ADI LTC2962 +/-ADJ and LTC6994-1 DIVCODE 5 over -40..85 C.
    e = 0.001 + 25e-6 * 65
    thick = 0.01 + 100e-6 * 65
    trip, codes, delay = [], [], []
    for s in (-1, 1):
        rt = 5230 * (1 + s * e)
        trip.append((0.5 + s * 0.0025) * (1 + rt / (1000 * (1 - s * e))) + s * 15e-9 * rt)
        hi, lo = 100000 * (1 - s * thick), 52300 * (1 + s * thick)
        codes.append((lo + s * hi * lo * 10e-9 / 2.25) / (hi + lo))
        delay.append(32.768 * 165 / 50 * (1 + s * e) * (1 + s * 0.03))
    assert 0.34375 - 0.015 < codes[0] < codes[1] < 0.34375 + 0.015
    assert trip[0] > 3.003
    # Linear sensitivity for C12, 5% initial and 30 ppm/K, U6 12..24 ms at 1500 pF.
    c = 0.05 + 30e-6 * 65
    first = [12 * (1 - c), 24 * (1 + c)]
    ready = [a + b for a, b in zip(first, delay)]
    r2 = power["timing"]["completion"]["very_slow"]["end_example_ms"]
    assert (r4 or 94 < r2 < 95) and ready[0] > r2
    sweeps = {}
    for rate in (None, 10, 3, 2):
        times = [t + (1000 * (v - 3.003) / rate if rate else 0) for t, v in zip(ready, trip)]
        sweeps["aligned" if not rate else str(rate)] = {
            "ready_ms": times,
            f"earliest_minus_{key}_ms": times[0] - r2,
            "latest_to_200ms": 200 - times[-1],
            "latest_to_200ms_less_20ms_training": 180 - times[-1],
        }
    return {
        "U6_V": trip,
        "U6_ms": first,
        "DIV_fraction": codes,
        "U23_delay_ms": delay,
        f"{key}_ms": r2,
        "from_3p003V_by_ramp_mV_per_ms": sweeps,
        "U23_start_typ_ms": 500 * 3.3e-3,
        "invalid_if_IN_high_at_end_of_startup": True,
        "both_Pi_inputs_assumed_high": True,
    }


def compare(rig, *, candidate=None, capacitors=None):
    if candidate:
        report, copper = candidate
        assert report["revision"] == "NTC-RAMP-R4.10"
    else:
        with ZipFile(RAMP) as z:
            copper = json.loads(z.read("Checks/trial-input.json"))
            report = json.loads(z.read("Checks/power-check.json"))
        assert report["revision"] == "NTC-RAMP-R2"
    time = windows(report, candidate is not None)
    _, builds, _ = settings(348000 if candidate else 316000, 332000)
    volts = builds["base"]["output_V"]
    v = volts["AUX"]
    split = report["split"]
    rise = split["rise_screen_ms" if candidate else "rise_typical_interpolated_ms"]
    assert abs(v - report["limits"]["U5"]["maximum_dc"]) < 1e-8
    banks = split["banks_uF"]
    bulk = sum(sum(x.values()) for n, x in banks.items() if n != "RAW_2V5")
    assert abs(bulk - 25.6) < 1e-8
    rows = {}
    for area in MESHES:
        solve, *_ = network(copper, rig, area, FINGERS, np.full(5, 0.075), True)
        mesh = rig["meshes"][str(area)]
        # Same 1 A unit injections and solver tolerance as solve_sheet. Check convergence below.
        assert mesh["max_residual_A"] < 1e-5
        source = 3.3165

        def demand(eff, core=0.300, slew=0.5, overlap=False, *, solve=solve, source=source, mesh=mesh):
            extra = bulk * 1.2 * 0.8 * v * 0.001 / (slew * rise)
            if overlap:
                extra += 20 * 1.2 * 0.95 * v * 0.001 / 0.75
            aux = LOADS.sum() + 2 * DIV + 0.00027 + extra
            watts = np.zeros(7)
            watts[:4] = OVERHEAD / 4
            watts[:3] += np.array([volts["CORE"] * core, volts["IO"] * 0.1, v * aux]) / eff
            pt = solve(watts, source)
            path = B1_SHUNT + 0.001 * (mesh["JP1_to_R7_mOhm"] + rig["ground_budget_mOhm"])
            ref = source - OTHER_V - path * pt["total_A"]
            current = [pt["J1_A"][k] for k in FINGERS] + LOCAL
            sensed = {pin: ref - 0.001 * np.dot(a, current) for pin, a in mesh["sense_mOhm"].items()}
            return {
                "total_mA": pt["total_A"] * 1000,
                "peak_pin_mA": pt["peak_pin_A"] * 1000,
                "U33_V": pt["U33_IN_V"],
                "U5_in_V": pt["U5_IN_V"],
                "NT8_V": pt["NT8_V"],
                "R28_V": sensed["R28.1"],
                "TP9_V": sensed["TP9.1"],
                "R28_margin_mV": 1000 * (sensed["R28.1"] - time["U6_V"][1]),
            }

        row = rows[str(area)] = {
            "fast_75": demand(EFF),
            "fast_70": demand(0.70),
            "overlap_75": demand(EFF, overlap=True),
            "fast_70_core_240mA": demand(0.70, 0.240),
            "three_quarters_70": demand(0.70, slew=0.75),
        }
        for what, low, high in [("efficiency", 0.60, 0.90), ("slew_ratio_at_70", 0.3, 1.5)]:
            for _ in range(32):
                mid = (low + high) / 2
                q = demand(mid) if what == "efficiency" else demand(0.70, slew=mid)
                if q["total_mA"] > 500:
                    low = mid
                else:
                    high = mid
            row[what] = high
        row["required_rise_ms_at_70"] = rise * row["slew_ratio_at_70"]
        if candidate:
            assert row["fast_75"]["total_mA"] < row["fast_70"]["total_mA"] < 500
            if capacitors:
                row["C173_trials"] = {}
                for mpn, d in capacitors.items():
                    fast = d["rise_min_corner_model_ms"] / 2
                    row["C173_trials"][mpn] = {
                        "fast_ms": fast,
                        "fast_70_mA": demand(0.70, slew=fast / rise)["total_mA"],
                        "fast_70_core310_mA": demand(0.70, 0.310, slew=fast / rise)["total_mA"],
                    }
            row["overlap_70"] = demand(0.70, overlap=True)
            row["fast_70_core_310mA"] = demand(0.70, 0.310)
            assert row["overlap_70"]["total_mA"] > 500
        else:
            assert row["fast_75"]["total_mA"] < 500 < row["fast_70"]["total_mA"]
        assert row["fast_75"]["R28_margin_mV"] > 0 and row["fast_70_core_240mA"]["total_mA"] < 500
    assert abs(rows["0.08"]["fast_75"]["total_mA"] - rows["0.02"]["fast_75"]["total_mA"]) < 0.1
    return {
        "timing": time,
        "faulted_contact_example": contact_stress(copper, rig),
        "per_mesh_mm2": rows,
        "conditions": {
            "JP1_V": source,
            "mating_mOhm": 75,
            "other_drop_V": OTHER_V,
            "local_mA": sum(LOCAL) * 1000,
            ("rise_screen_ms" if candidate else "rise_typical_ms"): rise,
            "bulk_uF": bulk,
            "C_max_scale": 1.2,
            "fast_scale": 0.5,
            "steady_state_local_budget_before_bulk_charging": True,
        },
    }
