"""Hand-routed A3 configuration bus. Coordinates in mm, referenced to KiCad board origin."""

import pcbnew as pcb

CS = "SPI_CS_N"
D0, D1 = "/configuration/SPI_IO0", "/configuration/SPI_IO1"
D2, D3 = "SPI_IO2", "SPI_IO3"
V = "IO_1V8"


def route_spi(b):
    from stage_a3_ntc_ramp import I2, I3, I4, B, F, draw, mm, via, xy

    for t in list(b.GetTracks()):
        net = t.GetNetname()
        a, c = xy(t.GetStart())
        if (
            net == "IO_OK"
            and t.GetLayer() == I2
            and xy(t.GetEnd())[1] < 111.65
            and (a, c) in {(108.225, 111.65), (108.667, 111.208), (116.492, 111.208)}
        ):
            b.Delete(t)
        elif t.Type() == pcb.PCB_TRACE_T and (
            (
                net == V
                and t.GetLayer() == B
                and (a, c) in {(110.24, 114.64), (110.24, 114.72)}
            )
            or (
                net == "USB_JTAG_SELECT"
                and t.GetLayer() == I2
                and (a, c)
                in {
                    (108.49, 112.44),
                    (112.09, 112.44),
                    (112.475, 112.055),
                    (113.0325, 112.055),
                }
            )
        ):
            # Retain the IO supply via and 0.15 mm feed to R170.1.
            b.Delete(t)
        elif net in (CS, D0, D1, D2, D3):
            if t.Type() == pcb.PCB_VIA_T and (a, c) in {
                (108.2, 103.6),
                (108.2, 106.8),
                (108.525, 106.325),
                (107.4, 114.4),
                (112.15, 110.2),
            }:
                continue
            b.Delete(t)
        elif (
            net == V
            and t.Type() == pcb.PCB_TRACE_T
            and (a, c)
            in {
                (127.5, 100.79),
                (128.75, 100.56528),
                (128.52039, 100.33567),
                (101.4, 113.3875),
                (101.0125, 113.0),
            }
            and (
                (t.GetLayer() == B and c < 101)
                or (t.GetLayer() == F and c > 112 and xy(t.GetEnd())[0] == 101.4)
            )
        ):
            b.Delete(t)
    # Keep the IO_OK endpoints. Move only the horizontal run 78 um north of U6.2.
    draw(
        b,
        "IO_OK",
        I2,
        0.125,
        (108.225, 111.65),
        (108.745, 111.13),
        (116.57, 111.13),
        (116.675, 111.025),
    )
    # Keep the switch select on In2, between the IO1 and IO2 barrels.
    draw(
        b,
        "USB_JTAG_SELECT",
        I2,
        0.125,
        (108.49, 112.44),
        (108.889, 112.041),
        (113.0465, 112.041),
        (113.6215, 111.466),
    )
    for ref, pos, deg, layer in (
        ("R23", (112.976, 111.19), 90, B),
        ("R25", (113.065, 112.315), 180, F),
        ("R171", (111.60, 112.06), 90, F),
        ("R26", (107.01, 110.81), -90, B),
    ):
        p = b.FindFootprintByReference(ref)
        if p.GetLayer() != layer:
            p.Flip(p.GetPosition(), pcb.FLIP_DIRECTION_LEFT_RIGHT)
        p.SetOrientationDegrees(deg)
        p.SetPosition(mm(pos))
    legend = b.FindFootprintByReference("R171").Reference()
    legend.SetTextAngleDegrees(0)
    legend.SetPosition(mm((111.68, 113.85)))
    # The former R23 supply links two IO_1V8 vias. This bridge must remain.
    draw(b, V, B, 0.18, (126.9, 100.79), (128.066061, 100.79))
    via(b, V, 112.892, 111.632)
    # Feed R171 from R25.1. No extra hole or stub on IO1.
    draw(b, V, F, 0.15, (113.575, 112.315), (112.892, 111.632))
    draw(
        b,
        V,
        F,
        0.15,
        (111.60, 112.57),
        (111.89, 112.86),
        (113.22, 112.86),
        (113.575, 112.505),
        (113.575, 112.315),
    )
    draw(b, V, B, 0.15, (107.01, 110.3), (107.01, 109.680283))
    # R23.1 shares R25's IO supply via. Keep U22's return clear of the CS pad.
    for t in list(b.GetTracks()):
        if t.GetNetname() == "GND" and xy(t.GetStart()) in {
            (113.4875, 110.48),
            (113.4875, 110.7275),
            (113.685, 110.925),
            (114.4875, 110.48),
        }:
            b.Delete(t)
    via(b, "GND", 113.685, 110.32, 0.44, 0.2)
    draw(b, "GND", F, 0.15, (113.685, 110.32), (113.685, 110.925))
    draw(b, "GND", B, 0.15, (113.685, 110.32), (114.3275, 110.32), (114.4875, 110.48))
    draw(b, CS, B, 0.125, (112.15, 110.2), (112.496, 110.2), (112.976, 110.68))
    via(b, CS, 107.9, 109.2, 0.4)
    draw(
        b,
        CS,
        I3,
        0.125,
        (108.2, 103.6),
        (108.2, 104.2),
        (107.36, 105.04),
        (107.36, 107.25),
        (108.0, 107.89),
        (108.0, 109.1),
        (107.9, 109.2),
    )
    draw(
        b,
        CS,
        I2,
        0.125,
        (107.9, 109.2),
        (107.9, 109.35),
        (108.75, 110.2),
        (112.15, 110.2),
    )
    draw(b, CS, B, 0.125, (112.15, 110.2), (111.6, 110.75), (111.35, 110.75))
    via(b, D0, 106.7, 107.25, 0.4)
    draw(
        b,
        D0,
        I4,
        0.125,
        (108.2, 106.8),
        (108.1, 106.9),
        (107.65, 106.9),
        (107.05, 106.3),
        (106.65, 106.3),
        (106.42, 106.53),
        (106.42, 106.97),
        (106.7, 107.25),
    )
    draw(
        b,
        D0,
        I2,
        0.125,
        (106.7, 107.25),
        (106.815, 107.365),
        (106.815, 108.775),
        (106.38, 109.21),
        (106.38, 109.85),
        (106.99, 110.46),
        (106.99, 113.99),
        (107.4, 114.4),
    )
    draw(
        b,
        D0,
        B,
        0.125,
        (108.65, 113.15),
        (107.4, 114.4),
        (107.72, 114.72),
        (108.14, 114.72),
    )
    draw(b, D1, F, 0.125, (108.2, 106.0), (108.525, 106.325))
    # One filled and capped barrel serves both R171.2 and U6.2.
    via(b, D1, 111.60, 111.55)
    draw(
        b,
        D1,
        I4,
        0.125,
        (108.525, 106.325),
        (108.60, 106.4),
        (108.60, 108.2),
        (108.8, 108.4),
        (108.8, 109.0),
        (111.35, 111.55),
        (111.60, 111.55),
    )
    via(b, D2, 112.5, 112.45)
    draw(
        b,
        D2,
        F,
        0.125,
        (108.2, 107.6),
        (108.2, 108.325),
        (108.85, 108.975),
        (108.85, 110.375),
        (109.075, 110.6),
        (111.525, 110.6),
        (112.5, 111.575),
        (112.5, 112.45),
    )
    draw(b, D2, B, 0.125, (111.35, 112.35), (112.4, 112.35), (112.5, 112.45))
    via(b, D3, 107.225, 107.8)
    draw(b, D3, F, 0.125, (107.4, 106.8), (107.4, 107.625), (107.225, 107.8))
    via(b, D3, 108.04, 111.25)
    draw(
        b,
        D3,
        I2,
        0.125,
        (107.225, 107.8),
        (107.225, 108.38),
        (107.1, 108.505),
        (107.1, 109.0),
        (107.68, 109.58),
        (107.68, 109.98),
        (108.16, 110.46),
        (108.16, 111.13),
        (108.04, 111.25),
    )
    draw(
        b,
        D3,
        B,
        0.125,
        (107.01, 111.32),
        (108.05, 111.32),
        (108.28, 111.55),
        (108.65, 111.55),
    )
