"""Power-up demand at B1.11 R7 and the X61 contacts for the actual A3 NTC builds.

Run in the repository root with KiCad Python, routing and fabrication libraries.
A piecewise-linear ramp screen and static source resistance are not a switching
simulation. We report unconstrained demand, never clamp it to make a limit pass.
"""

import csv
import json
import math
import sys
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import shapely
from check_a3_ntc_cam_connectivity import MM, Flash, GerberFile, Line, shape
from check_a3_ntc_slot import (
    AUXILIARY,
    B1_LOCAL,
    DIVIDER,
    EFF,
    FINGERS,
    LED,
    LOADS,
    MAIN,
    MUX_IQ,
    OTHER_V,
    OVERHEAD,
    STAGES,
    limits,
    network,
)
from check_a3_pcie_startup import (
    A3_NTC_QUOTE,
    B1_11,
    B1_PREFIX,
    audit,
    dnp_refs,
    require_pins,
)
from check_card_core_monitor_connectivity import read_netlist

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/data"
FAST = A3_NTC_QUOTE.with_name("A3-NTC-330PF-TIMING-TRIAL.zip")
STEPS = ("IO", "CORE", "AUX")
ORDER = ("CORE", "IO", "AUX")
RAILS = {
    "IO": ["IO_1V8"],
    "CORE": ["CORE_1V1", "SERDES_1V1", "RX_1V1", "TX_1V1"],
    "AUX": ["RAW_2V5", "AUX_2V5", "SERDES_2V5"],
}
LOAD = dict(zip(ORDER, LOADS, strict=True))
BUDGET = 0.500
DIELECTRIC = "CL10A226MPCNUBE"
FEEDS = {"B1": (3.3165, 55, True), "B1_75": (3.3165, 75, True), "CN10": (3.003, 50, False)}
PROFILES = {"nominal": (1.0, 1.0), "bias_22u": (1.0, 1.0), "plus20": (1.2, 1.0), "rapid": (1.2, 0.75)}


def table(f, k, col):
    rows = list(csv.DictReader(StringIO(f.read(k).decode("utf-8-sig"))))
    data = {r[col]: r for r in rows}
    assert len(rows) == len(data)
    return data


def cap_uF(text):
    token = text.split()[0].removesuffix("F")
    return float(token[:-1]) * {"p": 1e-6, "n": 0.001, "u": 1}[token[-1]]


def inventory(nets, parts, bom, cpl, dnp, rails, *, rig=False):
    data = {}
    for n in rails:
        rows = {}
        for ref, pin in sorted(nets[n]):
            if not ref.startswith("C"):
                continue
            assert pin == "1"
            if (ref, "2") not in nets["GND"]:
                assert (ref, n) in (("C6", "IO_1V8"), ("C10", "CORE_1V1"), ("C15", "RAW_2V5"))
                continue
            value, _, mpn = parts[ref]
            assert ref not in dnp and not bom[ref]["DNP"] and value == bom[ref]["Value"] == cpl[ref]["Val"]
            order = bom[ref]["MPN" if rig else "Quote MPN"]
            assert order and (not mpn or order == mpn)
            rows[ref] = {"uF": cap_uF(value), "mpn": order}
        data[n] = {"parts": rows, "uF": round(sum(s["uF"] for s in rows.values()), 6)}
    return data


def check_card(pkg, prefix):
    with ZipFile(pkg) as f:
        xml = f.read(prefix + "Checks/net.xml")
        nets, parts = read_netlist(BytesIO(xml))
        bom = table(f, prefix + "Assembly/A3-NTC-BOM-QUOTATION.csv", "Reference")
        cpl = table(f, prefix + "Assembly/A3-NTC-CPL-QUOTATION.csv", "Ref")
        dnp = dnp_refs(xml)
        assert len(nets) == 429 and len(bom) == len(cpl) == 286 and set(bom) == set(cpl)
        u1 = bom["U1"]["Quote MPN"]
        assert parts["U1"][2] == u1 == ("LFE5UM-25F-7BG381I" if prefix else "LFE5UM-25F-8BG381C")
        drc_name, erc_name = ("drc", "erc") if pkg == A3_NTC_QUOTE else ("DRC", "ERC")
        drc = json.loads(f.read(prefix + "Checks/" + drc_name + ".json"))
        assert not any(drc[k] for k in ("unconnected_items", "schematic_parity", "violations"))
        erc = json.loads(f.read(prefix + "Checks/" + erc_name + ".json"))["sheets"]
        assert len(erc) == 18 and not any(s["violations"] for s in erc)
        for ref, row in bom.items():
            assert ref not in dnp and parts[ref][0] == row["Value"] == cpl[ref]["Val"]
    for n, pins in {
        "INPUT_OK": "U20.16 U44.4 U4.1 TP35.1 U22.1 R116.2",
        "IO_OK": "U20.15 U22.2 TP36.1 R117.2",
        "CORE_EN": "U22.3 U22.4 U3.1 R120.1",
        "CORE_GROUP_OK": "U43.5 U22.5 TP37.1 R118.2",
        "AUX_EN": "U22.6 U22.9 U5.1 R121.1",
        "AUX_GROUP_OK": "U20.17 U20.18 U22.10 TP38.1 R119.2",
        "ALL_RAILS_OK": "U22.8 TP5.1 U8.4 R122.1 U10.3 U18.6 U19.6",
        "PROGRAM_N": "TP1.1 U8.6 U1.W3 R20.2",
        "/power/U2_DVDT": "U2.7 C167.1",
        "/power/ILIM": "U2.9 R13.1",
    }.items():
        require_pins(nets, n, pins, exact=True)
    require_pins(nets, "IO_1V8", "TP9.1 C8.1 R20.1")
    require_pins(nets, "CORE_1V1", "TP8.1 C12.1")
    require_pins(nets, "RAW_2V5", "TP10.1 C17.1 C18.1")
    require_pins(nets, "VIN_PROTECTED", "TP7.1")
    require_pins(nets, "GND", "TP11.1 C8.2 C12.2 C17.2 C18.2 R121.2")
    assert parts["U8"][2] == "TPS3808G18DRVR" and parts["R20"][0] == "10k"
    for i, n in enumerate(("AUX_2V5", "SERDES_2V5", "SERDES_1V1", "RX_1V1", "TX_1V1"), 1):
        ref = f"FB{i}"
        require_pins(nets, "RAW_2V5" if i < 3 else "CORE_1V1", ref + ".1")
        require_pins(nets, n, ref + ".2")
        assert bom[ref]["Quote MPN"] == ("BLM18SG121TN1D" if i < 3 else "MPZ1608Y600BTD25")
    cff = {}
    for i, (reg, cap, low, rail) in enumerate(
        [
            ("U4", "C6", 1 / (1 / 10000 + 1 / 523000), "IO"),
            ("U3", "C10", 10000, "CORE"),
            ("U5", "C15", 3920, "AUX"),
        ],
        1,
    ):
        coil = f"L{i}"
        require_pins(nets, "/power/SW_" + reg, reg + ".5 " + coil + ".1", exact=True)
        require_pins(nets, "/power/FB_" + reg, reg + ".3 " + cap + ".2")
        require_pins(nets, RAILS[rail][0], coil + ".2 " + cap + ".1")
        require_pins(nets, "VIN_PROTECTED", reg + ".6")
        assert bom[reg]["Quote MPN"] == "TPS62825ADMQR" and bom[coil]["Quote MPN"] == "DFE201610P-R47M=P2"
        cff[cap] = {
            "rail": rail,
            "fitted_pF": round(cap_uF(bom[cap]["Value"]) * 1e6, 5),
            "ideal_pF": 12e6 / low,
        }
    assert [v["fitted_pF"] for v in cff.values()] == [1200, 1200, 3300]
    assert [bom[r]["Quote MPN"] for r in ("U33", "U2", "C167", "R13")] == [
        "TPS2117DRLR",
        "TPS259470ARPWR",
        "GRM1555C1H681JA01D",
        "RC0402FR-073K92L",
    ]
    require_pins(nets, "GND", "C167.2 R13.2 R7.2 R138.2 R10.2 R12.2")
    require_pins(nets, "/power/FB_U4", "R7.1 R138.1")
    require_pins(nets, "/power/FB_U3", "R10.1")
    require_pins(nets, "/power/FB_U5", "R12.1")
    assert [bom[r]["Value"].split()[0] for r in ("R7", "R138", "R10", "R12", "R13", "C167")] == [
        "10k",
        "523k",
        "10k",
        "3.92k",
        "3.92k",
        "680p",
    ]
    rows = inventory(nets, parts, bom, cpl, dnp, [*STAGES, *(r for s in RAILS.values() for r in s)])
    assert [rows[r]["uF"] for r in STAGES] == [2.2, 2.22, 76.72]
    assert len(set().union(*(set(r["parts"]) for r in rows.values()))) == sum(
        len(r["parts"]) for r in rows.values()
    )
    return rows, cff, u1


def check_bench():
    with ZipFile(B1_11) as f:
        xml = f.read(B1_PREFIX + "Verification/net.xml")
        nets, parts = read_netlist(BytesIO(xml))
        bom = table(f, B1_PREFIX + "Assembly/BOM.csv", "References")
        cpl = table(f, B1_PREFIX + "Assembly/CPL.csv", "Ref")
        left = next(k for k in nets if k.endswith("/M_3V3_IN"))
        require_pins(nets, left, "JP1.2 TP8.1 R7.1", exact=True)
        require_pins(nets, "M_3V3", "R7.2 TP9.1 R32.1 " + " ".join("JM1." + p for p in FINGERS))
        require_pins(nets, "GND", "JP1.1 TP18.1")
        assert "R30" not in bom and bom["R7"]["MPN"] == "WSLP1206R0100FEA"
        bank = inventory(nets, parts, bom, cpl, dnp_refs(xml), ["M_3V3"], rig=True)["M_3V3"]
        assert bank["uF"] == 1.3

        def plot(layer):
            raw = f.read(B1_PREFIX + "CAM/pcie_interface_bench-F_" + layer + ".gbr")
            objects = GerberFile.from_string(raw.decode("ascii")).objects
            assert all(g.unit == MM for g in objects)
            return objects

        front = plot("Cu")
        mask = shapely.union_all(
            [
                shape(g)
                for g in plot("Mask")
                if isinstance(g, Flash) and g.attrs.get(".C") in (("TP8",), ("TP9",))
            ]
        )
        pads = {
            tuple(obj.attrs[".P"][:2]): (obj.x, obj.y)
            for obj in front
            if isinstance(obj, Flash) and ".P" in obj.attrs
        }
        segs = [g for g in front if isinstance(g, Line) and abs(g.aperture.diameter - 0.2) < 1e-6]
        sense = {}
        for pin, tag in [("1", "TP8"), ("2", "TP9")]:
            start = pads["R7", pin]
            goal = pads[tag, "1"]
            assert mask.contains(shapely.Point(goal))

            def opposite(g, p):
                ends = [(g.x1, g.y1), (g.x2, g.y2)]
                return ends[1 - ends.index(p)] if p in ends else None

            (first,) = [a for g in segs if (a := opposite(g, start))]
            assert any(opposite(g, first) == goal for g in segs)
            sense[tag] = {
                "R7_pin": pin,
                "cad_xy_mm": [goal[0], -goal[1]],
                "sense_length_mm": math.dist(start, first) + math.dist(first, goal),
            }
        return {"cap": bank, "sense": sense}


def bank(rows, rail):
    parts = [p for n in RAILS[rail] for p in rows[n]["parts"].values()]
    return {
        "local_uF": rows[RAILS[rail][0]]["uF"],
        "sum_uF": round(sum(p["uF"] for p in parts), 6),
        "samsung_22u_count": sum(p["mpn"] == DIELECTRIC for p in parts),
    }


def timing_example(inspection):
    t = inspection["timer_model_ms"]
    # Timing axis starts at an already valid 3.3 V slot supply. 1.3 ms covers
    # the 10-90% interval. Hold off the eFuse until full selection as a sensitivity.
    mux_full = 1.2 + 1.3 * 0.90 / 0.8
    efuse = mux_full + 0.5
    pf = inspection.get("dvdt_pf", 680)
    sense = inspection["undervoltage_dividers"]["VIN_PROTECTED"]["corner_release_max_v"]
    # RAMP R2 also budgets the nominal fixed term of TPS386000 Eq. 8 on CT2.
    # The older host table is referenced to 2.2 nF without this term.
    r2 = inspection["timing_parts"]["C147"]["capacitance_pf"] == 1000
    ct2_offset = 0.5 if r2 else 0.0
    tp35 = efuse + max(
        sense * pf / 2000 + t["u20_input_model_max_ms"] + ct2_offset,
        2.4 * pf / 2000 + t["ntc_thermal_fixed_rail_path_model_ms"],
    )
    # Sequential comparison charges to 100% before timing each later monitor.
    # Include the same two 0.5 ms allowances as the timer-only comparison.
    ramp = 0.25 + 1 / 0.95
    core = tp35 + ramp + t["u20_io_ct1_model_max_ms"] + 0.5
    aux = core + ramp + t["u43_estimated_max_ms"]
    all_ok = aux + ramp + t["u20_aux_group_ct_model_max_ms"] + 0.5
    reset = all_ok + t["u8_max_ms"]
    flash = [reset + x for x in t["flash_payload_only_example_ms"]]
    comparison = json.loads((DATA / "b1-11-mini-startup.json").read_bytes())["comparison"]
    margins = {}
    period = "1nF" if inspection["timing_parts"]["C140"]["capacitance_pf"] == 1000 else "330pF"
    extra = reset - t["aligned_start_with_later_u20_offset_sensitivity_ms"]
    rt_saving = 7.61 - t["u43_estimated_max_ms"]
    # The B1.11 reference was computed with a decimal 5.42 Mbit example.
    delta = t["flash_payload_only_example_ms"][-1] - 5420 / (62 * 0.8 * 4)
    for name in ("aligned_control", "aligned_trial", "slow_ramp_trial", "mini_spec_example"):
        case = comparison["cases"][name]
        release = case["socket_release_ms"][0]
        remaining = release + 20 - flash[-1] - 33
        correction = (2.2 - 1.0) * 1.0218 * 1.299 / 0.235 if r2 else 0
        assert abs(remaining + delta + extra - correction - rt_saving - case[period]["to_PERST_plus_20_with_full_init_ms"]) < 1e-5
        margins[name] = {"earliest_release_ms": release, "to_release_plus_20_ms_after_full_init": remaining}
    assert (
        abs(
            reset
            - t["aligned_start_with_later_u20_offset_sensitivity_ms"]
            - efuse
            - ct2_offset
            - sense * pf / 2000
            - 3 * ramp
        )
        < 1e-8
    )
    times = {
        "U33_full_ms": mux_full,
        "U2_begin_ms": efuse,
        "NT8_cross_ms": efuse + sense * pf / 2000,
        "TP35_IO_EN_ms": tp35,
        "CORE_EN_ms": core,
        "AUX_EN_ms": aux,
        "TP5_ms": all_ok,
        "TP1_ms": reset,
        "payload_ms": flash,
        "extra_vs_timer_only_ms": extra,
        "B1_examples": margins,
        "plus_full_33ms_ms": [x + 33 for x in flash],
        "comparison_only": "U2 wait 0.5 ms assumed, not specified at 680 pF. Timing comparison only. Initialization may overlap.",
    }
    if "dvdt_pf" in inspection:
        times["dvdt_pf"] = pf
        times["frame_model"] = inspection["frame_model"]
        times["comparison_only"] = "Assume 0.5 ms to first U2 output movement after U33 full. No measured delay or initialization overlap."
    if r2:
        low = t["u20_input_model_min_ms"]
        ntc = t["ntc_thermal_fixed_rail_path_model_ms"]
        baseline = json.loads((DATA / "a3-ntc-inrush.json").read_bytes())["assemblies"]["fast"]["timer"]
        saved = baseline["TP1_ms"] - times["TP1_ms"]
        assert low > ntc and abs(saved + sense * (pf - 680) / 2000 - rt_saving - (1.2 * 1.0218 * 1.299 / 0.235 - 0.5)) < 1e-7
        times["CT2"] = {
            "charge_ms": [low, t["u20_input_model_max_ms"]],
            "typ_ms": t["u20_nominal_from_eq8_ct2_ct1_aux_parallel_ms"][0],
            "fixed_term_sensitivity_ms": ct2_offset,
            "thermal_path_ms": ntc,
            "aligned_guard_ms": low - ntc,
            "earlier_than_AUX_ms": saved,
        }
    return times


def run_stage(state, source, rig, rail, volts, caps, curve, profile):
    # Slope from the TPS62825A typical 0.25 ms wait and 95% at 1.25 ms.
    gain, duration = PROFILES[profile]
    rate = 0.95 * volts[rail] / duration
    voltage = volts[rail]
    uf = caps[rail]["sum_uF"]
    count = caps[rail]["samsung_22u_count"]
    seed = np.zeros(7)
    seed[:4] += OVERHEAD / 4
    for k in STEPS[: STEPS.index(rail)]:
        seed[ORDER.index(k)] += LOAD[k] * volts[k] / EFF
    port = ORDER.index(rail)

    def demand(v, charge_A, load_A):
        power = seed.copy()
        power[port] += v * (load_A + charge_A) / EFF
        return state(power, source)

    # Eq. I = C(V) * dV/dt. Derate only the Samsung parts with measured
    # manufacturer curves. Treat the remaining parts as nameplate capacitance.
    def effective(v):
        if profile == "bias_22u":
            return uf + count * 22 * np.interp(v, curve[:, 0], curve[:, 1]) / 100
        return gain * uf

    sample = np.unique(np.r_[0.0, voltage, curve[(curve[:, 0] > 0) & (curve[:, 0] < voltage), 0]])
    # Power is V * (I_load + slope*C(V)). Also check each interior extremum.
    vals = np.array([effective(v) for v in sample])
    dc = np.diff(vals) / np.diff(sample)
    for i in np.where(dc < 0)[0]:
        vertex = (sample[i] - (vals[i] + LOAD[rail] * 1000 / rate) / dc[i]) / 2
        if sample[i] < vertex < sample[i + 1]:
            sample = np.append(sample, vertex)
    at = max(sample, key=lambda v: v * (LOAD[rail] + effective(v) * rate * 0.001))
    charge = effective(at) * rate * 0.001
    peak = demand(at, charge, LOAD[rail])
    idle = demand(voltage, effective(voltage) * rate * 0.001, 0)
    steady = demand(voltage, 0, LOAD[rail])
    assert peak["total_A"] > steady["total_A"]
    out = {
        "ramp_V_per_ms": rate,
        "out_V_at_peak": at,
        "effective_at_peak_uF": effective(at),
        "out_charge_A": charge,
        "end_with_stage_load_zero_A": idle["total_A"],
        "source_demand_A": peak["total_A"],
        "source_after_charge_A": steady["total_A"],
        "U2_out_A": sum(peak["VIN_ports_A"]),
        "NT8_unconstrained_V": peak["NT8_V"],
        "max_positive_pin_A": peak["peak_pin_A"],
        "U5_unconstrained_V": peak["U5_IN_V"],
    }
    assert 0.01 <= rate <= 10
    if rail == "AUX":
        out["end_load_sweep_mA"] = {
            str(ma): 1000 * demand(voltage, effective(voltage) * rate * 0.001, ma / 1000)["total_A"]
            for ma in (0, 16, 30, 60, 90, 120)
        }
        assert abs(out["end_load_sweep_mA"]["120"] - peak["total_A"] * 1000) < 1e-6
    if rig:
        # Solve for total output current (charge plus actual load) at which
        # the initial measured R7 current limit would just be reached.
        lo, hi = 0.0, 1.5
        for _ in range(34):
            m = (lo + hi) / 2
            if demand(voltage, 0, m)["total_A"] > BUDGET:
                hi = m
            else:
                lo = m
        assert lo > LOAD[rail] and abs(demand(voltage, 0, lo)["total_A"] - BUDGET) < 1e-8
        out.update(
            {
                "headroom_mA": 1000 * (BUDGET - peak["total_A"]),
                "stage_load_budget_at_end_A": lo - effective(voltage) * rate * 0.001,
                "effective_C_budget_at_end_uF": (lo - LOAD[rail]) * 1000 / rate,
                "required_0_to_95_ms_at_full_load": effective(voltage)
                * voltage
                * 0.95
                / (lo - LOAD[rail])
                / 1000,
            }
        )
    return out


def solve(dc, assembly, rows, curve):
    key = "small" if assembly == "small" else "base"
    lm = limits(key == "small")
    assert lm == dc[key]["limits"]
    volts = {k: lm["regulators_V"][k]["maximum_dc"] for k in ORDER}
    banks = {k: bank(rows, k) for k in ORDER}
    assert [banks[k]["sum_uF"] for k in STEPS] == [62.6, 182.4, 64.6]
    result = {}
    for feed, (source, contact, rig) in FEEDS.items():
        state = network(
            dc["copper"], dc["B1"], 0.02, FINGERS if rig else MAIN, np.full(5, contact * 0.001), rig
        )[0]
        profiles = {}
        for profile in PROFILES:
            tests = {k: run_stage(state, source, rig, k, volts, banks, curve, profile) for k in STEPS}
            target = dc[key]["cases"][{"B1": "B1_55", "B1_75": "B1_75", "CN10": "X61_3"}[feed]]["at_load"]
            assert abs(tests["AUX"]["source_after_charge_A"] - target["total_A"]) < 1e-9
            profiles[profile] = tests
        result[feed] = {"source_V": source, "contact_mOhm": contact, "profiles": profiles}
    return {"banks": banks, "output_V": volts, "sources": result}


def precharge(rows, bench, sense_lower_bound):
    # Local load, input divider, and a 50 mA pre-enable current allocation.
    front = rows["SLOT_3V3"]["uF"] + bench["cap"]["uF"]
    direct_B1_A = B1_LOCAL + MUX_IQ + DIVIDER
    active_B1_A = direct_B1_A + LED + AUXILIARY
    slot = 3.3835
    vin = rows["VIN_PROTECTED"]["uF"]
    r = []
    for factor, cdvt in [(1, 680), (1.2, 680 * 0.95)]:
        cap_A = vin * factor * 2 / cdvt
        r.append(
            {
                "cap_scale": factor,
                "C167_pF": cdvt,
                "R7_input_direct_uF": front * factor,
                "min_direct_ramp_us_for_0p50A": slot * factor * front / (BUDGET - direct_B1_A),
                "U33_output_charge_A": factor * rows["SELECTED_3V3"]["uF"] * slot * 0.8 / 1.3 * 0.001,
                "U2_out_charge_A": cap_A,
                "R7_during_U2_A": active_B1_A + cap_A + 0.05,
                "ms_until_VIN_full_at_3p3835": slot * cdvt / 2000,
            }
        )
    # Even for a slow C167 (+5%) only the tail of the VIN slope remains
    # after the earliest possible comparator crossing, for an undisturbed ramp.
    ttail = (slot - sense_lower_bound) * 680 * 1.05 / 2000
    return {
        "sweep": r,
        "direct_A_before_selection": direct_B1_A,
        "additional_pre_enable_allowance_A": 0.05,
        "max_tail_ms_at_typical_slew": ttail,
        "isolated_charge_stages": True,
    }


def run(cli):
    dc = json.loads((DATA / "a3-ntc-slot-input.json").read_bytes())
    with ZipFile(A3_NTC_QUOTE) as f:
        assert dc == json.loads(f.read("Checks/A3-NTC-slot-input.json"))
    for name, (ports, targets) in STAGES.items():
        row = dc["copper"]["0.02"][name]
        assert row["sources"] == list(map(list, ports)) and row["targets"] == list(map(list, targets))
    bench = check_bench()
    c = json.loads((DATA / "card-capacitor-characteristics.json").read_bytes())["parts"][DIELECTRIC]
    (curve,) = [np.array(r["points"]) for r in c["curves"] if r["kind"] == "DCBias"]
    assert np.all(np.diff(curve[:, 0]) > 0) and curve[0, 0] == 0 and curve[-1, 0] >= 3.6
    result = {
        "scope": "Source demand, no supply clamp or converter switching simulation. No measured FPGA peak.",
        "B1": bench,
        "load_A": LOAD,
        "efficiency": EFF,
        "overhead_W": OVERHEAD,
        "ground_ripple_reserve_V": OTHER_V,
        "B1_R7_screen_A": BUDGET,
        "profiles_cap_and_ramp_scale": PROFILES,
        "assemblies": {},
    }
    for name, pkg, prefix in [
        ("base", A3_NTC_QUOTE, ""),
        ("small", A3_NTC_QUOTE, "Small-Lot/"),
        ("fast", FAST, ""),
    ]:
        full = audit(str(cli), a3_quote=pkg, small_lot=name == "small")
        report = full["A3"]
        rows, cff, u1 = check_card(pkg, prefix)
        vin_min = report["undervoltage_dividers"]["VIN_PROTECTED"]["corner_fall_v"][0]
        if name == "base":
            result["caps"] = rows
            result["feedforward"] = cff
            result["precharge"] = precharge(rows, bench, vin_min)
            assert json.loads(json.dumps(full)) == json.loads(
                (DATA / "a3-ntc-pcie-startup-audit.json").read_bytes()
            )
        else:
            assert result["caps"] == rows and cff == result["feedforward"]
            assert result["precharge"] == precharge(rows, bench, vin_min)
        data = solve(dc, name, rows, curve)
        delay = timing_example(report)
        data.update(
            {
                "timer": delay,
                "verified_nets": report["net_count"],
                "B1_nets": full["B1"]["net_count"],
                "monitor": report["undervoltage_dividers"],
                "input_delay_screen_min_ms": report["timer_model_ms"]["u20_input_model_min_ms"],
                "U1": u1,
                "timer_pF": report["timing_parts"]["C140"]["capacitance_pf"],
            }
        )
        assert data["input_delay_screen_min_ms"] > result["precharge"]["max_tail_ms_at_typical_slew"]
        result["assemblies"][name] = data
        print(name, round(delay["TP1_ms"], 4), flush=True)
    assert result["assemblies"]["fast"]["sources"] == result["assemblies"]["base"]["sources"]
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    output = run(Path(sys.executable).with_name("kicad-cli.exe"))
    (DATA / "a3-ntc-inrush.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
