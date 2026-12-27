"""Show the RAMP switching path using actual Gerber copper, mask and plated holes."""

from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from check_a3_ntc_slot import RFQ
from shapely.geometry import box

OUTPUT = RFQ.parent / "A3-NTC-RAMP.svg"


def rework_view(files):
    """Mirror the plotted bottom mask into the technician's view. Coordinates stay in KiCad axes."""
    import csv
    import io
    from collections import defaultdict

    parts = {
        r["Ref"]: (float(r["PosX"]), -float(r["PosY"]))
        for r in csv.DictReader(io.StringIO(files["Assembly/RAMP-CPL.csv"].decode()))
        if r["Side"] == "bottom"
    }
    coords = defaultdict(list)
    pads = []
    for item in GerberFile.from_string(files["CAM/x61_accel-B_Mask.gbr"].decode()).objects:
        ref = (item.attrs or {}).get(".C", ("",))[0]
        poly = shape(item)
        pads.append((ref, poly))
        coords[ref].append(poly.centroid)
    ink, base, mark = "#163449", "#143747", "#ffc15e"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="482" viewBox="0 0 1200 482" font-family="Malgun Gothic, sans-serif" fill="#163449">',
        "<title>RAMP R2 · 하면에서 본 부품 교체 위치</title>",
        '<rect width="1200" height="482" rx="9" fill="#edf3f6"/>',
    ]

    def text(x, y, txt, size=17, c=ink, bold=False, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{c}">{txt}</text>'
        )

    def draw(x, y, ox, oy, scale, w, h, primary, refs, idx):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{base}" rx="4"/>')
        region = box(ox - w / scale, -oy - h / scale, ox, -oy)
        out.append(f'<g transform="translate({x} {y}) scale({-scale}) translate({-ox} {oy})">')
        for ref, pad in pads:
            if not pad.intersects(region):
                continue
            fill = mark if ref in primary else "#92b9c4" if ref in parts else "#456779"
            for poly in pieces(pad.intersection(region)):
                points = " ".join(f"{a:.4f},{b:.4f}" for a, b in poly.exterior.coords)
                out.append(f'<polygon points="{points}" fill="{fill}"/>')
        out.append("</g>")
        for k, r in enumerate(refs):
            a, b = parts[r]
            cx, cy = x + (ox - a) * scale, y + (b - oy) * scale
            if r in primary:
                p = coords[r]
                assert (
                    len(p) == 2
                    and abs(sum(t.x for t in p) / 2 - a) < 1e-5
                    and abs(sum(t.y for t in p) / 2 + b) < 1e-5
                )
            if idx == 0:
                out.append(
                    f'<circle cx="{cx}" cy="{cy}" r="11" fill="{mark}" stroke="{base}" stroke-width="2"/>'
                )
                text(cx, cy + 5, str(k + 1), 14, ink, True, "middle")
            else:
                if r in ("C82", "C83"):
                    cx -= 54
                out.append(f'<rect x="{cx - 25}" y="{cy - 10}" width="50" height="20" fill="{base}" rx="3"/>')
                text(cx, cy + 5, r, 14, mark if r in primary else "white", True, "middle")

    text(22, 35, "RAMP R2   /   하면 교체 위치", 23, ink, True)
    text(405, 34, "USB-C가 위, 골드핑거가 아래   ·   실물 하면 방향   ·   B.Mask와 실장 좌표 대조", 17)
    keys = ["C147", "C24", "R173"]
    draw(22, 88, 130, 70, 7, 210, 357, keys, keys, 0)
    text(126, 77, "USB-C", 16, ink, True, "middle")
    text(126, 468, "Mini PCIe", 16, ink, True, "middle")
    for i, (r, ox, oy, label, refs, desc) in enumerate(
        [
            (
                "C147",
                111.0,
                93.75,
                "C147    2.2 → 1 nF",
                ["C143", "C146", "C147", "C140", "C52", "C44"],
                "U20 CT2   ·   C166 미실장",
            ),
            (
                "C24",
                117.32,
                103.94,
                "C24    22 → 15 µF",
                ["C24", "C82", "C83", "C78", "C27"],
                "SerDes   ·   C82·83 유지",
            ),
            (
                "R173",
                130.6,
                93.53,
                "R173    57.6 kΩ 유지",
                ["R173", "C151", "U45"],
                "71.5 kΩ은 열 시험 후 검토",
            ),
        ],
        1,
    ):
        x = 259 + (i - 1) * 315
        draw(x, 88, ox, oy, 64, 292, 292, [r], refs, i)
        text(x, 78, f"{i}    {label}", 19, ink, True)
        text(x, 411, desc, 17, ink, True)
        a, b = parts[r]
        text(x, 440, f"X {a:.3f}   Y {b:.3f} mm", 16, "#37566b")
    out.append("</svg>")
    return ("\n".join(out) + "\n").encode()


def plot(source, target=OUTPUT, *, r4=False):
    with ZipFile(source) as z:
        holes = drill_data(z)
        from check_a3_ntc_r4_copper import copper_objects

        layers = {
            k: copper_objects(z, k[:-3])
            if r4 and k.endswith("_Cu")
            else GerberFile.from_string(z.read("CAM/x61_accel-" + k + ".gbr").decode()).objects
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
            ("F", 125.8, 81.16, 4.35, "02   /   U46   ·   F.Cu", "4번 NC  ·  보라 CT → C173", ["C173"])
            if r4
            else ("F", 126.8, 81.2, 3.25, "02   /   U46   ·   F.Cu", "우측 위 1번 핀  ·  CT 접지", []),
            (
                "B",
                118.95,
                78.75,
                3.55,
                "03   /   PG → ON   ·   B.Cu",
                "U47  ·  C172 100 pF  /  C174 100 nF" if r4 else "4.7 kΩ + 6.8 nF  ·  후면 실장",
                ["C174", "U47", "C172"] if r4 else ["R183", "C172"],
            ),
            (
                "In2",
                124.8,
                79.62,
                5.52,
                "04   /   FB1·2 방향   ·   In2.Cu",
                "전원 구리 영역  ·  ON 0.127 mm" if r4 else "전원 0.35 mm  ·  ON 0.127 mm",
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
            elif net in ("/filters/AUX_CT", "/filters/CT_AUX_PG"):
                color = "#cc99ff"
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
            assert len(pts) == (6 if ref == "U47" else 2), (ref, pts)
            x = left + 292 * (sum(p.x for p in pts) / len(pts) - x0) / w
            y = 94 + 292 * (-sum(p.y for p in pts) / len(pts) - y0) / w
            svg.append(
                f'<rect x="{x - 23}" y="{y - 10}" width="46" height="20" rx="3" fill="#092332"/><text x="{x}" y="{y + 5}" font-size="14" font-weight="bold" fill="white" text-anchor="middle">{ref}</text>'
            )
        svg.append(
            f'<text x="{left}" y="419" font-size="17" font-weight="600">{note}</text><text x="{left}" y="444" font-size="14">표시 폭 {w:.2f} mm</text>'
        )
    target.write_text("\n".join(svg + ["</svg>"]) + "\n", encoding="utf8", newline="\n")
