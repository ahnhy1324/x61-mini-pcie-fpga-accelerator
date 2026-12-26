"""Stage and verify the 330 pF cold-start population on compact-flash A3."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import warnings
from zipfile import ZipFile

from build_a3_first_article_rfq import BOM, CPL, csv_bytes, manufacturing_commands, verify_variant
from build_a3_spi_first_article_rfq import OUTPUT as CONTROL, json_bytes, zip_bytes
from build_b1_12v_monitor_schematic import replace_symbol_fields
from check_a3_pcie_startup import A3_NTC_QUOTE, FAST_CT_MPN, FAST_CT_REFS, FAST_CT_VALUE, dnp_refs, inspect_a3
from check_a3_x61_fit import bounds, read_step_instances
from check_card_core_monitor_connectivity import read_netlist
from package_a3_spi_bias import objects
from stage_a3_first_article_sourcing import ROOT, export_checks, revised_fields
from gerbonara import ExcellonFile, GerberFile


PART_SOURCE = 'https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1E331GA01D/7363116'
REPLACEMENTS = dict.fromkeys(FAST_CT_REFS, ('GRM0335C1H102JE01D', FAST_CT_MPN,
                                          FAST_CT_VALUE, 'Murata', PART_SOURCE))
GUIDE = ROOT / 'docs/manufacturing/a3-fast-ct-trial.md'
REPORT = ROOT / 'docs/data/a3-fast-ct-trial.json'
OUTPUT = ROOT / 'review/a3-spi-bias/A3-330pF-TIMING-TRIAL.zip'
NATIVE_PREFIXES = ('Hardware/Card/', 'review/3d/vendor/')
STEP_MEMBER = 'Assembly/A3-60R-assembly.step'
NTC_REPORT = ROOT / 'docs/data/a3-ntc-fast-ct-trial.json'
NTC_OUTPUT = A3_NTC_QUOTE.with_name('A3-NTC-330PF-TIMING-TRIAL.zip')


def stage(work, baseline):
    names = [name for name in baseline if name.startswith(NATIVE_PREFIXES) and not name.endswith('/')]
    for name in names:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(baseline[name])
    project = work / 'Hardware/Card/x61_accel'
    fields = {ref: revised_fields(part) for ref, part in REPLACEMENTS.items()}
    sources = {
        project.with_name('power_sense_main.kicad_sch'): ('C140', 'C143'),
        project.with_name('power_sense_analog.kicad_sch'): ('C146',),
        project.with_suffix('.kicad_pcb'): FAST_CT_REFS,
    }
    for path, refs in sources.items():
        source = path.read_text(encoding='utf-8')
        for ref in refs:
            source = replace_symbol_fields(source, ref, footprint=path.suffix == '.kicad_pcb', **fields[ref])
        if path.suffix == '.kicad_sch':
            label = '(comment 1 "PCB HARDWARE REVIEW - NOT FOR FABRICATION")'
            assert source.count(label) == 1, path
            source = source.replace(label, '(comment 1 "330 pF ASSEMBLY TRIAL - ENGINEERING ONLY")')
        path.write_text(source, encoding='utf-8', newline='\n')
    return project, names


def export_step_and_sheets(cli, project, work):
    step, pdf = work / 'trial.step', work / 'A3-330pF-sheets-14-15.pdf'
    subprocess.run([cli, 'pcb', 'export', 'step', '--force', '--no-dnp', '--subst-models', '--cut-vias-in-body',
                    '-o', str(step), str(project.with_suffix('.kicad_pcb'))], check=True)
    subprocess.run([cli, 'sch', 'export', 'pdf', '--pages', '14,15', '-o', str(pdf),
                    str(project.with_suffix('.kicad_sch'))], check=True)
    return step, pdf


def cam_evidence(work, baseline):
    # The released top stencil includes the approved paste-only correction.
    # Its corresponding unmodified KiCad plot is compared to the new raw plot.
    comparison = dict(baseline)
    for side in ('F', 'B'):
        name = f'{side}_Paste.gbr'
        comparison[f'CAM/x61_accel-{name}'] = baseline[f'Checks/Raw-{name}']
    counts = {}
    for name, prior in comparison.items():
        if not name.startswith('CAM/') or Path(name).suffix not in ('.gbr', '.drl'):
            continue
        fresh = work / 'cam' / Path(name).name
        parser = GerberFile if name.endswith('.gbr') else ExcellonFile
        with warnings.catch_warnings():
            # KiCad writes G90 after M95. Both files use absolute coordinates.
            warnings.filterwarnings('ignore', '.*G90.*header statement found', SyntaxWarning)
            before = parser.from_string(prior.decode('ascii'))
            after = parser.open(fresh)
        assert objects(before) == objects(after), name
        if parser is GerberFile:
            assert before.file_attrs['.FileFunction'] == after.file_attrs['.FileFunction'], name
            assert before.file_attrs.get('.FilePolarity') == after.file_attrs.get('.FilePolarity'), name
        assert manufacturing_commands(prior) == manufacturing_commands(fresh.read_bytes()), name
        counts[fresh.name] = len(after.objects)
    return comparison, counts


def trial_guide(ntc):
    if not ntc:
        return GUIDE.read_bytes()
    guide = (ROOT/'docs/manufacturing/a3-ntc-fast-ct-trial.md').read_text(encoding='utf8')
    repo = 'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/'
    for local, link in (('../../review/', repo+'review/'), ('../data/a3-ntc-fast-ct-trial.json','Checks/A3-330pF-verification.json'),
                        ('../',repo+'docs/'), ('b1-11-mini-startup.md',repo+'docs/manufacturing/b1-11-mini-startup.md'),
                        ('a3-ntc-first-article.md',repo+'docs/manufacturing/a3-ntc-first-article.md')):
        guide = guide.replace(']('+local, ']('+link)
    return guide.encode('utf8')


def assemble(cli, work, output, *, baseline_path=CONTROL, report_path=REPORT):
    with ZipFile(baseline_path) as archive:
        baseline = {name: archive.read(name) for name in archive.namelist()}
    ntc = 'Assembly/A3-NTC-assembly.step' in baseline
    step_member = 'Assembly/A3-NTC-assembly.step' if ntc else STEP_MEMBER
    bom_member, cpl_member = (('Assembly/A3-NTC-BOM-QUOTATION.csv', 'Assembly/A3-NTC-CPL-QUOTATION.csv')
                              if ntc else (BOM, CPL))
    if ntc:
        baseline[BOM], baseline[CPL] = baseline[bom_member], baseline[cpl_member]
    project, native_names = stage(work, baseline)
    export_checks(cli, project, work)
    step, pdf = export_step_and_sheets(cli, project, work)
    comparison, cam = cam_evidence(work, baseline)
    counts = {'sheets': 18, 'net_count': 429} if ntc else {}
    bom, cpl, proof = verify_variant(work, comparison, REPLACEMENTS, PART_SOURCE, **counts)
    assert len(bom) == len(cpl) == (286 if ntc else 275)

    baseline_step = work / 'baseline.step'
    baseline_step.write_bytes(baseline[step_member])
    old_board, old = read_step_instances(baseline_step)
    board, models = read_step_instances(step)
    assert bounds(board) == bounds(old_board)
    assert models.keys() == old.keys() == bom.keys()
    assert all(bounds(model) == bounds(old[ref][1]) for ref, (_, model) in models.items())

    old_xml = baseline['Checks/net.xml']
    xml = (work / 'net.xml').read_bytes()
    assert dnp_refs(old_xml) == dnp_refs(xml)
    previous = inspect_a3(*read_netlist(BytesIO(old_xml)), dnp_refs(old_xml))
    trial = inspect_a3(*read_netlist(BytesIO(xml)), dnp_refs(xml))
    assert previous['undervoltage_dividers'] == trial['undervoltage_dividers']
    assert previous['connections'] == trial['connections']
    assert sum(cam[name] for name in cam if name.endswith('.drl')) == (663 if ntc else 656)
    analog_key = 'aligned_start_with_later_u20_offset_sensitivity_ms'
    payload_key = 'power_to_payload_aligned_start_example_ms'
    old_model, new_model = previous['timer_model_ms'], trial['timer_model_ms']
    proof.update({
        'scope': 'Assembly trial; keep the 1 nF first-article BOM as the control.',
        'gerber_and_drill_object_counts': cam,
        'matching_step_instance_bounds': len(models),
        'capacitance_and_package_source': PART_SOURCE,
        'control_timer_model_ms': old_model,
        'trial_timer_model_ms': new_model,
        'analog_time_saved_ms': old_model[analog_key] - new_model[analog_key],
        'additive_33_ms_fpga_init_sensitivity': {
            name: {'power_to_payload_ms': [delay + 33 for delay in model[payload_key]],
                   'remaining_to_120_ms': [120 - 33 - delay for delay in reversed(model[payload_key])]}
            for name, model in (('1nF', old_model), ('330pF', new_model))
        },
        'trial_timer_parts': trial['timing_parts'],
        'voltage_dividers': trial['undervoltage_dividers'],
    })
    files = {name: (work / name).read_bytes() for name in native_names}
    files.update({name: data for name, data in baseline.items()
                  if name.startswith('CAM/') and Path(name).suffix in ('.gbr', '.gbrjob', '.drl', '.ipc')})
    files.update({bom_member: csv_bytes(bom), cpl_member: csv_bytes(cpl), step_member: step.read_bytes(),
                  'Review/' + pdf.name: pdf.read_bytes(), 'START-HERE.md': trial_guide(ntc),
                  'Checks/ERC.json': (work / 'erc.json').read_bytes(),
                  'Checks/DRC.json': (work / 'drc.json').read_bytes(), 'Checks/net.xml': xml,
                  'Checks/A3-330pF-verification.json': json_bytes(proof)})
    if ntc:
        for name in ('CAM/A3-via-in-pad.csv', 'CAM/A3-NTC-all-via-process.csv', 'Checks/A3-NTC-mask-gap.csv'):
            files[name] = baseline[name]
        files['a3-ntc-inrush.md'] = (ROOT/'docs/manufacturing/a3-ntc-inrush.md').read_bytes()
        files['Review/A3-NTC-330pF-schematic.pdf'] = (work / 'A3-small-lot-schematic.pdf').read_bytes()
    output.write_bytes(zip_bytes(files))
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()
    report_path.write_bytes(json_bytes(proof))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--kicad-cli', required=True, type=Path)
    parser.add_argument('--ntc', action='store_true', help='Stage the three capacitors on the A3 NTC card')
    args = parser.parse_args()
    if args.ntc:
        assemble(str(args.kicad_cli.resolve()), args.work.resolve(), NTC_OUTPUT,
                 baseline_path=A3_NTC_QUOTE, report_path=NTC_REPORT)
    else:
        assemble(str(args.kicad_cli.resolve()), args.work.resolve(), OUTPUT)
