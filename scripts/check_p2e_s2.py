"""S2 bench limits, switch tolerances, two independently loaded bead networks."""
import json
from itertools import product
from zipfile import ZipFile

import numpy as np
from check_a3_ntc_aux_trim import pulse
from check_a3_ntc_aux_pdn import ac
from check_a3_pdn_options import BEADS
from check_p2e_cycle import CARD, model, schedule, ready, phases, Gate, bench
from p2e_resistance import DATA, PORTS, aux_mesh, RAILS
from p2e_s2 import update_model


def pdn():
    ports = json.loads(PORTS.read_bytes())
    limits = json.loads((DATA / "p2e-resistance.json").read_bytes())["results"]["S2"]
    jw = 2j * np.pi * 2.2e6

    def model_z(key):
        r, l, c, dc = BEADS[key]["ac"]
        return dc + 1 / (1 / r + 1 / (jw * l * 1e-9) + jw * c * 1e-12)

    corners = {}
    count = 0
    transfer = {}
    for level, scale in product(("coarse", "fine"), (0.5, 1)):
        m = aux_mesh({k: v[level] for k, v in ports.items()}, scale)
        if level == "fine" and scale == 1:
            for code, a, b in [("S1", "S121", "S121"), ("S2", "Y600", "S121"), ("both60", "Y600", "Y600")]:
                transfer[code] = ac(m, [model_z(a), model_z(b)], 0)
        left = product((3, 7), (13, 39), (80, 180), (0.004, 0.025))
        right = product((3, 7), (15, 65), (180, 390), (0.004, 0.025))
        for a, b in product(left, right):
            out = pulse(m, *zip(a, b), edge=0.1)
            count += 1
            for i, rail in enumerate(RAILS[5:]):
                for j, signal in enumerate(("unload", "load", "sense_dip")):
                    key = rail + "/" + signal
                    if key not in corners or out[i, j] > corners[key]["mV"]:
                        corners[key] = dict(mV=float(out[i, j]), mesh=level, copper_scale=scale, FB1=a, FB2=b)
    for n in RAILS[5:]:
        q = limits["margin_mV"][n]
        high = corners[n + "/unload"]
        high["remaining_mV"] = q["upper"] - high["mV"]
        assert high["remaining_mV"] > 0
        # Use the worst *total* static detection drop as an additional ground/signal allowance.
        rail = limits["monitor_V"][n]
        allowance = 1000 * rail["minimum_fall"] - 2375 - q["detect"]
        low = limits["PWM_V"]["AUX"]["minimum_dc"] * 1000 - 8 - allowance
        drop = corners[n + "/load"]
        drop["remaining_mV"] = low - drop["mV"] - 2375
        # DC ball/monitor spread does not bound the regulator/ball return.
        # Charge the full DC release path again for a separate conservative floor.
        margin = 1000 * (limits["PWM_V"]["AUX"]["minimum_dc"] - rail["maximum_release"]) - 8 - q["release"]
        drop["double_counted_DC_floor_mV"] = low - drop["mV"] - margin
        assert drop["double_counted_DC_floor_mV"] > 2375
    return dict(count=count, corner_units=["uF", "mOhm", "nH", "ohm"], edge_us=0.1,
                cases=corners, AC_2p2MHz=transfer)


def timing(folder):
    with ZipFile(CARD) as z:
        _, x = model(z)
    update_model(x)
    c = json.loads((DATA / "a3-p2e-cycle.json").read_bytes())["options"]["default"]
    therm = json.loads((DATA / "a3-p2e.json").read_bytes())["thermal"]["57k6"]["model"]
    m = json.loads((folder / "fine.json").read_bytes())
    m["metal"]["VIN_PROTECTED"] = m["hot"]
    out = {}
    for nf, tol in [(6.8, 0.02), (8.2, 0.02), (9.1, 0.05), (10.0, 0.05)]:
        plan = schedule(x["monitor_V"], therm, x["PWM_V"], x["base_banks"], x["route_ns"],
                        slew_nf=nf, slew_tol=tol)
        t = ready(plan)
        tr = plan["U46_fast_ms"]
        times = dict.fromkeys(["CORE", "IO", "U5"], 0.75 * 0.8 / 0.95)
        times["U46"] = tr
        loads = phases(x["base_banks"], times)
        for w, *_ in loads.values():
            w[4] = c["rail"]["heat_mW"] / 1000
        amps = bench(m, Gate(m), "fine", loads)["U46"]["R7_mA"]
        u46 = sum(t["late_ms"][k] for k in ("U46_to_10", "U46_from_10"))
        q = t["cold"]
        out[str(nf)] = dict(tolerance=tol, rise_fast_ms=tr, U46_slow_ms=u46, R7_mA=amps,
                            R7_upper_mA=(amps * 10.05 + 40) / 9.95,
                            DONE_3p5_ms=q["3.5"]["DONE_ms"], DONE_5_ms=q["5"]["DONE_ms"],
                            DONE_5_extra10_ms=q["5"]["DONE_ms"] + u46 * 0.10)
    assert out["6.8"]["R7_upper_mA"] > 500 > out["8.2"]["R7_upper_mA"]
    assert out["8.2"]["DONE_5_extra10_ms"] < 100
    return out


def run(folder):
    return dict(measured=False, release=False, assembly="S2", pdn=pdn(), timing=timing(folder))


if __name__ == "__main__":
    from pathlib import Path
    import sys
    data = run(Path(sys.argv[1]))
    (DATA / "p2e-s2-checks.json").write_text(json.dumps(data, indent=1, allow_nan=False) + "\n",
                                             encoding="utf8", newline="\n")
