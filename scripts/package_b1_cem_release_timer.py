"""Verify and package the four-layer B1.11 engineering comparison."""

import argparse
from io import BytesIO
import json
from math import dist, isclose
from pathlib import Path
import sys
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
for folder in ('routing-deps', 'fabrication-deps'):
    sys.path.insert(0, str(ROOT / 'build' / folder))

import pcbnew as pcb
from gerbonara import ExcellonFile, GerberFile
from gerbonara.utils import Tag

from audit_card_environment import Measurements
from audit_pcb_track_angles import off_angle_tracks, sharp_track_joins
from build_a3_ntc_rfq import json_bytes, zip_bytes
from build_b1_10_populations import csv_rows, csv_bytes, fitted_bom
from check_a3_ftdi_bypass_cam import drill_positions, flash_positions
from check_b1_10_channels import electrical_test, repair_via_masks, verify_channels, via_mask_flags
from check_b1_perst_release import PI_LINK_WAIT_NS, POWER_DELAY_NS
from check_card_core_monitor_connectivity import read_netlist
from package_a3_ntc_via_lands import identical_plot
from package_b1_rail_reset import tracks
from stage_b1_cem_release_timer import PI_OK, PROGRAM, SOURCE, TARGET, TIMER, TIMER_URL


PRIOR = Path('review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip')
REVIEW = Path('review/b1-cem-release-timer')
GUIDE = Path('docs/manufacturing/b1-cem-release-timer.md')
PROJECT = 'pcie_interface_bench'
FITTED = set(PROGRAM) | {'U22', 'C30'}


def tolerance():
    # Include initial R66 tolerance, 100 ppm/K from 25 C to -40 or 85 C,
    # and an additional 0.2% allowance for assembly and aging.
    rset_error = .01 + 100e-6 * 65 + .002
    nominal = 32768 * 191_000 / 50_000 / 1000
    minimum = nominal * (1 - rset_error) * .97
    maximum = nominal * (1 + rset_error) * 1.03
    u12 = [12, 28]  # TPS3808 CT open data-sheet timing row.
    recovery = [u12[0] + minimum, u12[1] + maximum]
    div_error = .001 + 25e-6 * 65 + .002
    a, b = 1_000_000, 523_000
    vref = 4.75
    assert 1 / (1/a + 1/b) < 500_000
    # DIV input leakage worst case uses the higher parallel resistance.
    leakage = 10e-9 / (1/a + 1/b) * (1 + div_error) / vref
    division_ratio = [b*(1-div_error)/(a*(1+div_error)+b*(1-div_error)) - leakage,
                      b*(1+div_error)/(a*(1-div_error)+b*(1+div_error)) + leakage]
    assert .34375 - .015 < division_ratio[0] <= division_ratio[1] < .34375 + .015
    host_wait = PI_LINK_WAIT_NS / 1e6
    power_setup = POWER_DELAY_NS['cem'] / 1e6
    assert recovery[0] >= power_setup and recovery[1] < host_wait
    return {
        'timer_MPN': TIMER, 'timer_datasheet': TIMER_URL,
        'div_code': 5, 'div_ratio': division_ratio, 'div_frequency_factor': 32768,
        'U22_Rset_fraction_error': rset_error, 'U22_nominal_ms': nominal,
        'U22_after_recognized_input_rising_ms': [minimum, maximum],
        'U12_CT_open_ms': u12, 'U5_existing_reset_delay_ms': [160, 240],
        'U12_plus_U22_ms': recovery,
        'early_power_good_credit_ms_before_100ms_is_lost': recovery[0] - power_setup,
        'Pi_nominal_time_left_ms_at_zero_host_hold_U5_prequalified': host_wait - recovery[1],
        'U22_typical_power_on_startup_ms': 500 * 191_000 / 50_000 / 1000,
        'scope': 'U12 and U22 are powered in specification, U22 has finished startup before U12 rises, '
                 'and U5 is already qualified in the Pi margin example. The model excludes ramps, '
                 'short interrupted faults, REFCLK validity and actual PCIe training.',
    }


def verify(stage, baseline, board, gerbers, cam):
    old_nets, old_parts = read_netlist(BytesIO(baseline.read('Verification/net.xml')))
    nets, parts = read_netlist(stage / 'net.xml')
    expected = old_nets.copy()
    assert expected.pop('C_RESTART_CT') == {('R51', '2'), ('U12', '4')}
    expected['PI5V_C'] = expected['PI5V_C'] - {('R51', '1')} | {('C30', '1'), ('U22', '5'), ('R67', '1')}
    expected['GND'] = expected['GND'] | {('C30', '2'), ('U22', '2'), ('R66', '2'), ('R68', '2')}
    expected[PI_OK] = {('U12', '1'), ('R52', '2'), ('U22', '1')}
    expected['C_RESTART_OK'] = {('U22', '6'), ('U13', '6')}
    expected['C_TIMER_DIV'] = {('U22', '4'), ('R67', '2'), ('R68', '1')}
    expected['C_TIMER_SET'] = {('U22', '3'), ('R66', '1')}
    expected['unconnected-(U12-CT-Pad4)'] = {('U12', '4')}
    assert nets == expected, (nets.keys() ^ expected.keys(), [n for n in nets.keys() & expected.keys() if nets[n] != expected[n]])
    assert parts.keys() == (old_parts.keys() - {'R51'}) | FITTED
    assert all(parts[ref] == old_parts[ref] for ref in old_parts.keys() - {'R51'})
    assert parts['U22'][2] == TIMER
    assert all((parts[ref][0], parts[ref][2]) == values for ref, values in PROGRAM.items())
    assert board.GetCopperLayerCount() == 4

    pcb.GetSettingsManager().LoadProject(str((ROOT / SOURCE / (PROJECT + '.kicad_pro')).resolve()))
    prev = pcb.LoadBoard(str(ROOT / SOURCE / (PROJECT + '.kicad_pcb')))
    before, after = tracks(prev), tracks(board)
    changed = (after - before) + (before - after)
    changed_nets = {'GND', 'PI5V_C', PI_OK, 'C_RESTART_CT', 'C_RESTART_OK', 'C_TIMER_SET', 'C_TIMER_DIV'}
    assert {k[0] for k in changed} <= changed_nets
    assert all(196.3 <= point[0] <= 209.3 and 67 <= point[1] <= 76.8
               for _, _, start, end, _ in changed for point in (start, end))
    assert {row['id'] for row in off_angle_tracks(board, .002)} == {row['id'] for row in off_angle_tracks(prev, .002)}

    def join_key(row):
        return row['layer'], row['net'], tuple(row['point_mm']), row['turn_deg']

    assert {join_key(row) for row in sharp_track_joins(board)} <= {join_key(row) for row in sharp_track_joins(prev)}
    assert identical_plot((cam / f'{PROJECT}-Edge_Cuts.gbr').read_bytes(),
                          baseline.read(f'CAM/{PROJECT}-Edge_Cuts.gbr'))
    assert (cam / f'{PROJECT}-NPTH.drl').is_file()
    assert drill_positions((cam / f'{PROJECT}-NPTH.drl').read_bytes()) == drill_positions(
        baseline.read(f'CAM/{PROJECT}-NPTH.drl'))
    pth_before = drill_positions(baseline.read(f'CAM/{PROJECT}-PTH.drl'))
    pth_after = drill_positions((cam / f'{PROJECT}-PTH.drl').read_bytes())
    new_vias = {k[2] for k in after - before if len(k[-1]) == 2}
    removed_vias = {k[2] for k in before - after if len(k[-1]) == 2}
    for difference, expected_hits in ((pth_after - pth_before, new_vias - removed_vias),
                                       (pth_before - pth_after, removed_vias - new_vias)):
        assert difference.total() == len(expected_hits)
        for (_, position, diameter), count in difference.items():
            assert count == 1 and diameter == .30
            # KiCad metric Excellon rounds onto a 1 um grid.
            assert sum(dist(position, point) <= .00071 for point in expected_hits) == 1, position

    pads = {}
    for ref in sorted(FITTED):
        item = board.FindFootprintByReference(ref)
        side = 'B' if item.IsFlipped() else 'F'
        points = sorted((round(pcb.ToMM(pad.GetPosition().x), 6), round(pcb.ToMM(pad.GetPosition().y), 6))
                        for pad in item.Pads())
        for suffix, attr in (('Cu', '.P'), ('Mask', '.C'), ('Paste', '.C')):
            assert flash_positions(gerbers[f'{side}_{suffix}'], attr, ref) == points, (ref, suffix)
        pads[ref] = {'side': side, 'pads_mm': points}

    err = json.loads((stage / 'ERC.json').read_bytes())
    drc = json.loads((stage / 'DRC.json').read_bytes())
    assert len(err['sheets']) == 10 and all(not s['violations'] for s in err['sheets'])
    assert all(not drc[k] for k in ('violations', 'unconnected_items', 'schematic_parity'))
    channels = verify_channels(board, stage / 'net.xml', gerbers, Measurements(board))
    old_channels = json.loads(baseline.read('Verification/CAM-and-STEP-checks.json'))
    prior_si = old_channels['connector_channels']
    assert json_bytes(channels) == json_bytes(prior_si)

    prior_cpl = {row['Ref']: row for row in csv_rows(baseline.read('Assembly/CPL.csv'))}
    measured_cpl = {row['Ref']: row for row in csv_rows((stage / 'CPL.csv').read_bytes())}
    expected_refs = prior_cpl.keys() - {'R51'} | FITTED
    assert expected_refs <= measured_cpl.keys()
    assert all(measured_cpl[ref] == prior_cpl[ref] for ref in prior_cpl.keys() - {'R51'})
    bom = {ref.strip(): row for row in csv_rows((stage / 'BOM.csv').read_bytes())
           for ref in row['References'].split(',')}
    assert 'R51' not in bom and all(bom[ref]['MPN'] == parts[ref][2] and not bom[ref]['DNP'] for ref in FITTED)
    cpl = csv_bytes(list(next(iter(prior_cpl.values()))), [measured_cpl[ref] for ref in sorted(expected_refs)])
    flags = via_mask_flags(board, gerbers)
    ipc = cam / 'B1.11.ipc'
    repair_via_masks(stage / 'raw.ipc', ipc, flags)
    return cpl, {
        'revision': 'B1.11',
        'erc_violations': 0, 'drc_violations': 0, 'unconnected': 0, 'schematic_parity': 0,
        'nets': len(nets), 'copper_layers': board.GetCopperLayerCount(),
        'components_in_CPL': len(expected_refs), 'fitted_changed_parts': pads,
        'identical_pcie_refclk_usb_paths': len(channels['paths']),
        'new_drills_mm': sorted(new_vias - removed_vias),
        'removed_drills_mm': sorted(removed_vias - new_vias),
        'ipc_d356': electrical_test(board, ipc, flags),
        'timing': tolerance(),
    }


def render_copper(gerbers, cam, path):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90.*header statement found', SyntaxWarning)
        drill = ExcellonFile.open(next(cam.glob('*-PTH.drl')))
    backdrop = '#101923'
    drill_color = '#70d4e4'
    drill_art = str(Tag('g', list(drill.svg_objects(fg=drill_color, bg=backdrop))))
    layers = (
        ('F_Cu', 'F_Mask', 'F_Silkscreen', 'Top — U12, U22 and divider'),
        ('B_Cu', 'B_Mask', 'B_Silkscreen', 'Bottom — timer input and R66'),
        ('In2_Cu', None, None, 'In2 — isolated U22 output and ground plane'),
    )
    views = []
    for i, (copper, mask, silk, caption) in enumerate(layers):
        x = 10 + i * 430
        copper_art = list(gerbers[copper].svg_objects(fg='#c77956', bg=backdrop))
        plotted = str(Tag('g', copper_art))
        if mask:
            mask_art = list(gerbers[mask].svg_objects(fg='#f2cc7d', bg=backdrop))
            plotted += str(Tag('g', mask_art, opacity='0.5'))
        if silk:
            # Clear silkscreen polarity hides ink, without covering the copper or openings below it.
            silk_stencil = list(gerbers[silk].svg_objects(fg='white', bg='black'))
            plotted += str(Tag('mask', silk_stencil, id=f'silk-{i}', maskUnits='userSpaceOnUse',
                               x='193.6', y='-77.9', width='16.4', height='12.1'))
            plotted += (f'<rect x="193.6" y="-77.9" width="16.4" height="12.1" '
                        f'fill="white" mask="url(#silk-{i})"/>')
        transform = 'translate(403.6,0) scale(-1,-1)' if copper == 'B_Cu' else 'scale(1,-1)'
        views.append(f'<text x="{x}" y="25">{caption}</text>'
                     f'<svg x="{x}" y="38" width="416" height="308" viewBox="193.6 65.8 16.4 12.1">'
                     f'<g transform="{transform}">{plotted}{drill_art}</g></svg>')
    legend = ('<text x="10" y="366" fill="#c77956">Copper</text>'
              '<text x="90" y="366" fill="#f2cc7d">Mask openings</text>'
              '<text x="233" y="366" fill="#ffffff">Silk</text>'
              f'<text x="288" y="366" fill="{drill_color}">Plated drills</text>')
    data = ('<svg xmlns="http://www.w3.org/2000/svg" width="1290" height="380" viewBox="0 0 1290 380">'
            f'<rect width="1290" height="380" fill="{backdrop}"/>'
            '<g font-family="sans-serif" font-size="17" fill="#edf3f8">'
            + ''.join(views) + legend + '</g></svg>')
    from resvg_py import svg_to_bytes
    path.write_bytes(svg_to_bytes(svg_string=data, width=1600))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    args = parser.parse_args()
    stage = args.stage.resolve()
    cam = stage / 'CAM'
    native = stage / TARGET
    pcb.GetSettingsManager().LoadProject(str(native / f'{PROJECT}.kicad_pro'))
    board = pcb.LoadBoard(str(native / f'{PROJECT}.kicad_pcb'))
    gerbers = {f.stem.rsplit('-', 1)[-1]: GerberFile.open(f) for f in cam.glob('*.gbr')}
    assert len(gerbers) == 11
    with ZipFile(PRIOR) as baseline:
        cpl, result = verify(stage, baseline, board, gerbers, cam)
    step = json.loads((stage / 'step.json').read_bytes())
    assert all(isclose(x, y, abs_tol=.00001) for x, y in zip(step['bounds_mm'], [60, -168, -3.8056, 210, -60, 15.3792]))
    result['step'] = step
    REVIEW.mkdir(exist_ok=True)
    render_copper(gerbers, cam, REVIEW / 'B1.11-CAM-timer.png')
    review_files = ('B1.11-top.png', 'B1.11-bottom.png', 'B1.11-schematic.pdf')
    for name in review_files:
        (REVIEW / name).write_bytes((stage / name).read_bytes())
    evidence = Path('docs/data/b1-11-cem-release-timer.json')
    evidence.write_bytes(json_bytes(result))
    destination = REVIEW / 'B1.11-CEM-RELEASE-ENGINEERING.zip'
    files = {p.relative_to(stage).as_posix(): p.read_bytes() for p in native.rglob('*')
             if p.is_file() and (p.suffix in {'.kicad_pcb', '.kicad_sch', '.kicad_pro', '.kicad_dru',
                                              '.kicad_mod', '.kicad_sym'} or p.name.endswith('lib-table'))}
    files.update({p.relative_to(stage).as_posix(): p.read_bytes() for p in (stage / 'review/3d/vendor').iterdir()})
    files.update({p.relative_to(stage).as_posix(): p.read_bytes() for p in cam.iterdir() if p.is_file()})
    files.update({f'Review/{name}': (REVIEW / name).read_bytes()
                  for name in (*review_files, 'B1.11-CAM-timer.png')})
    files.update({f'Verification/{name}': (stage / name).read_bytes()
                  for name in ('net.xml', 'DRC.json', 'ERC.json')})
    for name in ('check_b1_perst_release.py', 'check_b1_cem_tfail.py', 'check_b19_power_loss.py'):
        files[f'scripts/{name}'] = (ROOT / 'scripts' / name).read_bytes()
    guide = GUIDE.read_bytes()
    guide = guide.replace(b'../../review/index.html#b1-11-cem-release',
                          b'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#b1-11-cem-release')
    guide = guide.replace(b'../data/b1-11-cem-release-timer.json', b'Verification/B1.11-checks.json')
    guide = guide.replace(b'](b1-11-populations.md)',
                          b'](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/'
                          b'docs/manufacturing/b1-11-populations.md)')
    bom = (stage / 'BOM.csv').read_bytes()
    files.update({'Assembly/CPL.csv': cpl,
                  'Assembly/BOM.csv': fitted_bom(bom, {row['Ref'] for row in csv_rows(cpl)}),
                  'Verification/BOM-all.csv': bom,
                  'Assembly/B1.11-assembly.step': (stage / 'B1.11-assembly.step').read_bytes(),
                  'Verification/B1.11-checks.json': evidence.read_bytes(), 'START-HERE.md': guide})
    destination.write_bytes(zip_bytes(files))
    with ZipFile(destination) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()
    print(destination, destination.stat().st_size)


if __name__ == '__main__':
    main()
