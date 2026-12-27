"""R4.10 timing trial on existing lands. Never change the released parts list in place."""

import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from check_a3_ntc_r4 import phase_current
from check_a3_ntc_rt import BASE, commands, rt_range
from check_card_core_monitor_connectivity import read_netlist

CT = "GRM1555C1H822GE01D"
RT = "GRM1555C1H101FA01D"
PARTS = {
    "C144": ("power_sense_analog", BASE, "220p C0G 1%", "2543940", RT, "100p C0G 1%", "3693919"),
    "C173": (
        "filters",
        "GRM1555C1H103JE01D",
        "10n 50V C0G 5%",
        "26265161",
        CT,
        "8.2n 50V C0G 2%",
        "16033819",
    ),
}


def csv_rows(raw, field):
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    result = {r[field]: r for r in rows if r[field] not in ("J1", "J2")}
    assert len(result) == 294 == sum(r[field] not in ("J1", "J2") for r in rows)
    return result


def fit(root, files, cli, changes=PARTS):
    from stage_a3_ntc_c24 import check, generate

    with TemporaryDirectory(dir=root) as temp:
        work = Path(temp) / "Hardware/Card"
        for key, raw in files.items():
            if not key.startswith("Hardware/Card/"):
                continue
            path = Path(temp) / key
            path.parent.mkdir(exist_ok=True, parents=True)
            for sheet, old, val, url, new, value, link in changes.values():
                if path.name not in (sheet + ".kicad_sch", "x61_accel.kicad_pcb"):
                    continue
                for x, y, count in ((old, new, 1 if old == "GRM155R60J156ME15D" else 2), (val, value, 1), (url, link, 1)):
                    assert raw.count(x.encode()) == count
                    raw = raw.replace(x.encode(), y.encode())
            path.write_bytes(raw)

        pcb = work / "x61_accel.kicad_pcb"
        check(pcb, cli)
        generate(pcb, cli)
        before, a = read_netlist(io.BytesIO(files["Checks/net.xml"]))
        after, b = read_netlist(work / "net.xml")
        assert before == after and len(after) == 434
        assert {("TP1", "1"), ("U1", "W3")} <= after["PROGRAM_N"]
        assert {("TP2", "1"), ("U1", "V3")} <= after["INIT_N"]
        assert {("TP3", "1"), ("U1", "Y3")} <= after["DONE"]
        assert {("R4", "2"), ("U1", "R1")} <= after["PERST_1V8_N"]
        assert after["CT_CORE_GROUP"] == {("C144", "1"), ("U43", "7")}
        assert after["/filters/AUX_CT"] == {("C173", "1"), ("U46", "9")}
        assert after["CT_VIN_MONITOR"] == {("C166","1"), ("C147","1"), ("U20","4")}
        assert after["SERDES_2V5"] == {
            ("C24","1"), ("C82","1"), ("C83","1"), ("FB2","2"), ("NT7","1"), ("U1","V10"), ("U1","V11")
        }
        assert a.keys() == b.keys() and {r for r in a if a[r] != b[r]} == changes.keys()
        bom = csv_rows(files["Assembly/RAMP-BOM.csv"], "Reference")
        positions = csv_rows(files["Assembly/RAMP-CPL.csv"], "Ref")
        exchange = io.StringIO()
        writer = csv.writer(exchange, lineterminator="\n")
        writer.writerow(
            ["Use", "Ref", "Side", "CAD_X_mm", "CAD_Y_mm", "Package", "Remove", "Fit", "Value", "Source"]
        )
        for ref, (_, old, val, _, new, value, code) in changes.items():
            pos = positions[ref]
            assert a[ref] == (val, a[ref][1], old) and old == bom[ref]["MPN"]
            assert pos["Val"] == val and b[ref] == (value, a[ref][1], new)
            assert (ref, "2") in after["GND"] and "0402" in pos["Package"]
            pos["Val"] = value
            writer.writerow(
                [
                    "Bench trial only",
                    ref,
                    pos["Side"],
                    round(float(pos["PosX"]), 3),
                    round(-float(pos["PosY"]), 3),
                    pos["Package"],
                    old,
                    new,
                    value,
                    f"https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/{code}.pdf"
                    if ref == "C24" else f"https://www.digikey.com/en/products/detail/murata-electronics/{new}/{code}",
                ]
            )
        assert positions == csv_rows((work / "positions.csv").read_bytes(), "Ref")
        cam = sorted(k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl")))
        assert len(cam) == 17
        for key in cam:
            assert commands(files[key]) == commands((work / key).read_bytes()), key
        return {
            "erc": 0,
            "drc": 0,
            "parity": 0,
            "unconnected": 0,
            "nets": len(after),
            "positions": len(positions),
            "matching_CAM": cam,
            "changes": {r: positions[r] for r in changes},
        }, exchange.getvalue().encode()


def timing(power, budget, precharge):
    base = next(x for x in precharge["trials"] if x["selected"])
    assert base["pF"] == 820 and base["stacked_mA"] < 500
    ct = power["B1_12"]["C173_trials"][CT]
    assert ct["C173_nF"] == 8.2 and ct["tolerance"] == 0.02
    rt_min, rt_max = rt_range(100)
    rt_saving = rt_range(220)[1] - rt_max
    ct_saving = (
        power["timing"]["completion"]["delay_x2"]["end_example_ms"]
        - ct["completion"]["delay_x2"]["end_example_ms"]
    )
    earlier = rt_saving + ct_saving
    rows = []
    for r in budget["rows"]:
        original = r["finish_ms"]["delay_x2"] + base["extra_slow_ms"]
        finish = original - earlier
        start = finish - r["payload_ms"]
        rows.append(
            {
                "MHz": r["MHz"],
                "baseline_ms": original,
                "trial_ms": finish,
                "margin_ms": 100 - finish,
                "TP1_ms": start - budget["extra_ms"] - 33,
                "rig_margin_ms": budget["aligned_min_ms"] - finish,
                "max_Mbit_100": max(0, 100 - start) * r["slow_MHz"] * 4 / 1000,
                "setup_ns": {str(p): r[f"read{p}_ns"] for p in (40, 50, 100)},
            }
        )
    fastest = next(r for r in rows if r["MHz"] == 62)
    # Continuous bounds illustrate whether re-routing alone can close the assumed window.
    # The device has discrete frequency settings. These are not settings to program.
    fixed = fastest["TP1_ms"] + 33 + budget["extra_ms"]
    required = budget["payload_Mbit"] * 1000 / (4 * 0.8 * (100 - fixed))
    read = 11 + budget["board_ns"]
    clock = {
        "minimum_MHz": required,
        "max_40_MHz": 400 / (1.2 * read),
        "max_50_MHz": 500 / (1.2 * read),
        "zero_trace_max_40_MHz": 400 / (1.2 * 11),
        "flash_max_at_62_40_ns": 400 / (1.2 * 62) - budget["board_ns"] - 5,
        "required_window_at_62_percent": 100 * read * (1.2 * 62) / 1000,
    }
    assert clock["zero_trace_max_40_MHz"] < clock["max_50_MHz"] < 62 < required
    assert math.isclose(fastest["baseline_ms"], base["slow_finish_ms"])
    assert all(r["margin_ms"] < 0 for r in rows)
    return {
        "clock": clock,
        "rt_ms": [rt_min, rt_max],
        "rt_saving_ms": rt_saving,
        "ct_saving_ms": ct_saving,
        "added_10pF_250us_ms": 0.25 + 24 * 10 / 1500,
        "rows": rows,
        "precharge_mA": base["stacked_mA"],
        "scope": "Full 33 ms serial allowance, slow U2, U46 delay and slew doubled, 56 separate EBR writes, uncompressed quad subtotals. 10 pF plus 250 us is a sensitivity, not a guaranteed additive delay. No endpoint startup time, setup/hold or flash qualification.",
    }


def evaluate(root, files, power, rig, precharge, budget, cli):
    from check_a3_ntc_r4_capture import TRIAL_JP1_V, TRIAL_RISE_US, TRIAL_RT_US

    low, high = TRIAL_JP1_V
    assert 3.3165 < low < high < 3.3835
    assert math.isclose(low, 3.37 * 0.9975) and math.isclose(high, 3.37 * 1.0025)
    report = phase_current(files, rig, power, ct=CT, jp1={"low": low, "high": high})
    readings = report["cases"]
    assert all(q["U46"]["total_mA"] > 500 for q in readings["B1.12"]["meshes"].values())
    for key in ("low", "high"):
        assert all(
            r["total_mA"] < 500 and r["release_mV"] > 0
            for q in readings[key]["meshes"].values()
            for r in q.values()
        )
    minimum = math.ceil(max(q["U46"]["rise_10_90_min_us"] for q in readings["low"]["meshes"].values()))
    assert minimum == TRIAL_RISE_US < report["rise_ms"]["U46"] * 1000
    times = timing(power, budget, precharge)
    assert TRIAL_RT_US == math.floor(times["rt_ms"][0] * 1000)
    checked, swap = fit(root, files, cli)
    return {
        "scope": "Bench trial only. B1.12 full JP1 tolerance fails. No X61 current rating assumed.",
        "timing": times,
        "phases": report,
        "trial_TP10_min_us": minimum,
        "cad": checked,
    }, swap


def locator(files, four=False):
    """Draw real mask apertures, with opposite x directions for the two faces."""
    from check_a3_bare_board_test import MM, Flash, aperture_shape, read_gerber
    from shapely.geometry import box

    cpl = csv_rows(files["Assembly/RAMP-CPL.csv"], "Ref")
    report = {}
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 526" width="1080" height="526" font-family="Malgun Gothic,Noto Sans KR,sans-serif">',
        '<rect width="1080" height="526" rx="14" fill="#eef4f6"/>',
        '<g fill="#132d41"><text x="24" y="36" font-size="22" font-weight="700">R4.10 기동 시험   /   교체할 두 부품의 위치</text>',
        '<text x="24" y="63" font-size="16">USB-C가 위쪽입니다. 금색은 교체할 패드, 청록색은 주변 마스크 개구입니다. 좌표는 CAD 상면 기준입니다.</text></g>',
    ]
    tiles = [
        (
            "C144",
            "B",
            "CT_CORE_GROUP",
            "하면   C144    220 pF  →  100 pF",
            24,
            122,
            {"U43": -1.83, "U45": -1.30, "R174": 0.65, "R61": 1.06, "R173": 1.06},
        ),
        (
            "C173",
            "F",
            "/filters/AUX_CT",
            "상면   C173    10 nF  →  8.2 nF",
            552,
            122,
            {"U46": -1.12, "C18": -1.58, "C17": -1.58, "C15": -1.03, "R34": 0.85},
        ),
    ]
    if four:
        svg[0] = svg[0].replace("526", "963")
        svg[1] = svg[1].replace("526", "963")
        svg[2] = svg[2].replace("두 부품의 위치", "네 부품의 위치 · B1.12 전용")
        tiles += [
            ("C147", "B", "CT_VIN_MONITOR", "하면   C147    1 nF  →  820 pF", 24, 103.4,
             {"U20": -.12, "C143": -.60, "C146": -.44}),
            ("C24", "B", "SERDES_2V5", "하면   C24    15 µF  →  10 µF", 552, 111.1,
             {"C72": -1.06, "C78": -1., "C69": -.64, "C82": -.05, "FB5": -.14}),
        ]
    for ref, face, net, title, x, left, neighbors in tiles:
        if four:
            title = title.replace("8.2 nF", "6.8 nF")
        if four:
            svg.append('<g transform="translate(0 437)">' if ref in ("C147","C24") else "<g>")
        side = "bottom" if face == "B" else "top"
        cx = float(cpl[ref]["PosX"])
        cy = -float(cpl[ref]["PosY"])
        top = cy - 3.80
        region = box(left, -top - 5.85, left + 8, -top)

        def pt(a, b, x=x, left=left, face=face, top=top):
            return x + 16 + (a - left if face == "F" else left + 8 - a) * 59, 123 + (b - top) * 59

        svg.extend(
            [
                f'<text x="{x}" y="102" font-size="21" font-weight="700" fill="#155458">{title}</text>',
                f'<rect x="{x}" y="123" width="504" height="345" rx="7" fill="#142c40"/>',
                f'<rect x="{x + 16}" y="123" width="472" height="345" fill="#155458"/>',
            ]
        )
        layers, pins, nearby = {}, {}, []
        for suffix in ("Cu", "Paste", "Mask"):
            shapes = []
            for raw in read_gerber(files, face + "_" + suffix):
                if not isinstance(raw, Flash) or not raw.polarity_dark:
                    continue
                name = raw.attrs.get(".P" if suffix == "Cu" else ".C", ("",))[0]
                if name != ref and suffix != "Mask":
                    continue
                item = raw.converted(MM)
                if not left - 3 <= item.x <= left + 11 or not top - 3 <= -item.y <= top + 9:
                    continue
                pad = aperture_shape(item)
                if name == ref:
                    shapes.append(pad)
                    if suffix == "Cu":
                        pins[item.attrs[".P"][1]] = (item.x, -item.y, item.attrs[".N"][0])
                if suffix != "Mask" or not pad.intersects(region):
                    continue
                if name != ref:
                    nearby.append((name, pad))
                poly = region.intersection(pad)
                if not poly.area:
                    continue
                coords = " ".join(f"{a:.2f},{b:.2f}" for a, b in (pt(i, -j) for i, j in poly.exterior.coords))
                color = "#ffcc58" if name == ref else "#90bfbb"
                if ref == "C147" and name == "C166":
                    color = "#fa9477"
                svg.append(f'<polygon points="{coords}" fill="{color}"/>')
            assert len(shapes) == 2
            layers[suffix] = shapes
        for pad in layers["Cu"]:
            assert all(
                min(pad.symmetric_difference(q).area for q in layers[k]) < 1e-7 for k in ("Paste", "Mask")
            )
        assert pins["1"][2] == net and pins["2"][2] == "GND"
        assert pins["1"][0] > pins["2"][0] if face == "F" else pins["1"][0] < pins["2"][0]
        assert math.isclose(sum(p[0] for p in pins.values()) / 2, cx, abs_tol=1e-5)
        assert all(abs(p[1] - cy) < 1e-5 for p in pins.values())
        gap, which = min((p.distance(q), name) for p in layers["Mask"] for name, q in nearby)
        assert gap > 0 and which
        report[ref] = {"side": side, "pads": pins, "nearest_mask": which, "gap_mm": round(gap, 5)}
        for name, offset in {**neighbors, ref: -0.46 if ref == "C147" else -0.59}.items():
            pos = cpl[name]
            assert pos["Side"] == side
            a, b = pt(float(pos["PosX"]), -float(pos["PosY"]) + offset)
            if name == "C82":
                a -= 65
            color = "#ffcc58" if name == ref else "#f4ffff"
            svg.append(
                f'<text x="{a:.1f}" y="{b:.1f}" font-size="17" text-anchor="middle" fill="{color}" stroke="#155458" stroke-width="4" paint-order="stroke" font-weight="700">{name}</text>'
            )
        svg.append(
            f'<text x="{x}" y="500" fill="#132d41" font-size="16">X {cx:.3f}   Y {cy:.3f} mm     /     최근접 개구 {which}까지 {gap:.3f} mm</text>'
        )
        if ref == "C147":
            assert which == "C166" and "C166" not in cpl
            svg.append('<text x="111" y="387" text-anchor="middle" font-size="16" fill="#ffb69d" stroke="#155458" stroke-width="4" paint-order="stroke" font-weight="bold">C166 미실장 →</text>')
        if four:
            svg.append("</g>")
    return report, ("\n".join(svg) + "\n</svg>\n").encode()
