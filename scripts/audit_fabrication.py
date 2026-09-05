"""Read-only PCB/CAM audit and REVIEW_ONLY exports. Never saves a source board.

Run with ordinary Python and pass the KiCad Python executable for --kicad-python.
Rendering dependencies: gerbonara==1.5.0, resvg-py (optionally in build/fabrication-deps).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import warnings

ROOT = Path(__file__).resolve().parents[1]
STATUS = "REVIEW_ONLY / NOT_FOR_FABRICATION"
BOARDS = {
    "card": ROOT / "hardware/x61_accel/x61_accel.kicad_pcb",
    "bench": ROOT / "hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pcb_stats(path):
    import pcbnew as p
    b = p.LoadBoard(str(path))
    mm = p.ToMM
    pads = list(b.GetPads())
    tracks = list(b.GetTracks())
    vias = [t for t in tracks if isinstance(t, p.PCB_VIA)]
    segments = [t for t in tracks if not isinstance(t, p.PCB_VIA)]
    edge = b.GetBoardEdgesBoundingBox()
    holes = []
    for x in pads:
        if x.HasDrilledHole():
            holes.append({"ref": x.GetParentFootprint().GetReference(), "pin": x.GetNumber(),
                          "plated": x.GetAttribute() != p.PAD_ATTRIB_NPTH,
                          "x_mm": mm(x.GetPosition().x), "y_mm": mm(x.GetPosition().y),
                          "drill_x_mm": mm(x.GetDrillSizeX()), "drill_y_mm": mm(x.GetDrillSizeY())})
    for x in vias:
        holes.append({"ref": "VIA", "pin": "", "plated": True,
                      "x_mm": mm(x.GetPosition().x), "y_mm": mm(x.GetPosition().y),
                      "drill_x_mm": mm(x.GetDrillValue()), "drill_y_mm": mm(x.GetDrillValue())})
    lengths = defaultdict(float)
    for t in segments:
        lengths[t.GetNetname()] += mm(t.GetLength())
    texts = []
    drawings = list(b.GetDrawings())
    for fp in b.GetFootprints():
        drawings.extend(fp.GraphicalItems())
        drawings.extend([fp.Reference(), fp.Value()])
    for x in drawings:
        if isinstance(x, p.PCB_TEXT) and x.GetLayer() in (p.F_SilkS, p.B_SilkS) and x.IsVisible():
            texts.append({"text": x.GetText(), "layer": b.GetLayerName(x.GetLayer()),
                          "height_mm": mm(x.GetTextHeight()), "stroke_mm": mm(x.GetTextThickness())})
    zones = []
    for z in b.Zones():
        zone_layer_set = z.GetLayerSet()
        zone_layers = list(zone_layer_set.Seq())
        zones.append({"net": z.GetNetname(), "layer": b.GetLayerName(z.GetLayer()) if len(zone_layers)==1 else "MULTILAYER",
                      "layers": [b.GetLayerName(layer) for layer in zone_layers], "filled": z.IsFilled(),
                      "rule_area": z.GetIsRuleArea(),
                      "filled_polygon_count": sum(z.GetFilledPolysList(layer).OutlineCount() for layer in zone_layers if z.HasFilledPolysForLayer(layer)),
                      "clearance_mm": mm(z.GetLocalClearance()),
                      "thermal_gap_mm": mm(z.GetThermalReliefGap()),
                      "thermal_spoke_mm": mm(z.GetThermalReliefSpokeWidth())})
    ds = b.GetDesignSettings()
    outline_poly = p.SHAPE_POLY_SET()
    outline_valid = bool(b.GetBoardPolygonOutlines(outline_poly))
    box = outline_poly.BBox()
    enabled_layers = b.GetEnabledLayers()
    copper_layers = list(enabled_layers.CuStack())
    return {
        "footprints": len(b.GetFootprints()), "pads_all": len(pads),
        "pads_numbered": sum(bool(x.GetNumber()) for x in pads),
        "copper_layers": [b.GetLayerName(x) for x in copper_layers],
        "nominal_thickness_mm": mm(ds.GetBoardThickness()),
        "explicit_stackup_present": "(stackup" in Path(path).read_text(encoding="utf-8"),
        "outline_polygon_valid": outline_valid,
        "outline_nominal_bbox_mm": [mm(box.GetX()), mm(box.GetY()), mm(box.GetWidth()), mm(box.GetHeight())],
        "outline_stroke_bbox_mm": [mm(edge.GetX()), mm(edge.GetY()), mm(edge.GetWidth()), mm(edge.GetHeight())],
        "track_segments": len(segments), "vias": len(vias),
        "track_widths_mm": sorted(set(round(mm(x.GetWidth()), 6) for x in segments)),
        "via_dimensions_mm": [{"diameter": mm(x.GetWidth(p.F_Cu)), "drill": mm(x.GetDrillValue()),
                               "nominal_annular_ring": mm(x.GetWidth(p.F_Cu)-x.GetDrillValue())/2} for x in vias],
        "routed_length_by_net_mm": dict(lengths),
        "high_speed_track_segments": sum(any(k in t.GetNetname() for k in ("HOST_TX", "HOST_RX", "FPGA_TX", "REFCLK", "CLK_AC", "_CLK_P", "_CLK_N")) for t in segments),
        "zones": zones, "holes": holes,
        "pth_holes": sum(x["plated"] for x in holes), "npth_holes": sum(not x["plated"] for x in holes),
        "pad_attributes": dict(Counter(str(x.GetAttribute()) for x in pads)),
        "pad_soldermask_expansions_mm": sorted(set(round(mm(x.GetSolderMaskExpansion(layer)), 6) for x in pads for layer in (p.F_Mask, p.B_Mask))),
        "board_soldermask_expansion_mm": mm(ds.m_SolderMaskExpansion),
        "board_min_soldermask_web_mm": mm(ds.m_SolderMaskMinWidth),
        "silkscreen_text": texts,
    }


def command(args, log):
    result = subprocess.run([str(x) for x in args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.append({"argv": [str(x) for x in args], "exit_code": result.returncode,
                "stdout": result.stdout, "stderr": result.stderr})
    if result.returncode:
        raise RuntimeError(f"Command failed ({result.returncode}): {args}\n{result.stderr}\n{result.stdout}")
    return result


def render_cam(folder, assets, copper_layers, stats):
    sys.path.insert(0, str(ROOT / "build/fabrication-deps"))
    from gerbonara import GerberFile, ExcellonFile, LayerStack
    from gerbonara.utils import MM
    import resvg_py
    assets.mkdir(parents=True, exist_ok=True)
    results = {"renderer": "gerbonara 1.5.0 + resvg-py; manufacturing files re-imported", "layers": [], "drills": []}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for path in sorted(folder.glob("*.gbr")):
            g = GerberFile.open(path)
            bb = g.bounding_box(unit=MM)
            attrs = {str(k): v for k, v in g.file_attrs.items()}
            row = {"file": path.relative_to(ROOT).as_posix(), "objects": len(g.objects), "bounds_mm": bb,
                   "file_attributes": attrs, "x2_file_function": any(k.lstrip('.') == 'FileFunction' for k in attrs)}
            svg_path = assets / (path.stem + "-GERBER.svg")
            svg_path.write_text(str(g.to_svg(margin=1, fg="#f2bf62", bg="#172532")), encoding="utf-8")
            png_path = svg_path.with_suffix(".png")
            png_path.write_bytes(resvg_py.svg_to_bytes(svg_string=svg_path.read_text(), width=1600, dpi=96))
            row["svg"] = svg_path.relative_to(ROOT).as_posix()
            row["png"] = png_path.relative_to(ROOT).as_posix()
            cad = assets / "cad-layers" / (path.stem + ".svg")
            row["cad_svg"] = cad.relative_to(ROOT).as_posix() if cad.exists() else None
            results["layers"].append(row)
            if path.name.endswith("Edge_Cuts.gbr"):
                x, y, w, h = stats["outline_stroke_bbox_mm"]
                results["outline_extent_agrees_with_cad_within_0_01mm"] = all(abs(a-b) <= .01 for a,b in zip([bb[0][0],-bb[1][1],bb[1][0]-bb[0][0],bb[1][1]-bb[0][1]],[x,y,w,h]))
                results["outline_comparison_note"] = "Gerber Y is opposite CAD Y; comparison includes plotted edge stroke."
        for path in sorted(folder.glob("*.drl")):
            d = ExcellonFile.open(path)
            results["drills"].append({"file": path.relative_to(ROOT).as_posix(), "hits_or_slots": len(d.objects),
                                      "plating_from_kicad_filename": "NPTH" if "-NPTH" in path.name else "PTH",
                                      "tool_diameters_mm": sorted(set(round(o.aperture.diameter, 6) for o in d.objects))})
        stack = LayerStack.open(folder)
        for side in ["top", "bottom"]:
            svg = assets / ("REVIEW_ONLY_" + side + "-GERBER.svg")
            svg.write_text(str(stack.to_pretty_svg(side=side, margin=1)), encoding="utf-8")
            svg.with_suffix(".png").write_bytes(resvg_py.svg_to_bytes(svg_string=svg.read_text(), width=1800, dpi=96))
        results["parser_warnings"] = sorted(set(str(x.message) for x in caught))
    results["drill_object_total_matches_cad"] = sum(x["hits_or_slots"] for x in results["drills"]) == len(stats["holes"])
    for path in [*assets.glob("*-CAD.svg"), *assets.glob("cad-layers/*.svg")]:
        path.with_suffix(".png").write_bytes(resvg_py.svg_to_bytes(svg_string=path.read_text(), width=1600, dpi=96, background="white"))
    from PIL import Image, ImageDraw, ImageFont
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/arial.ttf"
    font = ImageFont.truetype(str(font_path), 26) if font_path.exists() else ImageFont.load_default()
    comparisons = []
    for side, face in [("top", "front"), ("bottom", "back")]:
        out = Image.new("RGB", (1900, 1460), "#f2f5f7")
        draw = ImageDraw.Draw(out)
        draw.text((30, 20), STATUS + "  |  Gerber re-import / KiCad plot", fill="#9e342f", font=font)
        for x, path, label in [(25, assets / f"REVIEW_ONLY_{side}-GERBER.png", "GERBER re-import"),
                               (975, assets / f"REVIEW_ONLY_{face}-CAD.png", "CAD copper / mask / silk")]:
            draw.text((x, 70), label, fill="#142535", font=font)
            picture = Image.open(path).convert("RGBA")
            picture.thumbnail((900, 1300))
            out.paste(picture, (x+(900-picture.width)//2, 120+(1300-picture.height)//2), picture)
        path = assets / f"REVIEW_ONLY_{side}-comparison.png"
        out.save(path)
        comparisons.append(path.relative_to(ROOT).as_posix())
    results["side_by_side_comparisons"] = comparisons
    return results


def audit_one(key, source, args):
    folder = ROOT / "review/fabrication" / key
    assets = ROOT / "review/assets/artwork" / key
    snapshot = ROOT / "build/fabrication-snapshots" / key
    for d in (folder, assets, snapshot):
        d.mkdir(parents=True, exist_ok=True)
    before = sha(source)
    copy = snapshot / ("REVIEW_ONLY_" + source.name)
    shutil.copyfile(source, copy)
    shutil.copyfile(source.with_suffix(".kicad_pro"), copy.with_suffix(".kicad_pro"))
    # This worker process only reads the immutable export snapshot.
    stats_path = snapshot / "stats.json"
    log = []
    command([args.kicad_python, __file__, "--pcb-worker", copy, "--worker-output", stats_path], log)
    stats = json.loads(stats_path.read_text(encoding="utf-8"))
    project = json.loads(source.with_suffix(".kicad_pro").read_text(encoding="utf-8"))
    settings = project["board"]["design_settings"]
    stats["project_rules"] = settings.get("rules", {})
    stats["net_settings"] = project.get("net_settings", {})
    stats["custom_rules_present"] = source.with_suffix(".kicad_dru").exists()
    layers = stats["copper_layers"] + ["F.Mask", "B.Mask", "F.Silkscreen", "B.Silkscreen", "F.Paste", "B.Paste", "Edge.Cuts"]
    command([args.kicad_cli, "pcb", "export", "gerbers", "--output", str(folder) + os.sep,
             "--layers", ",".join(layers), "--no-protel-ext", "--precision", "6", copy], log)
    command([args.kicad_cli, "pcb", "export", "drill", "--output", str(folder) + os.sep,
             "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
             "--generate-map", "--map-format", "svg", copy], log)
    drc = folder / "REVIEW_ONLY_drc.json"
    command([args.kicad_cli, "pcb", "drc", "--format", "json", "--severity-all", "--all-track-errors",
             "--schematic-parity", "--output", drc, source], log)
    checks = json.loads(drc.read_text(encoding="utf-8"))
    for side, face in [("front", "F"), ("back", "B")]:
        cmd = [args.kicad_cli, "pcb", "export", "svg", "--layers", f"{face}.Cu,{face}.Mask,{face}.Silkscreen,Edge.Cuts",
               "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet", "--output", assets / f"REVIEW_ONLY_{side}-CAD.svg"]
        if side == "back":
            cmd.append("--mirror")
        command(cmd + [copy], log)
    command([args.kicad_cli, "pcb", "export", "svg", "--layers", ",".join(layers), "--mode-multi",
             "--page-size-mode", "2", "--exclude-drawing-sheet", "--output", str(assets / "cad-layers") + os.sep, copy], log)
    for path in folder.glob("*.gbr"):
        content = path.read_text(encoding="utf-8")
        if STATUS not in content:
            path.write_text("G04 " + STATUS + " - INCOMPLETE ROUTING*\n" + content, encoding="utf-8")
    for path in folder.glob("*.drl"):
        content = path.read_text(encoding="utf-8")
        if STATUS not in content:
            path.write_text("; " + STATUS + " - INCOMPLETE ROUTING\n" + content, encoding="utf-8")
    # No plotted geometry is altered. Review warnings are comments/file names only.
    cam = render_cam(folder, assets, stats["copper_layers"], stats)
    counts = {"drc_violations": len(checks.get("violations", [])),
              "unconnected_items": len(checks.get("unconnected_items", [])),
              "schematic_parity": len(checks.get("schematic_parity", []))}
    issues = [
        {"id": f"{key}-incomplete-routing", "severity": "BLOCKER", "finding": f"{counts['unconnected_items']} unconnected items; {stats['high_speed_track_segments']} high-speed track segments.", "basis": "Fresh KiCad DRC JSON plus pcbnew track census", "follow_up": "Complete and inspect routing before any fabrication release."},
        {"id": f"{key}-stackup", "severity": "HIGH", "finding": "No explicit copper/dielectric stackup or manufacturer impedance solution is stored.", "basis": "No (stackup ...) in source board; nominal thickness alone is not a transmission-line definition.", "follow_up": "Obtain fabricator layer build, dielectric and copper data; solve and assign PCIe/clock geometry."},
        {"id": f"{key}-constraints", "severity": "HIGH", "finding": "Only Default netclass; no per-interface netclass assignment or custom length/skew rules.", "basis": "Project net_settings and absence of .kicad_dru", "follow_up": "Add verified differential impedance geometry and length/skew constraints before high-speed routing."},
        {"id": f"{key}-manufacturing-minima", "severity": "MEDIUM", "finding": "Global minimum track width and silk clearance are zero; soldermask expansion and minimum web are zero. Default netclass clearance remains 0.2mm.", "basis": "KiCad project rules and board mask settings", "follow_up": "Set fabricator-supported mask, silk, copper and drill minima and rerun DRC/CAM review."},
    ]
    if key == "card":
        issues.append({"id": "card-finger-finish", "severity": "HIGH", "finding": "Gerber geometry alone does not specify a released gold-finger plating/bevel process or final edge tolerances.", "basis": "CAD/CAM export contains copper/outline; no approved fabrication drawing/order specification.", "follow_up": "Issue connector-compatible finish, bevel, keepout and thickness tolerances with the fabrication drawing."})
    report = {"status": STATUS, "source": source.relative_to(ROOT).as_posix(), "source_sha256": before,
              "source_unchanged_during_export": sha(source) == before, "snapshot_sha256": sha(copy),
              "stats": stats, "checks": counts, "cam": cam, "issues": issues,
              "export_options": {"gerber_x2": True, "net_attributes": True, "coordinate_precision": 6,
                                 "subtract_soldermask_from_silk": False, "drill_origin": "absolute", "drill_units": "mm", "pth_npth_separate": True},
              "limitations": ["No manufactured specimen, stackup impedance coupon or assembly insertion test was measured.",
                              "Gerber parser rendering and edge/drill comparisons do not validate electrical continuity, transmission-line behavior, stencil process or supplier DFM.",
                              "Silkscreen was not clipped by the exporter; original collisions therefore remain visible for inspection."]}
    (folder / "REVIEW_ONLY_NOT_FOR_FABRICATION.txt").write_text(
        STATUS + "\nIncomplete PCB: " + str(counts["unconnected_items"]) + " unconnected items.\n"
        + "Exported only for CAM/artwork review. Do not order or assemble this dataset.\n"
        + f"Source SHA256: {before}\n", encoding="utf-8")
    write_json(folder / "REVIEW_ONLY_export-log.json", log)
    report["outputs"] = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
                         for base in (folder, assets) for p in sorted(base.rglob("*")) if p.is_file()]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe")
    parser.add_argument("--kicad-python", default=r"C:\Program Files\KiCad\9.0\bin\python.exe")
    parser.add_argument("--pcb-worker", type=Path)
    parser.add_argument("--worker-output", type=Path)
    parser.add_argument("--board", choices=["all", "card", "bench"], default="all")
    args = parser.parse_args()
    if args.pcb_worker:
        write_json(args.worker_output, pcb_stats(args.pcb_worker))
        return
    path = ROOT / "review/data/fabrication.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"boards": {}}
    data.update({"status": STATUS, "generated_utc": datetime.now(timezone.utc).isoformat(),
                 "audit_script": "scripts/audit_fabrication.py", "schema_version": 1})
    for key, source in BOARDS.items():
        if args.board in ("all", key):
            print(f"Exporting {key}: {STATUS}", flush=True)
            data["boards"][key] = audit_one(key, source, args)
            write_json(path, data)
            print(key, data["boards"][key]["checks"], flush=True)


if __name__ == "__main__":
    main()
