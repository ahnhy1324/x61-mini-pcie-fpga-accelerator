"""Place the U46 enable probe and set U47's independent PG holdoff."""

import pcbnew as pc
from shape_a3_reset_power import mm, track
from stage_card_direct_monitor import _expression, uid, wire

GATE = "/filters/AUX_GATE"
PROBE = (120.125, 82.50)
NAME = "TP39"
CAP = "GRM0335C1H221GA01D"
SOURCE = "https://www.digikey.com/en/products/detail/murata-electronics/" + CAP + "/4904369"


def shape_gate(board, folder):
    timer = board.FindFootprintByReference("C172")
    assert timer.GetFieldByName("MPN").GetText() == "GRM0335C1H101GA01D"
    timer.SetValue("220p 50V C0G 2%")
    timer.GetFieldByName("MPN").SetText(CAP)
    timer.GetFieldByName("Datasheet").SetText(SOURCE)
    probe = board.FindFootprintByReference("TP14").Duplicate()
    probe.SetReference(NAME)
    probe.SetPosition(mm(PROBE))
    probe.FindPadByNumber("1").SetNet(board.FindNet(GATE))
    path = board.FindFootprintByReference("U47").GetPath()
    path.pop_back()
    sheet = path.AsString()
    path.push_back(pc.KIID(uid(NAME)))
    probe.SetPath(path)
    board.Add(probe)
    track(board, "F.Cu", GATE, 0.127, [(119.925, 81.09), (119.925, 82.3), PROBE])
    ink = pc.PCB_TEXT(board)
    ink.SetText("ON")
    ink.SetLayer(pc.F_SilkS)
    ink.SetTextSize(mm((0.55, 0.80)))
    ink.SetTextThickness(100000)
    ink.SetPosition(mm((120.125, 83.60)))
    board.Add(ink)

    source = (folder / "usb_jtag.kicad_sch").read_text(encoding="utf8")
    lib = _expression(source, source.index('(symbol "Connector:TestPoint"'))
    file = folder / "filters.kicad_sch"
    s = file.read_text(encoding="utf8")
    x = 139.7
    body = f"""(symbol (lib_id "Connector:TestPoint") (at {x} 255.27 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(NAME)}")
 (property "Reference" "{NAME}" (at {x} 248.92 0)(effects(font(size 1.15 1.15))))
 (property "Value" "TestPoint" (at {x} 255.27 0)(effects(font(size 1 1))(hide yes)))
 (property "Footprint" "{probe.GetFPIDAsString()}" (at {x} 255.27 0)(effects(font(size 1 1))(hide yes)))
 (pin "1" (uuid "{uid("TP39.1")}"))
 (instances(project "x61_accel"(path "{sheet}"(reference "{NAME}")(unit 1)))))
(junction(at {x} 255.27)(diameter 0)(color 0 0 0 0)(uuid "{uid("TP39 junction")}"))
{wire(127, 255.27, x, 255.27, "ON left")}
{wire(x, 255.27, 146.05, 255.27, "ON right")}"""
    for a, b, n in [
        ("(lib_symbols ", "(lib_symbols " + lib + "\n", 1),
        (
            '(wire (pts(xy 127 255.27)(xy 146.05 255.27))(stroke(width 0)(type default)) (uuid "71a2ecb6-3257-54ce-ab09-7524a7c2be30"))',
            body,
            1,
        ),
        ("100p 50V C0G 2%", timer.GetValue(), 1),
        ("GRM0335C1H101GA01D", CAP, 2),
        ("4358135", "4904369", 1),
        (
            "Probe C18 and C172 during cold and warm starts.",
            "Probe C18.1, TP39 (ON) and TP10 together. Keep CT unloaded.",
            1,
        ),
        (
            "U47 delays ON after PG_AUX. Confirm C172 discharges before restart.",
            "C172 sets PG-to-ON delay. Check PG at R14.2 and ON at TP39.",
            1,
        ),
    ]:
        assert s.count(a) == n, (a, s.count(a))
        s = s.replace(a, b)
    file.write_text(s, encoding="utf8", newline="\n")
