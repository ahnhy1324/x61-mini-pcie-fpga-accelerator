"""Render a same-scale before/after detail of the IO_OK and GND Gerbers."""

from html import escape
from pathlib import Path
from zipfile import ZipFile

from build_a3_ntc_rfq import OUTPUT as RFQ
from check_a3_stencil import GerberFile, MM
from gerbonara.graphic_objects import Flash, Line


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review/a3-ntc-push-pull'
MEMBER = 'CAM/x61_accel-In3_Cu.gbr'


def view(data, x, heading, ring):
    objects = GerberFile.from_string(data.decode('ascii')).objects
    scale, base_y = 180, 155
    minimum_x, minimum_y = 102.58, 108.44

    def point(px, py):
        return x + (px - minimum_x) * scale, base_y + (-py - minimum_y) * scale

    svg = [f'<text x="{x}" y="100" class="subtitle">{escape(heading)}</text>',
           f'<text x="{x}" y="128" class="caption">{ring} µm minimum modeled annular ring</text>',
           f'<rect x="{x}" y="{base_y}" width="378" height="327" fill="#f0f5f8" stroke="#b4c4cc"/>',
           f'<clipPath id="clip{x}"><rect x="{x}" y="{base_y}" width="378" height="327"/></clipPath>',
           f'<g clip-path="url(#clip{x})">']
    for native in objects:
        if not isinstance(native, (Flash, Line)) or not native.polarity_dark:
            continue
        obj = native.converted(MM)
        net = obj.attrs.get('.N', [''])[0]
        is_gnd = isinstance(obj, Flash) and abs(obj.x - 103.05) < 1e-6 and abs(obj.y + 109.2125) < 1e-6
        if net != 'IO_OK' and not is_gnd:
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
    svg.append(f'<text x="{x + 185}" y="282" class="caption">IO_OK · 0.125 mm</text>')
    svg.append(f'<text x="{x + 26}" y="366" class="caption">GND via</text>')
    svg.append(f'<path d="M{x+284},455h45" stroke="#294b60" stroke-width="2"/><text x="{x+277}" y="444"'
               ' class="caption">0.25 mm</text>')
    return svg


def render(before, after):
    return '\n'.join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="852" height="563" viewBox="0 0 852 563"'
        ' role="img" aria-labelledby="title desc"><title id="title">A3 NTC via land and track detail</title>'
        '<desc id="desc">Same-scale In3 Gerber details showing one GND via and IO_OK.</desc>',
        '<style>text{font-family:Segoe UI,Arial,sans-serif;fill:#1e3c50}.title{font-size:27px;font-weight:700}'
        '.subtitle{font-size:19px;font-weight:700}.caption{font-size:14px}</style>',
        '<rect width="852" height="563" fill="#fbfcfd"/>',
        '<text x="27" y="43" class="title">A3 NTC · GND via beside IO_OK on In3</text>',
        *view(before, 28, 'First article', '63.5'),
        *view(after, 447, 'Local DFM candidate', '78.5'),
        '<text x="27" y="516" class="caption">Orange · selected GND land   Blue · IO_OK copper'
        '   White center · modeled Ø0.232 mm tool</text>',
        '<text x="27" y="540" class="caption">Inner-layer Gerber objects in the same window. Ring values include'
        ' drill plotting offset and a 20 µm radial loss budget.</text></svg>',
        '',
    ])


if __name__ == '__main__':
    with ZipFile(RFQ) as original, ZipFile(REVIEW / 'A3-NTC-LOCAL-DFM-ENGINEERING.zip') as candidate:
        image = render(original.read(MEMBER), candidate.read(MEMBER))
    (REVIEW / 'A3-NTC-local-dfm.svg').write_text(image, encoding='utf-8', newline='\n')
