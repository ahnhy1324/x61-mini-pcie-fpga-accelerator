"""Read E.1h X2 polygons and plated drills, overlay the previous drill positions."""

import json
import math

from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from check_p2e_planes import net
from shapely import box, union_all

# Previous Excellon coordinates, including 1 um rounding at half units.
TILES = [
    ("C132   /   GND", "B", "GND", 105.46, 78.86, (105.737, 78.77), (105.194, 78.98)),
    ("L2   /   CORE_1V1", "F", "CORE_1V1", 118.88, 82.37, (119.052, 82.595), (118.667, 82.154)),
    ("U12.7   /   OUT1", "B", "USB_CC_HIGH_N", 121.87, 83.63, None, None),
    ("J3   /   VBUS", "F", "USB_VBUS_5V", 112.34, 77.58, (112.491, 77.381), (112.26, 77.92)),
    ("U1   /   IO_1V8", "F", "IO_1V8", 115.6, 96.13, (115.825, 96.013), (115.4, 96.4)),
    ("Closest pair   /   GND", "B", "GND", 107.95, 76.12, None, None),
    ("C56   /   GND", "B", "GND", 116.55, 103.65, None, None),
    ("U4 + C7   /   GND", "F", "GND", 105.80, 81.38, (105.47, 81.60), (106.05, 81.65)),
    ("C133   /   GND", "B", "GND", 101.64, 85.03, (101.87, 84.865), (101.29, 84.865)),
    ("J3   /   GND", "F", "GND", 118.68, 76.90, None, None),
    ("U11   /   GND", "B", "GND", 112.50, 90.9, None, None),
    ("U18   /   GND", "F", "GND", 107.16, 110.68, None, None),
    ("R26   /   IO_1V8", "B", "IO_1V8", 107.13, 109.98, None, None),
    ("R100   /   IO sense", "B", "SENSE_IO_1V8", 103.23, 100.28, None, None),
    ("U15   /   FT_TDO", "B", "FT_TDO", 121.64, 88.56, None, None),
    ("U2.8   /   GND", "B", "GND", 125.76, 111.275, (125.775, 111.275), None),
    ("SerDes   /   Kelvin sense", "F", "KELVIN_SERDES_2V5", 101.07, 98.16, (100.698, 98.558), None),
    ("Minimum ring   /   GND", "B", "GND", 112.20, 105.20, None, None),
]


def draw(files):
    class Reader:
        def read(self, k):
            return files[k]

    report = json.loads(files["Checks/Drill-screen.json"])

    def remap(p):
        (row,) = [r for r in report["records"] if math.dist(r["before_mm"], p) < 0.00071]
        q = tuple(row["drill_mm"])
        if p != q:
            ring(p, row["hole_mm"])
        return q

    drills = {tuple(q["drill_mm"]): q for q in report["records"]}
    holes = [h for h, p in drill_data(Reader()) if p]
    layers = {}
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 2226" width="1320" height="2226" font-family="Arial,sans-serif" fill="#153343">',
        "<title>P2E E.1h copper and drill comparison with E.1g</title>",
        '<rect width="1320" height="2226" fill="#eef3f5"/>',
        '<text x="34" y="47" font-size="30" font-weight="bold">P2E   /   Copper and hole spacing</text>',
        '<text x="1285" text-anchor="end" y="46" font-size="19">E.1h    •    8 layers    /    X2 + Excellon</text>',
        '<text x="34" y="80" font-size="19">View from top   •   2.40 mm per field   •   Holes drawn at nominal diameter   •   Labels assume +50 µm on both diameters</text>',
    ]
    for i, (label, layer, signal, cx, cy, old, peer) in enumerate(TILES):
        if layer not in layers:
            objects = GerberFile.from_string(files[f"CAM/x61_accel-{layer}_Cu.gbr"].decode("ascii")).objects
            layers[layer] = [(net(o), shape(o)) for o in objects]
        s = 170
        clip = box(cx - 1.2, -cy - 0.65, cx + 1.2, -cy + 0.65)
        x = 30 + 426 * (i % 3)
        y = 108 + 339 * (i // 3)
        out.extend(
            [
                f'<g transform="translate({x} {y})"><rect width="408" height="323" rx="10" fill="white"/>',
                f'<text x="14" y="29" font-size="21" font-weight="bold">{label}</text><text x="393" y="29" text-anchor="end" font-size="17">{layer}.Cu</text>',
                '<g transform="translate(0 44)"><rect width="408" height="221" fill="#132d41"/>',
            ]
        )

        def path(g, color):
            for pg in pieces(g.buffer(0).simplify(0.0008)):
                d = ""
                for ring in [pg.exterior, *pg.interiors]:
                    d += (
                        "M"
                        + " ".join(
                            f"{204 + (a - cx) * s:.2f},{110.5 + (-b - cy) * s:.2f}" for a, b in ring.coords
                        )
                        + "Z"
                    )
                out.append(f'<path fill-rule="evenodd" fill="{color}" d="{d}"/>')

        nearby = [(n, g) for n, g in layers[layer] if g.intersects(clip)]
        # X2 pours can lack .N. Resolve connected copper locally from
        # labelled flashes and lines, rather than coloring a joined fill as foreign.
        group = {True: [], False: []}
        for island in pieces(union_all([g.intersection(clip) for n, g in nearby]).buffer(0)):
            names = {
                n for n, g in nearby if n and g.intersects(island) and g.intersection(island).area > 1e-9
            }
            assert signal not in names or names == {signal}
            group[signal in names].append(island)
        assert group[True]
        if i == 0:
            # Entire former 47 um slot must be covered by the C132 return.
            assert union_all(group[True]).covers(box(105.44, -78.77, 105.487, -78.54))
        for wanted, color in ((False, "#7797a8"), (True, "#51d6b3")):
            path(union_all(group[wanted]), color)
        path(union_all([h.intersection(clip) for h in holes if h.intersects(clip)]), "#071626")

        def xy(p):
            return 204 + (p[0] - cx) * s, 110.5 + (p[1] - cy) * s

        def ring(p, d):
            x0, y0 = xy(p)
            out.append(
                f'<circle cx="{x0:.2f}" cy="{y0:.2f}" r="{s * d / 2:.2f}" stroke="#ffac63" stroke-width="2.4" fill="none" stroke-dasharray="4 3"/>'
            )

        if peer or i == 5:
            if old:
                orig = peer
                a, peer = remap(old), remap(peer)
                assert drills[a]["net"].split("/")[-1] == signal
            else:
                a, peer = map(tuple, report["closest"]["positions_mm"])
                assert all(math.dist(k, (cx, cy)) < 0.4 for k in (a, peer))
            r, t = (drills[k]["hole_mm"] / 2 for k in (a, peer))

            def gap(p, q):
                return 1000 * (math.dist(p, q) - r - t) - 50

            def point(p, q, r):
                return xy([v + (w - v) * r / math.dist(p, q) for v, w in zip(p, q)])

            p, q = point(a, peer, r), point(peer, a, t)
            out.append(
                f'<path d="M{p[0]:.2f} {p[1]:.2f}L{q[0]:.2f} {q[1]:.2f}" stroke="#ffe480" stroke-width="2.5"/>'
            )
            desc = (
                f"{gap(old, orig):.2f} → {gap(a, peer):.2f} µm"
                if old
                else f"Board minimum    {gap(a, peer):.2f} µm"
            )
        elif i in (15, 16):
            assert drills[remap(old)]["net"] == signal
            desc = "Ground via moved 225 µm" if i == 15 else "Sense via clear of edge"
        elif i == 17:
            v = min(
                drills.values(),
                key=lambda v: (v["min_mm"] - v["hole_mm"]) / 2 - math.dist(v["after_mm"], v["drill_mm"]),
            )
            assert math.dist(v["after_mm"], (cx, cy)) < 0.01
            margin = (
                500 * (v["min_mm"] - v["hole_mm"]) - 1000 * math.dist(v["after_mm"], v["drill_mm"]) - 50
            )
            desc = f"{margin:.2f} µm with 25 µm radial loss"
        elif i >= 9:
            desc = [
                "Three ground contacts",
                "Pins 35 and 36",
                "Straight return to via",
                "One feed into R26.1",
                "45° entry to divider",
                "Direct to pad 9",
            ][i - 9]
        elif i == 6:
            desc = "Single diagonal to C56.2"
        else:
            desc = "Direct connection to OUT1"
        out.append(
            f'</g><text x="204" y="301" font-size="21" text-anchor="middle" font-weight="bold">{desc}</text></g>'
        )
    for k, (fill, txt) in enumerate(
        [
            ("#25ad93", "Selected net"),
            ("#7797a8", "Other / unlabelled"),
            ("#071626", "PTH bore"),
            ("#ed8b35", "E.1g bore (dashed)"),
            ("#e8bf47", "Measured pair"),
        ]
    ):
        x = 40 + 252 * k
        out.append(
            f'<rect x="{x}" y="2167" height="17" width="22" rx="3" fill="{fill}"/><text x="{x + 32}" y="2182" font-size="18">{txt}</text>'
        )
    return ("\n".join(out) + "\n</svg>\n").encode()
