"""Rebuild the B1.14-M population on the identical B1.14 PCB and re-read CAM."""

import argparse
import json
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb
from b1_14_return import card_return, compare, jig_return
from build_b1_14 import (
    CARD,
    ROOT,
    TIMER_NATIVE,
    artwork_checks,
    drill_positions,
    export,
    extra_drc,
    json_bytes,
    labels,
    old,
    original_files,
    read_netlist,
    reconstruct,
    zip_bytes,
)
from build_b1_14 import DEST as BASE
from stage_b1_12 import PARTS as FIRST
from stage_b1_12 import R
from stage_b1_13 import PARTS as SECOND

REV = "B1.14-M"
DEST = BASE.with_name(REV + ".zip")
DOC = ROOT / "docs/manufacturing/b1-14-monitor.md"
DATA = ROOT / "docs/data/b1-14-monitor.json"
PARTS = {"R28": ("8.20k 0.05% 10ppm", R, "ERA-3VRW8201V"), "R29": ("1.58k 0.05% 10ppm", R, "ERA-3VRW1581V")}


def stage(work, cli):
    stem = work / TIMER_NATIVE
    with ZipFile(BASE) as z:
        for key in z.namelist():
            if not key.startswith(("hardware/", "review/3d/vendor/")):
                continue
            path = Path(z.extract(key, work))
            if path.suffix not in (".kicad_pcb", ".kicad_sch"):
                continue
            src = path.read_bytes().decode()
            assert src.count('(rev "B1.14")') == 1
            if path.suffix == ".kicad_sch":
                src = src.replace("B1.14", REV)
            else:
                src = src.replace('(rev "B1.14")', '(rev "B1.14-M")')
            if path.suffix == ".kicad_pcb" or path.stem == "mini_power_monitor":
                for ref, (v, _, mpn) in PARTS.items():
                    prior, _, oldmpn = {**FIRST, **SECOND}[ref]
                    assert src.count(prior) == 1 and src.count(oldmpn) == 2
                    url = (
                        "https://industrial.panasonic.com/ww/products/pt/high-precision-chip-resistors/models/"
                        + mpn.replace("-", "")
                    )
                    src = (
                        src.replace(
                            "https://yageogroup.com/component-documentation/download/specsheet/" + oldmpn,
                            url,
                        )
                        .replace(oldmpn, mpn)
                        .replace(prior, v)
                    )
                    assert src.count(url) == 1
                src = src.replace("V1 to 3.089 V nominal.", "V1 to 3.095 V nominal.")
            path.write_bytes(src.encode())
    export(cli, work, stem, REV)
    subprocess.run(
        [cli, "pcb", "export", "ipcd356", "-o", work / "raw.ipc", stem.with_suffix(".kicad_pcb")],
        check=True,
    )


def verify_population(z, files):
    nets, prior = read_netlist(BytesIO(z.read("Verification/net.xml")))
    new, parts = read_netlist(BytesIO(files["Verification/net.xml"]))
    assert nets == new and parts == {**prior, **PARTS}
    assert new["M_SENSE_3V3"] == {("R28", "2"), ("R29", "1"), ("U6", "16")}
    assert {("U6", "3"), ("U6", "4"), ("R28", "1")} <= new["M_3V3"]
    assert {("R29", "2"), ("U6", "6"), ("U6", "17")} <= new["GND"]
    assert any({("U6", str(i)) for i in range(8, 13)} <= q for q in new.values())
    for key, label in [("Assembly/BOM.csv", "References"), ("Assembly/CPL.csv", "Ref")]:
        before = {r[label]: r for r in old.csv_rows(z.read(key))}
        after = {r[label]: r for r in old.csv_rows(files[key])}
        for ref, (value, _, mpn) in PARTS.items():
            if label == "Ref":
                before[ref]["Val"] = value
            else:
                before[ref].update(Value=value, MPN=mpn)
        assert before == after

    def commands(raw):
        return [
            x
            for x in raw.splitlines()
            if not x.startswith((b"%TF.CreationDate", b"%TF.ProjectId", b"G04 Created"))
        ]

    same = []
    for k, v in files.items():
        if k.endswith(".gbr"):
            assert commands(v) == commands(z.read(k)), k
            same.append(Path(k).stem.split("-")[-1])
        if k.endswith(".drl"):
            assert drill_positions(v) == drill_positions(z.read(k))
    assert len(same) == 11
    return same


def prepare(work, cli, python):
    stem = work / TIMER_NATIVE
    base = original_files()
    pcb.GetSettingsManager().LoadProject(str(stem.with_suffix(".kicad_pro")))
    board = pcb.LoadBoard(str(stem.with_suffix(".kicad_pcb")))
    files, j = old.assembly(work, base, board, cli, por=True, p2d=True, monitor=PARTS)
    j.pop("changed")
    j.update(
        revision=REV, board="B1.14", card="R4.10-P2D", release=False, measured=False, changed_vs_B1_14=PARTS
    )
    cam, _, j["fabrication"] = old.fabrication(work, board, base, por=True, revision=REV)
    files.update(cam)
    with ZipFile(BASE) as z:
        for k in z.namelist():
            if k.startswith(("hardware/", "review/3d/vendor/")):
                files[k] = (work / k).read_bytes()
        for k in ("net.xml", "ERC.json", "DRC.json"):
            files["Verification/" + k] = (work / k).read_bytes()
        j["same_plots"] = verify_population(z, files)
        files["Verification/check_b1_14_m_restart.py"] = z.read(
            "Verification/check_b1_14_restart.py"
        ).replace(b"B1.14", REV.encode())
        files["Verification/B1.14-M-restart.csv"] = z.read("Verification/B1.14-restart.csv")
    print("verified gerbers, drill, BOM and CPL", flush=True)
    for target, item in [
        ("Assembly/B1.14-M-assembly.step", "B1.14-M-assembly.step"),
        ("Review/B1.14-M.pdf", "B1.14-M-schematic.pdf"),
    ]:
        files[target] = (work / item).read_bytes()
    j["labels"] = labels(work, cli)
    j["step"] = old.step_models(python, work, base, files["Assembly/CPL.csv"], revision=REV)
    j["recovered"] = reconstruct(files)
    j["CAM_readback"] = artwork_checks(files, work)
    files["Verification/B1.14-M.json"] = json_bytes(j)
    archive = work.parent / "checked.zip"
    archive.write_bytes(zip_bytes(files))
    result, j["extra_DRC_rules"] = extra_drc(archive, cli)
    files["Verification/extra-drc.json"] = json_bytes(result)
    files["Verification/B1.14-M.json"] = json_bytes(j)
    archive.write_bytes(zip_bytes(files))
    print("verified CAM and STEP", flush=True)


def probe_map(folder, python, archive):
    from b1_14_artwork import FPGA, JIG, Flash, Scene, art, shape
    from shapely import Point, box, union_all

    script = """from check_a3_x61_fit import read_step
from pathlib import Path
import sys,json
print(json.dumps(read_step(Path(sys.argv[1]))[1]))"""
    parts = json.loads(
        subprocess.check_output(
            [python, "-c", script, folder / "monitor/B1.14-M-assembly.step"], cwd=ROOT / "scripts"
        )
    )
    with ZipFile(CARD) as card, ZipFile(archive) as rig:
        a = json.loads(card.read("Checks/step.json"))["parts"]
        s = Scene(1430, 862)
        s.label(36, 54, "B1.14-M  /  P2D     전원 감지와 측정 위치", 34, "white")
        s.label(
            36,
            94,
            "실측 전    ·    Gerber 동박과 마스크 개구    ·    STEP 몸체 외곽    ·    KiCad 상면 좌표 (mm)",
            21,
        )
        result = {}
        for x, z, side, stem, bounds, w, specs, title in [
            (
                36,
                rig,
                "F",
                JIG,
                [101.45, 146.8, 4.3, 10.1],
                54,
                [
                    ("R28.1", "M_3V3", 103.6, 147.26, "감지 전원"),
                    ("R29.2", "GND", 103.6, 152.88, "지그 기준"),
                    ("R27.2", "M_RAILS_OK", 103.82, 156.18, "U6 출력"),
                ],
                "지그 상면   /   R28 · R29",
            ),
            (
                739,
                card,
                "B",
                FPGA,
                [124.15, 104.8, 3.5, 4.3],
                117,
                [
                    ("C134.1", "SLOT_3V3", 126.83, 108.2, "카드 입력"),
                    ("C134.2", "GND", 124.8, 108.2, "카드 기준"),
                ],
                "카드 하면   /   C134",
            ),
        ]:
            s.label(x, 151, title, 25, "#75e2ce")
            left, top, width, height = bounds
            area = box(left, -top - height, left + width, -top)
            shapes = art(z, side + "_Cu", stem)
            pads = {o.attrs[".P"][:2]: o for o in shapes if isinstance(o, Flash) and ".P" in o.attrs}
            mask = union_all([shape(o) for o in art(z, side + "_Mask", stem)])
            models = (
                {k: box(v[1][0], v[1][1], v[1][3], v[1][4]) for k, v in parts.items()}
                if z == rig
                else {
                    k: box(v[0], v[1], v[3], v[4]) for k, q in a.items() if (v := q["bounds_mm"])[2] < -0.01
                }
            )
            s.window(x, 181, *bounds, w)
            copper = union_all([q for o in shapes if (q := shape(o)).intersects(area)])
            s.paint(copper, "#305061", 0.002)
            s.paint(copper.intersection(mask), "#cdab66", 0.001)
            for key, obj in models.items():
                if obj.intersects(area):
                    s.paint(obj, "#2b3646", 0.001, "#a1b1bb", 0.015)
                    if key in ("R28", "R29", "R27", "U33", "C134"):
                        s.label(obj.centroid.x - 0.28, -obj.centroid.y + 0.08, key, 0.234, "#ffffff")
            for i, (ref, net, px, py, label) in enumerate(specs, 1):
                pad = pads[tuple(ref.split("."))]
                assert pad.attrs[".N"][0].split("/")[-1] == net
                p = Point(px, -py)
                usable = shape(pad).intersection(mask).difference(union_all(list(models.values())))
                radius = p.distance(usable.boundary)
                assert usable.contains(p) and radius >= 0.09, (ref, radius)
                result[ref] = dict(side=side, net=net, xy_mm=[px, py], radius_mm=round(radius, 5))
                s.paint(p.buffer(0.09), "#ff835f", 0.001, "white", 0.015)
                s.label(px + 0.135, py - 0.09, str(i), 0.245, "#ffffff")
            s.end()
            xx = x + width * w + 24
            for i, (ref, net, px, py, label) in enumerate(specs, 1):
                y = 167 + 143 * (i - 1) + 51
                s.label(xx, y, f"{i}   {ref}   {label}", 21, "#ffb491")
                s.label(xx, y + 36, net, 18)
                s.label(xx, y + 69, f"{px:.2f}  /  {py:.2f}", 18)
            if z == rig:
                s.label(xx, 650, "R28   8.20 kΩ", 21, "white")
                s.label(xx, 687, "R29   1.58 kΩ", 21, "white")
            else:
                s.label(xx, 563, "투시 방향", 18, "#75e2ce")
                s.label(xx, 599, "하면에서 보면", 18)
                s.label(xx, 633, "좌우가 바뀝니다.", 18)
        s.label(
            36,
            782,
            "주황 점은 반경 0.09 mm의 가상 접촉 영역입니다. 납땜 형상과 팁 접근은 별도 확인합니다.",
            22,
            "white",
        )
        s.label(
            36,
            825,
            "카드를 빼고 후면에 절연 측정선을 준비합니다. 소켓 삽입 전에 받침과 선 간섭을 확인합니다.",
            21,
        )
        return s.save(), result


def package(folder, python):
    from check_a3_thermal_captures import (
        NTC_COLUMNS,
        NTC_PROFILES,
        NTC_WAVEFORM_COLUMNS,
    )
    from check_b1_14_cold import FIELDS, PROXY_MIN_MV, RISE_US, U23_WINDOW

    archive = folder / "checked.zip"
    with ZipFile(archive) as z:
        files = {k: z.read(k) for k in z.namelist()}
    report = "Verification/B1.14-M.json"
    j = json.loads(files[report])
    with ZipFile(BASE) as z:
        files["Review/B1.14-probes.svg"] = z.read("Review/B1.14-probes.svg")
        verify_population(z, files)
        paired = json.loads(z.read("Verification/B1.14.json"))
        supply = paired["supply"]
        j["card_artwork"] = paired["card_artwork"]
    analysis = compare(folder, supply)
    assert max(m["probe_error_mV"][1] for m in analysis["models"].values()) <= PROXY_MIN_MV
    assert U23_WINDOW[0] <= min(analysis["timer_ms"]) < max(analysis["timer_ms"]) <= U23_WINDOW[1]
    j["contact_analysis"] = analysis
    j["R28_floor_V"] = supply["R28_floor_V"]
    comp = supply["charge_sensitivity"]["comparison"]
    with ZipFile(CARD) as z:
        net, _ = read_netlist(BytesIO(z.read("Checks/net.xml")))
    j["charge_probes"] = {}
    for stage, pad, name in (
        ("IO", "TP9", "IO_1V8"),
        ("CORE", "TP8", "CORE_1V1"),
        ("U5", "C18", "RAW_2V5"),
        ("U46", "TP10", "RAMP_2V5"),
    ):
        assert (pad, "1") in net[name] and RISE_US[pad] >= comp["min_rise_us"][stage]
        j["charge_probes"][stage] = {
            "pad": pad + ".1",
            "net": name,
            "model_us": comp["min_rise_us"][stage],
            "screen_us": RISE_US[pad],
        }
    j["overlap_pairs_mA"] = {
        key: max(r["overlaps_mA"][key] for r in comp["meshes"].values())
        for key in ("IO+CORE", "CORE+U5", "U5+U46")
    }
    j["R7_nonoverlap_mA"] = supply["charge_sensitivity"]["comparison"]["R7_upper_mA"]
    j["R7_overlap_mA"] = max(
        max(m["overlaps_mA"].values())
        for m in supply["charge_sensitivity"]["comparison"]["meshes"].values()
    )
    pic = "Review/B1.14-M-probes.svg"
    files[pic], j["probes"] = probe_map(folder, python, archive)
    with ZipFile(CARD) as c:
        assert j["card_artwork"] == json.loads(c.read("Checks/CAM.json"))["artwork"]
        th = json.loads(c.read("Checks/thermal.json"))
        assert th["measured"] is False
        for key, limits in NTC_PROFILES.items():
            temp = th[key[4:]]["model"]["temperatures"]["hot_off"]
            assert float(limits[0]) <= temp["min_C"] < temp["max_C"] <= float(limits[1])
        from check_a3_reset_thermal_map import locate

        j["thermal"] = th
        j["thermal_access"], files["Review/B1.14-M-thermal.svg"] = locate(c, monitor=archive)
        for k in ("R173-only.csv", "R173-location.svg"):
            files["P2D/" + k] = c.read("Rework/" + k)
    files["Verification/B1.14-M-cold.csv"] = (",".join(FIELDS) + "\n").encode()
    files["Verification/P2D-inhibit.csv"] = (",".join(NTC_WAVEFORM_COLUMNS) + "\n").encode()
    files["Verification/P2D-thermal.csv"] = (",".join(NTC_COLUMNS) + "\n").encode()
    for script in ["check_b1_14_cold.py", "check_a3_thermal_captures.py"]:
        files["Verification/" + script] = (ROOT / "scripts" / script).read_bytes()
    files["Rework/B1.14-to-M.csv"] = old.csv_bytes(
        ["Reference", "Remove", "Fit", "Side", "X_mm", "Y_mm"],
        [
            dict(
                Reference=k, Remove={**FIRST, **SECOND}[k][2], Fit=v[2], Side="top", X_mm="103.600", Y_mm=y
            )
            for (k, v), y in zip(PARTS.items(), ["148.300", "151.850"], strict=True)
        ],
    )
    files["START-HERE.md"] = DOC.read_bytes().split(b"<!-- online -->")[0]
    files[report] = json_bytes(j)
    encoded = zip_bytes(files)
    with ZipFile(BytesIO(encoded)) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
    DATA.write_bytes(files[report])
    for name in (pic, "Review/B1.14-M-thermal.svg"):
        (DEST.parent / Path(name).name).write_bytes(files[name])
    DEST.write_bytes(encoded)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    cli = args.cli.resolve()
    python = args.step_python.resolve()
    with TemporaryDirectory(dir=ROOT / "build") as temp:
        folder = Path(temp)
        work = folder / "monitor"
        stage(work, cli)
        prepare(work, cli, python)
        for level in ("coarse", "fine"):
            jig_return(work, level)
            card_return(folder / "card", level)
        package(folder, python)


if __name__ == "__main__":
    main()
