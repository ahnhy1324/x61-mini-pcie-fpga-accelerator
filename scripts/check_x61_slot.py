"""DC + staged constant-power model of the R4.10 Mini Card, including local ground.

Run extract_x61_slot.py first. All values are SI unless a field says otherwise.
"""
import argparse
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from check_a3_ntc_aux_trim import DIV, LOADS, settings
from check_a3_ntc_inrush import cap_uF
from check_a3_ntc_slot import (
    AUXILIARY, DIVIDER, LED, MAIN, MUX_IQ, OTHER_V, OVERHEAD, SENSE_ERROR, U2, U33,
)
from check_card_core_monitor_connectivity import read_netlist
from extract_x61_slot import CARD, GND, VCC, caps

LOW, HIGH = 3.003, 3.597
U7_BIAS, CLKREQ, PERST = 100e-6, .004, 7e-6
RET = [p for p in GND if p not in ("37", "43")]
MON = ("U20.12", "U20.21")  # Ground and EP only. Pins 6, 11 and 20 are not supply returns.
CASES = {
    # Contact sets, single contact resistance, reference point, source, extra common R
    "three_min": (MAIN, RET, 0, "min", LOW, 0),
    "five_min": (VCC, GND, 0, "min", LOW, 0),
    "three_50": (MAIN, RET, .05, "min", LOW, 0),
    "five_50": (VCC, GND, .05, "min", LOW, 0),
    "three_100": (MAIN, RET, .1, "min", LOW, 0),
    "three_max": (MAIN, RET, .05, "max", HIGH, 0),
    "five_max": (VCC, GND, .05, "max", HIGH, 0),
    "typ_source": (MAIN, RET, .05, "source", 3.30, 0),
    "low_source": (MAIN, RET, .05, "source", LOW, 0),
    "low_extra": (MAIN, RET, .1, "source", LOW, .1),
    "pin24_open": (("2", "52"), RET, .05, "min", LOW, 0),
    "pin52_open": (("2", "24"), RET, .05, "min", LOW, 0),
    "pin2_open": (("24", "52"), RET, .05, "min", LOW, 0),
}


class Bus:
    """Eliminate the reference node, solve contact current sharing and restore absolute potential."""

    def __init__(self, mesh, pins, rc):
        self.labels = mesh["source"] + mesh["targets"]
        self.idx = {s: i for i, s in enumerate(self.labels)}
        t = np.pad(np.asarray(mesh["mOhm"])*.001, ((1, 0), (1, 0)))
        assert len(self.idx) == len(t) and len(mesh["source"]) == 1
        assert np.max(abs(t - t.T)) < 1e-8
        self.active = ix = np.array([self.idx["J1."+p] for p in pins])
        ones = np.ones((len(ix), 1))
        a = np.block([[t[np.ix_(ix, ix)] + rc*np.eye(len(ix)), -ones],
                      [ones.T, np.zeros((1, 1))]])
        # q = arbitrary additional current injected into copper at every node.
        # V = T @ (q + Icontact) - Vhost. Vcontact + rc * Icontact = 0.
        x = np.linalg.solve(a, np.vstack((-t[ix], -np.ones(len(t)))))
        self.i = x[:-1]
        self.v = t + t[:, ix] @ self.i - x[-1]
        assert np.max(abs(self.v[ix] + rc*self.i)) < 1e-10
        assert np.max(abs(self.i.sum(axis=0)+1)) < 1e-10

    def vec(self, entries):
        q = np.zeros(len(self.labels))
        for key, val in entries.items():
            q[self.idx[key]] = val
        return q


def read_model():
    with ZipFile(CARD) as f:
        nets, parts = read_netlist(BytesIO(f.read("Checks/net.xml")))
        assert set(nets["PERST_N"]) == {("J1", "22"), ("U7", "2"), ("R5", "1")}
        assert parts["U7"][0] == "74AUP1G07GW" and parts["R5"][0] == "560k"
        for pad in ("1", "6", "28", "48"):
            assert any(k.startswith("unconnected-") and ("J1", pad) in ns for k, ns in nets.items())
        assert ("U2", "1") in nets["SELECTED_3V3"]
        assert all(("J1", p) in nets["SLOT_3V3"] for p in VCC)
        copper = json.loads(f.read("Checks/trial-input.json"))
        rise = json.loads(f.read("Checks/R4-phases.json"))["rise_ms"]
        rev = json.loads(f.read("Checks/power-check.json"))["revision"]
        assert rev == "NTC-RAMP-R4.10"
    slot, builds, _ = settings(348000, 332000)
    limits = slot["base"]["limits"]["threshold_V"]
    voltage = builds["base"]["output_V"]
    v = np.array([voltage[k] for k in ("CORE", "IO", "AUX")])
    banks = {k: {r+".2": cap_uF(parts[r][0]) for r in rs} for k, rs in caps(nets).items()}
    totals = {k: round(sum(x.values()), 5) for k, x in banks.items()}
    assert totals == {"IO": 62.5, "CORE": 182.4, "U5": 20, "U46": 25.6}
    phases = {}
    for stage, duration in rise.items():
        aux = LOADS.sum()+2*DIV+.00027 if stage in ("U46", "steady") else .00027 if stage == "U5" else 0
        amps = np.array([0 if stage == "IO" else .310, .100, aux])
        out = amps.copy()
        decaps = {}
        if duration is not None:
            j = {"CORE": 0, "IO": 1, "U5": 2, "U46": 2}[stage]
            scale = (0.8 if stage == "U46" else 0.95)*v[j]*1.2*.001/duration
            decaps = {r: c*scale for r, c in banks[stage].items()}
            out[j] += sum(decaps.values())
        watts = np.zeros(7)
        watts[:4] = OVERHEAD/4
        watts[:3] += v*out/.70
        phases[stage] = (watts, out, amps.sum(), decaps)
    # Sensitivity if the U5 charge current persists when the U46 bank starts.
    w, out, amps, qc = phases["U46"]
    earlier = phases["U5"][3]
    both = w.copy()
    both[2] += v[2]*sum(earlier.values())/.70
    phases["overlap"] = (both, out+[0, 0, sum(earlier.values())], amps, {**earlier, **qc})
    return rev, copper, phases, limits, totals, rise


def run_case(mesh, metal, phases, limits, case):
    pos, neg, rc, point, target, extra = case
    p = Bus(mesh["SLOT_3V3"], pos, rc)
    g = Bus(mesh["GND"], neg, rc)
    balls = [j for r, j in g.idx.items() if r.startswith("U1.")]
    assert len(balls) == 85
    s, v = [np.array(metal[n]["transfer_mOhm"])*.001 for n in ("SELECTED_3V3", "VIN_PROTECTED")]
    k = np.array(metal["VIN_PROTECTED"]["sense_mOhm"]["NT8.1"])*.001
    bucks = [g.idx[n] for n in ("U3.4", "U4.4", "U5.4")]
    mi = [g.idx[n] for n in MON]
    u = g.idx["U7.3"]
    assert mesh["PERST_N"]["targets"] == ["U7.2", "R5.1"]
    # Allocate all 7 uA to the higher of the two transfer resistances.
    signal_drop = max(mesh["PERST_N"]["mOhm"][0])*.001*PERST
    result = {}
    for stage, (watts, out, ballast, decaps) in phases.items():
        volts = np.full(7, target)
        for _ in range(80):
            iv = watts/volts
            load = iv.sum()
            isel = load + AUXILIARY + LED
            qp = p.vec({"U33.3": -isel-MUX_IQ, "R134.1": -DIVIDER, "U7.5": -U7_BIAS})
            # The converters draw input current AND supply output current.
            # Their ground pins therefore carry the difference, including overhead.
            qg = g.vec({**decaps, "U20.12": iv[3]+AUXILIARY, "D1.1": LED,
                        "U33.1": MUX_IQ, "R135.2": DIVIDER, "U7.3": U7_BIAS,
                        "Q1.2": CLKREQ, "R5.2": PERST})
            qg[balls] = ballast/len(balls)
            qg[bucks] = iv[:3]-out
            card = -qp.sum()
            assert abs(qg.sum()-card-CLKREQ-PERST) < 1e-10
            dp, dg = p.v @ qp, g.v @ qg
            lo = min(dp[p.active])-max(dg[g.active])
            hi = max(dp[p.active])-min(dg[g.active])
            host = target-{"min": lo, "max": hi, "source": OTHER_V+extra*card}[point]
            feed = host+dp[0]-isel*U33-(s @ [load+AUXILIARY, LED, 0])[0]-load*U2
            updated = feed-v @ iv
            updated[:3] -= dg[bucks]
            updated[3] -= dg[mi[0]]
            assert min(updated) > 2
            if max(abs(updated-volts)) < 1e-11:
                break
            volts = updated
        else:
            raise ArithmeticError("nonconvergence")
        current = p.i @ qp
        assert min(current) > -1e-10 and abs(current.sum()-card) < 1e-10
        # Worst case over monitor ground pads. R114 and R115 form a 5.83:1 divider.
        sense = feed-k @ iv-max(dg[mi]+5.83*(dg[mi]-dg[g.idx["R115.2"]]))-SENSE_ERROR
        supply = host+dp[p.idx["U7.5"]]-dg[u]
        # Hold converter power, contact currents on VCC and host source fixed.
        # Any nonnegative distribution of the logic return is a convex combination.
        scatter = (g.v[u, balls]-np.mean(g.v[u, balls]))*ballast
        delta = dg[u]-min(dg[g.active])
        result[stage] = {
            "source_V": target if point == "source" else host,
            "pad_min_V": host+lo, "pad_max_V": host+hi,
            "card_A": card, "J1_A": dict(zip(pos, current, strict=True)),
            "GND_A": dict(zip(neg, -g.i @ qg, strict=True)),
            "U7_V": supply, "U7_min_ball_V": supply-max(scatter),
            "U7_max_ball_V": supply-min(scatter),
            "U7_GND_lift_mV": delta*1000,
            "perst_high_needed_V": 2+delta+signal_drop,
            "U5_V": updated[2] if stage in ("U5", "U46", "steady", "overlap") else None,
            "release_mV": (sense-limits["maximum_release"])*1000,
            "hold_mV": (sense-limits["maximum_fall"])*1000,
        }
    return {"pins": list(pos), "ground": list(neg), "R_contact_mOhm": rc*1000,
            "R_extra_mOhm": extra*1000, "target_V": target, "point": point, "stages": result}


def report(folder):
    revision, copper, phases, limits, totals, times = read_model()
    runs, meshes = {}, {}
    for level, key in (("coarse", "0.08"), ("fine", "0.02")):
        mesh = json.loads((folder/(level+".json")).read_bytes())
        assert mesh["revision"] == revision
        metal = copper[key]
        old = np.array(metal["SLOT_3V3"]["transfer_mOhm"])
        diff = np.array(mesh["SLOT_3V3"]["mOhm"])[:7, :7]-old
        meshes[level] = {n: {k: mesh[n][k] for k in ("vertices", "residual_A", "area_mm2", "boundary_tol_mm")}
                         for n in ("SLOT_3V3", "GND")}
        meshes[level]["supply_delta_mOhm"] = abs(diff).max()
        meshes[level]["PERST_N"] = mesh["PERST_N"]
        assert abs(diff).max() < .001
        runs[level] = {name: run_case(mesh, metal, phases, limits, cfg) for name, cfg in CASES.items()}
    delta = {field: max(abs(runs["fine"][name]["stages"][st][field] -
                            runs["coarse"][name]["stages"][st][field])
                        for name in CASES for st in phases)
             for field in ("U7_V", "U7_min_ball_V", "perst_high_needed_V", "release_mV", "card_A")}
    with ZipFile(CARD) as f:
        pre = json.loads(f.read("Checks/R4-C167.json"))
    cf = pre["inputs"]
    direct = sum(cf["A3_SLOT_uF"].values())*1.2
    selected = cf["selected_plus20_uF"]
    efuse = next(t["fast_sensitivity_mA"] for t in pre["trials"] if t["selected"])
    # Remove B1 local loads once. Preserve the 50 mA reserve. This is not a guaranteed slew.
    efuse += U7_BIAS*1000-pre["bench_local_mA"]
    initial = {"direct_plus20_uF": direct, "selected_plus20_uF": selected,
               "efuse_mA": efuse, "linear_10_90_high_mA": {
                   str(t): efuse + .8*HIGH*1000*(direct/t + selected/650)
                   for t in [10, 50, 100, 500, 1000]}}
    return {"revision": revision, "precharge_sensitivity": initial, "type": "DC scenarios, no scope captures",
            "banks_uF": totals, "rise_ms": times, "threshold_V": limits,
            "meshes": meshes, "change": delta, "cases": runs["fine"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=Path("docs/data/a3-r410-slot.json"))
    args = parser.parse_args()
    data = report(args.folder)
    print(data["change"], data["meshes"]["fine"])
    for name, case in data["cases"].items():
        rows = list(case["stages"].values())
        print(name, *(round(f(r[key] for r in rows), 6) for f, key in (
            (max,"card_A"), (min,"U7_V"), (min,"U7_min_ball_V"), (max,"U7_max_ball_V"),
            (max,"perst_high_needed_V"), (min,"release_mV"))))
    args.out.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")
