"""Show which REFCLK and timer lands receive solder using only E.1g Gerbers."""

from check_a3_ntc_cam_connectivity import Flash, GerberFile, pieces, shape
from shapely import box, union_all


def draw(files):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="590" viewBox="0 0 1060 590" font-family="Arial, sans-serif">',
        "<title>P2E E.1g · DNP stencil inspection</title>",
        '<rect width="1060" height="590" fill="#f1f5f7"/>',
        '<text x="26" y="34" font-size="22" font-weight="bold" fill="#183344">E.1g   /   Stencil and exposed lands</text>',
    ]
    palette = [
        ("#30726d", "Copper"),
        ("#f7bf60", "Mask opening on copper"),
        ("#dbf5ff", "Solder paste"),
        ("#ffcc69", "DNP · 6 pads without paste"),
    ]
    for x, (c, t) in zip([26, 190, 478, 766], palette, strict=True):
        out.append(
            f'<rect x="{x}" y="51" width="20" height="14" fill="{c}" stroke="#254459"/><text x="{x + 29}" y="64" font-size="16" fill="#244659">{t}</text>'
        )
    for index, (face, xmin, ymin, labels, dnp) in enumerate(
        [
            (
                "F",
                114.20,
                109.37,
                {
                    "C3": (115.4, 111.64),
                    "C4": (116.65, 111.64),
                    "R1": (115.865, 112.45),
                    "R2": (117.90, 112.69),
                },
                {"R1", "R2"},
            ),
            (
                "B",
                106.69,
                94.60,
                {
                    "C147": (108.7, 95.53),
                    "C166": (108.70, 97.01),
                    "C140": (108.40, 98.43),
                    "C44": (110.30, 98.59),
                },
                {"C166"},
            ),
        ]
    ):
        left = 26 + index * 518
        frame = box(xmin, -ymin - 4.4, xmin + 4.9, -ymin)
        title = "F.Cu    /    REFCLK" if index == 0 else "B.Cu    /    VIN monitor"
        out.append(f'<rect x="{left}" y="85" width="490" height="440" rx="6" fill="#112b39"/>')

        def xy(x, y):
            return left + 100 * (x - xmin), 85 + 100 * (y - ymin)

        shapes = []
        pads = {}
        for layer in ("Cu", "Mask", "Paste"):
            raw = files[f"CAM/x61_accel-{face}_{layer}.gbr"]
            if layer == "Paste":
                assert raw == files[f"Assembly/Stencil-Review/P2E-{face}_Paste.gbr"]
            objs = GerberFile.from_string(raw.decode("ascii")).objects
            geoms = []
            for o in objs:
                g = shape(o)
                if frame.intersects(g):
                    geoms.append(g)
                    if layer == "Mask" and isinstance(o, Flash):
                        ref = o.attrs.get(".C", [""])[0]
                        if ref in labels:
                            pads.setdefault(ref, []).append(g)
            shapes.append(union_all(geoms).intersection(frame))
        cu, mask, paste = shapes
        assert set(pads) == set(labels)
        for ref, pair in pads.items():
            assert len(pair) == 2
            for pad in pair:
                assert pad.difference(cu).area < 1e-7
                assert (pad.intersection(paste).area < 1e-8) == (ref in dnp)
        for area, (color, _) in zip([cu, mask.intersection(cu), paste], palette[:3], strict=True):
            paths = []
            for poly in pieces(area):
                for ring in [poly.exterior, *poly.interiors]:
                    paths.append("M" + " ".join("%.2f,%.2f" % xy(x, -y) for x, y in ring.coords) + "Z")
            out.append(f'<path d="{" ".join(paths)}" fill="{color}" fill-rule="evenodd"/>')
        for ref, (x, y) in labels.items():
            px, py = xy(x, y)
            color = "#ffcc69" if ref in dnp else "#f2f9fd"
            size = 15 if ref == "C166" else 18
            out.append(
                f'<text x="{px:.2f}" y="{py + 5:.2f}" font-weight="bold" font-size="{size}" fill="{color}" stroke="#112b39" paint-order="stroke" stroke-width="4" text-anchor="middle">{ref}</text>'
            )
        out.append(
            f'<text x="{left}" y="555" font-size="18" font-weight="bold" fill="#153449">{title}</text>'
        )
        out.append(
            f'<path d="M{left + 390} 542h100" stroke="#153449" stroke-width="3"/><text x="{left + 440}" y="564" font-size="15" text-anchor="middle" fill="#153449">1 mm</text>'
        )
    out.append(
        '<text x="26" y="578" font-size="14" fill="#395c72">Both layers viewed from above. Board XY. Drills omitted.</text></svg>'
    )
    return ("\n".join(out) + "\n").encode()
