"""Compare the P2E artwork to drilled Gerbers and draw before/after details."""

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
from shapely import LineString, Point, STRtree, box, union_all
from shapely.affinity import scale
from shapely.geometry import mapping
from shapely.ops import nearest_points

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "review/a3-ntc-push-pull"
GAP = "centerline_gap_outside_explicit_launches_mm"
TRACE = "sensitive_reference_plane_windows"
DETAIL = [
    ("AUX_CT", "F", "In1", 129.13, 84.31),
    ("THERM_COLD_REF", "F", "In1", 126.48, 95.64),
    ("THERM_HOT_REF", "B", "In6", 128.87, 97.22),
    ("KELVIN_AUX_2V5", "F", "In1", 114.45, 100.72),
    ("KELVIN_RX_1V1", "F", "In1", 121.4, 101.775),
    ("KELVIN_TX_1V1", "F", "In1", 123.05, 101.775),
    ("KELVIN_SERDES_1V1", "F", "In1", 106.42, 102.68),
]


def net(o):
    return o.attrs.get(".N", [""])[0].split("/")[-1] if isinstance(o.attrs, dict) else ""


class Plots:
    def __init__(self, z):
        holes = drill_data(z)
        self.cuts = union_all([g for g, _ in holes])
        plated = [g for g, through in holes if through]
        drill_index = STRtree(plated)
        self.clearances = {}
        self.ground = {}
        self.tracks = defaultdict(list)
        self.apertures = defaultdict(list)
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
                # Match the Gerber flashes to independent PTH data, then measure
                # from the hole and the land separately to actual return copper.
                clearances = {}
                for o in obs:
                    if (
                        not isinstance(o, Flash)
                        or net(o) == "GND"
                        or dict(o.aperture.attrs or ()).get(".AperFunction") != ("ViaPad",)
                    ):
                        continue
                    xy = Point(o.x, o.y)
                    idx = drill_index.nearest(xy)
                    hole = plated[idx]
                    assert hole.centroid.distance(xy) < 0.0015 and idx not in clearances
                    clearances[idx] = (hole.distance(g), shape(o).distance(g), net(o), [o.x, -o.y])
                distance, _, name, xy = min(clearances.values())
                land = min(q[1] for q in clearances.values())
                self.clearances[layer] = dict(
                    foreign_vias=len(clearances),
                    area_mm2=round(g.area, 4),
                    min_hole_mm=round(distance, 6),
                    min_land_mm=round(land, 6),
                    min_hole_net=name,
                    min_hole_at_mm=xy,
                    plus40_diameter_min_hole_mm=round(distance - 0.02, 6),
                )
            for o in obs:
                if isinstance(o, Line):
                    self.tracks[net(o), layer].append(LineString([(o.x1, o.y1), (o.x2, o.y2)]))
                    self.widths[net(o), layer].add(o.aperture.diameter)
                    self.apertures[net(o), layer].append(o.aperture.diameter)
                if (
                    layer == "In1"
                    and isinstance(o, Flash)
                    and dict(o.aperture.attrs or ()).get(".AperFunction") == ("ViaPad",)
                ):
                    self.via[net(o)].append(Point(o.x, o.y).buffer(0.55))

    def ribbon(self, name, layer, edge=False):
        # Apply the aperture per segment, union the end caps, then mask the
        # launch. Buffering the clipped centerline can count excluded copper.
        skip = union_all(self.via[name] + ([box(99, -122, 131, -118.05)] if edge else []))
        return union_all(
            [
                g.buffer(w / 2, quad_segs=48)
                for g, w in zip(self.tracks[name, layer], self.apertures[name, layer], strict=True)
            ]
        ).difference(skip)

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
        copper = plots.ribbon(name, layer, r["group"] in ("PCIe_data", "REFCLK"))
        outside = copper.difference(plots.ground[ref])
        rows.append(
            dict(
                net=name,
                layer=layer,
                plane=ref,
                kind=r["reference_relationship"],
                KiCad_mm=r[GAP],
                projected_trace_gap_mm2=round(outside.area, 9),
                outside_geometry=(
                    mapping(scale(outside, xfact=1, yfact=-1, origin=(0, 0)))
                    if outside.area > 1e-9
                    else None
                ),
                width_mm=sorted(plots.widths[name, layer]),
                track_mm=round(line.length, 7),
                CAM_mm=round(gap.length, 7),
            )
        )
    assert len(rows) == 77
    assert not any(r["CAM_mm"] or r["KiCad_mm"] for r in rows)
    assert not any(r["projected_trace_gap_mm2"] for r in rows)
    return rows


def registration(p, survey, windows):
    """Distance to first touch with the drilled ground boundary, not a board tolerance."""
    rows = []
    for window, signal in zip(windows, survey["sensitive_reference_plane_windows"], strict=True):
        name, layer, plane = window["net"], window["layer"], window["plane"]
        edge = signal["group"] in ("PCIe_data", "REFCLK")
        _, missing, inside = p.project(name, layer, plane, edge)
        assert missing.is_empty
        if inside.is_empty:
            rows.append(
                dict(
                    net=name,
                    layer=layer,
                    plane=plane,
                    kind=window["kind"],
                    group=signal["group"],
                    center_um=None,
                    status="masked",
                )
            )
            continue
        # Treat the already drilled reference as a rigid body. Keep the
        # nominal launch masks fixed to the signal and use radial displacement.
        boundary = p.ground[plane].boundary
        a, b = nearest_points(inside, boundary)
        copper = p.ribbon(name, layer, edge)
        u, dest = nearest_points(copper, boundary)
        rows.append(
            dict(
                net=name,
                layer=layer,
                plane=plane,
                kind=window["kind"],
                group=signal["group"],
                center_um=round(a.distance(b) * 1000, 4),
                edge_um=round(u.distance(dest) * 1000, 4),
                edge_at_mm=[round(u.x, 6), round(-u.y, 6)],
                edge_plane_shift_to_touch_um=[
                    round((u.x - dest.x) * 1000, 4),
                    round((dest.y - u.y) * 1000, 4),
                ],
                copper_gap_mm2=window["projected_trace_gap_mm2"],
                status="contact_boundary"
                if edge and abs(a.y + 118.05) < 1e-7 and a.distance(b) < 1e-7
                else "interior",
                covered_length_mm=round(inside.length, 7),
                at_mm=[round(a.x, 6), round(-a.y, 6)],
                plane_shift_to_touch_um=[round((a.x - b.x) * 1000, 4), round((b.y - a.y) * 1000, 4)],
            )
        )
    assert len(rows) == 77
    return sorted(rows, key=lambda r: r["center_um"] if r["center_um"] is not None else float("inf"))


def details(old, new):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="2798" viewBox="0 0 1240 2798" font-family="Segoe UI, sans-serif">',
        '<rect width="1240" height="2798" fill="#f2f6f7"/>',
    ]

    def text(x, y, t, size=18, c="#133244"):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" font-weight="600" font-size="{size}">{t}</text>')

    text(28, 41, "E.1f    /    Drilled Gerber reference planes", 28)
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
    frames = DETAIL + [
        ("FPGA_TX_P", "F", "In1", 109.91, 106.27),
        ("KELVIN_AUX_2V5", "F", "In1", 112.6, 100.0),
        ("KELVIN_SERDES_2V5", "F", "In1", 114.6, 106.42),
        ("CT_U20_1", "B", "In6", 107.19, 97.03),
        ("REFCLK_N", "B", "In6", 111.15, 116.39),
    ]
    for index, (name, lay, ref, x, y) in enumerate(frames):
        i = index % 3
        dy = index // 3 * 668
        left = 28 + 399 * i
        text(left, 123 + dy, name + ("  /  via edge" if index == 8 else ""), 20)
        text(left, 151 + dy, f"{lay}.Cu   /   {ref}.Cu     •     X {x:.2f}   Y {y:.2f} mm", 16)
        for j, p in enumerate([old, new]):
            edge = name in ("FPGA_TX_P", "REFCLK_N")
            line, gap, inside = p.project(name, lay, ref, edge)
            widths = sorted(p.widths[name, lay])
            copper = p.ribbon(name, lay, edge)
            outside = copper.difference(p.ground[ref])
            area = outside.area
            margin = copper.distance(p.ground[ref].boundary) if area < 1e-9 else None
            key = "escape" if name == "FPGA_TX_P" else name
            if j:
                assert gap.is_empty and area <= report[key][0]["projected_trace_gap_mm2"] + 1e-9, (
                    name,
                    area,
                )
                if not name.startswith("KELVIN_"):
                    assert margin and margin > 0
            elif not edge and index < 7:
                assert gap.length > 0.15
            if index != 8:
                report.setdefault(key, []).append(
                    dict(
                        centerline_gap_mm=round(gap.length, 7),
                        width_mm=widths,
                        projected_trace_gap_mm2=round(area, 9),
                        edge_margin_mm=round(margin, 7) if margin is not None else None,
                        track_mm=round(line.length, 7),
                        gap_to_plane_boundary_mm=round(inside.distance(p.ground[ref].boundary), 7),
                        focus_mm=[x, y],
                    )
                )
            top = 170 + j * 282 + dy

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
            render(copper.buffer(0.016), "#122238")
            render(copper, "#ffce66")
            render(outside, "#fc3765")
            text(
                left,
                top + 254,
                ("E.1f" if j else "D.2") + f"   /   {gap.length:.3f} mm   /   {area:.4f} mm²",
                17,
            )
    text(
        28,
        2768,
        "Labels show the full trace outside GND    •    centre length / copper area    •    nominal geometry",
        16,
    )
    text(1015, 2768, "1 mm", 15)
    out.append('<path d="M1080 2763h116" stroke="#1d3447" stroke-width="4"/></svg>')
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
        layout="E.1f",
        plane_clearance=new.clearances,
        reference="P2D D.2 Gerbers",
        area_method="Union of each segment at its aperture width, minus launch masks and drilled ground copper. XY in KiCad mm.",
        edge_windows=sum(r["projected_trace_gap_mm2"] > 0 for r in rows),
        measured=False,
        excluded="0.55 mm own via radius, PCIe and REFCLK edge at Y >= 118.05 mm",
        tx_escape=changes.pop("escape"),
        additional_details={k: changes.pop(k) for k in ("KELVIN_SERDES_2V5", "CT_U20_1", "REFCLK_N")},
        changes=changes,
        registration=registration(new, board, rows),
        registration_model="Rigid translation of drilled ground. Launch masks stay on the trace. Each track uses its own worst direction. Distances rounded to 0.0001 um. Masked rows have no residual centerline.",
        windows=rows,
    )
    files["Checks/Reference.json"] = (json.dumps(result, indent=1) + "\n").encode()
    files["Drawings/P2E-planes.svg"] = svg
    return changes
