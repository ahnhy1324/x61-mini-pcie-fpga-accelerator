"""Build B1.14-ME from the 4-layer B1.14-M for E.1 tests with a monitored 1.5 V source."""

import json
import re
import subprocess
from io import BytesIO
from itertools import product
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from build_b1_10_populations import (
    csv_bytes,
    csv_rows,
    dnp_refs,
    fitted_bom,
    flash_objects,
)
from build_b1_14_monitor import DEST as BASE
from build_b1_14_monitor import (
    TIMER_NATIVE,
    export,
    extra_drc,
    json_bytes,
    read_netlist,
    zip_bytes,
)
from card_stack_display import _expression
from qualify_p2e_industrial import commands

DEST = BASE.with_name("B1.14-ME.zip")
REV = "B1.14-ME"
DOC = Path("docs/manufacturing/b1-14-me.md")
DATA = Path("docs/data/b1-14-me.json")
NO = "bench:R_0603_1608Metric_No_Paste"
YES = "bench:R_0603_1608Metric_Option_Machine"
MPN = "RT0603BRD0719K1L"
VALUE = "19.1k 0.1% 25ppm"
REPLACE = {
    "MINI-3V3 population. Only the Mini 3.3 V rail is required.": "E.1 test. Both Mini rails required before reset release.",
    "3.3 V at JP1.2. Leave the JP1.3 supply disconnected.": "JP1.2 supplies 3.3 V. JP1.3 supplies 1.5 V.",
    "R30 is DNP. R32 = 10k and R31 = 10k sense the 3.3 V rail.": "R30 = 19.1k and R31 = 10k monitor 1.5 V. R32 is DNP.",
    "Fitted in MINI-3V3": "R32 open for E.1",
    "U6 qualifies the rail.": "U6 checks both rails.",
    "3.3 V only at JP1.2. Leave JP1.3 open.": "JP1.2 = 3.3 V. JP1.3 = 1.5 V.",
    "B1.14-M / MINI-3V3 + CEM-AUX / U6 + U23 timer": "B1.14-ME / MINI dual rail + CEM-AUX / U6 + U23",
    "Mini 3.3 V and optional USB data connection": "Mini 3.3 V and 1.5 V for E.1 tests",
    "External supplies for Mini 3.3 V or CEM 3.3 V / 12 V / 3.3 Vaux. Use one socket at a time.": "External Mini 3.3 V + 1.5 V or CEM 3.3 V / 12 V / 3.3 Vaux. Use one socket at a time.",
    "JM1 3.3 V only. U6 then U23": "JM1 dual rail. U6 then U23",
}


def stage(work, cli):
    stem = work / TIMER_NATIVE
    touched = set()
    with ZipFile(BASE) as z:
        for k in z.namelist():
            if not k.startswith(("hardware/", "review/3d/vendor/")):
                continue
            path = Path(z.extract(k, work))
            if path.suffix not in (".kicad_sch", ".kicad_pcb"):
                continue
            s = path.read_bytes().decode("utf8")
            board = path.suffix == ".kicad_pcb"
            for a, b in REPLACE.items():
                if a in s:
                    assert s.count(a) == 1
                    s = s.replace(a, b)
                    touched.add(a)
            assert s.count('(rev "B1.14-M")') == 1
            s = s.replace('(rev "B1.14-M")', '(rev "B1.14-ME")')
            if not board:
                s = re.sub(r"B1[.]14-M(?!E)", REV, s)
            if board or path.stem == "mini_power_monitor":
                for ref in ["R30", "R32"]:
                    start = s.rindex(
                        '(footprint "' if board else "(symbol (lib_id ",
                        0,
                        s.index(f'(property "Reference" "{ref}"'),
                    )
                    old = _expression(s, start)
                    on = ref == "R30"
                    before, after = (NO, YES) if on else (YES, NO)
                    assert old.count(before) == 1
                    modified = old.replace(before, after)
                    if board:
                        attr, attribute = "(attr smd dnp)", "(attr smd)"
                        off, paste = '(layers "F.Cu" "F.Mask")', '(layers "F.Cu" "F.Mask" "F.Paste")'
                        a, b = (off, paste) if on else (paste, off)
                        assert modified.count(a) == 2
                        modified = modified.replace(a, b)
                    else:
                        attr, attribute = "(dnp yes)", "(dnp no)"
                    if not on:
                        attr, attribute = attribute, attr
                    assert modified.count(attr) == 1
                    modified = modified.replace(attr, attribute)
                    if on:
                        assert (
                            modified.count("RT0603BRD0718KL") == 2 and modified.count("18k 0.1% 25ppm") == 1
                        )
                        modified = modified.replace("18k 0.1% 25ppm", VALUE).replace("RT0603BRD0718KL", MPN)
                    s = s[:start] + modified + s[start + len(old) :]
            path.write_bytes(s.encode("utf8"))
    assert touched == set(REPLACE)
    export(cli, work, stem, REV)


def check(work, cli, python):
    from collections import Counter

    from build_b1_14 import labels, old, original_files, reconstruct
    from check_p2e_cn10 import E1

    with ZipFile(BASE) as z:
        original = {k: z.read(k) for k in z.namelist()}
    stem = work / TIMER_NATIVE
    pcb.GetSettingsManager().LoadProject(str(stem.with_suffix(".kicad_pro")))
    board = pcb.LoadBoard(str(stem.with_suffix(".kicad_pcb")))
    subprocess.run(
        [cli, "pcb", "export", "ipcd356", "-o", work / "raw.ipc", stem.with_suffix(".kicad_pcb")],
        check=True,
    )
    erc = json.loads((work / "ERC.json").read_bytes())["sheets"]
    assert len(erc) == 10 and not any(r["violations"] for r in erc)
    drc = json.loads((work / "DRC.json").read_bytes())
    assert not any(drc[k] for k in ("violations", "unconnected_items", "schematic_parity"))
    raw = (work / "net.xml").read_bytes()
    n, p = read_netlist(BytesIO(raw))
    m, q = read_netlist(BytesIO(original["Verification/net.xml"]))
    assert (
        n == m and len(n) == 197 and p == dict(q, R30=(VALUE, YES, MPN), R32=(q["R32"][0], NO, q["R32"][2]))
    )
    assert dnp_refs(raw) == {"R32", "R35", "R46"}
    with ZipFile(E1) as z:
        cn, cp = read_netlist(BytesIO(z.read("Checks/net.xml")))
    assert cn["SLOT_1V5"] == {("J1", "48"), ("D6", "2")} and cn["CARD_RUN"] == {("U2", "1"), ("U48", "4")}
    assert cn["PERST_N"] == {("J1", "22"), ("R5", "1")}
    for k, pins in {
        "M_1V5_IN": "JP1.3 TP10.1 R8.1",
        "M_1V5": "R8.2 TP11.1 R30.1 JM1.6 JM1.28 JM1.48 C2.1",
        "M_SENSE_1V5": "R30.2 R31.1 R32.2 U6.15",
        "M_MON_REF": "U6.8 U6.9 U6.10 U6.11 U6.12",
        "M_RAILS_OK": "U6.5 U23.1 R27.2",
        "M_RESET_READY": "U23.6 R69.2 R72.1 U3.3",
        "M_PERST_N": "JM1.22 TP2.1 U3.4 R19.1",
    }.items():
        (net,) = [v for name, v in n.items() if name.split("/")[-1] == k]
        assert {".".join(x) for x in net} == set(pins.split())
    assert {("JP1", "1"), ("R31", "2"), ("U6", "6")} <= n["GND"]
    assert {("R32", "1"), ("U6", "3"), ("U6", "4")} <= n["M_3V3"]
    assert p["U6"][2] == "LTC2962HUD#PBF" and p["R31"][2] == "RT0603BRD0710KL"
    fitted = {r["Ref"]: r for r in csv_rows((work / "CPL.csv").read_bytes())}
    prior = {r["Ref"]: r for r in csv_rows(original["Assembly/CPL.csv"])}
    assert len(fitted) == 133 and fitted.keys() == prior.keys() - {"R32"} | {"R30"}
    assert all(fitted[k] == prior[k] for k in fitted if k != "R30")
    files = {
        k: (work / k).read_bytes() for k in original if k.startswith(("hardware/", "review/3d/vendor/"))
    }
    files["Assembly/CPL.csv"] = csv_bytes(list(fitted["R30"]), [fitted[k] for k in sorted(fitted)])
    files["Assembly/BOM.csv"] = fitted_bom((work / "BOM.csv").read_bytes(), fitted.keys())
    for r in csv_rows(files["Assembly/BOM.csv"]):
        for ref in r["References"].split(","):
            assert p[ref.strip()] == (r["Value"], r["Footprint"], r["MPN"])
    for k in ("net.xml", "ERC.json", "DRC.json", "BOM.csv"):
        files["Verification/" + k] = (work / k).read_bytes()
    j = dict(
        revision=REV,
        card="E.1",
        board="B1.14",
        fitted=len(fitted),
        nets=len(n),
        dnp=sorted(dnp_refs(raw)),
        measured=False,
        release=False,
        erc=0,
        drc=0,
        parity=0,
        unconnected=0,
        fit=fitted["R30"],
        remove=prior["R32"],
        unchanged=[],
    )
    cam, _, j["fabrication"] = old.fabrication(
        work, board, original_files(), por=True, revision=REV, mini_1v5=True
    )
    files.update(cam)
    for k, v in cam.items():
        if k.endswith("-F_Paste.gbr"):
            a, b = [Counter(t[2] for t in flash_objects(plot)) for plot in (original[k], v)]
            assert sorted(x[0] for x in (a - b).elements()) == ["R32"] * 2
            assert sorted(x[0] for x in (b - a).elements()) == ["R30"] * 2
            j["stencil"] = dict(removed=list((a - b).elements()), added=list((b - a).elements()))
        elif k.endswith((".drl", ".gbr")):
            assert commands(original[k].replace(b",B1.14-M*%", b",B1.14-ME*%")) == commands(v), k
            j["unchanged"].append(k)
    assert len(j["unchanged"]) == 12
    files["Review/B1.14-ME.pdf"] = (work / f"{REV}-schematic.pdf").read_bytes()
    files["Assembly/B1.14-ME.step"] = (work / f"{REV}-assembly.step").read_bytes()
    j["recovered"] = reconstruct(files)
    print("checked CAM", flush=True)
    temp = work.parent / "ME-check.zip"
    temp.write_bytes(zip_bytes(files))
    result, j["extra_rules"] = extra_drc(temp, cli)
    files["Verification/extra-drc.json"] = json_bytes(result)
    j["labels"] = labels(work, cli)
    refstep = work.parent / "M.step"
    refstep.write_bytes(original["Assembly/B1.14-M-assembly.step"])
    j["step"] = json.loads(
        subprocess.check_output(
            [python, "-c", STEP, refstep, work / f"{REV}-assembly.step", json.dumps(sorted(fitted))],
            cwd=Path("scripts"),
        )
    )
    tol = 0.001 + 65 * 25e-6
    u = [
        v * (1 + hi / lo) + i * hi
        for hi, lo, v, i in product(
            (19100 * (1 - tol), 19100 * (1 + tol)),
            (10000 * (1 - tol), 10000 * (1 + tol)),
            (0.4975, 0.5025),
            (-15e-9, 15e-9),
        )
    ]
    j["TP11_trip_V"] = [min(u), max(u)]
    assert 1.425 < min(u) < max(u) < 1.48
    print(j["TP11_trip_V"], j["step"], flush=True)
    files["Verification/B1.14-ME.json"] = json_bytes(j)
    temp.write_bytes(zip_bytes(files))
    return files


STEP = """
from check_a3_x61_fit import read_step
from pathlib import Path
import sys,math,json
base,prior=read_step(Path(sys.argv[1]))
board,parts=read_step(Path(sys.argv[2]))
assert base==board and set(parts)==set(json.loads(sys.argv[3]))
assert set(parts)==set(prior)-{"R32"}|{"R30"}
assert all(parts[k]==prior[k] for k in parts if k!="R30")
model,box=parts["R30"]
assert max(abs((box[i]+box[i+3])/2 - v) for i,v in enumerate([106.825,-152.35]))<.001
def gap(q):
    return math.hypot(*(max(0,q[i]-box[i+3],box[i]-q[i+3])for i in (0,1)))
closest=min((gap(b),k)for k,(_,b) in parts.items()if k!="R30" and b[5]>=box[2])
assert closest[0]>0
print(json.dumps(dict(count=len(parts),R30=box,nearest_mm=closest)))
"""


def drawing(files):
    key = "CAM/pcie_interface_bench-F_Paste.gbr"
    with ZipFile(BASE) as z:
        before = z.read(key)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="502" viewBox="0 0 1120 502">',
        '<rect width="1120" height="502" fill="#112537" rx="12"/>',
        '<g fill="#edf7fa" font-family="Malgun Gothic,sans-serif">',
        '<text x="28" y="40" font-size="21" font-weight="bold">B1.14 상면 스텐실  /  Mini PCIe 전원 감시</text>',
        '<text x="1090" y="40" text-anchor="end" font-size="16" fill="#a7c4d6">F.Paste  ·  U6 위쪽  ·  상면 기준</text>',
    ]
    for x, data, ref, title, details, color in [
        (28, before, "R32", "B1.14-M   /   D.2", "R32  10 kΩ 실장    ·    R30 미실장", "#eab078"),
        (573, files[key], "R30", "B1.14-ME   /   E.1", "R30  19.1 kΩ 실장    ·    R32 미실장", "#68e4c6"),
    ]:
        out.extend(
            [
                f'<text x="{x}" y="84" fill="{color}" font-size="19" font-weight="bold">{title}</text>',
                f'<text x="{x}" y="114" font-size="16">{details}</text>',
                f'<svg x="{x}" y="131" width="516" height="316" viewBox="102 148.15 11.5 7.04" overflow="hidden">',
                '<rect x="102" y="148.15" width="11.5" height="7.04" fill="#091725"/>',
                '<g transform="scale(1,-1)">',
            ]
        )
        for item, r, _, _, _ in flash_objects(data):
            if 101 < item.x < 114 and 147 < -item.y < 156:
                fill = color if r == ref else "#547189"
                out.extend(str(t.to_svg(fill, "#091725")) for t in item.to_primitives())
        out.append("</g>")
        for r, h, v in [
            ("R32", 109.45, 149.23),
            ("R30", 106.825, 151.53),
            ("R29", 104.62, 151.15),
            ("R31", 112.64, 154.06),
            ("U6", 108.99, 154.45),
        ]:
            ink = color if ref == r else "#c0d2de"
            out.append(
                f'<text x="{h}" y="{v}" text-anchor="middle" font-size=".385" fill="{ink}">{r}</text>'
            )
        out.append("</svg>")
    out.append(
        '<text x="28" y="481" font-size="16">R31은 두 실장 모두 10 kΩ 유지　/　R30과 R32는 동시에 실장하지 않습니다.</text></g></svg>'
    )
    return "".join(out).encode()


def package(work, files):
    files["Review/B1.14-ME.svg"] = drawing(files)
    files["START-HERE.md"] = DOC.read_bytes()
    for side in ("top", "bottom"):
        files["Review/" + side + ".png"] = (work / f"full-{side}.png").read_bytes()
    files["Assembly/Convert-M-to-ME.csv"] = csv_bytes(
        ["Order", "Side", "Ref", "Action", "MPN", "X_mm", "Y_mm"],
        [
            dict(
                Order=1,
                Side="top",
                Ref="R32",
                Action="REMOVE",
                MPN="RT0603BRD0710KL",
                X_mm=109.450,
                Y_mm=150.050,
            ),
            dict(Order=2, Side="top", Ref="R30", Action="FIT", MPN=MPN, X_mm=106.825, Y_mm=152.350),
        ],
    )
    encoded = zip_bytes(files)
    with ZipFile(BytesIO(encoded)) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        assert all(sum(k.endswith(ext) for k in z.namelist()) == 1 for ext in [".pdf", ".kicad_pcb"])
    DATA.write_bytes(files["Verification/B1.14-ME.json"])
    DEST.with_suffix(".svg").write_bytes(files["Review/B1.14-ME.svg"])
    DEST.write_bytes(encoded)


if __name__ == "__main__":
    import argparse
    from tempfile import TemporaryDirectory

    from build_b1_14 import render

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("ocp", type=Path)
    opt = parser.parse_args()
    with TemporaryDirectory(dir=Path("build").resolve()) as root:
        work = Path(root) / "work"
        stage(work, opt.cli.resolve())
        data = check(work, opt.cli.resolve(), opt.ocp.resolve())
        render(work, opt.cli.resolve())
        package(work, data)
