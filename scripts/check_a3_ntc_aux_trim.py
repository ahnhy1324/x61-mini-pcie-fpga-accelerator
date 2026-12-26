"""Evaluate the AUX trial on the new etched geometry with independent L, C, DCR and ESR."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from card_power_design import regulator_limits, threshold_limits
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
from check_card_core_monitor_connectivity import read_netlist


def divider(r, tolerance, shunt):
    nominal = 1 / (1 / r + 1 / shunt)
    error = max(
        abs(1 / (1 / (r * (1 + a * tolerance)) + 1 / (shunt * (1 + a * 0.028) + a * 0.05)) / nominal - 1)
        for a in (-1, 1)
    )
    return nominal, error


def settings(r, sense):
    top_error = 0.000925
    fb, ef = divider(3090, 0.00215, r)
    uv, eu = divider(2000, top_error, sense)
    u5 = regulator_limits(10000, fb, 0.008, top_error, ef)
    u20 = threshold_limits(10000, uv, top_error, eu)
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


def table(mesh, ports, results):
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
        "R12": "ERA2VRW3091X",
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
    ports = read("a3-ntc-aux-ports")
    slot, builds, stats = settings(348000, 332000)
    report = {"revision": "NTC-AUX-EVAL", "limits": stats}
    meshes, dc_rows = layout_trial(path, report, slot, builds, ports, (3090, 2000, 348000, 332000))
    fine = meshes["fine"]
    for n in RAILS:
        x = dc_rows["fine"][n]
        assert x["slow_detect_margin_mV"] > 0 and x["dc"]["65"]["release_margin_mV"] > 0
    runs = sweep(fine)
    assert len(runs) == 576
    report["candidates_mV"] = table(fine, ports["ports"], runs)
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
