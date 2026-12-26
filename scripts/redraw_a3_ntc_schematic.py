"""Redraw the active A3 NTC review sheets and verify both fitted populations."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
from uuid import UUID, uuid5
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from sync_card_metadata import _expression


CHANGED = ('x61_accel', 'power_sense_main', 'power_sense_analog', 'power_sequence', 'power_kelvin', 'thermal_window')
SHEETS = ('Hardware/Card/', 'Small-Lot/Hardware/Card/')
PCB = 'Hardware/Card/x61_accel.kicad_pcb'


def nodes(text, kind):
    for match in re.finditer(r'^\s*\(' + kind + r'\s', text, flags=re.MULTILINE):
        start = text.index('(', match.start())
        yield _expression(text, start)


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new, 1)


def identity(key):
    return str(uuid5(UUID('670d6ab6-c2a1-4bff-af44-47dcc837f3b6'), key))


def note(text, x, y, key, *, size=1.55, bold=False):
    font = f'(size {size} {size})' + (' (bold yes)' if bold else '')
    return (f'(text "{text}" (at {x:g} {y:g} 0) (effects (font {font}) (justify left)) '
            f'(uuid "{identity(key)}"))')


def wire(a, b, key):
    x, y = a
    u, v = b
    assert a != b and (x == u or y == v)
    return (f'(wire (pts (xy {x:g} {y:g}) (xy {u:g} {v:g})) (stroke (width 0) (type default)) '
            f'(uuid "{identity(key)}"))')


def junction(x, y, key):
    return f'(junction (at {x:g} {y:g}) (diameter 0) (color 0 0 0 0) (uuid "{identity(key)}"))'


def label(net, x, y, key, *, left=False):
    angle, align = (180, 'right') if left else (0, 'left')
    return (f'(global_label "{net}" (shape passive) (at {x:g} {y:g} {angle}) '
            f'(effects (font (size 1.15 1.15)) (justify {align})) (uuid "{identity(key)}"))')


def added(text, items):
    return text.rstrip()[:-1] + '\n' + '\n'.join(items) + '\n)\n'


def note_style(text, headings):
    for item in tuple(nodes(text, 'text')):
        name = re.search(r'\(text "([^"]+)"', item)[1]
        if name not in headings and not re.search(r'\(size (?:1\.1|1\.2) (?:1\.1|1\.2)\)', item):
            continue
        target = '1.75 1.75' if name in headings else '1.45 1.45'
        revised = re.sub(r'\(size [\d.]+ [\d.]+\)', f'(size {target})', item, count=1)
        text = once(text, item, revised)
    return text


def move_symbol(item, x, y):
    item = re.sub(r'\(at [\d.]+ [\d.]+ 0\)', f'(at {x:g} {y:g} 0)', item, count=1)
    for name, offset in (('Reference', -1.27), ('Value', 1.27)):
        pattern = rf'(\(property "{name}" "[^"]+" )\(at [\d.]+ [\d.]+ 0\) \(effects \(font \(size 1 1\)\)\)'
        item, count = re.subn(pattern, lambda m: m[1] +
                             f'(at {x+3.81:g} {y+offset:g} 0) (effects (font (size 1 1)) (justify left))', item)
        assert count == 1, name
    return item


def sequence(text):
    coordinates = {'R178': (68.58, 171.45), 'R179': (125.73, 171.45),
                   'C169': (194.31, 184.15), 'C171': (166.37, 184.15)}
    for item in tuple(nodes(text, r'symbol\s+\(lib_id')):
        ref = re.search(r'\(property "Reference" "([^"]+)"', item)[1]
        if ref in coordinates:
            text = once(text, item, move_symbol(item, *coordinates[ref]))
    old_wires = (
        ((44.45,124.46),(44.45,119.38)), ((44.45,132.08),(44.45,137.16)),
        ((92.71,124.46),(92.71,119.38)), ((92.71,132.08),(92.71,137.16)),
        ((139.7,187.96),(139.7,182.88)), ((139.7,195.58),(139.7,200.66)),
        ((177.8,186.69),(177.8,181.61)), ((177.8,194.31),(177.8,199.39)),
        ((147.32,151.13),(142.24,151.13)), ((147.32,156.21),(142.24,156.21)),
        ((180.34,151.13),(185.42,151.13)), ((180.34,156.21),(185.42,156.21)),
        ((180.34,161.29),(185.42,161.29)), ((200.66,127),(200.66,156.21)),
    )
    wire_ends = {frozenset(ends) for ends in old_wires}
    for item in tuple(nodes(text, 'wire')):
        ends = frozenset(tuple(map(float, xy)) for xy in re.findall(r'\(xy ([\d.]+) ([\d.]+)\)', item))
        if ends in wire_ends:
            text = once(text, item, '')
            wire_ends.remove(ends)
    assert not wire_ends, wire_ends
    old_labels = {(44.45,119.38),(44.45,137.16),(92.71,119.38),(92.71,137.16),(139.7,182.88),
                  (139.7,200.66),(177.8,181.61),(177.8,199.39),(142.24,151.13),(142.24,156.21),
                  (185.42,151.13),(185.42,156.21),(185.42,161.29)}
    for item in tuple(nodes(text, 'global_label')):
        xy = tuple(map(float, re.search(r'\(at ([\d.]+) ([\d.]+) \d+\)', item).groups()))
        if xy in old_labels:
            text = once(text, item, '')
            old_labels.remove(xy)
    assert not old_labels, old_labels
    for item in tuple(nodes(text, 'text')):
        if item.startswith(('(text "TH1:', '(text "U20.16', '(text "C171 delays', '(text "R178 and R179')):
            text = once(text, item, '')
    additions = [
        note('U45 on sheet 18 drives separate hot and cold inputs.', 25.4, 111.76, 's16-driver'),
        note('R178 / R179 pull a disconnected comparator signal low.', 25.4, 118.11, 's16-pulls'),
        note('U44 and U20 both sink INPUT_OK. R116 pulls it up.', 25.4, 124.46, 's16-wired-and'),
        note('C171 sets the recovery delay after both thermal inputs are valid.', 25.4, 130.81, 's16-delay'),
        label('THERM_COOL', 54.61, 151.13, 's16-cool', left=True),
        label('THERM_WARM', 102.87, 156.21, 's16-warm', left=True),
        label('VIN_PROTECTED', 194.31, 168.91, 's16-vin'),
        label('CT_THERMAL_OK', 166.37, 173.99, 's16-ct', left=True),
        label('GND', 68.58, 185.42, 's16-g1', left=True),
        label('GND', 125.73, 185.42, 's16-g2', left=True),
        label('GND', 166.37, 194.31, 's16-g3', left=True),
    ]
    runs = (
        ((54.61,151.13),(68.58,151.13),(147.32,151.13)),
        ((102.87,156.21),(125.73,156.21),(147.32,156.21)),
        ((68.58,151.13),(68.58,167.64)), ((68.58,175.26),(68.58,185.42)),
        ((125.73,156.21),(125.73,167.64)), ((125.73,175.26),(125.73,185.42)),
        ((180.34,151.13),(200.66,151.13)), ((200.66,127),(200.66,151.13),(200.66,156.21)),
        ((180.34,156.21),(194.31,156.21),(194.31,168.91),(194.31,180.34)),
        ((180.34,161.29),(184.15,161.29),(184.15,173.99),(166.37,173.99),(166.37,180.34)),
        ((166.37,187.96),(166.37,194.31),(194.31,194.31),(194.31,187.96)),
    )
    additions.extend(wire(a, b, f's16-{i}-{j}') for i, run in enumerate(runs)
                     for j, (a, b) in enumerate(zip(run, run[1:])))
    additions.extend(junction(*xy, f's16-dot-{i}') for i, xy in
                     enumerate(((68.58,151.13),(125.73,156.21),(200.66,151.13))))
    return added(text, additions)


def thermal(text):
    text = once(text, '(rev "A3 NTC trial")', '(rev "A3 NTC")')
    text = once(text, 'ENGINEERING SCHEMATIC TRIAL', 'PCB HARDWARE REVIEW - NOT FOR FABRICATION')
    text = once(text, 'Nominal 60 C trip, 50 C restart.', 'Default R173: 59.8 C trip / 49.8 C restart (TH1).')
    text = once(text, 'U44 on sheet 16 requires both outputs high. U20 independently qualifies VIN.',
                'Both comparator outputs must be high for U44 to release the inhibit on sheet 16.')
    return added(text, [
        note('Temperature and open/short response', 306.07, 151.13, 's18-states', size=1.75, bold=True),
        note('State', 306.07, 165.10, 's18-state', bold=True),
        note('COOL', 362.0, 165.10, 's18-cool', bold=True),
        note('WARM', 380.0, 165.10, 's18-warm', bold=True),
        *[note(s, x, 174.0 + 8.89*i, f's18-{i}-{j}')
          for i, row in enumerate((('In window', 'H', 'H'), ('Hot / TH1 short', 'L', 'H'),
                                  ('Cold / TH1 open', 'H', 'L')))
          for j, (s, x) in enumerate(zip(row, (306.07,366,384), strict=True))],
        note('TH1 is the PCB sensor. FPGA junction', 306.07, 210.82, 's18-sensor1'),
        note('temperature is checked on the assembled card.', 306.07, 215.90, 's18-sensor2'),
    ])


def edit(name, text):
    if name == 'x61_accel':
        text = once(text, 'Core and aux enables; U42 trip', 'Core and aux enables; U44 inhibit')
        text = once(text, 'sheets 14-17 for power supervision.', 'sheets 14-18 for power and thermal supervision.')
        text = once(text, '(sheet (at 508 248) (size 55 12)', '(sheet (at 430 248) (size 41 15)')
        text = once(text, '"thermal_window" (at 508 247 0)', '"thermal_window" (at 430 247 0)')
        text = once(text, '"thermal_window.kicad_sch" (at 508 261 0)',
                    '"thermal_window.kicad_sch" (at 430 264 0)')
        return added(text, [
            note('18 - Thermal window', 431.5, 251.5, 's1-thermal-title', size=1.1),
            note('TH1 and TLV1812 comparators', 431.5, 256, 's1-thermal-summary', size=0.9),
            note('Hot/cold limits and sensor faults', 431.5, 260, 's1-thermal-states', size=0.9),
        ])
    if name == 'power_sense_main':
        for prev_y, y in (('128.27', '134.62'), ('121.92', '127'), ('110.49', '119.38'), ('104.14', '113.03')):
            text = once(text, f'(at 27.94 {prev_y} 0)', f'(at 27.94 {y} 0)')
    if name == 'power_sequence':
        text = sequence(text)
        text = once(text, '"Default-low enables" (at 198.12 190.5 0)',
                    '"Default-low enables" (at 201.93 194.31 0)')
    if name == 'thermal_window':
        text = thermal(text)
    # Keep repeated net names legible without changing symbol pin definitions.
    for item in tuple(nodes(text, 'global_label')):
        revised = re.sub(r'\(size (?:\.85|0\.85|1\.05) (?:\.85|0\.85|1\.05)\)',
                         '(size 1.15 1.15)', item, count=1)
        if revised != item:
            text = once(text, item, revised)
    return note_style(text, {'Supply bypass', 'Release timers', 'Enable chain', 'Thermal override of INPUT_OK',
                             'Monitor pull-ups and probe points', 'Default-low enables', 'Unused gate',
                             'U22 power and bypass', 'Thermistor divider and filter', 'Dual comparator',
                             'Local bypass', 'Upper temperature limit', 'Lower temperature limit'})


def net_signature(data):
    root = ET.fromstring(data)
    nets = {n.get('name'): {tuple(sorted(item.attrib.items())) for item in n.findall('node')}
            for n in root.findall('./nets/net')}
    parts = {}
    for comp in root.findall('./components/comp'):
        properties = Counter(ET.tostring(item) for item in comp
                             if item.tag in ('value', 'footprint', 'datasheet', 'description', 'fields',
                                             'property', 'libsource'))
        parts[comp.get('ref')] = properties
    return nets, parts


def run(cli, *args):
    subprocess.run([str(cli), *map(str, args)], check=True)


def build(cli, source, work):
    work.mkdir(parents=True, exist_ok=False)
    files = {}
    proof = {'edited_sheets': [1, 14, 15, 16, 17, 18], 'populations': {}}
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(SHEETS) and not name.endswith('/'):
                archive.extract(name, work)
        for idx, prefix in enumerate(SHEETS):
            folder = work / prefix
            for name in CHANGED:
                member = prefix + name + '.kicad_sch'
                path = work / member
                path.write_text(edit(name, path.read_text(encoding='utf-8')), encoding='utf-8', newline='\n')
                files[member] = path.read_bytes()
            population = 'small-lot' if idx else 'base'
            step = work / (population + '-checks')
            step.mkdir()
            root = folder / 'x61_accel.kicad_sch'
            pcb = root.with_suffix('.kicad_pcb')
            archive_prefix = 'Small-Lot/' if idx else ''
            reports = step / 'net.xml', step / 'erc.json', step / 'drc.json'
            netlist, erc, drc = reports
            run(cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', netlist, root)
            nets, parts = net_signature(netlist.read_bytes())
            assert (nets, parts) == net_signature(archive.read(archive_prefix + 'Checks/net.xml'))
            run(cli, 'sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations', '-o', erc, root)
            run(cli, 'pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity',
                '--exit-code-violations', '-o', drc, pcb)
            erc_sheets = json.loads(erc.read_bytes())['sheets']
            drc_report = json.loads(drc.read_bytes())
            assert len(erc_sheets) == 18 and not any(sheet['violations'] for sheet in erc_sheets)
            assert not any(drc_report[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
            assert pcb.read_bytes() == archive.read(archive_prefix + PCB)
            proof['populations'][population] = {
                'sheets': len(erc_sheets), 'nets': len(nets), 'components': len(parts),
                'net_connectivity_and_component_fields_match': True, 'pcb_matches_pre_edit': True,
                'erc': 0, 'drc': 0, 'unconnected': 0, 'schematic_parity': 0,
            }
            for report in reports:
                files[archive_prefix + 'Checks/' + report.name] = report.read_bytes()
            pdf_member = ('Small-Lot/A3-NTC-small-lot-schematic.pdf' if idx else
                          'Schematic/A3-NTC-schematics.pdf')
            pdf = step / Path(pdf_member).name
            run(cli, 'sch', 'export', 'pdf', '-o', pdf, root)
            files[pdf_member] = pdf.read_bytes()
            if idx == 0:
                for pages, filename in (('4,7,8,14,15', 'A3-NTC-P2-sheets.pdf'),
                                        ('14,15,16,17,18', 'A3-NTC-power-thermal-sheets.pdf')):
                    run(cli, 'sch', 'export', 'pdf', '--pages', pages, '-o', step / filename, root)
                    files['Schematic/' + filename] = (step / filename).read_bytes()
        files['Checks/A3-NTC-schematic-review.json'] = (json.dumps(proof, indent=2) + '\n').encode('utf-8')
        output = work / 'schematic-files.zip'
        with ZipFile(output, 'w') as amended:
            for member in sorted(set(archive.namelist()) | files.keys()):
                data = files[member] if member in files else archive.read(member)
                amended.writestr(ZipInfo(member), data, compress_type=ZIP_DEFLATED, compresslevel=7)
        with ZipFile(output) as amended:
            assert amended.testzip() is None


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path, help='A3 NTC RFQ archive before the drawing revision')
    cli.add_argument('work', type=Path, help='New output directory for the revised archive and KiCad reports')
    cli.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = cli.parse_args()
    build(args.kicad_cli, args.source.resolve(), args.work.resolve())
