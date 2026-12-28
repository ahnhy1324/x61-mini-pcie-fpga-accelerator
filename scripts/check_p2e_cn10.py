"""P2E E.1 switched-slot steady copper screen. Run in KiCad Python with routing and fabrication deps."""

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from a3_ntc_thermal_model import analyze as thermal
from check_p2d_cn10 import (
    CARD,
    CASES,
    MODELS,
    evaluate,
    extract_card,
    model,
    phases,
    read_netlist,
    rows,
    run_case,
)
from stage_a3_p2e import EN, NEW, SEL, SENSE, SLOT

E1 = CARD.with_name("A3-NTC-RAMP-R4-P2E.zip")
GROUND = "U48.2 R185.2 U2.2 R137.2 C134.2".split()
PATHS = [
    (SLOT, "J1.48", ["D6.2"]),
    (SENSE, "D6.3", ["U48.3", "R185.1"]),
    (EN, "U48.4", ["U2.1"]),
    (SEL, "U33.2 U33.7", "U2.5 R31.1 TP33.1 U48.6 U47.6 R15.1 R136.1".split()),
]


class Gate:
    # Static stress loads. Both open-drain pullups low together, LED short.
    led = 3.597 / 4653
    divider = 16e-6
    slot_A = 20e-6
    supervisor = 20e-6
    fault = 3.597 / 9900
    status = 3.597 / 99000
    selected_A = supervisor + fault + status
    ground = {"U48.2": supervisor, "R185.2": slot_A, "U2.2": fault, "U33.1": status}

    def __init__(self, m):
        for key, source, sinks in PATHS:
            assert m[key]["source"] == source.split() and m[key]["targets"] == sinks
        self.selected = np.array(m[SEL]["mOhm"]) * 0.001
        self.sense_drop = self.slot_A * 0.001 * (m[SLOT]["mOhm"][0][0] + max(np.abs(m[SENSE]["mOhm"][0])))
        self.en_drop = 0.0005 * 0.001 * m[EN]["mOhm"][0][0]

    def drops(self, main):
        return self.selected @ [main, self.led, 0, self.supervisor, 0, self.fault, self.status]

    def metrics(self, g, dg, mux, drops):
        ref = dg[g.idx["U48.2"]]
        to_u2 = ref - dg[g.idx["U2.2"]]
        supply = mux - drops[3] - ref
        # J1.48 is specified relative to a card ground contact, not the remote supply.
        local = max(abs(ref - dg[g.active]))
        budget = local + self.sense_drop
        assert supply >= 2.25
        return dict(
            U48_V=supply,
            ground_mV=local * 1000,
            ground_host_mV=ref * 1000,
            R185_delta_mV=1000 * (dg[g.idx["R185.2"]] - ref),
            sense_drop_mV=1000 * budget,
            remaining_mV=30 - 1000 * budget,
            VF_at_boundary_mV=920 - 1000 * budget,
            EN_high_margin_mV=1000 * (0.8 * supply + to_u2 - self.en_drop - 1.223),
            EN_low_margin_mV=1000 * (0.45 - 0.3 - to_u2 - self.en_drop),
        )


def baseline(files):
    with ZipFile(CARD) as z:
        base, x = model(z)
        n0, p0 = read_netlist(BytesIO(z.read("Checks/net.xml")))
    n, p = read_netlist(BytesIO(files["Checks/net.xml"]))
    from p2e_s2 import FIT, FILTER, SLEW, verify, update_model
    from check_a3_reset_startup import schedule

    verify(p)
    update_model(x)
    base["vin_monitor_V"] = x["monitor_V"]["VIN_PROTECTED"]
    base["io_V"] = x["PWM_V"]["IO"]
    therm = (
        json.loads(files["Checks/E1.json"])["thermal"]["57k6"]["model"]
        if "Checks/E1.json" in files
        else None
    )
    if therm is None:
        with ZipFile(CARD) as z:
            therm = json.loads(z.read("Checks/thermal.json"))["57k6"]["model"]
    plan = schedule(x["monitor_V"], therm, x["PWM_V"], x["base_banks"], x["route_ns"], **SLEW)
    base["assemblies"]["X7R"]["rise_ms"]["U46"] = plan["U46_fast_ms"]
    n0[SEL].remove(("U2", "1"))
    n0[EN] = {("U2", "1")}
    del n0["unconnected-(J1-+1V5-Pad48)"]
    n0[SLOT] = {("J1", "48")}
    for ref, pins in NEW.items():
        for i, net in enumerate(pins, 1):
            n0.setdefault(net, set()).add((ref, str(i)))
    assert n == n0 and len(n) == 438 and set(p) == set(p0) | set(NEW)
    assert {ref for ref in p0 if p0[ref] != p[ref]} == {"R31", "R1", "R2"} | FIT.keys() | FILTER.keys()
    for ref in ("R1", "R2"):
        assert p[ref] == (p0[ref][0], "x61:R_0402_1005Metric_REFCLK_NoPaste", p0[ref][2])
    # Reuse only the unchanged PERST comparator and bias network. D.2 used
    # different R6 tolerance assumptions and its U4 range does not apply.
    reset = evaluate(p, n, s2=True)
    base["io_feedback_ratios"] = (2, 20 / 226)
    for key in ("U4_PWM_V", "overshoot_budget_mV", "ground_and_droop_budget_mV"):
        del reset[key], base["reset"][key]
    assert all(reset[k] == v for k, v in base["reset"].items() if k != "unpowered_resistor_model")
    base["reset"] = reset
    base["reset"]["U4_PWM_V"] = [base["io_V"][k] for k in ("minimum_dc", "maximum_dc")]
    base["reset"]["overshoot_budget_mV"] = 1000 * (1.89 - base["io_V"]["maximum_dc"])
    base["reset"]["ground_and_droop_budget_mV"] = 1000 * (base["io_V"]["minimum_dc"] - 1.8)
    assert [p[r][0].split()[0] for r in "R31 R185 R15 R136 R134 R135 R137".split()] == [
        "4.7k",
        "100k",
        "10k",
        "100k",
        "150k",
        "100k",
        "10k",
    ]
    assert p["D6"][2] == "BAV70M,315" and p["U48"][2] == "TPS3895ADRYR"
    for code, col in (("BOM", "Reference"), ("CPL", "Ref")):
        data = rows(files["Assembly/P2E-" + code + ".csv"])
        assert len(data) == 300 and {r[col] for r in data} == {r[col] for r in rows_from_card(code)} | set(
            NEW
        )
    cam = json.loads(files["Checks/CAM.json"])
    assert cam["artwork"] == "E.1" and not any(
        cam[k] for k in ("erc", "drc", "parity", "opens", "shorts", "unconnected")
    )
    return base, x["base_banks"]


def rows_from_card(code):
    with ZipFile(CARD) as z:
        return rows(z.read("Assembly/P2D-" + code + ".csv"))


def bench(m, gate, lev, loads, *, cutoff_mA=500):
    from build_b1_14 import DEST
    from build_b1_14_monitor import DEST as monitor
    from check_a3_ntc_slot import FINGERS, network

    with ZipFile(monitor.with_name("B1.14-ME.zip")) as z:
        me = json.loads(z.read("Verification/B1.14-ME.json"))
        assert me["dnp"] == ["R32", "R35", "R46"] and me["fit"]["Ref"] == "R30"
        assert len(me["unchanged"]) == 12
    with ZipFile(monitor) as z:
        checked = json.loads(z.read("Verification/B1.14-M.json"))
        assert set(checked["changed_vs_B1_14"]) == {"R28", "R29"}
        assert {"F_Cu", "In1_Cu", "In2_Cu", "B_Cu"} <= set(checked["same_plots"])
    with ZipFile(DEST) as z:
        rig = json.loads(z.read("Verification/B1.14.json"))["supply"]["mesh"]
    assert abs(sum(rig["local_ports_A"]) - 0.006) < 1e-9
    area = MODELS[lev][0]
    solve = network({str(area): m["metal"]}, rig, area, FINGERS, np.full(5, 0.075), True, gate=gate)[0]

    def amp(w):
        return solve(w, 3.361575)["total_A"] * 1000

    out = {}
    for key, (watts, *_) in loads.items():
        q = {"R7_mA": amp(watts)}
        if "+" in key:
            last = loads[key.split("+")[-1]][0]
            assert amp(watts) > 500
            # Fraction of the previous rail's charging power that can remain when the next rail starts.
            if amp(last) >= cutoff_mA:
                q["tail_at_cutoff"] = None
            else:
                lo, hi = 0.0, 1.0
                for _ in range(25):
                    mid = (lo + hi) / 2
                    if amp(last + mid * (watts - last)) >= cutoff_mA:
                        hi = mid
                    else:
                        lo = mid
                q["tail_at_cutoff"] = lo
        if cutoff_mA == 500 and "tail_at_cutoff" in q:
            q["tail_at_500mA"] = q.pop("tail_at_cutoff")
        out[key] = q
    return out


def analyze(folder, files):
    report, bank = baseline(files)
    x7 = report["assemblies"]["X7R"]
    loads = phases(bank, x7["rise_ms"])
    rigs = {}
    runs = {}
    copper = {}
    for lev in MODELS:
        m = json.loads((folder / (lev + ".json")).read_bytes())
        gate = Gate(m)
        rigs[lev] = bench(m, gate, lev, loads)
        residual = max(
            [v["residual_A"] for k, v in m.items() if k not in ("metal", "hot")]
            + [m["metal"]["VIN_PROTECTED"]["residual_A"]]
        )
        assert residual < 1e-6
        copper[lev] = dict(
            residual_A=residual,
            vertices={k: v["vertices"] for k, v in m.items() if k not in ("metal", "hot")},
            path_mOhm={k: m[k]["mOhm"] for k in (SLOT, SENSE, EN)},
            sense_trace_uV=gate.sense_drop * 1e6,
            en_trace_uV=gate.en_drop * 1e6,
        )
        runs[lev] = {}
        for name, c in CASES.items():
            r = run_case(m, loads, report, c, gate=gate)
            for stage, values in r.pop("stages").items():
                row = values.copy()
                row["pin_max_A"] = max(row.pop("J1_A").values())
                row.pop("GND_A")
                runs[lev][name + "/" + stage] = row
    fine = runs["fine"]

    def edges(data):
        result = {}
        for key in next(iter(data.values())):
            usable = {k: v[key] for k, v in data.items() if v[key] is not None}
            result[key] = {}
            for label, fn in (("min", min), ("max", max)):
                idx = fn(usable, key=usable.get)
                result[key][label] = [usable[idx], idx]
        return result

    diff = {
        key: max(abs(v[key] - runs["coarse"][k][key]) for k, v in fine.items() if v[key] is not None)
        for key in next(iter(fine.values()))
    }
    bounds = edges(fine)
    assert bounds["remaining_mV"]["min"][0] > diff["sense_drop_mV"]
    assert bounds["EN_high_margin_mV"]["min"][0] > 0 and bounds["EN_low_margin_mV"]["min"][0] > 0
    test = thermal(cold_top_ohms=4750, cold_bottom_ohms=11000, ntc_beta=(4000, 4354.11))
    return dict(
        board="P2E E.1",
        layout_revision=json.loads(files["Checks/CAM.json"])["layout_revision"],
        mpn="LFE5UM-25F-8BG381C",
        measured=False,
        release=False,
        scenarios=len(CASES),
        stages=list(loads),
        fixture="B1.14-ME",
        bench_R7=rigs,
        meshes=copper,
        X7R=x7,
        reset=report["reset"],
        stress_A=dict(
            LED=Gate.led,
            supervisor=Gate.supervisor,
            fault=Gate.fault,
            status=Gate.status,
            J1_48=Gate.slot_A,
            divider=Gate.divider,
        ),
        switch_ohm=report["switch_ohm"],
        delta=diff,
        all_cases=bounds,
        three_50=edges({k: v for k, v in fine.items() if k.startswith("three_50/")}),
        over_500mA=[k for k, v in fine.items() if v["card_A"] >= 0.5],
        warning="Conditional DC loads only. A bench limit, not an X61 current rating. Not a transient simulation.",
        cold_study=dict(
            R175=4750,
            R176=11000,
            R177=237000,
            beta_stress_K=[4000, 4354.11],
            adopted=False,
            cold_off=test["temperatures"]["cold_off"],
            cold_rearm=test["temperatures"]["cold_rearm"],
        ),
        cases=CASES,
        results={
            k: {a: round(b, 9) if b is not None else None for a, b in v.items()} for k, v in fine.items()
        },
    )


def simulate(card, folder):
    with ZipFile(card) as z:
        files = {k: z.read(k) for k in z.namelist()}
    extract_card(folder, card, extra_ground=GROUND, extra_paths=PATHS)
    return analyze(folder, files)


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        result = simulate(E1, Path(tmp))
        print(json.dumps(result["all_cases"], indent=1))
        Path("docs/data/a3-p2e-cn10.json").write_text(
            json.dumps(result, indent=1, allow_nan=False) + "\n", encoding="utf8", newline="\n"
        )
