"""Compare first-article STEP, KiCad placement envelopes and exported CAM."""

import argparse
from collections import Counter
from html import escape
import json
from math import hypot
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'review/a3-60r-first-article-rfq.zip'
KI = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
SECTORS = {'top': 3.20, 'bottom': 5.10}
DEPTH_CASE = 5.60
RADIUS = 2.90


def native_report(path, fitted):
    """Read the exact RFQ board in KiCad Python, which uses a separate runtime."""
    import pcbnew as pcb
    from audit_card_environment import polyset, positive_copper, xy
    from shapely.geometry import box

    board = pcb.LoadBoard(str(path))
    border = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(border)
    outline = polyset(border)
    placement = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in fitted:
            continue
        side = 'bottom' if fp.IsFlipped() else 'top'
        courtyard = polyset(fp.GetCourtyard(pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd))
        assembly = fp.GetBoundingBox(False, False)
        assembly_bounds = *xy(assembly.GetOrigin()), *xy(assembly.GetEnd())
        assert not courtyard.is_empty
        placement[ref] = {'side': side, 'at': xy(fp.GetPosition()), 'assembly': assembly_bounds,
                          'courtyard': courtyard.bounds}
    assert placement.keys() == set(fitted)
    j1 = board.FindFootprintByReference('J1')
    hold_downs = sorted((xy(pad.GetPosition()), xy(pad.GetDrillSize())[0])
                        for pad in j1.Pads() if pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH)
    close = []
    for (cx, cy), _ in hold_downs:
        rectangle = box(cx-RADIUS, cy-RADIUS, cx+RADIUS, cy+RADIUS)
        hits = {}
        for layer in board.GetEnabledLayers().CuStack():
            copper = []
            for zone in board.Zones():
                if zone.IsOnLayer(layer) and not zone.GetIsRuleArea():
                    copper.append(polyset(zone.GetFilledPolysList(layer)))
            for item in [*board.GetPads(), *board.GetTracks()]:
                if not item.IsOnLayer(layer):
                    continue
                bbox = item.GetBoundingBox()
                if rectangle.intersects(box(*xy(bbox.GetOrigin()), *xy(bbox.GetEnd()))):
                    copper.append(positive_copper(item, layer))
            hits[board.GetLayerName(layer)] = round(sum(shape.intersection(rectangle).area for shape in copper), 8)
        close.append(hits)
    j3 = board.FindFootprintByReference('J3')
    slots = sorted((xy(pad.GetPosition()), xy(pad.GetDrillSize()))
                   for pad in j3.Pads() if pad.GetNumber() == 'SH')
    excluded = {'DNP': sorted(fp.GetReference() for fp in board.GetFootprints() if fp.GetAttributes() & pcb.FP_DNP),
                'copper_only': sorted(fp.GetReference() for fp in board.GetFootprints()
                                      if fp.GetReference() not in fitted and not fp.GetAttributes() & pcb.FP_DNP)}
    return {'outline': list(outline.exterior.coords), 'placement': placement, 'hold_downs': hold_downs,
            'copper_area_in_hold_downs': close, 'J3_slots': slots, **excluded}


def cam_report(archive, holes):
    """Read the separate finished NPTH/PTH draws and the two silk plots."""
    from gerbonara import ExcellonFile, GerberFile
    from gerbonara.graphic_objects import Arc, Flash, Line, Region
    from gerbonara.utils import MM

    def member(suffix):
        return archive.read('CAM/x61_accel-' + suffix).decode('ascii')

    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        npth = ExcellonFile.from_string(member('NPTH.drl')).objects
        pth = ExcellonFile.from_string(member('PTH.drl')).objects
    npth = sorted([[*[round(v, 6) for v in (o.x, -o.y)], round(o.aperture.diameter, 6)]
                   for o in (obj.converted(MM) for obj in npth)])
    slots = []
    for obj in pth:
        if not isinstance(obj, Line):
            continue
        o = obj.converted(MM)
        width = o.aperture.diameter
        slots.append([[round((o.x1+o.x2)/2, 6), round(-(o.y1+o.y2)/2, 6)],
                      [round(abs(o.x2-o.x1)+width, 6), round(abs(o.y2-o.y1)+width, 6)]])

    def distance_to_line(o, x, y):
        dx, dy = o.x2-o.x1, o.y2-o.y1
        fraction = min(1, max(0, ((x-o.x1)*dx + (y-o.y1)*dy)/(dx*dx + dy*dy))) if dx or dy else 0
        return hypot(x-o.x1-fraction*dx, y-o.y1-fraction*dy) - o.aperture.diameter/2

    ink = []
    for face in ('F', 'B'):
        silk = GerberFile.from_string(member(face + '_Silkscreen.gbr')).objects
        for (cx, cy), _ in holes:
            nearby = []
            for obj in silk:
                (xmin, ymin), (xmax, ymax) = obj.bounding_box(MM)
                if max(xmin-cx, cx-xmax, ymin+cy, -cy-ymax) > 5:
                    continue
                if not obj.polarity_dark:
                    # KiCad subtracts solder-mask apertures from these silk films.
                    # Bound ink with all positive strokes, without credit for clipping.
                    assert isinstance(obj, Flash)
                    continue
                if isinstance(obj, Region):
                    # Nearby pin-1 triangles can only lower the distance to
                    # their bounding box. Check that even this bound is clear.
                    assert hypot(max(xmin-cx, cx-xmax, 0), max(ymin+cy, -cy-ymax, 0)) - RADIUS > .5
                    continue
                assert isinstance(obj, (Line, Arc))
                o = obj.converted(MM)
                segments = [o] if isinstance(o, Line) else o.approximate(.0002)
                for segment in segments:
                    margin = distance_to_line(segment, cx, -cy) - RADIUS
                    if isinstance(o, Arc):
                        margin -= .0002
                    nearby.append((margin, (segment.x1, -segment.y1, segment.x2, -segment.y2),
                                   segment.aperture.diameter))
            ink.append({'face': face, 'center': [cx, cy],
                        'ink_margin_to_circle_mm': round(min(m for m, *_ in nearby), 6),
                        'plot_segments': [row for row in nearby if row[0] < 1.5]})
    return npth, sorted(slots), ink


def rectangle_gap(bounds, cx, cy):
    x0, y0, x1, y1 = bounds
    dx, dy = max(x0-cx, cx-x1, 0), max(y0-cy, cy-y1, 0)
    return max(dx, dy)-RADIUS, hypot(dx, dy)-RADIUS


def analyze(kicad_python, output, alternate_cam=None, engineering_package=None):
    sys.path.insert(0, str(ROOT/'build/fabrication-deps'))
    from check_a3_x61_fit import bounds, read_step_instances, rows
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer

    quote_path = engineering_package or SOURCE
    native_path = engineering_package or KI
    with ZipFile(quote_path) as quote, ZipFile(native_path) as native:
        ntc = 'Assembly/A3-NTC-assembly.step' in quote.namelist()
        ramp = 'Assembly/RAMP.step' in quote.namelist()
        series = next((s for s in ('Assembly/P2E', 'Assembly/P2D') if s + '.step' in quote.namelist()), 'Assembly/P2')
        p2 = series + '.step' in quote.namelist()
        if p2:
            assembly_step = series + '.step'
        elif ramp:
            assembly_step = 'Assembly/RAMP.step'
        elif ntc:
            assembly_step = 'Assembly/A3-NTC-assembly.step'
        else:
            assembly_step = ('Assembly/A3-SPI-bias-assembly.step' if engineering_package
                             else 'Assembly/A3-60R-assembly.step')
        if not engineering_package:
            assert quote.read(assembly_step) == native.read('Review/A3-60R-assembly.step')
        prefix = 'Assembly/A3-NTC' if ntc else 'Assembly/A3'
        if p2:
            placements = rows(quote.read(series + '-CPL.csv'), 'Ref')
            bom = rows(quote.read(series + '-BOM.csv'), 'Reference')
            assert all(r['MPN'] for r in bom.values())
        elif ramp:
            placements = rows(quote.read('Assembly/RAMP-CPL.csv'), 'Ref')
            bom = rows(quote.read('Assembly/RAMP-BOM.csv'), 'Reference')
            assert all(r['Quote MPN'] == r['MPN'] and r['MPN'] for r in bom.values())
        else:
            placements = rows(quote.read(prefix + '-CPL-QUOTATION.csv'), 'Ref')
            bom = rows(quote.read(prefix + '-BOM-QUOTATION.csv'), 'Reference')
        assert placements.keys() == bom.keys()
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            step = folder/'a3.step'
            step.write_bytes(quote.read(assembly_step))
            pcb_path = folder/'x61_accel.kicad_pcb'
            pcb_path.write_bytes(native.read('Hardware/Card/x61_accel.kicad_pcb'))
            native_json = folder/'native.json'
            fitting = folder/'fitted.json'
            fitting.write_text(json.dumps(sorted(placements)), encoding='utf-8')
            subprocess.run([str(kicad_python), __file__, '--native', str(pcb_path), str(fitting), str(native_json)], check=True)
            layout = json.loads(native_json.read_bytes())
            pcb, models = read_step_instances(step)
        drills, slots, ink = cam_report(quote, layout['hold_downs'])
    prior_ink = ink
    if alternate_cam:
        with ZipFile(alternate_cam) as candidate:
            new_drills, new_slots, ink = cam_report(candidate, layout['hold_downs'])
        assert (new_drills, new_slots) == (drills, slots)
    assert drills == [[*at, size] for at, size in layout['hold_downs']]
    assert slots == layout['J3_slots']
    assert placements.keys() == models.keys() == layout['placement'].keys()
    assert layout['DNP'] == ['C166', 'R1', 'R2']
    assert all(ref in layout['copper_only'] for ref in ('J1', 'J2', 'TP12'))
    pcb_box = bounds(pcb)
    assert pcb_box[:2] == [100, -120.95] and pcb_box[3:5] == [130, -70]
    parts = {}
    for ref, (model, shape) in models.items():
        cpl = placements[ref]
        native_fp = layout['placement'][ref]
        side = cpl['Side']
        assert side == native_fp['side']
        assert [float(cpl['PosX']), -float(cpl['PosY'])] == native_fp['at']
        x0, y0, z0, x1, y1, z1 = bounds(shape)
        parts[ref] = {'side': side, 'BOM': bom[ref]['MPN' if p2 else 'Quote MPN'], 'STEP_model': model,
                      'body_xy': [x0, -y1, x1, -y0], 'z': [z0, z1], 'at': native_fp['at'],
                      'assembly': native_fp['assembly'], 'courtyard': native_fp['courtyard']}
    seating = {
        side: Counter(part['z'][i] for ref, part in parts.items() if part['side'] == side and ref != 'J3').most_common(1)[0][0]
        for side, i in (('top', 0), ('bottom', 1))
    }
    for part in parts.values():
        datum = seating[part['side']]
        part['model_height_mm'] = round(part['z'][1]-datum if part['side'] == 'top' else datum-part['z'][0], 6)
    connector = {}
    for side, depth in SECTORS.items():
        choices = {ref: part for ref, part in parts.items() if part['side'] == side}
        report = {}
        for key in ('body_xy', 'assembly', 'courtyard'):
            distances = sorted((round(-pcb_box[1]-part[key][3], 6), ref) for ref, part in choices.items())
            report[key] = {'nearest': distances[:3], 'inside_spec': [ref for gap, ref in distances if gap < depth]}
            if side == 'bottom':
                report[key]['inside_assumed_5p60_mm'] = [[ref, round(gap-DEPTH_CASE, 6)]
                                                      for gap, ref in distances if gap < DEPTH_CASE]
        connector[side] = report
    # Figure 2-7's 4.20 mm zone uses the key locality. Apply it across the
    # full width as a stricter supplemental screen.
    assert all(gap > 4.20 for gap, _ in connector['top']['assembly']['nearest'])
    hold = []
    for (cx, cy), _ in layout['hold_downs']:
        checks = {}
        for side in SECTORS:
            face_parts = {ref: part for ref, part in parts.items() if part['side'] == side or ref == 'J3'}
            checks[side] = {}
            for name in ('body_xy', 'assembly', 'courtyard'):
                gaps = [(rectangle_gap(part[name], cx, cy), ref) for ref, part in face_parts.items()]
                checks[side][name] = {
                    key: min((round(pair[i], 6), ref) for pair, ref in gaps)
                    for i, key in enumerate(('square', 'circle'))
                }
        hold.append(checks)
    _, j3 = models['J3']
    shared = BRepAlgoAPI_Common(pcb, j3)
    assert shared.IsDone()
    volume = GProp_GProps()
    BRepGProp.VolumeProperties_s(shared.Shape(), volume)
    assert not TopExp_Explorer(shared.Shape(), TopAbs_SOLID).More()
    assert abs(volume.Mass()) < 1e-8
    result = {
        'source_rfq': quote_path.name, 'fitted': len(parts), 'outline': layout['outline'],
        'laminate_STEP_bounds_mm': pcb_box, 'model_seating_Z_mm': seating,
        'connector': connector, 'parts': parts, 'hold_downs': layout['hold_downs'],
        'hold_down_checks': hold, 'copper_area_in_hold_downs_mm2': layout['copper_area_in_hold_downs'],
        'silk': ink, 'pcb_dnp_excluded_from_cpl': layout['DNP'], 'copper_only': layout['copper_only'],
        'J3_PTH_slots': slots, 'J3_laminate_intersection_mm3': volume.Mass(),
        'J3_nominal_below_dielectric_STEP_mm': round(pcb_box[2]-parts['J3']['z'][0], 6),
        'X61_cavity_measured': False, 'hold_down_screen_mm': 2*RADIUS,
        'bottom_connector_extra_depth_assumption_mm': DEPTH_CASE,
    }
    if alternate_cam:
        result['silk_before_mm'] = [row['ink_margin_to_circle_mm'] for row in prior_ink]
    output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    return result


def render(report):
    def text(x, y, value, style='normal'):
        return f'<text x="{x}" y="{y}" class="{style}">{escape(value)}</text>'

    def location(x, y, shift):
        return round(shift+(x-100)*12, 1), round(146+(y-70)*12, 1)

    def rect(x, y, width, height, fill, stroke='none'):
        return f'<rect x="{x}" y="{y}" width="{width:.3f}" height="{height:.3f}" fill="{fill}" stroke="{stroke}"/>'

    card = 'A3 NTC' if 'TH1' in report['parts'] else 'A3 60 Ω'
    panels = [text(40, 54, card + ' · X61 mounting review', 'title'),
              text(40, 88, 'First-article STEP, KiCad envelopes and Gerber legend · Dimensions in mm')]
    flagged = {ref for ref, _ in report['connector']['bottom']['assembly']['inside_assumed_5p60_mm']}
    for side, shift in (('top', 50), ('bottom', 480)):
        panels.append(text(shift, 123, 'Top face' if side == 'top' else 'Bottom face · same XY', 'sub'))
        points = ' '.join(f'{x},{y}' for x,y in (location(*point, shift) for point in report['outline']))
        panels.append(f'<polygon points="{points}" fill="#e8eef1" stroke="#577080" stroke-width="1.2"/>')
        depth = SECTORS[side]
        x,y = location(100,120.95-depth,shift)
        panels.append(f'<clipPath id="{side}-outline"><polygon points="{points}"/></clipPath>')
        panels.append(f'<g clip-path="url(#{side}-outline)">')
        panels.append(rect(x,y,360,depth*12,'#8ab6d0'))
        if side == 'bottom':
            x,y = location(100,120.95-DEPTH_CASE,shift)
            panels.append(rect(x,y,360,(DEPTH_CASE-depth)*12,'#e1b563'))
        else:
            x,y = location(110.4,120.95-4.20,shift)
            panels.append(rect(x,y,18,(4.20-depth)*12,'#8ab6d0'))
        panels.append('</g>')
        for (cx,cy), diameter in report['hold_downs']:
            x,y = location(cx,cy,shift)
            panels.extend([rect(x-RADIUS*12,y-RADIUS*12,RADIUS*24,RADIUS*24,'none','#58768c'),
                           f'<circle cx="{x}" cy="{y}" r="{RADIUS*12}" fill="none" stroke="#58768c" stroke-dasharray="4 3"/>',
                           f'<circle cx="{x}" cy="{y}" r="{diameter*6}" fill="#fff" stroke="#58768c"/>'])
        for ref, part in report['parts'].items():
            if part['side'] != side and ref != 'J3':
                continue
            x0,y0,x1,y1 = part['body_xy']
            x,y = location(x0,y0,shift)
            color = '#9db3b5' if ref != 'J3' else '#6586a1'
            panels.append(rect(x,y,(x1-x0)*12,(y1-y0)*12,color))
            if ref in flagged and side=='bottom':
                u0,v0,u1,v1 = part['assembly']
                xx,yy = location(u0,v0,shift)
                panels.append(rect(xx,yy,(u1-u0)*12,(v1-v0)*12,'none','#aa593a'))
        for measurement in report['silk']:
            if measurement['face'] != ('F' if side=='top' else 'B'):
                continue
            for margin, (x0,y0,x1,y1), width in measurement['plot_segments']:
                p,q = location(x0,y0,shift), location(x1,y1,shift)
                color = '#aa412d' if margin < 0 else '#527487'
                panels.append(f'<path d="M{p[0]} {p[1]}L{q[0]} {q[1]}" stroke="{color}" stroke-width="{width*12}" stroke-linecap="round"/>')
    bottom = report['connector']['bottom']
    side_notes = [
        ('sub', 'Socket entry'), ('normal', 'Top 3.20 · local key 4.20'),
        ('normal', 'Bottom F1 5.10 · deeper case 5.60'),
        ('normal', f'R120 model starts at {bottom["body_xy"]["nearest"][0][0]:.3f}'),
        ('normal', f'R22/R120 assembly starts at {bottom["assembly"]["nearest"][0][0]:.3f}'),
        ('sub', 'M2 mounting zones'),
        ('normal', 'Square and circle show 5.80 mm'),
        ('normal', ('Legend clears both mounting circles' if min(
            item['ink_margin_to_circle_mm'] for item in report['silk']) > 0 else 'VBUS ink reaches right-hand circle')),
        ('normal', 'Check actual head face and flat seating'),
        ('sub', 'J3 mid-mount USB-C'),
        ('normal', f'{report["J3_nominal_below_dielectric_STEP_mm"]:.3f} below dielectric STEP'),
        ('normal', 'No nominal shell / laminate overlap'),
        ('normal', 'Measure solder tail and chassis space'),
        ('sub', 'Assembly model'),
        ('normal', f'{report["fitted"]} matching CPL and STEP references'),
        ('normal', 'X61 cavity dimensions pending'),
    ]
    y = 157
    for style,line in side_notes:
        if style == 'sub':
            y += 19
        panels.append(text(875,y,line,style))
        y += 32
    panels.append(text(50,800,'Blue · Mini Card keepouts     Amber · 5.60 mm depth case     Red · flagged text and placement outlines'))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="830" viewBox="0 0 1280 830">'
            '<title>First-article A3 mechanical fit review</title><style>text{font:18px Segoe UI,sans-serif;fill:#203844}'
            '.title{font-size:31px;font-weight:bold}.sub{font-size:23px;font-weight:bold}</style>'
            '<rect width="1280" height="830" fill="#f4f8f9"/>' + ''.join(panels) + '</svg>\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--native']:
        path, refs, output = map(Path, sys.argv[2:])
        output.write_text(json.dumps(native_report(path, json.loads(refs.read_bytes()))), encoding='utf-8')
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--kicad-python', type=Path, required=True)
        parser.add_argument('--output', type=Path, required=True)
        parser.add_argument('--svg', type=Path, required=True)
        parser.add_argument('--alternate-cam', type=Path, help='Overlay staged CAM on the current first-article geometry')
        parser.add_argument('--engineering-package', type=Path, help='Use the SPI or NTC archive as both CAD and CAM source')
        args = parser.parse_args()
        report = analyze(args.kicad_python, args.output, args.alternate_cam, args.engineering_package)
        args.svg.write_text(render(report), encoding='utf-8')
