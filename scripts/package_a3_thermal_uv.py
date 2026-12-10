"""Validate and package an alternate U46 thermal-supply assembly."""
import argparse
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_a3_first_article_rfq import manufacturing_commands
from build_b1_review_package import csv_data
from check_card_core_monitor_connectivity import read_netlist
from stage_a3_thermal_uv import BASE, PARTS, ROOT, margins

ASSETS = ROOT/'review/a3-direct-monitor'
RESULT = ROOT/'docs/data/a3-u46-precise-uv.json'
GUIDE = ROOT/'docs/manufacturing/a3-u46-precise-uv.md'


def rows(data,key):
    return {row[key]:row for row in csv.DictReader(StringIO(data.decode('utf-8-sig')))}


def verify(work, prior):
    erc, drc = (json.loads((work/n).read_bytes()) for n in ('erc.json','drc.json'))
    assert len(erc['sheets']) == 17 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[k] for k in ('violations','unconnected_items','schematic_parity'))
    old_nets, old_parts = read_netlist(BytesIO(prior.read('Evidence/final.xml')))
    nets, parts = read_netlist(work/'net.xml')
    assert nets == old_nets and len(nets) == 428
    assert old_parts.keys() == parts.keys()
    assert {ref for ref in parts if parts[ref] != old_parts[ref]} == PARTS.keys()
    assert parts['U42'][0] == 'TMP303CDRLR'
    for ref, (_, value, mpn, _) in PARTS.items():
        assert parts[ref] == (value+' 0.1%',old_parts[ref][1],mpn)
    original = rows(prior.read('Evidence/window-purchase-bom.csv'),'Reference')
    bom = rows((work/'bom-native.csv').read_bytes(),'Reference')
    positions = rows((work/'pos.csv').read_bytes(),'Ref')
    old_places = rows(prior.read('Evidence/window-cpl.csv'),'Ref')
    assert original.keys() == positions.keys()-{'J1','J2'} and positions.keys() == old_places.keys()
    assert len(original) == 281
    for ref, pos in positions.items():
        assert all(val == old_places[ref][field] for field,val in pos.items() if field != 'Val')
        assert (pos['Val'] != old_places[ref]['Val']) == (ref in PARTS)
        if ref not in original:
            continue
        part = original[ref]
        assert not bom[ref]['DNP'] and bom[ref]['Qty'] == part['Qty'] == '1'
        assert bom[ref]['Footprint'].endswith(':'+pos['Package'])
        assert bom[ref]['Value'] == pos['Val']
        if ref in PARTS:
            mpn = PARTS[ref][2]
            assert bom[ref]['MPN'] == mpn
            part.update(Value=bom[ref]['Value'],MPN=mpn,
                        **{'Quote MPN':mpn,'Quote MPN Source':PARTS[ref][3]})
        else:
            assert all(bom[ref][field] == part[field] for field in part if field in bom[ref])

    files = {}
    for member in prior.namelist():
        if member.startswith('CAM-review/') and member.endswith(('.gbr','.drl')):
            name = Path(member).name.removeprefix('REVIEW_ONLY_')
            data = (work/'CAM'/name).read_bytes()
            assert manufacturing_commands(data) == manufacturing_commands(prior.read(member)), member
            files['CAM/'+name] = data
    assert sum(k.endswith('.gbr') for k in files) == 15
    assert sum(k.endswith('.drl') for k in files) == 2
    files['CAM/x61_accel-job.gbrjob'] = (work/'CAM/x61_accel-job.gbrjob').read_bytes()
    old_ipc = prior.read('CAM-review/A3-thermal-window.ipc').splitlines()
    new_ipc = (work/'CAM/A3-U46-precise.ipc').read_bytes()
    def electrical(records):
        return [line for line in records if line.startswith((b'317',b'327',b'367'))]

    assert electrical(old_ipc) == electrical(new_ipc.splitlines())
    files['CAM/A3-U46-precise.ipc'] = new_ipc
    files['CAM/Type-VII-review.csv'] = prior.read('CAM-review/window-smt-drill-overlaps.csv')
    detection = json.loads((work/'pickup.json').read_bytes())
    section_count = sum(len(v['removed_segments_mm']) for v in detection['physical_open_checks'].values())
    assert section_count == 25
    step = json.loads((work/'step-proof.json').read_bytes())
    assert set(step['checked_instance_refs']) == original.keys()
    proof = margins()
    proof.update({'verified':{'ERC':0,'DRC':0,'unconnected':0,'schematic_parity':0,
                             'schematic_sheets':17,'same_net_count':len(nets),
                             'same_pin_memberships':sum(map(len,nets.values())),
                             'matching_Gerber_layers':15,'matching_drill_files':2,
                             'matching_electrical_test_records':len(electrical(old_ipc)),
                             'matching_STEP_instances':step['unchanged_nominal_instance_bounds'],
                             'sensor_feed_and_sense_open_cases':section_count},
                  'scope':'Board rework variant with TMP303C used for thermal protection.'})
    RESULT.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    files['Assembly/A3-U46-precise-BOM.csv'] = csv_data(list(original.values()))
    files['Assembly/A3-U46-precise-CPL.csv'] = csv_data([p for ref,p in positions.items() if ref in original])
    return files


def package(work, output):
    with ZipFile(BASE) as parent:
        files = verify(work,parent)
        names = [name for name in parent.namelist() if name.startswith(('Hardware/Card/','review/3d/vendor/'))]
    files.update({name:(work/name).read_bytes() for name in names})
    for name in ('erc.json','drc.json','net.xml','pickup.json','step-proof.json'):
        files['Checks/'+name] = (work/name).read_bytes()
    for name in ('A3-U46-precise-schematic.pdf','A3-U46-precise-assembly.step'):
        files['Review/'+name] = (work/name).read_bytes()
    files['Checks/A3-U46-precise-uv.json'] = RESULT.read_bytes()
    files['START-HERE.md'] = GUIDE.read_bytes()
    with ZipFile(output,'w',ZIP_DEFLATED) as archive:
        for name,data in sorted(files.items()):
            archive.writestr(name,data)
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('--output',type=Path,default=ASSETS/'A3-U46-precise-uv-engineering.zip')
    args = parser.parse_args()
    package(args.work,args.output)
