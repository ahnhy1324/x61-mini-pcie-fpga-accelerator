"""Export and package checked B1 manufacturing and assembly review data."""

import argparse
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from repair_ipcd356_via_mask import repair_with_kicad


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'hardware/pcie_interface_bench'
BOARD = PROJECT / 'pcie_interface_bench.kicad_pcb'
REVIEW = ROOT / 'review'
DEFAULT_CLI = Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')


def digest(data):
    return sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def csv_rows(path, key):
    rows = list(csv.DictReader(StringIO(path.read_text(encoding='utf-8-sig'))))
    by_key = {row[key]: row for row in rows}
    assert len(rows) == len(by_key), path
    return by_key


def csv_data(rows):
    output = StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')


def export_checks(cli, work, kicad_python):
    sch = BOARD.with_suffix('.kicad_sch')
    jobs = (
        ('erc.json', sch, ['sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations']),
        ('drc.json', BOARD, ['pcb', 'drc', '--format', 'json', '--severity-all', '--all-track-errors',
                             '--schematic-parity', '--exit-code-violations']),
        ('net.xml', sch, ['sch', 'export', 'netlist', '--format', 'kicadxml']),
        ('B1.ipc', BOARD, ['pcb', 'export', 'ipcd356']),
        ('BOM-KICAD.csv', sch, ['sch', 'export', 'bom',
                               '--fields', 'Reference,Value,Footprint,${QUANTITY},${DNP},MPN,Datasheet',
                               '--labels', 'Reference,Value,Footprint,Qty,DNP,MPN,Datasheet']),
        ('CPL-KICAD.csv', BOARD, ['pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm',
                                '--side', 'front', '--exclude-dnp']),
    )
    for filename, source, command in jobs:
        subprocess.run([str(cli), *command, '-o', str(work / filename), str(source)], check=True, cwd=ROOT)
    repair_with_kicad(cli, BOARD, work / 'B1.ipc', kicad_python)
    erc, drc = (read_json(work / name) for name in ('erc.json', 'drc.json'))
    assert len(erc['sheets']) == 5 and not any(s['violations'] for s in erc['sheets'])
    assert not any(drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    return {f'Checks/{filename}': (work / filename).read_bytes() for filename, _, _ in jobs}


def assembly_outputs(work, source_sha):
    costs = next(r for r in read_json(ROOT / 'docs/manufacturing/assembly-cost-model.json')['boards']
                 if r['board'] == 'bench')
    assert costs['sha256'] == source_sha
    smd = {r['ref'] for r in costs['smts']}
    through_hole = {r['ref'] for r in costs['through_hole']}
    fitted = smd | through_hole
    assert not (smd & through_hole)
    bom = csv_rows(work / 'BOM-KICAD.csv', 'Reference')
    positions = csv_rows(work / 'CPL-KICAD.csv', 'Ref')
    checked_bom = csv_rows(PROJECT / 'bom.csv', 'Reference')
    exclusions = {r['ref'] for r in costs['excluded_items']}
    assert fitted == positions.keys() == (bom.keys() - exclusions)
    assert (len(smd), len(through_hole), len(exclusions)) == (39, 4, 24)
    for ref in fitted:
        assert all(bom[ref][key] == checked_bom[ref][key] for key in ('Value', 'Footprint', 'MPN')), ref
        assert bom[ref]['Qty'] == '1' and not bom[ref]['DNP'], ref
        assert bom[ref]['Value'] == positions[ref]['Val'], ref
        assert bom[ref]['Footprint'].rsplit(':', 1)[-1] == positions[ref]['Package'], ref
        assert positions[ref]['Side'] == 'top', ref

    selections_path = ROOT / 'docs/manufacturing/b1-quote-parts.json'
    quote_parts = {}
    for part in read_json(selections_path)['parts']:
        for ref in part['refs']:
            assert ref in fitted and ref not in quote_parts and not bom[ref]['MPN'], ref
            assert (bom[ref]['Value'], bom[ref]['Footprint']) == (part['value'], part['footprint']), ref
            quote_parts[ref] = (part['mpn'], part['source'])
    assert quote_parts.keys() == {ref for ref in fitted if not bom[ref]['MPN']}
    purchase = []
    for ref, row in bom.items():
        if ref in fitted:
            mpn, source = quote_parts.get(ref, (row['MPN'], row['Datasheet']))
            assert mpn and source, ref
            purchase.append({**row, 'Quote MPN': mpn, 'Quote MPN Source': source,
                             'Placement': 'SMT' if ref in smd else 'Through-hole'})
    return {
        'Assembly/B1-BOM-QUOTATION.csv': csv_data(purchase),
        'Assembly/B1-CPL-SMT.csv': csv_data([row for ref, row in positions.items() if ref in smd]),
        'Assembly/B1-CPL-TH-REFERENCE.csv': csv_data([row for ref, row in positions.items() if ref in through_hole]),
        'Assembly/B1-PART-SELECTIONS.json': selections_path.read_bytes(),
    }


def build(cli, output, kicad_python=None):
    source_sha = digest(BOARD.read_bytes())
    fab = read_json(REVIEW / 'data/fabrication.json')['boards']['bench']
    assert fab['source_sha256'] == fab['snapshot_sha256'] == source_sha
    assert read_json(PROJECT / 'routing-report.json')['source_sha256'] == source_sha
    drill_check = fab['cam']['drill_geometry_comparison']
    assert drill_check['pass'] and drill_check['matched_count'] == len(fab['stats']['holes'])
    assert fab['cam']['outline_extent_agrees_with_cad_within_0_01mm']
    assert all(not fab['checks'][k] for k in ('drc_errors', 'drc_warnings', 'unconnected_items', 'schematic_parity'))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        attachments = export_checks(cli, work, kicad_python)
        attachments.update(assembly_outputs(work, source_sha))

    for item in fab['outputs']:
        path = ROOT / item['path']
        if path.parent == REVIEW / 'fabrication/bench' and path.suffix in {'.gbr', '.drl', '.gbrjob'}:
            data = path.read_bytes()
            assert digest(data) == item['sha256'], path
            attachments['CAM-REVIEW-ONLY/' + path.name] = data
    assert sum(n.endswith('.gbr') for n in attachments) == 11
    assert sum(n.endswith('.drl') for n in attachments) == 2
    schematics = next(p for p in read_json(REVIEW / 'data/schematics.json')['projects'] if p['id'] == 'bench')
    for sheet in schematics['pages']:
        assert digest((REVIEW / sheet['source']).read_bytes()) == sheet['source_sha256']
    schematic_pdf = (REVIEW / schematics['pdf']).read_bytes()
    assert digest(schematic_pdf) == schematics['pdf_sha256']
    models = next(p for p in read_json(REVIEW / 'data/models.json')['projects'] if p['id'] == 'bench')
    assert models['board_sha256'] == source_sha
    for item in models['exports']:
        path = REVIEW / item['path']
        attachments['3D/' + path.name] = path.read_bytes()
    for name in ('top', 'bottom'):
        path = REVIEW / f'assets/artwork/bench/REVIEW_ONLY_{name}-comparison.png'
        attachments['Artwork/' + path.name] = path.read_bytes()
    ground_review = ROOT / 'docs/data/b1-launch-review.json'
    if read_json(ground_review)['pcb_before_after_sha256'][-1] == source_sha:
        attachments['Checks/b1-launch-review.json'] = ground_review.read_bytes()
        attachments['Artwork/bench-launch-comparison.png'] = (
            REVIEW / 'assets/artwork/bench-launch-comparison.png').read_bytes()
    attachments.update({
        'Checks/b1-reset-cam.json': (ROOT / 'docs/data/b1-reset-cam.json').read_bytes(),
        'Checks/b1-refclk-probe.json': (ROOT / 'docs/data/b1-refclk-probe.json').read_bytes(),
        'Checks/routing-report.json': (PROJECT / 'routing-report.json').read_bytes(),
        'Checks/fabrication.json': (json.dumps(fab, indent=2) + '\n').encode('utf-8'),
        'Checks/schematics.pdf': schematic_pdf,
        'Artwork/b1-refclk-probe-locations.png': (
            REVIEW / 'assets/artwork/bench/b1-refclk-probe-locations.png').read_bytes(),
        'Fabrication-notes.md': (ROOT / 'docs/manufacturing/b1-review-package.md').read_bytes(),
        'outer-pair-tdr.md': (ROOT / 'docs/manufacturing/outer-pair-tdr.md').read_bytes(),
    })
    for source in sorted(PROJECT.rglob('*')):
        if source.suffix in {'.kicad_pcb', '.kicad_sch', '.kicad_pro', '.kicad_dru', '.kicad_sym', '.kicad_mod'} or (
                source.name in {'fp-lib-table', 'sym-lib-table'}):
            attachments['Hardware/Bench/' + source.relative_to(PROJECT).as_posix()] = source.read_bytes()
    for name in ('PCIE-164-02-F-D-TH.stp', 'c-2041262-1-d-3d.stp'):
        attachments['review/3d/vendor/' + name] = (REVIEW / '3d/vendor' / name).read_bytes()
    for name in ('README.md', '4layer.json', 'data100_125_200.json', 'data90_143_150.json'):
        attachments['Stackup/' + name] = (PROJECT / 'jlc-primary-sources' / name).read_bytes()
    assert digest(BOARD.read_bytes()) == source_sha
    manifest = {'purpose': 'B1.2 engineering review and RFQ', 'board_sha256': source_sha,
                'schematics_sha256': {Path(s['source']).name: s['source_sha256'] for s in schematics['pages']},
                'placement_coordinates': 'Native KiCad origin, mm, Y up, rotation in degrees',
                'files': {name: digest(data) for name, data in sorted(attachments.items())}}
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(attachments.items()):
            archive.writestr(name, data)
        archive.writestr('SOURCE.json', json.dumps(manifest, indent=2) + '\n')
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert all(digest(archive.read(name)) == value for name, value in manifest['files'].items())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kicad-cli', type=Path, default=DEFAULT_CLI)
    parser.add_argument('--kicad-python', type=Path, help='Python interpreter with pcbnew')
    args = parser.parse_args()
    build(args.kicad_cli.resolve(), args.output.resolve(), args.kicad_python)
