"""Verify and publish the A3 three-bead assembly comparison."""

import argparse
from collections import Counter
import csv
from io import StringIO
import json
from pathlib import Path
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

from stage_a3_60ohm_comparison import BASE_ARCHIVE, COMPARISON, ORIGINAL, PARTS, ROOT, STRAPS, STRAP_FIELDS, TDK
from check_card_core_monitor_connectivity import read_netlist

import sys
sys.path.insert(0, str(ROOT/'build/fabrication-deps'))
from gerbonara import GerberFile, ExcellonFile
from gerbonara.graphic_objects import Region


RFQ = ROOT/'review/a3-tps3898-cam-assembly-rfq.zip'
KIT = 'A3-FB3-FB5-60R-REVIEW-ONLY.zip'
REVIEW_EVIDENCE = {
    'A3-AUX-In5-comparison.png': 'review/a3-direct-monitor/a3-aux-in5-comparison.png',
    'A3-AUX-In5-verification.json': 'docs/data/a3-aux-in5-review.json',
    'A3-IO-In5-comparison.png': 'review/a3-direct-monitor/a3-io-in5-comparison.png',
    'A3-IO-In5-verification.json': 'docs/data/a3-io-in5-review.json',
    'A3-SERDES-In2-comparison.png': 'review/a3-direct-monitor/a3-serdes-in2-comparison.png',
    'A3-SERDES-In2-verification.json': 'docs/data/a3-serdes-in2-review.json',
    'A3-U32-input-loop.json': 'docs/data/a3-u32-input-loop.json',
    'A3-first-article-fit.json': 'docs/data/a3-first-article-fit.json',
    'A3-first-article-fit.svg': 'review/assets/manufacturing/a3-first-article-fit.svg',
    'a3-u32-return-comparison.png': 'review/a3-direct-monitor/a3-u32-return-comparison.png',
}


def parse_csv(data, key):
    reader = csv.DictReader(StringIO(data.decode('utf-8-sig')))
    rows = {row[key]: row for row in reader}
    return reader.fieldnames, rows


def encode_csv(headers, rows):
    target = StringIO(newline='')
    writer = csv.DictWriter(target, fieldnames=headers, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows.values())
    return target.getvalue().encode('utf-8-sig')


def primitives(file):
    return [repr(obj) if not isinstance(obj, Region) else repr(
        (obj.outline, obj.arc_centers, obj.polarity_dark)) for obj in file.objects]


def compare_fab(work, cam, baseline):
    lab = work/'before-cam'
    lab.mkdir(exist_ok=True)
    counts = {}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        for path in sorted(cam.iterdir()):
            if path.suffix not in ('.gbr', '.drl'):
                continue
            name = 'CAM/REVIEW_ONLY_' + path.name
            before = lab/path.name
            before.write_bytes(baseline.read(name))
            parser = GerberFile if path.suffix == '.gbr' else ExcellonFile
            new, old = (parser.open(f) for f in (path, before))
            if path.suffix == '.gbr':
                assert new.file_attrs['.FileFunction'] == old.file_attrs['.FileFunction']
                assert new.file_attrs.get('.FilePolarity') == old.file_attrs.get('.FilePolarity')
            # Drawing order matters for polarity and shape overlaps.
            assert primitives(new) == primitives(old), path
            counts[path.name] = len(new.objects)
    assert len(counts) == 17
    assert sum(n for name, n in counts.items() if name.endswith('.drl')) == 656
    ipc = (cam/'A3-60R.ipc').read_bytes()
    assert ipc.splitlines() == baseline.read('CAM/A3-TPS3898.ipc').splitlines()
    return counts, sum(line[:3] in (b'307', b'317', b'327', b'367') for line in ipc.splitlines())


def package(work, review):
    review.mkdir(exist_ok=True, parents=True)
    snap = work/'Evidence'
    work_net = work/'net.xml'
    erc = json.loads((snap/'erc.json').read_bytes())
    drc = json.loads((snap/'drc.json').read_bytes())
    assert len(erc['sheets']) == 17 and not any(s['violations'] for s in erc['sheets'])
    assert all(not drc[key] for key in ('violations','unconnected_items','schematic_parity'))
    step = json.loads((work/'step-check.json').read_bytes())
    assert step['models'] == 273 and set(step['beads']) == PARTS
    assert all(row['downward_projection_from_laminate_mm'] == 1.035 for row in step['beads'].values())
    path = review/KIT
    with ZipFile(RFQ) as reference, ZipFile(BASE_ARCHIVE) as archive:
        cam = work/'cam'
        geometries, ipc_records = compare_fab(work, cam, reference)
        (work/'base.xml').write_bytes(archive.read('Evidence/net.xml'))
        nets, parts = read_netlist(work_net)
        old_nets, old_parts = read_netlist(work/'base.xml')
        assert nets == old_nets and parts.keys() == old_parts.keys()
        assert {ref for ref in parts if parts[ref] != old_parts[ref]} == PARTS | set(STRAPS)
        for ref in PARTS:
            assert parts[ref][0] == parts[ref][2] == COMPARISON
            assert old_parts[ref][2] == ORIGINAL
        headers, bom = parse_csv(reference.read('Assembly/A3-BOM-QUOTATION.csv'), 'Reference')
        places, prior = parse_csv(reference.read('Assembly/A3-CPL-QUOTATION.csv'), 'Ref')
        _, native = parse_csv((work/'position.csv').read_bytes(), 'Ref')
        assert set(native)-{'J1','J2'} == prior.keys() == bom.keys()
        assert len(prior) == 273
        for ref, previous in prior.items():
            current = native[ref]
            assert previous['Package'] == current['Package'] and previous['Side'] == current['Side']
            assert all(abs(float(previous[key])-float(current[key])) < 1e-7 for key in ('PosX','PosY','Rot'))
            if ref in PARTS:
                bom[ref].update({'Value': COMPARISON, 'MPN': COMPARISON, 'Quote MPN': COMPARISON, 'Quote MPN Source': TDK})
                assert current['Val'] == COMPARISON
            elif ref in STRAPS:
                assert current['Val'] == STRAP_FIELDS['Value'] and parts[ref][2] == STRAP_FIELDS['MPN']
                bom[ref].update(Value=STRAP_FIELDS['Value'], Manufacturer=STRAP_FIELDS['Manufacturer'],
                                MPN=STRAP_FIELDS['MPN'], **{'Quote MPN': STRAP_FIELDS['MPN'],
                                                          'Quote MPN Source': STRAP_FIELDS['Datasheet']})
            else:
                assert current['Val'] == previous['Val']
        via_list = reference.read('CAM/A3-via-in-pad.csv')
        assert len(list(csv.DictReader(StringIO(via_list.decode('utf-8-sig'))))) == 168
        results = {'erc': 0, 'drc': 0, 'schematic_parity': 0, 'unconnected': 0, 'schematic_sheets': 17,
                   'nets_matched': len(nets), 'placements_matched': len(prior),
                   'replacements': {ref: COMPARISON for ref in sorted(PARTS)},
                   'configuration_straps': dict.fromkeys(STRAPS, STRAP_FIELDS['MPN']),
                   'gerber_files_with_matching_geometry_and_x2': 15, 'drill_and_slot_count': 656,
                   'ipc_d356_records_matched': ipc_records, 'type_vii_count': 168,
                   'cam_primitive_count': geometries, 'step_review': step}
        with ZipFile(path, 'w', ZIP_DEFLATED, compresslevel=6) as out:
            for folder in ('Hardware/Card','review/3d/vendor'):
                for item in sorted((work/folder).rglob('*')):
                    if item.is_file() and item.suffix not in ('.kicad_prl','.lck') and '-backups' not in item.as_posix():
                        out.write(item,item.relative_to(work).as_posix())
            for item in sorted(cam.iterdir()):
                out.write(item,'CAM/'+item.name)
            out.writestr('CAM/A3-via-in-pad.csv',via_list)
            for file in ('A3-60R-schematic.pdf','A3-60R-assembly.step','A3-60R-bottom.png','A3-60R-sheet5.png','net.xml'):
                out.write(work/file,'Review/'+file)
            out.write(ROOT/'docs/manufacturing/a3-60ohm-comparison.md','START-HERE.md')
            out.write(ROOT/'docs/data/a3-pdn-staggered.json','Evidence/PDN-staggered.json')
            out.write(ROOT/'docs/data/a3-c25-load-margins.json','Evidence/C25-load-margins.json')
            for name, source in REVIEW_EVIDENCE.items():
                out.write(ROOT/source, 'Evidence/'+name)
            for file in ('erc.json','drc.json'):
                out.write(snap/file,'Evidence/'+file)
            out.writestr('Evidence/verification.json',json.dumps(results,indent=2)+'\n')
            out.writestr('Assembly/A3-60R-BOM.csv',encode_csv(headers,bom))
            out.writestr('Assembly/A3-60R-CPL.csv',encode_csv(places,{key:native[key] for key in prior}))
    with ZipFile(path) as archive:
        assert archive.testzip() is None
    (review/'a3-60r-fab-check.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(f'{len(nets)} nets, {len(prior)} placements, 15 Gerbers and 656 drill features compared.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--review',type=Path,required=True)
    args=parser.parse_args()
    package(args.work,args.review)
