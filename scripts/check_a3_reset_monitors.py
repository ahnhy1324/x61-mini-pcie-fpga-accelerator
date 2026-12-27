"""Read both sides of the P2 monitor edit from X2 and Excellon, in mm."""

import io
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

from audit_card_environment import group_name
from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from shapely import LineString, Point, Polygon, box, union_all

LAYERS = {"F": ("In1", 0.0994), "B": ("In6", 0.0994), "In4": ("In6", None), "In5": ("In6", 0.1)}
EXPECTED = {
    ("F", "AUX_GATE"),
    *(("B", n) for n in ("GND", "SERDES_2V5", "CORE_1V1", "IO_1V8", "TX_1V1")),
    ("F", "USB_CC_HIGH_N"),
    ("F", "USB_VBUS_5V"),
    ("F", "KELVIN_SERDES_1V1"),
    ("F", "KELVIN_SERDES_2V5"),
    ("In4", "KELVIN_SERDES_2V5"),
    ("In1", "THERM_WARM"),
    ("In1", "THERM_COOL"),
    ("In1", "SENSE_SERDES_1V1"),
    ("In1", "GND"),
    ("In6", "INPUT_OK"),
    ("In6", "GND"),
}


def read(files):
    holes = union_all([h for h, _ in drill_data(files)])
    lines = defaultdict(list)
    rails = defaultdict(list)
    shapes = defaultdict(list)
    vias = defaultdict(list)
    widths = defaultdict(set)
    pads = Counter()
    for layer in ("F", "In1", "In2", "In3", "In4", "In5", "In6", "B"):
        for o in copper_objects(files, layer):
            name = net(o).rsplit("/", 1)[-1]
            if isinstance(o, Line) and name:
                lines[layer, name].append(LineString([(o.x1, o.y1), (o.x2, o.y2)]))
                widths[layer, name].add(o.aperture.diameter)
            if isinstance(o, Flash) and dict(o.aperture.attrs or ()).get(".AperFunction") == ("ViaPad",):
                pads[(layer, name, o.x, o.y, o.aperture.diameter)] += 1
                if layer == "F":
                    vias[name].append(Point(o.x, o.y).buffer(0.55))
            if layer in ("In1", "In6"):
                if name == "GND":
                    rails[layer].append(shape(o))
                elif isinstance(o, Line):
                    shapes[layer].append(shape(o))
    planes = {l: union_all(objects).difference(holes) for l, objects in rails.items()}
    for g in planes.values():
        assert g.geom_type == "Polygon"
    gaps = {}
    result = {}
    for (layer, name), tracks in sorted(lines.items()):
        if layer not in LAYERS or not group_name(name):
            continue
        ref, spacing = LAYERS[layer]
        g = planes[ref]
        raw = union_all(tracks)
        launch = union_all(vias[name])
        if group_name(name) in ("PCIe_data", "REFCLK"):
            launch = launch.union(box(99, -122, 131, -118.05))
        missing = raw.difference(g)
        gap = missing.difference(launch)
        area = raw.buffer(max(widths[layer, name]) / 2 + 3 * (spacing or 0)).difference(launch)
        gaps[layer, name] = gap
        result[layer, name] = {
            "raw_mm": round(missing.length, 7),
            "outside_mm": round(gap.length, 7),
            "coverage": round(1 - area.difference(g).area / area.area, 7) if area.area else None,
        }
    return {
        "planes": planes,
        "gaps": gaps,
        "lines": lines,
        "shapes": shapes,
        "pads": pads,
        "widths": widths,
        "result": result,
        "holes": holes,
    }


def compare(a, b):
    assert a["pads"] == b["pads"] and sum(a["pads"].values()) == 646 * 8 and a["holes"].equals(b["holes"])
    assert a["lines"].keys() ^ b["lines"].keys() == {("In6", "GND"), ("B", "TX_1V1")}
    assert {**a["widths"], ("In6", "GND"): {0.15}} == {**b["widths"], ("B", "TX_1V1"): {0.15}}
    edits = []
    for k in sorted(a["lines"].keys() | b["lines"].keys()):
        left, right = a["lines"][k], b["lines"][k]
        if Counter(t.wkb for t in left) == Counter(t.wkb for t in right):
            continue

        def length(parts):
            return round(sum(t.length for t in parts), 6)

        edits.append(
            {
                "layer": k[0],
                "net": k[1],
                "traces": [len(left), len(right)],
                "mm": [length(left), length(right)],
            }
        )
    assert {(r["layer"], r["net"]) for r in edits} == EXPECTED, edits
    prior, current = a["result"], b["result"]
    assert len(prior) == 61 and prior.keys() == current.keys()
    rows = []
    for layer, name in sorted(prior):
        old, new = prior[layer, name], current[layer, name]
        assert new["outside_mm"] <= old["outside_mm"] and new["raw_mm"] <= old["raw_mm"], (name, old, new)
        if (layer, name) == ("B", "HOST_RX_P"):
            # The entire run lies inside the Mini Card launch. No denominator.
            assert old == new and new["coverage"] is None and new["raw_mm"] == 0.599999
        else:
            assert new["coverage"] >= old["coverage"], (name, old, new)
        rows.append(
            {
                "layer": layer,
                "net": name,
                "reference": LAYERS[layer][0],
                "dielectric_mm": LAYERS[layer][1],
                "before": old,
                "after": new,
            }
        )
    assert len([r for r in rows if r["after"]["outside_mm"]]) == 4
    return {
        "changes": edits,
        "windows": rows,
        "method": "Gerber X2 GND copper minus PTH and NPTH. Outside excludes only own via radius 0.55 mm and PCIe/REFCLK edge y >= 118.05 mm. Coverage uses width plus 3x dielectric each side on adjacent layers. In4 to In6 uses width alone across In5. Geometric comparison only.",
    }


def drawing(a, b):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1872" viewBox="0 0 1440 1872">',
        "<title>P2 · 감시선과 접지 동박 · Gerber X2 및 드릴</title>",
        '<rect width="1440" height="1872" fill="#0b1c2b"/>',
        '<g font-family="Segoe UI,Malgun Gothic,sans-serif">',
    ]

    def label(x, y, s, sz=20, color="#cddfea", bold=500):
        out.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{bold}" fill="{color}">{s}</text>')

    label(40, 53, "R4.10-P2C    /    감시선과 접지 동박", 32, "white", 700)
    label(
        40,
        95,
        "X2 거버와 드릴에서 복원한 같은 위치입니다. 붉은 구간은 진입부를 제외한 감시선 중심선의 접지 공백입니다.",
        21,
    )
    for i, (c, s) in enumerate(
        [
            ("#437b81", "접지 동박"),
            ("#71c9ff", "접지층의 다른 신호"),
            ("#fff2b0", "감시선"),
            ("#ff5a55", "접지 공백"),
            ("#425269", "드릴"),
        ]
    ):
        x = [40, 260, 610, 805, 1035][i]
        out.append(f'<rect x="{x}" y="123" width="32" height="13" rx="4" fill="{c}"/>')
        label(x + 46, 136, s, 19)
    label(40, 192, "수정 전", 24, "#f1c986", 700)
    label(734, 192, "수정 후", 24, "#73e2c2", 700)

    def panel(x, y, data, layer, u, v, w, names):
        ref = LAYERS[layer][0]
        scale = 666 / w
        h = 228
        region = box(u, -v - h / scale, u + w, -v)

        def pt(a, b):
            return f"{x + (a - u) * scale:.2f},{y + (-b - v) * scale:.2f}"

        def gparts(g):
            if g.is_empty:
                return
            if isinstance(g, Polygon):
                yield g
            elif hasattr(g, "geoms"):
                for child in g.geoms:
                    yield from gparts(child)

        def fill(g, color):
            for p in gparts(g.intersection(region).simplify(0.0008)):
                path = "".join(
                    "M" + " ".join(pt(a, b) for a, b in r.coords) + "Z" for r in [p.exterior, *p.interiors]
                )
                out.append(f'<path fill-rule="evenodd" fill="{color}" d="{path}"/>')

        out.append(f'<rect x="{x}" y="{y}" width="666" height="{h}" fill="#122d42"/>')
        fill(data["planes"][ref], "#437b81")
        fill(union_all(data["shapes"][ref]), "#71c9ff")
        fill(data["holes"], "#425269")
        for name in names:
            k = layer, name
            for t in data["lines"][k]:
                fill(t.buffer(0.047), "#fff2b0")
            gap = data["gaps"][k]
            if not gap.is_empty:
                fill(gap.buffer(0.078), "#ff5a55")
        out.append(
            f'<rect x="{x + 12}" y="{y + 192}" width="{scale + 60}" height="30" rx="5" fill="#0b1c2b" opacity=".88"/>'
        )
        out.append(f'<path d="M{x + 20},{y + 207}h{scale}" stroke="white" stroke-width="3"/>')
        label(x + scale + 27, y + 213, "1 mm", 15, "white")

    def delta(name, layer="F"):
        def gap(data):
            value = data["result"][layer, "KELVIN_" + name]["outside_mm"]
            return f"{value:.3f}" if value else "0"

        return f"{gap(a)} → {gap(b)} mm"

    for i, (title, note, layer, u, v, w, names) in enumerate(
        [
            (
                "01     RX · TX  1.1 V    /    F.Cu · In1",
                f"RX    {delta('RX_1V1')}       TX    {delta('TX_1V1')}",
                "F",
                112.26,
                101.08,
                13.95,
                ["RX_1V1", "TX_1V1"],
            ),
            (
                "02     AUX  2.5 V · IO  1.8 V    /    F.Cu · In1",
                f"AUX    {delta('AUX_2V5')}       IO    {delta('IO_1V8')}",
                "F",
                109.6,
                99.54,
                11.4,
                ["AUX_2V5", "IO_1V8"],
            ),
            (
                "03     SerDes  1.1 V    /    F.Cu · In1",
                f"SerDes  1.1 V    {delta('SERDES_1V1')}",
                "F",
                102.4,
                98.6,
                15.45,
                ["SERDES_1V1"],
            ),
            (
                "04     SerDes  2.5 V    /    F.Cu · In1",
                f"SerDes  2.5 V    {delta('SERDES_2V5')}",
                "F",
                109.45,
                104.95,
                12.15,
                ["SERDES_2V5"],
            ),
            (
                "05     SerDes  2.5 V    /    In4 · In6 투영",
                f"비인접층 비교    {delta('SERDES_2V5', 'In4')}    ·    사이에 In5가 있습니다.",
                "In4",
                100.13,
                102.0,
                16.1,
                ["SERDES_2V5"],
            ),
        ]
    ):
        y = 244 + i * 312
        label(40, y, title, 21, "#ffffff", 600)
        label(734, y, note, 20)
        for j, data in enumerate((a, b)):
            panel(40 + j * 694, y + 15, data, layer, u, v, w, ["KELVIN_" + n for n in names])
    label(
        40,
        1805,
        "각 길이는 해당 층에서 같은 넷의 공백을 합한 값입니다. 그림은 주요 부분만 확대한 것으로, 노란색과 빨간색의 굵기는 식별을 위해 강조했습니다.",
        19,
    )
    label(
        40,
        1842,
        "자기 넷 비아 중심 반경 0.55 mm를 제외했습니다. 접지 공백이 0 mm여도 임피던스, 노이즈 면역, 리턴 전류 경로 검증은 별도입니다.",
        19,
    )
    return ("\n".join(out) + "</g></svg>\n").encode()


def monitor_files(current, report):
    from build_a3_reset import ART

    previous = io.BytesIO(
        subprocess.check_output(["git", "show", "fd9b5ec:" + Path(str(ART) + ".zip").as_posix()])
    )
    from check_a3_reset_filter import reference

    with ZipFile(previous) as old, ZipFile(current) as now, reference() as prior:
        for path in [
            "Assembly/P2-BOM.csv",
            "Assembly/P2-CPL.csv",
            "Assembly/Excluded.csv",
            *[n for n in old.namelist() if n.endswith(".kicad_sch")],
        ]:
            assert old.read(path) == prior.read(path), path
        a, b = read(old), read(now)
        data = compare(a, b)
    native = {(r["net"], r["layer"]): r["mm"] for r in report["references"]["remaining_gaps"]}
    cam = {
        (r["net"], r["layer"] + ".Cu"): r["after"]["outside_mm"]
        for r in data["windows"]
        if r["after"]["outside_mm"]
    }
    assert native == cam
    return {
        "Drawings/P2-monitors.svg": drawing(a, b),
        "Checks/P2-monitors.json": (json.dumps(data, indent=1, allow_nan=False) + "\n").encode(),
    }
