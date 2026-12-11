"""Validate and package the 60-ohm A3 SPI bias engineering PCB."""

import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

from build_a3_first_article_rfq import CPL, BOM, csv_bytes, parse_csv
from check_a3_bare_board_test import bare_board_test
from check_a3_stencil import screen
from check_a3_x61_fit import bounds, read_step_instances
from check_card_core_monitor_connectivity import read_netlist
from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash, Region
from gerbonara.utils import MM


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'review/a3-60r-first-article-rfq.zip'
PREVIOUS_CAM = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
MPN = 'RC0402FR-0710KL'
PART_URL = 'https://yageogroup.com/component-documentation/download/specsheet/' + MPN
VALUE = '10k'
PARTS = {'R25', 'R26', 'R170', 'R171'}
NEW = {'R170', 'R171'}
PINS = {'/configuration/SPI_IO0': {('R170', '2')}, '/configuration/SPI_IO1': {('R171', '2')},
        'IO_1V8': {('R170', '1'), ('R171', '1')}}


def objects(layer):
    return Counter(repr((o.outline, o.arc_centers, o.polarity_dark)) if isinstance(o, Region) else repr(o)
                   for o in layer.objects)


def check_cam(work, previous):
    delta, bottom = {}, {}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        for path in sorted((work / 'CAM').iterdir()):
            if path.suffix not in ('.gbr', '.drl'):
                continue
            parser = GerberFile if path.suffix == '.gbr' else ExcellonFile
            before = parser.from_string(previous.read('CAM/' + path.name).decode('ascii'))
            raw = work / 'Checks' / ('Raw-' + path.name.removeprefix('x61_accel-'))
            after = parser.open(raw if raw.exists() else path)
            a, b = objects(before), objects(after)
            delta[path.name] = {'removed': (a-b).total(), 'added': (b-a).total(), 'objects': len(after.objects)}
            if path.suffix == '.gbr':
                assert before.file_attrs['.FileFunction'] == after.file_attrs['.FileFunction']
                assert before.file_attrs.get('.FilePolarity') == after.file_attrs.get('.FilePolarity')
                if path.name.startswith('x61_accel-B_') and not path.name.endswith('Silkscreen.gbr'):
                    bottom[path.stem.split('_')[-1]] = after
            elif path.name.endswith('-PTH.drl'):
                assert not (a-b) and (b-a).total() == 1
                drill = next(f.converted(MM) for f in after.objects
                             if isinstance(f, Flash) and abs(f.x-110.2) < 1e-6 and abs(f.y+114.6) < 1e-6)
                assert drill.tool.diameter == .20
    assert len(delta) == 17
    assert not any(delta['x61_accel-' + layer][key]
                   for layer in ('Edge_Cuts.gbr', 'F_Mask.gbr', 'F_Paste.gbr', 'F_Silkscreen.gbr', 'NPTH.drl')
                   for key in ('removed', 'added'))
    pads = [(109.49, -115.31), (110.51, -115.31), (111.69, -115.27), (112.71, -115.27)]
    for name, art in bottom.items():
        for x, y in pads:
            assert any(isinstance(f, Flash) and abs(f.x-x) < 1e-6 and abs(f.y-y) < 1e-6
                       for f in art.objects), (name, x, y)
        if name == 'Mask':
            assert not any(isinstance(f, Flash) and abs(f.x-110.2) < 1e-6 and abs(f.y+114.6) < 1e-6
                           for f in art.objects)
    return delta


def write_bottom_detail(work):
    """Overlay raw bottom copper, mask, paste, legend and plated drill in CAD coordinates."""
    from gerbonara.utils import Tag
    from resvg_py import svg_to_bytes

    cam = work / 'CAM'
    layers = [
        (GerberFile.open(cam / 'x61_accel-B_Cu.gbr'), '#db925e'),
        (GerberFile.open(cam / 'x61_accel-B_Mask.gbr'), '#fbe7a0'),
        (GerberFile.open(cam / 'x61_accel-B_Paste.gbr'), '#89c8bc'),
        (GerberFile.open(cam / 'x61_accel-B_Silkscreen.gbr'), '#ffffff'),
    ]
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        layers.append((ExcellonFile.open(cam / 'x61_accel-PTH.drl'), '#111924'))
    overlays = ''.join(str(Tag('g', list(layer.svg_objects(fg=color, bg='#182332')))) for layer, color in layers)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1760" height="900" viewBox="106 112.4 9.0 4.6">'
           '<rect x="106" y="112.4" width="9.0" height="4.6" fill="#182332"/>'
           f'<g transform="scale(1,-1)">{overlays}</g>'
           '<g fill="none" stroke="#36e5ff" stroke-width=".028">'
           '<rect x="109.02" y="114.88" width="1.96" height=".87" rx=".09"/>'
           '<rect x="111.22" y="114.84" width="1.96" height=".87" rx=".09"/>'
           '<circle cx="110.2" cy="114.6" r=".31"/></g>'
           '<rect x="106.10" y="112.48" width="5.2" height=".55" rx=".06" fill="#182332" opacity=".96"/>'
           '<g fill="#ffffff" font-family="Arial" font-size=".17">'
           '<text x="106.20" y="112.70">BOTTOM CAM · shown in CAD coordinate orientation</text>'
           '<text x="106.20" y="112.92">Copper / mask / paste / silk / plated drill</text>'
           '<text x="109.46" y="114.47">IO_1V8 via</text></g></svg>')
    (work / 'Drawings/A3-SPI-bias-CAM.svg').write_text(svg, encoding='utf-8', newline='\n')
    (work / 'Drawings/A3-SPI-bias-CAM.png').write_bytes(svg_to_bytes(svg_string=svg, width=1500))


def prepare_assembly(work, baseline):
    bom = parse_csv(baseline.read(BOM), 'Reference')
    positions = parse_csv((work / 'raw-pos.csv').read_bytes(), 'Ref')
    assert positions.keys() - bom.keys() == NEW | {'J1', 'J2'}
    for ref in sorted(PARTS):
        row = bom.get(ref, bom['R25'])
        bom[ref] = dict(row, Reference=ref, Value=VALUE, Manufacturer='Yageo', MPN=MPN,
                        **{'Quote MPN': MPN, 'Quote MPN Source': PART_URL})
    return bom, {ref: positions[ref] for ref in bom}


def package(work, out):
    with ZipFile(BASELINE) as baseline, ZipFile(PREVIOUS_CAM) as previous:
        erc, drc = (json.loads((work / 'Checks' / f'{n}.json').read_bytes()) for n in ('ERC', 'DRC'))
        assert len(erc['sheets']) == 17 and all(not s['violations'] for s in erc['sheets'])
        assert all(not drc[k] for k in ('violations', 'unconnected_items', 'schematic_parity'))
        old_nets, old_parts = read_netlist(BytesIO(baseline.read('Checks/net.xml')))
        nets, parts = read_netlist(work / 'Checks/net.xml')
        assert len(nets) == 425 and nets == {key: pins | PINS.get(key, set()) for key, pins in old_nets.items()}
        assert set(parts)-set(old_parts) == NEW
        assert {ref for ref, fields in parts.items() if fields != old_parts.get(ref)} == PARTS
        assert all(parts[ref] == (VALUE, 'Resistor_SMD:R_0402_1005Metric', MPN) for ref in PARTS)
        bom, cpl = prepare_assembly(work, baseline)
        (work / BOM).write_bytes(csv_bytes(bom))
        (work / CPL).write_bytes(csv_bytes(cpl))
        old_cpl = parse_csv(baseline.read(CPL), 'Ref')
        assert bom.keys() == cpl.keys() == old_cpl.keys() | NEW and len(bom) == 275
        assert all({k:v for k,v in cpl[ref].items() if k != 'Val'} ==
                   {k:v for k,v in old_cpl[ref].items() if k != 'Val'} for ref in old_cpl)
        assert all(bom[ref]['Quote MPN'] == MPN and bom[ref]['Value'] == cpl[ref]['Val'] == VALUE for ref in PARTS)
        _, models = read_step_instances(work / 'Assembly/A3-SPI-bias-assembly.step')
        assert models.keys() == bom.keys()
        model_bounds = {ref: bounds(models[ref][1]) for ref in sorted(NEW)}
        assert all(coords[2] == -.435 for coords in model_bounds.values())
        cam = check_cam(work, previous)
        via = json.loads((work / 'Checks/A3-SPI-bias-via.json').read_bytes())
        logical_ipc = 'Checks/A3-60R-KiCad-logical.ipc'
        def raw_paste(name):
            return (work / 'Checks' / ('Raw-' + Path(name).name.removeprefix('x61_accel-'))).read_bytes()

        stencil = screen(lambda name: (work / name).read_bytes(), raw_paste)
        for name, data in stencil.items():
            (work / name).write_bytes(data)
        fab = {p.relative_to(work).as_posix(): p.read_bytes() for p in (work / 'CAM').iterdir()}
        bare = bare_board_test({**fab, 'CAM/A3-60R.ipc': (work / logical_ipc).read_bytes(),
                               'Checks/net.xml': (work / 'Checks/net.xml').read_bytes()})
        assert json.loads(bare['Checks/A3-bare-board-test.json'])['ipc_test_records_retained'] == 1955
        for name, data in bare.items():
            (work / name).write_bytes(data)
        reference = json.loads((work / 'Checks/Copper-reference.json').read_bytes())
        prior_reference = json.loads((work.parent / 'env-before.json').read_bytes())
        assert reference['sensitive_reference_plane_windows'] == prior_reference['sensitive_reference_plane_windows']
        assert len(reference['sensitive_reference_plane_windows']) == 60
        pcie = json.loads((work / 'Checks/PCIE-routing.json').read_bytes())
        prior_pcie = json.loads((work.parent / 'pcie-before.json').read_bytes())
        assert (pcie['routes'], pcie['pairs']) == (prior_pcie['routes'], prior_pcie['pairs'])
        facts = {'erc': 0, 'drc': 0, 'unconnected': 0, 'schematic_parity': 0, 'nets': len(nets),
                 'placements': len(models), 'gerbers': 15, 'CAM_delta': cam, 'STEP_bounds_mm': model_bounds,
                 'reference_windows_compared': 60, 'electrical_test_records': 1955, **via}
    write_bottom_detail(work)
    with ZipFile(out, 'w', ZIP_DEFLATED, compresslevel=7) as archive:
        guide = (ROOT / 'docs/a3-spi-bias-review.md').read_bytes()
        archive.writestr('START-HERE.md', guide)
        for folder in ('Hardware/Card', 'review/3d/vendor', 'Assembly', 'CAM', 'Drawings', 'Checks'):
            for path in sorted((work / folder).rglob('*')):
                if path.is_file() and path.suffix not in ('.kicad_prl', '.lck') and '-backups' not in path.as_posix():
                    archive.write(path, path.relative_to(work).as_posix())
        archive.writestr('Checks/A3-SPI-bias-verification.json', json.dumps(facts, indent=2) + '\n')
    with ZipFile(out) as archive:
        assert archive.testzip() is None
    return facts


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    print(json.dumps(package(args.work, args.output), indent=2))
