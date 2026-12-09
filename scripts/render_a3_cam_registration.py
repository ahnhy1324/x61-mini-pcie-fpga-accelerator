"""Render A3 front CAM and U1 land positions in one coordinate system.

Pass the extracted CAM-REVIEW-ONLY directory from the current A3 review ZIP.
Run with KiCad Python and the fabrication audit dependencies.
"""
import argparse
from collections import Counter
from pathlib import Path
import sys

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/fabrication-deps'))
from gerbonara import LayerStack
from gerbonara.apertures import CircleAperture
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM, Tag
from resvg_py import svg_to_bytes


def render(board_path, cam_dir, output):
    stack = LayerStack.from_files([*cam_dir.glob('*.gbr'), *cam_dir.glob('*.drl')])
    copper = stack.graphic_layers['top', 'copper']
    mask = stack.graphic_layers['top', 'mask']
    paste = stack.graphic_layers['top', 'paste']
    board = pcbnew.LoadBoard(str(board_path))
    bga = board.FindFootprintByReference('U1')
    lands = {
        tuple(round(value, 6) for value in pcbnew.ToMM(pad.GetPosition())): pad
        for pad in bga.Pads()
    }
    assert len(lands) == 381

    diameters = {}
    for name, layer, margin in (
        ('Cu', copper, lambda pad: 0),
        ('mask', mask, lambda pad: pad.GetSolderMaskExpansion(pcbnew.F_Mask)),
        ('paste', paste, lambda pad: pad.GetSolderPasteMargin(pcbnew.F_Paste).x),
    ):
        sizes = {round(pcbnew.ToMM(pad.GetSize().x + 2 * margin(pad)), 6) for pad in lands.values()}
        assert len(sizes) == 1, (name, sizes)
        diameter = diameters[name] = sizes.pop()
        hits = Counter()
        for shape in layer.objects:
            if not isinstance(shape, Flash) or not isinstance(shape.aperture, CircleAperture):
                continue
            if name == 'Cu' and shape.attrs.get('.P', (None,))[0] != 'U1':
                continue
            flash = shape.converted(MM)
            center = (round(flash.x, 6), round(-flash.y, 6))
            if center in lands and abs(flash.aperture.equivalent_width(MM) - diameter) < 1e-6:
                hits[center] += 1
        assert hits == Counter(lands.keys()), (name, hits.total())

    layers = [
        ('F.Cu', copper, '#dd824f'),
        ('F.Mask openings', mask, '#eee09e'),
        ('F.Silkscreen', stack.graphic_layers['top', 'silk'], '#fcfcfc'),
        ('Edge.Cuts', stack.graphic_layers['mechanical', 'outline'], '#77aab1'),
        ('PTH drill and slots', stack.drill_pth, '#893988'),
        ('NPTH drill and slots', stack.drill_npth, '#f38dbe'),
    ]
    backdrop = '#182b34'
    groups = ''.join(
        str(Tag('g', list(layer.svg_objects(fg=color, bg=backdrop)), **{'aria-label': label}))
        for label, layer, color in layers
    )
    drill_count = len(stack.drill_pth.objects) + len(stack.drill_npth.objects)
    radius = diameters['Cu'] / 2
    marks = ''.join(f'<circle cx="{x}" cy="{y}" r="{radius}"/>' for x, y in sorted(lands))
    legend_items = [(label, color) for label, _, color in layers] + [('U1 KiCad pad outline', '#94f5ff')]
    legend = ''.join(
        f'<text x="132" y="{75.6 + index * 1.32}" font-size="0.66" fill="{color}">{label}</text>'
        for index, (label, color) in enumerate(legend_items)
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="97.5 64 50.5 58.5">
<rect x="97.5" y="64" width="50.5" height="58.5" fill="{backdrop}"/>
<g transform="scale(1 -1)">{groups}</g>
<g fill="none" stroke="#94f5ff" stroke-width="0.025">{marks}</g>
<g font-family="Segoe UI, sans-serif" fill="#f5f7f7">
<text x="100" y="66.8" font-size="1.3" font-weight="700">A3 front CAM registration</text>
<text x="100" y="68.4" font-size="0.66">8-layer routed PCB · shared absolute coordinates in mm</text>
<text x="132" y="73.8" font-size="0.8" font-weight="700">Overlaid layers</text>
{legend}
<text x="132" y="86.5" font-size="0.62">381 U1 Cu / mask / paste centers</text>
<text x="132" y="87.8" font-size="0.62">{diameters['Cu']:.2f} Cu / {diameters['mask']:.2f} mask / {diameters['paste']:.2f} paste</text>
<text x="132" y="89.1" font-size="0.62">{drill_count} drill / slot records</text>
</g></svg>'''
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1600))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board', type=Path, default=ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb')
    parser.add_argument('--cam', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    render(args.board, args.cam, args.output)
