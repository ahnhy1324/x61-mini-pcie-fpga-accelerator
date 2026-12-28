"""Export the M1 probe card and independently compare its CAM with KiCad."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import warnings
from xml.etree import ElementTree
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as pcb

from build_cn10_probe_card import GROUND, MEASURE, NAME, RETURNS, ROOT, REVISION, terminal_net

sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))

from gerbonara import ExcellonFile, GerberFile, LayerStack
from gerbonara.apertures import CircleAperture, RectangleAperture
from gerbonara.graphic_objects import Arc, Flash, Line, Region
from gerbonara.utils import MM
from resvg_py import svg_to_bytes

sys.path.insert(0, str(ROOT / 'build/routing-deps'))
from check_cn10_contacts import CARD, E1, verify_contacts
from measure_p2d_cn10 import FIELDS, SLEEP_FIELDS
from cn10_waveform import TRACE
from measure_p2e_start import DETAIL as E1_STAGES, FIELDS as E1_START


LAYERS = ['F.Cu', 'B.Cu', 'F.Mask', 'B.Mask', 'F.Paste', 'B.Paste',
          'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts']


def xy(value):
    return tuple(round(pcb.ToMM(v), 6) for v in value)


def cam_point(x, y):
    return round(x, 6), round(-y, 6)


def ends(a, b):
    return tuple(sorted((a, b)))


def pad_shape(pad):
    size = xy(pad.GetSize())
    return ('circle', size[0]) if pad.GetShape() == pcb.PAD_SHAPE_CIRCLE else ('rect', *size)


def flash_shape(obj):
    aperture = obj.aperture
    if isinstance(aperture, CircleAperture):
        return 'circle', round(aperture.diameter, 6)
    assert isinstance(aperture, RectangleAperture)
    return 'rect', round(aperture.w, 6), round(aperture.h, 6)


def board_contacts(board):
    edge = board.FindFootprintByReference('J1')
    return {int(pad.GetNumber()): (xy(pad.GetPosition()), xy(pad.GetSize()), pad.IsOnLayer(pcb.F_Cu))
            for pad in edge.Pads() if pad.GetNumber()}


def compare_card(probe, archive, board, revision, artwork):
    """Match the two boards, accelerator schematic, X2 copper and mask by pad position."""
    contacts = board_contacts(board)
    assert contacts == board_contacts(probe)
    assert set(contacts) == set(range(1, 53))
    root = ElementTree.fromstring(archive.read('Checks/net.xml'))
    nets = {int(p.get('pin')): n.get('name') for n in root.findall('./nets/net')
            for p in n.findall('./node[@ref="J1"]')}
    assert nets == {int(p.GetNumber()): p.GetNetname()
                    for p in board.FindFootprintByReference('J1').Pads() if p.GetNumber()}
    for face in ('F', 'B'):
        expected = {(x, y): n for n, ((x, y), size, front) in contacts.items()
                    if front == (face == 'F') and size == (.6, 2.4)}
        assert len(expected) == 26 and all(n % 2 == (face == 'F') for n in expected.values())
        for kind in ('Cu', 'Mask', 'Paste'):
            layer = GerberFile.from_string(archive.read(f'CAM/x61_accel-{face}_{kind}.gbr').decode())
            found = set()
            for obj in layer.objects:
                if not isinstance(obj, Flash):
                    continue
                o = obj.converted(MM)
                pt = cam_point(o.x, o.y)
                if pt[1] < 118.4:
                    continue
                assert pt in expected and pt not in found and o.polarity_dark
                assert flash_shape(o) == ('rect', .6, 2.4)
                found.add(pt)
                n = expected[pt]
                if kind == 'Cu':
                    assert o.attrs['.P'][:2] == ('J1', str(n)) and o.attrs['.N'] == (nets[n],)
            assert found == (set() if kind == 'Paste' else set(expected))
    metadata = json.loads(archive.read('Checks/CAM.json'))
    assert (metadata['pcb_revision'], metadata['artwork']) == (revision, artwork)
    return {'revision': metadata['pcb_revision'], 'artwork': metadata['artwork'],
            'matching_copper_contacts': 52, 'matching_mask_contacts': 52, 'paste_contact_flashes': 0}


def check_netlist(board, xml_file):
    nodes = {}
    for net in ElementTree.parse(xml_file).findall('./nets/net'):
        nodes[net.get('name')] = sorted((node.get('ref'), node.get('pin')) for node in net.findall('node'))
    actual = {net: set(pads) for net, pads in nodes.items()}
    ground = {('J1', str(pin)) for pin in GROUND}
    ground.update((ref, '1') for ref, _, _ in RETURNS)
    assert actual.pop('/GND') == ground
    for ref, pin, *_ in MEASURE:
        assert actual.pop('/' + terminal_net(pin)) == {('J1', str(pin)), (ref, '1')}
    nc = set(range(1, 53)) - set(GROUND) - {pin for _, pin, *_ in MEASURE}
    assert actual == {f'unconnected-(J1-P{pin:02d}-Pad{pin})': {('J1', str(pin))} for pin in nc}
    pcb_nets = {(p.GetNetname(), p.GetParentFootprint().GetReference(), p.GetNumber())
                for p in board.GetPads() if p.GetNumber()}
    assert pcb_nets == {(net, ref, pin) for net, pads in nodes.items() for ref, pin in pads}
    return len(nc)


def verify_cam(board, plots, drills):
    pads = list(board.GetPads())
    vias = [track for track in board.GetTracks() if isinstance(track, pcb.PCB_VIA)]
    traces = [track for track in board.GetTracks() if not isinstance(track, pcb.PCB_VIA)]
    for i, (side, cu, mask) in enumerate((('F', pcb.F_Cu, pcb.F_Mask), ('B', pcb.B_Cu, pcb.B_Mask)), 1):
        copper = plots[f'{side}_Cu']
        soldermask = plots[f'{side}_Mask']
        side_x2 = 'Top' if side == 'F' else 'Bot'
        assert copper.file_attrs['.FileFunction'] == ('Copper', f'L{i}', side_x2)
        assert soldermask.file_attrs['.FileFunction'] == ('Soldermask', side_x2)
        assert soldermask.file_attrs['.FilePolarity'] == ('Negative',)
        flashes = [obj.converted(MM) for obj in copper.objects if isinstance(obj, Flash)]
        native = {(pad.GetParentFootprint().GetReference(), pad.GetNumber()):
                  (xy(pad.GetPosition()), pad_shape(pad), pad.GetNetname())
                  for pad in pads if pad.GetNumber() and pad.IsOnLayer(cu)}
        artwork = {obj.attrs['.P']: (cam_point(obj.x, obj.y), flash_shape(obj), obj.attrs['.N'][0])
                   for obj in flashes if '.P' in obj.attrs}
        assert len(artwork) == sum('.P' in obj.attrs for obj in flashes) and artwork == native
        assert Counter((cam_point(obj.x, obj.y), flash_shape(obj), obj.attrs['.N'][0])
                       for obj in flashes if '.P' not in obj.attrs) == Counter(
                           (xy(via.GetPosition()), ('circle', round(pcb.ToMM(via.GetWidth(cu)), 6)), via.GetNetname())
                           for via in vias)
        assert all(isinstance(obj, Flash) for obj in soldermask.objects)
        assert Counter((cam_point(obj.x, obj.y), flash_shape(obj))
                       for obj in (obj.converted(MM) for obj in soldermask.objects)) == Counter(
                           (xy(pad.GetPosition()), pad_shape(pad)) for pad in pads if pad.IsOnLayer(mask))
        native_lines = Counter((ends(xy(track.GetStart()), xy(track.GetEnd())), track.GetNetname(),
                                round(pcb.ToMM(track.GetWidth()), 6)) for track in traces if track.GetLayer() == cu)
        cam_lines = Counter((ends(cam_point(obj.x1, obj.y1), cam_point(obj.x2, obj.y2)),
                             obj.attrs['.N'][0], round(obj.aperture.diameter, 6))
                            for obj in (o.converted(MM) for o in copper.objects if isinstance(o, Line)))
        assert native_lines == cam_lines
        assert {line[2] for line in cam_lines} == {.25}
        for (a, b), _, _ in cam_lines:
            dx, dy = (abs(b[j] - a[j]) for j in (0, 1))
            assert min(dx, dy) < .000002 or abs(dx - dy) < .000002
        assert not plots[f'{side}_Paste'].objects

    assert sum(isinstance(obj, Region) for obj in plots['B_Cu'].objects) == 1
    assert any(obj.polarity_dark for obj in plots['F_Silkscreen'].objects)
    assert not any(obj.polarity_dark for obj in plots['B_Silkscreen'].objects)
    for key, dimensions in (
            ('PTH', [(xy(via.GetPosition()), round(pcb.ToMM(via.GetDrillValue()), 6)) for via in vias]),
            ('NPTH', [(xy(pad.GetPosition()), xy(pad.GetDrillSize())[0]) for pad in pads if not pad.GetNumber()])):
        assert all(isinstance(obj, Flash) for obj in drills[key].objects)
        assert Counter((cam_point(obj.x, obj.y), round(obj.tool.diameter, 6))
                       for obj in (obj.converted(MM) for obj in drills[key].objects)) == Counter(dimensions)

    edge = plots['Edge_Cuts']
    assert edge.file_attrs['.FileFunction'] == ('Profile', 'NP')
    outline = [item for item in board.GetDrawings() if item.GetLayer() == pcb.Edge_Cuts]
    design_profile = Counter((ends(xy(s.GetStart()), xy(s.GetEnd())),
                              xy(s.GetCenter()) if s.GetShape() == pcb.SHAPE_T_ARC else None)
                             for s in outline)
    assert all(isinstance(obj, (Line, Arc)) for obj in edge.objects)
    cam_profile = Counter((ends(cam_point(obj.x1, obj.y1), cam_point(obj.x2, obj.y2)),
                           cam_point(*obj.center) if isinstance(obj, Arc) else None)
                          for obj in (obj.converted(MM) for obj in edge.objects))
    assert cam_profile == design_profile
    assert tuple(tuple(round(v, 6) for v in pt) for pt in edge.bounding_box(unit=MM)) == (
        (99.975, -120.975), (130.025, -69.975))
    return {
        'side_contact_counts': {'front': 26, 'back': 26}, 'top_probe_pads': len(MEASURE) + len(RETURNS),
        'trace_segments': len(traces), 'width_mm': .25, 'trace_directions_deg': [0, 45, 90],
        'pth': len(vias), 'npth': len(drills['NPTH'].objects), 'outline_objects': len(outline),
        'copper_layers': 2, 'paste_openings': 0, 'outline_mm': [30, 50.95],
        'min_contact_tip_setback_before_bevel_mm': .15, 'matching_pin_coordinates_to_A3': 52,
    }


def package(source, output, review, cli, step_python):
    output.mkdir(parents=True, exist_ok=True)
    review.mkdir(parents=True, exist_ok=True)
    cam = output / 'CAM'
    checks = output / 'Checks'
    preview = output / 'Preview'
    for folder in (cam, checks, preview):
        folder.mkdir(exist_ok=True)
    pcb_path = source / f'{NAME}.kicad_pcb'
    sch = source / f'{NAME}.kicad_sch'

    def run(args, path):
        subprocess.run([str(cli), *args, str(path)], check=True)

    run(['sch', 'erc', '--severity-all', '--exit-code-violations', '--format', 'json',
         '-o', str(checks / 'ERC.json')], sch)
    run(['sch', 'export', 'netlist', '--format', 'kicadxml',
         '-o', str(checks / 'Netlist.xml')], sch)
    run(['sch', 'export', 'bom', '--exclude-dnp', '-o', str(checks / 'BOM.csv')], sch)
    run(['sch', 'export', 'pdf', '-o', str(preview / 'M1-schematic.pdf')], sch)
    run(['pcb', 'drc', '--severity-all', '--all-track-errors', '--schematic-parity',
         '--exit-code-violations', '--format', 'json', '-o', str(checks / 'DRC.json')], pcb_path)
    run(['pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm',
         '-o', str(checks / 'CPL.csv')], pcb_path)
    run(['pcb', 'export', 'gerbers', '--no-protel-ext', '--precision', '6', '--subtract-soldermask',
         '--layers', ','.join(LAYERS), '-o', str(cam) + '/'], pcb_path)
    run(['pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm',
         '--excellon-separate-th', '--excellon-oval-format', 'route', '-o', str(cam) + '/'], pcb_path)
    run(['pcb', 'export', 'step', '--force', '--board-only', '--cut-vias-in-body',
         '--user-origin', '100x70mm', '-o', str(preview / 'M1-board.step')], pcb_path)
    run(['pcb', 'render', '--width', '940', '--height', '930', '--zoom', '.88', '--side', 'top',
         '-o', str(preview / 'M1-top.png')], pcb_path)

    board = pcb.LoadBoard(str(pcb_path))
    assert board.GetCopperLayerCount() == 2
    assert round(pcb.ToMM(board.GetDesignSettings().GetBoardThickness()), 6) == 1
    with ZipFile(CARD) as card, TemporaryDirectory() as tmp:
        card_path = card.extract('Hardware/Card/x61_accel.kicad_pcb', tmp)
        compared = compare_card(board, card, pcb.LoadBoard(card_path), 'R4.10-P2D', 'D.2')
    with ZipFile(E1) as card, TemporaryDirectory() as tmp:
        card_path = card.extract('Hardware/Card/x61_accel.kicad_pcb', tmp)
        compared['P2E'] = compare_card(board, card, pcb.LoadBoard(card_path), 'R4.10-P2E', 'E.1')
        compared['P2E']['card_reference'] = E1.name
    assert all(f.IsExcludedFromBOM() and f.IsExcludedFromPosFiles() for f in board.GetFootprints())
    erc = json.loads((checks / 'ERC.json').read_bytes())
    drc = json.loads((checks / 'DRC.json').read_bytes())
    assert not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[k] for k in ('violations', 'schematic_parity', 'unconnected_items'))
    for name in ('BOM.csv', 'CPL.csv'):
        with (checks / name).open(encoding='utf-8-sig', newline='') as stream:
            assert len([row for row in csv.reader(stream) if row]) == 1, name

    gerber_paths = {layer.replace('.', '_'): cam / f'{NAME}-{layer.replace(".", "_")}.gbr' for layer in LAYERS}
    drill_paths = {layer: cam / f'{NAME}-{layer}.drl' for layer in ('PTH', 'NPTH')}
    inventory = {*gerber_paths.values(), *drill_paths.values(), cam / f'{NAME}-job.gbrjob'}
    assert set(cam.iterdir()) == inventory
    plots = {name: GerberFile.open(path) for name, path in gerber_paths.items()}
    # KiCad precedes absolute coordinate data with G90 after the Excellon header.
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        drills = {name: ExcellonFile.open(path) for name, path in drill_paths.items()}
        stack = LayerStack.from_files(list(gerber_paths.values()) + list(drill_paths.values()))
        for side in ('top', 'bottom'):
            svg = str(stack.to_pretty_svg(side=side, margin=.5))
            (preview / f'M1-{side}-gerber.png').write_bytes(svg_to_bytes(
                svg_string=svg, height=1000, dpi=96, background='#f6f8f8'))
    facts = verify_cam(board, plots, drills)
    facts['physical'] = verify_contacts(board, plots, drills, checks)
    facts['physical'].update(compared)
    facts.update({
        'revision': REVISION, 'kicad': drc['kicad_version'], 'independent_cam_reader': 'Gerbonara',
        'gerber_layers': len(plots), 'erc': 0, 'drc': 0, 'schematic_parity': 0, 'unconnected': 0,
        'isolated_nc_contacts': check_netlist(board, checks / 'Netlist.xml'),
        'ground_contacts': list(GROUND), 'independent_probe_contacts': [pin for _, pin, *_ in MEASURE],
        'assembly_bom_rows': 0, 'placement_rows': 0,
    })
    step_check = subprocess.run(
        [str(step_python), str(Path(__file__).with_name('check_cn10_probe_step.py')),
         str(preview / 'M1-board.step'), str(cam)], check=True, capture_output=True, text=True)
    facts['step'] = json.loads(step_check.stdout)
    (checks / 'Validation.json').write_text(json.dumps(facts, indent=2) + '\n', encoding='utf-8')
    with (checks / 'Probe-map.csv').open('w', encoding='utf-8', newline='') as stream:
        rows = csv.writer(stream)
        rows.writerow(['Reference', 'CN10 pin', 'Silkscreen', 'PCB X mm', 'PCB Y mm'])
        for ref, pin, label, x, y in MEASURE:
            rows.writerow([ref, pin, label, x, y])
        for ref, x, y in RETURNS:
            rows.writerow([ref, '', 'GND', x, y])

    for name, header in [('P2D-events', FIELDS), ('P2D-trace', TRACE), ('P2D-sleep', SLEEP_FIELDS),
                         ('P2E-start', E1_START), ('P2E-stages', E1_STAGES), ('P2E-3V3', TRACE), ('P2E-1V5', TRACE)]:
        with (checks / (name + '.csv')).open('w', encoding='utf8', newline='') as stream:
            csv.writer(stream, lineterminator='\n').writerow(header)
    for module in ('measure_p2d_cn10.py', 'cn10_waveform.py', 'measure_p2e_start.py'):
        shutil.copyfile(Path(__file__).with_name(module), checks / module)
    archive_path = review / 'X61-CN10-M1-ENGINEERING.zip'
    with ZipFile(archive_path, 'w', ZIP_DEFLATED) as archive:
        for file in sorted(inventory):
            archive.write(file, f'CAM/{file.name}')
        for file in sorted(checks.iterdir()):
            archive.write(file, f'Checks/{file.name}')
        for file in sorted(preview.iterdir()):
            archive.write(file, f'Preview/{file.name}')
        for file in sorted(source.rglob('*')):
            if file.is_file() and (file.suffix in ('.kicad_pcb', '.kicad_pro', '.kicad_sch', '.kicad_mod',
                                                   '.kicad_sym', '.md') or file.name in ('fp-lib-table', 'sym-lib-table')):
                archive.write(file, 'KiCad/' + file.relative_to(source).as_posix())
        archive.write(ROOT / 'docs/data/a3-p2d-cn10.json', 'Checks/P2D-CN10.json')
        archive.write(ROOT / 'docs/manufacturing/a3-p2e-start.md', 'P2E-start.md')
        archive.write(ROOT / 'docs/manufacturing/a3-p2d-cn10.md', 'P2D-CN10.md')
        archive.write(ROOT / 'docs/manufacturing/x61-cn10-probe.md', 'MEASUREMENT-AND-FABRICATION.md')
        archive.write(ROOT / 'docs/manufacturing/x61-cn10-probe-fab.txt', 'FABRICATION.txt')
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
    for name in ('M1-top.png', 'M1-top-gerber.png', 'M1-bottom-gerber.png', 'M1-schematic.pdf'):
        shutil.copyfile(preview / name, review / name)
    shutil.copyfile(checks / 'Validation.json', review / 'validation.json')
    shutil.copyfile(checks / 'Contacts.csv', review / 'Contacts.csv')
    print(json.dumps(facts, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--step-python', type=Path, required=True, help='Python with Open CASCADE (OCP)')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    args = parser.parse_args()
    package(ROOT / 'hardware/x61_cn10_probe', args.output.resolve(), args.review.resolve(), args.cli, args.step_python)


if __name__ == '__main__':
    main()
