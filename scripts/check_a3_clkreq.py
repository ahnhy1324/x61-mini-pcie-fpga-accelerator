"""Prove the card-side J1.7 change against the previous manufactured-data review."""

import csv
import io
import subprocess
from zipfile import ZipFile

from check_card_core_monitor_connectivity import read_netlist

BASE = "033fe8000833c5e3604a3a326cf4f20cb6b2b2ee:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
PART = ("SSM3K15ACT", "x61:Toshiba_CST3_1.0x0.6", "SSM3K15ACT,L3F")


def replace_strap(nets):
    assert nets["/CLKREQ_N"] == {("J1", "7"), ("R3", "1")}
    nets["/CLKREQ_N"] = {("J1", "7"), ("Q1", "3")}
    nets["GND"].remove(("R3", "2"))
    nets["GND"].add(("Q1", "2"))
    nets["SLOT_3V3"].add(("Q1", "1"))


def changes(old, new):
    def table(z, key):
        name, field = ("BOM", "Reference") if key == "parts" else ("CPL", "Ref")
        rows = list(csv.DictReader(io.StringIO(z.read(f"Assembly/RAMP-{name}.csv").decode("utf-8-sig"))))
        index = {r[field]: r for r in rows}
        assert len(rows) == len(index) == 294
        return index

    before, after = table(old, "parts"), table(new, "parts")
    assert before.pop("R3")["MPN"] == "RC0402FR-070RL"
    q = after.pop("Q1")
    assert q["MPN"] == q["Quote MPN"] == PART[2] and not q["DNP"] and q["Manufacturer"] == "Toshiba"
    from check_a3_perst import reset_supply
    assert before.keys() == after.keys()
    assert {k for k in before if before[k] != after[k]} == {"R5", "U7"}
    assert after["R5"]["MPN"] == "RC0402FR-07560KL" and after["U7"]["MPN"] == "74AUP1G07GW,125"
    nets, parts = read_netlist(io.BytesIO(old.read("Checks/net.xml")))
    replace_strap(nets)
    reset_supply(nets)
    parts["U7"] = ("74AUP1G07GW", parts["U7"][1], "74AUP1G07GW,125")
    parts["R5"] = ("560k", parts["R5"][1], "RC0402FR-07560KL")
    assert parts.pop("R3")[0] == "0"
    parts["Q1"] = PART
    assert (nets, parts) == read_netlist(io.BytesIO(new.read("Checks/net.xml")))
    a, b = table(old, "pos"), table(new, "pos")
    a.pop("R3")
    location = b.pop("Q1")
    assert tuple(location[k] for k in ("PosX", "PosY", "Rot", "Side")) == (
        "105.275000", "-115.360000", "0.000000", "top"
    )
    assert a.keys() == b.keys()
    return {ref for ref in a if a[ref] != b[ref]}

def compare(z):
    import json
    from collections import Counter

    from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, shape
    from check_a3_ntc_r4_copper import copper_objects
    from check_a3_ntc_sense import net
    from gerbonara import GerberFile
    from shapely import Point, box

    def holes(data):
        return Counter((p, *(round(v, 5) for v in g.bounds), round(g.area, 6)) for g, p in data)

    drills = drill_data(z)
    top = copper_objects(z, "F")
    with ZipFile(io.BytesIO(subprocess.check_output(["git", "show", BASE]))) as old:
        assert changes(old, z) == {"R4", "R5", "U7"}
        old_drills = drill_data(old)
        old_top = copper_objects(old, "F")
    a, b = holes(old_drills), holes(drills)
    from check_a3_perst import bore_changes
    gone, added = bore_changes()
    assert a.total() == 657 and a - b == gone
    added[(True, 104.875, -116.065, 105.025, -115.915, 0.017668)] += 1
    assert b - a == added, b - a
    via = Point(104.95, -115.99)
    assert any(net(o) == "GND" and isinstance(o, Flash) and via.distance(Point(o.x, o.y)) < 1e-6 for o in top)
    step = json.loads(z.read("Checks/step-check.json"))["parts"]["Q1"]
    assert step["nearest"] == "C114" and step["gap_mm"] >= 0.44
    slots = {"1": (104.95, -115.17, 0.35, 0.22, "SLOT_3V3"),
             "2": (104.95, -115.55, 0.35, 0.22, "GND"),
             "3": (105.60, -115.36, 0.35, 0.60, "/CLKREQ_N")}
    for layer, path in (("Cu", "CAM/x61_accel-F_Cu.gbr"), ("Mask", "CAM/x61_accel-F_Mask.gbr"),
                        ("Paste", "CAM/x61_accel-F_Paste.gbr"),
                        ("Stencil", "Assembly/Stencil-Review/RAMP-F_Paste.gbr")):
        objects = top if layer == "Cu" else GerberFile.from_string(z.read(path).decode()).objects
        for pin, (x, y, w, h, n) in slots.items():
            hit, = [o for o in objects if isinstance(o, Flash) and abs(o.x - x) < 0.001 and abs(o.y - y) < 0.001]
            if layer == "Cu":
                assert net(hit) == n and hit.attrs[".P"][:2] == ("Q1", pin)
            pad = box(x - w/2, y - h/2, x + w/2, y + h/2)
            assert shape(hit).symmetric_difference(pad).area < 1e-7, (pin, layer, shape(hit).bounds)
            assert all(not g.intersects(pad) for g, _ in drills)
    track, = [o for o in top if net(o) == "/CLKREQ_N" and isinstance(o, Line)]
    assert track.x1 == track.x2 == 105.6 and sorted([track.y1, track.y2]) == [-119.6, -115.36]
    assert track.aperture.diameter == 0.15
    inner = copper_objects(z, "In5")
    gap = min(shape(o).distance(via) for o in inner if net(o) == "USB_AUX3V3") - 0.195
    assert gap >= 0.16, gap
    result = {"revision": "R4.10", "replaced": "R3", "Q1": PART[2], "pins": slots,
              "common_bom_cpl_unchanged": 290, "unchanged_holes": (a & b).total(), "new_GND_via_mm": [104.95, 115.99, 0.15],
              "min_GND_via_to_In5_USB_AUX3V3_mm": round(gap, 5), "Q1_STEP": step,
              "CST3_matching_Cu_Mask_Paste_Stencil": 3, "J1_7_straight_mm": 4.24,
              "measure_at_edge": {"IOL_mA": 4, "VOL_max_V": 0.4, "ILKG_abs_max_uA": 50,
                                  "COUT_max_pF": 30, "TPVCRL_max_us": 100, "REFCLK_setup_min_us": 100},
              "hardware_measured": False}
    return result, diagram([(old_top, old_drills), (top, drills)])


def diagram(views):
    from check_a3_ntc_cam_connectivity import Flash, Line, pieces, shape
    from check_a3_ntc_sense import net
    from shapely import box

    colors = {"/CLKREQ_N": "#ffbd4f", "GND": "#74cfee", "SLOT_3V3": "#7ddbb5"}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 604" style="font-family:Malgun Gothic,sans-serif">',
           '<rect width="1200" height="604" fill="#f4f8fb"/>']
    def label(x, y, txt, size=17, color="#153747", weight=500):
        out.append(f'<text x="{x}" y="{y}" font-weight="{weight}" font-size="{size}" fill="{color}">{txt}</text>')
    label(26, 41, "J1.7  /  CLKREQ#     ·     상면 거버와 드릴", 26, weight=700)
    for i,(n,c) in enumerate(colors.items()):
        x = 720 + i*148
        out.append(f'<rect x="{x}" y="24" width="17" height="17" rx="3" fill="{c}"/>')
        label(x+24,39,n.strip("/").replace("_N","#"),16)
    clip = box(103.20, -117.90, 106.85, -114.92)
    for i, (objects, holes) in enumerate(views):
        x = 26 + i*585
        label(x, 85, ["R4.8    R3  ·  0 Ω 고정 접지", "R4.10    Q1  ·  슬롯 전원으로 구동"][i], 21, weight=700)
        out.append(f'<rect x="{x}" y="103" width="561" height="422" rx="10" fill="#102c40"/>')
        def plot(g, color):
            for p in pieces(g.intersection(clip)):
                coords = " ".join(f"{x+35+(u-103.2)*134:.2f},{112+(-v-114.92)*134:.2f}" for u,v in p.exterior.coords)
                out.append(f'<polygon points="{coords}" fill="{color}"/>')
        for o in objects:
            if isinstance(o,(Line,Flash)):
                if isinstance(o,Flash) and not (102<o.x<108 and -120.2<o.y<-113.5):
                    continue
                plot(shape(o), colors.get(net(o), "#3a586b"))
        for g,_ in holes:
            plot(g, "#081725")
        for u,v,t in ([ (208,228,"1"), (345,228,"2") ] if not i else
                      [(264,151,"G"), (264,201,"S"), (351,176,"D")]):
            label(x+u,v,t,16,"#102c40",700)
        label(x+285,494,"J1.7",16,"#ffce71",700)
        label(x,560,["슬롯 전원이 꺼져도 R3을 통해 LOW 유지", "G → SLOT_3V3     S → GND     D → J1.7"][i],18,weight=700)
        label(x,586,["이전판 홀과 슬롯 657개", "접지 비아 1개 추가   ·   방전과 누설은 실측 필요"][i],16)
    out.append("</svg>")
    return "".join(out).encode("utf8")
