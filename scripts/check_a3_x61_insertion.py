"""Build the A3 WWAN inspection map from the first-article STEP and M1 CAM."""

import argparse
import csv
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_first_article_fit import SOURCE, rectangle_gap
from check_a3_x61_fit import ROOT, bounds, mounting_drills, read_step

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType

sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
from gerbonara import GerberFile
from gerbonara.graphic_objects import Arc, Flash

M1 = ROOT / 'review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip'
FIT = ROOT / 'docs/data/a3-first-article-fit.json'
DRAWINGS = ROOT / 'review/assets/manufacturing'
PREFIX = 'a3-x61-inspection'
MLCC = {
    'CL21A475KOCLRNC': 'https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN',
    'CL21A226MOCLRNC': 'https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21A226MOCLRNC_Spec.pdf#page=1',
}
PACKAGE_DRAWINGS = {
    # P2 0603 capacitors. Maximum body L, W, T from the applicable family drawings.
    'GRM188Z71A106KA73D': ((1.80, 1, 1), 'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf#page=2'),
    'GRM188R60J476ME15D': ((1.80, 1, 1), 'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf#page=2'),
    'CL10A226MPCNUBE': ((1.85, 1.05, .95), 'https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do'),
    'CL10A475KP8NNNC': ((1.70, .90, .90), 'https://product.samsungsem.com/mlcc/CL10A475KP8NNN.do'),
    'RC0402FR-07100KL': ((1.05, .55, .40),
                        'https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-07100KL'),
    'RC0402FR-074K7L': ((1.05, .55, .40),
                       'https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-074K7L'),
    'SN74HCS08PWR': ((6.60, 5.10, 1.20), 'https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=30'),
    'LFE5UM-25F-8BG381C': ((17.00, 17.00, 1.76),
                           'https://www.latticesemi.com/api/document/download?id=213#page=121'),
    'NCU15WF104F6SRC': ((1.05, .55, .55),
                       'https://www.murata.com/-/media/webrenewal/products/thermistor/ntc/ncu/ncu15-s.ashx?cvid=20240402040000000000&la=en#page=6'),
    'TLV1812DSGR': ((2.10, 2.10, .80), 'https://www.ti.com/lit/ds/symlink/tlv1812.pdf#page=48'),
    'TPS3895ADRYR': ((1.05, 1.50, .60), 'https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=33'),
    'TPS3897ADRYR': ((1.05, 1.50, .60), 'https://www.ti.com/lit/ds/symlink/tps3897.pdf#page=32'),
}
E1_DRAWINGS = {
    'BAV70M,315': ((1.02, .62, .55), 'https://assets.nexperia.com/documents/data-sheet/BAV70M.pdf#page=7'),
    'RC0201FR-07100KL': ((.63, .33, .26),
                         'https://yageogroup.com/component-documentation/download/specsheet/RC0201FR-07100KL'),
    'GRM033R61A104ME15D': ((.63, .33, .33),
                           'https://datasheet.octopart.com/GRM033R61A104ME15D-Murata-datasheet-44105443.pdf#page=1'),
}
MOUTH = ('R5', 'R120', 'R22', 'U22')
GAP_ALLOWANCE = .20  # Suggested first-article free gap after assembly, not a PCI-SIG specification.
HEAD_OFFSET = .20  # Inspection example. Use measured axis offset for the actual check.
ANGLES = (0, 2, 5, 10, 15, 20, 25, 30)


def profile(data):
    profiles = set()
    for segment in GerberFile.from_string(data.decode('ascii')).objects:
        start, end = (segment.x1, segment.y1), (segment.x2, segment.y2)
        center = direction = None
        if isinstance(segment, Arc):
            center = round(segment.x1 + segment.cx, 6), round(segment.y1 + segment.cy, 6)
            direction = segment.clockwise if start < end else not segment.clockwise
        profiles.add((min(start, end), max(start, end), center, direction))
    return profiles


def fingers(archive, prefix):
    """Read position, aperture and side of the 52 J1 gold fingers."""
    result = {}
    for face in ('F', 'B'):
        data = archive.read(f'CAM/{prefix}-{face}_Cu.gbr').decode('ascii')
        for item in GerberFile.from_string(data).objects:
            if not isinstance(item, Flash) or item.y > -117.75:
                continue
            pad = item.attrs.get('.P', ())
            if not pad or pad[0] != 'J1':
                continue
            if dict(item.aperture.attrs).get('.AperFunction') != ('ConnectorPad',):
                continue
            ref = int(pad[1])
            assert ref not in result
            result[ref] = (face, item.x, item.y, item.aperture.w, item.aperture.h)
    assert set(result) == set(range(1, 53))
    return result


def bottom_lip_limit(section, angle, pivot, lip_z):
    """Nearest distance at which a rectangular lower socket lip could meet a body.

    The X section is assumed to overlap. If the whole section is above the lip,
    return None. The transformed rectangle is clipped to z <= lip_z.
    """
    lo, hi, zlo, zhi = section
    c, s = cos(radians(angle)), sin(radians(angle))
    corners = [(u*c - (z-pivot)*s, pivot + u*s + (z-pivot)*c)
               for u, z in ((lo, zlo), (hi, zlo), (hi, zhi), (lo, zhi))]
    points = [u for u, z in corners if z <= lip_z]
    for (u, z), (v, w) in zip(corners, corners[1:] + corners[:1]):
        if (z < lip_z < w) or (w < lip_z < z):
            points.append(u + (v-u) * (lip_z-z) / (w-z))
    return round(min(points), 6) if points else None


def examine(folder, package=SOURCE, fit_path=FIT, *, unchanged_maxima=None):
    fit = json.loads(fit_path.read_bytes())
    assert fit['source_rfq'] == package.name
    with ZipFile(package) as a3, ZipFile(M1) as m1:
        step = folder / 'assembly.step'
        assembly_step, = ({'Assembly/A3-60R-assembly.step', 'Assembly/A3-NTC-assembly.step', 'Assembly/RAMP.step', 'Assembly/P2.step', 'Assembly/P2D.step', 'Assembly/P2E.step'}
                          & set(a3.namelist()))
        ramp = assembly_step in ('Assembly/RAMP.step', 'Assembly/P2.step', 'Assembly/P2D.step', 'Assembly/P2E.step')
        if assembly_step in ('Assembly/P2.step', 'Assembly/P2D.step', 'Assembly/P2E.step'):
            assert unchanged_maxima
            maxima = unchanged_maxima
        else:
            maxima = json.loads(a3.read('Checks/step-check.json'))['parts'] if ramp else {}
        step.write_bytes(a3.read(assembly_step))
        laminate, models = read_step(step)
        a3_outline = profile(a3.read('CAM/x61_accel-Edge_Cuts.gbr'))
        m1_outline = profile(m1.read('CAM/cn10_probe_card-Edge_Cuts.gbr'))
        holes = mounting_drills(a3.read('CAM/x61_accel-NPTH.drl'))
        assert holes == mounting_drills(m1.read('CAM/cn10_probe_card-NPTH.drl'))
        contact_map = fingers(a3, 'x61_accel')
        assert contact_map == fingers(m1, 'cn10_probe_card')
    common = m1_outline & a3_outline
    assert sum(any(y < -110 for _, y in edge[:2]) for edge in common) == 13
    assert all(y >= -76 for edge in a3_outline ^ m1_outline for _, y in edge[:2])
    assert laminate == fit['laminate_STEP_bounds_mm']
    assert models.keys() == fit['parts'].keys()
    tip_y, rear_y = laminate[1], laminate[4]
    bottom, top = laminate[2], laminate[5]
    sources = {}
    parts = {}
    drawings = {**PACKAGE_DRAWINGS, **E1_DRAWINGS} if assembly_step == 'Assembly/P2E.step' else PACKAGE_DRAWINGS
    for ref, (model, limits) in models.items():
        prior = fit['parts'][ref]
        assert (model, limits) == (prior['STEP_model'], [
            prior['body_xy'][0], -prior['body_xy'][3], prior['z'][0],
            prior['body_xy'][2], -prior['body_xy'][1], prior['z'][1]])
        x0, y0, z0, x1, y1, z1 = limits
        geometry = 'STEP bounds'
        mpn = prior['BOM']
        if mpn in MLCC:
            # The footprint rotation determines which side takes the longer dimension.
            width, depth = (1.45, 2.20) if x1-x0 < y1-y0 else (2.20, 1.45)
            dims, source = (width, depth, .95), MLCC[mpn]
        elif mpn in drawings:
            dims, source = drawings[mpn]
            # Use the installed orientation, including rotated supervisors.
            if (x1-x0 < y1-y0) != (dims[0] < dims[1]) and dims[0] != dims[1]:
                dims = dims[1], dims[0], dims[2]
        else:
            dims, source = None, None
        if dims:
            width, depth, height = dims
            cx, cy = prior['at']
            x0, x1, y0, y1 = cx-width/2, cx+width/2, -cy-depth/2, -cy+depth/2
            if prior['side'] == 'top':
                z1 = z0 + height
            else:
                z0 = z1 - height
            sources[mpn] = source
            geometry = 'Package drawing dimensions on STEP seating plane'
        if ramp and mpn in drawings:
            x0, y0, z0 = map(min, (x0, y0, z0), limits[:3])
            x1, y1, z1 = map(max, (x1, y1, z1), limits[3:])
            geometry = 'Envelope of STEP and oriented package drawing'
        if 'max_body_mm' in maxima.get(ref, {}):
            extra = maxima[ref]['max_body_mm']
            x0, y0, z0 = map(min, (x0, y0, z0), extra[:3])
            x1, y1, z1 = map(max, (x1, y1, z1), extra[3:])
            geometry = 'Envelope including assembly maximum in step-check.json'
        parts[ref] = {'face': prior['side'], 'mpn': mpn, 'basis': geometry,
                      'limits_xyz_mm': [round(v, 6) for v in (x0, y0, z0, x1, y1, z1)]}
    pivot = (bottom+top)/2
    mouth = []
    for ref in (("Q1", *MOUTH[1:]) if "Q1" in parts else MOUTH):
        x0, y0, z0, x1, y1, z1 = parts[ref]['limits_xyz_mm']
        section = (y0-tip_y, y1-tip_y, z0, z1)
        mouth.append({'ref': ref, 'face': parts[ref]['face'], 'x_mm': [x0, x1],
                      'modeled_body_start_mm': round(-tip_y-fit['parts'][ref]['body_xy'][3], 6),
                      'inspection_body_start_mm': round(section[0], 6),
                      'footprint_start_mm': round(-tip_y-fit['parts'][ref]['assembly'][3], 6),
                      'lower_lip_depth_limit_by_angle_mm':
                          [bottom_lip_limit(section, a, pivot, bottom) for a in ANGLES] if z0 < bottom else None})
    screws = []
    for (cx, cy), diameter in holes:
        for face in ('top', 'bottom'):
            ref_values = [(rectangle_gap(p['assembly'], cx, -cy)[1] + 2.90, ref)
                          for ref, p in fit['parts'].items() if p['side'] == face or ref == 'J3']
            reach, ref = min(ref_values)
            edge_distance = min(cx-laminate[0], laminate[3]-cx, rear_y-cy)
            screws.append({'x_mm': cx, 'y_mm': -cy, 'face': face, 'npth_mm': diameter,
                           'nearest_ref': ref, 'distance_to_assembly_mm': round(reach, 6),
                           'distance_to_board_edge_mm': round(edge_distance, 6),
                           'max_circular_bearing_od_at_example_offset_mm':
                               round(2*(min(edge_distance, reach)-HEAD_OFFSET), 6)})
    stations = []
    for ref in sorted(parts, key=lambda ref: (parts[ref]['face'], parts[ref]['limits_xyz_mm'][1], ref)):
        p = parts[ref]
        x0, y0, z0, x1, y1, z1 = p['limits_xyz_mm']
        projections = [('top', z1-top)] if p['face'] == 'top' else [('bottom', bottom-z0)]
        if ref == 'J3':
            projections.append(('bottom', bottom-z0))
        for face, height in projections:
            stations.append({'ref': ref, 'face': face, 'x0_mm': x0, 'x1_mm': x1,
                             's0_mm': round(y0-tip_y, 6), 's1_mm': round(y1-tip_y, 6),
                             'projection_from_laminate_mm': round(height, 6),
                             'inspection_gap_from_laminate_mm': round(height+GAP_ALLOWANCE, 6),
                             'basis': p['basis']})
    return {
        'A3': package.name, 'M1': M1.name, 'step_models_compared': len(models),
        'shared_contact_edge_CAM_segments': len(common), 'shared_mounting_NPTHs': len(holes),
        'shared_gold_finger_flashes': len(contact_map),
        'datum_STEP_laminate_mm': laminate, 'rotation_pivot_z_mm': pivot, 'angles_deg': ANGLES,
        'illustrative_lower_lip_z_mm': bottom, 'gap_allowance_mm': GAP_ALLOWANCE,
        'example_mount_axis_offset_mm': HEAD_OFFSET, 'measured_X61_FRU': None,
        'mouth': mouth, 'mounts': screws, 'package_dimension_sources': sources, 'stations': stations,
        'board_outline_xy_mm': fit['outline'],
    }


def write_step(path, report):
    """Create clearance solids in original STEP coordinates, separate from assembly."""
    doc = TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    root = tool.NewShape()
    TDataStd_Name.Set_s(root, TCollection_ExtendedString('A3_INSPECTION_CLEARANCE_NOT_PARTS'))
    _, tip_y, bottom, _, _, top = report['datum_STEP_laminate_mm']
    expected = []
    for row in report['stations']:
        ref, face = row['ref'], row['face']
        height = row['inspection_gap_from_laminate_mm']
        y = tip_y + row['s0_mm']
        z = top if face == 'top' else bottom-height
        x = row['x0_mm']
        length = row['s1_mm']-row['s0_mm']
        width = row['x1_mm']-x
        solid = BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), width, length, height).Shape()
        label = tool.AddShape(solid, False)
        key = f'{ref}_{face.upper()}_MIN_FREE_SPACE'
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(key))
        instance = tool.AddComponent(root, label, TopLoc_Location())
        TDataStd_Name.Set_s(instance, TCollection_ExtendedString(key))
        rgb = (.85, .47, .16) if face == 'bottom' else (.17, .55, .75)
        colors.SetColor(label, Quantity_Color(*rgb, Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorGen)
        expected.append(bounds(solid))
    tool.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    assert writer.Transfer(doc, STEPControl_AsIs) and int(writer.Write(str(path))) == 1
    reader = STEPControl_Reader()
    assert int(reader.ReadFile(str(path))) == 1 and reader.TransferRoots() == 1
    iterator = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    actual = []
    while iterator.More():
        actual.append(bounds(iterator.Current()))
        iterator.Next()
    assert sorted(actual) == sorted(expected)
    report['inspection_STEP_solids_reimported'] = len(actual)


def write_stations(path, report):
    columns = [*report['stations'][0], 'host_FRU', 'assembled_card_ID', 'measurement_or_photo_ID',
               'measured_free_depth_from_laminate_mm', 'measured_part_projection_mm',
               'residual_gap_mm', 'notes']
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        writer.writerows(report['stations'])


def render(report):
    def label(x, y, message, kind=''):
        return f'<text x="{x}" y="{y}" class="{kind}">{escape(message)}</text>'

    boxes = []
    ramp = 'revision' in report
    ntc = any(row['ref'] == 'TH1' for row in report['stations'])
    for side, shift, color in [('Top', 55, '#227d9b'), ('Bottom', 443, '#ad552f')]:
        boxes.append(label(shift, 140, f'{side} face' + (' · top view' if ramp else ''), 'sub'))
        scale = 10.3
        plate = ' '.join(f'{shift+(x-100)*scale:.2f},{164+(y-70)*scale:.2f}'
                         for x, y in report['board_outline_xy_mm'])
        boxes.append(f'<polygon points="{plate}" fill="#edf2f4" stroke="#8095a1"/>')
        for row in report['mounts']:
            if row['face'] == side.lower():
                x = shift + (row['x_mm']-100)*scale
                y = 164 + (row['y_mm']-70)*scale
                boxes.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{row["npth_mm"]*scale/2:.2f}" fill="#fff" stroke="#8095a1"/>')
        for row in report['stations']:
            if row['face'] != side.lower():
                continue
            x, y = shift+(row['x0_mm']-100)*scale, 164+(50.95-row['s1_mm'])*scale
            width = (row['x1_mm']-row['x0_mm'])*scale
            height = (row['s1_mm']-row['s0_mm'])*scale
            boxes.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{height:.2f}" fill="{color}" opacity=".42"/>')
            major = ('U1', 'J3') if side == 'Top' else ('U2', 'U10', 'U19', 'U40', 'U41', 'U22', 'J3', 'TH1', 'U44', 'U45')
            if ramp:
                major += ('U46', 'U47')
                if 'P2' in report['revision']:
                    major += ('U7',)
                if 'P2E' in report['revision']:
                    major += ('U48',)
            if row['ref'] in major:
                boxes.append(label(round(x+width/2, 1), round(y+height/2+4, 1), row['ref'], 'ref'))
        boxes.append(label(shift, 713, 'Contact edge · s = 0 mm', 'small'))
    boxes.extend([label(825, 140, 'Socket mouth · longitudinal limits', 'sub'),
                  label(825, 169, 'At 0°, from the contact edge. Dimensions in mm.', 'small'),
                  label(825, 204, 'Ref', 'small'), label(930, 204, 'Body', 'small'),
                  label(1050, 204, 'Footprint', 'small')])
    if ramp:
        boxes.append(label(1150, 204, 'Mask', 'small'))
    for index, row in enumerate(report['mouth']):
        y = 235+32*index
        boxes.extend([label(825, y, row['ref']), label(930, y, f"{row['inspection_body_start_mm']:.3f}"),
                      label(1050, y, f"{row['footprint_start_mm']:.3f}")])
        if ramp:
            boxes.append(label(1150, y, f"{row['cam_setback_mm']['Mask']:.3f}"))
    if ramp:
        boxes.append(label(825, 365, 'Bottom F1 5.10 mm · trial depth 5.60 mm', 'small'))
    boxes.extend([label(825, 398, 'Seated inspection depths', 'sub'),
                  label(825, 427, 'From the corresponding laminate face.', 'small'),
                  label(825, 452, '0.20 mm added to modeled projection.', 'small')])
    items = [('U1', 'top', 'FPGA, top'), ('J3', 'top', 'USB-C shell, top'), ('J3', 'bottom', 'USB-C shell, bottom'),
             ('U22', 'bottom', 'U22 TSSOP, bottom'), ('C94', 'bottom', 'Samsung 0805 group, bottom')]
    if ntc:
        items.extend([('TH1', 'bottom', 'TH1 thermistor, bottom'), ('U45', 'bottom', 'U45 comparator, bottom'),
                      ('U44', 'bottom', 'U44 supervisor, bottom')])
    else:
        items.append(('U10', 'bottom', 'SC-70 group, bottom'))
    if ramp:
        items[-2:] = [('U46', 'top', 'U46 load switch, top'), ('U47', 'bottom', 'U47 supervisor, bottom')]
        if 'P2' in report['revision']:
            items[-1] = ('U7', 'top', 'U7 comparator, top')
            if 'P2E' in report['revision']:
                items[-2] = ('U48', 'top', 'U48 supervisor, top')
    for index, (ref, face, title) in enumerate(items):
        row = next(r for r in report['stations'] if (r['ref'], r['face']) == (ref, face))
        boxes.append(label(825, 485+30*index, title))
        boxes.append(label(1110, 485+30*index, f"{row['inspection_gap_from_laminate_mm']:.4f}".rstrip('0')))
    boxes.append(label(825, 725, 'X61 cavity measurements pending.', 'small'))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="750" viewBox="0 0 1220 750">'
            '<title>A3 WWAN clearance inspection map</title><style>text{font:18px Segoe UI,sans-serif;fill:#183647}'
            '.title{font-size:34px;font-weight:700}.sub{font-size:23px;font-weight:600}'
            '.small{font-size:16px}.ref{font-size:13px;text-anchor:middle;font-weight:600}</style>'
            '<rect width="1220" height="750" fill="#f8fbfc"/>'
            + label(55, 64, report.get('revision', 'A3 NTC' if ntc else 'A3 60 Ω') + ' · WWAN clearance inspection', 'title')
            + label(55, 96, 'Blue and orange show body limits. Mask values come from Gerber. Check solder fillets on the assembled card.' if ramp else 'Seated footprint map from STEP geometry and package drawing limits.', 'small')
            + ''.join(boxes) + '</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engineering-package', type=Path, default=SOURCE)
    parser.add_argument('--fit', type=Path, default=FIT)
    parser.add_argument('--svg', type=Path, default=(DRAWINGS / PREFIX).with_suffix('.svg'))
    parser.add_argument('--step', type=Path, default=(DRAWINGS / PREFIX).with_suffix('.step'))
    parser.add_argument('--csv', type=Path, default=ROOT / f'docs/manufacturing/{PREFIX}.csv')
    parser.add_argument('--json', type=Path, default=ROOT / f'docs/data/{PREFIX}.json')
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        report = examine(Path(folder), args.engineering_package, args.fit)
    write_step(args.step, report)
    write_stations(args.csv, report)
    args.svg.write_text(render(report), encoding='utf-8', newline='\n')
    args.json.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
