"""Build a separate PERST comparator layout from the reference R4.10 design."""

import argparse
import itertools
import shutil
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from extract_x61_slot import CARD
from shape_a3_reset_filter import filter24, timers
from shape_a3_reset_gate import shape_gate
from shape_a3_reset_interfaces import shape_interfaces
from shape_a3_reset_monitors import shape_monitors
from shape_a3_reset_power import edit as shape_power
from stage_a3_ntc_c24 import check, fill_zones_guarded, generate
from stage_a3_ntc_ramp import via, xy
from stage_card_direct_monitor import (
    _expression,
    draw,
    mm,
    note,
    set_board_field,
    symbol,
    uid,
    wire,
)

NAME = "TI_DBV0005A_2.6x0.95"
PART = "TLV4041R5DBVR"
SHEET = "https://www.ti.com/lit/ds/symlink/tlv4041.pdf"
IO, INPUT, SENSE, OUT = "IO_1V8", "PERST_N", "PERST_BIAS", "PERST_1V8_N"
PG = "/debug/PG_BUF"
REVISION = "R4.10-P2C"
BOM = {
    "R4": ("100k", "RC0402FR-07100KL"),
    "R5": ("301k", "RC0402FR-07301KL"),
    "R183": ("750k", "RC0402FR-07750KL"),
}
F = pcb.F_Cu


def land(folder):
    # TI 4214839/K DBV0005A. Pin 1 is upper left in component top view.
    s = f'''(footprint "{NAME}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
    (descr "TLV4041R5 TI DBV0005A, 4214839/K, SNVSB04C p34, pin 1 V+")
    (attr smd) (solder_mask_margin 0.07)
    (property "Reference" "REF**" (at 0 -2) (layer "F.SilkS") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.1))))
    (property "Value" "{PART}" (at 0 2) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.1))))
    (fp_rect(start -2.10 -1.75)(end 2.10 1.75)(stroke(width 0.05)(type solid))(fill none)(layer "F.CrtYd"))
    (fp_circle(center -1.35 -1.55)(end -1.24 -1.55)(stroke(width 0.12)(type solid))(fill solid)(layer "F.SilkS"))
    (fp_poly (pts(xy -0.8 -1)(xy -0.35 -1.45)(xy 0.8 -1.45)(xy 0.8 1.45)(xy -0.8 1.45))
      (stroke(width 0.1)(type solid))(fill none)(layer "F.Fab"))
    '''
    for i, (x, y) in enumerate([(-1.30, -0.95), (-1.30, 0), (-1.30, 0.95), (1.30, 0.95), (1.30, -0.95)], 1):
        s += f'(pad "{i}" smd roundrect (at {x} {y})(size 1.1 0.6)(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio 0.08333333))\n'
    s += '(model "${KIPRJMOD}/../../review/3d/vendor/DBV0005A-maximum.step" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0))))'
    target = folder.parent.parent / "review/3d/vendor/DBV0005A-maximum.step"
    shutil.copyfile(folder.parent.parent / target.name, target)
    lib = folder / "x61.pretty"
    (lib / (NAME + ".kicad_mod")).write_text(s + "\n", encoding="utf8", newline="\n")
    return pcb.FootprintLoad(str(lib.resolve()), NAME)


def layout(b, folder):
    foot = b.FindFootprintByReference
    old = foot("U7")
    nc = b.FindNet("unconnected-(U7-NC-Pad1)")
    nc.SetNetname("unconnected-(U7-NC-Pad3)")
    new = pcb.NETINFO_ITEM(b, SENSE)
    b.Add(new)
    u = land(folder)
    u.SetReference("U7")
    u.SetFPIDAsString("x61:" + NAME)
    u.SetPath(old.GetPath())
    u.SetValue(PART)
    for k, v in {
        "Manufacturer": "Texas Instruments",
        "Datasheet": SHEET,
        "MPN": PART,
        "HeightMax_mm": "1.45",
    }.items():
        set_board_field(u, k, v)
    b.Delete(old)
    b.Add(u)
    u.SetOrientationDegrees(90)
    u.SetPosition(mm((103.36, 111.35)))
    for i, (n, func, kind) in enumerate(
        [
            (IO, "V+", "power_in"),
            ("GND", "V-", "power_in"),
            (None, "NC", "no_connect"),
            (SENSE, "IN", "input"),
            (OUT, "OUT", "output"),
        ],
        1,
    ):
        pad = u.FindPadByNumber(str(i))
        pad.SetNet(nc if n is None else b.FindNet(n))
        pad.SetPinFunction(func)
        pad.SetPinType(kind)
    r = foot("R4").Duplicate()
    r.SetReference("R183")
    r.SetPath(pcb.KIID_PATH(u.GetPath().AsString().rsplit("/", 1)[0] + "/" + uid("bias/R183")))
    b.Add(r)
    for ref, x, y, angle, pin1, pin2 in [
        ("R5", 105.025, 107.34, 270, INPUT, SENSE),
        ("R4", 104.39268, 108.778, 180, SENSE, "GND"),
        ("R183", 103.61, 107.465, 0, IO, SENSE),
        ("C5", 102.86, 113.95, 0, IO, "GND"),
    ]:
        f = foot(ref)
        f.SetOrientationDegrees(angle)
        f.SetPosition(mm((x, y)))
        f.Reference().SetVisible(False)
        if ref in BOM:
            value, mpn = BOM[ref]
            f.SetValue(value)
            set_board_field(f, "MPN", mpn)
        for pin, n in enumerate((pin1, pin2), 1):
            f.FindPadByNumber(str(pin)).SetNet(b.FindNet(n))
    # Use the same 0.5 mm probe land as TP1.
    old = foot("TP13")
    probe = foot("TP1").Duplicate()
    probe.SetReference("TP13")
    probe.SetValue(old.GetValue())
    probe.SetPath(old.GetPath())
    probe.SetPosition(mm((101.04, 112.42)))
    probe.FindPadByNumber("1").SetNet(b.FindNet("USB_AUX3V3"))
    b.Delete(old)
    b.Add(probe)
    cc = "USB_CC_HIGH_N"
    for t in list(b.GetTracks()):
        a, e, n, l = xy(t.GetStart()), xy(t.GetEnd()), t.GetNetname(), t.GetLayer()
        hole = isinstance(t, pcb.PCB_VIA)
        if (
            n == OUT
            and (l == pcb.In4_Cu or l == F and a[0] < 105 or l == pcb.In2_Cu and a[1] > 110)
            or n == INPUT
            and l == F
            and not hole
            or n == "GND"
            and l == F
            and a in [(103.05, 109.2125), (103.35, 109.5125), (104.83, 113.0875)]
            and (not hole or a == (104.83, 113.0875))
            or n == "SLOT_3V3"
            and l == F
            and a
            in [
                (104.65, 111.7875),
                (104.65, 112.5375),
                (103.9, 113.2875),
                (104.22, 113.6075),
                (104.22, 115.03),
            ]
            or n == IO
            and l == F
            and a in [(101.14, 109.72), (100.6, 109.18)]
            or n == "USB_AUX3V3"
            and (a == (101.65, 112.3) or a == (101.65, 111.5) or e == (101.65, 111.5))
            or n == "GND"
            and (
                (hole and a == (103.05, 109.2125))
                or l == pcb.B_Cu
                and a in [(102.85, 109.35), (102.9875, 109.2125)]
            )
            or n == PG
            and l == F
            and not hole
            and 104 <= a[1] <= 115.65
            # Move the OUT1 test land to the existing U30-side via.
            or n == cc
            and (l == F and a[1] > 105 or l == pcb.In5_Cu and (a[0] < 108.7 or a == (108.7, 93.89375)))
            or n == "PROGRAM_N"
            and l == F
            and not hole
            and a[0] in [102.55, 102.75]
        ):
            b.Delete(t)
    # Q1 gate tap is the only remaining load on this J1 branch.
    for t in list(b.GetTracks()):
        if isinstance(t, pcb.PCB_VIA):
            continue
        if t.GetNetname() == "SLOT_3V3" and t.GetLayer() == F and xy(t.GetStart()) == (104.36, 115.17):
            b.Delete(t)
        elif t.GetNetname() in (INPUT, OUT):
            t.SetWidth(pcb.FromMM(0.127))
    draw(b, "SLOT_3V3", F, 0.15, (104.95, 115.17), (104.51, 115.17), (104.36, 115.32), (104.36, 116.84))
    # Signal pads are top, V+/V- and the bypass capacitor face bottom.
    via(b, OUT, 101.73, 110.58)
    draw(b, OUT, F, 0.127, (102.41, 110.05), (102.26, 110.05), (101.73, 110.58))
    draw(b, OUT, pcb.In2_Cu, 0.127, (101.73, 110.58), (102.845, 110.58), (105.125, 108.3))
    via(b, "USB_AUX3V3", 101.50, 111.56, 0.39, 0.15)
    draw(b, "USB_AUX3V3", F, 0.15, (101.50, 111.56), (101.50, 111.96), (101.04, 112.42))
    draw(b, "USB_AUX3V3", pcb.In4_Cu, 0.15, (101.50, 111.56), (101.50, 113.47), (101.65, 113.62))
    via(b, "GND", 103.05, 109.2125, 0.435, 0.2)
    draw(b, "GND", pcb.B_Cu, 0.18, (102.85, 109.35), (102.9875, 109.2125), (103.05, 109.2125))
    foot("R122").SetPosition(mm((108.63, 114.2)))
    draw(b, IO, F, 0.18, (102.41, 112.65), (102.41, 113.95))
    draw(b, "GND", F, 0.18, (103.36, 112.65), (103.36, 113.95))
    draw(
        b,
        "GND",
        F,
        0.18,
        (103.36, 112.65),
        (103.36, 112.10),
        (102.74567, 111.48567),
        (102.34211, 111.48567),
    )
    # Apply the board’s existing 0.39 / 0.15 mm via geometry near the divider.
    for t in b.GetTracks():
        if (
            t.GetNetname() == "PROGRAM_N"
            and isinstance(t, pcb.PCB_VIA)
            and xy(t.GetPosition()) == (102.55, 107.8625)
        ):
            t.SetWidth(pcb.FromMM(0.39))
            t.SetDrill(pcb.FromMM(0.15))
    for t in b.GetTracks():
        if isinstance(t, pcb.PCB_VIA) and xy(t.GetPosition()) in [(103.88268, 108.78638), (124.70, 76.1)]:
            t.SetWidth(pcb.FromMM(0.39))
            t.SetDrill(pcb.FromMM(0.15))
    for t in b.GetTracks():
        if t.GetNetname() == cc:
            if isinstance(t, pcb.PCB_VIA) and xy(t.GetPosition()) == (124.7, 76.1):
                t.SetPosition(mm((124.725, 76.075)))
            elif xy(t.GetStart()) == (124.7, 76.1):
                t.SetStart(mm((124.725, 76.075)))
                t.SetEnd(mm((124.725, 76.325)))
            elif xy(t.GetEnd()) == (124.7, 76.1):
                t.SetEnd(mm((124.725, 76.075)))
                t.SetStart(mm((124.725, 76.325)))
            elif xy(t.GetStart()) == (124.7, 76.35):
                t.SetStart(mm((124.725, 76.325)))
            elif xy(t.GetEnd()) == (124.7, 76.35):
                t.SetEnd(mm((124.725, 76.325)))
    for t in list(b.GetTracks()):
        if t.GetNetname() != "VIN_PROTECTED":
            continue
        if isinstance(t, pcb.PCB_VIA) and xy(t.GetPosition()) == (104.15, 108.20):
            t.SetPosition(mm((104.18, 108.155)))
            t.SetWidth(pcb.FromMM(0.39))
            t.SetDrill(pcb.FromMM(0.15))
        elif t.GetLayer() == pcb.In4_Cu and xy(t.GetStart()) == (104.15, 108.2):
            t.SetStart(mm((104.18, 108.155)))
            t.SetEnd(mm((103.395, 108.155)))
        elif t.GetLayer() == pcb.In4_Cu and xy(t.GetStart()) == (103.35, 108.2):
            t.SetStart(mm((103.395, 108.155)))
        elif t.GetLayer() == pcb.In5_Cu and xy(t.GetEnd()) == (104.15, 108.2):
            t.SetEnd(mm((104.18, 108.155)))
            t.SetStart(mm((104.055, 108.28)))
        elif t.GetLayer() == pcb.In5_Cu and xy(t.GetEnd()) == (104.07, 108.28):
            t.SetEnd(mm((104.055, 108.28)))
        elif t.GetLayer() == pcb.B_Cu and xy(t.GetEnd()) == (104.15, 108.2):
            b.Delete(t)
        elif t.GetLayer() == pcb.B_Cu and xy(t.GetEnd()) == (104.225, 108.2):
            t.SetEnd(mm((104.18, 108.155)))

    for t in b.GetTracks():
        if t.GetNetname() == "PROGRAM_N" and t.GetLayer() == pcb.In5_Cu:
            if xy(t.GetStart()) == (103.9125, 107.8625):
                t.SetStart(mm((103.89, 107.8625)))
                t.SetEnd(mm((105.15, 106.6025)))
            elif xy(t.GetEnd()) == (103.9125, 107.8625):
                t.SetEnd(mm((103.89, 107.8625)))
            elif xy(t.GetStart()) == (105.15, 106.625):
                t.SetStart(mm((105.15, 106.6025)))
    foot("TP14").SetPosition(mm((124.725, 76.075)))

    foot("TP1").SetPosition(mm((102.55, 108.53)))
    draw(b, "PROGRAM_N", F, 0.127, (102.55, 107.8625), (102.55, 108.53))
    for t in list(b.GetDrawings()):
        if (
            t.GetLayer() == pcb.F_SilkS
            and isinstance(t, pcb.PCB_SHAPE)
            and 102 < xy(t.GetPosition())[0] < 106
            and 105 < xy(t.GetPosition())[1] < 110
        ):
            b.Delete(t)
            continue
        if isinstance(t, pcb.PCB_TEXT) and t.GetText() == "OUT1" and t.GetLayer() == pcb.F_SilkS:
            # Keep TP14 legible beyond the 5.8 mm right screw inspection circle.
            t.SetText("O1")
            t.SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
            t.SetPosition(mm((124.395, 75.31)))
            t.SetTextSize(mm((0.55, 0.8)))
            t.SetTextThickness(pcb.FromMM(0.10))
        if isinstance(t, pcb.PCB_TEXT) and t.GetText() == "PRG" and t.GetLayer() == pcb.F_SilkS:
            t.SetTextSize(mm((0.55, 0.80)))
            t.SetTextThickness(pcb.FromMM(0.10))
            t.SetPosition(mm((101.18, 109.98)))
            t.SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
    draw(b, IO, F, 0.15, (101.50, 107.37), (103.005, 107.37), (103.10, 107.465))
    draw(
        b,
        SENSE,
        F,
        0.127,
        (104.31, 110.05),
        (104.31, 109.37068),
        (104.90268, 108.778),
        (104.90268, 107.97232),
        (105.025, 107.85),
    )
    draw(b, SENSE, F, 0.127, (104.12, 107.465), (104.64, 107.465), (105.025, 107.85))
    draw(
        b,
        INPUT,
        F,
        0.127,
        (113.825, 115.25),
        (109.935, 115.25),
        (109.665, 114.98),
        (109.665, 113.445),
        (108.58, 112.36),
        (108.58, 110.93),
        (107.625, 109.975),
        (106.575, 109.975),
        (105.63, 109.03),
        (105.63, 107.16),
        (105.30, 106.83),
        (105.025, 106.83),
    )
    via(b, PG, 100.85, 108.20, 0.39, 0.15)
    draw(
        b,
        PG,
        pcb.In2_Cu,
        0.127,
        (106.3, 104.65),
        (105.9, 105.05),
        (102.72, 105.05),
        (102.38, 105.39),
        (101.90, 105.39),
        (100.85, 106.44),
        (100.85, 108.20),
    )
    draw(
        b,
        PG,
        F,
        0.127,
        (100.85, 108.20),
        (100.85, 109.17),
        (101.26, 109.58),
        (101.26, 110.71),
        (101.915, 111.365),
        (101.915, 114.265),
        (102.88, 115.23),
        (103.43, 115.23),
        (103.85, 115.65),
    )
    foot("R171").Reference().SetTextSize(mm((0.58, 0.80)))
    foot("R171").Reference().SetTextThickness(pcb.FromMM(0.105))
    foot("R171").Reference().SetPosition(mm((111.32, 113.36)))
    foot("R122").Reference().SetPosition(mm((108.33, 115.70)))
    return b


def tidy_power(file):
    """Keep U8 text off pin 1 and the supply label clear of the heading rule."""
    sheet = file.read_bytes()
    for old, new in [
        (b'"U8" (at 254.0 44.45 0)', b'"U8" (at 266.7 41.91 0)'),
        (b'"TPS3808G18DRVR" (at 254.0 46.99 0)', b'"TPS3808G18DRVR" (at 266.7 45.72 0)'),
        (b'(at 254.0 38.1 90) (effects (font (size .85 .85)) (justify left))',
         b'(at 254.0 38.1 180) (effects (font (size .85 .85)) (justify right))'),
        (b'"CORE_FB_TRIM" (at 149.86 176.53 180)', b'"CORE_FB_TRIM" (at 149.86 177.8 180)'),
    ]:
        assert sheet.count(old) == 1, old
        sheet = sheet.replace(old, new)
    file.write_bytes(sheet)


def schematic(folder, b):
    tidy_power(folder / 'power.kicad_sch')
    import re

    def update_lib(s, pfx):
        name = "74AUP1G07GW_PERST"
        old = _expression(s, s.index(f'(symbol "{pfx}{name}"'))
        new = old.replace(name, PART).replace("Package_TO_SOT_SMD:SOT-353_SC-70-5", "x61:" + NAME)
        for was, now in (("A", "IN"), ("Y", "OUT"), ("VCC", "V+"), ("GND", "V-")):
            new = new.replace(f'(name "{was}"', f'(name "{now}"')
        pins = iter("45123")
        new = re.sub(r'\(number "\d"', lambda m: f'(number "{next(pins)}"', new)
        return s.replace(old, new.replace("pin open_collector", "pin output"))

    block = []

    def part(ref, lib, x, y, pos1, pos2, angle=0):
        f = b.FindFootprintByReference(ref)
        path, key = f.GetPath().AsString().rsplit("/", 1)
        fields = {
            a.GetName(): a.GetText()
            for a in f.GetFields()
            if a.GetName() in ("Manufacturer", "MPN", "Datasheet", "HeightMax_mm") and a.GetText()
        }
        entry = symbol(
            ref,
            lib,
            f.GetValue(),
            f.GetFPIDAsString(),
            x,
            y,
            [pos1, pos2],
            fields,
            range(1, 6 if ref == "U7" else 3),
            path,
        )
        block.append(entry.replace(uid(ref), key).replace(" 0) (unit 1)", f" {angle}) (unit 1)", 1))

    def net(name, x, y, angle=0):
        just = "right" if angle == 180 else "left"
        key = uid(f"reset/{name}/{x}/{y}")
        block.append(
            f'(global_label "{name}" (shape input) (at {x} {y} {angle}) (effects (font (size 1 1)) (justify {just})) (uuid "{key}"))'
        )

    def line(*points):
        for a, e in itertools.pairwise(points):
            block.append(wire(*a, *e, f"reset/{a}/{e}"))

    def dot(x, y):
        block.append(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"dot/{x}/{y}")}"))')

    part("U7", "x61_hw:" + PART, 248.92, 193.04, "238.76 176.53 0", "238.76 179.07 0")
    part("R5", "Device:R", 190.50, 193.04, "190.5 187.96 90", "190.5 190.5 90", 90)
    part("R183", "Device:R", 209.55, 181.61, "203.2 180.34 0", "203.2 182.88 0")
    part("R4", "Device:R", 209.55, 203.2, "203.2 201.93 0", "203.2 204.47 0")
    part("C5", "Device:C", 312.42, 193.04, "323.85 191.77 0", "323.85 194.31 0")
    net(INPUT, 172.72, 193.04, 180)
    line((172.72, 193.04), (186.69, 193.04))
    line((194.31, 193.04), (209.55, 193.04), (218.44, 193.04), (233.68, 193.04))
    dot(209.55, 193.04)
    dot(218.44, 193.04)
    line((209.55, 185.42), (209.55, 193.04), (209.55, 199.39))
    line((218.44, 193.04), (218.44, 187.96))
    net(SENSE, 218.44, 187.96)
    line((264.16, 193.04), (279.4, 193.04))
    net(OUT, 279.4, 193.04)
    for x, upper, lower in [(209.55, 177.8, 207.01), (248.92, 177.8, 208.28), (312.42, 189.23, 196.85)]:
        line((x, upper), (x, 173.99), (x + 5.08, 173.99))
        net(IO, round(x + 5.08, 2), 173.99)
        line((x, lower), (x, 212.09), (x + 5.08, 212.09))
        net("GND", round(x + 5.08, 2), 212.09)
    block.append(f'(no_connect (at 233.68 200.66) (uuid "{uid("reset/spare")}"))')
    block.append(note("PERST#   /   Active LOW", 165.1, 173.99, "reset/input"))
    block.append(note("IN rises at 0.50 V", 267.97, 202.565, "reset/up"))
    block.append(note("IN falls at 0.48 V", 267.97, 205.74, "reset/down"))
    for file in [folder / "x61_hw.kicad_sym", *folder.glob("*.kicad_sch")]:
        s = file.read_text(encoding="utf8")
        if file.suffix == ".kicad_sym":
            s = update_lib(s, "")
        else:
            assert s.count("NTC-RAMP-R4.10") == 1
            s = s.replace("NTC-RAMP-R4.10", REVISION)
        if file.stem == "x61_accel":
            s = update_lib(s, "x61_hw:")
            a = s.index('(symbol (lib_id "x61_hw:74AUP1G07GW_PERST")')
            q = s.index('(global_label "GND" (shape input) (at 337.82 204.47', a)
            s = s[:a] + "\n    ".join(block) + "\n    " + s[q + len(_expression(s, q)) :]
        if file.stem == "usb_jtag":
            a = s.index('(property "Reference" "TP13"')
            s = s[:a] + s[a:].replace(
                "TestPoint:TestPoint_Pad_D1.0mm", b.FindFootprintByReference("TP13").GetFPIDAsString(), 1
            )
        file.write_text(s, encoding="utf8", newline="\n")


def io_filter(board, folder):
    """Reuse the Murata 0603 pads on IO output and all three buck inputs. Centres, routing and sense tap stay put."""
    from stage_card_serdes_compact_filter import update_schematic

    pair = {}
    template = board.FindFootprintByReference("C17")
    assert template.GetFPIDAsString() == "x61:C_Murata_0603_0p80x0p95"
    assert template.GetFieldByName("MPN").GetText() == "GRM188Z71A106KA73D"
    for ref in ("C8", "C9", "C7", "C11", "C16"):
        fp = board.FindFootprintByReference(ref)
        assert fp.GetFieldByName("MPN").GetText() == "CL10A226MPCNUBE"
        assert fp.GetOrientationDegrees() == template.GetOrientationDegrees() == -90
        assert [m.m_Filename for m in fp.Models()] == [m.m_Filename for m in template.Models()]
        for i, net in (("1", IO if ref in ("C8", "C9") else "VIN_PROTECTED"), ("2", "GND")):
            old = fp.FindPadByNumber(i)
            target = template.FindPadByNumber(i)
            assert (
                old.GetNetname() == net
                and old.GetPosition() - fp.GetPosition() == target.GetPosition() - template.GetPosition()
            )
            assert pcb.ToMM(target.GetSize()) == (0.8, 0.95)
            old.SetSize(target.GetSize())
        fp.SetFPID(template.GetFPID())
        fp.SetLibDescription(template.GetLibDescription())
        fp.SetValue(template.GetValue())
        fields = pair[ref] = {"Value": fp.GetValue(), "Footprint": fp.GetFPIDAsString()}
        for key in ("Manufacturer", "MPN", "HeightMax_mm", "Datasheet"):
            value = template.GetFieldByName(key).GetText()
            set_board_field(fp, key, value)
            fields["HeightMax" if key == "HeightMax_mm" else key] = value
    update_schematic(folder / "power.kicad_sch", pair)


def build(folder, cli, quick=False):
    folder.mkdir(parents=True, exist_ok=True)
    with ZipFile(CARD) as z:
        for name in z.namelist():
            if name.startswith(("Hardware/Card/", "review/3d/")):
                z.extract(name, folder)
    p = folder / "Hardware/Card/x61_accel.kicad_pcb"
    b = layout(pcb.LoadBoard(str(p)), p.parent)
    shape_power(b)
    shape_monitors(b)
    io_filter(b, p.parent)
    shape_interfaces(b, p.parent)
    filter24(b, p.parent)
    timers(b, p.parent)
    shape_gate(b, p.parent)
    b.GetTitleBlock().SetRevision("A3 " + REVISION + " PERST evaluation")
    if not quick:
        schematic(p.parent, b)
    b.BuildConnectivity()
    fill_zones_guarded(b)
    pro = p.with_suffix(".kicad_pro")
    keep = pro.read_bytes()
    for old, new in [
        (b'"min_connection": 0.0,', b'"min_connection": 0.1,'),
        (b'"connection_width": "warning"', b'"connection_width": "error"'),
    ]:
        assert keep.count(old) == 1
        keep = keep.replace(old, new)
    for rule in (
        b"footprint_filters_mismatch",
        b"footprint_type_mismatch",
        b"missing_courtyard",
        b"npth_inside_courtyard",
        b"pth_inside_courtyard",
    ):
        key = b'"' + rule + b'": "ignore"'
        assert keep.count(key) == 1
        keep = keep.replace(key, key.replace(b"ignore", b"warning"))
    pcb.SaveBoard(str(p), b)
    pro.write_bytes(keep)
    if not quick:
        check(p, cli)
        generate(p, cli)


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("folder", type=Path)
    arg.add_argument("--cli", default="kicad-cli")
    arg.add_argument("--quick", action="store_true")
    opts = arg.parse_args()
    assert opts.folder.resolve().is_relative_to(Path("build").resolve())
    build(opts.folder, opts.cli, opts.quick)
