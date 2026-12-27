"""Check R4.10 from the KiCad netlist and the emitted fabrication and assembly files."""


def reset_supply(nets):
    for pin in (("U7", "5"), ("C5", "1")):
        nets["IO_1V8"].remove(pin)
        nets["SLOT_3V3"].add(pin)


def bore_changes(oe_y=114.182):
    from collections import Counter
    from shapely import Point

    def hole(x, y, d=0.15):
        g = Point(x, -y).buffer(d / 2, quad_segs=48)
        return (True, *(round(v, 5) for v in g.bounds), round(g.area, 6))

    return (
        Counter([hole(103.25, oe_y), hole(121.3, 111.875), hole(121.425, 115.975),
                 hole(122.35, 114.81), hole(103.87, 113.087, 0.2), hole(104.65, 111.77, 0.2)]),
        Counter([hole(101.73, 110.58), hole(104.64, 114.15)]),
    )


def compare(z):
    import csv
    import io
    import json
    import math
    import subprocess
    from zipfile import ZipFile

    from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, shape
    from check_a3_ntc_r4_copper import copper_objects
    from check_a3_ntc_sense import net
    from check_card_core_monitor_connectivity import read_netlist
    from gerbonara import GerberFile

    base = "dbd2a23849ac71da285e3728f696b08511d51d78:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
    signals = ("PERST_N", "PERST_1V8_N")
    pins = {"U7": ["unconnected-(U7-NC-Pad1)", signals[0], "GND", signals[1], "SLOT_3V3"],
            "C5": ["SLOT_3V3", "GND"], "R4": ["IO_1V8", signals[1]], "R5": [signals[0], "GND"]}
    wanted = {(r, str(i)): n for r, group in pins.items() for i, n in enumerate(group, 1)}
    nets, parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
    assert all(k in nets[n] for k, n in wanted.items())
    assert nets[signals[0]] == {("U7", "2"), ("R5", "1"), ("J1", "22")}
    assert nets[signals[1]] == {("U7", "4"), ("R4", "2"), ("U1", "R1")}
    assert parts["U7"] == ("74AUP1G07GW", "Package_TO_SOT_SMD:SOT-353_SC-70-5", "74AUP1G07GW,125")
    assert parts["R5"][2] == "RC0402FR-07560KL" and parts["R4"][0] == "4.7k"

    def rows(archive, bom):
        name, ref = ("BOM", "Reference") if bom else ("CPL", "Ref")
        data = archive.read(f"Assembly/RAMP-{name}.csv").decode("utf-8-sig")
        return {r[ref]: r for r in csv.DictReader(io.StringIO(data))}

    def collect(archive):
        from collections import Counter

        lines = {n: [] for n in signals}
        pads, vias = {}, {n: set() for n in signals}
        for layer in ("F", "In1", "In2", "In3", "In4", "In5", "In6", "B"):
            for o in copper_objects(archive, layer):
                if isinstance(o, Flash) and layer == "F":
                    key = o.attrs.get(".P", ())[:2]
                    if key in wanted:
                        assert key not in pads
                        pads[key] = (net(o), shape(o))
                    elif not key and net(o) in signals:
                        vias[net(o)].add((o.x, o.y))
                if isinstance(o, Line) and net(o) in signals:
                    assert min(abs(o.x1-o.x2), abs(o.y1-o.y2),
                               abs(abs(o.x1-o.x2)-abs(o.y1-o.y2))) < 1e-6
                    lines[net(o)].append((o, layer))
        holes = Counter((p, *(round(x, 5) for x in g.bounds), round(g.area, 6)) for g, p in drill_data(archive))
        lengths = {n: round(sum(math.hypot(o.x1-o.x2, o.y1-o.y2) for o, _ in group), 5)
                   for n, group in lines.items()}
        return pads, lines, vias, holes, lengths

    with ZipFile(io.BytesIO(subprocess.check_output(["git", "show", base]))) as prev:
        before, devices = read_netlist(io.BytesIO(prev.read("Checks/net.xml")))
        reset_supply(before)
        assert before == nets and devices.keys() == parts.keys()
        assert {r for r in devices if devices[r] != parts[r]} == {"R5", "U7"}
        for bom, changed in [(True, {"R5", "U7"}), (False, {"R5", "R4", "U7"})]:
            a, b = rows(prev, bom), rows(z, bom)
            assert len(a) == len(b) == 294 and a.keys() == b.keys()
            assert {k for k in a if a[k] != b[k]} == changed
        old = collect(prev)
    now = collect(z)
    pads, lines, vias, holes, lengths = now
    assert (old[3]-holes, holes-old[3]) == bore_changes()
    assert {k: n for k, (n, _) in pads.items()} == wanted
    assert all(lengths[n] < old[4][n] for n in signals)
    assert len(vias[signals[0]]) == 2 and len(vias[signals[1]]) == 3
    assert not any(layer == "In4" for _, layer in lines[signals[0]])
    for path in ("CAM/x61_accel-F_Mask.gbr", "CAM/x61_accel-F_Paste.gbr",
                 "Assembly/Stencil-Review/RAMP-F_Paste.gbr"):
        objects = GerberFile.from_string(z.read(path).decode("ascii")).objects
        for (r, _), (_, pad) in pads.items():
            hit, = [o for o in objects if isinstance(o, Flash) and o.attrs.get(".C") == (r,)
                    and math.dist((o.x, o.y), pad.centroid.coords[0]) < 0.002]
            assert shape(hit).hausdorff_distance(pad) < 0.08
    step = json.loads(z.read("Checks/step-check.json"))["parts"]
    clearance = {r: step[r]["gap_mm"] for r in ("R4", "R5")}
    assert min(clearance.values()) >= 0.8
    # RC0402 F tolerance and a conservative 200 ppm/K envelope. Use the 85 C and
    # 125 C Nexperia tables separately, including extra leakage near 0 V.
    low_r = 560e3 * 0.99 * (1 - 100 * 200e-6)
    high_r = 560e3 * 1.01 * (1 + 100 * 200e-6)
    dc = {"R5_min_ohm": low_r, "R5_max_ohm": high_r, "old_pull_alone_uA": 33,
          "powered_85C_uA": 3.3e6 / low_r + 0.5, "powered_125C_uA": 3.3e6 / low_r + 0.75,
          "open_85C_V": 0.5e-6 * high_r, "Ci_typ_pF": 0.8,
          "unallocated_typ_pF": 7 - 0.8, "VCC_range_V": [3, 3.6], "VIL_V": 0.9, "VIH_V": 2.0}
    assert dc["powered_125C_uA"] < 10 and dc["open_85C_V"] < 0.9
    return {"source": "R4.9", "revision": "R4.10", "old_mm": old[4], "new_mm": lengths,
            "PTH_removed": 6, "PTH_added": 2, "pads_checked_per_layer": len(wanted),
            "pins": pins, "nearest_STEP_gap_mm": clearance, "DC": dc,
            "not_measured": ["connector input capacitance", "powered and unpowered leakage",
                             "U7.5 supply at board corners", "thresholds, slew, shutdown and release timing"],
            "USB_only": "U7 is unpowered. R4 may release PERST_1V8_N. No host or reset qualification."}, diagram(old, now)


def diagram(old, now):
    from check_a3_ntc_cam_connectivity import pieces

    colors = {"PERST_N": "#f8bf58", "PERST_1V8_N": "#71dfe1", "SLOT_3V3": "#b4ea87",
              "GND": "#6b849a", "IO_1V8": "#bcafff"}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 625" font-family="Malgun Gothic,sans-serif">',
           '<rect width="1320" height="625" fill="#f3f7fa"/>']

    def label(x, y, s, size=17, color="#153747", weight=500):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{s}</text>')

    label(24, 38, "J1.22   /   PERST# 입력과 FPGA 리셋", 25, weight=700)
    label(640, 37, "Gerber X2에서 추출한 리셋 경로와 네 부품의 패드   ·   상면 기준")
    for i, (pads, lines, holes, _, lengths) in enumerate((old, now)):
        left = 24 + i*650
        label(left, 77, ("R4.9    100 kΩ   /   1.8 V 버퍼", "R4.10    560 kΩ   /   슬롯 전원 버퍼")[i], 21, weight=700)
        svg.append(f'<rect x="{left}" y="94" width="620" height="420" rx="8" fill="#102b40"/>')

        def pos(a, b):
            return left+19+(a-100)*24, 112+(-b-103)*24

        for n, group in lines.items():
            for o, layer in group:
                x,y = pos(o.x1,o.y1)
                u,v = pos(o.x2,o.y2)
                dash = ' stroke-dasharray="7 4"' if layer.startswith("In") else ''
                svg.append(f'<path d="M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}" stroke="{colors[n]}" '
                           f'stroke-linecap="round" stroke-width="{24*o.aperture.diameter:.2f}"{dash}/>')
        for n, g in pads.values():
            for p in pieces(g.simplify(0.005)):
                coords = " ".join("%.1f,%.1f" % pos(*pt) for pt in p.exterior.coords)
                svg.append(f'<polygon points="{coords}" fill="{colors.get(n,"#476479")}"/>')
        for n, pts in holes.items():
            for pt in pts:
                x,y = pos(*pt)
                svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.4" fill="#102b40" stroke="{colors[n]}" stroke-width="2"/>')
        for x,y,txt in [(217,61,"U1.R1"),(145,217,"U7"),(145,275,"C5"),(392,393,"J1.22"),
                        (40 if i else 560,151 if i else 290,"R4"),(308 if i else 534,253 if i else 356,"R5")]:
            label(left+x,94+y,txt,16,"#eff7ff",700)
        label(left+17,129,"실선   외층     /     점선   내층",15,"#c7d7df")
        label(left,546,f"입력   {lengths['PERST_N']:.2f} mm",19,"#925505",700)
        label(left+282,546,f"FPGA 쪽   {lengths['PERST_1V8_N']:.2f} mm",19,"#02666a",700)
    label(24,585,"주황   J1.22 → U7.2       청록   U7.4 → U1.R1       연두   슬롯 전원       보라   1.8 V       원   리셋 비아")
    label(24,610,"선분 길이는 패드 안과 분기를 포함하고 홀 깊이는 제외합니다. 7 pF 한도는 J1 접점에서 별도 측정해야 합니다.",16)
    return ("".join(svg)+"</svg>").encode("utf8")
