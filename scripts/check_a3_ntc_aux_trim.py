"""Evaluate the AUX trial on the new etched geometry with independent L, C, DCR and ESR."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from card_power_design import regulator_limits
from check_a3_ntc_aux_pdn import (
    DATA,
    DIV,
    LOADS,
    RAILS,
    ac,
    dc,
    layout_trial,
    read,
    response,
    system,
)
from check_a3_ntc_inrush import FEEDS, cap_uF, timing_example
from check_a3_ntc_slot import EFF, FINGERS, MAIN, MESHES, OVERHEAD, network, scenario
from check_a3_pcie_startup import (
    FAST_CT_REFS,
    aux_monitor_limits,
    dnp_refs,
    inspect_a3,
    trimmed_leg,
)
from check_card_core_monitor_connectivity import read_netlist


def operating_points(slot, builds, copper):
    slot["copper"] = copper
    cases = {}
    for name in ("base", "small"):
        limits = slot[name]["limits"]
        u = limits["regulators_V"]["AUX"]["maximum_dc"]
        assert u == builds[name]["output_V"]["AUX"]
        limits["required_U5_V"] = u + 0.008 + 0.12066 * (0.100 + 0.04 * (1 + 0.00393 * 65))
        cases[name] = {}
        for feed, (v, contact, rig) in FEEDS.items():
            key = {"B1": "B1_55", "B1_75": "B1_75", "CN10": "X61_3"}[feed]
            a, b = [
                scenario(copper, slot["B1"], area, limits, FINGERS if rig else MAIN, contact, v, rig)
                for area in MESHES
            ]
            b["mesh_floor_delta_mV"] = abs(a["release_floor_V"] - b["release_floor_V"]) * 1e3
            cases[name][key] = b
        slot[name]["cases"] = cases[name]
    return cases


def startup(path, nets, parts, *, ramp=False):
    dnp = dnp_refs((path / "net.xml").read_bytes())
    assert dnp == {"R1", "R2", "C166"}
    audit = inspect_a3(nets, parts, dnp, aux_trim=True, aux_ramp=ramp)
    ct = 330 * (1 - 0.02 - 60 * 30e-6)
    assert ct > 220 and all(audit["timing_parts"][r]["capacitance_pf"] == 330 for r in FAST_CT_REFS)
    assert audit["timing_parts"]["C147"]["capacitance_pf"] == (1000 if ramp else 2200)
    times = timing_example(audit)
    baseline = read("a3-ntc-inrush")["assemblies"]["fast"]["timer"]
    if ramp:
        assert times["CT2"]["earlier_than_AUX_ms"] == baseline["TP1_ms"] - times["TP1_ms"]
    else:
        assert times == baseline
    return {
        "CT_min_pF": ct,
        "CT_nominal_ms": 0.5 + 0.330 / 0.242,
        "timer": times,
        "vs_1nF_ms": read("a3-ntc-inrush")["assemblies"]["base"]["timer"]["TP1_ms"] - times["TP1_ms"],
        "monitors": {n: audit["undervoltage_dividers"][n] for n in RAILS},
    }


def split_charge(nets, parts, report, slot, build, *, ramp=False, rise_ms=None):
    """Compare simultaneous charging with separately timed input and output banks."""
    pg = {("U5", "2"), ("R14", "2")}
    if ramp:
        pg.add(("U47", "3") if "U47" in parts else ("R183", "1"))
    assert nets["PG_AUX"] == pg and ("R14", "1") in nets["IO_1V8"]
    assert parts["R14"][0] == ("10k 1%" if rise_ms is not None else "100k")
    if rise_ms is not None:
        assert ramp and parts["U46"][2] == "TPS22997RYZR"
    banks = {}
    for rail in ("RAW_2V5", *RAILS):
        rows = {}
        for r, p in sorted(nets[rail]):
            if r.startswith("C") and (r, "2") in nets["GND"]:
                assert p == "1"
                rows[r] = cap_uF(parts[r][0])
        banks[rail] = rows
    local, aux, serdes = [round(sum(x.values()), 6) for x in banks.values()]
    assert (local, aux, serdes) == (20, 10.4, 15.2 if ramp else 22.2)
    downstream = aux + serdes
    volts = build["output_V"]
    v = volts["AUX"]
    # TPS22998 table 6.8: 10 to 90 percent, light load, typical data only.
    tr = float(np.interp(v, [1.8, 3.3], [1.272, 2.478])) if rise_ms is None else rise_ms
    amp = LOADS.sum() + 2 * DIV
    standby = 0.00025  # common allowance for U5 divider + PG pullup
    seed = np.zeros(7)
    seed[:4] = OVERHEAD / 4
    seed[:2] += np.array([volts["CORE"] * 0.3, volts["IO"] * 0.1]) / EFF
    if ramp:
        standby += 0.000020  # VBIAS draws from U5
    else:
        seed[3] += 3.6 * 0.000020
    out = {}
    for feed, (source, contact, rig) in FEEDS.items():
        solve = network(
            slot["copper"], slot["B1"], MESHES[-1], FINGERS if rig else MAIN, np.full(5, contact * 0.001), rig
        )[0]

        def demand(extra, solve=solve, source=source):
            watts = seed.copy()
            watts[2] += (extra + standby) * v / EFF
            return solve(watts, source)["total_A"] * 1000

        baseline = report["trial_inrush"]["base"][feed]["nominal"]
        assert (
            abs(
                baseline["source_after_charge_A"]
                - report["input"]["base"][{"B1": "B1_55", "B1_75": "B1_75", "CN10": "X61_3"}[feed]][
                    "at_load"
                ]["total_A"]
            )
            < 1e-8
        )
        items = {}
        for key, scale, rate, time in [
            ("nominal", 1, 1, tr),
            ("plus20", 1.2, 1, tr),
            ("rapid", 1.2, 0.75, 0.75 * tr),
            ("half_time", 1.2, 0.75, 0.5 * tr),
        ]:
            first = local * scale * 0.95 * v * 0.001 / rate
            second = downstream * scale * 0.8 * v * 0.001 / time
            items[key] = {
                "raw_only_mA": demand(first),
                "split_peak_mA": demand(amp + second),
                "if_overlap_mA": demand(amp + first + second),
                "switch_rise_ms": time,
            }
            if ramp:
                # Shunt current alone does not establish that the card stayed in regulation.
                def operating(efficiency, second=second, solve=solve, source=source):
                    watts = seed.copy()
                    watts[2] += (amp + second + standby) * v / EFF
                    watts[:4] = OVERHEAD / 4 + (watts[:4] - OVERHEAD / 4) * EFF / efficiency
                    return solve(watts, source)

                at_peak = operating(EFF)
                assert abs(at_peak["total_A"] * 1000 - items[key]["split_peak_mA"]) < 1e-7
                items[key].update(
                    U33_IN_V=at_peak["U33_IN_V"],
                    NT8_V=at_peak["NT8_V"],
                    U5_IN_V=at_peak["U5_IN_V"],
                    efficiency_70_mA=operating(0.70)["total_A"] * 1000,
                )
                if rig:
                    # Same power assumptions. Estimate the conversion efficiency required at this load.
                    floor, top = 0.5, 1.0
                    for _ in range(26):
                        mid = 0.5 * (floor + top)
                        if operating(mid)["total_A"] > 0.50:
                            floor = mid
                        else:
                            top = mid
                    assert abs(operating(top)["total_A"] - 0.50) < 1e-7
                    items[key]["minimum_efficiency"] = top
        if rig:
            lo, hi = 0.1, 5
            for _ in range(40):
                t = (lo + hi) / 2
                if demand(amp + downstream * 1.2 * 0.8 * v * 0.001 / t) > 500:
                    lo = t
                else:
                    hi = t
            items["min_tr_plus20_ms"] = hi
            assert abs(demand(amp + downstream * 1.2 * 0.8 * v * 0.001 / hi) - 500) < 0.00001
        out[feed] = items
    # Extra time assumes no overlap and adds 100 us PG qualification and 31 us ON delay.
    # Do not use this to establish a guaranteed completion time.
    if ramp:
        return {
            "banks_uF": banks,
            ("rise_typical_interpolated_ms" if rise_ms is None else "rise_screen_ms"): tr,
            "R_on_drop_mV": amp * 7,
            "sources": out,
        }
    extra = 0.100 + 0.031 + tr / 0.8
    timer = report["startup"]["timer"]
    return {
        "scope": "TPS22998 concept, not installed. Conditional on disjoint ramps and unchanged copper.",
        "banks_uF": banks,
        "rise_typical_interpolated_ms": tr,
        "added_ms": extra,
        "completion_example_ms": timer["plus_full_33ms_ms"][-1] + extra,
        "R_on_drop_mV": amp * 7,
        "remaining_release_mV_before_reroute": report["trial_dc"]["fine"][RAILS[0]]["dc"]["65"][
            "release_margin_mV"
        ]
        - amp * 7,
        "sources": out,
    }


def settings(r, sense):
    top_error = 0.000925 + 0.05 / 10000
    fb, ef = trimmed_leg(3090, 0.00073, r)
    uv, _ = trimmed_leg(2000, 0.000925, sense)
    u5 = regulator_limits(10000, fb, 0.008, top_error, ef)
    u20 = aux_monitor_limits(sense)
    slot = read("a3-ntc-slot-input")
    builds = read("a3-ntc-inrush")["assemblies"]
    for name in ("small", "base"):
        b = builds[name]
        b["output_V"]["AUX"] = u5["maximum_dc"]
        slot[name]["limits"]["regulators_V"]["AUX"] = u5
        for n in RAILS:
            b["monitor"][n].update(
                corner_release_max_v=u20["maximum_release"],
                corner_fall_v=[u20["minimum_fall"], u20["maximum_fall"]],
            )
    return (
        slot,
        builds,
        {
            "U5": u5,
            "U20": u20,
            "reg_shunt_ohm": r,
            "sense_shunt_ohm": sense,
            "fb_ohm": fb,
            "uv_ohm": uv,
            "cff_nF": 12000 / fb,
        },
    )


def pulse(mesh, bulk, dcr, nh, esr, edge=0.5):
    ss, steady, _, hl = system(mesh, bulk, dcr, nh, esr)
    w, u = np.linalg.eig(ss.A)
    w = w[:, None]
    modes = np.linalg.solve(u, ss.B) / w
    # Integrate the step response analytically over one edge width.
    # After the initial 40 us, sample the damped tail until the DC term dominates.
    t = np.r_[np.arange(0, 40, 0.02), np.arange(40, 160, 0.1), np.arange(160, 680, 0.5)] * 1e-6
    rise = edge * 1e-6
    factor = np.exp(w * np.maximum(0, t - rise)) * np.expm1(w * np.minimum(rise, t)) / (w * rise)
    weight = ((ss.C @ u)[:, None, :] * modes.T[None, :, :]).reshape(36, -1)
    ramp = (weight @ factor).real.reshape(6, 6, -1).transpose(1, 0, 2)
    amp = (hl @ LOADS)[:, None, None] * 1000
    full = steady.T[:, :, None] * amp
    up = ramp * amp + full * np.minimum(t / rise, 1)
    assert np.max(abs(up[:, :, -1] - full[:, :, 0])) < 0.001
    down = full - up
    vhi = np.maximum(0, np.maximum(up.max(axis=2), down.max(axis=2)))
    vlo = np.minimum(full[:, :, 0], np.minimum(up.min(axis=2), down.min(axis=2)))
    peak = vhi[:4].max(axis=0) + vhi[4:].max(axis=0)
    trough = -vlo[:4].min(axis=0) - vlo[4:].min(axis=0)
    return np.array(
        [
            [peak[col].max(), trough[col].max(), trough[tap] - 1000 * DIV * (steady[tap, 3] + steady[tap, 5])]
            for col, tap in [(slice(4), 3), (slice(4, 6), 5)]
        ]
    )


def sweep(mesh):
    results = []
    for a, b in product(product((3, 5, 9), (15, 65), (180, 390), (0.004, 0.025)), repeat=2):
        args = list(zip(a, b))
        v = pulse(mesh, *args)
        results.append((a, b, v))
    return results


def table(mesh, ports, results, copper):
    rows = []
    for r, rs in [
        (249000, 249000),
        (309000, 309000),
        (332000, 332000),
        (348000, 332000),
        (348000, 348000),
        (357000, 332000),
    ]:
        s, b, _ = settings(r, rs)
        operating_points(s, b, copper)
        data = [dc(mesh, ports[n], s, b["small"], i, (3090, 2000, r, rs)) for i, n in enumerate(RAILS)]
        record = {
            "fb": r,
            "uv": rs,
            "detect": min(q["slow_detect_margin_mV"] for q in data),
            "release": min(q["dc"]["65"]["release_margin_mV"] for q in data),
        }
        for floor in [3, 5]:
            record[f"high_{floor}uF"] = min(
                q["upper_headroom_mV"] - v[i, 0]
                for a, c, v in results
                if min(a[0], c[0]) >= floor
                for i, q in enumerate(data)
            )
        rows.append(record)
    return rows


def main(path):
    nets, parts = read_netlist(path / "net.xml")
    expected = {
        "R11": "RNCF0402TKY10K0",
        "R12": "RNCF0402TKW3K09",
        "R180": "RC0201FR-07348KL",
        "R106": "RNCF0402TKY10K0",
        "R107": "RNCF0402TKY2K00",
        "R181": "RC0201FR-07332KL",
        "R112": "RNCF0402TKY10K0",
        "R113": "RNCF0402TKY2K00",
        "R182": "RC0201FR-07332KL",
        "FB1": "MPZ1608S121ATDH5",
        "FB2": "MPZ1608S121ATDH5",
        "C15": "GRM1555C1H392GE01D",
        "C17": "GRM188Z71A106KA73D",
        "C18": "GRM188Z71A106KA73D",
    }
    for ref, part in expected.items():
        assert parts[ref][2] == part, ref
    for top, bottom, shunt, n in [
        ("R11", "R12", "R180", "/power/FB_U5"),
        ("R106", "R107", "R181", "SENSE_AUX_2V5"),
        ("R112", "R113", "R182", "SENSE_SERDES_2V5"),
    ]:
        assert {(top, "2"), (bottom, "1"), (shunt, "1")} <= nets[n]
        assert {(bottom, "2"), (shunt, "2")} <= nets["GND"]
    assert {("C17", "1"), ("C18", "1"), ("R11", "1"), ("C15", "1")} <= nets["RAW_2V5"]
    assert ("C15", "2") in nets["/power/FB_U5"]
    assert parts["R12"][0] == "3.09k 0.01% 2ppm" and parts["R11"][0] == "10k 0.01% 5ppm"
    ports = read("a3-ntc-aux-ports")
    slot, builds, stats = settings(348000, 332000)
    report = {"revision": "NTC-AUX-EVAL", "limits": stats}
    report["startup"] = startup(path, nets, parts)
    for n, mon in report["startup"]["monitors"].items():
        assert mon["corner_release_max_v"] == stats["U20"]["maximum_release"]
    copper = json.loads((path / "trial-input.json").read_bytes())
    report["input"] = operating_points(slot, builds, copper)
    meshes, dc_rows = layout_trial(path, report, slot, builds, ports, (3090, 2000, 348000, 332000))
    report["sequential_option"] = split_charge(nets, parts, report, slot, builds["base"])
    split = report["sequential_option"]
    assert split["remaining_release_mV_before_reroute"] > 0
    for feed in ("B1", "B1_75"):
        check = split["sources"][feed]
        assert check["rapid"]["split_peak_mA"] < 500 < check["nominal"]["if_overlap_mA"]
        assert check["half_time"]["split_peak_mA"] > 500
    fine = meshes["fine"]
    for n in RAILS:
        x = dc_rows["fine"][n]
        assert x["slow_detect_margin_mV"] > 0 and x["dc"]["65"]["release_margin_mV"] > 0
    runs = sweep(fine)
    assert len(runs) == 576
    report["candidates_mV"] = table(fine, report["trial_ports"], runs, copper)
    print(report["candidates_mV"][3])
    summary = {}
    for i, n in enumerate(RAILS):
        row = dc_rows["fine"][n]
        worst = max(runs, key=lambda q: q[2][i, 0])
        maximum = np.max([v[i] for a, b, v in runs], axis=0)
        summary[n] = {
            "worst_high_CuF_mOhm_nH_ESRohm": worst[:2],
            "unload_mV": maximum[0],
            "load_mV": maximum[1],
            "upper_margin_mV": row["upper_headroom_mV"] - maximum[0],
            "tap_over_fall_mV": row["floor_over_fall_mV"] - maximum[2],
            "mesh_delta_release_mV": abs(
                dc_rows["coarse"][n]["dc"]["65"]["release_margin_mV"] - row["dc"]["65"]["release_margin_mV"]
            ),
        }
        assert min(summary[n]["upper_margin_mV"], summary[n]["tap_over_fall_mV"]) > 0
        print(n, summary[n])
    report["screen"] = {"combinations": len(runs), "rails": summary}
    ss = 2j * np.pi * 2.2e6
    z = 0.027 + 1 / (1 / 170 + 1 / (ss * 260e-9) + ss * 0.5294e-12)
    report["ac_2p2MHz"] = {str(add): ac(fine, [z, z], add) for add in (0, 1, 12, 30)}
    nominal, wave = response(fine, dc_rows["fine"], 6, [27, 27], [260, 260])
    fast = pulse(fine, 6, [27, 27], [260, 260], 0.012)
    for i, n in enumerate(RAILS):
        for j, k in enumerate(("unload_mV", "load_mV")):
            assert abs(nominal["rails"][n][k] - fast[i, j]) < 0.01
    nominal["simultaneous_P15_V11_mV_100ns"] = wave.round(4).tolist()
    report["nominal"] = nominal
    report["edge_100ns_peak_mV"] = pulse(fine, [3, 3], [15, 15], [390, 390], 0.004, 0.1)[:, 0].tolist()
    report["below_grid_2uF_mV"] = pulse(fine, [2, 2], [15, 15], [390, 390], 0.004)[:, 0].tolist()
    report["high_ripple_10mV_margin_mV"] = summary[RAILS[0]]["upper_margin_mV"] - 2
    for f in ("B1", "B1_75"):
        values = report["trial_inrush"]["base"][f]
        assert values["bias_22u"]["source_demand_A"] < 0.500 < values["nominal"]["source_demand_A"]
    print(report["trial_inrush"]["base"]["B1"]["bias_22u"])
    (DATA / "a3-ntc-aux-trim.json").write_text(
        json.dumps(report, indent=1, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    arg.add_argument("path", type=Path)
    main(arg.parse_args().path)
