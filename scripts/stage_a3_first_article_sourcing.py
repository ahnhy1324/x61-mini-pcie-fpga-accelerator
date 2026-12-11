
"""Stage KiCad sources for the A3 low-quantity assembly quote."""

import argparse
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from a3_usb_charge_overlap import R131_TRIAL
from check_a3_first_article_sourcing import REPLACEMENTS, ROOT
from repair_ipcd356_via_mask import repair
from sync_card_metadata import _expression


SOURCE = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
SCHEMATICS = {
    'power': ('R9',),
    'power_sense_main': ('R104', 'R105'),
    'power_sense_analog': ('R110', 'R111'),
}
TX_REPLACEMENTS = {ref: REPLACEMENTS[ref] for ref in ('R110', 'R111')}


def revised_fields(part, *, height_key=None):
    _, mpn, value, maker, datasheet = part
    result = {'Value': value, 'MPN': mpn, 'Manufacturer': maker, 'Datasheet': datasheet}
    if height_key and mpn == REPLACEMENTS['R9'][1]:
        result[height_key] = '0.40'
    return result


def stage(output, *, tx_only=False, usb_only=False, source=SOURCE):
    from stage_card_serdes_compact_filter import update_schematic

    parts = {'R131': R131_TRIAL} if usb_only else TX_REPLACEMENTS if tx_only else REPLACEMENTS
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(('Hardware/Card/', 'review/3d/vendor/')) and not name.endswith('/'):
                target = output / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
    hardware = output / 'Hardware/Card'
    sheets = {'source_selection': ('R131',)} if usb_only else SCHEMATICS
    for sheet, refs in sheets.items():
        changed = {ref: revised_fields(parts[ref], height_key='HeightMax') for ref in refs if ref in parts}
        if not changed:
            continue
        target = hardware / f'{sheet}.kicad_sch'
        update_schematic(target, changed)
        if usb_only:
            text = target.read_text(encoding='utf-8')
            title = '(title "USB main power and source mux")'
            assert text.count(title) == 1
            target.write_text(text.replace(title, '(title "USB test only - R131 27.4k")'),
                              encoding='utf-8', newline='\n')
        if sheet.startswith('power_sense'):
            text = target.read_text(encoding='utf-8')
            assert text.count('1.058 V UV (nom.)') == 1
            text = text.replace('1.058 V UV (nom.)', '1.063 V UV (nom.)')
            if tx_only:
                title = 'Core group supervisor and input rail dividers'
                assert text.count(title) == 1
                text = text.replace(title, 'Core group supervisor and input rail dividers - TX rework trial')
            target.write_text(text, encoding='utf-8', newline='\n')
    # Retain the shared family pin symbol and replace the fitted device metadata
    # on every unit so the main and split U1 pages agree.
    if 'U1' in parts:
        old_u1, u1, _, _, _ = parts['U1']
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
        if ref not in parts:
            continue
        if usb_only:
            assert '(property "Value" "30.1k 1%"' in block
        else:
            expected = 'Value' if ref == 'U1' else 'MPN'
            assert f'(property "{expected}" "{parts[ref][0]}"' in block
        revised = block
        for key, value in revised_fields(parts[ref], height_key='HeightMax_mm').items():
            revised, count = re.subn(rf'(\(property "{key}" ")[^"]*"', rf'\g<1>{value}"', revised)
            if usb_only and count == 0 and key in ('Manufacturer', 'MPN'):
                new_field = (f'(property "{key}" "{value}" (at 0 0 0) (layer "F.Fab") '
                             '(hide yes) (effects (font (size 1 1))))')
                index = revised.index('(property "Value"')
                revised = revised[:index] + new_field + '\n\t\t' + revised[index:]
                count = 1
            assert count == 1 or (ref == 'U1' and key in ('Manufacturer', 'MPN')), (ref, key)
        board = board[:start] + revised + board[start+len(block):]
        found.add(ref)
    assert found == parts.keys()
    target.write_text(board, encoding='utf-8', newline='\n')
    return hardware / 'x61_accel'


def export_checks(cli, project, output, *, tx_only=False, usb_only=False):
    schematic, pcb = (str(project.with_suffix(ext)) for ext in ('.kicad_sch', '.kicad_pcb'))
    layers = ','.join(('F.Cu', *(f'In{i}.Cu' for i in range(1, 7)), 'B.Cu',
                       'F.Paste', 'B.Paste', 'F.Mask', 'B.Mask', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts'))
    pdf = ('--pages', '15', '-o', output / 'A3-TX-rework-sheet15.pdf') if tx_only else (
        '-o', output / 'A3-small-lot-schematic.pdf')
    if usb_only:
        pdf = ('--pages', '10', '-o', output / 'A3-USB-R131-sheet10.pdf')
    commands = (
        ('sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations',
         '-o', output / 'erc.json', schematic),
        ('pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity', '--exit-code-violations',
         '-o', output / 'drc.json', pcb),
        ('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', output / 'net.xml', schematic),
        ('sch', 'export', 'pdf', *pdf, schematic),
        ('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '--exclude-dnp',
         '-o', output / 'pos.csv', pcb),
        ('pcb', 'export', 'gerbers', '--no-protel-ext', '-l', layers, '-o', output / 'cam', pcb),
        ('pcb', 'export', 'drill', '--excellon-separate-th', '--excellon-oval-format', 'route',
         '-o', output / 'cam', pcb),
    )
    for command in commands:
        subprocess.run((str(cli), *map(str, command)), check=True)
    if tx_only or usb_only:
        ipc = output / ('usb.ipc' if usb_only else 'tx.ipc')
        subprocess.run((str(cli), 'pcb', 'export', 'ipcd356', '-o', str(ipc), pcb), check=True)
        ipc.write_bytes(repair(Path(pcb), ipc.read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--kicad-cli', type=Path, help='Export KiCad checks and manufacturing plots')
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument('--tx-only', action='store_true', help='Engineering rework at R110 and R111 only')
    variant.add_argument('--usb-only', action='store_true', help='Engineering rework at R131 only')
    args = parser.parse_args()
    output = args.output.resolve()
    project = stage(output, tx_only=args.tx_only, usb_only=args.usb_only)
    if args.kicad_cli:
        export_checks(args.kicad_cli, project, output, tx_only=args.tx_only, usb_only=args.usb_only)
