"""Rebuild the A3 NTC factory set after the signal drill and mask review.

Use KiCad Python with the previous RFQ as input. Keep candidate and prior
release separate. Only the selected existing drill fields may change in CAD.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

import reinforce_a3_ntc_padstacks as rfq
from check_a3_stencil import flash_objects, flash_polygon
from check_a3_bare_board_test import read_gerber, aperture_shape
from gerbonara.graphic_objects import Flash
from shapely import Point, STRtree

SIGNALS = set("""/configuration/SPI_CLK /configuration/SPI_IO0 /configuration/SPI_IO1 SPI_CLK_SRC SPI_IO2 SPI_IO3
SPI_CS_N CFG0 CFG1 CFG2 PROGRAM_N PERST_1V8_N PERST_N DONE ALL_RAILS_OK CORE_GROUP_OK IO_OK
INPUT_OK CORE_EN AUX_EN PG_IO INPUT_FAULT_N /debug/LED_DONE_A /debug/LED_DONE_K /debug/PG_BUF
/debug/DONE_BUF FT_TDI FT_TMS FT_TDO FT_TCK USB_SLEEP_N USB_EEDATA USB_JTAG_OE_N USB_JTAG_ARM
USB_JTAG_SELECT JTAG_TDI JTAG_TDO JTAG_TCK JTAG_TMS J2_TCK J2_TMS J2_TDO JTAG_ISOLATE_N
JTAG_TDO_MUX USB_TDI_1V8 USB_TCK_1V8 USB_TCK_1V8_SRC KELVIN_IO_1V8 KELVIN_SERDES_1V1
KELVIN_AUX_2V5 KELVIN_RX_1V1 KELVIN_TX_1V1 KELVIN_VIN_PROTECTED KELVIN_SERDES_2V5""".split())
FILL = 'CAM/A3-via-in-pad.csv'
STEP = 'Assembly/A3-NTC-assembly.step'
# Independent engineering allowance on each mask opening in finished-hole coordinates.
MASK_ALLOWANCE = .0762


def select_sites(files):
    chosen = {row['via']: (float(row['CAD x mm']), float(row['CAD y mm']))
              for row in rfq.records(files[rfq.ALL_VIAS]) if row['net'] in SIGNALS
              and row['design d mm'] == '0.2' and float(row['ring + 32um']) < .0962}
    assert len(chosen) == len(set(chosen.values())) == 92
    return chosen


def stage(directory, source, chosen):
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(('Hardware/Card/', 'review/3d/vendor/')):
                archive.extract(name, directory)
    board = directory / rfq.PCB
    seen = set()

    def replace(match):
        via = match[0]
        key = re.search(rb'\(uuid "([^"]+)"\)', via)[1].decode()
        if key not in chosen:
            return via
        assert tuple(map(float, re.search(rb'\(at ([\d.]+) ([\d.]+)\)', via).groups())) == chosen[key]
        assert via.count(b'(drill 0.2)') == 1 and key not in seen
        seen.add(key)
        return via.replace(b'(drill 0.2)', b'(drill 0.15)')

    data, count = re.subn(rb'(?ms)^\t\(via\r?\n.*?^\t\)', replace, board.read_bytes())
    assert count == 657 and seen == chosen.keys()
    board.write_bytes(data)


def geometry(files, face):
    def openings(layer):
        return [(ref, flash_polygon(flash, *k[3:])) for flash, ref, k, _, _ in
                flash_objects(files[f'CAM/x61_accel-{face}_{layer}.gbr'])]
    masks, paste = openings('Mask'), openings('Paste')
    pads = [(o.attrs['.P'], aperture_shape(o), o.attrs.get('.N')) for o in read_gerber(files, face + '_Cu')
            if isinstance(o, Flash) and o.attrs.get('.P')]
    mt, pt, ct = (STRtree([a[1] for a in items]) for items in (masks, paste, pads))
    return masks, pads, mt, pt, ct


def proximity(files, via_table, overlaps):
    geom = {face: geometry(files, face) for face in 'FB'}
    evidence, added = [], {}
    for r in via_table:
        at = float(r['CAD x mm']), float(r['CAD y mm'])
        x, y = float(r['CAM x mm']), float(r['CAM y mm'])
        d = float(r['design d mm'])
        origin = Point(x, y)
        record = {'CAM X mm': x, 'CAM Y mm': y, 'net': r['net'], 'CAD hole mm': d}
        near = set()
        for face, (masks, pads, mt, pt, ct) in geom.items():
            for name, tree in [('mask', mt), ('paste', pt)]:
                gap = origin.distance(tree.geometries[tree.nearest(origin)]) - d / 2
                record[f'{face} {name} gap um'] = round(gap * 1000, 3)
            if at in overlaps:
                continue
            for i in mt.query(origin, 'dwithin', d/2 + MASK_ALLOWANCE):
                ref, polygon = masks[i]
                pin, pad, net = pads[ct.nearest(polygon.centroid)]
                assert ref == pin[0] and pad.intersects(polygon) and net[0] == r['net'], (ref, pin, net, r['net'])
                near.add(f'{face}.Cu {ref}.{pin[1]}')
        if near:
            added[at] = near
        record['basis'] = 'SMT overlap' if at in overlaps else 'mask proximity' if near else 'tent'
        record['related lands'] = ' / '.join(sorted(overlaps.get(at, near)))
        evidence.append(record)
    return evidence, added


def update_fill(files, board, chosen):
    vias, direct = rfq.via_bores_in_lands(board)
    old = {(float(r['CAD X mm']), float(r['CAD Y mm'])): set(r['SMT lands'].split(' / '))
           for r in rfq.records(files[FILL])}
    assert direct == old and len(direct) == 172
    table = rfq.records(files[rfq.ALL_VIAS])
    for r in table:
        at = float(r['CAD x mm']), float(r['CAD y mm'])
        v = vias[at]
        assert v.GetNetname() == r['net']
        d = pcb.ToMM(v.GetDrillValue())
        if r['via'] in chosen:
            assert d == .15 and chosen[r['via']] == at
        else:
            assert d == float(r['design d mm'])
        r['design d mm'] = d
    evidence, added = proximity(files, table, direct)
    assert len(added) == 18 and len(evidence) == len(vias) == 657
    jobs = []
    for r, e in zip(table, evidence, strict=True):
        if e['basis'] == 'tent':
            continue
        jobs.append({'CAD X mm': r['CAD x mm'], 'CAD Y mm': r['CAD y mm'],
                     'CAM X mm': e['CAM X mm'], 'CAM Y mm': e['CAM Y mm'],
                     'CAD hole mm': e['CAD hole mm'], 'Cu OD mm': r['F.Cu land mm'],
                     'SMT lands': e['related lands'] if e['basis'] == 'SMT overlap' else '',
                     'operation': 'IPC-4761 Type VII', 'basis': e['basis'],
                     'nearby openings': e['related lands'] if e['basis'] == 'mask proximity' else ''})
    files[FILL] = files['CAM-Review/A3-NTC-via-in-pad.csv'] = rfq.csv_bytes(list(jobs[0]), jobs)
    files['Checks/A3-NTC-mask-gap.csv'] = rfq.csv_bytes(list(evidence[0]), evidence)
    process = 'Checks/A3-NTC-process-review.json'
    report = json.loads(files[process])
    report.update(type_vii_sites=len(jobs), direct_overlap=len(direct), preventive_mask_fill=len(added))
    files[process] = rfq.json_bytes(report)
    gaps = [min(e['F mask gap um'], e['B mask gap um']) for e in evidence if e['basis'] == 'tent']
    assert min(gaps) > 1000 * MASK_ALLOWANCE
    return {**{k: report[k] for k in ('type_vii_sites', 'direct_overlap', 'preventive_mask_fill')},
            'nominal_mask_allowance_um': 76.2, 'remaining_tented': len(gaps),
            'minimum_nominal_tented_to_mask_um': min(gaps)}


def native(cli, source, work, files, chosen):
    def prepare(directory, archive):
        stage(directory, archive, chosen)
    board_path = rfq.audit_variant(cli, source, work/'base', files, stage_board=prepare)
    small = work / 'small-lot-source.zip'
    small.write_bytes(rfq.zip_bytes({k.removeprefix('Small-Lot/'): v for k, v in files.items()
                                     if k.startswith('Small-Lot/Hardware/')}))
    rfq.audit_variant(cli, small, work/'small-lot', files, stage_board=prepare, small_lot=True)
    changed = {(float(r['CAM x mm']), -float(r['CAM y mm'])) for r in rfq.records(files[rfq.ALL_VIAS])
               if r['via'] in chosen}
    assert len(changed) == 92
    old = {k: v for k, v in files.items() if k.startswith('CAM/')}
    for k, v in old.items():
        if not k.endswith(('.gbr', '.drl')):
            continue
        a, b = [(work / variant / 'cam' / Path(k).name).read_bytes() for variant in ('base', 'small-lot')]
        if k.endswith('.gbr'):
            published = files['Checks/Raw-' + Path(k).name.removeprefix('x61_accel-')] if '_Paste' in k else v
            assert rfq.identical_plot(a, b) and rfq.identical_plot(a, published), k
        else:
            new, prior = rfq.drill_positions(a), rfq.drill_positions(v)
            assert new == rfq.drill_positions(b)
            if k.endswith('-NPTH.drl'):
                assert new == prior
            else:
                for delta, d in ((new - prior, .15), (prior - new, .2)):
                    assert delta.total() == 92 and {(pos, tool) for _, pos, tool in delta} == {(p, d) for p in changed}
    rfq.refresh_cam(files, old, work/'base/cam')
    board = pcb.LoadBoard(str(board_path))
    coppers = {n: files[n] for n in old if n.endswith('_Cu.gbr')}
    result = {'variants_checked': ['base', 'small-lot'], 'ERC': 0, 'DRC': 0, 'unconnected': 0, 'parity': 0,
              'schematic_sheets': 18, 'CPL_unchanged': 286, 'drill_reductions': len(chosen),
              'gerber': rfq.verify_copper(board, coppers, old, {'changes': []}),
              'mask': update_fill(files, board, chosen)}
    return board_path, board, result


def electrical_checks(cli, work, board_path, files, chosen):
    ipc = work / 'board.ipc'
    subprocess.run([str(cli), 'pcb', 'export', 'ipcd356', '-o', str(ipc), str(board_path)], check=True)
    logical = rfq.repair(board_path, ipc.read_bytes())
    test = rfq.bare_board_test({**files, 'CAM/A3-60R.ipc': logical})
    assert test['Checks/A3-bare-board-test.json'] == files['Checks/A3-NTC-bare-board-test.json']

    def decimil(mm):
        return (round(mm*1e6)+1270)//2540
    for key, data in [('Checks/A3-NTC-KiCad-logical.ipc', logical), ('CAM/A3-NTC.ipc', test['CAM/A3-60R.ipc'])]:
        expected = {(decimil(x), -decimil(y)) for x, y in chosen.values()}
        before, after = [Counter(v.splitlines()) for v in (files[key], data)]
        assert (before-after).total() == len(expected) == len(chosen)
        assert Counter(s.replace(b'MD0079P', b'MD0059P') for s in (before-after).elements()) == after-before
        for r in (after-before).elements():
            assert b'VIA        MD0059PA00' in r
            expected.remove((int(r[42:49]), int(r[50:57])))
        assert not expected
        files[key] = data
    files['CAM-Review/A3-NTC.ipc'] = files['CAM/A3-NTC.ipc']


def recalculate(work, board_path, board, files, result, chosen, *, land_edits=(), moves=None, small_count=246):
    moves = dict(moves or {})
    staging = work / 'process.zip'
    staging.write_bytes(rfq.zip_bytes({k: v for k, v in files.items()
                                       if k.startswith('CAM/') or k in (rfq.PCB, 'Checks/A3-NTC-process-review.json')}))
    table = work / 'all-vias.csv'
    digest = sha256(files[rfq.PCB]).hexdigest()
    rows, sources, residual, pairs, all_pairs, copper, count = rfq.measure(
        board, digest, staging, all_via_output=table)
    assert count == 663 and len(rows) == small_count
    csv_data = rfq.csv_bytes(list(rows[0]), rows)
    files['CAM/A3-NTC-small-via-review.csv'] = csv_data
    envelope = rfq.summary(rows, sources, sha256(csv_data).hexdigest(), residual, pairs, all_pairs, copper, count)
    old_values, values = [{r['via']: r for r in rfq.records(data)} for data in
                          (files[rfq.ALL_VIAS], table.read_bytes())]
    assert len(values) == 657 and old_values.keys() == values.keys()
    sizes = Counter(r['design d mm'] for r in values.values())
    assert sizes == {'0.15': small_count, '0.2': 657-small_count}
    envelope.update(tool_size_counts=sizes, all_via_process_screen=rfq.ALL_VIAS,
                    small_via_type_vii_count=envelope['type_vii_count'], type_vii_count=result['mask']['type_vii_sites'])
    result['tool_counts'] = sizes
    result['small_type_vii'] = envelope['small_via_type_vii_count']
    result['ring_screen'] = [next(case for case in report['board_copper_scenarios']
                                  if case['additional_tool_diameter_um'] == 32)
                             for report in (json.loads(files[rfq.PROCESS]), envelope)]
    changes = []
    edits = {tuple(row['xy_mm']): row['layers'] for row in land_edits}
    for key, r in values.items():
        old = old_values[key]
        at = float(r['CAD x mm']), float(r['CAD y mm'])
        origin = float(old['CAD x mm']), float(old['CAD y mm'])
        assert old['net'] == r['net'] and at == moves.pop(origin, origin)
        if at == origin:
            assert all(old[c] == r[c] for c in ('CAM x mm', 'CAM y mm'))
        else:
            assert (float(r['CAM x mm']), -float(r['CAM y mm'])) == tuple(round(v, 3) for v in at)
        allowed = edits.pop(origin, {})
        actual = {c.removesuffix(' land mm'): [float(old[c]), float(r[c])]
                  for c in r if c.endswith('.Cu land mm') and old[c] != r[c]}
        assert actual == allowed, (at, actual, allowed)
        before, after = [round(float(v['ring + 32um'])*1000 - 20, 4) for v in (old, r)]
        if allowed:
            assert key not in chosen and old['design d mm'] == r['design d mm'] and before < 76.2 <= after
            result.setdefault('improved_rings_um', []).append([*at, before, after])
        else:
            delta_um = (float(r['ring + 32um']) - float(old['ring + 32um'])) * 1000
            assert round(delta_um, 5) == (25 if key in chosen else 0)
        if key in chosen:
            changes.append({**{k: r[k] for k in ('net', 'CAD x mm', 'CAD y mm', 'CAM x mm', 'CAM y mm', 'Type VII')},
                            'before mm': old['design d mm'], 'after mm': r['design d mm'],
                            'before ring um': before, 'after ring um': after})
    result['original_fills_still_below'] = sum(old_values[k]['Type VII'] == 'True' and
                                               float(v['ring + 32um']) < .0962 for k, v in values.items())
    assert not edits and not moves and len(changes) == len(chosen)
    if changes:
        result['minimum_changed_ring_um'] = min(r['after ring um'] for r in changes)
        files['Checks/A3-NTC-drill-changes.csv'] = rfq.csv_bytes(list(changes[0]), changes)
    files[rfq.ALL_VIAS] = table.read_bytes()
    files[rfq.PROCESS] = rfq.json_bytes(envelope)
    edge = rfq.audit_edge(staging, board_path)
    for field in ('outline_mm', 'bevel_spans_cam_X_mm', 'key_profile_cam', 'faces', 'plated_USB_slots_CAD_mm'):
        assert edge[field] == json.loads(files['Checks/A3-NTC-contact-edge.json'])[field]
    files['Checks/A3-NTC-contact-edge.json'] = rfq.json_bytes(edge)
    stack = json.loads(files['Checks/Stack.json'])
    stack['source_sha256'] = digest
    files['Checks/Stack.json'] = rfq.json_bytes(stack)
    key = 'Checks/A3-NTC-assembly-counts.json'
    revised = rfq.scan('A3 NTC', board_path)
    revised['source'] = rfq.PCB
    leadless = sorted(set(revised['leadless_refs_assumed']) | {'U1', 'U45'})
    revised.update(leadless_refs_assumed=leadless, leadless_components_assumed=len(leadless))
    assert revised == {**json.loads(files[key]), 'sha256': digest}
    files[key] = rfq.json_bytes(revised)
    rfq.section_samples(files, envelope)
    files['Drawings/A3-NTC-compensated-hole-spacing.svg'] = rfq.render_map(board, rows, envelope)


def refill_check(cli, work, board_path, files):
    from route_card_a3 import fill_zones_guarded
    from shutil import copytree

    clone = work / 'refill'
    copytree(board_path.parent, clone)
    path = clone / board_path.name
    project = path.with_suffix('.kicad_pro')
    original = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(path))
    fill_zones_guarded(board)
    pcb.SaveBoard(str(path), board)
    project.write_bytes(original)
    subprocess.run([cli, 'pcb', 'drc', '--severity-all', '--all-track-errors', '--schematic-parity',
                    '--exit-code-violations', '--format', 'json', '-o', clone/'check.json', path], check=True)
    layers = ','.join(board.GetLayerName(layer) for layer in board.GetEnabledLayers().CuStack())
    subprocess.run([cli, 'pcb', 'export', 'gerbers', '--no-protel-ext', '--layers', layers,
                    '-o', clone/'cam', path], check=True)

    def shapes(raw):
        lines, regions = Counter(), []
        for item in rfq.GerberFile.from_string(raw.decode('ascii')).objects:
            if isinstance(item, rfq.Region):
                assert item.polarity_dark and not any(item.arc_centers)
                regions.append(rfq.Polygon(item.outline).buffer(0))
            else:
                lines[repr(item.converted(rfq.MM))] += 1
        return lines, rfq.union_all(regions)
    changes = {}
    for plot in (clone/'cam').glob('*_Cu.gbr'):
        a, b = shapes(files['CAM/' + plot.name]), shapes(plot.read_bytes())
        assert a[0] == b[0]
        changes[plot.name] = a[1].symmetric_difference(b[1]).area
    assert len(changes) == 8 and max(changes.values()) < 1e-5
    return {'refilled_DRC': 0, 'refilled_region_difference_mm2': changes}


def export_models(cli, work, step_python, source, *, changed_drills=92):
    import os
    old = work / 'old'
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(('Hardware/Card/', 'review/3d/vendor/')):
                archive.extract(name, old)
    paths = []
    for folder in (old, work/'base'):
        path = work / (folder.name + '-assembly.step')
        subprocess.run([cli, 'pcb', 'export', 'step', '--force', '--cut-vias-in-body', '--no-dnp',
                        '--subst-models', '-o', path, rfq.PCB], cwd=folder, check=True)
        paths.append(path)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(rfq.ROOT/'build'/dep)
                                                     for dep in ('ocpdeps', 'fabrication-deps')))
    check = json.loads(subprocess.check_output([step_python, Path(__file__).with_name('check_a3_ntc_step_drills.py'),
                                                *paths, str(changed_drills)], env=env))
    return paths[-1].read_bytes(), check


def render_mask(files):
    from resvg_py import svg_to_bytes
    from shapely import box

    evidence = rfq.records(files['Checks/A3-NTC-mask-gap.csv'])
    extra = [row for row in evidence if row['basis'] == 'mask proximity']
    layers = {f: geometry(files, f) for f in 'FB'}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 786">',
             '<rect width="1440" height="786" fill="#10253a"/>',
             '<g font-family="Segoe UI" fill="#eef6ff">',
             '<text x="44" y="58" font-size="34" font-weight="bold">A3 NTC   /   Via-to-mask review</text>',
             '<text x="44" y="101" font-size="21">18 preventive Type VII sites    ·    Nominal Excellon and mask artwork    ·    Top-view coordinates on both faces</text>']
    for i, ref in enumerate(['R178.1', 'R137.1', 'D4.4', 'U20.8']):
        row, = [a for a in extra if ref in a['related lands']]
        face = row['related lands'][0]
        masks, pads, mt, pt, ct = layers[face]
        x, y, d = (float(row[k]) for k in ('CAM X mm', 'CAM Y mm', 'CAD hole mm'))
        ox = 44 + 344*i
        window = box(x-.26, y-.26, x+.26, y+.26)
        parts.extend([f'<g transform="translate({ox} 144)">',
                      f'<text y="17" font-size="24" font-weight="bold">{face}.Cu   /   {ref}</text>',
                      '<rect y="42" width="312" height="312" fill="#081929"/>',
                      f'<g transform="translate(156 198) scale(600 -600) translate({-x} {-y})">'])
        for index in mt.query(window, 'intersects'):
            polygon = window.intersection(masks[index][1])
            if polygon.area:
                points = ' '.join(f'{a},{b}' for a, b in polygon.exterior.coords)
                parts.append(f'<polygon points="{points}" fill="#3ec7af"/>')
        parts.extend([f'<circle cx="{x}" cy="{y}" r="{d/2+MASK_ALLOWANCE}" fill="none" stroke="#ff6481" stroke-width=".004" stroke-dasharray=".012,.006"/>',
                      f'<circle cx="{x}" cy="{y}" r="{d/2}" fill="#ffc266"/></g>',
                      f'<text y="398" font-size="27" font-weight="bold" fill="#ffda9f">{float(row[face+" mask gap um"]):g} µm   mask gap</text>',
                      f'<text y="437" font-size="20">Paste gap   {float(row[face+" paste gap um"]):g} µm</text>',
                      f'<text y="472" font-size="20">CAM   {x:.3f}, {y:.3f} mm</text></g>'])
    for x, c, title in [(44, '#ffc266', 'Nominal bore'), (360, '#3ec7af', 'Mask opening'),
                        (704, '#ff6481', 'Bore radius + 76.2 µm review allowance')]:
        parts.append(f'<circle cx="{x+10}" cy="681" r="9" fill="{c}"/><text x="{x+34}" y="688" font-size="22">{title}</text>')
    parts.append('<text x="44" y="746" font-size="20" fill="#a8c7db">Each window is 0.52 mm wide. Confirm mask registration, opening growth and hole tolerances with the fabricator.</text></g></svg>')
    return svg_to_bytes(svg_string=''.join(parts), width=1800)


def finish(cli, work, path, board, files, result, output):
    envelope = json.loads(files[rfq.PROCESS])
    for side, label in [('top', 'top'), ('bottom', 'underside')]:
        image = work / f'Board-{side}.png'
        subprocess.run([cli, 'pcb', 'render', '--width', '1568', '--height', '1768', '--side', side,
                        '--zoom', '0.92', '--background', 'opaque', '--quality', 'high', '--floor',
                        '-o', image, path], check=True)
        files[f'Assembly/Board-{label}.png'] = image.read_bytes()
    coupon, image = rfq.build_coupon(work / 'c2', cli, path, board, files, envelope)
    files[f'Coupon/{rfq.NAME}.zip'] = coupon
    files['Drawings/A3-NTC-C2-section-map.png'] = image
    files['Drawings/A3-NTC-mask-gap.png'] = render_mask(files)
    files['Checks/A3-NTC-signal-drills.json'] = rfq.json_bytes(result)
    files['START-HERE-A3-NTC-RFQ.md'] = rfq.RFQ_GUIDE.read_bytes()
    candidate = work/'candidate.zip'
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run([sys.executable, str(Path(__file__).with_name('render_a3_ntc_review.py')),
                    candidate, output, '--cli', cli], check=True)


def build(cli, source, work, output, step_python):
    with ZipFile(source) as archive:
        files = {k: archive.read(k) for k in archive.namelist()}
    chosen = select_sites(files)
    path, board, result = native(cli, source, work, files, chosen)
    electrical_checks(cli, work, path, files, chosen)
    recalculate(work, path, board, files, result, chosen)
    files[STEP], result['step'] = export_models(cli, work, step_python, source)
    result['environment'] = rfq.compare_environment(rfq.audit_environment(work/'old'/rfq.PCB),
                                                    rfq.audit_environment(path))
    result.update(refill_check(cli, work, path, files))
    finish(cli, work, path, board, files, result, output)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with validation assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('work', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--step-python', type=Path, required=True)
    parser.add_argument('--cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    args = parser.parse_args()
    assert args.baseline.resolve() != args.output.resolve()
    args.work.mkdir(parents=True)
    build(args.cli, args.baseline.resolve(), args.work.resolve(), args.output.resolve(), args.step_python)
