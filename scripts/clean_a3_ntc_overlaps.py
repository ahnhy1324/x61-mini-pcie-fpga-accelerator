"""Remove reviewed, collinear, redundant A3 NTC strokes without moving copper."""

import math
import json
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

import build_a3_ntc_signal_drills as drills
import reinforce_a3_ntc_padstacks as rfq
from shapely import LineString, union_all, Polygon
from shape_a3_ntc_aux_feed import load_source
from route_card_a3 import fill_zones_guarded, pad_keys
from check_a3_ntc_routes import high_speed

# Limit the pass to these reviewed layer/net groups. All computations in integral nm.
REVIEWED = {
    "F.Cu": {"/power/FB_U3", "CORE_1V1", "GND", "IO_1V8", "PG_AUX", "PG_IO", "USB_CC_HIGH_N", "USB_VBUS_5V"},
    "B.Cu": {
        "GND",
        "SELECTED_3V3",
        "SLOT_3V3",
        "USB_CC2",
        "USB_CC_HIGH_N",
        "USB_MAIN_3V3",
        "USB_TDO_1V8",
        "USB_VBUS_5V",
    },
    "In2.Cu": {"RAW_2V5"},
}


def runs(board):
    groups = defaultdict(list)
    for t in board.GetTracks():
        if t.Type() != pcb.PCB_TRACE_T:
            continue
        a, z = sorted((tuple(t.GetStart()), tuple(t.GetEnd())))
        x, y = z[0] - a[0], z[1] - a[1]
        divisor = math.gcd(x, y)
        assert divisor
        x, y = x // divisor, y // divisor
        groups[t.GetLayerName(), t.GetNetname(), x, y, x * a[1] - y * a[0]].append((a, z, t.GetWidth(), t))
    for key, lines in groups.items():
        pairs = sum(max(a, c) < min(b, d) for i, (a, b, _, _) in enumerate(lines) for c, d, _, _ in lines[i + 1 :])
        if pairs:
            yield key, lines, pairs


def stage(work, source):
    path, project, settings, b = load_source(work, source)
    fast, pads = high_speed(b), pad_keys(b)
    history = []
    (stub,) = [t for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T and t.GetStart() == t.GetEnd()]
    point = tuple(stub.GetStart())
    assert stub.GetNetname() == "VIN_PROTECTED" and point == (115800000, 100000000) and stub.GetLayer() == pcb.B_Cu
    (via,) = [t for t in b.GetTracks() if isinstance(t, pcb.PCB_VIA) and tuple(t.GetPosition()) == point]
    assert via.GetNetname() == stub.GetNetname() and via.GetWidth(pcb.B_Cu) > stub.GetWidth()
    history.append(
        {
            "layer": "B.Cu",
            "net": stub.GetNetname(),
            "before_nm": [point, point],
            "width_nm": stub.GetWidth(),
            "after_nm": [],
        }
    )
    b.Delete(stub)
    groups = list(runs(b))
    assert len(groups) == 31 and sum(n for _, _, n in groups) == 40
    for (layer, net, *_), lines, _ in groups:
        assert net in REVIEWED[layer]
        # A coincident stroke may be invisible in the Gerber. Retain the widest
        # conductor, clipping narrower centerlines only at existing endpoints.
        retained = []
        for a, z, width, t in sorted(lines, key=lambda r: (-r[2], -math.dist(*r[:2]), r[3].m_Uuid.AsString())):
            fragments = [(a, z)]
            for c, d in retained:
                clipped = []
                for start, end in fragments:
                    if end <= c or start >= d:
                        clipped.append((start, end))
                    else:
                        if start < c:
                            clipped.append((start, c))
                        if end > d:
                            clipped.append((d, end))
                fragments = clipped
            assert len(fragments) <= 1
            retained.extend(fragments)
            if fragments == [(a, z)]:
                continue
            history.append(
                {"layer": layer, "net": net, "before_nm": [a, z], "width_nm": width, "after_nm": fragments}
            )
            if not fragments:
                b.Delete(t)
            else:
                start, end = fragments[0]
                if tuple(t.GetStart()) == z:
                    start, end = end, start
                t.SetStart(pcb.VECTOR2I(*start))
                t.SetEnd(pcb.VECTOR2I(*end))
    assert not list(runs(b))
    assert fast == high_speed(b) and pads == pad_keys(b)
    fill_zones_guarded(b)
    pcb.SaveBoard(str(path), b)
    project.write_bytes(settings)
    (work / "removed.json").write_bytes(rfq.json_bytes(history))
    return path


def lines_and_regions(data, b, layer):
    plot = rfq.GerberFile.from_string(data.decode("ascii"))
    lines, flashes, regions = Counter(), Counter(), []

    def key(net, diameter, a, z):
        return (
            net,
            round(diameter * 1e6),
            tuple(sorted((tuple(round(x * 1e6) for x in a), tuple(round(x * 1e6) for x in z)))),
        )

    for o in plot.objects:
        assert o.polarity_dark and o.unit == rfq.MM
        if isinstance(o, rfq.Line):
            lines[key(o.attrs[".N"][0], o.aperture.diameter, (o.x1, -o.y1), (o.x2, -o.y2))] += 1
        elif isinstance(o, rfq.Flash):
            flashes[repr(o)] += 1
        else:
            assert isinstance(o, rfq.Region) and not any(o.arc_centers)
            regions.append(Polygon(o.outline).buffer(0))
    expected = Counter(
        (t.GetNetname(), t.GetWidth(), tuple(sorted((tuple(t.GetStart()), tuple(t.GetEnd())))))
        for t in b.GetTracks()
        if t.Type() == pcb.PCB_TRACE_T and t.GetLayerName() == layer
    )
    assert lines == expected
    return lines, flashes, union_all(regions)


def compare(prior, files, before, board):
    result = {}
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        k = "CAM/x61_accel-" + name.replace(".", "_") + ".gbr"
        old, f1, a = lines_and_regions(prior[k], before, name)
        new, f2, b = lines_and_regions(files[k], board, name)
        assert f1 == f2
        zone_delta = a.symmetric_difference(b).area
        assert zone_delta < 1e-5, (name, zone_delta)
        nets = {n for n, w, p in (old - new) + (new - old)}

        def shapes(counts, net):
            return union_all(
                [
                    LineString([(x / 1e6, y / 1e6) for x, y in points]).buffer(w / 2e6, quad_segs=128)
                    for n, w, points in counts
                    if n == net and points[0] != points[1]
                ]
            )

        diff = {net: shapes(old, net).symmetric_difference(shapes(new, net)).area for net in sorted(nets)}
        assert max(diff.values(), default=0) < 1e-8, (name, diff)

        def widths(threshold):
            lines = [(w, v) for _, w, v in new.elements() if w < threshold]
            return {"segments": len(lines), "mm": round(sum(math.dist(*v) / 1e6 for w, v in lines), 6)}

        result[name] = {
            "strokes": [old.total(), new.total()],
            "via_and_pad_flashes": f1.total(),
            "below_4_mil": widths(101600),
            "below_5_mil": widths(127000),
            "region_difference_mm2": zone_delta,
            "stroke_difference_mm2": diff,
        }
    return result


def native(cli, source, work):
    with ZipFile(source) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert "Checks/A3-NTC-west.json" in files and "Checks/A3-NTC-overlap.json" not in files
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
    assert changed == {f"x61_accel-{n}_Cu.gbr" for n in ("In2", "F", "B")}, changed
    rfq.refresh_cam(files, old, work / "base/cam")
    board, before = [pcb.LoadBoard(str(p)) for p in (path, previous)]
    angles = [{r["id"] for r in rfq.off_angle_tracks(b, 0.002)} for b in (before, board)]
    assert angles[1] == angles[0] and not list(rfq.sharp_track_joins(board))
    edits = json.loads((work / "base/removed.json").read_bytes())
    assert len(edits) == 36 and not list(runs(board))
    coppers = {k: files[k] for k in old if k.endswith("_Cu.gbr")}
    result = {
        "changes": edits,
        "overlapping_pairs": [40, 0],
        "zero_length_tracks": [1, 0],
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
        "gerber": compare(old, coppers, before, board),
        "mask": json.loads(files["Checks/A3-NTC-signal-drills.json"])["mask"],
    }
    vias, direct = rfq.via_bores_in_lands(board)
    evidence, added = drills.proximity(files, rfq.records(files[rfq.ALL_VIAS]), direct)
    assert (len(vias), len(direct), len(added)) == (657, 172, 18)
    assert rfq.csv_bytes(list(evidence[0]), evidence) == files["Checks/A3-NTC-mask-gap.csv"]
    drills.electrical_checks(cli, work, path, files, {})
    drills.recalculate(work, path, board, files, result, {})
    assert result["ring_screen"][0] == result["ring_screen"][1]
    files["Checks/A3-NTC-overlap.json"] = rfq.json_bytes(result)
    (work / "native.zip").write_bytes(rfq.zip_bytes(files))
    print("Native boards, CAM and via checks passed", flush=True)


def finalize(cli, work, step_python, output, source):
    import subprocess, sys

    with ZipFile(work / "native.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    path = work / "base" / rfq.PCB
    assert path.read_bytes() == files[rfq.PCB]
    report = json.loads(files["Checks/A3-NTC-overlap.json"])
    report.update(drills.refill_check(cli, work, path, files))
    files[drills.STEP], report["step"] = drills.export_models(cli, work, step_python, source, changed_drills=0)
    old, new = [rfq.audit_environment(p) for p in (work / "previous.kicad_pcb", path)]
    assert {k for k in old if old[k] != new[k]} <= {"candidate", "candidate_sha256", "counts", "pcb_overlay"}
    report["reference_windows_unchanged"] = len(new["sensitive_reference_plane_windows"])
    report["switch_clearances_unchanged"] = len(new["switch_to_sensitive_clearance"])
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {"layer": layer, "threshold": key, "segments": info[key]["segments"], "total mm": info[key]["mm"]}
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    files["Checks/A3-NTC-overlap.json"] = rfq.json_bytes(report)
    candidate = work / "candidate.zip"
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("render_a3_ntc_review.py")), candidate, output, "--cli", cli],
        check=True,
    )
    with ZipFile(source) as previous, ZipFile(output) as updated:
        for name in (
            "Checks/A3-NTC-Type-VII-ring-screen.csv",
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
    finalize(args.cli, work, args.step_python, output, source)
