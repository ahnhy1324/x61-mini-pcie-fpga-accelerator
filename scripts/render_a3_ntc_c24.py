"""Plot actual Gerber X2 geometry in board coordinates for the A3 C24 comparison."""

from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import GerberFile, Line, drill_data, shape
from check_a3_ntc_slot import RFQ
from shapely.geometry import box

DEST = RFQ.parent / "A3-NTC-C24-Gerber.svg"


def draw(trial):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1180 570" width="1180" height="570" font-family="Malgun Gothic, sans-serif" fill="#152e42">',
        '<rect width="1180" height="570" rx="12" fill="#f2f6f9"/>',
    ]

    def text(x, y, label, size=17, color="#152e42", weight=500):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{label}</text>'
        )

    text(27, 37, "V10 · V11  |  SerDes 2.5 V  /  Gerber X2 + Excellon", 23, weight=700)
    text(800, 36, "상면 기준 좌표  ·  뒷면 좌우 반전 전", 16)
    for ix, file in enumerate((RFQ, trial)):
        left = 25 + ix * 578
        text(
            left,
            78,
            ("견적판   /   C24 0603 + 2 × 0402", "배치 시험판   /   C24 0402 + 2 × 0201")[ix],
            20,
            weight=700,
        )
        with ZipFile(file) as z:
            layers = {
                k: GerberFile.from_string(z.read("CAM/x61_accel-" + k + ".gbr").decode("ascii")).objects
                for k in ("In3_Cu", "In4_Cu", "B_Cu", "B_Mask", "B_Paste")
            }
            bores = drill_data(z)

        def attrs(o):
            return o.attrs if isinstance(o.attrs, dict) else {}

        def net(o):
            return attrs(o).get(".N", ("",))[0]

        def geo(poly, color, stroke="none", width=0, alpha=1):
            if poly.is_empty:
                return
            if poly.geom_type != "Polygon":
                if hasattr(poly, "geoms"):
                    for q in poly.geoms:
                        geo(q, color, stroke, width, alpha)
                return
            pts = " ".join(f"{x:.5f},{-y:.5f}" for x, y in poly.simplify(0.002).exterior.coords)
            svg.append(
                f'<polygon points="{pts}" fill="{color}" stroke="{stroke}" stroke-width="{width}" opacity="{alpha}"/>'
            )

        x, y = left + 6, 106
        svg.append(f'<rect x="{x}" y="{y}" width="181" height="390" rx="4" fill="#102c3a"/>')
        svg.append(f'<g transform="translate({x} {y}) scale(7.42) translate(-99.9 -69.7)">')
        old = 0.0
        for name, color in [("In3_Cu", "#ff9275"), ("In4_Cu", "#57d9bd"), ("B_Cu", "#ffcf65")]:
            for o in layers[name]:
                if net(o) != "SERDES_2V5":
                    continue
                if isinstance(o, Line) and name == "In3_Cu":
                    old += ((o.x1 - o.x2) ** 2 + (o.y1 - o.y2) ** 2) ** 0.5
                geo(shape(o), color)
        for o in layers["B_Cu"]:
            pin = attrs(o).get(".P", ("", ""))[:2]
            if pin in (("C24", "1"), ("FB2", "2")):
                svg.append(
                    f'<circle cx="{o.x}" cy="{-o.y}" r=".97" fill="none" stroke="white" stroke-width=".17"/>'
                )
        svg.append("</g>")
        text(x + 22, y + 172, "FB2", 14, "white", 700)
        text(x + 77 if ix == 0 else x + 64, y + (35 if ix == 0 else 298), "C24", 14, "#ffd789", 700)
        text(x + 13, y + 366, f"In3   {old:.2f} mm", 16, "#ffb49a", 700)
        if ix:
            assert old == 0
        else:
            assert old > 20
        x += 195
        svg.append(f'<rect x="{x}" y="{y}" width="350" height="390" rx="4" fill="#102c3a"/>')
        svg.append(f'<g transform="translate({x} {y}) scale(100) translate(-113.65 -105.1)">')
        area = box(113.65, -109.0, 117.15, -105.1)
        for o in layers["B_Cu"]:
            obj = shape(o)
            if not obj.intersects(area):
                continue
            color = {"SERDES_2V5": "#ffbd4b", "GND": "#53b4d4"}.get(net(o), "#3a5666")
            geo(obj.intersection(area), color)
        for k in ("B_Mask", "B_Paste"):
            for o in layers[k]:
                if attrs(o).get(".C", ("",))[0] in ("C24", "C82", "C83"):
                    a = shape(o).intersection(area)
                    if k == "B_Mask":
                        geo(a, "none", "#ffffff", 0.013)
                    else:
                        geo(a, "#ffffec", alpha=0.23)
        for bore, plated in bores:
            if plated:
                geo(bore.intersection(area), "#13222c", "#bbcbd4", 0.007)
        svg.append("</g>")
        for q, yt in [("C82", 93), ("C83", 201)] if not ix else [("C24", 93), ("C82", 181), ("C83", 256)]:
            high = yt if q != "C83" or ix else yt - 6
            svg.append(
                f'<rect x="{x + 7}" y="{y + high - 17}" width="44" height="24" rx="4" fill="#102c3a"/>'
            )
            text(x + 12, y + high, q, 16, "white", 700)
        text(x + 243, y + 365, "1 mm", 13, "white")
        svg.append(f'<path d="M{x + 226} {y + 374}h100" stroke="white" stroke-width="2"/>')
        text(
            left + 6,
            526,
            ("C24.1 → V10    33.05 mm", "C24.1 → V10    0.00 mm  ·  같은 XY, 반대면")[ix],
            17,
            weight=700,
        )
    text(
        30,
        557,
        "왼쪽은 각 판의 In3·In4 공급선, 오른쪽은 B.Cu 확대도입니다. 황색은 전원, 청색은 GND, 흰 선은 마스크 개구, 원은 드릴입니다.",
        15,
    )
    svg.append("</svg>")
    DEST.write_text("\n".join(svg) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    from sys import argv

    draw(Path(argv[1]))
