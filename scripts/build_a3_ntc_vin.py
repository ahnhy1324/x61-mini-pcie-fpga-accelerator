"""Redraw A3 NTC protected input copper around fixed pads, vias and high-speed pairs."""

import itertools
import json
import math
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_signal_drills as drills
import clean_a3_ntc_overlaps as clean
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from audit_card_environment import polyset, xy
from build_a3_ntc_inner_width import extract
from build_a3_ntc_outer_width import clearances, environment
from check_a3_ntc_routes import HIGH_SPEED, high_speed
from route_card_a3 import fill_zones_guarded, pad_keys
from shape_a3_ntc_aux_feed import coordinates, load_source, octilinear
from shapely import Polygon, union_all
from shapely.affinity import scale

# Absolute KiCad coordinates in mm, in board view even on B.Cu.
VIN = "VIN_PROTECTED"
LANDS = [
    (
        3,
        "monitor bypass",
        [
            (100.52, 105.63),
            (100.75, 105.4),
            (101.53, 105.4),
            (101.71, 105.58),
            (101.71, 110.07),
            (101.16, 110.62),
            (100.52, 110.62),
        ],
    ),
    (
        "B",
        "output pad",
        [
            (123.12, 107.65),
            (123.72, 107.65),
            (125.42, 109.35),
            (126.46, 109.35),
            (126.75, 109.64),
            (126.75, 110.18),
            (126.45, 110.18),
            (126.04, 109.77),
            (124.58, 109.77),
            (123.12, 108.31),
        ],
    ),
    (
        3,
        "central supply",
        [
            (106.42, 94.38),
            (106.9, 93.90),
            (108.48, 93.90),
            (110.57, 95.99),
            (111.93, 95.99),
            (113.81, 94.11),
            (114.73, 94.11),
            (115.21, 94.59),
            (115.21, 97.67),
            (116.77, 99.23),
            (118.40, 99.23),
            (119.26, 98.37),
            (119.26, 96.50),
            (119.56, 96.20),
            (120.25, 96.20),
            (120.25, 97.60),
            (121.04, 98.39),
            (121.04, 99.14),
            (124.02, 102.12),
            (124.02, 104.02),
            (124.45, 104.45),
            (124.45, 107.62),
            (123.84, 108.23),
            (122.41, 108.23),
            (122.1, 108.54),
            (119.89, 108.54),
            (119.21, 107.86),
            (118.86, 107.86),
            (118.29, 108.43),
            (117.95, 108.43),
            (117.73, 108.21),
            (117.73, 108.00),
            (118.69, 107.04),
            (119.59, 107.04),
            (120.24, 107.69),
            (121.82, 107.69),
            (122.16, 107.35),
            (123.11, 107.35),
            (123.36, 107.1),
            (123.36, 105.16),
            (122.35, 104.15),
            (122.35, 102.82),
            (120.04, 100.51),
            (120.04, 99.44),
            (119.44, 99.44),
            (118.93, 99.95),
            (117.58, 99.95),
            (117.03, 100.5),
            (115.54, 100.5),
            (115.24, 100.2),
            (115.24, 99.1),
            (113.27, 97.13),
            (112.88, 97.13),
            (112.5, 97.51),
            (110.46, 97.51),
            (108.1, 95.15),
            (106.6, 95.15),
            (106.42, 94.97),
            (105.47, 94.97),
            (104.19, 96.25),
            (101.88, 96.25),
            (101.72, 96.41),
            (101.72, 98.17),
            (102.78, 99.23),
            (102.78, 99.56),
            (101.47, 100.87),
            (101.10, 100.87),
            (101.10, 99.66),
            (101.24, 99.52),
            (101.24, 98.87),
            (100.98, 98.61),
            (100.98, 97.09),
            (100.54, 96.65),
            (100.54, 95.34),
            (101.08, 94.80),
            (103.85, 94.80),
            (104.82, 93.83),
            (106.2, 93.83),
            (106.42, 94.05),
        ],
    ),
    (
        3,
        "output capacitor",
        [
            (119.88, 114.83),
            (120.10, 114.61),
            (120.65, 114.61),
            (123.08, 112.18),
            (126.79, 112.18),
            (126.79, 112.58),
            (126.18, 113.19),
            (123.48, 113.19),
            (120.76, 115.91),
            (120.16, 115.91),
            (119.88, 115.63),
        ],
    ),
    (
        3,
        "buck inputs",
        [
            (105.91, 78.61),
            (107.06, 78.61),
            (108.16, 79.71),
            (114.75, 79.71),
            (115.46, 79.0),
            (116.0, 79.0),
            (116.46, 79.46),
            (123.84, 79.46),
            (125.83, 77.47),
            (127.57, 77.47),
            (128.1, 78.0),
            (128.1, 78.38),
            (127.23, 78.38),
            (125.49, 80.12),
            (124.85, 80.12),
            (124.17, 80.80),
            (120.85, 80.8),
            (120.56, 81.09),
            (114.4, 81.09),
            (114.2, 80.89),
            (111.0, 80.89),
            (110.49, 81.40),
            (110.49, 83.06),
            (110.12, 83.43),
            (110.12, 84.1),
            (110.72, 84.70),
            (110.72, 85.32),
            (110.51, 85.53),
            (110.04, 85.53),
            (109.35, 84.84),
            (109.35, 83.47),
            (108.97, 83.09),
            (108.97, 81.50),
            (107.20, 79.73),
            (106.18, 79.73),
            (105.91, 79.46),
        ],
    ),
    # In5 main path. Leave the right edge clear of USB_CC_HIGH_N, the left of USB_MAIN_EN.
    (
        5,
        "buck trunk",
        [
            (109.82, 84.68),
            (110.05, 84.45),
            (111.12, 84.45),
            (111.36, 84.69),
            (111.36, 86.68),
            (110.77, 87.27),
            (110.77, 88.88),
            (109.22, 90.43),
            (108.37, 90.43),
            (108.37, 93.12),
            (106.91, 94.58),
            (106.58, 94.58),
            (106.58, 94.16),
            (107.18, 93.56),
            (107.18, 90.46),
            (108.21, 89.43),
            (108.21, 88.35),
            (109.68, 86.88),
            (109.68, 86.06),
            (109.82, 85.92),
        ],
    ),
]
REPLACE = [
    (
        5,
        "USB_MAIN_EN",
        (109.6, 83.375),
        (109.225, 87.35),
        [(109.6, 83.375), (109.6, 85.82), (109.47, 85.95), (109.47, 87.105), (109.225, 87.35)],
        0.1016,
    ),
    ("F", VIN, (101.65, 99.4), (102.35, 99.3), [(101.65, 99.4), (102.25, 99.4), (102.35, 99.3)], 0.55),
    ("F", VIN, (106.6, 79.725), (106.3, 79.075), [(106.6, 79.725), (106.6, 79.375), (106.3, 79.075)], 0.55),
    ("F", VIN, (116.1, 80.225), (115.75, 79.325), [(116.1, 80.225), (115.75, 79.875), (115.75, 79.325)], 0.5),
    (
        "B",
        VIN,
        (126.6, 111.05),
        (123.412499, 107.85),
        [
            (126.6, 111.05),
            (126.6, 109.74),
            (126.41, 109.55),
            (124.69, 109.55),
            (123.412499, 108.272499),
            (123.412499, 107.85),
        ],
        0.28,
    ),
    (
        5,
        "USB_EECS",
        (117.408333, 79.6),
        (111.375, 85.3),
        [(117.408333, 79.6), (111.708333, 85.3), (111.375, 85.3)],
        0.1016,
    ),
]
REMOVE = [("F", (116.1, 80.225), (116.495, 80.225)), (5, (106.9, 94.35), (110.31, 85.05))]


def stage(work, source):
    path, project, settings, b = load_source(work, source)
    fast, pads = high_speed(b), pad_keys(b)
    pcb.KIID.SeedGenerator(106199)

    def drop(n, net, a, d):
        g = [
            t
            for t in b.GetTracks()
            if t.Type() == pcb.PCB_TRACE_T
            and t.GetLayerName() == (f"In{n}.Cu" if isinstance(n, int) else n + ".Cu")
            and t.GetNetname() == net
        ]
        for t in extract(g, [a, d]):
            b.Delete(t)

    for z in list(b.Zones()):
        if z.GetZoneName() in ("VIN_PROTECTED northern feed widening", "VIN_PROTECTED southern feed widening"):
            b.Delete(z)
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() == VIN and t.GetLayer() == pcb.In3_Cu:
            a, d = xy(t.GetStart()), xy(t.GetEnd())
            if not (
                (max(a[0], d[0]) < 101.4 and 100.58 <= min(a[1], d[1]) and max(a[1], d[1]) <= 105.5075)
                or (t.GetWidth() == 160000 and min(a[0], d[0]) > 119)
            ):
                b.Delete(t)
    for n, a, d in REMOVE:
        drop(n, VIN, a, d)
    for n, name, a, d, pts, w in REPLACE:
        drop(n, name, a, d)
        assert pts[0] == a and pts[-1] == d
        octilinear(pts)
        for x, y in itertools.pairwise(pts):
            t = pcb.PCB_TRACK(b)
            t.SetStart(coordinates(x))
            t.SetEnd(coordinates(y))
            t.SetLayer(b.GetLayerID(f"In{n}.Cu" if isinstance(n, int) else n + ".Cu"))
            t.SetWidth(pcb.FromMM(w))
            t.SetLocked(True)
            t.SetNet(b.FindNet(name))
            b.Add(t)
    for n, name, pts in LANDS:
        octilinear(pts + [pts[0]])
        z = pcb.ZONE(b)
        z.SetLayer(b.GetLayerID(f"In{n}.Cu" if isinstance(n, int) else n + ".Cu"))
        z.SetNet(b.FindNet(VIN))
        z.SetZoneName("VIN_PROTECTED " + name)
        z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetMinThickness(200000)
        z.SetLocalClearance(160000)
        z.SetAssignedPriority(3)
        z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in pts:
            outline.Append(pcb.FromMM(x), pcb.FromMM(y))
        b.Add(z)
    assert fast == high_speed(b) and pads == pad_keys(b)
    assert not list(clean.runs(b))
    fill_zones_guarded(b)
    zones = [z for z in b.Zones() if z.GetNetname() == VIN]
    assert len(zones) == len(LANDS) and all(z.GetFilledPolysList(z.GetLayer()).OutlineCount() == 1 for z in zones)
    pcb.SaveBoard(str(path), b)
    project.write_bytes(settings)
    return path


def compare(prior, files, before, board, edits):
    from package_a3_ntc_via_lands import verify_via_flashes

    result = verify_via_flashes(board, files, prior, edits)
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        k = "CAM/x61_accel-" + name.replace(".", "_") + ".gbr"
        old, f1, a = clean.lines_and_regions(prior[k], before, name)
        new, f2, b = clean.lines_and_regions(files[k], board, name)
        assert f1 == f2, name
        assert min(w for _, w, _ in new) >= 101600
        if name.startswith("In"):
            result[name]["region_change_mm2"] = a.symmetric_difference(b).area
            if name not in ("In3.Cu", "In5.Cu"):
                assert old == new and result[name]["region_change_mm2"] < 1e-6
            else:
                assert old != new and result[name]["region_change_mm2"] > 1.0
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
            assert old != new
            result[name]["region_change_mm2"] = a.symmetric_difference(b).area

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
    assert "Checks/A3-NTC-outer-width.json" in files and "Checks/A3-NTC-vin.json" not in files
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
    assert changed == {f"x61_accel-{n}_Cu.gbr" for n in ("F", "B", "In3", "In5")}, changed
    rfq.refresh_cam(files, old, work / "base/cam")
    board, before = [pcb.LoadBoard(str(p)) for p in (path, previous)]
    angles = [{r["id"] for r in rfq.off_angle_tracks(b, 0.002)} for b in (before, board)]
    assert angles[1] < angles[0] and not list(rfq.sharp_track_joins(board))
    edits = []
    assert not any(
        v["net"].split("/")[-1] not in HIGH_SPEED and v["width_mm"] <= 0.127
        for v in rfq.off_angle_tracks(board, 0.002)
    )
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": [
            {
                "layer": board.GetLayerName(z.GetLayer()),
                "name": z.GetZoneName(),
                "filled_mm2": polyset(z.GetFilledPolysList(z.GetLayer())).area,
                "connected_outlines": z.GetFilledPolysList(z.GetLayer()).OutlineCount(),
            }
            for z in board.Zones()
            if z.GetNetname() == VIN
        ],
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
    prior, revised = result["ring_screen"]
    for field in ("additional_tool_diameter_um", "via_annular_ring", "via_annular_ring_finished_outer_bore"):
        assert prior[field] == revised[field], field
    gap = "minimum_inner_hole_to_foreign_copper_mm"
    assert revised[gap] >= prior[gap], (prior, revised)
    for a, b in zip(prior["inner_hole_to_foreign_copper"], revised["inner_hole_to_foreign_copper"], strict=True):
        assert a["minimum_gap_mm"] == b["minimum_gap_mm"]
        assert b["count"] <= a["count"] and b["type_vii_count"] <= a["type_vii_count"], (a, b)
    print("Hole screen", revised, flush=True)
    files["Checks/A3-NTC-vin.json"] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def validate(cli, work, step_python, source):

    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    report = json.loads(files["Checks/A3-NTC-vin.json"])
    report.update(drills.refill_check(cli, work, path, files))
    files[drills.STEP], report["step"] = drills.export_models(cli, work, step_python, source, changed_drills=0)
    files["Checks/A3-NTC-vin.json"] = rfq.json_bytes(report)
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
            if p.GetNetname() == "CORE_1V1" and p.GetParentFootprint().GetReference() == "U1"
        )
        assert len(pins) == 20
        for net, sources, targets, loads in (
            (
                "CORE_1V1",
                [("L2", "2")],
                [*pins, ("FB3", "1"), ("FB4", "1"), ("FB5", "1")],
                [0.5 / 20] * 20 + [0.1] * 3,
            ),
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


def review(board, prior, files, before):
    def selected_zone(o):
        if not isinstance(o, rfq.Region) or fill.is_empty:
            return False
        region = Polygon(o.outline).buffer(0)
        return fill.covers(region.representative_point())

    from resvg_py import svg_to_bytes

    bg = "#0d2030"
    views = [
        ("B", "U2 to C20", (VIN,), 122, 106.7, 6.3),
        ("In3", "Across U1", (VIN, "CORE_1V1"), 105.85, 90.95, 15.25),
        ("In5", "Buck feed", (VIN, "USB_EECS"), 104.2, 82.4, 13.4),
        ("In3", "U3 / U4 inputs", (VIN,), 104.78, 76.08, 12.5),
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
        frames.append(f'<text x="{x}" y="101" font-size="23">{n}   /   {caption}</text>')
        key = f"CAM/x61_accel-{n}_Cu.gbr"
        for i, cam in enumerate([prior, files]):
            plot = rfq.GerberFile.from_string(cam[key].decode("ascii"))
            original = plot.objects
            artwork = str(rfq.Tag("g", list(plot.svg_objects(fg="#60778c", bg=bg))))
            for net, color in zip(nets, ("#ffb65a" if i == 0 else "#4be8ce", "#fb8d9b")):
                brd = board if i else before
                layer = brd.GetLayerID(n + ".Cu")
                fill = scale(
                    union_all(
                        [
                            polyset(z.GetFilledPolysList(layer))
                            for z in brd.Zones()
                            if z.GetNetname() == net and z.IsOnLayer(layer)
                        ]
                    ),
                    yfact=-1,
                    origin=(0, 0),
                )
                plot.objects = [
                    o
                    for o in original
                    if (isinstance(o, (rfq.Line, rfq.Flash)) and o.attrs.get(".N") == (net,)) or selected_zone(o)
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
        '<text x="26" y="46" font-size="32" font-weight="bold">X61   /   A3 NTC     Protected 3.3 V distribution</text>'
        '<text x="842" y="45">Gerber readback   /   CAD drill overlay   /   Same scale in each column</text>'
        + "".join(frames)
        + '<text x="26" y="1022">Output pad and reservoir</text>'
        '<text x="424" y="1022">CORE_1V1 shown in pink</text>'
        '<text x="822" y="1022">USB_EECS shown in pink </text>'
        '<text x="1220" y="1022">Input copper on In3</text></g></svg>'
    )
    return svg_to_bytes(svg_string=svg, width=2442)


from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from shapely import Point


def throat(files, terminal_window, extra=()):
    """Largest circular probe crossing each drilled path. Use Gerber, including regions.
    The fixed 0.50 mm center window excludes the immediate hole entry.
    With a None window the probe edge must come within 0.12 mm of the endpoint.
    """
    holes = union_all([d for d, _ in drill_data(files)])
    out = []
    for layer, spans in [
        ("B", [("U2.6 to C20.1", (126.60, 110.16), (123.412499, 108.55))]),
        (
            "In3",
            [
                ("output via to R167 via", (123.412499, 107.85), (115.8, 100.0)),
                ("R167 via to U20 via", (115.8, 100.0), (106.9, 94.35)),
                ("R32 via to C7 via", (110.31, 85.05), (106.3, 79.075)),
                ("R32 via to C11 via", (110.31, 85.05), (115.75, 79.325)),
                ("R32 via to C16 via", (110.31, 85.05), (124.9, 79.725)),
            ],
        ),
        ("In5", [("U20 via to R32 via", (106.9, 94.35), (110.31, 85.05))]),
        *extra,
    ]:
        plot = GerberFile.from_string(files.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode("ascii"))
        copper = list(pieces(union_all([shape(o) for o in plot.objects]).difference(holes)))
        for name, a, b in spans:
            src, dst = (Point(x, -y) for x, y in (a, b))
            (part,) = [p for p in copper if p.distance(src) < 0.12 and p.distance(dst) < 0.12]

            def through(diameter, src=src, dst=dst, part=part):
                limit = terminal_window if terminal_window is not None else diameter / 2 + 0.12
                return any(
                    p.distance(src) <= limit and p.distance(dst) <= limit
                    for p in pieces(part.buffer(-diameter / 2, quad_segs=32))
                )

            lo, hi = 0, 2
            assert through(lo) and not through(hi)
            for _ in range(15):
                mid = (lo + hi) / 2
                if through(mid):
                    lo = mid
                else:
                    hi = mid
            out.append(
                {"layer": layer + ".Cu", "segment": name, "start_mm": a, "end_mm": b, "corridor_mm": round(lo, 4)}
            )
    return out


def layer_vias(files, board):
    """Group plated via centers through a single Gerber layer, with no vertical paths."""
    from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
    from shapely import Point, STRtree

    holes = union_all([d for d, _ in drill_data(files)])
    vias = [t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)]
    result = {}
    for layer in ["B", "In3", "In5", "F"]:
        plot = GerberFile.from_string(files.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode("ascii"))
        copper = list(pieces(union_all([shape(o) for o in plot.objects]).difference(holes)))
        tree = STRtree(copper)
        groups = {}
        for t in vias:
            x, y = xy(t.GetPosition())
            # Sample inside the annulus after subtracting the rounded Excellon hole.
            p = Point(x + pcb.ToMM(t.GetDrillValue()) / 2 + 0.012, -y)
            (i,) = tree.query(p, predicate="within")
            groups.setdefault(i, []).append((t.GetNetname(), x, y))
        result[layer] = sorted(sorted(g) for g in groups.values())
    return result


def retain_groups(source, candidate, board):
    with ZipFile(source) as old, ZipFile(candidate) as new:
        a, b = [layer_vias(f, board) for f in (old, new)]
    report = {}
    for layer in a:
        revised = {v: i for i, g in enumerate(b[layer]) for v in g}
        lost = [g for g in a[layer] if len({revised[v] for v in g}) != 1]
        assert not lost, (layer, lost)
        report[layer] = {"previous": len(a[layer]), "revised": len(b[layer]), "split_groups": len(lost)}
        if layer == "In3":
            report[layer]["core_via_groups_mm"] = [g for g in b[layer] if g[0][0] == "CORE_1V1"]
    return report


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
    report = json.loads(files["Checks/A3-NTC-vin.json"])
    report["environment"] = json.loads((work / "ground.json").read_bytes())
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert len(report["dc_85C"]) == 2
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["single_layer_via_groups"] = retain_groups(source, work / "checked.zip", board)
    report["corridors"] = {}
    with ZipFile(source) as old, ZipFile(work / "checked.zip") as new:
        for name, window in [("center_within_0.50mm", 0.50), ("edge_within_0.12mm", None)]:
            widths = {"previous": throat(old, window), "revised": throat(new, window)}
            for a, b in zip(widths["previous"], widths["revised"], strict=True):
                assert a["segment"] == b["segment"] and b["corridor_mm"] >= a["corridor_mm"], (a, b)
            report["corridors"][name] = widths
    for net, r in report["dc_85C"].items():
        for a, b in zip(r["previous"], r["revised"], strict=True):
            assert a["max_triangle_mm2"] == b["max_triangle_mm2"]
            assert max(a["residual_A"], b["residual_A"]) < 1e-6
            if net == "VIN_PROTECTED":
                assert all(y < x for x, y in zip(a["drop_mV"], b["drop_mV"], strict=True))
    report["outer_spacing"] = clearances(board)
    for layer, margins in report["outer_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (layer, kind, dist)
    files["Drawings/A3-NTC-vin.png"] = review(board, prior, files, pcb.LoadBoard(str(work / "previous.kicad_pcb")))
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {"layer": layer, "threshold": key, "segments": info[key]["segments"], "total mm": info[key]["mm"]}
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    files["Checks/A3-NTC-vin.json"] = rfq.json_bytes(report)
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
