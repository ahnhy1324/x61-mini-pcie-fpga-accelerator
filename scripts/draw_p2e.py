"""Illustrate the E.1 run gate from Gerber regions, pads, tracks and actual drilled holes."""

from collections import defaultdict
from xml.sax.saxutils import escape

from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from shapely import box, union_all


def art(files):
    class Z:
        def read(self, k):
            return files[k]

    colors = {
        "SLOT_1V5": "#ffc467",
        "USB_MAIN_3V3": "#47cee4",
        "/source_selection/RUN_SENSE": "#bba2f6",
        "CARD_RUN": "#55e0a6",
        "SELECTED_3V3": "#fa8877",
    }
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="738" viewBox="0 0 1240 738" font-family="Segoe UI,Arial,sans-serif">',
        "<title>P2E E.1 run gate · Gerber and drill detail</title>",
        '<rect width="1240" height="738" fill="#f1f5f8"/>',
    ]

    def text(x, y, s, size=17, ink="#163348", w=600):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{ink}">{escape(s)}</text>'
        )

    text(26, 42, "E.1    /    Slot and bench power", 27)
    text(748, 41, "P2E    •    Engineering review    /    All views from top", 17)
    for i, (k, c) in enumerate(colors.items()):
        x = [30, 237, 475, 712, 912][i]
        out.append(f'<rect x="{x}" y="68" width="23" height="15" rx="3" fill="{c}" stroke="#667a8b"/>')
        text(x + 33, 82, k.split("/")[-1])
    holes = union_all([g for g, p in drill_data(Z())])
    for layer, left, width, x0, y0, s, title in [
        ("F", 24, 442, 123.60, 103.88, 71, "01    F.Cu   /   U48 and D6"),
        ("In4", 482, 245, 123.07, 104.10, 34, "02    In4.Cu   /   J1.48"),
        ("B", 743, 473, 123.5, 105.65, 75, "03    B.Cu   /   U2 enable"),
    ]:
        ystart = 147
        h = 475
        text(left + 3, 129, title, 18)
        out.append(f'<rect x="{left}" y="{ystart}" width="{width}" height="{h}" fill="#10263b"/>')
        view = box(x0, -y0 - h / s, x0 + width / s, -y0)

        def render(g, c, stroke="none", sw=0):
            def ring(r):
                return (
                    "M"
                    + " ".join(
                        f"{left + (x - x0) * s:.2f},{ystart + (-y - y0) * s:.2f}" for x, y in r.coords
                    )
                    + "Z"
                )

            g = g.intersection(view).simplify(0.004)
            d = "".join(ring(t.exterior) + "".join(ring(u) for u in t.interiors) for t in pieces(g))
            if d:
                out.append(
                    f'<path fill-rule="evenodd" d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
                )

        def plot(k):
            return GerberFile.from_string(files[f"CAM/x61_accel-{layer}_{k}.gbr"].decode("ascii")).objects

        groups = defaultdict(list)
        for o in plot("Cu"):
            g = shape(o)
            if not view.intersects(g):
                continue
            net = o.attrs.get(".N", [""])[0] if isinstance(o.attrs, dict) else ""
            groups[net if net in colors else ""].append(g)
        for k, g in groups.items():
            render(union_all(g), colors.get(k, "#436078"))
        if layer != "In4":
            render(union_all([shape(o) for o in plot("Mask")]), "none", "#dce6f0", 1.25)
        render(holes, "#071725", "#8196aa", 0.65)

        def tag(x, y, t):
            sx = left + (x - x0) * s
            sy = ystart + (y - y0) * s
            out.append(
                f'<rect x="{sx - 4}" y="{sy - 16}" width="{len(t) * 9.7 + 6}" height="22" rx="4" fill="#071725" fill-opacity=".9"/>'
            )
            text(sx, sy, t, 14, "#fff")

        if layer == "F":
            tag(125.35, 104.50, "C175")
            tag(127.18, 106.59, "U48")
            tag(124.27, 108.42, "D6")
            tag(125.33, 108.39, "R185")
            tag(128.02, 105.23, "TP34")
            tag(128.02, 107.37, "TP35")
        if layer == "In4":
            tag(125.59, 109.16, "D6.2")
            tag(125.31, 116.34, "J1.48")
        if layer == "B":
            tag(127.97, 109.57, "RUN")
            tag(128.18, 110.43, "U2.1")
            tag(127.31, 111.58, "IN")
    text(27, 660, "J1.48 or USB main → D6 → U48", 18)
    text(485, 660, "Two plated vias", 18)
    text(748, 660, "U48.4 → U2.1   /   U2.5 stays on SELECTED_3V3", 17)
    text(
        27,
        705,
        "White outlines show mask openings. Black circles show drilled bores. Colors use X2 net labels for display only.",
        16,
        "#465e73",
        400,
    )
    return ("\n".join(out + ["</svg>"]) + "\n").encode()
