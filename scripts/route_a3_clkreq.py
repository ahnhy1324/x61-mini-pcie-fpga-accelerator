"""A3 R4.9 J1.7 open drain. Keep the slot clock request independent of USB and configuration."""

from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb
from stage_card_direct_monitor import draw, mm, set_board_field

NAME = "Toshiba_CST3_1.0x0.6"
MPN = "SSM3K15ACT,L3F"
DS = "https://toshiba.semicon-storage.com/info/SSM3K15ACT_datasheet_en_20140301.pdf?did=5867&prodName=SSM3K15ACT"
ROOT = "/db5077c5-b5e4-4d91-9aa8-9da72e2526ad"


def uid(key):
    return str(uuid5(NAMESPACE_URL, ROOT + "/Q1/" + key))


def schematic(folder):
    path = folder / "x61_accel.kicad_sch"
    s = path.read_text(encoding="utf8")
    sym = Path(pcb.__file__).resolve()
    lib = next(p / "share/kicad/symbols/Transistor_FET.kicad_sym" for p in sym.parents
               if (p / "share/kicad/symbols/Transistor_FET.kicad_sym").exists())
    library = lib.read_text(encoding="utf8")
    start = library.index('(symbol "Q_NMOS_GSD"')
    symbol = library[start : library.index("\n\t)", start) + 3]
    symbol = symbol.replace('"Q_NMOS_GSD"', '"Transistor_FET:Q_NMOS_GSD"', 1)
    s = s.replace("(lib_symbols ", "(lib_symbols " + symbol + "\n", 1)
    i = s.index('(symbol (lib_id "Device:R") (at 106.68 162.56 0)')
    j = s.index("(wire ", i)
    assert '(reference "R3")' in s[i:j]
    part = f'''(symbol (lib_id "Transistor_FET:Q_NMOS_GSD") (at 104.14 162.56 0) (unit 1)
      (in_bom yes) (on_board yes) (dnp no) (uuid "{uid('device')}")
      (property "Reference" "Q1" (at 111.76 161.29 0) (effects (font (size 1 1)) (justify left)))
      (property "Value" "SSM3K15ACT" (at 111.76 163.83 0) (effects (font (size 0.9 0.9)) (justify left)))'''
    props = {"Footprint": "x61:" + NAME, "Datasheet": DS, "Manufacturer": "Toshiba", "MPN": MPN}
    for name, value in props.items():
        part += f'(property "{name}" "{value}" (at 104.14 162.56 0) (effects (font (size 1 1)) (hide yes)))\n'
    for pin in ("1", "2", "3"):
        part += f'(pin "{pin}" (uuid "{uid(pin)}"))\n'
    part += f'''(instances (project "x61_accel" (path "{ROOT}" (reference "Q1") (unit 1)))))
      (global_label "SLOT_3V3" (shape input) (at 93.98 162.56 180) (effects (font (size 1 1)) (justify right)) (uuid "{uid('slot')}"))
      (wire (pts (xy 93.98 162.56) (xy 99.06 162.56)) (stroke (width 0) (type default)) (uuid "{uid('gate')}"))'''
    s = s[:i] + part + s[j:]
    for old, new in (("(xy 106.68 158.75)", "(xy 106.68 157.48)"),
                     ("(xy 106.68 166.37)", "(xy 106.68 167.64)"),
                     ("Static CLKREQ# for bench", "Q1 requests REFCLK while SLOT_3V3 is present")):
        assert s.count(old) == 1
        s = s.replace(old, new)
    path.write_text(s, encoding="utf8", newline="\n")


def land(folder):
    # Manufacturer top view. Two narrow lands on the stripe side, one large drain.
    lib = folder / "x61.pretty"
    s = f'''(footprint "{NAME}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
    (descr "Toshiba CST3, ALQ00039 p59. Pin 1 gate, 2 source, 3 drain.")
    (attr smd)
    (property "Reference" "REF**" (at 0 -1.1) (layer "F.SilkS") (hide yes) (effects (font (size 0.65 0.65) (thickness 0.1))))
    (property "Value" "SSM3K15ACT" (at 0 1.1) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))
    (fp_line (start -0.74 -0.28)(end -0.74 0.28)(stroke(width 0.12)(type solid))(layer "F.SilkS"))
    (fp_rect (start -0.70 -0.5)(end 0.70 0.5)(stroke(width 0.05)(type solid))(fill none)(layer "F.CrtYd"))
    (fp_rect (start -0.5 -0.3)(end 0.5 0.3)(stroke(width 0.05)(type solid))(fill none)(layer "F.Fab"))
    (fp_line (start -0.5 -0.1)(end -0.3 -0.3)(stroke(width 0.05)(type solid))(layer "F.Fab"))
    (pad "1" smd rect (at -0.325 -0.19)(size 0.35 0.22)(layers "F.Cu" "F.Paste" "F.Mask"))
    (pad "2" smd rect (at -0.325 0.19)(size 0.35 0.22)(layers "F.Cu" "F.Paste" "F.Mask"))
    (pad "3" smd rect (at 0.325 0)(size 0.35 0.60)(layers "F.Cu" "F.Paste" "F.Mask"))
    (model "${{KIPRJMOD}}/../../review/3d/vendor/CST3-envelope.step" (offset (xyz 0 0 0))(scale (xyz 1 1 1))(rotate (xyz 0 0 0))))'''
    (lib / (NAME + ".kicad_mod")).write_text(s + "\n", encoding="utf8", newline="\n")
    return pcb.FootprintLoad(str(lib.resolve()), NAME)


def apply(board, folder):
    from stage_a3_ntc_ramp import via, xy

    schematic(folder)
    board.Delete(board.FindFootprintByReference("R3"))
    old = {("/CLKREQ_N", (104.49, 115.75)), ("/CLKREQ_N", (105.6, 116.86)),
           ("GND", (105.51, 115.75)), ("GND", (106.15, 115.75))}
    for t in list(board.GetTracks()):
        if isinstance(t, pcb.PCB_VIA) or t.GetLayer() != pcb.F_Cu:
            continue
        key = t.GetNetname(), xy(t.GetStart())
        if key in old:
            old.remove(key)
            board.Delete(t)
    assert not old
    q = land(folder)
    q.SetFPID(pcb.LIB_ID("x61", NAME))
    q.SetReference("Q1")
    q.SetValue("SSM3K15ACT")
    q.SetPosition(mm((105.275, 115.36)))
    q.SetPath(pcb.KIID_PATH(ROOT + "/" + uid("device")))
    board.Add(q)
    for k, v in (("MPN", MPN), ("Manufacturer", "Toshiba"), ("Datasheet", DS)):
        set_board_field(q, k, v)
    for pin, net in enumerate(("SLOT_3V3", "GND", "/CLKREQ_N"), 1):
        pad = q.FindPadByNumber(str(pin))
        pad.SetNet(board.FindNet(net))
        pad.SetPinFunction("GSD"[pin - 1])
        pad.SetPinType("input" if pin == 1 else "passive")
    draw(board, "/CLKREQ_N", pcb.F_Cu, 0.15, (105.6, 115.36), (105.6, 119.6))
    draw(board, "SLOT_3V3", pcb.F_Cu, 0.15, (104.95, 115.17), (104.65, 115.17),
         (104.36, 115.46), (104.36, 116.84), (103.6, 117.6))
    draw(board, "GND", pcb.F_Cu, 0.15, (104.95, 115.55), (104.95, 115.99))
    via(board, "GND", 104.95, 115.99)
