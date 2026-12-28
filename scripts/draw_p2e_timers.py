"""Mirrored underside locator. Use the current card's mask, X2 pad tags and fitted centers."""

from xml.etree import ElementTree as ET

from check_a3_ntc_cam_connectivity import GerberFile, pieces, shape
from package_a3_ntc_ramp import rows
from shapely import box, union_all


def draw(files):
    def objects(layer):
        return GerberFile.from_string(files[f"CAM/x61_accel-B_{layer}.gbr"].decode("ascii")).objects

    pads = {}
    for o in objects("Cu"):
        if isinstance(o.attrs, dict) and ".P" in o.attrs:
            pads[tuple(o.attrs[".P"][:2])] = o
    mask = union_all([shape(o) for o in objects("Mask")])
    paste = union_all([shape(o) for o in objects("Paste")])
    fitted = {r["Ref"]: r for r in rows(files["Assembly/P2E-CPL.csv"])}
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="720" viewBox="0 0 1260 720" font-family="Segoe UI,Arial,sans-serif">',
        "<title>E.1g • Bottom view of C144, C147 and the unpopulated C166</title>",
        '<rect width="1260" height="720" fill="#f2f6fa"/>',
    ]

    def text(x, y, t, size=18, w=550, col="#152f43", anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}" font-weight="{w}" text-anchor="{anchor}">{t}</text>'
        )

    text(33, 47, "E.1g   /   Timing capacitors", 32, 700)
    text(
        1227,
        45,
        "BOTTOM VIEW     •     USB-C UP     •     X DECREASES TO THE RIGHT",
        18,
        650,
        "#285671",
        "end",
    )
    for i, (ref, net, title, choice, description) in enumerate(
        [
            (
                "C144",
                "CT_CORE_GROUP",
                "U43.7    /    Core group",
                "100 pF   →   68 pF   ±1%",
                "Check TP37 after all four 1.1 V rails settle.",
            ),
            (
                "C147",
                "CT_VIN_MONITOR",
                "U20.4    /    Input monitor",
                "1 nF   →   910 pF   ±5%",
                "Keep C166 empty. Check the TP35 inhibit signal.",
            ),
        ]
    ):
        left = 33 + 607 * i
        text(left, 102, f"{ref}     {title}", 23, 700)
        f = fitted[ref]
        assert f["Side"] == "bottom"
        cx, cy = float(f["PosX"]), float(f["PosY"])
        w, h, s = 586, 382, 120

        def xy(x, y):
            return left + w / 2 - (x - cx) * s, 122 + h / 2 - (y - cy) * s

        area = box(cx - w / 2 / s, cy - h / 2 / s, cx + w / 2 / s, cy + h / 2 / s)
        out.append(f'<rect x="{left}" y="122" width="{w}" height="{h}" fill="#122e41"/>')

        def polygon(g, color):
            pts = " ".join("%.2f,%.2f" % xy(x, y) for x, y in g.exterior.coords)
            out.append(f'<polygon points="{pts}" fill="{color}"/>')

        for g in pieces(mask.intersection(area)):
            polygon(g, "#7292a7")
        for r in [ref, "C166"] if i else [ref]:
            a, b = [pads[(r, str(k))] for k in (1, 2)]
            assert a.x < b.x and a.y == b.y
            if r == ref:
                assert abs((a.x + b.x) / 2 - cx) < 0.00001 and a.y == cy
            else:
                assert r not in fitted and abs(cy - a.y - 0.94) < 0.00001
            for p, n in zip((a, b), (net, "GND")):
                assert p.attrs[".N"][0] == n and mask.covers(shape(p).centroid)
                assert paste.intersects(shape(p)) == (r == ref)
                polygon(shape(p), "#60e3c3" if r == ref else "#ffbf73")
                px, py = xy(p.x, p.y)
                text(px, py + 6, "1" if p == a else "2", 19, 750, "#123449", "middle")
            px, py = xy((a.x + b.x) / 2, a.y)
            color = "#60e3c3" if r == ref else "#ffbf73"
            out.append(
                f'<rect x="{px - 100}" y="{py - 46}" width="200" height="92" rx="8" fill="none" stroke="{color}" stroke-width="3"/>'
            )
            label = r if r == ref else "C166   DNP"
            out.append(
                f'<rect x="{px - 249}" y="{py - 18}" width="135" height="36" rx="4" fill="#102636" opacity="0.72"/>'
            )
            text(px - 181, py + 7, label, 19, 750, color, "middle")
            out.append(f'<path d="M{px - 114} {py}h14" stroke="{color}" stroke-width="3"/>')
        text(left + w / 2, 223 if not i else 153, "U45" if not i else "C146", 17, 700, "#ffffff", "middle")
        if not i:
            text(left + w / 2, 399, "R174", 17, 700, "#ffffff", "middle")
        text(left, 544, choice, 24, 700)
        text(
            left, 579, f"KiCad    X {cx:.3f}    Y {-cy:.3f} mm      /      Pin 2 is GND", 18, 600, "#3a596f"
        )
        text(left, 612, description, 18, 600)
    text(
        33,
        661,
        "Use one trial at a time, starting with the original BOM. Disconnect the host and USB-C. Verify discharge before rework.",
        18,
        650,
    )
    text(
        33,
        691,
        "Gray areas are mask openings. Inspect neighboring pads. Restore both originals after the trial. See P2E-timers.md for part numbers.",
        17,
        500,
        "#3a596f",
    )
    svg = "\n".join(out + ["</svg>", ""]).encode()
    ET.fromstring(svg)
    return svg
