"""Package verified B1.3 CEM trial outputs and separate SMT and THT placement."""

import argparse
import csv
from io import StringIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_b1_review_package import csv_data
from check_b1_cem_monitor import BASE_ARCHIVE, MPNS, OUTPUT, ROOT


REVIEW = ROOT / 'review/b1-cem-monitor'
HW_SUFFIXES = {'.kicad_pcb', '.kicad_sch', '.kicad_pro', '.kicad_dru', '.kicad_sym', '.kicad_mod'}


def rows(data, key):
    return {row[key]: row for row in csv.DictReader(StringIO(data.decode('utf-8-sig')))}


def assembly(work, baseline):
    before = rows(baseline.read('Assembly/B1-BOM-QUOTATION.csv'), 'Reference')
    old_top = rows(baseline.read('Assembly/B1-CPL-SMT.csv'), 'Ref')
    old_tht = rows(baseline.read('Assembly/B1-CPL-TH-REFERENCE.csv'), 'Ref')
    positions = rows((work / 'CPL-native.csv').read_bytes(), 'Ref')
    bom = rows((work / 'BOM-native.csv').read_bytes(), 'Reference')
    added = MPNS.keys() - {'U4'}
    assert positions.keys() == before.keys() | added
    assert len(positions) == 50
    for ref, old in (old_top | old_tht).items():
        assert all(positions[ref][field] == value for field, value in old.items() if field != 'Val')
    for ref in positions:
        row = bom[ref]
        assert row['Value'] == positions[ref]['Val'] and row['Qty'] == '1' and not row['DNP']
        assert row['Footprint'].endswith(':' + positions[ref]['Package'])
        if ref in MPNS:
            assert row['MPN'] == MPNS[ref]
            row.update({'Quote MPN': row['MPN'], 'Quote MPN Source': row['Datasheet'], 'Placement': 'SMT'})
        else:
            assert all(row[field] == before[ref][field] for field in row)
            row.update(before[ref])
    return {
        'Assembly/B1.3-BOM.csv': csv_data([bom[ref] for ref in positions]),
        'Assembly/B1.3-CPL-SMT.csv': csv_data([row for ref, row in positions.items() if ref not in old_tht]),
        'Assembly/B1.3-CPL-TH-REFERENCE.csv': csv_data([positions[ref] for ref in old_tht]),
    }


def package(work, output):
    proof = json.loads(OUTPUT.read_bytes())
    assert all(proof[key] == 0 for key in ('ERC', 'DRC', 'unconnected', 'schematic_parity'))
    files = {}
    with ZipFile(BASE_ARCHIVE) as baseline:
        files.update(assembly(work, baseline))
        for name in baseline.namelist():
            if name.startswith('Stackup/'):
                files[name] = baseline.read(name)
    root = work / 'Hardware/Bench'
    for path in root.rglob('*'):
        if path.suffix in HW_SUFFIXES or path.name in ('fp-lib-table', 'sym-lib-table'):
            files[path.relative_to(work).as_posix()] = path.read_bytes()
    for name in ('PCIE-164-02-F-D-TH.stp', 'c-2041262-1-d-3d.stp'):
        path = work / 'review/3d/vendor' / name
        files[path.relative_to(work).as_posix()] = path.read_bytes()
    for path in (work / 'CAM').iterdir():
        files[path.relative_to(work).as_posix()] = path.read_bytes()
    for name in ('net.xml', 'drc.json', 'erc.json'):
        files['Checks/' + name] = (work / name).read_bytes()
    for name in ('B1.3-assembly.step', 'B1.3-schematic.pdf', 'B1.3-top.png', 'B1.3-bottom.png'):
        files['Review/' + name] = (work / name).read_bytes()
    files['Review/B1.3-CEM-GERBER.png'] = (REVIEW / 'B1.3-CEM-GERBER.png').read_bytes()
    files['Checks/B1.3-verification.json'] = OUTPUT.read_bytes()
    files['START-HERE.md'] = (ROOT / 'docs/manufacturing/b1-cem-monitor.md').read_bytes()
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--output', type=Path, default=REVIEW / 'B1.3-CEM-ENGINEERING.zip')
    args = parser.parse_args()
    package(args.work, args.output)
