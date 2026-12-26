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


def timing(report, limits, nf=8.2, tolerance=0.02):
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
        total = base + 0.1 + gate["to_800_max_ms"] + td + tr / 0.8
        end[name] = {"rise_ms": tr, "delay_ms": td, "end_example_ms": total, "vs_100ms": 100 - total}
    tail = 1.25 * 1.25 * 0.06 / 0.95
    return {
        "C173_nF": nf,
        "tolerance": tolerance,
        "gate": gate,
        "base_ms": base,
        "raw_tail_ms": tail,
        "min_PG_plus_switch_delay_to_avoid_overlap_ms": max(0, tail - gate["to_350_min_ms"]),
        "QOD_to_10_percent_ms_with_bias": 100 * 25.6 * 1.2 * 0.001 * math.log(10),
        "rise_min_corner_model_ms": fast,
        "completion": end,
        "scope": "TI TPS22997 equation 1 is for 5 V bias, tabulated up to 4700 pF. Larger values with 2.56 V bias and linear tD scaling from 1000 pF are sensitivities. PG 100 us typical. No guaranteed PCIe timing.",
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
