"""Build an A3 NTC panel microsection coupon from the verified product CAM."""

import csv
from collections import Counter
from io import StringIO
import json
from math import dist, hypot
from pathlib import Path
import subprocess
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

from build_a3_via_coupon import (
    Arc, COPPER, ExcellonFile, Flash, GerberFile, Line, MM, ROOT, Tag, add_pair, circles,
    drill_geometry, feature, pair_measurement_sheet, placed, probe, sample_centers,
    segment, svg_to_bytes, uid, xy, pcb,
)


NAME = 'A3-NTC-C2-via-coupon'
SIZE = (25, 15)
COLUMNS = (6, 8, 10, 12)
ROW_LABELS = ('L15', 'R15', 'L20', 'R20', 'O15', 'O20')
LAYERS = COPPER + ['F.Mask', 'B.Mask', 'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts']


def records(data):
    return list(csv.DictReader(StringIO(data.decode('utf-8-sig'))))


def product_samples(native, files, drill):
    """Cross-check the risk locations in the CAD padstacks and independent CAM."""
    via_rows = records(files['CAM/A3-NTC-all-via-process.csv'])
    by_cam = {(float(row['CAM x mm']), float(row['CAM y mm'])): row for row in via_rows}
    by_cad = {xy(v.GetPosition()): (pcb.ToMM(v.GetDrillValue()), v.GetNetname(),
              [pcb.ToMM(v.GetWidth(layer)) for layer in native.GetEnabledLayers().CuStack()])
              for v in native.GetTracks() if isinstance(v, pcb.PCB_VIA)}
    filled = {(float(r['CAM X mm']), float(r['CAM Y mm'])): r['SMT lands'] or 'near ' + r['nearby openings']
              for r in records(files['CAM/A3-via-in-pad.csv'])}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        pth = drill_geometry(ExcellonFile.from_string(files['CAM/x61_accel-PTH.drl'].decode('ascii')))
    flashes = [circles(GerberFile.from_string(files[f'CAM/x61_accel-{layer.replace(".", "_")}.gbr']
                                             .decode('ascii')), via_only=True) for layer in COPPER]

    def verify(cam):
        row = by_cam[cam]
        cad = float(row['CAD x mm']), float(row['CAD y mm'])
        bore, net, widths = by_cad[cad]
        assert bore == float(row['design d mm']) and net == row['net']
        assert widths == [float(row[f'{layer} land mm']) for layer in COPPER]
        assert pth[(*cam, bore)] == 1
        assert all(layer[(*cad, width)] == 1 for layer, width in zip(flashes, widths, strict=True))
        assert (cam in filled) == (row['Type VII'] == 'True')
        return {'product_CAM_mm': cam, 'product_CAD_mm': cad, 'net': net, 'design_bore_mm': bore,
                'lands_mm': widths, 'product_SMT_land': filled.get(cam)}

    sections = records(files['Checks/A3-NTC-C2-section-samples.csv'])
    rows = {}
    for label, section in zip(ROW_LABELS[:4], sections, strict=True):
        cam = float(section['CAM x mm']), float(section['CAM y mm'])
        site = verify(cam)
        assert site['product_SMT_land'] == section['SMT lands']
        assert site['design_bore_mm'] == float(section['nominal bore mm'])
        limits = [name for name, land in zip(COPPER, site['lands_mm'], strict=True)
                  if land == min(site['lands_mm'])]
        assert section['limiting layer'] in limits
        rows[label] = dict(site, limiting_layer=section['limiting layer'], minimum_land_layers=limits, capped=True)
    for label, source in (('O15', 'L15'), ('O20', 'L20')):
        rows[label] = dict(rows[source], capped=False, control_for=source)

    case = next(row for row in drill['scenarios'] if row['tool_diameter_mm'] == .182)
    pairs = {}
    for label, geometry in [('W20', case['whole_board_both_via_classes']),
                            ('W15', case['hole_spacing']['both_via_classes'])]:
        centers = tuple(map(tuple, geometry['limiting_excellon_pair_mm']))
        a, b = map(verify, centers)
        assert a['net'] == b['net'] and not a['product_SMT_land'] and not b['product_SMT_land']
        assert all(len(set(site['lands_mm'])) == 1 for site in (a, b))
        bores = [site['design_bore_mm'] for site in (a, b)]
        tools = [round(bore + .032, 3) for bore in bores]
        gap = round(dist(*centers) - sum(tools)/2, 6)
        assert gap == geometry['minimum_hole_gap_mm']
        pairs[label] = {'product_CAM_mm': centers, 'product_same_net': a['net'],
                        'design_bores_mm': bores, 'lands_all_layers_mm': [a['lands_mm'][0], b['lands_mm'][0]],
                        'illustrative_tools_mm': tools, 'illustrative_tool_edge_gap_mm': gap,
                        'coupon_CAM_mm': {}}
    return rows, pairs


def make_board(folder, native_path, rows, pairs):
    data = native_path.read_text(encoding='utf-8')
    stack = feature(data, 'stackup').replace('Hard gold edge; body finish per manufacturing drawing',
                                            'Use the A3 production panel body finish')
    width, height = SIZE
    parts = ['(kicad_pcb (version 20241229) (generator pcbnew) (generator_version "9.0")',
             feature(data, 'general'), '(paper "A4")', feature(data, 'layers'),
             '(title_block (title "A3 NTC panel microsection coupon") (rev "C2"))',
             f'(setup {stack} (pad_to_mask_clearance 0) (tenting front back))']
    labels = [*rows, *(f'{label}-{axis}' for label in pairs for axis in ('H', 'V'))]
    net_ids = {label: index for index, label in enumerate(labels, 1)}
    parts.extend(f'(net {index} "{label}")' for label, index in net_ids.items())
    parts.append(f'(gr_rect (start 0 0) (end {width} {height}) (stroke (width .05) (type default))'
                 f' (fill no) (layer "Edge.Cuts") (uuid "{uid(NAME+"outline")}"))')

    def legend(label, x, y):
        parts.append(f'(gr_text "{label}" (at {x} {y}) (layer "F.SilkS") (uuid "{uid(label)}")'
                     ' (effects (font (size .8 .8) (thickness .13))))')

    legend('A3 NTC C2 VIA SECTIONS', 8, 1)
    legend('CAP L/R   OPEN O/W', 8, 14)
    sites, probes = [], Counter()
    for index, (label, sample) in enumerate(rows.items()):
        y = 2.5 + 2 * index
        legend(label, 2.7, y)
        net = net_ids[label]
        bore, lands, capped = (sample[key] for key in ('design_bore_mm', 'lands_mm', 'capped'))
        padstack = ''
        if len(set(lands)) > 1:
            padstack = '(padstack (mode custom) ' + ' '.join(
                f'(layer "{layer}" (size {land}))' for layer, land in zip(COPPER[1:], lands[1:], strict=True)) + ')'
        for x in COLUMNS:
            key = f'{NAME}-{label}-{x}'
            tenting = '(tenting front back)' if capped else '(tenting none)'
            parts.append(f'(via (at {x} {y}) (size {lands[0]}) (drill {bore}) {tenting} {padstack}'
                         f' (layers "F.Cu" "B.Cu") (net {net}) (uuid "{uid(key)}"))')
            if capped:
                parts.append(f'(gr_circle (center {x} {y}) (end {x+.15:.3f} {y}) (fill yes)'
                             f' (stroke (width 0) (type default)) (layer "F.Mask") (uuid "{uid(key+"mask")}"))')
            tip = round(x+.3, 6), round(y-.3, 6)
            parts.extend((segment((x, y), (x+.6, y+.6), 'B.Cu', net, key+'branch'),
                          segment((x, y), tip, 'F.Cu', net, key+'probe-link'),
                          probe(tip, net, label, key, f'TP{net}{x}')))
            probes[(*tip, .30)] += 1
            sites.append((label, x, y, bore, lands, capped))
        for left, right in zip(COLUMNS, COLUMNS[1:]):
            parts.append(segment((left+.6, y+.6), (right+.6, y+.6), 'B.Cu', net, f'{label}-{left}-bus'))

    for index, (label, pair) in enumerate(pairs.items()):
        (ax, ay), (bx, by) = pair['product_CAM_mm']
        delta = bx-ax, ay-by
        bores, lands = pair['design_bores_mm'], pair['lands_all_layers_mm']
        for axis, origin in (('H', (18, 4.2+index*6)), ('V', (22, 4.2+index*6))):
            name = f'{label}-{axis}'
            label_x = origin[0] + (-.20 if axis == 'H' else .20)
            legend(name, label_x, origin[1]-1.6)
            add_pair(parts, net_ids[name], name, bores, lands, axis, origin, delta)
            centers = sample_centers(axis, origin, delta)
            assert abs(dist(*centers) - dist(*pair['product_CAM_mm'])) < .000001
            pair['coupon_CAM_mm'][name] = [(x, -y) for x, y in centers]
            sites.extend((name, x, y, bore, [land]*8, False)
                         for (x, y), bore, land in zip(centers, bores, lands, strict=True))
            probes[(*placed(origin, axis, -.38, -.38), .30)] += 1
            probes[(*placed(origin, axis, delta[0]+.38, delta[1]-.38), .30)] += 1

    folder.mkdir()
    board = folder / f'{NAME}.kicad_pcb'
    board.write_text('\n'.join(parts+[')', '']), encoding='utf-8', newline='\n')
    project = json.loads((ROOT / 'hardware/a3_c1_mask_coupon/A3-C1-mask-coupon.kicad_pro').read_bytes())
    project['meta']['filename'] = f'{NAME}.kicad_pro'
    board.with_suffix('.kicad_pro').write_text(json.dumps(project, indent=2)+'\n', encoding='utf-8')
    return board, sites, probes


def verify_cam(cam, sites, probes):
    for index, layer in enumerate(COPPER):
        plot = cam[layer]
        assert plot.file_attrs['.FileFunction'][:2] == ('Copper', f'L{index+1}')
        assert circles(plot, via_only=True) == Counter((x, y, lands[index]) for _, x, y, _, lands, _ in sites)
    front, back = cam['F.Mask'], cam['B.Mask']
    assert circles(front) == probes + Counter((x, y, lands[0]) for _, x, y, _, lands, cap in sites if not cap)
    assert circles(back) == Counter((x, y, lands[-1]) for _, x, y, _, lands, cap in sites if not cap)
    apertures = Counter()
    for obj in front.objects:
        if isinstance(obj, Arc):
            arc = obj.converted(MM)
            cx, cy = arc.center
            apertures[round(cx, 6), round(-cy, 6),
                      round(2*hypot(arc.x1-cx, arc.y1-cy) + arc.aperture.diameter, 6)] += 1
    assert apertures == Counter({(x, y, .30): 2 for _, x, y, _, _, cap in sites if cap})
    assert not any(cam[f'{side}.Paste'].objects for side in ('F', 'B'))
    lines = [obj.converted(MM) for obj in cam['Edge.Cuts'].objects if isinstance(obj, Line)]
    corners = {(0, 0), (0, SIZE[1]), SIZE, (SIZE[0], 0)}
    assert len(lines) == 4 and Counter(pt for line in lines for pt in (
        (line.x1, -line.y1), (line.x2, -line.y2))) == Counter({corner: 2 for corner in corners})


def section_csv(sites, *, fill_only=False):
    fields = ['Coupon row', 'Coupon CAM X mm', 'Coupon CAM Y mm', 'Design bore mm',
              *[f'{layer} land mm' for layer in COPPER], 'Operation']
    if not fill_only:
        fields += ['Lot / coupon ID', 'Cut direction', 'Cut offset mm', 'Layer / face',
                   'Actual tool mm', 'Measured plated bore mm', 'Min wall Cu um', 'Near ring um',
                   'Far ring um', 'Cap Cu um', 'Cap height um', 'Measurement uncertainty um', 'Image ID / notes']
    output = StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(fields)
    for label, x, y, bore, lands, cap in sites:
        if not fill_only or cap:
            row = [label, x, -y, bore, *lands, 'Type VII fill and cap both faces' if cap else 'Open PTH']
            writer.writerow([*row, *[''] * (len(fields)-len(row))])
    return output.getvalue().encode('utf-8')


def render_map(cam, rows, pairs):
    def plot(layer, color):
        return str(Tag('g', list(cam[layer].svg_objects(fg=color, bg='#1c2c33'))))

    axis = ''.join(f'<path d="M4 {2.5+index*2}H13.4"/>' for index in range(len(rows)))
    axis += '<path d="M10 1.8V13.25"/>'
    for pair in pairs.values():
        for (ax, ay), (bx, by) in pair['coupon_CAM_mm'].values():
            dx, dy = bx-ax, ay-by
            extension = .60 / hypot(dx, dy)
            axis += (f'<path d="M{ax-dx*extension:.4f} {-ay-dy*extension:.4f} '
                     f'L{bx+dx*extension:.4f} {-by+dy*extension:.4f}"/>')
    def layer_label(row):
        layers = row['minimum_land_layers']
        return 'all layers' if len(layers) == len(COPPER) else ' + '.join(name.split('.')[0] for name in layers)

    rows_svg = ''.join(f'<text x="980" y="{196+i*33}">{label}   {row["design_bore_mm"]:.3f} / '
                       f'{min(row["lands_mm"]):.3f}     {layer_label(row)}</text>'
                       for i, (label, row) in enumerate(rows.items()))
    pairs_svg = ''.join(f'<text x="980" y="{495+i*33}">{label}   {pair["illustrative_tool_edge_gap_mm"]:.6f} mm</text>'
                        for i, (label, pair) in enumerate(pairs.items()))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1430" height="715" viewBox="0 0 1430 715">
<rect width="1430" height="715" fill="#eff3f3"/>
<style>text{{font:19px "Segoe UI",sans-serif;fill:#1e3340}}.title{{font-size:30px;font-weight:bold}}</style>
<text class="title" x="45" y="56">A3 NTC C2 &#183; Via microsection coupon</text>
<text x="45" y="91">25.00 &#215; 15.00 mm &#183; Eight copper layers &#183; Same fabrication panel as A3 NTC</text>
<rect x="45" y="118" width="900" height="540" fill="#1c2c33"/>
<g transform="translate(45 118) scale(36 -36)">
 {plot('F.Cu','#c8804b')}{plot('F.Mask','#dec293')}{plot('F.Silkscreen','#fff')}{plot('Edge.Cuts','#89aaa7')}
</g>
<g transform="translate(45 118) scale(36)" fill="none" stroke="#65def3" stroke-width=".028" stroke-dasharray=".14 .09">{axis}</g>
<text x="980" y="155" style="font-weight:bold">Design bore / minimum land (mm)</text>
{rows_svg}
<text x="980" y="413">L / R = Type VII</text>
<text x="980" y="446">O / W = open plated through holes</text>
{pairs_svg}
<text x="980" y="574">Web model uses Ø0.182 and Ø0.232 mm tools</text>
<text x="980" y="607">W pair axes differ by 90&#176;</text>
<text x="980" y="640">Cyan = section planes on top Gerber readback</text>
</svg>'''
    return svg_to_bytes(svg_string=svg)


def build_coupon(work, cli, native_path, native, product_files, envelope, *, instructions=None):
    rows, pairs = product_samples(native, product_files, envelope)
    work.mkdir()
    board, sites, probes = make_board(work / 'KiCad', native_path, rows, pairs)
    cam, checks, preview = [work / name for name in ('CAM', 'Checks', 'Preview')]
    for folder in (cam, checks, preview):
        folder.mkdir()

    def run(*args):
        subprocess.run([str(cli), *args, str(board)], check=True)

    drc = checks / 'C2-DRC.json'
    run('pcb', 'drc', '--severity-all', '--all-track-errors', '--exit-code-violations',
        '--format', 'json', '-o', str(drc))
    report = json.loads(drc.read_bytes())
    assert not report['violations'] and not report['unconnected_items']
    run('pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', ','.join(LAYERS),
        '--precision', '6', '-o', str(cam) + '/')
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm',
        '--excellon-separate-th', '-o', str(cam) + '/')
    plots = {layer: GerberFile.open(cam / f'{NAME}-{layer.replace(".", "_").replace("SilkS", "Silkscreen")}.gbr')
             for layer in LAYERS}
    verify_cam(plots, sites, probes)
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        pth = ExcellonFile.open(cam / f'{NAME}-PTH.drl')
        npth = ExcellonFile.open(cam / f'{NAME}-NPTH.drl')
    assert all(isinstance(obj, Flash) for obj in pth.objects)
    assert drill_geometry(pth) == Counter((x, -y, bore) for _, x, y, bore, _, _ in sites)
    assert not npth.objects
    facts = {'outline_mm': SIZE, 'copper_layers': COPPER, 'section_rows': rows, 'paired_samples': pairs,
             'drc': 0, 'unconnected': 0, 'gerbers': len(plots), 'pth': len(sites), 'npth': 0,
             'type_vii': sum(site[-1] for site in sites), 'layer_via_centers': len(sites)*len(COPPER)}
    (checks / 'C2-geometry.json').write_text(json.dumps(facts, indent=2)+'\n', encoding='utf-8')
    (checks / 'C2-section-measurements.csv').write_bytes(section_csv(sites))
    (checks / 'C2-paired-web-measurement.csv').write_bytes(pair_measurement_sheet(pairs))
    (cam / 'C2-Type-VII.csv').write_bytes(section_csv(sites, fill_only=True))
    section_map = preview / 'C2-section-map.png'
    section_map.write_bytes(render_map(plots, rows, pairs))
    run('pcb', 'export', 'step', '--board-only', '--cut-vias-in-body', '-f', '-o', str(preview / 'C2-board.step'))
    package = work / f'{NAME}.zip'
    with ZipFile(package, 'w', ZIP_DEFLATED) as archive:
        guide = instructions or ROOT / 'docs/manufacturing/a3-ntc-c2-via-microsection.md'
        archive.write(guide, 'START-HERE.md')
        for folder in (board.parent, cam, checks, preview):
            for path in sorted(folder.iterdir()):
                if path.suffix in {'.kicad_pcb', '.kicad_pro', '.gbr', '.gbrjob', '.drl', '.json', '.csv', '.png', '.step'}:
                    archive.write(path, path.relative_to(work).as_posix())
    with ZipFile(package) as archive:
        assert archive.testzip() is None
    return package.read_bytes(), section_map.read_bytes()
