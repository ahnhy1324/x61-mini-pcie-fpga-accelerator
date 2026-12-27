"""Reconstruct the mating areas of P2 from Gerber X2 and Excellon."""

import io
import json
import subprocess
from collections import Counter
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
from gerbonara.graphic_objects import Arc
from shapely import box, union_all


def art(files, layer):
    return GerberFile.from_string(files.read(f"CAM/x61_accel-{layer}.gbr").decode("ascii")).objects


def graphic(o):
    if not isinstance(o, Arc):
        return shape(o)
    # Semicircles forming test pad outlines. Interpolate other arcs too.
    return union_all([shape(t) for t in o.approximate(max_error=0.0002)])


def mask(files, side):
    return [(o.attrs.get(".C", ("",))[0], shape(o)) for o in art(files, side + "_Mask")]


def ink(files, side):
    return [graphic(o) for o in art(files, side + "_Silkscreen") if o.polarity_dark]


holds = [box(100, -75.8, 105.8, -70), box(124.2, -75.8, 130, -70)]


def evidence(objects):
    from dataclasses import replace

    for o in objects:
        if isinstance(o, (Line, Flash)):
            attrs = tuple(sorted(o.attrs.items()))
            aperture = repr(replace(o.aperture, original_number=None))
            location = (o.x, o.y) if isinstance(o, Flash) else (o.x1, o.y1, o.x2, o.y2)
            yield (attrs, location, aperture, o.polarity_dark)
        else:
            yield ("region", shape(o).normalize().wkb)


def inspect(files):
    holes = drill_data(files)
    slots = [g for g, p in holes if p and g.area > 0.3]

    def bounds(g):
        return tuple(round(x, 5) for x in g.bounds)

    assert len(slots) == 4 and {bounds(g) for g in slots} == {
        (x - 0.25, a, x + 0.25, b)
        for x in (109.6, 120.4)
        for a, b in ((-73.52, -71.72), (-76.875, -74.825))
    }
    assert {bounds(g) for g, p in holes if not p} == {
        (101.6, -74.2, 104.2, -71.6),
        (125.8, -74.2, 128.4, -71.6),
    }
    data = {"grounded_slots_per_layer": {}, "masks": {}, "mounts": [], "exposed_probe_clearance_mm": {}}
    for layer in ("F", "B", "In1", "In2", "In3", "In4", "In5", "In6"):
        copper = art(files, layer + "_Cu")
        shields = []
        fingers = set()
        for o in copper:
            if not isinstance(o, Flash):
                continue
            ref, pin = o.attrs.get(".P", (None, None))[:2]
            if ref == "J1":
                fingers.add(int(pin))
            if (ref, pin) == ("J3", "SH") or (layer.startswith("In") and o.attrs.get(".C") == ("J3",)):
                assert o.attrs[".N"] == ("GND",)
                shields.append(shape(o))
        assert len(shields) == 4 and all(sum(g.contains(s) for g in shields) == 1 for s in slots)
        data["grounded_slots_per_layer"][layer] = len(shields)
        if layer not in ("F", "B"):
            continue
        assert fingers == set(range(1 if layer == "F" else 2, 53, 2))
        openings = mask(files, layer)
        printing = ink(files, layer)
        nonfinger = [(g, r) for r, g in openings if r != "J1"]
        dist, ref = min((120.95 + g.bounds[1], r) for g, r in nonfinger)
        assert dist >= (4.2 if layer == "F" else 5.6)
        data["masks"][layer] = {"edge_mm": round(dist, 4), "ref": ref, "fingers": len(fingers)}
        for side, h in zip(("left", "right"), holds):
            dm, r = min((g.distance(h), r) for g, r in nonfinger)
            ds = min(g.distance(h) for g in printing)
            assert dm > 0.2 and ds > 0.15
            data["mounts"].append(
                {
                    "face": layer,
                    "side": side,
                    "mask_mm": round(dm, 5),
                    "mask_ref": r,
                    "ink_mm": round(ds, 5),
                }
            )
        if layer == "F":
            for r in ("TP12", "TP14"):
                (g,) = [g for g, ref in nonfinger if ref == r]
                assert all(g.disjoint(hole) for hole, _ in holes)
                data["exposed_probe_clearance_mm"][r] = round(g.distance(holds[1]), 5)
    return data


def compare(prior, latest):
    evidence_by_layer = {}
    for layer in ("F", "B", "In1", "In2", "In3", "In4", "In5", "In6"):
        a, b = (Counter(evidence(art(z, layer + "_Cu"))) for z in (prior, latest))
        for diff, n in ((a - b, 5), (b - a, 6)):
            assert sum(diff.values()) == (n if layer == "F" else 0)
            for attrs, loc, aperture, dark in diff:
                assert dict(attrs)[".N"] in (("USB_VBUS_5V",), ("USB_CC_HIGH_N",)) and dark
        evidence_by_layer[layer] = [sum((a - b).values()), sum((b - a).values())]
    assert Counter((g.normalize().wkb, p) for g, p in drill_data(prior)) == Counter(
        (g.normalize().wkb, p) for g, p in drill_data(latest)
    )
    return evidence_by_layer


def test_collisions(root, cli):
    """Use an isolated project copy to prove the new courtyards actually fire."""
    from shutil import copyfile
    from tempfile import TemporaryDirectory

    import pcbnew as pc
    from shape_a3_reset_power import mm

    src = root / "Hardware/Card/x61_accel.kicad_pcb"
    moves = {
        "TP14": ("J1", 124.725, 76.075),
        "R120": ("J1", 110, 116.15),
        "Q1": ("J1", 122, 117.5),
        "C33": ("J3", 115.5, 76.95),
    }
    with TemporaryDirectory(dir=root) as folder:
        path = Path(folder) / src.name
        brd = pc.LoadBoard(str(src.resolve()))
        for ref, (_, x, y) in moves.items():
            brd.FindFootprintByReference(ref).SetPosition(mm((x, y)))
        brd.BuildConnectivity()
        pc.SaveBoard(str(path.resolve()), brd)
        copyfile(src.with_suffix(".kicad_pro"), path.with_suffix(".kicad_pro"))
        log = path.with_suffix(".json")
        subprocess.run(
            [cli, "pcb", "drc", "--format", "json", "-o", log, path], check=True, stdout=subprocess.PIPE
        )
        matches = set()
        for row in json.loads(log.read_bytes())["violations"]:
            if row["type"] == "courtyards_overlap":
                matches.add(tuple(sorted(item["description"].split()[-1] for item in row["items"])))
        assert matches == {tuple(sorted([r, v[0]])) for r, v in moves.items()}, matches
    return sorted(matches)


def drawing(a, b, stats):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1300" viewBox="0 0 1440 1300">',
        "<title>P2 · 오른쪽 체결부와 USB-C 실드 장공 · Gerber X2 + Excellon</title>",
        '<rect width="1440" height="1300" fill="#0c1e2c"/>',
        '<g font-family="Segoe UI,Malgun Gothic,sans-serif">',
    ]

    def label(x, y, s, sz=21, color="#cee0ed", w=500):
        svg.append(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}" font-weight="{w}">{s}</text>')

    def panel(which, files, x0, y0, clip, scale):
        left, bot, right, top = clip.bounds
        w, h = (right - left) * scale, (top - bot) * scale
        svg.append(
            f'<clipPath id="v{which}"><rect x="{x0}" y="{y0}" width="{w:.3f}" height="{h:.3f}"/></clipPath>'
        )
        svg.append(
            f'<g clip-path="url(#v{which})"><rect x="{x0}" y="{y0}" width="{w:.3f}" height="{h:.3f}" fill="#102f3d"/>'
        )

        def draw(g, c, stroke="none", line=0):
            if not g.intersects(clip):
                return
            for p in pieces(g.intersection(clip).buffer(0).simplify(0.002, preserve_topology=True)):
                data = "".join(
                    "M"
                    + " ".join(
                        f"{x0 + (x - left) * scale:.2f},{y0 + (top - y) * scale:.2f}"
                        for x, y in ring.coords
                    )
                    + "Z"
                    for ring in [p.exterior, *p.interiors]
                )
                svg.append(
                    f'<path d="{data}" fill-rule="evenodd" fill="{c}" stroke="{stroke}" stroke-width="{line}"/>'
                )

        if which != 2:
            draw(holds[1], "#56313a")
        traces = [
            shape(o)
            for o in art(files, "F_Cu")
            if (not isinstance(o, Flash) or left - 3 < o.x < right + 3 and bot - 3 < o.y < top + 3)
        ]
        for g in traces:
            draw(g, "#26706f")
        for ref, g in mask(files, "F"):
            if ref != "J1":
                draw(g, "#ffcc72" if ref in ("TP14", "TP12", "J3") else "#84b7ac")
        for g in ink(files, "F"):
            draw(g, "#f3f7fc")
        for g, _ in drill_data(files):
            draw(g, "#07121e", "#81abc0", 1)
        if which != 2:
            X, Y = x0 + (124.2 - left) * scale, y0 + (top + 75.8) * scale
            svg.append(
                f'<path d="M{X:.2f},{y0}V{Y:.2f}H{x0 + w:.2f}" fill="none" stroke="#ff8876" stroke-width="3"/>'
            )
            label(X + 125, y0 + 40, "체결 영역", 19, "#ffcfc6", 700)
        svg.append("</g>")

    label(40, 58, "R4.10-P2C    /    체결부와 프로브 접근", 34, "white", 700)
    label(
        40,
        98,
        "거버와 드릴을 겹쳐 본 상면입니다. 붉은 경계는 오른쪽 체결홀 중심의 5.80 × 5.80 mm 사각 영역입니다.",
    )
    for x, c, s in [
        (40, "#ffcc72", "측정점과 J3 패드"),
        (327, "#84b7ac", "다른 노출 패드"),
        (598, "#26706f", "마스크 아래 동박"),
        (901, "#f3f7fc", "실크"),
        (1073, "#81abc0", "드릴 외곽"),
    ]:
        svg.append(f'<rect x="{x}" y="132" width="18" height="18" rx="2" fill="{c}"/>')
        label(x + 30, 149, s, 20)
    for i, (files, title, c) in enumerate([(a, "수정 전", "#ffac94"), (b, "수정 후", "#72e1c0")]):
        x = 40 + 700 * i
        label(x, 207, title, 26, c, 700)
        gap = stats["tp14_mm"][i]
        label(x + 151, 207, f"TP14 노출부 여유   {gap:.3f} mm", 23)
        panel(i, files, x, 230, box(121.6, -79.6, 127.1, -74.8), 120)
        label(
            x,
            844,
            [
                "O1 실크와 프로브 접근 영역이 사각 경계에 걸립니다.",
                "O1을 아래로 옮기고 비아와 노출 패드를 분리했습니다.",
            ][i],
            21,
        )
    label(40, 911, "J3    /    USB-C 실드 도금 장공 4개", 27, "white", 700)
    panel(2, b, 40, 940, box(108.5, -77.46, 121.5, -70.96), 50)
    label(740, 971, "장공 4개 모두 8개 층의 GND에 연결", 25, "#72e1c0", 700)
    label(740, 1014, "슬롯 폭 0.50 mm  ·  길이 1.80 mm 두 개, 2.05 mm 두 개")
    label(740, 1053, "신호와 중앙 패드 18개는 표면 실장합니다.")
    label(740, 1091, "실드 탭은 별도 납땜 후 접합부를 검사합니다.")
    label(740, 1156, "금접점 쪽 부품 패드까지의 거리", 24, "white", 700)
    label(740, 1194, "상면 Q1  5.290 mm     /     하면 R120  5.795 mm")
    label(740, 1240, "실제 소켓 높이와 나사·와셔 간섭은 실물에서 확인합니다.", 20, "#ffce8c")
    return ("\n".join(svg) + "</g></svg>\n").encode("utf8")


def silk_drills(files, stats):
    """Flag projected bore intersections. Mask tenting is a fabrication condition."""
    import csv

    from shapely import STRtree

    holes = [h for h, p in drill_data(files) if p and h.area < 0.3]
    assert len(holes) == 646
    rows = csv.DictReader(io.StringIO(files.read("Checks/RAMP-vias.csv").decode("utf-8-sig")))
    lookup = {(round(float(r["CAM x mm"]), 6), round(float(r["CAM y mm"]), 6)): r for r in rows}
    assert len(lookup) == 646
    out = io.StringIO()
    wr = csv.writer(out, lineterminator="\n")
    wr.writerow(["Face", "CAM X mm", "CAM Y mm", "Net", "Bore mm", "Treatment"])
    stats["ink_bore_projection"] = {}
    for side in "FB":
        silk = ink(files, side)
        tree = STRtree(silk)
        counts = Counter()
        for h in sorted(holes, key=lambda h: h.bounds):
            if not h.intersects(silk[tree.nearest(h)]):
                continue
            pos = tuple(round(x, 6) for x in h.centroid.coords[0])
            r = lookup[pos]
            treatment = "Type VII" if r["Type VII"] == "True" else "tent both faces"
            counts[treatment] += 1
            wr.writerow([side, *pos, r["net"], r["design d mm"], treatment])
        stats["ink_bore_projection"][side] = dict(counts)
    stats["probe_ink_to_bore_mm"] = {}
    strokes = art(files, "F_Silkscreen")
    for name, x0, x1, y0, y1, n in [
        ("V5", 122.19, 123.43, -79.32, -78.50, 17),
        ("O1", 124.4, 125.3, -77.91, -77.1, 21),
    ]:
        subset = [shape(t) for t in strokes if isinstance(t, Line) and x0 < t.x1 < x1 and y0 < t.y1 < y1]
        assert len(subset) == n
        g = union_all(subset)
        gap = min(g.distance(h) for h in holes)
        assert gap >= 0.15
        stats["probe_ink_to_bore_mm"][name] = round(gap, 4)
    slots = [h for h, p in drill_data(files) if p and h.area > 0.3]
    apertures = [
        shape(o) for o in art(files, "F_Paste") if isinstance(o, Flash) and o.attrs.get(".C") == ("J3",)
    ]
    assert len(apertures) == 18
    stats["shield_slot_to_paste_mm"] = round(union_all(slots).distance(union_all(apertures)), 5)
    assert stats["shield_slot_to_paste_mm"] > 0
    return out.getvalue().encode("utf8")


def interface_files(root, cli):
    from build_a3_reset import ART

    previous = io.BytesIO(
        subprocess.check_output(["git", "show", "e31ca0e:" + Path(str(ART) + ".zip").as_posix()])
    )
    with ZipFile(previous) as old, ZipFile(root / "P2.zip") as new:
        stats = inspect(new)
        from check_a3_reset_filter import reference

        with reference() as p2:
            stats["probe_copper_removed_added"] = compare(old, p2)
        stats["collision_controls"] = test_collisions(root, cli)
        (gap,) = [g.distance(holds[1]) for r, g in mask(old, "F") if r == "TP14"]
        stats["tp14_mm"] = [round(gap, 5), stats["exposed_probe_clearance_mm"]["TP14"]]
        assert stats["tp14_mm"] == [0.025, 0.55]
        svg = drawing(old, new, stats)
        return {
            "Checks/P2-silk-drills.csv": silk_drills(new, stats),
            "Checks/P2-interfaces.json": (json.dumps(stats, indent=2) + "\n").encode(),
            "Drawings/P2-interfaces.svg": svg,
        }
