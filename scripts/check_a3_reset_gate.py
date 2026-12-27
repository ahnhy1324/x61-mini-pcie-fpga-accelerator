"""Validate P2C's accessible ON pad and the U5/U47/U46 timing tradeoff against P2B."""

import io
import json
import math
from collections import Counter

from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, shape
from check_a3_ntc_r4 import gate_limits
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from check_a3_reset_interfaces import art, evidence, graphic, ink, mask
from check_a3_reset_startup import table
from check_card_core_monitor_connectivity import read_netlist
from shapely import LineString, Point, box, get_parts, union_all

ON = "/filters/AUX_GATE"
CENTER = (120.125, -82.5)
VIA = (119.925, -81.09)
ELBOW = (119.925, -82.3)
SITES = {
    "TP39": ("1", ON, CENTER),
    "TP10": ("1", "RAMP_2V5", (101.65, -105.85)),
    "C18": ("1", "RAW_2V5", (126.16, -82.925)),
    "R14": ("2", "PG_AUX", (121.7, -79.96)),
}


def selection(d):
    s = d["schedule"]
    t95 = s["slow_ramp_0_95_ms"]
    lead = 0.039 * 1.02195 * 1.000425
    tail = t95 * 0.06 / 0.95 + lead
    now = s["RT"]["100"]["stress"]["clocks"]["19.4"]
    options = {}
    for pf in [100, 150, 220, 270]:
        limits = gate_limits(d["PWM_V"]["IO"], pf)
        early = limits["early_ms"]
        late = limits["late_example_ms"]
        delta = late - s["gate"]["late_example_ms"]
        factor = early / 1.08
        options[str(pf)] = {
            "earliest_us": 1000 * early,
            "late_example_ms": late,
            "guard_us": 1000 * (early - tail),
            "t95_zero_guard_ms": (early - lead) * 0.95 / 0.06,
            "residual_limit_V": 1.18 - tail / factor,
            "double_ramp_limit_V": 1.18 - (2 * tail - lead) / factor,
            "example_ms": now["example_ms"] + delta,
            "full_ms": now["full_ms"] + delta,
            "limit_B": math.ceil(163840 + (100 - now["example_ms"] - delta) * 7760) - 1,
        }
    assert math.isclose(options["220"]["guard_us"], s["RT"]["100"]["guard_us"]["U5_to_U46"])
    assert options["220"]["limit_B"] == now["limit_B"] and s["gate"]["C172_pF"] == 220
    return {
        "options": options,
        "lead_us": lead * 1000,
        "tail_us": tail * 1000,
        "t95_ms": t95,
        "scenario": "Linear U5 to 95%, PG 94%, lead from R11 and C15, CT initially 0.10 V, extra current 10 nA. Zero guard is not an operating limit. Boot uses C144=100 pF and 19.4 MHz stress.",
    }


def inspect(old, new):
    from check_a3_reset_width import geometry

    a, p = read_netlist(io.BytesIO(old.read("Checks/net.xml")))
    b, q = read_netlist(io.BytesIO(new.read("Checks/net.xml")))
    assert a[ON] == {("U46", "10"), ("U47", "4")}
    a[ON].add(("TP39", "1"))
    assert a == b and q.keys() - p.keys() == {"TP39"} and p.keys() <= q.keys()
    assert {k for k in p if p[k] != q[k]} == {"C172"}
    assert (p["C172"][2], q["C172"][2]) == ("GRM0335C1H101GA01D", "GRM0335C1H221GA01D")
    for name, key in [("P2-BOM", "Reference"), ("P2-CPL", "Ref"), ("Excluded", "Ref")]:
        u, v = (table(z.read("Assembly/" + name + ".csv"), key) for z in (old, new))
        if name == "Excluded":
            assert v.pop("TP39")["Value"] == "TestPoint" and u == v
        else:
            assert len(u) == 295 and u.keys() == v.keys() and "TP39" not in u
            assert {k for k in u if u[k] != v[k]} == {"C172"}
            if name == "P2-CPL":
                assert {k for k in u["C172"] if u["C172"][k] != v["C172"][k]} == {"Val"}
    holes = drill_data(new)
    assert len(holes) == 652 and Counter((g.wkb, p) for g, p in holes) == Counter(
        (g.wkb, p) for g, p in drill_data(old)
    )

    def signature(o):
        return geometry(o), o.polarity_dark

    def extras(layer):
        left, right = art(old, layer), art(new, layer)

        def index(obs):
            return Counter(map(signature, obs))

        assert not index(left) - index(right), layer
        if layer.endswith("_Cu"):
            assert not Counter(evidence(left)) - Counter(evidence(right))
        matches = {signature(o): o for o in right}
        return [matches[k] for k in (index(right) - index(left)).elements()]

    for l in [
        "B_Cu",
        *(f"In{i}_Cu" for i in range(1, 7)),
        "B_Mask",
        "B_Silkscreen",
        "F_Paste",
        "B_Paste",
        "Edge_Cuts",
    ]:
        assert not extras(l), l
    copper = extras("F_Cu")
    assert len(copper) == 3 and all(net(o) == ON and o.polarity_dark for o in copper)
    (contact,) = (o for o in copper if isinstance(o, Flash))
    assert (
        contact.attrs[".P"] == ("TP39", "1")
        and (contact.x, contact.y) == CENTER
        and contact.aperture.diameter == 0.5
    )
    pad = shape(contact)
    assert {((o.x1, o.y1), (o.x2, o.y2), o.aperture.diameter) for o in copper if isinstance(o, Line)} == {
        (VIA, ELBOW, 0.127),
        (ELBOW, CENTER, 0.127),
    }
    (opening,) = extras("F_Mask")
    assert opening.attrs[".C"] == ("TP39",) and shape(opening).equals(pad)
    silk = extras("F_Silkscreen")
    (clear,) = (o for o in silk if not o.polarity_dark)
    from dataclasses import replace

    assert graphic(replace(clear, polarity_dark=True)).covers(pad)
    glyph = union_all([graphic(o) for o in silk if o.polarity_dark])
    assert len(silk) == 20 and box(119.45, -84.2, 120.8, -82.92).covers(glyph)
    top = art(new, "F_Cu")
    for r, (pin, n, xy) in SITES.items():
        (land,) = (o for o in top if isinstance(o, Flash) and o.attrs.get(".P") == (r, pin))
        assert (land.x, land.y) == xy and net(land) == n
    openings = mask(new, "F")
    region = pad.buffer(3)
    cases = []
    for item in json.loads(new.read("Checks/step.json"))["parts"].values():
        x, y, z, u, v, w = item["bounds_mm"]
        if w > 0.1 and z > 0:
            cases.append(box(x, y, u, v))

    def nearest(seq, g=pad):
        return round(min(g.distance(s) for s in seq if region.intersects(s)), 5)

    space = {
        "copper": nearest(shape(o) for o in top if net(o) != ON),
        "hole": nearest(g for g, _ in holes),
        "opening": nearest(g for r, g in openings if r != "TP39"),
        "case": nearest(cases),
        "ink": nearest(ink(new, "F")),
        "legend_mask": nearest((g for _, g in openings), glyph),
        "legend_hole": nearest((g for g, _ in holes), glyph),
    }
    assert min(space.values()) > 0.10 and space["opening"] > 0.77 and space["case"] > 0.70, space
    ground = union_all(
        [shape(o) for o in copper_objects(new, "In1") if net(o) == "GND" and region.intersects(shape(o))]
    )
    ground = ground - union_all([g for g, _ in holes if region.intersects(g)])
    line = LineString([VIA, ELBOW, CENTER])
    gap = line - ground
    assert ground.covers(pad) and Point(VIA).buffer(0.41).covers(gap)
    assert (line.buffer(0.0635) - ground - Point(VIA).buffer(0.41)).is_empty
    d = json.loads(new.read("Checks/P2-startup.json"))
    limits = selection(d)
    before = json.loads(old.read("Checks/P2-startup.json"))["schedule"]["RT"]["100"]["stress"]["clocks"][
        "19.4"
    ]
    for k in ("example_ms", "limit_B", "full_ms"):
        assert math.isclose(limits["options"]["100"][k], before[k])
    report = {
        "revision": d["revision"],
        "measured": False,
        "prior": "R4.10-P2B",
        "timing": limits,
        "changed_assembly": ["C172"],
        "added_pad": "TP39",
        "net": ON,
        "site_mm": {r: [x, -y] for r, (_p, _n, (x, y)) in SITES.items()},
        "drills_unchanged": len(holes),
        "added": {"F_Cu": 3, "F_Mask": 1, "F_Silkscreen": len(silk)},
        "clearance_mm": space,
        "branch_mm": line.length,
        "reference_gap_mm": gap.length,
        "scope": "Distances from pad edge, or legend ink, to 2D Gerber features and upper STEP body bounds. Unreferenced centerline at the existing signal via. No probe body, assembly or thermal qualification.",
    }
    return report, drawing(report, top, openings, holes, glyph, cases)


def drawing(report, top, openings, holes, glyph, cases):
    x0, x1, y0, y1 = 118.4, 128.2, -85.8, -78.0
    clip = box(x0, y0, x1, y1)
    scale = 80
    amber, mint, blue, pink = "#ffbe5f", "#66e5bf", "#80cafa", "#ff9faf"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1110" viewBox="0 0 1440 1110">',
        '<title>R4.10-P2C · U46 기동 측정점</title><rect width="1440" height="1110" fill="#0c1c2a"/>',
        '<g font-family="Segoe UI,Malgun Gothic,sans-serif">',
    ]

    def txt(x, y, t, size=22, color="#cee2ee", weight=500):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{t}</text>'
        )

    def xy(x, y):
        return f"{48 + (x - x0) * scale:.2f},{139 + (y1 - y) * scale:.2f}"

    def paint(g, color, stroke="none", width=0):
        if not clip.intersects(g):
            return
        for poly in get_parts(g.intersection(clip).simplify(0.002)):
            if poly.geom_type != "Polygon":
                continue
            path = "".join(
                "M" + " ".join(xy(x, y) for x, y in r.coords) + "Z"
                for r in (poly.exterior, *poly.interiors)
            )
            parts.append(
                f'<path d="{path}" fill="{color}" stroke="{stroke}" stroke-width="{width}" fill-rule="evenodd"/>'
            )

    txt(48, 58, "R4.10-P2C    /    2.5 V 기동 순서와 측정점", 34, "white", 700)
    txt(
        48,
        102,
        "상면 확대   ·   USB-C가 위쪽   ·   실제 동박과 드릴   ·   밝은 윤곽은 마스크 개구, 가는 회색 사각형은 부품 외곽",
    )
    paint(clip, "#05121a")
    colors = {ON: amber, "PG_AUX": mint, "RAW_2V5": blue}
    for o in sorted(top, key=lambda o: net(o) in colors):
        paint(shape(o), colors.get(net(o), "#25465a"))
    for g in cases:
        paint(g, "none", "#7291a3", 1)
    for _, g in openings:
        paint(g, "none", "#bed2df", 1.6)
    for g, _ in holes:
        paint(g, "#01080b")
    paint(glyph, "white")
    for ref, c, y, t in [
        ("C18", blue, 172, "C18.1    /    U5 원출력"),
        ("R14", mint, 286, "R14.2    /    PG_AUX"),
        ("TP39", amber, 400, "TP39    /    ON 입력"),
        ("TP10", pink, 514, "TP10    /    U46 출력  ·  그림 밖"),
    ]:
        x, yc = report["site_mm"][ref]
        txt(882, y, t, 26, c, 700)
        txt(882, y + 40, f"X {x:.3f}     Y {yc:.3f} mm", 22)
    txt(882, 641, "C172   ·   하면 0201   ·   220 pF", 25, "white", 700)
    txt(882, 687, "CT에 프로브를 대면 지연이 달라집니다.")
    txt(882, 725, "PG와 ON 사이 시간을 측정하세요.")
    parts.append('<path d="M48 800H1392" stroke="#446377" stroke-width="2"/>')
    for x, t in [
        (48, "C172"),
        (274, "PG → ON 최단 추정"),
        (624, "U5 이후 여유"),
        (915, "160 KiB 부팅 예시"),
        (1219, "100 ms 이내"),
    ]:
        txt(x, 852, t, 23, "white", 700)
    for i, pf in enumerate(["100", "220"]):
        row = report["timing"]["options"][pf]
        for x, t in [
            (48, ("P2B" if i == 0 else "P2C") + "   " + pf + " pF"),
            (274, f"{row['earliest_us']:.1f} µs"),
            (624, f"{row['guard_us']:.1f} µs"),
            (915, f"{row['example_ms']:.3f} ms"),
            (1219, f"{row['limit_B']:,} B"),
        ]:
            txt(x, 901 + 49 * i, t, 24, mint if i else "#bdd1dd", 650)
    txt(
        48,
        1017,
        "기동 계산   /   U5가 95%까지 1.5625 ms에 도달하고 CT 잔류 전압이 0.10 V인 경우입니다. 열간 재시작은 별도 측정합니다.",
        21,
    )
    txt(
        48,
        1064,
        "부팅 계산   /   C144 100 pF, x4 19.4 MHz에서 주파수 −20%와 추가 지연 적용. 비압축 712,082 B는 100 ms를 넘습니다.",
        21,
    )
    return ("".join(parts) + "</g></svg>").encode()
