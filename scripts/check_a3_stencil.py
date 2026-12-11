"""Check the A3 first-article stencil against the KiCad paste plots and fitted BOM."""

import csv
from collections import Counter, defaultdict
from io import StringIO
import json
from math import dist, pi
from pathlib import Path
import re
import sys
from sys import version_info
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
dependency_dir = 'routing-deps' if version_info[:2] == (3, 11) else 'stencil-deps'
sys.path.append(str(ROOT / 'build' / dependency_dir))

from gerbonara import ExcellonFile, GerberFile
from gerbonara.apertures import ApertureMacroInstance, CircleAperture, ObroundAperture, RectangleAperture
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import MM, Tag
from shapely import union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree


CAM = 'CAM/x61_accel-{}_Paste.gbr'
BOM = 'Assembly/A3-BOM-QUOTATION.csv'
CPL = 'Assembly/A3-CPL-QUOTATION.csv'
FILL = 'CAM/A3-via-in-pad.csv'
SKIP = {'R1', 'R2', 'C166'}
SIZES_MM = (.08, .09, .10, .12)
TARGET = .66


def suppress_dnp(data):
    # Each matched X2 component block ends by clearing its object attributes.
    # Only flashes may be removed here, so modal aperture selection stays intact.
    pattern = rb'(?m)^%TO\.C,(R1|R2|C166)\*%\r?\n((?:X[+-]?\d+Y[+-]?\d+D03\*\r?\n)+)%TD\*%\r?\n'
    return re.sub(pattern, b'', data)


def geometry(flash):
    """Use the actual opening, including KiCad macro corner radii and chamfers."""
    aperture = flash.aperture
    if isinstance(aperture, CircleAperture):
        radius = aperture.diameter / 2
        return ('circle', (radius,), pi * radius**2, 2 * pi * radius)
    if isinstance(aperture, RectangleAperture):
        w, h = aperture.w, aperture.h
        return ('rectangle', (w, h), w * h, 2 * (w + h))
    if isinstance(aperture, ObroundAperture):
        w, h = aperture.w, aperture.h
        radius, centerline = min(w, h) / 2, abs(w - h)
        return ('obround', (w, h), pi * radius**2 + 2 * radius * centerline, 2 * pi * radius + 2 * centerline)

    assert isinstance(aperture, ApertureMacroInstance), type(aperture)
    if aperture.macro.name == 'RoundRect':
        radius, *coords = aperture.parameters[:9]
        points = list(zip(coords[::2], coords[1::2]))
    else:
        assert aperture.macro.name.startswith('FreePoly'), aperture.macro.name
        polygon, = flash.to_primitives(unit=MM)
        points = polygon.outline[:-1]
        assert polygon.outline[0] == polygon.outline[-1]
        points = [(x - flash.x, y - flash.y) for x, y in points]
        radius = 0
    edges = list(zip(points, points[1:] + points[:1]))
    core_area = abs(sum(ax*by - ay*bx for (ax, ay), (bx, by) in edges)) / 2
    core_perimeter = sum(dist(start, end) for start, end in edges)
    assert core_area > 0
    area = core_area + core_perimeter * radius + pi * radius**2
    perimeter = core_perimeter + 2 * pi * radius
    return (aperture.macro.name, tuple(round(n, 8) for point in points for n in point) + (radius,),
            area, perimeter)


def flash_objects(data):
    gerber = GerberFile.from_string(data.decode('ascii'))
    rows = []
    for source in gerber.objects:
        flash = source.converted(MM)
        assert isinstance(flash, Flash) and flash.polarity_dark
        ref, = flash.attrs['.C']
        kind, shape, area, perimeter = geometry(flash)
        rows.append((flash, ref, (ref, flash.x, flash.y, kind, shape), area, perimeter))
    return rows


def flash_polygon(flash, kind, dimensions):
    if kind == 'circle':
        return Point(flash.x, flash.y).buffer(dimensions[0], quad_segs=96)
    if kind == 'rectangle':
        w, h = dimensions
        return box(flash.x-w/2, flash.y-h/2, flash.x+w/2, flash.y+h/2)
    if kind == 'obround':
        w, h = dimensions
        dx, dy = (w - min(w, h)) / 2, (h - min(w, h)) / 2
        shape = LineString(((flash.x-dx, flash.y-dy), (flash.x+dx, flash.y+dy)))
        return shape.buffer(min(w, h)/2, quad_segs=96)
    radius = dimensions[-1]
    shape = Polygon([(flash.x+x, flash.y+y) for x, y in zip(dimensions[:-1:2], dimensions[1:-1:2])])
    return shape.buffer(radius, quad_segs=96) if radius else shape


def physical_openings(rows, mask, drills, filled):
    """Merge intentional same-land flashes and verify stencil/drill intersections."""
    by_ref = defaultdict(list)
    for flash, ref, key, area, perimeter in rows:
        by_ref[ref].append((flash_polygon(flash, *key[3:]), (flash.x, flash.y, area, perimeter)))
    actual = []
    cavities = []
    for ref, profiles in by_ref.items():
        polygons = [shape for shape, _ in profiles]
        merged = union_all(polygons)
        contours = list(merged.geoms) if merged.geom_type == 'MultiPolygon' else [merged]
        actual.extend((ref, contour) for contour in contours)
        if len(contours) == len(polygons):
            cavities.extend((ref, *measurements) for _, measurements in profiles)
        else:
            cavities.extend((ref, shape.centroid.x, shape.centroid.y, shape.area, shape.length)
                            for shape in contours)
    shapes = [contour for _, contour in actual]
    assert all(shape.geom_type == 'Polygon' and not shape.interiors and shape.is_valid for shape in shapes)
    tree = STRtree(shapes)
    nearest = min((shape.distance(shapes[j]), min(i, j), max(i, j))
                  for i, shape in enumerate(shapes) for j in tree.query(shape.buffer(.25)) if j > i)
    width, i, j = nearest
    assert width > .10
    mask_shapes = [flash_polygon(flash, *key[3:]) for flash, _, key, _, _ in flash_objects(mask)]
    mask_tree = STRtree(mask_shapes)
    cap_count = 0
    exposed = []
    shield_slots = []
    for drill in drills:
        if isinstance(drill, Flash):
            point = round(drill.x, 6), round(drill.y, 6)
            bore = Point(point).buffer(drill.tool.diameter / 2, quad_segs=96)
            contacts = tree.query(bore, predicate='intersects')
            if point in filled:
                cap_count += bool(len(contacts))
                continue
            if not len(contacts):
                continue
            exposed_bore = bore.intersection(union_all([mask_shapes[k] for k in mask_tree.query(bore)]))
            for k in contacts:
                overlap = exposed_bore.intersection(shapes[k]).area
                if overlap > .000001:
                    exposed.append({'reference': actual[k][0], 'center_CAM_mm': list(point),
                                    'design_bore_mm': drill.tool.diameter,
                                    'paste_and_mask_overlap_mm2': round(overlap, 6)})
        else:
            assert isinstance(drill, Line)
            slot = LineString(((drill.x1, drill.y1), (drill.x2, drill.y2))).buffer(drill.tool.diameter / 2)
            shield_slots.append(round(min(shape.distance(slot) for shape in shapes), 5))
    assert len(shield_slots) == 4 and min(shield_slots) > .70
    report = {
        'physical_openings': len(actual),
        'overlapping_flashes_merged_by_ref': {ref: len(profiles) - sum(r == ref for r, _ in actual)
                                              for ref, profiles in by_ref.items()
                                              if len(profiles) != sum(r == ref for r, _ in actual)},
        'minimum_web_mm': round(width, 5), 'minimum_web_refs': [actual[i][0], actual[j][0]],
        'type_vii_bores_touching_paste': cap_count, 'plated_USB_shield_slot_min_paste_gaps_mm': shield_slots,
        'unfilled_bore_within_paste_and_mask': sorted(exposed, key=lambda row: (row['reference'], row['center_CAM_mm'])),
    }
    if 'U2' in by_ref:
        u2 = [shape for ref, shape in actual if ref == 'U2']
        u2_outline = union_all(u2)
        spacing, neighbor = min((u2_outline.distance(shape), ref) for ref, shape in actual if ref != 'U2')
        report['U2_foil_step_screen'] = {
            'physical_openings': len(u2),
            'nominal_total_volume_nL_80um': round(u2_outline.area * 80, 3),
            'nominal_total_volume_nL_100um': round(u2_outline.area * 100, 3),
            'nearest_other_opening_mm': round(spacing, 5),
            'nearest_other_reference': neighbor,
            'two_sided_keepout_screen_mm': round(.90 * .020 / .025 + .65, 2),
        }
    return report, cavities


def screen(read, read_native_paste=None, *, expected_filled_vias=168):
    def csv_rows(name):
        return list(csv.DictReader(StringIO(read(name).decode('utf-8-sig'))))

    bom = {row['Reference']: row['Quote MPN'] for row in csv_rows(BOM) if not row['DNP']}
    places = {row['Ref']: row['Side'] for row in csv_rows(CPL)}
    assert bom.keys() == places.keys() and not (SKIP & bom.keys())
    fill = {(float(row['CAD X mm']), float(row['CAD Y mm'])): row for row in csv_rows(FILL)}
    assert len(fill) == expected_filled_vias
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='.*G90 header statement found after end of header.*', category=SyntaxWarning)
        drills = [obj.converted(MM) for obj in ExcellonFile.from_string(read('CAM/x61_accel-PTH.drl').decode('ascii')).objects]
    holes = {(round(drill.x, 6), round(drill.y, 6)): drill.tool.diameter
             for drill in drills if isinstance(drill, Flash)}
    process = {(float(row['CAD x mm']), float(row['CAD y mm'])): row
               for row in csv_rows('CAM/A3-all-via-process-screen.csv')}
    assert len(holes) == len(process)
    assert {(float(row['CAM x mm']), float(row['CAM y mm'])) for row in process.values()} == holes.keys()
    assert set(fill) == {pos for pos, row in process.items() if row['Type VII'] == 'True'}
    fill_points = set()
    for position, row in fill.items():
        process_row = process[position]
        center = float(process_row['CAM x mm']), float(process_row['CAM y mm'])
        assert max(abs(value-float(row[axis])) for value, axis in zip(center, ('CAM X mm','CAM Y mm'))) <= .00051
        assert holes[center] == float(row['CAD hole mm'])
        fill_points.add(center)
    assert len(fill_points) == len(fill)
    outputs, screen_rows, side_report = {}, [], {}
    for side, side_name in (('F', 'top'), ('B', 'bottom')):
        native = (read_native_paste or read)(CAM.format(side))
        filtered = suppress_dnp(native)
        originals = flash_objects(native)
        assembly = flash_objects(filtered)
        expected = Counter(key for _, ref, key, _, _ in originals if ref not in SKIP)
        assert Counter(key for _, _, key, _, _ in assembly) == expected
        assert {ref for _, ref, _, _, _ in assembly} == {ref for ref in places if places[ref] == side_name}
        removed = Counter(ref for _, ref, _, _, _ in originals if ref in SKIP)
        assert removed == ({'R1':2, 'R2':2} if side == 'F' else {})
        report = {
            'native_gerber_flashes': len(originals), 'assembly_gerber_flashes': len(assembly),
            'fitted_references': sum(value == side_name for value in places.values()),
            'removed_DNP_apertures': dict(removed), 'foil_options': {},
        }
        geometry_report, cavities = physical_openings(
            assembly, read(f'CAM/x61_accel-{side}_Mask.gbr'), drills, fill_points)
        report.update(geometry_report)
        assert not report['unfilled_bore_within_paste_and_mask'], (side, report['unfilled_bore_within_paste_and_mask'])
        for thickness in SIZES_MM:
            by_ref = defaultdict(list)
            for ref, _, _, area, perimeter in cavities:
                by_ref[ref].append(area / (perimeter * thickness))
            under = {ref: sum(ratio < TARGET - 1e-9 for ratio in ratios)
                     for ref, ratios in sorted(by_ref.items()) if min(ratios) < TARGET - 1e-9}
            report['foil_options'][f'{thickness:.2f}'] = {
                'minimum_area_ratio': round(min(map(min, by_ref.values())), 5),
                'apertures_below_target': sum(under.values()), 'below_target_by_ref': under,
            }
        for ref, x, y, area, perimeter in cavities:
            screen_rows.append((side_name, ref, bom[ref], x, y, area, perimeter))
        side_report[side_name] = report
        outputs[CAM.format(side)] = filtered
    sites = {}
    for ref in ('U1', 'U2', 'U13', 'U44', 'J3', 'C79', 'C161'):
        data = [row for row in screen_rows if row[1] == ref]
        count = Counter((round(row[5], 8), round(row[6], 8)) for row in data)
        sites[ref] = {
            'side': places[ref], 'mpn': bom[ref], 'physical_openings': len(data),
            'profiles': [{'count': n, 'area_mm2': a, 'perimeter_mm': p,
                          'area_ratio_80um': round(a / (p * .08), 5),
                          'geometric_volume_80um_nL_each': round(a * 80, 4),
                          'geometric_volume_100um_nL_each': round(a * 100, 4)}
                         for (a, p), n in sorted(count.items())],
        }
    assert sites['U1']['physical_openings'] == 381 and sites['J3']['physical_openings'] == 18
    assert sites['U13']['physical_openings'] == 5 and sites['U44']['physical_openings'] == 6
    assert all(not side['foil_options']['0.08']['apertures_below_target'] for side in side_report.values())
    report = {'target_area_ratio': TARGET, 'quote_foil_mm': .08, 'sides': side_report,
              'type_vii_drill_positions_matched': len(fill_points),
              'inspection_sites': sites,
              'volume_basis': 'Opening area multiplied by nominal foil thickness, before transfer losses.'}
    outputs['Checks/A3-stencil-audit.json'] = (json.dumps(report, indent=2) + '\n').encode()
    notes = StringIO(newline='')
    writer = csv.writer(notes, lineterminator='\n')
    writer.writerow(('Side', 'Reference', 'MPN', 'CAM X (mm)', 'CAM Y (mm)', 'Area (mm2)', 'Perimeter (mm)',
                     'Area ratio 80 um', 'Area ratio 100 um', 'Nominal cavity 80 um (nL)'))
    for side, ref, mpn, x, y, area, perimeter in sorted(screen_rows):
        writer.writerow((side, ref, mpn, f'{x:.6f}', f'{y:.6f}', f'{area:.8f}', f'{perimeter:.8f}',
                         f'{area/(perimeter*.08):.5f}', f'{area/(perimeter*.10):.5f}', f'{area*80:.4f}'))
    outputs['Checks/A3-stencil-apertures.csv'] = notes.getvalue().encode()
    return outputs


def preview(files, outline):
    edge = GerberFile.from_string(outline.decode('ascii'))
    boundary = ''.join(str(item) for item in edge.svg_objects(fg='#8497a7', bg='#102231'))
    panels = []
    for index, (side, caption) in enumerate((('F','Top'), ('B','Bottom · top-view coordinates'))):
        openings = []
        for flash, _, _, area, perimeter in flash_objects(files[CAM.format(side)]):
            color = '#ffbd68' if area / (perimeter * .10) < TARGET - 1e-9 else '#87ccd8'
            openings.extend(str(primitive.to_svg(fg=color, bg='#102231', tag=Tag))
                            for primitive in flash.to_primitives(unit=MM))
        x = 4 + index * 37
        panels.append(f'<text x="{x}" y="8" font-size="2.35">{caption}</text>'
                      f'<svg x="{x}" y="11" width="31" height="52" viewBox="99.5 69.5 31 52">'
                      '<rect x="99.5" y="69.5" width="31" height="52" rx=".7" fill="#102231"/>'
                      f'<g transform="scale(1 -1)">{boundary}{"".join(openings)}</g></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 77 71">'
           '<rect width="77" height="71" fill="#e9f1f4"/>'
           '<g font-family="sans-serif" fill="#162f42">'
           '<text x="4" y="4.5" font-size="2.8">A3 60 Ω · assembly stencil</text>'
           + ''.join(panels) +
           '<rect x="4" y="65.5" width="2" height="2" rx=".4" fill="#eea248"/>'
           '<text x="7.4" y="67.1" font-size="1.9">Area ratio below 0.66 with a 0.10 mm foil</text></g></svg>')
    return svg.encode()


if __name__ == '__main__':
    rfq = ROOT / 'review/a3-60r-first-article-rfq.zip'
    cad = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
    with ZipFile(rfq) as archive, ZipFile(cad) as native:
        files = screen(archive.read, native.read)
        assert all(files[name] == archive.read(name) for name in files)
