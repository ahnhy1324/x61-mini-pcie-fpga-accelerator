"""Hand-defined B.Cu connections at the JTAG mux, R62 and C144."""

from collections import Counter
from itertools import pairwise

import pcbnew as pcb
from check_a3_drill_envelope import GerberFile
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import MM, Tag
from shapely import LineString

from audit_card_environment import drill_geometry, positive_copper, xy
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear


CAM = 'CAM/x61_accel-B_Cu.gbr'
CT = 'CT_CORE_GROUP'
SELECT = 'USB_JTAG_SELECT'
# Keep both via centers fixed. U16.16 and R62.1 tolerate a 10 µm
# offset of the track end from the pad center, entirely inside the pad.
PATHS = (
    ('J2_TMS', ((126.15, 92.4), (126.55, 92.4), (126.75, 92.6), (126.75, 93.95), (126.60, 94.10))),
    ('JTAG_TCK', ((126.15, 92.), (126.5, 92.), (126.86, 91.64), (126.86, 90.86), (126.76, 90.76))),
    ('USB_TCK_1V8', ((126.10, 91.60), (126.47, 91.23))),
    ('USB_TMS_1V8', ((126.15, 92.8), (126.22, 92.8), (126.35, 92.93))),
    ('J2_TDI', ((124.45, 92.8), (125.02, 92.8), (125.14, 92.68))),
    ('J2_TDO', ((124.45, 91.6), (125.02, 91.6), (125.14, 91.72))),
    ('J2_TCK', ((125.90, 90.94), (126.04, 90.80))),
    (SELECT, ((125.5, 90.95), (125.5, 90.618), (125.75, 90.368), (126.080, 90.368),
              (126.144, 90.432), (126.555, 90.432), (126.840, 90.147))),
    (SELECT, ((128.30, 92.95), (128.75, 92.50))),
    (CT, ((125.53, 97.98), (126.17, 98.62), (126.615, 98.62), (126.72, 98.515))),
)
COUNTS = {'J2_TMS': 7, 'JTAG_TCK': 6, 'USB_TCK_1V8': 2, 'USB_TMS_1V8': 2,
          'J2_TDI': 1, 'J2_TDO': 1, 'J2_TCK': 1, SELECT: 8, CT: 3}


def width(net):
    return .125 if net == CT else .100


def target(t):
    if t.Type() != pcb.PCB_TRACE_T or t.GetLayer() != pcb.B_Cu:
        return False
    net = t.GetNetname()
    ends = (xy(t.GetStart()), xy(t.GetEnd()))
    if net == CT:
        return all(125.53 <= x <= 126.72 and 97.98 <= y <= 98.65 for x, y in ends)
    if net == SELECT:
        return all(125.5 <= x <= 126.84 and 90.147 <= y <= 90.95 for x, y in ends) or all(
            128.29 <= x <= 128.75 and 92.49 <= y <= 92.95 for x, y in ends)
    return net in COUNTS and all(124 <= x <= 127 and 90 <= y <= 94.1 for x, y in ends)


def stage(work, source):
    path, project, settings, board = load_source(work, source)
    pads, controlled = pad_keys(board), high_speed(board)
    old = [t for t in board.GetTracks() if target(t)]
    assert Counter(t.GetNetname() for t in old) == COUNTS
    assert all(pcb.ToMM(t.GetWidth()) == width(t.GetNetname()) for t in old)
    for t in old:
        board.Delete(t)
    retained = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    for net, path_mm in PATHS:
        octilinear(path_mm)
        for a, b in pairwise(path_mm):
            t = pcb.PCB_TRACK(board)
            t.SetLayer(pcb.B_Cu)
            t.SetNet(board.FindNet(net))
            t.SetStart(coordinates(a))
            t.SetEnd(coordinates(b))
            t.SetWidth(pcb.FromMM(width(net)))
            t.SetLocked(True)
            board.Add(t)
    fill_zones_guarded(board)
    assert pads == pad_keys(board) and controlled == high_speed(board)
    assert retained == {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks() if not target(t)}
    pcb.SaveBoard(str(path), board)
    project.write_bytes(settings)


def inspect(board):
    assert all(z.GetIsRuleArea() or not z.IsOnLayer(pcb.B_Cu) for z in board.Zones())
    objects = [(p.GetNetname(), positive_copper(p, pcb.B_Cu) if p.IsOnLayer(pcb.B_Cu) else None,
                drill_geometry(p)) for p in [*board.GetTracks(), *board.GetPads()]]
    results = []
    for net, points in PATHS:
        path = LineString(points).buffer(width(net) / 2, quad_segs=64)
        gap = min(path.distance(cu) for name, cu, _ in objects if name != net and cu and not cu.is_empty)
        hole = min(path.distance(d) for name, _, d in objects if name != net and not d.is_empty)
        assert gap >= .13 and hole >= .23, (net, gap, hole)
        results.append(dict(net=net, width_mm=width(net), points_mm=points,
                            foreign_copper_gap_mm=round(gap, 6), foreign_design_drill_gap_mm=round(hole, 6)))
    return results


def verify_cam(old, new, before, board):
    counts = []
    flashes = []
    for data, model in ((old, before), (new, board)):
        plot = GerberFile.from_string(data.decode('ascii'))
        assert plot.file_attrs['.FileFunction'] == ('Copper', 'L8', 'Bot')
        assert all(obj.polarity_dark and obj.unit == MM and isinstance(obj, (Flash, Line)) for obj in plot.objects)
        flashes.append(Counter(repr(obj) for obj in plot.objects if isinstance(obj, Flash)))
        actual = Counter((o.attrs['.N'][0], o.aperture.diameter, frozenset(((o.x1, -o.y1), (o.x2, -o.y2))))
                         for o in plot.objects if isinstance(o, Line))
        expected = Counter((t.GetNetname(), pcb.ToMM(t.GetWidth()), frozenset((xy(t.GetStart()), xy(t.GetEnd()))))
                           for t in model.GetTracks() if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == pcb.B_Cu)
        assert actual == expected, ((actual - expected).most_common(2), (expected - actual).most_common(2))
        counts.append(actual.total())
    assert flashes[0] == flashes[1]
    assert counts[0] - counts[1] == sum(COUNTS.values()) - sum(len(p)-1 for _, p in PATHS)
    return dict(bottom_lines_verified=counts, unchanged_flashes=flashes[1].total())


def render(before, after):
    from resvg_py import svg_to_bytes

    bg = '#142536'
    panels = []
    for x, source, label in ((28, before, 'Previous'), (614, after, 'Revised')):
        plot = GerberFile.from_string(source[CAM].decode('ascii'))
        original = plot.objects
        context = str(Tag('g', list(plot.svg_objects(fg='#8a9baa', bg=bg))))
        for nets, color in ((set(COUNTS)-{'J2_TMS', CT}, '#51d6ce'), ({'J2_TMS', CT}, '#ffb457')):
            plot.objects = [o for o in original if o.attrs.get('.N', ('',))[0] in nets]
            context += str(Tag('g', list(plot.svg_objects(fg=color, bg=bg))))
        panels.append(f'<text x="{x}" y="107">{label}</text>')
        for top, h, bounds in ((124, 493, '123.94 89.98 5.30 4.68'), (676, 283, '124.91 97.55 3.14 1.59')):
            panels.append(f'<svg x="{x}" y="{top}" width="558" height="{h}" viewBox="{bounds}">'
                          f'<g transform="scale(1,-1)">{context}</g></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="992">'
           f'<rect width="1200" height="992" fill="{bg}"/><g fill="#eff5fa" font-family="Segoe UI" font-size="21">'
           '<text x="28" y="36" font-size="27" font-weight="bold">A3 NTC   /   B.Cu   ·   Gerber readback</text>'
           '<text x="890" y="36">Viewed from top</text>'
           '<text x="28" y="72" fill="#51d6ce">U16 and R62   ·   0.100 mm</text>'
           '<text x="355" y="72" fill="#ffb457">J2_TMS</text>'
           '<text x="28" y="655" fill="#ffb457">C144   ·   CT_CORE_GROUP   ·   0.125 mm</text>'
           + ''.join(panels) + '</g></svg>')
    return svg_to_bytes(svg_string=svg, width=1600)
