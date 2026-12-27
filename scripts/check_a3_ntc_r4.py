"""Screen actual R4 divider and B1.12 contact network. The ramp model is an extrapolation."""

import itertools
import json
import math
from pathlib import Path

from check_b1_12_supply import compare


def gate_limits(io):
    rt, ct = 0.023, 0.02195
    rows = []
    low = 0
    sinks = []
    # Separate the decisions at 350 mV and 800 mV. No claimed switching threshold in between.
    for a, b, c, e, s, pg, on, rpd in itertools.product(
        (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (-1, 1), (250000, 500000, 700000, math.inf)
    ):
        v = io["maximum_dc"] + 0.008 if s == 1 else io["minimum_dc"] - 0.008
        pull = 10000 * (1 + rt * a)
        series = 33000 * (1 + rt * b)
        shunt = 68000 * (1 + rt * c)
        cap = 6.8e-9 * (1 + ct * e)
        r = 1 / (1 / (pull + series) + 1 / shunt + 1 / rpd)
        off_r = 1 / (1 / series + 1 / shunt + 1 / rpd)
        high = r * ((v + pg * 1e-7 * pull) / (pull + series) + on * 1e-6)
        off = off_r * (0.4 / series + on * 1e-6)
        assert 0 < off < 0.35 and 0.8 < high
        earliest = 1e3 * r * cap * math.log((high - off) / (high - 0.35))
        latest = 1e3 * r * cap * math.log(high / (high - 0.8))
        fall = 1e3 * off_r * cap * math.log((high - off) / (0.35 - off))
        rows.append((off, high, earliest, latest, fall))
        sinks.append(1000 * (v / pull + high / series))
        low = max(low, 1 / (((v - 0.8 + pg * 1e-7 * pull) / (pull + series) + on * 1e-6) / 0.8 - 1 / shunt))
    assert max(sinks) < 1
    return {
        "cases": len(rows),
        "max_off_V": max(x[0] for x in rows),
        "min_on_V": min(x[1] for x in rows),
        "min_Rpd_for_VIH_ohm": low,
        "peak_PG_sink_mA": max(sinks),
        "to_350_min_ms": min(x[2] for x in rows),
        "to_800_max_ms": max(x[3] for x in rows),
        "to_off_max_ms": max(x[4] for x in rows),
        "scope": "VOL 0.4 V, PG leakage +/-0.1 uA, ON allowance +/-1 uA. Smart pull-down 250/500/700 kohm or open. No specified minimum. Valid PG and bias required.",
    }


def timing(report, limits, nf, tolerance):
    gate = gate_limits(limits["regulators_V"]["IO"])
    raw = report["limits"]["U5"]

    # TI equation (1) is for VBIAS=5 V. The model does not bound actual slew at VIN=VBIAS.
    def rise(v, ct):
        return ((0.1302 * v + 0.0063) * ct + 27.797 * v + 30.54) / 1000

    margin = tolerance + 30e-6 * 65
    lo, hi = 1 - margin, 1 + margin
    fast = rise(raw["minimum_dc"] - 0.008, nf * 1000 * lo)
    typ = rise(raw["nominal"], nf * 1000)
    slow = rise(raw["maximum_dc"] + 0.008, nf * 1000 * hi)
    base = report["startup"]["timer"]["plus_full_33ms_ms"][-1]
    end = {}
    for name, tr, td in [
        ("typ_example", typ, 0.365 * nf),
        ("very_slow", 2 * slow, 0.404 * nf * hi),
        ("delay_x2", 2 * slow, 2 * 0.404 * nf * hi),
    ]:
        # Fig 7-1: tD ends at 10%, tR describes 10-90%. Extrapolate only 90-100%.
        total = base + 0.1 + gate["to_800_max_ms"] + td + tr * 0.9 / 0.8
        end[name] = {"rise_ms": tr, "delay_ms": td, "end_example_ms": total, "vs_100ms": 100 - total}
    tail = 1.25 * 1.25 * 0.06 / 0.95
    return {
        "C173_nF": nf,
        "tolerance": tolerance,
        "gate": gate,
        "base_ms": base,
        "raw_tail_ms": tail,
        "min_PG_plus_delay_to_first_output_motion_ms": max(0, tail - gate["to_350_min_ms"]),
        "QOD_to_10_percent_ms_with_bias": 100 * 25.6 * 1.2 * 0.001 * math.log(10),
        "rise_min_corner_model_ms": fast,
        "completion": end,
        "scope": "TI TPS22997 equation 1 is for 5 V bias, tabulated up to 4700 pF. Larger values with 2.56 V bias and linear tD scaling from 1000 pF are sensitivities. PG 100 us typical. tD ends at 10%, cannot exclude earlier overlap. No guaranteed PCIe timing.",
    }


def rig_check(report, copper, limits):
    data = json.loads(Path("docs/data/b1-12-mini-delay.json").read_bytes())
    assert data["drc"] == data["erc"] == data["parity"] == data["unconnected"] == 0
    trials = {
        mpn: timing(report, limits, nf, tol)
        for mpn, nf, tol in [
            ("GRM1555C1H682GE01D", 6.8, 0.02),
            ("GRM1555C1H822GE01D", 8.2, 0.02),
            ("GRM1555C1H103JE01D", 10, 0.05),
        ]
    }
    bench = compare(data["mesh"], candidate=(report, copper), capacitors=trials)
    bench["C173_trials"] = trials
    fine = bench["per_mesh_mm2"]["0.02"]
    original = data["comparison"]["per_mesh_mm2"]["0.02"]["fast_70"]["total_mA"]
    assert fine["fast_70"]["total_mA"] < 500 < original
    bench["previous_fast_70_mA"] = original
    bench["minimum_TP10_us"] = math.ceil(
        max(row["required_rise_ms_at_70"] for row in bench["per_mesh_mm2"].values()) * 1000
    )
    print("B1.12", fine["fast_70"], bench["minimum_TP10_us"], flush=True)
    return bench


def phase_current(files, rig, power):
    """Non-overlapping linear ramps after VIN. Deliberately separate a release test from a hold test."""
    import io

    import numpy as np
    from check_a3_ntc_aux_trim import DIV, LOADS, settings
    from check_a3_ntc_inrush import RAILS, cap_uF
    from check_a3_ntc_slot import FINGERS, MAIN, MESHES, OVERHEAD, SENSE_ERROR, network
    from check_card_core_monitor_connectivity import read_netlist

    copper = json.loads(files["Checks/trial-input.json"])
    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    slot, builds, _ = settings(348000, 332000)
    threshold = slot["base"]["limits"]["threshold_V"]
    v = builds["base"]["output_V"]
    groups = {
        "IO": RAILS["IO"],
        "CORE": RAILS["CORE"],
        "U5": ["RAW_2V5"],
        "U46": ["AUX_2V5", "SERDES_2V5", "RAMP_2V5"],
    }
    banks = {
        name: round(
            sum(
                cap_uF(parts[r][0])
                for n in ns
                for r, p in nets[n]
                if r.startswith("C") and (r, "2") in nets["GND"]
            ),
            5,
        )
        for name, ns in groups.items()
    }
    assert banks == {"IO": 62.6, "CORE": 182.4, "U5": 20, "U46": 25.6}
    rise = power["timing"]["rise_min_corner_model_ms"] / 2
    aux = LOADS.sum() + 2 * DIV + 0.00027
    times = {"IO": 0.75, "CORE": 0.75, "U5": 0.75, "U46": rise, "steady": None}

    def watts(stage, duration):
        currents = np.array(
            [
                0.0 if stage == "IO" else 0.31,
                0.1,
                aux if stage in ("U46", "steady") else 0.00027 if stage == "U5" else 0.0,
            ]
        )
        volts = np.array([v["CORE"], v["IO"], v["AUX"]])
        if duration is not None:
            i = {"CORE": 0, "IO": 1, "U5": 2, "U46": 2}[stage]
            currents[i] += (
                (0.8 if stage == "U46" else 0.95) * volts[i] * banks[stage] * 1.2 * 0.001 / duration
            )
        w = np.zeros(7)
        w[:4] = OVERHEAD / 4
        w[:3] += volts * currents / 0.70
        return w

    cases = {}
    for name, source, contact, extra in [
        ("B1.12", 3.3165, 0.075, 0),
        ("X61_three", 3.003, 0.05, 0),
        ("X61_stress", 3.003, 0.10, 0.10),
    ]:
        bench = name == "B1.12"
        case = cases[name] = {"V": source, "contact_ohm": contact, "extra_path_ohm": extra, "meshes": {}}
        for area in MESHES:
            solve = network(copper, rig, area, FINGERS if bench else MAIN, np.full(5, contact), bench)[0]
            row = case["meshes"][str(area)] = {}
            for key, tr in times.items():
                q = solve(watts(key, tr), source, extra)
                row[key] = {
                    "total_mA": q["total_A"] * 1000,
                    "pin_mA": q["peak_pin_A"] * 1000,
                    "NT8_V": q["NT8_V"],
                    "U5_in_V": q["U5_IN_V"],
                    "release_mV": 1000 * (q["NT8_V"] - threshold["maximum_release"] - SENSE_ERROR),
                    "hold_mV": 1000 * (q["NT8_V"] - threshold["maximum_fall"] - SENSE_ERROR),
                }
            if bench:
                expected = power["B1_12"]["per_mesh_mm2"][str(area)]["fast_70_core_310mA"]["total_mA"]
                assert abs(row["U46"]["total_mA"] - expected) < 1e-7
                for key in groups:
                    lo, hi = 0.05, 4
                    for _ in range(40):
                        mid = (lo + hi) / 2
                        if solve(watts(key, mid), source, extra)["total_A"] >= 0.5:
                            lo = mid
                        else:
                            hi = mid
                    row[key]["rise_10_90_min_us"] = hi * 1000 * (1 if key == "U46" else 0.8 / 0.95)
    bounds = {
        k: math.ceil(max(t[k]["rise_10_90_min_us"] for t in cases["B1.12"]["meshes"].values()))
        for k in groups
    }
    return {
        "banks_uF": banks,
        "rise_ms": times,
        "minimum_us": bounds,
        "cases": cases,
        "scope": "310 mA CORE, 100 mA IO, 70% efficiency, 120% bank capacitance. 0-95% buck and 10-90% U46. After VIN only. No simultaneous charging, input surge or transient load. X61 paths hypothetical.",
    }
