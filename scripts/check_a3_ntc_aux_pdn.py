"""A3 NTC U5/FB1/FB2 first-article screens, not a closed-loop buck simulation."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from check_a3_ntc_inrush import BUDGET, run_stage
from check_a3_ntc_slot import FINGERS, network
from check_card_pdn_transient import bead_impedance

DATA = Path("docs/data")
RAILS = ("AUX_2V5", "SERDES_2V5")
LOADS = np.array([0.080, 0.040])
DIV = 0.00022
RAW_CURRENT = LOADS + DIV
LOW, HIGH = 2375.0, 2625.0
MARGIN = 0.5
SPLIT = {"B1_55": 55, "B1_75": 75}
BULK = "GRM188Z71A106KA73D"
SMALL = "GRM155R71A104KA01D"


def read(stem):
    return json.loads((DATA / (stem + ".json")).read_bytes())


def inrush(slot, builds):
    samsung = read("card-capacitor-characteristics")["parts"]["CL10A226MPCNUBE"]["curves"]
    curve = np.array(next(p for p in samsung if p["kind"] == "DCBias")["points"])
    mu = read("a3-ntc-aux-bias")["samples_V_uF"]
    big, small = [np.array(mu[k]) for k in (BULK, SMALL)]
    v = np.unique(np.r_[curve[curve[:, 0] <= 2.65, 0], big[:, 0], small[:, 0]])
    cs, cb, cl = [np.interp(v, *q.T) for q in (curve, big, small)]
    cs = 22 * (1 + cs / 100)
    # Map the sum of all three C(V) families onto the input used by run_stage.
    # 44 uF here is just the normalizing constant for the combined correction.
    out = {}
    for name in ("base", "small"):
        b = builds[name]
        volts = b["output_V"]
        assert abs(volts["AUX"] - slot[name]["limits"]["regulators_V"]["AUX"]["maximum_dc"]) < 1e-9
        assert b["banks"]["AUX"]["sum_uF"] == 64.6 and v[-1] >= volts["AUX"]
        out[name] = {}
        for feed, contact in SPLIT.items():
            f = b["sources"]["B1" if contact == 55 else feed]
            assert f["source_V"] == 3.3165 and f["contact_mOhm"] == contact
            state = network(slot["copper"], slot["B1"], 0.02, FINGERS, np.full(5, contact * 0.001), True)[0]
            rows = {}
            for k in range(3):
                upstream = (2 - k) * cs + k * cb
                capacitance = upstream + 2 * cb + 6 * cl
                combined = np.column_stack((v, (capacitance - 64.6) * 100 / 44))
                x = run_stage(state, 3.3165, True, "AUX", volts, b["banks"], combined, "bias_22u")
                assert (
                    abs(x["source_after_charge_A"] - slot[name]["cases"][feed]["at_load"]["total_A"]) < 1e-8
                )
                assert abs(x["effective_at_peak_uF"] - np.interp(x["out_V_at_peak"], v, capacitance)) < 1e-6
                assert abs(x["source_demand_A"] * 1000 + x["headroom_mA"] - BUDGET * 1000) < 1e-6
                x["upstream_bias_uF"] = np.interp(volts["AUX"], v, upstream)
                x["retention_required_for_10uF"] = 10 / x["upstream_bias_uF"]
                rows[str(k)] = x
            out[name][feed] = rows
    return out


def ground_offsets(mesh, slot, rail, trim=None):
    g = mesh["GND"]
    t = np.array(g["mOhm"])
    labels = g["targets"]
    balls = [i for i, n in enumerate(labels) if n.startswith("U1.")]
    assert len(balls) == 85 and "U1.Y7" not in labels and "U1.Y8" not in labels
    assert len(set(labels)) == len(labels)

    def at(q):
        return t[labels.index(q)]

    bottom = "R107.2" if rail == RAILS[0] else "R113.2"
    buckets = {"release": [], "fall": [], "high": [], "turn_on": []}
    # Enclose arbitrary non-negative return sharing across GND balls.
    for name, feed in product(("base", "small"), ("X61_3", "B1_55", "B1_75")):
        vin = slot[name]["cases"][feed]["at_load"]["VIN_ports_A"]
        fixed = {
            "U3.4": vin[0] - 0.30006,
            "U4.4": vin[1] - 0.100061,
            "U5.4": vin[2] - 0.12060,
            "R10.2": 0.00006,
            "R7.2": 0.00006,
            "R138.2": 0.000001,
            "R12.2": 0.00016,
            "R107.2": DIV,
            "R113.2": DIV,
            "U20.12": vin[3],
        }
        if trim:
            fixed["U5.4"] -= 0.00004
            fixed["R12.2"] = 0.000198
            fixed["R180.2"] = 0.000002
            for orig, extra in (("R107.2", "R181.2"), ("R113.2", "R182.2")):
                fixed[extra] = 0.0000014
                fixed[orig] -= fixed[extra]
        current = np.array([fixed.get(s, 0.0) for s in labels])
        assert abs(current.sum() + 0.520 - sum(vin)) < 1e-10
        for a, b in product((0.99, 1.01), repeat=2):
            reg = at("U5.4") + a * 12900 / 3920 * (at("U5.4") - at("R12.2"))
            sense = at("U20.12") + b * 10000 / 1980 * (at("U20.12") - at(bottom))
            if trim:
                td, sd, fb_trim, sense_trim = trim
                reg = at("U5.4") + a * 10000 * (
                    (at("U5.4") - at("R12.2")) / td + (at("U5.4") - at("R180.2")) / fb_trim
                )
                sense = at("U20.12") + b * 10000 * (
                    (at("U20.12") - at(bottom)) / sd
                    + (at("U20.12") - at("R181.2" if rail == RAILS[0] else "R182.2")) / sense_trim
                )
            rows = {
                "release": sense - reg,
                "fall": t[balls] - sense,
                "high": reg - t[balls],
                "turn_on": t[balls] - reg,
            }
            for key, mat in rows.items():
                buckets[key].append(float(np.max(mat @ current + 0.520 * mat[..., balls].max(axis=-1))))
    return {k: max(0.0, max(v)) for k, v in buckets.items()}


def dc(mesh, meta, slot, build, idx, trim=None):
    rail = RAILS[idx]
    row = mesh[rail]
    ball = [i for i, q in enumerate(row["targets"]) if q.startswith("U1.")]
    tap = row["targets"].index(meta["tap"])
    assert tap == ball[-1] and len(ball) == (4, 2)[idx]
    reg = slot["small"]["limits"]["regulators_V"]["AUX"]
    monitor = build["monitor"][rail]
    assert monitor["pickup"] == meta["nt"]
    lower, upper = [reg[k] * 1000 for k in ("minimum_dc", "maximum_dc")]
    ripple = reg["allowed_ripple_peak"] * 1000
    release = 1000 * monitor["corner_release_max_v"]
    fall_low, fall_high = np.array(monitor["corner_fall_v"]) * 1000
    g = ground_offsets(mesh, slot, rail, trim)
    t = np.array(row["mOhm"])
    raw = np.array(mesh["RAW_2V5"]["mOhm"])
    assert mesh["RAW_2V5"]["targets"][-3:] == ["R11.1", "FB1.1", "FB2.1"]
    raw_drop = (raw[3 + idx, 3:] - raw[2, 3:]) @ RAW_CURRENT
    pickup_loss = t[tap, ball].max() * LOADS[idx] + t[tap, tap] * DIV
    beyond = t[ball] - t[tap]
    spread = (beyond[:, ball].max(axis=1) * LOADS[idx] + beyond[:, tap] * DIV).max()
    kelvin = meta["sense"]["KELVIN"]["route_mOhm"] * DIV + meta["sense"]["SENSE"]["route_mOhm"] * 25e-9 * 6.2
    dc_floor = release + ripple + MARGIN + raw_drop + pickup_loss + kelvin + g["release"]
    ceiling = HIGH - ripple - MARGIN - g["high"]
    detect = fall_low - LOW - spread - g["fall"] - MARGIN
    per_dcr = {}
    for d in (18, 25, 35, 45, 55, 65):
        threshold = dc_floor + d * RAW_CURRENT[idx]
        per_dcr[str(d)] = {"min_setpoint_mV": threshold, "release_margin_mV": lower - threshold}
    distances = meta["pad_distances_mm"]
    capacitors = {}
    for k, vals in distances.items():
        i = row["targets"].index(k)
        capacitors[k] = {
            q: {"xy_mm": vals[q], "positive_mOhm": t[i, i] + t[j, j] - 2 * t[i, j]}
            for j in ball
            for q in [row["targets"][j]]
        }
    return {
        "ground_mV": g,
        "raw_drop_mV": raw_drop,
        "tap_drop_mV": pickup_loss,
        "kelvin_mV": kelvin,
        "reverse_spread_mV": spread,
        "slow_detect_margin_mV": detect,
        "upper_headroom_mV": ceiling - upper,
        "dcr_limit_mOhm": (lower - dc_floor) / RAW_CURRENT[idx],
        "dc": per_dcr,
        "cap_to_ball": capacitors,
        "floor_over_fall_mV": lower - ripple - MARGIN - g["release"] - kelvin - fall_high,
        "ceiling_mV": ceiling,
    }


def loops(mesh):
    """Positive and return copper referred to a stiff U5.4. No ground inductance fit."""
    from scipy.linalg import block_diag

    g = mesh["GND"]
    t = np.array(g["mOhm"]) * 0.001
    basis = np.eye(len(t))
    names = g["targets"]
    local = basis[names.index("U5.4")]
    bga = basis[[i for i, n in enumerate(names) if n.startswith("U1.")]].mean(axis=0)
    ports = [port for k in RAILS for port in mesh[k]["targets"]]
    back = np.stack(
        [(bga if q.startswith("U1.") else basis[names.index(q[:-1] + "2")]) - local for q in ports]
    )
    matrix = block_diag(*[np.array(mesh[n]["mOhm"]) * 0.001 for n in RAILS]) + back @ t @ back.T
    h = block_diag(*[np.ones((len(mesh[n]["targets"]), 1)) for n in RAILS])
    raw = np.array(mesh["RAW_2V5"]["mOhm"])[-2:, -2:] * 0.001
    c = [i for i, q in enumerate(ports) if q.startswith("C")]
    l = [i for i, q in enumerate(ports) if q.startswith("U1.")]
    assert len(c) == 8 and len(l) == 6
    assert np.linalg.eigvalsh(matrix).min() > -1e-8
    return matrix[np.ix_(c + l, c + l)], h[c + l], raw, [ports[j] for j in l]


def system(mesh, bulk, dcr, nh, bulk_esr=0.012):
    """Solve cap current, bead output and all six ball voltages at fixed state/load."""
    from scipy.signal import StateSpace

    z, h, raw, balls = loops(mesh)
    hc, hl = h[:8], h[8:]
    e1, e2 = np.broadcast_to(bulk_esr, (2,))
    c1, c2 = np.broadcast_to(bulk, (2,))
    esr = np.diag([e1] + [0.035] * 4 + [e2] + [0.035] * 2)
    caps = np.array([c1] + [0.070] * 4 + [c2] + [0.070] * 2) * 1e-6
    r = raw + np.diag(dcr) * 0.001
    lhs = np.block([[z[:8, :8] + esr, -hc], [hc.T, np.zeros((2, 2))]])
    # Columns correspond to bead currents, capacitor voltages, then FPGA loads.
    eye = np.eye(16)
    ib, vc, load = eye[:2], eye[2:10], eye[10:]
    solution = np.linalg.solve(lhs, np.vstack((-vc - z[:8, 8:] @ load, ib - hl.T @ load)))
    ic, feed = solution[:8], solution[8:]
    assert np.allclose(hc.T @ ic + hl.T @ load, ib)
    ds = np.vstack(((-feed - r @ ib) / (np.array(nh)[:, None] * 1e-9), ic / caps[:, None]))
    y = hl @ feed - z[8:, :8] @ ic - z[8:, 8:] @ load
    a, b = ds[:, :10], ds[:, 10:]
    c, d = y[:, :10], y[:, 10:]
    steady = d - c @ np.linalg.solve(a, b)
    assert np.allclose(steady, -z[8:, 8:] - hl @ r @ hl.T)
    assert np.linalg.eigvals(a).real.max() < 0
    return StateSpace(a, b, c, d), steady, balls, hl


def response(mesh, dc_data, bulk, dcr, nh, edge=0.5):
    from scipy.signal import lsim

    sys, steady, balls, hl = system(mesh, bulk, dcr, nh)
    # One event per branch, arbitrary relative timing and ball distribution.
    # The four and two unit excitations span their respective current simplices.
    time = np.arange(0, 680.01, 0.05)
    amp = hl @ LOADS
    ramp = np.minimum(1, time / edge)
    dy = []
    for k in range(6):
        _, v, _ = lsim(sys, U=(ramp * amp[k])[:, None] * np.eye(6)[k], T=time * 1e-6)
        assert np.max(abs(v[-1] - steady[:, k] * amp[k])) < 0.00001, (bulk, dcr, nh, k, v[-1])
        dy.append(v.T * 1000)
    up = np.stack(dy)
    full = steady.T[:, :, None] * amp[:, None, None] * 1000
    down = full - up
    positive = np.maximum(np.maximum(up.max(axis=2), down.max(axis=2)), 0.0)
    negative = np.minimum(np.minimum(up.min(axis=2), down.min(axis=2)), full[:, :, 0])
    envelope = np.maximum(0, positive[:4].max(axis=0)) + np.maximum(0, positive[4:].max(axis=0))
    trough = -np.minimum(0, negative[:4].min(axis=0)) - np.minimum(0, negative[4:].min(axis=0))
    rows = {}
    for j, rail in enumerate(RAILS):
        col = np.where(hl[:, j] > 0)[0]
        worst = col[np.argmax(envelope[col])]
        m = dc_data[rail]
        peak = float(envelope[worst])
        # DC divider loading is not part of the FPGA current steps.
        divider_loss = -1000 * DIV * (steady[col[-1], 3] + steady[col[-1], 5])
        cap = m["ceiling_mV"] - peak
        rows[rail] = {
            "ball": balls[worst],
            "unload_mV": peak,
            "load_mV": float(trough[col].max()),
            "high_margin_mV": m["upper_headroom_mV"] - peak,
            "required_max_mV": cap,
            "tap_over_fall_mV": m["floor_over_fall_mV"] - divider_loss - trough[col[-1]],
            "single_unload_mV": float(down[col][:, col, :].max()),
            "at_high_step_mA": LOADS[j] * 1000 * min(1.0, m["upper_headroom_mV"] / peak),
        }
    # Only the first 32 us of a concrete synchronous event are plotted.
    wave = (down[3] + down[5])[[3, 5], :641:2]
    return {"rails": rows, "bulk_uF": bulk, "edge_us": edge, "dcr_mOhm": dcr, "L_nH": nh}, wave


def ac(mesh, model, extra):
    z, h, raw, balls = loops(mesh)
    omega = 2j * np.pi * 2.2e6
    caps = np.array([6.0] + [0.070] * 4 + [6.0] + [0.070] * 2) * 1e-6
    esr = np.array([0.012] + [0.035] * 4 + [0.012] + [0.035] * 2)
    esl = np.array([1.5] + [0.8] * 4 + [1.5 + extra] + [0.8] * 2) * 1e-9
    zc = esr + omega * esl + 1 / (omega * caps)
    loop = z + h @ (raw + np.diag(model) + omega * 3e-9 * np.eye(2)) @ h.T
    denom = loop[:8, :8] + np.diag(zc)
    transfer = 1 - loop[8:, :8] @ np.linalg.solve(denom, np.ones(8))
    driving = loop[8:, 8:] - loop[8:, :8] @ np.linalg.solve(denom, loop[:8, 8:])
    return {
        ball: {"transfer_dB": 20 * np.log10(abs(transfer[k])), "driving_mOhm": abs(driving[k, k]) * 1e3}
        for k, ball in enumerate(balls)
    }


def layout_trial(path, report, slot, builds, ports, trim=None, c24=None):
    import math
    from copy import deepcopy

    import pcbnew as pcb
    from check_a3_ntc_inrush import FEEDS, PROFILES, STEPS
    from check_a3_ntc_slot import MAIN
    from check_card_core_monitor_connectivity import read_netlist
    from stage_a3_ntc_c24 import PLACES

    board = pcb.LoadBoard(str(path / "x61_accel.kicad_pcb"))
    meshes = json.loads((path / "trial-mesh.json").read_bytes())
    _, parts = read_netlist(path / "net.xml")
    meta = deepcopy(ports["ports"])

    def at(name):
        ref, pin = name.split(".")
        return pcb.ToMM(board.FindFootprintByReference(ref).FindPadByNumber(pin).GetPosition())

    from extract_a3_ntc_aux import sense_routes

    for rail, d in meta.items():
        d["sense"] = sense_routes(board, rail)
        for cap, val in d["pad_distances_mm"].items():
            for ball in val:
                val[ball] = math.dist(at(cap), at(ball))
            if cap.split(".")[0] in PLACES:
                assert parts[cap.split(".")[0]][2] == (
                    (c24["part"] if c24 else "GRM155R60J226ME11D") if cap == "C24.1" else "C0603X7S1A104K030BC"
                )
    assert meta[RAILS[1]]["pad_distances_mm"]["C24.1"]["U1.V10"] < 1e-6
    if trim:
        report["trial_ports"] = meta
    dc_test = {
        key: {n: dc(m, meta[n], slot, builds["small"], i, trim) for i, n in enumerate(RAILS)}
        for key, m in meshes.items()
    }
    report["trial_dc"] = dc_test
    new = c24 or read("a3-ntc-aux-bias")["trial"]
    assert new["part"] == parts["C24"][2]
    bias = read("a3-ntc-aux-bias")["samples_V_uF"]
    wc = np.array(new["samples_V_uF"])
    big, small = [np.array(bias[k]) for k in (BULK, SMALL)]
    s = read("card-capacitor-characteristics")["parts"]["CL10A226MPCNUBE"]["curves"]
    cs = np.array(next(p for p in s if p["kind"] == "DCBias")["points"])
    v = np.unique(np.r_[cs[cs[:, 0] <= 2.65, 0], big[:, 0], wc[:, 0]])
    s, b, l, c = [np.interp(v, *q.T) for q in (cs, big, small, wc)]
    upstream = 2 * b if trim else 44 + 0.44 * s
    nominal = (30.6 if trim else 54.6) + new.get("nominal_uF", 22)
    val = upstream + b + 4 * l + c + 0.2
    # One synthetic 22 uF reference for the total C(V) correction, independent of RFQ population.
    corr = np.column_stack((v, (val - nominal) * 100 / 22))
    report["trial_inrush"] = {}
    for build in ("small", "base"):
        out = {}
        for feed, (source, contact, rig) in FEEDS.items():
            bld = builds[build]
            state = network(
                slot["copper"], slot["B1"], 0.02, FINGERS if rig else MAIN, np.full(5, contact * 0.001), rig
            )[0]
            caps = deepcopy(bld["banks"])
            caps["AUX"].update(sum_uF=nominal, samsung_22u_count=1, local_uF=20 if trim else 44)
            rows = {}
            for profile in PROFILES:
                m = run_stage(state, source, rig, STEPS[-1], bld["output_V"], caps, corr, profile)
                rows[profile] = m
                if profile == "bias_22u":
                    if trim:
                        m["local_bias_uF"] = np.interp(m["out_V_at_peak"], v, upstream)
                        m["retention_for_10uF"] = 10 / m["local_bias_uF"]
                    assert abs(m["effective_at_peak_uF"] - np.interp(m["out_V_at_peak"], v, val)) < 1e-6
            out[feed] = rows
        report["trial_inrush"][build] = out
    return meshes, dc_test


def main(archive, trial):
    slot = read("a3-ntc-slot-input")
    builds = read("a3-ntc-inrush")["assemblies"]
    ports = read("a3-ntc-aux-ports")
    meshes = ports["meshes"]
    report = {"inrush": inrush(slot, builds), "dc": {}, "dynamic": {}, "ac_2p2MHz": {}}
    for key, mesh in meshes.items():
        report["dc"][key] = {
            n: dc(mesh, ports["ports"][n], slot, builds["small"], i) for i, n in enumerate(RAILS)
        }
    # Nominal 1 MHz inductive part rounded to 884 nH. Sensitivity runs are
    # hypotheses, not guaranteed ferrite impedance at the resonance.
    profiles = {
        "stock": ([18, 18], [884, 884]),
        "FB1": ([27, 18], [260, 884]),
        "both": ([27, 27], [260, 260]),
    }
    murata = 0.51450997 + 12.68577846j
    if archive:
        z, _ = bead_impedance(archive, np.array([1e6, 2.2e6]))
        assert abs(z[1] - murata) < 1e-6 and abs(z[0].imag / 2 / np.pi * 1e3 - 884) < 0.5
    s = 2j * np.pi * 2.2e6
    tdk = 0.027 + 1 / (1 / 170 + 1 / (s * 260e-9) + s * 0.5294e-12)
    original = {k: meshes[k] for k in meshes}
    local, dc_trial = layout_trial(trial, report, slot, builds, ports)
    profiles["local"] = profiles["stock"]
    for name, (res, ind) in profiles.items():
        meshes = local if name == "local" else original
        dc_rows = dc_trial if name == "local" else report["dc"]
        nom = [murata if q == 884 else tdk for q in ind]
        report["ac_2p2MHz"][name] = {str(add): ac(meshes["fine"], nom, add) for add in (0, 1, 12, 30)}
        res_low = [15 for _ in res]
        res_high = [55 if q == 18 else 65 for q in res]
        hi = [1200 if q == 884 else 390 for q in ind]
        lo = [450 if q == 884 else 180 for q in ind]
        runs = {"nominal": (6, res, ind, 0.5), "slow": (6, res, ind, 5.0), "coarse": (6, res, ind, 0.5)}
        for mix, (c, d, l) in enumerate(product((3, 9), (res_low, res_high), (lo, hi))):
            runs["s" + str(mix)] = (c, d, l, 0.5)
        out = {}
        for case, params in runs.items():
            mesh = "coarse" if case == "coarse" else "fine"
            row, wave = response(meshes[mesh], dc_rows[mesh], *params)
            if case == "nominal":
                row["simultaneous_P15_V11_mV_100ns"] = wave.round(4).tolist()
            out[case] = row
        report["dynamic"][name] = out
        print(
            name,
            [
                (
                    r,
                    round(out["nominal"]["rails"][r]["unload_mV"], 3),
                    round(max(v["rails"][r]["unload_mV"] for v in out.values()), 3),
                )
                for r in RAILS
            ],
        )
    (DATA / "a3-ntc-aux-pdn.json").write_text(
        json.dumps(report, indent=1, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--murata", type=Path)
    ap.add_argument("--trial", type=Path, default=Path("build/ntc-aux2/local"))
    a = ap.parse_args()
    main(a.murata, a.trial)
