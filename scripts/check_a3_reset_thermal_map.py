"""Locate the P2C or P2D NTC, its threshold resistor and all five inhibit probes on the as-plotted card."""

import io
import json

from check_a3_ntc_cam_connectivity import Flash, shape
from check_a3_ntc_sense import net
from check_a3_reset_interfaces import art, mask
from check_a3_reset_startup import table
from check_card_core_monitor_connectivity import read_netlist
from shapely import box, get_parts, union_all

# R177.1 and R178.1 are measured. R172.2 and R178.2 are for passive injection only.
PROBES = {
    "R177": ("THERM_WARM", "U45", "7"),
    "R178": ("THERM_COOL", "U45", "1"),
    "TP7": ("VIN_PROTECTED", "U45", "8"),
    "TP9": ("IO_1V8", "C8", "1"),
    "TP35": ("INPUT_OK", "U4", "1"),
    "TP11": ("GND", "U45", "4"),
}
BACK = {"TH1": ("THERM_NTC", "GND"), "R173": ("VIN_PROTECTED", "THERM_HOT_REF")}


def exercise(z, fixture_archive=None):
    """A dry contact across the NTC through a permanent series resistor. No driven tip."""
    import math
    from zipfile import ZipFile

    from package_b1_p2c import BENCH

    nets, parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
    with ZipFile(fixture_archive or BENCH.with_name("B1.13-MINI-POR.zip")) as fixture:
        host, devices = read_netlist(io.BytesIO(fixture.read("Verification/net.xml")))
    for name, pins in {
        "THERM_NTC": "R172.2 R167.2 TH1.1 C170.1 U45.3 U45.6",
        "THERM_COOL": "R172.1 R178.1 U45.1 U44.3",
        "THERM_WARM": "R177.1 U45.7 U44.1",
        "GND": "R178.2 TH1.2",
        "CT_THERMAL_OK": "C171.1 U44.5",
        "INPUT_OK": "U44.4 TP35.1 U4.1",
        "PERST_N": "J1.22 R5.1",
    }.items():
        assert all(tuple(p.split(".")) in nets[name] for p in pins.split())
    assert {"R167": "180k", "R172": "464k", "R173": "57.6k", "R174": "10k", "C171": "330p"} == {
        ref: parts[ref][0].split()[0] for ref in ("R167", "R172", "R173", "R174", "C171")
    }
    assert parts["U44"][2] == "TPS3897ADRYR" and parts["U45"][2] == "TLV1812DSGR"
    assert devices["U3"][2] == "SN74LVC1G11DBVR"
    for suffix, pins in {
        "M_PI_PERST_N": "U3.1 R18.1 JH1.16",
        "M_PWR_EN": "U3.6 R1.1 TP1.1",
        "M_PERST_N": "U3.4 R19.1 TP2.1 JM1.22",
        "M_3V3_IN": "R7.1 TP8.1 JP1.2",
        "M_3V3": "R7.2 TP9.1 JM1.2",
    }.items():
        (nodes,) = [v for k, v in host.items() if k.split("/")[-1] == suffix]
        assert all(tuple(p.split(".")) in nodes for p in pins.split()), suffix
    assert {(r, "2") for r in ("R18", "R1", "R19")} <= host["GND"]
    assert {r: devices[r][0].split()[0] for r in ("R18", "R1", "R19")} == {
        "R18": "10k",
        "R1": "100k",
        "R19": "10k",
    }
    # Bound both error directions. Shortest hot feedback and smallest bias R
    # maximize the applied current. Ignore the remaining NTC path during closure.
    cases = {}
    for fit, ohms in (("57k6", 57600), ("71k5", 71500)):
        results = []
        for vin in (2.667, 3.597):

            def ref(top, bot, leak, vin=vin):
                return (vin / top + leak) / (1 / top + 1 / bot)

            threshold_lo = ref(ohms * 1.0035, 9965, -1.2e-9) - 0.006
            threshold_hi = ref(ohms * 0.9965, 10035, 1.2e-9) + 0.006
            bias = vin / 179370 + vin / 456112 + 12.4e-9
            ntc_min = 99000 * math.exp(4354.11 * (1 / 303.15 - 1 / 298.15))
            recovery = (vin / 180630 - 12.4e-9) / (1 / 179370 + 1 / 456112 + 1 / ntc_min)
            # Include +/-5 mV fixture ground offset for the closed branch.
            results.append(
                {
                    "vin_V": vin,
                    "max_bias_uA": bias * 1e6,
                    "force_margin_mV": 1000 * (threshold_lo - bias * 10100 - 0.005),
                    "rearm_margin_mV": 1000 * (recovery - threshold_hi),
                }
            )
        assert min(min(r["force_margin_mV"], r["rearm_margin_mV"]) for r in results) > 100
        cases[fit] = results
    return {
        "host": "B1.14-M without FFC" if fixture_archive else "B1.13 without FFC",
        "pin_a": "R172.2",
        "pin_b": "R178.2",
        "shunt_max_ohm": 10100,
        "leakage_nA": 10,
        "ground_offset_mV": 5,
        "max_sensor_C": 30,
        "cases": cases,
    }


def locate(z, *, monitor=None):
    nets, parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
    cpl = table(z.read("Assembly/P2D-CPL.csv" if monitor else "Assembly/P2-CPL.csv"), "Ref")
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
    shunt = exercise(z, monitor)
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
            if ref not in (set(PROBES) | {"R172"} if layer == "F" else BACK):
                continue
            n = net(o)
            if layer == "F":
                if pin == "2" and ref in ("R172", "R178"):
                    assert n == ("THERM_NTC" if ref == "R172" else "GND")
                elif pin == "1" and ref in PROBES:
                    target, ic, terminal = PROBES[ref]
                    assert n == target and (ic, terminal) in nets[n]
                else:
                    continue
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
                if pin == "2":
                    shunt[ref + ".2"] = {
                        "net": n,
                        "pad_mm": [o.x, -o.y],
                        "open_beyond_case_mm2": round(exposed.area, 5),
                    }
                    continue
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
    assert shunt["R172.2"]["pad_mm"] == [126.66, 97.88] and shunt["R178.2"]["pad_mm"] == [129, 98.52]
    assert shunt["R172.2"]["pad_mm"][1] < -float(cpl["R172"]["PosY"])
    assert shunt["R178.2"]["pad_mm"][1] > -float(cpl["R178"]["PosY"])
    return {
        "revision": "R4.10-P2D" if monitor else "R4.10-P2C",
        "measured": False,
        "sites": points,
        "trip_fixture": shunt,
        "scope": "Top probes at pin 1, bottom parts at centroid. Absolute KiCad mm. Nominal mask opening on copper outside XY STEP bounds only. Does not account for solder, probe body or tolerances.",
    }, draw(layout, points, fitted, monitor=monitor)


def draw(layout, points, fitted, *, monitor=None):
    revision = "R4.10-P2D" if monitor else "R4.10-P2C"
    host = "B1.14-M" if monitor else "B1.13"
    mint, amber, cyan = "#68e4bf", "#ffbd62", "#83ccff"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1210" viewBox="0 0 1440 1210">',
        f"<title>{revision} · 열 보호 시험 위치</title>",
        '<rect width="1440" height="1210" fill="#0c1c2a"/><g font-family="Segoe UI, Malgun Gothic, sans-serif">',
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
        for (r, pin), g in lands.items():
            paint(g, "#ff9b9b" if layer == "F" and pin == "2" else palette[r])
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
                txt(x - 34, y + (-56 if r == "R178" else -67), r, 25, "white", 700)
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

        if layer == "F" and scale > 30:
            for r in ("R172", "R178"):
                x, y = xy(lands[r, "2"].centroid.x, lands[r, "2"].centroid.y)
                txt(x - 7, y + (-8 if r == "R172" else 23), "2", 21, "#091622", 700)
                if r == "R172":
                    txt(x - 34, y + 105, r, 25, "white", 700)

    palette = dict.fromkeys(PROBES, cyan)
    palette.update(R177=amber, R178=mint, TH1=mint, R173=amber)
    txt(44, 58, f"{revision}    /    열 보호 측정점과 R173", 34, "white", 700)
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
    out.append('<path d="M44 1052H1375" stroke="#4c6578" stroke-width="2"/>')
    txt(
        44,
        1104,
        f"고온 신호 모의   /   {host} 단독 · 호스트 분리 · 전원을 끄고 시험선 연결",
        25,
        "#ff9b9b",
        650,
    )
    txt(
        44,
        1158,
        "R172.2   위  (126.66, 97.88)      ──      10 kΩ + 무전압 접점      ──      R178.2   아래  (129.00, 98.52)",
        23,
    )
    return ("".join(out) + "</g></svg>").encode("utf8")
