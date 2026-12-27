"""Model P2D X5R on actual P2D and B1.14-M files. No hardware measurements."""

import io
import json
import math
from zipfile import ZipFile

from a3_reset_limits import evaluate
from build_b1_14 import DEST as ORIGINAL
from build_b1_14_monitor import DEST as MONITOR
from check_a3_reset_startup import (
    CLK,
    D0,
    D1,
    D2,
    D3,
    FINGERS,
    RAILS,
    SRC,
    cap_uF,
    draw,
    pcb,
    read,
    read_netlist,
    require_pins,
    schedule,
    settings,
    table,
    thresholds,
)
from p2d_x5r import LARGE, MEDIUM, PARTS, SMALL
from sample_p2d_caps import BIAS, CURVES


def capacitance():
    curves = json.loads(CURVES.read_bytes())["parts"]
    result = {}
    for name, parts, v, minimum in (
        ("VIN_each", [MEDIUM], 3.597, 3),
        ("U4", [SMALL, LARGE], 1.89, 10),
        ("U5", [MEDIUM, LARGE], 2.625, 10),
        ("C23", [MEDIUM], 2.625, 4),
        ("C24", [MEDIUM], 2.625, 3),
        ("U4_2x10", [MEDIUM, MEDIUM], 1.89, 10),
        ("U5_2x10", [MEDIUM, MEDIUM], 2.625, 10),
    ):
        row = result[name] = {"dc_V": v, "minimum_uF": minimum}
        for low in (-25, 0):
            chosen = []
            for part in parts:
                rated, tol = {SMALL: (4.7, 0.10), MEDIUM: (10, 0.20), LARGE: (22, 0.20)}[part]
                samples = [a for a in curves[part] if a["DC_V"] == v]
                assert len(samples) == 2 and {a["AC_Vrms"] for a in samples} == {0.01, BIAS[part][1]}
                assert all({-25, 0, 25, 50, 60, 65, 75, 85} <= {t for t, _ in a["C_uF"]} for a in samples)
                val, t, ac = min(
                    (x, t, a["AC_Vrms"]) for a in samples for t, x in a["C_uF"] if low <= t <= 85
                )
                chosen.append(
                    dict(
                        part=part,
                        min_typ_uF=val,
                        degC=t,
                        ac_Vrms=ac,
                        screen_uF=(val - 0.05 * rated) * (1 - tol) * 0.95,
                    )
                )
            total = sum(q["screen_uF"] for q in chosen)
            row[str(low)] = dict(
                uF=total,
                margin_uF=total - minimum,
                further_loss_pct=100 * (1 - minimum / total),
                components=chosen,
            )
            assert (total >= minimum) == ("2x10" not in name), (name, total)
    return result


def banks(nets, parts, pos, bn, bp, mounted):
    out = {}

    def group(label, rails, n=nets, p=parts, placed=pos):
        found = {}
        for net in rails:
            for ref, pin in sorted(n[net]):
                if not ref.startswith("C"):
                    continue
                assert pin == "1"
                if (ref, "2") not in n["GND"]:
                    assert (ref, net) in [("C6", "IO_1V8"), ("C10", "CORE_1V1"), ("C15", "RAW_2V5")]
                    continue
                assert placed[ref]["Val"] == p[ref][0] and ref not in found
                found[ref] = cap_uF(p[ref][0])
        out[label] = dict(uF=round(sum(found.values()), 6), parts=found)

    group("rig", ["M_3V3"], bn, bp, mounted)
    for k, rs in {
        "slot": ["SLOT_3V3"],
        "mux": ["SELECTED_3V3"],
        "VIN": ["VIN_PROTECTED"],
        "IO": RAILS["IO"],
        "CORE": RAILS["CORE"],
        "U5": ["RAW_2V5"],
        "U46": ["RAMP_2V5", "AUX_2V5", "SERDES_2V5"],
    }.items():
        group(k, rs)
    return out


def simulate(files, trial, work):
    with ZipFile(ORIGINAL) as z, ZipFile(MONITOR) as m:
        paired = json.loads(z.read("Verification/B1.14.json"))
        supply = paired["supply"]
        mon = json.loads(m.read("Verification/B1.14-M.json"))
        assert paired["card_artwork"] == mon["card_artwork"] == json.loads(files["Checks/CAM.json"])["artwork"]
        assert mon["revision"] == "B1.14-M" and len(mon["same_plots"]) == 11
        bn, bp = read_netlist(io.BytesIO(m.read("Verification/net.xml")))
        mount = table(m.read("Assembly/CPL.csv"), "Ref")
        require_pins(bn, "M_3V3", "R7.2 TP9.1 " + " ".join("JM1." + p for p in FINGERS))
        assert (bp["R28"][2], bp["R29"][2]) == ("ERA-3VRW8201V", "ERA-3VRW1581V")
        assert bn == read_netlist(io.BytesIO(z.read("Verification/net.xml")))[0]
    mesh = supply["charge_sensitivity"]["rails"]
    rig = supply["mesh"]
    base_n, base_p = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    model = json.loads(files["Checks/thermal.json"])["57k6"]["model"]
    n, p = read_netlist(io.BytesIO(trial["Checks/net.xml"]))
    require_pins(n, "INPUT_OK", "U20.16 U44.4 U4.1 TP35.1 R116.2 U22.1", exact=True)
    require_pins(n, "CT_VIN_MONITOR", "C147.1 C166.1 U20.4", exact=True)
    assert all(p[k][2] == mpn for k, mpn in PARTS.items())
    assert [
        p[k][0].split()[0] for k in ("C144", "C147", "C167", "C171", "C172", "C173", "R173", "R184")
    ] == ["100p", "820p", "560p", "330p", "220p", "10n", "57.6k", "15M"]
    old = banks(base_n, base_p, table(files["Assembly/P2D-CPL.csv"], "Ref"), bn, bp, mount)
    new = banks(n, p, table(trial["P2D-X5R-CPL.csv"], "Ref"), bn, bp, mount)
    assert [v["uF"] for v in new.values()] == [1.4, 2.2, 2.32, 40.72, 45.3, 182.4, 32, 20.6]
    assert [k for k in new if old[k] != new[k]] == ["IO", "U5"]
    th = thresholds(n, p)
    reg = settings(348000, 332000)[0]["base"]["limits"]["regulators_V"]
    reg["IO"]["minimum_dc"], reg["IO"]["maximum_dc"] = evaluate(p, n)["U4_PWM_V"]

    class Plots:
        @staticmethod
        def read(name):
            return files[name]

        @staticmethod
        def namelist():
            return list(files)

    routes, _ = read(Plots(), pcb.LoadBoard(str(work / "Hardware/Card/x61_accel.kicad_pcb")))

    def span(k):
        return routes[k]["mm"] + 0.95 * routes[k]["count"]

    ns = (span(SRC) + span(CLK) + max(span(d) for d in (D0, D1, D2, D3))) * 0.007
    result = {
        "capacitance": capacitance(),
        "mesh_source": "P2D/B1.14 copper, M netlist and placements",
        "banks": new,
        "base_banks": old,
        "monitor_V": th,
        "PWM_V": reg,
        "route_ns": ns,
        "timing": {},
        "current": {},
    }
    for name, bank, ct, same_charge in (
        ("base", old, 1000, False),
        ("larger_only", new, 1000, True),
        ("same_slew", new, 820, False),
        ("same_charge_current", new, 820, True),
    ):
        plan = schedule(
            th,
            model,
            reg,
            bank,
            ns,
            ct2_pf=ct,
            ct2_tol=0.01 if ct == 820 else 0.02,
            io_scale=bank["IO"]["uF"] / old["IO"]["uF"] if same_charge else 1,
            aux_scale=bank["U5"]["uF"] / old["U5"]["uF"] if same_charge else 1,
        )
        rt = plan["RT"]["100"]
        budget = rt["stress"]
        split = budget["parts_ms"]
        example = budget["clocks"]["19.4"]
        free = 100 - example["example_ms"]
        u46 = split["U46_to_10"] + split["U46_from_10"]
        result["timing"][name] = dict(
            ct2_pF=ct,
            guard_us=rt["guard_us"],
            TP1_ms=budget["TP1_ms"],
            parts_ms=split,
            example=example,
            remaining_ms=free,
            U46_ON_to_full_max_ms=u46 + free,
            U46_extra_pct=100 * free / u46,
            stretched_5pct_DONE_ms=example["example_ms"] + 0.05 * u46,
            reserve_ms=plan["reserve_ms"],
            thermal_ms=plan["thermal_ms"],
        )
        if name not in ("base", "same_charge_current"):
            continue
        # Always stress peak current with the same FAST voltage slopes, even when timing assumes a slower ramp.
        power = draw(mesh, bank, rig, reg, th, plan)
        b = power["cases"]["bench_max_controlled"]
        rows = b["meshes"].values()
        host = power["cases"]["X61_3pin_max_loss"]["meshes"].values()
        stages = ["IO", "CORE", "U5", "U46"]
        adjacent = ["IO+CORE", "CORE+U5", "U5+U46"]
        rise = max(r["U46"]["min_rise_us"] for r in rows)
        joint = 1.2 * bank["U46"]["uF"] * 0.8 * 2.625 * 1000 / rise
        r = result["current"]["base" if name == "base" else "trial"] = {
            "stage_mA": {k: max(row[k]["mA"] for row in rows) for k in stages},
            "overlap_mA": {k: max(row["overlaps_mA"][k] for row in rows) for k in adjacent},
            "R7_upper_mA": b["R7_upper_mA"],
            "model_rise_us": b["min_rise_us"],
            "X61_hold_mV": {k: min(row[k]["hold_mV"] for row in host) for k in stages},
            "X61_overlap_mV": {k: min(row["stress_overlap"][k] for row in host) for k in adjacent},
            "joint_mA": joint,
            "precharge": plan["precharge"],
            "core_limit_mA": b["core_limit_mA"],
            "bench": b,
            "X61_three_pin": power["cases"]["X61_3pin_max_loss"],
        }
        if name == "base":
            assert math.isclose(b["R7_upper_mA"], mon["R7_nonoverlap_mA"])
            continue
        assert r["R7_upper_mA"] < 500 < min(r["overlap_mA"].values())
        assert r["joint_mA"] > 41.93
    assert result["timing"]["larger_only"]["remaining_ms"] < 0 < free
    return result
