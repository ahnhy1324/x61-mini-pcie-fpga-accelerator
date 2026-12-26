"""Validate and publish the localized NTC padstack revision."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb

from build_a3_ntc_rfq import (
    BOM, CPL, PCB, SOURCE, SPI, cad_and_cam, json_bytes, zip_bytes,
)
from check_a3_drill_envelope import GerberFile
from check_a3_ntc_process import process_review
from check_a3_ntc_routes import HIGH_SPEED
from audit_card_environment import xy
from gerbonara.apertures import CircleAperture
from gerbonara.graphic_objects import Flash, Region
from gerbonara.utils import MM
from shapely import Polygon


PROCESS_CHECKS = {
    'A3-NTC-bare-board-probe-lands.csv', 'A3-NTC-bare-board-test.json',
    'A3-NTC-KiCad-logical.ipc', 'A3-NTC-process-review.json',
}


def drill_commands(data):
    return [line for line in data.splitlines() if b'CreationDate' not in line and b'DRILL file' not in line]


def identical_plot(data, old_data):
    def geometry(source):
        objects = GerberFile.from_string(source.decode('ascii')).objects
        flashes_and_lines = Counter()
        regions = []
        for item in objects:
            if isinstance(item, Region):
                assert not any(item.arc_centers)
                polygon = Polygon(item.outline).buffer(0).normalize()
                regions.append((item.polarity_dark, polygon))
            else:
                flashes_and_lines[repr(item.converted(MM))] += 1
        return flashes_and_lines, sorted(regions, key=lambda row: (row[0], row[1].bounds))
    before, left = geometry(old_data)
    after, right = geometry(data)
    return before == after and len(left) == len(right) and all(
        polarity == other and first.symmetric_difference(second).area < 1e-10
        for (polarity, first), (other, second) in zip(left, right))


def verify_copper(board, native_cam, old_cam, edits, *, changed_inner_layers=(), bottom_before=None):
    changed_layers = {name.replace('.', '_') for name in changed_inner_layers}
    assert changed_layers <= {'In1_Cu', 'In6_Cu'}
    report = verify_via_flashes(board, native_cam, old_cam, edits)
    return verify_unchanged_plots(board, native_cam, old_cam, report, changed_layers, bottom_before)


def verify_via_flashes(board, native_cam, old_cam, edits, *, moves=None):
    moves = moves or {}
    native = {xy(item.GetPosition()): item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)}
    deltas = {tuple(row['xy_mm']): row['layers'] for row in edits['changes']}
    report = {}
    for layer in board.GetEnabledLayers().CuStack():
        layer_name = board.GetLayerName(layer)
        file = 'CAM/x61_accel-' + layer_name.replace('.', '_') + '.gbr'
        previous, candidate = [GerberFile.from_string(cam[file].decode('ascii')) for cam in (old_cam, native_cam)]
        registers = []
        for plot in (previous, candidate):
            vias = {}
            for obj in plot.objects:
                if (isinstance(obj, Flash) and isinstance(obj.aperture, CircleAperture)
                        and dict(obj.aperture.attrs or ()).get('.AperFunction') == ('ViaPad',)):
                    flash = obj.converted(MM)
                    center = round(flash.x, 6), round(-flash.y, 6)
                    assert center not in vias
                    vias[center] = (flash.aperture.diameter, flash.attrs['.N'][0])
            registers.append(vias)
        old, new = registers
        assert new == {center: (pcb.ToMM(via.GetWidth(layer)), via.GetNetname()) for center, via in native.items()}
        for center, (old_width, net) in old.items():
            expected = deltas.get(center, {}).get(layer_name, [old_width, old_width])
            new_center = moves.get(center, center)
            assert expected == [old_width, new[new_center][0]] and new[new_center][1] == net
        report[layer_name] = {'via_flashes': len(new), 'expanded_lands': sum(
            old[center] != new[moves.get(center, center)] for center in old)}
    return report


def verify_unchanged_plots(board, native_cam, old_cam, report, changed_layers, bottom_before):
    for file, data in native_cam.items():
        if file.endswith('.drl'):
            # The drill files are untouched down to Excellon coordinate and tool commands.
            assert drill_commands(data) == drill_commands(old_cam[file]), file
        elif bottom_before is not None and file.endswith('-B_Cu.gbr'):
            from shape_a3_ntc_jtag import verify_cam
            report['B.Cu'].update(verify_cam(old_cam[file], data, bottom_before, board))
        elif file.endswith('.gbr') and not re.search(r'In[2-5]_Cu\.gbr$', file) and not any(
                file.endswith(f'-{name}.gbr') for name in changed_layers):
            assert identical_plot(data, old_cam[file]), file
    return report


def package_silkscreen(trial, cam, destination, parent):
    """Refresh the NTC reservation artwork and require identical electrical CAM."""
    with ZipFile(parent) as old:
        files = {name: old.read(name) for name in old.namelist()}
    plots = sorted((cam / 'fabrication/card').iterdir())
    silk = set()
    for path in plots:
        if path.suffix not in ('.gbr', '.drl'):
            continue
        name = 'CAM-Review/' + path.name
        fresh = path.read_bytes()
        if path.name.endswith('_Silkscreen.gbr'):
            assert not identical_plot(files[name], fresh), name
            files[name] = fresh
            silk.add(path.name)
        elif path.suffix == '.drl':
            assert drill_commands(files[name]) == drill_commands(fresh), name
        else:
            assert identical_plot(files[name], fresh), name
    assert silk == {f'REVIEW_ONLY_x61_accel-{side}_Silkscreen.gbr' for side in 'FB'}
    report = json.loads((cam / 'data/fabrication.json').read_bytes())['boards']['card']
    assert report['cam']['drill_geometry_comparison']['pass']
    drc = (cam / 'fabrication/card/REVIEW_ONLY_drc.json').read_bytes()
    assert all(not json.loads(drc)[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    erc = (trial / 'erc.json').read_bytes()
    assert not any(sheet['violations'] for sheet in json.loads(erc)['sheets'])
    files.update({
        PCB: (trial / PCB).read_bytes(),
        'Checks/drc.json': drc,
        'Checks/erc.json': erc,
        'Assembly/Board-top.png': (trial / 'Board-top.png').read_bytes(),
        'Assembly/Board-underside.png': (trial / 'Board-underside.png').read_bytes(),
    })
    for side in ('top', 'bottom'):
        figure = f'REVIEW_ONLY_{side}-comparison.png'
        files['CAM-Review/' + figure] = (cam / 'assets/artwork/card' / figure).read_bytes()
    destination.write_bytes(zip_bytes(files))
    with ZipFile(destination) as check:
        assert check.testzip() is None and set(check.namelist()) == files.keys()


def compare_environment(old, new, *, ct_improvement=False):
    checks = ('switch_to_sensitive_clearance', 'sensitive_coplanar_ground_windows', 'kelvin_sense_paths',
              'saved_ground_planes', 'switching_nodes', 'local_ground_returns', 'connector_shell_ground')
    for name in checks:
        assert old[name] == new[name], name
    windows = []
    improved = {}
    for a, b in zip(old['sensitive_reference_plane_windows'], new['sensitive_reference_plane_windows'], strict=True):
        if ct_improvement and a['net'] == 'CT_CORE_GROUP' and a['signal_layer'] == 'B.Cu':
            for name in ('net', 'signal_layer', 'reference_layer', 'raw_centerline_without_plane_mm',
                         'centerline_gap_outside_explicit_launches_mm'):
                assert a[name] == b[name], (a['net'], name)
            assert a['raw_centerline_without_plane_mm'] == 0 and not improved
            assert b['comparison_window_without_plane_mm2'] < a['comparison_window_without_plane_mm2']
            assert b['comparison_window_coverage_fraction'] > a['comparison_window_coverage_fraction']
            improved['CT_CORE_GROUP'] = {k: [a[k], b[k]] for k in (
                'trace_length_mm', 'comparison_window_without_plane_mm2', 'comparison_window_coverage_fraction',
                'raw_centerline_without_plane_mm')}
            continue
        for name in ('net', 'signal_layer', 'reference_layer', 'comparison_window_without_plane_mm2',
                     'raw_centerline_without_plane_mm', 'centerline_gap_outside_explicit_launches_mm'):
            assert a[name] == b[name], (a['net'], name)
        windows.append((a['net'], a['signal_layer']))
    assert bool(improved) == ct_improvement
    return {**improved, 'reference_window_metrics_same': len(windows),
            'high_speed_reference_window_metrics_same': sum(net in HIGH_SPEED for net, _ in windows),
            'switch_to_sensitive_clearances_same': len(old['switch_to_sensitive_clearance'])}


def package(trial, cam, baseline_environment, destination, *, parent=SOURCE):
    with ZipFile(parent) as old:
        raw = {name: old.read(name) for name in old.namelist()}
    files = dict(raw)
    pcb_path = trial / PCB
    files[PCB] = pcb_path.read_bytes()
    for key in ('erc', 'drc'):
        files[f'Checks/{key}.json'] = (trial / (key + '.json')).read_bytes()
    for path in (cam / 'fabrication/card').iterdir():
        if path.suffix in ('.gbr', '.gbrjob', '.drl'):
            files['CAM-Review/' + path.name] = path.read_bytes()
    for side in ('top', 'bottom'):
        path = cam / 'assets/artwork/card' / f'REVIEW_ONLY_{side}-comparison.png'
        files['CAM-Review/' + path.name] = path.read_bytes()
    edits = json.loads((trial / 'via-land-edits.json').read_bytes())
    board = pcb.LoadBoard(str(pcb_path))
    edits['reimported_copper'] = verify_copper(board, cad_and_cam(files), cad_and_cam(raw), edits)
    edits['environment'] = compare_environment(json.loads(baseline_environment.read_bytes()),
                                                json.loads((trial / 'environment.json').read_bytes()))
    report = json.loads((cam / 'data/fabrication.json').read_bytes())['boards']['card']
    assert report['cam']['drill_geometry_comparison']['pass']
    with TemporaryDirectory(dir=trial) as directory:
        provisional = Path(directory) / 'candidate.zip'
        provisional.write_bytes(zip_bytes(files))
        with ZipFile(provisional) as checked:
            run = process_review(board, report, checked, SPI, (trial / 'ntc-raw.ipc').read_bytes(), Path(directory))
        assert (run['type_vii_sites'], run['IPC_records']) == (172, 1987)
        for path in Path(directory).iterdir():
            if path.name == 'candidate.zip':
                continue
            if path.name in (BOM, CPL):
                member = 'Assembly/' + path.name
            elif path.name.endswith('_Paste.gbr'):
                member = 'Assembly/Stencil-Review/' + path.name
            elif path.name in PROCESS_CHECKS:
                member = 'Checks/' + path.name
            else:
                member = 'CAM-Review/' + path.name
            assert member in files, member
            if path.name.endswith('_Paste.gbr'):
                assert identical_plot(path.read_bytes(), files[member]), member
            elif member.startswith('Assembly/') or path.name == 'A3-NTC-via-in-pad.csv':
                assert files[member] == path.read_bytes(), member
            files[member] = path.read_bytes()
    files['Checks/A3-NTC-via-land-edits.json'] = json_bytes(edits)
    destination.write_bytes(zip_bytes(files))
    with ZipFile(destination) as checked:
        assert checked.testzip() is None and set(checked.namelist()) == files.keys()
    print(edits['reimported_copper'], edits['environment'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('cam', type=Path)
    parser.add_argument('baseline_environment', type=Path, nargs='?')
    parser.add_argument('output', type=Path)
    parser.add_argument('--silkscreen-only', action='store_true')
    parser.add_argument('--parent', type=Path, default=SOURCE)
    args = parser.parse_args()
    if args.silkscreen_only:
        package_silkscreen(args.trial, args.cam, args.output, args.parent)
    elif args.baseline_environment:
        package(args.trial, args.cam, args.baseline_environment, args.output, parent=args.parent)
    else:
        parser.error('baseline_environment is required when updating via lands')
