"""West power paths and associated A3 NTC inner lands."""

from itertools import pairwise
from collections import Counter

import pcbnew as pcb

from build_a3_ntc_rfq import json_bytes
from audit_card_environment import xy
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from shapely import Polygon

RAW = "RAW_2V5"
USB = "USB_MAIN_3V3"
PREFIX = "West supply "
# Original bore and both outer lands stay fixed. Coordinates in native mm.
LANDS = {
    (101.195, 84.19): (USB, 0.400, 0.436, (2, 4, 5)),
    (102.0, 86.55): ("GND", 0.350, 0.386, (2, 4)),
    (102.85, 78.75): ("GND", 0.400, 0.436, (5,)),
    (102.85, 79.4): ("GND", 0.400, 0.436, (4, 5)),
    (105.5, 81.6): ("GND", 0.400, 0.436, (2,)),
    (108.6, 105.6): ("RX_1V1", 0.400, 0.436, (6,)),
    (126.1625, 86.55): ("USB_PWREN_N", 0.350, 0.386, (3,)),
    (105.05, 98.31): ("SENSE_SERDES_2V5", 0.350, 0.386, (1, 3, 6)),
    (124.9005, 106.25): (USB, 0.400, 0.436, (6,)),
    (102.51, 100.4): (USB, 0.400, 0.436, (6,)),
    (111.4, 104.4): ("SERDES_1V1", 0.400, 0.436, (1,)),
    (112.2, 100.4): ("IO_1V8", 0.400, 0.436, (1,)),
    (113.25, 82.6): ("USB_VPHY3V3", 0.400, 0.436, (1, 6)),
    (114.1875, 111.855): ("CORE_GROUP_OK", 0.372, 0.386, (2,)),
    (116.6, 108.1): ("INPUT_OK", 0.350, 0.386, (1,)),
    (113.75, 76.475): ("USB_CC2", 0.350, 0.386, (1,)),
}

# Both west paths connect the same upstream via pair and FB1 feed.
PAIR = ((102.869615, 76.05), (102.65, 76.05), (102.35, 76.35))
WEST = (
    PAIR[-1],
    (102.35, 77.1),
    (102.15, 77.3),
    (102.15, 79.95),
    (100.68, 81.42),
    (100.68, 85.66),
    (101.32, 86.3),
    (101.32, 86.794756),
    (100.85, 87.264756),
)
BRANCH = (WEST[-2], (101.3875, 86.862256), (101.3875, 88.575), (100.8876, 89.0749))
RETURN = (BRANCH[-2], (102.825, 88.575))
FEEDS = (
    *((layer, RAW, 0.28, path) for layer in (4, 5) for path in (PAIR, WEST)),
    (4, RAW, 0.28, BRANCH),
    (4, RAW, 0.28, RETURN),
    (
        2,
        RAW,
        0.25,
        (
            (105.31375, 81.0375),
            (105.01, 81.34125),
            (105.01, 81.82),
            (104.46, 82.37),
            (104.46, 82.54),
            (102.84, 84.16),
            (102.84, 87.39),
            (102.635, 87.595),
            (102.635, 88.385),
            (102.825, 88.575),
        ),
    ),
    (
        2,
        USB,
        0.20,
        (
            (101.51, 83.75),
            (102.28, 84.52),
            (102.28, 85.55),
            (101.565, 86.265),
            (101.565, 89.85),
            (102.455, 90.74),
            (102.455, 95.9),
            (101.58, 96.775),
            (101.58, 99.47),
            (102.51, 100.4),
        ),
    ),
    (2, "INIT_N", 0.10, ((101.3, 78.275), (100.77, 78.805), (100.77, 85.92), (101.225, 86.375))),
    (2, "IO_OK", 0.125, ((108.225, 111.65), (108.667, 111.208), (116.492, 111.208), (116.675, 111.025))),
    (
        2,
        "USB_JTAG_SELECT",
        0.125,
        (
            (108.49, 112.44),
            (112.105, 112.44),
            (112.49, 112.055),
            (113.0325, 112.055),
            (113.6215, 111.466),
            (114.3935, 111.466),
            (114.6025, 111.675),
            (116.15, 111.675),
        ),
    ),
    (3, "USB_TCK_1V8_SRC", 0.125, ((125.824, 86.949), (126.649, 86.949), (127.05, 87.35))),
    (3, "ALL_RAILS_OK", 0.125, ((106.125, 96.4), (104.65, 97.875), (104.65, 98.625), (104.85, 98.825))),
)

# Reinforce open areas using actual zones. Gaps between pours carry a continuous trace.
NORTH = (
    (102.15, 76.10),
    (102.45, 75.80),
    (102.97, 75.80),
    (103.09, 75.92),
    (103.09, 76.19),
    (102.78, 76.50),
    (102.78, 76.96),
    (102.53, 77.21),
    (102.53, 79.92),
    (100.94, 81.51),
    (100.94, 83.65),
    (100.76, 83.83),
    (100.53, 83.83),
    (100.53, 81.02),
    (101.73, 79.82),
    (101.73, 77.33),
    (101.97, 77.09),
    (101.97, 76.28),
)
SOUTH = (
    (100.53, 84.62),
    (100.90, 84.62),
    (100.90, 85.53),
    (101.57, 86.20),
    (101.57, 86.94),
    (101.00, 87.51),
    (100.76, 87.51),
    (100.60, 87.35),
    (100.60, 87.11),
    (101.05, 86.66),
    (101.05, 86.37),
    (100.53, 85.85),
)
# Continue the In4 polygon across the tap to avoid a re-entrant slit.
SOUTH_BRANCH = (
    SOUTH[:4]
    + (
        (101.57, 87.18),
        (101.75, 87.36),
        (101.75, 88.14),
        (101.90, 88.29),
        (102.84, 88.29),
        (103.05, 88.50),
        (103.05, 88.68),
        (102.88, 88.85),
        (101.84, 88.85),
        (101.44, 89.25),
        (100.76, 89.25),
        (100.62, 89.11),
        (100.62, 88.98),
        (101.23, 88.37),
        (101.23, 87.72),
        (101.02, 87.51),
    )
    + SOUTH[6:]
)
RAW_EAST = (
    (102.57, 83.98),
    (104.25, 82.30),
    (104.65, 82.30),
    (104.65, 82.81),
    (103.11, 84.35),
    (103.11, 87.35),
    (102.87, 87.59),
    (102.87, 88.29),
    (103.06, 88.48),
    (103.06, 88.68),
    (102.95, 88.79),
    (102.665, 88.79),
    (102.435, 88.56),
    (102.435, 87.58),
    (102.57, 87.445),
)
USB_HEAD = (
    (101.02, 83.87),
    (101.49, 83.40),
    (101.72, 83.40),
    (102.41, 84.09),
    (102.41, 85.65),
    (101.73, 86.33),
    (101.47, 86.33),
    (101.47, 86.08),
    (102.10, 85.45),
    (102.10, 84.54),
    (101.80, 84.24),
    (101.43, 84.24),
    (101.25, 84.42),
    (101.02, 84.42),
)
USB_BODY = (
    (101.47, 86.90),
    (101.67, 86.70),
    (101.90, 86.70),
    (102.23, 87.03),
    (102.23, 89.82),
    (102.73, 90.32),
    (102.73, 92.68),
    (102.58, 92.83),
    (102.58, 94.55),
    (102.89, 94.86),
    (102.89, 96.24),
    (101.87, 97.26),
    (101.87, 99.31),
    (102.85, 100.29),
    (102.85, 100.56),
    (102.73, 100.68),
    (102.37, 100.68),
    (101.45, 99.76),
    (101.45, 96.58),
    (101.83, 96.20),
    (101.83, 92.95),
    (102.16, 92.62),
    (102.16, 90.86),
    (101.47, 90.17),
)
POURS = (
    (4, RAW, NORTH),
    (4, RAW, SOUTH_BRANCH),
    (5, RAW, NORTH),
    (5, RAW, SOUTH),
    (2, RAW, RAW_EAST),
    (2, USB, USB_HEAD),
    (2, USB, USB_BODY),
)


def in_scope(t):
    if t.Type() != pcb.PCB_TRACE_T:
        return False
    net = t.GetNetname()
    a, b = xy(t.GetStart()), xy(t.GetEnd())
    x1, x2 = sorted((a[0], b[0]))
    y1, y2 = sorted((a[1], b[1]))
    if t.GetLayerName() in ("In4.Cu", "In5.Cu"):
        return net == RAW
    if t.GetLayerName() == "In2.Cu":
        return (
            net == RAW
            and y1 >= 81.0375
            and y2 > 81.0375
            and x2 < 106
            or net == USB
            and x2 < 103
            or net == "IO_OK"
            and x1 >= 108.225
            and x2 <= 116.675
            and y1 >= 111.025
            and y2 <= 111.65
            or net == "USB_JTAG_SELECT"
            and x1 >= 108.49
            and x2 <= 116.15
            and y1 >= 111.45
            and y2 <= 112.44
            or net == "INIT_N"
            and y1 >= 78.275
            and y2 <= 86.375
        )
    if t.GetLayerName() == "In3.Cu":
        return (
            net == "USB_TCK_1V8_SRC"
            and x1 >= 125.8
            and y1 >= 86.925
            and y2 <= 87.35
            or net == "ALL_RAILS_OK"
            and x1 > 104.5
            and x2 <= 106.125
            and y1 >= 96.4
            and y2 <= 98.825
        )
    return False


def stage(work, source):
    path, project, settings, board = load_source(work, source)
    all_layers = list(board.GetEnabledLayers().CuStack())
    pads, controlled = pad_keys(board), high_speed(board)
    old = [t for t in board.GetTracks() if in_scope(t)]
    counts = Counter((t.GetLayerName(), t.GetNetname()) for t in old)
    assert counts == {
        ("In2.Cu", USB): 47,
        ("In4.Cu", RAW): 46,
        ("In5.Cu", RAW): 26,
        ("In2.Cu", RAW): 22,
        ("In2.Cu", "USB_JTAG_SELECT"): 8,
        ("In3.Cu", "ALL_RAILS_OK"): 4,
        ("In2.Cu", "INIT_N"): 3,
        ("In2.Cu", "IO_OK"): 3,
        ("In3.Cu", "USB_TCK_1V8_SRC"): 2,
    }
    for t in old:
        board.Delete(t)
    (prior,) = [z for z in board.Zones() if z.GetZoneName() == "USB_MAIN_3V3 In2.Cu widened trunk"]
    board.Delete(prior)
    retained = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    vias = {xy(t.GetPosition()): t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)}
    report = []
    for center, (net, before, after, numbered) in LANDS.items():
        v = vias[center]
        assert v.GetNetname() == net
        edits = {}
        sizes = {k: v.GetWidth(k) for k in all_layers}
        for number in numbered:
            layer = board.GetLayerID(f"In{number}.Cu")
            assert pcb.ToMM(sizes[layer]) == before
            sizes[layer] = pcb.FromMM(after)
            edits[board.GetLayerName(layer)] = [before, after]
        v.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for k, width in sizes.items():
            v.SetWidth(k, width)
        report.append({"xy_mm": center, "net": net, "layers": edits})
    # Both stuffing options have a common bare board and identical new item IDs.
    pcb.KIID.SeedGenerator(6234826)
    for n, net, width, points in FEEDS:
        octilinear(points)
        for a, b in pairwise(points):
            t = pcb.PCB_TRACK(board)
            t.SetLayer(board.GetLayerID(f"In{n}.Cu"))
            t.SetNet(board.FindNet(net))
            t.SetStart(coordinates(a))
            t.SetEnd(coordinates(b))
            t.SetWidth(pcb.FromMM(width))
            t.SetLocked(True)
            board.Add(t)
            assert in_scope(t), (n, net, a, b)
    for i, (n, net, points) in enumerate(POURS):
        octilinear((*points, points[0]))
        assert Polygon(points).is_valid
        z = pcb.ZONE(board)
        z.SetLayer(board.GetLayerID(f"In{n}.Cu"))
        z.SetNet(board.FindNet(net))
        z.SetZoneName(f"{PREFIX}{net} {i + 1}")
        z.SetLocalClearance(pcb.FromMM(0.155))
        z.SetMinThickness(pcb.FromMM(0.2))
        z.SetAssignedPriority(3 if net == USB else 2)
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        board.Add(z)
    for center, (net, before, after, numbered) in LANDS.items():
        for n in numbered:
            if n not in (1, 6):
                continue
            x, y = center
            z = pcb.ZONE(board)
            z.SetLayer(board.GetLayerID(f"In{n}.Cu"))
            z.SetNet(board.FindNet("GND"))
            z.SetZoneName(f"GND antipad In{n} {x:g} {y:g}")
            z.SetLocalClearance(pcb.FromMM(0.18))
            z.SetMinThickness(pcb.FromMM(0.15))
            z.SetAssignedPriority(1)
            z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
            outline = z.Outline()
            outline.NewOutline()
            for dx, dy in (
                (-0.55, -0.23),
                (-0.23, -0.55),
                (0.23, -0.55),
                (0.55, -0.23),
                (0.55, 0.23),
                (0.23, 0.55),
                (-0.23, 0.55),
                (-0.55, 0.23),
            ):
                outline.Append(pcb.FromMM(x + dx), pcb.FromMM(y + dy))
            board.Add(z)
    fill_zones_guarded(board)
    assert pads == pad_keys(board) and controlled == high_speed(board)
    assert retained == {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks() if not in_scope(t)}
    pcb.SaveBoard(str(path), board)
    project.write_bytes(settings)
    (work / "edits.json").write_bytes(json_bytes({"changes": report}))
    return path
