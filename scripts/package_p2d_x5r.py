"""Validate the assembly option against the existing single P2D layout. Run in KiCad Python."""

import io
import json
import subprocess
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

import pcbnew as pcb
from b1_14_artwork import Flash, GerberFile, Scene, shape
from build_b1_14 import CARD
from check_a3_reset_startup import (
    check,
    commands,
    dnp_refs,
    generate,
    read_netlist,
    table,
)
from check_a3_reset_thermal import audit
from check_a3_reset_x6s import output
from check_p2d_x5r import simulate
from measure_p2d_x5r import COLUMNS, RAW, RESTART, RISE
from p2d_x5r import BOARD, LARGE, MEDIUM, PARTS, SITES, SMALL, SPECS, TIMER, population
from package_a3_ntc_ramp import dump, save
from package_a3_reset import extended_drc
from sample_p2d_caps import CURVES
from shape_a3_reset_filter import correct_c24_height
from shapely import box, union_all
from shapely.affinity import scale as reflect

OUT = Path("docs/data/a3-p2d-x5r.json")
MAP = CARD.with_name("A3-P2D-X5R.svg")
PREFIX = "Assembly/X5R/"
DOC = Path("docs/manufacturing/a3-p2d-x5r.md")
SIGNAL = {
    "C7": "VIN_PROTECTED",
    "C11": "VIN_PROTECTED",
    "C16": "VIN_PROTECTED",
    "C8": "IO_1V8",
    "C9": "IO_1V8",
    "C17": "RAW_2V5",
    "C18": "RAW_2V5",
    "C23": "AUX_2V5",
    "C24": "SERDES_2V5",
    "C147": "CT_VIN_MONITOR",
}


def export(root, cli, files, trial):
    for name, raw in files.items():
        if name.startswith("Hardware/Card/"):
            dest = root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(population(name, raw) if trial and name in SITES else raw)
    path = root / BOARD
    check(path, cli)
    generate(path, cli)
    extended_drc(root, cli)
    audit(root, cli, 296)


def verify(root, files, trial):
    dest = (root / BOARD).parent
    for key in SITES:
        expected = population(key, files[key]) if trial else files[key]
        assert (root / key).read_bytes() == expected
    a, b = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    nodes, parts = read_netlist(dest / "net.xml")
    assert a == nodes and len(a) == 435 and parts.keys() == b.keys() and len(parts) == 337
    assert {k for k in parts if parts[k] != b[k]} == (set(PARTS) if trial else set())
    logs = {"Checks/" + key: (dest / key).read_bytes() for key in ("erc.json", "drc.json", "net.xml")}
    for key in ("extra-drc.json", "thermal.json"):
        logs["Checks/" + key] = (root / key).read_bytes()
    assert json.loads(files["Checks/thermal.json"]) == json.loads(logs["Checks/thermal.json"])
    erc = json.loads(logs["Checks/erc.json"])["sheets"]
    assert len(erc) == 18 and not any(q["violations"] for q in erc)
    for k in ("drc", "extra-drc"):
        log = json.loads(logs["Checks/" + k + ".json"])
        assert not any(log[key] for key in ("violations", "unconnected_items", "schematic_parity"))
    xml = logs["Checks/net.xml"]
    assert dnp_refs(xml) == {"C166", "R1", "R2"}
    board = pcb.LoadBoard(str(root / BOARD))
    heights = {}
    for c in ElementTree.fromstring(xml).findall("./components/comp"):
        ref = c.attrib["ref"]
        h = [
            float(f.text)
            for f in c.findall("./fields/field")
            if f.attrib["name"] in ("HeightMax", "HeightMax_mm")
        ]
        assert len(set(h)) <= 1, ref
        if ref in PARTS:
            fp = board.FindFootprintByReference(ref)
            expected = float(SPECS[PARTS[ref]][1]) if trial else (0.55 if ref == "C147" else 1)
            hh = [
                float(q.GetText()) for q in fp.GetFields() if q.GetName() in ("HeightMax", "HeightMax_mm")
            ]
            assert h == hh == [expected], (ref, h, hh)
            assert fp.GetValue() == parts[ref][0] and fp.GetFieldByName("MPN").GetText() == parts[ref][2]
            heights[ref] = expected
    assert heights.keys() == PARTS.keys()
    pos = table(files["Assembly/P2D-CPL.csv"], "Ref")
    bom = table(files["Assembly/P2D-BOM.csv"], "Reference")
    actual = table((dest / "positions.csv").read_bytes(), "Ref")
    assert (
        len(bom) == len(pos) == 296
        and bom.keys() == pos.keys()
        and actual.keys() - pos.keys() == {"J1", "J2"}
    )
    changes = []
    for ref, row in bom.items():
        assert (row["Value"], row["Footprint"], row["MPN"]) == b[ref]
        if trial and ref in PARTS:
            part = PARTS[ref]
            value, h = SPECS[part]
            assert (
                row["Manufacturer"] == "Murata"
                and (ref, "1") in nodes[SIGNAL[ref]]
                and (ref, "2") in nodes["GND"]
            )
            changes.append(
                dict(
                    Reference=ref,
                    Side=pos[ref]["Side"],
                    X_mm=pos[ref]["PosX"],
                    Y_mm=-float(pos[ref]["PosY"]),
                    Rot=pos[ref]["Rot"],
                    Net=SIGNAL[ref],
                    Remove=b[ref][2],
                    Fit=part,
                    Value=value,
                    HeightMax_mm=h,
                )
            )
            row.update(Value=value, MPN=part)
            pos[ref]["Val"] = value
        assert actual[ref] == pos[ref] and pos[ref]["Val"] == row["Value"], ref
        assert (row["Value"], row["Footprint"], row["MPN"]) == parts[ref], ref
    cam = [k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl"))]
    assert len(cam) == 17
    for k in cam:
        assert commands(files[k]) == commands((dest / k).read_bytes()), k
    assert files["Checks/logical.ipc"] == (dest / "logical.ipc").read_bytes()
    if trial:
        logs.update(
            {
                "P2D-X5R-CPL.csv": output(list(pos.values())),
                "P2D-X5R-BOM.csv": output(list(bom.values())),
                "changes.csv": output(changes),
            }
        )
    return logs, dict(
        sheets=18,
        erc=0,
        drc=0,
        extra_drc=0,
        unconnected=0,
        parity=0,
        matching_nets=len(nodes),
        matching_positions=len(pos),
        matching_CAM=sorted(cam),
        logical_IPC_equal=True,
        changes=changes,
        height_mm=heights,
    )


def lands(files, changes):
    layers = {}
    xy = {}
    for side in ("F", "B"):
        for layer in ("Cu", "Mask", "Paste"):
            name = side + "_" + layer
            objects = GerberFile.from_string(files["CAM/x61_accel-" + name + ".gbr"].decode()).objects
            group = layers[name] = defaultdict(list)
            for o in objects:
                if not isinstance(o, Flash) or not o.attrs:
                    continue
                key = o.attrs.get(".P" if layer == "Cu" else ".C", ("",))
                if not key[0]:
                    continue
                group[key[0]].append(shape(o))
                if key[0] in PARTS and layer == "Cu":
                    assert o.attrs[".N"][0] == (SIGNAL[key[0]] if key[1] == "1" else "GND")
    result = {}
    for row in changes:
        ref = row["Reference"]
        face = "F" if row["Side"] == "top" else "B"
        pads = layers[face + "_Cu"][ref]
        assert len(pads) == 2
        xy[ref] = ctr = union_all(pads).centroid
        assert abs(ctr.x - float(row["X_mm"])) < 2e-6 and abs(ctr.y + float(row["Y_mm"])) < 2e-6
        for layer in ("Mask", "Paste"):
            extra = layers[face + "_" + layer][ref]
            assert len(extra) == 2 and union_all(pads).symmetric_difference(union_all(extra)).area < 1e-9
        gap = round(pads[0].distance(pads[1]), 6)
        for p in pads:
            x, y, a, b = p.bounds
            length, width = sorted((round(a - x, 6), round(b - y, 6)))
            if ref == "C147":
                assert 0.30 <= gap <= 0.50 and 0.35 <= length <= 0.45 and 0.40 <= width <= 0.60
            else:
                assert 0.70 <= gap <= 0.90 and 0.70 <= length <= 0.80 and 0.80 <= width <= 1.0
        result[ref] = dict(
            face=face, gap_mm=gap, length_mm=length, width_mm=width, mask_and_paste_equal=True
        )
    return result, layers, xy


def drawing(files, report):
    cad = report["CAD"]
    cad["lands"], layers, _ = lands(files, cad["changes"])
    s = Scene(1440, 906)
    s.label(38, 52, "P2D   /   X5R    ·    전원부 교체 위치", 32, "white")
    s.label(978, 49, "8층 유지     /     B1.14-M 외부 시험용", 21, "#ffce82")
    s.label(38, 92, "USB-C가 위쪽입니다.  하단 세 그림은 카드를 좌우로 뒤집어 하면에서 본 모습입니다.", 21)
    palette = {MEDIUM: "#70e5c4", SMALL: "#9bc0ff", LARGE: "#ffbf68", TIMER: "#f9a9d1"}
    panels = [
        (38, 123, 436, 254, "F", "U4   ·   IO", ["C7", "C8", "C9"], ["L1", "U4"]),
        (502, 123, 436, 254, "F", "U3   ·   CORE", ["C11"], ["L2", "U3", "C12", "C13"]),
        (966, 123, 436, 254, "F", "U5   ·   RAW", ["C16", "C17", "C18"], ["L3", "U5"]),
        (38, 410, 436, 218, "B", "AUX   ·   비드 후단", ["C23"], []),
        (502, 410, 436, 218, "B", "SERDES   ·   비드 후단", ["C24"], []),
        (966, 410, 436, 218, "B", "U20   ·   CT2", ["C147"], []),
    ]
    steps = json.loads(files["Checks/step.json"])["parts"]
    for left, top, w, h, face, title, selected, around in panels:
        g = layers[face + "_Cu"]
        positions = union_all([p for ref in selected + around for p in g[ref]])
        a, b, c, d = positions.bounds
        cx = (a + c) / 2
        cy = -(d + b) / 2
        factor = min(w / (c - a + 1.55), h / (d - b + 1.25), 48 if face == "F" else 68)
        x = cx - w / factor / 2
        y = cy - h / factor / 2
        s.label(left, top + 15, ("상면" if face == "F" else "하면") + "    /    " + title, 20, "#d7e7f2")
        s.window(left, top + 30, x, y, w / factor, h / factor, factor)

        def view(p, face=face, cx=cx):
            return reflect(p, xfact=-1, origin=(cx, 0)) if face == "B" else p

        for ref, pads in g.items():
            if not any(p.intersects(s.bounds) for p in pads):
                continue
            color = palette[PARTS[ref]] if ref in selected else "#476475"
            if ref in steps:
                a1, b1, _, a2, b2, _ = steps[ref]["bounds_mm"]
                s.paint(view(box(a1, b1, a2, b2)), "#1b3247", stroke=color, sw=0.014)
            for p in pads:
                s.paint(view(p), color)
        s.end()
        for ref in selected + around:
            p = view(union_all(g[ref]).centroid)
            xx = left + (p.x - x) * factor
            yy = top + 30 + (-p.y - y) * factor
            size = 16 if ref in selected else 13
            wid = len(ref) * size * 0.64 + 6
            s.s.append(
                f'<rect x="{xx - wid / 2}" y="{yy - size * 0.71}" width="{wid}" height="{size * 1.42}" rx="4" fill="#0a1926"/>'
            )
            s.s.append(
                f'<text x="{xx}" y="{yy + size * 0.35}" text-anchor="middle" font-size="{size}" fill="{palette.get(PARTS.get(ref), "#bcccdc")}" font-weight="bold">{ref}</text>'
            )
    for i, (part, refs) in enumerate(
        ((MEDIUM, "C7 · C11 · C16 · C17 · C23 · C24"), (LARGE, "C9 · C18"), (SMALL, "C8"), (TIMER, "C147"))
    ):
        x = 38 + (i % 2) * 700
        y = 700 + (i // 2) * 75
        s.label(x, y, refs, 21, palette[part])
        s.label(
            x,
            y + 29,
            part
            + "    /    "
            + SPECS[part][0].replace("u ", " µF ").replace("820p ", "820 pF ").replace("6V3", "6.3 V"),
            19,
            "white",
        )
    s.label(
        38,
        866,
        "거버 기준 위치  •  각 창 배율 다름     /     R173 57.6 kΩ  ·  C144 100 pF 유지     /     전원과 USB-C 분리 후 작업",
        20,
    )
    return s.save()


def recheck():
    # Keep the original restart parser and state machine. Only the recorded assembly,
    # fixture, charge slope, settling comparison and combined current are different.
    code = Path("scripts/check_a3_p2d_restart.py").read_text(encoding="utf8")
    for a, b, count in [
        ("B1.13", "B1.14-M", 2),
        ("P2D Rev A3", "P2D-X5R Rev A3", 1),
        ('"C18_V"', '"C18_X5R_V"', 1),
        ('"fixture": "B1.14-M",', '"fixture": "B1.14-M",\n        "population": "P2D-X5R",', 1),
        ("1: 311", "1: 497", 1),
        ("20 * delta(1)", "32 * delta(1)", 1),
        ("489.51", "430.299", 1),
    ]:
        assert code.count(a) == count
        code = code.replace(a, b)
    return code.encode()


def check_plots(files, work):
    """Reconstruct actual conductors from the trial plots and drill files, ignoring net attributes."""
    from check_a3_fpga_balls import check_ntc_cam
    from check_a3_ntc_cam_connectivity import faults, recover

    dest = (work / BOARD).parent
    plots = {
        k: (dest / k).read_bytes() if k.endswith((".gbr", ".drl")) else v
        for k, v in files.items()
        if k.startswith("CAM/")
    }
    plots["Checks/logical.ipc"] = (dest / "logical.ipc").read_bytes()
    save(work / "plots.zip", plots)
    with ZipFile(work / "plots.zip") as z:
        pins, stats = recover(z)
        balls = check_ntc_cam(z, json.loads(files["Checks/U1.json"])["balls"])
    aliases = {p.alias: node for p, node in pins}
    assert len(pins) == 2004 and faults(pins) == ({}, {}) and not stats["unprobed_islands"]
    assert stats["barrel_contacts"] == {8: 646} and stats["npth"] == 2 and stats["conductors"] == 428
    groups = [
        ["J2_" + k, "JTAG_" + k + ("_MUX" if k == "TDO" else ""), "USB_" + k + "_1V8"]
        for k in ("TCK", "TMS", "TDI", "TDO")
    ]
    groups.extend(
        [
            ["USB_VBUS_5V", "USB_DM", "USB_DM_PORT", "USB_DP", "USB_DP_PORT"],
            ["THERM_COOL", "THERM_WARM", "INPUT_OK", "CT_VIN_MONITOR", "CT_THERMAL_OK", "GND"],
        ]
    )
    for row in groups:
        assert len({aliases[k] for k in row}) == len(row)
    matched = {k: balls[k]["matched"] for k in ("F_Cu", "F_Mask", "F_Paste")}
    assert set(matched.values()) == {381}
    return dict(
        ipc_contacts=len(pins),
        opens=0,
        shorts=0,
        islands=stats["unprobed_islands"],
        conductors=stats["conductors"],
        plated=646,
        nonplated=stats["npth"],
        distinct=groups,
        U1=matched,
    )


def add(files, work, cli):
    logs, meta = verify(work, files, True)
    result = dict(
        revision="R4.10-P2D",
        fixture="B1.14-M",
        population="P2D-X5R",
        measured=False,
        release=False,
        CAD=meta,
        **simulate(files, logs, work),
    )
    meta["readback"] = check_plots(files, work)
    result["rise_limits_us"] = RISE
    model = result["current"]["trial"]["model_rise_us"]
    assert all(RISE[r] >= model[s] for r, s in zip(RISE, ("IO", "CORE", "U5", "U46"), strict=True))
    pic = drawing(files, result)
    # Three affected sheets only. All original sheet numbers and KiCad vector labels survive.
    pdf = work / "P2D-X5R-2-5-15.pdf"
    subprocess.run(
        [
            cli,
            "sch",
            "export",
            "pdf",
            "--pages",
            "2,5,15",
            "--exclude-pdf-hierarchical-links",
            "-o",
            pdf,
            (work / BOARD).with_suffix(".kicad_sch"),
        ],
        check=True,
    )
    logs.update(
        {
            "locations.svg": pic,
            "Checks/results.json": dump(result),
            "Checks/curves.json": CURVES.read_bytes(),
            "README.md": DOC.read_bytes(),
            pdf.name: pdf.read_bytes(),
            "p2d_x5r.py": Path("scripts/p2d_x5r.py").read_bytes(),
            "Checks/restart_x5r.py": recheck(),
        }
    )
    for k in ("check_b1_14_cold.py", "measure_p2d_x5r.py"):
        logs["Checks/" + k] = (Path("scripts") / k).read_bytes()
    for name, head in (("cold", COLUMNS), ("handoff", RAW), ("restart", RESTART)):
        logs["Checks/P2D-X5R-" + name + ".csv"] = (",".join(head) + "\n").encode()
    files.update({PREFIX + k: v for k, v in logs.items()})
    OUT.write_bytes(logs["Checks/results.json"])
    MAP.write_bytes(pic)


def include(files, root, cli):
    with TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        export(work, cli, files, True)
        add(files, work, cli)


def rebuild(root, cli, ocp):
    from check_p2d_charge import include as charge_report
    from package_p2d_core import include as core_report

    root.mkdir(exist_ok=False, parents=True)
    with ZipFile(CARD) as z:
        files = {k: z.read(k) for k in z.namelist() if not k.startswith(PREFIX)}
    k = "Hardware/Card/filters.kicad_sch"
    files[k] = correct_c24_height(files[k].decode()).encode()
    files["README.md"] = Path("docs/manufacturing/a3-reset-p2d.md").read_bytes()
    export(root / "base", cli, files, False)
    base, _ = verify(root / "base", files, False)
    files.update(base)
    files["Drawings/P2D.pdf"] = (root / "base/Hardware/Card/A3-NTC-C24-trial.pdf").read_bytes()
    include(files, root, cli)
    from check_p2d_spi import compare
    from check_p2d_spi import include as spi_report

    save(root / "layers.zip", files)
    spi_report(files, root, compare(root))
    charge_report(files, root, ocp)
    core_report(files, root, cli)
    save(root / "P2D.zip", files)
    with ZipFile(root / "P2D.zip") as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
    CARD.write_bytes((root / "P2D.zip").read_bytes())


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise RuntimeError("Enable validation assertions")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    p.add_argument("--ocp-python", default="python")
    args = p.parse_args()
    assert args.folder.resolve().is_relative_to(Path("build").resolve())
    rebuild(args.folder, args.cli, args.ocp_python)
