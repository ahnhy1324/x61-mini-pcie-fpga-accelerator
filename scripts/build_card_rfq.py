from pathlib import Path
from collections import Counter
from io import StringIO
from zipfile import ZIP_DEFLATED, ZipFile
from render_a3_bevel import render as render_contact_edge
from repair_ipcd356_via_mask import repair_with_kicad
import argparse
import csv
import hashlib
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
KICAD_CLI = r'C:\Program Files\KiCad\9.0\bin\kicad-cli.exe'

def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf8'))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def csv_bytes(columns, rows):
    output = StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf8')

def checked_file(path, sha256):
    data = (ROOT / path).read_bytes()
    if digest(data) != sha256:
        raise ValueError(f'Source mismatch: {path}')
    return data

def make_reference_archive(output, cli, kicad_python):
    card = read('review/data/fabrication.json')['boards']['card']
    stack = read('docs/data/card-fabrication-requirements.json')
    via = read('docs/data/card-manual-review/via-process-inventory.json')
    source = card['source']
    board_sha = card['source_sha256']
    checked_file(source, board_sha)
    if (stack['stack_source_sha256'] != board_sha or via['source_sha256'] != board_sha
            or not card['cam']['copper_layer_coverage']['pass']
            or not card['cam']['drill_geometry_comparison']['pass']
            or not card['checks']['schematic_parity_performed']):
        raise ValueError('PCB, stack, via inventory and CAM must agree for the RFQ')
    keys = ('drc_errors', 'drc_warnings', 'unconnected_items', 'schematic_parity')
    if any(card['checks'][key] != 0 for key in keys):
        raise ValueError('The RFQ expects a DRC- and parity-clean card')
    copper_count = len(card['stats']['copper_layers'])
    artwork = {}
    for entry in card['outputs']:
        path = Path(entry['path'])
        if path.parent.as_posix() != 'review/fabrication/card' or path.suffix not in ('.gbr', '.drl', '.gbrjob'):
            continue
        artwork[f'CAM/{path.name.removeprefix("REVIEW_ONLY_")}'] = checked_file(path, entry['sha256'])
    if Counter(Path(name).suffix for name in artwork) != {'.gbr': copper_count + 7, '.drl': 2, '.gbrjob': 1}:
        raise ValueError('Expected copper, mask, legend, paste, outline and paired drill files')
    # The Gerber job references the actual artwork basenames. Keep those names
    # synchronized when giving the quote archive shorter filenames.
    job = next(k for k in artwork if k.endswith('.gbrjob'))
    job_data = json.loads(artwork[job])
    for layer in job_data['FilesAttributes']:
        layer['Path'] = layer['Path'].removeprefix('REVIEW_ONLY_')
        if f"CAM/{layer['Path']}" not in artwork:
            raise ValueError(f"Unexpected Gerber job layer {layer['Path']}")
    artwork[job] = (json.dumps(job_data, indent=2) + '\n').encode('utf8')

    vias = {}
    for land in via['smd_land_overlaps']:
        x, y = land['xy_mm']
        record = vias.setdefault(land['via_uuid'], {
            'uuid': land['via_uuid'], 'cam_x_mm': x, 'cam_y_mm': -y,
            'kicad_x_mm': x, 'kicad_y_mm': y, 'cad_hole_mm': land['drill_mm'],
            'via_pad_mm': land['pad_mm'], 'affected_lands': [],
        })
        record['affected_lands'].append(f"{land['layer']} {land['ref']}.{land['pin']}")
    if len(vias) != via['counts']['unique_vias']:
        raise ValueError('Missing via-in-pad entries')
    for record in vias.values():
        record['affected_lands'] = ' / '.join(sorted(record['affected_lands']))
    records = sorted(vias.values(), key=lambda row: (row['cam_x_mm'], row['cam_y_mm']))
    drawing = Path(stack['drawing_path'])
    attachments = artwork | {
        'A3-CAM-RFQ.md': (ROOT/'docs/manufacturing/a3-cam-rfq.md').read_bytes(),
        'A3-stackup-and-edge.svg': checked_file(drawing, stack['drawing_sha256']),
        'A3-stackup.csv': csv_bytes(['name', 'material', 'thickness_mm', 'Dk'], stack['layer_rows']),
        'A3-via-in-pad.csv': csv_bytes(list(records[0]), records),
    }
    with tempfile.TemporaryDirectory() as temp:
        netlist = Path(temp) / 'A3.ipc'
        subprocess.run([cli, 'pcb', 'export', 'ipcd356', '--output', str(netlist), str(ROOT / source)], check=True)
        repair_with_kicad(cli, ROOT / source, netlist, kicad_python)
        code = netlist.read_bytes()
        if not code.strip().endswith(b'999') or not code.startswith(b'P  CODE '):
            raise ValueError('Incomplete IPC-D-356 output')
        checked_file(source, board_sha)
        attachments['CAM/A3.ipc'] = code
    receipt = {
        'revision': 'A3', 'purpose': 'CAM_REVIEW_AND_QUOTE_PENDING_FABRICATION_RELEASE',
        'source': source, 'source_sha256': board_sha,
        'records': {'copper_layers': copper_count, 'matched_drills_and_slots': card['cam']['drill_geometry_comparison']['matched_count'],
                    'via_in_pad_positions': len(vias)},
        'sha256': {name: digest(data) for name, data in sorted(attachments.items())},
    }
    attachments['SOURCE.json'] = (json.dumps(receipt, indent=2) + '\n').encode('utf8')
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(attachments.items()):
            archive.writestr(name, data)


def make_routed_archive(output):
    review = read('docs/data/a3-routed-review.json')
    stack = read('docs/data/a3-routed-fabrication-stack.json')
    source = stack['stack_source']
    board_sha = stack['stack_source_sha256']
    checked_file(source, board_sha)
    edge_path = 'docs/data/a3-routed-fabrication-edge.json'
    edge = checked_file(edge_path, stack['edge_audit_sha256'])
    assert board_sha == review['board_sha256'] == json.loads(edge)['source_PCB_sha256']
    trial_path = 'docs/data/a3-drill-compensation-trials.json'
    trials = (ROOT / trial_path).read_bytes()
    assert json.loads(trials)['source_PCB_sha256'] == board_sha
    for check in ('erc', 'drc', 'parity', 'unconnected'):
        assert review['verification'][check] == 0, check

    review_zip = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'
    hashes = review['CAM']['gerber_drill_sha256']
    ipc_hash = review['output_sha256']['A3.ipc']
    via_hash = review['output_sha256']['A3-via-in-pad.csv']
    with ZipFile(review_zip) as archive:
        if archive.testzip() is not None:
            raise ValueError('Damaged routed A3 review ZIP')
        cam = {name: archive.read('CAM-REVIEW-ONLY/' + name) for name in hashes}
        for name, data in cam.items():
            if digest(data) != hashes[name]:
                raise ValueError(f'CAM checksum mismatch for {name}')
        job_path = next(name for name in archive.namelist() if name.endswith('.gbrjob'))
        job = archive.read(job_path)
        via = archive.read('Evidence/A3-via-in-pad.csv')
        ipc = archive.read('CAM-REVIEW-ONLY/A3.ipc')
    assert Counter(Path(name).suffix for name in cam) == {'.gbr': 15, '.drl': 2}
    assert digest(via) == via_hash and digest(ipc) == ipc_hash and ipc.rstrip().endswith(b'999')
    envelope_path = ROOT / 'docs/data/a3-drill-envelope.json'
    envelope_bytes = envelope_path.read_bytes()
    envelope = json.loads(envelope_bytes)
    coordinates = checked_file('docs/data/a3-drill-envelope.csv', envelope['csv_sha256'])
    process_map = checked_file('review/assets/manufacturing/a3-drill-envelope.svg', envelope['diagram_sha256'])
    assert envelope['source_PCB_sha256'] == board_sha
    assert envelope['source_CAM_sha256'] == {name: sha for name, sha in hashes.items()
                                             if name.endswith(('_Cu.gbr', '.drl'))}
    job_data = json.loads(job)
    assert job_data['GeneralSpecs']['BoardThickness'] == stack['metal_to_metal_mm']
    assert job_data['GeneralSpecs']['LayerNumber'] == len(stack['copper_order']) == 8
    assert all(layer['Path'] in cam for layer in job_data['FilesAttributes'])
    cam[Path(job_path).name] = job
    drawing = checked_file(stack['drawing_path'], stack['drawing_sha256'])
    contact_edge = (ROOT / 'review/assets/manufacturing/a3-contact-bevel.svg').read_bytes()
    assert contact_edge == render_contact_edge(json.loads(edge)).encode('utf-8')
    attachments = cam | {
        'A3.ipc': ipc,
        'A3-via-in-pad.csv': via,
        'A3-stackup.csv': csv_bytes(['name', 'material', 'thickness_mm', 'Dk'], stack['layer_rows']),
        'A3-contact-edge-audit.json': edge,
        'A3-drill-compensation-trials.json': trials,
        'A3-drill-envelope.json': envelope_bytes,
        'A3-drill-envelope.csv': coordinates,
        'A3-drill-envelope.svg': process_map,
        'A3-stackup-and-edge.svg': drawing,
        'A3-contact-bevel.svg': contact_edge,
        'a3-routed-cam-rfq.md': (ROOT / 'docs/manufacturing/a3-routed-cam-rfq.md').read_bytes(),
    }
    receipt = {
        'purpose': 'CAM review and quote, manufacturing approval pending',
        'source': source, 'pcb_sha256': board_sha,
        'files': {name: digest(data) for name, data in sorted(attachments.items())},
    }
    attachments['SOURCE.json'] = (json.dumps(receipt, indent=2) + '\n').encode('utf-8')
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED, compresslevel=8) as archive:
        for name, data in sorted(attachments.items()):
            archive.writestr(name, data)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(attachments)


def make_assembly_archive(output):
    findings = read('docs/data/a3-review-findings.json')
    assembly = findings['p1']['assembly']
    checked_file(findings['source'], assembly['source_pcb_sha256'])
    attachments = {
        'A3-BOM.csv': checked_file('hardware/x61_accel/bom-a2.csv', assembly['bom_sha256']),
        'A3-CPL.csv': checked_file(assembly['cpl'], assembly['cpl_sha256']),
    }
    receipt = {
        'purpose': 'ENGINEERING_ASSEMBLY_REVIEW',
        'source_sha256': assembly['source_pcb_sha256'],
        'smt_placements': assembly['smt'],
        'coordinates': assembly['coordinate_system'],
        'sha256': {name: digest(data) for name, data in attachments.items()},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in attachments.items():
            archive.writestr(name, data)
        archive.writestr('SOURCE.json', json.dumps(receipt, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Package audited A3 outputs for fabrication pricing and CAM review.')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference-board', action='store_true', help='Package the older reference board instead.')
    parser.add_argument('--assembly-output', type=Path, help='Also package the reference board BOM and CPL.')
    parser.add_argument('--kicad-cli', default=KICAD_CLI)
    parser.add_argument('--kicad-python', type=Path, help='Python interpreter with pcbnew')
    args = parser.parse_args()
    if args.assembly_output and not args.reference_board:
        parser.error('--assembly-output requires --reference-board. The routed review ZIP contains the current BOM and CPL.')
    if args.reference_board:
        make_reference_archive(args.output, args.kicad_cli, args.kicad_python)
        if args.assembly_output:
            make_assembly_archive(args.assembly_output)
    else:
        make_routed_archive(args.output)
