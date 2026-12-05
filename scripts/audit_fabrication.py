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
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import warnings

ROOT = Path(__file__).resolve().parents[1]
STATUS = "REVIEW_ONLY / NOT_FOR_FABRICATION"
BOARDS = {
    "card": ROOT / "hardware/x61_accel/x61_accel-manual-review.kicad_pcb",
    "bench": ROOT / "hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def drill_geometry(center, diameter, endpoints):
    """Canonical circle/capsule in KiCad absolute X/right, Y/down coordinates."""
    length = math.dist(*endpoints)
    return {"center_mm": list(center), "diameter_mm": diameter,
            "shape": "slot" if length > 1e-9 else "circle",
            "centerline_endpoints_mm": [list(q) for q in endpoints],
            "centerline_length_mm": length, "overall_length_mm": length + diameter,
            "axis_degrees_mod_180": (math.degrees(math.atan2(endpoints[1][1]-endpoints[0][1],
                                                              endpoints[1][0]-endpoints[0][0])) % 180)
                                      if length > 1e-9 else None}


def native_pad_drill(pad, p):
    # KiCad 9 HasDrilledHole() is false for PAD_DRILL_SHAPE_OBLONG. Read
    # the actual drill dimensions and pad technology instead of that method.
    if pad.GetAttribute() not in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):
        return None
    dx, dy = p.ToMM(pad.GetDrillSizeX()), p.ToMM(pad.GetDrillSizeY())
    if min(dx, dy) <= 0:
        return None
    center = [p.ToMM(pad.GetPosition().x), p.ToMM(pad.GetPosition().y)]
    angle = math.radians(pad.GetOrientationDegrees())
    oblong = pad.GetDrillShape() == p.PAD_DRILL_SHAPE_OBLONG
    local = [(max(dx-dy, 0)/2), (max(dy-dx, 0)/2)] if oblong else [0., 0.]
    # KiCad EDA_ANGLE is CCW while board Y grows downward.
    offset = [local[0]*math.cos(angle)+local[1]*math.sin(angle),
              -local[0]*math.sin(angle)+local[1]*math.cos(angle)]
    endpoints = [[center[i]-offset[i] for i in (0, 1)], [center[i]+offset[i] for i in (0, 1)]]
    return {"ref": pad.GetParentFootprint().GetReference(), "pin": pad.GetNumber(),
            "uuid": pad.m_Uuid.AsString(), "plated": pad.GetAttribute() != p.PAD_ATTRIB_NPTH,
            "x_mm": center[0], "y_mm": center[1], "drill_x_mm": dx, "drill_y_mm": dy,
            "pad_orientation_degrees": pad.GetOrientationDegrees(),
            **drill_geometry(center, min(dx, dy), endpoints)}


def compare_drills(native, imported, tolerance_mm=.002):
    """Bijective geometry comparison, including slots and PTH/NPTH assignment.

    2 um is an export/re-import numerical tolerance, not a fabrication tolerance.
    KiCad decimal Excellon coordinates/tool sizes are emitted at 1 um resolution.
    Endpoints are unordered: reversing a routing move does not change the slot.
    """
    def errors(a, b):
        ea, eb = a['centerline_endpoints_mm'], b['centerline_endpoints_mm']
        endpoint = min(max(math.dist(ea[k], eb[k]) for k in (0, 1)),
                       max(math.dist(ea[k], eb[1-k]) for k in (0, 1)))
        angles = (a['axis_degrees_mod_180'], b['axis_degrees_mod_180'])
        delta = abs(angles[0]-angles[1]) % 180 if None not in angles else None
        return {"center_mm": math.dist(a['center_mm'], b['center_mm']),
                "diameter_mm": abs(a['diameter_mm']-b['diameter_mm']),
                "endpoint_mm": endpoint,
                "overall_length_mm": abs(a['overall_length_mm']-b['overall_length_mm']),
                "axis_degrees": min(delta, 180-delta) if delta is not None else None}
    candidates = {}
    for i, a in enumerate(native):
        choices = []
        for j, b in enumerate(imported):
            if a['shape'] != b['shape'] or a['plated'] != b['plated']:
                continue
            e = errors(a, b)
            if all(e[k] <= tolerance_mm for k in ('center_mm', 'diameter_mm', 'endpoint_mm', 'overall_length_mm')):
                choices.append((max(e[k] for k in ('center_mm', 'diameter_mm', 'endpoint_mm', 'overall_length_mm')), j))
        candidates[i] = [j for _, j in sorted(choices)]
    owner = {}
    def assign(i, visited):
        for j in candidates[i]:
            if j in visited:
                continue
            visited.add(j)
            if j not in owner or assign(owner[j], visited):
                owner[j] = i
                return True
        return False
    for i in sorted(candidates, key=lambda n: len(candidates[n])):
        assign(i, set())
    pairs = sorted((i, j) for j, i in owner.items())
    matched_native, matched_cam = {i for i, _ in pairs}, {j for _, j in pairs}
    return {"pass": len(pairs) == len(native) == len(imported),
            "tolerance_mm": tolerance_mm,
            "coordinate_basis": "KiCad absolute X/right Y/down; imported Excellon Y is negated, no translation or fit.",
            "plating_basis": "PTH/NPTH native pad technology compared with separate KiCad drill filename; physical plating is not measured.",
            "native_count": len(native), "imported_count": len(imported), "matched_count": len(pairs),
            "native_slot_count": sum(q['shape'] == 'slot' for q in native),
            "imported_slot_count": sum(q['shape'] == 'slot' for q in imported),
            "matches": [{"native": native[i], "imported": imported[j], "errors": errors(native[i], imported[j])} for i, j in pairs],
            "unmatched_native": [a for i, a in enumerate(native) if i not in matched_native],
            "unmatched_imported": [a for j, a in enumerate(imported) if j not in matched_cam]}


def pcb_stats(path):
    import pcbnew as p
    b = p.LoadBoard(str(path))
    connectivity=b.GetConnectivity()
    connectivity.Build(b)
    connectivity.RecalculateRatsnest()
    mm = p.ToMM
    pads = list(b.GetPads())
    tracks = list(b.GetTracks())
    vias = [p.Cast_to_PCB_VIA(t) for t in tracks if t.Type() == p.PCB_VIA_T]
    segments = [t for t in tracks if t.Type() != p.PCB_VIA_T]
    edge = b.GetBoardEdgesBoundingBox()
    holes = []
    for x in pads:
        if (hole := native_pad_drill(x, p)) is not None:
            holes.append(hole)
    for x in vias:
        center = [mm(x.GetPosition().x), mm(x.GetPosition().y)]
        holes.append({"ref": "VIA", "pin": "", "uuid": x.m_Uuid.AsString(), "plated": True,
                      "x_mm": mm(x.GetPosition().x), "y_mm": mm(x.GetPosition().y),
                      "drill_x_mm": mm(x.GetDrillValue()), "drill_y_mm": mm(x.GetDrillValue()),
                      **drill_geometry(center, mm(x.GetDrillValue()), [center, center])})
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
        "unrouted_connection_count": connectivity.GetUnconnectedCount(False),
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


def render_cam(gerbers, drills, assets, copper_layers, stats):
    sys.path.insert(0, str(ROOT / "build/fabrication-deps"))
    from gerbonara import GerberFile, ExcellonFile, LayerStack
    from gerbonara.graphic_objects import Flash, Line
    from gerbonara.utils import MM
    import resvg_py
    assets.mkdir(parents=True, exist_ok=True)
    results = {"renderer": "gerbonara 1.5.0 + resvg-py; manufacturing files re-imported", "layers": [], "drills": []}
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for path in sorted(gerbers):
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
        imported_holes = []
        for path in sorted(drills):
            d = ExcellonFile.open(path)
            plating = not "-NPTH" in path.name
            for index, original in enumerate(d.objects):
                obj = original.converted(MM)
                diameter = obj.aperture.equivalent_width(MM)
                if isinstance(obj, Flash):
                    endpoints = [[obj.x, -obj.y]] * 2
                elif isinstance(obj, Line):
                    endpoints = [[obj.x1, -obj.y1], [obj.x2, -obj.y2]]
                else:
                    raise ValueError(f"Unsupported native drill geometry {type(obj).__name__}: {path}")
                center = [(endpoints[0][i]+endpoints[1][i])/2 for i in (0, 1)]
                imported_holes.append({"file": path.relative_to(ROOT).as_posix(), "object_index": index,
                                       "plated": plating, **drill_geometry(center, diameter, endpoints)})
            results["drills"].append({"file": path.relative_to(ROOT).as_posix(), "hits_or_slots": len(d.objects),
                                      "plating_from_kicad_filename": "NPTH" if "-NPTH" in path.name else "PTH",
                                      "tool_diameters_mm": sorted(set(round(o.aperture.equivalent_width(MM), 6) for o in d.objects))})
        stack = LayerStack.from_files([*gerbers, *drills])
        for side in ["top", "bottom"]:
            svg = assets / ("REVIEW_ONLY_" + side + "-GERBER.svg")
            svg.write_text(str(stack.to_pretty_svg(side=side, margin=1)), encoding="utf-8")
            svg.with_suffix(".png").write_bytes(resvg_py.svg_to_bytes(svg_string=svg.read_text(), width=1800, dpi=96))
        results["parser_warnings"] = sorted(set(str(x.message) for x in caught))
    results["drill_object_total_matches_cad"] = sum(x["hits_or_slots"] for x in results["drills"]) == len(stats["holes"])
    results["drill_geometry_comparison"] = compare_drills(stats["holes"], imported_holes)
    copper_files = {}
    for row in results['layers']:
        function = next((v for k, v in row['file_attributes'].items() if k.lstrip('.') == 'FileFunction'), [])
        if function and function[0] == 'Copper':
            assert len(function) >= 3 and function[1].startswith('L'), 'Invalid X2 copper-layer identity'
            index = int(function[1][1:])
            assert index not in copper_files, 'Duplicate X2 copper layer'
            copper_files[index] = {'file': row['file'], 'objects': row['objects'], 'file_function': function}
    expected = set(range(1, len(copper_layers)+1))
    results['copper_layer_coverage'] = {
        'pass': set(copper_files) == expected,
        'native_copper_layers': copper_layers,
        'reimported': [{'native_layer': copper_layers[i-1], **copper_files[i]} for i in sorted(copper_files) if i in expected],
        'missing_layer_indices': sorted(expected-set(copper_files)),
        'unexpected_layer_indices': sorted(set(copper_files)-expected),
        'basis': 'All native enabled copper layers exported and re-imported as Gerber geometry; X2 layer numbers match the native stack order. This is layer coverage, not a copper-union/electrical-equivalence proof.'}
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
    output = Path(getattr(args, 'output_root', None) or ROOT / 'review').resolve()
    folder = output / 'fabrication' / key
    assets = output / 'assets/artwork' / key
    snapshot = (output / 'snapshots' if getattr(args, 'output_root', None) else ROOT / 'build/fabrication-snapshots') / key
    canonical_card = key == "card" and source == BOARDS["card"]
    for d in (folder, assets, snapshot):
        d.mkdir(parents=True, exist_ok=True)
    before = sha(source)
    copy = snapshot / ("REVIEW_ONLY_x61_accel.kicad_pcb" if canonical_card else "REVIEW_ONLY_" + source.name)
    shutil.copyfile(source, copy)
    shutil.copyfile(source.with_suffix(".kicad_pro"), copy.with_suffix(".kicad_pro"))
    if source.with_suffix('.kicad_dru').exists():
        shutil.copyfile(source.with_suffix('.kicad_dru'),copy.with_suffix('.kicad_dru'))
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
    gerber_files = [folder / f"{copy.stem}-{layer.replace('.', '_')}.gbr" for layer in layers]
    drill_files = [folder / f"{copy.stem}-{plating}.drl" for plating in ("PTH", "NPTH")]
    job_file = folder / f"{copy.stem}-job.gbrjob"
    if canonical_card:
        expected = {*gerber_files, *drill_files, job_file}
        stray = sorted(path.name for path in folder.iterdir()
                       if path.suffix.lower() in ('.gbr', '.drl', '.gbrjob') and path not in expected)
        if stray:
            raise ValueError(f'Move the older card CAM set out of {folder}: {", ".join(stray)}')
    command([args.kicad_cli, "pcb", "export", "gerbers", "--output", str(folder) + os.sep,
             "--layers", ",".join(layers), "--no-protel-ext", "--precision", "6", copy], log)
    command([args.kicad_cli, "pcb", "export", "drill", "--output", str(folder) + os.sep,
             "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
             "--excellon-oval-format", "route",
             "--generate-map", "--map-format", "svg", copy], log)
    drc = folder / "REVIEW_ONLY_drc.json"
    drc_board = source
    parity_available = source.with_suffix('.kicad_sch').is_file()
    if canonical_card:
        # Parity must load the live 17-sheet hierarchy alongside this board copy.
        parity_available = (source.parent / 'x61_accel.kicad_sch').is_file()
        if parity_available:
            parity = snapshot / 'parity'
            parity.mkdir(exist_ok=True)
            for pattern in ('*.kicad_sch', '*.kicad_sym', 'fp-lib-table', 'sym-lib-table'):
                for file in source.parent.glob(pattern):
                    shutil.copyfile(file, parity / file.name)
            shutil.copytree(source.parent / 'x61.pretty', parity / 'x61.pretty', dirs_exist_ok=True)
            drc_board = parity / 'x61_accel.kicad_pcb'
            for suffix in ('.kicad_pcb', '.kicad_pro', '.kicad_dru'):
                shutil.copyfile(source.with_suffix(suffix), drc_board.with_suffix(suffix))
    command([args.kicad_cli, "pcb", "drc", "--format", "json", "--severity-all", "--all-track-errors",
             *(['--schematic-parity'] if parity_available else []), "--output", drc, drc_board], log)
    checks = json.loads(drc.read_text(encoding="utf-8"))
    for side, face in [("front", "F"), ("back", "B")]:
        cmd = [args.kicad_cli, "pcb", "export", "svg", "--layers", f"{face}.Cu,{face}.Mask,{face}.Silkscreen,Edge.Cuts",
               "--mode-single", "--page-size-mode", "2", "--exclude-drawing-sheet", "--output", assets / f"REVIEW_ONLY_{side}-CAD.svg"]
        if side == "back":
            cmd.append("--mirror")
        command(cmd + [copy], log)
    command([args.kicad_cli, "pcb", "export", "svg", "--layers", ",".join(layers), "--mode-multi",
             "--page-size-mode", "2", "--exclude-drawing-sheet", "--output", str(assets / "cad-layers") + os.sep, copy], log)
    for path in gerber_files:
        content = path.read_text(encoding="utf-8")
        if STATUS not in content:
            path.write_text("G04 " + STATUS + " - ENGINEERING REVIEW*\n" + content, encoding="utf-8")
    for path in drill_files:
        content = path.read_text(encoding="utf-8")
        if STATUS not in content:
            path.write_text("; " + STATUS + " - ENGINEERING REVIEW\n" + content, encoding="utf-8")
    # No plotted geometry is altered. Review warnings are comments/file names only.
    # Feed the parser only this export. Archived artwork belongs outside this folder.
    cam = render_cam(gerber_files, drill_files, assets, stats["copper_layers"], stats)
    counts = {"drc_violations": len(checks.get("violations", [])),
              "drc_errors": sum(v.get('severity') == 'error' for v in checks.get('violations', [])),
              "drc_warnings": sum(v.get('severity') == 'warning' for v in checks.get('violations', [])),
              "unconnected_items": stats['unrouted_connection_count'],
              "unconnected_drc_items_reported": len(checks.get("unconnected_items", [])),
              "unconnected_count_basis": "KiCad connectivity ratsnest graph; independent of DRC issue display cap",
              "schematic_parity": len(checks.get("schematic_parity", [])) if parity_available else None,
              "schematic_parity_performed": parity_available}
    issues = []
    if not cam['copper_layer_coverage']['pass']:
        issues.append({'id':f'{key}-copper-layer-export','severity':'BLOCKER','finding':'Gerber re-import does not cover every native copper layer exactly once.','basis':'X2 copper layer numbers versus enabled native stack.','follow_up':'Correct layer export before fabrication.'})
    if not parity_available:
        issues.append({'id':f'{key}-schematic-unavailable','severity':'HIGH','finding':'No matching schematic exists beside this isolated PCB; schematic parity was not run.','basis':'Explicit source-path check.','follow_up':'Check final PCB against the authoritative schematic before release.'})
    if not cam['drill_geometry_comparison']['pass']:
        issues.append({'id':f'{key}-drill-geometry','severity':'BLOCKER',
                       'finding':'Native PCB and re-imported Excellon hole/slot geometry do not match one-to-one.',
                       'basis':'Absolute center, diameter, capsule endpoints, total length and PTH/NPTH comparison at 0.002 mm export tolerance.',
                       'follow_up':'Inspect unmatched objects and correct the native export/audit before any manufacturing release.'})
    if counts['unconnected_items']:
        issues.append({"id": f"{key}-incomplete-routing", "severity": "BLOCKER", "finding": f"{counts['unconnected_items']} unconnected items; {stats['high_speed_track_segments']} high-speed track segments.", "basis": "Full KiCad ratsnest graph, DRC JSON and track census", "follow_up": "Complete and inspect routing before any fabrication release."})
    if counts['drc_violations'] or counts['schematic_parity']:
        issues.append({'id':f'{key}-drc','severity':'BLOCKER','finding':f"DRC {counts['drc_violations']}, schematic parity {counts['schematic_parity']}.",'basis':'Fresh all-severity KiCad DRC with schematic parity','follow_up':'Resolve each reported violation and re-export from the corrected PCB.'})
    if not stats['explicit_stackup_present']:
        issues.append({"id":f"{key}-stackup","severity":"HIGH","finding":"No explicit copper/dielectric stackup is stored.","basis":"Source board stackup inspection","follow_up":"Store a supplier build and solve each interface impedance."})
    if len(stats['net_settings'].get('classes',[]))<2 or not stats['custom_rules_present']:
        issues.append({"id":f"{key}-constraints","severity":"HIGH","finding":"Per-interface routing constraints are incomplete.","basis":"Project netclasses and custom-rule file","follow_up":"Assign differential geometry, skew and via limits before routing."})
    rules=stats['project_rules']
    missing_minima=[n for n in ('min_track_width','min_silk_clearance','min_via_diameter','min_through_hole_diameter') if rules.get(n,0)<=0]
    if missing_minima:
        issues.append({"id":f"{key}-manufacturing-minima","severity":"MEDIUM","finding":"Unset manufacturing minima: "+', '.join(missing_minima),"basis":"Actual KiCad project rules","follow_up":"Set process-supported minima and rerun DRC."})
    issues.append({'id':f'{key}-impedance-qualification','severity':'HIGH','finding':'Supplier nominal impedance geometry is stored; as-built impedance and end-to-end link behavior remain unmeasured.','basis':'Archived JLC calculator responses and routing rules','follow_up':'Approve fabrication stack/tolerance and verify coupons, reference continuity and powered link operation.'})
    if key == "card":
        issues.append({"id": "card-finger-finish", "severity": "HIGH", "finding": "Gerber geometry alone does not specify a released gold-finger plating/bevel process or final edge tolerances.", "basis": "CAD/CAM export contains copper/outline; no approved fabrication drawing/order specification.", "follow_up": "Issue connector-compatible finish, bevel, keepout and thickness tolerances with the fabrication drawing."})
    report = {"status": STATUS, "source": source.relative_to(ROOT).as_posix(), "source_sha256": before,
              "source_unchanged_during_export": sha(source) == before, "snapshot_sha256": sha(copy),
              "stats": stats, "checks": counts, "cam": cam, "issues": issues,
              "export_options": {"gerber_x2": True, "net_attributes": True, "coordinate_precision": 6,
                                 "subtract_soldermask_from_silk": False, "drill_origin": "absolute", "drill_units": "mm", "pth_npth_separate": True,
                                 "excellon_oval_format": "route", "drill_geometry_comparison_tolerance_mm": .002},
              "limitations": ["No manufactured specimen, stackup impedance coupon or assembly insertion test was measured.",
                              "Gerber parser rendering and edge/drill comparisons do not validate electrical continuity, transmission-line behavior, stencil process or supplier DFM.",
                              "Silkscreen was not clipped by the exporter; original collisions therefore remain visible for inspection."]}
    (folder / "REVIEW_ONLY_NOT_FOR_FABRICATION.txt").write_text(
        STATUS + "\nPCB connectivity graph: " + str(counts["unconnected_items"]) + " unconnected items.\n"
        + "Exported only for CAM/artwork review. Do not order or assemble this dataset.\n"
        + f"Source SHA256: {before}\n", encoding="utf-8")
    write_json(folder / "REVIEW_ONLY_export-log.json", log)
    cam_outputs = gerber_files + drill_files + [d.with_name(d.stem + "-drl_map.svg") for d in drill_files]
    cam_outputs += [job_file, drc, folder / "REVIEW_ONLY_export-log.json",
                    folder / "REVIEW_ONLY_NOT_FOR_FABRICATION.txt"]
    image_stems = {path.stem + "-GERBER" for path in gerber_files}
    image_stems |= {path.stem for path in gerber_files}
    image_stems |= {f"REVIEW_ONLY_{face}-CAD" for face in ("front", "back")}
    image_stems |= {f"REVIEW_ONLY_{side}-{kind}" for side in ("top", "bottom") for kind in ("GERBER", "comparison")}
    cam_outputs += [p for p in assets.rglob("*") if p.is_file() and p.stem in image_stems]
    report["outputs"] = [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
                         for p in sorted(cam_outputs) if p.is_file()]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe")
    parser.add_argument("--kicad-python", default=r"C:\Program Files\KiCad\9.0\bin\python.exe")
    parser.add_argument("--pcb-worker", type=Path)
    parser.add_argument("--worker-output", type=Path)
    parser.add_argument("--board", choices=["all", "card", "bench"], default="all")
    parser.add_argument('--pcb', type=Path, help='Explicit read-only source; requires one --board and isolated --output-root under build/')
    parser.add_argument('--output-root', type=Path, help='Alternative artifact root; defaults to review/')
    args = parser.parse_args()
    if args.pcb_worker:
        write_json(args.worker_output, pcb_stats(args.pcb_worker))
        return
    if args.pcb and (args.board == 'all' or args.output_root is None):
        parser.error('--pcb requires --board card|bench and --output-root')
    if args.output_root:
        args.output_root = args.output_root.resolve()
        if not args.output_root.is_relative_to(ROOT / 'build'):
            parser.error('Isolated output must stay under repository build/')
    if args.pcb:
        args.pcb = args.pcb.resolve()
        if not args.pcb.is_file() or not args.pcb.is_relative_to(ROOT):
            parser.error('--pcb must be an existing source in this repository')
    path = (args.output_root or ROOT / 'review') / 'data/fabrication.json'
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"boards": {}}
    data.update({"status": STATUS, "generated_utc": datetime.now(timezone.utc).isoformat(),
                 "audit_script": "scripts/audit_fabrication.py", "schema_version": 1})
    for key, source in BOARDS.items():
        if args.board in ("all", key):
            print(f"Exporting {key}: {STATUS}", flush=True)
            data["boards"][key] = audit_one(key, args.pcb or source, args)
            write_json(path, data)
            print(key, data["boards"][key]["checks"], flush=True)


if __name__ == "__main__":
    main()
