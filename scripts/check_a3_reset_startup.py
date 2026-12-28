"""Check P2 startup from the fitted card, the B1.12 network, and an isolated RT trial.

Run in KiCad Python. Outputs are engineering screens. No measured launch phase,
configuration size, load current or host timing is assumed to be available.
"""

import csv
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
from a3_config_transfer import FULL_BYTES, RATES, RESERVE_MS, START_MS
from check_a3_ntc_aux_trim import DIV, LOADS, settings
from check_a3_ntc_inrush import RAILS, cap_uF
from check_a3_ntc_r4 import gate_limits
from check_a3_ntc_rt import commands
from check_a3_ntc_slot import (
    AUXILIARY,
    DIVIDER,
    FINGERS,
    LED,
    MAIN,
    MESHES,
    MUX_IQ,
    OVERHEAD,
    PR_MIN,
    SENSE_ERROR,
    extract,
    network,
)
from check_a3_ntc_spi import CLK, D0, D1, D2, D3, SRC, read, summary
from check_a3_ntc_transfer import verify_pins
from check_a3_pcie_startup import (
    DIVIDERS,
    aux_monitor_limits,
    divider_thresholds,
    dnp_refs,
    require_pins,
    resistance,
)
from check_a3_reset_filter import filter_screen
from check_card_core_monitor_connectivity import read_netlist
from stage_a3_ntc_c24 import check, generate

RIG = Path("review/b1-cem-release-timer/B1.12-MINI-DELAY.zip")
CARD = "Hardware/Card/x61_accel.kicad_pcb"
BASE = "GRM1555C1H101FA01D"
OPTION = "GRM1555C1H680FA01D"
TRIAL = 68
# Require <500 mA upper at R7 after the stated 10 +/-0.05 mohm and +/-20 uV allowances.
PLAN_A = (0.5 * 9.95 - 0.020) / 10
GUARD_95_MS = 1.5625
NETS = {
    "SLOT_3V3": "J1.2 J1.24 J1.39 J1.41 J1.52 U33.3 C134.1",
    "SELECTED_3V3": "U33.2 U33.7 U2.5 U2.1 U47.1 U47.6 TP33.1",
    "VIN_PROTECTED": "TP7.1 U2.6 U3.6 U4.6 U5.6 U20.14 U43.1 U43.2 U43.4 U22.14 U8.1 U44.6 U45.8 R118.1",
    "INPUT_OK": "U44.4 U20.16 U22.1 U4.1 TP35.1",
    "IO_OK": "U20.15 U22.2 TP36.1",
    "CORE_EN": "U22.3 U22.4 U3.1",
    "CORE_GROUP_OK": "TP37.1 U43.5 R118.2 U22.5",
    "AUX_EN": "U22.6 U22.9 U5.1",
    "RAW_2V5": "U46.1 U46.2 U46.3 C17.1 C18.1",
    "RAMP_2V5": "U46.6 U46.7 U46.8 TP10.1 FB1.1 FB2.1",
    "AUX_GROUP_OK": "TP38.1 U20.17 U20.18 U22.10",
    "ALL_RAILS_OK": "U22.8 U8.4 TP5.1",
    "IO_1V8": "U8.2 TP9.1 C5.1 U7.1 U6.8 R14.1 R18.1 R20.1 R23.1 R183.1",
    "CORE_1V1": "TP8.1 FB3.1 FB4.1 FB5.1",
    "SERDES_1V1": "U1.T6 U1.U6 C25.1 FB3.2",
    "AUX_2V5": "FB1.2 C23.1 C76.1",
    "SERDES_2V5": "U1.V10 U1.V11 FB2.2 C24.1",
    "GND": "U43.3 U43.6 U43.17 R17.1 R19.1 U7.2",
}
EXACT = {
    "/filters/AUX_GATE": "U47.4 U46.10 TP39.1",
    "PG_AUX": "R14.2 U5.2 U47.3",
    "MONITOR_PG_REF": "U43.8 U43.9 U43.10 U43.11 U43.12",
    "CT_CORE_GROUP": "C144.1 U43.7",
    "CT_VIN_MONITOR": "C147.1 C166.1 U20.4",
    "CT_U20_1": "C140.1 U20.5",
    "CT_U20_4": "C143.1 U20.2",
    "CT_SERDES_AUX_MONITOR": "C146.1 U20.3",
    "CT_U8_RESET": "C152.1 U8.3",
    "CT_THERMAL_OK": "C171.1 U44.5",
    "/filters/CT_AUX_PG": "U47.5 C172.1",
    "/filters/AUX_CT": "U46.9 C173.1",
    "/power/U2_DVDT": "U2.7 C167.1",
    "PROGRAM_N": "U8.6 TP1.1 U1.W3 R20.2",
    "PERST_1V8_N": "U7.5 U1.R1",
    "PERST_N": "J1.22 R5.1",
    "CFG0": "R19.2 U1.U4",
    "CFG1": "R18.2 U1.T4",
    "CFG2": "R17.2 U1.R4",
}
MPNS = {
    "U1": "LFE5UM-25F-8BG381C",
    "U2": "TPS259470ARPWR",
    "U6": "W25Q32JWUUIQ",
    "U7": "TLV4041R5DBVR",
    "U8": "TPS3808G18DRVR",
    "U20": "TPS386000RGPR",
    "U22": "SN74HCS08PWR",
    "U33": "TPS2117DRLR",
    "U43": "LTC2962HUD#PBF",
    "U44": "TPS3897ADRYR",
    "U45": "TLV1812DSGR",
    "U46": "TPS22997RYZR",
    "U47": "TPS3895ADRYR",
    **dict.fromkeys(("U3", "U4", "U5"), "TPS62825ADMQR"),
    "C144": BASE,
    "C147": "GRM1555C1H102GA01D",
    "C167": "GRM1555C1H561GA01D",
    "C152": "GRT1555C1H131FA02D",
    "C171": "GRM1555C1H331FA01D",
    "C172": "GRM0335C1H221GA01D",
    "C173": "GRM1555C1H103JE01D",
    **dict.fromkeys(("C140", "C143", "C146"), "GRM0335C1E271GA01D"),
}


def table(raw, field):
    lines = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    result = {r[field]: r for r in lines}
    assert len(result) == len(lines)
    return result


def rework(root, cli, files, nets, parts, pos):
    """Substitute only C144, rerun KiCad, compare fabrication command streams."""
    with TemporaryDirectory(dir=root) as tmp:
        for name, raw in files.items():
            if not name.startswith("Hardware/Card/"):
                continue
            f = Path(tmp) / name
            f.parent.mkdir(parents=True, exist_ok=True)
            if name == CARD or f.name == "power_sense_analog.kicad_sch":
                for old, new, count in [
                    (BASE, OPTION, 2),
                    ("100p C0G 1%", "68p C0G 1%", 1),
                    ("3693919", "3694012", 1),
                ]:
                    assert raw.count(old.encode()) == count
                    raw = raw.replace(old.encode(), new.encode())
            f.write_bytes(raw)
        pcb_path = Path(tmp) / CARD
        work = pcb_path.parent
        check(pcb_path, cli)
        generate(pcb_path, cli)
        nodes, trial = read_netlist(work / "net.xml")
        assert nets == nodes and len(nets) == 435 and parts.keys() == trial.keys()
        assert {k for k in parts if parts[k] != trial[k]} == {"C144"}
        assert trial["C144"] == ("68p C0G 1%", parts["C144"][1], OPTION)
        locations = table((work / "positions.csv").read_bytes(), "Ref")
        assert {k: v for k, v in locations.items() if k not in ("J1", "J2")} == {
            **pos,
            "C144": dict(pos["C144"], Val=trial["C144"][0]),
        }
        matching = sorted(k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl")))
        assert len(matching) == 17
        for key in matching:
            assert commands(files[key]) == commands((work / key).read_bytes()), key
        location = pos["C144"]
        csvout = io.StringIO()
        writer = csv.writer(csvout, lineterminator="\n")
        writer.writerow(
            [
                "Use",
                "Ref",
                "Side",
                "CAD_X_mm",
                "CAD_Y_mm",
                "Package",
                "Remove",
                "Trial",
                "Restore",
                "Source",
            ]
        )
        writer.writerow(
            [
                "B1.12 cold start only, R173 57k6",
                "C144",
                location["Side"],
                location["PosX"],
                -float(location["PosY"]),
                location["Package"],
                BASE,
                OPTION,
                BASE,
                f"https://www.digikey.com/en/products/detail/murata-electronics/{OPTION}/3694012",
            ]
        )
        return {
            "erc": 0,
            "drc": 0,
            "unconnected": 0,
            "parity": 0,
            "nets": len(nets),
            "placements": len(pos),
            "reference": "C144",
            "original": BASE,
            "option": OPTION,
            "matching_CAM": matching,
        }, csvout.getvalue().encode()


def thresholds(nets, parts):
    result = {}
    for rail, tie, pin, upper, lower in DIVIDERS:
        shunt = {"R107": "R181", "R113": "R182"}.get(lower)
        ps = [pin, upper[-1] + ".2", lower + ".1"]
        require_pins(nets, "GND", lower + ".2")
        if tie:
            require_pins(nets, rail, tie + ".1")
            require_pins(nets, "KELVIN_" + rail, tie + ".2 " + upper[0] + ".1", exact=True)
        else:
            require_pins(nets, rail, upper[0] + ".1")
        if len(upper) == 2:
            require_pins(
                nets, "Net-(" + upper[0] + "-Pad2)", upper[0] + ".2 " + upper[1] + ".1", exact=True
            )
        if shunt:
            ps.append(shunt + ".1")
            require_pins(nets, "GND", shunt + ".2")
            assert [resistance(parts, k) for k in (upper[0], lower, shunt)] == [10000, 2000, 332000]
            val = aux_monitor_limits()
        else:
            val = divider_thresholds(parts, upper, lower, u20=pin.startswith("U20."))
        require_pins(nets, "SENSE_" + rail, ps, exact=True)
        result[rail] = dict(
            val,
            pickup=tie or "R102.1",
            sense=pin,
            upper=list(upper),
            lower=[lower, shunt] if shunt else [lower],
        )
    return result


def inventory(files):
    xml = files["Checks/net.xml"]
    nets, parts = read_netlist(io.BytesIO(xml))
    pos = table(files["Assembly/P2-CPL.csv"], "Ref")
    bom = table(files["Assembly/P2-BOM.csv"], "Reference")
    assert len(pos) == len(bom) == 295 and bom.keys() == pos.keys()
    assert dnp_refs(xml) == {"C166", "R1", "R2"} and not dnp_refs(xml).intersection(pos)
    for ref, r in bom.items():
        assert (r["Value"], r["Footprint"], r["MPN"]) == parts[ref] and r["Value"] == pos[ref]["Val"]
    for k, v in MPNS.items():
        assert bom[k]["MPN"] == v, k
    for k, v in {
        "R17": 470,
        "R18": 4700,
        "R19": 470,
        "R9": 8660,
        "R139": 64.9,
        "R10": 10000,
        "R6": 20500,
        "R7": 10000,
        "R138": 523000,
        "R11": 10000,
        "R12": 3090,
        "R180": 348000,
        "R173": 57600,
        "R13": 3920,
        "R14": 10000,
        "R16": 33,
    }.items():
        assert resistance(parts, k) == v, k
    for k, pins in {**NETS, **EXACT}.items():
        require_pins(nets, k, pins, exact=k in EXACT)
    for pins in EXACT.values():
        for pin in pins.split():
            if pin.startswith("C"):
                require_pins(nets, "GND", pin.split(".")[0] + ".2")
    bank = {}

    def collect(tag, n, p, mounted, rails):
        found = {}
        for rail in rails:
            for r, pin in sorted(n[rail]):
                if not r.startswith("C"):
                    continue
                assert pin == "1"
                if (r, "2") not in n["GND"]:
                    assert (r, rail) in (("C6", "IO_1V8"), ("C10", "CORE_1V1"), ("C15", "RAW_2V5"))
                    continue
                assert r in mounted and mounted[r]["Val"] == p[r][0] and r not in found
                found[r] = cap_uF(p[r][0])
        bank[tag] = {"parts": found, "uF": round(sum(found.values()), 6)}

    with ZipFile(RIG) as z:
        bn, bp = read_netlist(io.BytesIO(z.read("Verification/net.xml")))
        require_pins(bn, "M_3V3", "R7.2 TP9.1 " + " ".join("JM1." + x for x in FINGERS))
        assert {("JP1", "2"), ("R7", "1"), ("TP8", "1")} in bn.values()
        collect("rig", bn, bp, table(z.read("Assembly/CPL.csv"), "Ref"), ["M_3V3"])
    for k, rs in {
        "slot": ["SLOT_3V3"],
        "mux": ["SELECTED_3V3"],
        "VIN": ["VIN_PROTECTED"],
        "IO": RAILS["IO"],
        "CORE": RAILS["CORE"],
        "U5": ["RAW_2V5"],
        "U46": ["RAMP_2V5", "AUX_2V5", "SERDES_2V5"],
    }.items():
        collect(k, nets, parts, pos, rs)
    assert [item["uF"] for item in bank.values()] == [1.4, 2.2, 2.32, 40.72, 38.6, 182.4, 20, 20.6]
    return nets, parts, pos, bank


def schedule(
    th, thermal, regulators, bank, route_ns, *, ct2_pf=1000, ct2_tol=0.02, io_scale=1.0, aux_scale=1.0,
    slew_nf=10, slew_tol=0.05,
):
    u44 = sum(thermal[k] for k in ("open_sensor_fixed_rail_rc_screen_ms", "comparator_por_after_2p4_V_ms"))
    u44 += thermal["u44_ct_charge_screen_ms"][1]
    # U2 Eq 4 and ratio of dVdt currents, deliberately not a guaranteed slew.
    fast = 2000 / (560 * 0.97805) * 3.82 / 2.21
    slow = 2000 / (560 * 1.02195) * 0.81 / 2.21
    uv = th["VIN_PROTECTED"]
    initial = 1.2 + 1.3 * 0.9 / 0.8 + 0.5
    u2_delay = uv["maximum_release"] / slow
    u5 = regulators["AUX"]
    gate = gate_limits(regulators["IO"], 220)

    def slope(v, pf):
        return ((0.1302 * v + 0.0063) * pf + 27.797 * v + 30.54) / 1000

    # TPS22997 Eq 1 is a 5 V fit, outside its table here. Show the extrapolation explicitly.
    tr_fast = slope(u5["minimum_dc"] - 0.008, 1000 * slew_nf * (1 - (slew_tol + 0.00195))) / 2
    tr_slow = 2 * slope(u5["maximum_dc"] + 0.008, 1000 * slew_nf * (1 + (slew_tol + 0.00195)))
    td_slow = 2 * 0.404 * slew_nf * (1 + (slew_tol + 0.00195))
    ct2early = ct2_pf * (1 - ct2_tol - 0.00195) * 1.08 / 375
    ct1early = 270 * 0.97805 * 1.08 / 365
    ct34early = 270 * 0.97805 * 1.08 / 375

    # Express the tail as the time between the earliest possible voltage crossing
    # and full voltage on that same linear ramp. No credit for next-stage delay.
    def tail(rail, vtop, full):
        return full * (1 - th[rail]["minimum_fall"] / vtop)

    vin_tail = (3.3835 - uv["minimum_fall"]) / slow
    io_tail = tail("IO_1V8", 1.89, io_scale * GUARD_95_MS / 0.95)
    core_tail = tail("CORE_1V1", 1.155, GUARD_95_MS / 0.95)
    # U43 starts its RT interval only after CORE and all three bead channels clear.
    # For the last bead channel, test an independently delayed linear ramp of the same duration.
    bead_tail = max(tail(n, 1.155, GUARD_95_MS / 0.95) for n in RAILS["CORE"][1:])
    pg_tail = aux_scale * GUARD_95_MS * 0.06 / 0.95 + 0.039 * 1.02195 * 1.000425
    aux_tail = max(tail(n, 2.625, tr_slow / 0.8) for n in ["AUX_2V5", "SERDES_2V5"])
    common = {
        "VIN_to_IO": ct2early - vin_tail,
        "thermal_to_IO": ct2early - u44 - 0.080,
        "IO_to_CORE": ct1early - io_tail,
        "U5_to_U46": gate["early_ms"] - pg_tail,
        "AUX_to_PROGRAM": ct34early + 0.75 - aux_tail,
    }
    # Check the last AUX monitor relative to its own rail, not raw U5 PG.
    # U20 CT3 and CT4 run concurrently and are tied at their outputs.
    scenarios = {}
    for pf in (220, 100, TRIAL):
        rt_early = 12 * pf * 0.98805 / 1500
        early = {**common, "CORE_to_U5": rt_early - core_tail, "last_bead_to_U5": rt_early - bead_tail}
        assert min(early.values()) > 0
        scenario = scenarios[str(pf)] = {
            "RT_min_ms": rt_early,
            "guard_us": {k: v * 1000 for k, v in early.items()},
        }
        for stressed in (False, True):
            parasitic, leak, delta = (10, 10, 0.02195) if stressed else (0, 0, 0.0218)

            def u20(c, current, delta=delta, parasitic=parasitic, leak=leak):
                return 0.5 + (c * (1 + delta) + parasitic) * 1.299 / (current - leak)

            rt = math.ceil(100 * 24 * pf * (1.01 + (0.00195 if stressed else 0.0018)) / 1500) / 100 + (
                0.410 if stressed else 0
            )
            buck = 0.25 + (GUARD_95_MS if stressed else 1) / 0.95
            u8 = 1.90 if stressed else 1.75
            parts = {
                "U33_and_U2_wait": initial,
                "VIN_to_NT8": u2_delay,
                "CT2": u20(ct2_pf, 235, delta + (ct2_tol - 0.02)),
                "IO": buck + (io_scale - 1) * (buck - 0.25),
                "CT1": u20(270, 245),
                "CORE": buck,
                "RT": rt,
                "U5": buck + (aux_scale - 1) * (buck - 0.25),
                "PG": 0.100,
                "U47": gate["late_example_ms"],
                "U46_to_10": td_slow,
                "U46_from_10": 1.125 * tr_slow,
                "CT3_CT4": u20(270, 235),
                "U8": u8,
            }
            tp1 = sum(parts.values())
            rows = {}
            for rate in RATES:
                bytes_ms = rate * 0.8 * 500
                fixed = tp1 + 33 + START_MS + RESERVE_MS
                limit = max(0, math.ceil((100 - fixed) * bytes_ms) - 1)
                full = fixed + FULL_BYTES / bytes_ms
                rows[str(rate)] = {
                    "limit_B": limit,
                    "full_ms": full,
                    "example_ms": fixed + 163840 / bytes_ms,
                    "read40_ns": 400 / (rate * 1.2) - 11 - route_ns,
                    "read100_ns": 1000 / (rate * 1.2) - 11 - route_ns,
                }
            scenario["stress" if stressed else "slow"] = {"parts_ms": parts, "TP1_ms": tp1, "clocks": rows}

    # Include the fixture at the shunt. Separate the three charging contributions.
    def cap(n):
        return bank[n]["uF"] * 1.2

    jp = (cap("rig") + cap("slot")) * 0.8 * 3.3835 / 0.50
    mux = cap("mux") * 0.8 * 3.3835 / 0.65
    other = 6 + 1000 * (MUX_IQ + DIVIDER + LED + AUXILIARY + 0.050 + 12e-6)
    vin = cap("VIN") * fast
    max_slope = (1000 * PLAN_A - other - jp - mux) / cap("VIN")
    pre = {
        "JP1_mA": jp,
        "TP33_mA": mux,
        "VIN_mA": vin,
        "other_mA": other,
        "combined_mA": jp + mux + vin + other,
        "TP7_min_us": math.ceil(3.18 * 0.8 * 1000 / max_slope),
        "TP7_max_slope_V_ms": max_slope,
        "TP7_fast_V_ms": fast,
        "TP7_slow_V_ms": slow,
    }
    return {
        "RT": scenarios,
        "precharge": pre,
        "thermal_ms": u44,
        "gate": gate,
        "U46_fast_ms": tr_fast,
        "U46_slow_ms": tr_slow,
        "slow_ramp_0_95_ms": GUARD_95_MS,
        "read_path_ns": route_ns,
        "full_B": FULL_BYTES,
        "initial_ms": START_MS,
        "reserve_ms": RESERVE_MS,
    }


def draw(mesh, bank, rig, regulators, th, plan):
    """Re-solve both meshes, including each possible adjacent pair charging together."""
    intervals = {
        "IO": 0.75 * 0.8 / 0.95,
        "CORE": 0.75 * 0.8 / 0.95,
        "U5": 0.75 * 0.8 / 0.95,
        "U46": plan["U46_fast_ms"],
    }
    dc = [regulators[k]["maximum_dc"] for k in ("CORE", "IO", "AUX")]
    loads = {"IO": 1, "CORE": 0, "U5": 2, "U46": 2}

    def demand(stage, additional=None, duration=None, core=0.310):
        vector = np.zeros(7)
        vector[:4] += OVERHEAD / 4
        aux = (
            sum(LOADS) + 2 * DIV + 0.00027
            if stage in ("U46", "steady")
            else 0.00027
            if stage == "U5"
            else 0
        )
        amps = [0 if stage == "IO" else core, 0.1, aux]
        for rail in (stage, additional):
            if rail not in loads:
                continue
            j = loads[rail]
            amps[j] += (
                0.8 * volts[j] * bank[rail]["uF"] * 0.0012 / (duration if duration else intervals[rail])
            )
        vector[:3] += volts * np.array(amps) / 0.70
        return vector

    def boundary(limit, lo, hi):
        sign = limit(lo)
        assert sign * limit(hi) < 0
        for _ in range(32):
            mid = (lo + hi) / 2
            if limit(mid) * sign > 0:
                lo = mid
            else:
                hi = mid
        return hi

    scenarios = {}
    for name, v, src, contact, extra in [
        ("bench_dc", dc, 3.3165, 0.075, 0),
        ("bench_max_low", [1.155, 1.89, 2.625], 3.3165, 0.075, 0),
        ("bench_max_controlled", [1.155, 1.89, 2.625], 3.361575, 0.075, 0),
        ("X61_3pin_dc", dc, 3.003, 0.05, 0),
        ("X61_3pin_loss", dc, 3.003, 0.1, 0.1),
        ("X61_3pin_max_loss", [1.155, 1.890, 2.625], 3.003, 0.1, 0.1),
    ]:
        volts = np.array(v)
        bench = name.startswith("bench")
        cond = scenarios[name] = {
            "rails": v,
            "source_V": src,
            "contact_ohm": contact,
            "other_ohm": extra,
            "meshes": {},
        }
        for area in MESHES:
            state = network(mesh, rig, area, FINGERS if bench else MAIN, np.full(5, contact), bench)[0]

            def solve(x, state=state, src=src, extra=extra):
                return state(x, src, extra)

            row = cond["meshes"][str(area)] = {}
            for stage in (*intervals, "steady"):
                res = solve(demand(stage))
                row[stage] = {
                    "mA": res["total_A"] * 1000,
                    "peak_contact_mA": res["peak_pin_A"] * 1000,
                    "nt8_V": res["NT8_V"],
                    "U5_in_V": res["U5_IN_V"],
                    "recover_mV": 1000
                    * (res["NT8_V"] - th["VIN_PROTECTED"]["maximum_release"] - SENSE_ERROR),
                    "hold_mV": 1000 * (res["NT8_V"] - th["VIN_PROTECTED"]["maximum_fall"] - SENSE_ERROR),
                }
                if bench and stage != "steady":
                    row[stage]["min_rise_us"] = 1000 * boundary(
                        lambda x, stage=stage: solve(demand(stage, duration=x))["total_A"] - PLAN_A, 0.15, 4
                    )
            row["overlaps_mA"] = {
                a + "+" + b: 1000 * solve(demand(b, a))["total_A"]
                for a, b in [("IO", "CORE"), ("CORE", "U5"), ("U5", "U46")]
            }
            if not bench:
                # With TP35 LOW, U4 is disabled directly and U22 disables U3 and U5.
                # Model a fully settled U2 output, keeping the entire 150 mW
                # allowance and all housekeeping loads. No USB back-feed.
                off = np.zeros(7)
                off[:4] = OVERHEAD / 4
                sequence = {"TP35_low": off, **{k: demand(k) for k in (*intervals, "steady")}}
                checks = row["sequence"] = {}
                uv = th["VIN_PROTECTED"]
                for label, power in sequence.items():
                    release = label == "TP35_low"
                    threshold = uv["maximum_release" if release else "maximum_fall"] + SENSE_ERROR
                    q = solve(power)

                    def required(voltage, state=state, power=power, extra=extra, threshold=threshold):
                        return state(power, voltage, extra)["NT8_V"] - threshold

                    need = boundary(required, 2.85, 3.15)
                    checks[label] = {
                        "comparison": "release" if release else "hold",
                        "required_NT8_V": threshold,
                        "NT8_V": q["NT8_V"],
                        "TP7_V": q["TP7_V"],
                        "input_mA": 1000 * q["card_A"],
                        "margin_mV": 1000 * (q["NT8_V"] - threshold),
                        "source_for_NT8_V": need,
                        "U2_in_V": q["U2_IN_V"],
                        "slot_priority_margin_mV": 1000 * (q["PR1_top_V"] - PR_MIN),
                    }
                    if not release:
                        assert abs(checks[label]["margin_mV"] - row[label]["hold_mV"]) < 1e-9
                    assert abs(required(need)) < 1e-8
                check = row["stress_overlap"] = {}
                for spec in row["overlaps_mA"]:
                    earlier, later = spec.split("+")
                    both = solve(demand(later, earlier))
                    check[spec] = 1000 * (both["NT8_V"] - uv["maximum_fall"] - SENSE_ERROR)
            if bench:
                row["core_limit_mA"] = 1000 * boundary(
                    lambda x: solve(demand("U46", core=x))["total_A"] - PLAN_A, 0.20, 0.45
                )
        rows = cond["meshes"].values()
        if bench:
            cond["min_rise_us"] = {k: math.ceil(max(x[k]["min_rise_us"] for x in rows)) for k in intervals}
            cond["core_limit_mA"] = min(x["core_limit_mA"] for x in rows)
            peak = max(
                plan["precharge"]["combined_mA"],
                max(x[k]["mA"] for x in rows for k in (*intervals, "steady")),
            )
            cond["peak_mA"] = peak
            cond["R7_upper_mA"] = (peak * 10 + 20) / 9.95
    return {"cases": scenarios, "rise_10_90_ms": intervals, "plan_mA": 1000 * PLAN_A}


def io_output(parts, mesh, bank, rig, reg, th, plan, current):
    """Hold placement and input network fixed and vary only IO capacitance."""
    from check_card_capacitors import interpolate

    murata = "GRM188Z71A106KA73D"
    assert all(parts[k] == parts["C17"] and parts[k][2] == murata for k in ("C8", "C9", "C34"))
    assert parts["L1"][2] == "DFE201610P-R47M=P2"
    local = sum(bank["IO"]["parts"][k] for k in ("C8", "C9"))
    other = bank["IO"]["uF"] - local
    assert local == 20 and abs(other - 18.6) < 1e-7
    data = Path("docs/data")
    samsung = json.loads((data / "card-capacitor-characteristics.json").read_bytes())["parts"][
        "CL10A226MPCNUBE"
    ]
    old_curve = next(g["points"] for g in samsung["curves"] if g["kind"] == "DCBias")
    old_dc = 22 * (1 + interpolate(old_curve, 1.89) / 100)
    old_screen = (old_dc - 22 * 0.05) * 0.8 * 0.85 * 0.95 * 0.80
    new_curve = json.loads((data / "a3-ntc-aux-bias.json").read_bytes())["samples_V_uF"][murata]
    new_dc = 2 * interpolate(new_curve, 1.89)
    new_screen = new_dc * 0.9 * 0.85 * 0.95
    rows = {}
    for key, nominal, dc, screen in (
        ("old", 44, 2 * old_dc, 2 * old_screen),
        ("omit_C9", 22, old_dc, old_screen),
        ("fitted", 20, new_dc, new_screen),
    ):
        changed = {**bank, "IO": {"uF": round(other + nominal, 6)}}
        result = current if key == "fitted" else draw(mesh, changed, rig, reg, th, plan)
        case = result["cases"]["bench_max_controlled"]
        runs = case["meshes"].values()
        rows[key] = {
            "local_uF": nominal,
            "rail_uF": changed["IO"]["uF"],
            "dc_uF": dc,
            "screen_uF": screen,
            "io_mA": max(t["IO"]["mA"] for t in runs),
            "overlap_mA": max(t["overlaps_mA"]["IO+CORE"] for t in runs),
            "minimum_us": case["min_rise_us"]["IO"],
            "R7_upper_mA": case["R7_upper_mA"],
        }
    return {
        "comparison": rows,
        "new_extra_20pct_loss_uF": new_screen * 0.80,
        "minimum_retained_fraction": 10 / new_screen,
        "required_local_uF": 10,
        "scope": "At 1.89 V and 25 C with 0.5 V rms Samsung or 1 V rms Murata bias curves. Different AC conditions and allowances. No measured small-signal C, loop or guaranteed transient response. Old and omit_C9 are calculations only.",
    }


def timer_copper(z):
    """Both timing tracks are on B.Cu. Measure the loading of the unpopulated geometry."""
    import shapely as sh
    from check_a3_reset_cap import geometry, solve

    groups = {
        "CT_CORE_GROUP": ["MONITOR_PG_REF", "THERM_COLD_REF", "THERM_HOT_REF", "THERM_NTC"],
        "/filters/CT_AUX_PG": ["/filters/AUX_GATE", "PG_AUX", "SELECTED_3V3"],
    }
    labels = tuple(groups) + tuple(k for adj in groups.values() for k in adj)
    view = sh.union_all([sh.box(122, -100, 128, -94), sh.box(119, -82, 122, -79)])
    geo = geometry(z, view=view, groups=labels)
    layers, holes = geo
    result = {}
    for k, others in groups.items():
        assert holes[k].is_empty and all(row[k].is_empty for row in layers[:-1])
        assert view.contains(layers[-1][k].buffer(0.7))
        result[k] = [
            solve(geo, k, dx, 0.50, scale=scale, wall=wall, taps=others)
            for dx, scale, wall in [
                (0.040, 1, True),
                (0.025, 1, True),
                (0.020, 1, True),
                (0.025, 1, False),
                (0.025, 1.10, True),
            ]
        ]
    return result


def analyze(root, cli, files):
    nets, parts, pos, bank = inventory(files)
    for n, pins in {
        "RX_1V1": "C26.1 FB4.2",
        "TX_1V1": "C27.1 FB5.2",
        "INIT_N": "TP2.1 U1.V3",
        "DONE": "TP3.1 U1.Y3",
    }.items():
        require_pins(nets, n, pins)
    assert [parts[k][0].split()[0] for k in ("C15", "C167", "C172", "C173", "C144", "C152")] == [
        "3.9n",
        "560p",
        "220p",
        "10n",
        "100p",
        "130p",
    ]
    require_pins(nets, "/power/FB_U5", "R11.2 R12.1 R180.1 C15.2 U5.3", exact=True)
    assert "C166" not in pos and parts["C147"][0].startswith("1n ")
    th = thresholds(nets, parts)
    slot, _, _ = settings(348000, 332000)
    reg = slot["base"]["limits"]["regulators_V"]
    reg["IO"]["minimum_dc"], reg["IO"]["maximum_dc"] = json.loads(files["Checks/reset.json"])["U4_PWM_V"]
    model = json.loads(files["Checks/thermal.json"])["57k6"]["model"]
    b = pcb.LoadBoard(str(root / CARD))
    mesh = extract(b, root / CARD)
    rig = json.loads(Path("docs/data/b1-12-mini-delay.json").read_bytes())["mesh"]
    with ZipFile(root / "check.zip") as z:
        routes, _ = read(z, b)
        copper = timer_copper(z)
        locator = underside(z, pos)

    def span(k):
        return routes[k]["mm"] + 0.95 * routes[k]["count"]

    delay = (span(SRC) + span(CLK) + max(span(k) for k in (D0, D1, D2, D3))) * 0.007
    plan = schedule(th, model, reg, bank, delay)
    current = draw(mesh, bank, rig, reg, th, plan)
    cad, change = rework(root, cli, files, nets, parts, pos)
    result = {
        "revision": "R4.10-P2C",
        "measured": False,
        "release": False,
        "banks": bank,
        "monitor_V": th,
        "PWM_V": reg,
        "trial": cad,
        "capacitors": filter_screen(parts, nets, bank, mesh, rig, reg, th, plan, current),
        "schedule": plan,
        "power": current,
        "io_filter": io_output(parts, mesh, bank, rig, reg, th, plan, current),
        "ports": verify_pins(files["Checks/net.xml"]),
        "spi": summary(routes),
        "timing_copper": copper,
        "card_mesh": mesh,
        "fixture": "B1.12 Mini, R32 assembled, 3V3 only",
        "scope": "Planning cases only. Linear ramps, slow and fast assumptions evaluated separately. No current clipping, actual image or forced configuration overlap. Measure U43, U46, shunt, temperature, flash and reset sequencing before acceptance.",
    }
    return {
        "Checks/P2-startup.json": (json.dumps(result, indent=1, allow_nan=False) + "\n").encode(),
        "Rework/C144-only.csv": change,
        "Rework/C144-location.svg": locator,
    }


def underside(z, pos):
    """Show the mounted underside as seen after a left/right flip, USB edge up."""
    import shapely as sh
    from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, pieces, shape
    from check_a3_ntc_r4_copper import copper_objects
    from check_a3_ntc_sense import net

    view = sh.box(121, -101.1, 129.75, -94.35)

    def pt(x, y):
        return (40 + (129.75 - x) * 86, 102 + (-y - 94.35) * 86)

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1170" height="722" viewBox="0 0 1170 722">',
        "<title>A3 R4.10-P2C • C144 / bottom copper / USB edge up</title>",
        '<rect width="1170" height="722" fill="#0c1d2c"/>',
        '<rect x="40" y="102" width="752.5" height="580.5" rx="3" fill="#132c40"/>',
    ]

    def label(x, y, s, size=19, color="#e5f1f9"):
        out.append(
            f'<text x="{x}" y="{y}" font-family="Segoe UI,Malgun Gothic,sans-serif" font-size="{size}" font-weight="600" fill="{color}">{s}</text>'
        )

    def paint(g, color):
        for piece in pieces(g.intersection(view).simplify(0.003)):
            path = "".join(
                "M" + " ".join("{:.2f},{:.2f}".format(*pt(x, y)) for x, y in ring.coords) + "Z"
                for ring in [piece.exterior, *piece.interiors]
            )
            out.append(f'<path fill="{color}" fill-rule="evenodd" d="{path}"/>')

    pads = {}
    for o in copper_objects(z, "B"):
        if not isinstance(o, (Line, Flash)):
            continue
        g = shape(o)
        if not view.intersects(g):
            continue
        c = "#436177" if isinstance(o, Flash) else "#2a475d"
        if net(o) == "CT_CORE_GROUP":
            c = "#5edacd"
        if isinstance(o, Flash) and ".P" in o.attrs:
            ref, pin = o.attrs[".P"][:2]
            pads[ref + "." + pin] = (o.x, o.y, g)
            if ref == "C144":
                c = "#ffcb67"
        paint(g, c)
    for g, _ in drill_data(z):
        if g.intersects(view):
            paint(g, "#0c1d2c")
    a, b = pads["C144.1"], pads["C144.2"]
    assert pos["C144"]["Side"] == "bottom" and a[0] < b[0]
    assert math.isclose((a[0] + b[0]) / 2, float(pos["C144"]["PosX"])) and a[1] == float(
        pos["C144"]["PosY"]
    )
    x, y = pt((a[0] + b[0]) / 2, a[1])
    out.append(
        f'<rect x="{x - 74}" y="{y - 38}" width="148" height="76" rx="10" stroke="#ffcb67" stroke-width="3" fill="none"/>'
    )
    label(40, 45, "P2    /    C144   ·   코어 전원 확인 시간 조정", 29)
    label(
        40,
        78,
        "하면에서 본 B.Cu   ·   USB-C 쪽이 위   ·   오른쪽과 왼쪽이 CAD 상면 기준과 반대",
        18,
        "#abcada",
    )
    for r, dy in [("U43", 5), ("U45", 6), ("R174", 8), ("R173", 7)]:
        k = pos[r]
        assert k["Side"] == "bottom"
        xp, yp = pt(float(k["PosX"]), float(k["PosY"]))
        out.append(f'<rect x="{xp - 37}" y="{yp - 15}" width="74" height="30" rx="5" fill="#0c1d2c"/>')
        label(xp - 28, yp + dy, r, 19)
    out.append(f'<rect x="{x - 36}" y="{y + 42}" width="72" height="27" rx="5" fill="#0c1d2c"/>')
    label(x - 26, y + 62, "C144", 19, "#ffcb67")
    label(830, 137, "C144   /   0402", 25, "#ffcb67")
    label(830, 173, "기본   100 pF", 21)
    label(830, 205, BASE, 18, "#b4cddc")
    label(830, 264, "B1.12 시험   68 pF", 21)
    label(830, 296, OPTION, 18, "#b4cddc")
    label(830, 357, "U43.7 → C144.1", 21, "#5edacd")
    label(830, 391, "반대편 C144.2는 GND", 18)
    label(830, 424, "CAD   X 127.200   Y 98.515 mm", 17)
    label(830, 482, "주변 R173과 R174는 유지", 19, "#ffcb67")
    label(830, 518, "전원과 USB-C를 모두 분리", 18)
    label(830, 549, "교체 후 납땜과 단락 확인", 18)
    label(830, 580, "TP37 및 C18 기동 순서 확인", 18)
    out.append('<path d="M830 640h86m-86 -6v12m86 -12v12" stroke="#e5f1f9" stroke-width="2"/>')
    label(936, 646, "1 mm   /   8층", 17)
    return ("\n".join(out) + "\n</svg>\n").encode()
