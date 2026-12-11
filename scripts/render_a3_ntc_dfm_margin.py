"""Render a same-scale before/after detail of the IO_OK and GND Gerbers."""

from html import escape
import json
from pathlib import Path
from zipfile import ZipFile

from build_a3_ntc_rfq import OUTPUT as RFQ
from check_a3_stencil import GerberFile, MM
from gerbonara.graphic_objects import Flash, Line


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review/a3-ntc-push-pull'
MEMBER = 'CAM/x61_accel-In3_Cu.gbr'


def view(data, x, heading, metric, *, center=(103.05, 109.2125),
         net='IO_OK', nearby='IO_OK · 0.125 mm'):
    objects = GerberFile.from_string(data.decode('ascii')).objects
    scale, base_y = 180, 155
    # Add space above the modeled hole for the angled sense-track detail.
    minimum_x = center[0] - (.75 if net != 'IO_OK' else .47)
    minimum_y = center[1] - (.90 if net != 'IO_OK' else .7725)

    def point(px, py):
        return x + (px - minimum_x) * scale, base_y + (-py - minimum_y) * scale

    svg = [f'<text x="{x}" y="100" class="subtitle">{escape(heading)}</text>',
           f'<text x="{x}" y="128" class="caption">{escape(metric)}</text>',
           f'<rect x="{x}" y="{base_y}" width="378" height="327" fill="#f0f5f8" stroke="#b4c4cc"/>',
           f'<clipPath id="clip{x}"><rect x="{x}" y="{base_y}" width="378" height="327"/></clipPath>',
           f'<g clip-path="url(#clip{x})">']
    for native in objects:
        if not isinstance(native, (Flash, Line)) or not native.polarity_dark:
            continue
        obj = native.converted(MM)
        is_gnd = isinstance(obj, Flash) and abs(obj.x - center[0]) < 1e-6 and abs(obj.y + center[1]) < 1e-6
        if obj.attrs.get('.N', [''])[0] != net and not is_gnd:
            continue
        width = obj.aperture.equivalent_width(MM) * scale
        if isinstance(obj, Line):
            a, b = point(obj.x1, obj.y1), point(obj.x2, obj.y2)
            svg.append(f'<path d="M{a[0]:.3f},{a[1]:.3f} L{b[0]:.3f},{b[1]:.3f}"'
                       f' stroke="#18778c" stroke-width="{width:.3f}" stroke-linecap="round"/>')
        else:
            cx, cy = point(obj.x, obj.y)
            svg.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{width/2:.3f}" fill="#b76635"/>')
            if is_gnd:
                svg.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{.232 * scale / 2:.3f}" fill="white"'
                           ' stroke="#8a552e" stroke-width="1"/>')
    svg.append('</g>')
    label_x = x + (186 if net == "IO_OK" else 235)
    label_y = 282 if net == "IO_OK" else 321
    svg.append(f'<text x="{label_x}" y="{label_y}" class="caption">{escape(nearby)}</text>')
    svg.append(f'<text x="{x + 26}" y="366" class="caption">GND via</text>')
    svg.append(f'<path d="M{x+284},455h45" stroke="#294b60" stroke-width="2"/><text x="{x+277}" y="444"'
               ' class="caption">0.25 mm</text>')
    return svg


def render(before, after, *, gap=None):
    if gap is None:
        title = 'A3 NTC · GND via beside IO_OK on In3'
        metrics = ['63.5 µm modeled ring', '78.5 µm modeled ring']
        options = {}
        note = 'Ring values include plotting offset and the 20 µm radial loss allowance.'
    else:
        title = f'A3 NTC · {gap["sense_net"]} on {gap["layer"]}'
        metrics = [f'{value * 1000:.1f} µm tool edge to sense track'
                   for value in gap['tool_to_selected_track_before_after_mm']]
        options = {'center': gap['xy_mm'], 'net': gap['sense_net'], 'nearby': 'Sense track · 0.125 mm'}
        note = 'Both values include the measured Gerber-to-drill plotting offset.'
    return '\n'.join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="852" height="563" viewBox="0 0 852 563"'
        ' role="img" aria-labelledby="title desc"><title id="title">A3 NTC via land and track detail</title>'
        '<desc id="desc">Same-scale Gerber details showing one GND via and its adjacent track.</desc>',
        '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#1e3c50}.title{font-size:27px;font-weight:700}'
        '.subtitle{font-size:19px;font-weight:700}.caption{font-size:14px}</style>',
        '<rect width="852" height="563" fill="#fbfcfd"/>',
        f'<text x="27" y="43" class="title">{escape(title)}</text>',
        *view(before, 28, 'First article', metrics[0], **options),
        *view(after, 447, 'Local DFM candidate', metrics[1], **options),
        '<text x="27" y="516" class="caption">Orange = GND land · Blue = adjacent copper'
        ' · White = modeled Ø0.232 mm tool</text>',
        f'<text x="27" y="540" class="caption">{escape(note)}</text></svg>',
        '',
    ])


if __name__ == '__main__':
    with ZipFile(RFQ) as original, ZipFile(REVIEW / 'A3-NTC-LOCAL-DFM-ENGINEERING.zip') as candidate:
        image = render(original.read(MEMBER), candidate.read(MEMBER))
        report = json.loads(candidate.read('Checks/A3-NTC-local-dfm.json'))
        gap = report['selected_sense_track_gaps'][0]
        layer = 'CAM/x61_accel-' + gap['layer'].replace('.', '_') + '.gbr'
        sense_image = render(original.read(layer), candidate.read(layer), gap=gap)
    (REVIEW / 'A3-NTC-local-dfm.svg').write_text(image, encoding='utf-8', newline='\n')
    (REVIEW / 'A3-NTC-drill-to-sense.svg').write_text(sense_image, encoding='utf-8', newline='\n')
