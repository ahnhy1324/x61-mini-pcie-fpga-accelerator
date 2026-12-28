"""DC and passive transient comparison for the E.1h small-run population."""

import json
from pathlib import Path
from itertools import product
import numpy as np
from card_power_design import regulator_limits, threshold_limits
from check_card_direct_monitor import threshold_from_resistances
from check_a3_pcie_startup import trimmed_leg

DATA = Path("docs/data")
PORTS = DATA / "p2e-precision-ports.json"
RAILS = ("CORE_1V1", "SERDES_1V1", "RX_1V1", "TX_1V1", "IO_1V8", "AUX_2V5", "SERDES_2V5")
VIN = "VIN_PROTECTED"
# Fractions include initial tolerance + 65 K * TCR + solder shift.
T = 0.000925
ERA10 = 0.00265
ERA25 = 0.003625
V10 = 0.00185
V25 = 0.002825
KOA = 0.003125
OLD = dict(
    io_top=20500, io_trim=523000, fb1=65, fb2=65,
    r9=0.00215,
    r139=64.9,
    r10=0.001,
    r6=ERA10,
    r7=0.001,
    r11=T,
    r12=0.00073,
    r180=348000,
    iot=33600,
    iob=10000,
    r101=T,
    r102=KOA,
    r103=T,
    up=2400,
    dn=2150,
    pair=0.001025,
    pair_top=None,
    r108=T,
    r109=T,
    r106=T,
    r107=T,
    r181=332000,
    r115=T,
)
ALL25 = dict(
    r9=V25,
    r10=V25,
    r6=ERA25,
    r7=V25,
    r102=V25,
    r11=V25,
    r12=V25,
    r101=V25,
    r103=V25,
    pair=V25,
    r108=V25,
    r109=V25,
    r106=V25,
    r107=V25,
    r115=V25,
)
NEW = dict(
    r9=V25,
    r139=120,
    pair=V25,
    pair_top=V10,
    r12=V25,
    r115=V25,
    r101=V25,
    r6=ERA25,
    iot=47000,
    iob=14000,
    r108=V25,
    r109=V25,
    r180=390000,
    r181=430000,
    r102=V25,
    r103=V25,
)


S2 = NEW | dict(r6=V10, io_top=20000, io_trim=226000, r7=V10, r106=V10,
                r180=309000, r181=332000, fb1=39, fb2=65)


def err(e, r):
    return e + (0.01 if e in (V25, V10) else 0.05) / r


def limits(**changes):
    q = OLD | changes
    r = q["r139"]
    r9 = 8660 * (err(V25, 8660) if q["r9"] == V25 else q["r9"]) + r * 0.028 + 0.05
    io, ei = trimmed_leg(10000, q["r7"] if q["r7"] in (V10, V25) else q["r7"] - 0.05 / 10000, q["io_trim"])
    aux, ea = trimmed_leg(3090, q["r12"], q["r180"])
    reg = dict(
        CORE=regulator_limits(8660 + r, 10000, 0.004, r9 / (8660 + r), q["r10"]),
        IO=regulator_limits(q["io_top"], io, 0.008, err(q["r6"], q["io_top"]) if q["r6"] == V10 else q["r6"], ei),
        AUX=regulator_limits(10000, aux, 0.008, err(q["r11"], 10000), ea),
    )
    low, el = trimmed_leg(2000, q["r107"], q["r181"])
    mon = {
        VIN: threshold_limits(58300, 10000, err(KOA, 58300), err(q["r115"], 10000)),
        RAILS[4]: threshold_limits(
            q["iot"], q["iob"], err(KOA if q["iot"] == 33600 else V25, q["iot"]), err(q["r101"], q["iob"])
        ),
    }
    for name in RAILS[5:]:
        mon[name] = threshold_limits(10000, low, err(q["r106"], 10000), el)
    for name in RAILS[:4]:
        if name == RAILS[0]:
            top, bottom = 1130, 1000
            et, eb = err(q["r102"], top), err(q["r103"], bottom)
        elif name == RAILS[2]:
            top, bottom = 1118, 1000
            et = (1000 * err(q["r108"], 1000) + 118 * err(KOA, 118)) / top
            eb = err(q["r109"], 1000)
        else:
            top, bottom = q["up"], q["dn"]
            et, eb = err(q["pair_top"] or q["pair"], top), err(q["pair"], bottom)
        lo, hi = [threshold_from_resistances(top * (1 + s * et), bottom * (1 - s * eb), s) for s in (-1, 1)]
        mon[name] = dict(
            minimum_fall=lo, maximum_fall=hi, maximum_release=hi, nominal_fall=0.5 * (1 + top / bottom)
        )
    return reg, mon


def ground(mesh, population):
    g = mesh["GND"]
    labs = g["targets"]
    a = np.asarray(g["mOhm"])
    # Parallel all grounded fingers at the host, including reference J1.4.
    j = [i for i, k in enumerate(labs) if k.startswith("J1.")]
    d = a - a[:, j] @ np.linalg.solve(a[np.ix_(j, j)], a[j])
    ix = [i for i, k in enumerate(labs) if k.startswith("U1.") and k not in ("U1.Y7", "U1.Y8")]
    assert len(ix) == 85

    def pos(label):
        return d[labs.index(label)]

    result = {}
    for i, rail in enumerate(RAILS):
        points = []
        u, fb, rv = [
            ("U3.4", "R10.2", (8660 + population["r139"]) / 10000),
            ("U4.4", "R7.2", population["io_top"] / 10000),
            ("U5.4", "R12.2", 10000 / 3090),
        ][0 if i < 4 else 1 if i == 4 else 2]
        ref = pos(u)
        mon = pos("U43.6" if i < 4 else "U20.12")
        lo = pos(["R103.2", "R105.2", "R109.2", "R111.2", "R101.2", "R107.2", "R113.2"][i])
        for f, b, v in product((0.99, 1.01), (0.99, 1.01), (2.75, 3.45)):
            rs = ref + f * rv * (ref - pos(fb))
            if i >= 4:
                rs += (
                    f
                    * (population["io_top"] / population["io_trim"] if i == 4 else 10000 / population["r180"])
                    * (ref - pos("R138.2" if i == 4 else "R180.2"))
                )
            ss = mon + b * [
                1.13,
                population["up"] / population["dn"],
                1.118,
                population["up"] / population["dn"],
                population["iot"] / population["iob"],
                5,
                5,
            ][i] * (mon - lo)
            if i >= 5:
                ss += b * 10000 / population["r181"] * (mon - pos("R181.2" if i == 5 else "R182.2"))
            fixed = {
                k: (w * volts / 0.7 + 0.0375) / v - w
                for k, w, volts in zip(["U3.4", "U4.4", "U5.4"], [0.31, 0.10, 0.1207], [1.155, 1.89, 2.625])
            }
            fixed.update({"U20.12": 0.0375 / v, "U7.2": 0.0001, "U9.2": 0.005})
            currents = np.array([fixed.get(k, 0) for k in labs])

            def bound(x):
                return float(np.max(x @ currents + 0.526 * x[..., ix].max(axis=-1)))

            points.append([bound(ss - rs), bound(d[ix] - ss), bound(rs - d[ix])])
        result[rail] = np.max(points, axis=0).tolist()
    return result


def steady(mesh, population):
    g = ground(mesh, population)
    raw = np.array(mesh["RAW_2V5"]["mOhm"])
    flow = np.linalg.solve(raw[1:, 1:], np.ones(3))
    drop = ((flow / flow.sum()) @ (raw[1:, 1:] - raw[0, 1:]) @ (flow / flow.sum()) + 7) * 0.12044
    raw_v = drop + np.array(mesh["RAMP_2V5"]["mOhm"]) @ np.array([0.08022, 0.04022])
    out = {}
    for i, n in enumerate(RAILS):
        q = mesh[n]
        t = np.array(q["mOhm"])
        inds = [a for a, k in enumerate(q["targets"]) if k.startswith("U1.")]
        tap = (
            t[3]
            if i == 0
            else np.array(next(iter(q["sense"].values())))
            if i < 4
            else t[q["targets"].index(q["tap"])]
        )
        amps = [0.12, 0.10, 0.03, 0.06, 0.10, 0.08022, 0.04022][i]
        spread = np.max((t[inds] - tap)[:, inds]) * amps
        if i == 0:
            spread += np.max((t[inds] - tap)[:, :3], axis=0) @ [0.1, 0.03, 0.06]
        release = upper = 0
        if i == 4:
            release = max((tap - t[0])[1:]) * 0.1
            upper = (t[0] - t[inds])[:, 1:].max() * 0.1
            spread = max((t[inds] - tap)[:, 1:].max() * 0.1, spread)
        if i >= 5:
            release = raw_v[i - 5] + (population["fb1" if i == 5 else "fb2"] + max(tap[inds])) * amps + 0.03
        out[n] = dict(
            release=release + g[n][0],
            detect=spread + g[n][1],
            upper=upper + g[n][2],
            ground=g[n],
            spread=spread,
        )
    return out


def aux_mesh(mesh, factor):
    # The positive copper upstream is reduced with U46 input pins shorted.
    raw = np.array(mesh["RAW_2V5"]["mOhm"])
    series = 1 / np.linalg.solve(raw[1:, 1:], np.ones(3)).sum()
    work = {k: dict(row, mOhm=np.array(row["mOhm"]) * factor) for k, row in mesh.items()}
    work["RAW_2V5"]["mOhm"] = work["RAMP_2V5"]["mOhm"] + series * factor
    aux = work["AUX_2V5"]
    ids = [0, 1, 2, 3, 4, 6, 5, 8, 7]
    aux["targets"] = [aux["targets"][i] for i in ids]
    aux["mOhm"] = aux["mOhm"][np.ix_(ids, ids)]
    assert aux["targets"][-1] == "U1.P15"
    return work


def unload(mesh, mixed=False):
    from check_a3_ntc_aux_trim import pulse

    out = {}
    for factor, cap in [(1, 3), (0.5, 3), (0.5, 4), (0.5, 5)]:
        work = aux_mesh(mesh, factor)
        out[f"{factor}x_{cap}uF"] = pulse(
            work, [cap] * 2, [13 if mixed else 15, 15], [180 if mixed else 390, 390], 0.004, 0.1
        ).tolist()
    return out


def report(ports, transient=None):
    from check_p2d_core import eval_corner, margin

    meshes = {l: {k: v[l] for k, v in ports.items()} for l in ["fine", "coarse"]}
    fine = meshes["fine"]
    screens = {k: steady(m, OLD | S2) for k, m in meshes.items()}
    auxs = {k: unload(m) for k, m in meshes.items()}
    mixed = {k: unload(m, True) for k, m in meshes.items()}
    balls = ["uniform"] + fine[RAILS[0]]["targets"][5:]
    if transient is None:
        transient = {
            str((c, r)): eval_corner(fine, 17.61, c, balls, r) for c, r in product((7.15, 5), (5, 35, 45))
        }

    def evaluate(change):
        v, t = limits(**change)
        transients = mixed if change.get("fb1") == 39 else auxs
        dc = {k: steady(m, OLD | change) for k, m in meshes.items()}
        results = {}
        for i, k in enumerate(RAILS):
            lo = [1045] * 4 + [1710, 2375, 2375]
            q = t[k]
            envelope = {key: max(s[k][key] for s in dc.values()) for key in ["release", "detect", "upper"]}
            detect = q["minimum_fall"] * 1000 - lo[i] - envelope["detect"] - (1.5 if i < 4 else 0.5)
            p = results[k] = dict(detect=detect)
            reg = v["CORE" if i < 4 else "IO" if i == 4 else "AUX"]
            if i < 4:
                for c in (7.15, 5):
                    stages = {r: transient[str((c, r))] for r in (5, 35, 45)}
                    port = ["R102.1", "NT3.1", "NT5.1", "NT6.1"][i]
                    p[f"monitor_{c}uF"] = (
                        (reg["minimum_dc"] - q["maximum_fall"]) * 1000
                        - 5.5
                        - max(a[port]["dip_mV"] for a in stages.values())
                    )
                    if not i:
                        p[f"ball_{c}uF"] = margin(reg, [t[n]["maximum_fall"] for n in RAILS[:4]], stages)
            else:
                p["release"] = (reg["minimum_dc"] - q["maximum_release"]) * 1000 - 8.5 - envelope["release"]
                p["upper"] = (1890 if i == 4 else 2625) - reg["maximum_dc"] * 1000 - 8.5 - envelope["upper"]
                if i >= 5:
                    for mode in auxs["fine"]:
                        p["upper_" + mode] = p["upper"] - max(a[mode][i - 5][0] for a in transients.values())
        return dict(PWM_V=v, monitor_V=t, margin_mV=results)

    cases = {
        "old": {},
        "all_25": ALL25,
        "S1": NEW,
        "S2": S2,
        "S2_with_S1_filter": S2 | dict(fb1=65),
        "S2_with_S1_monitor": S2 | dict(r181=430000),
        "S2_r7_25": S2 | dict(r7=V25),
        "S2_r106_25": S2 | dict(r106=V25),
        "S2_r107_25": S2 | dict(r107=V25),
        "S2_r11_10": S2 | dict(r11=V10),
        "S2_r10_10": S2 | dict(r10=V10),
        "S2_r10_25": S2 | dict(r10=V25),
        "R9_only": dict(r9=V25),
        "R12_only": dict(r12=V25),
        "S1_no_CORE_trim": NEW | dict(r139=64.9),
        "S1_no_AUX_trims": NEW | dict(r180=348000, r181=332000),
        "S1_pair_25": NEW | dict(pair_top=V25),
        "S1_legacy_2k7_2k4": NEW | dict(up=2700, dn=2400, pair=0.00185),
    }
    for ref in ("r7", "r10", "r11", "r106", "r107"):
        cases["S1_relax_" + ref] = NEW | {ref: V25}
    return dict(
        layout="E.1h",
        assembly="S2",
        release=False,
        measured=False,
        parameters=OLD,
        overrides=cases,
        dc_mV=screens,
        aux_step_mV=mixed,
        previous_aux_step_mV=auxs,
        core_step_mV=transient,
        results={k: evaluate(v) for k, v in cases.items()},
    )


if __name__ == "__main__":
    x = report(json.loads(PORTS.read_bytes()))
    (DATA / "p2e-resistance.json").write_text(
        json.dumps(x, indent=1, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
