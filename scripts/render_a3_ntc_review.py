"""Build the A3 NTC visual inspection set from the shipped KiCad and CAM files."""

import argparse
import csv
import io
import json
from math import dist
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build_a3_ntc_rfq import PCB, zip_bytes
from build_card_rfq import csv_bytes
from render_a3_cam_registration import render as render_registration
from render_a3_spi_cam import render as render_layers
from gerbonara import LayerStack
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import Tag
from resvg_py import svg_to_bytes


def compare(stack, cad, side):
    # PCBNEW page-size mode 2 includes off-board text in the page limits.
    # Register its actual drill centers before giving both plots the same viewport.
    circles = sorted({(float(x), float(y)) for x, y in re.findall(
        r'<circle cx="([.\d]+)" cy="([.\d]+)" r="1.3000"', cad)})
    holes = sorted((o.x, -o.y) for o in stack.drill_npth.objects)
    assert holes == [(102.9, 72.9), (127.1, 72.9)] and len(circles) == 2
    dx, dy = [c-h for c, h in zip(circles[0], holes[0])]
    # The two NPTHs have equal Y and are symmetric about X=115 mm.
    assert all(abs(x+dx-u) < .0001 and abs(y+dy-v) < .0001
               for (x, y), (u, v) in zip(holes, circles))
    gerber = str(stack.to_pretty_svg(side=side, margin=1))
    bounds = list(map(float, re.search('viewBox="([^"]+)"', gerber).group(1).split()))
    assert all(abs(a-b) < .00001 for a, b in zip(bounds, (98.975, -121.975, 32.05, 53.0)))
    def inner(svg):
        return svg[svg.index('>', svg.index('<svg'))+1:svg.rindex('</svg>')]
    plot = inner(cad).replace('stroke:#D0D2CD;', 'stroke:#475969;')
    for x, y in circles:
        plot += f'<circle cx="{x}" cy="{y}" r="1.3" fill="#edf2f6" stroke="#475969" stroke-width=".024"/>'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1750" height="1450">
<rect width="1750" height="1450" fill="#ecf1f5"/>
<g font-family="Segoe UI" fill="#152b3b">
<text x="41" y="42" font-weight="bold" font-size="28">A3 NTC   /   {side.title()} face   ·   30.00 × 50.95 mm</text>
<text x="41" y="84" font-size="23">Gerber and Excellon readback</text>
<text x="911" y="84" font-size="23">KiCad copper, mask, legend and outline</text>
<text x="1070" y="42" font-size="19">Common scale   ·   Ø2.60 mm hole spacing 24.20 mm</text>
</g>
<rect x="41" y="110" width="800" height="1323" fill="white"/>
<rect x="911" y="110" width="800" height="1323" fill="white"/>
<svg x="41" y="110" width="800" height="1323" viewBox="98.975 -121.975 32.05 53">{inner(gerber)}</svg>
<svg x="911" y="110" width="800" height="1323" viewBox="{98.975+dx} {68.975+dy} 32.05 53">{plot}</svg>
</svg>'''
    return svg_to_bytes(svg_string=svg, width=2100)


def divider(stack):
    plot = stack.graphic_layers['bottom', 'copper']
    bg = '#152637'
    copper = str(Tag('g', list(plot.svg_objects(fg='#8396a6', bg=bg))))
    original = plot.objects
    for net, color in [('GND', '#3e7788'), ('VIN_PROTECTED', '#e5de77'), ('THERM_HOT_REF', '#ffaf55'),
                       ('CT_CORE_GROUP', '#83adff'), ('THERM_NTC', '#4fd6c6')]:
        # Region fills remain in the base artwork. The U2 pour lies outside this divider detail.
        plot.objects = [o for o in original if isinstance(o, (Line, Flash)) and o.attrs.get('.N') == (net,)]
        copper += str(Tag('g', list(plot.svg_objects(fg=color, bg=bg))))
    plot.objects = original
    pads = [o for o in original if isinstance(o, Flash)
            and o.attrs.get('.P', ('',))[0] in ('U45', 'C151', 'R173', 'R174', 'C144')]
    assert len(pads) == 17
    labels = ''.join(f'<text x="{o.x}" y="{-o.y+.019}" text-anchor="middle" '
                     f'fill="#0b1b29" font-size=".064">{".".join(o.attrs[".P"][:2])}</text>' for o in pads)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="950" height="1440">
<rect width="950" height="1440" fill="{bg}"/>
<g font-family="Segoe UI" font-size="21" fill="#f6fafc">
<text x="28" y="41" font-size="28" font-weight="bold">A3 NTC   /   U45 and R173   ·   B.Cu viewed from top</text>
<text x="28" y="84" fill="#ffaf55">THERM_HOT_REF</text><text x="225" y="84" fill="#4fd6c6">THERM_NTC</text>
<text x="395" y="84" fill="#e5de77">VIN_PROTECTED</text><text x="620" y="84" fill="#83adff">CT_CORE_GROUP</text>
<svg x="24" y="112" width="902" height="1304" viewBox="125.43 93.74 4.5 6.51">
<g transform="scale(1,-1)">{copper}</g>{labels}</svg></g></svg>'''
    return svg_to_bytes(svg_string=svg)


def ring_map(files, stack):
    """Cross-reference every limiting layer, including tied minima, with the filled-via list."""
    def read_csv(name):
        return list(csv.DictReader(io.StringIO(files['CAM/' + name].decode('utf8'))))

    fills = {(float(r['CAD X mm']), float(r['CAD Y mm'])): r['SMT lands'] or 'near ' + r['nearby openings']
             for r in read_csv('A3-via-in-pad.csv')}
    screen = json.loads(files['Checks/A3-NTC-drill-envelope.json'])
    case = next(r for r in screen['board_copper_scenarios'] if r['additional_tool_diameter_um'] == 32)
    assert len(fills) == screen['type_vii_count']
    inspections, markers = [], []
    all_sites = 'Checks/A3-NTC-ring-margin.json' in files
    layers = ['F.Cu', *(f'In{i}.Cu' for i in range(1, 7)), 'B.Cu']
    colors = {'Inner only': '#fbad55', 'Outer only': '#58cdda', 'Inner and outer': '#ff7190'}
    for row in read_csv('A3-NTC-all-via-process.csv'):
        if row['Type VII'] != 'True':
            continue
        x, y = float(row['CAD x mm']), float(row['CAD y mm'])
        cx, cy = float(row['CAM x mm']), float(row['CAM y mm'])
        pad = fills.pop((x, y))
        error = dist((x, y), (cx, -cy))
        tool = float(row['design d mm']) + .032
        rings = {layer: round((float(row[layer + ' land mm'])-tool)*500 - error*1000 - 20, 5) for layer in layers}
        assert abs(min(rings.values()) - (float(row['ring + 32um'])*1000 - 20)) < .00002
        low = [layer for layer in layers if rings[layer] < 76.2]
        if not low and not all_sites:
            continue
        inner = any(layer.startswith('In') for layer in low)
        outer = any(layer in ('F.Cu', 'B.Cu') for layer in low)
        group = 'Inner and outer' if inner and outer else 'Inner only' if inner else 'Outer only'
        if not low:
            group = 'At or above 76.2 um'
            colors[group] = '#66e0b9'
        inspections.append({'CAD X mm': x, 'CAD Y mm': y, 'CAM X mm': cx, 'CAM Y mm': cy,
                            'net': row['net'], 'SMT lands': pad, 'tool mm': round(tool, 3), 'group': group,
                            'layers below 76.2 um': ' / '.join(low), 'minimum ring um': round(min(rings.values()), 3),
                            'maximum radial loss for 76.2 um': round(min(rings.values())+20-76.2, 3),
                            'finished outer also below': float(row['ring finished outer + 32um']) < .0962,
                            **{l+' ring um': round(v, 3) for l, v in rings.items()}})
        markers.append(f'<circle cx="{cx}" cy="{-cy}" r=".237" fill="{colors[group]}" '
                       'stroke="#101f30" stroke-width=".034"/>')
    finished = sum(r['finished outer also below'] for r in inspections)
    below = sum(bool(r['layers below 76.2 um']) for r in inspections)
    assert not fills and below == case['via_annular_ring'][0]['type_vii_count']
    assert finished == case['via_annular_ring_finished_outer_bore']['type_vii_count']
    inspections.sort(key=lambda r: (r['minimum ring um'], r['CAD X mm'], r['CAD Y mm']))
    files['Checks/A3-NTC-Type-VII-ring-screen.csv'] = csv_bytes(list(inspections[0]), inspections)
    legend = ''.join(f'<text x="132.3" y="{88+2*i}" fill="{color}">'
                     f'{sum(row["group"] == label for row in inspections):02}   {label}</text>'
                     for i, (label, color) in enumerate(colors.items()))
    bg = '#142536'
    outline = str(Tag('g', list(stack.graphic_layers['mechanical', 'outline'].svg_objects(fg='#aeccde', bg=bg))))
    drills = ''.join(str(Tag('g', list(d.svg_objects(fg='#4a6277', bg=bg))))
                     for d in (stack.drill_pth, stack.drill_npth))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="98 66 53 57">
<rect x="98" y="66" width="53" height="57" fill="{bg}"/>
<g transform="scale(1,-1)">{drills}{outline}</g>{''.join(markers)}
<g fill="#f4f8ff" font-family="Segoe UI" font-size=".81">
<text x="100" y="68.55" font-size="1.28" font-weight="bold">A3 NTC   /   Type VII   ·   Top view</text>
<text x="132.3" y="75" font-size="1.45" font-weight="bold">{below} of {screen['type_vii_count']}</text>
<text x="132.3" y="77">filled vias below 76.2 µm</text>
<text x="132.3" y="79">Ø0.182 / 0.232 mm tools</text>
<text x="132.3" y="81">20 µm radial loss</text>
<text x="132.3" y="85.65" font-size=".92" font-weight="bold">Modeled ring</text>{legend}
<text x="132.3" y="97">{finished} below with finished</text>
<text x="132.3" y="98.5">outer bore diameters.</text>
<text x="132.3" y="103">Dots mark hole centers.</text>
<text x="132.3" y="104.5">Marker size is symbolic.</text>
<text x="132.3" y="109">Process model only</text>
<text x="132.3" y="110.5">Confirm with fabricator.</text>
</g></svg>'''
    files['Drawings/A3-NTC-Type-VII-ring-screen.png'] = svg_to_bytes(svg_string=svg, width=1420)


def build(cli, package, destination, work):
    with ZipFile(package) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
        board = Path(archive.extract(PCB, work))
        for name in files:
            if name.startswith('CAM/') and name.endswith(('.gbr', '.drl')):
                archive.extract(name, work)
            if name.startswith('Hardware/Card/') and name.endswith(('.kicad_pro', '.kicad_dru')):
                archive.extract(name, work)
    folder = work / 'CAM'
    stack = LayerStack.from_files(list(folder.iterdir()))
    assert len(stack.drill_pth.objects) == 661 and len(stack.drill_npth.objects) == 2
    assert len(stack.graphic_layers) == 15
    ring_map(files, stack)
    files['START-HERE-A3-NTC-RFQ.md'] = (Path(__file__).resolve().parents[1] /
                                        'docs/manufacturing/a3-ntc-factory-rfq.md').read_bytes()
    for side, face in [('top', 'F'), ('bottom', 'B')]:
        path = work / (side + '.svg')
        subprocess.run([str(cli), 'pcb', 'export', 'svg', '--layers',
                        f'{face}.Cu,{face}.Mask,{face}.Silkscreen,Edge.Cuts', '--mode-single',
                        '--page-size-mode', '2', '--exclude-drawing-sheet', '--output', str(path),
                        *(['--mirror'] if side == 'bottom' else []), str(board)], check=True)
        files[f'Drawings/A3-NTC-{side}-CAD-CAM.png'] = compare(stack, path.read_text(encoding='utf8'), side)
    files['CAM-Review/A3-NTC-hot-divider-copper.png'] = divider(stack)
    registration = work / 'A3-NTC-BG381-registration.png'
    render_registration(board, folder, registration)
    files['Drawings/' + registration.name] = registration.read_bytes()
    previews = work / 'layers'
    render_layers(package, previews)
    assert len(list(previews.glob('*.png'))) == 17
    for png in previews.glob('*.png'):
        files['Drawings/Layers/' + png.name] = png.read_bytes()
    angle_file = work / 'angles.json'
    subprocess.run([sys.executable, str(Path(__file__).with_name('audit_pcb_track_angles.py')),
                    str(board), str(angle_file), '--corners'], check=True)
    report = json.loads(angle_file.read_bytes())
    proof = next(json.loads(files[k]) for name in ('usb-feed', 'via-finish', 'ring-margin', 'returns', 'vin', 'outer-width', 'inner-width', 'west', 'jtag')
                 if (k := f'Checks/A3-NTC-{name}.json') in files)
    assert report['off_angle_count'] == proof['off_angle_segment_counts'][1]
    assert report['sharp_joins']['count'] == 0
    files['Checks/A3-NTC-track-angles.json'] = angle_file.read_bytes()
    destination.write_bytes(zip_bytes(files))
    with ZipFile(destination) as archive:
        assert archive.testzip() is None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = parser.parse_args()
    assert args.source.resolve() != args.destination.resolve()
    with TemporaryDirectory(dir=args.source.resolve().parent) as tmp:
        build(args.cli, args.source, args.destination, Path(tmp))
