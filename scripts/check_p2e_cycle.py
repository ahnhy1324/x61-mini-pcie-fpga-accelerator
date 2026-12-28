"""E.1 retained 3V3, startup and passive discharge. Run with KiCad Python."""

import json
import math
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pcbnew
from build_b1_14_monitor import DEST as MONITOR
from check_a3_ntc_slot import STAGES, VIN, solve_sheet
from check_a3_reset_startup import EXACT, NETS, require_pins, schedule
from check_p2d_cn10 import CASES, MODELS, PCB, model, phases, read_netlist, run_case
from check_p2e_cn10 import CARD, E1, GROUND, PATHS, Gate, baseline, bench, extract_card
from measure_p2d_charge import REFERENCE_MA
from p2e_s2 import SLEW

GND_TH = "R174.2 TH1.2 U45.4 U45.9".split()


def extract(folder, card=E1):
    extract_card(folder, card, extra_ground=GROUND + GND_TH, extra_paths=PATHS)
    path = folder / PCB
    board = pcbnew.LoadBoard(str(path))
    src, dst = STAGES[VIN]
    assert dst[4:] == [("U43", "4"), ("U45", "8"), ("TP7", "1")]
    hot = dst[:4] + [("R173", "1"), ("U45", "8"), ("R167", "1")]
    for lev, (area, _) in MODELS.items():
        f = folder / (lev + ".json")
        m = json.loads(f.read_bytes())
        a = solve_sheet(board, path, VIN, src, hot, area, sense_pads=[("NT8", "1")])
        assert a["residual"] < 1e-6
        old = m["metal"][VIN]
        assert np.allclose(np.asarray(old["transfer_mOhm"])[:4, :4], a["matrix"][:4, :4], atol=1e-6)
        m["hot"] = dict(
            sources=src,
            targets=hot,
            transfer_mOhm=a["matrix"].tolist(),
            sense_mOhm=a["sense_mOhm"],
            vertices=a["vertices"],
            residual_A=a["residual"],
        )
        f.write_text(json.dumps(m, allow_nan=False))


def inspect_pins(files):
    n, p = read_netlist(BytesIO(files["Checks/net.xml"]))
    for k, q in NETS.items():
        if k == "SELECTED_3V3":
            q = q.replace("U2.1", "U48.1 U48.6 C175.1")
        require_pins(n, k, q)
    nets = {
        **EXACT,
        "/filters/AUX_CT": "U46.9 C173.1 R184.1",
        "CARD_RUN": "U48.4 U2.1",
        "THERM_HOT_REF": "R173.2 R174.1 U45.2",
        "unconnected-(U48-CT-Pad5)": "U48.5",
        "/source_selection/RUN_SENSE": "U48.3 D6.3 R185.1",
    }
    for k, q in nets.items():
        require_pins(n, k, q, exact=True)
    require_pins(n, VIN, "R173.1 R167.1 NT8.1")
    require_pins(n, "GND", GND_TH + ["R184.2", "C173.2", "C172.2", "TP11.1"])
    for ref, mpn in dict(
        U5="TPS62825ADMQR",
        U46="TPS22997RYZR",
        U47="TPS3895ADRYR",
        C172="GRM0335C1H221GA01D",
        C173="GRM1555C1H822GE01D",
        R184="RC0402JR-0715ML",
        C144="GRM1555C1H101FA01D",
        C147="GRM1555C1H102GA01D",
        C152="GRT1555C1H131FA02D",
        C175="GRM033R61A104ME15D",
    ).items():
        assert p[ref][2] == mpn
    assert [p[r][0].split()[0] for r in "R114 R115 R173 R174".split()] == ["58.3k", "10k", "57.6k", "10k"]
    with ZipFile(MONITOR.with_name("B1.14-ME.zip")) as z:
        bn, bp = read_netlist(BytesIO(z.read("Verification/net.xml")))
        assert bp["R7"][2] == "WSLP1206R0100FEA" and bp["R30"][2] == "RT0603BRD0719K1L"
        require_pins(bn, "M_1V5", "JM1.48 R8.2 TP11.1 R30.1")
        require_pins(bn, "M_3V3", "JM1.2 R7.2 TP9.1")
        assert {("JP1", "2"), ("R7", "1"), ("TP8", "1")} in bn.values()
        assert any({("JM1", "22"), ("TP2", "1"), ("U3", "4")} <= pins for pins in bn.values())
    return nets


def decay(*, slew_nf, slew_tol):
    """Passive bound with a constant opposing leakage source. No IC discharge credit."""
    rmin = 15 * 0.95 * (1 - 65 * 0.0002)
    rmax = 15 * 1.05 * (1 + 65 * 0.0002)
    cmax = slew_nf * (1 + slew_tol) * (1 + 65 * 0.000030) + 0.010
    tau_ms = rmax * cmax
    cases = {}
    for leak in (0, 1, 5, 10):
        floor = rmax * leak / 1000
        t = None if floor >= 0.1 else tau_ms * math.log((15 - floor) / (0.1 - floor))
        cases[str(leak)] = {
            "floor_V": floor,
            "ms_to_100mV": t,
            "at_ms_mV": {
                str(ms): 1000 * (floor + (15 - floor) * math.exp(-ms / tau_ms))
                for ms in (100, 500, 1000, 1200, 1500)
            },
        }
    return {
        "rmin_Mohm": rmin,
        "rmax_Mohm": rmax,
        "cmax_nF": cmax,
        "tau_ms": tau_ms,
        "parallel_10M_min_Mohm": 1 / (1 / rmin + 0.1),
        "max_uA_15V": 15 / rmin,
        "max_uW_15V": 225 / rmin,
        "cases_nA": cases,
        "assumed_target_V": 0.10,
        "assumed_start_V": 15,
    }


def passive(r1, r2, uf):
    # Use two hard-wired paths. No credit for the thermistor, bias circuits,
    # pullups, LEDs, IC discharge or the other divider with active feedback.
    rmax = (r1 + r2) * 1.008 + 0.1
    rmin = (r1 + r2) * 0.992 - 0.1
    r = 1 / (1 / rmax + 1 / (68300 * 1.008 + 0.1))
    tau = r * uf * 1.2 / 1000
    drop = {}
    for leak in (0, 1, 3, 5, 10, 20, 25, 30, 35):
        floor = r * leak * 1e-6
        drop[str(leak)] = dict(
            floor_V=floor,
            ms_to_100mV=None if floor >= 0.1 else tau * math.log((3.597 - floor) / (0.1 - floor)),
            mV_at_1200ms=1000 * (floor + (3.597 - floor) * math.exp(-1200 / tau)),
        )
    return dict(
        ohm=[r1, r2],
        max_net_ohm=r,
        tau_ms=tau,
        limit_uA=1e5 / r,
        ratio=r2 / (r1 + r2),
        I_mA=3597 / rmin,
        heat_mW=3.597**2 * 1000 / rmin,
        cases_uA=drop,
    )


def ready(plan, rt_pf=100):
    rt = plan["RT"][str(rt_pf)]
    s = rt["stress"]
    sel = s["parts_ms"]["U33_and_U2_wait"] - 0.5
    allowance = 2 * (0.05 + 0.02 + 0.04)
    first = s["TP1_ms"] - sel + allowance
    size = 163840
    row = s["clocks"]["19.4"]
    end = row["example_ms"] - sel + allowance
    rate = 0.8 * 19.4 * 500

    def point(lag):
        start = max(sel, lag)
        return dict(
            TP1_ms=first + start,
            DONE_ms=end + start,
            room_ms=100 - end - start,
            bytes_below_100ms=max(0, math.ceil((100 - end - start) * rate + size) - 1),
        )

    guard = rt["guard_us"]
    early = plan["gate"]["early_ms"] * 1000
    tail = early - guard["U5_to_U46"]
    return dict(
        guard_us=guard,
        late_ms=s["parts_ms"],
        U33_ms=sel,
        U48_allowance_ms=allowance,
        PG_to_RAW_full_us=tail,
        CT172_early_us=early,
        residual_boundary_V=1.18 - tail * 0.37 / (220 * 0.97805),
        C172_gap_us={
            str(v): max(0, (1.18 - v) * 220 * 0.97805 / 0.37) - tail for v in (0.0, 0.1, 0.5, 0.9, 1, 1.18)
        },
        full_B=plan["full_B"],
        example_B=size,
        slow_B_ms=rate,
        read_ns=row["read40_ns"],
        full_ms=row["full_ms"] + allowance,
        latest_sense_ms=100 - end,
        cold={str(i): point(i) for i in (0, 2, 3, 3.25, 3.5, 4, 5, 10)},
        resume_if_sense_already_valid_ms=end,
        precharge=plan["precharge"],
    )


def local(g, dg, v, iv):
    # v[4] is relative to R174 ground, v[5] and v[6] still use the host return.
    s = dg[g.idx["TH1.2"]]
    h = dg[g.idx["R174.2"]]
    top = v[4] + h
    # Refer both divider inputs to R167 and TH1. Each normalized input is a
    # convex combination. Bound differences from the common-supply assumption.
    feed = abs(top - v[6])
    ref = abs(s - h)
    hi = abs(v[5] - v[6])
    lo = max(abs(s - dg[g.idx[a]]) for a in ("U45.4", "U45.9"))
    return dict(
        sensor_supply_V=v[6] - s,
        hot_upper_delta_mV=feed * 1000,
        hot_bottom_delta_mV=ref * 1000,
        feedback_delta_mV=1000 * max(hi, lo),
        hot_budget_mV=1000 * (max(feed, ref) + max(hi, lo)),
        constant_W_divider_mA=iv[4] * 1000,
    )


def screen(folder, files):
    from a3_ntc_thermal_model import analyze
    from check_a3_ntc_slot import AUXILIARY, MUX_IQ
    from check_p2d_charge import BENCH, DIV, LOADS, capacity
    from package_a3_ntc_ramp import rows

    with ZipFile(BENCH) as z:
        rigmodel = json.loads(z.read("Verification/B1.14.json"))["supply"]["mesh"]
    paths = inspect_pins(files)
    report, bank = baseline(files)
    with ZipFile(CARD) as z:
        _, x = model(z)
    from p2e_s2 import update_model
    update_model(x)
    data = json.loads(files["Checks/CN10.json"])
    assert data["fixture"] == "B1.14-ME"
    pair = json.loads(files["Checks/R173-R174.json"])
    assert len(pair["same_artwork"]) == 17
    assert [r["Fit"] for r in rows(files["Rework/PAIR-ONLY.csv"])] == [
        "RT0402BRD072K87L",
        "RT0402BRD07499RL",
    ]
    vin = bank["VIN"]["uF"]
    assert math.isclose(vin, 40.72)
    bank["mux"]["uF"] += 0.1
    source = json.loads(files["Checks/E1.json"])["thermal"]["57k6"]["model"]
    options = {}
    for code, div, therm in [
        ("default", (57600, 10000), source),
        ("pair", (2870, 499), pair["model"]),
        ("early", (49900, 10000), json.loads(files["Checks/R173-49k9.json"])["model"]),
        ("late", (71500, 10000), json.loads(files["Checks/E1.json"])["thermal"]["71k5"]["model"]),
    ]:
        rail = passive(*div, vin)
        power = rail["heat_mW"] / 1000
        plan = schedule(x["monitor_V"], therm, x["PWM_V"], bank, x["route_ns"], **SLEW)
        timing = ready(plan)
        times = report["assemblies"]["X7R"]["rise_ms"]
        loads = phases(bank, times)
        # Extra margin for the complete divider even though the total housekeeping
        # allowance may already cover the original few tens of uA.
        for w, *_ in loads.values():
            w[4] = power
        pre = timing.pop("precharge")
        # Rebuild the miscellaneous load rather than reuse D.2's indicator and divider.
        other = (
            6
            + 1000 * (MUX_IQ + Gate.divider + Gate.led + Gate.selected_A + AUXILIARY + 0.050 + 12e-6)
            + rail["I_mA"]
        )
        peak = pre["JP1_mA"] + pre["TP33_mA"] + pre["VIN_mA"] + other
        pre = dict(
            JP1_mA=pre["JP1_mA"],
            TP33_mA=pre["TP33_mA"],
            VIN_mA=pre["VIN_mA"],
            other_mA=other,
            peak_mA=peak,
            TP7_fast_V_ms=pre["TP7_fast_V_ms"],
            TP7_slow_V_ms=pre["TP7_slow_V_ms"],
        )
        meshes = {}
        for lev in MODELS:
            m = json.loads((folder / (lev + ".json")).read_bytes())
            gate = Gate(m)
            assert m["hot"]["targets"][4:] == [["R173", "1"], ["U45", "8"], ["R167", "1"]]
            m["metal"][VIN] = m["hot"]
            rig = bench(m, gate, lev, loads, cutoff_mA=REFERENCE_MA)
            samples = {}
            for name, c in CASES.items():
                for st, q in run_case(m, loads, report, c, gate=gate, thermal=local)["stages"].items():
                    samples[name + "/" + st] = q
            assert min(q["sensor_supply_V"] for q in samples.values()) > 2.667
            limits = {}
            for key in (
                "hot_upper_delta_mV",
                "hot_bottom_delta_mV",
                "feedback_delta_mV",
                "hot_budget_mV",
                "constant_W_divider_mA",
            ):
                idx = max(samples, key=lambda name: samples[name][key])
                limits[key] = [samples[idx][key], idx]
            first = rig["U46"]["R7_mA"]
            assert 0 < rig["U5+U46"]["tail_at_cutoff"] < 1
            area = MODELS[lev][0]
            bound = capacity({str(area): m["metal"]}, rigmodel, area, gate=gate, divider_W=power)
            meshes[lev] = dict(
                worst=limits,
                bound=bound,
                n=len(samples),
                bench=rig,
                vin_vertices=m["hot"]["vertices"],
                gnd_vertices=m["GND"]["vertices"],
                R7_U46_upper_mA=(first * 10.05 + 40) / 9.95,
                three_50_mA={k: samples["three_50/" + k]["card_A"] * 1000 for k in loads},
            )
        worst = max(v["worst"]["hot_budget_mV"][0] for v in meshes.values())
        extra = 0.012
        assert 2 * worst <= 1000 * extra
        available = math.floor(min(v["bound"]["buck_out_mW"] for v in meshes.values()))
        base = 310 * 1.155 + 100 * 1.89
        joint = (available - base - 2625 * (0.00027 + sum(LOADS) + 2 * DIV)) / 2.625
        slope = (REFERENCE_MA - other - pre["JP1_mA"] - pre["TP33_mA"]) / (vin * 1.2)
        rise = dict(
            TP7=math.ceil(800 * 3.45 / slope),
            TP9=math.ceil(960 * 38.6 * 1.89**2 / (available - 189)),
            TP8=math.ceil(960 * 182.4 * 1.155**2 / (available - base)),
            C18_1=math.ceil(960 * 20 * 2.625**2 / (available - base - 2625 * 0.00027)),
            TP10=math.ceil(960 * 20.6 * 2.625 / joint),
        )
        assert joint > 0
        stress = analyze(
            hot_divider_top_ohms=div[0], hot_divider_bottom_ohms=div[1], rt_heat=True, hot_extra_v=extra
        )
        options[code] = dict(
            rise_us=rise,
            available_mW=available,
            joint_mA=joint,
            rail=rail,
            precharge=pre,
            timing=timing,
            mesh=meshes,
            thermal=therm["temperatures"],
            stress_mV=1000 * extra,
            stress=stress,
        )
    return dict(
        scope="DC sheet model and sensitivity examples only. Not measurements or guaranteed transients.",
        board="P2E E.1",
        layout_revision=data["layout_revision"],
        fixture="B1.14-ME",
        release=False,
        measured=False,
        nets=paths,
        vin_uF=vin,
        mux_uF=bank["mux"]["uF"],
        C173=decay(**SLEW),
        slew=SLEW,
        R7_model_mA=REFERENCE_MA,
        options=options,
    )


def pair_location(files):
    from package_a3_ntc_ramp import rows

    loc = rows(files["Rework/PAIR-ONLY.csv"])
    assert [(r["Reference"], float(r["PosX_mm"]), float(r["PosY_mm"])) for r in loc] == [
        ("R173", 128.94, -95.74),
        ("R174", 127.645, -99.71),
    ]
    s = files["Rework/R173-location.svg"].decode()
    for before, after in [
        ("A3 NTC underside R173 rework", "E.1 paired divider for the bench"),
        (
            "E.1   /   R173 thermal trip setting",
            "E.1   /   Faster input discharge    •    Bench trial only",
        ),
        ("Only replace R173", "Replace and check both resistors together"),
        (
            "Control     57.6 kΩ     59.8 °C off     49.8 °C restart",
            "R173     57.6 kΩ   →   2.87 kΩ       RT0402BRD072K87L",
        ),
        (
            "Later        71.5 kΩ     65.6 °C off     55.5 °C restart",
            "R174     10 kΩ      →   499 Ω          RT0402BRD07499RL",
        ),
        (
            "Earlier     49.9 kΩ     56.1 °C off     46.0 °C restart",
            "Never power a board with only one part changed.",
        ),
        (
            "See P2E-limits.md for part numbers. Keep R172 and R174.",
            "Keep R172 at 464 kΩ. Read P2E-cycle.md before testing.",
        ),
        ("Check the neighboring parts", "KiCad coordinates   /   B.Cu"),
        (
            "R173 center    1.06 mm from the edge",
            "R173       X 128.940       Y 95.740 mm      •    vertical",
        ),
        (
            "KiCad XY         128.940, 95.740 mm    /    B.Cu",
            "R174       X 127.645       Y 99.710 mm      •    horizontal",
        ),
        (
            "C151      0.81 mm body gap     /     0.480 mm mask gap",
            "Disconnect all power, USB-C and the host cable.",
        ),
        (
            "U45       0.60 mm body gap     /     0.645 mm mask gap",
            "Measure both parts individually before fitting.",
        ),
        ("Check thermal margin before substitution", "Recheck thermal protection and restart"),
        (
            "Allow for sensor lag, error and heating after shutdown.",
            "Nominal TH1 cutoff 59.79 °C     /     Restart 49.73 °C",
        ),
        (
            "Earlier 16.30 °C     /     Control 12.35 °C     /     Later 6.15 °C",
            "Check TP7 discharge separately from U46 timing.",
        ),
        (
            "Sensor setpoints are nominal. Junction design target ≤ 75 °C.",
            "Restore both original parts before any temperature adjustment.",
        ),
    ]:
        assert s.count(before) == 1, before
        s = s.replace(before, after)
    return s.replace(
        "</svg>",
        '<rect x="210" y="548" width="150" height="78" rx="8" stroke="#ff975e" stroke-width="4" fill="none"/><path d="M361 585 H390" stroke="#ff975e" stroke-width="3"/><text x="397" y="592" font-family="Segoe UI" fill="#fff" font-weight="700" font-size="18">R174</text></svg>',
    ).encode()


def add_cycle(files, folder):
    from measure_p2e_cycle import HEADER

    data = screen(folder, files)
    files["Rework/PAIR-ONLY.svg"] = pair_location(files)
    files["Checks/Cycle.json"] = (json.dumps(data, indent=1, allow_nan=False) + "\n").encode()
    files["Checks/P2E-cycle.csv"] = (",".join(HEADER) + "\n").encode()
    for f in ("measure_p2e_cycle", "test_p2e_cycle"):
        files["Checks/" + f + ".py"] = Path("scripts", f + ".py").read_bytes()
    files["P2E-cycle.md"] = Path("docs/manufacturing/a3-p2e-cycle.md").read_bytes()


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp, ZipFile(E1) as z:
        files = {k: z.read(k) for k in z.namelist()}
        extract(Path(tmp))
        add_cycle(files, Path(tmp))
        Path("docs/data/a3-p2e-cycle.json").write_bytes(files["Checks/Cycle.json"])
