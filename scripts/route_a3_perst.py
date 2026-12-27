"""R4.10 Mini Card PERST#. Fixed paths in mm on the R4.9 artwork."""
import pcbnew as pcb

from stage_card_direct_monitor import draw, mm, set_board_field

PART = "74AUP1G07GW,125"
PULL = "RC0402FR-07560KL"
SLOT = "SLOT_3V3"
RESET = "PERST_1V8_N"
OE = "USB_JTAG_OE_N"


def schematic(folder):
    for name in ("x61_hw.kicad_sym", "x61_accel.kicad_sch"):
        path = folder / name
        s = path.read_text(encoding="utf8")
        assert "SN74LVC1G07DCKR_PERST" in s
        s = s.replace("SN74LVC1G07DCKR_PERST", "74AUP1G07GW_PERST")
        if name.endswith("sch"):
            a, b = s.index('(property "Reference" "U7"'), s.index('(reference "R5")')
            area = s[a:b].replace("Texas Instruments", "Nexperia").replace("SN74LVC1G07DCKR", "74AUP1G07GW")
            area = area.replace('"MPN" "74AUP1G07GW"', f'"MPN" "{PART}"')
            area = area.replace('"100k"', '"560k"').replace("RC0402FR-07100KL", PULL)
            area = area.replace("238.76 176.53", "232.41 176.53").replace("238.76 179.07", "232.41 179.07")
            assert PART in area and PULL in area
            s = s[:a] + area + s[b:]
            for x in ("243.84 170", "337.82 181"):
                key = f'(global_label "IO_1V8" (shape input) (at {x}'
                assert s.count(key) == 1
                s = s.replace(key, key.replace("IO_1V8", SLOT))
        path.write_text(s, encoding="utf8", newline="\n")


def apply(board, folder):
    from stage_a3_ntc_ramp import via, xy
    schematic(folder)
    foot = board.FindFootprintByReference
    u = foot("U7")
    u.SetValue("74AUP1G07GW")
    set_board_field(u, "MPN", PART)
    set_board_field(u, "Manufacturer", "Nexperia")
    set_board_field(u, "Datasheet", "https://assets.nexperia.com/documents/data-sheet/74AUP1G07.pdf")
    for f, pin in ((u, "5"), (foot("C5"), "1")):
        f.FindPadByNumber(pin).SetNet(board.FindNet(SLOT))
    r = foot("R5")
    r.SetValue("560k")
    set_board_field(r, "MPN", PULL)
    r.SetOrientationDegrees(90)
    r.SetPosition(mm((112.73, 114.74)))
    r.Reference().SetPosition(mm((111.5, 115.68)))
    for d in board.GetDrawings():
        if d.GetLayer() == pcb.F_SilkS and xy(d.GetPosition()) in {(102.8, 109), (102.35, 109.45)}:
            d.Move(mm((0.20, -0.18)))
    foot("R171").Reference().SetPosition(mm((110.86, 113.78)))
    r4 = foot("R4")
    r4.SetOrientationDegrees(0)
    r4.SetPosition(mm((101.65, 109.72)))
    for ref in ("R4", "R5", "R171"):
        txt = foot(ref).Reference()
        txt.SetTextAngleDegrees(0)
        txt.SetTextSize(mm((0.7, 0.8)))
        txt.SetTextThickness(pcb.FromMM(0.11))
    r4.Reference().SetPosition(mm((101.1, 110.85)))
    F = pcb.F_Cu
    for t in list(board.GetTracks()):
        n, a, e, layer = t.GetNetname(), xy(t.GetStart()), xy(t.GetEnd()), t.GetLayer()
        hole = isinstance(t, pcb.PCB_VIA)
        if (n == "PERST_N" and (layer == pcb.In4_Cu or a[0] > 120 or (layer == F and not hole))
                or n == "IO_1V8" and layer == F and a in {(103.87, 113.0875), (104.65, 112.3075), (104.65, 111.77)}
                or n == "GND" and layer == F and (a in {(122.51, 115.8), (122.71, 116), (122.30042, 116.19958)}
                                                   or e == (122.30042, 116.19958))
                or n == "IO_1V8" and a in {(121.75, 114.81), (122.35, 114.81), (122.25, 114.71), (122.25, 113.44), (123.95, 111.74), (122.9, 108.15), (122.9, 107.46)}
                or n == SLOT and layer == F and a in {(104.95, 115.17), (104.65, 115.17), (104.36, 115.46)}
                or n == OE and a in {(103.25, 114.182), (103.632, 113.8)}
                or n == RESET and (layer == pcb.In4_Cu or a[0] > 119)):
            board.Delete(t)
    draw(board, "PERST_N", F, 0.127, (104, 110.0125), (104, 109.32), (104.7, 108.62),
         (105.22, 108.62), (106.575, 109.975), (107.625, 109.975), (108.58, 110.93),
         (108.58, 112.36), (111.47, 115.25), (113.825, 115.25))
    draw(board, "GND", F, 0.18, (120.8, 117.7), (122.5, 116), (123.2, 116))
    draw(board, SLOT, F, 0.18, (104.65, 111.7875), (104.65, 112.5375), (103.9, 113.2875),
         (104.22, 113.6075), (104.22, 115.03), (104.36, 115.17), (104.95, 115.17))
    draw(board, SLOT, F, 0.15, (104.36, 115.17), (104.36, 116.84))
    via(board, OE, 104.64, 114.15)
    draw(board, OE, F, 0.125, (104.64, 114.15), (104.99, 113.8), (105.175, 113.8))
    draw(board, OE, pcb.In5_Cu, 0.125, (104.64, 114.15), (104.99, 113.8), (105.15, 113.8))
    via(board, RESET, 101.73, 110.58)
    draw(board, RESET, F, 0.127, (102.16, 109.72), (102.16, 110.15), (101.73, 110.58))
    draw(board, RESET, pcb.In4_Cu, 0.125, (101.73, 110.58), (102.1425, 110.58), (103.35, 111.7875))
    draw(board, "IO_1V8", F, 0.18, (101.14, 109.72), (100.6, 109.18), (100.6, 106.47))
