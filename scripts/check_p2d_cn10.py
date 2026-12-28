"""Recalculate the X61 CN10 contact, power and reset envelope for P2D D.2 only."""

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pcbnew
from a3_reset_limits import evaluate
from check_a3_ntc_aux_trim import DIV, LOADS
from check_a3_ntc_slot import (
    AUXILIARY,
    DIVIDER,
    LED,
    MUX_IQ,
    OTHER_V,
    OVERHEAD,
    PCB,
    SENSE_ERROR,
    U2,
    U33,
    extract,
)
from check_a3_reset_startup import schedule
from check_card_core_monitor_connectivity import read_netlist
from check_x61_slot import CASES, MON, Bus
from extract_a3_ntc_aux import MODELS, ground_rows, solve
from extract_x61_slot import GND, VCC, caps
from package_a3_ntc_ramp import rows
from stage_b1_14 import CARD


def extract_card(folder, card=CARD, *, extra_ground=(), extra_paths=()):
    folder.mkdir(parents=True, exist_ok=True)
    with ZipFile(card) as z:
        path = Path(z.extract(PCB, folder))
        z.extract(PCB.replace("kicad_pcb", "kicad_pro"), folder)
        b = pcbnew.LoadBoard(str(path))
        xml = z.read("Checks/net.xml")
        n, p = read_netlist(BytesIO(xml))
        balls = [r for r in ground_rows(xml) if r.startswith("U1.")]
        pads = (
            ["J1." + p for p in GND[1:]]
            + "U3.4 U4.4 U5.4 U7.2 U9.2 U20.12 U20.21 U33.1 R115.2 R135.2 D1.1 Q1.2 R4.2 R7.2 R138.2".split()
            + list(extra_ground)
            + balls
            + [r + ".2" for rs in caps(n).values() for r in rs]
        )
        io = (
            ["U7.1", "U9.5", "R6.1", "TP9.1", "R183.1"]
            + sorted("U1." + p for r, p in n["IO_1V8"] if r == "U1")
            + [r + ".1" for r in caps(n)["IO"]]
        )
        supply = ["J1." + k for k in VCC] + ["R134.1", "C134.1", "Q1.1"]
        paths = [
            ("GND", "J1.4", pads),
            *extra_paths,
            ("SLOT_3V3", "U33.3", supply),
            ("IO_1V8", "L1.2", io),
            ("PERST_N", "J1.22", ["R5.1"]),
            ("PERST_BIAS", "U7.4", "R5.2 R4.1 R183.2".split()),
        ]
        for net, src, targets in paths:
            group = src.split() + targets
            assert len(set(group)) == len(group)
            for pin in group:
                assert tuple(pin.split(".")) in n[net], (pin, net)
        metal = extract(b, path)
        for level, (area, tol) in MODELS.items():
            data = {"metal": metal[str(area)]}
            for net, src, targets in paths:
                print(level, net, flush=True)
                data[net] = solve(b, path, net, src, " ".join(targets), area, tol if net == "GND" else 0)
            (folder / (level + ".json")).write_text(json.dumps(data, allow_nan=False))


CLKREQ = 0.004
PERST = 10e-6
IQ = 0.0001
U9 = 0.005
BIAS = 0.000003
STEPS = ("IO", "CORE", "U5", "U46", "steady", "IO+CORE", "CORE+U5", "U5+U46")


def model(z):
    n, p = read_netlist(BytesIO(z.read("Checks/net.xml")))
    x = json.loads(z.read("Assembly/X5R/Checks/results.json"))
    therm = json.loads(z.read("Checks/thermal.json"))["57k6"]["model"]
    cam = json.loads(z.read("Checks/CAM.json"))
    assert (cam["pcb_revision"], cam["artwork"], cam["installed"]) == ("R4.10-P2D", "D.2", 296)
    assert not any(cam[k] for k in ("erc", "drc", "parity", "opens", "shorts", "unconnected"))
    assert p["U7"][2] == "TLV4041R5DBVR" and p["U2"][2] == "TPS259470ARPWR"
    assert p["R173"][0].startswith("57.6k")
    assert {("R4", "2"), ("U7", "2"), ("Q1", "2")} <= n["GND"]
    assert ("Q1", "1") in n["SLOT_3V3"]
    assert {pin for r, pin in n["SLOT_3V3"] if r == "J1"} == set(VCC)
    assert {pin for r, pin in n["GND"] if r == "J1"} == set(GND)
    assert any(k.startswith("unconnected-") and vals == {("U7", "3")} for k, vals in n.items())
    expected = {
        "PERST_N": "J1.22 R5.1",
        "PERST_BIAS": "R4.1 R5.2 R183.2 U7.4",
        "PERST_1V8_N": "U1.R1 U7.5",
        "/CLKREQ_N": "J1.7 Q1.3",
        "/HOST_TX_N": "J1.31 U1.Y6",
        "/HOST_TX_P": "J1.33 U1.Y5",
        "/HOST_RX_N": "J1.23 C2.2",
        "/HOST_RX_P": "J1.25 C1.2",
        "/FPGA_TX_N": "C2.1 U1.W5",
        "/FPGA_TX_P": "C1.1 U1.W4",
        "/REFCLK_N": "J1.11 C4.1 R2.1",
        "/REFCLK_P": "J1.13 C3.1 R1.1",
        "/CLK_AC_N": "C4.2 U1.Y12",
        "/CLK_AC_P": "C3.2 U1.Y11",
    }
    for net, pins in expected.items():
        assert {r + "." + pin for r, pin in n[net]} == set(pins.split()), net
    for key, col in (("BOM", "Reference"), ("CPL", "Ref")):
        mounted = {r[col] for r in rows(z.read("Assembly/P2D-" + key + ".csv"))}
        assert not mounted & {"R1", "R2"}
        assert set("C1 C2 C3 C4 U7 Q1 U1 R4 R5 R183 R173 U2".split()) <= mounted
    base = evaluate(p, n)
    out = {
        "card": CARD.name,
        "revision": cam["pcb_revision"],
        "artwork": cam["artwork"],
        "measured": False,
        "release": False,
        "signals": expected,
        "DNP": ["R1", "R2"],
        "slot_VCC": VCC,
        "slot_GND": GND,
        "reset": base,
        "U7": p["U7"][2],
        "U2": p["U2"][2],
        "vin_monitor_V": x["monitor_V"]["VIN_PROTECTED"],
        "io_V": x["PWM_V"]["IO"],
        "common_drop_V": OTHER_V,
        "switch_ohm": [U33, U2],
        "assemblies": {},
    }
    for opt, key in [("X7R", "base_banks"), ("X5R", "banks")]:
        bank = x[key]
        plan = schedule(x["monitor_V"], therm, x["PWM_V"], bank, x["route_ns"])
        times = dict.fromkeys(["IO", "CORE", "U5"], 0.75 * 0.8 / 0.95)
        times["U46"] = plan["U46_fast_ms"]
        for rail, refs in caps(n).items():
            assert set(refs) == set(bank[rail]["parts"])
            assert abs(sum(bank[rail]["parts"].values()) - bank[rail]["uF"]) < 1e-8
        out["assemblies"][opt] = {"rise_ms": times, "uF": {k: bank[k]["uF"] for k in times}}
    return out, x


def phases(bank, times):
    result = {}
    v = np.array([1.155, 1.89, 2.625])
    for name in STEPS:
        stage = name.split("+")[-1]
        aux = (
            LOADS.sum() + 2 * DIV + 0.00027
            if stage in ("U46", "steady")
            else 0.00027
            if stage == "U5"
            else 0
        )
        amps = np.array([0 if stage == "IO" else 0.310, 0.1, aux])
        out = amps.copy()
        decaps = {}
        for rail in name.split("+"):
            if rail == "steady":
                continue
            j = {"CORE": 0, "IO": 1, "U5": 2, "U46": 2}[rail]
            scale = 0.8 * v[j] * 0.0012 / times[rail]
            q = {r + ".2": c * scale for r, c in bank[rail]["parts"].items()}
            assert not set(q) & set(decaps)
            decaps.update(q)
            out[j] += sum(q.values())
        watts = np.zeros(7)
        watts[:4] = OVERHEAD / 4
        watts[:3] += out * v / 0.70
        result[name] = (watts, out, amps.sum(), decaps)
    return result


def io_loss(mesh, decaps):
    """Bound positive IO copper drop over all nonnegative U1 IO current splits."""
    t = mesh["targets"]
    inds = [i for i, key in enumerate(t) if key.startswith("U1.")]
    y = np.zeros((len(t), len(inds)))
    for i, key in enumerate(t):
        if key.startswith("C"):
            y[i] = decaps.get(key[:-1] + "2", 0)
    y[t.index("U7.1")] = IQ
    y[t.index("U9.5")] = U9
    y[t.index("R183.1")] = BIAS
    y[inds, np.arange(len(inds))] = 0.1 - IQ - U9 - BIAS
    a = np.array(mesh["mOhm"]) * 0.001 @ y
    return a[[t.index("U7.1"), t.index("R183.1")]] - a[t.index("R6.1")]


def run_case(mesh, loads, report, case, *, gate=None, thermal=None):
    pos, neg, rc, point, target, extra = case
    p = Bus(mesh["SLOT_3V3"], pos, rc)
    g = Bus(mesh["GND"], neg, rc)
    metal = mesh["metal"]
    balls = [j for r, j in g.idx.items() if r.startswith("U1.")]
    assert len(balls) == 85
    s, v = [np.array(metal[n]["transfer_mOhm"]) * 0.001 for n in ("SELECTED_3V3", "VIN_PROTECTED")]
    k = np.array(metal["VIN_PROTECTED"]["sense_mOhm"]["NT8.1"]) * 0.001
    bucks = [g.idx[n] for n in ("U3.4", "U4.4", "U5.4")]
    mi = [g.idx[n] for n in MON]
    u = g.idx["U7.2"]
    limits = report["vin_monitor_V"]
    io = report["io_V"]
    result = {}
    led, divider = (LED, DIVIDER) if gate is None else (gate.led, gate.divider)
    extra_return = {} if gate is None else gate.ground
    extra_draw = 0 if gate is None else gate.selected_A
    other_rail = 0 if gate is None else gate.slot_A
    for stage, (watts, out, ballast, decaps) in loads.items():
        volts = np.full(7, target)
        for _ in range(80):
            iv = watts / volts
            load = iv.sum()
            isel = load + AUXILIARY + led + extra_draw
            qp = p.vec({"U33.3": -isel - MUX_IQ, "R134.1": -divider})
            qg = g.vec(
                {
                    **decaps,
                    "U20.12": iv[3] + AUXILIARY,
                    "D1.1": led,
                    "U33.1": MUX_IQ,
                    "R135.2": divider,
                    "U7.2": IQ,
                    "U9.2": U9,
                    "Q1.2": CLKREQ,
                    "R4.2": PERST + BIAS,
                }
            )
            for ref, amps in extra_return.items():
                qg[g.idx[ref]] += amps
            if thermal:
                qg[g.idx['R174.2']] += iv[4]
            qg[balls] = (ballast - IQ - U9 - BIAS) / len(balls)
            qg[bucks] = iv[:3] - out
            card = -qp.sum()
            assert abs(qg.sum() - card - CLKREQ - PERST - other_rail) < 1e-10
            dp, dg = p.v @ qp, g.v @ qg
            lo = min(dp[p.active]) - max(dg[g.active])
            hi = max(dp[p.active]) - min(dg[g.active])
            host = target - {"min": lo, "max": hi, "source": OTHER_V + extra * card}[point]
            mux = host + dp[0] - isel * U33
            drops = s @ [load + AUXILIARY, led, 0] if gate is None else gate.drops(load + AUXILIARY)
            feed = mux - drops[0] - load * U2
            updated = feed - v @ iv
            updated[:3] -= dg[bucks]
            updated[3] -= dg[mi[0]]
            if thermal:
                updated[4] -= dg[g.idx['R174.2']]
            assert min(updated) > 2
            if max(abs(updated - volts)) < 1e-11:
                break
            volts = updated
        else:
            raise ArithmeticError("nonconvergence")
        current = p.i @ qp
        assert min(current) > -1e-10 and abs(current.sum() - card) < 1e-10
        sense = feed - k @ iv - max(dg[mi] + 5.83 * (dg[mi] - dg[g.idx["R115.2"]])) - SENSE_ERROR
        ref = dg[bucks[1]]
        a, b = report.get("io_feedback_ratios", (2.05, 20.5 / 523))
        offset = ref - dg[u] + a * (ref - dg[g.idx["R7.2"]]) + b * (ref - dg[g.idx["R138.2"]])
        loss = io_loss(mesh["IO_1V8"], decaps)
        # The IO rail is outside the static comparator model until it has settled.
        regulated = "IO" not in stage
        local = io["minimum_dc"] - io["allowed_ripple_peak"] + offset - loss.max(axis=1)
        high = io["maximum_dc"] + io["allowed_ripple_peak"] + offset - loss.min(axis=1)
        result[stage] = {
            "source_V": target if point == "source" else host,
            "pad_min_V": host + lo,
            "pad_max_V": host + hi,
            "card_A": card,
            "J1_A": dict(zip(pos, current, strict=True)),
            "GND_A": dict(zip(neg, -g.i @ qg, strict=True)),
            "U7_min_V": local[0] if regulated else None,
            "U7_max_V": high[0] if regulated else None,
            "bias_min_V": local[1] if regulated else None,
            "bias_max_V": high[1] if regulated else None,
            "U7_contact_mV": max(abs(dg[g.active] - dg[u])) * 1000,
            "U7_host_mV": dg[u] * 1000,
            "R4_delta_mV": (dg[g.idx["R4.2"]] - dg[u]) * 1000,
            "U5_V": updated[2] if stage.split("+")[-1] in ("U5", "U46", "steady") else None,
            "release_mV": (sense - limits["maximum_release"]) * 1000,
            "hold_mV": (sense - limits["maximum_fall"]) * 1000,
        }
        if gate is not None:
            result[stage].update(gate.metrics(g, dg, mux, drops))
        if thermal:
            result[stage].update(thermal(g, dg, updated, iv))
    return {
        "pins": list(pos),
        "ground": list(neg),
        "R_contact_mOhm": rc * 1000,
        "R_extra_mOhm": extra * 1000,
        "target_V": target,
        "point": point,
        "stages": result,
    }


def minimum_rise(mesh, bank, times, report, case):
    # Equality with the first bench stop level. There is no margin at equality.
    def current(rail, ms):
        demands = phases(bank, {**times, rail: ms})
        return run_case(mesh, {rail: demands[rail]}, report, case)["stages"][rail]["card_A"]

    result = {}
    for rail in times:
        lo, hi = times[rail] * 0.45, 100.0
        if current(rail, hi) >= 0.5:
            result[rail] = None
            continue
        if current(rail, lo) < 0.5:
            # No boundary in the sweep. Avoid extrapolating into converter current limit.
            result[rail] = {"below_sweep_us": lo * 1000}
            continue
        for _ in range(24):
            mid = (lo + hi) / 2
            if current(rail, mid) > 0.5:
                lo = mid
            else:
                hi = mid
        result[rail] = {"equality_us": hi * 1000}
    return result


def analyze(folder):
    with ZipFile(CARD) as z:
        report, x = model(z)
    meshes = {lev: json.loads((folder / (lev + ".json")).read_bytes()) for lev in MODELS}
    report["copper"] = {}
    for lev, m in meshes.items():
        md = {
            n: {k: r[k] for k in ("vertices", "residual_A", "area_mm2", "boundary_tol_mm")}
            for n, r in m.items()
            if n != "metal"
        }
        for n in ("SELECTED_3V3", "VIN_PROTECTED"):
            md[n] = {k: m["metal"][n][k] for k in ("vertices", "residual_A")}
        assert max(v["residual_A"] for v in md.values()) < 1e-6
        delta = abs(np.array(m["SLOT_3V3"]["mOhm"])[:7, :7] - m["metal"]["SLOT_3V3"]["transfer_mOhm"]).max()
        assert delta < 0.001
        md["input_repeat_mOhm"] = delta
        md["input_line_mOhm"] = m["PERST_N"]["mOhm"][0][0]
        md["bias_max_mOhm"] = np.max(np.abs(m["PERST_BIAS"]["mOhm"]))
        # Sum of absolute currents at the three bias resistors below 30 uA.
        md["signal_loss_uV"] = 1000 * (PERST * md["input_line_mOhm"] + 30e-6 * md["bias_max_mOhm"])
        assert md["signal_loss_uV"] < 2
        report["copper"][lev] = md
    for opt, key in [("X7R", "base_banks"), ("X5R", "banks")]:
        assembly = report["assemblies"][opt]
        times = assembly["rise_ms"]
        load = phases(x[key], times)
        sims = {
            lev: {name: run_case(m, load, report, c) for name, c in CASES.items()}
            for lev, m in meshes.items()
        }
        assembly["cases"] = fine = sims["fine"]
        assembly["max_mesh_delta"] = {
            k: max(
                abs(r[k] - sims["coarse"][name]["stages"][stage][k])
                for name, config in fine.items()
                for stage, r in config["stages"].items()
                if r[k] is not None
            )
            for k in (
                "card_A",
                "U7_min_V",
                "U7_max_V",
                "R4_delta_mV",
                "release_mV",
                "U7_contact_mV",
                "U5_V",
            )
        }
        assert assembly["max_mesh_delta"]["release_mV"] < 1
        for name in ("typ_source", "three_50", "low_source", "low_extra", "five_50"):
            fine[name]["at_500_mA"] = minimum_rise(meshes["fine"], x[key], times, report, CASES[name])
        all_rows = [r for config in fine.values() for r in config["stages"].values()]
        valid = [r for r in all_rows if r["U7_min_V"] is not None]
        b = assembly["bounds"] = {
            "supply_min_V": min(r["U7_min_V"] for r in valid),
            "supply_max_V": max(r["U7_max_V"] for r in valid),
            "bias_min_V": min(r["bias_min_V"] for r in valid),
            "bias_max_V": max(r["bias_max_V"] for r in valid),
            "connector_mV": max(r["U7_contact_mV"] for r in all_rows),
            "R4_mV": max(abs(r["R4_delta_mV"]) for r in all_rows),
            "host_mV": max(abs(r["U7_host_mV"]) for r in all_rows),
        }
        assert (
            max(b["supply_max_V"], b["bias_max_V"]) < 1.89
            and min(b["supply_min_V"], b["bias_min_V"]) > 1.80
        )
        assert (
            b["connector_mV"] + 0.002 < report["reset"]["contact_GND_mV"]
            and b["R4_mV"] + 0.002 < report["reset"]["R4_GND_mV"]
        )
        print(opt, b, assembly["max_mesh_delta"])
    return report


def write_report(folder, output):
    extract_card(folder)
    output.write_text(json.dumps(analyze(folder), indent=2, allow_nan=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    import argparse
    from tempfile import TemporaryDirectory

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    with TemporaryDirectory() as folder:
        write_report(Path(folder), cli.parse_args().output)
