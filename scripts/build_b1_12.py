"""Build the B1.12 Pi 5 Mini-delay + CEM AUX engineering package on KiCad 9."""

import argparse
import json
import subprocess
from collections import Counter
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb
from audit_card_environment import Measurements
from build_b1_mini_startup import (
    ROOT,
    TIMER_NATIVE,
    TIMER_REVIEW,
    checked_release,
    csv_bytes,
    csv_rows,
    dnp_refs,
    drill_positions,
    end_to_end,
    export,
    fitted_bom,
    json_bytes,
    original_files,
    read_netlist,
    zip_bytes,
)
from check_a3_stencil import Flash, GerberFile, flash_objects
from check_b1_10_channels import (
    electrical_test,
    repair_via_masks,
    verify_channels,
    via_mask_flags,
)
from check_b1_12_events import FIELDS
from check_b1_12_supply import RAMP, compare, extract
from stage_b1_12 import DIV, OK, PARTS, PINS, PLACE, RDY, SET, G, V, stage, xy

DOC = ROOT / "docs/manufacturing/b1-12-mini-delay.md"
PIC = TIMER_REVIEW / "B1.12-Mini-delay.png"
DEST = TIMER_REVIEW / "B1.12-MINI-DELAY.zip"
DATA = ROOT / "docs/data/b1-12-mini-delay.json"


def assembly(folder, base, board, cli, *, por=False, p2d=False, monitor=None):
    if p2d:
        assert por
    updates = {}
    if por:
        from package_b1_p2c import P2
        from stage_b1_13 import PARTS as updates
        if p2d:
            from stage_b1_14 import CARD as P2
    if monitor is not None:
        assert por and p2d and set(monitor) == {"R28", "R29"}
        updates = {**updates, **monitor}
    erc, drc = [json.loads((folder / key).read_bytes()) for key in ("ERC.json", "DRC.json")]
    assert len(erc["sheets"]) == 10 and not any(sheet["violations"] for sheet in erc["sheets"])
    assert all(not drc[key] for key in ("violations", "unconnected_items", "schematic_parity"))
    nets, parts = read_netlist(folder / "net.xml")
    expected, old = read_netlist(BytesIO(base["Verification/net.xml"]))
    assert parts == {**old, **PARTS, **updates}
    expected[G].remove(("R27", "1"))
    expected[V].add(("R27", "1"))
    expected[OK].remove(("U3", "3"))
    expected[RDY] = {("U3", "3")}
    for ref, assignments in PINS.items():
        for i, name in enumerate(assignments, 1):
            expected.setdefault(name, set()).add((ref, str(i)))
    feedback = {("R69", "2")} if por else set()
    if por:
        expected[G].remove(("R69", "2"))
        expected[RDY].update(feedback)
    assert nets == expected
    assert nets[OK] == {("R27", "2"), ("U6", "5"), ("U23", "1")}
    assert nets[RDY] == {("U23", "6"), ("U3", "3"), ("R72", "1")} | feedback
    assert nets[SET] == {("U23", "3"), ("R69", "1")}
    assert nets[DIV] == {("U23", "4"), ("R70", "2"), ("R71", "1")}
    dnp = dnp_refs((folder / "net.xml").read_bytes())
    assert dnp == {"R30", "R35", "R46"} == {f.GetReference() for f in board.GetFootprints() if f.IsDNP()}
    pads = {
        (p.GetParentFootprint().GetReference(), p.GetNumber()): p.GetNetname()
        for p in board.GetPads()
        if p.GetNumber()
    }
    for net, names in nets.items():
        for key in names:
            assert pads[key] == net, (key, net, pads[key])
    fitted = {
        f.GetReference()
        for f in board.GetFootprints()
        if not f.IsDNP() and not f.GetAttributes() & pcb.FP_EXCLUDE_FROM_POS_FILES
    }
    old_cpl = {r["Ref"]: r for r in csv_rows(base["Assembly/CPL.csv"])}
    raw = {r["Ref"]: r for r in csv_rows((folder / "CPL.csv").read_bytes())}
    assert set(raw) == fitted == set(old_cpl) | set(PLACE)
    for ref, item in old_cpl.items():
        if ref == "R28" or ref in updates:
            item["Val"] = parts[ref][0]
        assert raw[ref] == item, (raw[ref], item)
    for ref, (pos, rot, _) in PLACE.items():
        row = raw[ref]
        assert (float(row["PosX"]), -float(row["PosY"])) == pos and float(row["Rot"]) == rot
        assert row["Side"] == "top" and row["Val"] == parts[ref][0]
    for ref in set(PLACE) | updates.keys():
        f = board.FindFootprintByReference(ref)
        assert f.GetFieldByName("MPN").GetText() == parts[ref][2]
    gross = (folder / "BOM.csv").read_bytes()
    files = {
        "Assembly/CPL.csv": csv_bytes(list(raw["U23"]), [raw[r] for r in sorted(raw)]),
        "Assembly/BOM.csv": fitted_bom(gross, fitted),
        "Verification/BOM-all.csv": gross,
    }
    for row in csv_rows(files["Assembly/BOM.csv"]):
        for ref in row["References"].split(","):
            assert parts[ref.strip()] == (row["Value"], row["Footprint"], row["MPN"])
    card = checked_release(
        folder.parent / ("p2d" if p2d else "p2c" if por else "r2"),
        cli,
        P2 if por else RAMP,
        "Hardware/Card",
        "x61_accel",
        "Checks/net.xml",
        "Assembly/P2D-CPL.csv" if p2d else "Assembly/P2-CPL.csv" if por else "Assembly/RAMP-CPL.csv",
    )
    assert card[1]["U46"][2] == ("TPS22997RYZR" if por else "TPS22998RYZR")
    u46 = (
        [("1", "RAW_2V5"), ("6", "RAMP_2V5"), ("5", "GND"), ("10", "/filters/AUX_GATE")]
        if por
        else [("4", "RAW_2V5"), ("6", "RAMP_2V5"), ("9", "GND")]
    )
    for pin, net in u46:
        assert ("U46", pin) in card[0][net] and card[3]["U46", pin] == net
    ports = end_to_end(card, (nets, parts, dnp, pads, fitted), mini_3v3=True, cem_aux=True)
    checks = {
        "sheets": len(erc["sheets"]),
        "erc": 0,
        "drc": 0,
        "unconnected": 0,
        "parity": 0,
        "nets": len(nets),
        "numbered_pads": len(pads),
        "fitted": len(fitted),
        "dnp": sorted(dnp),
        "changed": updates if por else PARTS,
        ("P2D_interface" if p2d else "P2C_interface" if por else "R2_interface"): ports,
        "nodes": {net: sorted(".".join(k) for k in nets[net]) for net in (OK, RDY, SET, DIV)},
    }
    return files, checks


def fabrication(folder, board, base, *, por=False, revision=None, mini_1v5=False):
    files = {
        "CAM/" + p.name: p.read_bytes()
        for p in (folder / "CAM").iterdir()
        if p.suffix in (".gbr", ".gbrjob", ".drl")
    }
    plots = {
        Path(k).stem.split("-")[-1]: GerberFile.from_string(data.decode())
        for k, data in files.items()
        if k.endswith(".gbr")
    }
    assert len(plots) == 11 and len(files) == 14
    (job,) = [json.loads(v) for k, v in files.items() if k.endswith(".gbrjob")]
    assert {f["Path"] for f in job["FilesAttributes"]} == {
        Path(k).name for k in files if k.endswith(".gbr")
    }
    holes = {}
    for k, data in files.items():
        if not k.endswith(".drl"):
            continue
        prior, now = drill_positions(base[k]), drill_positions(data)
        kind = Path(k).stem.split("-")[-1]
        holes[kind] = sum(now.values())
        if kind == "NPTH":
            assert prior == now
        else:
            assert [(p, d) for _, p, d in (prior - now).elements()] == [((100.8, 156.18), 0.3)]
            assert sorted((p, d) for _, p, d in (now - prior).elements()) == [
                (p, 0.3)
                for p in [
                    *([] if por else [(92.1, 163.15)]),
                    (95.325, 158.3),
                    (95.725, 162.2),
                    (96.925, 160.1),
                    (103.7, 162.2),
                    (105.7, 165.675),
                ]
            ]
    flags = via_mask_flags(board, plots)
    ipc = f"CAM/{revision}.ipc" if revision else "CAM/B1.13.ipc" if por else "CAM/B1.12.ipc"
    repair_via_masks(folder / "raw.ipc", folder / ipc, flags)
    checks = electrical_test(board, folder / ipc, flags)
    files[ipc] = (folder / ipc).read_bytes()
    channels = verify_channels(board, folder / "net.xml", plots, Measurements(board))
    probes = {}
    contacts = [f"{ref}.{pin}" for ref in PINS for pin in range(1, len(PINS[ref]) + 1)]
    for name in contacts + [
        "R27.1",
        "R27.2",
        "R28.1",
        "R28.2",
        "TP9.1",
        "TP2.1",
        "TP1.1",
        "R18.1",
        "U3.3",
        "U3.4",
        "U6.5",
    ]:
        ref, pin = key = tuple(name.split("."))
        pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
        (obj,) = [
            f for f in plots["F_Cu"].objects if isinstance(f, Flash) and f.attrs.get(".P", ())[:2] == key
        ]
        assert (obj.x, -obj.y) == xy(pad.GetPosition()) and obj.attrs[".N"][0].replace(
            r"\u002C", ","
        ) == pad.GetNetname()
        for layer in ("F_Mask", "F_Paste"):
            found = [
                o
                for o in plots[layer].objects
                if isinstance(o, Flash)
                and o.polarity_dark
                and (o.x, o.y) == (obj.x, obj.y)
                and o.attrs.get(".C") == (ref,)
            ]
            assert len(found) == int(layer == "F_Mask" or not ref.startswith("TP")), name
        probes[name] = [obj.x, -obj.y, pad.GetNetname().split("/")[-1]]
    stencil = "CAM/pcie_interface_bench-F_Paste.gbr"
    paste = [r[2] for r in flash_objects(files[stencil])]
    old = [r[2] for r in flash_objects(base[stencil])]
    previous = Counter(old)
    revision_paste = Counter(row for row in paste if row[0] not in PLACE)
    if mini_1v5:
        assert [r[0] for r in (previous - revision_paste).elements()] == ["R32", "R32"]
        assert [r[0] for r in (revision_paste - previous).elements()] == ["R30", "R30"]
    else:
        assert revision_paste == previous
    assert len(paste) - len(old) == len(contacts)
    # Compare both copper files to actual updated traces, including the old approach to U3.
    lines = 0
    for layer, name in ((pcb.F_Cu, "F_Cu"), (pcb.B_Cu, "B_Cu")):
        for net in (OK, RDY, SET, DIV):

            def segment(a, b, w):
                dx, dy = [round(abs(i - j), 6) for i, j in zip(a, b)]
                assert dx == dy or not dx or not dy
                assert w == 0.18
                return tuple(sorted((a, b)))

            tracks = Counter(
                segment(xy(t.GetStart()), xy(t.GetEnd()), pcb.ToMM(t.GetWidth()))
                for t in board.GetTracks()
                if not isinstance(t, pcb.PCB_VIA) and t.GetLayer() == layer and t.GetNetname() == net
            )
            actual = Counter(
                segment((t.x1, -t.y1), (t.x2, -t.y2), t.aperture.diameter)
                for t in plots[name].objects
                if hasattr(t, "x1") and t.attrs.get(".N") == (net,)
            )
            assert tracks == actual and max(actual.values(), default=0) <= 1
            lines += len(actual)
    return (
        files,
        plots,
        {
            "ipc": checks,
            "drills": holes,
            "channels": channels,
            "probes_mm": probes,
            "new_top_stencil_openings": len(contacts),
            "total_front_paste": len(paste),
            "reset_and_timer_segments": lines,
            "gerbers": len(plots),
        },
    )


def step_models(python, folder, base, cpl, *, revision="B1.12"):
    path = folder.parent / "B1.11-reference.step"
    path.write_bytes(base["Assembly/B1.11-assembly.step"])
    data = {r["Ref"]: [float(r["PosX"]), float(r["PosY"])] for r in csv_rows(cpl)}
    script = """
from check_a3_x61_fit import read_step
from pathlib import Path
import json,sys,math
bb,old = read_step(Path(sys.argv[1]))
board,parts = read_step(Path(sys.argv[2]))
pos = json.loads(sys.argv[3])
assert set(parts)==set(pos) and all(old[k]==parts[k] for k in old) and bb==board
extra = {}
for r in sorted(set(parts)-set(old)):
    model,b = parts[r]
    assert all(abs(pos[r][i] - (b[i]+b[i+3])/2) < .002 for i in (0,1)), (r,b,pos[r])
    assert b[2] >= board[5]-.05
    def gap(k):
        c = parts[k][1]
        return math.hypot(*(max(0,c[i]-b[i+3],b[i]-c[i+3]) for i in (0,1)))
    nearest = min((gap(k),k) for k in parts if r != k and parts[k][1][5] >= b[2])
    assert nearest[0] > 0, (r,nearest)
    extra[r] = {'model':model,'bounds':b,'nearest_xy_gap_mm':nearest}
print(json.dumps({'count':len(parts),'laminate':board,'added':extra}))
"""
    info = json.loads(
        subprocess.check_output(
            [python, "-c", script, path, folder / f"{revision}-assembly.step", json.dumps(data)],
            cwd=ROOT / "scripts",
        )
    )
    assert set(info["added"]) == set(PLACE)
    return info


def picture(plots, cam, *, por=False):
    """Top view with the two bottom-layer signal runs superimposed."""
    from gerbonara.utils import Tag
    from resvg_py import svg_to_bytes

    bg, well, white, quiet = "#102536", "#081a28", "#f4f9fc", "#bdd4e0"
    raw, ready, vdd = "#f6bb75", "#69e5ce", "#f0a8cb"
    parts = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="1270" height="690" viewBox="0 0 1270 690">'
            f'<rect width="1270" height="690" fill="{bg}"/>'
        )
    ]

    def text(x, y, msg, c=white, sz=17, bold=False):
        parts.append(
            f'<text x="{x}" y="{y}" fill="{c}" font-family="Arial,sans-serif" '
            f'font-size="{sz}" font-weight="{700 if bold else 400}">{msg}</text>'
        )

    text(
        26,
        38,
        "B1.13   /   Mini PCIe power-on reset" if por else "B1.12   /   Mini PCIe reset release",
        white,
        27,
        True,
    )
    text(
        26,
        70,
        "Gerber X2    •    top view    •    board coordinates in mm    •    copper, vias and silkscreen",
        quiet,
    )
    text(26, 114, "01    R27.2     U6 power good", raw, 19, True)
    text(520, 114, "02    R72.1     delayed enable to U3", ready, 19, True)
    text(983, 114, "03    Socket reset", white, 19, True)
    for x, ox, oy in [(26, 91.9, 150.3), (520, 82, 140.2)]:
        parts.append(
            f'<svg x="{x}" y="134" width="448" height="405" overflow="hidden" viewBox="{ox} {oy} 20.16 18.225">'
            f'<rect x="{ox}" y="{oy}" width="20.16" height="18.225" fill="{well}"/>'
            '<g transform="scale(1,-1)">'
        )
        for layer in ("B_Cu", "F_Cu", "F_Silkscreen"):
            for item in plots[layer].objects:
                name = "" if layer == "F_Silkscreen" else item.attrs.get(".N", ("",))[0].split("/")[-1]
                if layer == "F_Silkscreen" and not item.polarity_dark:
                    continue  # mask subtraction must not erase copper in the composite
                if layer == "B_Cu" and name not in (OK, RDY):
                    continue
                color = (
                    white
                    if layer == "F_Silkscreen"
                    else {
                        OK: raw,
                        RDY: ready,
                        V: vdd,
                        SET: "#aca2f7",
                        DIV: "#aca2f7",
                        "M_PERST_N": "#81bef6",
                        "M_PWR_EN": "#bea5fb",
                        "M_PI_PERST_N": "#fff391",
                    }.get(name, "#375466")
                )
                parts += [str(g.to_svg(fg=color, bg=well, tag=Tag)) for g in item.to_primitives()]
        parts.append("</g>")
        for pin in ("R27.2", "R72.1", "R18.1", "U3.3", "U3.4"):
            px, py, _ = cam["probes_mm"][pin]
            if ox < px < ox + 20.16 and oy < py < oy + 18.225:
                parts.append(
                    f'<circle cx="{px}" cy="{py}" r=".25" stroke="{white}" stroke-width=".07" fill="{well}"/>'
                )
        parts.append("</svg>")
    for i, (ref, name, color) in enumerate(
        [
            ("TP9.1", "3.3 V  /  after R7", vdd),
            ("R27.2", "U23 /RST" if por else "U23 IN", raw),
            ("R72.1", "U23 OUT", ready),
            ("R18.1", "Pi RST_B", "#fff391"),
            ("TP1.1", "Pi PWR_EN", "#bea5fb"),
            ("TP2.1", "PERST#", "#81bef6"),
        ]
    ):
        x, y, _ = cam["probes_mm"][ref]
        text(983, 160 + 65 * i, ref.split(".")[0] if ref.startswith("TP") else ref, color, 17, True)
        text(1055, 160 + 65 * i, name, white, 16)
        text(983, 184 + 65 * i, f"X {x:.3f}     Y {y:.3f}", quiet, 15)
    text(26, 581, "U6   2.64 ms nominal" if por else "U6   11.38–25.25 ms", raw, 21, True)
    text(303, 581, "+    U23   103.55 ms ideal" if por else "+    U23   104.62–111.67 ms", ready, 21, True)
    text(
        670,
        581,
        "=   106.19 ms   /   excludes ramp and OUT offset"
        if por
        else "=    115.99–136.92 ms   /   cold start estimate",
        white,
        21,
        True,
    )
    text(
        26,
        621,
        "Amber and teal include back copper. Crossings are on separate layers. Probe only the marked signal pads.",
        quiet,
    )
    text(
        26,
        654,
        "R69.2 returns to OUT. Never ground R69.2. Check TP2 for repeated edges. Keep SET, DIV and RT unprobed."
        if por
        else "Keep SET, DIV and RT unprobed. Check U23 IN is low at startup. Host signals gate TP2 independently.",
        quiet,
    )
    return svg_to_bytes(svg_string="".join(parts) + "</svg>", width=1905)


def render(folder, cli, *, revision="B1.12"):
    target = folder / f"{revision}-top.png"
    subprocess.run(
        [
            cli,
            "pcb",
            "render",
            "--width",
            "1600",
            "--height",
            "900",
            "--quality",
            "high",
            "--zoom",
            "7.6",
            "--pivot",
            " -3.35,-4.65,0",
            "-o",
            target,
            (folder / TIMER_NATIVE).with_suffix(".kicad_pcb"),
        ],
        check=True,
    )
    return target.read_bytes()


def package(folder, cli, python):
    base = original_files()
    stem = folder / TIMER_NATIVE
    pcb.GetSettingsManager().LoadProject(str(stem.with_suffix(".kicad_pro")))
    board = pcb.LoadBoard(str(stem.with_suffix(".kicad_pcb")))
    files, checks = assembly(folder, base, board, cli)
    cam, plots, checks["fabrication"] = fabrication(folder, board, base)
    files.update(cam)
    checks["step"] = step_models(python, folder, base, files["Assembly/CPL.csv"])
    checks["mesh"] = extract(folder)
    checks["comparison"] = compare(checks["mesh"])
    for key in base:
        if key.startswith(("hardware/", "review/3d/vendor/")):
            files[key] = (folder / key).read_bytes()
    for key in ("net.xml", "ERC.json", "DRC.json"):
        files["Verification/" + key] = (folder / key).read_bytes()
    files["Verification/B1.12.json"] = json_bytes(checks)
    files["Assembly/B1.12-assembly.step"] = (folder / "B1.12-assembly.step").read_bytes()
    files["Review/B1.12.pdf"] = (folder / "B1.12-schematic.pdf").read_bytes()
    files["Review/" + PIC.name] = picture(plots, checks["fabrication"])
    files["Review/B1.12-top.png"] = render(folder, cli)
    files["Verification/startup-events.csv"] = (",".join(FIELDS) + "\n").encode()
    files["Verification/check_b1_12_events.py"] = (ROOT / "scripts/check_b1_12_events.py").read_bytes()
    from package_b1_p2c import P2, additions

    with ZipFile(P2) as card, ZipFile(BytesIO(zip_bytes(files))) as bench:
        files.update(additions(card, bench))
    files["START-HERE.md"] = DOC.read_bytes().split(b"<!-- online -->")[0]
    blob = zip_bytes(files)
    with ZipFile(BytesIO(blob)) as z:
        assert z.testzip() is None and set(z.namelist()) == set(files)
    DATA.write_bytes(files["Verification/B1.12.json"])
    DEST.write_bytes(blob)
    PIC.write_bytes(files["Review/" + PIC.name])
    PIC.with_name("B1.12-top.png").write_bytes(files["Review/B1.12-top.png"])
    print(DEST, len(files), len(blob))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Verification requires assertions")
    cli = args.cli.resolve()
    with TemporaryDirectory(dir=ROOT / "build") as root:
        folder = Path(root) / "open"
        stem = stage(folder, cli)
        export(cli, folder, stem, "B1.12")
        subprocess.run(
            [cli, "pcb", "export", "ipcd356", "-o", folder / "raw.ipc", stem.with_suffix(".kicad_pcb")],
            check=True,
        )
        package(folder, cli, args.step_python.resolve())


if __name__ == "__main__":
    main()
