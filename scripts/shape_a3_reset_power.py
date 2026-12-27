"""Manual P2 routing edits. All locations refer to the P2 baseline, mm in KiCad axes."""

from collections import defaultdict
from itertools import pairwise

import pcbnew as pcb
from shapely import Polygon


def mm(q):
    return pcb.VECTOR2I(*(round(1e6 * v) for v in q))


def point(p):
    return tuple(v / 1e6 for v in p)


def groups(b):
    d = defaultdict(list)
    for t in b.GetTracks():
        if t.Type() != pcb.PCB_TRACE_T:
            continue
        p1, p2 = sorted([tuple(t.GetStart()), tuple(t.GetEnd())])
        x, y = p1
        dx, dy = p2[0] - x, p2[1] - y
        mode = 0 if dx == 0 else 1 if dy == 0 else 2 if dy > 0 else 3
        d[(b.GetLayerName(t.GetLayer()), t.GetNetname(), mode)].append((p1, p2, t.GetWidth(), t))
    for (l, n, _), items in sorted(d.items()):
        starts = {s[0]: s for s in items}
        ends = {s[1] for s in items}
        for row in sorted(items, key=lambda q: q[:3]):
            if row[0] in ends:
                continue
            chain = [row]
            while chain[-1][1] in starts:
                chain.append(starts[chain[-1][1]])
            if len({s[2] for s in chain}) > 1:
                yield l, n, chain


# Widths per named run. Anchor at the first XY point (lexicographic order).
# Each entry chooses the width explicitly, including one straight 45 degree
# fanout per GND ball. Power takeoffs on a pad/via are handled separately.
WIDTHS = [
    ("B.Cu", "CORE_1V1", (109.75, 97.95), (111, 99.2), 0.18),
    ("B.Cu", "GND", (115, 99.01), (115, 99.22), 0.15),
    ("B.Cu", "GND", (115.5, 102.7), (115.5, 103.31), 0.15),
    ("B.Cu", "GND", (122.86, 85), (122.86, 86.49), 0.127),
    ("B.Cu", "GND", (123.15, 95.95), (123.15, 97.35), 0.15),
    ("B.Cu", "GND", (123.5, 79.572499), (123.5, 81.875), 0.2),
    ("B.Cu", "GND", (121.25, 94.55), (121.75, 94.55), 0.18),
    ("B.Cu", "GND", (127.75, 110.825), (128.895, 110.825), 0.2),
    ("B.Cu", "GND", (109.900001, 94.1), (110.25, 94.449999), 0.15),
    ("B.Cu", "GND", (118.76, 100.56), (119.53, 101.33), 0.18),
    ("B.Cu", "IO_1V8", (128.066061, 100.79), (129.175, 99.681061), 0.18),
    ("B.Cu", "JTAG_ISOLATE_N", (124.61, 89.48), (124.61, 90.86), 0.125),
    ("B.Cu", "SELECTED_3V3", (125.26, 105.75), (126.74, 105.75), 0.3),
    ("B.Cu", "SERDES_1V1", (111.4, 104.15), (111.4, 105.2), 0.6),
    ("B.Cu", "SLOT_3V3", (126.114999, 106.5), (126.114999, 107.725), 0.3),
    ("B.Cu", "USB_BRIDGE_5V", (109.065, 86.94), (109.8269, 87.7019), 0.2),
    ("B.Cu", "USB_CC2", (113.25, 77.2), (113.25, 78.935), 0.14),
    ("B.Cu", "USB_SWITCHED_5V", (105.4, 79.95), (107.1, 79.95), 0.6),
    ("B.Cu", "VIN_PROTECTED", (126.6, 109.74), (126.6, 112.43), 0.3),
    ("F.Cu", "CORE_1V1", (117, 98), (117, 102), 0.18),
    ("F.Cu", "CORE_1V1", (113.8, 98), (117, 98), 0.2),
    ("F.Cu", "GND", (120.6, 97.6), (121.399999, 97.6), 0.14),
    ("F.Cu", "GND", (124.367042, 84.475), (126.399999, 84.475), 0.8),
    ("F.Cu", "GND", (117.4, 100.73), (117.8, 101.13), 0.2),
    ("F.Cu", "GND", (120.2, 97.2), (120.6, 97.6), 0.35),
    ("F.Cu", "GND", (121.399999, 97.6), (121.8, 98), 0.35),
    ("F.Cu", "GND", (117.8, 93.2), (118.2, 92.8), 0.35),
    ("F.Cu", "GND", (121.399999, 94.4), (121.8, 94), 0.35),
    ("F.Cu", "IO_1V8", (101.0125, 77.5), (103.1125, 77.5), 0.3),
    ("F.Cu", "IO_1V8", (108.967893, 79.792893), (109.675, 80.5), 0.6),
    ("F.Cu", "KELVIN_AUX_2V5", (108.82, 100), (113.96, 100), 0.1016),
    ("F.Cu", "SERDES_1V1", (111.4, 104.4), (111.4, 105.2), 0.28),
    ("F.Cu", "TX_1V1", (112.6, 104.8), (114.199999, 104.8), 0.14),
    ("F.Cu", "TX_1V1", (114.199999, 104.8), (114.6, 104.4), 0.35),
    ("F.Cu", "USB_VBUS_5V", (117.75, 76.47), (117.75, 77.55), 0.35),
    ("F.Cu", "VIN_PROTECTED", (124.475, 79.725), (125.6, 79.725), 0.8),
    ("In2.Cu", "IO_1V8", (119.305, 94.205), (120.8, 92.71), 0.3),
    ("In2.Cu", "IO_OK", (119.65, 109.8), (119.65, 113.7675), 0.125),
    ("In2.Cu", "JTAG_TCK", (112.05, 87.35), (116.399999, 83), 0.1016),
    ("In2.Cu", "USB_JTAG_SELECT", (115.78, 115.63), (117.2, 117.05), 0.125),
    ("In2.Cu", "USB_JTAG_SELECT", (108.205, 112.725), (108.889, 112.041), 0.125),
    ("In2.Cu", "USB_SLEEP_N", (129.425, 102.876001), (129.425, 105.5), 0.125),
    ("In2.Cu", "USB_SLEEP_N", (128.884999, 101.89), (129.425, 101.35), 0.125),
    ("In3.Cu", "JTAG_TDI", (112.87, 102.575), (112.87, 103.8), 0.125),
    ("In3.Cu", "SLOT_3V3", (118.235, 118.225), (120.15, 118.225), 1),
    ("In3.Cu", "USB_AUX3V3", (110.79, 76.6), (112.399999, 76.6), 0.3),
    ("In4.Cu", "/debug/PG_BUF", (110.6, 93.5), (110.6, 94.8), 0.1016),
    ("In4.Cu", "/debug/PG_BUF", (108.06, 91.66), (108.825, 92.425), 0.125),
    ("In4.Cu", "SELECTED_3V3", (127.24, 104.65), (127.815, 104.65), 0.5),
    ("In4.Cu", "SERDES_1V1", (114.8292, 106.5526), (116.523, 104.8588), 0.4),
    ("In4.Cu", "USB_VBUS_5V", (109.1586, 88.61), (112.1, 85.6686), 0.32),
    ("In4.Cu", "VIN_PROTECTED", (123.14516, 102.454516), (123.14516, 104.18), 0.7),
    ("In4.Cu", "VIN_PROTECTED", (123.412499, 107.85), (123.84, 107.422498), 0.5),
    ("In5.Cu", "SERDES_1V1", (114.723396, 91.693853), (115.92, 92.890457), 0.47),
]


def track(b, l, n, width, points):
    for p, q in pairwise(points):
        d = [abs(x - y) for x, y in zip(mm(p), mm(q))]
        assert max(d) > 0 and min(*d, abs(d[0] - d[1])) <= 1
        t = pcb.PCB_TRACK(b)
        t.SetLayer(b.GetLayerID(l))
        t.SetNet(b.FindNet(n))
        t.SetWidth(round(width * 1e6))
        t.SetStart(mm(p))
        t.SetEnd(mm(q))
        b.Add(t)


def replace(b, l, n, box, count, width, points):
    x0, y0, x1, y1 = box

    def inside(t):
        return all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in (point(t.GetStart()), point(t.GetEnd())))

    old = [
        t
        for t in b.GetTracks()
        if t.Type() == pcb.PCB_TRACE_T
        and b.GetLayerName(t.GetLayer()) == l
        and t.GetNetname() == n
        and inside(t)
    ]
    assert len(old) == count, (n, len(old))
    for t in old:
        b.Delete(t)
    track(b, l, n, width, points)


def copper(b, l, n, label, points):
    assert Polygon(points).is_valid
    zone = pcb.ZONE(b)
    zone.SetLayer(b.GetLayerID(l))
    zone.SetNet(b.FindNet(n))
    zone.SetAssignedPriority(4)
    zone.SetZoneName("P2 " + label)
    zone.SetLocalClearance(150000)
    zone.SetMinThickness(200000)
    zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for p, q in pairwise((*points, points[0])):
        dx, dy = [abs(x - y) for x, y in zip(mm(p), mm(q))]
        assert max(dx, dy) > 0 and min(dx, dy, abs(dx - dy)) <= 1, (p, q)
        outline.Append(*tuple(mm(p)))
    b.Add(zone)


def edit(b):
    table = {(l, n, tuple(mm(first))): (tuple(mm(last)), width) for l, n, first, last, width in WIDTHS}
    # Leave the top-side C8 sense takeoff, the U33 sense leg and genuine
    # pad/junction necks intact. Preserve separate segments at all branches.
    pads = defaultdict(set)
    joins = defaultdict(int)
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            pads[t.GetNetname()].add(tuple(t.GetStart()))
        else:
            for q in (t.GetStart(), t.GetEnd()):
                joins[t.GetNetname(), t.GetLayer(), tuple(q)] += 1
    for p in b.GetPads():
        pads[p.GetNetname()].add(tuple(p.GetPosition()))
    for l, n, chain in list(groups(b)):
        key = l, n, chain[0][0]
        if key not in table:
            continue
        last, width = table.pop(key)
        assert last == chain[-1][1]
        nodes = [point(key[-1])]
        for _, q, _, t in chain:
            if q == last or joins[n, t.GetLayer(), q] > 2 or q in pads[n]:
                nodes.append(point(q))
            b.Delete(t)
        track(b, l, n, width, nodes)
    assert not table, table
    # In2, keep 0.30 mm through the tightest two opposing anti-pads.
    replace(
        b,
        "In2.Cu",
        "AUX_2V5",
        (117.6, 96.39, 118.61, 102.79),
        21,
        0.30,
        [
            (118.6, 96.4),
            (118.1, 96.9),
            (118.1, 98.36),
            (118.3, 98.56),
            (118.3, 99.96),
            (117.72, 100.54),
            (117.72, 101.65),
            (118.6, 102.53),
            (118.6, 102.78),
        ],
    )
    for label, points in [
        (
            "AUX north",
            [
                (117.77, 96.76),
                (118.43, 96.1),
                (118.82, 96.1),
                (118.97, 96.25),
                (118.97, 96.53),
                (118.42, 97.08),
                (118.42, 97.38),
                (118.1, 97.7),
                (117.77, 97.37),
            ],
        ),
        (
            "AUX middle",
            [
                (117.88, 99.6),
                (118.29, 99.19),
                (118.74, 99.64),
                (118.74, 100.03),
                (118.49, 100.28),
                (118.08, 100.28),
                (117.88, 100.08),
            ],
        ),
        (
            "AUX south",
            [
                (117.61, 101.59),
                (117.8, 101.4),
                (118.93, 102.53),
                (118.93, 102.99),
                (118.8, 103.12),
                (118.4, 103.12),
                (117.61, 102.33),
            ],
        ),
    ]:
        copper(b, "In2.Cu", "AUX_2V5", label, points)
    # In4: carry the broad diagonal through a proper local plane and reduce once at the via.
    copper(
        b,
        "In4.Cu",
        "VIN_PROTECTED",
        "input",
        [
            (120.69, 100.18),
            (121.67, 100.18),
            (123.84, 102.35),
            (123.84, 103.41),
            (123.44, 103.81),
            (122.85, 103.81),
            (122.41, 103.37),
            (122.41, 102.82),
            (120.69, 101.10),
        ],
    )
    replace(
        b,
        "In4.Cu",
        "VIN_PROTECTED",
        (120.47, 98.67, 123.16, 104.19),
        6,
        0.70,
        [
            (120.48387, 98.674871),
            (120.48387, 99.452419),
            (121.330644, 100.299193),
            (121.330644, 100.64),
            (123.14516, 102.454516),
            (123.14516, 104.18),
        ],
    )
    # Margin on the return via and at the acute side of the last bend.
    replace(
        b,
        "In5.Cu",
        "SERDES_1V1",
        (116.17, 92.89, 119.36, 97.926),
        6,
        0.47,
        [(116.179543, 92.890457), (119.3, 96.010914)],
    )
    track(b, "In5.Cu", "SERDES_1V1", 0.3, [(119.3, 96.010914), (119.3, 97.925)])
    replace(
        b,
        "In3.Cu",
        "VIN_PROTECTED",
        (101.22, 103.31, 101.32, 105.51),
        6,
        0.2,
        [(101.225, 103.32), (101.225, 105.5075)],
    )
    replace(
        b,
        "In4.Cu",
        "USB_AUX3V3",
        (101.5, 111.56, 103.35, 115.85),
        4,
        0.18,
        [(101.5, 111.56), (101.5, 113.47), (103.35, 115.32), (103.35, 115.85)],
    )
    # R101 and R115 share a ground return. Replace the double diagonal with
    # a single tee that does not depend on a pad corner for continuity.
    replace(
        b,
        "B.Cu",
        "GND",
        (103.31, 102.04, 104.48, 102.62),
        4,
        0.15,
        [(103.35, 102.06), (103.57961, 102.06), (104.45, 102.06)],
    )
    track(b, "B.Cu", "GND", 0.15, [(103.57961, 102.06), (103.57961, 102.614327)])
    replace(
        b,
        "B.Cu",
        "JTAG_TDO",
        (126.39, 103.85, 126.91, 104.1),
        2,
        0.127,
        [(126.4, 103.86), (126.625, 104.085), (126.9, 104.085)],
    )
    # Clear the antipads with continuous GND. Keep the existing 0.18 mm
    # clearance intact and move just the local seam with the main 0.20 mm fill.
    bounds = {
        "GND In1 BGA sense": [
            (107.55, 98),
            (107.55, 105.3),
            (125.25, 105.3),
            (125.25, 98),
            (109.45, 98),
            (109.15, 97.7),
            (108.08, 97.7),
            (107.78, 98),
        ],
        "GND In6 west": [
            (101.52, 96.85),
            (101.52, 100.03),
            (101.26, 100.29),
            (101.26, 100.92),
            (101.55, 101.21),
            (102.30, 101.21),
            (102.46, 101.05),
            (105, 101.05),
            (105, 96.85),
        ],
    }
    for zone in b.Zones():
        name = zone.GetZoneName()
        if name not in bounds:
            continue
        pts = bounds.pop(name)
        assert zone.GetNetname() == "GND" and zone.GetLocalClearance() == 180000
        outline = zone.Outline()
        assert outline.OutlineCount() == 1 and outline.Outline(0).PointCount() == 4
        outline.RemoveOutline(0)
        outline.NewOutline()
        for pos in pts:
            outline.Append(*tuple(mm(pos)))
    assert not bounds
