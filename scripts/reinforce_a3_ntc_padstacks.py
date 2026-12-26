"""Rebuild the A3 NTC quote with the reviewed inner-land and track edits."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import audit as audit_environment, polyset
from audit_pcb_track_angles import off_angle_tracks, sharp_track_joins
from build_card_rfq import csv_bytes
from build_a3_ntc_rfq import PCB, ROOT, bga_flashes, section_samples, json_bytes, zip_bytes
from build_a3_ntc_via_coupon import NAME, build_coupon, records
from calculate_assembly_cost import scan
from check_a3_bare_board_test import bare_board_test
from check_a3_drill_envelope import measure, render_map, summary
from check_a3_fabrication_edge import audit as audit_edge
from check_a3_ftdi_bypass_cam import drill_positions
from check_a3_ntc_process import stencil_geometry, via_bores_in_lands
from check_card_core_monitor_connectivity import read_netlist
from package_a3_ntc_via_lands import compare_environment, identical_plot, verify_copper
from repair_ipcd356_via_mask import repair
from stage_a3_first_article_sourcing import export_checks
from stage_a3_ntc_dfm_margin import stage
from shape_a3_ntc_aux_feed import NET as AUX_NET, stage as stage_aux_feed, inspect as inspect_aux_feed
from shape_a3_ntc_core_feed import NET as CORE_NET, stage as stage_core_feed, inspect as inspect_core_feed
import shape_a3_ntc_raw_feed as raw
import shape_a3_ntc_jtag as mux
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash, Line, Region
from gerbonara.utils import MM, Tag
from shapely import Polygon, union_all


LANDS = {
    (110.6, 105.225): {'In2.Cu': (.400, .430)},
    (128.65, 110.15): {'In2.Cu': (.400, .430)},
    (105.55, 99.04): {'In4.Cu': (.400, .430)},
    (128.15, 101.5): {'In4.Cu': (.400, .430)},
}
ROUTES = (
    ('In2.Cu', 'JTAG_TDO', .125,
     [(109.435, 105.95), (109.76, 105.625), (113.7, 105.625), (114.1, 106.025)],
     [(109.435, 105.95), (109.737, 105.648), (113.723, 105.648), (114.1, 106.025)]),
    ('In2.Cu', 'USB_JTAG_OE_N', .125,
     [(128.25, 103.2), (128.25, 115.45)],
     [(128.25, 103.2), (128.25, 109.6), (128.222, 109.628), (128.222, 110.672),
      (128.25, 110.7), (128.25, 115.45)]),
    ('In4.Cu', '/debug/DONE_BUF', .100,
     [(105.25, 98.7), (105.3, 98.65), (106.4, 98.65), (106.7, 98.95)],
     [(105.25, 98.7), (105.323, 98.627), (105.82, 98.627), (105.843, 98.65),
      (106.4, 98.65), (106.7, 98.95)]),
    ('In4.Cu', 'AUX_EN', .125,
     [(126.3, 102.9), (127.3, 101.9), (128.35, 101.9), (128.55, 101.7),
      (128.55, 101.0), (127.15, 99.6)],
     [(126.3, 102.9), (127.272, 101.928), (128.35, 101.928), (128.578, 101.7),
      (128.578, 101.028), (127.15, 99.6)]),
)
INNER_SIGNAL_LANDS = {
    (105.3875, 113.0): {'In3.Cu': (.400, .430)},
    (110.625, 85.8): {'In5.Cu': (.350, .378)},
    (117.0, 101.2): {'In4.Cu': (.400, .425)},
}
INNER_SIGNAL_ROUTES = (
    ('In3.Cu', 'IO_OK', .125,
     [(103.75, 112.04), (104.31, 112.6), (105.92, 112.6), (106.17, 112.35)],
     [(103.75, 112.04), (104.297, 112.587), (105.933, 112.587), (106.17, 112.35)]),
    ('In4.Cu', 'CORE_GROUP_OK', .100,
     [(117.32, 100.77), (117.381, 100.831), (117.381, 101.569), (117.32, 101.63)],
     [(117.32, 100.77), (117.3935, 100.8435), (117.3935, 101.5565), (117.32, 101.63)]),
)
PROCESS = 'Checks/A3-NTC-drill-envelope.json'
ALL_VIAS = 'CAM/A3-NTC-all-via-process.csv'
PROOF = 'Checks/A3-NTC-padstack-followup.json'
DRAWING = 'Drawings/A3-NTC-padstack-followup.png'
RFQ_GUIDE = ROOT / 'docs/manufacturing/a3-ntc-factory-rfq.md'


def audit_variant(cli, source, work, files, *, stage_board, small_lot=False):
    stage_board(work, source)
    prefix = 'Small-Lot/' if small_lot else ''
    board_path = work / PCB
    export_checks(cli, board_path.with_suffix(''), work)
    netlist = (work / 'net.xml').read_bytes()
    assert read_netlist(BytesIO(netlist)) == read_netlist(BytesIO(files[prefix + 'Checks/net.xml']))
    erc, drc = [json.loads((work / (kind + '.json')).read_bytes()) for kind in ('erc', 'drc')]
    assert len(erc['sheets']) == 18 and all(not s['violations'] for s in erc['sheets'])
    assert all(not drc[k] for k in ('violations', 'unconnected_items', 'schematic_parity'))
    raw_pos = {row['Ref']: row for row in records((work / 'pos.csv').read_bytes())}
    placements = records(files[prefix + 'Assembly/A3-NTC-CPL-QUOTATION.csv'])
    assert len(placements) == 286 and raw_pos.keys() - {'J1', 'J2'} == {r['Ref'] for r in placements}
    assert all(raw_pos[row['Ref']] == row for row in placements)
    files.update({prefix + 'Checks/' + name: (work / name).read_bytes()
                  for name in ('net.xml', 'drc.json', 'erc.json')})
    files[prefix + PCB] = board_path.read_bytes()
    return board_path


def render_changes(before, after, evidence):
    from resvg_py import svg_to_bytes

    bg = '#142536'
    panels = []
    column = 1168 / len(evidence['changes'])
    panel_width = column - 20
    for index, edit in enumerate(evidence['changes']):
        center_x, center_y = edit['xy_mm']
        layer, = edit['layers']
        member = 'CAM/x61_accel-' + layer.replace('.', '_') + '.gbr'
        panel_x = 18 + index * column
        panels.append(f'<text x="{panel_x}" y="24">{layer} · {edit["net"]}</text>')
        for offset, title, artwork, ring in zip(
            (0, 177), ('Previous', 'Revised'), (before, after), edit['edited_layer_ring_after_20um_loss_um'], strict=True
        ):
            y = 42 + offset
            panels.append(f'<text x="{panel_x}" y="{y + 15}" font-size="14">{title} · {ring:.1f} µm ring</text>')
            gerber = GerberFile.from_string(artwork[member].decode('ascii'))
            shapes = str(Tag('g', list(gerber.svg_objects(fg='#d59361', bg=bg))))
            panels.append(f'<svg x="{panel_x}" y="{y + 25}" width="{panel_width}" height="132" '
                          f'viewBox="{center_x-1.1} {center_y-.53} 2.2 1.06" overflow="hidden">'
                          f'<g transform="scale(1,-1)">{shapes}</g>'
                          f'<circle cx="{center_x}" cy="{center_y}" r="{edit["example_tool_mm"] / 2}" fill="{bg}" '
                          'stroke="#8ee6e3" stroke-width=".012"/></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1186" height="403">'
           f'<rect width="1186" height="403" fill="{bg}"/><g fill="#ecf4fb" '
           'font-family="sans-serif" font-size="16">' + ''.join(panels) +
           '<text x="18" y="389" font-size="13">Ring shown on the edited layer with 20 µm radial loss. '
           'Cyan outlines the tool at the same scale in both rows.</text></g></svg>')
    return svg_to_bytes(svg_string=svg, width=1580)


def render_power_feed(before, after, old_board, new_board, *, net, layer_name, viewbox, title):
    from resvg_py import svg_to_bytes

    bg = '#142536'
    panels = []
    for i, (caption, cam, board) in enumerate((('Previous · variable-width segments', before, old_board),
                                              (title, after, new_board))):
        x = 16 + i * 382
        plot = GerberFile.from_string(cam['CAM/x61_accel-' + layer_name.replace('.', '_') + '.gbr'].decode('ascii'))
        layer = board.GetLayerID(layer_name)
        copper = union_all([polyset(zone.GetFilledPolysList(layer)) for zone in board.Zones()
                            if zone.GetNetname() == net and zone.IsOnLayer(layer)])
        # KiCad applies the net attribute to stroked artwork, but can omit it on filled regions.
        regions = []
        for part in plot.objects:
            if not isinstance(part, Region) or not part.polarity_dark:
                continue
            assert part.unit == MM
            polygon = Polygon([(x, -y) for x, y in part.outline]).buffer(0)
            if polygon.intersection(copper).area > 1e-8:
                regions.append((part, polygon))
        assert copper.symmetric_difference(union_all([polygon for _, polygon in regions])).area < 1e-6
        selected = [part for part in plot.objects if isinstance(part, (Flash, Line))
                    and isinstance(part.attrs, dict) and part.attrs.get('.N') == (net,)]
        selected.extend(part for part, _ in regions)
        context = str(Tag('g', list(plot.svg_objects(fg='#526677', bg=bg))))
        plot.objects = selected
        route = str(Tag('g', list(plot.svg_objects(fg='#f4ac69', bg=bg))))
        panels.append(f'<text x="{x}" y="28">{caption}</text>'
                      f'<svg x="{x}" y="47" width="364" height="580" viewBox="{viewbox}">'
                      f'<g transform="scale(1,-1)">{context}{route}</g></svg>')
    return svg_to_bytes(svg_string=('<svg xmlns="http://www.w3.org/2000/svg" width="778" height="650">'
                                   f'<rect width="778" height="650" fill="{bg}"/>'
                                   '<g fill="#eef4fa" font-family="sans-serif" font-size="17">'
                                   + ''.join(panels) + '</g></svg>'), width=1200)


def refresh_cam(files, old_cam, folder):
    """Publish one KiCad export including the matching job and fitted stencil."""
    fresh = {'CAM/' + p.name: p.read_bytes() for p in folder.iterdir()
             if p.suffix in ('.gbr', '.drl', '.gbrjob')}
    assert fresh.keys() == {n for n in old_cam if n.endswith(('.gbr', '.drl', '.gbrjob'))}
    job = json.loads(fresh['CAM/x61_accel-job.gbrjob'])
    assert job['FilesAttributes'] == json.loads(old_cam['CAM/x61_accel-job.gbrjob'])['FilesAttributes']
    plots = {n for n in fresh if n.endswith('.gbr')}
    assert len(plots) == 15 and plots == {'CAM/' + r['Path'] for r in job['FilesAttributes']}
    project = job['GeneralSpecs']['ProjectId']
    assert project['Name'] == 'x61_accel' and job['GeneralSpecs']['LayerNumber'] == 8
    identity = ('%TF.ProjectId,' + ','.join(project[k] for k in ('Name', 'GUID', 'Revision')) + '*%').encode()
    for name in plots:
        assert identity in fresh[name] and b'%TF.SameCoordinates,Original*%' in fresh[name]
        assert b'%FSLAX46Y46*%' in fresh[name]
    for layer, attribute in (('F_Cu', '.P'), ('F_Mask', '.C'), ('F_Paste', '.C')):
        name = f'CAM/x61_accel-{layer}.gbr'
        balls = bga_flashes(fresh[name], attribute)
        assert balls.total() == 381 and balls == bga_flashes(old_cam[name], attribute)
    fill = records(files['CAM/A3-via-in-pad.csv'])
    for row in fill:
        for key in ('CAM X mm', 'CAM Y mm'):
            row[key] = float(row[key])
    positions = records(files['Assembly/A3-NTC-CPL-QUOTATION.csv'])
    screen, paste = stencil_geometry(fresh, fill, positions)
    assert screen == json.loads(files['Checks/A3-NTC-process-review.json'])['stencil_geometry']
    for face in 'FB':
        key, stencil = f'CAM/x61_accel-{face}_Paste.gbr', f'A3-NTC-{face}_Paste.gbr'
        files[f'Checks/Raw-{face}_Paste.gbr'] = fresh[key]
        assert identical_plot(paste[stencil], old_cam[key])
        fresh[key] = files['Assembly/Stencil-Review/' + stencil] = paste[stencil]
    files.update(fresh)


def build(cli, baseline, work, output, *, inner_signal=False, aux_feed=False, core_feed=False, raw_feed=False,
          jtag=False):
    with ZipFile(baseline) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    old_cam = {name: data for name, data in files.items() if name.startswith('CAM/')}
    old_envelope = json.loads(files[PROCESS])
    old_edge = json.loads(files['Checks/A3-NTC-contact-edge.json'])
    previous = work / 'previous.kicad_pcb'
    previous.write_bytes(files[PCB])
    lands, routes = (INNER_SIGNAL_LANDS, INNER_SIGNAL_ROUTES) if inner_signal else (LANDS, ROUTES)
    power_feed = aux_feed or core_feed or raw_feed
    if jtag:
        stage_board, layer_name = mux.stage, 'B.Cu'
    elif raw_feed:
        stage_board, inspect_feed, layer_name, net = raw.stage, raw.inspect, raw.LAYER, raw.NET
    elif aux_feed:
        stage_board, inspect_feed, layer_name, net = stage_aux_feed, inspect_aux_feed, 'In5.Cu', AUX_NET
    elif core_feed:
        stage_board, inspect_feed, layer_name, net = stage_core_feed, inspect_core_feed, 'In2.Cu', CORE_NET
    else:
        def stage_board(directory, source):
            stage(directory, source, lands=lands, routes=routes)

    layers_changed = {layer_name} if power_feed or jtag else {layer for layers in lands.values() for layer in layers}
    changed_plots = {'x61_accel-' + layer.replace('.', '_') + '.gbr' for layer in layers_changed}
    board_path = audit_variant(cli, baseline, work / 'base', files, stage_board=stage_board)
    small = work / 'small-lot-source.zip'
    contents = {name.removeprefix('Small-Lot/'): data for name, data in files.items()
                if name.startswith('Small-Lot/Hardware/')}
    small.write_bytes(zip_bytes(contents))
    audit_variant(cli, small, work / 'small-lot', files, stage_board=stage_board, small_lot=True)

    coppers = {}
    for name, data in old_cam.items():
        if not name.endswith(('.gbr', '.drl')):
            continue
        suffix = Path(name).name
        native_cam = (work / 'base/cam' / suffix).read_bytes()
        variant_cam = (work / 'small-lot/cam' / suffix).read_bytes()
        if name.endswith('.drl'):
            assert drill_positions(data) == drill_positions(native_cam) == drill_positions(variant_cam), name
        else:
            assert identical_plot(native_cam, variant_cam), name
            published = files['Checks/Raw-' + suffix.removeprefix('x61_accel-')] if '_Paste' in name else data
            if suffix in changed_plots:
                assert not identical_plot(native_cam, published), name
                files[name] = native_cam
            else:
                assert identical_plot(native_cam, published), name
        if name.endswith('_Cu.gbr'):
            coppers[name] = files[name]

    refresh_cam(files, old_cam, work / 'base/cam')
    coppers = {name: files[name] for name in coppers}
    board = pcb.LoadBoard(str(board_path))
    before = pcb.LoadBoard(str(previous))
    angles = [{row['id'] for row in off_angle_tracks(pcb_board, .002)} for pcb_board in (before, board)]
    assert angles[1] <= angles[0] if power_feed or jtag else angles[1] == angles[0]
    def corners(candidate):
        return {(r['layer'], r['net'], tuple(r['point_mm']), r['turn_deg']) for r in sharp_track_joins(candidate)}

    assert corners(board) <= corners(before)
    if jtag:
        assert not corners(board) and {r[1] for r in corners(before)} == {'J2_TMS', mux.CT}
        edits = {'changes': [], 'bottom_routes': mux.inspect(board),
                 'old_local_lines': sum(mux.COUNTS.values()), 'new_local_lines': sum(len(p)-1 for n, p in mux.PATHS),
                 'off_angle_segment_counts': list(map(len, angles)), 'coordinate_tolerance_mm': .002,
                 'sharp_joins_removed': sorted(corners(before)), 'remaining_sharp_joins': 0}
    elif raw_feed:
        edits = {'changes': [{'xy_mm': at, 'net': name, 'layers': {layer_name: [old, new]}}
                             for at, (name, old, new) in raw.LANDS.items()],
                 'north_feeds': raw.inspect(board), 'off_angle_segment_counts': list(map(len, angles)),
                 'sharp_joins': [len(corners(b)) for b in (before, board)],
                 'cam_reimport': raw.verify_cam(coppers['CAM/x61_accel-In2_Cu.gbr'], board)}
    elif power_feed:
        field = 'aux_2v5_feed' if aux_feed else 'core_1v1_feed'
        edits = {'changes': [], field: inspect_feed(board), 'off_angle_segment_counts': list(map(len, angles))}
    else:
        edits = json.loads((work / 'base/edits.json').read_bytes())
    report = {'native': {'ERC': 0, 'DRC': 0, 'unconnected': 0, 'parity': 0, 'sheets': 18},
              **edits, 'gerber': verify_copper(board, coppers, old_cam, edits, bottom_before=before if jtag else None),
              'environment': compare_environment(audit_environment(previous), audit_environment(board_path),
                                                 ct_improvement=jtag)}

    fill = {(float(row['CAD X mm']), float(row['CAD Y mm'])): set(row['SMT lands'].split(' / '))
            for row in records(files['CAM/A3-via-in-pad.csv'])}
    assert len(fill) == 172 and via_bores_in_lands(board)[1] == fill
    ipc = work / 'board.ipc'
    subprocess.run([str(cli), 'pcb', 'export', 'ipcd356', '-o', str(ipc), str(board_path)], check=True)
    logical = repair(board_path, ipc.read_bytes())
    electrical = bare_board_test({**files, 'CAM/A3-60R.ipc': logical})
    assert electrical['CAM/A3-60R.ipc'] == files['CAM/A3-NTC.ipc']
    assert electrical['Checks/A3-bare-board-test.json'] == files['Checks/A3-NTC-bare-board-test.json']

    staging = work / 'process.zip'
    staging.write_bytes(zip_bytes({name: data for name, data in files.items()
                                  if name.startswith('CAM/') or name in (PCB, 'Checks/A3-NTC-process-review.json')}))
    table = work / 'all-vias.csv'
    rows, sources, residual, pairs, all_pairs, copper, count = measure(
        board, sha256(files[PCB]).hexdigest(), staging, all_via_output=table)
    assert count == 663 and len(records(table.read_bytes())) == 657
    csv_data = csv_bytes(list(rows[0]), rows)
    files['CAM/A3-NTC-small-via-review.csv'] = csv_data
    envelope = summary(rows, sources, sha256(csv_data).hexdigest(), residual, pairs, all_pairs, copper, count)
    for key in ('tool_size_counts', 'all_via_process_screen'):
        envelope[key] = old_envelope[key]
    envelope['small_via_type_vii_count'] = envelope['type_vii_count']
    envelope['type_vii_count'] = len(fill)
    files[PROCESS] = json_bytes(envelope)
    old_rows, updated = [{(float(r['CAD x mm']), float(r['CAD y mm'])): r for r in records(data)}
                         for data in (old_cam[ALL_VIAS], table.read_bytes())]
    files[ALL_VIAS] = table.read_bytes()
    for row in report['changes']:
        at = tuple(row['xy_mm'])
        layer, = row['layers']
        row['example_tool_mm'] = round(float(updated[at]['design d mm']) + .032, 3)
        row['minimum_ring_after_20um_loss_um'] = [round((float(table[at]['ring + 32um']) - .020) * 1000, 3)
                                                 for table in (old_rows, updated)]
        row['edited_layer_ring_after_20um_loss_um'] = [
            round((float(table[at]['ring + 32um']) - .020
                   + (float(table[at][layer + ' land mm']) - min(
                        float(table[at]['minimum inner land mm']),
                        float(table[at]['minimum outer land mm']))) / 2) * 1000, 3)
            for table in (old_rows, updated)]
        assert row['minimum_ring_after_20um_loss_um'][1] >= row['minimum_ring_after_20um_loss_um'][0]
        assert row['edited_layer_ring_after_20um_loss_um'][1] > row['edited_layer_ring_after_20um_loss_um'][0]
    report['ring_screen'] = [next(r for r in e['board_copper_scenarios']
                                 if r['additional_tool_diameter_um'] == 32) for e in (old_envelope, envelope)]
    old_ring, new_ring = report['ring_screen']
    if (power_feed and not raw_feed) or jtag:
        assert new_ring['via_annular_ring'] == old_ring['via_annular_ring']
    else:
        assert new_ring['via_annular_ring'][0]['type_vii_count'] < old_ring['via_annular_ring'][0]['type_vii_count']
    assert new_ring['minimum_inner_hole_to_foreign_copper_mm'] >= old_ring['minimum_inner_hole_to_foreign_copper_mm']
    edge = audit_edge(staging, board_path)
    for field in ('outline_mm', 'bevel_spans_cam_X_mm', 'key_profile_cam', 'faces', 'plated_USB_slots_CAD_mm'):
        assert edge[field] == old_edge[field], field
    files['Checks/A3-NTC-contact-edge.json'] = json_bytes(edge)
    files['Checks/A3-NTC-KiCad-logical.ipc'] = logical
    stack = json.loads(files['Checks/Stack.json'])
    stack['source_sha256'] = sha256(files[PCB]).hexdigest()
    files['Checks/Stack.json'] = json_bytes(stack)
    assembly_member = 'Checks/A3-NTC-assembly-counts.json'
    original_assembly = json.loads(files[assembly_member])
    revised_assembly = scan('A3 NTC', board_path)
    revised_assembly['source'] = PCB
    leadless = sorted(set(revised_assembly['leadless_refs_assumed']) | {'U1', 'U45'})
    revised_assembly['leadless_refs_assumed'] = leadless
    revised_assembly['leadless_components_assumed'] = len(leadless)
    assert revised_assembly == {**original_assembly, 'sha256': stack['source_sha256']}
    files[assembly_member] = json_bytes(revised_assembly)
    section_samples(files, envelope)
    coupon, image = build_coupon(work / 'c2', cli, board_path, board, files, envelope)
    files[f'Coupon/{NAME}.zip'] = coupon
    files['Drawings/A3-NTC-C2-section-map.png'] = image
    files['Drawings/A3-NTC-compensated-hole-spacing.svg'] = render_map(board, rows, envelope)
    if jtag:
        drawing, proof = 'Drawings/A3-NTC-jtag.png', 'Checks/A3-NTC-jtag.json'
        files[drawing] = mux.render(old_cam, files)
    elif raw_feed:
        drawing, proof = 'Drawings/A3-NTC-raw-feed.png', 'Checks/A3-NTC-raw-feed.json'
        files[drawing] = raw.render(old_cam, files)
    elif power_feed:
        name, title, bounds = (('aux-feed', 'Revised · 0.22 mm trace and three pours', '106.95 95.8 5.4 7.8')
                               if aux_feed else
                               ('core-feed', 'Revised · 0.80 mm trace and two pours', '114.4 97.2 4.6 7.0'))
        drawing, proof = f'Drawings/A3-NTC-{name}.png', f'Checks/A3-NTC-{name}.json'
        files[drawing] = render_power_feed(old_cam, files, before, board, net=net, layer_name=layer_name,
                                           viewbox=bounds, title=title)
    else:
        drawing, proof = (('Drawings/A3-NTC-inner-signal-lands.png', 'Checks/A3-NTC-inner-signal-lands.json')
                          if inner_signal else (DRAWING, PROOF))
        files[drawing] = render_changes(old_cam, files, report)
    files[proof] = json_bytes(report)
    files['START-HERE-A3-NTC-RFQ.md'] = RFQ_GUIDE.read_bytes()
    output.write_bytes(zip_bytes(files))
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('baseline', type=Path, help='Untouched A3 NTC RFQ from before these four edits')
    cli.add_argument('work', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    variant = cli.add_mutually_exclusive_group()
    variant.add_argument('--inner-signal', action='store_true', help='Apply the later three-site signal-layer revision')
    variant.add_argument('--aux-feed', action='store_true', help='Replace the In5 AUX_2V5 variable-width feed')
    variant.add_argument('--core-feed', action='store_true', help='Replace the central In2 CORE_1V1 variable-width feed')
    variant.add_argument('--raw-feed', action='store_true', help='Rework north In2 RAW_2V5 and U9 supply lands')
    variant.add_argument('--jtag', action='store_true', help='Clean up the B.Cu JTAG mux and C144 routes')
    args = cli.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    assert args.baseline.resolve() != args.output.resolve()
    build(args.kicad_cli, args.baseline.resolve(), work, args.output.resolve(),
          inner_signal=args.inner_signal, aux_feed=args.aux_feed, core_feed=args.core_feed, raw_feed=args.raw_feed,
          jtag=args.jtag)
