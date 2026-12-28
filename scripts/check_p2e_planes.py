"""Compare the P2E artwork to drilled Gerbers and draw three registration details."""

import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import (
    Flash,
    GerberFile,
    Line,
    drill_data,
    pieces,
    shape,
)
from shapely import LineString, Point, box, union_all

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "review/a3-ntc-push-pull"
GAP = "centerline_gap_outside_explicit_launches_mm"
TRACE = "sensitive_reference_plane_windows"
DETAIL = [
    ("AUX_CT", "F", "In1", 129.13, 84.31),
    ("THERM_COLD_REF", "F", "In1", 126.48, 95.64),
    ("THERM_HOT_REF", "B", "In6", 128.87, 97.22),
]


def net(o):
    return o.attrs.get(".N", [""])[0].split("/")[-1] if isinstance(o.attrs, dict) else ""


class Plots:
    def __init__(self, z):
        self.cuts = union_all([g for g, plated in drill_data(z)])
        self.ground = {}
        self.tracks = defaultdict(list)
        self.widths = defaultdict(set)
        self.via = defaultdict(list)
        for layer in ("In1", "In6", "F", "B", "In2", "In3", "In4", "In5"):
            obs = GerberFile.from_string(z.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode("ascii")).objects
            if layer in ("In1", "In6"):
                # Ignore region labels. Form independent islands by physical union, then identify
                # the connected ground island from *every* GND via annulus.
                all_cu = union_all([shape(o) for o in obs]).difference(self.cuts)
                g = max(pieces(all_cu), key=lambda q: q.area)
                annuli = [shape(o) for o in obs if isinstance(o, Flash) and net(o) == "GND"]
                assert len(annuli) >= 160 and all(g.intersects(a) for a in annuli)
                self.ground[layer] = g
            for o in obs:
                if isinstance(o, Line):
                    self.tracks[net(o), layer].append(LineString([(o.x1, o.y1), (o.x2, o.y2)]))
                    self.widths[net(o), layer].add(o.aperture.diameter)
                if (
                    layer == "In1"
                    and isinstance(o, Flash)
                    and dict(o.aperture.attrs or ()).get(".AperFunction") == ("ViaPad",)
                ):
                    self.via[net(o)].append(Point(o.x, o.y).buffer(0.55))

    def project(self, name, layer, ref, edge=False):
        line = union_all(self.tracks[name, layer])
        assert not line.is_empty, (name, layer)
        skip = union_all(self.via[name] + ([box(99, -122, 131, -118.05)] if edge else []))
        inside = line.difference(skip)
        missing = inside.difference(self.ground[ref])
        return line, missing, inside


def compare(plots, board):
    rows = []
    for r in board[TRACE]:
        name, layer, ref = r["net"], r["signal_layer"].split(".")[0], r["reference_layer"].split(".")[0]
        line, gap, inside = plots.project(name, layer, ref, r["group"] in ("PCIe_data", "REFCLK"))
        assert abs(line.length - r["trace_length_mm"]) < 0.00001, (
            name,
            layer,
            line.length,
            r["trace_length_mm"],
        )
        assert abs(gap.length - r[GAP]) < 0.001, (name, layer, gap.length, r[GAP])
        rows.append(
            dict(
                net=name,
                layer=layer,
                plane=ref,
                kind=r["reference_relationship"],
                KiCad_mm=r[GAP],
                CAM_mm=round(gap.length, 7),
            )
        )
    assert len(rows) == 77
    assert {r["net"] for r in rows if r["CAM_mm"] > 1e-6} <= {
        "KELVIN_" + s for s in ("RX_1V1", "TX_1V1", "AUX_2V5", "SERDES_1V1")
    }
    return rows


def details(old, new):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="784" viewBox="0 0 1240 784" font-family="Segoe UI, sans-serif">',
        '<rect width="1240" height="784" fill="#f2f6f7"/>',
    ]

    def text(x, y, t, size=18, c="#133244"):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" font-weight="600" font-size="{size}">{t}</text>')

    text(28, 41, "E.1b    /    Drilled Gerber reference planes", 28)
    text(
        28,
        75,
        "Top view    ·    same scale    ·    highlighted length excludes own vias (0.55 mm radius)",
        17,
    )
    for x, color, label in [(814, "#218578", "GND"), (929, "#e0a438", "Trace"), (1050, "#e74069", "Gap")]:
        out.append(f'<rect x="{x}" y="24" width="24" height="17" fill="{color}"/>')
        text(x + 33, 39, label, 17)
    report = {}
    for i, (name, lay, ref, x, y) in enumerate(DETAIL):
        left = 28 + 399 * i
        text(left, 123, name, 21)
        text(left, 151, f"{lay}.Cu   /   {ref}.Cu     •     X {x:.2f}   Y {y:.2f} mm", 16)
        for j, p in enumerate([old, new]):
            line, gap, inside = p.project(name, lay, ref)
            (w,) = p.widths[name, lay]
            margin = inside.distance(p.ground[ref].boundary) - w / 2
            area = inside.buffer(w / 2, quad_segs=48).difference(p.ground[ref]).area
            if j:
                assert gap.length < 1e-7 and margin > 0 and area < 1e-9
            else:
                assert gap.length > 0.15
            report.setdefault(name, []).append(
                dict(
                    centerline_gap_mm=round(gap.length, 7),
                    width_mm=w,
                    projected_trace_gap_mm2=round(area, 9),
                    edge_margin_mm=round(margin, 7) if gap.is_empty else None,
                    track_mm=round(line.length, 7),
                    gap_to_plane_boundary_mm=round(inside.distance(p.ground[ref].boundary), 7),
                )
            )
            top = 170 + j * 282

            def render(g, color):
                sx, sy, s = left + 190, top + 113, 116

                def ring(r):
                    return (
                        "M"
                        + " ".join(f"{sx + (a - x) * s:.2f},{sy - (b + y) * s:.2f}" for a, b in r.coords)
                        + "Z"
                    )

                clip = g.intersection(box(x - 190 / s, -y - 113 / s, x + 190 / s, -y + 113 / s)).simplify(
                    0.001
                )
                d = "".join(ring(t.exterior) + "".join(ring(h) for h in t.interiors) for t in pieces(clip))
                if d:
                    out.append(f'<path fill-rule="evenodd" d="{d}" fill="{color}"/>')

            out.append(f'<rect x="{left}" y="{top}" width="380" height="226" fill="#142d42"/>')
            render(p.ground[ref], "#218578")
            render(p.cuts, "#041523")
            render(line.buffer(w / 2 + 0.016), "#122238")
            render(line.buffer(w / 2), "#ffce66")
            render(gap.buffer(w / 2 + 0.012), "#fc3765")
            text(
                left,
                top + 254,
                ("Revised" if j else "Previous") + f"     /     {gap.length:.3f} mm gap",
                18,
            )
    text(
        28,
        764,
        "Drill interiors removed    •    B.Cu viewed through the board    •    Geometric check only",
        16,
    )
    text(1015, 764, "1 mm", 15)
    out.append('<path d="M1080 759h116" stroke="#1d3447" stroke-width="4"/></svg>')
    return report, "".join(out).encode()


def verify(files, board):
    class Pack:
        def read(self, k):
            return files[k]

    with ZipFile(DIR / "A3-NTC-RAMP-R4-P2D.zip") as z:
        old = Plots(z)
    new = Plots(Pack())
    rows = compare(new, board)
    changes, svg = details(old, new)
    for k, (a, b) in changes.items():
        assert a["width_mm"] == b["width_mm"]
    result = dict(
        layout="E.1b",
        reference="D.2 local paths retained in original E.1",
        measured=False,
        excluded="0.55 mm own via radius, PCIe and REFCLK edge at Y >= 118.05 mm",
        changes=changes,
        windows=rows,
    )
    files["Checks/Reference.json"] = (json.dumps(result, indent=1) + "\n").encode()
    files["Drawings/P2E-planes.svg"] = svg
    return changes
