"""Check the P2 layout before and after removing variable-width chains."""

import json
from collections import Counter
from itertools import pairwise
from pathlib import Path

import numpy as np
import pcbnew as pcb
from check_a3_ntc_aux_vias import planes, routing
from check_a3_ntc_routes import high_speed
from check_a3_ntc_west_dc import solve_sheet
from check_card_core_monitor_connectivity import read_netlist
from extract_a3_ntc_aux import pins
from shape_a3_reset_power import groups, point


def changes(board):
    bends = []
    for l, n, chain in groups(board):
        for a, b in pairwise(chain):
            if a[2] == b[2]:
                continue
            assert a[1] == b[0]
            bends.append(
                [
                    l,
                    n,
                    point(a[3].GetEnd()) if tuple(a[3].GetEnd()) == a[1] else point(a[3].GetStart()),
                    a[2] / 1e6,
                    b[2] / 1e6,
                ]
            )
    return sorted(bends)


def resistance(path, b):
    nets, _ = read_netlist(path.with_name("net.xml"))

    def u1(n):
        return " ".join("U1." + k for r, k in sorted(nets[n]) if r == "U1")

    ports = {
        "CORE_1V1": ("L2.2", "FB3.1 FB4.1 FB5.1 " + u1("CORE_1V1")),
        "SERDES_1V1": ("FB3.2", u1("SERDES_1V1")),
        "TX_1V1": ("FB5.2", u1("TX_1V1")),
        "AUX_2V5": ("FB1.2", u1("AUX_2V5")),
        "IO_1V8": ("L1.2", "U7.1 U6.8 " + u1("IO_1V8")),
        "USB_AUX3V3": ("U13.1", "U12.12 U15.13 U17.5 U30.5"),
        "USB_VBUS_5V": ("J3.A4 J3.A9 J3.B4 J3.B9", "U13.3 U31.6 U40.1"),
        "USB_SWITCHED_5V": ("U31.1", "U32.2 U32.3"),
        "SLOT_3V3": ("J1.2 J1.24 J1.52", "U33.3"),
        "SELECTED_3V3": ("U33.2 U33.7", "U2.5"),
        "VIN_PROTECTED": ("U2.6", "U3.6 U4.6 U5.6 U20.14 U43.4 U44.6"),
    }
    result = {}
    for n, (s, t) in ports.items():
        print(n, flush=True)
        data = result[n] = {"source": s, "targets": t}
        assert set(pins(s + " " + t)) <= nets[n]
        for a in (0.08, 0.02):
            m = solve_sheet(b, path, n, pins(s), pins(t), a)
            assert m["residual"] < 1e-5
            R = m["matrix"]
            assert np.all(R.diagonal() >= 0)
            data[str(a)] = R.diagonal().round(6).tolist()
    return result


def compare(p, q):
    a, b = [pcb.LoadBoard(str(x)) for x in (p, q)]
    assert high_speed(a) == high_speed(b)

    def vias(b):
        return Counter(
            (t.GetNetname(), point(t.GetStart()), t.GetDrillValue())
            for t in b.GetTracks()
            if t.Type() == pcb.PCB_VIA_T
        )

    assert vias(a) == vias(b)
    report = {
        "routing": [routing(i) for i in (a, b)],
        "straight": [changes(i) for i in (a, b)],
        "references": planes(p, q),
    }
    report["resistance"] = [resistance(path, bb) for path, bb in ((p, a), (q, b))]
    return report


def cam_views(old, new, b):
    """Read actual Gerbers, including filled regions and drill apertures."""
    from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, pieces, shape
    from check_a3_ntc_r4_copper import copper_objects
    from check_a3_ntc_sense import net
    from shapely import Point, box, union_all

    def key(l, n, p, q, width):
        return (l, n, *sorted([tuple(round(v * 1e6) for v in pt) for pt in (p, q)]), round(width * 1e6))

    native = Counter(
        key(
            b.GetLayerName(t.GetLayer()),
            t.GetNetname(),
            point(t.GetStart()),
            point(t.GetEnd()),
            t.GetWidth() / 1e6,
        )
        for t in b.GetTracks()
        if t.Type() == pcb.PCB_TRACE_T
    )
    actual = Counter()
    mats = {}
    holes = {}
    for j, z in enumerate([old, new]):
        holes[j] = [g for g, _ in drill_data(z)]
        for l in ["F", "In1", "In2", "In3", "In4", "In5", "In6", "B"]:
            objects = copper_objects(z, l)
            if j:
                actual.update(
                    key(l + ".Cu", net(o), (o.x1, -o.y1), (o.x2, -o.y2), o.aperture.diameter)
                    for o in objects
                    if isinstance(o, Line) and net(o)
                )
            mats[j, l] = [(net(o), shape(o), o) for o in objects]
    assert native == actual, (list((native - actual).items())[:4], list((actual - native).items())[:4])
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1310" height="1686" viewBox="0 0 1310 1686">',
        "<title>P2 copper before and after, X2 Gerber and Excellon</title>",
        '<rect width="1310" height="1686" fill="#0b1d2b"/>',
    ]

    def label(x, y, s, size=18, c="#c8dee9"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="600" font-family="Segoe UI, Malgun Gothic, sans-serif">{s}</text>'
        )

    label(30, 45, "R4.10-P2C   /   전원 배선 수정 전후", 28, "#ffffff")
    label(
        30,
        78,
        "Gerber X2와 드릴을 겹쳐 본 모습입니다. 같은 열의 배율은 동일합니다. 흰 가로선은 1 mm입니다.",
    )

    def panel(j, l, netname, center, scale, x, y, width, height, buck=False):
        u, v = center
        region = box(
            u - width / 2 / scale, -v - height / 2 / scale, u + width / 2 / scale, -v + height / 2 / scale
        )
        out.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="#153144"/>')

        def pt(a, b):
            return (x + width / 2 + (a - u) * scale, y + height / 2 + (-b - v) * scale)

        def paint(g, c):
            for poly in pieces(g.simplify(0.0015)):
                path = "".join(
                    "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in (pt(a, b) for a, b in ring.coords)) + "Z"
                    for ring in [poly.exterior, *poly.interiors]
                )
                out.append(f'<path fill="{c}" fill-rule="evenodd" d="{path}"/>')

        groups = {}
        for n, g, o in mats[j, l]:
            if not region.intersects(g):
                continue
            c = "#355569"
            if n == netname:
                c = "#5ed8c7" if j else "#edb66e"
            elif buck and n == "/power/SW_" + buck:
                c = "#ff9756"
            elif buck and n in ("/power/FB_" + buck, "/power/CORE_FB_TRIM"):
                c = "#f9d574"
            elif buck and n == "VIN_PROTECTED":
                c = "#859dd7"
            groups.setdefault(c, []).append(g)
        for c, gs in groups.items():
            paint(union_all(gs).intersection(region), c)
        paint(union_all([h for h in holes[j] if region.intersects(h)]).intersection(region), "#07131e")
        out.append(f'<path stroke="#0b1d2b" stroke-width="6" d="M{x + 12} {y + height - 12}h{scale}"/>')
        out.append(f'<path stroke="#fff" stroke-width="3" d="M{x + 12} {y + height - 12}h{scale}"/>')
        if not buck:
            out.append(
                f'<rect x="{x + 5}" y="{y + 4}" width="69" height="24" rx="3" fill="#0b1d2b" fill-opacity=".87"/>'
            )
            label(x + 12, y + 22, "수정 후" if j else "수정 전", 16, "#fff")

    specs = [
        ("In2", "AUX_2V5", (118.15, 99.55), 37, "0.30 mm + 구리 영역 3곳"),
        ("In4", "VIN_PROTECTED", (122.25, 102.6), 37, "0.70 mm + 구리 영역 1곳"),
        ("F", "IO_1V8", (109.3, 80.1), 124, "L1 출력 비아까지 0.60 mm"),
        ("F", "TX_1V1", (113.47, 104.6), 116, "볼 사이 0.14 mm · 대각선 0.35 mm"),
    ]
    for i, (l, n, center, scale, note) in enumerate(specs):
        x = 30 + 316 * i
        label(x, 124, l + ".Cu    " + n, 20, "#ffffff")
        for j in range(2):
            panel(j, l, n, center, scale, x, 140 + 316 * j, 302, 302)
        label(x, 790, note, 16, "#84eadb")
    label(30, 846, "벅 컨버터 피드백   /   수정 후 F.Cu", 22, "#ffffff")
    for x, s, c in [
        (520, "입력", "#859dd7"),
        (635, "스위칭", "#ff9756"),
        (766, "출력", "#5ed8c7"),
        (880, "피드백", "#f9d574"),
        (1020, "접지 및 주변 배선", "#91b3c5"),
    ]:
        label(x, 846, s, 17, c)
    checks = {}
    for i, (u, n, cx, cy, cap, r, cff, lower, pf) in enumerate(
        [
            ("U4", "IO_1V8", 105.8, 82.925, "C8", "R6", "C6", 1 / (1 / 10000 + 1 / 523000), 1200),
            ("U3", "CORE_1V1", 115.3, 83.425, "C12", "R139", "C10", 10000, 1200),
            ("U5", "RAW_2V5", 124.64, 82.925, "C17", "R11", "C15", 1 / (1 / 3090 + 1 / 348000), 3900),
        ]
    ):
        x = 30 + i * 421
        panel(1, "F", n, (106.0 + i * 9.5, cy - 0.97), 40, x, 870, 408, 224, u)
        label(x, 1124, f"{u}   {cap}.1  →  {cff}.1  →  {r}.1", 18, "#f3f8fc")
        sw, fb = ("/power/" + k + "_" + u for k in ("SW", "FB"))
        front = mats[1, "F"]
        gap = union_all([g for k, g, o in front if k == fb]).distance(
            union_all([g for k, g, o in front if k == sw])
        )
        pads = {
            ".".join(o.attrs[".P"][:2]): g
            for k, g, o in front
            if k == n and isinstance(o, Flash) and ".P" in o.attrs
        }
        assert pads[cap + ".1"].contains(Point(cx, -cy))
        # Follow just the 0.15 mm sense branch and Cff pad. Do not union the output plane.
        lines = [
            g
            for k, g, o in front
            if k == n and isinstance(o, Line) and abs(o.aperture.diameter - 0.15) < 1e-6
        ]
        branch = union_all([*lines, pads[cff + ".1"]])
        (segment,) = [v for v in pieces(branch) if v.intersects(pads[r + ".1"])]
        assert segment.intersects(pads[cap + ".1"]) and segment.intersects(pads[cff + ".1"])
        checks[u] = {
            "SW_to_FB_mm": round(gap, 6),
            "tap": cap + ".1",
            "upper": r + ".1",
            "feedforward": cff + ".1",
            "R_lower_ohm": lower,
            "eq5_pF": 12e6 / lower,
            "fitted_pF": pf,
        }
    label(30, 1192, "최소 연결 폭 0.10 mm   /   패드와 접지면 경계", 22, "#fff")
    for i, (l, n, title, xy) in enumerate(
        [
            ("B", "JTAG_TDO", "R30   /   TDO", (126.58, 103.96)),
            ("B", "GND", "R101 · R115   /   GND", (103.86, 102.29)),
            ("In1", "GND", "In1   /   DONE_BUF 비아", (108.615, 98.05)),
            ("In6", "GND", "In6   /   IO 비아", (101.64, 100.72)),
        ]
    ):
        x = 30 + 316 * i
        label(x, 1231, title, 18, "#ffffff")
        for j in range(2):
            panel(j, l, n, xy, 133, x, 1248 + 212 * j, 302, 198)
    out.append("</svg>")
    return {"line_matches": native.total(), "feedback": checks}, "\n".join(out) + "\n"


def geometry(o):
    from dataclasses import replace

    a = getattr(o, "aperture", None)
    if a is None:
        return type(o).__name__, tuple(o.outline), tuple(o.arc_centers)
    return (
        type(o).__name__,
        tuple(getattr(o, key, None) for key in ("x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "clockwise")),
        repr(replace(a, original_number=None)),
        type(a).__name__,
    )


def verify_prior(board, files, ref):
    """Match unaffected artwork and isolate the four resized U4 filter pad openings."""
    from io import BytesIO

    from check_a3_bare_board_test import aperture_shape
    from check_a3_ntc_cam_connectivity import Flash
    from check_a3_ntc_rt import commands
    from check_a3_pcie_startup import resistance as ohms
    from check_a3_reset_startup import table

    assert files["Assembly/Excluded.csv"] == ref.read("Assembly/Excluded.csv")
    io_pair = {"C8", "C9"}
    for name, key in [("P2-BOM", "Reference"), ("P2-CPL", "Ref")]:
        filename = f"Assembly/{name}.csv"
        a, b = (table(data, key) for data in (ref.read(filename), files[filename]))
        assert len(a) == 295 and a.keys() == b.keys() and {x for x in b if a[x] != b[x]} == io_pair
        for r in io_pair:
            if key == "Ref":
                assert b[r] == dict(a[r], Val=b["C17"]["Val"], Package=b["C17"]["Package"])
            else:
                assert b[r] == dict(b["C17"], Reference=r) and a[r]["MPN"] == "CL10A226MPCNUBE"

    def read(raw):
        return read_netlist(BytesIO(raw))

    nets, parts = read(files["Checks/net.xml"])
    previous_nets, previous_parts = read(ref.read("Checks/net.xml"))
    assert nets == previous_nets and parts.keys() == previous_parts.keys()
    assert {k for k in parts if parts[k] != previous_parts[k]} == io_pair
    assert all(parts[k] == parts["C17"] and parts[k][2] == "GRM188Z71A106KA73D" for k in io_pair)
    for ref_id, nom in {"R7": 10000, "R138": 523000, "R10": 10000, "R12": 3090, "R180": 348000}.items():
        assert ohms(parts, ref_id) == nom and (ref_id, "2") in nets["GND"]
    for u, c, cap, r, pf, bottom in [
        ("U4", "C6", "C8", "R6", "1.2n", ["R7", "R138"]),
        ("U3", "C10", "C12", "R139", "1.2n", ["R10"]),
        ("U5", "C15", "C17", "R11", "3.9n", ["R12", "R180"]),
    ]:
        assert parts[u][2] == "TPS62825ADMQR" and parts[c][0].split()[0] == pf
        assert {(c, "2"), (u, "3"), *((x, "1") for x in bottom)} <= nets["/power/FB_" + u]
        assert any({(c, "1"), (cap, "1"), (r, "1")} <= pins for pins in nets.values())
    assert {("R139", "2"), ("R9", "1")} == nets["/power/CORE_FB_TRIM"]

    def features(raw, length=None, dark=True):
        from dataclasses import replace

        # Group by successive polarities. Within each paint or erase operation
        # the order of disconnected pads and aperture numbers is immaterial.
        from itertools import groupby

        from check_a3_ntc_cam_connectivity import GerberFile

        objects = GerberFile.from_string(raw.decode("ascii")).objects
        if length == 0.8 and not k.endswith("-F_Paste.gbr"):
            # Compare all apertures and all strokes at the original locations.
            # Only these translations are permitted. Arc centres are relative.
            from check_a3_ntc_cam_connectivity import Line

            shifted = Counter()
            for i, o in enumerate(objects):
                ref = (o.attrs.get(".C") or ("",))[0] if isinstance(o.attrs, dict) else ""
                if isinstance(o, Flash) and ref in ("TP12", "TP14"):
                    x, y, diameter = (123.4, -77.525, 1.0) if ref == "TP12" else (124.725, -76.6, 0.5)
                    assert (o.x, o.y, o.aperture.diameter, o.polarity_dark) == (x, y, diameter, dark)
                    x, y = (123.7, -77.4) if ref == "TP12" else (124.725, -76.075)
                    objects[i] = replace(o, x=x, y=y)
                    shifted[ref] += 1
                elif not dark:
                    if ref == "TP12" and type(o).__name__ == "Arc":
                        label, dx, dy = "ring", 0.3, 0.125
                    elif isinstance(o, Line) and 124.4 < o.x1 < 125.3 and -77.91 < o.y1 < -77.1:
                        label, dx, dy = "O1", -0.455, 2.23
                    elif isinstance(o, Line) and 122.19 < o.x1 < 123.43 and -79.32 < o.y1 < -78.50:
                        label, dx, dy = "V5", 0.5, 0.0
                    else:
                        continue
                    objects[i] = replace(
                        o,
                        x1=round(o.x1 + dx, 6),
                        x2=round(o.x2 + dx, 6),
                        y1=round(o.y1 + dy, 6),
                        y2=round(o.y2 + dy, 6),
                    )
                    shifted[label] += 1
            assert shifted == (
                {"TP12": 1, "TP14": 1} if dark else {"TP12": 1, "TP14": 1, "ring": 2, "O1": 21, "V5": 17}
            )
        if length:
            centres = {
                (r, x, y): False for r, x in (("C8", 105.8), ("C9", 107.399999)) for y in (-82.925, -84.475)
            }
            rest = []
            for o in objects:
                if isinstance(o, Flash) and o.attrs.get(".C", ("",))[0] in io_pair:
                    pos = (o.attrs[".C"][0], round(o.x, 6), round(o.y, 6))
                    assert not centres[pos] and o.polarity_dark == dark
                    centres[pos] = True
                    bounds = aperture_shape(o).bounds
                    assert np.allclose(
                        bounds,
                        (o.x - 0.475, o.y - length / 2, o.x + 0.475, o.y + length / 2),
                        rtol=0,
                        atol=1e-6,
                    )
                else:
                    rest.append(o)
            assert all(centres.values())
            objects = rest
        return [
            (dark, Counter(geometry(o) for o in stream))
            for dark, stream in groupby(objects, key=lambda o: o.polarity_dark)
        ]

    unchanged = []
    openings = {}
    for r in io_pair:
        for pin in ["1", "2"]:
            pad = board.FindFootprintByReference(r).FindPadByNumber(pin)
            assert (pcb.ToMM(pad.GetSize()), pad.GetNetname()) == (
                (0.8, 0.95),
                "IO_1V8" if pin == "1" else "GND",
            )
    for raw, length in ((ref.read("CAM/x61_accel-F_Cu.gbr"), 0.9), (files["CAM/x61_accel-F_Cu.gbr"], 0.8)):
        from check_a3_ntc_cam_connectivity import GerberFile

        coords = set()
        for o in GerberFile.from_string(raw.decode("ascii")).objects:
            pair = o.attrs.get(".P", ("",)) if isinstance(o, Flash) else ("",)
            if pair[0] in io_pair:
                r, pin = pair[:2]
                x, y = point(board.FindFootprintByReference(r).FindPadByNumber(pin).GetPosition())
                assert o.polarity_dark and np.allclose(
                    aperture_shape(o).bounds,
                    (x - 0.475, -y - length / 2, x + 0.475, -y + length / 2),
                    atol=1e-6,
                    rtol=0,
                )
                assert (r, pin) not in coords
                coords.add((r, pin))
        assert coords == {(r, pin) for r in io_pair for pin in ("1", "2")}
    for k, v in files.items():
        if k.startswith("CAM/") and k.endswith((".drl", ".gbr")) and not k.endswith("_Cu.gbr"):
            if k.endswith(("-F_Mask.gbr", "-F_Paste.gbr", "-F_Silkscreen.gbr")):
                positive = not k.endswith("Silkscreen.gbr")
                assert features(ref.read(k), 0.9, positive) == features(v, 0.8, positive), k
                openings[k] = {"count": 4, "length_mm": [0.9, 0.8], "positive": positive}
                continue
            if commands(ref.read(k)) != commands(v):
                assert k.endswith(".gbr") and features(ref.read(k)) == features(v), k
            unchanged.append(k)
    assert len(unchanged) == 6 and len(openings) == 3
    project = json.loads(files["Hardware/Card/x61_accel.kicad_pro"])["board"]["design_settings"]
    assert (
        project["rules"]["min_connection"] == 0.1
        and project["rule_severities"]["connection_width"] == "error"
    )
    zones = {}
    from audit_card_environment import polyset

    for z in board.Zones():
        if z.GetZoneName().startswith("P2 "):
            g = polyset(z.GetFilledPolysList(z.GetLayer()))
            assert g.geom_type == "Polygon" and not g.interiors
            zones[z.GetZoneName()] = round(g.area, 6)
    assert len(zones) == 4
    return {
        "prior_unchanged_non_copper_CAM": sorted(unchanged),
        "prior_io_openings": openings,
        "pours_mm2": zones,
        "connection_minimum_mm": 0.1,
    }


def check_necks(cli, old):
    import subprocess
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile

    with TemporaryDirectory() as tmp, ZipFile(old) as z:
        for k in z.namelist():
            if k.startswith("Hardware/Card/"):
                z.extract(k, tmp)
        card = Path(tmp) / "Hardware/Card/x61_accel.kicad_pcb"
        pro = card.with_suffix(".kicad_pro")
        obj = json.loads(pro.read_bytes())
        obj["board"]["design_settings"]["rules"]["min_connection"] = 0.1
        obj["board"]["design_settings"]["rule_severities"]["connection_width"] = "error"
        pro.write_text(json.dumps(obj), encoding="utf8")
        out = card.with_suffix(".json")
        subprocess.run(
            [cli, "pcb", "drc", "--all-track-errors", "--format", "json", "--output", out, card], check=True
        )
        d = json.loads(out.read_bytes())
        assert not d["unconnected_items"]
        assert Counter(i["type"] for i in d["violations"]) == {"connection_width": 6}
        # KiCad may report different participating objects at a multi-way joint.
        # Compare the actual violated width, net, layer and location instead.
        import re

        groups = []
        for v in d["violations"]:
            desc = v["description"]
            minimum, actual = [float(x.replace(",", ".")) for x in re.findall(r"(\d+[.,]\d+) mm", desc)]
            assert minimum == 0.10 and actual < minimum
            layer = re.search(r"\((B|In[16])\.Cu\)$", desc).group(1)
            nets = {re.search(r"\[([^]]+)\]", item["description"]).group(1) for item in v["items"]}
            assert len(nets) == 1
            net = nets.pop()
            points = [(i["pos"]["x"], i["pos"]["y"]) for i in v["items"]]
            if layer == "B":
                if net == "JTAG_TDO":
                    assert all(126.3 < x < 127.1 and 103.7 < y < 104.3 for x, y in points), points
                    site = "R30.2"
                else:
                    assert net == "GND" and all(
                        103.2 < x < 103.9 and 101.9 < y < 102.8 for x, y in points
                    ), points
                    site = "R101/R115"
            else:
                site = "GND In1 BGA sense" if layer == "In1" else "GND In6 west"
                assert net == "GND" and any(site in i["description"] for i in v["items"])
            groups.append(
                {"kind": v["type"], "site": site, "layer": layer + ".Cu", "net": net, "width_mm": actual}
            )
        assert Counter(g["site"] for g in groups) == {
            "R30.2": 1,
            "R101/R115": 1,
            "GND In1 BGA sense": 2,
            "GND In6 west": 2,
        }
        return sorted(groups, key=lambda g: (g["site"], g["width_mm"]))


def standard_files(baseline, current, report=None, *, cli="kicad-cli"):
    import subprocess
    from io import BytesIO
    from tempfile import TemporaryDirectory
    from zipfile import ZipFile

    from build_a3_reset import ART

    # The old P2 artwork is available from Git. No second fabrication ZIP goes in the project.
    if baseline is None:
        baseline = BytesIO(
            subprocess.check_output(["git", "show", "7767bdf:" + Path(str(ART) + ".zip").as_posix()])
        )
    with TemporaryDirectory() as work, ZipFile(baseline) as old, ZipFile(current) as new:
        files = {k: new.read(k) for k in new.namelist()}

        def native(z, side):
            target = Path(work) / side / "x61_accel.kicad_pcb"
            target.parent.mkdir()
            for suffix in [".kicad_pcb", ".kicad_pro", ".kicad_dru"]:
                target.with_suffix(suffix).write_bytes(z.read("Hardware/Card/x61_accel" + suffix))
            target.with_name("net.xml").write_bytes(z.read("Checks/net.xml"))
            return target

        left, right = native(old, "old"), native(new, "new")
        if report is None:
            report = compare(left, right)
        board = pcb.LoadBoard(str(right))
        assert changes(board) == [[l, n, tuple(p), a, b] for l, n, p, a, b in report["straight"][1]]
        assert routing(board) == report["routing"][1] == json.loads(files["Checks/CAM.json"])["routing"]
        info, drawing = cam_views(old, new, board)
        from check_a3_reset_thermal_map import locate

        thermal_map, thermal_svg = locate(new)
        from check_a3_reset_filter import drawing as filter_drawing
        from check_a3_reset_filter import manufacturing, reference

        with reference() as prior:
            info.update(verify_prior(board, {n: prior.read(n) for n in prior.namelist()}, old))
            with reference("7db511b") as p2b:
                from check_a3_reset_gate import inspect as gate_check

                info["filter_delta"] = manufacturing(prior, p2b)
                gate, gate_svg = gate_check(p2b, new)
            filter_svg = filter_drawing(prior, new)
        info["previous_connection_errors"] = check_necks(cli, baseline)
        report.update(info)
    report.update(
        revision="R4.10-P2C",
        measured=False,
        scope="P2 before and after copper edits. Positive copper, single load per port in milliohms at 85 C, ideal terminal spread. No return, inductance, parts or control loop.",
    )
    return {
        "Checks/P2-width.json": (json.dumps(report, indent=1, allow_nan=False) + "\n").encode(),
        "Drawings/P2-width.svg": drawing.encode(),
        "Drawings/P2-filter.svg": filter_svg,
        "Checks/P2-gate.json": (json.dumps(gate, indent=1, allow_nan=False) + "\n").encode(),
        "Drawings/P2-gate.svg": gate_svg,
        "Drawings/P2-thermal.svg": thermal_svg,
        "Checks/P2-thermal-map.json": (json.dumps(thermal_map, indent=1, allow_nan=False) + "\n").encode(),
    }


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("current", type=Path)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--before", type=Path)
    cli.add_argument("--cli", default="kicad-cli")
    args = cli.parse_args()
    for key, value in standard_files(args.before, args.current, cli=args.cli).items():
        target = args.directory / key
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(value)
