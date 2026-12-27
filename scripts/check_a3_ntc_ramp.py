"""Calculate RC guards, staged charge and hot copper margins from the staged RAMP netlist."""

import argparse
import copy
import json
import math
from pathlib import Path

import numpy as np
from check_a3_ntc_aux_trim import (
    RAILS,
    layout_trial,
    operating_points,
    pulse,
    read,
    settings,
    split_charge,
    startup,
    sweep,
)
from check_card_core_monitor_connectivity import read_netlist


def caps(parts):
    """Use typical SimSurfing minima under bias with explicit design allowances."""
    data = read("a3-ntc-ramp-caps")
    selected = data["trial"]
    assert parts["C24"][2] == selected["part"] == "GRM155R60J156ME15D"
    assert parts["C24"][0] == "15u 6.3V X5R"
    assert all(parts[k][2] == "GRM188Z71A106KA73D" for k in ("C17", "C18"))
    assert data["temperature_range_C"] == [-25, 85]
    screens = {}
    for mpn, row in data["minimum_by_part"].items():
        points = row["minima"]
        assert {(p["dc_V"], p["ac_Vrms"]) for p in points} == {
            (dc, ac) for dc in (2.5, 2.625) for ac in (0.01, 0.1)
        }
        floor = min(p["uF"] for p in points)
        screens[mpn] = {
            "typical_min_uF": floor,
            "screen_uF": (floor - row["nominal_uF"] * 0.05) * 0.8 * 0.95,
        }
    assert screens["GRM155R60J106ME15D"]["screen_uF"] < 3 < screens[selected["part"]]["screen_uF"]
    # No combined bias-temperature sweep available for the local X7R.
    x, y = np.array(read("a3-ntc-aux-bias")["samples_V_uF"]["GRM188Z71A106KA73D"]).T
    local = 2 * np.interp(2.625, x, y)
    assert local * 0.9 * 0.85 * 0.95 > 10
    c23 = {}
    if "C173" in parts:
        assert parts["C23"][2] == parts["C17"][2]
        c23 = {
            "C23": parts["C23"][2],
            "C23_sensitivity_uF": local * 0.9 * 0.85 * 0.95 / 2,
            "C23_screen_min_uF": 4,
        }
    return selected, {
        **c23,
        "C24": selected["part"],
        "candidates": screens,
        "C17_C18_bias_uF": local,
        "C17_C18_sensitivity_uF": local * 0.9 * 0.85 * 0.95,
        "scope": "Typical curves plus design allowances only. Verify U5 local capacitance >=10 uF at bias and both bulk nodes >=3 uF."
        if not c23
        else "Typical sensitivity only. Verify C17+C18 >=10 uF, C23 >=4 uF and C24 >=3 uF at bias, temperature and age.",
    }


def delays(limits, rise, timer, downstream):
    base = timer["plus_full_33ms_ms"][-1]
    io = limits["regulators_V"]["IO"]
    # 1% + 200 ppm/K x 65 K on both resistors. C0G 2% + 30 ppm/K x 65 K.
    rt, ct = 0.023, 0.02195
    hi = io["maximum_dc"] + 0.008
    lo = io["minimum_dc"] - 0.008

    def case(start, supply, threshold, factor, cfactor, leak):
        r = 104700 * factor
        final = supply + leak * (100000 * 0.1e-6 + 104700 * 1e-6) * factor
        assert start < threshold < final
        return 1e3 * r * 6.8e-9 * cfactor * math.log((final - start) / (final - threshold))

    # PG VOL under 1 mA, plus leakage through the 4k7 series resistor.
    low = 0.4 + 4700 * (1 + rt) * 1e-6
    first = case(low, hi, 0.765, 1 - rt, 1 - ct, 1)
    typ = case(0, io["nominal"], 0.9, 1, 1, 0)
    last = case(0, lo, 1.035, 1 + rt, 1 + ct, -1)
    top = hi + (100000 * 0.1e-6 + 104700 * 1e-6) * (1 + rt)
    sink = (top / 4700 + hi / 100000) / (1 - rt) * 1000
    off = 1e3 * 4700 * (1 + rt) * 6.8e-9 * (1 + ct) * math.log((top - low) / (0.595 - low))
    qod = 60 * downstream * 1.2 * 0.001 * math.log(10)
    # Linear soft start 1.25 ms to 95%, check a 25% longer ramp and no PG blanking.
    tail = 1.25 * 1.25 * 0.06 / 0.95
    assert sink < 1 and first > tail
    hosts = read("b1-11-mini-startup")["comparison"]["cases"]
    release = {
        name: hosts[name]["socket_release_ms"][0] for name in (*timer["B1_examples"], "prepowered_control")
    }
    assert all(release[k] == v["earliest_release_ms"] for k, v in timer["B1_examples"].items())
    examples = {}
    for k, factor, delay in [("typ", 1, typ), ("late", 1, last), ("slow", 1.5, last), ("very_slow", 2, last)]:
        extra = 0.100 + delay + 0.031 + rise * factor / 0.8
        examples[k] = {"additional_ms": extra, "end_example_ms": base + extra, "vs_100ms": 100 - base - extra}
        end = base + extra
        examples[k]["vs_host_ms"] = {
            name: {"at_release": t - end, "plus_20": t + 20 - end} for name, t in release.items()
        }
    return {
        "RC_ms": [first, typ, last],
        "assumed_low_V": low,
        "sink_mA": sink,
        "gate_off_ms": off,
        "QOD_to_10_percent_ms": qod,
        "raw_tail_ms": tail,
        "separation_example_ms": first - tail,
        "release_ms": release,
        "completion": examples,
        "scope": "Sensitivity only. PG delay and switch rise time have typical data. QOD requires valid bias. No guaranteed 100 ms result.",
    }


def main(path):
    nets, parts = read_netlist(path / "net.xml")
    r4 = "C173" in parts
    assert (
        parts["R180"][0] == ("348k 1%" if r4 else "316k 1%")
        and (parts["U47"][2] == "TPS3895ADRYR" if r4 else parts["R183"][0] == "4.7k 1%")
        and parts["C172"][0] == ("100p 50V C0G 2%" if r4 else "6.8n 50V C0G 2%")
    )
    ports = read("a3-ntc-aux-ports")
    trim = 348000 if r4 else 316000
    slot, builds, stats = settings(trim, 332000)
    report = {"revision": "NTC-RAMP-R4.10" if r4 else "NTC-RAMP-R2", "limits": stats}
    report["startup"] = startup(path, nets, parts, ramp=True)
    copper = json.loads((path / "trial-input.json").read_bytes())
    report["input"] = operating_points(slot, builds, copper)
    c24, report["capacitors"] = caps(parts)
    meshes, dc_rows = layout_trial(path, report, slot, builds, ports, (3090, 2000, trim, 332000), c24=c24)
    rise = None
    if r4:
        from check_a3_ntc_r4 import rig_check, timing

        assert [parts[k][0].split()[0] for k in ("C15","R11","R12","R180")] == ["3.9n","10k","3.09k","348k"]
        assert parts["C173"][0] == "10n 50V C0G 5%"
        report["timing"] = timing(report, slot["base"]["limits"], 10, 0.05)
        rise = report["timing"]["rise_min_corner_model_ms"]
    split = split_charge(nets, parts, report, slot, builds["base"], ramp=True, rise_ms=rise)
    report["split"] = split
    if r4:
        report["B1_12"] = rig_check(report, copper, slot["base"]["limits"])
    else:
        report["timing"] = delays(
            slot["base"]["limits"],
            split["rise_typical_interpolated_ms"],
            report["startup"]["timer"],
            sum(sum(split["banks_uF"][rail].values()) for rail in RAILS),
        )
    print(report["timing"]["completion"]["very_slow"], split["sources"]["B1_75"]["half_time"], flush=True)
    report["unswitched_comparison_mA"] = {
        k: v["nominal"]["source_demand_A"] * 1e3 for k, v in report.pop("trial_inrush")["base"].items()
    }
    for name in ("B1", "B1_75"):
        q = split["sources"][name]
        assert q["rapid"]["split_peak_mA"] < q["half_time"]["split_peak_mA"] < 500
        assert q["half_time"]["if_overlap_mA"] > 500
    report["sweep"] = {}
    for ron in (0, 7):
        m = copy.deepcopy(meshes["fine"])
        z = np.array(m["RAW_2V5"]["mOhm"])
        z[3:, 3:] += ron - 7
        m["RAW_2V5"]["mOhm"] = z.tolist()
        sims = sweep(m)
        assert len(sims) == 576
        values = {}
        for i, n in enumerate(RAILS):
            row = dc_rows["fine"][n]
            worst = np.max([v[i] for a, b, v in sims], axis=0)
            edge = pulse(m, [3, 3], [15, 15], [390, 390], 0.004, 0.1)[i, 0]
            values[n] = {
                "unload_mV": worst[0],
                "load_mV": worst[1],
                "headroom_mV": row["upper_headroom_mV"] - worst[0],
                "tap_margin_mV": row["floor_over_fall_mV"] - worst[2],
                "edge_100ns_headroom_mV": row["upper_headroom_mV"] - edge,
                "release_mV_at_7mOhm": row["dc"]["65"]["release_margin_mV"],
            }
            assert min(values[n].values()) > 0
        print(ron, values, flush=True)
        report["sweep"][str(ron)] = {"cases": len(sims), "rails": values}
    (path / "power-check.json").write_text(
        json.dumps(report, indent=1, allow_nan=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    main(p.parse_args().path)
