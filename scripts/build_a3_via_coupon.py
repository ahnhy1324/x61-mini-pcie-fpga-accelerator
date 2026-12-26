"""Build and verify the A3 C2 panel microsection coupon for the RFQ."""

import argparse
import csv
from collections import Counter, defaultdict
from io import StringIO
import json
from math import dist, hypot
from pathlib import Path
import subprocess
import sys
from uuid import NAMESPACE_URL, uuid5
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))

from gerbonara import ExcellonFile, GerberFile
from gerbonara.apertures import CircleAperture
from gerbonara.graphic_objects import Arc, Flash, Line
from gerbonara.utils import MM, Tag
from resvg_py import svg_to_bytes

from sync_card_metadata import _expression


BOARD = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
RFQ = ROOT / 'review/a3-tps3898-cam-assembly-rfq.zip'
NAME = 'A3-C2-via-coupon'
SIZE = (25, 15)
COPPER = ['F.Cu', *(f'In{i}.Cu' for i in range(1, 7)), 'B.Cu']
COLUMNS = (6, 8, 10, 12)
TOOL_ADD_MM = .040
WEB_SCREEN_MM = .2794
# Actual product Excellon coordinates, in CAM convention. H and V use the
# same geometry; V rotates the two-center axis by 90 degrees on the panel.
PRODUCT_PAIRS = (
    ('W20', ((105.190, -78.975), (105.706, -78.835)), (.20, .20), (.40, .40)),
    ('W15', ((121.395, -84.155), (121.910, -84.190)), (.15, .20), (.39, .40)),
)
# Label, nominal finished bore, outer land, inner land, resin fill and copper cap.
ROWS = (
    ('P15', .15, .35, .35, False),
    ('P20', .20, .40, .40, False),
    ('C15', .15, .35, .35, True),
    ('C20', .20, .40, .40, True),
    ('M15', .15, .35, .386, True),
    ('M20', .20, .40, .436, True),
)


def uid(key):
    return uuid5(NAMESPACE_URL, f'{NAME}/{key}')


def xy(vector):
    return round(pcb.ToMM(vector.x), 6), round(pcb.ToMM(vector.y), 6)


def coupon_sites():
    return [(case, x, 2.5 + row * 2, bore, outer, inner, capped)
            for row, (case, bore, outer, inner, capped) in enumerate(ROWS) for x in COLUMNS]


def paired_samples():
    for row, (name, centers, bores, lands) in enumerate(PRODUCT_PAIRS):
        (ax, ay), (bx, by) = centers
        dx, dy = bx - ax, ay - by
        for direction, origin in (('H', (18, 4.2 + row*6)), ('V', (22, 4.2 + row*6))):
            yield f'{name}-{direction}', centers, bores, lands, direction, origin, (dx, dy)


def placed(origin, direction, x, y):
    if direction == 'V':
        x, y = -y, x
    return round(origin[0] + x, 6), round(origin[1] + y, 6)


def sample_centers(direction, origin, delta):
    return (origin, placed(origin, direction, *delta))


def pair_sites():
    return [(sample, x, y, bore, land, land, False)
            for sample, _, bores, lands, direction, origin, delta in paired_samples()
            for (x, y), bore, land in zip(sample_centers(direction, origin, delta), bores, lands)]


def drill_geometry(plot):
    return Counter((round(f.x, 6), round(f.y, 6), round(f.tool.diameter, 6))
                   for f in (obj.converted(MM) for obj in plot.objects if isinstance(obj, Flash)))


def source_population(source, zip_path, drill_report=None):
    """Count exact board via padstacks by fill treatment and retain sample locations."""
    with ZipFile(zip_path) as archive:
        rows = csv.DictReader(StringIO(archive.read('CAM/A3-via-in-pad.csv').decode('utf-8')))
        filled = {(float(r['CAD X mm']), float(r['CAD Y mm'])): r['SMT lands'] for r in rows}
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
            member = 'CAM/x61_accel-PTH.drl' if drill_report else 'CAM/REVIEW_ONLY_x61_accel-PTH.drl'
            drills = drill_geometry(ExcellonFile.from_string(archive.read(member).decode('ascii')))
        envelope = json.loads(drill_report.read_bytes() if drill_report else
                              archive.read('Checks/A3-TPS3898-drill-envelope.json'))
    scenario = next(row for row in envelope['scenarios'] if row['tool_diameter_mm'] == .19)
    limiting = (scenario['whole_board_both_via_classes'], scenario['hole_spacing']['both_via_classes'])
    board = pcb.LoadBoard(str(source))
    layer_ids = board.GetEnabledLayers().CuStack()
    groups = defaultdict(list)
    for via in board.GetTracks():
        if not isinstance(via, pcb.PCB_VIA):
            continue
        coord = xy(via.GetPosition())
        signature = (coord in filled, pcb.ToMM(via.GetDrillValue()),
                     tuple(pcb.ToMM(via.GetWidth(layer)) for layer in layer_ids))
        groups[signature].append((coord, via.GetNetname(), filled.get(coord)))
    assert sum(map(len, groups.values())) == 650
    assert sum(len(v) for k, v in groups.items() if k[0]) == len(filled)
    assert len(filled) == (166 if drill_report else 168)
    result = {}
    for case, bore, outer, inner, capped in ROWS:
        dimensions = (outer, *[inner] * 6, outer)
        matches = sorted(groups.get((capped, bore, dimensions), ()))
        exact_count = len(matches)
        if not matches and capped and drill_report:
            # A coupon with rings no greater than the product's is a
            # conservative section witness. Keep the actual stack in the
            # inspection record and choose the nearest larger dimensions.
            examples = [(widths, group) for (cap, hole, widths), group in groups.items()
                        if cap and hole == bore and min(widths[1:-1]) >= inner
                        and min(widths[0], widths[-1]) >= outer]
            if examples:
                dimensions, group = min(examples, key=lambda row: (sum(row[0]), row[0]))
                matches = sorted(group)
        assert matches, case
        coord, net, lands = matches[0]
        result[case] = {'matched_product_vias': exact_count, 'example_kicad_xy_mm': coord,
                        'example_net': net, 'example_land_overlap': lands}
        if not exact_count:
            result[case].update(example_product_lands_mm=dimensions, conservative_coupon_padstack=True)
    product_pairs = {}
    for (name, centers, bores, lands), finding in zip(PRODUCT_PAIRS, limiting, strict=True):
        assert centers == tuple(map(tuple, finding['limiting_excellon_pair_mm']))
        members = []
        for (x, y), bore, land in zip(centers, bores, lands):
            assert drills[x, y, bore] == 1
            matches = [(coord, net) for coord, net, _ in groups[False, bore, (land,) * 8]
                       if dist(coord, (x, -y)) <= .001]
            assert len(matches) == 1, (name, (x, y), matches)
            members.extend(matches)
        assert members[0][1] == members[1][1]
        tools = [round(bore + TOOL_ADD_MM, 3) for bore in bores]
        gap = dist(*centers) - sum(tools)/2
        assert round(gap, 6) == finding['minimum_hole_gap_mm']
        assert gap >= WEB_SCREEN_MM
        product_pairs[name] = {
            'product_same_net': members[0][1], 'product_CAM_mm': centers,
            'product_KiCad_mm': [pt for pt, _ in members], 'coupon_CAM_mm': {},
            'design_bores_mm': bores, 'lands_all_layers_mm': lands,
            'illustrative_tools_mm': tools, 'illustrative_tool_edge_gap_mm': round(gap, 6),
            'illustrative_margin_to_11_mil_mm': round(gap - WEB_SCREEN_MM, 6),
        }
    for sample, centers, _, _, direction, origin, delta in paired_samples():
        points = sample_centers(direction, origin, delta)
        assert abs(dist(*points) - dist(*centers)) < .000001
        product_pairs[sample.split('-')[0]]['coupon_CAM_mm'][sample] = [(x, -y) for x, y in points]
    return result, product_pairs


def probe(at, net, case, key, reference):
    x, y = at
    return (f'(footprint "Coupon:probe" (layer "F.Cu") (at {x:g} {y:g})'
            f' (uuid "{uid(key+"probe")}") (attr board_only exclude_from_bom exclude_from_pos_files)'
            f' (property "Reference" "{reference}" (at 0 0 0) (layer "F.Fab")'
            ' (hide yes) (effects (font (size .8 .8) (thickness .13))))'
            f' (pad "1" smd circle (at 0 0) (size .30 .30) (layers "F.Cu" "F.Mask")'
            f' (net {net} "{case}") (uuid "{uid(key+"probe-pad")}")))')


def segment(start, end, layer, net, key):
    sx, sy = start
    ex, ey = end
    return (f'(segment (start {sx:g} {sy:g}) (end {ex:g} {ey:g}) (width .10)'
            f' (layer "{layer}") (net {net}) (uuid "{uid(key)}"))')


def add_pair(parts, net, sample, bores, lands, direction, origin, delta):
    dx, dy = delta
    bus_y = max(0, dy) + .80
    branches = []
    for site, ((lx, ly), bore, land, sign) in enumerate(
            zip(((0, 0), delta), bores, lands, (-1, 1)), 1):
        key = f'{sample}-{site}'
        center = placed(origin, direction, lx, ly)
        x, y = center
        widths = land if isinstance(land, (list, tuple)) else [land] * len(COPPER)
        assert len(widths) == len(COPPER)
        stack = ''
        if len(set(widths)) > 1:
            stack = '(padstack (mode custom) ' + ' '.join(
                f'(layer "{layer}" (size {diameter}))'
                for layer, diameter in zip(COPPER[1:], widths[1:], strict=True)) + ')'
        parts.append(f'(via (at {x:g} {y:g}) (size {widths[0]}) (drill {bore}) (tenting none){stack}'
                     f' (layers "F.Cu" "B.Cu") (net {net}) (uuid "{uid(key)}"))')
        tip = placed(origin, direction, lx + sign*.38, ly - .38)
        bend = placed(origin, direction, lx + sign*.32, ly + .32)
        branch = placed(origin, direction, lx + sign*.32, bus_y)
        parts.extend((segment(center, tip, 'F.Cu', net, key+'escape'),
                      probe(tip, net, sample, key, f'TP-{key}'),
                      segment(center, bend, 'B.Cu', net, key+'bend'),
                      segment(bend, branch, 'B.Cu', net, key+'branch')))
        branches.append(branch)
    parts.append(segment(branches[0], branches[1], 'B.Cu', net, sample+'bus'))


def feature(text, head):
    return _expression(text, text.index('(' + head))


def build_design(folder, source):
    data = source.read_text(encoding='utf-8')
    stack = feature(data, 'stackup').replace(
        'Hard gold edge; body finish per manufacturing drawing',
        'Use the A3 production panel body finish')
    parts = [
        '(kicad_pcb (version 20241229) (generator pcbnew) (generator_version "9.0")',
        feature(data, 'general'), '(paper "A4")',
        '(title_block (title "A3 panel microsection coupon") (rev "C2"))',
        feature(data, 'layers'), f'(setup {stack} (pad_to_mask_clearance 0) (tenting front back))',
    ]
    for index, (case, *_) in enumerate(ROWS, 1):
        parts.append(f'(net {index} "{case}")')
    for index, (sample, *_) in enumerate(paired_samples(), len(ROWS) + 1):
        parts.append(f'(net {index} "{sample}")')
    width, height = SIZE
    parts.append(f'(gr_rect (start 0 0) (end {width} {height}) (stroke (width .05) (type default))'
                 f' (fill no) (layer "Edge.Cuts") (uuid "{uid("outline")}"))')

    def legend(text, x, y):
        return (f'(gr_text "{text}" (at {x} {y}) (layer "F.SilkS") (uuid "{uid(text)}")'
                f' (effects (font (size .8 .8) (thickness .13))))')

    parts.extend([legend('A3 C2 VIA SECTIONS', 8, 1), legend('OPEN P   CAP C/M', 8, 14)])
    for row, (case, bore, outer, inner, capped) in enumerate(ROWS, 1):
        y = .5 + row * 2
        parts.append(legend(case, 2.7, y))
        for x in COLUMNS:
            key = f'{case}-{x}'
            padstack = ('(padstack (mode custom) ' + ' '.join(
                f'(layer "In{i}.Cu" (size {inner}))' for i in range(1, 7))
                + f' (layer "B.Cu" (size {outer})))') if outer != inner else ''
            # Open bores have both via tents lifted. For cap cases, independent
            # graphics define the 0.30 mm top inspection opening.
            tents = '(tenting front back)' if capped else '(tenting none)'
            parts.append(f'(via (at {x} {y}) (size {outer}) (drill {bore}) {tents} {padstack}'
                         f' (layers "F.Cu" "B.Cu") (net {row}) (uuid "{uid(key)}"))')
            if capped:
                parts.append(f'(gr_circle (center {x} {y}) (end {x + .15:.3f} {y})'
                             f' (stroke (width 0) (type default)) (fill yes)'
                             f' (layer "F.Mask") (uuid "{uid(key+"mask")}"))')
            # Only the back side connects the row. Enter diagonally so a section
            # through either centerline measures the circular land.
            bend = (x+.6, y+.6)
            tip = (x+.3, y-.3)
            parts.extend((segment((x, y), bend, 'B.Cu', row, key+'branch'),
                          segment((x, y), tip, 'F.Cu', row, key+'test-escape'),
                          probe(tip, row, case, key, f'TP{row}{x}')))
        for left, right in zip(COLUMNS, COLUMNS[1:]):
            parts.append(f'(segment (start {left+.6:g} {y+.6:g}) (end {right+.6:g} {y+.6:g})'
                         f' (width .10) (layer "B.Cu") (net {row}) (uuid "{uid(f"{case}-{left}-bus")}"))')
    for index, (sample, _, bores, lands, direction, origin, delta) in enumerate(
            paired_samples(), len(ROWS) + 1):
        label_x, label_y = origin
        label_x += -.20 if direction == 'H' else .20
        parts.append(legend(sample, label_x, label_y - 1.6))
        add_pair(parts, index, sample, bores, lands, direction, origin, delta)
    folder.mkdir(parents=True, exist_ok=True)
    board_path = folder / (NAME + '.kicad_pcb')
    board_path.write_text('\n'.join(parts + [')', '']), encoding='utf-8', newline='\n')
    template = ROOT / 'hardware/a3_c1_mask_coupon/A3-C1-mask-coupon.kicad_pro'
    project = json.loads(template.read_bytes())
    project['meta']['filename'] = NAME + '.kicad_pro'
    board_path.with_suffix('.kicad_pro').write_text(
        json.dumps(project, indent=2) + '\n', encoding='utf-8', newline='\n')
    return board_path


def circles(layer, via_only=False):
    rows = Counter()
    for obj in layer.objects:
        if not isinstance(obj, Flash) or not isinstance(obj.aperture, CircleAperture):
            continue
        if via_only and dict(obj.aperture.attrs or ()).get('.AperFunction') != ('ViaPad',):
            continue
        flash = obj.converted(MM)
        rows[(round(flash.x, 6), round(-flash.y, 6), round(flash.aperture.diameter, 6))] += 1
    return rows


def check_cam(cam, sites):
    def gerber(layer):
        return GerberFile.open(cam / f'{NAME}-{layer}.gbr')

    for number, layer in enumerate(COPPER, 1):
        plot = gerber(layer.replace('.', '_'))
        assert plot.file_attrs['.FileFunction'][:2] == ('Copper', f'L{number}')
        assert circles(plot, via_only=True) == Counter(
            (x, y, outer if number in (1, 8) else inner) for _, x, y, _, outer, inner, _ in sites)
    edge = gerber('Edge_Cuts')
    assert edge.bounding_box(unit=MM) == ((-.025, -SIZE[1]-.025), (SIZE[0]+.025, .025))
    corners = {(0, 0), (0, SIZE[1]), SIZE, (SIZE[0], 0)}
    lines = [obj.converted(MM) for obj in edge.objects if isinstance(obj, Line)]
    assert len(lines) == 4 and Counter(
        pt for line in lines for pt in ((line.x1, -line.y1), (line.x2, -line.y2))) == Counter(
            {corner: 2 for corner in corners})
    front = gerber('F_Mask')
    back = gerber('B_Mask')
    open_bores = Counter((x, y, outer) for _, x, y, _, outer, _, capped in sites if not capped)
    probes = Counter((round(x+.3, 6), round(y-.3, 6), .30) for _, x, y, *_ in coupon_sites())
    for _, _, _, _, direction, origin, delta in paired_samples():
        probes[(*placed(origin, direction, -.38, -.38), .30)] += 1
        probes[(*placed(origin, direction, delta[0]+.38, delta[1]-.38), .30)] += 1
    assert circles(front) == open_bores + probes
    assert circles(back) == open_bores
    cap_apertures = Counter()
    for obj in front.objects:
        if not isinstance(obj, Arc):
            continue
        arc = obj.converted(MM)
        # KiCad plots a filled circle as two arcs with a radius and stroke
        # width that sum to the intended aperture.
        cx, cy = arc.center
        radius = ((arc.x1-cx)**2 + (arc.y1-cy)**2)**.5
        cap_apertures[(round(cx, 6), round(-cy, 6),
                       round(2*radius + arc.aperture.diameter, 6))] += 1
    assert cap_apertures == Counter({(x, y, .30): 2 for _, x, y, _, _, _, capped in sites if capped})
    for layer in ('F_Paste', 'B_Paste'):
        assert not gerber(layer).objects
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        pth = ExcellonFile.open(cam / f'{NAME}-PTH.drl')
        npth = ExcellonFile.open(cam / f'{NAME}-NPTH.drl')
    assert not npth.objects
    assert all(isinstance(obj, Flash) for obj in pth.objects)
    drills = drill_geometry(pth)
    assert drills == Counter((x, -y, bore) for _, x, y, bore, _, _, _ in sites)
    for sample, source, bores, _, direction, origin, delta in paired_samples():
        (ax, ay), (bx, by) = sample_centers(direction, origin, delta)
        assert all(drills[x, -y, bore] == 1
                   for (x, y), bore in zip(((ax, ay), (bx, by)), bores)), sample
        assert abs(dist((ax, ay), (bx, by)) - dist(*source)) < .000001, sample
    return {'gerber_layers': 15, 'layer_via_centers': len(sites) * len(COPPER),
            'pth': len(pth.objects), 'npth': 0, 'paste_apertures': 0}


def csv_rows(sites, fill_only):
    output = StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['Row', 'CAD X mm', 'CAD Y mm', 'CAM X mm', 'CAM Y mm',
                     'Design bore mm', 'Outer flash mm', 'Inner flash mm', 'Operation'])
    for case, x, y, bore, outer, inner, capped in sites:
        if capped or not fill_only:
            writer.writerow([case, x, y, x, -y, bore, outer, inner,
                             'Type VII nonconductive fill and both-face copper cap' if capped else 'PTH open bore'])
    return output.getvalue().encode('utf-8')


def pair_measurement_sheet(pairs):
    output = StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n')
    design_columns = [
        'Sample', 'Hole A CAM X mm', 'Hole A CAM Y mm', 'Hole B CAM X mm', 'Hole B CAM Y mm',
        'CAD bore A mm', 'CAD bore B mm', 'Example tools A / B mm', 'Example tool edge gap mm',
    ]
    result_columns = [
        'Panel lot / coupon ID', 'Panel orientation / position', 'Actual tool A mm', 'Actual tool B mm',
        'Cut offset A mm', 'Cut offset B mm', 'Measured bore A mm', 'Measured bore B mm',
        'Min wall Cu A um', 'Min wall Cu B um', 'Min dielectric web mm', 'Web limit mm',
        'Measurement uncertainty mm', 'Image / layer report IDs', 'Result / exceptions',
    ]
    writer.writerow(design_columns + result_columns)
    for pair in pairs.values():
        for sample, (a, b) in pair['coupon_CAM_mm'].items():
            writer.writerow([sample, *a, *b, *pair['design_bores_mm'],
                             ' / '.join(f'{d:.3f}' for d in pair['illustrative_tools_mm']),
                             pair['illustrative_tool_edge_gap_mm'], *[''] * len(result_columns)])
    return output.getvalue().encode('utf-8')


def render_section_map(cam, preview, pairs):
    """Render the imported plots and mark the centerlines specified in the CSV."""
    def artwork(layer, color):
        plot = GerberFile.open(cam / f'{NAME}-{layer}.gbr')
        return str(Tag('g', list(plot.svg_objects(fg=color, bg='#172831'))))

    axis = ''.join(f'<path d="M4 {2.5+row*2}H13.4"/>' for row in range(len(ROWS)))
    axis += '<path d="M10 1.8V13.25"/>'
    for pair in pairs.values():
        for (ax, ay), (bx, by) in pair['coupon_CAM_mm'].values():
            dx, dy = bx - ax, ay - by
            extension = .60 / hypot(dx, dy)
            axis += (f'<path d="M{ax-dx*extension:.4f} {-ay-dy*extension:.4f} '
                     f'L{bx+dx*extension:.4f} {-by+dy*extension:.4f}"/>')
    text = ''.join(f'<text x="985" y="{195+i*32}">{label}: {bore:.3f} / {outer:.3f} / {inner:.3f}</text>'
                   for i, (label, bore, outer, inner, _) in enumerate(ROWS))
    labels = ''.join(f'<text x="985" y="{475+i*33}">{name}: {pair["illustrative_tool_edge_gap_mm"]:.6f} mm</text>'
                     for i, (name, pair) in enumerate(pairs.items()))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1430" height="715" viewBox="0 0 1430 715">
<rect width="1430" height="715" fill="#eff3f3"/>
<style>text{{font:19px "Segoe UI",sans-serif;fill:#1e3340}}.title{{font-size:30px;font-weight:bold}}</style>
<text class="title" x="45" y="56">A3 C2 &#183; Via microsection coupon</text>
<text x="45" y="91">25.00 &#215; 15.00 mm &#183; Eight copper layers &#183; Same panel as A3</text>
<rect x="45" y="118" width="900" height="540" fill="#172831"/>
<g transform="translate(45 118) scale(36 -36)">
 {artwork('F_Cu','#c8804b')}{artwork('F_Mask','#dec293')}{artwork('F_Silkscreen','#fff')}
 {artwork('Edge_Cuts','#89aaa7')}
</g>
<g transform="translate(45 118) scale(36)" fill="none" stroke="#65def3" stroke-width=".024" stroke-dasharray=".14 .09">{axis}</g>
<text x="985" y="150" style="font-weight:bold">Bore / outer land / inner land (mm)</text>
{text}
<text x="985" y="389">P = open plated through hole</text>
<text x="985" y="420">C / M = resin fill and both-face copper cap</text>
{labels}
<text x="985" y="541">Tool edge gaps estimated with +40 &#181;m tools</text>
<text x="985" y="572">H = product axis; V = axis rotated 90&#176;</text>
<text x="985" y="617">Cyan lines = nominal section planes</text>
<text x="985" y="648">Artwork = Gerber readback, top face</text>
</svg>'''
    (preview / 'C2-section-map.png').write_bytes(svg_to_bytes(svg_string=svg))


def build(output, cli):
    confirmed, pairs = source_population(BOARD, RFQ)
    board = build_design(output / 'KiCad', BOARD)
    cam = output / 'CAM'
    cam.mkdir(exist_ok=True)
    layers = COPPER + ['F.Mask', 'B.Mask', 'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts']

    def run(*args):
        subprocess.run([str(cli), *args, str(board)], check=True)

    checks = output / 'Checks'
    checks.mkdir(exist_ok=True)
    drc = checks / 'C2-DRC.json'
    run('pcb', 'drc', '--severity-all', '--all-track-errors', '--exit-code-violations',
        '--format', 'json', '-o', str(drc))
    report = json.loads(drc.read_bytes())
    assert not report['violations'] and not report['unconnected_items']
    run('pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', ','.join(layers),
        '--precision', '6', '-o', str(cam) + '/')
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm',
        '--excellon-separate-th', '-o', str(cam) + '/')
    sites = coupon_sites() + pair_sites()
    facts = check_cam(cam, sites)
    capped = sum(site[-1] for site in sites)
    facts.update({'sample_rows': confirmed, 'paired_samples': pairs,
                  'open_vias': len(sites) - capped, 'type_vii': capped,
                  'outline_mm': SIZE, 'product_copper_layers': COPPER, 'drc': 0, 'unconnected_items': 0})
    (checks / 'C2-geometry.json').write_text(json.dumps(facts, indent=2) + '\n', encoding='utf-8')
    (checks / 'C2-section-datums.csv').write_bytes(csv_rows(sites, fill_only=False))
    (checks / 'C2-paired-web-measurement.csv').write_bytes(pair_measurement_sheet(pairs))
    (cam / 'C2-Type-VII.csv').write_bytes(csv_rows(sites, fill_only=True))
    preview = output / 'Preview'
    preview.mkdir(exist_ok=True)
    render_section_map(cam, preview, pairs)
    run('pcb', 'render', '--width', '1100', '--height', '900', '--side', 'top', '-o', str(preview / 'C2-top.png'))
    # This STEP shows nominal design bores. Material, caps, and barrel thickness are process measurements.
    run('pcb', 'export', 'step', '--board-only', '--cut-vias-in-body', '-f', '-o', str(preview / 'C2-board.step'))
    guide = ROOT / 'docs/manufacturing/a3-c2-via-microsection.md'
    package = output / 'A3-C2-via-coupon.zip'
    with ZipFile(package, 'w', ZIP_DEFLATED) as archive:
        archive.write(guide, 'START-HERE.md')
        for directory, suffixes in ((board.parent, {'.kicad_pcb', '.kicad_pro'}), (checks, {'.json', '.csv'}),
                                    (cam, {'.gbr', '.drl', '.gbrjob', '.csv'}), (preview, {'.png', '.step'})):
            for item in sorted(directory.iterdir()):
                if item.suffix in suffixes:
                    archive.write(item, item.relative_to(output).as_posix())
    with ZipFile(package) as archive:
        assert archive.testzip() is None
    print(json.dumps(facts, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kicad-cli', type=Path, required=True)
    args = parser.parse_args()
    build(args.output.resolve(), args.kicad_cli.resolve())
