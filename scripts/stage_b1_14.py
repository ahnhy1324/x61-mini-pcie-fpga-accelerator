"""B1.14. Rebuild hand-defined DUT feeds and symmetric launches on the B1.13 four-layer board."""

import json
import subprocess
from itertools import pairwise
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from audit_pcb_track_angles import sharp_track_joins
from check_b1_10_channels import ROUTES
from clean_a3_ntc_overlaps import runs
from package_b1_p2c import BENCH, P2
from stage_b1_12 import TIMER_NATIVE

PREV = BENCH.with_name("B1.13-MINI-POR.zip")
CARD = P2.with_name("A3-NTC-RAMP-R4-P2D.zip")
F, B = pcb.F_Cu, pcb.B_Cu
RAILS = ("M_3V3", "M_1V5", "C_3V3", "C_12V", "C_AUX")
PAIRS = {r + "_" + s for r, *_ in ROUTES for s in ("P", "N")}


def point(p):
    return tuple(round(v, 6) for v in pcb.ToMM(p))


def vec(p):
    return pcb.VECTOR2I(*(round(x * 1e6) for x in p))


def traces(b):
    return [t for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T]


def short(t):
    return t.GetNetname().split("/")[-1]


def key(t):
    return short(t), t.GetLayer(), *sorted((point(t.GetStart()), point(t.GetEnd()))), pcb.ToMM(t.GetWidth())


def off(t):
    s, e = t.GetStart(), t.GetEnd()
    x, y = abs(s.x - e.x), abs(s.y - e.y)
    return min(x, y, abs(x - y))


def stats(b):
    tr = traces(b)
    return {
        "traces": len(tr),
        "duplicates": len(tr) - len(set(map(key, tr))),
        "overlap_groups": len(list(runs(b))),
        "off_angle_gt_1nm": sum(off(t) > 1 for t in tr),
        "off_angle_gt_10nm": sum(off(t) > 10 for t in tr),
        "sharp_joins": len(list(sharp_track_joins(b))),
        "below_100um": sum(t.GetLength() < 100000 for t in tr),
        "via_count": sum(t.Type() == pcb.PCB_VIA_T for t in b.GetTracks()),
        "widths": {n: sorted({key(t)[-1] for t in tr if short(t) == n}) for n in RAILS},
    }


def route(b):
    names = {short(t): t.GetNetname() for t in traces(b)}

    def draw(net, l, w, *pts):
        for u, v in pairwise(pts):
            t = pcb.PCB_TRACK(b)
            t.SetLayer(l)
            t.SetNet(b.FindNet(names[net]))
            t.SetStart(vec(u))
            t.SetEnd(vec(v))
            t.SetWidth(round(w * 1e6))
            assert off(t) <= 1 and t.GetLength() > 0, (net, u, v, off(t))
            b.Add(t)

    # Replace the five wide power feeds, not the local supply or feedback taps.
    # PERST branches on both sockets previously reached the same pad twice.
    seen = set()
    for t in traces(b):
        n, l, a, z, w = k = key(t)
        if (
            k in seen
            or (n in RAILS and w >= 0.5)
            or n in {net + "_IN" for net in RAILS}
            or (
                n in RAILS
                and l == F
                and 86.99 <= a[1] <= 92.51
                and z[1] <= 94
                and a[0] < 180
                and w == 0.2
                and a[0] not in (149.3, 150.9)
            )
            or (n == "M_3V3" and l == F and 68 <= a[0] < 71 and 125 < a[1] < 128)
            or (
                n == "M_PERST_N"
                and (
                    (l == F and a[0] < 82)
                    or (l == B and 103.75 <= a[0] < 115.75 and 106.4 <= a[1] <= 108.75)
                )
            )
            or (n == "C_PERST_N" and l == F and 184.49 <= a[0] < 186.75 and 138 <= a[1] < 142)
            or (n == "C_AUX" and l == F and a in [(195.7, 119.625), (196.7, 120.025)])
            or (n == "C_3V3" and l == B and a == (193.6, 152.8) and z == (193.6, 157.2))
            or (
                n == "GND"
                and (
                    a == (200.85, 151.5)
                    or a == (189.94, 84.8)
                    or w == 0.18
                    and a in [(185.6875, 84.8), (87.9, 148.2)]
                )
            )
            or (n == "C_DUT_WAKE_N" and l == B and a == (184.75, 133.5) and z == (184.75, 135.5))
            or (n == "C_TAP_AUX" and a == (192.825, 98.4) and z == (192.825, 99.46))
            or (n == "C_SOURCE_REF" and a == (174.325, 65))
            or (n == "C_12V_REF" and a == (197.5875, 102.175) and z == (198.15, 102.175))
            or (
                n in ("PI5V_C", "PI5V_M")
                and l == F
                and 151 <= z[1] <= 151.25
                and (a[0] in (78.25, 78.35, 78.75, 170.25, 170.65))
            )
        ):
            b.Delete(t)
            continue
        seen.add(k)
        if off(t) <= 1:
            continue
        assert n in PAIRS or n == "GND", (n, a, z)
        # Equal, opposite 45-degree fanouts. Keep both traces centred on the connector lands.
        b.Delete(t)
        if n == "M_USB_N" and a[0] == 103 or n == "M_USB_P" and a[0] == 103:
            draw(n, l, w, a, (104.1235, z[1]), z)
        elif n == "GND":
            dx, dy = z[0] - a[0], z[1] - a[1]
            if dx > abs(dy):
                mid = (a[0] + abs(dy), z[1])
            else:
                mid = (z[0], a[1] + (dx if dy > 0 else -dx))
            draw(n, l, w, a, mid, z)
        else:
            if a[1] > z[1]:
                a, z = z, a
            dx = abs(z[0] - a[0])
            y = a[1]
            # Set diagonal away from connector pads and via barrels.
            if y in (141.6, 131.9):
                # Begin at the CEM side and turn towards the coupled part of the path.
                if y == 141.6:
                    draw(n, l, w, a, (a[0], z[1] - dx), z)
                else:
                    draw(n, l, w, a, (z[0], a[1] + dx), z)
            else:
                pre = {
                    151.15: 0.83,
                    136.1: 1.08,
                    138.1: 0.39,
                    153.3: 0.35,
                    149.0: 0.72,
                    148.2: 0.17,
                    126.5: 0.15,
                }.get(y)
                assert pre is not None, (n, a, z)
                draw(n, l, w, a, (a[0], y + pre), (z[0], y + pre + dx), z)

    draw("PI5V_M", F, 0.2, (78.75, 139), (78.75, 151.15), (78.25, 151.15))
    draw("PI5V_C", F, 0.2, (170.25, 150), (170.25, 151.15), (170.75, 151.15))
    draw("M_PERST_N", F, 0.2, (80.75, 126.25), (81.45, 126.25), (81.8, 126.6), (81.8, 127.9))
    draw("M_PERST_N", B, 0.2, (103.75, 108.75), (111, 108.75), (113.25, 106.5), (115.75, 106.5))
    draw(
        "C_PERST_N",
        F,
        0.2,
        (185, 138.25),
        (184.5, 138.75),
        (184.5, 141),
        (185.75, 142.25),
        (186.75, 142.25),
    )
    draw("C_AUX", F, 0.2, (195.7, 119.625), (196.3, 119.625), (197.7, 121.025))
    for i, n in enumerate(RAILS):
        x = 111.275 + 16 * i
        draw(n + "_IN", F, 0.2, (x, 87), (x, 93.725), (x - 0.275, 94))
        draw(n, F, 0.2, (x + 3.45, 87), (x + 3.45, 92.725), (x + 4.725, 94))
    draw("M_3V3_IN", F, 2, (120, 75), (120, 76), (114.2, 81.8), (114.2, 84.075), (111.975, 86.3))
    draw("M_3V3_IN", F, 0.8, (111.975, 86.3), (111.275, 87))
    draw("M_1V5_IN", F, 1.6, (125, 75), (125, 77), (127.275, 79.275), (127.275, 86))
    draw("M_1V5_IN", F, 0.8, (127.275, 86), (127.275, 87))
    draw(
        "C_3V3_IN",
        F,
        1.4,
        (165, 75),
        (164, 75),
        (159.1, 79.9),
        (153.8, 79.9),
        (148.85, 84.85),
        (145.425, 84.85),
        (143.975, 86.3),
    )
    draw("C_3V3_IN", F, 0.8, (143.975, 86.3), (143.275, 87))
    draw("C_3V3_IN", B, 0.3, (165, 75), (165, 93), (171, 99))
    draw("C_3V3_IN", F, 0.3, (171, 99), (171, 99.825), (171.175, 100))
    draw("C_12V_IN", F, 2.2, (170, 75), (170, 76.275), (160.275, 86))
    draw("C_12V_IN", F, 0.8, (160.275, 86), (159.275, 87))
    draw("C_AUX_IN", F, 1.2, (175, 75), (175, 86.725), (175.275, 87))

    # Main Mini load goes west from R7. The separate indicator is only a few mA.
    m = "M_3V3"
    draw(m, F, 0.6, (114.725, 87), (114, 87.725), (114, 93), (111, 96))
    draw(m, F, 2, (111, 96), (100.4, 106.6), (100.4, 111.2))
    draw(m, F, 0.6, (100.4, 111.2), (100.4, 113))
    draw(m, B, 2.5, (100.4, 113), (100.4, 118.8), (94.6, 124.6), (94.6, 127.8))
    draw(m, F, 0.5, (94.6, 127.8), (93.9, 127.8), (93.8, 127.9), (93.8, 130))
    draw(m, F, 1, (93.8, 130), (89.4, 134.4))
    draw(m, F, 0.5, (89.4, 134.4), (89.4, 136.1), (88.6, 136.1), (88.6, 134.6), (88.4, 134.4))
    draw(m, B, 1.2, (88.4, 134.4), (84.2, 130.2))
    draw(m, B, 0.5, (84.2, 130.2), (84.2, 128.8), (82.6, 127.2), (82.6, 126.4))
    draw(
        m,
        F,
        0.5,
        (82.6, 127.9),
        (82.6, 126.4),
        (82.6, 125.2),
        (82.2, 124.8),
        (76.2, 124.8),
        (74.6, 126.4),
        (70.84, 126.4),
        (70.6, 126.64),
        (70.6, 127.9),
    )
    draw(m, F, 0.2, (68.6, 126), (69.96, 126), (70.6, 126.64))
    draw(m, F, 0.6, (114.725, 87), (118, 87), (120.2, 89.2))
    draw(m, B, 0.3, (120.2, 89.2), (145.6, 114.6), (148.2, 114.6))
    draw(m, F, 0.3, (148.2, 114.6), (148.775, 114.6), (149.175, 115))

    n = "M_1V5"
    draw(n, F, 0.6, (130.725, 87), (130, 87.725), (130, 93), (127, 96))
    draw(n, F, 1.5, (127, 96), (118.4, 104.6))
    draw(n, F, 0.6, (118.4, 104.6), (118.4, 106.6), (117.2, 107.8))
    draw(n, F, 1.2, (117.2, 107.8), (102.376, 122.624), (100.8, 124.2), (98, 124.2), (95.8, 126.4))
    draw(
        n,
        F,
        0.5,
        (95.8, 126.4),
        (92.43, 126.4),
        (92.2, 126.63),
        (92.2, 127.9),
        (92.2, 129.17),
        (91.97, 129.4),
        (90.4, 129.4),
        (89.6, 130.2),
        (86, 130.2),
        (85.2, 129.4),
        (84.43, 129.4),
        (84.2, 129.17),
        (84.2, 127.9),
    )
    draw(
        n,
        F,
        0.5,
        (84.2, 129.17),
        (84.2, 130),
        (84, 130.2),
        (76.2, 130.2),
        (75.4, 129.4),
        (72.43, 129.4),
        (72.2, 129.17),
        (72.2, 127.9),
    )
    draw(n, F, 0.6, (130.725, 87), (134.05, 87), (135, 87.95))

    # CEM pin fanouts remain heavy through the power contacts, not through the sense traces.
    for i, (n, w) in enumerate([("C_3V3", 1.2), ("C_12V", 1.5), ("C_AUX", 0.9)]):
        x = 146.725 + i * 16
        draw(n, F, 0.8, (x, 87), (x + 1.5, 87))
        draw(n, F, w, (x + 1.5, 87), (x + 2.45, 87.95), (x + 4.275, 87.95))
    n = "C_3V3"
    draw(n, F, 1.5, (151, 87.95), (151.4, 88.35), (151.4, 94.8), (155.2, 98.6))
    draw(n, F, 0.6, (155.2, 98.6), (155.2, 100.8), (156.4, 102))
    draw(n, F, 1.1, (156.4, 102), (163, 108.6), (163, 113.825), (164.175, 115))
    draw(n, F, 0.5, (164.175, 115), (165.175, 116), (166.6, 116), (166.8, 116.2), (168, 116.2))
    draw(n, F, 1.75, (168, 116.2), (170.45, 116.2), (185.25, 131))
    draw(n, F, 0.8, (185.25, 131), (188, 133.75))
    draw(n, B, 0.6, (188, 133.75), (189.35, 132.4), (194.4, 132.4), (195.6, 133.6))
    draw(
        n,
        F,
        0.6,
        (195.6, 133.6),
        (196.8, 134.8),
        (196.8, 136.4),
        (196.2, 137),
        (196.2, 139.4),
        (195.6, 140),
        (195.6, 141),
        (195, 141.6),
        (187.4, 141.6),
        (186.8, 141),
        (186.8, 139.6),
        (187, 139.4),
        (187, 138.25),
    )
    draw(n, F, 0.8, (186.8, 139.6), (186.15, 140.25), (186, 140.25))

    n = "C_12V"
    draw(n, F, 2, (167, 87.95), (167, 89.6), (173.8, 96.4), (173.8, 98))
    draw(n, F, 0.6, (173.8, 98), (173.8, 102.5))
    draw(n, F, 1.2, (173.8, 102.5), (173.8, 104.4), (175, 105.6), (175, 106.6), (176.4, 108), (176.4, 109))
    draw(n, F, 2.2, (176.4, 109), (176.4, 116.3), (190.7, 130.6))
    draw(n, F, 1, (190.7, 130.6), (190.95, 130.6), (194, 133.65), (194, 133.75))
    draw(n, F, 1.8, (194, 133.75), (194, 134.75), (193, 135.75), (193, 138.25))
    draw(n, F, 1.8, (193, 135.75), (195, 135.75))
    draw(n, F, 1, (193, 138.25), (193, 138.75), (194, 139.75), (194, 140.25))

    n = "C_AUX"
    draw(
        n,
        F,
        0.8,
        (183, 87.95),
        (183, 89.96),
        (183, 97.8),
        (184.8, 99.6),
        (184.8, 102),
        (192.4, 109.6),
        (192.4, 117.25),
        (192.4, 129.6),
        (192.6, 129.8),
    )
    draw(
        n,
        B,
        0.6,
        (192.6, 129.8),
        (191, 131.4),
        (189, 131.4),
        (188.2, 132.2),
        (187.2, 132.2),
        (186, 133.4),
        (186, 133.75),
    )

    def replace_chain(net, l, *pts):
        edges = {}
        for t in traces(b):
            n, ly, u, v, w = key(t)
            if n == net and ly == l:
                edges.setdefault(u, []).append((v, t, w))
                edges.setdefault(v, []).append((u, t, w))
        work = [(pts[0], [])]
        while work:
            p, path = work.pop()
            if p == pts[-1]:
                for t in path:
                    b.Delete(t)
                draw(net, l, 0.2, *pts)
                return
            for q, t, w in edges[p]:
                if w == 0.2 and t not in path:
                    work.append((q, path + [t]))
        raise AssertionError((net, l, pts))

    replace_chain(
        "C_CLKREQ_N", B, (167, 100.75), (169.5, 100.75), (172.75, 104), (175.25, 104), (200.75, 129.5)
    )
    replace_chain(
        "C_PWR_EN",
        B,
        (158.25, 106.75),
        (159.25, 105.75),
        (163.75, 105.75),
        (168.5, 110.5),
        (176, 110.5),
        (179, 113.5),
        (180.5, 113.5),
        (194.25, 127.25),
    )
    replace_chain(
        "M_PWR_EN",
        B,
        (84.25, 150),
        (84.25, 143.75),
        (80.25, 139.75),
        (80.25, 127),
        (80, 126.75),
        (80, 125.5),
        (95.5, 110),
        (101.5, 110),
        (103.25, 108.25),
        (109, 108.25),
        (110.75, 106.5),
    )
    replace_chain(
        "PI5V_M",
        B,
        (78.75, 139),
        (78.75, 127.75),
        (79.5, 127),
        (79.5, 125),
        (96, 108.5),
        (99, 108.5),
        (106.75, 100.75),
        (115, 100.75),
        (115.25, 100.5),
    )
    replace_chain("M_DET_WAKE", F, (122, 106), (123.25, 104.75), (123.25, 103), (126.175, 100.075))
    replace_chain("M_DET_WAKE", F, (86.25, 147.75), (86.25, 147.25), (92.75, 140.75))
    replace_chain("C_DET_WAKE", B, (184.75, 148), (191.75, 148), (193.25, 146.5))
    replace_chain(
        "PI5V_C", B, (182.5, 148.25), (183.75, 148.25), (184.25, 148.75), (192.25, 148.75), (194.5, 146.5)
    )
    replace_chain(
        "C_DET_WAKE",
        F,
        (194.25, 126.25),
        (195.25, 127.25),
        (195.25, 130),
        (198.5, 133.25),
        (198.5, 141),
        (193.25, 146.25),
        (193.25, 146.5),
    )
    replace_chain(
        "C_PWR_EN",
        F,
        (194.25, 127.25),
        (194.75, 127.75),
        (194.75, 130.5),
        (198, 133.75),
        (198, 140.75),
        (192.25, 146.5),
        (192, 146.5),
    )
    replace_chain(
        "PI5V_C",
        F,
        (194, 124.75),
        (195.75, 126.5),
        (195.75, 129.5),
        (199, 132.75),
        (199, 141.25),
        (197.75, 142.5),
        (197.75, 143.25),
        (194.5, 146.5),
    )
    for t in traces(b):
        n, l, u, v, w = key(t)
        if n == "PI5V_C" and l == F and u in [(201.475, 72.32), (202.6, 73.445), (202.6, 73.51)]:
            assert w == 0.18
            b.Delete(t)
    draw("PI5V_C", F, 0.18, (201.475, 72.32), (201.475, 72.385), (202.79, 73.7))
    # Merge collinear lead-ins without moving tangent endpoints or removing taps.
    from collections import defaultdict

    taps = {point(p.GetPosition()) for p in b.GetPads()} | {
        point(t.GetPosition()) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T
    }
    while True:
        joins = defaultdict(list)
        for t in traces(b):
            n, l, u, v, w = key(t)
            if n not in PAIRS | set(RAILS) | {"PI5V_C", "M_DET_WAKE", "C_PWR_EN"}:
                continue
            joins[n, l, u].append((t, v, w))
            joins[n, l, v].append((t, u, w))
        for (n, l, p), items in joins.items():
            if p in taps or len(items) != 2:
                continue
            (a, q, w), (c, r, w2) = items
            if w != w2:
                continue
            if not (
                (q[0] == p[0] == r[0])
                or (q[1] == p[1] == r[1])
                or abs((q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1])) < 1e-11
            ):
                continue
            b.Delete(a)
            b.Delete(c)
            draw(n, l, w, q, r)
            break
        else:
            break

    # Outer copper only. Leave a slot for each independent Kelvin trace.
    # Straight 45-degree boundaries, solid connections, island removal.
    def pour(net, ly, minimum, *pts):
        for u, v in pairwise((*pts, pts[0])):
            dx, dy = (round(abs(i - j), 6) for i, j in zip(u, v))
            assert dx == dy or not dx or not dy, (net, u, v)
        z = pcb.ZONE(b)
        z.SetLayer(ly)
        z.SetNet(b.FindNet(names[net]))
        z.SetZoneName("DUT " + net + " " + str(b.GetAreaCount()))
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetLocalClearance(pcb.FromMM(0.35))
        z.SetMinThickness(pcb.FromMM(minimum))
        z.SetAssignedPriority(b.GetAreaCount() + 1)
        z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        ring = z.Outline()
        ring.NewOutline()
        for u, v in pts:
            ring.Append(pcb.FromMM(u), pcb.FromMM(v))
        b.Add(z)

    pour(
        "M_3V3_IN",
        F,
        0.8,
        (109.8, 87.65),
        (109.8, 83),
        (119, 73.8),
        (121.5, 73.8),
        (121.5, 78),
        (112.35, 87.15),
        (112.35, 87.65),
    )
    pour(
        "M_1V5_IN",
        F,
        1,
        (123, 73.5),
        (126, 73.5),
        (129, 76.5),
        (129, 85),
        (127.5, 86.5),
        (125.5, 86.5),
        (125.5, 81),
        (123, 78.5),
    )
    pour(
        "C_3V3_IN",
        F,
        1,
        (141.75, 87.25),
        (141.75, 85),
        (150.5, 76.25),
        (160, 76.25),
        (163, 73.25),
        (166.5, 73.25),
        (166.5, 76.5),
        (161, 82),
        (154, 82),
        (149.5, 86.5),
        (144.25, 86.5),
        (143.5, 87.25),
    )
    pour(
        "C_12V_IN",
        F,
        0.9,
        (157.75, 87.25),
        (157.75, 83),
        (161.5, 83),
        (171.25, 73.25),
        (172, 73.25),
        (172, 77),
        (161.75, 87.25),
    )
    pour("C_AUX_IN", F, 0.8, (173, 73.5), (177, 73.5), (177, 85), (175.5, 86.5), (173, 86.5))
    for i, n in enumerate(RAILS[:2]):
        x = 114 + 16 * i
        pour(
            n,
            F,
            0.54,
            (x + 0.3, 87.5),
            (x + 0.3, 93.25),
            (x - 2.45, 96),
            (x - 4, 96),
            (x - 4, 95.5),
            (x - 1.25, 92.75),
            (x - 1.25, 89.05),
        )
    pour(
        "M_3V3",
        F,
        0.9,
        (98, 113.75),
        (98, 106),
        (109, 95),
        (112, 95),
        (112, 98),
        (102.5, 107.5),
        (102.5, 113.75),
    )
    pour(
        "M_3V3",
        B,
        0.95,
        (92.75, 129),
        (92.75, 123.75),
        (98.75, 117.75),
        (98.75, 112),
        (102, 112),
        (102, 120),
        (96.5, 125.5),
        (96.5, 129),
    )
    pour(
        "M_3V3",
        F,
        0.6,
        (88.25, 135),
        (88.25, 133.75),
        (92.75, 129.25),
        (92.75, 127.25),
        (96, 127.25),
        (96, 130.5),
        (91.5, 135),
    )
    pour(
        "M_3V3",
        B,
        0.55,
        (81.75, 125.75),
        (83, 125.75),
        (89.75, 132.5),
        (89.75, 135),
        (87.5, 135),
        (81.75, 129.25),
    )
    pour("M_3V3", F, 0.5, (68, 126.5), (68, 125), (70, 123), (83.25, 123), (83.25, 126.75), (68.25, 126.75))
    pour("M_1V5", F, 0.75, (93, 126.9), (93, 126), (124, 95), (128, 95), (128, 98), (99.1, 126.9))
    pour("M_1V5", F, 0.4, (71.5, 129), (91, 129), (91, 131), (73.5, 131))
    pour(
        "C_3V3",
        F,
        0.85,
        (146, 86.5),
        (152, 86.5),
        (157.5, 92),
        (157.5, 99.5),
        (167, 109),
        (167, 113),
        (171, 113),
        (187.5, 129.5),
        (187.5, 132.5),
        (184, 132.5),
        (170, 118.5),
        (164, 118.5),
        (160.5, 115),
        (160.5, 109),
        (149.75, 98.25),
        (149.75, 89.5),
        (147.5, 87.25),
        (146, 87.25),
    )
    pour(
        "C_3V3",
        B,
        0.6,
        (187.25, 134.5),
        (187.25, 131.9),
        (188.25, 130.9),
        (195.5, 130.9),
        (196.5, 131.9),
        (196.5, 134.5),
    )
    pour(
        "C_3V3",
        F,
        0.55,
        (185.25, 142.5),
        (185.25, 139),
        (187, 137.25),
        (187.75, 137.25),
        (187.75, 139.75),
        (188.75, 140.75),
        (194.4, 140.75),
        (195.75, 139.4),
        (195.75, 133),
        (197, 133),
        (197, 141),
        (195.5, 142.5),
    )
    pour(
        "C_12V",
        F,
        0.95,
        (162, 86.5),
        (168, 86.5),
        (176, 94.5),
        (176, 103),
        (178.75, 105.75),
        (178.75, 115),
        (195.75, 132),
        (195.75, 136),
        (194.75, 137),
        (194.75, 141),
        (192, 141),
        (192, 134.5),
        (174, 116.5),
        (174, 108),
        (171, 105),
        (171, 97.5),
        (164, 90.5),
        (164, 88.5),
        (162.75, 87.25),
        (162, 87.25),
    )
    pour(
        "C_AUX",
        F,
        0.85,
        (178, 86.25),
        (185, 86.25),
        (185, 96.5),
        (193.75, 105.25),
        (193.75, 130.25),
        (191, 130.25),
        (191, 111.5),
        (181, 101.5),
        (181, 89.5),
        (179, 87.5),
        (178, 87.5),
    )
    pour(
        "C_AUX",
        B,
        0.45,
        (185.25, 134),
        (185.25, 132.25),
        (189.5, 128),
        (193.5, 128),
        (193.5, 130.75),
        (189.25, 130.75),
        (186, 134),
    )
    return b


def kelvin(b):
    from audit_card_environment import polyset
    from pcb_supply_connectivity import _conductor
    from shapely import LineString, union_all

    gaps = {}
    for i, n in enumerate(RAILS):
        for k in (0, 1):
            name = n if k else n + "_IN"
            sh = b.FindFootprintByReference("R" + str(i + 7)).FindPadByNumber(str(1 + k))
            tp = b.FindFootprintByReference("TP" + str(8 + 2 * i + k)).FindPadByNumber("1")
            x, y = point(sh.GetPosition())
            pt = point(tp.GetPosition())
            knee = (x, 92.725 if k else 93.725)
            ss = {tuple(sorted(q)) for q in [(point(sh.GetPosition()), knee), (knee, pt)]}
            tt = [t for t in traces(b) if t.GetLayer() == F and short(t) == name]
            assert {key(t)[2:4] for t in tt if key(t)[-1] == 0.2} >= ss
            load = union_all(
                [polyset(z.GetFilledPolysList(F)) for z in b.Zones() if z.IsOnLayer(F) and short(z) == name]
                + [_conductor(t, F) for t in tt if key(t)[2:4] not in ss]
            )
            sense = union_all([LineString([(x, y + 1), knee, pt]).buffer(0.1), _conductor(tp, F)])
            gaps[name] = round(sense.distance(load), 4)
    return gaps


def stage(folder, cli):
    assert folder.resolve().is_relative_to(Path("build").resolve())
    with ZipFile(PREV) as z:
        for k in z.namelist():
            if not k.startswith(("hardware/", "review/3d/vendor/")):
                continue
            path = Path(z.extract(k, folder))
            if path.suffix in (".kicad_pro", ".kicad_sch", ".kicad_pcb"):
                path.write_bytes(path.read_bytes().replace(b"B1.13", b"B1.14"))
    stem = folder / TIMER_NATIVE
    path = stem.with_suffix(".kicad_pcb")
    pro = stem.with_suffix(".kicad_pro")
    raw = pro.read_bytes()
    b = pcb.LoadBoard(str(path))
    before = stats(b)
    route(b)
    b.BuildConnectivity()
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(path), b)
    pro.write_bytes(raw)
    post = stats(b)
    print({k: v for k, v in post.items() if k != "widths"}, flush=True)
    check = folder / "trial.json"
    subprocess.run(
        [
            cli,
            "pcb",
            "drc",
            "--all-track-errors",
            "--schematic-parity",
            "--format",
            "json",
            "-o",
            check,
            path,
        ],
        check=True,
    )
    results = json.loads(check.read_bytes())
    print("gaps", kelvin(b))
    print("sharp", list(sharp_track_joins(b))[:4])
    print("over", [(k[1], ls[0][0]) for k, ls, _ in runs(b)])
    for r in [e for k in ("violations", "unconnected_items", "schematic_parity") for e in results[k]]:
        print(
            r["type"],
            *[
                (q["description"].split(" on ")[0].split("/")[-1], q["pos"]["x"], q["pos"]["y"])
                for q in r["items"]
            ],
        )
    assert all(not results[k] for k in ("violations", "unconnected_items", "schematic_parity"))
    assert not any(post[k] for k in ("duplicates", "overlap_groups", "off_angle_gt_1nm", "sharp_joins"))
    assert post["via_count"] == before["via_count"] == 350
    assert min(kelvin(b).values()) >= 0.25
    (folder / "routing.json").write_text(
        json.dumps(
            {
                "before": before,
                "after": post,
                "kelvin_gap_mm": kelvin(b),
                "supply_zones": sum(z.GetNetname() != "GND" for z in b.Zones()),
            },
            indent=2,
        )
    )
    return stem
