"""Rebuild the west supply edit from the A3 NTC signal-drill RFQ (KiCad Python)."""

from collections import Counter
from itertools import pairwise
import json
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

import build_a3_ntc_signal_drills as drills
import reinforce_a3_ntc_padstacks as rfq
import shape_a3_ntc_west as west
import audit_card_environment as env


def native(cli, source, work):
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert "Checks/A3-NTC-signal-drills.json" in files and "Checks/A3-NTC-west.json" not in files
    previous = work / "previous.kicad_pcb"
    previous.write_bytes(files[rfq.PCB])
    path = rfq.audit_variant(cli, source, work / "base", files, stage_board=west.stage)
    small = work / "small-lot-source.zip"
    small.write_bytes(
        rfq.zip_bytes(
            {k.removeprefix("Small-Lot/"): v for k, v in files.items() if k.startswith("Small-Lot/Hardware/")}
        )
    )
    rfq.audit_variant(cli, small, work / "small-lot", files, stage_board=west.stage, small_lot=True)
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
    edits = json.loads((work / "base/edits.json").read_bytes())
    assert edits == json.loads((work / "small-lot/edits.json").read_bytes())
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": edits["changes"],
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
        "gerber": rfq.verify_copper(board, coppers, old, edits, changed_inner_layers=("In1.Cu", "In6.Cu")),
        "mask": json.loads(files["Checks/A3-NTC-signal-drills.json"])["mask"],
    }
    vias, direct = rfq.via_bores_in_lands(board)
    evidence, added = drills.proximity(files, rfq.records(files[rfq.ALL_VIAS]), direct)
    assert (len(vias), len(direct), len(added)) == (657, 172, 18)
    assert rfq.csv_bytes(list(evidence[0]), evidence) == files["Checks/A3-NTC-mask-gap.csv"]
    drills.electrical_checks(cli, work, path, files, {})
    drills.recalculate(work, path, board, files, result, {}, land_edits=edits["changes"])
    assert len(result["improved_rings_um"]) == len(west.LANDS)
    files["Checks/A3-NTC-west.json"] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def validate(cli, work, step_python, source):
    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    board = pcb.LoadBoard(str(path))
    result = json.loads(files["Checks/A3-NTC-west.json"])
    result.update(drills.refill_check(cli, work, path, files))
    coupon, image = rfq.build_coupon(work / "c2", cli, path, board, files, json.loads(files[rfq.PROCESS]))
    files[f"Coupon/{rfq.NAME}.zip"] = coupon
    files["Drawings/A3-NTC-C2-section-map.png"] = image
    files[drills.STEP], result["step"] = drills.export_models(cli, work, step_python, source, changed_drills=0)
    files["Checks/A3-NTC-west.json"] = rfq.json_bytes(result)
    (work / "checked.zip").write_bytes(rfq.zip_bytes(files))
    print("Coupon, refill and STEP verified", flush=True)


def inspect(board, previous, files, prior):
    from shapely import LineString, Polygon, union_all
    from resvg_py import svg_to_bytes

    def width_summary(b):
        lines = [t for t in b.GetTracks() if west.in_scope(t)]
        return {
            f"In{n}.Cu {net}": [
                pcb.ToMM(t.GetWidth()) for t in lines if t.GetNetname() == net and t.GetLayerName() == f"In{n}.Cu"
            ]
            for n, net, _, _ in west.FEEDS
        }

    stats, frames = {}, []
    bg = "#0d2030"
    before, after = width_summary(previous), width_summary(board)
    expected = Counter(
        (n, net, w, frozenset((a, b))) for n, net, w, points in west.FEEDS for a, b in pairwise(points)
    )
    assert expected == Counter(
        (
            int(t.GetLayerName()[2]),
            t.GetNetname(),
            pcb.ToMM(t.GetWidth()),
            frozenset((west.xy(t.GetStart()), west.xy(t.GetEnd()))),
        )
        for t in board.GetTracks()
        if west.in_scope(t)
    )
    for n, net in sorted({(n, net) for n, net, _, _ in west.FEEDS}):
        title = f"In{n}.Cu {net}"
        layer = board.GetLayerID(f"In{n}.Cu")
        paths = [(w, path) for number, name, w, path in west.FEEDS if (number, name) == (n, net)]
        copper = union_all([LineString(path).buffer(w / 2, quad_segs=64) for w, path in paths])
        pours = [
            env.polyset(z.GetFilledPolysList(layer))
            for z in board.Zones()
            if z.IsOnLayer(layer) and z.GetNetname() == net and z.GetZoneName().startswith(west.PREFIX)
        ]
        assert all(z.geom_type == "Polygon" and copper.intersection(z).area > 0.01 for z in pours)
        copper = union_all([copper, *pours])
        assert copper.geom_type == "Polygon" and not copper.interiors
        foreign = [t for t in [*board.GetPads(), *board.GetTracks()] if t.GetNetname() != net]
        other = [env.positive_copper(t, layer) for t in foreign if t.IsOnLayer(layer)]
        other.extend(
            env.polyset(z.GetFilledPolysList(layer))
            for z in board.Zones()
            if z.IsOnLayer(layer) and not z.GetIsRuleArea() and z.GetNetname() != net
        )
        gap = min(copper.distance(g) for g in other if not g.is_empty)
        hole = min(copper.distance(g) for t in foreign if not (g := env.drill_geometry(t)).is_empty)
        assert gap >= (0.13 if pours else 0.099999), (title, gap)
        assert hole >= (0.23 if pours else 0.199999), (title, hole)
        assert len(set(after[title])) == 1
        stats[title] = {
            "segments": [len(before[title]), len(after[title])],
            "previous_widths_mm": sorted(set(before[title])),
            "width_mm": after[title][0],
            "pours": len(pours),
            "foreign_gap_mm": round(gap, 6),
            "foreign_drill_gap_mm": round(hole, 6),
            "area_mm2": round(copper.area, 6),
        }

    views = {
        2: (36, 269, "99.98 80.55 5.85 20.50"),
        4: (636, 232, "99.98 75.15 3.65 14.6"),
        5: (1170, 232, "99.98 75.15 3.65 14.6"),
    }
    detected, regions = Counter(), {}
    for n in range(1, 7):
        layer = board.GetLayerID(f"In{n}.Cu")
        name = f"CAM/x61_accel-In{n}_Cu.gbr"
        for i, (cam, b) in enumerate(((prior, previous), (files, board))):
            plot = rfq.GerberFile.from_string(cam[name].decode("ascii"))
            assert plot.file_attrs[".FileFunction"][:2] == ("Copper", f"L{n + 1}")
            original = plot.objects
            shapes = []
            for o in original:
                assert o.unit == rfq.MM and o.polarity_dark
                if isinstance(o, rfq.Region):
                    assert not any(o.arc_centers)
                    shapes.append((o, Polygon([(x, -y) for x, y in o.outline]).buffer(0)))
                if i and isinstance(o, rfq.Line):
                    key = (
                        n,
                        o.attrs.get(".N", ("",))[0],
                        o.aperture.diameter,
                        frozenset(((o.x1, -o.y1), (o.x2, -o.y2))),
                    )
                    if key in expected:
                        detected[key] += 1
            if i:
                solid = union_all(
                    [
                        env.polyset(z.GetFilledPolysList(layer))
                        for z in b.Zones()
                        if z.IsOnLayer(layer) and not z.GetIsRuleArea()
                    ]
                )
                delta = solid.symmetric_difference(union_all([p for _, p in shapes])).area
                assert delta < 1e-6, (n, delta)
                regions[f"In{n}.Cu"] = {"regions": len(shapes), "difference_mm2": delta}
            if n not in views:
                continue
            start, w, view = views[n]
            x = start + (w + 18) * i
            context = str(rfq.Tag("g", list(plot.svg_objects(fg="#758a9d", bg=bg))))
            for net, color in ((west.RAW, "#ffb15b"), (west.USB, "#42dbce")):
                zone = union_all(
                    [
                        env.polyset(z.GetFilledPolysList(layer))
                        for z in b.Zones()
                        if z.GetNetname() == net and z.IsOnLayer(layer)
                    ]
                )
                plot.objects = [
                    o for o in original if isinstance(o, (rfq.Line, rfq.Flash)) and o.attrs.get(".N") == (net,)
                ]
                plot.objects.extend(o for o, p in shapes if p.intersection(zone).area > 1e-8)
                context += str(rfq.Tag("g", list(plot.svg_objects(fg=color, bg=bg))))
            marks = "".join(
                f'<circle cx="{a}" cy="{c}" r=".267"/>' for (a, c), v in west.LANDS.items() if n in v[3]
            )
            holes = "".join(
                f'<circle cx="{a}" cy="{c}" r="{pcb.ToMM(v.GetDrillValue()) / 2}"/>'
                for v in b.GetTracks()
                if isinstance(v, pcb.PCB_VIA)
                for a, c in [west.xy(v.GetPosition())]
            )
            caption = "Revised" if i else "Previous"
            frames.append(
                f'<text x="{x}" y="131" font-size="24">In{n}.Cu   /   {caption}</text>'
                f'<svg x="{x}" y="158" width="{w}" height="943" viewBox="{view}" overflow="hidden">'
                f'<g transform="scale(1,-1)">{context}</g><g fill="{bg}">{holes}</g>'
                f'<g stroke="#fff7ca" stroke-width=".016" fill="none">{marks}</g></svg>'
            )
    assert expected == detected, (expected - detected, detected - expected)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1688" height="1170">'
        f'<rect width="1688" height="1170" fill="{bg}"/><g font-family="Segoe UI" fill="#eef6ff" font-size="22">'
        '<text x="36" y="46" font-size="32" font-weight="bold">A3 NTC   /   West power paths</text>'
        '<text x="36" y="82" fill="#ffb15b">RAW_2V5</text><text x="194" y="82" fill="#42dbce">USB_MAIN_3V3</text>'
        '<text x="440" y="82" fill="#fff7ca">Circles mark enlarged lands in view</text>'
        '<text x="1180" y="82">Gerber readback with CAD bore overlay</text>'
        + "".join(frames)
        + '<text x="36" y="1145">Trace widths   /   0.25 mm and 0.20 mm</text>'
        '<text x="636" y="1145">0.28 mm with two pours</text>'
        '<text x="1170" y="1145">0.28 mm with two pours</text></g></svg>'
    )
    return {"routes": stats, "cam_segments": detected.total(), "inner_fills": regions}, svg_to_bytes(
        svg_string=svg, width=2110
    )


def ground(a, b):
    rows = []
    for field in (
        "switch_to_sensitive_clearance",
        "kelvin_sense_paths",
        "connector_to_esd_paths",
        "local_ground_returns",
        "selected_signal_group_clearances",
    ):
        assert a[field] == b[field], field
    for u, v in zip(a["sensitive_reference_plane_windows"], b["sensitive_reference_plane_windows"], strict=True):
        keys = ("net", "signal_layer", "reference_layer")
        assert all(u[k] == v[k] for k in keys)
        row = {k: v[k] for k in keys}
        for k in [
            "comparison_window_without_plane_mm2",
            "raw_centerline_without_plane_mm",
            "centerline_gap_outside_explicit_launches_mm",
        ]:
            assert v[k] <= u[k] + 1.1e-7, (row, k, u[k], v[k])
            if u[k] != v[k]:
                row[k] = [u[k], v[k]]
        if len(row) > len(keys):
            rows.append(row)
    for u, v in zip(a["saved_ground_planes"], b["saved_ground_planes"], strict=True):
        assert u["layer"] == v["layer"]
        assert v["positive_ground_copper_regions"] <= u["positive_ground_copper_regions"]
        assert v["positive_ground_copper_area_mm2"] >= u["positive_ground_copper_area_mm2"]
    return {
        "reference_windows": len(b["sensitive_reference_plane_windows"]),
        "changed_windows": rows,
        "switch_clearances_unchanged": len(b["switch_to_sensitive_clearance"]),
        "planes": [a["saved_ground_planes"], b["saved_ground_planes"]],
    }


def finish(cli, source, work, output):
    import subprocess
    import sys
    from io import BytesIO

    with ZipFile(work / "checked.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    with ZipFile(source) as archive:
        prior = {name: archive.read(name) for name in archive.namelist() if name.startswith("CAM/")}
        assert archive.read(rfq.PCB) == (work / "previous.kicad_pcb").read_bytes()
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    result = json.loads(files["Checks/A3-NTC-west.json"])
    stats, files["Drawings/A3-NTC-west.png"] = inspect(
        pcb.LoadBoard(str(path)), pcb.LoadBoard(str(work / "previous.kicad_pcb")), files, prior
    )
    result.update(stats)
    result["environment"] = ground(rfq.audit_environment(work / "previous.kicad_pcb"), rfq.audit_environment(path))
    result["dc"] = json.loads((work / "dc.json").read_bytes())
    coupon = f"Coupon/{rfq.NAME}.zip"
    with ZipFile(BytesIO(files[coupon])) as archive:
        contents = {k: archive.read(k) for k in archive.namelist()}
    contents["START-HERE.md"] = (rfq.ROOT / "docs/manufacturing/a3-ntc-c2-via-microsection.md").read_bytes()
    files[coupon] = rfq.zip_bytes(contents)
    files["Checks/A3-NTC-west.json"] = rfq.json_bytes(result)
    temp = work / "candidate.zip"
    temp.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("render_a3_ntc_review.py")), temp, output, "--cli", cli],
        check=True,
    )
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        remaining = rfq.records(archive.read("Checks/A3-NTC-Type-VII-ring-screen.csv"))
        assert len(remaining) == result["original_fills_still_below"] == 36
        assert {tuple(r["xy_mm"]) for r in result["changes"]}.isdisjoint(
            (float(t["CAD X mm"]), float(t["CAD Y mm"])) for t in remaining
        )
    print("West plots and full package verified", flush=True)


if __name__ == "__main__":
    import argparse
    import subprocess
    import sys

    if not __debug__:
        raise RuntimeError("Run with validation assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--step-python", type=Path, required=True)
    parser.add_argument("--cli", type=Path, default=Path("C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"))
    args = parser.parse_args()
    source, work, output = [p.resolve() for p in (args.baseline, args.work, args.output)]
    assert source != output
    work.mkdir(parents=True)
    native(args.cli, source, work)
    validate(args.cli, work, args.step_python, source)
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("check_a3_ntc_west_dc.py")),
            work / "previous.kicad_pcb",
            work / "base" / rfq.PCB,
            work / "dc.json",
        ],
        check=True,
    )
    finish(args.cli, source, work, output)
