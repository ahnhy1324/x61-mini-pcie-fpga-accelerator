"""Check and package B1.7 KiCad, manufacturing data and verification."""
import argparse
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

from audit_card_environment import polyset
from check_card_core_monitor_connectivity import read_netlist
from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash
import pcbnew
from shapely import union_all
from shapely.geometry import LineString, Point


CAD = Path('hardware/b1-rail-reset')
PRIOR = Path('hardware/b1-fast-reset')
PRIOR_ZIP = Path('review/b1-fast-reset/B1.6-CEM-ENGINEERING.zip')
PCB = 'pcie_interface_bench.kicad_pcb'
DNP = {'R32', 'R33', 'R47'}
CHANGED_PARTS = {'C15', 'R23', 'R25', 'R37', 'R38', 'R39', 'R40', 'R41', 'R42', 'U10'}
CHECKED_PADS = CHANGED_PARTS | {'R54', 'U9'} | DNP


def xy(point):
    return tuple(round(pcbnew.ToMM(c), 6) for c in point)


def tracks(board):
    return Counter((t.GetNetname(), t.GetLayer(), xy(t.GetStart()), xy(t.GetEnd()),
                    (t.GetWidth(pcbnew.F_Cu), t.GetDrillValue()) if isinstance(t, pcbnew.PCB_VIA)
                    else (t.GetWidth(),)) for t in board.GetTracks())


def sensitive(net):
    name = net.rsplit('/', 1)[-1]
    return name.endswith(('_P', '_N')) and any(token in name for token in ('CLK_', 'TX_', 'RX_', 'REFCLK'))


def check_native(work, archive):
    nets, parts = read_netlist(work / 'net.xml')
    old_nets, old_parts = read_netlist(BytesIO(archive.read('Verification/Netlist.xml')))
    assert parts.keys() - old_parts.keys() == {'R54'} and old_parts.keys() <= parts.keys()
    assert {ref for ref in old_parts if parts[ref] != old_parts[ref]} == CHANGED_PARTS
    expected = {
        'C_REF_OUT': {('U10', '5'), ('U10', '6'), ('C15', '1'), ('R54', '1')},
        'C_FAST_REF': {('U8', '2'), ('U8', '3'), ('U9', '2'), ('R54', '2')},
        'PI5V_C': (old_nets['PI5V_C'] - {('U10', '1')}) | {('U10', '3'), ('U10', '4'), ('U9', '3')},
        'GND': (old_nets['GND'] - {('U10', '3')}) | {('U10', '1'), ('U10', '2')},
    }
    assert nets == {**old_nets, **expected}
    assert parts['U10'][2] == 'REF3425IDBVR' and parts['R54'][2] == 'RC0603FR-07270RL'
    erc = json.loads((work / 'ERC.json').read_bytes())
    drc = json.loads((work / 'DRC.json').read_bytes())
    assert len(erc['sheets']) == 8 and all(not sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[k] for k in ('violations', 'unconnected_items', 'schematic_parity'))
    return {'erc': 0, 'sheets': 8, 'drc': 0, 'unconnected': 0, 'schematic_parity': 0,
            'compared_nets': len(nets), 'changed_nets': sorted(expected)}


def check_artwork(work, prior_cam):
    old, new = (pcbnew.LoadBoard(str(directory / PCB)) for directory in (PRIOR, CAD))
    before, after = tracks(old), tracks(new)
    signal_tracks = lambda counter: {key: count for key, count in counter.items() if sensitive(key[0])}
    assert signal_tracks(before) == signal_tracks(after)
    assert old.GetCopperLayerCount() == new.GetCopperLayerCount() == 4
    added, removed = after - before, before - after
    for _, layer, a, b, sizes in added:
        if len(sizes) == 1:
            dx, dy = (abs(x - y) for x, y in zip(a, b))
            assert layer in (pcbnew.F_Cu, pcbnew.B_Cu) and min(dx, dy, abs(dx - dy)) < .000002
            assert sizes == (pcbnew.FromMM(.18),)
    corridor = union_all([(Point(*a) if a == b else LineString((a, b))).buffer(.5)
                          for _, _, a, b, _ in signal_tracks(after)])
    planes = {}
    for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu):
        base, final = (union_all([polyset(z.GetFilledPolysList(layer)) for z in card.Zones()
                                  if z.IsOnLayer(layer) and z.GetNetname() == 'GND'])
                       for card in (old, new))
        assert base.geom_type == final.geom_type == 'Polygon'
        changed = base.symmetric_difference(final).intersection(corridor).area
        assert changed < 1e-6
        planes[new.GetLayerName(layer)] = round(changed, 8)

    cam = work / 'VerifiedCAM'
    layers = {path.stem.rsplit('-', 1)[-1]: GerberFile.open(path) for path in cam.glob('*.gbr')}
    assert len(layers) == 11
    for name in ('Edge_Cuts', 'B_Mask', 'B_Paste'):
        old_layer = GerberFile.open(prior_cam / f'pcie_interface_bench-{name}.gbr')
        assert Counter(map(str, old_layer.svg_objects())) == Counter(map(str, layers[name].svg_objects()))
    flashes = {name: Counter((round(obj.x, 6), round(obj.y, 6)) for obj in layers[name].objects
                             if isinstance(obj, Flash)) for name in ('F_Cu', 'F_Paste', 'F_Mask')}
    pads = 0
    for ref in sorted(CHECKED_PADS):
        centers = {(x, -y) for x, y in (xy(q.GetPosition())
                                       for q in new.FindFootprintByReference(ref).Pads())}
        assert centers <= flashes['F_Cu'].keys() and centers <= flashes['F_Mask'].keys(), ref
        assert centers & flashes['F_Paste'].keys() == (set() if ref in DNP else centers), ref
        pads += len(centers)
    drill_hits = {}
    for kind in ('PTH', 'NPTH'):
        name = f'pcie_interface_bench-{kind}.drl'
        hits = lambda folder: Counter((round(o.x, 5), round(o.y, 5), round(o.aperture.diameter, 5))
                                      for o in ExcellonFile.open(folder / name).objects)
        base, final = hits(prior_cam), hits(cam)
        drill_hits[kind] = sum(final.values())
        for new_hits, track_changes in [(final - base, added), (base - final, removed)]:
            vias = [(a[0], -a[1], pcbnew.ToMM(diameter))
                    for (_, _, a, _, sizes), count in track_changes.items()
                    if len(sizes) == 2 for diameter in sizes[1:] for _ in range(count)] if kind == 'PTH' else []
            assert len(vias) == sum(new_hits.values())
            assert all(any(max(abs(i - j) for i, j in zip(hit, via)) <= .00051
                           for hit in new_hits) for via in vias)
    ipc = (cam / 'B1.7.ipc').read_bytes().splitlines()
    via_count = sum(line[:3] in (b'307', b'317') and line[20:32] == b'VIA        M' for line in ipc)
    assert via_count == sum(n for key, n in after.items() if len(key[-1]) == 2)
    return {'gerbers': len(layers), 'drills': drill_hits, 'compared_top_pad_centers': pads,
            'unchanged_PCIe_REFCLK_tracks_and_vias': sum(signal_tracks(after).values()),
            'plane_delta_in_PCIe_REFCLK_corridor_mm2': planes, 'ipc_vias': via_count,
            'new_track_segments': sum(n for key, n in added.items() if len(key[-1]) == 1),
            'new_vias': sum(n for key, n in added.items() if len(key[-1]) == 2)}


def rows(text, key):
    result = list(csv.DictReader(StringIO(text.decode('utf-8-sig'))))
    index = {row[key]: row for row in result}
    assert len(index) == len(result)
    return index


def csv_bytes(index):
    output = StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=next(iter(index.values())).keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(index.values())
    return output.getvalue().encode('utf-8')


def assembly(work, archive):
    old_assembly = {Path(name).name: archive.read(name) for name in archive.namelist()
                    if name.startswith('Assembly/') and name.endswith('.csv')}
    fitted = rows(old_assembly['B1.6-BOM-FITTED.csv'], 'Reference')
    th = rows(old_assembly['B1.6-TH-reference.csv'], 'Ref')
    options = old_assembly['B1.6-OPTIONS.csv']
    xml = ElementTree.parse(work / 'net.xml')
    comps = {node.get('ref'): node for node in xml.findall('./components/comp')}
    for ref in sorted(CHANGED_PARTS | {'R54'}):
        part = comps[ref]
        fitted[ref] = {'Reference': ref, 'Value': part.findtext('value'), 'Footprint': part.findtext('footprint'),
                       'MPN': part.findtext("./fields/field[@name='MPN']"),
                       'Datasheet': part.findtext("./fields/field[@name='Datasheet']"), 'DNP': ''}
    native = rows((work / 'Assembly/positions-native.csv').read_bytes(), 'Ref')
    assert set(fitted) <= native.keys() and set(fitted).isdisjoint(DNP)
    placements = {ref: native[ref] for ref in fitted}
    for ref, row in placements.items():
        assert row['Val'] == fitted[ref]['Value'] and fitted[ref]['Footprint'].endswith(':' + row['Package'])
        assert fitted[ref]['MPN']
    assert all(placements[ref] == row for ref, row in th.items())
    smt = {ref: row for ref, row in placements.items() if ref not in th}
    step = (work / 'Assembly/B1.7.step').read_bytes()
    instances = set(re.findall(rb"NEXT_ASSEMBLY_USAGE_OCCURRENCE\('[^']*','([^']+)'", step))
    assert {ref.encode() for ref in fitted} <= instances and not (instances & {ref.encode() for ref in DNP})
    return {'Assembly/B1.7-BOM-FITTED.csv': csv_bytes(fitted), 'Assembly/B1.7-SMT-CPL.csv': csv_bytes(smt),
            'Assembly/B1.7-TH-reference.csv': csv_bytes(th), 'Assembly/B1.7-OPTIONS.csv': options,
            'Assembly/B1.7.step': step}, {'fitted': len(fitted), 'smt': len(smt), 'through_hole': len(th),
                                        'step_fitted_refs_matched': len(fitted), 'DNP': sorted(DNP)}


def package(work, output, evidence, mechanical):
    with TemporaryDirectory() as temp, ZipFile(PRIOR_ZIP) as archive:
        for name in archive.namelist():
            if name.startswith('CAM/') and Path(name).suffix in {'.gbr', '.drl'}:
                archive.extract(name, temp)
        checks = {**check_native(work, archive), **check_artwork(work, Path(temp) / 'CAM')}
        files, placements = assembly(work, archive)
        checks.update(placements)
        checks['STEP'] = json.loads(mechanical.read_bytes())
        assert checks['STEP']['assembly_valid'] and checks['STEP']['same_assembly_bounds_as_B1_6']
        evidence.write_text(json.dumps(checks, indent=2) + '\n', encoding='utf-8', newline='\n')
        for path in sorted((work / 'VerifiedCAM').iterdir()):
            files['CAM/' + path.name] = path.read_bytes()
        for path in sorted(CAD.rglob('*')):
            if path.is_file() and (path.suffix in ('.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_dru',
                                                    '.kicad_sym','.kicad_mod') or path.name.endswith('lib-table')):
                files['Hardware/Bench/' + path.relative_to(CAD).as_posix()] = path.read_bytes()
        for name in archive.namelist():
            if name.startswith(('Stackup/', 'review/3d/vendor/')):
                files[name] = archive.read(name)
    files.update({
        'Verification/ERC.json': (work / 'ERC.json').read_bytes(),
        'Verification/DRC.json': (work / 'DRC.json').read_bytes(),
        'Verification/Netlist.xml': (work / 'net.xml').read_bytes(),
        'Verification/engineering-checks.json': evidence.read_bytes(),
        'Verification/timing.json': Path('docs/data/b1-rail-reset-timing.json').read_bytes(),
        'README.md': Path('docs/manufacturing/b1-rail-reset.md').read_bytes(),
    })
    for path in sorted((work / 'Review').iterdir()):
        files['Review/' + path.name] = path.read_bytes()
    for script in ('b1_rail_reset_timing.py', 'b1_fast_reset_timing.py'):
        files['Verification/' + script] = Path('scripts', script).read_bytes()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / output.name
        with ZipFile(staged, 'w', ZIP_DEFLATED) as archive:
            for name, content in sorted(files.items()):
                archive.writestr(name, content)
        with ZipFile(staged) as archive:
            assert archive.testzip() is None and set(archive.namelist()) == files.keys()
        staged.replace(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('work','output','evidence','mechanical'):
        parser.add_argument('--' + flag, required=True, type=Path)
    args = parser.parse_args()
    package(args.work, args.output, args.evidence, args.mechanical)
