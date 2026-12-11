"""Locate USB power and logic probe points using A3 60R Gerber, netlist and STEP.

Run with Python 3.12 and the repository's fabrication and OCP dependencies.
"""
import argparse
from collections import defaultdict
import csv
from html import escape
from io import StringIO
import json
from math import cos, dist, hypot, sin
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from check_a3_x61_fit import read_step


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash
from gerbonara.graphic_primitives import Circle, Rectangle
from gerbonara.utils import MM, Tag


ASSEMBLY = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
STEP = ROOT / 'review/assets/manufacturing/a3-60r-mechanical-assembly.step'
REPORT = ROOT / 'docs/data/a3-usb-probe-map.json'
DRAWING = ROOT / 'review/assets/manufacturing/a3-usb-probe-map.svg'
PAIRS = {
    'C93': ('USB_VBUS_5V', 'VBUS near bridge switch', ('U40.1',)),
    'C94': ('USB_BRIDGE_5V', 'Bridge supply bulk', ('U40.6', 'U11.40')),
    'C95': ('USB_BRIDGE_5V', 'Bridge supply near FT232H', ('U11.40',)),
    'C96': ('USB_FT3V3', 'FT232H VCCD source and bulk', ('U11.39', 'FB20.1', 'FB21.1')),
    'C100': ('USB_VPHY3V3', 'Filtered USB PHY supply', ('U11.3', 'FB20.2')),
    'C101': ('USB_VPLL3V3', 'Filtered USB PLL supply', ('U11.8', 'FB21.2')),
    'C131': ('USB_VBUS_5V', 'VBUS near main switch', ('U31.6',)),
    'C139': ('USB_SWITCHED_5V', 'Switched input bank', ('U31.1',)),
    'C132': ('USB_SWITCHED_5V', 'Buck input capacitor', ('U32.2',)),
    'C133': ('USB_MAIN_3V3', 'Buck output capacitor', ('L4.2',)),
    'C138': ('USB_MAIN_3V3', 'Buck VOS pickup capacitor', ('U32.6',)),
    'C135': ('USB_MAIN_3V3', 'USB input at 3.3 V mux', ('U33.6',)),
    'C151': ('VIN_PROTECTED', 'Protected input capacitor', ('TP7.1',)),
}
TOP = {
    'TP12': 'USB_VBUS_5V',
    'TP13': 'USB_AUX3V3',
    'TP14': 'USB_CC_HIGH_N',
    'TP15': 'USB_CC_OUT2',
    'TP16': 'USB_PWREN_N',
    'TP30': 'USB_MAIN_EN',
    'TP31': 'USB_MAIN_FAULT_N',
    'TP32': 'USB_MAIN_3V3',
    'TP33': 'SELECTED_3V3',
    'TP7': 'VIN_PROTECTED',
    'TP35': 'INPUT_OK',
    'TP11': 'GND',
}
PIN_CHECKS = {
    'U31.6': ('USB_VBUS_5V', -1),
    'U31.1': ('USB_SWITCHED_5V', 1),
    'U32.1': ('GND', 1),
    'U32.2': ('USB_SWITCHED_5V', 1),
    'U32.6': ('USB_MAIN_3V3', -1),
    'U33.6': ('USB_MAIN_3V3', -1),
}


def flash_index(layer, attr):
    flashes = defaultdict(list)
    for obj in layer.objects:
        if isinstance(obj, Flash) and obj.polarity_dark and attr in obj.attrs:
            flashes[obj.attrs[attr]].append(obj.converted(MM))
    return flashes


def land(copper, mask, ref, net):
    key = tuple(ref.split('.'))
    cu, = copper[key]
    assert cu.attrs.get('.N') == (net,), (ref, cu.attrs)
    opening, = [item for item in mask[key[:1]] if dist((cu.x, cu.y), (item.x, item.y)) < 0.001]
    return cu, opening


def clear_radius(flash, x, y):
    """Conservative inscribed disk using one solid aperture primitive."""
    primitives = list(flash.to_primitives(MM))
    assert all(part.polarity_dark for part in primitives)
    radii = [0.0]
    for part in primitives:
        if isinstance(part, Circle):
            radii.append(part.r - hypot(x - part.x, y - part.y))
        elif isinstance(part, Rectangle):
            dx, dy = x - part.x, y - part.y
            local_x = cos(part.rotation) * dx + sin(part.rotation) * dy
            local_y = -sin(part.rotation) * dx + cos(part.rotation) * dy
            radii.append(min(part.w / 2 - abs(local_x), part.h / 2 - abs(local_y)))
    return max(radii)


def distance_to_box(x, y, box):
    xmin, ymin, xmax, ymax = box
    return hypot(max(xmin - x, x - xmax, 0), max(ymin - y, y - ymax, 0))


def point_row(ref, net, side, cu, opening, bodies, x, y):
    body_name, clearance = min(
        ((name, distance_to_box(x, y, box)) for name, box in bodies.items()),
        key=lambda row: row[1])
    radius = min(clear_radius(cu, x, y), clear_radius(opening, x, y), clearance)
    assert radius >= 0.04999, (ref, radius, body_name)
    return {
        'pad': ref, 'net': net, 'face': side,
        'pad_center_KiCad_mm': [round(cu.x, 6), round(-cu.y, 6)],
        'target_KiCad_mm': [round(x, 6), round(-y, 6)],
        'nominal_contact_radius_mm': round(radius, 4),
        'closest_STEP_body': body_name, 'closest_STEP_body_mm': round(clearance, 4),
    }


def capacitor_target(cu, other, opening, body):
    """Center the target on the strip between the STEP envelope and the pad edge."""
    axis = 0 if abs(cu.x - other.x) > abs(cu.y - other.y) else 1
    at = [cu.x, cu.y]
    direction = 1 if at[axis] > (other.x, other.y)[axis] else -1
    edge_index = int(direction > 0)
    extents = [shape.bounding_box(MM)[edge_index][axis] for shape in (cu, opening)]
    edge = min(extents, key=lambda edge: direction * edge)
    body_edge = body[axis + 2 * edge_index]
    assert (edge - body_edge) * direction > 0
    at[axis] = (edge + body_edge) / 2
    return at


def inspect(layers, xml, models, laminate, fitted):
    nets = {f"{node.get('ref')}.{node.get('pin')}": net.get('name')
            for net in ET.fromstring(xml).findall('./nets/net') for node in net.findall('node')}
    assert fitted.keys() == models.keys()
    bounds = [(ref, bbox) for ref, (_, bbox) in models.items()]
    bodies = {
        'F': {ref: (*box[:2], *box[3:5]) for ref, box in bounds if box[5] > laminate[5]},
        'B': {ref: (*box[:2], *box[3:5]) for ref, box in bounds if box[2] < laminate[2]},
    }
    copper = {face: flash_index(layers[face + '_Cu'], '.P') for face in bodies}
    masks = {face: flash_index(layers[face + '_Mask'], '.C') for face in bodies}
    pairs, testpoints, limited = [], [], []
    for ref, (net, purpose, pins) in PAIRS.items():
        refs = [ref + '.1', ref + '.2']
        assert fitted[ref]['Side'] == 'bottom'
        assert all(nets[pin] == net for pin in pins)
        lands = [land(copper['B'], masks['B'], key, nets[key]) for key in refs]
        assert [nets[key] for key in refs] == [net, 'GND']
        rows = []
        for key, (cu, mask), (other, _) in zip(refs, lands, reversed(lands)):
            target = capacitor_target(cu, other, mask, bodies['B'][ref])
            rows.append(point_row(key, nets[key], 'B', cu, mask, bodies['B'], *target))
        pairs.append({'ref': ref, 'purpose': purpose, 'same_net_as': list(pins),
                      'target_spacing_mm': round(dist(*(row['target_KiCad_mm'] for row in rows)), 4),
                      'contacts': rows})
    for ref, net in TOP.items():
        pad = ref + '.1'
        assert nets[pad] == net and ref not in fitted
        cu, mask = land(copper['F'], masks['F'], pad, net)
        testpoints.append(point_row(pad, net, 'F', cu, mask, bodies['F'], cu.x, cu.y))
    for pad, (net, direction) in PIN_CHECKS.items():
        assert nets[pad] == net
        ref = pad.split('.')[0]
        edge_index = int(direction > 0)
        cu, mask = land(copper['B'], masks['B'], pad, net)
        limits = [shape.bounding_box(MM)[edge_index][0] for shape in (cu, mask)]
        body = bodies['B'][ref][2 * edge_index]
        limited.append({'pad': pad, 'net': net,
                        'pad_center_KiCad_mm': [cu.x, -cu.y],
                        'nominal_strip_outside_STEP_mm': round(
                            max(0, min(direction * (edge - body) for edge in limits)), 4)})
    return {'capacitor_pairs': pairs, 'top_testpoints': testpoints,
            'IC_pad_access_screen_only': limited}, bodies


def svg_preview(report, layers, bodies):
    """Place the physical bottom view beside the top view at the same scale."""
    background, outline, mask = '#172a34', '#89a6b4', '#7a6b49'
    panels = []
    for face, offset in [('F', -96), ('B', 166)]:
        reflected = face == 'B'
        def point(x, y):
            return offset - x if reflected else offset + x, y - 64

        axis = -1 if reflected else 1
        layer_markup = []
        for layer, color in [('Edge_Cuts', outline), (face + '_Mask', mask)]:
            tags = list(layers[layer].svg_objects(fg=color, bg=background))
            layer_markup.append(str(Tag('g', tags)))
        panels.append(f'<g transform="translate({offset} -64) scale({axis} -1)">'
                      + ''.join(layer_markup) + '</g>')
        highlights = report['top_testpoints']
        if reflected:
            highlights = [row for pair in report['capacitor_pairs'] for row in pair['contacts']]
            show = [pair['ref'] for pair in report['capacitor_pairs']] + ['U31', 'U32', 'U33', 'U40', 'U11']
            for ref in show:
                left, low, right, high = bodies[face][ref]
                x, y = point(right, -high)
                panels.append(f'<rect x="{x:.4f}" y="{y:.4f}" width="{right-left:.4f}" '
                              f'height="{high-low:.4f}" fill="#123342" fill-opacity=".85" '
                              'stroke="#92adb8" stroke-width=".07"/>')
                if ref.startswith('U'):
                    panels.append(f'<text x="{x+(right-left)/2:.3f}" y="{y+(high-low)/2+.16:.3f}" '
                                  f'text-anchor="middle" font-size=".55" fill="#d1e0e5">{ref}</text>')
        for row in highlights:
            x, y = point(*row['target_KiCad_mm'])
            color = '#a5e5ff' if row['net'] == 'GND' else '#ffd06b'
            panels.append(f'<circle cx="{x:.5f}" cy="{y:.5f}" r=".21" fill="{color}">'
                          f'<title>{escape(row["pad"])} · {escape(row["net"])}</title></circle>')
            if row['pad'].endswith('.1'):
                ref = row['pad'].split('.')[0]
                dx, dy = {
                    'C93': (-1.05, .8), 'C94': (.9, .85), 'C95': (.45, -.4),
                    'C96': (.40, .15), 'C100': (.45, -.32), 'C101': (.4, -.48),
                    'C131': (.40, -.6), 'C139': (-2.2, .7), 'C132': (-2.15, .6),
                    'C133': (.37, .0), 'C138': (-.85, -.43), 'C135': (-1.9, .65), 'C151': (-1.65, .65),
                }.get(ref, (.38 if x < 20 else -2.2, .12))
                panels.append(f'<text x="{x+dx:.4f}" y="{y+dy:.4f}" font-size=".64" '
                              f'paint-order="stroke" stroke="{background}" stroke-width=".19" '
                              f'fill="#f7fbfc">{ref}</text>')

    key = []
    for i, pair in enumerate(report['capacitor_pairs']):
        key.append(f'<text x="70" y="{14+i*2.35:.2f}" font-size=".84" fill="#e6f1f4">'
                   f'<tspan fill="#ffd06b">{pair["ref"]}</tspan>  {escape(pair["purpose"])}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 98 59" role="img">
<title>A3 60R external USB power — assembly probe map</title>
<rect width="98" height="59" fill="{background}"/>
<g font-family="Segoe UI, sans-serif">
<text x="4" y="3.35" font-size="1.7" fill="#f7fbfc" font-weight="700">A3 60R · External USB-C power</text>
<text x="4" y="5.35" font-size=".93" fill="#d4e7ee">Top · USB-C edge up</text>
<text x="36" y="5.35" font-size=".93" fill="#d4e7ee">Bottom · USB-C edge up</text>
{''.join(panels)}
<text x="70" y="8.4" font-size="1.13" fill="#f7fbfc" font-weight="700">Bottom signal and GND pairs</text>
<text x="70" y="10.55" font-size=".83" fill="#a5e5ff">Yellow = signal · Blue = local ground</text>
{''.join(key)}
<text x="70" y="46" font-size=".83" fill="#d4e7ee">Copper and mask checked against CAM.</text>
<text x="70" y="47.7" font-size=".83" fill="#d4e7ee">Targets sit outside the STEP body envelope.</text>
<text x="70" y="50.1" font-size=".83" fill="#d4e7ee">Check the actual solder fillet under magnification.</text>
<line x1="70" y1="54" x2="75" y2="54" stroke="#e6f1f4" stroke-width=".09"/>
<text x="70" y="55.5" font-size=".78" fill="#d4e7ee">5 mm in both panels</text>
</g>
</svg>
'''


def build(package, step=None):
    with ZipFile(package) as archive, TemporaryDirectory() as tmp:
        layers = {}
        for name in ('F_Cu', 'F_Mask', 'B_Cu', 'B_Mask', 'Edge_Cuts'):
            path = archive.extract(f'CAM/x61_accel-{name}.gbr', tmp)
            layers[name] = GerberFile.open(path)
        rfq = 'Checks/net.xml' in archive.namelist()
        cpl = 'A3-CPL-QUOTATION.csv' if rfq else 'A3-60R-CPL.csv'
        fitted = {row['Ref']: row for row in csv.DictReader(StringIO(
            archive.read(f'Assembly/{cpl}').decode('utf-8-sig')))}
        if step is None:
            spi_step = 'Assembly/A3-SPI-bias-assembly.step'
            quote_step = 'Assembly/A3-60R-assembly.step'
            if spi_step in archive.namelist() or quote_step in archive.namelist():
                member = spi_step if spi_step in archive.namelist() else quote_step
                step = Path(archive.extract(member, tmp))
            else:
                step = Path(archive.extract(f'Engineering-WWAN/{STEP.name}', tmp)) if rfq else STEP
        laminate, models = read_step(step)
        netlist = 'Checks/net.xml' if rfq else 'Review/net.xml'
        report, bodies = inspect(layers, archive.read(netlist), models, laminate, fitted)
    report = {'assembly': 'A3 60R', 'STEP_components_matched_to_CPL': len(fitted),
              'contact_basis': ('Nominal inscribed radius limited by the Cu flash, mask opening and '
                                'nearest STEP bounds. Solder fillets and probe approach are inspected physically.'),
              'coordinate_convention': 'Absolute KiCad mm. Bottom figure mirrors X with the USB edge up.',
              **report}
    return report, svg_preview(report, layers, bodies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=ASSEMBLY)
    parser.add_argument('--step', type=Path, help='Override the assembly STEP used for the access check')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    report, svg = build(args.package, args.step)
    if args.check:
        assert json.loads(REPORT.read_text(encoding='utf-8')) == report, 'Probe coordinates differ'
        assert DRAWING.read_text(encoding='utf-8') == svg, 'Probe drawing differs'
        with ZipFile(args.package) as archive:
            if 'Checks/net.xml' in archive.namelist():
                assert json.loads(archive.read('Checks/A3-USB-probe-map.json')) == report
                assert archive.read('Drawings/A3-USB-probe-map.svg').decode('utf-8') == svg
    else:
        REPORT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
        DRAWING.write_text(svg, encoding='utf-8', newline='\n')
    print(f"{len(report['capacitor_pairs'])} underside pairs and {len(report['top_testpoints'])} top contacts")


if __name__ == '__main__':
    main()
