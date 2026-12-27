"""R4.7. Increase bottom socket setback, retaining the layer count and test access."""

import pcbnew as pcb
from stage_a3_ntc_ramp import B, F, draw, mm, xy


def set_back_edge_parts(board):
    positions = {"R22": (101.0125, 114.135), "R120": (102.805, 114.835)}
    for ref, pos in positions.items():
        board.FindFootprintByReference(ref).SetPosition(mm(pos))
    io = "IO_1V8"
    oe = "USB_JTAG_OE_N"
    removed = []
    moved = []
    for t in list(board.GetTracks()):
        net, layer = t.GetNetname(), t.GetLayer()
        x, y = xy(t.GetStart())
        if isinstance(t, pcb.PCB_VIA):
            if net == oe and (x, y) == (103.25, 114.225):
                moved.append(net)
                t.SetPosition(mm((103.25, 114.182)))
            continue
        if (
            net == io
            and layer == pcb.In5_Cu
            and 102 <= x < 106
            and 113.55 <= y <= 115.37
            or net == io
            and layer == B
            and 101.4 <= x < 102
            and 113.55 <= y <= 114.04
            or net == oe
            and layer in (F, pcb.In5_Cu)
            and (x, y) in [(103.25, 114.225), (103.675, 113.8)]
            or layer == B
            and (x, y)
            in [(101.4, 115.05), (102.49, 115.0), (103.8, 114.35), (103.51, 114.64)]
        ):
            removed.append(net)
            board.Delete(t)
    assert moved == [oe]
    assert len(removed) == 26 and set(removed) == {io, oe, "DONE", "GND", "CORE_EN"}
    # One vertical leg, four 45-degree corners and a continuous 0.30 mm feed.
    # R22 connects directly to the IO via from the bottom.
    draw(
        board,
        io,
        pcb.In5_Cu,
        0.30,
        (102.34211, 113.55433),
        (102.34211, 114.265),
        (102.95211, 114.875),
        (104.61, 114.875),
        (105.1025, 115.3675),
        (106.6, 115.3675),
    )
    draw(board, io, B, 0.18, (101.0125, 113.625), (101.0125, 113))
    draw(
        board, "DONE", B, 0.127, (101.0125, 114.645), (101.4, 115.0325), (101.4, 116.11)
    )
    draw(board, "GND", B, 0.15, (102.295, 114.835), (102.295, 115.405), (102.49, 115.6))
    draw(board, "CORE_EN", B, 0.127, (103.315, 114.835), (103.8, 114.35))
    for layer, end, width in [(F, 105.175, 0.127), (pcb.In5_Cu, 105.15, 0.125)]:
        draw(board, oe, layer, width, (103.25, 114.182), (103.632, 113.8), (end, 113.8))
