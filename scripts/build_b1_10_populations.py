"""Build and cross-check the Mini 3.3 V and CEM AUX carrier populations."""

import argparse
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import re
import subprocess
from zipfile import ZipFile

import pcbnew as pcb

from build_a3_ntc_rfq import json_bytes, zip_bytes
from build_card_rfq import csv_bytes
from card_stack_display import _expression
from check_a3_ftdi_bypass_cam import drill_positions
from check_a3_pcie_startup import dnp_refs
from check_a3_stencil import flash_objects
from check_card_core_monitor_connectivity import read_netlist
from package_a3_ntc_via_lands import identical_plot


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review/b1-12v-monitor'
SOURCE = REVIEW / 'B1.10-CEM-ENGINEERING.zip'
NATIVE = Path('hardware/b1-12v-monitor/pcie_interface_bench')
PLOTS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts'
PROFILES = {
    'MINI-3V3': ({'R30'}, {'R32'}),
    'CEM-AUX': ({'R35', 'R46'}, {'R33', 'R47'}),
}
TIMER_REVIEW = ROOT / 'review/b1-cem-release-timer'
TIMER_SOURCE = TIMER_REVIEW / 'B1.11-CEM-RELEASE-ENGINEERING.zip'
TIMER_NATIVE = Path('hardware/b1-cem-release-timer/pcie_interface_bench')
LIBRARY_NAMES = {
    'Resistor_SMD:R_0603_1608Metric': 'R_0603_1608Metric_No_Paste',
    'bench:R_0603_1608Metric_Hand_Option': 'R_0603_1608Metric_Option_Machine',
}
NETS = {
    'M_1V5': {'JM1.6', 'JM1.28', 'JM1.48', 'TP11.1', 'R30.1'},
    'M_3V3': {'TP9.1', 'U3.5', 'R32.1'},
    'M_SENSE_1V5': {'U6.15', 'R30.2', 'R31.1', 'R32.2'},
    'M_PERST_N': {'U3.4', 'TP2.1', 'JM1.22'},
    'M_PI_PERST_N': {'JH1.16', 'U3.1'},
    'M_PWR_EN': {'JH1.13', 'U3.6', 'TP1.1'},
    'C_AUX': {'JC1.B10', 'TP17.1', 'R33.1'},
    'C_3V3': {'R35.1', 'TP13.1'},
    'C_SENSE_AUX': {'U5.13', 'R33.2', 'R35.2'},
    'C_AUX_INTERLOCK': {'U11.6', 'R46.2', 'R47.2'},
    'C_FAST_OK_AUX': {'U9.7', 'R47.1'},
    'PI5V_C': {'JH2.1', 'JH2.2', 'R46.1'},
    'PI5V_M': {'JH1.1', 'JH1.2'},
    'PSU_PG_IN': {'JG1.1', 'R55.1'},
    'C_PI_PERST_N': {'JH2.16', 'U4.1'},
    'C_PWR_EN': {'JH2.13', 'U4.6', 'TP4.1'},
    'C_RESET_SLOW_OK': {'U4.4', 'U15.2'},
    'C_PERST_N': {'JC1.A11', 'TP5.1', 'U14.4', 'R36.2'},
}


SHEET_NOTES = {
    'MINI-3V3': {
        'mini_power_monitor.kicad_sch': {
            'B1.10 trial. Sense both Mini rails after their current shunts.':
                'MINI-3V3 population. Only the Mini 3.3 V rail is required.',
            'Standard Mini population: fit R30 and omit R32. Supply both rails at JP1.':
                '3.3 V at JP1.2. Leave the JP1.3 supply disconnected.',
            '3.3 V-only DUT: remove R30 and fit 10k at R32 before omitting 1.5 V.':
                'R30 is DNP. R32 = 10k and R31 = 10k sense the 3.3 V rail.',
            'DNP by default': 'Fitted in MINI-3V3',
            'C12 sets the U6 recovery delay. Verify both rails and REFCLK before PERST# releases at TP2.':
                'C12 sets U6 recovery. Verify 3.3 V and REFCLK before PERST# releases at TP2.',
        },
    },
    'CEM-AUX': {
        'cem_power_monitor.kicad_sch': {
            'AUX required: remove R35, fit R33, then supply JP2.4. R34 stays fitted.':
                'CEM-AUX population. Supply 3.3 Vaux at JP2.4. R34 remains fitted.',
            'AUX optional: keep R35 fitted and R33 DNP. Never fit R33 and R35 together.':
                'R33 is fitted. R35 is DNP.',
        },
        'cem_fast_reset.kicad_sch': {
            'AUX required: fit R33 and R47. Remove R35 and R46.':
                'CEM-AUX: R33 and R47 fitted. R35 and R46 DNP.',
        },
    },
}


def stage_libraries(native, cli):
    """Use local footprint definitions matching the two stencil populations."""
    library = native.parent / 'bench.pretty'
    for original, updated in LIBRARY_NAMES.items():
        lib, name = original.split(':')
        root = library if lib == 'bench' else cli.parent.parent / 'share/kicad/footprints/Resistor_SMD.pretty'
        data = (root / f'{name}.kicad_mod').read_text(encoding='utf-8')
        data = data.replace(f'(footprint "{name}"', f'(footprint "{updated}"', 1)
        data = data.replace('"F.Cu" "F.Mask"', '"F.Cu" "F.Paste" "F.Mask"') if lib == 'bench' else data.replace(' "F.Paste"', '')
        (library / f'{updated}.kicad_mod').write_text(data, encoding='utf-8', newline='\n')


def annotate_sheet(sheet, data, notes):
    lines = []
    for x, y, size, message in notes:
        uid = uuid5(NAMESPACE_URL, f'b111/Mini/{sheet}/{x}/{y}')
        lines.append(f'(text "{message}" (at {x} {y} 0) (effects (font (size {size} {size})) '
                     f'(justify left)) (uuid "{uid}"))')
    head, mark, tail = data.rpartition(b'(embedded_fonts no)')
    assert mark and tail.strip() == b')'
    return head + ('\n'.join(lines) + '\n').encode() + mark + tail


def assembly_notes(native, populations):
    mini, aux = 'MINI-3V3' in populations, 'CEM-AUX' in populations
    mini_rails = '3.3 V' if mini else '3.3 V and 1.5 V'
    cem_rails = '3.3 V / 12 V' + (' / 3.3 Vaux' if aux else '')
    changes = {
        native.name: {
            'B1.11 / CEM 12 V MONITOR AND RESET TIMER': 'B1.11 / ' + ' + '.join(populations) + ' / C12 = 1.5 nF',
            'Mini 3.3V / 1.5V and optional USB data connection': f'Mini {mini_rails} and optional USB data connection',
            '3.3 V and optional 1.5 V interlock for JM1 PERST#': f'JM1 requires {mini_rails}. C12 = 1.5 nF',
            '3.3 V, 12 V and optional AUX interlock for JC1': f'JC1 requires {cem_rails}',
            'External supplies: Mini 3.3V / 1.5V; CEM 3.3V / 12V / 3.3Vaux. See power sheet for exact pins.':
                f'External supplies for Mini {mini_rails} or CEM {cem_rails}. Use one socket at a time.',
        },
        'mini_socket': {
            'Mini slot requires 3.3V and 1.5V according to the selected DUT.':
                '3.3 V only at JP1.2. Leave JP1.3 open.' if mini else 'Supply 3.3 V at JP1.2 and 1.5 V at JP1.3.',
            'See sheet 7 for 1.5 V population options and the manual cold-start sequence.':
                'See sheet 7 for the 1.5 nF timer. Compare R18.1, TP1 and R27.2 with TP2.',
        },
        'cem_power_monitor': {
            'B1.11 bench trial. CEM main rails and optional AUX are sensed downstream of the shunts.':
                f'B1.11 JC1. Sense {cem_rails} after the shunts.',
        },
    }
    for name, notes in changes.items():
        path = native.parent / (name + '.kicad_sch')
        data = path.read_bytes()
        for old, new in notes.items():
            assert data.count(old.encode()) == 1
            data = data.replace(old.encode(), new.encode())
        if name == native.name:
            data = annotate_sheet(name, data, [(x, y, 1.65, f'PAGE {n}') for n, x, y in (
                (6, 224.79, 202), (7, 33.02, 202), (8, 224.79, 234),
                (9, 33.02, 234), (10, 224.79, 66.04))])
        path.write_bytes(data)


def stage_schematics(native, populations, removed, added, revision='B1.10'):
    changed = set()
    for sheet in native.parent.glob('*.kicad_sch'):
        text = sheet.read_text(encoding='utf-8')
        edits = []
        for match in re.finditer(r'\(symbol\s+\(lib_id ', text):
            part = _expression(text, match.start())
            reference = re.search(r'\(property "Reference" "([^"]+)"', part)[1]
            if reference not in removed | added:
                continue
            old, new = ('yes', 'no') if reference in added else ('no', 'yes')
            before, after = f'(dnp {old})', f'(dnp {new})'
            assert part.count(before) == 1
            footprint = re.search(r'\(property "Footprint" "([^"]+)"', part)[1]
            replacement = part.replace(f'"{footprint}"', f'"bench:{LIBRARY_NAMES[footprint]}"', 1)
            edits.append((match.start(), len(part), replacement.replace(before, after)))
            changed.add(reference)
        notes = {old: new for population in populations
                 for old, new in SHEET_NOTES[population].get(sheet.name, {}).items()}
        if edits or notes:
            for offset, length, new in reversed(edits):
                text = text[:offset] + new + text[offset + length:]
            for before, after in notes.items():
                source = f'(text "{before.replace("B1.10", revision)}"'
                assert text.count(source) == 1, source
                text = text.replace(source, f'(text "{after}"', 1)
            sheet.write_text(text, encoding='utf-8', newline='\n')
    assert changed == removed | added
    if revision == 'B1.11':
        assembly_notes(native, populations)


def stage_pcb(board, removed, added):
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    for reference in removed | added:
        fp = footprints[reference]
        assert fp.IsDNP() == (reference in added)
        assert fp.GetLayer() == pcb.F_Cu
        fp.SetDNP(reference in removed)
        identifier = fp.GetFPID()
        old = f'{identifier.GetLibNickname()}:{identifier.GetLibItemName()}'
        fp.SetFPID(pcb.LIB_ID('bench', LIBRARY_NAMES[old]))
        assert len(list(fp.Pads())) == 2
        for pad in fp.Pads():
            layers = pad.GetLayerSet()
            assert layers.Contains(pcb.F_Paste) == (reference in removed)
            if reference in added:
                layers.AddLayer(pcb.F_Paste)
            else:
                layers.RemoveLayer(pcb.F_Paste)
            pad.SetLayerSet(layers)


def export(cli, work, stem, revision='B1.10'):
    def run(command, board):
        subprocess.run([str(cli), *command, str(board)], check=True, cwd=ROOT)

    sch, pcb_file = stem.with_suffix('.kicad_sch'), stem.with_suffix('.kicad_pcb')
    run(['sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations',
         '-o', str(work / 'ERC.json')], sch)
    run(['pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity', '--exit-code-violations',
         '-o', str(work / 'DRC.json')], pcb_file)
    run(['sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(work / 'net.xml')], sch)
    run(['sch', 'export', 'bom', '--fields', 'Reference,Value,MPN,Footprint,${QUANTITY},${DNP}',
         '--labels', 'References,Value,MPN,Footprint,Qty,DNP', '--ref-range-delimiter', '',
         '-o', str(work / 'BOM.csv')], sch)
    run(['pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '--exclude-dnp',
         '-o', str(work / 'CPL.csv')], pcb_file)
    cam = str(work / 'CAM') + '/'
    run(['pcb', 'export', 'gerbers', '--precision', '6', '--no-protel-ext', '--subtract-soldermask',
         '--layers', PLOTS, '-o', cam], pcb_file)
    run(['pcb', 'export', 'drill', '--format', 'excellon', '--excellon-oval-format', 'route', '--excellon-separate-th',
         '-o', cam], pcb_file)
    run(['pcb', 'export', 'step', '--no-dnp', '--force', '-o', str(work / f'{revision}-assembly.step')], pcb_file)
    run(['sch', 'export', 'pdf', '-o', str(work / f'{revision}-schematic.pdf')], sch)


def csv_rows(data):
    return list(csv.DictReader(StringIO(data.decode('utf-8-sig'))))


def fitted_bom(data, fitted):
    rows = csv_rows(data)
    non_parts = {*(f'H{i}' for i in range(1, 7)), *(f'TP{i}' for i in range(1, 19))}
    purchasing = []
    purchased_refs = set()
    for row in rows:
        if row['DNP']:
            continue
        refs = {ref.strip() for ref in row['References'].split(',')}
        if refs <= non_parts:
            continue
        assert refs <= fitted and not refs & purchased_refs and row['MPN'], row
        assert len(refs) == int(row['Qty']), row
        purchased_refs.update(refs)
        purchasing.append(row)
    assert purchased_refs == fitted, fitted - purchased_refs
    return csv_bytes(list(rows[0]), purchasing)


def verify(base, board, work, removed, added):
    erc, drc = [json.loads((work / name).read_bytes()) for name in ('ERC.json', 'DRC.json')]
    assert len(erc['sheets']) == 10 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    previous = base.read('Verification/net.xml')
    new = (work / 'net.xml').read_bytes()
    nets, parts = read_netlist(BytesIO(new))
    old_nets, old_parts = read_netlist(BytesIO(previous))
    expected = {ref: (value, 'bench:' + LIBRARY_NAMES[footprint] if ref in added | removed else footprint, mpn)
                for ref, (value, footprint, mpn) in old_parts.items()}
    assert nets == old_nets and parts == expected
    assert dnp_refs(new) == (dnp_refs(previous) - added) | removed
    pin_inventory = {(pad.GetParentFootprint().GetReference(), pad.GetNumber()): pad.GetNetname()
                     for pad in board.GetPads() if pad.GetNumber()}
    for name, refs in NETS.items():
        for ref in refs:
            key = tuple(ref.split('.'))
            exact = pin_inventory[key]
            assert exact.rsplit('/', 1)[-1] == name and key in nets[exact], (ref, name, exact)

    prior = {row['Ref']: row for row in csv_rows(base.read('Assembly/CPL.csv'))}
    raw = {row['Ref']: row for row in csv_rows((work / 'CPL.csv').read_bytes())}
    base_fitted = {fp.GetReference() for fp in board.GetFootprints()
                   if not fp.IsDNP() and not fp.GetAttributes() & pcb.FP_EXCLUDE_FROM_POS_FILES}
    assert base_fitted == (prior.keys() - removed) | added
    assert base_fitted <= raw.keys()
    bom = csv_rows((work / 'BOM.csv').read_bytes())
    parsed_bom = {ref.strip(): row for row in bom for ref in row['References'].split(',')}
    for ref in added | removed:
        assert parsed_bom[ref]['MPN'] == parts[ref][2]
        assert bool(parsed_bom[ref]['DNP']) == (ref in removed)
    for key in prior.keys() - removed:
        assert raw[key] == prior[key], key
    assert all(raw[ref]['Side'] == 'top' for ref in added)
    cpl = csv_bytes(list(next(iter(prior.values()))), [raw[key] for key in sorted(base_fitted)])

    same, cam = 0, {}
    for name in (name for name in base.namelist() if name.startswith('CAM/') and name.endswith(('.gbr', '.drl'))):
        baseline = base.read(name)
        actual = (work / name).read_bytes()
        if name.endswith('-F_Paste.gbr'):
            old = [row[2] for row in flash_objects(baseline)]
            fresh = [row[2] for row in flash_objects(actual)]
            assert Counter(row for row in old if row[0] not in removed) == Counter(
                row for row in fresh if row[0] not in added)
            assert Counter(row[0] for row in old if row[0] in removed) == {ref: 2 for ref in removed}
            assert Counter(row[0] for row in fresh if row[0] in added) == {ref: 2 for ref in added}
            cam[name] = actual
        else:
            equal = drill_positions(actual) == drill_positions(baseline) if name.endswith('.drl') else identical_plot(actual, baseline)
            assert equal, name
            same += 1
            cam[name] = baseline
    assert same == 12
    report = {'changes': {'fit': sorted(added), 'dnp': sorted(removed)}, 'erc': 0, 'drc': 0, 'nets': len(nets),
              'unconnected': 0, 'schematic_parity': 0, 'assembly_positions': len(base_fitted),
              'verified_pins': sum(len(refs) for refs in NETS.values()), 'same_gerber_and_drill_geometries': same,
            'stencil': {'front_removed_pads': 2*len(removed), 'front_added_pads': 2*len(added)},
            'option_locations_mm': {ref: [float(raw[ref]['PosX']), -float(raw[ref]['PosY'])]
                                    for ref in sorted(added)}}
    return cpl, cam, report


def verify_timer_assembly(python, folder, removed, added, cpl, cam):
    base_step = folder.parent / 'B1.11-reference.step'
    step = folder / 'B1.11-assembly.step'
    refs = sorted(row['Ref'] for row in csv_rows(cpl))
    # Run Open CASCADE with its own Python, independent of KiCad's Python.
    code = """
import json, sys
from pathlib import Path
from check_a3_x61_fit import read_step
base_board, base_parts = read_step(Path(sys.argv[1]))
new_board, new_parts = read_step(Path(sys.argv[2]))
removed, added, fitted = map(json.loads, sys.argv[3:])
assert base_board == new_board
assert set(new_parts) == (set(base_parts) - set(removed)) | set(added)
assert set(new_parts) == set(fitted)
assert all(new_parts[ref] == base_parts[ref] for ref in set(base_parts) - set(removed))
print(json.dumps({'component_models': len(new_parts), 'board_bounds_mm': new_board,
                  'added_models': {ref: new_parts[ref] for ref in added}}))
"""
    result = subprocess.check_output([str(python), '-c', code, str(base_step), str(step),
                                      json.dumps(sorted(removed)), json.dumps(sorted(added)), json.dumps(refs)],
                                     cwd=ROOT / 'scripts', text=True)
    evidence = json.loads(result)
    # The new resistor STEP bodies must sit over their own two stencil centers.
    paste = [row[2] for row in flash_objects(cam['CAM/pcie_interface_bench-F_Paste.gbr'])]
    for ref, (_, box) in evidence['added_models'].items():
        centers = [(x, y) for name, x, y, _, _ in paste if name == ref]
        assert len(centers) == 2
        midpoints = [sum(values) / 2 for values in zip(*centers)]
        for axis, midpoint in enumerate(midpoints):
            assert abs(midpoint - (box[axis] + box[axis + 3]) / 2) < .001, (ref, axis)
    return evidence


def render_timer_paste(base, combined):
    """Plot the default and combined top stencils in the same three CAD windows."""
    from resvg_py import svg_to_bytes

    before, after = [[row[0] for row in flash_objects(data)] for data in (base, combined)]
    panels = []
    windows = (
        ('Mini 3.3 V', 'R30', 'R32', 104, 148, 6.5),
        ('CEM AUX sense', 'R35', 'R33', 201, 145.5, 13.5),
        ('CEM AUX interlock', 'R46', 'R47', 186.5, 65.5, 6),
    )
    for index, (title, default, option, x, y, height) in enumerate(windows):
        column = 12 + index * 395
        panels.append(f'<text x="{column}" y="24">{title} · {default} → {option}</text>')
        for offset, label, layer, ref, color in (
            (0, 'Default', before, default, '#e6ae77'),
            (174, 'Combined', after, option, '#7cd5c7'),
        ):
            origin = 36 + offset
            panels.append(f'<text x="{column}" y="{origin+18}" fill="{color}">{label} · {ref}</text>')
            artwork, marks = [], []
            for flash in layer:
                if not (x - 1 < flash.x < x + 10 and y - 1 < -flash.y < y + height + 1):
                    continue
                selected = flash.attrs['.C'] == (ref,)
                fill = color if selected else '#566a79'
                artwork.extend(str(item.to_svg(fill, '#102332')) for item in flash.to_primitives())
                if selected:
                    marks.append((flash.x, -flash.y))
            assert len(marks) == 2, ref
            cx, cy = (sum(values) / 2 for values in zip(*marks))
            panels.append(f'<svg x="{column}" y="{origin+29}" width="370" height="129" overflow="hidden" '
                          f'viewBox="{x} {y} 9 {height}"><rect x="{x}" y="{y}" width="9" height="{height}" fill="#102332"/>'
                          f'<g transform="scale(1,-1)">{"".join(artwork)}</g>'
                          f'<text x="{cx:.3f}" y="{max(m[1] for m in marks)+.67:.3f}" text-anchor="middle" '
                          f'font-size=".41" fill="{color}">{ref}</text></svg>')
    page = ('<svg xmlns="http://www.w3.org/2000/svg" width="1190" height="379" viewBox="0 0 1190 379">'
            '<rect width="1190" height="379" fill="#172733"/>'
            '<g fill="#eef4f7" font-family="sans-serif" font-size="17">'
            + ''.join(panels) + '</g></svg>')
    return svg_to_bytes(svg_string=page, width=1440)


def build(cli, source, destination, work, *, timer=False, step_python=None, report_path=None):
    work.mkdir(parents=True, exist_ok=True)
    revision = 'B1.11' if timer else 'B1.10'
    native_path = TIMER_NATIVE if timer else NATIVE
    guide = 'b1-11-populations.md' if timer else 'b1-10-populations.md'
    profiles = {name: (name,) for name in PROFILES}
    if timer:
        profiles['MINI-3V3-CEM-AUX'] = tuple(PROFILES)
    reports = {}
    with ZipFile(source) as base:
        output = {'START-HERE.md': (ROOT / 'docs/manufacturing' / guide).read_bytes()}
        if timer:
            (work / 'B1.11-reference.step').write_bytes(base.read('Assembly/B1.11-assembly.step'))
            repo = b'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/'
            for old, new in (
                (b'../../review/', repo + b'review/'),
                (b'../a3-b1-bring-up.md', repo + b'docs/a3-b1-bring-up.md'),
                (b'../bench-mechanical-design.md', repo + b'docs/bench-mechanical-design.md'),
                (b'b1-cem-release-timer.md', repo + b'docs/manufacturing/b1-cem-release-timer.md'),
                (b'b1-11-mini-startup.md', repo + b'docs/manufacturing/b1-11-mini-startup.md'),
                (b'../data/b1-11-populations.json', b'Verification/populations.json'),
            ):
                output['START-HERE.md'] = output['START-HERE.md'].replace(b'](' + old, b'](' + new)
        for name, populations in profiles.items():
            removed = set().union(*(PROFILES[option][0] for option in populations))
            added = set().union(*(PROFILES[option][1] for option in populations))
            directory = work / name
            native = directory / native_path
            members = [member for member in base.namelist()
                       if member.startswith((native_path.parent.as_posix() + '/', 'review/3d/vendor/'))]
            base.extractall(directory, members)
            stage_libraries(native, cli)
            stage_schematics(native, populations, removed, added, revision)
            layout = native.with_suffix('.kicad_pcb')
            project = native.with_suffix('.kicad_pro')
            prior_settings = project.read_bytes()
            pcb.GetSettingsManager().LoadProject(str(project))
            board = pcb.LoadBoard(str(layout))
            stage_pcb(board, removed, added)
            pcb.SaveBoard(str(layout), board)
            project.write_bytes(prior_settings)
            export(cli, directory, native, revision)
            cpl, cam, report = verify(base, board, directory, removed, added)
            if timer:
                report['step'] = verify_timer_assembly(step_python, directory, removed, added, cpl, cam)
                # The artwork comparison allows only stencil changes, so the shared IPC data still applies.
                report['shared_ipc_net_and_test_map'] = True
            reports[name] = report
            files = {member: (directory / member).read_bytes() for member in members}
            for footprint in LIBRARY_NAMES.values():
                member = native_path.parent / 'bench.pretty' / f'{footprint}.kicad_mod'
                files[member.as_posix()] = (directory / member).read_bytes()
            files.update(cam)
            files.update({path: base.read(path) for path in (f'CAM/{revision}.ipc', 'CAM/pcie_interface_bench-job.gbrjob')})
            files.update({f'Verification/{item}': (directory / item).read_bytes()
                          for item in ('ERC.json', 'DRC.json', 'net.xml')})
            bom = (directory / 'BOM.csv').read_bytes()
            if timer:
                files['Verification/BOM-all.csv'] = bom
                bom = fitted_bom(bom, {row['Ref'] for row in csv_rows(cpl)})
            files.update({'Assembly/BOM.csv': bom, 'Assembly/CPL.csv': cpl,
                          f'Assembly/{revision}-assembly.step': (directory / f'{revision}-assembly.step').read_bytes(),
                          f'Review/{revision}-schematic.pdf': (directory / f'{revision}-schematic.pdf').read_bytes(),
                          'Verification/population.json': json_bytes(report)})
            output.update({name + '/' + key: data for key, data in files.items()})
            print(name, report)
    if timer:
        evidence = json_bytes({'revision': revision, 'options': reports})
        output['Verification/populations.json'] = evidence
        report_path.write_bytes(evidence)
        stencil = 'CAM/pcie_interface_bench-F_Paste.gbr'
        with ZipFile(source) as base:
            drawing = render_timer_paste(base.read(stencil), output['MINI-3V3-CEM-AUX/' + stencil])
        output['Review/B1.11-combined-stencil.png'] = drawing
        (destination.parent / 'B1.11-combined-stencil.png').write_bytes(drawing)
    destination.write_bytes(zip_bytes(output))
    with ZipFile(destination) as complete:
        assert complete.testzip() is None and set(complete.namelist()) == output.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--timer', action='store_true', help='Build the B1.11 carrier options.')
    parser.add_argument('--step-python', type=Path, help='Python with Open CASCADE for B1.11 STEP verification.')
    parser.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = parser.parse_args()
    if args.timer and args.step_python is None:
        parser.error('--timer requires --step-python')
    source = TIMER_SOURCE if args.timer else SOURCE
    review = TIMER_REVIEW if args.timer else REVIEW
    revision = 'B1.11' if args.timer else 'B1.10'
    build(args.kicad_cli, args.source or source,
          args.output or review / f'{revision}-POPULATION-OPTIONS.zip', args.work.resolve(),
          timer=args.timer, step_python=args.step_python,
          report_path=ROOT / 'docs/data/b1-11-populations.json')
