"""Check thermal part placement against the released PCB's fixed copper."""
from math import dist

from audit_card_environment import drill_geometry, positive_copper, xy
import pcbnew as pcb
from shapely.affinity import rotate, scale, translate
from shapely.geometry import box
from shapely.strtree import STRtree

# An existing GND land beside a new GND land may ultimately be reused. The
# fixed-copper screen treats every foreign feature as an obstacle.
IGNORE_REPLACED = {'U42', 'C151', 'R167'}
VIA_PCIE_NETS = {'/HOST_RX_P', '/HOST_RX_N', '/HOST_TX_P', '/HOST_TX_N',
                 '/REFCLK_P', '/REFCLK_N', '/CLK_AC_P', '/CLK_AC_N'}
FIXED_PROBES = {
    'front_above_contact_keepout': (pcb.F_Cu, 0, (112.20, 113.00)),
    'rear_right_side': (pcb.B_Cu, 0, (127.70, 95.70)),
    'rear_minimum_obstacle_cell': (pcb.B_Cu, 90, (127.10, 96.30)),
    'rear_previous_sensor': (pcb.B_Cu, 0, (115.00, 100.00)),
}


def limits(rect):
    return tuple(pcb.ToMM(value) for value in
                 (rect.GetLeft(), rect.GetTop(), rect.GetRight(), rect.GetBottom()))


def fit(fp, name, side, copper, drills, courtyard, x_range, y_range):
    base = box(*limits(fp.GetCourtyard(pcb.F_Cu).BBox()))
    pads = [positive_copper(pad, pcb.F_Cu) for pad in fp.Pads() if pad.GetNumber()]
    if side == pcb.B_Cu:
        pads = [scale(shape, xfact=-1, origin=(0, 0)) for shape in pads]
    copper_idx = STRtree([shape for shape, _ in copper])
    drill_idx = STRtree([shape for shape, _ in drills])
    court_idx = STRtree([shape for shape, _ in courtyard])
    placements = []
    counts = {}
    for angle in (0, 90):
        body = rotate(base, angle, origin=(0, 0))
        rotated = [rotate(shape, angle, origin=(0, 0)) for shape in pads]
        valid = clear = 0
        for i in x_range:
            for j in y_range:
                x, y = i/10, j/10
                shell = translate(body, x, y)
                xmin, ymin, xmax, ymax = shell.bounds
                # Conservative envelope excludes the mounting area and the
                # assumed 5.60 mm mating zone from this comparison.
                if xmin < 100.1 or xmax > 129.9 or ymin < 83.8 or ymax > 115.35:
                    continue
                if len(court_idx.query(shell, 'dwithin', distance=.10)):
                    continue
                valid += 1
                lands = [translate(shape, x, y) for shape in rotated]
                overlaps = {int(i) for land in lands
                            for i in copper_idx.query(land, 'dwithin', distance=.125)}
                holes = {int(i) for land in lands
                         for i in drill_idx.query(land, 'dwithin', distance=.25)}
                clear += not overlaps and not holes
                distance = dist((x, y), (105.30, 103.57)) + .65*dist((x, y), (115., 100.))
                placements.append((len(holes), len(overlaps), distance, angle, (x, y)))
        counts[str(angle)] = {'clear_courtyard': valid, 'clear_fixed_lands_and_drills': clear}

    # Independent, named probes provide attribution for known geometry conflicts.
    points = {}
    for key, (layer, angle, at) in FIXED_PROBES.items():
        if layer != side:
            continue
        x, y = at
        shell = translate(rotate(base, angle, origin=(0, 0)), x, y)
        lands = [translate(rotate(shape, angle, origin=(0, 0)), x, y) for shape in pads]
        copper_conflicts = sorted({copper[i][1] for land in lands
                                   for i in copper_idx.query(land, 'dwithin', distance=.125)})
        hole_conflicts = sorted({drills[i][1] for land in lands
                                 for i in drill_idx.query(land, 'dwithin', distance=.25)})
        court_conflicts = sorted({courtyard[i][1] for i in court_idx.query(shell, 'dwithin', distance=.10)})
        points[key] = {'xy_mm': at, 'degrees': angle, 'courtyard_conflicts': court_conflicts,
                       'copper_conflicts': copper_conflicts, 'hole_conflicts': hole_conflicts,
                       'direct_pcie_or_refclk_conflicts': sorted(VIA_PCIE_NETS & set(copper_conflicts))}
    best = min(placements) if placements else None
    if best:
        best = {'drill_features_below_clearance': best[0], 'copper_features_below_clearance': best[1],
                'rotation_deg': best[3], 'center_mm': best[4]}
    return {'layer': name, 'grid_counts': counts, 'fewest_obstacles': best, 'points': points}


def check_positions(board_path, land):
    board = pcb.LoadBoard(str(board_path))
    fp = pcb.FootprintLoad(str(land.parent), land.stem)
    lands = {pad.GetNumber(): pad for pad in fp.Pads() if pad.GetNumber()}
    for pin in range(1, 9):
        pad = lands[str(pin)]
        assert xy(pad.GetSize()) == (.5, .25) and not pad.IsFlipped()
        at = (-.95, -.75 + (pin-1)*.50) if pin <= 4 else (.95, .75 - (pin-5)*.50)
        assert xy(pad.GetPosition()) == at
    assert xy(lands['9'].GetSize()) == (.9, 1.6)
    paste = [p for p in fp.Pads() if not p.GetNumber()]
    assert sorted(xy(p.GetPosition()) for p in paste) == [(0, -.45), (0, .45)]
    assert all(xy(p.GetSize()) == (.9, .7) and not p.IsOnCopperLayer() for p in paste)
    obstacles = [(item, item.GetNetname()) for item in board.GetTracks()
                 if item.GetNetname() != 'THERMAL_FAULT_H']
    groups, drills = [], []
    for component in board.GetFootprints():
        if component.GetReference() not in IGNORE_REPLACED:
            obstacles.extend((pad, f'{pad.GetNetname()} {component.GetReference()}.{pad.GetNumber()}')
                             for pad in component.Pads() if pad.IsOnCopperLayer())
    for item, name in obstacles:
        hole = drill_geometry(item)
        if not hole.is_empty:
            drills.append((hole, name))
    for side in (pcb.F_Cu, pcb.B_Cu):
        copper = []
        for item, name in obstacles:
            if item.IsOnLayer(side):
                shape = positive_copper(item, side)
                if not shape.is_empty:
                    copper.append((shape, name))
        courtyard = [(box(*limits(shape.BBox())), part.GetReference()) for part in board.GetFootprints()
                     if part.GetReference() not in IGNORE_REPLACED
                     and (shape := part.GetCourtyard(side)).OutlineCount()]
        groups.append(fit(fp, board.GetLayerName(side), side, copper, drills, courtyard,
                          range(1012, 1290), range(850, 1150)))
    return {'board_layers': board.GetCopperLayerCount(), 'grid_step_mm': .10, 'bounds_mm': [100.1, 83.8, 129.9, 115.35],
            'clearance_mm': {'courtyard': .10, 'copper': .125, 'drill': .25},
            'replacement_footprints_omitted': sorted(IGNORE_REPLACED),
            'refill_and_full_board_drc': False, 'layers': groups}
