"""Replace one A3 NTC In5 AUX_2V5 feed with a constant-width route and pours."""

from itertools import pairwise
from zipfile import ZipFile

import pcbnew as pcb
from shapely import LineString, Polygon, union_all

from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from build_a3_ntc_rfq import PCB
from route_card_a3 import fill_zones_guarded, pad_keys, track_key


NET = 'AUX_2V5'
LAYER = 'In5.Cu'
OLD = (
    (107.8, 102.4), (107.939999, 102.339999), (108.079999, 102.279999), (108.349473, 102.010526),
    (108.48421, 101.875789), (109.023157, 101.336842), (109.157894, 101.202105),
    (109.292631, 101.067368), (110.235789, 100.12421), (110.370526, 99.989473),
    (110.639999, 99.719999), (110.639999, 99.523076), (110.639999, 98.932307),
    (110.639999, 98.735384), (110.639999, 98.144615), (110.639999, 97.947692),
    (110.639999, 97.750769), (110.639999, 97.553846), (110.639999, 97.16),
    (111.273333, 96.526666), (111.4, 96.4),
)
OLD_WIDTHS = (.8, .6, .6, .3, .18, .3, .6, 1., .8, .6, .3, .18, .3, .18, .3, .5, .8, 1., 1., .8)
NEW = (OLD[0], (107.98, 102.4), (110.68, 99.70), (110.68, 97.12), OLD[-1])
WIDTH = .22
ZONE_PREFIX = 'AUX_2V5 In5.Cu west feed '
POURS = (
    ((107.55, 102.23), (107.68, 102.10), (108.02, 102.10), (108.17, 101.95), (108.31, 102.09),
     (108.12, 102.28), (108.12, 102.66), (107.61, 102.66), (107.55, 102.60)),
    ((109.07, 101.25), (109.07, 101.04), (110.02, 100.09), (110.02, 99.93), (110.48, 99.47),
     (110.76, 99.47), (110.86, 99.57), (110.86, 99.93), (110.52, 100.27), (110.36, 100.27),
     (109.38, 101.25)),
    ((110.42, 97.71), (110.42, 96.96), (110.94, 96.44), (110.94, 96.24), (111.15, 96.03),
     (111.60, 96.03), (111.69, 96.12), (111.69, 96.55), (111.36, 96.88), (111.16, 96.88),
     (110.89, 97.15), (110.89, 97.55), (110.73, 97.71)),
)


def coordinates(point):
    return pcb.VECTOR2I(*map(pcb.FromMM, point))


def octilinear(points):
    for a, b in pairwise(points):
        dx, dy = (abs(v - w) for v, w in zip(a, b, strict=True))
        assert max(dx, dy) > 0 and min(dx, dy, abs(dx - dy)) < 1e-7, (a, b)


def load_source(work, source):
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if not name.endswith('/') and name.startswith(('Hardware/Card/', 'review/3d/vendor/')):
                archive.extract(name, work)
    path = work / PCB
    project = path.with_suffix('.kicad_pro')
    settings = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    return path, project, settings, pcb.LoadBoard(str(path))


def replace_feed(board, net_name, layer_name, old_points, old_widths, new_points, width, pours,
                 zone_prefix, minimum_thickness, *, priority=0):
    layer = board.GetLayerID(layer_name)
    fixed_pads = pad_keys(board)
    old = {frozenset(pair): value for pair, value in zip(pairwise(old_points), old_widths, strict=True)}
    removed = {frozenset((xy(item.GetStart()), xy(item.GetEnd()))): item for item in board.GetTracks()
               if item.Type() == pcb.PCB_TRACE_T and item.GetLayer() == layer and item.GetNetname() == net_name
               and frozenset((xy(item.GetStart()), xy(item.GetEnd()))) in old}
    assert {ends: pcb.ToMM(item.GetWidth()) for ends, item in removed.items()} == old
    for item in removed.values():
        board.Delete(item)
    retained = {item.m_Uuid.AsString(): track_key(item) for item in board.GetTracks()}

    net = board.FindNet(net_name)
    octilinear(new_points)
    new_ids = set()
    for a, b in pairwise(new_points):
        item = pcb.PCB_TRACK(board)
        item.SetLayer(layer)
        item.SetNet(net)
        item.SetStart(coordinates(a))
        item.SetEnd(coordinates(b))
        item.SetWidth(pcb.FromMM(width))
        item.SetLocked(True)
        board.Add(item)
        new_ids.add(item.m_Uuid.AsString())
    for number, points in enumerate(pours, 1):
        assert Polygon(points).is_valid
        octilinear((*points, points[0]))
        zone = pcb.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(net)
        zone.SetLocalClearance(pcb.FromMM(.15))
        zone.SetMinThickness(pcb.FromMM(minimum_thickness))
        zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        zone.SetZoneName(zone_prefix + str(number))
        zone.SetAssignedPriority(priority)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        board.Add(zone)
    assert fixed_pads == pad_keys(board)
    assert retained == {item.m_Uuid.AsString(): track_key(item) for item in board.GetTracks()
                        if item.m_Uuid.AsString() not in new_ids}


def stage(work, source):
    path, project, settings, board = load_source(work, source)
    # The eastern AUX join overlaps an existing same-net pour.
    replace_feed(board, NET, LAYER, OLD, OLD_WIDTHS, NEW, WIDTH, POURS, ZONE_PREFIX, .20, priority=1)
    fill_zones_guarded(board)
    pcb.SaveBoard(str(path), board)
    project.write_bytes(settings)


def inspect_feed(board, net_name, layer_name, old_widths, new_points, width, pours, zone_prefix):
    layer = board.GetLayerID(layer_name)
    route = LineString(new_points).buffer(width / 2, quad_segs=64)
    zones = [polyset(z.GetFilledPolysList(layer)) for z in board.Zones() if z.GetZoneName().startswith(zone_prefix)]
    assert len(zones) == len(pours) and all(z.geom_type == 'Polygon' and route.intersection(z).area > .01 for z in zones)
    copper = union_all([route, *zones])
    assert copper.geom_type == 'Polygon' and not copper.interiors
    foreign = [item for item in [*board.GetPads(), *board.GetTracks()] if item.GetNetname() != net_name]
    other_copper = [positive_copper(item, layer) for item in foreign]
    other_copper.extend(polyset(zone.GetFilledPolysList(layer)) for zone in board.Zones()
                        if zone.IsOnLayer(layer) and not zone.GetIsRuleArea() and zone.GetNetname() != net_name)
    clearance = min(copper.distance(shape) for shape in other_copper if not shape.is_empty)
    drill_gap = min(copper.distance(shape) for item in foreign if not (shape := drill_geometry(item)).is_empty)
    assert clearance >= .13 and drill_gap >= .2286
    return {'net': net_name, 'layer': layer_name, 'old_tracks': len(old_widths),
            'old_width_mm': [min(old_widths), max(old_widths)],
            'new_tracks': len(new_points) - 1, 'new_centerline_mm': new_points,
            'new_width_mm': width, 'filled_pours': len(zones),
            'union_area_mm2': round(copper.area, 6), 'foreign_copper_gap_mm': round(clearance, 6),
            'foreign_design_drill_gap_mm': round(drill_gap, 6)}


def inspect(board):
    return inspect_feed(board, NET, LAYER, OLD_WIDTHS, NEW, WIDTH, POURS, ZONE_PREFIX)
