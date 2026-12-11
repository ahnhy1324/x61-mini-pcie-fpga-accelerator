"""Check the local A3 NTC DFM candidate and build an engineering CAM comparison."""

import argparse
from hashlib import sha256
from io import BytesIO, StringIO
import csv
import json
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb

from build_a3_ntc_rfq import PCB, json_bytes, section_samples, zip_bytes
from build_a3_ntc_via_coupon import NAME as COUPON, build_coupon
from check_a3_bare_board_test import bare_board_test
from check_a3_drill_envelope import measure, summary
from check_a3_ftdi_bypass_cam import drill_positions
from check_a3_ntc_process import via_bores_in_lands
from check_card_core_monitor_connectivity import read_netlist
from package_a3_ntc_via_lands import identical_plot, verify_copper
from repair_ipcd356_via_mask import repair
from render_a3_ntc_dfm_margin import MEMBER as IO_OK_GERBER, render
from gerbonara import GerberFile
from gerbonara.graphic_objects import Line
from gerbonara.utils import MM
from shapely import LineString, Point


REPORT = 'Checks/A3-NTC-local-dfm.json'
GAP_SITES = {
    (125.338477, 98.838477): ('In5.Cu', 'SENSE_CORE_1V1'),
    (100.7625, 103.48): ('In4.Cu', 'SENSE_SERDES_2V5'),
}


def compensated_route_gaps(before_cam, after_cam, before_rows, after_rows):
    """Measure the selected sense-track edges from both generations of Gerbers."""
    results = []
    for center, (layer, net) in GAP_SITES.items():
        name = 'CAM/x61_accel-' + layer.replace('.', '_') + '.gbr'
        edge_gaps = []
        for plots, table in ((before_cam, before_rows), (after_cam, after_rows)):
            row = table[center]
            assert row['net'] == 'GND' and float(row['design d mm']) == .200
            plot = GerberFile.from_string(plots[name].decode('ascii'))
            lines = [obj.converted(MM) for obj in plot.objects if isinstance(obj, Line)
                     and obj.polarity_dark and obj.attrs.get('.N') == (net,)]
            # Include the measured coordinate quantization as a conservative radial allowance.
            plotted = (float(row['CAM x mm']), -float(row['CAM y mm']))
            path_distance = min(Point(center).distance(LineString([(line.x1, -line.y1), (line.x2, -line.y2)]))
                                - line.aperture.equivalent_width(MM)/2 for line in lines)
            edge_gaps.append(round(path_distance - .232/2 - dist(center, plotted), 8))
        assert edge_gaps[1] - edge_gaps[0] >= .020
        results.append({'xy_mm': center, 'layer': layer, 'sense_net': net,
                        'tool_mm': .232, 'tool_to_selected_track_before_after_mm': edge_gaps})
    return results


def package(trial, source, output, build_report, cli):
    board_file = trial / PCB
    board = pcb.LoadBoard(str(board_file))
    edits = json.loads((trial / 'edits.json').read_bytes())
    erc, drc = [json.loads((trial / f'{test}.json').read_bytes()) for test in ('erc', 'drc')]
    assert len(erc['sheets']) == 18 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    cam = {f'CAM/{file.name}': file.read_bytes() for file in (trial / 'CAM').glob('*.gbr')}
    assert len(cam) == 15
    cam.update({f'CAM/x61_accel-{kind}.drl': (trial / 'CAM' / f'x61_accel-{kind}.drl').read_bytes()
                for kind in ('PTH', 'NPTH')})
    with ZipFile(source) as base:
        base_cam = {name: base.read(name) for name in cam}
        for name, candidate in cam.items():
            if name.endswith('.drl'):
                assert drill_positions(candidate) == drill_positions(base_cam[name]), name
            elif name.endswith('_Paste.gbr'):
                assert identical_plot(candidate, base.read('Checks/Raw-' + name.split('x61_accel-')[-1])), name
                cam[name] = base_cam[name]
            elif not any(name.endswith(f'In{n}_Cu.gbr') for n in range(1, 6)):
                assert identical_plot(candidate, base_cam[name]), name
        plot_input = {name: data for name, data in cam.items() if name.endswith('_Cu.gbr')}
        flash_counts = verify_copper(board, plot_input, base_cam, edits, changed_inner_layers=('In1.Cu',))
        via_schedule = base.read('CAM/A3-via-in-pad.csv')
        expected_fill = {(float(row['CAD X mm']), float(row['CAD Y mm'])): set(row['SMT lands'].split(' / '))
                         for row in csv.DictReader(StringIO(via_schedule.decode()))}
        _, fill = via_bores_in_lands(board)
        assert fill == expected_fill and len(fill) == 172
        netlist = (trial / 'net.xml').read_bytes()
        assert read_netlist(BytesIO(netlist)) == read_netlist(BytesIO(base.read('Checks/net.xml')))
        logical = repair(board_file, (trial / 'candidate.ipc').read_bytes())
        physical = bare_board_test({**cam, 'CAM/A3-60R.ipc': logical,
                                     'CAM/A3-via-in-pad.csv': via_schedule, 'Checks/net.xml': netlist})
        count = json.loads(physical['Checks/A3-bare-board-test.json'])
        ipc = {key: count[key] for key in ('logical_ipc_net_groups', 'physical_test_net_groups', 'ipc_test_records_retained')}
        assert tuple(ipc.values()) == (429, 422, 1987)
        job = base.read('CAM/x61_accel-job.gbrjob')
        cam.update({'CAM/x61_accel-job.gbrjob': job, 'CAM/A3-via-in-pad.csv': via_schedule,
                    'CAM/A3-NTC.ipc': physical['CAM/A3-60R.ipc']})
        process_member = 'Checks/A3-NTC-process-review.json'
        process = base.read(process_member)
        assert json.loads(process)['type_vii_sites'] == len(fill)
        rfq = trial / 'candidate-process-input.zip'
        rfq.write_bytes(zip_bytes({**cam, PCB: board_file.read_bytes(), process_member: process}))
        table_path = trial / 'A3-NTC-all-via-process.csv'
        rows, inputs, residual, pairs, whole, copper, holes = measure(
            board, sha256(board_file.read_bytes()).hexdigest(), rfq, all_via_output=table_path)
        assert holes == 663
        drill = summary(rows, inputs, sha256(table_path.read_bytes()).hexdigest(), residual, pairs, whole, copper, holes)
        base_drill = json.loads(base.read('Checks/A3-NTC-drill-envelope.json'))
        before, after = [next(row for row in table if row['additional_tool_diameter_um'] == 32)
                         for table in (base_drill['board_copper_scenarios'], drill['board_copper_scenarios'])]
        assert after['minimum_inner_hole_to_foreign_copper_mm'] > before['minimum_inner_hole_to_foreign_copper_mm']
        assert after['via_annular_ring'][0]['type_vii_count'] < before['via_annular_ring'][0]['type_vii_count']
        assert all(row['inner_hole_to_foreign_copper'][0]['count'] == 0 for row in copper)
        original_rows, changed_rows = [{(float(row['CAD x mm']), float(row['CAD y mm'])): row
                                        for row in csv.DictReader(StringIO(data.decode()))}
                                       for data in (base.read('CAM/A3-NTC-all-via-process.csv'), table_path.read_bytes())]
        ring = 'ring + 32um'
        for row in edits['changes']:
            coord = tuple(row['xy_mm'])
            row['ring_after_20um_loss_mm'] = [round(float(table[coord][ring]) - .020, 6)
                                              for table in (original_rows, changed_rows)]
        assert all(row['ring_after_20um_loss_mm'][1] > row['ring_after_20um_loss_mm'][0] for row in edits['changes'])
        route_gaps = compensated_route_gaps(base_cam, cam, original_rows, changed_rows)
        environment = json.loads((trial / 'environment.json').read_bytes())
        root = Path(__file__).resolve().parents[1]
        previous = json.loads((root / 'docs/emi-noise-layout.json').read_bytes())
        assert environment['switch_to_sensitive_clearance'] == previous['switch_to_sensitive_clearance']
        refs = ('net', 'signal_layer', 'centerline_gap_outside_explicit_launches_mm')
        assert [[row[key] for key in refs] for row in environment['sensitive_reference_plane_windows']] == [
            [row[key] for key in refs] for row in previous['sensitive_reference_plane_windows']]
        report = {**edits, 'kicad': {'sheets': 18, 'ERC': 0, 'DRC': 0, 'unconnected': 0, 'parity': 0},
                  'cam': {'copper': flash_counts, 'gerbers': len(list((trial / 'CAM').glob('*.gbr'))),
                          'holes_and_slots': holes, 'type_vii_sites': len(fill), **ipc},
                  'tool_plus_32um': {'old': before, 'new': after},
                  'selected_sense_track_gaps': route_gaps,
                  'reference_centerlines_same': len(environment['sensitive_reference_plane_windows']),
                  'switch_clearances_same': len(environment['switch_to_sensitive_clearance'])}
        files = {name: base.read(name) for name in base.namelist()
                 if name.startswith(('Hardware/Card/', 'review/3d/vendor/', 'Schematic/', 'Assembly/'))
                 and not name.endswith('/')}
        files.update(cam)
        files.update({
            PCB: board_file.read_bytes(), 'Checks/net.xml': netlist, 'Checks/Original-KiCad.ipc': logical,
            process_member: process,
            'Checks/erc.json': (trial / 'erc.json').read_bytes(), 'Checks/drc.json': (trial / 'drc.json').read_bytes(),
            'CAM/A3-NTC-all-via-process.csv': table_path.read_bytes(),
            REPORT: json_bytes(report), 'Checks/A3-NTC-drill-envelope.json': json_bytes(drill),
            'START-HERE.md': (root / 'docs/manufacturing/a3-ntc-local-dfm.md').read_bytes().replace(
                b'../../review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip',
                b'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/'
                b'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'),
        })
        gap = route_gaps[0]
        sense_gerber = 'CAM/x61_accel-' + gap['layer'].replace('.', '_') + '.gbr'
        files['Drawings/A3-NTC-local-dfm.svg'] = render(base_cam[IO_OK_GERBER], cam[IO_OK_GERBER]).encode()
        files['Drawings/A3-NTC-drill-to-sense.svg'] = render(base_cam[sense_gerber], cam[sense_gerber], gap=gap).encode()
        section_samples(files, drill)
        with TemporaryDirectory(dir=trial) as folder:
            coupon, view = build_coupon(Path(folder) / 'C2', cli, board_file, board, files, drill,
                                        instructions=root / 'docs/manufacturing/a3-ntc-local-dfm-coupon.md')
        files[f'Coupon/{COUPON}.zip'] = coupon
        files['Drawings/A3-NTC-C2-section-map.png'] = view
    build_report.write_bytes(files[REPORT])
    output.write_bytes(zip_bytes(files))
    with ZipFile(output) as check:
        assert check.testzip() is None and set(check.namelist()) == files.keys()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('trial', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('report', type=Path)
    cli.add_argument('--source', type=Path, required=True,
                     help='Comparison RFQ from build_a3_ntc_rfq.py --baseline-artwork')
    cli.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = cli.parse_args()
    package(args.trial, args.source, args.output, args.report, args.kicad_cli)
