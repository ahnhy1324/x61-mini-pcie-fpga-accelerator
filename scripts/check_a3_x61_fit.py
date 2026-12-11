"""Measure assembly STEP clearances for the current A3 Full-Mini F1 card.

Run with Python 3.12 and cadquery-ocp. The review archive supplies the STEP,
the assembly placement list and the source PCB. Output dimensions are in mm.
"""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from html import escape
import io
import json
from math import hypot
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/ocpdeps'))
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool


BOARD = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
ARCHIVE = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'
MINI_CARD = 'https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf'
HMM = 'https://thinkpads.com/support/hmm/hmm_pdf/42x3550_04.pdf#page=83'
HEIGHTS = {
    'TPS2553DBVR': (1.45, 'https://www.ti.com/lit/ds/symlink/tps2553.pdf'),
    'TPS2553DRVT': (0.80, 'https://www.ti.com/lit/ds/symlink/tps2553.pdf'),
    'TPS3808G18DBVR': (1.45, 'https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=36'),
    'TPS3808G18DRVR': (0.80, 'https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=33'),
    'TPS22918DBVR': (1.45, 'https://www.ti.com/product/TPS22918/part-details/TPS22918DBVR'),
    'TPS22919DCKR': (1.10, 'https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=24'),
    'C1608X7R1C105K080AC': (0.90, 'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1C105K080AC'),
    '93LC56BT-I/OT': (1.45, 'https://ww1.microchip.com/downloads/en/DeviceDoc/21794b.pdf#page=14'),
    '93LC56BT-E/MNY': (0.80, 'https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=32'),
    'CL21A475KOCLRNC': (0.95, 'https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN'),
    'CL21A226MOCLRNC': (0.95, 'https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do'),
}
TOP_LIMIT, BOTTOM_LIMIT = 2.40, 1.35
BOTTOM_CONNECTOR, DEEPER_CONNECTOR = 5.10, 5.60
HOLD_DOWN_WIDTH = 5.80


def digest(data):
    return sha256(data).hexdigest()


def rows(data, key):
    return {r[key]: r for r in csv.DictReader(io.StringIO(data.decode('utf-8-sig')))}


def mounting_drills(data):
    """Read the single round tool and both absolute decimal NPTH locations."""
    lines = data.decode('ascii').splitlines()
    tools = [float(m[1]) for line in lines if (m := re.fullmatch(r'T\d+C(\d+\.\d+)', line))]
    centers = [(float(m[1]), float(m[2])) for line in lines
               if (m := re.fullmatch(r'X(-?\d+\.\d+)Y(-?\d+\.\d+)', line))]
    if len(tools) != 1 or len(centers) != 2:
        raise ValueError('Expected one round NPTH tool and two mounting drills')
    return [(center, tools[0]) for center in sorted(centers)]


def name(label):
    attribute = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), attribute):
        return attribute.Get().ToExtString()
    return ''


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return [round(float(value), 6) for value in box.Get()]


def read_step_instances(path):
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError(f'Cannot read assembly STEP at {path}')
    doc = TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
    if not reader.Transfer(doc):
        raise ValueError('Cannot load assembly component instances')
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    shape_tool.GetFreeShapes(roots)
    if roots.Length() != 1:
        raise ValueError(f'Expected one assembly root, found {roots.Length()}')
    components = TDF_LabelSequence()
    shape_tool.GetComponents_s(roots.Value(1), components, False)
    result, board = {}, None
    for index in range(1, components.Length() + 1):
        instance = components.Value(index)
        model = TDF_Label()
        shape_tool.GetReferredShape_s(instance, model)
        ref, part = name(instance), name(model)
        if part.endswith('_PCB'):
            board = shape_tool.GetShape_s(instance)
        elif ref and not ref.startswith('=>'):
            if ref in result:
                raise ValueError(f'Duplicate STEP component reference {ref}')
            result[ref] = (part, shape_tool.GetShape_s(instance))
    if board is None:
        raise ValueError('Missing laminate in assembly STEP')
    return board, result


def read_step(path):
    board, models = read_step_instances(path)
    return bounds(board), {ref: (part, bounds(shape)) for ref, (part, shape) in models.items()}


def main_report(path):
    with ZipFile(path) as archive:
        pcb_hash = digest(archive.read('Hardware/Card/x61_accel.kicad_pcb'))
        step = archive.read('Evidence/3D/assembly.step')
        settings = json.loads(archive.read('Evidence/a3-routed-review.json'))
        bom = rows(archive.read('Evidence/BOM-REVIEW.csv'), 'Reference')
        positions = rows(archive.read('Evidence/CPL-REVIEW.csv'), 'Ref')
        drill_name, = (n for n in settings['CAM']['gerber_drill_sha256'] if n.endswith('-NPTH.drl'))
        drill_data = archive.read('CAM-REVIEW-ONLY/' + drill_name)
    if pcb_hash != digest(BOARD.read_bytes()) or pcb_hash != settings['board_sha256']:
        raise ValueError('Review archive and working PCB disagree')
    if digest(step) != settings['output_sha256']['assembly.step']:
        raise ValueError('STEP checksum differs from review manifest')
    if digest(drill_data) != settings['CAM']['gerber_drill_sha256'][drill_name]:
        raise ValueError('Mounting drill checksum differs from review manifest')
    with TemporaryDirectory() as tmp:
        step_path = Path(tmp) / 'a3-assembly.step'
        step_path.write_bytes(step)
        board, models = read_step(step_path)
    unmatched = set(positions).symmetric_difference(models)
    if unmatched != {'J1', 'J2'} or not set(models) <= set(bom):
        raise ValueError(f'STEP/CPL mismatch: {sorted(unmatched)}')
    seating = {
        side: Counter(box[index] for ref, (_, box) in models.items()
                      if positions[ref]['Side'] == side and ref != 'J3').most_common(1)[0][0]
        for side, index in [('top', 2), ('bottom', 5)]
    }
    if not seating['bottom'] < board[2] < board[5] < seating['top']:
        raise ValueError('Invalid STEP seating datum')

    screen = []
    for ref, (model, box) in sorted(models.items()):
        side = positions[ref]['Side']
        if side == 'top':
            height, limit = box[5] - seating[side], TOP_LIMIT
        else:
            height, limit = seating[side] - box[2], BOTTOM_LIMIT
        mpn = bom[ref]['MPN'] or bom[ref]['Value'].replace('_', '/')
        package_max, source = HEIGHTS.get(mpn, (None, None))
        screen.append({
            'ref': ref, 'side': side, 'mpn_or_value': mpn, 'step_model': model,
            'step_bounds_mm': box, 'body_height_from_seating_mm': round(height, 6),
            'limit_mm': limit, 'datasheet_max_height_mm': package_max, 'datasheet': source,
            'edge_backset_mm': round(box[1] - board[1], 6),
        })
    sides = {side: [p for p in screen if p['side'] == side] for side in seating}
    connector = {
        side: {'nearest': closest['ref'], 'step_body_backset_mm': closest['edge_backset_mm']}
        for side, group in sides.items()
        for closest in [min(group, key=lambda part: part['edge_backset_mm'])]
    }
    connector['top']['global_screen_mm'] = 3.20
    connector['top']['conservative_full_width_key_screen_mm'] = 4.20
    connector['bottom'].update({
        'F1_screen_mm': BOTTOM_CONNECTOR,
        'additional_depth_screen_mm': DEEPER_CONNECTOR,
        'step_body_margin_to_F1_mm': round(connector['bottom']['step_body_backset_mm'] - BOTTOM_CONNECTOR, 6),
        'step_body_margin_to_additional_depth_mm': round(connector['bottom']['step_body_backset_mm'] - DEEPER_CONNECTOR, 6),
    })
    holes = []
    for (cx, cy), diameter in mounting_drills(drill_data):
        body_distances = []
        for part in screen:
            x0, y0, _, x1, y1, _ = part['step_bounds_mm']
            dx, dy = max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1)
            radius = HOLD_DOWN_WIDTH / 2
            body_distances.append((max(dx, dy) - radius, hypot(dx, dy) - radius, part['ref']))
        square, _, square_ref = min(body_distances)
        _, radial, radial_ref = min(body_distances, key=lambda row: row[1])
        holes.append({'center_step_XY_mm': [cx, cy], 'NPTH_diameter_mm': diameter,
                      'nearest_to_square': square_ref, 'signed_square_margin_mm': round(square, 6),
                      'nearest_to_circle': radial_ref, 'signed_circle_margin_mm': round(radial, 6)})
    over_model = [p['ref'] for p in screen if p['body_height_from_seating_mm'] > p['limit_mm']]
    over_mpn = [p['ref'] for p in screen if (p['datasheet_max_height_mm'] or 0) > p['limit_mm']]
    return {
        'board_sha256': pcb_hash, 'assembly_step_sha256': digest(step),
        'mounting_drill_sha256': digest(drill_data), 'component_models': len(screen),
        'laminate_step_bounds_mm': board, 'component_seating_step_Z_mm': seating,
        'references': {'card_height': MINI_CARD + '#page=18', 'card_keepouts': MINI_CARD + '#page=19',
                       'X61_hardware_maintenance_manual': HMM},
        'connector_insertion': connector, 'hold_downs': holes, 'hold_down_square_and_circle_mm': HOLD_DOWN_WIDTH,
        'X61_screw_thread_and_length': 'M2 × 2.5 mm', 'X61_screw_torque_Nm': 0.157,
        'X61_host_cavity_measured': False, 'height_over_limit_by_STEP': over_model,
        'height_over_limit_by_datasheet': over_mpn,
        'j3_below_laminate_mm': round(board[2] - models['J3'][1][2], 6),
        'j3_below_seating_datum_mm': round(seating['bottom'] - models['J3'][1][2], 6),
        'parts': screen,
    }


def render(report):
    style = '''<style>text{font-family:Segoe UI, sans-serif;fill:#172838} .small{font-size:14px}.label{font-size:16px;font-weight:600}.title{font-size:29px;font-weight:650}.muted{fill:#4b6173}.sub{font-size:18px;font-weight:650}</style>'''
    def txt(x, y, s, css='small'):
        return f'<text x="{x}" y="{y}" class="{css}">{escape(s)}</text>'

    def rect(x, y, w, h, color, stroke='none'):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="{stroke}"/>'

    def location(x, y):
        return round(42 + (x - 100) * 10, 3), round(115 + (-y - 70) * 10, 3)

    tiles = [rect(0, 0, 1080, 715, '#f7fafc'), txt(42, 45, 'A3  X61 WWAN 장착 공간 검토', 'title'),
             txt(42, 71, f'PCB {report["board_sha256"][:12]}  ·  STEP 실장 모델 {report["component_models"]}개', 'muted'),
             txt(42, 101, '하면 장착 위치 · 상면과 동일한 X/Y 방향', 'label'),
             rect(42, 115, 300, 509.5, '#e6edf1', '#829caf'),
             rect(42, 573.5, 300, 51, '#d5e5f4'), rect(42, 568.5, 300, 5, '#fcdd8d')]
    for hole in report['hold_downs']:
        x, y = location(*hole['center_step_XY_mm'])
        tiles += [rect(x - 29, y - 29, 58, 58, 'none', '#335f87'),
                  f'<circle cx="{x}" cy="{y}" r="13" fill="#f7fafc" stroke="#335f87"/>']
    for part in report['parts']:
        if part['side'] != 'bottom' and part['ref'] != 'J3':
            continue
        x0, y0, _, x1, y1, _ = part['step_bounds_mm']
        x, y = location(x0, y1)
        color = '#d46a51' if part['ref'] in report['height_over_limit_by_datasheet'] else '#9ab7c5'
        if part['ref'] == 'J3':
            color = '#7f93b4'
        tiles.append(rect(x, y, round((x1 - x0) * 10, 3), round((y1 - y0) * 10, 3), color))
        if part['ref'] in report['height_over_limit_by_datasheet'] or part['ref'] == 'J3':
            tiles.append(txt(x + 2, y + 15, part['ref']))
    tiles += [txt(42, 648, '커넥터 끝'), txt(42, 673, '파랑 5.10 mm · 노랑 추가 0.50 mm'),
              txt(387, 109, '하면 높이와 부품 도면', 'sub'),
              txt(387, 138, 'Mini Card 하면 1.35 mm · 갈색 표시는 데이터시트 최대 초과', 'muted')]
    groups = [p for p in report['parts'] if p['ref'] in report['height_over_limit_by_datasheet']]
    groups.sort(key=lambda part: int(part['ref'][1:]))
    for index, part in enumerate(groups):
        y = 179 + index * 53
        tiles += [txt(388, y, f'{part["ref"]}  {part["mpn_or_value"]}', 'label'),
                  rect(653, y - 15, 360, 19, '#e6edf1'),
                  rect(653, y - 15, part['datasheet_max_height_mm'] * 200, 19, '#d46a51'),
                  f'<line x1="923" x2="923" y1="{y - 21}" y2="{y + 10}" stroke="#284d68" stroke-width="2"/>',
                  txt(956, y, f'{part["datasheet_max_height_mm"]:.2f}')]
    if not groups:
        tiles.append(txt(387, 182, '입력 부품 도면에서 확인된 한도 초과 0개'))
    bottom = report['connector_insertion']['bottom']
    tiles += [txt(387, 463, '소켓 삽입과 고정', 'sub'),
              txt(387, 493, f'최인접 하면 몸체 {bottom["nearest"]}  {bottom["step_body_backset_mm"]:.3f} mm'),
              txt(387, 520, f'F1 5.10 mm 대비 +{bottom["step_body_margin_to_F1_mm"]:.3f} mm'),
              txt(387, 547, f'5.60 mm 가정 대비 +{bottom["step_body_margin_to_additional_depth_mm"]:.3f} mm'),
              txt(387, 574, f'J3 금속 쉘  ·  하면 라미네이트 기준 {report["j3_below_laminate_mm"]:.3f} mm 돌출'),
              txt(387, 614, 'X61 체결 나사 M2 × 2.5 mm · 소켓과 하부 구조물 실측 대기', 'label')]
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="715" viewBox="0 0 1080 715">' + style + ''.join(tiles) + '</svg>\n'


def step_population_geometry(baseline, assembly, options, *, fitted_count, option_refs):
    """Compare fitted STEP models and read the option-only locations."""
    prior_laminate, prior_parts = read_step_instances(baseline)
    laminate, parts = read_step_instances(assembly)
    assert bounds(prior_laminate) == bounds(laminate)
    assert parts.keys() == prior_parts.keys() and len(parts) == fitted_count
    assert all(bounds(shape) == bounds(prior_parts[ref][1]) for ref, (_, shape) in parts.items())
    _, alternative = read_step_instances(options)
    assert alternative.keys() == option_refs
    return {'matching_fitted_locations': len(parts),
            'option_bounds_mm': {ref: bounds(shape) for ref, (_, shape) in alternative.items()}}


def main():
    if sys.argv[1:2] == ['--step-population']:
        paths = [Path(argument) for argument in sys.argv[2:5]]
        print(json.dumps(step_population_geometry(*paths, fitted_count=int(sys.argv[5]),
                                                  option_refs=set(sys.argv[6:]))))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--svg', required=True, type=Path)
    args = parser.parse_args()
    report = main_report(args.archive)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf8', newline='\n')
    args.svg.write_text(render(report), encoding='utf8', newline='\n')
    print(f'{report["component_models"]} STEP models; datasheet height exceeds limit at {report["height_over_limit_by_datasheet"]}')


if __name__ == '__main__':
    main()
