"""B1.14 / P2D. Direct Gerber and Excellon artwork, with physical probe margins."""

import json
from collections import defaultdict
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import (
    Flash,
    GerberFile,
    Region,
    drill_data,
    pieces,
    shape,
)
from shapely import Point, box, union_all
from stage_b1_14 import CARD, PREV, RAILS

JIG = "pcie_interface_bench"
FPGA = "x61_accel"
COLORS = ("#49d4bd", "#84b1fb", "#f4b863", "#f4797a", "#c6a0ff")
DARK = "#0b1925"
GOLD = "#f3cd77"


def art(z, layer, stem=JIG):
    return GerberFile.from_string(z.read(f"CAM/{stem}-{layer}.gbr").decode("ascii")).objects


def exposed(z, card):
    stem = FPGA if card else JIG
    pads = {o.attrs[".P"][:2]: o for o in art(z, "F_Cu", stem) if isinstance(o, Flash) and ".P" in o.attrs}
    masks = union_all([shape(o) for o in art(z, "F_Mask", stem)])
    solids = {}
    if card:
        parts = json.loads(z.read("Checks/step.json"))["parts"]
        for ref, d in parts.items():
            x, y, _a, u, v, c = d["bounds_mm"]
            if c > 1.02:
                solids[ref] = box(x, y, u, v)
    checks = (
        [
            ("C18.1", "RAW_2V5", 82.64),
            ("R14.2", "PG_AUX", 80.09),
            ("TP39.1", "AUX_GATE", None),
            ("TP10.1", "RAMP_2V5", None),
            ("TP11.1", "GND", None),
            ("TP15.1", "USB_CC_OUT2", None),
        ]
        if card
        else [("TP8.1", "M_3V3_IN", None), ("TP9.1", "M_3V3", None), ("TP2.1", "M_PERST_N", None)]
    )
    result = {}
    for key, name, at in checks:
        o = pads[tuple(key.split("."))]
        assert o.attrs[".N"][0].split("/")[-1] == name
        area = shape(o).intersection(masks)
        p = Point(o.x, -at if at else o.y)
        assert area.contains(p)
        radius = p.distance(area.boundary)
        if solids:
            radius = min(radius, min(p.distance(g) for g in solids.values()))
        assert radius >= 0.09, (key, radius)
        result[key] = {
            "net": name,
            "xy_mm": [p.x, -p.y],
            "nominal_radius_mm": round(radius, 4),
            "margin_after_90um_mm": round(radius - 0.09, 4),
        }
    return result, solids


class Scene:
    def __init__(self, w, h):
        self.s = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Malgun Gothic, Noto Sans KR, sans-serif"><rect width="100%" height="100%" fill="#111f2c"/>'
        ]

    def label(self, x, y, t, size=22, c="#d6e5ed"):
        self.s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="600">{t}</text>')

    def window(self, left, top, x, y, w, h, scale):
        self.s.append(
            f'<svg x="{left}" y="{top}" width="{w * scale}" height="{h * scale}" viewBox="{x} {y} {w} {h}" overflow="hidden"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{DARK}"/>'
        )
        self.bounds = box(x, -y - h, x + w, -y)

    def paint(self, g, c, tol=0.01, stroke="none", sw=0.0):
        if not g.intersects(self.bounds):
            return
        g = g.intersection(self.bounds)
        if tol:
            g = g.simplify(tol, preserve_topology=True)
        for p in pieces(g):
            if p.area < 1e-7:
                continue
            d = "".join(
                "M" + " ".join(f"{x:.4f},{-y:.4f}" for x, y in r.coords) + "Z"
                for r in [p.exterior, *p.interiors]
            )
            self.s.append(
                f'<path fill-rule="evenodd" fill="{c}" stroke="{stroke}" stroke-width="{sw}" d="{d}"/>'
            )

    def end(self):
        self.s.append("</svg>")

    def save(self):
        return ("".join(self.s) + "</svg>\n").encode("utf-8")


def layer(s, z, l):
    regions = []
    g = defaultdict(list)
    palette = dict(zip(RAILS, COLORS))
    palette.update({k + "_IN": v for k, v in list(palette.items())})
    for o in art(z, l + "_Cu"):
        if isinstance(o, Region):
            regions.append(shape(o))
            continue
        key = o.attrs.get(".N", ("",))[0].split("/")[-1]
        c = palette.get(key, "#526b7b")
        if key in ("C_PWR_EN", "M_PWR_EN", "PI5V_M", "C_CLKREQ_N", "PI5V_C", "C_DET_WAKE"):
            c = "#f7f1c9"
        g[c].append(shape(o))
    for r in regions:
        if r.area < 0.025:
            continue
        hits = {c for c, shapes in g.items() if c in COLORS and any(p.intersects(r) for p in shapes)}
        assert len(hits) <= 1, hits
        g[next(iter(hits), "#526b7b")].append(r)
    for c, shapes in g.items():
        s.paint(union_all(shapes), c, 0.012)
    s.paint(union_all([v for v, _ in drill_data(z, JIG)]), DARK, 0.009)
    s.end()


def compare(old, new):
    s = Scene(1780, 1220)
    s.label(39, 57, "B1.14    /    DUT 전원과 제어선", 36, "white")
    s.label(
        39, 98, "같은 좌표에서 본 거버와 드릴   ·   양면 모두 상면 투영   ·   백색은 주요 제어선과 PI5V", 22
    )
    for i, t in enumerate(("Mini 3.3 V", "Mini 1.5 V", "CEM 3.3 V", "CEM 12 V", "CEM AUX")):
        s.label(840 + i * 180, 57, t, 21, COLORS[i])
    for i, z in enumerate([old, new]):
        x = 36 + 875 * i
        s.label(
            x,
            153,
            "B1.13    /    기존 배선" if not i else "B1.14    /    전원 포어 20개 · 접지 내층 2개",
            27,
            "white",
        )
        for l, top, yy, hh in [("F", 184, 70, 76), ("B", 713, 97, 57)]:
            s.label(x, top + 14, l + ".Cu", 18)
            s.window(x, top + 30, 65, yy, 138, hh, 6)
            layer(s, z, l)
    s.label(
        39,
        1145,
        "JP1 · JP2 → R7 ~ R11 → 소켓    /    각 션트 아래의 가는 두 선은 전압 측정용입니다.",
        23,
        "white",
    )
    s.label(
        39, 1186, "1.5 V는 기본 미사용입니다. 두 슬롯의 전원은 독립적이며 한 번에 한 슬롯만 시험합니다.", 21
    )
    return s.save()


def probe_scene(bench, card):
    jig, _ = exposed(bench, False)
    points, bodies = exposed(card, True)
    s = Scene(1630, 760)
    s.label(42, 58, "B1.14 × P2D    /    기동 중단 시험의 측정점", 36, "white")
    s.label(
        42,
        100,
        "각 PCB의 KiCad 상면 좌표 (mm)   ·   금색은 노출 동박   ·   회색은 부품 외곽   ·   청록색 원은 팁과 위치 오차를 합친 반경 90 µm",
        21,
    )
    for idx, (key, xx, yy, w, h, scale) in enumerate(
        [
            ("TP8.1", 109, 85, 9, 11, 38),
            ("R14.2", 120.6, 78.6, 2.2, 1.95, 202),
            ("C18.1", 124.8, 82, 2.75, 2.6, 156),
        ]
    ):
        iscard = idx > 0
        z, stem, coord = (card, FPGA, points) if iscard else (bench, JIG, jig)
        left = [42, 527, 1100][idx]
        s.label(
            left,
            163,
            ["지그   /   TP8 − TP9", "카드   /   R14.2   PG_AUX", "카드   /   C18.1   RAW_2V5"][idx],
            25,
            "white",
        )
        s.window(left, 190, xx, yy, w, h, scale)
        m = union_all([shape(o) for o in art(z, "F_Mask", stem)])
        cu = []
        for o in art(z, "F_Cu", stem):
            g = shape(o)
            if g.intersects(s.bounds):
                cu.append(g)
        surf = union_all(cu)
        s.paint(surf, "#285267", 0.001)
        s.paint(surf.intersection(m), GOLD, 0.001)
        if iscard:
            for body in bodies.values():
                s.paint(body, "#546070", 0, "#a2b2bd", 0.009)
        for k in [key] if iscard else [key, "TP9.1"]:
            x, y = coord[k]["xy_mm"]
            pt = Point(x, -y)
            s.paint(pt.buffer(0.09), "#08ebd4", 0.0001, "#08121a", 0.008)
            if not iscard:
                s.paint(pt.buffer(0.43), "none", 0.001, "#0d2432", 0.05)
        s.end()
        x, y = coord[key]["xy_mm"]
        s.label(left, 652, f"X {x:.2f}    Y {y:.2f}" if iscard else "TP8 (111, 94)    TP9 (116, 94)", 21)
        s.label(
            left,
            690,
            f"공칭 잔여 반경   {coord[key]['margin_after_90um_mm'] * 1000:.0f} µm"
            if iscard
            else "R7 양단 차동 측정",
            21,
            COLORS[0],
        )
    s.label(
        42,
        735,
        "C18 길이 1.80 mm와 50 µm 편심을 가정하면 잔여 20 µm입니다. 실제 필렛과 중심은 현미경으로 확인합니다.",
        21,
    )
    return s.save(), {"B1_14": jig, "P2D": points}


def generate(dest):
    with ZipFile(PREV) as old, ZipFile(dest) as new, ZipFile(CARD) as card:
        probes, result = probe_scene(new, card)
        files = {"Review/B1.14-copper.svg": compare(old, new), "Review/B1.14-probes.svg": probes}
    return files, result
