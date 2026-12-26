"""Show the RAMP switching path using actual Gerber copper, mask and plated holes."""

from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from check_a3_ntc_slot import RFQ
from shapely.geometry import box

OUTPUT = RFQ.parent / "A3-NTC-RAMP.svg"


def plot(source):
    with ZipFile(source) as z:
        holes = drill_data(z)
        layers = {
            k: GerberFile.from_string(z.read("CAM/x61_accel-" + k + ".gbr").decode()).objects
            for k in ("F_Cu", "F_Mask", "B_Cu", "B_Mask", "In2_Cu")
        }
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="460" viewBox="0 0 1280 460" font-family="Malgun Gothic,sans-serif" fill="#193549">',
        '<rect width="1280" height="460" rx="10" fill="#f1f5f8"/>',
        '<text x="20" y="37" font-size="23" font-weight="700">U46   /   AUX 2.5 V   /   Gerber X2 + Excellon</text>',
        '<text x="495" y="36" font-size="16">상면 기준  ·  노랑 U5 출력  /  주황 U46 출력  /  초록 PG·ON  /  파랑 GND  /  흰색 마스크 개구</text>',
    ]

    def path(g, color, stroke="none", width=0):
        for poly in pieces(g.buffer(0)):
            d = "".join(
                "M" + " ".join(f"{x:.4f},{-y:.4f}" for x, y in ring.coords) + "Z"
                for ring in [poly.exterior, *poly.interiors]
            )
            svg.append(
                f'<path d="{d}" fill="{color}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{width}"/>'
            )

    for i, (layer, x0, y0, w, title, note, refs) in enumerate(
        [
            (
                "F",
                123.88,
                79.15,
                6.25,
                "01   /   U5 → U46   ·   F.Cu",
                "C17·C18은 스위치 입력에 유지",
                ["C17", "C18", "L3"],
            ),
            ("F", 126.8, 81.2, 3.25, "02   /   U46   ·   F.Cu", "우측 위 1번 핀  ·  CT 접지", []),
            (
                "B",
                118.95,
                78.75,
                3.55,
                "03   /   PG → ON   ·   B.Cu",
                "4.7 kΩ + 6.8 nF  ·  후면 실장",
                ["R183", "C172"],
            ),
            (
                "In2",
                124.8,
                79.62,
                5.52,
                "04   /   FB1·2 방향   ·   In2.Cu",
                "전원 0.35 mm  ·  ON 0.127 mm",
                [],
            ),
        ]
    ):
        left = 20 + i * 316
        window = box(x0, -y0 - w, x0 + w, -y0)
        svg.append(
            f'<text x="{left}" y="78" font-size="20" font-weight="700">{title}</text><rect x="{left}" y="94" width="292" height="292" fill="#102c3a"/>'
        )
        svg.append(f'<g transform="translate({left},94) scale({292 / w}) translate({-x0},{-y0})">')
        centers = {k: [] for k in refs}
        for part in layers[layer + "_Cu"]:
            if not box(*sum(part.bounding_box(), ())).intersects(window):
                continue
            attrs = part.attrs if isinstance(part.attrs, dict) else {}
            net = attrs.get(".N", ("",))[0]
            ref = attrs.get(".P", ("",))[0]
            color = "#395567"
            if net == "GND":
                color = "#4cacca"
            elif net == "RAMP_2V5":
                color = "#ff754a"
            elif net == "RAW_2V5":
                color = "#f6ba4a"
            elif net in ("PG_AUX", "/filters/AUX_GATE"):
                color = "#50cd9a"
            g = shape(part)
            if ref in centers:
                centers[ref].append(g.centroid)
            path(g.intersection(window), color)
        for obj in layers.get(layer + "_Mask", []):
            g = shape(obj)
            if g.intersects(window):
                path(g.intersection(window), "none", "#fff", w / 245)
        for hole, plated in holes:
            if plated and hole.intersects(window):
                path(hole.intersection(window), "#071e2a", "#b5cedb", 0.009)
        svg.append("</g>")
        for ref, pts in centers.items():
            assert len(pts) == 2, (ref, pts)
            x = left + 292 * ((pts[0].x + pts[1].x) / 2 - x0) / w
            y = 94 + 292 * (-(pts[0].y + pts[1].y) / 2 - y0) / w
            svg.append(
                f'<rect x="{x - 23}" y="{y - 10}" width="46" height="20" rx="3" fill="#092332"/><text x="{x}" y="{y + 5}" font-size="14" font-weight="bold" fill="white" text-anchor="middle">{ref}</text>'
            )
        svg.append(
            f'<text x="{left}" y="419" font-size="17" font-weight="600">{note}</text><text x="{left}" y="444" font-size="14">표시 폭 {w:.2f} mm</text>'
        )
    OUTPUT.write_text("\n".join(svg + ["</svg>"]) + "\n", encoding="utf8", newline="\n")
