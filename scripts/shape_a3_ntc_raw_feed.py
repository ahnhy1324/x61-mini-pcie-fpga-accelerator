"""In2 copper from L3's east branch to the two west feeds and U9 supply."""

from collections import Counter
from itertools import pairwise

import pcbnew as pcb

from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash, Line, Region
from gerbonara.utils import MM, Tag
from shapely import LineString, Polygon, union_all

LAYER = 'In2.Cu'
NET = 'RAW_2V5'
IO = 'IO_1V8'
PREFIX = 'RAW_2V5 In2.Cu north feed '
JUNCTION = (109.855, 77.475)
FORK = (113.03, 77.59)
END = (115.18, 78.52)
# Both arms around CC1 / GND remain. The two nearly superimposed traces
# next to the USB shield become one 0.27 mm feed with a shaped copper pour.
PATHS = (
    (NET, .40, ((102.35, 76.35), (102.35, 77.59), (102.91, 78.15), (106.15, 78.15),
                (107.20, 77.10), (108.40, 77.10), (108.775, 77.475), JUNCTION)),
    (NET, .40, ((105.31375, 81.0375), (106.2925, 81.0375), JUNCTION)),
    (NET, .27, (JUNCTION, (110.73, 76.60), (112.50, 76.60), (113.03, 77.13), FORK,
                (113.465, 78.025), (114.685, 78.025), END)),
    (NET, .27, (FORK, (113.03, 78.58), (113.58, 79.13), (114.57, 79.13), END)),
    (IO, .30, ((103.1125, 77.50), (103.25, 77.50), (104.65, 76.10))),
)
# These are reviewed layer-specific lands. No change to the bore or the
# solderable surfaces, ground reference layers or differential pair vias.
LANDS = {
    (103.1125, 76.85): ('/debug/LED_PG_K', .40, .436),
    (103.1125, 77.50): (IO, .40, .436),
    (104.8875, 77.50): ('GND', .40, .436),
    (107.619999, 77.725): ('GND', .40, .44),
    (108.25, 77.96): ('USB_AUX3V3', .40, .436),
    (111.556146, 77.209103): ('GND', .40, .44),
    (112.4911, 77.4232): ('USB_VBUS_5V', .40, .44),
    (113.70, 78.575): ('USB_CC1', .35, .38),
}
POURS = (
    ((101.98, 76.18), (102.16, 76.00), (102.89, 76.00), (103.03, 76.14),
     (103.03, 76.34), (102.68, 76.69), (102.68, 77.55), (103.02, 77.89),
     (103.36, 77.89), (103.82, 77.43), (104.40, 77.43), (104.87, 77.90),
     (105.20, 77.90), (106.10, 77.00), (108.58, 77.00), (108.94, 77.36),
     (109.83, 77.36), (110.03, 77.56), (106.34, 81.25), (105.40, 81.25),
     (105.31, 81.16), (105.31, 80.93), (108.45, 77.79), (108.45, 77.43),
     (107.36, 77.43), (106.34, 78.45), (103.30, 78.45), (103.15, 78.30),
     (102.64, 78.30), (101.98, 77.64)),
    ((110.40, 76.62), (110.68, 76.34), (112.60, 76.34), (113.28, 77.02),
     (113.28, 77.62), (113.56, 77.90), (114.74, 77.90), (115.16, 78.32),
     (115.16, 78.68), (114.54, 79.30), (113.52, 79.30), (112.78, 78.56),
     (112.78, 77.24), (112.37, 76.83), (110.61, 76.83)),
)


def target(item):
    if item.Type() != pcb.PCB_TRACE_T or item.GetLayerName() != LAYER:
        return False
    if item.GetNetname() == NET:
        return all(102.35 <= x <= 115.18 and 75.8 <= y <= 81.0375
                   for x, y in (xy(item.GetStart()), xy(item.GetEnd())))
    return item.GetNetname() == IO and all(103.1125 <= x <= 104.65 and 76.1 <= y <= 77.5
                                          for x, y in (xy(item.GetStart()), xy(item.GetEnd())))


def stage(work, source):
    path, project, settings, board = load_source(work, source)
    layer = board.GetLayerID(LAYER)
    pads, controlled = pad_keys(board), high_speed(board)
    old = [t for t in board.GetTracks() if target(t)]
    assert Counter(pcb.ToMM(t.GetWidth()) for t in old if t.GetNetname() == NET) == {
        .18: 6, .25: 7, .27: 4, .30: 33, .50: 9, .60: 10, .80: 8, 1.: 4, 1.20: 1}
    assert len(old) == 85
    for t in old:
        board.Delete(t)
    retained = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    vias = {xy(v.GetPosition()): v for v in board.GetTracks() if isinstance(v, pcb.PCB_VIA)}
    for center, (net, before, after) in LANDS.items():
        via = vias[center]
        assert via.GetNetname() == net and pcb.ToMM(via.GetWidth(layer)) == before
        sizes = {k: via.GetWidth(k) for k in board.GetEnabledLayers().CuStack()}
        sizes[layer] = pcb.FromMM(after)
        via.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for k, width in sizes.items():
            via.SetWidth(k, width)
    for net, width, points in PATHS:
        octilinear(points)
        for a, b in pairwise(points):
            t = pcb.PCB_TRACK(board)
            t.SetLayer(layer)
            t.SetNet(board.FindNet(net))
            t.SetStart(coordinates(a))
            t.SetEnd(coordinates(b))
            t.SetWidth(pcb.FromMM(width))
            t.SetLocked(True)
            board.Add(t)
    for n, points in enumerate(POURS, 1):
        octilinear((*points, points[0]))
        assert Polygon(points).is_valid
        z = pcb.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(board.FindNet(NET))
        z.SetZoneName(PREFIX + str(n))
        z.SetLocalClearance(pcb.FromMM(.16))
        z.SetMinThickness(pcb.FromMM(.24))
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        board.Add(z)
    fill_zones_guarded(board)
    assert pads == pad_keys(board) and controlled == high_speed(board)
    assert retained == {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks() if not target(t)}
    pcb.SaveBoard(str(path), board)
    project.write_bytes(settings)


def inspect(board):
    layer = board.GetLayerID(LAYER)
    groups = {}
    for net in (NET, IO):
        paths = [(width, points) for name, width, points in PATHS if name == net]
        route = union_all([LineString(points).buffer(width / 2, quad_segs=64) for width, points in paths])
        zones = [polyset(z.GetFilledPolysList(layer)) for z in board.Zones() if z.GetZoneName().startswith(PREFIX)
                 and z.GetNetname() == net]
        assert len(zones) == (len(POURS) if net == NET else 0)
        assert all(z.geom_type == 'Polygon' and route.intersection(z).area > .01 for z in zones)
        copper = union_all([route, *zones])
        assert copper.geom_type == 'Polygon'
        foreign = [item for item in [*board.GetPads(), *board.GetTracks()] if item.GetNetname() != net]
        other = [positive_copper(item, layer) for item in foreign if item.IsOnLayer(layer)]
        other.extend(polyset(zone.GetFilledPolysList(layer)) for zone in board.Zones()
                     if zone.IsOnLayer(layer) and not zone.GetIsRuleArea() and zone.GetNetname() != net)
        clearance = min(copper.distance(shape) for shape in other if not shape.is_empty)
        drill_gap = min(copper.distance(shape) for item in foreign if not (shape := drill_geometry(item)).is_empty)
        assert clearance >= .13 and drill_gap >= .23, (net, clearance, drill_gap)
        groups[net] = {'old_tracks': 82 if net == NET else 3, 'new_tracks': sum(len(p)-1 for w, p in paths),
                       'paths_width_and_centerline_mm': paths, 'filled_pours': len(zones),
                       'foreign_copper_gap_mm': round(clearance, 6), 'foreign_design_drill_gap_mm': round(drill_gap, 6),
                       'union_area_mm2': round(copper.area, 6), 'openings_mm2': [Polygon(r).area for r in copper.interiors]}
    return groups


def verify_cam(data, board):
    plot = GerberFile.from_string(data.decode('ascii'))
    assert plot.file_attrs['.FileFunction'][:2] == ('Copper', 'L3')
    layer = board.GetLayerID(LAYER)
    expected = Counter((net, width, frozenset((a, b))) for net, width, path in PATHS for a, b in pairwise(path))
    assert expected == Counter((t.GetNetname(), pcb.ToMM(t.GetWidth()),
                                frozenset((xy(t.GetStart()), xy(t.GetEnd()))))
                               for t in board.GetTracks() if target(t))
    zones = [polyset(z.GetFilledPolysList(layer)) for z in board.Zones() if z.GetZoneName().startswith(PREFIX)]
    copper = union_all(zones)
    observed = Counter()
    regions = []
    for obj in plot.objects:
        assert obj.unit == MM and obj.polarity_dark
        if isinstance(obj, Line):
            net = obj.attrs.get('.N', ('',))[0]
            ends = frozenset(((obj.x1, -obj.y1), (obj.x2, -obj.y2)))
            if (net == NET and all(102.35 <= x <= 115.18 and 75.8 <= y <= 81.0375 for x, y in ends)
                    or net == IO and all(103.1125 <= x <= 104.65 and 76.1 <= y <= 77.5 for x, y in ends)):
                observed[net, obj.aperture.diameter, ends] += 1
        if isinstance(obj, Region):
            assert not any(obj.arc_centers)
            shape = Polygon([(x, -y) for x, y in obj.outline]).buffer(0)
            if shape.intersection(copper).area > 1e-8:
                regions.append(shape)
    assert observed == expected, (expected - observed, observed - expected)
    difference = copper.symmetric_difference(union_all(regions)).area
    assert difference < 1e-7 and len(regions) == len(zones)
    return {'gerber_tracks': observed.total(), 'gerber_regions': len(regions),
            'pour_symmetric_difference_mm2': difference}


def render(before, after):
    from resvg_py import svg_to_bytes

    bg = '#142536'
    frames = []
    for index, (data, caption) in enumerate(((before, 'Previous   /   82 segments   ·   0.18–1.20 mm'),
                                             (after, 'Revised   /   20 segments   ·   0.27 and 0.40 mm   ·   2 pours'))):
        plot = GerberFile.from_string(data['CAM/x61_accel-In2_Cu.gbr'].decode('ascii'))
        context = str(Tag('g', list(plot.svg_objects(fg='#8b9eaf', bg=bg))))
        colors = {NET: '#ffa758', IO: '#5ad4cd'}
        for net, color in colors.items():
            original = plot.objects
            plot.objects = [o for o in original if (isinstance(o, (Line, Flash)) and o.attrs.get('.N') == (net,))
                            or (net == NET and isinstance(o, Region)
                                and min(v[0] for v in o.outline) < 116 and max(v[1] for v in o.outline) > -82)]
            context += str(Tag('g', list(plot.svg_objects(fg=color, bg=bg))))
            plot.objects = original
        y = 90 + index * 518
        marks = ''.join(f'<circle cx="{x}" cy="{y0}" r=".266"/>' for x, y0 in LANDS)
        frames.append(f'<text x="36" y="{y+22}">{caption}</text>'
                      f'<svg x="36" y="{y+42}" width="1128" height="461" viewBox="101.45 75.72 14.35 5.86">'
                      f'<g transform="scale(1,-1)">{context}</g>'
                      f'<g stroke="#fcf5b9" stroke-width=".018" fill="none">{marks}</g></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1136">'
           f'<rect width="1200" height="1136" fill="{bg}"/><g fill="#eff5fa" font-family="Segoe UI" font-size="21">'
           '<text x="36" y="38" font-size="28" font-weight="bold">A3 NTC   /   In2.Cu   ·   North power feeds</text>'
           '<text x="36" y="74" fill="#ffa758">RAW_2V5</text><text x="175" y="74" fill="#5ad4cd">IO_1V8</text>'
           '<text x="300" y="74" fill="#fcf5b9">Circles mark the eight enlarged lands</text>'
           '<text x="911" y="74">Gerber readback</text>' + ''.join(frames) + '</g></svg>')
    return svg_to_bytes(svg_string=svg, width=1600)
