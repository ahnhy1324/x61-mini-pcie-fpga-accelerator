"""P2B startup capacitors, layout delta and charge margin. Based on mounted parts."""

import io
import json
import subprocess
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from check_card_core_monitor_connectivity import read_netlist

INPUTS = {"C7", "C11", "C16"}
FILTERS = INPUTS | {"C24"}
TIMERS = {"C167", "C144", "C140", "C143", "C146"}
MOVED = {"C24", "C72", "C75", "C78", "C82", "C83", "C161"}


def reference(rev="289aa9f"):
    from build_a3_reset import ART

    return ZipFile(
        io.BytesIO(subprocess.check_output(["git", "show", rev + ":" + Path(str(ART) + ".zip").as_posix()]))
    )


def filter_screen(parts, nets, bank, mesh, rig, reg, th, plan, current):
    from check_a3_reset_startup import draw
    from check_card_capacitors import interpolate

    with reference() as old:
        legacy = json.loads(old.read("Checks/P2-startup.json"))
        before, previous = read_netlist(io.BytesIO(old.read("Checks/net.xml")))
    before["/filters/AUX_GATE"].add(("TP39", "1"))
    assert before == nets and {k for k in parts if parts[k] != previous.get(k)} == FILTERS | TIMERS | {
        "TP39",
        "C172",
    }
    assert all(
        parts[k] == parts["C17"] and (k, "2") in nets["GND"] for k in FILTERS | {"C17", "C18", "C23"}
    )
    assert all((k, "1") in nets["VIN_PROTECTED"] for k in INPUTS)
    assert {"C7", "C11", "C16", "C20"} <= bank["VIN"]["parts"].keys() and bank["U46"]["parts"]["C24"] == 10
    for k, pf in {"C140": "270p", "C143": "270p", "C146": "270p", "C167": "560p", "C144": "100p"}.items():
        assert parts[k][0].split()[0] == pf
    assert all(parts[k][2] == previous[k][2] for k in ("C147", "C173", "C152", "R173", "R13", "U2", "U46"))
    data = json.loads(Path("docs/data/a3-reset-p2-input-bias.json").read_bytes())
    curve = data["samples_V_uF"][parts["C24"][2]]
    assert curve[-1][0] >= 3.60 and data["ac_Vrms"] == 1 and data["temperature_C"] == 25
    vin = interpolate(curve, 3.6)
    post = interpolate(curve, 2.625)
    screen = 0.9 * 0.85 * 0.95
    assert vin * screen > 3 and post * screen > 4 and 2 * post * screen > 10
    wrong = plan["precharge"].copy()
    wrong["combined_mA"] += wrong["VIN_mA"] * (legacy["banks"]["VIN"]["uF"] / bank["VIN"]["uF"] - 1)
    # Hold the P2B network, all other SMD values, and fixture voltage constant.
    hold = draw(mesh, {**bank, "U46": legacy["banks"]["U46"]}, rig, reg, th, plan)
    condition = "bench_max_controlled"
    old_case = legacy["power"]["cases"][condition]
    case = current["cases"][condition]
    assert (
        case["R7_upper_mA"] < old_case["R7_upper_mA"]
        and current["cases"]["bench_max_low"]["R7_upper_mA"] < 500
    )
    return {
        "MPN": parts["C24"][2],
        "VIN_at_3p6_uF": vin,
        "VIN_screen_uF": vin * screen,
        "C17_C18_bias_uF": 2 * post,
        "C17_C18_sensitivity_uF": 2 * post * screen,
        "C23_sensitivity_uF": post * screen,
        "C24_sensitivity_uF": post * screen,
        "C24_extra_20pct_loss_uF": 0.8 * post * screen,
        "C167_only_upper_mA": (wrong["combined_mA"] * 10 + 20) / 9.95,
        "old_C24_current_network_upper_mA": hold["cases"][condition]["R7_upper_mA"],
        "previous": {
            "precharge_mA": legacy["schedule"]["precharge"]["combined_mA"],
            "R7_upper_mA": old_case["R7_upper_mA"],
            "U46_mA": max(t["U46"]["mA"] for t in old_case["meshes"].values()),
            "stress": legacy["schedule"]["RT"]["220"]["stress"],
        },
        "scope": "25 C, 1 Vrms typical, factors 0.90, 0.85, 0.95. Verify VIN >=3 uF each, U5 local >=10 uF total, C23 >=4 uF and C24 >=3 uF at operating bias and temperature.",
    }


def manufacturing(old, new):
    from dataclasses import replace

    from check_a3_ntc_rt import commands
    from check_a3_reset_interfaces import Flash, art, drill_data, evidence, shape
    from check_a3_reset_startup import table
    from check_a3_reset_width import geometry

    assert old.read("Assembly/Excluded.csv") == new.read("Assembly/Excluded.csv")
    for name, key, expected in [
        ("BOM", "Reference", FILTERS | TIMERS),
        ("CPL", "Ref", INPUTS | TIMERS | MOVED),
    ]:
        a, b = (table(src.read(f"Assembly/P2-{name}.csv"), key) for src in (old, new))
        assert len(a) == 295 and a.keys() == b.keys()
        assert {r for r in b if a[r] != b[r]} == expected
        if name == "CPL":
            assert all(a[r]["Side"] == b[r]["Side"] for r in b)
            assert {r for r in b if any(a[r][k] != b[r][k] for k in ["PosX", "PosY", "Rot"])} == MOVED
    edge = "CAM/x61_accel-Edge_Cuts.gbr"
    assert commands(old.read(edge).replace(b"R4.10-P2 ", b"R4.10-P2B ")) == commands(new.read(edge))
    holes = [Counter((g.wkb, p) for g, p in drill_data(src)) for src in (old, new)]
    assert holes[0] == holes[1] and sum(holes[1].values()) == 652
    diff = {}
    openings = {}
    for side in ("F", "In1", "In2", "In3", "In4", "In5", "In6", "B"):
        before, after = (art(src, side + "_Cu") for src in (old, new))
        a, b = (Counter(evidence(objects)) for objects in (before, after))
        diff[side] = [sum((a - b).values()), sum((b - a).values())]
        assert diff[side] == {"F": [6, 6], "B": [34, 30]}.get(side, [0, 0]), (side, diff[side])
        if side not in ("F", "B"):
            continue
        group = INPUTS if side == "F" else MOVED

        def pin(o):
            return o.attrs.get(".P", ("",))[0] if isinstance(o.attrs, dict) else ""

        aa, bb = (Counter(evidence([o for o in seq if pin(o) not in group])) for seq in (before, after))
        if side == "F":
            assert aa == bb
        else:
            # Every changed B.Cu stroke must stay inside the local filter window.
            from shapely import box, from_wkb, union_all

            left, right = [
                union_all([from_wkb(k[1]) for k in c if k[0] == "region"]) for c in (aa - bb, bb - aa)
            ]
            delta = left.symmetric_difference(right)
            assert box(112, -110, 120, -104).covers(delta), delta.bounds
            for item in list(aa - bb) + list(bb - aa):
                if item[0] == "region":
                    continue
                assert len(item[1]) == 4
                x, y, x2, y2 = item[1]
                assert (
                    112 <= min(x, x2) <= max(x, x2) <= 120 and -110 <= min(y, y2) <= max(y, y2) <= -104
                ), (x, y, x2, y2)

        def bounds(o):
            return tuple(round(v, 6) for v in shape(replace(o, polarity_dark=True)).bounds)

        pads = Counter((pin(o), bounds(o)) for o in after if pin(o) in group)
        assert Counter(r for r, _ in pads.elements()) == {r: 2 for r in group}
        for r, rect in pads:
            openings.setdefault(r, []).append(rect)
            if r in FILTERS:
                x0, y0, x1, y1 = rect
                assert sorted((round(x1 - x0, 4), round(y1 - y0, 4))) == [0.8, 0.95]
        for layer in ("Mask", "Paste", "Silkscreen"):
            other = []
            for src in (old, new):
                rest = Counter()
                selected = Counter()
                for o in art(src, side + "_" + layer):
                    r = o.attrs.get(".C", ("",))[0] if isinstance(o.attrs, dict) else ""
                    if r not in group:
                        rest[(o.polarity_dark, geometry(o))] += 1
                    elif isinstance(o, Flash):
                        assert o.polarity_dark == (layer != "Silkscreen")
                        selected[r, bounds(o)] += 1
                    else:
                        assert layer == "Silkscreen" and o.polarity_dark
                if src is new:

                    def target(r, rect, layer=layer):
                        if layer != "Paste" or r not in {"C82", "C83", "C161"}:
                            return rect
                        x, y, a, b = rect
                        return tuple(
                            round(t, 6)
                            for t in (
                                0.95 * x + 0.05 * a,
                                0.95 * y + 0.05 * b,
                                0.95 * a + 0.05 * x,
                                0.95 * b + 0.05 * y,
                            )
                        )

                    want = Counter((r, target(r, rect)) for r, rect in pads.elements())
                    assert selected == want, (side, layer, list(selected - want)[:1])
                other.append(rest)
            assert other[0] == other[1], (side, layer)
    assert sorted(openings["C24"]) == [
        (114.065, -106.595, 114.865, -105.645),
        (115.615, -106.595, 116.415, -105.645),
    ]
    return {
        "removed_added": diff,
        "drills_unchanged": 652,
        "pad_bounds_mm": openings,
        "moved": sorted(MOVED),
        "changed_parts": sorted(FILTERS | TIMERS),
    }


def drawing(old, new):
    from check_a3_reset_interfaces import Flash, art, drill_data, shape
    from shapely import box, get_parts

    data = json.loads(new.read("Checks/P2-startup.json"))
    cap = data["capacitors"]
    plan = data["schedule"]
    previous = cap["previous"]
    y0, y1 = -108.57, -104.8
    x0, x1 = 112.45, 119.65
    clip = box(x0, y0, x1, y1)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1130" viewBox="0 0 1440 1130">',
        "<title>P2C · 기동 전류와 C24 변경 전후 · Gerber X2</title>",
        '<rect width="1440" height="1130" fill="#0c1c2a"/><g font-family="Segoe UI,Malgun Gothic,sans-serif">',
    ]

    def txt(x, y, t, size=22, color="#d4e4ef", weight=500):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" font-size="{size}">{t}</text>'
        )

    mint = "#65e1c0"
    amber = "#ffc870"
    txt(48, 56, "R4.10-P2C    /    입력 전류와 2.5 V 필터", 34, "#fff", 700)
    txt(
        48,
        99,
        "실제 B.Cu와 드릴을 기판 상면에서 내려다본 방향   ·   두 그림의 축척은 동일   ·   검은 원은 홀",
        21,
    )
    for i, src in enumerate((old, new)):
        dx = 48 + i * 696
        txt(
            dx,
            159,
            ("P2    /    C24   15 µF   0402", "P2C    /    C24   10 µF   0603")[i],
            26,
            (amber, mint)[i],
            650,
        )

        def xy(p, dx=dx):
            return f"{dx + 90 * (p[0] - x0):.2f},{187 + 90 * (y1 - p[1]):.2f}"

        def paint(g, color):
            if not g.intersects(clip):
                return
            for part in get_parts(g.intersection(clip).simplify(0.002)):
                if part.geom_type != "Polygon":
                    continue
                path = "".join(
                    "M" + " ".join(map(xy, ring.coords)) + "Z" for ring in (part.exterior, *part.interiors)
                )
                out.append(f'<path d="{path}" fill="{color}" fill-rule="evenodd"/>')

        paint(clip, "#05101a")
        # Place the X2 component lands above solid fills of the same net.
        objects = art(src, "B_Cu")
        for o in sorted(
            objects,
            key=lambda item: (isinstance(item, Flash), isinstance(item, Flash) and ".P" in item.attrs),
        ):
            n = o.attrs.get(".N", ("",))[0] if isinstance(o.attrs, dict) else ""
            pad = isinstance(o, Flash) and o.attrs.get(".P", ("",))[0] == "C24"
            paint(
                shape(o),
                amber
                if pad
                else {"GND": "#527998", "SERDES_2V5": "#2eae96", "TX_1V1": "#996eaa"}.get(n, "#314250"),
            )
        for g, _ in drill_data(src):
            paint(g, "#040c14")
        txt(dx, 566, "C24 양쪽 랜드", 19, amber)
        txt(dx + 167, 566, "SERDES_2V5", 19, mint)
        txt(dx + 330, 566, "GND", 19, "#8ebde5")
        txt(dx + 416, 566, "TX_1V1", 19, "#d3a7eb")
        out.append(f'<path d="M{dx + 546} 544 h90" stroke="white" stroke-width="3"/>')
        txt(dx + 564, 571, "1 mm", 17)
    txt(
        48,
        623,
        "C24의 두 비아는 그대로 두고, C161.1을 TX 비아 위로 이동했습니다. Type VII 대상은 총 186곳입니다.",
        21,
    )
    out.append('<path d="M48 657 H1392" stroke="#4d6474"/>')
    for x, label in [(48, "B1.12  ·  분리 기동 계산"), (716, "이전 P2"), (1056, "현재 P2C")]:
        txt(x, 701, label, 24, "#fff", 650)
    for y, label, a, b, unit, places in [
        (
            749,
            "U2 전후단 동시 충전 추정",
            previous["precharge_mA"],
            plan["precharge"]["combined_mA"],
            "mA",
            2,
        ),
        (
            793,
            "U46 충전 시 R7 오차 포함 상한",
            previous["R7_upper_mA"],
            data["power"]["cases"]["bench_max_controlled"]["R7_upper_mA"],
            "mA",
            2,
        ),
        (
            837,
            "160 KiB 전송 예시  ·  19.4 MHz",
            previous["stress"]["clocks"]["19.4"]["example_ms"],
            plan["RT"]["100"]["stress"]["clocks"]["19.4"]["example_ms"],
            "ms",
            3,
        ),
    ]:
        txt(48, y, label)
        txt(716, y, f"{a:.{places}f} {unit}")
        txt(1056, y, f"{b:.{places}f} {unit}", 24, mint, 650)
    txt(
        48,
        884,
        "전류는 JP1 최저 3.361575 V의 U46 조건과 별도 입력 돌입 조건입니다. 시간은 추가 지연과 주파수 −20%를 적용했습니다.",
        19,
    )
    out.append('<rect x="48" y="918" width="1344" height="120" rx="10" fill="#422a24"/>')
    txt(
        72,
        963,
        "C167만 560 pF로 바꾸지 마세요. C7 · C11 · C16도 각 10 µF로 함께 조립합니다.",
        25,
        amber,
        650,
    )
    txt(
        72,
        1007,
        f"기존 22 µF 세 개를 남겨 두면 R7 오차 포함 {cap['C167_only_upper_mA']:.2f} mA로 계산되어 지그 중단 기준 500 mA를 넘습니다.",
        21,
        "#ffdfbe",
    )
    txt(
        48,
        1087,
        "실측 전   /   비압축 712,082 B의 구성 시간은 169.833 ms입니다. 실제 전송량, 리플, 전류, PERST#와 DONE을 확인하세요.",
        20,
    )
    return ("".join(out) + "</g></svg>").encode("utf8")
