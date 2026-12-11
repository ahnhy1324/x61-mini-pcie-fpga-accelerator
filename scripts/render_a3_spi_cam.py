"""Render each current A3 production Gerber and both drill layers."""

import argparse
from pathlib import Path
import sys
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))

from gerbonara import ExcellonFile, GerberFile
from resvg_py import svg_to_bytes


SOURCE = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
DESTINATION = ROOT / 'review/assets/artwork/card-spi'
LAYERS = (
    'F_Cu', *(f'In{i}_Cu' for i in range(1, 7)), 'B_Cu', 'F_Mask', 'B_Mask',
    'F_Paste', 'B_Paste', 'F_Silkscreen', 'B_Silkscreen', 'Edge_Cuts',
)
BACKGROUND = '#152334'
COLORS = {'Cu': '#de965d', 'Mask': '#a1dcbd', 'Paste': '#bde3ff',
          'Silkscreen': '#f1f4f8', 'PTH': '#7bd2f1', 'NPTH': '#fbe19d'}


def render(package, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(package) as archive:
        def art(layer, extension, parser):
            source = archive.read(f'CAM/x61_accel-{layer}.{extension}')
            return parser.from_string(source.decode('ascii'))

        def objects(file, color):
            return ''.join(map(str, file.svg_objects(fg=color, bg=BACKGROUND)))

        frame = objects(art('Edge_Cuts', 'gbr', GerberFile), '#9bb1c4')

        def save(layer, geometry):
            # The same top-view CAD frame applies to every output, including B.Cu.
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="880" height="1450" viewBox="98.5 68.5 33 54">'
                   f'<rect x="98.5" y="68.5" width="33" height="54" fill="{BACKGROUND}"/>'
                   f'<g transform="scale(1,-1)">{geometry}{frame}</g></svg>')
            (output / f'x61_accel-{layer}.png').write_bytes(svg_to_bytes(svg_string=svg, width=620))

        for layer in LAYERS:
            color = COLORS.get(layer.rsplit('_', 1)[-1])
            save(layer, objects(art(layer, 'gbr', GerberFile), color) if color else '')
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', '.*G90.*header statement found', SyntaxWarning)
            for layer in ('PTH', 'NPTH'):
                save(layer, objects(art(layer, 'drl', ExcellonFile), COLORS[layer]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=DESTINATION)
    args = parser.parse_args()
    render(args.package, args.output)
