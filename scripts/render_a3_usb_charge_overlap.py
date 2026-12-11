"""Render the first-article USB startup model beside its early-load stress case."""
import argparse
import json
from pathlib import Path

from a3_usb_charge_overlap import SIMULATION_US
from check_a3_usb_startup import ROOT, run


def plot(report, traces):
    items = []
    for index, (case, title) in enumerate((
        ('4V40_slow_input_hi_C', 'Cold start with delayed load'),
        ('4V40_early_0p70A_70pct_stress', 'Early load stress at 0.70 A'),
    )):
        left = 78 + index * 515
        def x(t):
            return left + t / SIMULATION_US * 448

        def y(v):
            return 316 - v / 5 * 215

        rail_y = y(report['cases'][case]['uvlo_fall'])
        items.append(f'<text x="{left}" y="89" class="heading">{title}</text>')
        for voltage in range(6):
            items.append(f'<path d="M{left} {y(voltage)}h448" class="grid"/>'
                         f'<text x="{left-13}" y="{y(voltage)+4}" text-anchor="end">{voltage}</text>')
        for time in range(0, SIMULATION_US + 1, 1000):
            items.append(f'<path d="M{x(time)} 101v215" class="grid"/>'
                         f'<text x="{x(time)}" y="338" text-anchor="middle">{time/1000:g}</text>')
        items.append(f'<path d="M{left} {rail_y}h448" stroke="#747f8a" stroke-dasharray="4 4"/>'
                     f'<text x="{left+8}" y="{rail_y-7}">2.82 V falling UVLO</text>')
        for variant in ('fitted', 'comparison'):
            style = '' if variant == 'fitted' else ' stroke-dasharray="7 4"'
            for column, color in ((1, '#196c9a'), (2, '#ab5600')):
                points = ' '.join(f'{x(row[0]):.2f},{y(row[column]):.2f}' for row in traces[variant, case])
                items.append(f'<polyline points="{points}" fill="none" stroke="{color}" '
                             f'stroke-width="2.15"{style}/>')
        items.append(f'<text x="{left+224}" y="361" text-anchor="middle">Time from U31 output ramp (ms)</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 435" role="img">
<title>A3 60-ohm USB-C buck startup at a fixed 4.40 V at J3</title>
<style>
text {{font: 14px 'Segoe UI', sans-serif;fill:#182938}}
.title {{font-size:26px;font-weight:700}} .heading {{font-size:18px;font-weight:700}}
.grid {{stroke:#e1e7ec;stroke-width:1}}
</style>
<rect width="1100" height="435" fill="#fff"/>
<text x="34" y="36" class="title">A3 USB-C startup at 4.40 V at J3</text>
<text x="34" y="60">Averaged model · voltages in V · early-load scenario assumes zero mux delay and 70% buck efficiency</text>
{''.join(items)}
<path d="M78 394h28" stroke="#196c9a" stroke-width="2.5"/><text x="114" y="399">U32 VIN</text>
<path d="M218 394h28" stroke="#ab5600" stroke-width="2.5"/><text x="254" y="399">U32 VOS</text>
<path d="M392 394h28" stroke="#182938" stroke-width="2.5"/><text x="428" y="399">30.1 kΩ fitted</text>
<path d="M592 394h28" stroke="#182938" stroke-width="2.5" stroke-dasharray="7 4"/>
<text x="628" y="399">27.4 kΩ comparison</text>
</svg>
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('netlist', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    caps = json.loads((ROOT / 'docs/data/card-capacitor-characteristics.json').read_bytes())['parts']
    _, report, traces = run(args.netlist, caps, include_overlap=True)
    args.output.write_text(plot(report, traces), encoding='utf-8', newline='\n')
