"""Compare D.2 R139 trims against native-geometry U43 pickups and ECP5 rails."""

import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from card_power_design import regulator_limits
from check_b1_14_package import CARD
from p2d_core_step import OUTPUTS, PORTS, RAILS, base_data, model, sweep, system, unit
from p2d_x5r import LARGE

BASE = "GRM188R60J476ME15D"
LOCAL = "GRM155R60J226ME11D"
DIR = Path("docs/data")
CURVES = DIR / "a3-p2d-core-curves.json"
DATA = DIR / "a3-p2d-core-step.json"


def sample():
    from sample_p2c_caps import SIM, TEMP, read

    report = dict(source=SIM, dc_V=1.155, parts={})
    for name, cap, high in ((BASE, 47, 0.2), (LARGE, 22, 0.1), (LOCAL, 22, 0.1)):
        curves = report["parts"][name] = {"nominal_uF": cap, "samples": []}
        for ac in (0.01, high):
            (c,) = read(name, TEMP, [1.155], [ac])
            assert c["x_unit"] == "degC" and c["caption2"] == f"capacitance, DC1.155V, AC{ac}Vrms"
            q = {float(t[0]): float(x[0]) for t, x, _ in c["data"]}
            assert all(i / 2 in q for i in range(171))
            t = min((i / 2 for i in range(171)), key=q.get)
            curves["samples"].append(
                dict(
                    ac_V=ac,
                    min_typ_uF=q[t],
                    temp_C=t,
                    representative_uF=[[i, q[i]] for i in sorted(set([0, 25, 50, 60, 65, 75, 85, t]))],
                )
            )
        bound = min(v["min_typ_uF"] for v in curves["samples"])
        curves["estimate_uF"] = int((bound - 0.05 * cap) * 0.8 * 0.95 * 100) / 100
    return report


def pwm(r):
    return regulator_limits(8660 + r, 10000, 0.004, (8660 * 0.00215 + r * 0.028 + 0.05) / (8660 + r), 0.001)


def reference(dataset):
    # Independent DC solution. No capacitor currents at steady state.
    basis = model(dataset, 19.19, 5, 10.21, "U1.K8")
    a, b, c, d = system(basis, 45, [80, 180, 180], [39, 13, 39])
    samples = {}

    def probe(edge, t, response):
        if edge == 0.5e-6:
            for time_us in (0.5, 2.0, 5.0, 15.0, 45.0):
                i = np.argmin(abs(t - time_us * 1e-6))
                assert abs(t[i] - time_us * 1e-6) < 1e-12
                samples[time_us] = response[4, :, i].copy()

    dc, lo, hi = unit(a, b, c, d, probe=probe)
    core = dataset["CORE_1V1"]
    ix = [0, 1, 2, core["targets"].index("U1.K8")]
    direct = np.array(core["mOhm"])
    for branch, feed in enumerate([ix[3], 0, 0, 1, 2, 2]):
        load = dc[branch]
        assert abs(load[0] + 45 + direct[ix[3], feed]) < 1e-6
        assert abs(load[6] + 45 + direct[3, feed]) < 1e-6
        for j, (row, offset, n, count, r) in enumerate(
            zip(RAILS[1:], (1, 3, 4), (3, 2, 4), (2, 1, 2), (39, 13, 39), strict=True)
        ):
            rail = dataset[row]
            entry = -45 - direct[j, feed]
            expected = np.full(count, entry)
            sense = entry
            if j == feed:
                slot = n + branch - offset
                expected -= r + np.array(rail["mOhm"])[n:, slot]
                sense -= r + next(iter(rail["sense"].values()))[slot]
            np.testing.assert_allclose(load[offset : offset + count], expected, atol=1e-6)
            assert abs(load[7 + j] - sense) < 1e-6
    # Solve the step at selected times via matrix exponential, independent of eigenvector integration.
    from scipy.linalg import expm

    unit_load = np.eye(6)[4]
    plus = np.zeros((15, 15))
    plus[:13, :13] = a
    plus[:13, 13] = b @ unit_load
    plus[13, 14] = 1 / 0.5e-6
    at = expm(plus * 0.5e-6)[:, -1]
    pts = []
    for time_us in (0.5, 2.0, 5.0, 15.0, 45.0):
        state = expm(a * (time_us - 0.5) * 1e-6) @ (
            at[:13] + np.linalg.solve(a, b @ unit_load)
        ) - np.linalg.solve(a, b @ unit_load)
        y = (c @ state + d @ unit_load) * 1e3
        assert (y >= lo[4] - 1e-6).all() and (y <= hi[4] + 1e-6).all()
        np.testing.assert_allclose(y, samples[time_us], atol=1e-7, rtol=1e-9)
        pts.append([time_us, *y.tolist()])
    return pts


def eval_corner(dataset, cap, local, balls, rs, step=0.025):
    cases = []
    for ball in balls:
        for high, low, l, r in sweep(dataset, rs, cap, 19.19, local, ball, step):
            cases.append((high, low, dict(core=ball, nH=l, mOhm=r)))
    return {
        k: dict(
            peak_mV=float(max(row[0][j] for row in cases)),
            dip_mV=float(max(row[1][j] for row in cases)),
            peak_case=max(cases, key=lambda r: r[0][j])[2],
            dip_case=max(cases, key=lambda r: r[1][j])[2],
        )
        for j, k in enumerate(OUTPUTS)
    }


def margin(limits, thresholds, values):
    vlow = (limits["minimum_dc"] - limits["allowed_ripple_peak"]) * 1e3 - 1.5
    vhigh = (1.155 - limits["maximum_dc"] - limits["allowed_ripple_peak"]) * 1e3 - 1.5

    def worst(choices):
        m, port, src = min(choices)
        return dict(mV=m, port=port, source_mOhm=src)

    return dict(
        monitor=worst(
            (vlow - row[k]["dip_mV"] - t * 1000, k, s)
            for s, row in values.items()
            for k, t in zip(OUTPUTS[6:], thresholds, strict=True)
        ),
        low=worst((vlow - row[k]["dip_mV"] - 1045, k, s) for s, row in values.items() for k in OUTPUTS[:6]),
        high=worst((vhigh - row[k]["peak_mV"], k, s) for s, row in values.items() for k in OUTPUTS[:6]),
    )


def generate(card=CARD):
    with ZipFile(card) as z:
        x = json.loads(z.read("Assembly/X5R/Checks/results.json"))
        assert json.loads(z.read("Checks/CAM.json"))["artwork"] == "D.2"
    assert pwm(64.9) == x["PWM_V"]["CORE"]
    thresholds = [x["monitor_V"][rail]["maximum_fall"] for rail in RAILS]
    dataset = base_data()
    curves = json.loads(CURVES.read_bytes())["parts"]
    c25 = curves[LARGE]["estimate_uF"]
    ll = curves[LOCAL]["estimate_uF"]
    balls = ["uniform"] + dataset[RAILS[0]]["targets"][5:]
    assert len(balls) == 21
    result = dict(
        artwork="D.2",
        measured=False,
        release=False,
        independent_dc=True,
        T10_expm=reference(dataset),
        limit_mA=[310, 100, 30, 60],
        total_mA=310,
        source_uF=19.19,
        ports=OUTPUTS,
        extra_mV=1.5,
        threshold_V=thresholds,
        placements=balls,
        pwm={str(r): pwm(r) for r in [64.9, 91, 100, 110, 120]},
        sets={},
    )
    for key, cap, small in [
        ("old", curves[BASE]["estimate_uF"], ll),
        ("new", c25, ll),
        ("old_low", curves[BASE]["estimate_uF"], 5),
        ("new_low", c25, 5),
    ]:
        comp = {}
        for src in (5, 35, 45):
            comp[src] = eval_corner(dataset, cap, small, balls, src)
            print(key, src, flush=True)
        params = {r: margin(limits, thresholds, comp) for r, limits in result["pwm"].items()}
        result["sets"][key] = dict(C25_uF=cap, local_uF=small, values=comp, margins=params)
        print(key, params["100"], flush=True)
    # Double the time resolution and compare acquisition at the two source extremes.
    result["checks"] = {}
    coarse = {n: v["coarse"] for n, v in json.loads(PORTS.read_bytes()).items()}
    for src in (5, 45):
        a, b, c = [
            eval_corner(ds, c25, 5, ["uniform", "U1.K8"], src, dt)
            for ds, dt in ((dataset, 0.025), (dataset, 0.0125), (coarse, 0.025))
        ]
        result["checks"][str(src)] = {
            name: max(abs(a[k][f] - q[k][f]) for k in a for f in ("peak_mV", "dip_mV"))
            for name, q in (("dt_delta_mV", b), ("mesh_delta_mV", c))
        }
    return result


if __name__ == "__main__":
    import sys

    if "--refresh-curves" in sys.argv:
        CURVES.write_text(json.dumps(sample(), indent=2, allow_nan=False) + "\n", encoding="utf8")
    DATA.write_text(json.dumps(generate(), indent=2, allow_nan=False) + "\n", encoding="utf8")
