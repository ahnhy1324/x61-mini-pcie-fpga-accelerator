"""Redraw A3 NTC outer tracks around fixed pads, vias and high-speed pairs."""

import json
import math
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_signal_drills as drills
import clean_a3_ntc_overlaps as clean
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from audit_card_environment import polyset, xy
from build_a3_ntc_inner_width import extract
from check_a3_ntc_routes import HIGH_SPEED, high_speed
from route_card_a3 import fill_zones_guarded, pad_keys
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from shapely import union_all
from shapely.affinity import scale

# Explicit paths in KiCad coordinates, mm. Optional old terminals for L/C-pad entries.
PATHS = [
    ("F", "CFG1", [(122.4, 98.4), (122.776, 98.4), (124.45, 100.074), (124.45, 101.5)]),
    ("F", "/debug/LED_PWR_A", [(110.15, 79.7), (110.15, 80.13), (110.35, 80.33), (110.35, 81.4)]),
    ("F", "/debug/DONE_BUF", [(106.8, 92.78), (106.18, 93.4), (106.18, 94.93), (107.25, 96)]),
    ("F", "/debug/DONE_BUF", [(108.05, 96.8), (108.38, 96.8), (108.6, 97.02), (108.6, 98.385), (108.615, 98.4)]),
    ("B", "/debug/DONE_BUF", [(108.2, 73.3), (108.47, 73.3), (108.72, 73.55), (108.72, 79.08), (108.55, 79.25)]),
    (
        "F",
        "/debug/LED_DONE_A",
        [(121.705, 87.52), (121.705, 88.525), (124.2, 91.02), (124.2, 91.05)],
        [(121.705, 87.52), (124.2, 91.05)],
    ),
    ("B", "/power/ILIM", [(122.8, 110.5), (122.53, 110.77), (122.53, 111.63), (122.75, 111.85)]),
    (
        "B",
        "USB_TDI_1V8_SRC",
        [
            (125.5, 102.85),
            (121.48, 102.85),
            (121.32, 103.01),
            (121.32, 103.71),
            (121.82, 104.21),
            (121.82, 105.19),
            (121.51, 105.5),
        ],
    ),
    (
        "B",
        "USB_TDI_1V8",
        [
            (120.58, 105.5),
            (121.09, 106.01),
            (121.75, 106.01),
            (121.95, 106.21),
            (121.95, 107.6),
            (121.7, 107.85),
            (121.475, 107.85),
            (121.21, 108.115),
            (121.21, 109.185),
            (121.8, 109.775),
        ],
    ),
    ("B", "CFG1", [(110.89, 93), (111.41, 93.52), (112.68, 93.52), (113.4, 92.8)]),
    ("B", "J2_TCK", [(125.8, 113.7), (126.075, 113.975), (126.075, 115.225), (125.9, 115.4)]),
    (
        "B",
        "IO_OK",
        [
            (114.4875, 113.73),
            (114.7475, 113.99),
            (116.97, 113.99),
            (118.0, 115.02),
            (118.0, 115.4175),
            (117.6875, 115.73),
        ],
    ),
    (
        "F",
        "PERST_N",
        [
            (106.575, 109.975),
            (107.625, 109.975),
            (108.58, 110.93),
            (108.58, 112.36),
            (111.49, 115.27),
            (113.805, 115.27),
            (113.825, 115.25),
        ],
        [(106.575, 109.975), (113.825, 115.25)],
    ),
    (
        "B",
        "AUX_EN",
        [(115.95, 112.4), (116.87, 113.32), (117.48, 113.32), (119.4, 111.4)],
        [(115.95, 112.4), (119.45, 111.4)],
    ),
    ("B", "GND", [(122.86, 85.3), (122.86, 85.0), (123.29, 84.57), (123.84975, 84.57), (124.060896, 84.781146)]),
    ("B", "FT_TCK", [(118.875, 83.375), (120.645, 81.605), (120.955, 81.605), (121.35, 82), (121.35, 82.1)]),
    ("B", "FT_TDO", [(118.875, 84.8), (119.205, 84.8), (120.255, 83.75), (121.025, 83.75)]),
    ("F", "USB_EECS", [(112.125, 85.55), (112.7, 86.125), (116.4, 86.125), (117.65, 87.375)]),
    ("F", "USB_EEDATA", [(117.9625, 88.95), (119.015, 88.95), (119.8, 89.735), (119.8, 90.29)]),
    ("F", "USB_EEDO", [(119.38, 86.9), (120.512, 86.9), (120.87, 87.258), (120.87, 89.52), (121.45, 90.1)]),
    ("F", "USB_SLEEP_N", [(120.85, 112.415), (119.95, 113.315), (119.95, 116.575), (120.2, 116.825)]),
    ("F", "USB_MAIN_FAULT_N", [(107.25, 91), (107.43, 91.18), (107.43, 91.57), (106.94, 92.06)]),
    ("F", "USB_CC_HIGH_N", [(109.5, 89.675), (109.5, 88.62), (110.76, 87.36), (111.47, 87.36), (111.6, 87.49)]),
    ("F", "JTAG_TDO_MUX", [(127.3, 97.2), (126.315, 97.2), (126.065, 97.45), (126.065, 99.315), (127.3, 100.55)]),
    (
        "F",
        "JTAG_TDO",
        [
            (126.9, 104.085),
            (126.58, 103.765),
            (126.58, 102.295),
            (127.57, 101.305),
            (127.57, 99.79),
            (128.33, 99.03),
        ],
    ),
    (
        "B",
        "JTAG_TDO",
        [
            (125.375, 99.4),
            (126.215, 100.24),
            (127.525, 100.24),
            (127.69, 100.075),
            (127.69, 99.215),
            (127.875, 99.03),
            (128.33, 99.03),
        ],
    ),
    (
        "B",
        "VIN_PROTECTED",
        [(125.35, 94.94), (125.88, 94.41), (126.295, 94.41), (126.39, 94.505), (126.96, 94.505), (127.315, 94.15)],
    ),
    (
        "B",
        "JTAG_ISOLATE_N",
        [(124.61, 90.3), (124.61, 89.48), (124.8, 89.29), (125.79, 89.29), (126.29, 89.79), (126.29, 90.05)],
    ),
    (
        "B",
        "JTAG_ISOLATE_N",
        [
            (127.625, 89.975),
            (127.85, 90.2),
            (127.85, 91.25),
            (128.6, 92),
            (129.06, 92),
            (129.44, 92.38),
            (129.44, 98.365),
            (129.175, 98.63),
        ],
    ),
    (
        "B",
        "USB_JTAG_SELECT",
        [
            (125.5, 90.95),
            (125.5, 90.615),
            (125.751, 90.364),
            (126.073, 90.364),
            (126.141, 90.432),
            (126.54, 90.432),
            (126.85, 90.122),
            (126.85, 90.01),
            (127.11, 89.75),
        ],
    ),
    (
        "B",
        "USB_TDO_1V8",
        [
            (123.35, 88.5),
            (123.96, 88.5),
            (124.25, 88.79),
            (124.25, 89.36),
            (124.1, 89.51),
            (124.1, 89.95),
            (123.95, 90.10),
            (123.95, 90.53),
            (123.49, 90.99),
            (122.51, 90.99),
            (122.275, 91.225),
            (122.275, 91.78),
            (122.495, 92),
            (124.45, 92),
        ],
    ),
    ("B", "J2_TMS", [(126.15, 92.4), (126.545, 92.4), (126.77, 92.625), (126.77, 93.93), (126.60, 94.10)]),
    ("B", "JTAG_TCK", [(126.15, 92), (126.5, 92), (126.88, 91.62), (126.88, 90.88), (126.76, 90.76)]),
    (
        "B",
        "FT_TDI",
        [
            (120.23, 91.39),
            (120.68, 90.94),
            (120.68, 90.20),
            (120.87, 90.01),
            (120.87, 88.5),
            (121.27, 88.1),
            (121.65, 88.1),
        ],
    ),
    ("B", "FT_TDO", [(121.35, 88.79), (121.64, 88.5)], [(121.35, 88.79), (121.65, 88.5)]),
    ("B", "USB_TCK_1V8_SRC", [(123.3, 87.3), (123.39, 87.21), (123.39, 85.04), (123.47, 84.96)]),
    ("B", "IO_1V8", [(122.22, 84.66), (122.37, 84.81), (122.37, 86.58), (122.3, 86.65)]),
    ("B", "USB_CC2", [(113.75, 76.475), (113.75, 76.7)], [(113.75, 76.475), (113.9, 76.7)]),
    ("B", "USB_CC2", [(113.75, 76.7), (113.25, 77.2), (113.25, 78.165)], [(113.9, 76.7), (113.25, 78.165)]),
    (
        "B",
        "USB_CC2",
        [(113.75, 76.7), (117.05, 76.7), (117.14, 76.79), (118.63, 76.79), (119.4, 77.56), (119.4, 77.65)],
        [(113.9, 76.7), (119.4, 77.65)],
    ),
    (
        "B",
        "USB_CC1",
        [(113.75, 78.165), (113.75, 78.525), (113.7, 78.575), (113.7, 78.935)],
        [(113.75, 78.165), (113.75, 78.935)],
    ),
    (
        "B",
        "USB_CC2",
        [
            (124.025, 82.9),
            (124.45, 83.325),
            (124.45, 84.96),
            (124.42, 84.99),
            (124.42, 85.16),
            (124.17, 85.41),
            (124.17, 86.37),
            (125.38, 87.58),
        ],
    ),
    ("B", "USB_CC1", [(124.025, 82.505), (124.54, 81.99)], [(124.025, 82.5), (124.54, 81.99)]),
    ("B", "USB_AUX3V3", [(117.8, 114), (118.35, 114.55), (118.35, 115.75), (117.8, 116.3)]),
    (
        "B",
        "CFG2",
        [(102.5, 101.8), (102.68, 101.98), (102.68, 102.33), (103.4, 103.05), (103.9, 103.05), (104.05, 103.2)],
    ),
    ("F", "JTAG_TDI", [(102.15, 102.26), (102.2, 102.21), (103.735, 102.21), (104.225, 102.7)]),
    ("B", "USB_FT3V3", [(101.3625, 104.47), (101.3625, 105.0375), (101.525, 105.2), (101.525, 106.075)]),
    ("F", "USB_CC_OUT2", [(128.15, 84.15), (128.799999, 84.15), (128.949999, 84.3)]),
    ("F", "USB_CC_HIGH_N", [(120.9, 74.2875), (120.9625, 74.35), (121.5125, 74.35), (122.05, 74.8875)]),
    ("F", "/configuration/SPI_IO1", [(111.5, 114.9), (113.35, 114.9), (113.4, 114.85)]),
    (
        "B",
        "AUX_EN",
        [(119.4, 111.4), (119.67, 111.13), (120.2125, 111.13)],
        [(119.45, 111.4), (119.8, 111.15), (120.2125, 111.13)],
    ),
    ("F", "GND", [(116.2, 115.45), (116.15, 115.5), (116.15, 116.17)]),
    ("B", "/power/FB_U4", [(103.8, 81.47), (103.8, 81.9), (103.9, 82)]),
    ("F", "/power/FB_U4", [(103.9, 82), (103.725, 81.825)], [(103.9, 82), (103.703788, 81.836463)]),
]
# Delete single-pad tabs or redundant fork legs, by original endpoints only.
DROP = [
    ("B", "USB_CC1", (113.7, 78.575), (113.75, 78.935)),
    ("B", "AUX_EN", (119.45, 111.4), (118.75, 112.1)),
    ("B", "USB_TDO_1V8", (123.89, 88.5), (124.29, 88.9)),
    ("B", "USB_CC2", (124.45, 85), (124.4, 85.05)),
    ("B", "USB_CC2", (113.225, 78.165), (113.25, 78.165)),
    ("F", "USB_CC1", (116.725, 77.07), (116.75, 76.47)),
    ("F", "USB_CC_OUT2", (108.15, 77.24), (108.505, 77.355)),
    ("B", "SPI_CS_N", (127.5, 101.81), (127.675, 102.085)),
    ("B", "/debug/PG_BUF", (103.6125, 113.65), (103.1, 113.6)),
    ("B", "DONE", (105.05, 112.15), (105.3875, 112.35)),
    ("B", "ALL_RAILS_OK", (113.4125, 93.6), (113.6125, 93.75)),
]
# Short off-grid pad entries, hand-selected by layer and original location.
DOGS = [
    ("F", "GND", (113.3, 107.27), (113.0, 107.57)),
    ("F", "GND", (102, 86.55), (101.65, 86.55)),
    ("B", "GND", (112.3, 98.55), (112.3, 98)),
    ("B", "GND", (117.82, 80.274999), (118.509206, 80.274999)),
    ("B", "GND", (113.75, 82.675), (113.75, 83.468548)),
    ("B", "GND", (115.937437, 98.191949), (116.44805, 98.191949), (116.639999, 98.0)),
    ("B", "GND", (118.6, 95.44), (118.6, 94.879386), (118.941949, 94.537437)),
    ("B", "GND", (108.45, 101.3), (108.94, 101.3)),
    ("B", "GND", (111.125, 87.3), (111.919439, 87.3)),
    ("F", "KELVIN_IO_1V8", (113.32, 103.34), (113.4, 103.26), (113.4, 102.446447)),
    ("F", "KELVIN_SERDES_1V1", (110.43, 104.79), (110.99, 104.79), (111.046447, 104.846447)),
    ("F", "KELVIN_AUX_2V5", (107.05, 99.01), (106.9, 98.86), (106.9, 98.54)),
    ("B", "KELVIN_AUX_2V5", (106.9, 98.54), (106.9, 98.79), (106.65, 99.04)),
    ("F", "PERST_N", (121.425, 115.975), (121.425, 115.8)),
    ("F", "JTAG_TDI", (110.8, 103.525), (110.6, 103.525)),
    ("F", "SPI_CLK_SRC", (108.975, 105), (108.975, 105.2)),
    ("F", "JTAG_TDO", (109.435, 106.35), (109.785, 106)),
    ("F", "DONE", (101.7, 90.65), (101.7, 90.8)),
    ("F", "CORE_1V1", (113.8, 84.03), (113.8, 84.91)),
    ("F", "PG_IO", (102, 92.3), (102, 92.6), (101.65, 92.95)),
    ("F", "PG_CORE", (124.775, 85.875), (124.26, 85.875)),
    ("F", "ALL_RAILS_OK", (107.7, 113.1), (107.2875, 112.6875)),
    ("F", "/debug/PG_BUF", (104.55, 76.9), (104.8875, 76.9)),
    ("F", "/debug/LED_DONE_A", (128.1, 76.85), (127.75, 76.5)),
    ("F", "USB_MAIN_EN", (105.7, 87.21), (105.7, 87.01)),
    ("F", "USB_MAIN_EN", (123.3, 73.4), (123.3, 73.1125)),
    ("F", "USB_VBUS_DET", (106.61, 89.075), (106.76, 89.225)),
    ("F", "USB_JTAG_ARM", (128.525, 91.325), (128.525, 90.8)),
    ("F", "CORE_GROUP_OK", (128.65, 112.575), (128.375, 112.3)),
    ("B", "DONE", (105.325, 112.2), (105.325, 112.35)),
    ("B", "JTAG_TMS", (125.97, 93.37), (125.9, 93.44)),
    ("B", "INPUT_OK", (116.6, 108.1), (116.5, 108)),
    ("B", "VIN_PROTECTED", (118.06, 108.1), (117.51, 108.1)),
    ("B", "VIN_PROTECTED", (120.7, 108.14), (120.1, 108.14)),
    ("B", "VIN_PROTECTED", (119.81, 96.8), (119.99, 96.98), (120.1, 96.98)),
    ("B", "CORE_EN", (103.8, 114.35), (103.51, 114.64), (103.51, 115)),
    ("B", "CORE_EN", (114.3, 112.5), (114.3, 112.8925), (114.4875, 113.08)),
    ("B", "CORE_EN", (114.3, 112.5), (114.4875, 112.5)),
    ("B", "/configuration/SPI_CLK", (106.825, 106.7), (106.65, 106.525)),
    ("B", "CFG0", (100.95, 111.8), (100.95, 112.11)),
    ("B", "SPI_CLK_SRC", (107.604999, 104.825), (107.4, 104.620001), (107.4, 104.21)),
    ("B", "J2_TDI", (122.725, 114.425), (123.135, 114.015), (123.135, 113.77)),
    ("B", "USB_PWREN_N", (126.1625, 86.55), (125.9125, 86.3)),
    ("B", "SLOT_SELECTED", (127.85, 113.15), (127.5, 113.5)),
    ("B", "USB_VBUS_DET", (123.51, 84.16), (123.51, 83.525)),
    ("B", "USB_SLEEP_N", (128.81, 90.075), (128.41, 90.475), (128.41, 90.65)),
    ("B", "USB_FT_RESET_N", (121.4, 92.8), (121.69, 92.51)),
    ("B", "USB_EEDATA", (110.475, 86.35), (111.125, 86.35)),
    ("B", "USB_EECLK", (123.575, 91.4), (122.91, 91.4), (122.8, 91.51)),
    ("B", "USB_EEDO", (121.45, 90.15), (121.16, 90.44)),
    ("B", "USB_TCK_1V8_SRC", (126.7, 89.3), (126.5, 89.1)),
    ("B", "USB_JTAG_OE_N", (127.65, 93.75), (127.5, 93.6)),
    ("B", "USB_JTAG_OE_N", (122.49, 89.87), (122.3, 89.68), (122.3, 89.15)),
    ("B", "USB_TCK_1V8", (126.6, 88.35), (126.6, 87.99)),
    ("B", "JTAG_ISOLATE_N", (114.1875, 95.2), (113.7625, 95.2), (113.6125, 95.05)),
    ("B", "IO_OK", (102.9, 94.15), (103.1, 94.35), (103.1, 94.75)),
    ("B", "CORE_GROUP_OK", (114.1875, 111.855), (114.4875, 111.855)),
]


def stage(work, source):
    path, project, settings, b = load_source(work, source)
    fast = high_speed(b)
    pads = pad_keys(b)
    pcb.KIID.SeedGenerator(109274)
    groups = defaultdict(list)
    for t in b.GetTracks():
        if (
            t.Type() == pcb.PCB_TRACE_T
            and t.GetLayer() in (pcb.F_Cu, pcb.B_Cu)
            and t.GetNetname().split("/")[-1] not in HIGH_SPEED
        ):
            groups[t.GetLayerName()[0], t.GetNetname()].append(t)

    def cut(side, net, pts):
        g = groups[side, net]
        old = extract(g, pts)
        width = max(t.GetWidth() for t in old)
        for t in old:
            g.remove(t)
            b.Delete(t)
        return width

    for side, net, x, y in DROP:
        cut(side, net, [x, y])
    paths = list(PATHS)
    # When the terminal changes it must land on the same pad or via.
    for side, k, start, *endpoints in DOGS:
        (t,) = [
            t
            for t in groups[side, k]
            if start in [xy(t.GetStart()), xy(t.GetEnd())]
            and min(
                map(
                    abs,
                    [
                        t.GetStart().x - t.GetEnd().x,
                        t.GetStart().y - t.GetEnd().y,
                        abs(t.GetStart().x - t.GetEnd().x) - abs(t.GetStart().y - t.GetEnd().y),
                    ],
                )
            )
            > 2000
            and (
                start != (114.3, 112.5)
                or (max(xy(t.GetStart())[1], xy(t.GetEnd())[1]) > 112.51) == (len(endpoints) > 1)
            )
        ]
        end = next(p for p in [xy(t.GetStart()), xy(t.GetEnd())] if p != start)
        paths.append((side, k, [start, *endpoints], [start, end]))
    for side, net, pts, *prev in paths:
        width = cut(side, net, prev[0] if prev else pts)
        octilinear(pts)
        for x, y in pairwise(pts):
            t = pcb.PCB_TRACK(b)
            t.SetStart(coordinates(x))
            t.SetEnd(coordinates(y))
            t.SetLayer(b.GetLayerID(side + ".Cu"))
            t.SetWidth(width)
            t.SetLocked(True)
            t.SetNet(b.FindNet(net))
            b.Add(t)
            groups[side, net].append(t)
    # Retain wider traces, use one floor per side and net.
    tight = {
        "F": {"USB_JTAG_SELECT", "CFG1", "/debug/PG_BUF", "JTAG_TDO_MUX", "/debug/LED_DONE_K", "AUX_GROUP_OK"},
        "B": {
            "JTAG_ISOLATE_N",
            "USB_AUX3V3",
            "USB_CC2",
            "USB_JTAG_SELECT",
            "VIN_PROTECTED",
            "USB_TMS_1V8",
            "USB_TDI_1V8",
            "THERM_HOT_REF",
            "FT_TDO",
        },
    }
    for (side, k), group in groups.items():
        width = 101600 if k in tight[side] or k.startswith(("CT_", "KELVIN_", "SENSE_", "/power/FB_")) else 127000
        for t in group:
            if (
                side == "B"
                and k == "GND"
                and xy(t.GetStart()) in [(122.86, 85.3), (122.86, 85.0), (123.29, 84.57), (123.84975, 84.57)]
            ):
                t.SetWidth(101600)
                continue
            if t.GetWidth() < width:
                t.SetWidth(width)
    assert high_speed(b) == fast and pad_keys(b) == pads
    assert not list(clean.runs(b)), list(clean.runs(b))[:1]
    fill_zones_guarded(b)
    pcb.SaveBoard(str(path), b)
    project.write_bytes(settings)
    return path


def compare(prior, files, before, board, edits):
    from package_a3_ntc_via_lands import verify_via_flashes

    result = verify_via_flashes(board, files, prior, edits)
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        k = "CAM/x61_accel-" + name.replace(".", "_") + ".gbr"
        old, f1, a = clean.lines_and_regions(prior[k], before, name)
        new, f2, b = clean.lines_and_regions(files[k], board, name)
        assert f1 == f2, name
        assert min(w for _, w, _ in new) >= 101600
        if name.startswith("In"):
            result[name]["region_change_mm2"] = a.symmetric_difference(b).area
            assert old == new and result[name]["region_change_mm2"] < 1e-6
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


def native(cli, source, work):
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert "Checks/A3-NTC-inner-width.json" in files and "Checks/A3-NTC-outer-width.json" not in files
    previous = work / "previous.kicad_pcb"
    previous.write_bytes(files[rfq.PCB])
    path = rfq.audit_variant(cli, source, work / "base", files, stage_board=stage)
    small = work / "small-lot-source.zip"
    small.write_bytes(
        rfq.zip_bytes(
            {k.removeprefix("Small-Lot/"): v for k, v in files.items() if k.startswith("Small-Lot/Hardware/")}
        )
    )
    rfq.audit_variant(cli, small, work / "small-lot", files, stage_board=stage, small_lot=True)
    old = {k: v for k, v in files.items() if k.startswith("CAM/")}
    changed = set()
    for name, data in old.items():
        if not name.endswith((".gbr", ".drl")):
            continue
        suffix = Path(name).name
        a, b = [(work / variant / "cam" / suffix).read_bytes() for variant in ("base", "small-lot")]
        if name.endswith(".drl"):
            assert rfq.drill_positions(data) == rfq.drill_positions(a) == rfq.drill_positions(b)
            continue
        assert rfq.identical_plot(a, b), name
        prior = files["Checks/Raw-" + suffix.removeprefix("x61_accel-")] if "_Paste" in name else data
        if not rfq.identical_plot(a, prior):
            changed.add(suffix)
    faces = {f"x61_accel-{n}_Cu.gbr" for n in "FB"}
    # KiCad can move a rounded vertex by 1 nm on refill. Compare regions, lines
    # and pad flashes independently in compare(), including the In3 plane.
    assert faces <= changed <= faces | {"x61_accel-In3_Cu.gbr"}, changed
    rfq.refresh_cam(files, old, work / "base/cam")
    board, before = [pcb.LoadBoard(str(p)) for p in (path, previous)]
    angles = [{r["id"] for r in rfq.off_angle_tracks(b, 0.002)} for b in (before, board)]
    assert angles[1] < angles[0] and not list(rfq.sharp_track_joins(board))
    edits = []
    assert not any(
        v["net"].split("/")[-1] not in HIGH_SPEED and v["width_mm"] <= 0.127
        for v in rfq.off_angle_tracks(board, 0.002)
    )
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": edits,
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
        "gerber": compare(old, coppers, before, board, {"changes": edits}),
        "mask": json.loads(files["Checks/A3-NTC-signal-drills.json"])["mask"],
    }
    vias, direct = rfq.via_bores_in_lands(board)
    evidence, added = drills.proximity(files, rfq.records(files[rfq.ALL_VIAS]), direct)
    assert (len(vias), len(direct), len(added)) == (657, 172, 18)
    assert rfq.csv_bytes(list(evidence[0]), evidence) == files["Checks/A3-NTC-mask-gap.csv"]
    drills.electrical_checks(cli, work, path, files, {})
    drills.recalculate(work, path, board, files, result, {}, land_edits=edits)
    assert result["ring_screen"][0] == result["ring_screen"][1]
    files["Checks/A3-NTC-outer-width.json"] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def validate(cli, work, step_python, source):

    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    report = json.loads(files["Checks/A3-NTC-outer-width.json"])
    report.update(drills.refill_check(cli, work, path, files))
    files[drills.STEP], report["step"] = drills.export_models(cli, work, step_python, source, changed_drills=0)
    files["Checks/A3-NTC-outer-width.json"] = rfq.json_bytes(report)
    (work / "checked.zip").write_bytes(rfq.zip_bytes(files))
    print("Refill, STEP verified")


def dc_compare(work):
    from check_a3_ntc_west_dc import solve_sheet

    result = {}
    for label, path in [("previous", work / "previous.kicad_pcb"), ("revised", work / "base" / rfq.PCB)]:
        board = pcb.LoadBoard(str(path))
        pins = sorted(
            ("U1", p.GetNumber())
            for p in board.GetPads()
            if p.GetNetname() == "IO_1V8" and p.GetParentFootprint().GetReference() == "U1"
        )
        assert len(pins) == 18
        for net, sources, targets, loads in (
            ("AUX_2V5", [("FB1", "2")], [("U1", p) for p in ("F6", "F15", "P6", "P15")], [0.075 / 4] * 4),
            ("SERDES_1V1", [("FB3", "2")], [("U1", "T6"), ("U1", "U6")], [0.05, 0.05]),
            ("SELECTED_3V3", [("U33", "2"), ("U33", "7")], [("U2", "5"), ("R31", "1")], [0.8, 0.002]),
            ("IO_1V8", [("L1", "2")], [("U9", "5"), *pins], [0.005] + [0.1 / 18] * 18),
            ("VIN_PROTECTED", [("U2", "6")], [("U3", "6"), ("U4", "6"), ("U5", "6")], [0.15, 0.5, 0.15]),
        ):
            row = result.setdefault(net, {"sources": sources, "targets": targets, "loads_A": loads})
            row[label] = []
            for area in [0.08, 0.02]:
                model = solve_sheet(board, path, net, sources, targets, area)
                row[label].append(
                    {
                        "max_triangle_mm2": area,
                        "drop_mV": (model["matrix"] @ loads).round(7).tolist(),
                        "residual_A": model["residual"],
                    }
                )
        (work / "dc.json").write_bytes(rfq.json_bytes(result))


def environment(work):
    prev, next_ = [rfq.audit_environment(p) for p in (work / "previous.kicad_pcb", work / "base" / rfq.PCB)]
    for field in (
        "switch_to_sensitive_clearance",
        "selected_signal_group_clearances",
    ):
        assert prev[field] == next_[field], field
    deltas = {}
    for field, path, length in (
        ("local_ground_returns", "track_path_to_connected_plane_via", "length_mm"),
        ("connector_to_esd_paths", "path", "planar_copper_length_mm"),
        ("kelvin_sense_paths", "copper_path", "length_mm"),
    ):
        for a, b in zip(prev[field], next_[field], strict=True):
            if a == b:
                continue
            kind = a.get("net", a.get("ref"))
            assert kind in ("USB_CC1", "USB_CC2", "CORE_1V1", "U13"), kind
            for k in a:
                if k not in (path, "sense_route_geometry"):
                    assert a[k] == b[k], k
            p, q = a[path], b[path]
            assert q[length] <= p[length] + (0.05 if kind.startswith("USB_CC") else 0.03)
            if kind.startswith("USB_CC"):
                assert p["via_centers_mm"] == q["via_centers_mm"]
            else:
                assert q["minimum_track_width_mm"] >= p["minimum_track_width_mm"]
                assert q["end_mm"] == p["end_mm"]
            deltas[kind] = {length: [p[length], q[length]]}
    windows = "sensitive_reference_plane_windows"
    changes = []
    for a, b in zip(prev[windows], next_[windows], strict=True):
        row = {k: a[k] for k in ("net", "reference_layer", "signal_layer")}
        assert all(b[k] == v for k, v in row.items())
        for field in (
            "comparison_window_without_plane_mm2",
            "raw_centerline_without_plane_mm",
            "centerline_gap_outside_explicit_launches_mm",
        ):
            if field == "raw_centerline_without_plane_mm" and a["net"] in (
                "FB_U4",
                "KELVIN_IO_1V8",
                "KELVIN_AUX_2V5",
            ):
                # Centerline change inside the via launch, with the external gap checked separately.
                assert b[field] <= a[field] + 0.033
            elif field == "comparison_window_without_plane_mm2" and a["net"] == "CT_THERMAL_OK":
                assert b[field] <= a[field] + 0.001
            else:
                assert b[field] <= a[field] + 1e-7, (row, field, a[field], b[field])
            if a[field] != b[field]:
                row[field] = [a[field], b[field]]
        if len(row) > 3:
            changes.append(row)
    data = {
        "reference_windows": len(next_[windows]),
        "changed_windows": changes,
        "local_path_changes": deltas,
        "switch_clearances_unchanged": len(next_["switch_to_sensitive_clearance"]),
    }
    (work / "ground.json").write_bytes(rfq.json_bytes(data))


def clearances(board):
    from shapely import LineString, Point, STRtree

    report = {}
    for n in "FB":
        name = f"{n}.Cu"
        l = board.GetLayerID(name)
        data = []
        for t in board.GetTracks():
            if isinstance(t, pcb.PCB_VIA):
                data.append((t.GetNetname(), Point(xy(t.GetPosition())), pcb.ToMM(t.GetWidth(l)) / 2, "via"))
            elif t.GetLayer() == l:
                data.append(
                    (
                        t.GetNetname(),
                        LineString([xy(t.GetStart()), xy(t.GetEnd())]),
                        pcb.ToMM(t.GetWidth()) / 2,
                        "track",
                    )
                )
        tree = STRtree([g for k, g, r, t in data])
        max_radius = max(v[2] for v in data)
        margin = 0.127
        pairs = defaultdict(list)
        for j, (net, g, r, kind) in enumerate(data):
            if kind != "track":
                continue
            for i in tree.query(g, predicate="dwithin", distance=r + max_radius + margin + 0.12):
                k, h, s, t = data[i]
                if net == k or (t == "track" and i <= j):
                    continue
                pairs[t].append((round(g.distance(h) - r - s, 7), net, k))
        report[name] = {
            t: {"closest_mm_and_nets": min(hits), "pairs_below_5mil": sum(gap < margin for gap, *_ in hits)}
            for t, hits in pairs.items()
        }
    return report


def review(board, prior, files):
    from resvg_py import svg_to_bytes

    bg = "#0d2030"
    views = [
        ("B", "JTAG / U16", ("USB_TDO_1V8", "JTAG_ISOLATE_N"), 121.95, 88, 4.65),
        ("B", "FT232H / U15", ("FT_TDI", "FT_TDO"), 119.75, 87.75, 3.6),
        ("B", "AUX_EN", ("AUX_EN",), 115.8, 109.25, 4.55),
        ("B", "USB-C / D4", ("USB_CC1", "USB_CC2"), 112.6, 76.1, 3.3),
    ]
    frames = []
    holes = "".join(
        f'<circle cx="{x}" cy="{y}" r="{pcb.ToMM(v.GetDrillValue()) / 2}"/>'
        for v in board.GetTracks()
        if isinstance(v, pcb.PCB_VIA)
        for x, y in [xy(v.GetPosition())]
    )
    for j, (n, caption, nets, x0, y0, w) in enumerate(views):
        x = 26 + j * 398
        frames.append(f'<text x="{x}" y="101" font-size="23">{n}   /   {caption}</text>')
        key = f"CAM/x61_accel-{n}_Cu.gbr"
        for i, cam in enumerate([prior, files]):
            plot = rfq.GerberFile.from_string(cam[key].decode("ascii"))
            original = plot.objects
            artwork = str(rfq.Tag("g", list(plot.svg_objects(fg="#60778c", bg=bg))))
            for net, color in zip(nets, ("#ffb65a" if i == 0 else "#4be8ce", "#fb8d9b")):
                plot.objects = [
                    o for o in original if isinstance(o, (rfq.Line, rfq.Flash)) and o.attrs.get(".N") == (net,)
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
        '<text x="26" y="46" font-size="32" font-weight="bold">X61   /   A3 NTC     Outer-layer routing</text>'
        '<text x="842" y="45">Gerber readback   /   CAD drill overlay   /   Same scale in each column</text>'
        + "".join(frames)
        + '<text x="26" y="1022">TDO duplicate leg removed</text>'
        '<text x="424" y="1022">TDI / TDO pad entries</text>'
        '<text x="822" y="1022">Enable fork removed</text>'
        '<text x="1220" y="1022" fill="#fb8d9b">CC2 shown in pink</text></g></svg>'
    )
    return svg_to_bytes(svg_string=svg, width=2442)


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
    report = json.loads(files["Checks/A3-NTC-outer-width.json"])
    report["environment"] = json.loads((work / "ground.json").read_bytes())
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["outer_spacing"] = clearances(board)
    for layer, margins in report["outer_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (layer, kind, dist)
    files["Drawings/A3-NTC-outer-width.png"] = review(board, prior, files)
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {"layer": layer, "threshold": key, "segments": info[key]["segments"], "total mm": info[key]["mm"]}
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    files["Checks/A3-NTC-outer-width.json"] = rfq.json_bytes(report)
    candidate = work / "candidate.zip"
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("render_a3_ntc_review.py")), candidate, output, "--cli", cli],
        check=True,
    )
    with ZipFile(source) as previous, ZipFile(output) as updated:
        for name in (
            "Checks/A3-NTC-C2-drill-web.csv",
            "Checks/A3-NTC-C2-section-samples.csv",
            "CAM/A3-NTC.ipc",
            "CAM/A3-via-in-pad.csv",
            f"Coupon/{rfq.NAME}.zip",
        ):
            assert previous.read(name) == updated.read(name), name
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
    environment(work)
    dc_compare(work)
    finalize(args.cli, work, output, source)
