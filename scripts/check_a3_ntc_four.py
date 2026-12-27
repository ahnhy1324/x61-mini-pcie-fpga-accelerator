"""Matched four-capacitor experiment on a populated R4.10, never a release BOM."""

import io
import json
import math
from copy import deepcopy
from itertools import product

import numpy as np

from a3_config_transfer import BLOCKS, EBR_BYTES, FULL_BYTES, MIN_COMPRESSED, RESERVE_MS, START_MS
from check_a3_ntc_aux_trim import RAILS, pulse
from check_a3_ntc_r4 import phase_current
from check_a3_ntc_r4_capture import TRIAL_JP1_V
from check_a3_ntc_rt import rt_range
from check_a3_ntc_window import PARTS, fit
from check_card_core_monitor_connectivity import read_netlist

BULK = "GRM155R60J106ME15D"
SLEW = "GRM1555C1H682GE01D"
CHANGES = {
    "C144": PARTS["C144"],
    "C147": ("power_sense_analog", "GRM1555C1H102GA01D", "1n 50V C0G 2%", "4380474",
             "GRM1555C1H821GA01D", "820p 50V C0G 2%", "2544258"),
    "C173": (*PARTS["C173"][:4], SLEW, "6.8n 50V C0G 2%", "16033407"),
    "C24": ("filters", "GRM155R60J156ME15D", "15u 6.3V X5R", "GRM155R60J156ME15-01A",
            BULK, "10u 6.3V X5R", "GRM155R60J106ME15-01A"),
}


def timing(power, precharge, budget):
    base = next(t for t in precharge["trials"] if t["selected"])
    timer = power["startup"]["timer"]["CT2"]
    early, late = timer["charge_ms"]
    u44 = timer["thermal_path_ms"]
    assert math.isclose(early, 1000 * .9782 * 1.18 / 365)
    assert math.isclose(late, 1000 * 1.0218 * 1.299 / 235)
    # Sensitivity only. Initial CT voltage and leakage have opposite worst signs
    # for premature release and for the late-start case.
    guard = {str(pf): pf * .9782 * (1.18 - .1) / 375 - u44 - .080 for pf in (750, 820, 1000)}
    assert guard["750"] < 0 < guard["820"]
    assert base["slow_tail_ms"] < early * .82
    assert math.isclose(power["startup"]["timer"]["TP35_IO_EN_ms"] -
                        power["startup"]["timer"]["NT8_cross_ms"], late + .5)
    rt = rt_range(220)[1] - rt_range(100)[1]
    extra = (820 * 1.0218 + 10) * 1.299 / 225 - late * .82 + .410
    phases = power["B1_12"]["C173_trials"]
    times = {}
    for name, part, pct, stress in [
        ("default", None, 1, 0),
        ("100p_8n2", PARTS["C173"][4], 1, 0),
        ("four_8n2", PARTS["C173"][4], .82, 0),
        ("four", SLEW, .82, 0),
        ("four_late", SLEW, .82, extra),
    ]:
        def end(t):
            return t["completion"]["delay_x2"]["end_example_ms"]
        save = {"C144": rt if part else 0, "C147": late * (1 - pct),
                "C173": end(power["timing"]) - end(phases[part]) if part else 0}
        tp1 = base["program_ms"] - sum(save.values()) + stress
        fixed = tp1 + 33 + START_MS + RESERVE_MS
        rows = []
        for r in budget["rows"]:
            rate = r["slow_MHz"] * 500  # 4 bits per clock, bytes per millisecond
            finish = fixed + FULL_BYTES / rate
            limit = max(0, math.ceil((100 - fixed) * rate) - 1)
            assert math.isclose(r["payload_ms"] * rate, FULL_BYTES)
            assert fixed + limit / rate < 100 <= fixed + (limit + 1) / rate
            rows.append({"MHz": r["MHz"], "finish_ms": finish, "read40_ns": r["read40_ns"],
                         "max_bytes": limit, "read100_ns": r["read100_ns"]})
        times[name] = {"rows": rows, "TP1_ms": tp1, "saving_ms": save, "stress_ms": stress}
    return {"cases": times, "CT2_ms": [early * .82, late * .82], "U44_ms": u44,
            "aligned_guard_ms": early * .82 - u44, "early_stress_guard_ms": guard,
            "reserve_ms": RESERVE_MS, "initial_ms": START_MS, "bytes": FULL_BYTES,
            "optimistic_floor_bytes": MIN_COMPRESSED + BLOCKS * EBR_BYTES,
            "scope": "Serial planning model only. CT2 fixed delay unchanged. No measured image, capture edge, startup bound, or reset qualification."}


def unchanged_bulk(files, rig, power, precharge):
    """Retain the fitted 15 uF. Include the full B1.12 voltage interval."""
    rows = {}
    sources = dict(zip(("low", "high"), TRIAL_JP1_V), top=3.3835)
    for key, ct in [("10", None), ("8.2", PARTS["C173"][4]), ("6.8", SLEW)]:
        result = phase_current(files, rig, power, ct=ct, jp1=sources, limit_A=.4955)
        assert result["banks_uF"]["U46"] == 25.6
        for name in ("B1.12", *sources):
            case = result["cases"][name]
            meshes = case["meshes"].values()
            rise_us = max(m["U46"]["rise_10_90_min_us"] for m in meshes)
            peak = max(row["total_mA"] for m in meshes for row in m.values())
            if key == "6.8" and name == "B1.12":
                assert all(m["U46"]["JP1_at_500mA_V"] is None for m in meshes)
            rows.setdefault(key, {})[name] = {
                "JP1_V": case["V"],
                "U46_mA": max(m["U46"]["total_mA"] for m in meshes),
                "upper_mA": (max(peak, precharge) * 10 + 20) / 9.95,
                "min_U46_us_at_495p5mA": math.ceil(rise_us),
                "bank_limit_uF": 25.6 * 1.2 * result["rise_ms"]["U46"] * 1000 / rise_us,
            }
    assert rows["6.8"]["top"]["U46_mA"] > 500
    assert rows["10"]["B1.12"]["upper_mA"] < 500 < rows["8.2"]["B1.12"]["upper_mA"]
    return rows


def current(files, rig, power, precharge):
    jp1 = dict(zip(("low", "high"), TRIAL_JP1_V))
    report = phase_current(files, rig, power, ct=SLEW, jp1=jp1, c24_uF=10, limit_A=.4955)
    assert math.isclose(report["banks_uF"]["U46"], 20.6)
    slow = phase_current(files, rig, power, ct=PARTS["C173"][4], jp1=jp1, c24_uF=10)
    report["C173_8n2_low_mA"] = max(m["U46"]["total_mA"] for m in slow["cases"]["low"]["meshes"].values())
    low = report["cases"]["low"]["meshes"].values()
    report["low_minimum_us"] = {k: math.ceil(max(m[k]["rise_10_90_min_us"] for m in low))
                                for k in report["minimum_us"]}
    report["precharge_mA"] = next(r["stacked_mA"] for r in precharge["trials"] if r["selected"])
    for name, case in report["cases"].items():
        meshes = case["meshes"].values()
        peak = max(m["U46"]["total_mA"] for m in meshes)
        case["U46_mA"] = peak
        if name.startswith("X61"):
            continue
        peak = max(report["precharge_mA"], max(row["total_mA"] for m in meshes for row in m.values()))
        case["peak_mA"] = peak
        case["upper_mA"] = (peak * 10 + 20) / 9.95
        case["coarse_mA"] = (peak * 10 + 50) / 9.90
    for name in jp1:
        case = report["cases"][name]
        assert case["upper_mA"] < 500 <= case["coarse_mA"]
        for m in case["meshes"].values():
            assert m["U46"]["with_U5_charge_mA"] > 500
            assert all(row["hold_mV"] > 0 for row in m.values())
    assert report["cases"]["B1.12"]["upper_mA"] > 500
    report["C24_15uF"] = unchanged_bulk(files, rig, power, report["precharge_mA"])
    report["limit_A"] = .4955
    return report


def transient(files, power):
    """Asymmetric banks, two separate beads, the existing load and tap models."""
    mesh = json.loads(files["Checks/trial-mesh.json"])["fine"]
    dc = power["trial_dc"]["fine"]
    spec = power["capacitors"]["candidates"][BULK]
    assert math.isclose(spec["screen_uF"], (spec["typical_min_uF"] - .5) * .80 * .95)
    assert spec["screen_uF"] < 3 < spec["typical_min_uF"]
    samples = {}
    total = 0
    for scale, output in ((.5, 0), (1, 0), (1, 7)):
        m = deepcopy(mesh)
        for rail in ("GND", "RAW_2V5", *RAILS):
            mat = np.array(mesh[rail]["mOhm"])
            if rail == "RAW_2V5":
                mat[3:,3:] += output - 7
            m[rail]["mOhm"] = (mat * scale).tolist()
        def bank(caps):
            return product(caps, (15, 65), (180, 390), (.004, .025))
        for left, right, edge in product(bank([4,5,9]), bank([2.35,spec["screen_uF"],3,5,9]), (.1,.5)):
            q = pulse(m, *zip(left,right), edge=edge)
            key = str(right[0])
            samples[key] = np.maximum(samples.get(key, q), q)
            total += 1
    results = {}
    for bulk, worst in samples.items():
        results[bulk] = {}
        for i, rail in enumerate(RAILS):
            d = dc[rail]
            results[bulk][rail] = {
                "peak_mV": worst[i,0], "trough_mV": worst[i,1], "sense_mV": worst[i,2],
                "high_margin_mV": d["upper_headroom_mV"] - worst[i,0] - 2,
                "sense_margin_mV": d["floor_over_fall_mV"] - worst[i,2] - 2,
                "release_margin_mV": d["dc"]["65"]["release_margin_mV"] - 2,
            }
    return {"cases": total, "C24": spec, "results": results,
            "scope": "Sensitivity only. Keep C23 >=4 uF and C24 >=3 uF measured at bias. No regulator loop, ESL or hardware qualification."}


def evaluate(root, files, power, rig, precharge, budget, cli):
    from check_a3_ntc_r4_capture import FOUR_INPUT_US, FOUR_RISE_US, MIN_RISE_US
    from check_a3_ntc_window import locator

    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    assert parts["R173"][0] == "57.6k 0.1%" and "NoPaste" in parts["C166"][1]
    assert parts["C166"][2] == SLEW and parts["C167"][2] == CHANGES["C147"][4]
    assert {("U44","4"), ("U20","16"), ("U4","1"), ("TP35","1")} <= nets["INPUT_OK"]
    plan = timing(power, precharge, budget)
    assert math.floor(plan["CT2_ms"][0] * 1000) == FOUR_INPUT_US
    amps = current(files, rig, power, precharge)
    assert amps["low_minimum_us"]["U46"] == FOUR_RISE_US
    assert all(amps["low_minimum_us"][k] <= MIN_RISE_US[k] for k in ("IO", "CORE", "U5"))
    cad, swap = fit(root, files, cli, CHANGES)
    pads, svg = locator(files, four=True)
    pdn = transient(files, power)
    return {
        "status": "HOLD. B1.12 only. No change to the default BOM. C24 screening estimate below 3 uF.",
        "cad": cad, "pads": pads, "timing": plan, "current": amps, "pdn": pdn,
    }, swap, svg
