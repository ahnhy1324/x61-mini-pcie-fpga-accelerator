"""Update A3 NTC from the 38ae35d RFQ. Use KiCad Python and separate work and output paths."""

import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_returns as routed
import build_a3_ntc_ring_margin as prev
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from audit_card_environment import xy
from build_a3_ntc_outer_width import clearances
from build_a3_ntc_vin import throat
from check_a3_ntc_west_dc import solve_sheet
from route_card_a3 import fill_zones_guarded
from shape_a3_ntc_aux_feed import load_source

# All positions in CAD mm before moving. Layer 0 is front and 7 is back.
EXPAND = {
    (100.9, 88.2): {7: 0.378},
    (102.94, 106.7): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (103.16, 93.67): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (103.2, 106.05): {0: 0.378, 3: 0.378},
    (103.425, 106.85): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (103.49, 94.06): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (103.95, 90.15): {4: 0.428},
    (104.125, 111.6): {3: 0.378, 6: 0.378},
    (104.575, 114.225): {7: 0.378},
    (104.9, 92.3): {5: 0.378, 7: 0.378},
    (104.95, 100.55): {1: 0.378, 3: 0.378, 6: 0.378},
    (105.1, 87.025): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (105.19, 78.975): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (105.8375, 92.35): {3: 0.378, 5: 0.378},
    (106.75, 103.6): {1: 0.428, 7: 0.428},
    (106.8, 92.78): {0: 0.378, 3: 0.378, 7: 0.378},
    (106.85, 97.26): {3: 0.378, 4: 0.378, 6: 0.378},
    (106.94, 92.06): {0: 0.378, 4: 0.378},
    (107.269646, 114.886994): {
        0: 0.378,
        1: 0.378,
        2: 0.378,
        3: 0.378,
        4: 0.378,
        5: 0.378,
        6: 0.378,
        7: 0.378,
    },
    (107.4, 114.4): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (107.6, 115.3): {0: 0.428, 1: 0.428, 2: 0.428, 3: 0.428, 4: 0.428, 5: 0.428, 6: 0.428, 7: 0.428},
    (107.7, 113.1): {2: 0.378},
    (107.78, 112.35): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (108.55, 86.425): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (108.7, 91.025): {3: 0.378},
    (109.435, 106.35): {1: 0.378, 5: 0.378, 6: 0.378},
    (110.55, 79.98): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (110.7, 77.275): {2: 0.378, 3: 0.378},
    (111.34, 82.5): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (111.8, 82.7): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (112.15, 110.2): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (112.2, 110.7): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (112.5, 112.585): {1: 0.378, 2: 0.378},
    (114.725, 117.775): {1: 0.378, 3: 0.378, 6: 0.378},
    (115, 104.76): {0: 0.378, 1: 0.378, 5: 0.378},
    (116, 110.55): {1: 0.378, 4: 0.378, 6: 0.378},
    (116.2, 115.45): {0: 0.428, 1: 0.428, 2: 0.428, 3: 0.428, 4: 0.428, 5: 0.428, 6: 0.428, 7: 0.428},
    (116.298396, 91.693853): {0: 0.428, 3: 0.428},
    (116.5, 108.7): {1: 0.378, 5: 0.378, 6: 0.378},
    (117.8, 116.3): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (118.715779, 82.108655): {5: 0.428},
    (119, 108): {0: 0.428, 1: 0.428, 2: 0.428, 3: 0.428, 4: 0.428, 5: 0.428, 6: 0.428, 7: 0.428},
    (119.3, 89.8): {7: 0.378},
    (119.8, 94.4): {2: 0.378},
    (120.6, 95.2): {7: 0.378},
    (120.875, 79.05): {3: 0.378},
    (121.4, 95.2): {7: 0.378},
    (121.91, 84.19): {0: 0.43, 1: 0.43, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43, 6: 0.43, 7: 0.43},
    (122.725, 114.425): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (123.38, 99.65): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (123.412499, 107.85): {0: 0.428, 6: 0.428},
    (124, 116.825): {5: 0.378},
    (124.4, 88.09): {2: 0.378, 5: 0.378},
    (124.775, 85.875): {5: 0.378},
    (125.14, 92.68): {3: 0.378},
    (125.375, 99.4): {5: 0.378, 6: 0.378},
    (126.125, 94.8): {0: 0.378, 2: 0.378},
    (126.45, 101.9): {0: 0.378},
    (128.625, 111.4): {0: 0.378, 1: 0.378, 2: 0.378, 3: 0.378, 4: 0.378, 5: 0.378, 6: 0.378, 7: 0.378},
    (129.3, 102.22): {0: 0.378, 2: 0.378},
}
# Existing, tented through holes only. Critical supply and return vias keep their bores.
REDUCE = {
    (100.857316, 99.07612),
    (100.8876, 89.0749),
    (101.0125, 113),
    (101.190779, 102.658655),
    (101.5, 93.837499),
    (101.9125, 104.96),
    (101.956146, 102.960896),
    (102.34211, 113.554327),
    (102.65, 106.15),
    (102.825, 88.575),
    (103.57961, 102.614327),
    (103.766072, 86.434628),
    (104.58, 87.25),
    (104.65, 76.1),
    (105.067016, 86.486169),
    (105.072499, 89),
    (105.185672, 87.770389),
    (105.299999, 110.095),
    (105.299999, 111.055),
    (106.35, 104.065),
    (106.399999, 108.1275),
    (106.47, 72.85),
    (106.6, 93.85),
    (106.870389, 109.540672),
    (107.2, 115.7),
    (107.73, 110.682889),
    (107.8, 102.4),
    (107.8, 106.4),
    (108, 115.7),
    (109.035896, 86.203853),
    (109.4, 107.2),
    (109.625, 108.4),
    (110.2, 94.399999),
    (110.2, 107.2),
    (110.375, 90.61),
    (110.425, 108.4),
    (110.498528, 79.448528),
    (110.8, 108.82),
    (111.0125, 94.4),
    (111.6, 108.82),
    (112.443853, 91.164103),
    (112.6, 92.8),
    (114.25, 77.13),
    (114.349999, 107.75),
    (114.723396, 91.693853),
    (115.2, 116.85),
    (115.2, 117.449999),
    (115.2, 118.05),
    (115.25, 77.13),
    (115.25, 77.7),
    (115.920685, 113.565685),
    (116, 116.85),
    (116.3, 117.75),
    (116.6, 115.85),
    (117.4, 116.65),
    (117.670389, 111.625672),
    (118.06, 108.1),
    (118.2, 100.8),
    (118.6, 108.4),
    (118.820389, 77.715672),
    (118.994365, 100.804365),
    (119.4, 108.4),
    (120.45461, 89.854327),
    (120.7, 108.14),
    (120.806146, 82.014103),
    (120.9, 74.2875),
    (121.2125, 113.08),
    (121.3, 82.975),
    (121.337016, 73.951169),
    (121.399999, 94.4),
    (121.399999, 106.4),
    (122.22, 84.66),
    (122.35, 114.81),
    (122.601602, 108.856146),
    (122.915249, 114.9175),
    (123.11, 107.25),
    (123.45922, 109.403844),
    (123.51, 84.16),
    (123.6725, 79.399999),
    (123.85, 89.01),
    (124.060896, 84.781146),
    (124.157889, 76.295672),
    (124.335819, 103.884025),
    (124.54, 81.99),
    (124.7, 76.1),
    (124.9, 79.725),
    (125.5, 94.25),
    (125.699999, 88.79),
    (125.699999, 89.75),
    (125.779102, 108.506146),
    (126, 116),
    (127.139102, 84.168853),
    (127.274025, 79.33918),
    (127.45, 78.8),
    (127.75, 78.06),
    (128.05, 79.64),
    (128.234327, 98.420389),
    (128.757889, 107.035672),
    (128.9375, 110.97),
    (129, 102.99),
    (129.025, 91.6),
    (129.3, 106.4),
}
MOVES = {
    (116.298396, 91.693853): (116.312, 91.702),
    (102.94, 106.7): (102.92, 106.7),
    (112.2, 110.7): (112.2, 110.72),
    (119.3, 89.8): (119.31, 89.8),
    (118.715779, 82.108655): (118.671, 82.153434),
    (106.94, 92.06): (106.94, 92.042),
    (106.8, 92.78): (106.8, 92.797),
    (109.435, 106.35): (109.417, 106.368),
    (103.16, 93.67): (103.15, 93.67),
    (111.34, 82.5): (111.315, 82.5),
    (124.4, 88.09): (124.4, 88.11),
    (107.6, 115.3): (107.6, 115.32),
    (104.575, 114.225): (104.592, 114.208),
    (107.269646, 114.886994): (107.256, 114.904),
    (129.3, 102.22): (129.304, 102.224),
}
# Each entry replaces one connected chain between its two original endpoints.
TRACES = [
    ["B", "IO_1V8", 0.127, [(106.55, 103.19), (106.33, 103.41), (106.33, 104.045), (106.35, 104.065)]],
    ["F", "USB_FT_RESET_N", 0.127, [(113.4, 91.65), (113.77, 91.28), (118.08, 91.28), (119, 92.2)]],
    ["In3", "FT_PWREN_N", 0.1016, [(115.4, 91.1), (115.915, 91.615), (115.915, 91.865), (117.35, 93.3)]],
    [
        "In5",
        "USB_SLEEP_N",
        0.1016,
        [(118.175, 82.075), (118.5, 81.75), (118.89, 81.75), (119.425, 82.285), (119.425, 82.775)],
    ],
    [
        "F",
        "AUX_GROUP_OK",
        0.1016,
        [(123.4, 108.45), (123.815, 108.035), (123.815, 106.035), (125.725, 104.125)],
    ],
    [
        "In4",
        "/debug/PG_BUF",
        0.1016,
        [
            (103, 89.4),
            (103, 89.77),
            (104.93, 91.7),
            (106.39, 91.7),
            (106.43, 91.66),
            (108.06, 91.66),
            (108.1, 91.7),
        ],
    ],
    [
        "In5",
        "/debug/LED_PG_K",
        0.1016,
        [(103.1125, 76.85), (104.79, 78.5275), (104.79, 79.24), (107.8, 82.25)],
    ],
    [
        "In2",
        "USB_JTAG_SELECT",
        0.125,
        [(116.325, 113.75), (115.78, 114.295), (115.78, 115.63), (116.5, 116.35)],
    ],
    [
        "In5",
        "USB_MAIN_3V3",
        0.3,
        [(117.938888, 107.611111), (118.68, 107.611111), (119.23, 107.061111), (119.25, 107.061111)],
    ],
    [
        "In2",
        "USB_JTAG_SELECT",
        0.1016,
        [
            (107.269646, 114.886994),
            (107.635, 114.904),
            (107.795, 114.744),
            (107.795, 114.19),
            (107.3, 113.695),
            (107.3, 112.935),
            (107.51, 112.725),
            (108.205, 112.725),
            (108.49, 112.44),
        ],
    ],
    [
        "In5",
        "PROGRAM_N",
        0.1016,
        [(109.4, 105.1), (109.803, 105.503), (109.803, 106.511), (109.514, 106.8), (109, 106.8)],
    ],
    ["In5", "JTAG_TMS", 0.1016, [(112.745, 104.8), (113.16, 104.385), (116.14, 104.385), (118.9, 101.625)]],
    ["In3", "SLOT_3V3", 1, [(113.35, 117.334616), (113.91, 117.894616), (113.91, 118.542), (114.268, 118.9)]],
    ["In4", "CORE_GROUP_OK", 0.1016, [(115.2, 110.8425), (115.2, 110.8125), (116.0125, 110), (117.85, 110)]],
    ["B", "GND", 0.15, [(121, 94.8), (121, 95.64)]],
    [
        "In5",
        "SENSE_CORE_1V1",
        0.125,
        [(125.48, 98.39), (125.765, 98.675), (125.765, 101.015), (125.32, 101.46)],
    ],
    ["In3", "USB_AUX3V3", 0.18, [(107.85, 91.5), (108.81, 91.5), (109.21, 91.1), (110.65, 91.1)]],
    ["In3", "USB_AUX3V3", 0.18, [(108.6, 77.6), (109.79, 77.6), (110.79, 76.6), (110.8, 76.6)]],
    ["F", "USB_AUX3V3", 0.16, [(126, 94.14), (126, 94.35), (125.65, 94.7), (125.08, 94.7)]],
    ["In2", "IO_1V8", 0.48, [(104.58, 87.25), (104.45, 87.12), (104.45, 86.25), (105.45, 85.25)]],
    ["In3", "IO_1V8", 0.48, [(121.418646, 78.889103), (122.699999, 77.60775), (122.699999, 75.969999)]],
    ["In5", "INPUT_OK", 0.125, [(103.16, 93.67), (103.6175, 93.2025), (103.6175, 92.1075)]],
    ["In3", "AUX_EN", 0.125, [(112.2, 110.7), (112.61, 111.13), (120.2125, 111.13)]],
    ["F", "AUX_EN", 0.127, [(112.2, 110.7), (112.46, 110.72), (112.665, 110.925)]],
    [
        "In2",
        "/configuration/SPI_IO0",
        0.125,
        [(110.65, 109.825), (110.68, 109.795), (112.67, 109.795), (112.825, 109.95)],
    ],
    [
        "In4",
        "SENSE_SERDES_2V5",
        0.125,
        [(112.066, 108.724), (112.066, 109.558), (113.08, 110.572), (113.08, 110.67)],
    ],
    ["In3", "USB_JTAG_SELECT", 0.1016, [(107.005, 114.55), (107.256, 114.801), (107.269646, 114.886994)]],
    ["F", "USB_MAIN_FAULT_N", 0.127, [(107.43, 91.151), (107.43, 91.552), (106.94, 92.06)]],
    ["B", "USB_MAIN_FAULT_N", 0.127, [(106.6875, 91.7), (106.6875, 91.7895), (106.94, 92.06)]],
    ["F", "/debug/DONE_BUF", 0.127, [(106.8, 92.78), (106.18, 93.417), (106.18, 94.93)]],
    ["B", "GND", 0.15, [(107.497, 92.513), (107.2, 92.81), (107.2, 93.15), (106.5, 93.85)]],
    [
        "In5",
        "USB_MAIN_FAULT_N",
        0.125,
        [
            (104.3125, 92),
            (104.405, 91.9075),
            (105.05, 91.9075),
            (105.445, 92.3025),
            (105.445, 92.525),
            (105.66, 92.74),
            (106.015, 92.74),
            (106.405, 92.35),
            (106.632, 92.35),
            (106.94, 92.06),
        ],
    ],
    [
        "B",
        "USB_MAIN_EN",
        0.127,
        [
            (104.9125, 91.7),
            (104.9125, 91.845),
            (104.985, 91.9175),
            (105.0775, 91.9175),
            (105.2, 92.04),
            (105.5275, 92.04),
            (105.8375, 92.35),
        ],
    ],
    [
        "In3",
        "AUX_GROUP_OK",
        0.125,
        [(104.9, 92.3), (105.34, 92.74), (106.185, 92.74), (106.635, 93.19), (108.5, 93.19)],
    ],
    ["In2", "JTAG_TDO", 0.125, [(109.435, 106.35), (109.417, 105.968), (109.737, 105.648)]],
    ["F", "GND", 0.15, [(111.34, 81.9), (111.34, 82.475), (111.34, 82.5)]],
    ["B", "RAW_2V5", 0.5, [(100.8876, 89.0749), (101.75, 88.2125)]],
    ["In3", "USB_FT3V3", 0.18, [(102.65, 106.15), (102.78, 106.02), (102.78, 105.49), (103.17, 105.1)]],
    [
        "In3",
        "DONE",
        0.1016,
        [
            (102.94, 106.7),
            (103.02, 106.7),
            (103.3, 106.42),
            (103.55, 106.42),
            (103.59, 106.38),
            (104.205, 106.38),
            (104.9, 107.075),
        ],
    ],
    [
        "In3",
        "IO_OK",
        0.1016,
        [(103.464, 111.314), (103.737, 111.587), (103.737, 112.027), (104.297, 112.587)],
    ],
    [
        "B",
        "/debug/PG_BUF",
        0.127,
        [(103.86, 113.65), (104.198, 113.988), (104.198, 114.707), (104.13, 114.775)],
    ],
    ["In3", "ALL_RAILS_OK", 0.125, [(104.85, 99.225), (104.56, 99.515), (104.56, 100.71), (104.9, 101.05)]],
    ["In3", "/debug/PG_BUF", 0.1016, [(105.95, 97.3), (106.37, 96.88), (107.88, 96.88), (109.4, 98.4)]],
    ["In4", "AUX_2V5", 0.46, [(106.19, 97.39), (106.5, 97.7)]],
    ["In4", "USB_AUX3V3", 0.27, [(122.9, 113.95), (123.306146, 114.356146)]],
    ["B", "SENSE_TX_1V1", 0.1016, [(124.15, 99), (124.15, 99.43), (123.53, 100.05), (123.53, 101.71)]],
    ["In5", "IO_OK", 0.125, [(123.05, 116.7), (123.32, 116.43), (125.03, 116.43), (125.25, 116.65)]],
    [
        "In5",
        "USB_TCK_1V8_SRC",
        0.125,
        [(123.75, 85.6), (124.375, 86.225), (124.6, 86.225), (125.3, 86.925), (125.8, 86.925)],
    ],
    ["F", "JTAG_TDO", 0.127, [(126.58, 103.765), (126.58, 102.32), (127.57, 101.33), (127.57, 99.79)]],
    [
        "In2",
        "USB_SLEEP_N",
        0.1016,
        [(128.884999, 101.89), (128.884999, 102.332), (129.425, 102.872001), (129.425, 103.2)],
    ],
    [
        "In3",
        "/debug/LED_PG_K",
        0.125,
        [(106.525, 91.425), (106.745, 91.645), (107.545, 91.645), (108.1, 92.2)],
    ],
    ["F", "IO_1V8", 0.16, [(129.074999, 101.875), (128.815, 102.134999), (128.815, 102.805), (129, 102.99)]],
]


def stage(test, source):
    path, pro, conf, board = load_source(test, source)
    pcb.KIID.SeedGenerator(3183501)
    assert not (set(MOVES) | set(EXPAND)) & REDUCE
    prev.revise(board, EXPAND, TRACES, MOVES)
    prev.move(board, MOVES)
    found = set()
    for via in board.GetTracks():
        if not isinstance(via, pcb.PCB_VIA):
            continue
        at = xy(via.GetPosition())
        if at in REDUCE:
            assert via.GetDrillValue() == 200000
            via.SetDrill(150000)
            found.add(at)
    assert found == REDUCE
    # Restore the In1 return beneath KELVIN_SERDES_1V1 at the enlarged supply land.
    prev.window(board, 1, "USB main via at Kelvin crossing", (106.18, 102.78, 107.45, 104.15), 0.16, 0.15, 4)
    fill_zones_guarded(board)
    pcb.SaveBoard(str(path), board)
    pro.write_bytes(conf)
    return path


def native(cli, source, work):
    prev.native(
        cli,
        source,
        work,
        stage_board=stage,
        moves=MOVES,
        expand=EXPAND,
        reduce_drill=REDUCE,
        report_name="via-finish",
        prerequisite="ring-margin",
    )


def validate(cli, work, step_python, source):
    prev.validate(cli, work, step_python, source, report_name="via-finish", changed_drills=len(REDUCE))


def check_dc(board, path, net, area):
    sources, targets, loads = prev.rails(board)[net]
    model = solve_sheet(board, path, net, sources, targets, area, loads=loads)
    return {
        "sources": sources,
        "targets": targets,
        "loads_A": loads,
        "max_triangle_mm2": area,
        "drop_mV": (model["matrix"] @ loads).round(7).tolist(),
        "barrels": model["barrels"],
        "residual_A": model["residual"],
    }


def dc_compare(work):
    result = {}
    for label, path in [("previous", work / "previous.kicad_pcb"), ("revised", work / "base" / rfq.PCB)]:
        board = pcb.LoadBoard(str(path))
        for net in prev.rails(board):
            result.setdefault(net, {})[label] = [check_dc(board, path, net, area) for area in (0.08, 0.02)]
    (work / "dc.json").write_bytes(rfq.json_bytes(result))


def screen_environment(work, *, expected_changes=3):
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
        *[
            sorted(
                case["switch_to_sensitive_clearance"],
                key=lambda item: (item["net1"], item["net2"], item["layer"]),
            )
            for case in (previous, updated)
        ],
        strict=True,
    ):
        if a != b:
            assert all(a[k] == b[k] for k in ("net1", "net2", "layer"))
            assert b["edge_clearance_mm"] > 18 and b["net2"].startswith("SENSE_")
            switches.append([a, b])
    assert len(switches) == expected_changes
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
        for name in [
            loss,
            "raw_centerline_without_plane_mm",
            "comparison_window_coverage_fraction",
            "comparison_window_without_plane_mm2",
        ]:
            row[name] = [a[name], b[name]]
        checks.append(row)
    assert len(checks) == 61
    return {"switch_changes": switches, "unchanged": same, "windows": checks}


LAYOUT = (
    "Via lands and bores",
    [
        ("F", "REFCLK", ("/REFCLK_N", "/REFCLK_P"), 106.54, 114.47, 2.12),
        ("In3", "VIN", ("VIN_PROTECTED", "DONE"), 102.14, 105.12, 2.12),
        ("In4", "Fault", ("USB_MAIN_FAULT_N", "/debug/PG_BUF"), 105.91, 91, 2.12),
        ("In5", "Core", ("CORE_1V1", "USB_SLEEP_N"), 117.64, 81.04, 2.12),
    ],
    [
        "Two 0.15 mm signal bores",
        "U1 supply and DONE clearance",
        "0.378 mm land on In4",
        "0.20 mm bore retained",
    ],
)


def sync_evidence(work, files, report, board, *, feed=False):
    """Derive the RFQ overview and reference CSV from this artwork, not the early SPI comparison."""
    from collections import Counter
    from math import dist

    from check_a3_drill_envelope import foreign_copper
    from check_a3_ntc_routes import high_speed

    old = high_speed(pcb.LoadBoard(str(work / "previous.kicad_pcb")))
    new = high_speed(board)
    expected = Counter()
    for key in old.elements():
        if key[0] == "via" and not feed:
            assert key[4:6] == (400000, 200000)
            key = (*key[:5], 150000, *key[6:])
        expected[key] += 1
    assert new == expected and sum(new.values()) == 188 and sum((old - new).values()) == (0 if feed else 19)
    config_name = "Checks/A3-NTC-configuration.json"
    config = json.loads(files[config_name])
    config.pop("high_speed_route_objects_matched_to_spi", None)
    config.update(
        high_speed_tracks_unchanged_vs_previous_ntc=169,
        high_speed_via_bores_reduced=19,
        high_speed_via_design_diameter_mm=0.15,
        current_artwork_check="Checks/A3-NTC-via-finish.json",
    )
    if feed:
        config["high_speed_via_bores_unchanged_vs_previous_ntc"] = config.pop("high_speed_via_bores_reduced")
        config["current_artwork_check"] = "Checks/A3-NTC-usb-feed.json"
    files[config_name] = rfq.json_bytes(config)

    # Count inner copper independently. The full-site CSV includes F and B too.
    layers = [(l, board.GetLayerName(l)) for l in board.GetEnabledLayers().CuStack()]
    table = rfq.records(files[rfq.ALL_VIAS])

    def position(row):
        return float(row["CAD x mm"]), float(row["CAD y mm"])

    targets = {position(r): r["net"] for r in table}
    inner = foreign_copper(board, layers[1:-1], targets, search_radius=12)
    sites = []
    for row in table:
        at = position(row)
        cam = float(row["CAM x mm"]), -float(row["CAM y mm"])
        separation, layer, net, _ = inner[at]
        gap = separation - (float(row["design d mm"]) + 0.032) / 2 - dist(at, cam)
        sites.append(
            {
                "CAD x mm": at[0],
                "CAD y mm": at[1],
                "net": row["net"],
                "Type VII": row["Type VII"],
                "layer": layer,
                "foreign net": net,
                "gap mm": round(gap, 8),
            }
        )
    case = report["ring_screen"][1]
    limits = [r for r in sites if r["gap mm"] < 0.2286]
    assert len(limits) == case["inner_hole_to_foreign_copper"][-1]["count"] == (0 if feed else 7)
    assert sum(r["Type VII"] == "True" for r in limits) == (0 if feed else 2)
    assert min(r["gap mm"] for r in sites) == case["minimum_inner_hole_to_foreign_copper_mm"]
    report["inner_9mil_at_plus_32um"] = limits
    file = "Checks/A3-NTC-inner-clearance.csv"
    if feed:
        # Retain the complete site table and both nets for the seven prior exceptions.
        baseline = {position(r): r for r in rfq.records(files[file])}
        assert len(baseline) == 7
        for site in sites:
            old_site = baseline.get(position(site), {})
            for key in ["layer", "foreign net", "gap mm"]:
                site["prior exception " + key] = old_site.get(key, "")
        assert sum(bool(r["prior exception layer"]) for r in sites) == 7
        limits = sorted(sites, key=lambda r: (r["gap mm"], position(r)))
    files[file] = rfq.csv_bytes(list(limits[0]), limits)

    compared = []
    for row in report["environment"]["windows"]:
        gap = row["centerline_gap_outside_explicit_launches_mm"]
        area = row["comparison_window_without_plane_mm2"]
        compared.append(
            {
                "Net": row["net"],
                "Layer": row["signal_layer"],
                "Reference": row["reference_layer"],
                "CenterlineGapBeforeMM": gap[0],
                "CenterlineGapAfterMM": gap[1],
                "WindowGapBeforeMM2": area[0],
                "WindowGapAfterMM2": area[1],
            }
        )
    assert len(compared) == 61
    files["Checks/kelvin-reference-comparison.csv"] = rfq.csv_bytes(list(compared[0]), compared)


def finalize(cli, work, output, source):
    import sys

    with ZipFile(work / "checked.zip") as archive:
        files = {k: archive.read(k) for k in archive.namelist()}
    with ZipFile(source) as archive:
        prior = {k: archive.read(k) for k in archive.namelist() if k.startswith("CAM/")}
        assert archive.read(rfq.PCB) == (work / "previous.kicad_pcb").read_bytes()
    path = work / "base" / rfq.PCB
    assert files[rfq.PCB] == path.read_bytes()
    board = pcb.LoadBoard(str(path))
    report = json.loads(files["Checks/A3-NTC-via-finish.json"])
    report["environment"] = screen_environment(work)
    sync_evidence(work, files, report, board)
    report["pcie"], report["angles_nm"] = routed.verify_routes(work, board)
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert len(report["dc_85C"]) == 14
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["single_layer_via_groups"] = prev.retain_groups(
        source, work / "checked.zip", board, pcb.LoadBoard(str(work / "previous.kicad_pcb")), MOVES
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
    assert report["ring_screen"][1]["via_annular_ring"][0]["count"] == 0
    assert report["tool_counts"] == {"0.15": 348, "0.2": 309}
    for area in range(2):
        changed = [
            v
            for net in report["dc_85C"].values()
            for v in net["revised"][area]["barrels"]
            if tuple(v["xy_mm"]) in REDUCE
        ]
        assert len(changed) == 35 and max(v["peak_A"] for v in changed) < 0.151
    report["outer_spacing"] = clearances(board)
    for layer, margins in report["outer_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (
                layer,
                kind,
                dist,
            )
    files["Drawings/A3-NTC-via-finish.png"] = prev.review(
        board, prior, files, pcb.LoadBoard(str(work / "previous.kicad_pcb")), layout=LAYOUT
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
    files["Checks/A3-NTC-via-finish.json"] = rfq.json_bytes(report)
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
            "CAM/x61_accel-PTH.drl",
            "CAM/A3-NTC.ipc",
            "Checks/A3-NTC-drill-changes.csv",
            f"Coupon/{rfq.NAME}.zip",
        ):
            assert previous.read(name) != updated.read(name), name
        assert previous.read("Checks/A3-NTC-C2-drill-web.csv") != updated.read(
            "Checks/A3-NTC-C2-drill-web.csv"
        )
        for k in ("Checks/A3-NTC-C2-section-samples.csv", "CAM/A3-via-in-pad.csv", "CAM/x61_accel-NPTH.drl"):
            if k.endswith(".drl"):
                assert rfq.drill_positions(updated.read(k)) == rfq.drill_positions(previous.read(k))
            else:
                assert updated.read(k) == previous.read(k)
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
