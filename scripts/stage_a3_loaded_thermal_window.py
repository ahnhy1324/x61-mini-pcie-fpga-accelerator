
"""Stage the U46 divider that also supplies the LP5912 minimum load."""

import argparse
from pathlib import Path
import re
from zipfile import ZipFile

from stage_a3_60ohm_comparison import COMPARISON, ORIGINAL, PARTS, TDK
from stage_a3_thermal_window import LOADED_RESISTORS
from stage_card_direct_monitor import note, substitute
from stage_card_serdes_compact_filter import ROOT, update_schematic
from sync_card_metadata import _expression


BASE = ROOT / 'review/a3-direct-monitor/A3-thermal-window-routed-review.zip'
BEAD_MODEL = Path('review/3d/vendor/TDK_MPZ1608Y600_ENVELOPE.step')


def update_pcb(path, changes, bead_model):
    source = path.read_text(encoding='utf-8')
    updated = set()
    for match in reversed(list(re.finditer(r'\n\t\(footprint "', source))):
        start = match.start() + 2
        block = _expression(source, start)
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref not in changes:
            continue
        revised = block
        for field, value in changes[ref].items():
            revised, count = re.subn(rf'(\(property "{field}" ")[^"]*"', rf'\g<1>{value}"', revised)
            assert count == 1 or (count == 0 and field in ('Datasheet', 'HeightMax_mm')), (ref, field)
        if bead_model and ref in PARTS:
            assert ORIGINAL in block
            revised, count = re.subn(r'(\(model ")[^"]+"', rf'\g<1>{bead_model}"', revised)
            assert count == 1
        source = source[:start] + revised + source[start + len(block):]
        updated.add(ref)
    assert updated == changes.keys()
    path.write_text(source, encoding='utf-8', newline='\n')


def stage(output, use_60ohm=False):
    if output.exists() or not output.is_relative_to(ROOT / 'build'):
        raise ValueError('Choose a new output directory under build/.')
    with ZipFile(BASE) as source:
        for name in source.namelist():
            if name.startswith(('Hardware/Card/', 'review/3d/vendor/')) and not name.endswith('/'):
                source.extract(name, output)
    project = output / 'Hardware/Card'
    resistor_changes = {
        ref: {
            'Value': f'{ohms / 1000:g}k 1%' if ohms >= 1000 else f'{ohms:g}R 1%',
            'MPN': mpn,
            'Datasheet': f'https://www.yageogroup.com/component-documentation/download/specsheet/{mpn}',
        }
        for ref, ohms, mpn in LOADED_RESISTORS
    }
    sequence = project / 'power_sequence.kicad_sch'
    update_schematic(sequence, resistor_changes)
    sheet = sequence.read_text(encoding='utf-8')
    # Align both C172 fields clear of its plates and explain why the divider
    # values affect regulator accuracy as well as the monitor thresholds.
    for text, old, new in (
        ('Reference" "C172', '398.78 73.66', '397.51 73.66'),
        ('Value" "100n 10V X7R', '398.78 76.2', '397.51 76.2'),
    ):
        field = f'(property "{text}" (at {old} 0) (effects (font (size 1 1))))'
        revised = f'(property "{text}" (at {new} 0) (effects (font (size 1 1)) (justify left)))'
        sheet = substitute(sheet, field, revised)
    sheet = substitute(sheet, 'Route R168 separately to the sensor supply at U42.5 / C151.1.',
                       'R168 senses the supply at U42.5 / C151.1 through a separate trace.')
    sheet = sheet.rstrip()[:-1] + '\n' + note(
        'R168-R170 also supply the 1 mA minimum load for U45 output accuracy.',
        310, 91.44, 'thermal-window-minimum-load') + '\n)\n'
    sequence.write_text(sheet, encoding='utf-8', newline='\n')
    changes = resistor_changes
    model_ref = None
    if use_60ohm:
        fields = {'Value': COMPARISON, 'MPN': COMPARISON, 'Datasheet': TDK,
                  'HeightMax': '0.95', 'HeightMax_mm': '0.95'}
        beads = dict.fromkeys(PARTS, fields)
        update_schematic(project / 'filters.kicad_sch', beads)
        changes = changes | beads
        (output / BEAD_MODEL).write_bytes((ROOT / BEAD_MODEL).read_bytes())
        model_ref = f'${{KIPRJMOD}}/../../{BEAD_MODEL.as_posix()}'
    update_pcb(project / 'x61_accel.kicad_pcb', changes, model_ref)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--60ohm', dest='use_60ohm', action='store_true')
    args = parser.parse_args()
    stage(args.output.resolve(), args.use_60ohm)
