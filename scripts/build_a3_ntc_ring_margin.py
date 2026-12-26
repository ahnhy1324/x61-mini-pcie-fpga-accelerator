"""Rebuild the A3 NTC via margins from the octilinear RFQ at bf2a097."""

import itertools
import json
import math
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_returns as routed
import build_a3_ntc_signal_drills as drills
import clean_a3_ntc_overlaps as clean
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from audit_card_environment import polyset, xy
from build_a3_ntc_inner_width import extract
from build_a3_ntc_outer_width import clearances
from build_a3_ntc_vin import throat
from check_a3_ntc_west_dc import solve_sheet
from route_card_a3 import fill_zones_guarded
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from shapely import Polygon, union_all
from shapely.affinity import scale

# KiCad board mm. Stack index 0 is F.Cu, 7 is B.Cu. Only change listed diameters.
EXPAND = {
    (100.75, 86.45): {4: 0.38, 5: 0.38},
    (100.75, 92.5): {5: 0.38},
    (100.760896, 97.281146): {3: 0.43},
    (100.770389, 104.935672): {0: 0.428},
    (101.54, 81.699999): {4: 0.43, 5: 0.43},
    (101.83528, 84.864702): {2: 0.43},
    (101.920389, 100.685672): {4: 0.43, 6: 0.43},
    (102.025, 97.7): {1: 0.38, 3: 0.38},
    (102.3, 98.525): {3: 0.43},
    (102.35, 99.3): {1: 0.43, 6: 0.43},
    (102.5, 97.4): {1: 0.43, 2: 0.43},
    (103, 89.4): {0: 0.38, 1: 0.38, 2: 0.38, 3: 0.38, 4: 0.38, 5: 0.38, 6: 0.38, 7: 0.38},
    (103.2, 88.1): {2: 0.38},
    (103.32961, 97.304327): {5: 0.43},
    (103.35, 115.85): {0: 0.38, 1: 0.38, 2: 0.38, 3: 0.38, 4: 0.38, 5: 0.38, 6: 0.38, 7: 0.38},
    (103.375, 90.7): {3: 0.38},
    (103.882683, 111.061379): {6: 0.43},
    (104.15, 108.2): {6: 0.43},
    (104.225, 102.7): {0: 0.38, 1: 0.38, 2: 0.38, 3: 0.38, 4: 0.38, 5: 0.38, 6: 0.38, 7: 0.38},
    (105.060896, 82.618853): {1: 0.43},
    (105.706072, 78.834628): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (106.084314, 106.155685): {3: 0.43, 6: 0.43},
    (106.4, 116): {5: 0.43},
    (106.5, 97.7): {1: 0.43, 6: 0.43},
    (106.6, 115.3675): {1: 0.43, 6: 0.43},
    (106.9, 94.35): {6: 0.43},
    (108.125, 91): {5: 0.43},
    (108.48, 72.875): {5: 0.43},
    (108.95461, 89.354327): {5: 0.43},
    (108.967893, 79.792893): {3: 0.43},
    (109.225, 108.8): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (110.19, 103.2): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (110.31, 85.05): {5: 0.43},
    (110.385896, 83.993853): {5: 0.43},
    (111.125, 84.8): {5: 0.43},
    (111.35, 79.8): {3: 0.43},
    (111.5313, 83.2107): {1: 0.43, 5: 0.43, 6: 0.43},
    (112.26, 77.92): {6: 0.43},
    (112.35, 103.45): {1: 0.43, 5: 0.43, 6: 0.43},
    (112.775, 108.75): {6: 0.43},
    (112.825, 107.695): {2: 0.43},
    (113.8, 79.61): {2: 0.43, 5: 0.43},
    (114.07, 108.66): {0: 0.38, 1: 0.38, 2: 0.38, 3: 0.38, 4: 0.38, 5: 0.38, 6: 0.38, 7: 0.38},
    (114.65, 105.25): {4: 0.43, 7: 0.43},
    (115.5, 102.7): {7: 0.43},
    (115.75, 79.325): {5: 0.43, 6: 0.43},
    (115.8075, 96.045): {2: 0.43},
    (116.35, 79.225): {3: 0.43, 5: 0.43, 6: 0.43},
    (117, 96.4): {2: 0.43},
    (117.1, 107.375): {1: 0.43},
    (117.15, 110.6): {1: 0.38, 6: 0.38},
    (117.6, 117.6): {5: 0.43},
    (117.8, 114): {1: 0.38},
    (119.1, 90.875): {2: 0.38},
    (119.4, 77.65): {5: 0.43},
    (119.548396, 91.693853): {3: 0.43},
    (119.598477, 79.486522): {3: 0.43},
    (119.8, 106.4): {0: 0.43, 1: 0.43},
    (119.971177, 85.267635): {4: 0.43},
    (120.3625, 115.28): {0: 0.43},
    (121.4, 104.8): {1: 0.43},
    (121.92961, 90.935672): {3: 0.43},
    (122.025, 81.9): {1: 0.43},
    (122.075, 90.4): {7: 0.38},
    (123.575, 91.4): {5: 0.38},
    (124.8, 85.274999): {7: 0.43},
    (124.85, 104.2): {6: 0.43},
    (124.99, 83.73): {2: 0.43},
    (125.61537, 84.318927): {7: 0.428},
    (126.58, 112.45): {5: 0.43},
    (126.589999, 107.5): {6: 0.43},
    (126.8, 117.6): {4: 0.43},
    (126.9, 100.79): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (127.34, 103.74): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (127.39, 91.25): {4: 0.43},
    (127.457889, 86.804327): {7: 0.428},
    (105.325, 112.2): {5: 0.38},
    (105.85, 113.68): {5: 0.38, 7: 0.38},
    (106.925, 91.2): {0: 0.38, 3: 0.38},
    (107.513853, 108.789103): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (108.2, 98.8): {0: 0.43},
    (108.45, 101.3): {5: 0.43},
    (111.375, 85.3): {0: 0.38},
    (111.81, 92.8): {0: 0.43},
    (112.2, 105.2): {0: 0.43, 4: 0.43, 5: 0.43},
    (113.4875, 110.48): {3: 0.43, 4: 0.43},
    (114.6, 101.25): {0: 0.43},
    (115.75, 82.65): {4: 0.43, 6: 0.43},
    (118.5, 101.45): {2: 0.43},
    (118.6, 102.78): {1: 0.43, 5: 0.43},
    (119.8, 100): {1: 0.43},
    (119.81, 96.8): {2: 0.43},
    (124.45, 102.005): {0: 0.38, 1: 0.38, 4: 0.38, 6: 0.38},
    (113, 100.4): {1: 0.43, 2: 0.43},
    (113, 102): {0: 0.43, 1: 0.43, 2: 0.43},
    (113.8, 102): {1: 0.43, 2: 0.43},
    (113.82, 102.8): {1: 0.43, 5: 0.43},
    (114.1, 103.9): {1: 0.43, 5: 0.43},
    (127.85, 113.15): {0: 0.43, 2: 0.43, 3: 0.43},
    (102.1, 106.05): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (104.65, 111.7875): {2: 0.43, 5: 0.43},
    (123.101, 99.232): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (124, 81.875): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
}
# Locate original paths by endpoints, then apply MOVES to the new endpoints.
TRACES = [
    [
        "In3",
        "/configuration/SPI_IO1",
        0.1016,
        [(107.4, 107.35), (107.94, 107.89), (107.94, 109.16), (107.9, 109.2)],
    ],
    ["In5", "AUX_2V5", 0.22, [(107.8, 102.4), (108.025, 102.4), (110.68, 99.745), (110.68, 97.12)]],
    ["F", "VIN_PROTECTED", 0.127, [(110.31, 85.05), (110.577, 85.05), (112.027, 86.5), (112.26, 86.5)]],
    ["F", "GND", 0.3, [(112.2, 93.2), (112.6, 92.8)]],
    ["In4", "SERDES_1V1", 1, [(114.686, 80.76429), (114.686, 82.9138), (116.1, 84.3278)]],
    ["In2", "AUX_2V5", 0.3, [(117.807999, 101.646181), (118.354545, 102.192727)]],
    ["In2", "AUX_2V5", 0.6, [(118.354545, 102.192727), (118.354545, 102.534545), (118.6, 102.78)]],
    ["In5", "JTAG_TDI", 0.125, [(115, 104.76), (117.22, 104.76), (120.1, 101.88), (120.1, 101.25)]],
    ["In2", "IO_1V8", 0.3, [(119.305, 97.295), (119.305, 94.205), (119.71, 93.8)]],
    [
        "In3",
        "/configuration/SPI_IO0",
        0.1016,
        [(112.5, 110.075), (113.308, 110.883), (113.767, 110.883), (114.15, 110.5)],
    ],
    [
        "In4",
        "SENSE_SERDES_2V5",
        0.125,
        [
            (112.066, 109.588),
            (113.08, 110.602),
            (113.08, 110.67),
            (113.32, 110.91),
            (113.68, 110.91),
            (114.07, 110.52),
            (114.07, 108.66),
        ],
    ],
    [
        "In1",
        "SENSE_SERDES_1V1",
        0.125,
        [(116.751, 100.826), (117.993, 99.584), (122.33, 99.584), (122.695, 99.219), (123.101, 99.232)],
    ],
    [
        "In4",
        "USB_FT3V3",
        0.18,
        [(122.562086, 98.062086), (124.88, 100.38), (124.88, 104.17), (124.85, 104.2)],
    ],
    [
        "F",
        "CFG1",
        0.1016,
        [
            (122.4, 98.4),
            (122.804, 98.4),
            (124.45, 100.046),
            (124.45, 101.46),
            (123.95, 101.96),
            (123.95, 105.2),
        ],
    ],
    [
        "F",
        "USB_MAIN_FAULT_N",
        0.127,
        [(106.76, 88), (107.269, 88.509), (107.269, 90.99), (107.43, 91.151), (107.43, 91.57)],
    ],
    [
        "In3",
        "/debug/LED_PG_K",
        0.125,
        [(105.29, 89.4), (106.525, 90.635), (106.525, 91.425), (106.775, 91.675)],
    ],
    ["B", "SPI_IO3", 0.127, [(104.575, 114.225), (104.715, 114.085), (106.04, 114.085), (106.525, 113.6)]],
    [
        "In5",
        "USB_JTAG_OE_N",
        0.125,
        [
            (105.15, 113.8),
            (105.43, 114.08),
            (106.35, 114.08),
            (106.465, 113.965),
            (107.55, 113.965),
            (107.625, 114.04),
            (111.49, 114.04),
        ],
    ],
    [
        "In5",
        "SPI_IO3",
        0.1016,
        [
            (104.9, 110.875),
            (104.9, 111.423),
            (105.051, 111.574),
            (105.051, 111.947),
            (104.798, 112.2),
            (102.725, 112.2),
        ],
    ],
    ["In2", "AUX_2V5", 0.8, [(118.224999, 96.775), (118.474999, 96.525)]],
    ["In5", "JTAG_TMS", 0.1016, [(110.6, 105.225), (111.6, 105.225), (112.025, 104.8), (112.745, 104.8)]],
    [
        "In4",
        "SERDES_1V1",
        0.4,
        [(111.4, 104.4), (112.189, 104.4), (114.3416, 106.5526), (114.8292, 106.5526)],
    ],
    ["F", "KELVIN_AUX_2V5", 0.125, [(107.05, 99.01), (107.25, 99.21), (108.37, 99.21), (108.6, 99.44)]],
    ["F", "KELVIN_AUX_2V5", 0.125, [(114.76, 100.8), (115.01, 101.05), (115.01, 101.39), (115.22, 101.6)]],
    ["In2", "SERDES_1V1", 0.1016, [(113.4, 100.2), (113.4, 102.375)]],
    ["F", "INPUT_FAULT_N", 0.127, [(127.95, 111.4), (127.425, 111.925), (127.425, 113.935), (127.59, 114.1)]],
    ["In2", "USB_JTAG_OE_N", 0.1016, [(128.222, 110.672), (128.25, 110.7), (128.25, 115.45)]],
    [
        "In3",
        "SLOT_3V3",
        0.7,
        [(126.81, 110.9), (127.282, 111.372), (127.282, 112.742), (126.81, 113.214), (126.81, 114.415)],
    ],
    [
        "In5",
        "SERDES_1V1",
        0.15,
        [(113.482, 103.97), (113.675, 103.777), (113.675, 103.549999), (115.295238, 101.929761)],
    ],
    [
        "F",
        "AUX_GROUP_OK",
        0.1016,
        [(123.04, 95.24), (123.04, 98.312), (125.725, 100.997), (125.725, 104.125)],
    ],
    ["In3", "RAW_2V5", 0.18, [(102.1, 106.05), (102.45, 105.675), (102.45, 102.999999)]],
    ["In3", "USB_AUX3V3", 0.18, [(124, 81.875), (123.974, 82.024), (124.4, 82.45)]],
    ["B", "SENSE_SERDES_1V1", 0.125, [(123.15, 99), (123.15, 99.169), (123.101, 99.232)]],
    ["F", "RAW_2V5", 0.3, [(101.65, 105.85), (101.875, 105.85), (102.1, 106.05)]],
    ["B", "USB_FT3V3", 0.127, [(101.525, 105.2), (101.525, 106.095), (101.905, 106.475), (102.325, 106.475)]],
    ["In4", "DONE", 0.1016, [(101.525, 102.875), (101.525, 106.07), (101.905, 106.45), (102.225, 106.45)]],
]


def ll(t):
    return t.GetLayerName()


def seg(t):
    return t.Type() == pcb.PCB_TRACE_T


def window(board, ly, name, bounds, clearance=0.18, minimum=0.15, priority=3):
    lrs = list(board.GetEnabledLayers().CuStack())
    x, y, u, v = bounds
    z = pcb.ZONE(board)
    z.SetLayer(lrs[ly])
    z.SetNet(board.FindNet("GND"))
    z.SetZoneName("GND In" + str(ly) + " " + name)
    z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetLocalClearance(pcb.FromMM(clearance))
    z.SetMinThickness(pcb.FromMM(minimum))
    z.SetAssignedPriority(priority)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    ring = z.Outline()
    ring.NewOutline()
    for a, d in [(x, y), (x, v), (u, v), (u, y)]:
        ring.Append(pcb.FromMM(a), pcb.FromMM(d))
    board.Add(z)


def relief(board):
    for i, n, bounds in [
        (6, "PLL", (115.05, 81.92, 116.5, 83.26)),
        (6, "SerDes", (123.52, 101.25, 125.16, 102.7)),
        (1, "northwest power", (104.4, 82, 105.7, 83.2)),
        (1, "northeast control", (121.35, 81.3, 122.7, 82.5)),
        (1, "west", (101.35, 96.8, 103.15, 100)),
        (1, "BGA sense", (107.55, 98.0, 125.25, 105.3)),
        (1, "clock", (116.5, 109.95, 117.85, 111.3)),
        (1, "host TX", (117.2, 113.4, 118.4, 114.6)),
        (6, "clock", (111.5, 77.25, 113.05, 78.55)),
        (6, "USB input", (115, 78.55, 117.1, 80.1)),
        (6, "west", (101.52, 96.85, 105, 101.05)),
        (6, "west feed", (105.38, 105.48, 106.85, 106.85)),
        (6, "reset", (103.24, 110.42, 104.62, 111.8)),
        (6, "host TX", (112.08, 107.98, 114.85, 109.55)),
        (6, "SerDes sense", (116.48, 109.85, 121.5, 111.75)),
        (6, "east", (124.2, 103.51, 125.6, 104.96)),
        (6, "priority", (125.9, 106.86, 127.28, 108.25)),
    ]:
        window(board, i, n, bounds, 0.18, priority=3)
    window(board, 1, "SerDes input", (123.52, 101.3, 125.16, 102.8), 0.16, priority=4)


MOVES = {
    (102.1, 106.05): (102.075, 106.05),
    (104.65, 111.7875): (104.65, 111.77),
    (123.101, 99.232): (123.1, 99.219),
    (124, 81.875): (123.974, 81.875),
}


def move(board, moves=MOVES):
    for t in board.GetTracks():
        if seg(t):
            continue
        k = xy(t.GetPosition())
        if k in moves:
            t.SetPosition(coordinates(moves[k]))
    for t in board.GetTracks():
        if not seg(t):
            continue
        for old, new in moves.items():
            if xy(t.GetStart()) == old:
                t.SetStart(coordinates(new))
            if xy(t.GetEnd()) == old:
                t.SetEnd(coordinates(new))


def revise(b, picks, fixes, moves=MOVES):
    lrs = list(b.GetEnabledLayers().CuStack())
    groups = defaultdict(list)
    for t in b.GetTracks():
        if seg(t):
            groups[ll(t)[:-3], t.GetNetname()].append(t)
    drops = []
    for n, net, w, points in fixes:
        drops.extend(extract(groups[n, net], [points[0], points[-1]]))
    assert len({t.m_Uuid.AsString() for t in drops}) == len(drops)
    for t in drops:
        b.Delete(t)
    for n, net, w, points in fixes:
        points = [moves.get(pt, pt) for pt in points]
        octilinear(points)
        for a, d in itertools.pairwise(points):
            t = pcb.PCB_TRACK(b)
            t.SetStart(coordinates(a))
            t.SetEnd(coordinates(d))
            t.SetLayer(b.GetLayerID(n + ".Cu"))
            t.SetWidth(pcb.FromMM(w))
            t.SetLocked(True)
            t.SetNet(b.FindNet(net))
            b.Add(t)
    for v in b.GetTracks():
        if seg(v):
            continue
        at = xy(v.GetPosition())
        if at not in picks:
            continue
        widths = [v.GetWidth(l) for l in lrs]
        for i, w in picks[at].items():
            assert pcb.FromMM(w) > widths[i], (at, i, w, widths)
            widths[i] = pcb.FromMM(w)
        v.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for l, w in zip(lrs, widths):
            v.SetWidth(l, w)


def stage(test, source):
    path, pro, conf, brd = load_source(test, source)
    pcb.KIID.SeedGenerator(2162202)
    revise(brd, EXPAND, TRACES)
    move(brd)
    # Omit superseded same-net windows and one empty inherited shape.
    for z in list(brd.Zones()):
        if z.GetZoneName() in {
            "GND antipad In1 112.2 100.4",
            "GND In1 Kelvin crossings east",
            "GND antipad In1 111.4 104.4",
            "GND antipad In6 102.51 100.4",
            "CORE_1V1 In2.Cu shaped feed 1.2",
        }:
            brd.Delete(z)
    relief(brd)
    fill_zones_guarded(brd)
    pcb.SaveBoard(str(path), brd)
    pro.write_bytes(conf)
    return path


def changes(before, board, *, moves=MOVES, expand=EXPAND, reduce_drill=()):
    old, direct = rfq.via_bores_in_lands(before)
    new, over = rfq.via_bores_in_lands(board)
    assert len(old) == len(new) == 657 and len(over) == 172
    assert {moves.get(k, k): v for k, v in direct.items()} == over
    result = []
    for pt, v in old.items():
        dest = moves.get(pt, pt)
        u = new[dest]
        assert u.m_Uuid.AsString() == v.m_Uuid.AsString() and u.GetNetname() == v.GetNetname()
        if pt in reduce_drill:
            assert (v.GetDrillValue(), u.GetDrillValue()) == (200000, 150000)
        else:
            assert u.GetDrillValue() == v.GetDrillValue()
        edits = {}
        for i, l in enumerate(board.GetEnabledLayers().CuStack()):
            a, d = [pcb.ToMM(t.GetWidth(l)) for t in (v, u)]
            assert expand.get(pt, {}).get(i, a) == d
            if a != d:
                edits[board.GetLayerName(l)] = [a, d]
        if edits:
            result.append({"xy_mm": pt, "new_xy_mm": dest, "net": u.GetNetname(), "layers": edits})
    assert len(result) == len(expand) and sum(len(r["layers"]) for r in result) == sum(
        map(len, expand.values())
    )
    return sorted(result, key=lambda r: r["xy_mm"])


def check_drill(original, fresh, table, *, moves=MOVES, reduce_drill=()):
    a, b = map(rfq.drill_positions, (original, fresh))
    if a == b:
        return 0
    old = {(float(r["CAD x mm"]), float(r["CAD y mm"])): r for r in table}
    removed, added = Counter(), Counter()
    for pt in set(moves).union(reduce_drill):
        r = old[pt]
        new = moves.get(pt, (float(r["CAM x mm"]), -float(r["CAM y mm"])))
        d = float(r["design d mm"])
        removed[(float(r["CAM x mm"]), -float(r["CAM y mm"])), d] += 1
        added[tuple(round(v, 3) for v in new), 0.15 if pt in reduce_drill else d] += 1
    assert Counter(key[1:] for key in (a - b).elements()) == removed
    assert Counter(key[1:] for key in (b - a).elements()) == added
    return removed.total()


def update_mask(files, board, old, moves=MOVES):
    vs, direct = rfq.via_bores_in_lands(board)
    table = rfq.records(files[rfq.ALL_VIAS])
    for row in table:
        pt = float(row["CAD x mm"]), float(row["CAD y mm"])
        if pt in moves:
            x, y = moves[pt]
            row.update({"CAD x mm": x, "CAD y mm": y, "CAM x mm": x, "CAM y mm": -y})
        row["design d mm"] = str(pcb.ToMM(vs[moves.get(pt, pt)].GetDrillValue()))
    evidence, added = drills.proximity(files, table, direct)
    assert len(vs) == len(evidence) == 657 and len(added) == 18
    jobs = rfq.records(old[drills.FILL])
    assert len(jobs) == 190
    for row in jobs:
        pt = float(row["CAD X mm"]), float(row["CAD Y mm"])
        if pt in moves:
            x, y = moves[pt]
            row.update({"CAD X mm": x, "CAD Y mm": y, "CAM X mm": x, "CAM Y mm": -y})
        dest = moves.get(pt, pt)
        assert set((row["SMT lands"] or row["nearby openings"]).split(" / ")) == (
            direct.get(dest) or added[dest]
        )
        row["Cu OD mm"] = pcb.ToMM(vs[dest].GetWidth(pcb.F_Cu))
    files[drills.FILL] = files["CAM-Review/A3-NTC-via-in-pad.csv"] = rfq.csv_bytes(list(jobs[0]), jobs)
    files["Checks/A3-NTC-mask-gap.csv"] = rfq.csv_bytes(list(evidence[0]), evidence)
    gaps = [min(r["F mask gap um"], r["B mask gap um"]) for r in evidence if r["basis"] == "tent"]
    assert min(gaps) > 76.2 and len(gaps) == 467
    return {
        "type_vii_sites": len(jobs),
        "direct_overlap": len(direct),
        "preventive_mask_fill": len(added),
        "nominal_mask_allowance_um": 76.2,
        "remaining_tented": len(gaps),
        "minimum_nominal_tented_to_mask_um": min(gaps),
    }


def electrical(cli, work, path, files, board, before, moves=MOVES):
    ipc = work / "board.ipc"
    subprocess.run([cli, "pcb", "export", "ipcd356", "-o", ipc, path], check=True)
    logical = rfq.repair(path, ipc.read_bytes())
    test = rfq.bare_board_test({**files, "CAM/A3-60R.ipc": logical})
    key = "Checks/A3-NTC-bare-board-test.json"
    expected = json.loads(files[key])
    name = "tented via centers coincident with a pad opening"
    assert expected["mask_crosscheck"][name] in (52, 53)
    expected["mask_crosscheck"][name] = 52
    assert json.loads(test["Checks/A3-bare-board-test.json"]) == expected
    files[key] = test["Checks/A3-bare-board-test.json"]
    assert files["Checks/A3-NTC-bare-board-probe-lands.csv"] == test["Checks/A3-bare-board-probe-lands.csv"]
    files["CAM-Review/A3-NTC-bare-board-access.svg"] = test["Drawings/A3-bare-board-access.svg"]

    def dm(mm):
        return (round(mm * 1e6) + 1270) // 2540

    def mask_vias(data, brd):
        # KiCad exports the smaller outer diameter. Verify it before comparing net names and flags.
        vs = rfq.via_bores_in_lands(brd)[0]
        sites = {(dm(x), dm(y)): (pt, v) for pt, v in vs.items() for x, y in [pt]}
        normalized = Counter()
        for line in data.splitlines():
            if line[20:23] == b"VIA":
                pt, v = sites.pop((int(line[42:49]), -int(line[50:57])))
                assert int(line[58:62]) == dm(pcb.ToMM(min(v.GetWidth(pcb.F_Cu), v.GetWidth(pcb.B_Cu))))
                assert int(line[33:37]) == dm(pcb.ToMM(v.GetDrillValue()))
                line = (line[:33], line[37:42], line[62:], moves.get(pt, pt) if brd is before else pt)
            normalized[line] += 1
        assert not sites
        return normalized

    for key, data in [
        ("Checks/A3-NTC-KiCad-logical.ipc", logical),
        ("CAM/A3-NTC.ipc", test["CAM/A3-60R.ipc"]),
    ]:
        assert mask_vias(files[key], before) == mask_vias(data, board)
        files[key] = data
    files["CAM-Review/A3-NTC.ipc"] = files["CAM/A3-NTC.ipc"]


def compare(prior, files, before, board, edits, moves=MOVES):
    from package_a3_ntc_via_lands import verify_via_flashes

    result = verify_via_flashes(board, files, prior, edits, moves=moves)
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        k = "CAM/x61_accel-" + name.replace(".", "_") + ".gbr"
        old, _f1, a = clean.lines_and_regions(prior[k], before, name)
        new, _f2, b = clean.lines_and_regions(files[k], board, name)

        assert min(w for _, w, _ in new) >= 101600
        if name.startswith("In"):
            result[name]["region_change_mm2"] = a.symmetric_difference(b).area
            saved = union_all(
                [
                    polyset(z.GetFilledPolysList(layer))
                    for z in board.Zones()
                    if z.IsOnLayer(layer) and not z.GetIsRuleArea()
                ]
            )
            delta = saved.symmetric_difference(scale(b, yfact=-1, origin=(0, 0))).area
            assert delta < 1e-6, (name, delta)
            result[name]["saved_fill_vs_plot_mm2"] = delta
        else:
            assert old != new
            result[name]["region_change_mm2"] = a.symmetric_difference(b).area

        def widths(threshold, new=new):
            lines = [v for _, w, v in new.elements() if w < threshold]
            return {"segments": len(lines), "mm": round(sum(math.dist(*v) / 1e6 for v in lines), 6)}

        result[name].update(
            strokes=[old.total(), new.total()],
            minimum_width_mm=min(w for _, w, _ in new) / 1e6,
            below_4_mil=widths(101600),
            below_5_mil=widths(127000),
        )
    return result


def native(
    cli,
    source,
    work,
    *,
    stage_board=stage,
    moves=MOVES,
    expand=EXPAND,
    reduce_drill=(),
    report_name="ring-margin",
    prerequisite="returns",
    starting_small=246,
    changed_layers=("F", "B", "In1", "In2", "In3", "In4", "In5", "In6"),
):
    key = f"Checks/A3-NTC-{report_name}.json"
    nsmall = starting_small + len(reduce_drill)
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert f"Checks/A3-NTC-{prerequisite}.json" in files and key not in files
    previous = work / "previous.kicad_pcb"
    previous.write_bytes(files[rfq.PCB])
    path = rfq.audit_variant(cli, source, work / "base", files, stage_board=stage_board)
    small = work / "small-lot-source.zip"
    small.write_bytes(
        rfq.zip_bytes(
            {k.removeprefix("Small-Lot/"): v for k, v in files.items() if k.startswith("Small-Lot/Hardware/")}
        )
    )
    rfq.audit_variant(cli, small, work / "small-lot", files, stage_board=stage_board, small_lot=True)
    old = {k: v for k, v in files.items() if k.startswith("CAM/")}
    changed = set()
    rounding = {}
    for name, data in old.items():
        if not name.endswith((".gbr", ".drl")):
            continue
        suffix = Path(name).name
        a, b = [(work / variant / "cam" / suffix).read_bytes() for variant in ("base", "small-lot")]
        if name.endswith(".drl"):
            assert rfq.drill_positions(a) == rfq.drill_positions(b)
            assert check_drill(
                data, a, rfq.records(files[rfq.ALL_VIAS]), moves=moves, reduce_drill=reduce_drill
            ) == (len(set(moves).union(reduce_drill)) if suffix.endswith("-PTH.drl") else 0)
            continue
        if not rfq.identical_plot(a, b):
            # KiCad may round a refilled polygon vertex by 1 nm. Check all lines,
            # pad flashes and filled copper independently on each electrical net.
            assert suffix.endswith("_Cu.gbr")

            def geometry(data):
                shapes = defaultdict(list)
                strokes = Counter()
                for item in rfq.GerberFile.from_string(data.decode("ascii")).objects:
                    if isinstance(item, rfq.Region):
                        assert item.polarity_dark and not any(item.arc_centers)
                        shapes[item.attrs[".N"][0]].append(Polygon(item.outline).buffer(0))
                    else:
                        strokes[repr(item.converted(rfq.MM))] += 1
                return strokes, {k: union_all(v) for k, v in shapes.items()}

            (x, u), (y, v) = geometry(a), geometry(b)
            assert x == y and u.keys() == v.keys()
            rounding[suffix] = {}
            for k, p in u.items():
                area = p.symmetric_difference(v[k]).area
                dist = p.boundary.hausdorff_distance(v[k].boundary)
                assert area < 1e-6 and dist <= 0.000002, (suffix, k, area, dist)
                rounding[suffix][k] = [area, dist]
        prior = files["Checks/Raw-" + suffix.removeprefix("x61_accel-")] if "_Paste" in name else data
        if not rfq.identical_plot(a, prior):
            changed.add(suffix)
    assert changed == {
        f"x61_accel-{n}_Cu.gbr" for n in changed_layers
    }, changed

    board, before = [pcb.LoadBoard(str(p)) for p in (path, previous)]
    angles = [{r["id"] for r in rfq.off_angle_tracks(b, 0.002)} for b in (before, board)]
    assert not angles[1] and not angles[0] and not list(rfq.sharp_track_joins(board))
    edits = changes(before, board, moves=moves, expand=expand, reduce_drill=reduce_drill)
    assert not list(clean.runs(board))
    mask = update_mask(files, board, old, moves)
    rfq.refresh_cam(files, old, work / "base/cam")
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": edits,
        "via_moves_mm": sorted(moves.items()),
        "overlapping_pairs": 0,
        "zero_length_tracks": 0,
        "variants_checked": ["base", "small-lot"],
        "ERC": 0,
        "DRC": 0,
        "unconnected": 0,
        "parity": 0,
        "schematic_sheets": 18,
        "CPL_unchanged": 286,
        "off_angle_segment_counts": list(map(len, angles)),
        "sharp_joins": 0,
        "changed_plots": sorted(changed),
        "refill_rounding_mm2_mm": rounding,
        "gerber": compare(old, coppers, before, board, {"changes": edits}, moves),
        "mask": mask,
    }
    electrical(cli, work, path, files, board, before, moves)
    chosen = {}
    if reduce_drill:
        for row in rfq.records(files[rfq.ALL_VIAS]):
            pt = float(row["CAD x mm"]), float(row["CAD y mm"])
            if pt in reduce_drill:
                assert row["Type VII"] == "False" and row["design d mm"] == "0.2"
                chosen[row["via"]] = pt
        assert len(chosen) == len(reduce_drill)
        files["Checks/A3-NTC-initial-drill-changes.csv"] = files["Checks/A3-NTC-drill-changes.csv"]
    drills.recalculate(
        work, path, board, files, result, chosen, land_edits=edits, moves=moves, small_count=nsmall
    )
    prior, revised = result["ring_screen"]
    assert result["original_fills_still_below"] == 0
    assert len(result.setdefault("improved_rings_um", [])) == len(expand)
    assert prior["via_annular_ring"][0]["count"] - revised["via_annular_ring"][0]["count"] == len(
        expand
    ) + len(chosen)
    print("Hole screen", revised, flush=True)
    files[key] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def validate(cli, work, step_python, source, *, report_name="ring-margin", changed_drills=0):
    key = f"Checks/A3-NTC-{report_name}.json"

    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    report = json.loads(files[key])
    report.update(drills.refill_check(cli, work, path, files))
    files[drills.STEP], report["step"] = drills.export_models(
        cli, work, step_python, source, changed_drills=changed_drills
    )
    files[key] = rfq.json_bytes(report)
    (work / "checked.zip").write_bytes(rfq.zip_bytes(files))
    print("Refill, STEP verified")


def rails(board):
    def pins(net):
        return sorted(
            ("U1", p.GetNumber())
            for p in board.GetPads()
            if p.GetNetname() == net and p.GetParentFootprint().GetReference() == "U1"
        )

    core = pins("CORE_1V1")
    io = pins("IO_1V8")
    assert len(core) == 20 and len(io) == 18
    return {
        "CORE_1V1": (
            [("L2", "2")],
            [*core, ("FB3", "1"), ("FB4", "1"), ("FB5", "1")],
            [0.5 / 20] * 20 + [0.1] * 3,
        ),
        "IO_1V8": ([("L1", "2")], [("U9", "5"), *io], [0.005] + [0.1 / 18] * 18),
        "SERDES_1V1": ([("FB3", "2")], pins("SERDES_1V1"), [0.05, 0.05]),
        "TX_1V1": ([("FB5", "2")], pins("TX_1V1"), [0.1 / len(pins("TX_1V1"))] * len(pins("TX_1V1"))),
        "RX_1V1": ([("FB4", "2")], pins("RX_1V1"), [0.1 / len(pins("RX_1V1"))] * len(pins("RX_1V1"))),
        "SLOT_3V3": (
            [("J1", i) for i in ("2", "24", "39", "41", "52")],
            [("U33", "3"), ("U33", "5")],
            [0.4, 0.4],
        ),
        "SELECTED_3V3": ([("U33", "2"), ("U33", "7")], [("U2", "1"), ("R31", "1")], [0.8, 0.002]),
        "USB_MAIN_3V3": ([("L4", "2")], [("U33", "6")], [0.8]),
        "VIN_PROTECTED": ([("U2", "6")], [("U3", "6"), ("U4", "6"), ("U5", "6")], [0.15, 0.5, 0.15]),
        "RAW_2V5": ([("L3", "2")], [("FB1", "1"), ("FB2", "1")], [0.075, 0.075]),
        "USB_VPLL3V3": ([("FB21", "2")], [("U11", "8")], [0.015]),
        "USB_VPHY3V3": ([("FB20", "2")], [("U11", "3")], [0.015]),
        "USB_FT3V3": (
            [("U11", "39")],
            [
                ("FB20", "1"),
                ("FB21", "1"),
                ("U11", "12"),
                ("U11", "24"),
                ("U11", "46"),
                ("U14", "8"),
                ("U41", "5"),
            ],
            [0.015, 0.015, 0.01, 0.01, 0.01, 0.002, 0.002],
        ),
        "AUX_2V5": ([("FB1", "2")], pins("AUX_2V5"), [0.075 / 4] * 4),
    }


def check_dc(board, path, net, area):
    sources, targets, loads = rails(board)[net]
    model = solve_sheet(board, path, net, sources, targets, area)
    return {
        "sources": sources,
        "targets": targets,
        "loads_A": loads,
        "max_triangle_mm2": area,
        "drop_mV": (model["matrix"] @ loads).round(7).tolist(),
        "residual_A": model["residual"],
    }


def dc_compare(work):
    result = {}
    for label, path in [("previous", work / "previous.kicad_pcb"), ("revised", work / "base" / rfq.PCB)]:
        board = pcb.LoadBoard(str(path))
        for net in rails(board):
            result.setdefault(net, {})[label] = [check_dc(board, path, net, area) for area in (0.08, 0.02)]
    (work / "dc.json").write_bytes(rfq.json_bytes(result))


def screen_environment(work):
    previous, updated = [
        rfq.audit_environment(path) for path in (work / "previous.kicad_pcb", work / "base" / rfq.PCB)
    ]
    same = {}
    for key in [
        "local_ground_returns",
        "kelvin_sense_paths",
        "selected_signal_group_clearances",
        "connector_to_esd_paths",
        "connector_shell_ground",
    ]:
        assert previous[key] == updated[key], key
        same[key] = len(previous[key])
    switches = []
    for a, b in zip(
        previous["switch_to_sensitive_clearance"], updated["switch_to_sensitive_clearance"], strict=True
    ):
        if a != b:
            assert all(a[k] == b[k] for k in ("net1", "net2", "layer"))
            assert b["edge_clearance_mm"] > 17 and b["net2"].startswith("SENSE_SERDES")
            switches.append([a, b])
    assert len(switches) == 3
    checks = []
    key = "sensitive_reference_plane_windows"
    for a, b in zip(previous[key], updated[key], strict=True):
        chosen = ["net", "signal_layer", "reference_layer"]
        assert all(a[k] == b[k] for k in chosen)
        loss = "centerline_gap_outside_explicit_launches_mm"
        assert b[loss] <= a[loss]
        if b["group"] in ("PCIe_data", "REFCLK"):
            assert b[loss] == 0
        row = {k: a[k] for k in chosen}
        for name in [loss, "raw_centerline_without_plane_mm", "comparison_window_coverage_fraction"]:
            row[name] = [a[name], b[name]]
        checks.append(row)
    assert len(checks) == 61
    return {"switch_changes": switches, "unchanged": same, "windows": checks}


def review(board, prior, files, before, layout=None):
    def selected_zone(o):
        if not isinstance(o, rfq.Region) or fill.is_empty:
            return False
        region = Polygon(o.outline).buffer(0)
        return fill.covers(region.representative_point())

    from resvg_py import svg_to_bytes

    bg = "#0d2030"
    title = "Via lands at U10, U7, U43 and U12"
    views = [
        ("In5", "U10.1", ("DONE", "SPI_IO3"), 104.28, 111.22, 2.12),
        ("In2", "U7.5", ("IO_1V8",), 103.64, 110.75, 2.12),
        ("B", "U43.15", ("SENSE_SERDES_1V1",), 122.06, 98.19, 2.12),
        ("In3", "U12.12", ("USB_AUX3V3",), 122.91, 80.82, 2.12),
    ]
    captions = ["DONE and SPI_IO3", "IO_1V8", "SerDes sense", "USB_AUX3V3"]
    if layout is not None:
        title, views, captions = layout
    frames = []
    for j, (n, caption, nets, x0, y0, w) in enumerate(views):
        x = 26 + j * 398
        frames.append(f'<text x="{x}" y="101" font-size="23">{n}   /   {caption}</text>')
        key = f"CAM/x61_accel-{n}_Cu.gbr"
        for i, cam in enumerate([prior, files]):
            holes = "".join(
                f'<circle cx="{x}" cy="{y}" r="{d / 2}"/>'
                for (_, pt, d) in rfq.drill_positions(cam["CAM/x61_accel-PTH.drl"])
                if pt
                for x, y in [pt]
            )
            plot = rfq.GerberFile.from_string(cam[key].decode("ascii"))
            original = plot.objects
            artwork = str(rfq.Tag("g", list(plot.svg_objects(fg="#60778c", bg=bg))))
            for net, color in zip(nets, ("#ffb65a" if i == 0 else "#4be8ce", "#fb8d9b")):
                brd = board if i else before
                layer = brd.GetLayerID(n + ".Cu")
                fill = scale(
                    union_all(
                        [
                            polyset(z.GetFilledPolysList(layer))
                            for z in brd.Zones()
                            if z.GetNetname() == net and z.IsOnLayer(layer)
                        ]
                    ),
                    yfact=-1,
                    origin=(0, 0),
                )
                plot.objects = [
                    o
                    for o in original
                    if (isinstance(o, (rfq.Line, rfq.Flash)) and o.attrs.get(".N") == (net,))
                    or selected_zone(o)
                ]
                artwork += str(rfq.Tag("g", list(plot.svg_objects(fg=color, bg=bg))))
            y = 152 + 444 * i
            label = "After" if i else "Before"
            ink = "#4be8ce" if i else "#ffb65a"
            frames.append(
                f'<text x="{x}" y="{y - 13}" fill="{ink}">{label}</text>'
                f'<svg x="{x}" y="{y}" width="382" height="382" overflow="hidden" viewBox="{x0} {y0} {w} {w}">'
                f'<g transform="scale(1,-1)">{artwork}</g><g fill="{bg}">{holes}</g></svg>'
            )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1628" height="1058">'
        f'<rect width="1628" height="1058" fill="{bg}"/><g font-family="Segoe UI" font-size="21" fill="#e4eef8">'
        f'<text x="26" y="46" font-size="32" font-weight="bold">X61   /   A3 NTC     {title}</text>'
        '<text x="842" y="45">Gerber readback   /   PTH drill overlay   /   Same scale in each column</text>'
        + "".join(frames)
        + "".join(f'<text x="{26 + 398 * j}" y="1022">{label}</text>' for j, label in enumerate(captions))
        + "</g></svg>"
    )
    return svg_to_bytes(svg_string=svg, width=2442)


def layer_vias(files, board):
    """Group plated via centers through a single Gerber layer, with no vertical paths."""
    from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
    from shapely import Point, STRtree

    holes = union_all([d for d, _ in drill_data(files)])
    vias = [t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)]
    result = {}
    for layer in ["B", "In1", "In2", "In3", "In4", "In5", "In6", "F"]:
        plot = GerberFile.from_string(files.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode("ascii"))
        copper = list(pieces(union_all([shape(o) for o in plot.objects]).difference(holes)))
        tree = STRtree(copper)
        groups = {}
        for t in vias:
            x, y = xy(t.GetPosition())
            # Sample inside the annulus after subtracting the rounded Excellon hole.
            p = Point(x + pcb.ToMM(t.GetDrillValue()) / 2 + 0.012, -y)
            (i,) = tree.query(p, predicate="within")
            groups.setdefault(i, []).append((t.GetNetname(), x, y))
        result[layer] = sorted(sorted(g) for g in groups.values())
    return result


def retain_groups(source, candidate, board, before, moves=MOVES):
    with ZipFile(source) as old, ZipFile(candidate) as new:
        a, b = layer_vias(old, before), layer_vias(new, board)
    report = {}
    for layer in a:
        revised = {v: i for i, g in enumerate(b[layer]) for v in g}
        lost = [
            g for g in a[layer] if len({revised[net, *moves.get((x, y), (x, y))] for net, x, y in g}) != 1
        ]
        assert not lost, (layer, lost)
        report[layer] = {"previous": len(a[layer]), "revised": len(b[layer]), "split_groups": len(lost)}
        if layer in ("In1", "In6"):
            counts = []
            for cut in (a[layer], b[layer]):
                gnd = [g for g in cut if g[0][0] == "GND"]
                counts.append(len(gnd))
                assert all(len({v[0] for v in g}) == 1 for g in cut)
            assert counts[1] == 1
            report[layer]["ground_groups"] = counts
    return report


def finalize(cli, work, output, source):
    import subprocess
    import sys

    with ZipFile(work / "checked.zip") as archive:
        files = {k: archive.read(k) for k in archive.namelist()}
    with ZipFile(source) as archive:
        prior = {k: archive.read(k) for k in archive.namelist() if k.startswith("CAM/")}
        assert archive.read(rfq.PCB) == (work / "previous.kicad_pcb").read_bytes()
    path = work / "base" / rfq.PCB
    assert files[rfq.PCB] == path.read_bytes()
    board = pcb.LoadBoard(str(path))
    report = json.loads(files["Checks/A3-NTC-ring-margin.json"])
    report["environment"] = screen_environment(work)
    report["pcie"], report["angles_nm"] = routed.verify_routes(work, board)
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert len(report["dc_85C"]) == 14
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["single_layer_via_groups"] = retain_groups(
        source, work / "checked.zip", board, pcb.LoadBoard(str(work / "previous.kicad_pcb"))
    )
    report["corridors"] = {}
    with ZipFile(source) as old, ZipFile(work / "checked.zip") as new:
        for name, window in [("center_within_0.50mm", 0.50), ("edge_within_0.12mm", None)]:
            widths = {"previous": throat(old, window), "revised": throat(new, window)}
            for a, b in zip(widths["previous"], widths["revised"], strict=True):
                assert a["segment"] == b["segment"] and b["corridor_mm"] >= a["corridor_mm"], (a, b)
            report["corridors"][name] = widths
    for net, r in report["dc_85C"].items():
        for a, b in zip(r["previous"], r["revised"], strict=True):
            assert a["max_triangle_mm2"] == b["max_triangle_mm2"]
            assert max(a["residual_A"], b["residual_A"]) < 1e-6
            for key in ("sources", "targets", "loads_A"):
                assert a[key] == b[key], net
            r.setdefault("delta_peak_mV", []).append(round(max(b["drop_mV"]) - max(a["drop_mV"]), 7))
    report["outer_spacing"] = clearances(board)
    for layer, margins in report["outer_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (
                layer,
                kind,
                dist,
            )
    files["Drawings/A3-NTC-ring-margin.png"] = review(
        board, prior, files, pcb.LoadBoard(str(work / "previous.kicad_pcb"))
    )
    coupon, image = rfq.build_coupon(work / "c2", cli, path, board, files, json.loads(files[rfq.PROCESS]))
    files[f"Coupon/{rfq.NAME}.zip"] = coupon
    files["Drawings/A3-NTC-C2-section-map.png"] = image
    files["START-HERE-A3-NTC-RFQ.md"] = rfq.RFQ_GUIDE.read_bytes()
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {
                    "layer": layer,
                    "threshold": key,
                    "segments": info[key]["segments"],
                    "total mm": info[key]["mm"],
                }
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    routed.render_assembly(cli, work, path, files)
    files["Checks/A3-NTC-ring-margin.json"] = rfq.json_bytes(report)
    candidate = work / "candidate.zip"
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("render_a3_ntc_review.py")),
            candidate,
            output,
            "--cli",
            cli,
        ],
        check=True,
    )
    with ZipFile(source) as previous, ZipFile(output) as updated:
        for name in (
            "Checks/A3-NTC-C2-section-samples.csv",
            "CAM/A3-NTC.ipc",
            "CAM/A3-via-in-pad.csv",
            f"Coupon/{rfq.NAME}.zip",
        ):
            assert previous.read(name) != updated.read(name), name
        assert previous.read("Checks/A3-NTC-C2-drill-web.csv") == updated.read(
            "Checks/A3-NTC-C2-drill-web.csv"
        )
        assert updated.testzip() is None
    print("Verified copper coverage, widths, fill, and IPC", flush=True)


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cli", type=Path, default=Path("C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"))
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    source, work, output = [p.resolve() for p in (args.baseline, args.work, args.output)]
    assert source != output
    work.mkdir(parents=True)
    native(args.cli, source, work)
    validate(args.cli, work, args.step_python, source)
    dc_compare(work)
    finalize(args.cli, work, output, source)
