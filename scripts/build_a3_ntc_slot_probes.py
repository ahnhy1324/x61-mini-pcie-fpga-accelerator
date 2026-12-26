"""Plot the two probe areas directly from the A3 NTC mask Gerbers."""

import json
from zipfile import ZipFile

import shapely
from check_a3_ntc_cam_connectivity import MM, GerberFile, pieces, shape
from check_a3_ntc_slot import RFQ


def draw(archive):
    data = json.loads(archive.read("Checks/A3-NTC-slot-input.json"))
    pts = data["small"]["validation"]["access"]
    assert pts == data["base"]["validation"]["access"]
    svg = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1380 700" width="1380" height="700" role="img" aria-labelledby="title desc">
<title id="title">A3 NTC 보호 전압 측정 위치</title>
<desc id="desc">상면의 TP7과 하면의 R114 상단 및 R115 하단이다. NT8은 마스크로 덮여 있다. 하면은 좌우 반전했다.</desc>
<rect width="1380" height="700" fill="#eef3f6"/>
<g font-family="Malgun Gothic, Arial, sans-serif" fill="#17364a">
<text x="30" y="44" font-size="27" font-weight="700">A3 NTC  ·  저전압 차단과 복귀 측정</text>
<text x="30" y="76" font-size="18">실제 마스크 개구 확대  /  양쪽 모두 USB-C가 위쪽  /  조립품은 저항의 노출된 납땜부에서 측정</text>"""
    ]

    def label(x, y, s, size=17, color="#183f53", bold=False, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 500}">{s}</text>'
        )

    for side, ox, x0, x1, title, detail in [
        ("F", 24, 100, 105.2, "상면  ·  왼쪽 가장자리", "TP7과 TP35를 함께 기록한다. TP8은 코어 전원이다."),
        (
            "B",
            704,
            101.85,
            107.05,
            "하면  ·  오른쪽 가장자리에서 안쪽으로 4.45 mm",
            "감지 전압은 R114.1과 R115.2 사이에서 확인한다.",
        ),
    ]:

        def pos(x, y, origin=ox, lo=x0, hi=x1, face=side):
            return (origin + 36 + ((x - lo) if face == "F" else (hi - x)) * 78, 183 + 78 * (y - 97.8))

        svg.append(f'<rect x="{ox}" y="100" rx="10" width="652" height="575" fill="#fff"/>')
        label(ox + 22, 137, title, 21, bold=True)
        label(ox + 22, 166, detail)
        svg.append(f'<rect x="{ox + 36}" y="183" width="405.6" height="390" fill="#123f4b" rx="3"/>')
        mask = GerberFile.from_string(archive.read(f"CAM/x61_accel-{side}_Mask.gbr").decode("ascii"))
        roi = shapely.box(x0, -102.8, x1, -97.8)
        probes = ["TP7.1"] if side == "F" else ["R114.1", "R115.2"]
        found = set()
        for obj in mask.objects:
            geom = shape(obj.converted(MM)).intersection(roi)
            if geom.is_empty:
                continue
            color = "#90afb9"
            for key in probes:
                x, y = pts[key]["xy_mm"]
                if geom.contains(shapely.Point(x, -y)):
                    found.add(key)
                    color = "#ffd093" if key != "R115.2" else "#7fe0cd"
            for poly in pieces(geom):
                coords = " ".join(
                    "{:.2f},{:.2f}".format(*pos(x, -y)) for x, y in poly.simplify(0.002).exterior.coords
                )
                svg.append(f'<polygon points="{coords}" fill="{color}"/>')
        assert found == set(probes)
        if side == "F":
            for pin in ("NT8.1", "NT8.2"):
                x, y = pos(*pts[pin]["xy_mm"])
                svg.append(
                    f'<path d="M{x - 7},{y - 7} l14,14 m-14,0 l14,-14" fill="none" stroke="#ff977c" stroke-width="3"/>'
                )
            label(ox + 55, 211, "보드 왼쪽 끝", 15, "white")
            label(ox + 55, 506, "TP8", 16, "#e1f1f6")
            label(ox + 55, 529, "CORE_1V1", 15, "#e1f1f6")
            label(ox + 295, 238, "NT8", 18, "#ffa994", True)
            label(ox + 295, 259, "마스크 아래", 15, "#ffa994")
        else:
            for x, ref in [(105.55, "R104"), (104.45, "R114"), (103.35, "R100")]:
                px, _ = pos(x, 99.0)
                label(px, 239, ref, 17, "white", True, "middle")
            for x, ref in [(105.55, "R105"), (104.45, "R115"), (103.35, "R101")]:
                px, _ = pos(x, 99.0)
                label(px, 562, ref, 17, "white", True, "middle")
        for key in probes:
            px, py = pos(*pts[key]["xy_mm"])
            tag, explain = {
                "TP7.1": ("TP7", "보호 전원"),
                "R114.1": ("R114 · 1번", "켈빈 감지 입력"),
                "R115.2": ("R115 · 2번", "분압기 접지"),
            }[key]
            svg.append(
                f'<path d="M{px},{py} H{ox + 459}" stroke="#082634" stroke-width="5"/><path d="M{px},{py} H{ox + 459}" stroke="white" stroke-width="2"/><circle cx="{px}" cy="{py}" r="6" fill="white" stroke="#123f4b" stroke-width="3"/>'
            )
            label(ox + 467, py - 5, tag, 19, bold=True)
            label(ox + 467, py + 20, explain, 16)
        svg.append(f'<path d="M{ox + 36},600v-8m0,4h78m0,-4v8" stroke="#254559" stroke-width="2"/>')
        label(ox + 126, 602, "1 mm", 15)
        if side == "F":
            label(ox + 27, 644, "NT8을 긁거나 관통하지 않는다. 저속 측정의 카드 기준 접지는 TP11이다.", 16)
        else:
            label(
                ox + 27, 644, "저항 두 개 사이의 분압점은 피한다. 전원을 끈 상태에서 프로브를 고정한다.", 16
            )
    svg.append("</g></svg>")
    return ("\n".join(svg) + "\n").encode("utf8")


if __name__ == "__main__":
    with ZipFile(RFQ) as archive:
        result = draw(archive)
    (RFQ.parent / "A3-NTC-slot-probes.svg").write_bytes(result)
