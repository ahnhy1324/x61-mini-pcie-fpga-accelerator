
"""Stage KiCad sources for the A3 low-quantity assembly quote."""

import argparse
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from check_a3_first_article_sourcing import REPLACEMENTS
from stage_card_serdes_compact_filter import ROOT, update_schematic
from sync_card_metadata import _expression


SOURCE = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
SCHEMATICS = {
    'power': ('R9',),
    'power_sense_main': ('R104', 'R105'),
    'power_sense_analog': ('R110', 'R111'),
}


def revised_fields(part):
    _, mpn, value, maker, datasheet = part
    return {'Value': value, 'MPN': mpn, 'Manufacturer': maker, 'Datasheet': datasheet}


def stage(output):
    with ZipFile(SOURCE) as archive:
        for name in archive.namelist():
            if name.startswith(('Hardware/Card/', 'review/3d/vendor/')) and not name.endswith('/'):
                target = output / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
    hardware = output / 'Hardware/Card'
    for sheet, refs in SCHEMATICS.items():
        target = hardware / f'{sheet}.kicad_sch'
        update_schematic(target, {ref: revised_fields(REPLACEMENTS[ref]) for ref in refs})
        if sheet != 'power':
            text = target.read_text(encoding='utf-8')
            assert text.count('1.058 V UV (nom.)') == 1
            target.write_text(text.replace('1.058 V UV (nom.)', '1.063 V UV (nom.)'),
                              encoding='utf-8', newline='\n')
    # Retain the shared family pin symbol and replace the fitted device metadata
    # on every unit so the main and split U1 pages agree.
    old_u1, u1, _, _, _ = REPLACEMENTS['U1']
    for target in hardware.glob('*.kicad_sch'):
        text = target.read_text(encoding='utf-8')
        revised, count = re.subn(rf'(\(property "(?:Value|MPN)" "){old_u1}"',
                                 rf'\g<1>{u1}"', text)
        if count:
            target.write_text(revised, encoding='utf-8', newline='\n')

    target = hardware / 'x61_accel.kicad_pcb'
    board = target.read_text(encoding='utf-8')
    found = set()
    for match in reversed(list(re.finditer(r'\n\t\(footprint "', board))):
        start = match.start() + 2
        block = _expression(board, start)
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref not in REPLACEMENTS:
            continue
        expected = 'Value' if ref == 'U1' else 'MPN'
        assert f'(property "{expected}" "{REPLACEMENTS[ref][0]}"' in block
        revised = block
        for key, value in revised_fields(REPLACEMENTS[ref]).items():
            revised, count = re.subn(rf'(\(property "{key}" ")[^"]*"', rf'\g<1>{value}"', revised)
            assert count == 1 or (ref == 'U1' and key in ('Manufacturer', 'MPN')), (ref, key)
        board = board[:start] + revised + board[start+len(block):]
        found.add(ref)
    assert found == REPLACEMENTS.keys()
    target.write_text(board, encoding='utf-8', newline='\n')
    return hardware / 'x61_accel'


def export_checks(cli, project, output):
    schematic, pcb = (str(project.with_suffix(ext)) for ext in ('.kicad_sch', '.kicad_pcb'))
    layers = ','.join(('F.Cu', *(f'In{i}.Cu' for i in range(1, 7)), 'B.Cu',
                       'F.Paste', 'B.Paste', 'F.Mask', 'B.Mask', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts'))
    commands = (
        ('sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations',
         '-o', output / 'erc.json', schematic),
        ('pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity', '--exit-code-violations',
         '-o', output / 'drc.json', pcb),
        ('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', output / 'net.xml', schematic),
        ('sch', 'export', 'pdf', '-o', output / 'A3-small-lot-schematic.pdf', schematic),
        ('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '--exclude-dnp',
         '-o', output / 'pos.csv', pcb),
        ('pcb', 'export', 'gerbers', '--no-protel-ext', '-l', layers, '-o', output / 'cam', pcb),
        ('pcb', 'export', 'drill', '--excellon-separate-th', '--excellon-oval-format', 'route',
         '-o', output / 'cam', pcb),
    )
    for command in commands:
        subprocess.run((str(cli), *map(str, command)), check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--kicad-cli', type=Path, help='Export KiCad checks and manufacturing plots')
    args = parser.parse_args()
    output = args.output.resolve()
    project = stage(output)
    if args.kicad_cli:
        export_checks(args.kicad_cli, project, output)
