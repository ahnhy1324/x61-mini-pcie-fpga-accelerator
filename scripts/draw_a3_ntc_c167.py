"""Locate the input slew capacitor on the populated underside, using STEP and X2 apertures."""

from math import isclose
from xml.sax.saxutils import escape

from build_a3_r173_rework import MM, Flash, aperture_shape, read_gerber, read_step
from shapely.geometry import box


def locator(path, files):
    _, parts = read_step(path)
    assert len(parts) == 294
    bodies = {
        ref: box(x0, -y1, x1, -y0)
        for ref, (_, (x0, y0, z0, x1, y1, z1)) in parts.items()
        if z0 < 0 and x1 > 122.5 and -y1 < 118.4 and -y0 > 108.6
    }
    cap = bodies["C167"]
    assert isclose(cap.centroid.x, 126.6) and isclose(cap.centroid.y, 113.9)
    pads, layers = {}, {}
    for layer in ("B_Cu", "B_Mask", "B_Paste"):
        groups = {}
        for raw in read_gerber(files, layer):
            if not isinstance(raw, Flash) or not raw.polarity_dark:
                continue
            item = raw.converted(MM)
            ref = item.attrs.get(".P" if layer == "B_Cu" else ".C", ("",))[0]
            if ref in bodies:
                groups.setdefault(ref, []).append(aperture_shape(item))
                if layer == "B_Cu" and ref == "C167":
                    pads[item.attrs[".P"][1]] = [item.x, -item.y, item.attrs[".N"][0]]
        layers[layer] = groups
        assert len(groups["C167"]) == 2
    assert pads == {"1": [126.6, 113.45, "/power/U2_DVDT"], "2": [126.6, 114.35, "GND"]}
    for pad in layers["B_Cu"]["C167"]:
        for layer in ("B_Mask", "B_Paste"):
            assert min(pad.symmetric_difference(other).area for other in layers[layer]["C167"]) < 1e-7
    mask = layers["B_Mask"]
    gaps = {}
    for ref in ("R119", "R136", "U2"):
        gaps[ref] = {
            "body_mm": round(cap.distance(bodies[ref]), 5),
            "mask_mm": round(min(a.distance(b) for a in mask["C167"] for b in mask[ref]), 5),
        }
    assert all(min(v.values()) > 0 for v in gaps.values())
    assert bodies["R136"].centroid.x > cap.centroid.x > bodies["R119"].centroid.x
    report = {
        "pads_top_view_xy_mm": pads,
        "underside_gap": gaps,
        "access": "Nominal STEP bodies and mask gaps only. No tooling or thermal allowance.",
    }
    # Looking straight at the underside with the connector edge down in the drawing.
    ink = "#132d41"
    accent = "#007564"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 474" width="1050" height="474" font-family="Malgun Gothic, Noto Sans KR, sans-serif">',
        '<rect width="1050" height="474" rx="12" fill="#f2f6f8"/>',
    ]

    def text(x, y, line, size=16, color=ink, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(line)}</text>'
        )

    def point(x, y):
        return (56 + (130 - x) * 63, 82 + (y - 109.65) * 63)

    text(24, 35, "C167   /   입력 상승 시간 조절용 커패시터", 23, ink, 700)
    text(24, 62, "기판 하면을 정면에서 봅니다. USB-C가 위쪽이고 금도금 접점이 아래쪽입니다.", 16)
    svg.append(
        '<clipPath id="zoom"><rect x="56" y="82" width="448" height="364"/></clipPath><rect x="24" y="82" width="480" height="364" rx="8" fill="#11293c"/><g clip-path="url(#zoom)"><rect x="56" y="82" width="448" height="364" fill="#155458"/>'
    )
    for ref, shapes in mask.items():
        for shape in shapes:
            coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in (point(a, -b) for a, b in shape.exterior.coords))
            color = "#ffcd54" if ref == "C167" else "#a5cdca"
            svg.append(f'<polygon points="{coords}" fill="{color}"/>')
    for ref, body in bodies.items():
        x0, y0, x1, y1 = body.bounds
        x, y = point(x1, y0)
        color = "#ffcd54" if ref == "C167" else "#ecf9ff"
        svg.append(
            f'<rect x="{x}" y="{y}" width="{(x1 - x0) * 63}" height="{(y1 - y0) * 63}" rx="2" stroke="{color}" stroke-width="2" fill="none"/>'
        )
        if ref in ("U2", "C167", "R119", "R136", "C168"):
            cx, cy = point(body.centroid.x, y1)
            if ref == "U2":
                cy -= 89
                svg.append(f'<rect x="{cx - 24}" y="{cy + 10}" width="48" height="30" rx="5" fill="#10363d"/>')
            text(cx, cy + 32, ref, 17, color, 700, "middle")
    svg.append("</g>")
    text(41, 264, "↔", 16, "white", 700, "middle")
    text(534, 111, "R4.10 기본 실장   ·   820 pF ±2%", 22, accent, 700)
    text(534, 141, "GRM1555C1H821GA01D   /   C0G 0402   /   50 V", 16)
    text(534, 176, "U2 아래, R136과 R119 사이의 세로 부품입니다.", 17, ink, 700)
    text(534, 202, "위 패드는 U2의 7번 핀, 아래 패드는 GND에 연결됩니다.")
    text(534, 243, "인접 부품", 15, ink, 700)
    text(715, 243, "본체 간격", 15, ink, 700)
    text(856, 243, "마스크 개구 간격", 15, ink, 700)
    for i, (ref, v) in enumerate(gaps.items()):
        y = 275 + i * 28
        text(534, y, ref, 16)
        text(715, y, f"{v['body_mm']:.3f} mm")
        text(856, y, f"{v['mask_mm']:.3f} mm")
    text(534, 370, "실제 공구 여유는 실장 오차와 주변 부품을 포함해 확인합니다.", 15)
    text(534, 403, "전원을 모두 분리하고 방전 후 C167만 교체합니다.", 16, accent, 700)
    text(534, 430, "1 nF 비교 시에도 C147과 열 보호 저항 R173은 유지합니다.", 15)
    svg.append("</svg>")
    return report, ("\n".join(svg) + "\n").encode()
