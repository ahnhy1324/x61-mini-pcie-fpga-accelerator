"""Manually redraw pinches and remove one-ended inner routes before the 4 mil change."""

import json
import math
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_signal_drills as drills
import clean_a3_ntc_overlaps as clean
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from audit_card_environment import polyset, xy
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from shapely import union_all
from shapely.affinity import scale

# Board coordinates in mm. The two endpoints of each path identify the old section.
LANDS = (((114.6, 102), "CORE_1V1", 1, 0.4, 0.436), ((127.65, 93.75), "USB_JTAG_OE_N", 5, 0.35, 0.386))
PATHS = (
    (5, "JTAG_TMS", [(123.99544, 94.0636), (124.5894, 94.0636), (125.103, 93.55), (125.79, 93.55)]),
    (
        4,
        "AUX_2V5",
        [
            (118.6, 96.4),
            (118.0562, 96.9438),
            (118.0562, 98.2738),
            (118.3175, 98.5351),
            (118.3175, 99.6099),
            (117.719, 100.2084),
            (117.719, 101.899),
            (118.6, 102.78),
        ],
    ),
    (1, "THERM_COOL", [(112.53, 102.115), (112.815, 102.4), (114.89, 102.4), (115.44, 101.85)]),
    (4, "CORE_GROUP_OK", [(115.32, 116.36), (115.60, 116.64), (115.60, 117.78), (116.35, 118.53)]),
    (4, "CORE_GROUP_OK", [(126.81, 118.3), (127.20, 117.91), (127.20, 116.55), (128.25, 115.5)]),
    (
        4,
        "CFG1",
        [
            (109.8, 104.55),
            (108.45, 103.2),
            (108.025, 103.2),
            (107.4, 102.575),
            (107.4, 101.425),
            (107.6125, 101.2125),
            (107.9625, 101.2125),
            (108.275, 100.9),
            (108.625, 100.9),
            (110.825, 103.10),
            (111.02, 103.10),
            (111.205, 103.285),
            (111.205, 103.845),
            (110.9, 104.15),
        ],
    ),
    (
        3,
        "USB_EECLK",
        [
            (119.075, 91.8),
            (119.425, 92.15),
            (120.11, 92.15),
            (121.21, 93.25),
            (121.8, 93.25),
            (122.05, 93.0),
            (122.05, 91.4),
        ],
    ),
    (3, "USB_EECLK", [(122.05, 91.4), (122.35, 91.1), (122.35, 90.675), (122.075, 90.4)]),
    (5, "USB_JTAG_ARM", [(125.8, 91.68), (127.01, 92.89), (127.01, 93.495), (126.89, 93.615), (126.405, 93.615)]),
    (5, "J2_TCK", [(126.04, 91.49), (127.255, 92.705), (127.255, 94.995), (127.05, 95.2)]),
    (5, "J2_TCK", [(126.05, 108.15), (126.18, 108.28), (126.18, 115.12), (125.9, 115.4)]),
    (
        5,
        "USB_JTAG_ARM",
        [
            (125.525, 90.125),
            (125.81, 90.41),
            (126.15, 90.41),
            (126.18, 90.44),
            (126.48, 90.44),
            (126.55, 90.37),
            (127.57, 90.37),
            (128.525, 91.325),
        ],
    ),
    (5, "USB_CC_HIGH_N", [(119.67, 78.95), (120.64, 77.98), (121.77, 77.98), (123.05, 76.7)]),
    (5, "USB_EECS", [(109.925, 85.225), (110.14, 85.44), (110.485, 85.44), (110.625, 85.3), (111.375, 85.3)]),
    (1, "THERM_WARM", [(112.48, 102.39), (112.92, 102.83), (112.92, 103.50), (113.37, 103.95)]),
    (2, "JTAG_TDI", [(110.4, 102.8), (110.8, 103.2), (110.8, 103.525)]),
    (2, "USB_CC_HIGH_N", [(120.9, 74.2875), (120.9625, 74.35), (121.4, 74.35), (123.75, 76.7)]),
    (3, "DONE", [(102.94, 106.7), (103.0, 106.7), (103.3, 106.4), (104.225, 106.4)]),
    (3, "DONE", [(104.9, 107.075), (104.9, 111.23), (105.06, 111.39), (105.06, 111.935), (105.325, 112.2)]),
    (4, "INPUT_OK", [(103.95, 76.5), (104.75, 76.5), (105.3, 77.05)]),
    (5, "USB_MAIN_FAULT_N", [(104.3875, 91.925), (105.05, 91.925), (105.4625, 92.3375)]),
    (4, "FT_TDO", [(121.025, 83.75), (120.85, 83.925), (120.85, 87.25)]),
    (4, "USB_JTAG_SELECT", [(128.1, 89.899999), (128.1, 92.60), (128.3, 92.80), (128.3, 92.95)]),
)

POWER = (
    (4, 0.50, [(127.24, 104.65), (127.62, 104.65)]),
    (4, 0.60, [(127.62, 104.65), (127.815, 104.65), (128.12, 104.955)]),
    (
        4,
        0.127,
        [
            (127.62, 104.65),
            (127.94, 104.33),
            (127.94, 104.05),
            (128.6, 103.39),
            (128.6, 102.25),
            (129.05, 101.8),
            (129.05, 96.575),
            (127.85, 95.375),
            (127.85, 95.225),
            (128.35, 94.725),
            (128.35, 94.324999),
            (128.1, 94.074999),
            (128.1, 93.55),
            (127.8, 93.25),
            (127.8, 91),
            (126.25, 89.45),
            (126.25, 89.1),
            (126.45, 88.9),
            (127.649999, 88.9),
            (128.949999, 87.6),
        ],
    ),
    (
        5,
        0.127,
        [
            (120.875, 79.05),
            (121.125, 79.30),
            (121.6, 79.30),
            (123.25, 77.65),
            (127.95, 77.65),
            (128.45, 78.15),
            (128.45, 79.85),
            (128.30, 80.0),
            (128.30, 86.950001),
            (128.949999, 87.6),
        ],
    ),
)


def extract(group, pts):
    graph = defaultdict(dict)
    for t in group:
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        graph[a][c] = graph[c][a] = t
    start, end = pts[0], pts[-1]
    assert start in graph and end in graph, (start, end)
    matches = []
    for first in graph[start]:
        prev, here = start, first
        path = [graph[start][first]]
        while here != end and here != start and len(graph[here]) == 2:
            (nxt,) = set(graph[here]) - {prev}
            path.append(graph[here][nxt])
            prev, here = here, nxt
        if here == end:
            matches.append(path)
    assert len(matches) == 1, (start, end, here)
    return matches[0]


def stage(work, source):
    path, project, settings, b = load_source(work, source)
    pads, fast = pad_keys(b), high_speed(b)
    pcb.KIID.SeedGenerator(43077)
    groups = defaultdict(list)
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayerName().startswith("In"):
            groups[int(t.GetLayerName()[2]), t.GetNetname()].append(t)
    # The long upper spur ends at R31 (1 kΩ LED). Keep it distinct from the high current feed.
    for n, k, pts, fixed in [(*row, None) for row in PATHS] + [(n, "SELECTED_3V3", pts, w) for n, w, pts in POWER]:
        octilinear(pts)
        old = extract(groups[n, k], [(127.59, 104.625) if x == (127.62, 104.65) else x for x in pts])
        widths = {t.GetWidth() for t in old}
        assert fixed or len(widths) == 1, (n, k, widths)
        width = pcb.FromMM(fixed) if fixed else widths.pop()
        if k == "AUX_2V5":
            width = 290000
        for t in old:
            groups[n, k].remove(t)
            b.Delete(t)
        for a, c in pairwise(pts):
            t = pcb.PCB_TRACK(b)
            t.SetStart(coordinates(a))
            t.SetEnd(coordinates(c))
            t.SetNet(b.FindNet(k))
            t.SetLayer(b.GetLayerID(f"In{n}.Cu"))
            t.SetWidth(width)
            t.SetLocked(True)
            b.Add(t)
    for n, k, x, num in ((4, "FT_TDI", 0, 9), (2, "CFG0", 0, 1), (5, "INPUT_OK", 116, 1)):
        found = [t for t in groups[n, k] if xy(t.GetStart())[0] >= x]
        assert len(found) == num
        for t in found:
            b.Delete(t)
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayerName().startswith("In") and t.GetWidth() == 100000:
            t.SetWidth(101600)
    for t in groups[5, "SERDES_1V1"]:
        for getter, setter in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
            pt = xy(getter())
            if pt in [(113.488, 103.97), (113.708, 103.75)]:
                setter(coordinates((113.482, 103.97) if pt[0] == 113.488 else (113.708, 103.744)))
    # Remove the single-via copper stub, and unused In4 IO tabs buried in its plane.
    for k, x1, x2, num in [("VIN_PROTECTED", 115.69, 115.71, 1), ("IO_1V8", 100, 130, 9)]:
        found = [t for t in groups[4, k] if x1 <= xy(t.GetStart())[0] <= x2]
        assert len(found) == num
        for t in found:
            b.Delete(t)
    # Use the board's local 0.18 mm antipad clearance through the two sensor crossings.
    for label, x1, y1, x2, y2 in [("west", 104.25, 101.0, 107.65, 104.3), ("east", 113.55, 101.25, 124.3, 104.35)]:
        z = pcb.ZONE(b)
        z.SetLayer(b.GetLayerID("In1.Cu"))
        z.SetNet(b.FindNet("GND"))
        z.SetZoneName("GND In1 Kelvin crossings " + label)
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetLocalClearance(180000)
        z.SetMinThickness(150000)
        z.SetAssignedPriority(2)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        b.Add(z)
    vias = {xy(t.GetPosition()): t for t in b.GetTracks() if isinstance(t, pcb.PCB_VIA)}
    for at, name, n, before, after in LANDS:
        v = vias[at]
        layer = b.GetLayerID(f"In{n}.Cu")
        assert v.GetNetname() == name and v.GetWidth(layer) == pcb.FromMM(before)
        v.SetWidth(layer, pcb.FromMM(after))
    assert fast == high_speed(b) and pads == pad_keys(b) and not list(clean.runs(b))
    fill_zones_guarded(b)
    pcb.SaveBoard(str(path), b)
    project.write_bytes(settings)
    return path


def compare(prior, files, before, board, edits):
    result = rfq.verify_copper(board, files, prior, edits, changed_inner_layers=("In1.Cu", "In6.Cu"))
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        k = "CAM/x61_accel-" + name.replace(".", "_") + ".gbr"
        old, f1, a = clean.lines_and_regions(prior[k], before, name)
        new, f2, b = clean.lines_and_regions(files[k], board, name)
        assert f1.total() == f2.total()
        if name.startswith("In"):
            assert min(w for _, w, _ in new) >= 101600
            saved = union_all(
                [
                    polyset(z.GetFilledPolysList(layer))
                    for z in board.Zones()
                    if z.IsOnLayer(layer) and not z.GetIsRuleArea()
                ]
            )
            delta = saved.symmetric_difference(scale(b, yfact=-1, origin=(0, 0))).area
            assert delta < 1e-6, (name, delta)
            result[name]["saved_fill_vs_plot_mm2"] = delta
        else:
            assert old == new and f1 == f2 and a.symmetric_difference(b).area < 1e-6

        def widths(threshold, new=new):
            lines = [v for _, w, v in new.elements() if w < threshold]
            return {"segments": len(lines), "mm": round(sum(math.dist(*v) / 1e6 for v in lines), 6)}

        result[name].update(
            strokes=[old.total(), new.total()],
            minimum_width_mm=min(w for _, w, _ in new) / 1e6,
            below_4_mil=widths(101600),
            below_5_mil=widths(127000),
        )
    return result


def native(cli, source, work):
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert "Checks/A3-NTC-overlap.json" in files and "Checks/A3-NTC-inner-width.json" not in files
    previous = work / "previous.kicad_pcb"
    previous.write_bytes(files[rfq.PCB])
    path = rfq.audit_variant(cli, source, work / "base", files, stage_board=stage)
    small = work / "small-lot-source.zip"
    small.write_bytes(
        rfq.zip_bytes(
            {k.removeprefix("Small-Lot/"): v for k, v in files.items() if k.startswith("Small-Lot/Hardware/")}
        )
    )
    rfq.audit_variant(cli, small, work / "small-lot", files, stage_board=stage, small_lot=True)
    old = {k: v for k, v in files.items() if k.startswith("CAM/")}
    changed = set()
    for name, data in old.items():
        if not name.endswith((".gbr", ".drl")):
            continue
        suffix = Path(name).name
        a, b = [(work / variant / "cam" / suffix).read_bytes() for variant in ("base", "small-lot")]
        if name.endswith(".drl"):
            assert rfq.drill_positions(data) == rfq.drill_positions(a) == rfq.drill_positions(b)
            continue
        assert rfq.identical_plot(a, b), name
        prior = files["Checks/Raw-" + suffix.removeprefix("x61_accel-")] if "_Paste" in name else data
        if not rfq.identical_plot(a, prior):
            changed.add(suffix)
    assert changed == {f"x61_accel-In{n}_Cu.gbr" for n in range(1, 7)}, changed
    rfq.refresh_cam(files, old, work / "base/cam")
    board, before = [pcb.LoadBoard(str(p)) for p in (path, previous)]
    angles = [{r["id"] for r in rfq.off_angle_tracks(b, 0.002)} for b in (before, board)]
    assert angles[1] < angles[0] and not list(rfq.sharp_track_joins(board))
    edits = [{"xy_mm": at, "net": net, "layers": {f"In{n}.Cu": [x, y]}} for at, net, n, x, y in LANDS]
    assert not any(
        v["layer"].startswith("In") and v["width_mm"] <= 0.127 for v in rfq.off_angle_tracks(board, 0.002)
    )
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": edits,
        "overlapping_pairs": 0,
        "zero_length_tracks": 0,
        "variants_checked": ["base", "small-lot"],
        "ERC": 0,
        "DRC": 0,
        "unconnected": 0,
        "parity": 0,
        "schematic_sheets": 18,
        "CPL_unchanged": 286,
        "off_angle_segment_counts": list(map(len, angles)),
        "sharp_joins": 0,
        "changed_plots": sorted(changed),
        "gerber": compare(old, coppers, before, board, {"changes": edits}),
        "mask": json.loads(files["Checks/A3-NTC-signal-drills.json"])["mask"],
    }
    vias, direct = rfq.via_bores_in_lands(board)
    evidence, added = drills.proximity(files, rfq.records(files[rfq.ALL_VIAS]), direct)
    assert (len(vias), len(direct), len(added)) == (657, 172, 18)
    assert rfq.csv_bytes(list(evidence[0]), evidence) == files["Checks/A3-NTC-mask-gap.csv"]
    drills.electrical_checks(cli, work, path, files, {})
    drills.recalculate(work, path, board, files, result, {}, land_edits=edits)
    assert len(result["improved_rings_um"]) == len(edits)
    files["Checks/A3-NTC-inner-width.json"] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def validate(cli, work, step_python, source):

    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    report = json.loads(files["Checks/A3-NTC-inner-width.json"])
    report.update(drills.refill_check(cli, work, path, files))
    files[drills.STEP], report["step"] = drills.export_models(cli, work, step_python, source, changed_drills=0)
    files["Checks/A3-NTC-inner-width.json"] = rfq.json_bytes(report)
    (work / "checked.zip").write_bytes(rfq.zip_bytes(files))
    print("Refill, STEP verified")


def dc_compare(work):
    from check_a3_ntc_west_dc import solve_sheet

    result = {}
    for label, path in [("previous", work / "previous.kicad_pcb"), ("revised", work / "base" / rfq.PCB)]:
        board = pcb.LoadBoard(str(path))
        pins = sorted(
            ("U1", p.GetNumber())
            for p in board.GetPads()
            if p.GetNetname() == "IO_1V8" and p.GetParentFootprint().GetReference() == "U1"
        )
        assert len(pins) == 18
        for net, sources, targets, loads in (
            ("AUX_2V5", [("FB1", "2")], [("U1", p) for p in ("F6", "F15", "P6", "P15")], [0.075 / 4] * 4),
            ("SERDES_1V1", [("FB3", "2")], [("U1", "T6"), ("U1", "U6")], [0.05, 0.05]),
            ("SELECTED_3V3", [("U33", "2"), ("U33", "7")], [("U2", "1"), ("R31", "1")], [0.8, 0.002]),
            ("IO_1V8", [("L1", "2")], [("U9", "5"), *pins], [0.005] + [0.1 / 18] * 18),
            ("VIN_PROTECTED", [("U2", "6")], [("U3", "6"), ("U4", "6"), ("U5", "6")], [0.15, 0.5, 0.15]),
        ):
            row = result.setdefault(net, {"sources": sources, "targets": targets, "loads_A": loads})
            row[label] = []
            for area in [0.08, 0.02]:
                model = solve_sheet(board, path, net, sources, targets, area)
                row[label].append(
                    {
                        "max_triangle_mm2": area,
                        "drop_mV": (model["matrix"] @ loads).round(7).tolist(),
                        "residual_A": model["residual"],
                    }
                )
        (work / "dc.json").write_bytes(rfq.json_bytes(result))


def environment(work):
    prev, next_ = [rfq.audit_environment(p) for p in (work / "previous.kicad_pcb", work / "base" / rfq.PCB)]
    for field in (
        "switch_to_sensitive_clearance",
        "kelvin_sense_paths",
        "local_ground_returns",
        "selected_signal_group_clearances",
    ):
        assert prev[field] == next_[field], field

    def check(a, b):
        if isinstance(a, dict):
            assert a.keys() == b.keys()
            for key in a:
                if key == "minimum_track_width_mm":
                    assert b[key] >= a[key]
                else:
                    check(a[key], b[key])
        elif isinstance(a, list):
            for u, v in zip(a, b, strict=True):
                check(u, v)
        else:
            assert a == b, (a, b)

    check(prev["connector_to_esd_paths"], next_["connector_to_esd_paths"])
    windows = "sensitive_reference_plane_windows"
    changes = []
    for a, b in zip(prev[windows], next_[windows], strict=True):
        row = {k: a[k] for k in ("net", "reference_layer", "signal_layer")}
        assert all(b[k] == v for k, v in row.items())
        for field in (
            "comparison_window_without_plane_mm2",
            "raw_centerline_without_plane_mm",
            "centerline_gap_outside_explicit_launches_mm",
        ):
            assert b[field] <= a[field] + 1e-7, (row, field, a[field], b[field])
            if a[field] != b[field]:
                row[field] = [a[field], b[field]]
        if len(row) > 3:
            changes.append(row)
    data = {
        "reference_windows": len(next_[windows]),
        "changed_windows": changes,
        "switch_clearances_unchanged": len(next_["switch_to_sensitive_clearance"]),
    }
    (work / "ground.json").write_bytes(rfq.json_bytes(data))


def clearances(board):
    from shapely import LineString, Point, STRtree

    report = {}
    for n in range(1, 7):
        name = f"In{n}.Cu"
        l = board.GetLayerID(name)
        data = []
        for t in board.GetTracks():
            if isinstance(t, pcb.PCB_VIA):
                data.append((t.GetNetname(), Point(xy(t.GetPosition())), pcb.ToMM(t.GetWidth(l)) / 2, "via"))
            elif t.GetLayer() == l:
                data.append(
                    (
                        t.GetNetname(),
                        LineString([xy(t.GetStart()), xy(t.GetEnd())]),
                        pcb.ToMM(t.GetWidth()) / 2,
                        "track",
                    )
                )
        tree = STRtree([g for k, g, r, t in data])
        max_radius = max(v[2] for v in data)
        margin = 0.127
        pairs = defaultdict(list)
        for j, (net, g, r, kind) in enumerate(data):
            if kind != "track":
                continue
            for i in tree.query(g, predicate="dwithin", distance=r + max_radius + margin + 0.12):
                k, h, s, t = data[i]
                if net == k or (t == "track" and i <= j):
                    continue
                pairs[t].append((round(g.distance(h) - r - s, 7), net, k))
        report[name] = {
            t: {"closest_mm_and_nets": min(hits), "pairs_below_5mil": sum(gap < margin for gap, *_ in hits)}
            for t, hits in pairs.items()
        }
    return report


def review(board, prior, files):
    from resvg_py import svg_to_bytes

    bg = "#0d2030"
    views = [
        (4, "CFG1", ("CFG1",), 106.7, 100.3, 5.5),
        (4, "FT_TDI", ("FT_TDI",), 117.95, 83.9, 3.65),
        (3, "USB_EECLK", ("USB_EECLK",), 118.35, 89.55, 4.8),
        (5, "ARM  /  J2_TCK", ("USB_JTAG_ARM", "J2_TCK"), 124.65, 89.3, 4.45),
    ]
    frames = []
    holes = "".join(
        f'<circle cx="{x}" cy="{y}" r="{pcb.ToMM(v.GetDrillValue()) / 2}"/>'
        for v in board.GetTracks()
        if isinstance(v, pcb.PCB_VIA)
        for x, y in [xy(v.GetPosition())]
    )
    for j, (n, caption, nets, x0, y0, w) in enumerate(views):
        x = 26 + j * 398
        frames.append(f'<text x="{x}" y="101" font-size="23">In{n}   /   {caption}</text>')
        key = f"CAM/x61_accel-In{n}_Cu.gbr"
        for i, cam in enumerate([prior, files]):
            plot = rfq.GerberFile.from_string(cam[key].decode("ascii"))
            original = plot.objects
            artwork = str(rfq.Tag("g", list(plot.svg_objects(fg="#60778c", bg=bg))))
            for net, color in zip(nets, ("#ffb65a" if i == 0 else "#4be8ce", "#fb8d9b")):
                plot.objects = [
                    o for o in original if isinstance(o, (rfq.Line, rfq.Flash)) and o.attrs.get(".N") == (net,)
                ]
                artwork += str(rfq.Tag("g", list(plot.svg_objects(fg=color, bg=bg))))
            y = 152 + 444 * i
            label = "After" if i else "Before"
            ink = "#4be8ce" if i else "#ffb65a"
            frames.append(
                f'<text x="{x}" y="{y - 13}" fill="{ink}">{label}</text>'
                f'<svg x="{x}" y="{y}" width="382" height="382" overflow="hidden" viewBox="{x0} {y0} {w} {w}">'
                f'<g transform="scale(1,-1)">{artwork}</g><g fill="{bg}">{holes}</g></svg>'
            )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1628" height="1058">'
        f'<rect width="1628" height="1058" fill="{bg}"/><g font-family="Segoe UI" font-size="21" fill="#e4eef8">'
        '<text x="26" y="46" font-size="32" font-weight="bold">X61   /   A3 NTC     Inner-layer routing</text>'
        '<text x="842" y="45">Gerber readback   /   CAD drill overlay   /   Same scale in each column</text>'
        + "".join(frames)
        + '<text x="26" y="1022">4 mil minimum inner trace</text>'
        '<text x="424" y="1022">6.32 mm open stub removed</text>'
        '<text x="822" y="1022">EEPROM clock branch retained</text>'
        '<text x="1220" y="1022" fill="#fb8d9b">J2_TCK shown in pink</text></g></svg>'
    )
    return svg_to_bytes(svg_string=svg, width=2442)


def finalize(cli, work, output, source):
    import subprocess
    import sys

    with ZipFile(work / "checked.zip") as archive:
        files = {k: archive.read(k) for k in archive.namelist()}
    with ZipFile(source) as archive:
        prior = {k: archive.read(k) for k in archive.namelist() if k.startswith("CAM/")}
        assert archive.read(rfq.PCB) == (work / "previous.kicad_pcb").read_bytes()
    path = work / "base" / rfq.PCB
    assert files[rfq.PCB] == path.read_bytes()
    board = pcb.LoadBoard(str(path))
    report = json.loads(files["Checks/A3-NTC-inner-width.json"])
    report["environment"] = json.loads((work / "ground.json").read_bytes())
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["inner_spacing"] = clearances(board)
    for layer, margins in report["inner_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (layer, kind, dist)
    files["Drawings/A3-NTC-inner-width.png"] = review(board, prior, files)
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {"layer": layer, "threshold": key, "segments": info[key]["segments"], "total mm": info[key]["mm"]}
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    files["Checks/A3-NTC-inner-width.json"] = rfq.json_bytes(report)
    candidate = work / "candidate.zip"
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("render_a3_ntc_review.py")), candidate, output, "--cli", cli],
        check=True,
    )
    with ZipFile(source) as previous, ZipFile(output) as updated:
        for name in (
            "Checks/A3-NTC-C2-drill-web.csv",
            "Checks/A3-NTC-C2-section-samples.csv",
            "CAM/A3-NTC.ipc",
            "CAM/A3-via-in-pad.csv",
            f"Coupon/{rfq.NAME}.zip",
        ):
            assert previous.read(name) == updated.read(name), name
        assert updated.testzip() is None
    print("Verified copper coverage, widths, fill, and IPC", flush=True)


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cli", type=Path, default=Path("C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"))
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    source, work, output = [p.resolve() for p in (args.baseline, args.work, args.output)]
    assert source != output
    work.mkdir(parents=True)
    native(args.cli, source, work)
    validate(args.cli, work, args.step_python, source)
    environment(work)
    dc_compare(work)
    finalize(args.cli, work, output, source)
