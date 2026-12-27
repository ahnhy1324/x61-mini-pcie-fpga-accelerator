"""Locate the P2C NTC, its threshold resistor and all five inhibit probes on the as-plotted card."""

import io
import json

from check_a3_ntc_cam_connectivity import Flash, shape
from check_a3_ntc_sense import net
from check_a3_reset_interfaces import art, mask
from check_a3_reset_startup import table
from check_card_core_monitor_connectivity import read_netlist
from shapely import box, get_parts, union_all

# Only the first two records below are measured from resistor ends.
PROBES = {
    "R177": ("THERM_WARM", "U45", "7"),
    "R178": ("THERM_COOL", "U45", "1"),
    "TP7": ("VIN_PROTECTED", "U45", "8"),
    "TP9": ("IO_1V8", "C8", "1"),
    "TP35": ("INPUT_OK", "U4", "1"),
    "TP11": ("GND", "U45", "4"),
}
BACK = {"TH1": ("THERM_NTC", "GND"), "R173": ("VIN_PROTECTED", "THERM_HOT_REF")}


def locate(z):
    nets, parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
    cpl = table(z.read("Assembly/P2-CPL.csv"), "Ref")
    obj = json.loads(z.read("Checks/step.json"))["parts"]
    fitted = json.loads(z.read("Checks/thermal.json"))
    assert parts["TH1"][2] == "NCU15WF104F6SRC"
    assert parts["R173"][2] == fitted["57k6"]["mpn"]
    option = table(z.read("Rework/R173-only.csv"), "Reference")["R173"]
    assert option["Fit"] == fitted["71k5"]["mpn"] and option["Remove"] == parts["R173"][2]
    assert all(float(option[k + "_mm"]) == float(cpl["R173"][k]) for k in ("PosX", "PosY"))
    assert set(nets["THERM_NTC"]) >= {("U45", "3"), ("U45", "6"), ("TH1", "1")}
    assert ("U45", "2") in nets["THERM_HOT_REF"]
    assert ("U44", "3") in nets["THERM_COOL"] and ("U44", "1") in nets["THERM_WARM"]
    assert ("U44", "4") in nets["INPUT_OK"]
    points = {}
    layout = {}
    for layer, side in [("F", "top"), ("B", "bottom")]:
        windows = mask(z, layer)
        apertures = [g for _, g in windows]
        cases = {}
        for ref, d in obj.items():
            if cpl[ref]["Side"] == side:
                x0, y0, _, x1, y1, _ = d["bounds_mm"]
                cases[ref] = box(x0, y0, x1, y1)
        lands = {}
        for o in art(z, layer + "_Cu"):
            if not isinstance(o, Flash) or ".P" not in o.attrs:
                continue
            ref, pin, *_ = o.attrs[".P"]
            if ref not in (PROBES if layer == "F" else BACK):
                continue
            n = net(o)
            if layer == "F":
                if pin != "1":
                    continue
                target, ic, terminal = PROBES[ref]
                assert n == target and (ic, terminal) in nets[n]
            else:
                assert n == BACK[ref][int(pin) - 1]
            assert (ref, pin) in nets[n]
            land = shape(o)
            opened = land.intersection(union_all([g for r, g in windows if r == ref]))
            assert opened.area > 0 and (ref, pin) not in lands
            lands[ref, pin] = opened
            if layer == "F":
                exposed = opened - union_all([b for b in cases.values() if opened.intersects(b)])
                assert exposed.area > 0.16, (ref, exposed.area)
                points[ref] = {
                    "net": n,
                    "pad_mm": [o.x, -o.y],
                    "open_beyond_case_mm2": round(exposed.area, 5),
                }
        if layer == "B":
            assert set(lands) == {(r, p) for r in BACK for p in ("1", "2")}
            for ref in BACK:
                xy = union_all([lands[ref, p] for p in ("1", "2")]).centroid
                pos = [float(cpl[ref]["PosX"]), float(cpl[ref]["PosY"])]
                assert abs(xy.x - pos[0]) < 1e-5 and abs(xy.y - pos[1]) < 1e-5
                points[ref] = {"center_mm": [pos[0], -pos[1]], "mpn": parts[ref][2]}
        layout[layer] = (apertures, cases, lands)
    assert set(points) == PROBES.keys() | BACK.keys()
    return {
        "revision": "R4.10-P2C",
        "measured": False,
        "sites": points,
        "scope": "Top probes at pin 1, bottom parts at centroid. Absolute KiCad mm. Nominal mask opening on copper outside XY STEP bounds only. Does not account for solder, probe body or tolerances.",
    }, draw(layout, points, fitted)


def draw(layout, points, fitted):
    mint, amber, cyan = "#68e4bf", "#ffbd62", "#83ccff"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1060" viewBox="0 0 1440 1060">',
        "<title>R4.10-P2C · 열 보호 시험 위치</title>",
        '<rect width="1440" height="1060" fill="#0c1c2a"/><g font-family="Segoe UI, Malgun Gothic, sans-serif">',
    ]

    def txt(x, y, s, size=22, color="#d5e7f0", weight=500):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}">{s}</text>'
        )

    def view(layer, left, top, clip, scale):
        apertures, cases, lands = layout[layer]
        x0, _, x1, y1 = clip.bounds

        def xy(x, y):
            return left + scale * (x - x0 if layer == "F" else x1 - x), top + scale * (y1 - y)

        def paint(g, fill, stroke="none"):
            if not g.intersects(clip):
                return
            for poly in get_parts(g.intersection(clip).simplify(0.003)):
                if poly.geom_type != "Polygon":
                    continue
                d = "".join(
                    "M" + " ".join("{:.2f},{:.2f}".format(*xy(x, y)) for x, y in ring.coords) + "Z"
                    for ring in (poly.exterior, *poly.interiors)
                )
                out.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" fill-rule="evenodd"/>')

        paint(clip, "#05121a")
        for g in apertures:
            paint(g, "#416079")
        for (r, _), g in lands.items():
            paint(g, palette[r])
        for g in cases.values():
            paint(g, "#173347", "#678296")
        for r in palette:
            if (r, "1") not in lands:
                continue
            anchor = cases[r] if layer == "B" else lands[r, "1"]
            if not clip.covers(anchor):
                continue
            x, y = xy(anchor.centroid.x, anchor.centroid.y)
            if scale > 30:
                yy = y - 8 if r == "R178" else y + 23
                txt(x - 7, yy, "1", 21, "#091622", 700)
                txt(x - 34, y + (90 if r == "R178" else -67), r, 25, "white", 700)
            else:
                out.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{9 if r in ("R177", "R178") else 14}" stroke="{palette[r]}" stroke-width="3" fill="none"/>'
                )
                if r in ("R177", "R178"):
                    start = x - 88
                    level = y + (-25 if r == "R177" else 42)
                    out.append(
                        f'<path d="M{start + 58} {level - 5} L{x - 12} {y}" stroke="{palette[r]}" stroke-width="2"/>'
                    )
                    txt(start, level, r, 21, palette[r], 700)
                else:
                    txt(x + 19 if x < left + 210 else x - 76, y + 8, r, 21, palette[r], 700)

    palette = dict.fromkeys(PROBES, cyan)
    palette.update(R177=amber, R178=mint, TH1=mint, R173=amber)
    txt(44, 58, "R4.10-P2C    /    열 보호 측정점과 R173", 34, "white", 700)
    txt(
        44,
        104,
        "양쪽 모두 USB-C가 위쪽입니다. 좌표는 KiCad 기준 mm입니다. 하면은 보드를 좌우로 뒤집어 본 방향입니다.",
    )
    for x, label in [
        (44, "상면   /   전압 측정"),
        (500, "상면 확대   /   오른쪽 가장자리"),
        (956, "하면   /   센서와 교체 저항"),
    ]:
        txt(x, 161, label, 25, "white", 650)
    view("F", 44, 190, box(100, -112, 130, -83), 14)
    view("F", 500, 190, box(125.65, -99.175, 130, -94.97), 96.55)
    view("B", 956, 190, box(100, -112, 130, -83), 14)
    for x, ref, label, y in [
        (44, "TP7", "VIN", 655),
        (44, "TP9", "IO", 704),
        (44, "TP35", "U4 EN", 753),
        (44, "TP11", "GND", 802),
        (500, "R177", "WARM  ·  아래 패드", 655),
        (500, "R178", "COOL  ·  위 패드", 753),
        (956, "TH1", "U1 바로 아래 온도 센서", 655),
        (956, "R173", "0402  ·  차단점 설정", 753),
    ]:
        entry = points[ref]
        a, b = entry.get("pad_mm", entry.get("center_mm"))
        txt(x, y, ref + (".1" if x == 500 else "") + "   " + label, 23, palette[ref], 650)
        txt(x + (175 if x == 44 else 0), y + (0 if x == 44 else 40), f"X {a:.2f}   Y {b:.2f}", 20)
    out.append('<path d="M44 842H1375" stroke="#4c6578" stroke-width="2"/>')
    for k, x, name in [("57k6", 44, "기본   57.6 kΩ"), ("71k5", 734, "시험   71.5 kΩ")]:
        d = fitted[k]["model"]["temperatures"]
        txt(
            x,
            903,
            f"{name}      차단 {d['hot_off']['nominal_C']:.2f}°C    복귀 {d['hot_rearm']['nominal_C']:.2f}°C",
            25,
            mint if k == "57k6" else amber,
            650,
        )
    txt(
        44,
        968,
        "TH1 기준 계산값입니다. 저항을 바꿔도 발열은 줄지 않습니다. 차단 전후의 접합 온도 상한을 확인합니다.",
    )
    txt(
        44,
        1015,
        "상면 확대의 숫자 1은 측정할 단자입니다. 전원을 끄고 연결하세요. R173은 모든 전원을 분리한 뒤에만 교체합니다.",
    )
    return ("".join(out) + "</g></svg>").encode("utf8")
