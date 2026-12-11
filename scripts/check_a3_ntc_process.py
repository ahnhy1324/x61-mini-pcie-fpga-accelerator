"""Recover the NTC card's Type VII locations from native lands and matched CAM drills."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import warnings
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import drill_geometry, positive_copper, xy
from check_a3_bare_board_test import bare_board_test, read_gerber
from check_a3_stencil import ExcellonFile, Flash, MM, flash_objects, physical_openings, suppress_dnp
from shapely.strtree import STRtree


def via_bores_in_lands(board):
    vias = {xy(via.GetPosition()): via for via in board.GetTracks() if isinstance(via, pcb.PCB_VIA)}
    overlaps = {}
    for layer in (pcb.F_Cu, pcb.B_Cu):
        lands = [(pad, positive_copper(pad, layer)) for pad in board.GetPads()
                 if pad.IsOnLayer(layer) and pad.GetAttribute() == pcb.PAD_ATTRIB_SMD]
        index = STRtree([geometry for _, geometry in lands])
        for center, via in vias.items():
            bore = drill_geometry(via)
            for i in index.query(bore, 'intersects'):
                pad, copper = lands[i]
                if bore.intersection(copper).area <= 1e-7:
                    continue
                ref = pad.GetParentFootprint().GetReference()
                overlaps.setdefault(center, set()).add(f'{board.GetLayerName(layer)} {ref}.{pad.GetNumber()}')
    return vias, overlaps


def fill_rows(board, report):
    vias, overlaps = via_bores_in_lands(board)
    comparison = report['cam']['drill_geometry_comparison']
    assert comparison['pass']
    imported = {tuple(row['native']['center_mm']): row['imported'] for row in comparison['matches']}
    for center, lands in sorted(overlaps.items()):
        via = vias[center]
        feature = imported[center]
        diameter = pcb.ToMM(via.GetDrillValue())
        assert feature['plated'] and abs(feature['diameter_mm'] - diameter) < 1e-6, center
        cam_x, cam_y = feature['center_mm']
        yield {'CAD X mm': center[0], 'CAD Y mm': center[1], 'CAM X mm': cam_x, 'CAM Y mm': -cam_y,
               'CAD hole mm': diameter, 'Cu OD mm': pcb.ToMM(via.GetWidth(pcb.F_Cu)),
               'SMT lands': ' / '.join(sorted(lands)), 'operation': 'IPC-4761 Type VII'}


def assembly_rows(board, review, reference):
    # Keep fitted parts and purchase selections from the SPI first article wherever its BOM still applies.
    def read_rows(data, key):
        return {row[key]: row for row in csv.DictReader(StringIO(data.decode('utf-8-sig')))}

    with ZipFile(reference) as archive:
        previous = read_rows(archive.read('Assembly/A3-BOM-QUOTATION.csv'), 'Reference')
    schematic = read_rows(review.read('Checks/bom.csv'), 'Reference')
    positions = read_rows(review.read('Checks/cpl-review.csv'), 'Ref')
    new = {'TH1', 'U45', 'C170', 'C171', *(f'R{n}' for n in range(172, 180))}
    expected = (set(previous) - {'U42'}) | new
    assert positions.keys() - {'J1', 'J2'} == expected
    bom = []
    for ref in sorted(expected):
        row = schematic[ref]
        pos = positions[ref]
        assert not row['DNP'] and row['Value'] == pos['Val'] and row['Footprint'].endswith(':' + pos['Package'])
        prior = previous.get(ref)
        inherited = prior and all(prior[field] == row[field] for field in ('Value', 'Footprint', 'MPN'))
        mpn = prior['Quote MPN'] if inherited else row['MPN']
        assert mpn, ref
        bom.append({**row, 'Quote MPN': mpn,
                    'Quote MPN Source': prior['Quote MPN Source'] if inherited else 'NTC schematic MPN'})
    assert len(bom) == 286
    assert all(board.FindFootprintByReference(ref) is not None for ref in expected)
    return bom, [positions[ref] for ref in sorted(expected)]


def csv_text(rows):
    output = StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')


def stencil_geometry(cam, rows, positions):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='.*G90 header statement found after end of header.*',
                                category=SyntaxWarning)
        drill_file = ExcellonFile.from_string(cam['CAM/x61_accel-PTH.drl'].decode('ascii'))
    drills = [obj.converted(MM) for obj in drill_file.objects]
    filled = {(row['CAM X mm'], row['CAM Y mm']) for row in rows}
    reports, output = {}, {}
    for face, side in (('F', 'top'), ('B', 'bottom')):
        paste = suppress_dnp(cam[f'CAM/x61_accel-{face}_Paste.gbr'])
        openings = flash_objects(paste)
        assert {ref for _, ref, _, _, _ in openings} == {row['Ref'] for row in positions if row['Side'] == side}
        report, cavities = physical_openings(openings, cam[f'CAM/x61_accel-{face}_Mask.gbr'], drills, filled)
        assert not report['unfilled_bore_within_paste_and_mask'], report
        report['apertures_under_0p66_at_80um'] = [
            {'ref': ref, 'center_CAM_mm': [round(x, 6), round(y, 6)], 'area_ratio': round(area/(perimeter*.08), 6)}
            for ref, x, y, area, perimeter in cavities if area/(perimeter*.08) < .66]
        reports[side] = report
        output[f'A3-NTC-{face}_Paste.gbr'] = paste
    return reports, output


def process_review(board, report, review, reference, ipc, output):
    rows = list(fill_rows(board, report))
    bom, positions = assembly_rows(board, review, reference)
    cam = {'CAM/' + name.rsplit('/', 1)[1].removeprefix('REVIEW_ONLY_'): review.read(name)
           for name in review.namelist() if name.startswith('CAM-Review/') and name.endswith(('.gbr', '.drl'))}
    cam.update({'CAM/A3-60R.ipc': ipc, 'CAM/A3-via-in-pad.csv': csv_text(rows), 'Checks/net.xml': review.read('Checks/net.xml')})
    gerber_centers = {face: {(round(flash.x, 6), round(flash.y, 6)) for item in read_gerber(cam, face + '_Cu')
                             if isinstance(item, Flash) and item.polarity_dark
                             and dict(item.aperture.attrs or ()).get('.AperFunction') == ('ViaPad',)
                             for flash in (item.converted(MM),)}
                      for face in ('F', 'B')}
    for row in rows:
        position = (row['CAD X mm'], -row['CAD Y mm'])
        assert all(position in centers for centers in gerber_centers.values()), row
    physical = bare_board_test(cam)
    connectivity = json.loads(physical['Checks/A3-bare-board-test.json'])
    assert (connectivity['logical_ipc_net_groups'], connectivity['physical_test_net_groups']) == (429, 422)
    stencil, paste = stencil_geometry(cam, rows, positions)
    for name, data in physical.items():
        target = Path(name).name.replace('A3-60R', 'A3-NTC').replace('A3-bare-', 'A3-NTC-bare-')
        (output / target).write_bytes(data)
    assembly = {'A3-NTC-via-in-pad.csv': cam['CAM/A3-via-in-pad.csv'], 'A3-NTC-BOM-QUOTATION.csv': csv_text(bom),
                'A3-NTC-CPL-QUOTATION.csv': csv_text(positions)}
    for filename, data in (assembly | paste).items():
        (output / filename).write_bytes(data)
    summary = {'type_vii_sites': len(rows), 'SMT_placements': len(positions), 'logical_groups': 429,
               'physical_groups': 422, 'IPC_records': connectivity['ipc_test_records_retained'], 'stencil_geometry': stencil}
    (output / 'A3-NTC-process-review.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('cam_report', type=Path)
    parser.add_argument('review', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('ipc', type=Path, help='KiCad export after repair_ipcd356_via_mask.py')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.board))
    report = json.loads(args.cam_report.read_bytes())['boards']['card']
    source = args.board.read_bytes()
    if sha256(source).hexdigest() != report['source_sha256']:
        raise ValueError('The current PCB differs from the CAM audit input')
    with ZipFile(args.review) as review:
        if review.read('Hardware/Card/x61_accel.kicad_pcb') != source:
            raise ValueError('The PCB in the review ZIP differs from the CAM audit input')
        args.output.mkdir(parents=True, exist_ok=True)
        summary = process_review(board, report, review, args.reference, args.ipc.read_bytes(), args.output)
    print({key: value for key, value in summary.items() if key != 'stencil_geometry'})


if __name__ == '__main__':
    main()
