"""Build the A3 C3 same-panel edge plating and machining coupon from product CAM."""

import argparse
import csv
import json
from math import dist
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

from build_a3_via_coupon import BOARD, COPPER, ROOT, feature, pcb, xy
from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Arc, Flash, Line
from gerbonara.utils import MM, Tag
from resvg_py import svg_to_bytes


NAME = 'A3-C3-edge-coupon'
PRODUCT_RFQ = ROOT / 'review/a3-60r-first-article-rfq.zip'
GUIDE = ROOT / 'docs/manufacturing/a3-c3-edge-coupon.md'
# KiCad product coordinates of the upper left coupon corner. Copy the
# profile below the product's straight sides at this Y, including shoulders.
ORIGIN = (100.0, 105.95)
SIZE = (30.0, 15.0)
FACES = {'F': pcb.F_Cu, 'B': pcb.B_Cu}
SAMPLES = {1, 2, 15, 16, 17, 18, 51, 52}


def rounded(*values):
    return tuple(round(value, 6) for value in values)


def local(x, y):
    return rounded(x - ORIGIN[0], y - ORIGIN[1])


def fmt(point):
    return ' '.join(f'{value:.6f}'.rstrip('0').rstrip('.') for value in point)


def uid(key):
    return f'(uuid "{uuid5(NAMESPACE_URL, f"{NAME}/{key}")}")'


def outline_shapes(board):
    """Get the native key, shoulders and nose; shorten only the rear body."""
    shapes = []
    for item in board.GetDrawings():
        if item.GetLayer() != pcb.Edge_Cuts:
            continue
        start, end = local(*xy(item.GetStart())), local(*xy(item.GetEnd()))
        if min(start[1], end[1]) < 0:
            if max(start[1], end[1]) <= 0:
                continue
            assert item.GetShapeStr() == 'Line' and start[0] == end[0] in (0, SIZE[0])
            start, end = (start[0], max(0, start[1])), (end[0], max(0, end[1]))
        if item.GetShapeStr() == 'Arc':
            shapes.append((start, local(*xy(item.GetArcMid())), end))
        else:
            assert item.GetShapeStr() == 'Line'
            shapes.append((start, end))
    shapes.append(((0, 0), (SIZE[0], 0)))
    return sorted(shapes)


def product_contacts(board):
    return {
        int(pad.GetNumber()): (
            'F' if pad.IsOnLayer(pcb.F_Cu) else 'B',
            local(*xy(pad.GetPosition())), xy(pad.GetSize()),
        )
        for pad in board.FindFootprintByReference('J1').Pads() if pad.GetNumber()
    }


def build_board(folder, contacts, profile):
    source = BOARD.read_text(encoding='utf-8')
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (NAME + '.kicad_pcb')
    parts = [
        '(kicad_pcb (version 20241229) (generator pcbnew) (generator_version "9.0")',
        feature(source, 'general'), '(paper "A4")',
        '(title_block (title "A3 edge plating and bevel coupon") (rev "C3"))',
        feature(source, 'layers'), f'(setup {feature(source, "stackup")} (pad_to_mask_clearance 0))',
    ]
    for pin in sorted(contacts):
        parts.append(f'(net {pin} "CONTACT_{pin:02d}")')
    for index, vertices in enumerate(profile):
        if len(vertices) == 3:
            start, mid, end = vertices
            shape = f'gr_arc (start {fmt(start)}) (mid {fmt(mid)}) (end {fmt(end)})'
        else:
            start, end = vertices
            shape = f'gr_line (start {fmt(start)}) (end {fmt(end)})'
        parts.append(f'({shape} (stroke (width .05) (type default)) (layer "Edge.Cuts") {uid(index)})')
    parts.extend([
        f'(gr_text "A3 C3 EDGE COUPON" (at 15 3) (layer "F.SilkS") {uid("title")}'
        ' (effects (font (size 1.25 1.25) (thickness .18))))',
        f'(gr_text "F.Cu / ODD CONTACTS" (at 15 5) (layer "F.SilkS") {uid("front")}'
        ' (effects (font (size .90 .90) (thickness .15))))',
        f'(gr_text "B.Cu / EVEN CONTACTS" (at 15 5) (layer "B.SilkS") {uid("back")}'
        ' (effects (font (size .90 .90) (thickness .15)) (justify mirror)))',
        f'(footprint "Coupon:A3_contact_edge" (layer "F.Cu") (at 0 0) {uid("J1")}'
        ' (attr board_only exclude_from_bom exclude_from_pos_files)'
        f' (property "Reference" "J1" (at 0 0) (layer "F.Fab") (hide yes) {uid("J1-ref")}'
        ' (effects (font (size 1 1) (thickness .15))))',
    ])
    for pin, (face, at, size) in sorted(contacts.items()):
        parts.append(
            f'(pad "{pin}" connect rect (at {fmt(at)}) (size {fmt(size)})'
            f' (layers "{face}.Cu" "{face}.Mask") (solder_mask_margin 0)'
            f' (net {pin} "CONTACT_{pin:02d}") {uid(f"pad-{pin}")})')
    parts.extend([')', ')', ''])
    path.write_text('\n'.join(parts), encoding='utf-8', newline='\n')
    template = ROOT / 'hardware/a3_c2_via_coupon/A3-C2-via-coupon.kicad_pro'
    project = json.loads(template.read_bytes())
    project['meta']['filename'] = path.with_suffix('.kicad_pro').name
    path.with_suffix('.kicad_pro').write_text(json.dumps(project, indent=2) + '\n', encoding='utf-8')
    # Real mating fingers start 0.15 mm from the insertion datum.
    path.with_suffix('.kicad_dru').write_text(
        '(version 1)\n(rule "Mini Card coupon mating fingers"\n'
        '  (condition "A.Type == \'Pad\' && A.memberOfFootprint(\'J1\')")\n'
        '  (constraint edge_clearance (min 0.15mm)))\n', encoding='utf-8')
    return path


def gerber(directory, layer):
    return GerberFile.open(directory / f'{NAME}-{layer}.gbr')


def artwork_contacts(plot, origin, *, designators):
    result = {}
    for item in plot.objects:
        if not isinstance(item, Flash):
            continue
        pin = item.attrs.get('.P', ())
        flash = item.converted(MM)
        x, y = rounded(flash.x - origin[0], -flash.y - origin[1])
        if designators and (not pin or pin[0] != 'J1'):
            continue
        if not 0 < x < SIZE[0] or not 12.4 < y < 14.9:
            continue
        key = int(pin[1]) if designators else (x, y)
        assert key not in result
        result[key] = (x, y, *rounded(flash.aperture.w, flash.aperture.h))
    return result


def check_profile(plot, profile, origin=(0, 0)):
    def point(x, y):
        return rounded(x - origin[0], -y - origin[1])

    arcs = {}
    lines = set()
    for item in plot.objects:
        assert isinstance(item, (Line, Arc))
        obj = item.converted(MM)
        start, end = point(obj.x1, obj.y1), point(obj.x2, obj.y2)
        if (min(start[1], end[1]) < 0 or max(start[1], end[1]) == 0):
            continue
        key = frozenset((start, end))
        if isinstance(item, Arc):
            arcs[key] = (point(*obj.center), obj.clockwise)
        else:
            lines.add(key)
    expected_lines = {frozenset(vertices) for vertices in profile if len(vertices) == 2
                      and min(v[1] for v in vertices) > 0}
    expected_arcs = {frozenset((vertices[0], vertices[-1])) for vertices in profile if len(vertices) == 3}
    assert expected_lines == {line for line in lines if min(v[1] for v in line) > 0}
    assert expected_arcs == arcs.keys()
    return arcs


def check_cam(cam, contacts, profile):
    edge = gerber(cam, 'Edge_Cuts')
    assert edge.bounding_box(unit=MM) == ((-.025,-15.025),(30.025,.025))
    assert len(edge.objects) == len(profile)
    with TemporaryDirectory() as folder, ZipFile(PRODUCT_RFQ) as source:
        def from_product(layer):
            name = f'x61_accel-{layer}.gbr'
            path = Path(folder) / name
            path.write_bytes(source.read('CAM/' + name))
            return GerberFile.open(path)

        coupon_arcs = check_profile(edge, profile)
        product_arcs = check_profile(from_product('Edge_Cuts'), profile, ORIGIN)
        center_error = max(dist(coupon_arcs[key][0], product_arcs[key][0]) for key in coupon_arcs)
        # KiCad reconstructs the arc center after translating the rounded midpoint.
        assert center_error < .001
        assert all(coupon_arcs[key][1] == product_arcs[key][1] for key in coupon_arcs)
        for face in FACES:
            by_pin = {pin: (*pos, *size) for pin, (side, pos, size) in contacts.items() if side == face}
            assert len(by_pin) == 26
            key = face + '_Cu'
            copper = gerber(cam, key)
            assert len(copper.objects) == 26
            assert artwork_contacts(copper, (0, 0), designators=True) == by_pin
            assert artwork_contacts(from_product(key), ORIGIN, designators=True) == by_pin
            key = face + '_Mask'
            mask = gerber(cam, key)
            assert len(mask.objects) == 26
            assert set(artwork_contacts(mask, (0, 0), designators=False).values()) == set(by_pin.values())
            assert set(artwork_contacts(from_product(key), ORIGIN, designators=False).values()) == set(by_pin.values())
            assert not gerber(cam, face + '_Paste').objects
    for layer in COPPER[1:-1]:
        assert not gerber(cam, layer.replace('.', '_')).objects
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        drills = {
            kind: len(ExcellonFile.open(cam / f'{NAME}-{kind}.drl').objects)
            for kind in ('PTH', 'NPTH')
        }
    assert sum(drills.values()) == 0
    ipc = (cam / (NAME + '.ipc')).read_text(encoding='ascii')
    assert 'P  UNITS CUST 0' in ipc and ipc.splitlines()[-1] == '999'
    points = {}
    for line in ipc.splitlines():
        if not line.startswith('327'):
            continue
        match = re.fullmatch(
            r'327CONTACT_(\d+) +J1 +-(\d+) +A(01|08)X([+-]\d+)Y([+-]\d+)X\d+Y\d+R\d+S[12]', line)
        assert match, line
        net, pin, layer, x, y = map(int, match.groups())
        assert net == pin and pin not in points
        points[pin] = ('F' if layer == 1 else 'B', (x * .00254, -y * .00254))
    assert points.keys() == contacts.keys()
    assert all(points[pin][0] == face and dist(points[pin][1], at) <= .002 for pin, (face, at, _) in contacts.items())
    return {
        'coupon_outline_mm': SIZE,
        'product_kicad_xy_of_coupon_origin_mm': ORIGIN,
        'matched_product_contacts': 52, 'individual_mask_apertures': 52,
        'matched_product_insertion_profile_arcs': 3, 'key_width_mm': 1.5,
        'maximum_gerber_arc_center_difference_mm': round(center_error, 6),
        'key_depth_mm': 4.0, 'key_radius_mm': .75,
        'isolated_ipcd356_contact_nets': len(points), 'plated_contact_thickness_mm': [.90, 1.10],
        'finish': {'hard_au_min_microinch': 30, 'ni_min_microinch': 120},
        'inspection_contact_numbers': sorted(SAMPLES), 'drilled_holes': drills,
        'paste_apertures': 0, 'inner_copper_features': 0, 'drc': 0,
    }


def review_image(cam, contacts, target):
    def face_svg(face, y):
        colors = {'Cu': '#d1a259', 'Mask': '#f7d278', 'Silkscreen': '#e9e9e9', 'Cuts': '#a8c5cb'}
        layers = [face + '_Cu', face + '_Mask', 'Edge_Cuts']
        if face == 'F':
            layers.append('F_Silkscreen')
        graphics = ''.join(str(Tag('g', list(gerber(cam, layer).svg_objects(
            fg=colors[layer.split('_')[1]], bg='#172e38')))) for layer in layers)
        marks = []
        for pin in sorted(SAMPLES):
            side, (x, _), _ = contacts[pin]
            if side == face:
                x = 55 + x * 22
                marks.append(f'<path d="M{x:.1f} {y+239}v19" stroke="#86d8ef" stroke-width="1.5"/>'
                             f'<text x="{x:.1f}" y="{y+230}" style="fill:#86d8ef;font-size:14px"'
                             f' text-anchor="middle">{pin}</text>')
        return f'<g transform="translate(55 {y + 7}) scale(22 -22)">{graphics}</g>{"".join(marks)}'

    drawing = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1190" height="928" viewBox="0 0 1190 928">
<title>A3 C3 keyed edge process coupon</title>
<desc>Top and bottom artwork in shared coordinates for keyed bevel, gold thickness and isolation inspection.</desc>
<rect width="1190" height="928" fill="#edf2f5"/>
<style>text{{fill:#183546;font:20px "Segoe UI",Arial,sans-serif}}.title{{font-size:32px;font-weight:700}}.head{{font-size:25px;font-weight:700}}</style>
<text x="48" y="58" class="title">A3 C3 · Keyed edge process coupon</text>
<text x="48" y="91">30.00 × 15.00 mm · Same eight-layer panel as the accelerator</text>
<rect x="48" y="130" width="676" height="344" rx="6" fill="#172e38"/>
<rect x="48" y="524" width="676" height="344" rx="6" fill="#172e38"/>
{face_svg('F',130)}{face_svg('B',524)}
<text x="758" y="160" class="head">F.Cu · odd contacts</text>
<text x="758" y="200">Sample pins 1, 15, 17 and 51</text>
<text x="758" y="249">Key width 1.50 ±0.10 mm</text>
<text x="758" y="282">Depth 4.00 ±0.10 mm, full radius</text>
<text x="758" y="331">45° ±7° bevel on each face</text>
<text x="758" y="364">Bevel run 0.15 ±0.05 mm</text>
<text x="758" y="397">Finished contact setback ≤0.25 mm</text>
<text x="758" y="554" class="head">B.Cu · even contacts</text>
<text x="758" y="594">Sample pins 2, 16, 18 and 52</text>
<text x="758" y="643">Finished thickness 0.90–1.10 mm</text>
<text x="758" y="676">Hard Au ≥30 µin over Ni ≥120 µin</text>
<text x="758" y="725">52 electrically isolated contacts</text>
<text x="758" y="758">4 inspection points per face</text>
<text x="758" y="817">Both faces use the top-side coordinates.</text>
<text x="758" y="850">Artwork imported from Gerber.</text>
</svg>'''
    target.write_bytes(svg_to_bytes(svg_string=drawing))


def build(output, cli):
    product = pcb.LoadBoard(str(BOARD))
    contacts = product_contacts(product)
    assert set(contacts) == set(range(1, 53))
    profile = outline_shapes(product)
    board = build_board(output / 'KiCad', contacts, profile)
    cam, checks, preview = (output / name for name in ('CAM', 'Checks', 'Preview'))
    for directory in (cam, checks, preview):
        directory.mkdir(exist_ok=True)

    def run(*args):
        subprocess.run([str(cli), *map(str, args), str(board)], check=True)

    drc_path = checks / 'C3-DRC.json'
    run('pcb', 'drc', '--severity-all', '--exit-code-violations', '--format', 'json', '-o', drc_path)
    drc = json.loads(drc_path.read_bytes())
    assert not drc['violations'] and not drc['unconnected_items']
    layers = COPPER + ['F.Mask', 'B.Mask', 'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts']
    run('pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', ','.join(layers), '--precision', '6',
        '-o', str(cam) + '/')
    run('pcb', 'export', 'ipcd356', '-o', cam / (NAME + '.ipc'))
    run('pcb', 'export', 'drill', '--excellon-separate-th', '-o', str(cam) + '/')
    facts = check_cam(cam, contacts, profile)
    (checks / 'C3-geometry.json').write_text(json.dumps(facts, indent=2) + '\n', encoding='utf-8')
    with (checks / 'C3-contact-datums.csv').open('w', encoding='utf-8', newline='') as out:
        rows = csv.writer(out, lineterminator='\n')
        rows.writerow(('Pin', 'Face', 'CAM X mm', 'CAM Y center mm', 'CAM Y leading edge mm',
                       'CAM Y nominal copper tip mm', 'Bank endpoint sample'))
        for pin, (face, (x, y), (_, length)) in sorted(contacts.items()):
            rows.writerow((pin, face, x, -y, -SIZE[1], round(-y - length / 2, 6), 'yes' if pin in SAMPLES else ''))
    review_image(cam, contacts, preview / 'C3-edge-cam.png')
    run('pcb', 'export', 'step', '--board-only', '-f', '-o', preview / 'C3-board.step')
    output_file = output / (NAME + '.zip')
    with ZipFile(output_file, 'w', ZIP_DEFLATED) as archive:
        archive.write(GUIDE, 'START-HERE.md')
        for directory in (board.parent, cam, checks, preview):
            for p in sorted(directory.iterdir()):
                if p.suffix in ('.kicad_pcb', '.kicad_pro', '.kicad_dru', '.gbr', '.gbrjob', '.drl',
                                '.ipc', '.json', '.csv', '.png', '.step'):
                    archive.write(p, p.relative_to(output).as_posix())
    with ZipFile(output_file) as archive:
        assert archive.testzip() is None
    print(json.dumps(facts, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kicad-cli', type=Path, required=True)
    args = parser.parse_args()
    build(args.output.resolve(), args.kicad_cli.resolve())
