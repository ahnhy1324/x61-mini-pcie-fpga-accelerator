"""Package the B1.4 default population, with the hand-fit option listed separately."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_b1_review_package import csv_data
from check_b1_mini_monitor import MPNS, OUTPUT, PREVIOUS, REVIEW, ROOT
from package_b1_cem_monitor import HW_SUFFIXES, rows


def assembly(work, old):
    previous = rows(old.read('Assembly/B1.3-BOM.csv'), 'Reference')
    previous_smt = rows(old.read('Assembly/B1.3-CPL-SMT.csv'), 'Ref')
    previous_tht = rows(old.read('Assembly/B1.3-CPL-TH-REFERENCE.csv'), 'Ref')
    bom = rows((work/'BOM-native.csv').read_bytes(), 'Reference')
    placement = rows((work/'CPL-native.csv').read_bytes(), 'Ref')
    assert placement.keys() == previous.keys() | (MPNS.keys() - {'U3', 'R32'})
    assert len(placement) == 58
    for ref, row in (previous_smt | previous_tht).items():
        assert all(placement[ref][field] == value for field, value in row.items() if field != 'Val')
    for ref, loc in placement.items():
        component = bom[ref]
        assert component['Value'] == loc['Val'] and component['Qty'] == '1' and not component['DNP']
        assert component['Footprint'].endswith(':' + loc['Package'])
        if ref in MPNS:
            assert component['MPN'] == MPNS[ref]
            component.update({'Quote MPN': component['MPN'], 'Quote MPN Source': component['Datasheet'],
                              'Placement': 'SMT'})
        else:
            assert all(component[field] == previous[ref][field] for field in component)
            component.update(previous[ref])
    option = bom['R32']
    assert option['DNP'] and option['MPN'] == MPNS['R32']
    option = {**option, 'Action': 'Remove R30, then fit R32 by hand for a DUT without 1.5 V'}
    return {
        'Assembly/B1.4-BOM.csv': csv_data([bom[ref] for ref in placement]),
        'Assembly/B1.4-CPL-SMT.csv': csv_data([row for ref, row in placement.items()
                                            if ref not in previous_tht]),
        'Assembly/B1.4-CPL-TH-REFERENCE.csv': csv_data([placement[ref] for ref in previous_tht]),
        'Assembly/B1.4-R32-HAND-OPTION.csv': csv_data([option]),
    }


def package(work, output):
    with ZipFile(PREVIOUS) as prior:
        files = assembly(work, prior)
        files.update({name: prior.read(name) for name in prior.namelist()
                      if name.startswith(('Stackup/', 'review/3d/vendor/'))})
    for path in (work / 'Hardware/Bench').rglob('*'):
        if path.suffix in HW_SUFFIXES or path.name in ('fp-lib-table', 'sym-lib-table'):
            files[path.relative_to(work).as_posix()] = path.read_bytes()
    for path in (work/'CAM').iterdir():
        files[path.relative_to(work).as_posix()] = path.read_bytes()
    for name in ('net.xml', 'drc.json', 'erc.json'):
        files['Checks/'+name] = (work/name).read_bytes()
    for name in ('B1.4-assembly.step', 'B1.4-schematic.pdf', 'B1.4-top.png', 'B1.4-bottom.png'):
        files['Review/'+name] = (work/name).read_bytes()
    files['Review/B1.4-MINI-GERBER.png'] = (REVIEW/'B1.4-MINI-GERBER.png').read_bytes()
    files['Checks/B1.4-verification.json'] = OUTPUT.read_bytes()
    files['Checks/B1.4-mechanical.json'] = (ROOT/'docs/data/b1-mini-mechanical.json').read_bytes()
    files['START-HERE.md'] = (ROOT/'docs/manufacturing/b1-mini-monitor.md').read_bytes()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--output', type=Path, default=REVIEW/'B1.4-MINI-CEM-ENGINEERING.zip')
    args = parser.parse_args()
    package(args.work, args.output)
