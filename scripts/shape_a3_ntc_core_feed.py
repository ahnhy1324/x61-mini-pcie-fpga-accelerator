"""Rebuild the central In2 feed on the A3 NTC core rail."""

import pcbnew as pcb

from route_card_a3 import fill_zones_guarded
from shape_a3_ntc_aux_feed import inspect_feed, load_source, replace_feed


NET = 'CORE_1V1'
LAYER = 'In2.Cu'
OLD = (
    (117.299999, 97.7), (117.199999, 97.8), (117.099999, 97.9), (117.0, 98.0),
    (116.73, 98.27), (116.73, 100.93), (117.0, 101.2), (116.991346, 101.393269),
    (116.887499, 101.497116), (116.887499, 103.712499),
)
OLD_WIDTHS = (.80, .60, .60, .60, 1.08, .40, .80, 1.00, 1.00)
NEW = (OLD[0], (116.73, 98.269999), (116.73, 100.93), (117.0, 101.2),
       (117.0, 101.384998), (116.887499, 101.497499), OLD[-1])
WIDTH = .80
ZONE_PREFIX = 'CORE_1V1 In2.Cu shaped feed 1.'
POURS = (
    ((116.24, 98.43), (116.46, 98.21), (116.92, 98.21), (117.24, 98.53),
     (117.24, 100.62), (117.02, 100.84), (116.44, 100.84), (116.20, 100.60), (116.20, 98.47)),
    ((116.41, 101.75), (116.66, 101.50), (117.09, 101.50), (117.37, 101.78),
     (117.37, 103.54), (117.15, 103.76), (116.63, 103.76), (116.41, 103.54)),
)


def stage(work, source):
    path, project, settings, board = load_source(work, source)
    replace_feed(board, NET, LAYER, OLD, OLD_WIDTHS, NEW, WIDTH, POURS, ZONE_PREFIX, .34)
    fill_zones_guarded(board)
    pcb.SaveBoard(str(path), board)
    project.write_bytes(settings)


def inspect(board):
    return inspect_feed(board, NET, LAYER, OLD_WIDTHS, NEW, WIDTH, POURS, ZONE_PREFIX)
