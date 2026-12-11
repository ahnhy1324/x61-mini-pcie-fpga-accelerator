"""Build and cross-check the B1.10 Mini-only 3.3 V and CEM AUX populations."""

import argparse
from collections import Counter
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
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


def stage_schematics(native, population, removed, added):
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
        notes = SHEET_NOTES[population].get(sheet.name, {})
        if edits or notes:
            for offset, length, new in reversed(edits):
                text = text[:offset] + new + text[offset + length:]
            for before, after in notes.items():
                source = f'(text "{before}"'
                assert text.count(source) == 1, source
                text = text.replace(source, f'(text "{after}"', 1)
            sheet.write_text(text, encoding='utf-8', newline='\n')
    assert changed == removed | added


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


def export(cli, work, stem):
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
    run(['pcb', 'export', 'step', '--no-dnp', '--force', '-o', str(work / 'B1.10-assembly.step')], pcb_file)
    run(['sch', 'export', 'pdf', '-o', str(work / 'B1.10-schematic.pdf')], sch)


def csv_rows(data):
    return list(csv.DictReader(StringIO(data.decode('utf-8-sig'))))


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
    for ref in (added | removed):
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


def build(cli, source, destination, work):
    work.mkdir(parents=True, exist_ok=True)
    with ZipFile(source) as base:
        output = {'START-HERE.md': (ROOT / 'docs/manufacturing/b1-10-populations.md').read_bytes()}
        for name, (removed, added) in PROFILES.items():
            directory = work / name
            native = directory / NATIVE
            for member in base.namelist():
                if member.startswith((NATIVE.parent.as_posix() + '/', 'review/3d/vendor/')):
                    base.extract(member, directory)
            stage_libraries(native, cli)
            stage_schematics(native, name, removed, added)
            layout = native.with_suffix('.kicad_pcb')
            project = native.with_suffix('.kicad_pro')
            prior_settings = project.read_bytes()
            pcb.GetSettingsManager().LoadProject(str(project))
            board = pcb.LoadBoard(str(layout))
            stage_pcb(board, removed, added)
            pcb.SaveBoard(str(layout), board)
            project.write_bytes(prior_settings)
            export(cli, directory, native)
            cpl, cam, report = verify(base, board, directory, removed, added)
            files = {member: (directory / member).read_bytes() for member in base.namelist()
                     if member.startswith((NATIVE.parent.as_posix() + '/', 'review/3d/vendor/'))}
            for footprint in LIBRARY_NAMES.values():
                member = NATIVE.parent / 'bench.pretty' / f'{footprint}.kicad_mod'
                files[member.as_posix()] = (directory / member).read_bytes()
            files.update(cam)
            files.update({path: base.read(path) for path in ('CAM/B1.10.ipc', 'CAM/pcie_interface_bench-job.gbrjob')})
            files.update({f'Verification/{item}': (directory / item).read_bytes()
                          for item in ('ERC.json', 'DRC.json', 'net.xml')})
            files.update({'Assembly/BOM.csv': (directory / 'BOM.csv').read_bytes(), 'Assembly/CPL.csv': cpl,
                          'Assembly/B1.10-assembly.step': (directory / 'B1.10-assembly.step').read_bytes(),
                          'Review/B1.10-schematic.pdf': (directory / 'B1.10-schematic.pdf').read_bytes(),
                          'Verification/population.json': json_bytes(report)})
            output.update({name + '/' + key: data for key, data in files.items()})
            print(name, report)
    destination.write_bytes(zip_bytes(output))
    with ZipFile(destination) as complete:
        assert complete.testzip() is None and set(complete.namelist()) == output.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=REVIEW / 'B1.10-POPULATION-OPTIONS.zip')
    parser.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = parser.parse_args()
    build(args.kicad_cli, args.source, args.output, args.work.resolve())
