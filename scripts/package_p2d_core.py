"""Build CORE as a two-part bench experiment on the existing D.2 copper, using KiCad Python."""

import io
import json
import math
import subprocess
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
from check_a3_ntc_slot import FINGERS, network
from check_p2d_charge import BENCH, MESHES, dump
from check_p2d_cn10 import CASES, extract_card, phases, run_case
from measure_p2d_core import TRIAL
from p2d_core_trial import CHANGE, PCB, SITES, change
from package_p2d_x5r import (
    Flash,
    GerberFile,
    Scene,
    box,
    check_plots,
    commands,
    dnp_refs,
    export,
    output,
    read_netlist,
    reflect,
    save,
    shape,
    table,
    union_all,
)

PREFIX = "Assembly/CORE/"
DATA = Path("docs/data/a3-p2d-core.json")
MAP = Path("review/a3-ntc-push-pull/A3-P2D-core.svg")
DOC = Path("docs/manufacturing/a3-p2d-core.md")


def stage(files, root, cli):
    v = {k: change(k, raw) if k in SITES else raw for k, raw in files.items()}
    export(root, cli, v, False)
    subprocess.run(
        [
            cli,
            "sch",
            "export",
            "pdf",
            "--pages",
            "2,5",
            "--exclude-pdf-hierarchical-links",
            "-o",
            root / "P2D-CORE-2-5.pdf",
            (root / PCB).with_suffix(".kicad_sch"),
        ],
        check=True,
    )
    (root / "trial-cam.json").write_bytes(dump(check_plots(files, root)))


def verify(files, root):
    dest = (root / PCB).parent
    for name in SITES:
        assert (root / name).read_bytes() == change(name, files[name])
    original, old = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    nets, parts = read_netlist(dest / "net.xml")
    assert original == nets and len(nets) == 435 and old.keys() == parts.keys() and len(old) == 337
    assert {r for r in parts if old[r] != parts[r]} == set(CHANGE)
    assert {("C25", "1"), ("C77", "1"), ("U1", "T6"), ("U1", "U6")} <= nets["SERDES_1V1"]
    assert ("R139", "1") in nets["CORE_1V1"] and ("R139", "2") in nets["/power/CORE_FB_TRIM"]
    logs = {"Checks/" + k: (dest / k).read_bytes() for k in ("erc.json", "drc.json", "net.xml")}
    for k in ("thermal.json", "extra-drc.json", "trial-cam.json"):
        logs["Checks/" + k] = (root / k).read_bytes()
    erc = json.loads(logs["Checks/erc.json"])["sheets"]
    assert len(erc) == 18 and not any(q["violations"] for q in erc)
    for name in ("drc", "extra-drc"):
        d = json.loads(logs["Checks/" + name + ".json"])
        assert not any(d[k] for k in ("violations", "unconnected_items", "schematic_parity"))
    assert json.loads(files["Checks/thermal.json"]) == json.loads(logs["Checks/thermal.json"])
    assert dnp_refs(logs["Checks/net.xml"]) == {"C166", "R1", "R2"}
    board = pcb.LoadBoard(str(root / PCB))
    bom = table(files["Assembly/P2D-BOM.csv"], "Reference")
    cpl = table(files["Assembly/P2D-CPL.csv"], "Ref")
    actual = table((dest / "positions.csv").read_bytes(), "Ref")
    assert len(bom) == 296 and bom.keys() == cpl.keys() == actual.keys() - {"J1", "J2"}
    changes = []
    for ref, row in bom.items():
        assert (row["Value"], row["Footprint"], row["MPN"]) == old[ref]
        if ref in CHANGE:
            value, fp, mpn = parts[ref]
            site = board.FindFootprintByReference(ref)
            assert site.GetValue() == value == CHANGE[ref]["Value"][1]
            assert site.GetFieldByName("MPN").GetText() == mpn == CHANGE[ref]["MPN"][1]
            h = float(site.GetFieldByName("HeightMax").GetText())
            assert h == {"C25": 0.8, "R139": 0.26}[ref]
            changes.append(
                dict(
                    Reference=ref,
                    Remove=row["MPN"],
                    Fit=mpn,
                    Value=value,
                    Side=cpl[ref]["Side"],
                    X_mm=float(cpl[ref]["PosX"]),
                    Y_mm=-float(cpl[ref]["PosY"]),
                    HeightMax_mm=h,
                )
            )
            row.update(Value=value, MPN=mpn)
            cpl[ref]["Val"] = value
        assert actual[ref] == cpl[ref] and cpl[ref]["Val"] == row["Value"]
        assert (row["Value"], row["Footprint"], row["MPN"]) == parts[ref]
    assert len(changes) == 2
    cam = sorted(k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl")))
    assert len(cam) == 17 and all(commands(files[k]) == commands((dest / k).read_bytes()) for k in cam)
    assert files["Checks/logical.ipc"] == (dest / "logical.ipc").read_bytes()
    logs.update(
        {
            "P2D-CORE-BOM.csv": output(list(bom.values())),
            "P2D-CORE-CPL.csv": output(list(cpl.values())),
            "changes.csv": output(changes),
            "P2D-CORE-2-5.pdf": (root / "P2D-CORE-2-5.pdf").read_bytes(),
        }
    )
    return logs, dict(
        sheets=len(erc),
        erc=0,
        drc=0,
        extra_drc=0,
        unconnected=0,
        parity=0,
        nets=len(nets),
        installed=len(cpl),
        CAM=cam,
        logical_IPC_equal=True,
        changes=changes,
        gerber=json.loads(logs["Checks/trial-cam.json"]),
    )


def timing(x, n):
    v = x["PWM_V"]["AUX"]

    def t(volts, cap):
        return (0.1302 * volts + 0.0063) * cap + (27.797 * volts + 30.54) * 0.001

    fast = t(v["minimum_dc"] - 0.008, n * 0.94805) / 2
    slow = 2 * t(v["maximum_dc"] + 0.008, n * 1.05195)
    delay = 2 * 0.404 * n * 1.05195
    base = x["timing"]["base"]
    p = base["parts_ms"]
    delta = delay + slow * 1.125 - p["U46_to_10"] - p["U46_from_10"]
    guard = 1000 * (
        270 * 0.97805 * 1.08 / 375
        + 0.75
        - max(1 - x["monitor_V"][k]["minimum_fall"] / 2.625 for k in ("AUX_2V5", "SERDES_2V5")) * slow / 0.8
    )
    r = 15 * 1.05 * 1.013
    floor = r * 0.005
    tau = r * (n * 1.05 * 1.00195 + 0.010)
    residual = 1000 * (floor + (15 - floor) * math.exp(-1200 / tau))
    if n == 10:
        assert abs(delta) < 1e-9 and abs(guard - base["guard_us"]["AUX_to_PROGRAM"]) < 1e-6
    return dict(
        fast_ms=fast,
        slow_ms=slow,
        example_ms=base["example"]["example_ms"] + delta,
        full_ms=base["example"]["full_ms"] + delta,
        guard_us=guard,
        residual_1200ms_mV=residual,
    )


def currents(files, cn10):
    x = json.loads(files["Assembly/X5R/Checks/results.json"])
    with ZipFile(BENCH) as z:
        rig = json.loads(z.read("Verification/B1.14.json"))["supply"]
    q = rig["charge_sensitivity"]
    solve = [network(q["rails"], rig["mesh"], area, FINGERS, np.full(5, 0.075), True)[0] for area in MESHES]
    meshes = [json.loads((cn10 / (k + ".json")).read_bytes()) for k in ("coarse", "fine")]
    report = dict(vin_monitor_V=x["monitor_V"]["VIN_PROTECTED"], io_V=x["PWM_V"]["IO"])
    bank = deepcopy(x["base_banks"])
    times = q["assumed_rise_ms"]

    def simulate(t):
        ph = phases(bank, t)
        current = {
            "bench": {k: 1000 * max(f(v[0], 3.361575)["total_A"] for f in solve) for k, v in ph.items()}
        }
        for case in ("three_50", "typ_source"):
            ins = [run_case(m, ph, report, CASES[case])["stages"] for m in meshes]
            current[case] = {k: 1000 * max(v[k]["card_A"] for v in ins) for k in ph}
        return current

    base = simulate(times)
    assert bank["CORE"]["parts"]["C25"] == 47 and bank["CORE"]["uF"] == 182.4
    bank["CORE"]["parts"]["C25"] = 22
    bank["CORE"]["uF"] = 157.4
    assert abs(sum(bank["CORE"]["parts"].values()) - 157.4) < 1e-6
    trial = simulate(times)
    shorter = times["CORE"] * 157.4 / 182.4
    reduced = simulate(dict(times, CORE=shorter))
    for k in trial:
        assert trial[k]["CORE"] < base[k]["CORE"] and trial[k]["U46"] == base[k]["U46"]
        assert abs(base[k]["CORE"] - reduced[k]["CORE"]) < 0.02
    ct = {}
    for n in (10, 12, 15, 18, 22):
        row = timing(x, n)
        calc = simulate(dict(times, U46=row["fast_ms"]))
        row["U46_mA"] = {k: v["U46"] for k, v in calc.items()}
        ct[str(n)] = row
    assert abs(ct["10"]["fast_ms"] - times["U46"]) < 1e-7
    return dict(
        times_ms=times,
        reduced_ms=shorter,
        current_mA=dict(base=base, trial=trial, shorter=reduced),
        C173_nF=ct,
    )


def profile(files):
    data = json.loads(files["Checks/Charge/charge.json"])
    group = {}
    for k, row in data["profiles"]["X7R"].items():
        item = group[k] = {j: row[j] for j in ("signals", "uF", "charge_mW", "estimated_gap_us")}
        item["uF"] = [157.4 if v == 182.4 else v for v in row["uF"]]
    assert TRIAL["TP8"] == math.ceil(960 * 157.4 * 1.155**2 / group["io-core"]["charge_mW"])
    return {"CORE": group}


def drawing(files, cad):
    from collections import defaultdict

    steps = json.loads(files["Checks/step.json"])["parts"]
    s = Scene(1330, 724)
    s.label(36, 51, "P2D   /   CORE 기동 전류 시험", 31, "white")
    s.label(963, 48, "8층 D.2    ·    외부 지그 전용", 21, "#ffc96d")
    s.label(
        36,
        93,
        "USB-C가 위쪽입니다. 오른쪽 그림은 카드를 좌우로 뒤집어 본 모습입니다. 전원과 USB-C를 분리한 뒤 작업합니다.",
        20,
    )
    cad["lands"] = {}
    for face, left, ref, title, other, color in [
        ("F", 36, "R139", "상면    /    U3 피드백", ["R9", "C10", "C12", "C13", "U3"], "#65e0ca"),
        ("B", 681, "C25", "하면    /    FB3 후단", ["C111", "C110", "U12", "C172", "U47"], "#ffc96d"),
    ]:
        layers = {}
        record = cad["lands"][ref] = {}
        row = next(a for a in cad["changes"] if a["Reference"] == ref)
        for layer in ("Cu", "Mask", "Paste"):
            group = layers[layer] = defaultdict(list)
            for o in GerberFile.from_string(
                files["CAM/x61_accel-" + face + "_" + layer + ".gbr"].decode()
            ).objects:
                if not isinstance(o, Flash) or not o.attrs:
                    continue
                key = o.attrs.get(".P" if layer == "Cu" else ".C", ("",))
                if not key[0]:
                    continue
                if key[0] == ref and layer == "Cu":
                    assert (
                        o.attrs[".N"][0]
                        == {"C25": ["SERDES_1V1", "GND"], "R139": ["CORE_1V1", "/power/CORE_FB_TRIM"]}[ref][
                            int(key[1]) - 1
                        ]
                    )
                group[key[0]].append(shape(o))
            assert len(group[ref]) == 2
            a, b = group[ref]
            x, y, u, v = a.bounds
            record[layer] = dict(
                size_mm=sorted([round(u - x, 5), round(v - y, 5)]), gap_mm=round(a.distance(b), 5)
            )
        cu = layers["Cu"]
        ctr = union_all(cu[ref]).centroid
        assert abs(ctr.x - row["X_mm"]) < 1e-5 and abs(ctr.y + row["Y_mm"]) < 1e-5
        assert record["Mask"] == record["Cu"]
        if face == "B":
            assert record["Cu"] == record["Paste"] == dict(size_mm=[0.8, 0.95], gap_mm=0.75)
        else:
            assert record["Cu"] == dict(size_mm=[0.4, 0.46], gap_mm=0.18)
            assert record["Paste"] == dict(size_mm=[0.318, 0.36], gap_mm=0.372)
        scale = 60 if face == "F" else 51
        x0 = 113.97 if face == "F" else 121.6
        y0 = 83.14 if face == "F" else 83.30
        x = x0 - 306 / scale
        y = y0 - 174 / scale

        def view(p, x0=x0, face=face):
            return reflect(p, xfact=-1, origin=(x0, 0)) if face == "B" else p

        s.label(left, 145, title, 22, "white")
        s.window(left, 165, x, y, 612 / scale, 348 / scale, scale)
        for name, pads in cu.items():
            if not any(p.intersects(s.bounds) for p in pads):
                continue
            c = color if ref == name else "#4d6a7f"
            if name in steps:
                a, b, _, u, v, _ = steps[name]["bounds_mm"]
                s.paint(view(box(a, b, u, v)), "#1b3247", stroke=c, sw=0.024)
            for p in pads:
                s.paint(view(p), c)
        s.end()
        for name in other + [ref]:
            center = view(union_all(cu[name]).centroid)
            xx = left + (center.x - x) * scale
            yy = 165 + (-center.y - y) * scale
            if name == "R139":
                xx -= 78
            assert 174 < yy < 505
            col = color if ref == name else "#cbdae4"
            w = 12 + len(name) * 10.5
            s.s.append(
                f'<rect x="{xx - w / 2}" y="{yy - 12}" width="{w}" height="24" rx="4" fill="#0a1926"/><text x="{xx}" y="{yy + 6}" text-anchor="middle" font-size="17" fill="{col}" font-weight="bold">{name}</text>'
            )
        s.label(
            left,
            558,
            ref + ("    64.9 Ω → 100 Ω   ·   0201" if face == "F" else "    47 µF → 22 µF   ·   0603"),
            25,
            color,
        )
        s.label(
            left,
            597,
            row["Fit"] + "     /     X %.2f    Y %.2f mm" % (row["X_mm"], row["Y_mm"]),
            20,
            "white",
        )
        s.label(
            left,
            632,
            "동박 간격 %.3f mm     /     페이스트 간격 %.3f mm"
            % (record["Cu"]["gap_mm"], record["Paste"]["gap_mm"]),
            19,
        )
    s.label(
        36,
        687,
        "기본 X7R 조립에서 두 곳만 교체합니다. 좌표는 KiCad 기준이며 각 창은 배율이 다릅니다. C173은 10 nF를 유지합니다.",
        20,
        "#adbfce",
    )
    return s.save()


def add(files, root, cn10):
    for k in list(files):
        if k.startswith(PREFIX):
            del files[k]
    logs, cad = verify(files, root)
    report = dict(
        fixture="B1.14-M",
        artwork="D.2",
        release=False,
        measured=False,
        CAD=cad,
        rise_us=TRIAL,
        profiles=profile(files),
        **currents(files, cn10),
    )
    logs["P2D-core.svg"] = drawing(files, cad)
    logs["core.json"] = dump(report)
    for key in ("ports", "step", "curves"):
        logs["Checks/" + key + ".json"] = DATA.with_name("a3-p2d-core-" + key + ".json").read_bytes()
    logs["README.md"] = DOC.read_bytes()
    for script in ("p2d_core_trial.py", "measure_p2d_core.py"):
        logs[script] = Path("scripts", script).read_bytes()
    files.update({PREFIX + k: v for k, v in logs.items()})
    MAP.write_bytes(logs["P2D-core.svg"])
    DATA.write_bytes(logs["core.json"])


def include(files, root, cli):
    from check_p2d_core import DATA as STEP
    from check_p2d_core import PORTS, generate
    from extract_p2d_core import collect

    trial = root / "core"
    stage(files, trial, cli)
    card = trial / "base.zip"
    save(card, files)
    extract_card(trial / "meshes", card)
    PORTS.write_bytes(dump(collect(card)))
    STEP.write_bytes(dump(generate(card)))
    add(files, trial, trial / "meshes")
