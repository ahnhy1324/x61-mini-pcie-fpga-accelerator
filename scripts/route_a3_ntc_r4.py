"""Local layout revision for the adjustable 2.5 V ramp. No layer or connector changes."""

import pcbnew as pcb
from stage_card_direct_monitor import set_board_field

CT = "/filters/AUX_CT"
PG = "unconnected-(U46-PG-Pad4)"
SWITCH = "TPS22997RYZR"
VALUES = {
    "R14": ("10k 1%", "RC0402FR-0710KL", "726523"),
    "R183": ("33k 1%", "RC0201FR-0733KL", "3202403"),
    "R184": ("68k 1%", "RC0201FR-0768KL", "5280632"),
    "C173": ("8.2n 50V C0G 2%", "GRM1555C1H822GE01D", "16033819"),
}


def update_r14(raw, b):
    start = raw.index('(property "Reference" "R14"')
    end = raw.index('(pin "1"', start)
    block = raw[start:end]
    assert block.count('"100k"') == 1
    fp = b.FindFootprintByReference("R14")
    block = block.replace('"100k"', f'"{fp.GetValue()}"')
    for name in ("Manufacturer", "MPN", "Datasheet"):
        value = fp.GetFieldByName(name).GetText()
        block += f'(property "{name}" "{value}" (at 345.44 55.88 0)(effects(font(size 1 1))(hide yes)))\n'
    return raw[:start] + block + raw[end:]


def route_r4(b):
    from stage_a3_ntc_ramp import GATE, GND, I2, OUT, RAW, B, F, draw, mm, xy

    find = b.FindFootprintByReference
    for net in (CT, PG):
        b.Add(pcb.NETINFO_ITEM(b, net))
    u = find("U46")
    u.SetValue(SWITCH)
    for num, net in [("4", PG), ("9", CT)]:
        u.FindPadByNumber(num).SetNet(b.FindNet(net))
    for ref, src, deg, pos, n in [
        ("R184", "R183", 180, (121.185, 79.67), GATE),
        ("C173", "C172", 180, (128.54, 85.06), CT),
    ]:
        fp = find(src).Duplicate()
        fp.SetReference(ref)
        if ref == "C173":
            fp.Flip(fp.GetPosition(), pcb.FLIP_DIRECTION_TOP_BOTTOM)
        fp.SetOrientationDegrees(deg)
        fp.SetPosition(mm(pos))
        b.Add(fp)
        for pin, net in [("1", n), ("2", GND)]:
            fp.FindPadByNumber(pin).SetNet(b.FindNet(net))
    for r, (value, mpn, index) in VALUES.items():
        fp = find(r)
        fp.SetValue(value)
        make, slug = ("YAGEO", "yageo") if r.startswith("R") else ("Murata Electronics", "murata-electronics")
        set_board_field(fp, "Manufacturer", make)
        set_board_field(fp, "MPN", mpn)
        set_board_field(fp, "Datasheet", f"https://www.digikey.com/en/products/detail/{slug}/{mpn}/{index}")

    cc = "USB_CC_OUT2"
    find("TP15").SetPosition(mm((128.35, 86.62)))
    moved = {
        ("FT_PWREN_N", 127.6875, 85.6): (127.38, 85.6),
        (GND, 129.2, 83.66): (129.17, 85.8),
        (OUT, 129.1, 84.335): (128.985, 84.335),
        (cc, 128.97, 84.95): (129.02, 86.46),
    }
    for t in list(b.GetTracks()):
        net = t.GetNetname()
        x, y = xy(t.GetStart())
        if t.Type() == pcb.PCB_VIA_T:
            if (net, x, y) in moved:
                t.SetPosition(mm(moved[net, x, y]))
            continue
        if (
            (net == "FT_PWREN_N" and (x, y) == (126.45, 84.3625))
            or (net == RAW and x >= 126.745)
            or (net == GND and xy(t.GetEnd()) == (129.2, 83.66))
            or (net == cc and x >= 127.11)
            or (net == OUT and x >= 128.61 and y >= 82.91)
        ):
            b.Delete(t)

    def tr(net, layer, width, *points):
        draw(b, net, layer, width, *points)

    # Bypass PG north of pad 4 and pass between the two control vias.
    tr(
        RAW,
        F,
        0.25,
        (128.675, 80.5),
        (128.675, 80.91),
        (128.37, 81.215),
        (128.37, 81.425),
        (128.26, 81.535),
        (128.26, 81.73),
        (128.26, 82.34),
    )
    tr(RAW, F, 0.25, (128.26, 81.73), (127.05, 81.73), (126.16, 82.62), (126.16, 82.925))
    tr(RAW, F, 0.25, (128.99, 82.34), (128.26, 82.34), (127.99, 82.34))
    tr(OUT, F, 0.25, (128.705, 84.335), (128.985, 84.335))
    tr(OUT, I2, 0.35, (128.61, 82.91), (128.61, 83.96), (128.985, 84.335))
    tr(CT, F, 0.127, (128.99, 83.66), (129.20, 83.66), (129.41, 83.87), (129.41, 84.67), (129.02, 85.06))
    tr(GND, B, 0.127, (128.6, 83.66), (129.2, 83.66), (129.41, 83.87), (129.41, 85.56), (129.17, 85.8))
    tr(GND, F, 0.15, (128.06, 85.06), (128.06, 85.73), (127.46789, 86.32211), (127.46789, 86.79433))
    tr("FT_PWREN_N", pcb.In5_Cu, 0.1016, (126.45, 84.3625), (127.38, 85.2925), (127.38, 85.6))
    tr(cc, I2, 0.1016, (127.11, 84.95), (127.51, 84.95), (129.02, 86.46))
    tr(cc, F, 0.127, (129.02, 86.46), (128.86, 86.62), (128.35, 86.62))
    tr(GND, B, 0.15, (119.98, 79.795), (120.105, 79.67), (120.865, 79.67))
    tr(
        GATE,
        B,
        0.127,
        (120.865, 80.5),
        (120.865, 80.32),
        (121.10, 80.085),
        (121.27, 80.085),
        (121.505, 79.85),
        (121.505, 79.67),
    )


def improve(board):
    """Use a continuous inner pour from the load switch to both ferrites and short local returns."""
    from stage_a3_ntc_ramp import GND, I2, OUT, RAW, F, draw, via, xy

    removed = [0, 0, 0, 0, 0, 0]

    def pour(points, num, lid=I2, clr=0.18, neck=0.32):
        for (x, y), (a, b) in zip(points, points[1:] + points[:1]):
            assert x == a or y == b or abs(abs(x - a) - abs(y - b)) < 1e-6
        z = pcb.ZONE(board)
        z.SetLayer(lid)
        z.SetNet(board.FindNet(OUT))
        z.SetLocalClearance(pcb.FromMM(clr))
        z.SetMinThickness(pcb.FromMM(neck))
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetZoneName(f"RAMP_2V5 distribution {num}")
        z.SetAssignedPriority(1)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        board.Add(z)

    for z in list(board.Zones()):
        if z.GetNetname() == OUT:
            if z.GetLayer() == I2:
                removed[0] += 1
                board.Delete(z)
            else:
                z.SetZoneName(z.GetZoneName().replace(RAW, OUT))
    for t in list(board.GetTracks()):
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == I2 and t.GetNetname() == OUT:
            removed[1] += 1
            board.Delete(t)
    pour(
        [
            (101.55, 76.6),
            (102.15, 76.00),
            (108.55, 76.00),
            (108.95, 76.4),
            (112.8, 76.4),
            (114.5, 78.1),
            (119.65, 78.1),
            (120.45, 77.30),
            (124.25, 77.30),
            (125.8, 78.85),
            (128.66, 78.85),
            (129.45, 79.64),
            (129.45, 84.25),
            (129.1, 84.6),
            (128.27, 84.6),
            (127.95, 84.28),
            (127.95, 81.40),
            (126.95, 80.40),
            (125.5, 80.40),
            (123.95, 78.85),
            (122.7, 78.85),
            (121.7, 79.85),
            (113.7, 79.85),
            (111.35, 77.50),
            (107.75, 81.10),
            (105.85, 81.10),
            (103.65, 83.3),
            (103.65, 86.65),
            (102.8, 87.50),
            (102.8, 88.23),
            (103.08, 88.51),
            (103.08, 88.83),
            (102.35, 88.83),
            (102.35, 83.93),
            (101.55, 83.13),
        ],
        1,
        I2,
        0.16,
        0.26,
    )
    for t in list(board.GetTracks()):
        if t.Type() != pcb.PCB_TRACE_T:
            continue
        net = t.GetNetname()
        x, y = xy(t.GetStart())
        if (
            t.GetLayer() == F
            and net == GND
            and 109.8 <= x <= 110.2
            and 94.4 <= y <= 97.2
            or t.GetLayer() == I2
            and net == "JTAG_TCK"
            and (x, y) in [(107.35, 93.85), (107.35, 90.765), (110.65, 101.95)]
        ):
            removed[2 if net == GND else 3] += 1
            board.Delete(t)
    draw(board, GND, F, 0.20, (109.8, 94.8), (110.2, 94.4))
    draw(board, GND, F, 0.20, (109.8, 97.2), (110.2, 96.8))
    via(board, GND, 110.2, 96.8)
    draw(board, "JTAG_TCK", I2, 0.1016, (107.35, 90.765), (107.35, 93.10), (110.65, 96.4), (110.65, 101.95))
    for t in list(board.GetTracks()):
        if t.Type() != pcb.PCB_TRACE_T or t.GetLayer() != F or t.GetNetname() != GND:
            continue
        x, y = xy(t.GetStart())
        if 110.6 <= x <= 112.2 and 105.2 <= y <= 106.8:
            removed[4] += 1
            t.SetWidth(pcb.FromMM(0.30))
        if 110.2 <= x <= 111.27 and 99.2 <= y <= 99.47:
            removed[5] += 1
            board.Delete(t)
    draw(board, GND, F, 0.15, (110.2, 99.2), (111, 99.2), (111.4, 99.6))
    # Original zone, In2 tracks, D4/G4, TCK, V5/W6 and K6 counts.
    assert removed == [4, 47, 15, 3, 4, 6], removed
    draw(board, GND, F, 0.30, (111.4, 99.6), (112.2, 99.6))
    for t in board.GetTracks():
        if (
            t.Type() == pcb.PCB_TRACE_T
            and t.GetLayer() == F
            and t.GetNetname() == GND
            and xy(t.GetStart()) == (113.8, 100.4)
        ):
            assert xy(t.GetEnd()) == (113.8, 101.2)
            t.SetWidth(pcb.FromMM(0.30))
