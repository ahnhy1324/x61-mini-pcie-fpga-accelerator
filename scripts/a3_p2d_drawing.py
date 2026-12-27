"""Review the actual Gerber flashes, nearby copper, legend and bores in both CT layouts."""

import json
from zipfile import ZipFile

from check_a3_reset_interfaces import Flash, art, drill_data, ink, mask, shape
from shapely import box, get_parts, union_all


def panel(z, left, add):
    window = box(125.75, -89.35, 130, -84.0)

    def xy(x, y):
        return f"{left + 124 * (x - 125.75):.2f},{177 + 124 * (-84 - y):.2f}"

    def paint(g, color, stroke="none", width=0):
        if not window.intersects(g):
            return
        for p in get_parts(window.intersection(g).simplify(0.001)):
            if p.geom_type != "Polygon":
                continue
            d = "".join(
                "M" + " ".join(xy(x, y) for x, y in r.coords) + "Z" for r in [p.exterior, *p.interiors]
            )
            add(
                f'<path d="{d}" fill="{color}" stroke="{stroke}" stroke-width="{width}" fill-rule="evenodd"/>'
            )

    top = art(z, "F_Cu")
    openings = mask(z, "F")
    silk = ink(z, "F")
    holes = drill_data(z)
    pads = {}
    for o in top:
        g = shape(o)
        if not window.intersects(g):
            continue
        net = o.attrs.get(".N", ("",))[0]
        if isinstance(o, Flash) and ".P" in o.attrs:
            ref, pin = o.attrs[".P"][:2]
            pads[ref, pin] = g
        paint(
            g,
            {"/filters/AUX_CT": "#40d9c0", "GND": "#3c7499", "USB_CC_OUT2": "#d89a54"}.get(net, "#34516a"),
        )
    for ref, g in openings:
        paint(g, {"C173": "#c7e4f2", "R184": "#90f4d3", "TP15": "#ffc169"}.get(ref, "#85a4b7"))
    for g in silk:
        paint(g, "#f6f9fb")
    for g, _ in holes:
        paint(g, "#0a121d", "#76a4bf", 1)

    def label(x, y, s, color="#dcecf4"):
        add(
            f'<text x="{left + x}" y="{177 + y}" font-size="19" font-weight="600" fill="{color}">{s}</text>'
        )

    label(320, 139, "C173")
    label(302, 583, "TP16", "#112536")
    if ("R184", "1") not in pads:
        label(303, 317, "TP15", "#362314")
        label(303, 343, "Ø1.0", "#362314")
        return
    label(319, 270, "R184", "#90f4d3")
    label(248, 460, "TP15   Ø0.5", "#ffc169")
    p = pads["TP15", "1"]
    assert abs(p.bounds[2] - p.bounds[0] - 0.5) < 1e-6
    rpt = {
        "tp15_to_other_mask_mm": p.distance(union_all([q for r, q in openings if r != "TP15"])),
        "tp15_to_legend_mm": p.distance(union_all(silk)),
        "tp15_to_bore_mm": min(p.distance(q) for q, _ in holes),
        "r184_to_edge_mm": 130 - pads["R184", "1"].bounds[2],
        "r184_to_c173_mask_mm": min(pads["R184", n].distance(pads["C173", n]) for n in ("1", "2")),
    }
    paste = art(z, "F_Paste")
    for ref in ("C173", "R184", "TP15"):
        opens = [g for r, g in openings if r == ref]
        stencil = [shape(o) for o in paste if o.attrs.get(".C") == (ref,)]
        assert len(stencil) == (0 if ref == "TP15" else 2)
        for i in range(1, 2 if ref == "TP15" else 3):
            g = pads[ref, str(i)]
            assert min(g.symmetric_difference(q).area for q in opens) < 1e-8
            if stencil:
                assert min(g.symmetric_difference(q).area for q in stencil) < 1e-8
    assert min(rpt.values()) > 0
    return {k: round(v, 5) for k, v in rpt.items()}


def drawing(old, new):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="1030" viewBox="0 0 1240 1030">',
        "<title>U46 CT discharge · Gerber X2 and Excellon</title>",
        '<rect width="1240" height="1030" fill="#0c1c2b"/><g font-family="Segoe UI,Malgun Gothic,sans-serif">',
    ]

    def label(x, y, s, n=21, color="#b9cddc"):
        out.append(f'<text x="{x}" y="{y}" font-weight="600" font-size="{n}" fill="{color}">{s}</text>')

    label(48, 57, "U46 기동 중단 후 방전 경로", 35, "#f5f9fd")
    label(
        48,
        96,
        "상면 확대  /  Gerber X2 동박·마스크·실크와 Excellon 드릴     ·     동일 배율     ·     오른쪽이 PCB 외곽",
    )
    with ZipFile(old) as a, ZipFile(new) as b:
        for k, z, rev in [(48, a, "P2C     C173  10 nF"), (661, b, "P2D     C173  +  R184  15 MΩ")]:
            label(k, 153, rev, 26, "#ecf5fc" if k == 48 else "#90f4d3")
            out.append(f'<rect x="{k}" y="177" width="527" height="663.4" fill="#132d40"/>')
            geo = panel(z, k, out.append)
            out.append(f'<path d="M{k + 527},177v663.4" stroke="#f8fbfd" stroke-width="2"/>')
    label(48, 891, "청록   U46.9 CT", 21, "#77ecd2")
    label(304, 891, "파랑   GND", 21, "#91bde3")
    label(541, 891, "주황   USB_CC_OUT2", 21, "#ffc169")
    out.append('<path d="M1058,877h124m-124,-6v12m124,-12v12" stroke="white" stroke-width="2"/>')
    label(1094, 905, "1 mm", 16)
    label(
        48, 952, "R184는 C173과 병렬입니다. CT에 직접 프로브를 대면 방전 특성이 달라집니다.", 23, "#f1f8fc"
    )
    label(
        48,
        993,
        "TP15는 USB 전류 감지 출력입니다. 기동 시험은 C18.1, R14.2, TP39, TP10과 지그 R7에서 진행합니다.",
        20,
    )
    out.append("</g></svg>\n")
    return geo, "\n".join(out).encode()


if __name__ == "__main__":
    import sys
    from pathlib import Path

    from stage_a3_p2d import P2

    root = Path(sys.argv[1])
    data, svg = drawing(P2, root / "layers.zip")
    (root / "P2D.svg").write_bytes(svg)
    print(json.dumps(data))
