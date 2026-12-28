"""Hand place and route the P2E switched-slot prototype from the P2D D.2 artwork."""

import json
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from build_b1_14 import CARD
from stage_a3_ntc_c24 import check, fill_zones_guarded, generate
from stage_card_direct_monitor import (
    _expression,
    draw,
    mm,
    note,
    set_board_field,
    substitute,
    symbol,
    uid,
    wire,
)

REV = "R4.10-P2E"
SEL, G, USB = "SELECTED_3V3", "GND", "USB_MAIN_3V3"
SLOT, EN, SENSE, NC = "SLOT_1V5", "CARD_RUN", "/source_selection/RUN_SENSE", "unconnected-(U48-CT-Pad5)"
NEW = {"U48": (SEL, G, SENSE, EN, NC, SEL), "D6": (USB, SLOT, SENSE), "C175": (SEL, G), "R185": (SENSE, G)}
F, B, I = pcb.F_Cu, pcb.B_Cu, pcb.In4_Cu
DIODE = "https://assets.nexperia.com/documents/data-sheet/BAV70M.pdf"
R31 = "RC0402FR-074K7L"
R185 = "RC0201FR-07100KL"


def diode_symbol():
    body = []
    for y in [3.81, -3.81]:
        for pts in [
            [(-5.08, y), (-1.27, y)],
            [(-1.27, y + 1.27), (-1.27, y - 1.27), (1.27, y), (-1.27, y + 1.27)],
            [(1.27, y - 1.27), (1.27, y + 1.27)],
            [(1.27, y), (3.81, y), (3.81, 0), (5.08, 0)],
        ]:
            body.append(
                "(polyline(pts"
                + "".join(f"(xy {x:g} {v:g})" for x, v in pts)
                + ")(stroke(width 0.254)(type default))(fill(type none)))"
            )
    for i, (x, y, a, n) in enumerate(
        [(-7.62, 3.81, 0, "A1"), (-7.62, -3.81, 0, "A2"), (7.62, 0, 180, "K")], 1
    ):
        body.append(
            f'(pin passive line(at {x:g} {y:g} {a})(length 2.54)(name "{n}"(effects(font(size 1 1))))(number "{i}"(effects(font(size 1 1)))))'
        )
    return (
        '(symbol "BAV70M"(in_bom yes)(on_board yes)(pin_names(offset 0.5)(hide yes))'
        '(property "Reference" "D"(at 0 8.89 0)(effects(font(size 1 1))))'
        '(property "Value" "BAV70M"(at 0 6.35 0)(effects(font(size 1 1))))'
        '(property "Footprint" "Package_TO_SOT_SMD:SOT-883"(at 0 0 0)(effects(font(size 1 1))(hide yes)))'
        '(symbol "BAV70M_1_1"' + "".join(body) + "))"
    )


def append(t, more):
    return t.rstrip()[:-1] + "\n" + more + "\n)\n"


def label(net, x, y, key, angle=180, shape="input"):
    j = "right" if angle else "left"
    return f'(global_label "{net}" (shape {shape}) (at {x:g} {y:g} {angle}) (effects (font (size 1 1)) (justify {j})) (uuid "{uid("p2e/" + key)}"))'


def sheet(b, folder):
    lib = folder / "x61_hw.kicad_sym"
    lib.write_text(append(lib.read_text(encoding="utf8"), diode_symbol()), encoding="utf8", newline="\n")
    origin = (folder / "filters.kicad_sch").read_text(encoding="utf8")
    supervisor = _expression(origin, origin.index('(symbol "x61_hw:TPS3895ADRYR"'))
    foot = b.FindFootprintByReference
    path = foot("U33").GetPath().AsString().rsplit("/", 1)[0]
    for p in folder.glob("*.kicad_sch"):
        t = substitute(p.read_text(encoding="utf8"), '(rev "R4.10-P2D")', f'(rev "{REV}")')
        t = substitute(t, "Artwork D.2 - debug routing", "Artwork E.1h - switched slot")

        def remove(prefix):
            return substitute(t, _expression(t, t.index(prefix)), "")

        if p.stem == "x61_accel":
            t = remove("(no_connect (at 40.64 88.9)")
            flag = _expression(t, t.index('(symbol (lib_id "power:PWR_FLAG'))
            flag = (
                flag.replace("#FLG8", "#FLG48")
                .replace("71.12 30.48", "31.75 88.9")
                .replace("71.12 22.86", "31.75 81.28")
                .replace("71.12 25.4", "31.75 83.82")
                .replace("0ec21934-684f-5db7-89dc-da9cc18f47f3", uid("slotflag"))
                .replace("5d55d606-398a-53dd-9758-f7a2d4039af1", uid("slotflagpin"))
            )
            t = append(
                t,
                flag
                + wire(31.75, 88.9, 40.64, 88.9, "slot48")
                + label(SLOT, 31.75, 88.9, "edge", 180, "output"),
            )
        if p.stem == "power":
            t = remove("(wire (pts (xy 40.64 45.72) (xy 40.64 55.88))")
            t = remove("(junction (at 40.64 45.72)")
            t = substitute(t, "(xy 40.64 55.88) (xy 50.8 55.88)", "(xy 49.53 55.88) (xy 50.8 55.88)")
            t = append(t, label(EN, 49.53, 55.88, "enable"))
        if p.stem == "debug":
            old = _expression(t, t.rindex("(symbol (lib_id", 0, t.index('(property "Reference" "R31"')))
            t = substitute(t, old, old.replace("1k 1%", "4.7k 1%").replace("RC0402FR-071KL", R31))
        if p.stem == "source_selection":
            t = substitute(
                t,
                "(lib_symbols ",
                "(lib_symbols "
                + supervisor
                + diode_symbol().replace('(symbol "BAV70M"', '(symbol "x61_hw:BAV70M"'),
            )
            t = substitute(t, "(at 155 156.21 0)", "(at 20.32 134.62 0)")
            seq = []
            for r, l, x, y, rx, ry in [
                ("U48", "x61_hw:TPS3895ADRYR", 342.9, 161.29, 342.9, 144.78),
                ("D6", "x61_hw:BAV70M", 259.08, 165.1, 259.08, 154.94),
                ("R185", "Device:R", 281.94, 172.72, 290.83, 171.45),
                ("C175", "Device:C", 370.84, 153.67, 384.81, 152.4),
            ]:
                f = foot(r)
                fields = {
                    q.GetName(): q.GetText()
                    for q in f.GetFields()
                    if q.GetName() in ("MPN", "Manufacturer", "Datasheet", "HeightMax_mm", "HeightMax")
                }
                seq.append(
                    symbol(
                        r,
                        l,
                        f.GetValue(),
                        f.GetFPIDAsString(),
                        x,
                        y,
                        (f"{rx:g} {ry:g} 0", f"{rx:g} {ry + 2.54:g} 0"),
                        fields,
                        range(1, len(NEW[r]) + 1),
                        path,
                    )
                )
            seq.extend(
                [
                    label(USB, 246.38, 161.29, "usb"),
                    label(SLOT, 246.38, 168.91, "slot"),
                    label(SEL, 320.04, 154.94, "u48v"),
                    label(G, 320.04, 170.18, "u48g"),
                    label(EN, 364.49, 165.1, "run", 0, "output"),
                    label(G, 287.02, 179.07, "pull", 0),
                    label(SEL, 375.92, 147.32, "cap", 0),
                    label(G, 375.92, 160.02, "capg", 0),
                    f'(no_connect (at 359.41 170.18)(uuid "{uid("U48/ct")}"))',
                    f'(label "RUN_SENSE" (at 298.45 165.1 0)(effects(font(size 1 1))(justify left bottom))(uuid "{uid("rsense")}"))',
                    note(
                        "5    Run permission     |     J1.48 in slot or USB main on detached bench",
                        222.25,
                        137.16,
                        "gate_title",
                    ),
                    note(
                        "U48 CT open. Keep 1.5 V present for the whole slot run. Remove USB before insertion.",
                        256.54,
                        187.96,
                        "gate_note",
                    ),
                ]
            )
            for i, pts in enumerate(
                [
                    (246.38, 161.29, 251.46, 161.29),
                    (246.38, 168.91, 251.46, 168.91),
                    (266.7, 165.1, 281.94, 165.1),
                    (281.94, 165.1, 326.39, 165.1),
                    (281.94, 165.1, 281.94, 168.91),
                    (281.94, 176.53, 281.94, 179.07),
                    (281.94, 179.07, 287.02, 179.07),
                    (320.04, 154.94, 322.58, 154.94),
                    (322.58, 154.94, 326.39, 154.94),
                    (322.58, 154.94, 322.58, 160.02),
                    (322.58, 160.02, 326.39, 160.02),
                    (320.04, 170.18, 326.39, 170.18),
                    (359.41, 165.1, 364.49, 165.1),
                    (370.84, 149.86, 370.84, 147.32),
                    (370.84, 147.32, 375.92, 147.32),
                    (370.84, 157.48, 370.84, 160.02),
                    (370.84, 160.02, 375.92, 160.02),
                ]
            ):
                seq.append(wire(*pts, "p2e-wire" + str(i)))
            for x, y in [(281.94, 165.1), (322.58, 154.94)]:
                seq.append(
                    f'(junction(at {x} {y})(diameter 0)(color 0 0 0 0)(uuid "{uid("p2ej" + str(x))}"))'
                )
            t = append(t, "\n".join(seq))
        p.write_text(t, encoding="utf8", newline="\n")


def place(b):
    foot = b.FindFootprintByReference
    for net in [SLOT, EN, SENSE, NC]:
        b.Add(pcb.NETINFO_ITEM(b, net))
    for ref, num, net in [("J1", "48", SLOT), ("U2", "1", EN)]:
        for q in foot(ref).Pads():
            if q.GetNumber() == num:
                q.SetNet(b.FindNet(net))
    foot("R31").SetValue("4.7k 1%")
    set_board_field(foot("R31"), "MPN", R31)
    path = foot("U33").GetPath().AsString().rsplit("/", 1)[0]
    for r, base, x, y, a in [
        ("U48", "U47", 126.57, 106.46, 0),
        ("C175", "C174", 126.56, 105.10, 180),
        ("R185", "R139", 126.36, 108.45, -90),
        ("D6", None, 125.14, 107.44, -90),
    ]:
        if base:
            f = foot(base).Duplicate()
            if f.IsFlipped():
                f.Flip(f.GetPosition(), pcb.FLIP_DIRECTION_TOP_BOTTOM)
        else:
            f = pcb.FootprintLoad(
                str(
                    Path(pcb.__file__).resolve().parents[3]
                    / "share/kicad/footprints/Package_TO_SOT_SMD.pretty"
                ),
                "SOT-883",
            )
            f.SetFPID(pcb.LIB_ID("Package_TO_SOT_SMD", "SOT-883"))
            f.SetValue("BAV70M")
            for k, v in dict(
                Manufacturer="Nexperia", MPN="BAV70M,315", Datasheet=DIODE, HeightMax_mm="0.55"
            ).items():
                set_board_field(f, k, v)
            m = pcb.FP_3DMODEL()
            m.m_Filename = "$" + "{KIPRJMOD}/../../review/3d/vendor/SOT883-envelope.step"
            f.Models().clear()
            f.Models().push_back(m)
        if r == "R185":
            f.SetValue("100k 1%")
            set_board_field(f, "MPN", R185)
            set_board_field(
                f, "Datasheet", "https://yageogroup.com/component-documentation/download/specsheet/" + R185
            )
        f.SetReference(r)
        f.SetPath(pcb.KIID_PATH(path + "/" + uid(r)))
        f.SetOrientationDegrees(a)
        f.SetPosition(mm((x, y)))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        for q in f.Pads():
            if q.GetNumber():
                q.SetNet(b.FindNet(NEW[r][int(q.GetNumber()) - 1]))
        b.Add(f)


def route(b):
    aux = "USB_AUX3V3"
    cut = {
        (SEL, B, q)
        for q in [
            (127.72, 109.85),
            (127.75, 109.88),
            (127.75, 110.35),
            (128.1375, 109.85),
            (127.1, 110.47),
            (128.6625, 109.325),
        ]
    } | {(aux, F, q) for q in [(126, 99.885), (125.15, 106.75), (125.15, 112.2)]}
    js = "USB_JTAG_SELECT"
    ss = "SLOT_SELECTED"
    ok = "INPUT_OK"
    cut |= (
        {(js, F, q) for q in [(127.65, 114.95), (126.2, 116.4), (124.2, 116.4)]}
        | {(ss, pcb.In3_Cu, q) for q in [(127.85, 113.15), (127.85, 109.61667)]}
        | {(ok, I, q) for q in [(127.66, 108.39), (127.9, 108.63), (127.9, 111.5)]}
    )
    cut |= {("IO_OK", pcb.In5_Cu, q) for q in [(123.32, 116.43), (125.03, 116.43)]}
    cut |= {("CFG1", F, q) for q in [(124.45, 101.46), (123.95, 101.96), (122.75, 106.4)]} | {
        ("AUX_GROUP_OK", F, q) for q in [(125.725, 100.997), (123.815, 106.035)]
    }
    for t in list(b.GetTracks()):
        k = t.GetNetname(), t.GetLayer(), tuple(round(x, 5) for x in pcb.ToMM(t.GetStart()))
        if k in cut:
            cut.remove(k)
            b.Delete(t)
    assert not cut, cut

    def via(net, point):
        v = pcb.PCB_VIA(b)
        v.SetPosition(mm(point))
        v.SetDrill(pcb.FromMM(0.20))
        v.SetWidth(pcb.FromMM(0.44))
        v.SetNet(b.FindNet(net))
        b.Add(v)
        return point

    draw(b, "CFG1", F, 0.1016, (124.45, 101.46), (123.32, 102.59), (123.32, 105.83), (122.75, 106.4))
    draw(
        b,
        "AUX_GROUP_OK",
        F,
        0.1016,
        (125.725, 100.997),
        (125.725, 101.615),
        (125.36, 101.98),
        (125.12, 101.98),
        (123.59, 103.51),
        (123.59, 105.81),
        (123.815, 106.035),
    )
    draw(
        b,
        SEL,
        B,
        0.4,
        (128.6625, 109.325),
        (128.2775, 108.94),
        (127.33, 108.94),
        (127.1, 109.17),
        (127.1, 111.05),
    )
    draw(
        b,
        aux,
        F,
        0.18,
        (126, 99.885),
        (126, 101.73),
        (125.47, 102.26),
        (125.23, 102.26),
        (123.875, 103.615),
        (123.875, 105.42),
        (124.10, 105.645),
        (124.10, 109.01),
        (125.15, 110.06),
        (125.15, 112.2),
    )
    draw(
        b,
        SEL,
        F,
        0.15,
        (127.24, 104.65),
        (126.87, 105.02),
        (126.87, 105.85),
        (126.76, 105.96),
        (126.295, 105.96),
    )
    draw(
        b,
        G,
        F,
        0.15,
        (126.27, 106.46),
        (126.08, 106.46),
        (125.80, 106.18),
        (125.80, 105.10),
        (124.96, 105.10),
        (124.56, 104.70),
    )
    draw(b, G, F, 0.15, (125.8, 105.10), (126.29, 105.10))
    draw(
        b,
        "IO_OK",
        pcb.In5_Cu,
        0.125,
        (123.32, 116.43),
        (124.18, 116.43),
        (124.40, 116.65),
        (125.25, 116.65),
    )
    draw(b, G, F, 0.15, (126.36, 108.77), (126.042956, 108.77), (125.779102, 108.506146))
    draw(b, USB, F, 0.127, (124.9005, 106.25), (125.365, 106.7145), (125.365, 107.09))
    draw(b, SENSE, F, 0.127, (125.14, 107.79), (125.62, 107.79), (125.62, 107.61), (126.27, 106.96))
    draw(b, SENSE, F, 0.127, (125.62, 107.79), (126.02, 107.79), (126.36, 108.13))
    p = via(EN, (127.68, 109.49))
    draw(b, EN, F, 0.127, (126.87, 106.96), (127.10, 107.19), (127.10, 108.91), p)
    draw(b, EN, B, 0.127, p, (127.575, 109.595), (127.575, 110.175))
    draw(
        b,
        ss,
        pcb.In3_Cu,
        0.125,
        (127.85, 113.15),
        (128.14, 112.86),
        (128.14, 109.32667),
        (129.3, 108.16667),
    )
    draw(b, ok, I, 0.1016, (127.66, 108.39), (128.13, 108.86), (128.13, 111.27), (127.45, 111.95))
    draw(b, js, F, 0.1016, (127.65, 114.95), (125.97, 116.63), (124.43, 116.63), (123.4, 115.6))
    a = via(SLOT, (124.74, 116.15))
    d = via(SLOT, (124.99, 109.045))
    draw(b, SLOT, B, 0.127, (125.2, 119.6), (125.2, 116.61), a)
    draw(b, SLOT, I, 0.127, a, (124.74, 112.00), (125.13, 111.61), (125.13, 109.185), d)
    draw(b, SLOT, F, 0.127, d, (124.99, 108.52), (124.50, 108.03), (124.50, 107.505), (124.915, 107.09))
    for t in b.GetDrawings():
        if hasattr(t, "GetText") and t.GetText() in ("SLT", "VOK"):
            v = t.GetText() == "VOK"
            t.SetText("V" if v else "S")
            t.SetTextThickness(pcb.FromMM(0.13))
            t.SetTextSize(mm((0.58, 0.80)))
            t.SetPosition(mm((129.41, 108.0) if v else (129.41, 105.85)))


def refine_references(b):
    """E.1b. Set the six local paths explicitly. Keep widths, endpoints and the drill map except one via."""
    from collections import Counter

    def position(p):
        return tuple(round(v, 5) for v in pcb.ToMM(p))

    def at(x, y):
        return pcb.VECTOR2I(round(x * 1e6), round(y * 1e6))

    moves = {
        ("THERM_HOT_REF", B): {
            (128.98, 96.65): (129.1, 96.77),
            (128.98, 97.72): (129.1, 97.69),
            (128.7, 98): (128.79, 98),
        },
        ("/filters/AUX_CT", F): {
            (129.2, 83.66): (129.20, 83.66),
            (129.41, 83.87): (129.425, 83.885),
            (129.41, 84.67): (129.425, 84.655),
        },
        ("USB_MAIN_EN", pcb.In3_Cu): {(128.55, 83.7): (128.518, 83.732), (128.55, 88.9): (128.518, 88.932)},
        ("/debug/LED_DONE_A", pcb.In3_Cu): {
            (128.3, 84.4): (128.282, 84.418),
            (128.3, 80.0): (128.282, 80.018),
        },
    }
    edits = Counter()
    for t in list(b.GetTracks()):
        name = t.GetNetname()
        key = name, t.GetLayer()
        if key in moves:
            for get, setp in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
                a = position(get())
                if a in moves[key]:
                    setp(at(*moves[key][a]))
                    edits[name] += 1
        if name == "THERM_NTC" and t.GetLayer() == pcb.In1_Cu:
            # Leave the NTC via at the comparator. Take the vertical section clear of R177.2.
            if position(t.GetStart()) == (126.75, 94.9):
                assert position(t.GetEnd()) == (126.75, 97.55) and t.GetWidth() == 125000
                t.SetStart(at(127.10, 95.25))
                t.SetEnd(at(127.10, 97.20))
                q = pcb.PCB_TRACK(b)
                q.SetNet(t.GetNet())
                q.SetLayer(t.GetLayer())
                q.SetWidth(t.GetWidth())
                q.SetStart(at(126.75, 94.9))
                q.SetEnd(t.GetStart())
                b.Add(q)
                edits[name] += 1
            elif position(t.GetStart()) == (126.75, 97.55):
                assert position(t.GetEnd()) == (126.45, 97.85)
                t.SetStart(at(127.10, 97.20))
                edits[name] += 1
        if name == "RAMP_2V5" and position(t.GetEnd()) == (128.985, 84.335):
            # Free the plane under AUX_CT without narrowing the power exit or approaching the cut edge.
            if t.Type() == pcb.PCB_VIA_T:
                t.SetPosition(at(128.93, 84.335))
            else:
                assert t.GetWidth() == 250000 and position(t.GetStart()) == (128.705, 84.335)
                t.SetEnd(at(128.93, 84.335))
            edits[name] += 1
    assert edits == {
        "THERM_HOT_REF": 6,
        "/filters/AUX_CT": 6,
        "USB_MAIN_EN": 4,
        "/debug/LED_DONE_A": 4,
        "THERM_NTC": 2,
        "RAMP_2V5": 2,
    }, edits


def kelvin_paths(b):
    """E.1c. Retain the via map, the Kelvin pickoffs and the PCIe escape routing."""
    # Coordinates are in mm. The second NTC leg and the far end of the SerDes
    # pickoff stay in place. Only cut whole segments between known endpoints.
    paths = {
        "THERM_COOL": (
            pcb.In1_Cu,
            101600,
            25,
            [
                (105.57, 102.69),
                (103.18, 100.3),
                (103.18, 100.04),
                (103.7, 99.52),
                (104.61, 99.52),
                (105.02, 99.11),
                (105.02, 98.96),
                (105.98, 98),
                (105.98, 97.17),
                (106.6, 96.55),
                (108.68, 96.55),
                (109.64, 97.51),
                (110.29, 97.51),
                (111.79, 99.01),
                (113.6, 99.01),
                (114.5, 98.11),
                (118.08, 98.11),
                (118.47, 98.5),
                (121.26, 98.5),
                (121.48, 98.28),
                (126.72, 98.28),
                (127.5, 97.5),
                (128.6, 97.5),
            ],
        ),
        "THERM_WARM": (
            pcb.In1_Cu,
            101600,
            30,
            [
                (103.65, 103.65),
                (104.88, 103.65),
                (106.42, 105.19),
                (107.71, 105.19),
                (108.52, 104.38),
                (108.96, 104.38),
                (109.66, 105.08),
                (109.66, 105.44),
                (109.865, 105.645),
                (110.99, 105.645),
                (112.285, 104.35),
                (115.305, 104.35),
                (116.205, 105.25),
                (122.14, 105.25),
                (124.11, 103.28),
                (125.41, 103.28),
                (125.78, 103.65),
                (125.97, 103.65),
                (126.28, 103.34),
                (126.28, 102.65),
                (126.94, 101.99),
                (127.24, 101.99),
                (127.53, 101.7),
                (127.53, 100.41),
                (128.01, 99.93),
                (128.79, 99.93),
                (129.34, 99.38),
                (129.34, 96.51),
                (128.44, 95.61),
                (128.44, 95.31),
                (127.68, 94.55),
            ],
        ),
        "SENSE_SERDES_1V1": (
            pcb.In1_Cu,
            125000,
            8,
            [
                (105.475, 100.6),
                (105.695, 100.6),
                (106.26, 100.035),
                (106.26, 98.41),
                (106.55, 98.12),
                (107.92, 98.12),
                (108.23, 97.81),
                (109.1, 97.81),
                (109.24, 97.95),
                (110.36, 97.95),
                (111.8, 99.39),
                (113.65, 99.39),
                (114.56, 98.48),
                (116.89, 98.48),
                (117.02, 98.35),
                (117.95, 98.35),
                (118.38, 98.78),
                (122.1, 98.78),
                (122.548, 99.228),
                (123.1, 99.228),
            ],
        ),
        "THERM_NTC": (
            pcb.In1_Cu,
            125000,
            9,
            [
                (113.4, 98.4),
                (113.77, 98.4),
                (114.45, 97.72),
                (116.4, 97.72),
                (117.13, 96.99),
                (119.01, 96.99),
                (120.25, 98.23),
                (121.13, 98.23),
                (121.51, 97.85),
                (126.45, 97.85),
            ],
        ),
        "KELVIN_SERDES_1V1": (
            pcb.F_Cu,
            125000,
            5,
            [
                (105.55, 99.04),
                (105.55, 99.57),
                (105.17, 99.95),
                (104.35, 99.95),
                (104.135, 100.165),
                (104.135, 100.355),
                (106.98, 103.2),
            ],
        ),
    }

    def vec(point):
        return pcb.VECTOR2I(*(round(a * 1e6) for a in point))

    for name, (layer, width, count, points) in paths.items():
        old = []
        for t in b.GetTracks():
            if t.Type() != pcb.PCB_TRACE_T or t.GetNetname() != name or t.GetLayer() != layer:
                continue
            xs = (t.GetStart().x, t.GetEnd().x)
            if name == "THERM_NTC" and min(xs) >= 126450000:
                continue
            if name == "KELVIN_SERDES_1V1" and max(xs) > 106980000:
                continue
            assert t.GetWidth() == width
            old.append(t)
        assert len(old) == count, (name, len(old))
        ends = set()
        for t in old:
            for p in (t.GetStart(), t.GetEnd()):
                ends.symmetric_difference_update({(p.x, p.y)})
            b.Delete(t)
        assert ends == {tuple(vec(p)) for p in (points[0], points[-1])}, name
        for a, c in zip(points, points[1:]):
            dx, dy = [round(abs(u - v) * 1e6) for u, v in zip(a, c)]
            assert (dx == 0 or dy == 0 or dx == dy) and max(dx, dy) > 0, (name, a, c)
            t = pcb.PCB_TRACK(b)
            t.SetLayer(layer)
            t.SetWidth(width)
            t.SetNet(b.FindNet(name))
            t.SetStart(vec(a))
            t.SetEnd(vec(c))
            b.Add(t)


def reference_margins(b):
    """E.1d. Keep all via and component positions. Coordinates are in mm."""

    def xy(v):
        return tuple(round(u / 1e6, 6) for u in v)

    def vec(a):
        return pcb.VECTOR2I(*(round(v * 1e6) for v in a))

    def change(name, layer, old, new):
        cut = {frozenset((a, c)): w for a, c, w in old}
        for t in list(b.GetTracks()):
            if t.Type() != pcb.PCB_TRACE_T or t.GetLayer() != layer or t.GetNetname() != name:
                continue
            key = frozenset((xy(t.GetStart()), xy(t.GetEnd())))
            if key in cut:
                assert t.GetWidth() == cut.pop(key)
                b.Delete(t)
        assert not cut, (name, cut)
        for a, c, w in new:
            dx, dy = [round(abs(u - v) * 1e6) for u, v in zip(a, c)]
            assert max(dx, dy) > 0 and (dx == 0 or dy == 0 or dx == dy)
            t = pcb.PCB_TRACK(b)
            t.SetNet(b.FindNet(name))
            t.SetLayer(layer)
            t.SetStart(vec(a))
            t.SetEnd(vec(c))
            t.SetWidth(w)
            b.Add(t)

    def path(width, *points):
        return [(a, c, width) for a, c in zip(points, points[1:])]

    change(
        "CT_U20_1",
        pcb.B_Cu,
        path(125000, (106.9, 96.75), (107.98, 97.83), (108.13, 97.83)),
        path(125000, (106.9, 96.75), (107.05, 96.75), (108.13, 97.83)),
    )
    change(
        "KELVIN_AUX_2V5",
        pcb.F_Cu,
        [
            ((108.82, 100), (108.6, 99.78), 125000),
            ((108.82, 100), (113.96, 100), 101600),
            ((114.2, 100.24), (113.96, 100), 125000),
            ((107.05, 99.01), (107.25, 99.21), 125000),
            ((107.05, 99.01), (106.9, 98.86), 125000),
        ],
        [
            ((108.8, 99.98), (108.6, 99.78), 125000),
            ((108.8, 99.98), (113.94, 99.98), 101600),
            ((114.2, 100.24), (113.94, 99.98), 125000),
            ((106.9, 98.86), (107.25, 99.21), 125000),
        ],
    )
    change(
        "CT_U8_RESET",
        pcb.B_Cu,
        path(
            125000,
            (104.4875, 110),
            (104.4875, 110.37),
            (104.22, 110.6375),
            (103.6925, 110.6375),
            (103.23, 111.1),
        ),
        path(
            125000,
            (104.4875, 110),
            (104.4875, 110.31),
            (104.22, 110.5775),
            (103.7525, 110.5775),
            (103.23, 111.1),
        ),
    )
    change(
        "SENSE_TX_1V1",
        pcb.B_Cu,
        path(101600, (124.15, 99.0), (124.15, 99.43), (123.53, 100.05), (123.53, 101.71)),
        path(101600, (124.15, 99.0), (124.15, 99.52), (123.53, 100.14), (123.53, 101.71)),
    )
    change(
        "SENSE_CORE_1V1",
        pcb.In5_Cu,
        path(125000, (125.48, 98.39), (125.765, 98.675), (125.765, 101.015), (125.32, 101.46)),
        path(125000, (125.48, 98.39), (125.805, 98.715), (125.805, 100.975), (125.32, 101.46)),
    )
    change(
        "KELVIN_RX_1V1",
        pcb.F_Cu,
        path(125000, (113.353553, 104.046447), (114.199999, 103.2), (121.3, 103.2), (121.4, 103.1)),
        path(125000, (113.337553, 104.036447), (114.163, 103.211), (121.289, 103.211), (121.4, 103.10)),
    )
    change(
        "KELVIN_IO_1V8",
        pcb.F_Cu,
        path(125000, (113.32, 103.34), (113.4, 103.26), (113.4, 102.446447)),
        path(125000, (113.32, 103.34), (113.389, 103.271), (113.389, 102.446447)),
    )
    change(
        "KELVIN_SERDES_2V5",
        pcb.In4_Cu,
        path(
            125000,
            (101.266, 103.378),
            (101.266, 106.644),
            (101.938, 107.316),
            (104.338, 107.316),
            (106.505, 105.149),
            (108.225, 105.149),
        ),
        path(
            125000,
            (101.266, 103.378),
            (101.266, 106.735),
            (101.91, 107.379),
            (104.18, 107.379),
            (106.41, 105.149),
            (108.225, 105.149),
        ),
    )
    change(
        "KELVIN_SERDES_1V1",
        pcb.F_Cu,
        path(
            125000,
            (104.135, 100.165),
            (104.135, 100.355),
            (106.98, 103.2),
            (109.18, 103.2),
            (109.4, 103.42),
            (109.4, 103.78),
            (109.62, 104.0),
            (109.98, 104.0),
            (110.2, 104.22),
            (110.2, 104.56),
            (110.43, 104.79),
            (110.99, 104.79),
            (111.046447, 104.846447),
        ),
        path(
            125000,
            (104.135, 100.165),
            (104.135, 100.355),
            (106.97, 103.19),
            (109.17, 103.19),
            (109.39, 103.41),
            (109.39, 103.79),
            (109.61, 104.01),
            (109.99, 104.01),
            (110.21, 104.23),
            (110.21, 104.57),
            (110.43, 104.79),
            (110.99, 104.79),
            (111.046447, 104.846447),
        ),
    )
    # Keep the long parallel pair at 0.325 mm pitch. Change the end
    # diagonals as a pair to clear the key notch without introducing skew.
    change(
        "/REFCLK_N",
        pcb.B_Cu,
        path(
            125000,
            (107.2, 115.7),
            (107.4375, 115.9375),
            (107.4375, 116.134119),
            (107.690881, 116.3875),
            (116.4125, 116.3875),
            (116.675, 116.65),
            (117.4, 116.65),
        ),
        path(
            125000,
            (107.2, 115.7),
            (107.4175, 115.9175),
            (107.4175, 116.14262),
            (107.64588, 116.371),
            (116.4125, 116.371),
            (116.6915, 116.65),
            (117.4, 116.65),
        ),
    )
    change(
        "/REFCLK_P",
        pcb.B_Cu,
        path(
            125000,
            (108, 115.7),
            (107.7625, 115.9375),
            (107.7625, 115.9995),
            (107.8255, 116.0625),
            (116.5375, 116.0625),
            (116.6, 116.0),
            (116.6, 115.85),
        ),
        path(
            125000,
            (108, 115.7),
            (107.7425, 115.9575),
            (107.7425, 116.008),
            (107.7805, 116.046),
            (116.549044, 116.046),
            (116.6, 115.995044),
            (116.6, 115.85),
        ),
    )
    # Both continuous planes use 0.140 mm net separation, with 0.150 mm
    # minimum pour width. Do not modify any keepout or the drill rules.
    removed = 0
    retained = set()
    for z in list(b.Zones()):
        if z.GetNetname() == "GND" and z.GetLayer() in (pcb.In1_Cu, pcb.In6_Cu):
            if z.GetIsRuleArea():
                continue
            if z.GetAssignedPriority() == 0:
                assert z.GetMinThickness() == 150000
                z.SetLocalClearance(140000)
                retained.add(z.GetLayer())
            else:
                b.Delete(z)
                removed += 1
    assert removed == 32 and retained == {pcb.In1_Cu, pcb.In6_Cu}


NO_PASTE = "R_0402_1005Metric_REFCLK_NoPaste"


def refclk_dnp(b, folder):
    """Keep the REFCLK hand-fit option clear of solder on a direct KiCad replot."""
    src = Path(pcb.__file__).resolve().parents[3] / "share/kicad/footprints/Resistor_SMD.pretty"
    name = "R_0402_1005Metric"
    text = (src / (name + ".kicad_mod")).read_text(encoding="utf8")
    assert text.count('"F.Paste"') == 2
    text = text.replace(f'"{name}"', f'"{NO_PASTE}"').replace(' "F.Paste"', '')
    (folder / "x61.pretty" / (NO_PASTE + ".kicad_mod")).write_text(text, encoding="utf8", newline="\n")
    schematic = folder / "x61_accel.kicad_sch"
    s = schematic.read_text(encoding="utf8")
    for ref in ("R1", "R2"):
        f = b.FindFootprintByReference(ref)
        assert f.IsDNP() and f.GetFPIDAsString() == "Resistor_SMD:" + name
        f.SetFPID(pcb.LIB_ID("x61", NO_PASTE))
        assert len(list(f.Pads())) == 2
        for pad in f.Pads():
            assert pad.IsOnLayer(pcb.F_Paste)
            layers = pad.GetLayerSet()
            layers.RemoveLayer(pcb.F_Paste)
            pad.SetLayerSet(layers)
            assert pad.IsOnLayer(pcb.F_Mask) and pad.IsOnLayer(pcb.F_Cu)
        at = s.index(f'(property "Reference" "{ref}"')
        old = f'(property "Footprint" "Resistor_SMD:{name}"'
        i = s.index(old, at)
        assert i - at < 500
        s = s[:i] + f'(property "Footprint" "x61:{NO_PASTE}"' + s[i + len(old):]
    schematic.write_text(s, encoding="utf8", newline="\n")


def stage(root, cli):
    assert root.resolve().is_relative_to(Path("build").resolve())
    with ZipFile(CARD) as z:
        for k in z.namelist():
            if k.startswith(("Hardware/Card/", "review/3d/")):
                z.extract(k, root)
    path = root / "Hardware/Card/x61_accel.kicad_pcb"
    pro = path.with_suffix(".kicad_pro")
    original = pro.read_bytes()
    b = pcb.LoadBoard(str(path))
    assert b.GetCopperLayerCount() == 8
    place(b)
    sheet(b, path.parent)
    refclk_dnp(b, path.parent)
    route(b)
    refine_references(b)
    kelvin_paths(b)
    reference_margins(b)
    from p2e_lands import reinforce
    from p2e_spacing import spread
    from p2e_annular import apply
    (root / "lands.json").write_text(json.dumps(apply(b,spread(b,reinforce(b))),indent=1)+"\n",encoding="utf8")
    b.GetTitleBlock().SetRevision("A3 " + REV + " Artwork E.1h - switched slot")
    b.BuildConnectivity()
    fill_zones_guarded(b)
    pcb.SaveBoard(str(path), b)
    pro.write_bytes(original)
    from p2e_s1 import apply as fit_resistors
    fit_resistors(path.parent)
    check(path, cli)
    generate(path, cli)
    return path


def models(root, cli, ocp):
    import subprocess

    def run(expr):
        subprocess.run(
            [
                ocp,
                "-c",
                "import sys;sys.path[:0]=['scripts','build/ocpdeps']; from pathlib import Path;root=Path(sys.argv[1]);"
                + expr,
                root,
            ],
            check=True,
        )

    run("from p2e_envelope import write;write(root)")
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
    run("from check_a3_reset_step import main;main(root,300,('D6','U48','R185','C175'))")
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
