"""R4.1 localized voltage sensing. Preserve NT7 on V11 and the U20.8 pickup via."""

import pcbnew as pcb


def route_sense(board):
    from stage_a3_ntc_ramp import I2, I4, B, F, draw, mm, via, xy

    # Move INPUT_OK away from the B.Cu supervisor. In6 still serves the east branch.
    I6 = pcb.In6_Cu
    n = "INPUT_OK"
    for t in list(board.GetTracks()):
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == I6 and t.GetNetname() == n:
            board.Delete(t)
    draw(
        board,
        n,
        I2,
        0.125,
        (104, 93.85),
        (104, 94.15),
        (105.8, 95.95),
        (105.8, 97.7),
        (106.25, 98.15),
        (106.25, 99.05),
        (107.2, 100),
        (107.8, 100),
    )
    via(board, n, 107.8, 100)
    draw(
        board,
        n,
        I6,
        0.125,
        (107.8, 100),
        (108.0, 100.2),
        (108.0, 101.45),
        (107.35, 102.1),
        (107.35, 103.05),
        (107.35, 104.95),
        (106.75, 105.55),
        (105.225, 105.55),
    )
    draw(
        board,
        n,
        I6,
        0.125,
        (107.35, 103.05),
        (107.75, 103.05),
        (108.30, 102.5),
        (110.85, 102.5),
        (111.275, 102.925),
        (111.275, 103.75),
        (111.475, 103.95),
        (112.4, 103.95),
        (113.5, 105.05),
        (113.5, 106.025),
        (114.2, 106.725),
        (115.225, 106.725),
        (116.6, 108.1),
    )
    # Keep the western part of the inner route on the rail side of the divider.
    # Remove the east dogleg and the old divider's GND branches, preserving R103.
    k = "KELVIN_SERDES_2V5"
    s = "SENSE_SERDES_2V5"
    for t in list(board.GetTracks()):
        net = t.GetNetname()
        layer = t.GetLayer()
        x, y = xy(t.GetStart())
        is_via = t.Type() == pcb.PCB_VIA_T
        if net == s:
            if (layer == B and x < 110) or (is_via and (x, y) == (105.05, 98.31)):
                continue
            if (is_via and (x, y) == (100.696, 98.56)) or (
                layer == I4 and max(y, xy(t.GetEnd())[1]) <= 107.668
            ):
                t.SetNet(board.FindNet(k))
                continue
        elif net == k:
            pass
        elif net == "USB_MAIN_FAULT_N":
            if is_via or layer != F or y < 94:
                continue
        elif net == "GND" and not is_via:
            if not (
                (layer == F and x == 124.995 and 103 < y < 104)
                or (layer == B and (x, y) in [(124.33582, 103.59582), (124.05, 103.31)])
            ):
                continue
        else:
            continue
        board.Delete(t)
    for r, x, y, a in [
        ("TP31", 104.37, 94.68, 0),
        ("R112", 103.85, 98.055, 0),
        ("R113", 103.85, 96.94, 180),
        ("R182", 103.85, 96.1, 180),
    ]:
        f = board.FindFootprintByReference(r)
        if f.GetLayer() == B:
            f.Flip(f.GetPosition(), pcb.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetOrientationDegrees(a)
        f.SetPosition(mm((x, y)))
    draw(board, "USB_MAIN_FAULT_N", F, 0.15, (103.49, 94.06), (104.11, 94.68), (104.37, 94.68))
    draw(board, k, F, 0.125, (100.696, 98.56), (101.275, 98.56), (101.725, 98.11), (103.34, 98.11))
    draw(
        board,
        s,
        F,
        0.125,
        (104.17, 96.1),
        (104.36, 96.29),
        (104.36, 98.055),
        (104.615, 98.31),
        (105.05, 98.31),
    )
    draw(board, "GND", F, 0.15, (103.53, 96.1), (103.34, 96.29), (103.34, 97.304327))
    # 4 mil escape between V11 and V12, then between V and W. The width changes only at a via.
    draw(
        board,
        k,
        F,
        0.1016,
        (115.79, 105.64645),
        (115.79, 106.215),
        (115.6, 106.405),
        (114.395, 106.405),
        (114.2, 106.6),
        (114.2, 107.1),
        (113.85, 107.45),
        (113.85, 108.44),
        (114.07, 108.66),
    )
    via(board, k, 114.07, 108.66)
    draw(board, k, I4, 0.125, (114.07, 108.66), (113.71, 108.3), (111.642, 108.3), (111.01, 107.668))

    for t in board.GetDrawings():
        if t.Type() != pcb.PCB_TEXT_T:
            continue
        if t.GetText() == "UFL":
            t.SetPosition(mm((103.015, 94.88)))
            t.SetTextAngleDegrees(90)
            t.SetTextSize(mm((0.66, 0.8)))
        if t.GetText() == "ALL":
            t.SetPosition(mm((101.58, 96.57)))
            t.SetLayer(pcb.F_SilkS)
            t.SetTextThickness(pcb.FromMM(0.15))
