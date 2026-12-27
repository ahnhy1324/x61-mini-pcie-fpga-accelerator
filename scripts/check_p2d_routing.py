"""Compare actual X2 plots. Only the changed debug region is drawn. Dimensions in mm."""

import csv
import json
import math
from collections import Counter, defaultdict
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import (
    LAYERS,
    Flash,
    Line,
    Region,
    drill_data,
    pieces,
    shape,
)
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from shapely import STRtree, box, union_all

DEST = Path("review/a3-ntc-push-pull/A3-P2D-routing.svg")
REPORT = Path("docs/data/a3-p2d-routing.json")
PG, DB, OK = "/debug/PG_BUF", "/debug/DONE_BUF", "ALL_RAILS_OK"
COLORS = {
    PG: "#ffb449",
    DB: "#56e6de",
    OK: "#f398db",
    "DONE": "#fc7176",
    "CORE_1V1": "#709d48",
    "IO_1V8": "#547bbf",
}


def audit(z):
    stack = {}
    vias = defaultdict(set)
    widths = defaultdict(set)
    tracks = defaultdict(list)
    short = []
    for l in LAYERS:
        objs = list(copper_objects(z, l))
        shapes = [shape(o) for o in objs]
        stack[l] = [(net(o), g, isinstance(o, Region)) for o, g in zip(objs, shapes)]
        tree = STRtree(shapes)
        for i, o in enumerate(objs):
            n = net(o)
            if isinstance(o, Flash) and dict(o.aperture.attrs or {}).get(".AperFunction") == ("ViaPad",):
                vias[n].add((o.x, -o.y))
            if not isinstance(o, Line):
                continue
            length = math.hypot(o.x1 - o.x2, o.y1 - o.y2)
            tracks[n].append(length)
            widths[n].add(o.aperture.diameter)
            if length >= 0.1 - 1e-9:
                continue
            near = [j for j in tree.query(shapes[i], "intersects") if j != i and net(objs[j]) == n]

            def covered(types):
                return (
                    shapes[i]
                    .difference(union_all([shapes[j] for j in near if isinstance(objs[j], types)]))
                    .area
                    < 1e-9
                )

            if covered(Flash):
                label = "land"
            elif covered((Line, Flash)):
                label = "trace_land"
            elif covered((Line, Flash, Region)):
                label = "zone"
            elif any(isinstance(objs[j], Flash) for j in near):
                label = "partial"
            else:
                label = "exposed"
            short.append(
                (
                    l,
                    n,
                    round(o.x1, 6),
                    round(-o.y1, 6),
                    round(o.x2, 6),
                    round(-o.y2, 6),
                    round(length, 7),
                    o.aperture.diameter,
                    label,
                )
            )
    names = [
        PG,
        DB,
        OK,
        "INIT_N",
        "DONE",
        "/debug/LED_PG_K",
        "/debug/LED_PWR_A",
        "/debug/LED_DONE_K",
        "JTAG_TMS",
        "USB_EECLK",
        "INPUT_OK",
    ]
    items = {
        n: dict(
            mm=round(sum(tracks[n]), 5),
            vias=len(vias[n]),
            segments=len(tracks[n]),
            widths_mm=sorted(widths[n]),
        )
        for n in names
    }
    return (
        dict(routes=items, short=dict(sorted(Counter(r[-1] for r in short).items())), count=len(short)),
        stack,
        short,
    )


def picture(panels):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="926" viewBox="0 0 1340 926" role="img" aria-label="D.1 and D.2 Gerber detail on In3 and In5"><rect width="1340" height="926" fill="#101e2e"/>'
    ]

    def label(x, y, t, color="#ecf4ff", s=21, bold=500):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, Malgun Gothic, sans-serif" font-weight="{bold}" font-size="{s}">{t}</text>'
        )

    label(25, 44, "P2D   /   표시 신호 배선과 전원면", s=29, bold=700)
    label(966, 41, "Gerber X2  ·  8층  ·  동일 배율", s=20, color="#afc4dc")
    for k, x in [(PG, 26), (DB, 201), (OK, 407), ("DONE", 637), ("CORE_1V1", 810), ("IO_1V8", 1034)]:
        out.append(f'<rect x="{x}" y="72" width="22" height="13" rx="2" fill="{COLORS[k]}"/>')
        label(x + 32, 86, k.split("/")[-1], s=20)

    def pane(i, title, idx, l, y):
        left = 24 + 326 * i
        color = "#b6c7d8" if not idx else "#69ebcd"
        label(left + 4, 131, title, color, 23, 700)
        out.append(f'<rect x="{left}" y="150" width="312" height="696" fill="#07101c" stroke="#38516a"/>')
        stack, holes = panels[idx]
        rect = box(100, -y - 29, 113, -y)
        out.append(f'<g transform="translate({left} 150) scale(24 -24) translate(-100 {y})">')

        def paint(g, c):
            if g.disjoint(rect):
                return
            for poly in pieces(g.intersection(rect).simplify(0.003)):
                if poly.area < 1e-7:
                    continue
                d = "".join(
                    "M" + " ".join(f"{a:.4f},{b:.4f}" for a, b in ring.coords) + "Z"
                    for ring in [poly.exterior, *poly.interiors]
                )
                out.append(f'<path d="{d}" fill="{c}" fill-rule="evenodd"/>')

        for n, g, zone in sorted(stack[l], key=lambda q: not q[2]):
            paint(g, COLORS.get(n, "#386182" if n == "GND" else "#455261" if zone else "#8191a4"))
        for g, p in holes:
            paint(g, "#050a15")
        out.append("</g>")
        out.append(f'<path stroke="#d2ddeb" stroke-width="2" d="M{left + 9} 870h48m-48 -4v8m48 -8v8"/>')
        label(left + 67, 876, "2 mm", s=16)
        label(left + 146, 876, f"Y {y}–{y + 29} mm", "#a3bacd", 16)

    for i, title in enumerate(["In3    /    D.1", "In3    /    D.2", "In5    /    D.1", "In5    /    D.2"]):
        pane(i, title, i % 2, "In3" if i < 2 else "In5", 76 if i < 2 else 81)
    label(
        26,
        909,
        "X 100–113 mm     ·     검은 점은 드릴입니다. 각 층에 찍힌 비아 랜드는 이 층에서 지나가는 신호와 구분해 봅니다.",
        "#abc4da",
        17,
    )
    return ("\n".join(out + ["</svg>"]) + "\n").encode()


def include(files, root):
    # Use the actual previous artwork in Git, including the IO0 revision on In5.
    import subprocess
    from io import BytesIO

    path = "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip"
    prior = BytesIO(
        subprocess.check_output(["git", "show", "1f5606d55c0b87185af61934f54aed606c481367:" + path])
    )
    with ZipFile(prior) as a, ZipFile(root / "layers.zip") as b:
        before, old, _ = audit(a)
        after, new, rows = audit(b)
        assert json.loads(a.read("Checks/CAM.json"))["artwork"] == "D.1"
        c = json.loads(b.read("Checks/CAM.json"))
        assert before["count"] == 213 and after["count"] == c["routing"]["below_100um"] == 180
        assert [after["routes"][n]["vias"] for n in (PG, DB, OK)] == [5, 5, 7]
        for n in (PG, DB, OK):
            assert after["routes"][n]["mm"] < before["routes"][n]["mm"]
        from check_a3_ntc_routes import HIGH_SPEED

        # Test the projection of the entire high-speed copper (including pads)
        # against both reference fills. Distinguish rounding from actual voids.
        fast = union_all([g for ls in new.values() for k, g, _ in ls if k.lstrip("/") in HIGH_SPEED])
        zones = {}
        for l, n in [
            ("In1", "GND"),
            ("In2", "USB_MAIN_3V3"),
            ("In3", "CORE_1V1"),
            ("In3", "VIN_PROTECTED"),
            ("In4", "IO_1V8"),
            ("In5", "IO_1V8"),
            ("In6", "GND"),
        ]:
            u, v = [union_all([g for k, g, reg in q[l] if reg and k == n]) for q in [old, new]]
            zones[l + " " + n] = {
                "before": u.area,
                "after": v.area,
                "lost": u.difference(v).area,
                "added": v.difference(u).area,
            }
            if n == "GND":
                missing = u.difference(v)
                change = missing.intersection(fast).area
                assert change < 1e-7
                zones[l + " " + n]["loss_under_high_speed"] = change
        assert zones["In5 IO_1V8"]["lost"] < 1e-7 and zones["In2 USB_MAIN_3V3"]["lost"] < 1e-6
        svg = picture([(old, list(drill_data(a))), (new, list(drill_data(b)))])
    data = {"D.1": before, "D.2": after, "zone_mm2": zones}
    report = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    DEST.write_bytes(svg)
    REPORT.write_bytes(report)
    text = StringIO()
    writer = csv.writer(text)
    writer.writerow("layer net start_X_mm start_Y_mm end_X_mm end_Y_mm length_mm width_mm coverage".split())
    writer.writerows(sorted(rows))
    files["Checks/Routing/short.csv"] = text.getvalue().encode()
    files["Checks/Routing/summary.json"] = report
    files["Drawings/P2D-routing.svg"] = svg
