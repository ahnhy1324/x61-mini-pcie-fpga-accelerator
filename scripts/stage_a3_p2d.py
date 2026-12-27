"""Hand place the P2D CT discharge option. Run with KiCad 9 Python."""

from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from package_b1_p2c import P2
from shape_a3_reset_filter import correct_c24_height
from stage_a3_ntc_c24 import check, fill_zones_guarded, generate
from stage_card_direct_monitor import (
    draw,
    mm,
    set_board_field,
    substitute,
    symbol,
    uid,
    wire,
)

REV = "R4.10-P2D"
CT = "/filters/AUX_CT"
MPN = "RC0402JR-0715ML"
PROPS = {
    "MPN": MPN,
    "Manufacturer": "YAGEO",
    "HeightMax_mm": "0.40",
    "Datasheet": "https://yageogroup.com/component-documentation/download/specsheet/" + MPN,
}
CC = "USB_CC_OUT2"
SEL = "SELECTED_3V3"
G = "GND"
TP = (128.18, 87.13)
GV = (129.20, 86.76)
CV = (129.19, 87.39)
SV = (128.98, 87.95)


def schematic(folder, r, probe):
    for p in folder.glob("*.kicad_sch"):
        t = substitute(p.read_text(encoding="utf8"), '(rev "R4.10-P2C")', f'(rev "{REV}")')
        t = t.replace('(date "2026-12-27")', '(date "2026-12-28")')
        t = substitute(
            t, '(rev "R4.10-P2D")', '(rev "R4.10-P2D") (comment 2 "Artwork D.2 - debug routing")'
        )
        if p.stem == "usb_jtag":
            t = substitute(
                t,
                '(property "Footprint" "TestPoint:TestPoint_Pad_D1.0mm" (at 170.18 243.84',
                f'(property "Footprint" "{probe.GetFPIDAsString()}" (at 170.18 243.84',
            )
        if p.stem == "filters":
            t = correct_c24_height(t)
            sheet = r.GetPath().AsString().rsplit("/", 1)[0]
            assert sheet in t
            t = t.replace("(at 201.93 264.16 0)", "(at 199.39 264.16 0)").replace(
                "(at 201.93 266.7 0)", "(at 199.39 266.7 0)"
            )
            x = 214.63
            seq = [
                symbol(
                    "R184",
                    "Device:R",
                    r.GetValue(),
                    r.GetFPIDAsString(),
                    x,
                    265.43,
                    ("219.71 264.16 0", "219.71 266.7 0"),
                    PROPS,
                    (1, 2),
                    sheet,
                )
            ]
            for i, (a, b) in enumerate([(251.46, 261.62), (274.32, 269.24)]):
                key = "p2d-ct" + str(i)
                seq.extend(
                    [
                        wire(196.85, a, x, a, key + "h"),
                        wire(x, a, x, b, key + "v"),
                        f'(junction (at 196.85 {a}) (diameter 0) (color 0 0 0 0) (uuid "{uid(key)}"))',
                    ]
                )
            t = substitute(t, "Keep CT unloaded.", "Do not probe CT.")
            t = substitute(
                t,
                '(text "C173 sets the slew rate. Use a 50 V C0G part. PG pin 4 is unused."',
                "\n".join(seq)
                + '\n(text "C173 sets slew (50 V C0G). R184 discharges CT after interrupted ramps."',
            )
        p.write_text(t, encoding="utf8", newline="\n")


def layout(b, folder):
    foot = b.FindFootprintByReference
    assert not foot("R184") and b.GetCopperLayerCount() == 8
    r = foot("R178").Duplicate()
    r.SetReference("R184")
    r.SetValue("15M 5%")
    r.SetPath(pcb.KIID_PATH(foot("C173").GetPath().AsString().rsplit("/", 1)[0] + "/" + uid("R184")))
    r.SetOrientationDegrees(180)
    r.SetPosition(mm((128.51, 86.09)))
    r.Reference().SetVisible(False)
    for k, v in PROPS.items():
        set_board_field(r, k, v)
    for i, n in enumerate([CT, G], 1):
        r.FindPadByNumber(str(i)).SetNet(b.FindNet(n))
    b.Add(r)
    old = foot("TP15")
    assert old.FindPadByNumber("1").GetNetname() == CC
    probe = foot("TP39").Duplicate()
    probe.SetReference("TP15")
    probe.SetPosition(mm(TP))
    probe.SetPath(old.GetPath())
    probe.FindPadByNumber("1").SetNet(b.FindNet(CC))
    b.Delete(old)
    b.Add(probe)
    schematic(folder, r, probe)

    # Retain both barrels and the continuous In2 USB_MAIN_3V3 feed between them.
    # Cross under MCLK on In5 instead of looping around its via on In4.
    from route_a3_ntc_spi import D0

    old_io0 = [
        t
        for t in b.GetTracks()
        if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() == D0 and t.GetLayer() == pcb.In4_Cu
    ]
    assert len(old_io0) == 7
    for t in old_io0:
        b.Delete(t)
    draw(b, D0, pcb.In5_Cu, 0.125, (108.2, 106.8), (107.75, 107.25), (106.7, 107.25))
    holes = {(G, (129.17, 85.8)): GV, (CC, (129.02, 86.46)): CV, (SEL, (128.95, 87.6)): SV}
    F, B, L2, L4, L5 = pcb.F_Cu, pcb.B_Cu, pcb.In2_Cu, pcb.In4_Cu, pcb.In5_Cu
    cut = {
        (G, F, (128.06, 85.06)),
        (G, F, (128.06, 85.73)),
        (G, F, (127.46789, 86.32211)),
        (G, B, (129.41, 83.87)),
        (G, B, (129.41, 85.56)),
        (CC, F, (128.86, 86.62)),
        (CC, F, (129.02, 86.46)),
        (CC, L2, (127.51, 84.95)),
        (SEL, L4, (126.45, 88.9)),
        (SEL, L4, (127.65, 88.9)),
        (SEL, L5, (128.3, 80.0)),
        (SEL, L5, (128.3, 86.95)),
    }
    for t in list(b.GetTracks()):
        pt = tuple(round(i, 5) for i in pcb.ToMM(t.GetStart()))
        n = t.GetNetname()
        if t.Type() == pcb.PCB_VIA_T:
            if (n, pt) in holes:
                t.SetPosition(mm(holes.pop((n, pt))))
        elif (n, t.GetLayer(), pt) in cut:
            cut.remove((n, t.GetLayer(), pt))
            b.Delete(t)
    assert not cut and not holes, (cut, holes)
    draw(b, CT, F, 0.127, (129.02, 85.06), (129.02, 86.09))
    draw(b, G, F, 0.15, (128.06, 85.06), (128.06, 86.09), (127.46789, 86.68211), (127.46789, 86.79433))
    draw(b, G, B, 0.127, (129.41, 83.87), (129.41, 86.55), GV)
    draw(b, CC, F, 0.127, TP, (128.93, 87.13), CV)
    draw(b, CC, L2, 0.1016, (127.51, 84.95), (128.1, 85.54), (128.1, 86.8), (128.69, 87.39), CV)
    draw(b, SEL, L4, 0.127, (126.45, 88.9), (128.03, 88.9), SV)
    draw(b, SEL, L5, 0.127, (128.3, 80), (128.3, 87.27), SV)


def stage(root, cli):
    assert root.resolve().is_relative_to(Path("build").resolve())
    with ZipFile(P2) as z:
        for k in z.namelist():
            if k.startswith(("Hardware/Card/", "review/3d/")):
                z.extract(k, root)
    path = root / "Hardware/Card/x61_accel.kicad_pcb"
    pro = path.with_suffix(".kicad_pro")
    original = pro.read_bytes()
    b = pcb.LoadBoard(str(path))
    from shape_p2d_debug import apply

    layout(b, path.parent)
    apply(b)
    b.GetTitleBlock().SetRevision("A3 " + REV + " Artwork D.2 - debug routing")
    b.GetTitleBlock().SetDate("2026-12-28")
    b.BuildConnectivity()
    fill_zones_guarded(b)
    pcb.SaveBoard(str(path), b)
    pro.write_bytes(original)
    check(path, cli)
    generate(path, cli)
    return path


def export_models(root, cli, ocp):
    import subprocess

    path = root / "Hardware/Card/x61_accel.kicad_pcb"
    subprocess.run(
        [
            cli,
            "pcb",
            "export",
            "step",
            "--force",
            "--cut-vias-in-body",
            "--no-dnp",
            "--subst-models",
            "-o",
            root / "P2.step",
            path,
        ],
        check=True,
    )
    subprocess.run(
        [
            ocp,
            "-c",
            "import sys; sys.path[:0]=['scripts','build/ocpdeps']; from check_a3_reset_step import main,Path; main(Path(sys.argv[1]),296,('R184','C173','U46'))",
            root,
        ],
        check=True,
    )
    for side in ("top", "bottom"):
        subprocess.run(
            [
                cli,
                "pcb",
                "render",
                "--side",
                side,
                "--width",
                "1240",
                "--height",
                "1740",
                "--quality",
                "high",
                "--zoom",
                "0.94",
                "-o",
                root / (side + ".png"),
                path,
            ],
            check=True,
        )
