"""Verify the P2C X6S rework and recompute startup against the B1.13 copper network."""

import csv
import io
import json
import math
import re
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from check_a3_reset_ramps import JOINT_MA, X6S_META, X6S_MIN_US
from check_a3_reset_startup import check, commands, draw, generate, read_netlist, table
from p2c_x6s import CARD, LARGE, ORIGINAL, PARTS, POWER, SMALL, VALUE, population
from package_a3_ntc_ramp import dump
from sample_p2c_caps import CURVES

BASE = "Assembly/X6S/"


def capacitance(curves, startup):
    control = curves["control"]
    assert control["part"] == ORIGINAL and control["DC_V"] == 0 and control["degC"] == 25
    ac = dict(control["Vrms_uF"])
    result = {"control_AC_ratio": ac[0.01] / ac[1], "rails": {}}
    for rail, v, old in (
        ("IO", 1.89, startup["io_filter"]["comparison"]["fitted"]["screen_uF"]),
        ("U5", 2.625, startup["capacitors"]["C17_C18_sensitivity_uF"]),
    ):
        data = result["rails"][rail] = {
            "V": v,
            "old_screen_uF": old,
            "AC_sensitivity_only_uF": old * result["control_AC_ratio"],
        }
        for low in (-25, 0):
            caps = []
            for part, n, tol, other in ((SMALL, 10, 0.10, 0.2), (LARGE, 22, 0.20, 0.1)):
                pairs = [r for r in curves["parts"][part] if r["DC_V"] == v]
                assert len(pairs) == 2 and {p["AC_Vrms"] for p in pairs} == {0.01, other}
                value, t, acv = min(
                    (c, t, row["AC_Vrms"]) for row in pairs for t, c in row["C_uF"] if low <= t <= 85
                )
                caps.append(
                    {
                        "part": part,
                        "AC_Vrms": acv,
                        "min_C": t,
                        "min_typical_uF": value,
                        "screen_uF": (value - 0.05 * n) * (1 - tol) * 0.95,
                    }
                )
            a, b = [x["screen_uF"] for x in caps]
            data[str(low)] = {
                "components": caps,
                "10+10": 2 * a,
                "10+22": a + b,
                "22+22": 2 * b,
                "loss_to_10_pct": 100 * (1 - 10 / (a + b)),
            }
            assert a + b > 10
    return result


def analysis(startup, fixture):
    result = {}
    mesh = fixture["mesh"]
    for n in [20, 32, 44]:
        banks = deepcopy(startup["banks"])
        for rail, name in (("IO", "C9"), ("U5", "C18")):
            assert banks[rail]["parts"][name] == 10
            banks[rail]["parts"][name] = n - 10 if n != 44 else 22
            if n == 44:
                banks[rail]["parts"]["C8" if rail == "IO" else "C17"] = 22
            banks[rail]["uF"] = round(sum(banks[rail]["parts"].values()), 6)
        schedule = startup["schedule"]
        power = draw(startup["card_mesh"], banks, mesh, startup["PWM_V"], startup["monitor_V"], schedule)
        bench = power["cases"]["bench_max_controlled"]
        case = power["cases"]["X61_3pin_max_loss"]
        stages = ["IO", "CORE", "U5", "U46"]
        bench_rows = bench["meshes"].values()
        host_rows = case["meshes"].values()
        adjacent = ["IO+CORE", "CORE+U5", "U5+U46"]
        result[str(n)] = {
            "bank_uF": {k: banks[k]["uF"] for k in stages},
            "min_us": bench["min_rise_us"],
            "stage_mA": {k: max(r[k]["mA"] for r in bench_rows) for k in stages},
            "overlap_mA": {k: max(r["overlaps_mA"][k] for r in bench_rows) for k in adjacent},
            "R7_upper_mA": bench["R7_upper_mA"],
            "X61_margin_mV": {k: min(r[k]["hold_mV"] for r in host_rows) for k in stages},
            "X61_overlap_mV": {k: min(r["stress_overlap"][k] for r in host_rows) for k in adjacent},
        }
        if n == 32:
            detail = power
            tr = max(r["U46"]["min_rise_us"] for r in bench_rows)
            joint = 1.2 * banks["U46"]["uF"] * 0.8 * 2.625 * 1000 / tr
            assert math.floor(joint * 100) / 100 == JOINT_MA
            fast = 2.1 / schedule["U46_fast_ms"]
            allowed = (JOINT_MA / 1.2 - banks["U46"]["uF"] * fast) / banks["U5"]["uF"]
            assert allowed > 0
            assert {
                k: X6S_MIN_US[tp] for k, tp in zip(stages, ["TP9", "TP8", "C18", "TP10"], strict=True)
            } == bench["min_rise_us"]
            lim = {"combined_mA": joint, "screen_mA": JOINT_MA, "TP10_V_ms": fast, "C18_left_V_ms": allowed}
    assert result["32"]["R7_upper_mA"] < 500 < result["44"]["stage_mA"]["U5"]
    assert result["32"]["X61_overlap_mV"]["U5+U46"] < 0
    # Preserve the soft-start model, then bound the effect of unchanged charging
    # current with extra nominal capacitance. Neither case is a measured timing.
    slow = schedule["slow_ramp_0_95_ms"]
    t = schedule["RT"]["100"]
    done = t["stress"]["clocks"]["19.4"]["example_ms"]
    assert math.isclose(done, fixture["comparison"]["done_ms"]) and math.isclose(slow, 1.5625)
    delta = {k: slow * (result["32"]["bank_uF"][k] / result["20"]["bank_uF"][k] - 1) for k in ("IO", "U5")}
    times = {}
    for label, x in (("same_slew", 0), ("same_charge_current", 1)):
        io, aux = (slow + x * delta[k] for k in ("IO", "U5"))
        deadline = done + x * sum(delta.values()) / 0.95
        times[label] = {
            "IO_95_ms": io,
            "U5_95_ms": aux,
            "DONE_ms": deadline,
            "remaining_ms": 100 - deadline,
            "max_bytes_below_100": math.ceil(163840 + (100 - deadline) * 7760) - 1,
            "B113_aligned_ms": fixture["comparison"]["ramps"]["aligned"]["ready_ms"][0] - deadline,
            "IO_CORE_us": t["guard_us"]["IO_to_CORE"]
            - 1000 * (io - slow) / 0.95 * (1 - startup["monitor_V"]["IO_1V8"]["minimum_fall"] / 1.89),
            "U5_U46_us": t["guard_us"]["U5_to_U46"] - 1000 * (aux - slow) * 0.06 / 0.95,
        }
    assert times["same_slew"]["max_bytes_below_100"] == t["stress"]["clocks"]["19.4"]["limit_B"]
    assert times["same_charge_current"]["remaining_ms"] < 0
    # C173 can improve the calculated timing at the cost of inrush. Screen separately
    # at both JP1 floors. This sensitivity row must never change the assembly files.
    ct_trials = {}
    trial_banks = deepcopy(startup["banks"])
    for rail, name in (("IO", "C9"), ("U5", "C18")):
        trial_banks[rail]["parts"][name] = 22
        trial_banks[rail]["uF"] = result["32"]["bank_uF"][rail]
    for ct, tol in ((10, 0.05195), (8.2, 0.02195)):

        def edge(v, pf):
            return ((0.1302 * v + 0.0063) * pf + 27.797 * v + 30.54) / 1000

        aux_v = startup["PWM_V"]["AUX"]
        fast_ms = edge(aux_v["minimum_dc"] - 0.008, ct * 1000 * (1 - tol)) / 2
        late_ms = 2 * edge(aux_v["maximum_dc"] + 0.008, ct * 1000 * (1 + tol))
        elapsed = (
            times["same_charge_current"]["DONE_ms"]
            + 1.125 * (late_ms - schedule["U46_slow_ms"])
            + 0.808 * (ct * (1 + tol) - 10 * 1.05195)
        )
        cases = draw(
            startup["card_mesh"],
            trial_banks,
            mesh,
            startup["PWM_V"],
            startup["monitor_V"],
            {**schedule, "U46_fast_ms": fast_ms},
        )["cases"]
        ct_trials[str(ct)] = {
            "rise_fast_ms": fast_ms,
            "rise_slow_ms": late_ms,
            "DONE_ms": elapsed,
            "JP1_3p361575_upper_mA": cases["bench_max_controlled"]["R7_upper_mA"],
            "JP1_3p3165_upper_mA": cases["bench_max_low"]["R7_upper_mA"],
            "C18_left_V_ms": (JOINT_MA / 1.2 - 20.6 * 2.1 / fast_ms) / 32,
        }
    assert ct_trials["8.2"]["JP1_3p3165_upper_mA"] > 500 > ct_trials["10"]["JP1_3p3165_upper_mA"]
    assert math.isclose(ct_trials["10"]["rise_fast_ms"], schedule["U46_fast_ms"])
    return {
        "C173_sensitivity_nF": ct_trials,
        "options": result,
        "joint": lim,
        "timing": times,
        "extra_t95_sum_ms": (100 - done) * 0.95,
    }, detail


def output(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def verify(work, cli, files):
    for name, raw in files.items():
        if name.startswith("Hardware/Card/"):
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(population(raw) if name in (CARD, POWER) else raw)
    path = work / CARD
    folder = path.parent
    check(path, cli)
    generate(path, cli)
    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    nodes, trial = read_netlist(folder / "net.xml")
    assert nodes == nets and len(nets) == 435 and len(parts) == 336 and trial.keys() == parts.keys()
    assert parts["R173"][2] == "RT0402BRD0757K6L" and parts["C144"][2] == "GRM1555C1H101FA01D"
    assert parts["C173"][2] == "GRM1555C1H103JE01D" and parts["C172"][2] == "GRM0335C1H221GA01D"
    assert {k for k in parts if parts[k] != trial[k]} == set(PARTS)
    pos = table(files["Assembly/P2-CPL.csv"], "Ref")
    bom = table(files["Assembly/P2-BOM.csv"], "Reference")
    actual = table((folder / "positions.csv").read_bytes(), "Ref")
    assert len(pos) == 295 and pos.keys() == bom.keys() and actual.keys() - pos.keys() == {"J1", "J2"}
    changed = []
    for ref, part in PARTS.items():
        assert parts[ref] == ("10u 10V X7R", "x61:C_Murata_0603_0p80x0p95", ORIGINAL)
        assert (ref, "1") in nodes["IO_1V8" if ref in ("C8", "C9") else "RAW_2V5"] and (ref, "2") in nodes[
            "GND"
        ]
        assert trial[ref] == (VALUE[part], parts[ref][1], part)
        assert bom[ref]["MPN"] == ORIGINAL and pos[ref]["Side"] == "top"
        pos[ref]["Val"] = VALUE[part]
        bom[ref].update(Value=VALUE[part], MPN=part)
        changed.append(
            {
                "Reference": ref,
                "Side": "top",
                "X_mm": pos[ref]["PosX"],
                "Y_mm": -float(pos[ref]["PosY"]),
                "From": ORIGINAL,
                "To": part,
                "Value": VALUE[part],
            }
        )
    for ref, row in bom.items():
        assert (row["Value"], row["Footprint"], row["MPN"]) == trial[ref], ref
        assert actual[ref] == pos[ref] and actual[ref]["Val"] == row["Value"], ref
    cam = [key for key in files if key.startswith("CAM/") and key.endswith((".gbr", ".drl"))]
    assert len(cam) == 17
    for key in cam:
        assert commands(files[key]) == commands((folder / key).read_bytes()), key
    logs = {"Checks/" + file: (folder / file).read_bytes() for file in ("net.xml", "drc.json", "erc.json")}
    logs.update(
        {
            "P2-X6S-BOM.csv": output(list(bom.values())),
            "P2-X6S-CPL.csv": output(list(pos.values())),
            "changes.csv": output(changed),
        }
    )
    return logs, {
        "nets": len(nodes),
        "placements": len(pos),
        "erc": 0,
        "drc": 0,
        "parity": 0,
        "unconnected": 0,
        "unchanged_CAM": sorted(cam),
        "changed": changed,
    }


def pads(files):
    """Compare actual flashes on three layers with Murata reflow table 2 (GRM18 +/-0.20)."""
    from check_a3_ntc_cam_connectivity import Flash, GerberFile, shape

    layers = {}
    for layer in ["F_Cu", "F_Mask", "F_Paste"]:
        copper = GerberFile.from_string(files[f"CAM/x61_accel-{layer}.gbr"].decode())
        grouped = layers[layer] = {ref: [] for ref in PARTS}
        for obj in copper.objects:
            if isinstance(obj, Flash) and obj.attrs:
                ref = obj.attrs.get(".P" if layer == "F_Cu" else ".C", ("",))[0]
                if ref in grouped:
                    grouped[ref].append(shape(obj))
        for ref, items in grouped.items():
            assert len(items) == 2
            items.sort(key=lambda g: g.centroid.y)
            gap = round(items[1].bounds[1] - items[0].bounds[3], 6)
            assert 0.7 <= gap <= 0.9 and gap == 0.75
            for i, pad in enumerate(items):
                x1, y1, x2, y2 = pad.bounds
                assert 0.7 <= round(y2 - y1, 6) <= 0.8 and 0.8 <= round(x2 - x1, 6) <= 1
                assert (round(y2 - y1, 6), round(x2 - x1, 6)) == (0.8, 0.95)
                assert pad.symmetric_difference(layers["F_Cu"][ref][i]).area < 1e-9
    return {
        "layers": list(layers),
        "flashes_per_layer": 8,
        "gap_mm": 0.75,
        "length_mm": 0.8,
        "width_mm": 0.95,
    }


def drawing(files, summary):
    # Upper view, each panel uses its own origin. All contacts are X2 flashes.
    copper = files["CAM/x61_accel-F_Cu.gbr"].decode()
    assert "%FSLAX46Y46*%" in copper
    pos = table(files["Assembly/P2-CPL.csv"], "Ref")
    points = {}
    for ref, pin, net, x, y in re.findall(
        r"%TO.P,([A-Z]+\d+),([0-9]+)\*%\s*%TO.N,([^*]+)\*%\s*X(\d+)Y-(\d+)D03", copper
    ):
        points.setdefault(ref, {})[pin] = (int(x) / 1e6, int(y) / 1e6, net)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="640" viewBox="0 0 1320 640" role="img"><title>P2C X6S • Top side near U4 and U5</title>',
        '<rect width="1320" height="640" fill="#101e30"/><g font-family="Segoe UI,Arial,sans-serif" fill="#f1f6fa">',
    ]

    def label(x, y, text, size=20, color="#f1f6fa", anchor="middle", bold=600):
        svg.append(
            f'<text x="{x}" y="{y}" font-weight="{bold}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{text}</text>'
        )

    def rect(x, y, w, h, color, r=5):
        svg.append(
            f'<rect x="{x - w / 2:.2f}" y="{y - h / 2:.2f}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'
        )

    label(36, 49, "P2C   /   X6S   •   Four capacitor changes", 32, anchor="start")
    label(1284, 46, "TOP VIEW     /     USB-C  ↑     /     B1.13 TRIAL ONLY", 18, "#ffd6a6", "end")
    colors = {SMALL: "#6fe5c0", LARGE: "#ffbc6a"}
    for col, (u, coil, vin, a, b, fb, rail, target) in enumerate(
        [
            ("U4", "L1", "C7", "C8", "C9", "C6", "IO_1V8", "IO"),
            ("U5", "L3", "C16", "C17", "C18", "C15", "RAW_2V5", "U5"),
        ]
    ):
        cx = 336 + col * 648
        rect(cx, 300, 612, 450, "#1a3046", 15)
        value = summary["capacitance"]["rails"][target]["0"]["10+22"]
        label(cx - 278, 115, f"{u}    /    {rail}", 24, anchor="start")
        label(cx + 278, 115, f"{value:.2f} µF  •  0 to 85 °C", 18, "#c9dcea", "end")
        x0 = float(pos[vin]["PosX"])
        for ref in [u, vin, coil, fb, a, b]:
            x, y = float(pos[ref]["PosX"]), -float(pos[ref]["PosY"])
            px = cx - 32 + (x - x0) * 63
            py = 198 + (y - 80.5) * 63
            select = ref in PARTS
            tint = colors[PARTS[ref]] if select else "#a5b5c9"
            if ref in (a, b, vin):
                p, q = points[ref]["1"], points[ref]["2"]
                assert p[2] == ("VIN_PROTECTED" if ref == vin else rail) and q[2] == "GND"
                assert (
                    math.isclose(x, p[0]) and math.isclose(x, q[0]) and math.isclose(y, (p[1] + q[1]) / 2)
                )
                assert math.isclose(q[1] - p[1], 1.55)
                rect(px, py, 68, 162, "#0e2134", 10)
                for xx, yy, _ in (p, q):
                    rect(px, 198 + (yy - 80.5) * 63, 59.85, 50.4, tint, 11)
                label(px, py + 7, ref, 20, tint)
                if select:
                    label(px, py + 105, "10 µF" if ref == a else "22 µF", 19, tint)
            else:
                w, h = (94, 94) if ref == u else (126, 101) if ref == coil else (46, 80)
                rect(px, py, w, h, "#314962")
                label(px, py + 6, ref, 17, tint)
        label(cx - 278, 503, "1 mm", 15, "#cadbe6", "start")
        rect(cx - 248, 476, 63, 4, "#cadbe6", 1)
    for i, (part, c) in enumerate(colors.items()):
        x = 55 + i * 648
        rect(x, 566, 22, 22, c)
        label(x + 26, 574, f"{'C8  +  C17' if not i else 'C9  +  C18'}     {part}", 23, c, "start")
    label(
        37,
        615,
        "F.Cu pads and placement centres   /   Grey parts stay fitted   /   C144 = 100 pF   /   R173 = 57.6 kΩ   /   Not for fabrication",
        18,
        "#bfcede",
        "start",
        400,
    )
    return ("".join(svg) + "</g></svg>\n").encode()


def add_option(root, cli, files):
    startup = json.loads(files["Checks/P2-startup.json"])
    fixture = json.loads(Path("docs/data/b1-13-mini-por.json").read_bytes())
    assert startup["revision"] == "R4.10-P2C" and not startup["measured"]
    with TemporaryDirectory(dir=root) as temp:
        logs, proof = verify(Path(temp), cli, files)
    proof["pads"] = pads(files)
    power, detail = analysis(startup, fixture)
    summary = dict(
        population="P2C-X6S",
        fixture="B1.13",
        release=False,
        measured=False,
        checks=proof,
        capacitance=capacitance(json.loads(CURVES.read_bytes()), startup),
        **power,
    )
    logs.update(
        {
            "Checks/power.json": dump(detail),
            "Checks/curves.json": CURVES.read_bytes(),
            "Checks/results.json": dump(summary),
            "P2-X6S-ramps.csv": (",".join(X6S_META) + "\n").encode(),
            "p2c_x6s.py": Path("scripts/p2c_x6s.py").read_bytes(),
            "README.md": Path("docs/manufacturing/a3-p2c-x6s.md").read_bytes(),
            "locations.svg": drawing(files, summary),
        }
    )
    return {BASE + key: value for key, value in logs.items()}
