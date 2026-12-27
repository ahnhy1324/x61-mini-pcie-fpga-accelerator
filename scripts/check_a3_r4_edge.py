"""Compare connector-end artwork and assembly to the R4.6 package in Git."""

import csv
import io
import json
import subprocess
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import Flash, GerberFile, drill_data, pieces, shape
from check_a3_ntc_r4_copper import copper_objects
from check_card_core_monitor_connectivity import read_netlist
from shapely.geometry import box

SRC = "6b4bd76fb76c59be8aa2fd483a1522edd368229c"
ZIP = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip")
COLORS = {
    "IO_1V8": "#fbb053",
    "CORE_EN": "#75cfc2",
    "DONE": "#92b1ff",
    "GND": "#51889c",
    "USB_JTAG_OE_N": "#dd95bf",
}
TAGS = {"R22", "R120"}


def details(z):
    stats = json.loads(z.read("Checks/RAMP-checks.json"))
    holes = drill_data(z)
    positions = {
        r["Ref"]: r
        for r in csv.DictReader(io.StringIO(z.read("Assembly/RAMP-CPL.csv").decode()))
    }
    mask = GerberFile.from_string(z.read("CAM/x61_accel-B_Mask.gbr").decode("ascii"))
    mounts = {}
    for ref in sorted(TAGS):
        g = [
            shape(o)
            for o in mask.objects
            if isinstance(o, Flash) and o.attrs.get(".C") == (ref,)
        ]
        assert len(g) == 2
        mounts[ref] = round(120.95 + min(a.bounds[1] for a in g), 6)
    return (
        {
            "revision": stats["pcb_revision"],
            "setback_mm": mounts,
            "routing": stats["routing"],
            "bore_count": len(holes),
            "unmodified_fast_segments": stats["unchanged_high_speed"],
            "parts": {k: positions[k] for k in sorted(TAGS)},
        },
        positions,
        holes,
    )


def geometry(holes):
    return Counter(
        (p, *(round(v, 6) for v in h.bounds), round(h.area, 6)) for h, p in holes
    )


def render(revisions):
    svg = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="875" viewBox="0 0 1320 875" '
            'font-family="Malgun Gothic, sans-serif" fill="#153747">'
        ),
        '<rect width="1320" height="875" fill="#f4f8fa"/>',
    ]

    def text(x, y, msg, size=17, bold=500, color="#153747"):
        svg.append(
            f'<text x="{x}" y="{y}" font-weight="{bold}" font-size="{size}" fill="{color}">{msg}</text>'
        )

    text(25, 40, "X61 소켓 방향   /   R22와 R120의 삽입 여유", 25, 700)
    text(
        682, 38, "거버와 도금홀을 같은 좌표로 비교했습니다. 두 층 모두 상면 기준입니다."
    )
    text(25, 76, "왼쪽   B.Cu    ·    점선은 접점 끝에서 5.60 mm", 18, 700)
    text(684, 76, "오른쪽   In5.Cu    ·    IO_1V8 폭 0.30 mm", 18, 700)
    for row, (archive, data, _, holes) in enumerate(revisions):
        y = 94 + 369 * row
        for layer, x, ox, oy, scale in [
            ("B", 25, 100.15, 112.70, 92),
            ("In5", 684, 100.64, 112.7, 92),
        ]:
            w, h = 610, 292
            win = box(ox, -oy - h / scale, ox + w / scale, -oy)
            svg.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#102c3d"/>'
                f'<g transform="translate({x} {y}) scale({scale}) translate({-ox} {-oy})">'
            )

            def draw(geom, color, win=win):
                for p in pieces(geom.intersection(win).buffer(0).simplify(0.001)):
                    d = "".join(
                        "M" + " ".join(f"{u:.4f},{-v:.4f}" for u, v in r.coords) + "Z"
                        for r in [p.exterior, *p.interiors]
                    )
                    svg.append(f'<path fill="{color}" fill-rule="evenodd" d="{d}"/>')

            for o in copper_objects(archive, layer):
                if box(*sum(o.bounding_box(), ())).intersects(win):
                    net = (o.attrs if isinstance(o.attrs, dict) else {}).get(
                        ".N", ("",)
                    )[0]
                    draw(shape(o), COLORS.get(net, "#436074"))
            for geom, plated in holes:
                if plated and geom.intersects(win):
                    draw(geom, "#04111b")
            svg.append("</g>")
            if layer == "B":
                line = y + scale * (120.95 - 5.60 - oy)
                svg.append(
                    f'<path d="M{x},{line}h{w}" stroke="#faf7d2" stroke-width="2" stroke-dasharray="9 5"/>'
                )
                for name, p in data["parts"].items():
                    cx, cy = float(p["PosX"]), -float(p["PosY"])
                    text(
                        x + (cx - ox) * scale - 18,
                        y + (cy - oy) * scale + 5,
                        name,
                        15,
                        700,
                        "#ffffff",
                    )
        a = data["setback_mm"]
        text(
            25,
            y + 324,
            f"{data['revision']}    /    마스크 시작    R22   {a['R22']:.3f} mm     R120   {a['R120']:.3f} mm",
            18,
            700,
        )
        text(
            684,
            y + 324,
            "IO_1V8    15개 선분   ·   0.025 mm 단차 포함"
            if not row
            else "IO_1V8    5개 선분   ·   0.30 mm 폭 유지",
            18,
            700,
        )
    for i, (name, color) in enumerate(COLORS.items()):
        x = 25 + 241 * i
        svg.append(f'<rect x="{x}" y="836" width="24" height="15" fill="{color}"/>')
        text(x + 35, 850, name, 16, 600)
    svg.append("</svg>\n")
    return "".join(svg)


def compare(package=ZIP):
    prior = subprocess.check_output(["git", "show", f"{SRC}:{ZIP.as_posix()}"])
    with ZipFile(io.BytesIO(prior)) as old, ZipFile(package) as new:
        a, pos_a, drill_a = details(old)
        b, pos_b, drill_b = details(new)
        assert [a["revision"], b["revision"]] == ["R4.6", "R4.8"]
        assert pos_a.keys() == pos_b.keys() and len(pos_a) == 294
        assert {r for r in pos_a if pos_a[r] != pos_b[r]} == TAGS | {"R171", "R25"}
        assert old.read("Assembly/RAMP-BOM.csv") == new.read("Assembly/RAMP-BOM.csv")
        assert read_netlist(io.BytesIO(old.read("Checks/net.xml"))) == read_netlist(
            io.BytesIO(new.read("Checks/net.xml"))
        )
        left, right = geometry(drill_a), geometry(drill_b)
        gone = sorted(x[:5] for x in (left - right).elements())
        moved = sorted(x[:5] for x in (right - left).elements())
        removed, *rest = gone
        assert rest == [(True, 111.275, -111.625, 111.425, -111.475), (True, 112.425, -112.66, 112.575, -112.51)]
        added, *rest = moved
        assert rest == [(True, 111.525, -111.625, 111.675, -111.475), (True, 112.425, -112.525, 112.575, -112.375)]
        assert removed[:5] == (True, 103.175, -114.3, 103.325, -114.15)
        assert added[:5] == (True, 103.175, -114.257, 103.325, -114.107)
        assert a["unmodified_fast_segments"] == b["unmodified_fast_segments"] == 188
        assert a["setback_mm"] == {"R22": 5.63, "R120": 5.63}
        assert b["setback_mm"] == {"R22": 6.035, "R120": 5.795}
        for z, d in ((old, a), (new, b)):
            lines = [
                o
                for o in copper_objects(z, "In5")
                if hasattr(o, "x1")
                and o.attrs.get(".N") == ("IO_1V8",)
                and 102 <= o.x1 < 106
                and 113.55 <= -o.y1 <= 115.37
            ]
            assert {round(o.aperture.diameter, 4) for o in lines} == {0.3}
            d["io_segments"] = len(lines)
        assert (a["io_segments"], b["io_segments"]) == (15, 5)
        picture = render([(old, a, pos_a, drill_a), (new, b, pos_b, drill_b)])
    proof = {
        "old": a,
        "new": b,
        "unchanged_holes": (left & right).total(),
        "via_net": "USB_JTAG_OE_N",
        "plated_hole_bounds_mm": [removed[1:5], added[1:5]],
    }
    Path("docs/data/a3-ntc-r4-edge.json").write_text(
        json.dumps(proof, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    ZIP.with_name(ZIP.stem + "-edge.svg").write_text(
        picture, encoding="utf8", newline="\n"
    )
    return proof


if __name__ == "__main__":
    print(compare())
