"""P2 visual inspection from CAM artwork. Top view in PCB coordinates."""

import math
from collections import defaultdict

from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, pieces, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from gerbonara import GerberFile
from shapely import LineString, box, union_all


def inspect(z, report):
    front = copper_objects(z, "F")
    groups = defaultdict(list)
    colors = {"PERST_N": "#ffba54", "PERST_BIAS": "#47e2c4", "PERST_1V8_N": "#94b6ff"}
    linework = defaultdict(list)
    counts = {}
    view = box(100.1, -120.85, 116.55, -102.97)
    art = []

    def pt(x, y):
        return (32 + (x - 100.1) * 39, 87 + (-y - 102.97) * 39)

    def polygon(g, color):
        def ring(r):
            return "M" + " ".join("{:.2f},{:.2f}".format(*pt(x, y)) for x, y in r.coords) + "Z"

        for part in pieces(g.intersection(view).simplify(0.003)):
            path = "".join(ring(r) for r in (part.exterior, *part.interiors))
            art.append(f'<path fill="{color}" fill-rule="evenodd" d="{path}"/>')

    for o in front:
        if isinstance(o, (Flash, Line)):
            groups[net(o)].append(shape(o))
    near = union_all(groups["PERST_BIAS"])
    stats = {
        "nearest_top_mm": {
            n: round(near.distance(union_all(groups[n])), 6)
            for n in (
                "SPI_IO3",
                "SPI_IO2",
                "/HOST_RX_P",
                "/configuration/SPI_CLK",
                "USB_JTAG_OE_N",
                "/debug/DONE_BUF",
                "VIN_PROTECTED",
                "IO_OK",
            )
        }
    }
    for n, shapes in groups.items():
        if n not in colors:
            for g in shapes:
                if g.intersects(view):
                    polygon(g, "#2f495e" if n != "SPI_IO3" else "#b490a8")
    plane = union_all([shape(o) for o in copper_objects(z, "In1") if net(o) == "GND"])
    stats["bias_area_mm2"] = round(near.area, 7)
    stats["bias_unbacked_mm2"] = round(near.difference(plane).area, 7)
    pads = {}
    for layer in ("F", "In1", "In2", "In3", "In4", "In5", "In6", "B"):
        for o in front if layer == "F" else copper_objects(z, layer):
            n = net(o)
            if (
                isinstance(o, Flash)
                and layer == "F"
                and o.attrs.get(".P", ("",))[0] in ("U7", "C5", "R4", "R5", "R183", "TP13", "R122")
            ):
                pads[tuple(o.attrs[".P"][:2])] = (o.x, o.y)
            if n not in colors or not isinstance(o, (Line, Flash)):
                continue
            if isinstance(o, Line):
                assert abs(o.aperture.diameter - 0.127) < 1e-6
                linework[n].append(LineString([(o.x1, o.y1), (o.x2, o.y2)]))
            if layer in ("B", "F") or isinstance(o, Line):
                polygon(shape(o), colors[n])
    for n, lines in linework.items():
        assert abs(report["lines"][n] - sum(g.length for g in lines)) < 0.00001
    stats["bias_center_gap_mm"] = sum(g.difference(plane).length for g in linework["PERST_BIAS"])
    assert stats["bias_center_gap_mm"] == 0
    for g, plated in drill_data(z):
        if g.intersects(view):
            polygon(g, "#061321")
    for k in ("F_Mask", "F_Paste"):
        layer = GerberFile.from_string(z.read("CAM/x61_accel-" + k + ".gbr").decode("ascii"))
        seen = set()
        for o in layer.objects:
            if not isinstance(o, Flash):
                continue
            ref = o.attrs.get(".C", ("",))[0]
            if ref not in {"U7", "C5", "R4", "R5", "R183", "R122"}:
                continue
            matches = [q for q, v in pads.items() if q[0] == ref and math.dist(v, (o.x, o.y)) < 0.00001]
            assert len(matches) == 1 and matches[0] not in seen
            seen.add(matches[0])
            if ref == "U7":
                bounds = shape(o).bounds
                d = 0.14 if k == "F_Mask" else 0
                assert (
                    abs(bounds[2] - bounds[0] - 0.6 - d) < 0.0001
                    and abs(bounds[3] - bounds[1] - 1.1 - d) < 0.0001
                )
        assert len(seen) == 15
        counts[k] = len(seen)
    stats["matched_changed_lands"] = counts

    def label(x, y, line, s=17, c="#dfeaf2", bold=500):
        art.append(f'<text x="{x}" y="{y}" font-size="{s}" fill="{c}" font-weight="{bold}">{line}</text>')

    for x, y, k in [
        (254, 112, "U1.R1"),
        (140, 408, "U7"),
        (107, 458, "1"),
        (127, 550, "C5"),
        (30, 428, "TP13"),
        (134, 228, "R183"),
        (165, 292, "R4"),
        (254, 246, "R5"),
        (577, 772, "J1.22"),
        (313, 550, "R122"),
    ]:
        label(x, y, k, 15, "#ffffff", 700)
    head = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1210 822" width="1210" height="822" '
        'font-family="Malgun Gothic, sans-serif"><rect width="1210" height="822" fill="#0c2234"/>'
    )
    label(32, 44, "A3    /    R4.10-P2C      리셋 신호와 부품 배치", 25, "#ffffff", 700)
    label(
        32,
        71,
        "거버 X2 · 상면 기준   /   리셋 3개 넷은 모든 층 표시   /   주변은 상면 패드와 배선만 표시",
        15,
    )
    for i, (n, name) in enumerate(zip(colors, ["J1.22 → R5.1", "저항 3개 → U7.4", "U7.5 → U1.R1"])):
        y = 133 + 94 * i
        label(716, y, n, 21, colors[n], 700)
        label(716, y + 32, name, 19)
        label(1030, y + 32, f"{report['lines'][n]:.2f} mm", 19)
    label(716, 430, "J1.22 입력 조건", 21, "#fff", 700)
    for y, txt in [
        (469, "−0.5 ~ 0.8 V     리셋 유지"),
        (505, "2.0 ~ 3.6 V       리셋 해제"),
        (541, "호스트 분리      리셋 유지 · 전원 정상 시"),
        (629, f"SPI_IO3까지 최단 거리  {stats['nearest_top_mm']['SPI_IO3']:.3f} mm"),
        (666, "감지선과 입력 용량은 실측 필요"),
        (705, "R5의 2번 패드에 일반 수동 프로브 사용 금지"),
    ]:
        label(716, y, txt, 18)
    label(716, 595, "시험 시 주의", 21, "#fff", 700)
    label(716, 766, "검토용  ·  발주 보류", 21, "#ffba54", 700)
    return stats, (head + "".join(art) + "</svg>\n").encode()
