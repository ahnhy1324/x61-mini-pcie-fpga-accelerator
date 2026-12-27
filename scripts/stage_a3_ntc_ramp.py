"""Controlled AUX ramp trial using a local U46. Work only on a clean copy of the evaluation package."""

import argparse
import itertools
import json
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from stage_a3_ntc_c24 import RFQ, draw, fill_zones_guarded, mm

F, B, I2, I3, I4, I5 = pcb.F_Cu, pcb.B_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.In5_Cu
RAW, OUT, EN, GND = "RAW_2V5", "RAMP_2V5", "PG_AUX", "GND"
GATE = "/filters/AUX_GATE"
PART = "TPS22998RYZR"
NAME = "TI_RYZ0010A_1.5x2.0_P0.5"


def land(folder, r4=False):
    from route_a3_ntc_r4 import SWITCH

    device = SWITCH if r4 else PART
    source = "SLVSGT0 p25" if r4 else "SLVSG05A p22"
    s = f'''(footprint "{NAME}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
    (descr "TI RYZ0010A, 4226834/B, {source}. NSMD")
    (attr smd) (solder_mask_margin 0.05)
    (property "Reference" "REF**" (at 0 -1.8) (layer "F.SilkS") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.1))))
    (property "Value" "{device}" (at 0 1.8) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.1))))
    (fp_circle (center -1.17 -0.99)(end -1.08 -0.99)(stroke(width 0.12)(type solid))(fill solid)(layer "F.SilkS"))
    (fp_rect (start -1.05 -1.31)(end 1.05 1.31)(stroke(width 0.05)(type solid))(fill none)(layer "F.CrtYd"))
    (fp_rect (start -0.75 -1)(end 0.75 1)(stroke(width 0.1)(type solid))(fill none)(layer "F.Fab"))
    (fp_line (start -0.75 -0.68)(end -0.43 -1)(stroke(width 0.1)(type solid))(layer "F.Fab"))
    '''
    for i in range(1, 11):
        if i in (5, 10):
            x, y, w, h = 0, 0.9125 if i == 5 else -0.9125, 0.25, 0.575
        else:
            j = i if i < 5 else 10 - i
            x, y, w, h = (
                (0.6625 if j in (1, 4) else 0.5375) * (-1 if i < 5 else 1),
                -0.75 + (j - 1) * 0.5,
                0.575 if j in (1, 4) else 0.825,
                0.25,
            )
        s += f'(pad "{i}" smd roundrect (at {x} {y})(size {w} {h})(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio 0.2))\n'
    s += '(model "${KIPRJMOD}/../../review/3d/vendor/RYZ0010A-envelope.step" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0)))'
    lib = folder / "x61.pretty"
    (lib / (NAME + ".kicad_mod")).write_text(s + ")\n", encoding="utf8", newline="\n")
    return pcb.FootprintLoad(str(lib.resolve()), NAME)


def xy(p):
    return tuple(round(v, 5) for v in pcb.ToMM(p))


def via(b, net, x, y, size=0.39, hole=0.15):
    v = pcb.PCB_VIA(b)
    v.SetPosition(mm((x, y)))
    v.SetLayerPair(F, B)
    v.SetWidth(pcb.FromMM(size))
    v.SetDrill(pcb.FromMM(hole))
    v.SetNet(b.FindNet(net))
    b.Add(v)


def route(b, folder, r4=False):
    b.Add(pcb.NETINFO_ITEM(b, OUT))
    b.Add(pcb.NETINFO_ITEM(b, GATE))
    find = b.FindFootprintByReference
    trim = find("R180")
    if not r4:
        trim.SetValue("316k 1%")
        trim.GetFieldByName("MPN").SetText("RC0201FR-07316KL")
    for r, x in [("C17", 124.64), ("C18", 126.16)]:
        c = find(r)
        c.SetPosition(mm((x, xy(c.GetPosition())[1])))
    for r in ["FB1", "FB2", "TP10"]:
        find(r).FindPadByNumber("1").SetNet(b.FindNet(OUT))
    for t in b.Zones():
        if t.GetNetname() == RAW:
            t.SetNet(b.FindNet(OUT))
    for t in list(b.GetTracks()):
        net = t.GetNetname()
        x, y = xy(t.GetStart())
        layer = t.GetLayer()
        if t.Type() == pcb.PCB_VIA_T:
            if net == "USB_PWREN_N" and x == 127.9:
                t.SetPosition(mm((127.9, 81.25)))
            if net == GND and 127.13 < x < 127.14 and 84.16 < y < 84.17:
                t.SetPosition(mm((127.15, 84.28)))
            if net == RAW and x < 120:
                t.SetNet(b.FindNet(OUT))
            if net == RAW and x > 120:
                b.Delete(t)
            if net == "USB_CC_OUT2" and x > 128:
                t.SetPosition(mm((128.97, 84.95)))
            continue
        if (
            net == "USB_PWREN_N"
            and (x, y) in [(127.9, 81.66), (127.66201, 81.89799)]
            and xy(t.GetEnd())[0] != 126.75
        ):
            b.Delete(t)
        if net == GND and (x, y) in [
            (126.4, 84.475),
            (126.83295, 84.475),
            (127.1391, 84.16885),
            (127.4725, 83.83545),
            (127.4725, 83.83546),
        ]:
            b.Delete(t)
        if net == RAW:
            if layer == F and x > 120:
                if x >= 126:
                    b.Delete(t)
            elif layer == I2 and x >= 125.8:
                b.Delete(t)
            else:
                t.SetNet(b.FindNet(OUT))
        if net == "USB_CC_OUT2" and layer == I2 and x == 111.85:
            b.Delete(t)
        if net == "USB_CC_OUT2" and ((x > 125 and layer == F) or (x >= 124.9 and layer == I2)):
            b.Delete(t)
        if (
            net in ("USB_VBUS_5V", "USB_FT3V3")
            and layer == (I2 if net == "USB_VBUS_5V" else I5)
            and (x, y)
            in [(121.2, 80.4), (121.2, 80.5), (113.6, 80.4), (119.225, 80.5), (122.85, 78.75), (123.4, 78.3)]
        ):
            b.Delete(t)
    r = find("R180").Duplicate()
    r.Flip(r.GetPosition(), pcb.FLIP_DIRECTION_TOP_BOTTOM)
    r.SetReference("R183")
    r.SetValue("4.7k 1%")
    r.GetFieldByName("MPN").SetText("RC0201FR-074K7L")
    r.GetFieldByName("Datasheet").SetText(
        "https://www.digikey.com/en/products/detail/yageo/RC0201FR-074K7L/1948894"
    )
    r.SetOrientationDegrees(180)
    r.SetPosition(mm((121.185, 80.5)))
    c = find("C152").Duplicate()
    c.SetReference("C172")
    c.SetValue("6.8n 50V C0G 2%")
    c.GetFieldByName("MPN").SetText("GRM1555C1H682GE01D")
    c.GetFieldByName("HeightMax_mm").SetText("0.65")
    c.GetFieldByName("Datasheet").SetText(
        "https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H682GE01D/16033407"
    )
    c.SetOrientationDegrees(90)
    c.SetPosition(mm((119.98, 80.275)))
    for item, n1, n2 in [(r, EN, GATE), (c, GATE, GND)]:
        b.Add(item)
        item.FindPadByNumber("1").SetNet(b.FindNet(n1))
        item.FindPadByNumber("2").SetNet(b.FindNet(n2))
    find("C93").Reference().SetVisible(False)
    u = land(folder, r4)
    u.SetFPID(pcb.LIB_ID("x61", NAME))
    u.SetReference("U46")
    u.SetValue(PART)
    u.SetOrientationDegrees(-90)
    u.SetPosition(mm((128.24, 83.00)))
    find("L3").Reference().SetPosition(mm((128.38, 78.76)))
    b.Add(u)
    for i, n in enumerate([RAW, RAW, RAW, RAW, GND, OUT, OUT, OUT, GND, GATE], 1):
        u.FindPadByNumber(str(i)).SetNet(b.FindNet(n))

    def tr(net, layer, width, *p):
        draw(b, net, layer, width, *p)

    tr("USB_VBUS_5V", I2, 0.6, (113.6, 80.4), (121.11, 80.4), (122.76, 78.75), (123.9125, 78.75))
    tr("USB_FT3V3", I5, 0.44, (119.225, 80.5), (121.145, 80.5), (123.345, 78.3), (126.96, 78.3))
    tr("USB_CC_OUT2", F, 0.127, (128.97, 84.95), (128.35, 85.57), (128.35, 86.5))
    tr("USB_CC_OUT2", I2, 0.1016, (124.9, 80.9), (126.3, 82.3), (126.3, 83.7))
    tr(
        "USB_CC_OUT2",
        I2,
        0.1016,
        (125.615, 83.7),
        (126.3, 83.7),
        (126.5, 83.9),
        (126.5, 84.34),
        (127.11, 84.95),
        (128.97, 84.95),
    )
    tr("USB_PWREN_N", I4, 0.1016, (127.662013, 81.25), (127.9, 81.25))
    tr("USB_PWREN_N", B, 0.127, (127.9, 81.25), (127.9, 81.51), (128.05, 81.66))
    tr(GND, F, 0.5, (126.4, 84.475), (126.955, 84.475), (127.15, 84.28))
    tr(GND, B, 0.15, (127.15, 84.28), (127.4725, 83.9575), (127.4725, 83.6))
    tr(RAW, F, 0.8, (126.16, 82.925), (124.8, 82.925))
    tr(
        RAW,
        F,
        0.25,
        (128.675, 80.5),
        (128.675, 80.925),
        (128.38, 81.22),
        (128.38, 81.42),
        (128.25, 81.55),
        (128.25, 82.34),
    )
    tr(RAW, F, 0.28, (128.99, 82.34), (126.745, 82.34), (126.16, 82.925))
    tr(
        OUT,
        F,
        0.25,
        (127.49, 83.55),
        (128.32, 83.55),
        (128.49, 83.72),
        (128.49, 84.12),
        (128.705, 84.335),
        (129.1, 84.335),
    )
    via(b, OUT, 129.1, 84.335, 0.44, 0.2)
    tr(
        OUT,
        I2,
        0.35,
        (125.8, 79.875),
        (126.265, 80.34),
        (128.875, 80.34),
        (129.26, 80.725),
        (129.26, 82.26),
        (128.61, 82.91),
        (128.61, 83.845),
        (129.1, 84.335),
    )
    tr(GND, F, 0.16, (128.99, 83.66), (129.2, 83.66))
    tr(GND, F, 0.16, (127.3275, 83.00), (127.18, 83.00), (127.07, 83.11), (127.07, 84.20), (127.15, 84.28))
    via(b, EN, 121.935, 80.485)
    tr(EN, F, 0.127, (121.935, 80.485), (122.225, 80.485))
    via(b, GATE, 128.74, 81.7)
    tr(GATE, F, 0.127, (128.74, 81.7), (129.175, 81.7), (129.35, 81.875), (129.35, 83.00))
    via(b, GATE, 119.925, 81.09)
    tr(EN, B, 0.127, (121.935, 80.485), (121.52, 80.485))
    tr(
        GATE,
        B,
        0.127,
        (119.925, 81.09),
        (119.925, 80.915),
        (120.085, 80.755),
        (120.61, 80.755),
        (120.865, 80.5),
    )
    tr(GND, B, 0.15, (119.98, 79.795), (119.671522, 79.486522), (119.598477, 79.486522))
    tr(
        "USB_CC_OUT2",
        I2,
        0.1016,
        (111.85, 80.9),
        (118.8, 80.9),
        (119.375, 81.475),
        (120.275, 81.475),
        (120.51, 81.24),
        (122.55, 81.24),
        (122.89, 80.9),
        (124.55, 80.9),
    )
    tr(
        GATE,
        I2,
        0.127,
        (119.925, 81.09),
        (120.16, 81.09),
        (120.295, 80.955),
        (122.31, 80.955),
        (122.78, 80.485),
        (125.28, 80.485),
        (125.765, 80.97),
        (126.75, 80.97),
        (127.48, 81.7),
        (128.74, 81.7),
    )
    if r4:
        from route_a3_ntc_r4 import improve, route_r4
        from route_a3_ntc_sense import route_sense

        route_r4(b)
        improve(b)
        route_sense(b)
        from route_a3_ntc_delay import fit

        fit(b)
    b.BuildConnectivity()
    fill_zones_guarded(b)


def fit_r2(raw, stem, board):
    """Limit edits to one symbol instance. C26 and C27 retain their 22 uF parts."""
    if stem == "filters":
        ref, value, old, new, height = (
            "C24",
            "15u 6.3V X5R",
            "GRM155R60J226ME11D",
            "GRM155R60J156ME15D",
            "0.65",
        )
        url = "https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM155R60J156ME15-01A.pdf"
    elif stem == "power_sense_analog":
        ref, value, old, new, height = (
            "C147",
            "1n 50V C0G 2%",
            "GRM1555C1H222GA01D",
            "GRM1555C1H102GA01D",
            "0.55",
        )
        url = "https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H102GA01D/4380474"
    else:
        return raw
    item = board.FindFootprintByReference(ref)
    assert item.GetFieldByName("MPN").GetText() == old
    start = raw.index(f'(property "Reference" "{ref}"')
    stop = raw.index("(instances ", start)
    block = raw[start:stop]
    for key, target in {
        "Value": value,
        "MPN": new,
        "Datasheet": url,
        "HeightMax": height,
        "HeightMax_mm": height,
    }.items():
        field = item.GetFieldByName(key)
        if field:
            field.SetText(target)
        tag = f'(property "{key}" "'
        if key == "HeightMax_mm" and tag not in block:
            continue
        assert block.count(tag) == 1
        idx = block.index(tag) + len(tag)
        block = block[:idx] + target + block[block.index('"', idx) :]
    assert item.GetValue() == value
    return raw[:start] + block + raw[stop:]


def schematic(folder, b, r4=False):
    from route_a3_ntc_r4 import SWITCH, update_r14

    part = SWITCH if r4 else PART
    from stage_a3_ntc_aux_trim import uid
    from stage_card_direct_monitor import set_board_field

    u = b.FindFootprintByReference("U46")
    for k, v in {
        "Manufacturer": "Texas Instruments",
        "MPN": part,
        "HeightMax_mm": "0.8",
        "Datasheet": f"https://www.ti.com/lit/ds/symlink/{part[:8].lower()}.pdf",
    }.items():
        set_board_field(u, k, v)
    for f in folder.glob("*.kicad_sch"):
        raw = f.read_text(encoding="utf8").replace("NTC-AUX-EVAL", "NTC-RAMP-R2")
        raw = fit_r2(raw, f.stem, b)
        if r4:
            raw = raw.replace("NTC-RAMP-R2", "NTC-RAMP-R4.10")
            if f.stem == "power":
                raw = update_r14(raw, b)
            elif f.stem == "filters":
                # The C23 effective capacitance sets the AUX unload margin.
                c17 = b.FindFootprintByReference("C17")
                c23 = b.FindFootprintByReference("C23")
                assert c23.GetFPIDAsString() == c17.GetFPIDAsString() and c17.GetValue() == c23.GetValue()
                start = raw.index('(property "Reference" "C23"')
                stop = raw.index("(instances ", start)
                labels = []
                for field in ("Manufacturer", "MPN", "Datasheet", "HeightMax_mm"):
                    value = c17.GetFieldByName(field).GetText()
                    assert value and f'(property "{field}"' not in raw[start:stop]
                    set_board_field(c23, field, value)
                    key = "HeightMax" if field == "HeightMax_mm" else field
                    labels.append(
                        f'(property "{key}" "{value}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))'
                    )
                raw = raw[:stop] + "\n".join(labels) + "\n" + raw[stop:]
        if f.stem == "power" and not r4:
            assert raw.count("348k 1%") == raw.count("RC0201FR-07348KL") == 1
            raw = (
                raw.replace("348k 1%", "316k 1%")
                .replace("RC0201FR-07348KL", "RC0201FR-07316KL")
                .replace("2.55899 V", "2.56073 V")
            )
        if f.stem in ("filters", "configuration"):
            assert raw.count('"RAW_2V5"') == (2 if f.stem == "filters" else 1)
            raw = raw.replace('"RAW_2V5"', '"RAMP_2V5"')
        f.write_text(raw, encoding="utf8", newline="\n")
    path = folder / "filters.kicad_sch"
    src = path.read_text(encoding="utf8")
    power = (folder / "power.kicad_sch").read_text(encoding="utf8")
    resistor = power[power.index('(symbol "Device:R"') : power.index('(symbol "power:PWR_FLAG"')]
    pins = [
        ("VBIAS", "power_in", -7),
        ("VIN", "power_in", -4),
        ("VIN", "power_in", -1),
        ("VIN", "power_in", 2),
        ("GND", "power_in", 8),
        ("VOUT", "power_out", -4),
        ("VOUT", "passive", -1),
        ("VOUT", "passive", 2),
        ("CT", "input", 5),
        ("ON", "input", 8),
    ]
    if r4:
        pins[3] = ("PG", "open_collector", 2)
        pins[5] = ("QOD", "passive", -4)
        pins[6] = ("VOUT", "power_out", -1)
    sym = f'''(symbol "{part}" (in_bom yes)(on_board yes)(pin_names(offset 0.75))
        (property "Reference" "U" (at 0 16.51 0)(effects(font(size 1 1))))
        (property "Value" "{part}" (at 0 13.97 0)(effects(font(size 1 1))))
        (property "Footprint" "x61:{NAME}" (at 0 0 0)(effects(font(size 1 1))(hide yes)))
        (symbol "{part}_1_1" (rectangle(start -10.16 12.7)(end 10.16 -12.7)(stroke(width 0.254)(type default))(fill(type background)))'''
    for i, (p, ty, dy) in enumerate(pins, 1):
        left = i in (1, 2, 3, 4, 10)
        sym += f'(pin {ty} line (at {-15.24 if left else 15.24} {-dy * 1.27:g} {0 if left else 180})(length 5.08)(name "{p}" (effects(font(size 1 1))))(number "{i}" (effects(font(size 1 1)))))'
    sym += "))"
    if r4:
        from route_a3_ntc_delay import PART as delay

        sym += f'''(symbol "{delay}" (in_bom yes)(on_board yes)(pin_names(offset 0.75))
        (property "Reference" "U" (at 0 16.51 0)(effects(font(size 1 1))))
        (property "Value" "{delay}" (at 0 13.97 0)(effects(font(size 1 1))))
        (property "Footprint" "Package_SON:Texas_USON-6_1x1.45mm_P0.5mm_SMD" (at 0 0 0)(effects(font(size 1 1))(hide yes)))
        (symbol "{delay}_1_1" (rectangle(start -12.7 11.43)(end 12.7 -11.43)(stroke(width 0.254)(type default))(fill(type background)))'''
        for i, (pin, ty, dy) in enumerate(
            [
                ("ENABLE", "input", -1),
                ("GND", "power_in", 7),
                ("SENSE", "input", 3),
                ("SENSE_OUT", "output", 3),
                ("CT", "passive", 7),
                ("VCC", "power_in", -5),
            ],
            1,
        ):
            left = i not in (4, 5)
            sym += f'(pin {ty} line (at {-16.51 if left else 16.51} {-dy * 1.27:g} {0 if left else 180})(length 3.81)(name "{pin}" (effects(font(size 1 1))))(number "{i}" (effects(font(size 1 1)))))'
        sym += "))"
    lib = folder / "x61_hw.kicad_sym"
    lib.write_text(
        lib.read_text(encoding="utf8").rsplit(")", 1)[0] + sym + "\n)\n", encoding="utf8", newline="\n"
    )
    src = src.replace(
        "(lib_symbols ",
        "(lib_symbols "
        + resistor
        + sym.replace(f'"{part}"', f'"x61_hw:{part}"', 1).replace(
            '(symbol "TPS3895ADRYR"', '(symbol "x61_hw:TPS3895ADRYR"'
        ),
    )
    src = src.replace("20.32 228.6 0", "20.32 203.2 0")
    parent = b.FindFootprintByReference("FB1").GetPath().AsString().rsplit("/", 1)[0]
    rows = []

    def pt(x, y):
        return f"{x * 1.27:g} {y * 1.27:g}"

    def add(s):
        rows.append(s + f' (uuid "{uid("ramp/" + s)}"))')

    def note(x, y, s, size=1.15, bold=False):
        add(
            f'(text "{s}" (at {pt(x, y)} 0)(effects(font(size {size} {size})'
            + ("(bold yes)" if bold else "")
            + ")(justify left))"
        )

    def line(*points):
        for a, z in itertools.pairwise(points):
            add(f"(wire (pts(xy {pt(*a)})(xy {pt(*z)}))(stroke(width 0)(type default))")

    def join(x, *ys):
        for y in ys:
            add(f"(junction(at {pt(x, y)})(diameter 0)(color 0 0 0 0)")

    def label(x, y, net, direction=180):
        add(
            f'(global_label "{net}" (shape {"output" if net == OUT else "input"}) (at {pt(x, y)} {direction})(effects(font(size 1 1))(justify {"right" if direction else "left"}))'
        )

    def symbol(ref, lib, x, y, deg, xx, yy):
        c = b.FindFootprintByReference(ref)
        id = uid("ramp/" + ref)
        c.SetPath(pcb.KIID_PATH(parent + "/" + id))
        attrs = {p.GetName(): p.GetText() for p in c.GetFields()}
        attrs["Footprint"] = str(c.GetFPID().GetLibNickname()) + ":" + str(c.GetFPID().GetLibItemName())
        s = f'(symbol (lib_id "{lib}") (at {pt(x, y)} {deg})(unit 1)(in_bom yes)(on_board yes)(dnp no)(uuid "{id}")'
        for i, key in enumerate(
            [
                "Reference",
                "Value",
                "Footprint",
                "MPN",
                "Manufacturer",
                "Datasheet",
                "HeightMax_mm" if "HeightMax_mm" in attrs else "HeightMax",
            ]
        ):
            s += (
                f'(property "{key}" "{attrs[key]}" (at {pt(xx, yy + 2 * i) if i < 2 else pt(x, y)} {deg})(effects(font(size 1 1))'
                + ("(justify left)" if i < 2 else "(hide yes)")
                + "))"
            )
        for i in range(1, 11 if ref == "U46" else 7 if ref == "U47" else 3):
            s += f'(pin "{i}" (uuid "{uid(ref + "/" + str(i))}"))'
        rows.append(s + f'(instances(project "x61_accel"(path "{parent}"(reference "{ref}")(unit 1)))))')

    add("(polyline(pts(xy 20.32 210.82)(xy 395 210.82))(stroke(width 0.2)(type default))(fill(type none))")
    note(16, 172, "Auxiliary supply sequencing", 1.45, True)
    symbol("U46", "x61_hw:" + part, 127, 193, 0, 119, 179)
    if r4:
        symbol("U47", "x61_hw:TPS3895ADRYR", 63, 193, 0, 53, 180)
        symbol("C174", "Device:C", 30, 202, 0, 34, 201)
        symbol("C172", "Device:C", 78, 209, 0, 82, 208)
        symbol("C173", "Device:C", 155, 209, 0, 159, 208)
        label(27, 188, "SELECTED_3V3")
        line((27, 188), (30, 188), (46, 188), (50, 188))
        line((30, 188), (30, 199))
        line((46, 188), (46, 192), (50, 192))
        join(30, 188)
        join(46, 188)
        label(46, 196, EN)
        line((46, 196), (50, 196))
        line((76, 196), (100, 196), (100, 201), (115, 201))
        line((76, 200), (78, 200), (78, 206))
        add(f'(label "CT_AUX_PG" (at {pt(78, 200)} 0)(effects(font(size 1 1))(justify left bottom))')
        line((30, 205), (30, 216), (46, 216), (78, 216), (146, 216), (155, 216), (155, 212))
        line((50, 200), (46, 200), (46, 216))
        line((78, 212), (78, 216))
        label(27, 216, GND)
        line((27, 216), (30, 216))
        for x in (30, 46, 78):
            join(x, 216)
        line((139, 201), (146, 201), (146, 216))
        join(146, 216)
        line((139, 198), (155, 198), (155, 206))
        add(f'(label "AUX_CT" (at {pt(148, 198)} 0)(effects(font(size 1 1))(justify left bottom))')
    else:
        symbol("R183", "Device:R", 61, 201, 90, 64, 196)
        symbol("C172", "Device:C", 79, 209, 0, 83, 208)
        line((43, 201), (58, 201))
        label(43, 201, EN)
        line((64, 201), (79, 201), (115, 201))
        join(79, 201)
        line((79, 201), (79, 206))
        line((79, 212), (79, 216), (146, 216), (146, 201), (146, 198), (139, 198))
        line((139, 201), (146, 201))
        join(146, 201)
        label(79, 216, GND)
    label(95, 186, RAW)
    # L3 is passive in ERC. Mark the converter output after its inductor.
    flag = f'''(symbol(lib_id "power:PWR_FLAG")(at {pt(108, 186)} 0)(unit 1)(in_bom no)(on_board no)(dnp no)(uuid "{uid("ramp/flag")}")
    (property "Reference" "#FLG0460" (at {pt(108, 181)} 0)(effects(font(size 1 1))(hide yes)))
    (property "Value" "PWR_FLAG" (at {pt(108, 182)} 0)(effects(font(size 1 1))(hide yes)))
    (pin "1" (uuid "{uid("ramp/flag/1")}"))(instances(project "x61_accel"(path "{parent}"(reference "#FLG0460")(unit 1)))))'''
    rows.append(flag)
    line((95, 186), (108, 186), (115, 186))
    if r4:
        line((108, 186), (108, 189), (108, 192), (115, 192))
        line((108, 189), (115, 189))
        join(108, 186, 189)
        add(f"(no_connect(at {pt(115, 195)})")
    else:
        line((108, 186), (108, 189), (108, 192), (108, 195), (115, 195))
        for y in (189, 192):
            line((108, y), (115, y))
        join(108, 186, 189, 192)
    line((139, 189), (146, 189), (158, 189))
    line((146, 189), (146, 192), (146, 195), (139, 195))
    line((139, 192), (146, 192))
    join(146, 189, 192)
    label(158, 189, OUT, 0)
    add(
        f'(label "AUX_GATE" (at {pt(102 if r4 else 96, 201)} 0)(effects(font(size 1 1))(justify left bottom))'
    )
    note(177, 179, "Bench checks   /   U5 and U46", 1.35, True)
    note(177, 185, "Keep C17, C18 and feedback at U5. TP10 now measures the switched side.")
    note(177, 190, "R14 pulls PG_AUX up to IO_1V8. Check the U5 open-drain output.")
    if r4:
        note(177, 195, "C173 sets the slew rate. Use a 50 V C0G part. PG pin 4 is unused.")
        note(177, 205, "U47 delays ON after PG_AUX. Confirm C172 discharges before restart.")
        note(177, 210, "Pin 6 discharges TP10. Check a restart after an interrupted ramp.")
    else:
        note(177, 195, "CT to GND selects the slow ramp. Check turn-on and discharge at TP10.")
    note(177, 200, "Probe C18 and C172 during cold and warm starts.")
    path.write_text(src.rsplit(")", 1)[0] + "\n".join(rows) + "\n)\n", encoding="utf8", newline="\n")


def extract_copper(path, r4=False):
    import numpy as np
    from check_a3_ntc_slot import extract
    from extract_a3_ntc_aux import GROUND, MODELS, RAILS, ground_rows, solve

    board = pcb.LoadBoard(str(path))
    xml = path.with_name("net.xml").read_bytes()
    ground = " ".join([*ground_rows(xml), "R180.2", "R181.2", "R182.2", "C172.2", "U46.5"])
    if r4:
        ground += " U47.2 C174.2 C173.2"
    meshes = {}
    for label, (area, tol) in MODELS.items():
        print(label, flush=True)
        m = {"GND": solve(board, path, GND, " ".join("J1." + s for s in GROUND), ground, area, tol)}
        for rail, (src, dst) in RAILS.items():
            if rail != RAW:
                m[rail] = solve(board, path, rail, src, dst, area / 2)
        a = solve(
            board, path, RAW, "L3.2", "C17.1 C18.1 R11.1 U46.2 U46.3" + ("" if r4 else " U46.4"), area / 2
        )
        d = solve(board, path, OUT, "U46.7 U46.8" if r4 else "U46.6 U46.7 U46.8", "FB1.1 FB2.1", area / 2)
        # Tie only the VIN lands through the package. Exclude PG, VBIAS and QOD.
        z = np.array(a["mOhm"])
        port = np.zeros((5 if r4 else 6, 4))
        port[:3, :3] = np.eye(3)
        port[3:, 3] = 1
        common = np.linalg.inv(port.T @ np.linalg.solve(z, port))
        mapped = np.eye(4)[:, [0, 1, 2, 3, 3]]
        combined = mapped.T @ common @ mapped
        combined[3:, 3:] += np.array(d["mOhm"]) + 7
        m[RAW] = {
            "targets": RAILS[RAW][1].split(),
            "mOhm": combined.tolist(),
            "local": a,
            "downstream": d,
            "ron_mOhm": 7,
        }
        meshes[label] = m
        path.with_name("trial-mesh.json").write_text(json.dumps(meshes, allow_nan=False), encoding="utf8")
    copper = extract(board, path)
    path.with_name("trial-input.json").write_text(
        json.dumps(copper, indent=1, allow_nan=False, default=float) + "\n", encoding="utf8"
    )


def stage(folder, cli, r4=False):
    with ZipFile(RFQ.parent / "A3-NTC-AUX-ENGINEERING.zip") as src:
        for k in src.namelist():
            if k.startswith("Hardware/Card/") and not k.endswith("/"):
                p = folder / k.removeprefix("Hardware/Card/")
                p.parent.mkdir(exist_ok=True, parents=True)
                p.write_bytes(src.read(k))
    fp = folder / "x61_accel.kicad_pcb"
    board = pcb.LoadBoard(str(fp))
    route(board, folder, r4)
    board.GetTitleBlock().SetRevision("A3 NTC RAMP R4.10 evaluation" if r4 else "A3 NTC RAMP R2 evaluation")
    schematic(folder, board, r4)
    if r4:
        from a3_ntc_lands import finish, populate

        populate(board, folder, RFQ.parent / "A3-NTC-AUX-ENGINEERING.zip")
        from route_a3_ntc_spi import route_spi

        finish(board)
        route_spi(board)
        from route_a3_ntc_edge import set_back_edge_parts

        from route_a3_clkreq import apply

        set_back_edge_parts(board)
        apply(board, folder)
        from route_a3_perst import apply as perst
        perst(board, folder)
        board.BuildConnectivity()
        fill_zones_guarded(board)
    pro = fp.with_suffix(".kicad_pro")
    old = pro.read_bytes()
    pcb.SaveBoard(str(fp), board)
    pro.write_bytes(old)
    from stage_a3_ntc_c24 import check, generate

    check(fp, cli)
    generate(fp, cli)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    ap.add_argument("--mesh", action="store_true")
    ap.add_argument("--r4", action="store_true")
    args = ap.parse_args()
    assert args.folder.resolve().is_relative_to(Path("build").resolve())
    ap_mesh = args.folder / "x61_accel.kicad_pcb"
    if args.mesh:
        extract_copper(ap_mesh, args.r4)
    else:
        stage(args.folder, args.cli, args.r4)
