"""Build the A3 C4 differential TDR coupon and verify the exported artwork."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import warnings
from zipfile import ZIP_DEFLATED, ZipFile

from build_a3_via_coupon import (BOARD, COPPER, ROOT, ExcellonFile, Flash,
                                 GerberFile, Line, MM, Tag, feature, pcb, svg_to_bytes)
from audit_card_environment import polyset, positive_copper
from gerbonara.graphic_objects import Region
from shapely.geometry import Polygon, box
from shapely.ops import unary_union


NAME = 'A3-C4-tdr-coupon'
LENGTH, HEIGHT = 164, 28
START, END = 9., 159.
ROWS = (
    ('F100', 'F.Cu', 'In1.Cu', 4.5, 100, .125, .200),
    ('F90', 'F.Cu', 'In1.Cu', 10.5, 90, .143, .150),
    ('B100', 'B.Cu', 'In6.Cu', 17.5, 100, .125, .200),
    ('B90', 'B.Cu', 'In6.Cu', 23.5, 90, .143, .150),
)
BALANCE_BANDS = {'In2.Cu': .97, 'In3.Cu': 3.18, 'In4.Cu': 3.18, 'In5.Cu': .97}


def legs(center, width, gap):
    for pin, polarity in enumerate((-1, 1), 1):
        pitch = (width + gap) / 2
        y_in, y_line = center + polarity * 1.27, center + polarity * pitch
        yield pin, [(4.5, y_in), (6., y_in), (7.27 - pitch, y_line),
                    (START, y_line), (END, y_line)]


def build_board(directory):
    directory.mkdir(parents=True, exist_ok=True)
    board = directory / f'{NAME}.kicad_pcb'
    native = BOARD.read_text(encoding='utf-8')
    stack = feature(native, 'stackup').replace('Hard gold edge; body finish per manufacturing drawing',
                                               'Use A3 production panel body finish')
    parts = [
        '(kicad_pcb (version 20241229) (generator pcbnew) (generator_version "9.0")',
        feature(native, 'general'), '(paper "A4")',
        '(title_block (title "A3 panel differential TDR coupon") (rev "C4"))',
        feature(native, 'layers'), f'(setup {stack} (pad_to_mask_clearance 0))',
        '(net 1 "GND")',
        f'(gr_rect (start 0 0) (end {LENGTH} {HEIGHT}) (stroke (width .05) (type default))'
        ' (fill no) (layer "Edge.Cuts"))',
    ]
    for row, (label, layer, _, center, ohms, width, gap) in enumerate(ROWS):
        face = layer[0]
        mask, silk = f'{face}.Mask', f'{face}.SilkS'
        mirror = '(justify mirror)' if face == 'B' else ''
        parts.append(f'(gr_text "A3 C4   {label}   {ohms} OHMS" (at 38 {center-1.7}) (layer "{silk}")'
                     f' (effects (font (size 1 1) (thickness .14)) {mirror}))')
        for pin, points in legs(center, width, gap):
            net = row * 2 + pin + 1
            net_name = f'{label}_{"P" if pin == 1 else "N"}'
            parts.append(f'(net {net} "{net_name}")')
            x, y = points[0]
            end_x, end_y = points[-1]
            parts.append(
                f'(footprint "Coupon:TDR_probe" (layer "{layer}") (at 0 0)'
                ' (attr board_only exclude_from_bom exclude_from_pos_files)'
                f' (property "Reference" "TP{row*2+pin}" (at 0 0) (layer "{face}.Fab")'
                f' (hide yes) (effects (font (size 1 1) (thickness .15)) {mirror}))'
                f' (pad "1" smd circle (at {x:g} {y:g}) (size 1.10 1.10) (layers "{layer}" "{mask}")'
                f' (net {net} "{net_name}"))'
                f' (pad "2" smd circle (at {end_x:g} {end_y:.6f}) (size {width} {width})'
                f' (layers "{layer}") (net {net} "{net_name}"))'
                f' (pad "3" thru_hole circle (at 1.96 {y:g}) (size 1.15 1.15) (drill .45)'
                ' (layers "*.Cu" "*.Mask") (net 1 "GND")))')
            for (a, b), (c, d) in zip(points, points[1:]):
                parts.append(f'(segment (start {a:.6f} {b:.6f}) (end {c:.6f} {d:.6f})'
                             f' (width {width}) (layer "{layer}") (net {net}))')
    for layer in COPPER[1:-1]:
        right, upper, lower = 163.25, .75, 27.25
        if layer in BALANCE_BANDS:
            half_band = BALANCE_BANDS[layer] / 2
            # The ground-contact row meets the spine. The four wide connected
            # bands retain copper without putting features in the reference planes.
            spine = 2.85
            boundary = [(.75, upper), (spine, upper)]
            for _, _, _, center, *_ in ROWS:
                a, b = center-half_band, center+half_band
                boundary.extend(((spine,a),(right,a),(right,b),(spine,b)))
            boundary.extend(((spine,lower),(.75,lower)))
        else:
            boundary = [(.75,upper),(right,upper),(right,lower),(.75,lower)]
        points = ' '.join(f'(xy {x:g} {y:g})' for x,y in boundary)
        parts.append(f'(zone (net 1) (net_name "GND") (layer "{layer}") (hatch edge .5)'
                     ' (connect_pads yes (clearance .15)) (min_thickness .15) (fill yes (thermal_gap .3)'
                     f' (thermal_bridge_width .3)) (polygon (pts {points})))')
    board.write_text('\n'.join([*parts, ')', '']), encoding='utf-8', newline='\n')
    template = ROOT / 'hardware/a3_c2_via_coupon/A3-C2-via-coupon.kicad_pro'
    project = json.loads(template.read_bytes())
    project_file = board.with_suffix('.kicad_pro')
    project['meta']['filename'] = project_file.name
    project_file.write_text(json.dumps(project, indent=2) + '\n', encoding='utf-8', newline='\n')
    pcb.GetSettingsManager().LoadProject(str(project_file))
    design = pcb.LoadBoard(str(board))
    design.BuildConnectivity()
    assert pcb.ZONE_FILLER(design).Fill(design.Zones())
    assert pcb.SaveBoard(str(board), design)
    return board


def read_cam(directory):
    return {file.stem.removeprefix(NAME+'-'): GerberFile.open(file)
            for file in directory.glob('*.gbr')}


def copper_coverage(board):
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline)
    area = polyset(outline).area
    items = [*board.GetTracks(), *board.GetPads()]
    coverage = {}
    for layer in board.GetEnabledLayers().CuStack():
        zones = [polyset(z.GetFilledPolysList(layer)) for z in board.Zones()
                 if not z.GetIsRuleArea() and z.IsOnLayer(layer)]
        geometry = unary_union([*zones, *(positive_copper(item, layer)
                                          for item in items if item.IsOnLayer(layer))])
        coverage[board.GetLayerName(layer)] = round(100*geometry.area/area, 2)
    return coverage


def verify(board, gerbers, cam):
    product = json.loads((ROOT/'docs/data/a3-b1-outer-pair-impedance.json').read_bytes())['A3']
    native = pcb.LoadBoard(str(board))
    product_board = pcb.LoadBoard(str(BOARD))
    assert [native.GetLayerName(layer) for layer in native.GetEnabledLayers().CuStack()] == COPPER
    product_stack = feature(BOARD.read_text(encoding='utf-8'), 'stackup')
    coupon_stack = feature(board.read_text(encoding='utf-8'), 'stackup')
    assert product_stack.replace('Hard gold edge; body finish per manufacturing drawing',
                                 'Use A3 production panel body finish') == coupon_stack
    assert set(gerbers) == ({layer.replace('.', '_') for layer in COPPER}
                            | {'F_Mask','B_Mask','F_Paste','B_Paste','F_Silkscreen','B_Silkscreen','Edge_Cuts'})
    outline = gerbers['Edge_Cuts'].objects
    assert len(outline) == 4 and all(isinstance(item, Line) for item in outline)
    corners = {(o.x1,-o.y1) for item in outline for o in (item.converted(MM),)}
    assert corners == {(0,0), (LENGTH,0), (LENGTH,HEIGHT), (0,HEIGHT)}
    result = {}
    for label, layer, ref, y, target, width, gap in ROWS:
        face = layer[0]
        assert product['outer_section'][layer]['reference'] == ref
        assert any((row['target_ohms'], row['artwork_width_mm'], row['design_gap_mm']) == (target, width, gap)
                   and layer in row['measured_layers'] for row in product['pairs'].values())
        product_pair = ('/REFCLK_P','/REFCLK_N') if target == 100 else ('USB_DP_PORT','USB_DM_PORT')
        for net in product_pair:
            assert any(item.GetLayerName() == layer and item.GetNetname() == net
                       and pcb.ToMM(item.GetWidth()) == width for item in product_board.GetTracks()
                       if not isinstance(item, pcb.PCB_VIA)), (label, net)
        metal = gerbers[layer.replace('.', '_')]
        tracks = [item.converted(MM) for item in metal.objects if isinstance(item, Line)
                  and item.attrs.get('.N', ('',))[0].startswith(label+'_')]
        plans = list(legs(y, width, gap))
        expected = [(a,c,-b,-d,width) for _, points in plans
                    for (a,b),(c,d) in zip(points,points[1:])]
        observed = [(t.x1,t.x2,t.y1,t.y2,t.aperture.diameter) for t in tracks]
        assert Counter(tuple(round(v,6) for v in t) for t in observed) == Counter(
            tuple(round(v,6) for v in t) for t in expected), label
        lower, upper = sorted((t for t in tracks if (t.x1,t.x2) == (START,END)), key=lambda t: t.y1)
        length = lower.x2 - lower.x1
        edge_gap = upper.y1-lower.y1-(upper.aperture.diameter+lower.aperture.diameter)/2
        assert round(edge_gap,6) == gap and length == 150
        plane = gerbers[ref.replace('.', '_')]
        regions = [Polygon([tuple(item.unit.convert_to(MM, value) for value in pt) for pt in item.outline])
                   for item in plane.objects if isinstance(item, Region) and item.polarity_dark]
        corridor = box(START, -y-1, END, -y+1)
        assert unary_union(regions).covers(corridor), (label, 'reference plane')
        mask = gerbers[f'{face}_Mask'].objects
        assert all(isinstance(item, Flash) for item in mask)
        pads = {(o.x,-o.y,round(o.aperture.diameter,6)) for item in mask for o in (item.converted(MM),)}
        contacts = [(4.5,y-1.27), (4.5,y+1.27)]
        for x, yy in contacts:
            assert (x, round(yy,6), 1.1) in pads
            assert (1.96, round(yy,6), 1.15) in pads
        assert all(not corridor.intersects(box(*item.bounding_box(MM)[0], *item.bounding_box(MM)[1])) for item in mask)
        result[label] = {'layer': layer, 'ground_reference': ref, 'target_ohms': target,
                         'acceptance_band_ohms': [round(.9*target),round(1.1*target)],
                         'gerber_width_mm': lower.aperture.diameter, 'gerber_gap_mm': round(edge_gap,6),
                         'coated_straight_length_mm': length,
                         'signal_contacts_KiCad_XY_mm': contacts,
                         'ground_contacts_KiCad_XY_mm': [(1.96, yy) for _, yy in contacts]}
    assert not gerbers['F_Paste'].objects and not gerbers['B_Paste'].objects
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        plated = ExcellonFile.open(cam / f'{NAME}-PTH.drl')
        unplated = ExcellonFile.open(cam / f'{NAME}-NPTH.drl')
    ground_holes = {(1.96, -round(yy,6), .45) for row in result.values()
                    for _, yy in row['ground_contacts_KiCad_XY_mm']}
    assert len(plated.objects) == len(ground_holes) == 8 and not unplated.objects
    assert {(o.x,o.y,o.tool.diameter) for item in plated.objects for o in (item.converted(MM),)} == ground_holes
    balance = copper_coverage(native)
    for layer in BALANCE_BANDS:
        assert any(isinstance(item, Region) for item in gerbers[layer.replace('.', '_')].objects)
    assert balance['In2.Cu'] == balance['In5.Cu'] and balance['In3.Cu'] == balance['In4.Cu']
    return {'outline_mm':[LENGTH,HEIGHT], 'copper_layers':COPPER, 'gerbers':len(gerbers), 'pth':8, 'npth':0,
            'drc':0, 'unconnected':0, 'same_product_nominal_stack':True, 'structures':result,
            'nominal_copper_coverage_percent': {'A3':copper_coverage(product_board), 'C4':balance}}


def render(gerbers, output):
    background = '#14252f'
    views = []
    for face, title in (('F', 'Front / F.Cu → In1.Cu'), ('B', 'Back / B.Cu → In6.Cu')):
        masks = gerbers[f'{face}_Mask']
        layer = gerbers[f'{face}_Cu']
        reference = gerbers[('In1' if face == 'F' else 'In6') + '_Cu']
        artwork = ''.join(str(Tag('g', list(plot.svg_objects(fg=fg, bg=background))))
                          for plot, fg in ((reference,'#26404c'), (layer,'#f29257'),
                                           (masks,'#ffe8a7'), (gerbers[f'{face}_Silkscreen'],'#e7f4f6'),
                                           (gerbers['Edge_Cuts'],'#6bc9bd')))
        transform = 'scale(1 -1)' if face == 'F' else f'translate({LENGTH} 0) scale(-1 -1)'
        y = 6 if face == 'F' else 39
        views.append(f'<text x="2" y="{y-1}">{title}</text><svg x="2" y="{y}" width="{LENGTH}" height="{HEIGHT}">'
                     f'<rect width="{LENGTH}" height="{HEIGHT}" fill="{background}"/>'
                     f'<g transform="{transform}">{artwork}</g></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 168 73">'
           '<rect width="168" height="73" fill="#eef4f5"/>'
           '<g font-family="sans-serif" font-size="2.25" fill="#17313a">' + ''.join(views)
           + '<text x="2" y="70.5">C4 / 164 × 28 mm / four coated 150 mm pairs / each view from its probe side</text></g></svg>')
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1500))


def build(output, cli):
    board = build_board(output / 'KiCad')
    cam = output / 'CAM'
    cam.mkdir(exist_ok=True)
    checks = output / 'Checks'
    checks.mkdir(exist_ok=True)

    def run(*args):
        subprocess.run([str(cli), *args, str(board)], check=True)

    drc = checks / 'C4-DRC.json'
    run('pcb', 'drc', '--severity-all', '--all-track-errors', '--exit-code-violations',
        '--format', 'json', '-o', str(drc))
    report = json.loads(drc.read_bytes())
    assert not any(report[key] for key in ('violations','unconnected_items','schematic_parity'))
    layers = COPPER + ['F.Mask','B.Mask','F.Paste','B.Paste','F.Silkscreen','B.Silkscreen','Edge.Cuts']
    run('pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', ','.join(layers), '--precision', '6', '-o', str(cam) + '/')
    run('pcb', 'export', 'drill', '--excellon-separate-th', '-o', str(cam) + '/')
    gerbers = read_cam(cam)
    facts = verify(board, gerbers, cam)
    (checks / 'C4-geometry.json').write_text(json.dumps(facts, indent=2)+'\n', encoding='utf-8', newline='\n')
    with (checks/'C4-TDR-results.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['Structure','Layer','Low ohms','High ohms','Panel ID','Coupon ID','Probe',
                         'Effective rise ps','Sample ps','Gate start ps','Gate end ps','Minimum ohms','Mean ohms',
                         'Maximum ohms','Uncertainty ohms','Result','Waveform file'])
        for label, row in facts['structures'].items():
            writer.writerow([label,row['layer'],*row['acceptance_band_ohms'],*(['']*13)])
    preview = output / 'Preview'
    preview.mkdir(exist_ok=True)
    render(gerbers, preview/'C4-CAM.png')
    run('pcb', 'export', 'step', '--board-only', '-f', '-o', str(preview/'C4-board.step'))
    with ZipFile(output/f'{NAME}.zip', 'w', ZIP_DEFLATED) as archive:
        archive.write(ROOT/'docs/manufacturing/a3-c4-tdr-coupon.md', 'START-HERE.md')
        for folder, extensions in ((board.parent,{'.kicad_pcb','.kicad_pro'}),
                                   (cam,{'.gbr','.drl','.gbrjob'}), (checks,{'.json','.csv'}),
                                   (preview,{'.png','.step'})):
            for path in sorted(folder.iterdir()):
                if path.suffix in extensions:
                    archive.write(path,path.relative_to(output).as_posix())
    with ZipFile(output/f'{NAME}.zip') as archive:
        assert archive.testzip() is None
    print(json.dumps(facts, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kicad-cli', type=Path, required=True)
    args = parser.parse_args()
    build(args.output.resolve(), args.kicad_cli.resolve())
