"""Verify and package the optional FT232H post-bead capacitors for the A3 NTC PCB."""

import argparse
import csv
from io import BytesIO, StringIO
import json
from math import isclose
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import drill_geometry, polyset, positive_copper, xy
from check_a3_bare_board_test import bare_board_test
from check_a3_ftdi_bypass_cam import GerberFile, verify
from check_a3_ntc_process import via_bores_in_lands
from check_card_core_monitor_connectivity import read_netlist
from pcb_supply_connectivity import audit_supplies
from repair_ipcd356_via_mask import repair
from resvg_py import svg_to_bytes
from route_card_a3 import track_key
from stage_a3_ftdi_bypass import BULK, NTC_PLL_VIA, ROOT
from build_a3_ntc_rfq import OUTPUT as BASE, PCB, json_bytes, zip_bytes
from shapely import Point, box, union_all


def geometry(board, original, fill_rows):
    vias, overlaps = via_bores_in_lands(board)
    expected_fill = {(float(row['CAD X mm']), float(row['CAD Y mm'])): set(row['SMT lands'].split(' / '))
                     for row in fill_rows if row['SMT lands']}
    assert overlaps == expected_fill and len(overlaps) == 172 and len(vias) == 658
    sources = {'USB_VPHY3V3': ('FB20', '2'), 'USB_VPLL3V3': ('FB21', '2'), 'GND': ('TP11', '1')}
    connected = audit_supplies(board, sources, include_groups=False)
    old_tracks = {t.m_Uuid.AsString(): track_key(t) for t in original.GetTracks()}
    new_tracks = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    assert old_tracks.items() <= new_tracks.items()
    delta = [t for t in board.GetTracks() if t.m_Uuid.AsString() not in old_tracks]
    assert len(delta) == 11
    assert [xy(t.GetPosition()) for t in delta if isinstance(t, pcb.PCB_VIA)] == [NTC_PLL_VIA]
    holes = union_all([drill_geometry(pad) for pad in board.GetPads()]
                      + [drill_geometry(via) for via in vias.values()])
    report = {}
    for ref, rail in BULK.items():
        fp = board.FindFootprintByReference(ref)
        assert fp.IsDNP()
        layer = fp.GetLayer()
        courtyard_layer = pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd
        yard = polyset(fp.GetCourtyard(courtyard_layer))
        neighbors = [(yard.distance(shape), other.GetReference()) for other in board.GetFootprints()
                     if other.GetLayer() == layer and other.GetReference() != ref
                     and not (shape := polyset(other.GetCourtyard(courtyard_layer))).is_empty]
        gap, neighbor = min(neighbors)
        assert gap > .25
        pad_to_hole = {}
        for pin, net in (('1', rail), ('2', 'GND')):
            pad = fp.FindPadByNumber(pin)
            assert (ref, pin) in connected[net]['source_connected_pads']
            pad_to_hole[pin] = round(positive_copper(pad, layer).distance(holes), 6)
        assert min(pad_to_hole.values()) >= .12
        report[ref] = {'face': 'bottom' if fp.IsFlipped() else 'top', 'location_mm': xy(fp.GetPosition()),
                       'supply': rail, 'nearest_courtyard': neighbor, 'courtyard_gap_mm': round(gap, 6),
                       'min_land_edge_to_nominal_drill_mm': pad_to_hole}
    for track in delta:
        if isinstance(track, pcb.PCB_VIA):
            continue
        dx, dy = (abs(a - b) for a, b in zip(xy(track.GetStart()), xy(track.GetEnd())))
        assert isclose(dx, dy, abs_tol=1e-6) or min(dx, dy) < 1e-6
        assert pcb.ToMM(track.GetWidth()) == .15
    via = vias[NTC_PLL_VIA]
    finished_diameter = pcb.ToMM(via.GetDrillValue())
    land_diameter = min(pcb.ToMM(via.GetWidth(layer)) for layer in board.GetEnabledLayers().CuStack())
    tool_radius = finished_diameter / 2 + .016
    tool = Point(NTC_PLL_VIA).buffer(tool_radius)
    nearby = tool.buffer(.8)
    metal = []
    local_objects = [obj for obj in [*board.GetTracks(), *board.GetPads()]
                     if obj.GetNetname() != via.GetNetname()
                     and nearby.intersects(box(*xy(obj.GetBoundingBox().GetOrigin()), *xy(obj.GetBoundingBox().GetEnd())))]
    for layer in board.GetEnabledLayers().CuStack():
        shapes = [shape for obj in local_objects if obj.IsOnLayer(layer)
                  and not (shape := positive_copper(obj, layer)).is_empty]
        shapes.extend(polyset(zone.GetFilledPolysList(layer)) for zone in board.Zones()
                      if zone.IsOnLayer(layer) and not zone.GetIsRuleArea() and zone.GetNetname() != via.GetNetname())
        metal.extend(tool.distance(shape) for shape in shapes if not shape.is_empty)
    drill_gap = min(tool.distance(drill_geometry(other)) - .016
                    for point, other in vias.items() if point != NTC_PLL_VIA)
    assert min(metal) > .20 and drill_gap > .30
    return {'pads': report, 'direct_overlaps': len(overlaps), 'added_tracks': len(delta)-1,
            'via': {'xy_mm': NTC_PLL_VIA, 'land_od_mm': land_diameter, 'finished_hole_mm': finished_diameter,
                    'modeled_tool_od_mm': round(2 * tool_radius, 6),
                    'ring_after_20um_radial_loss_mm': round(land_diameter / 2 - tool_radius - .020, 6),
                    'min_tool_to_foreign_copper_mm': round(min(metal), 6),
                    'min_to_other_compensated_via_drill_mm': round(drill_gap, 6)}}


def artwork(file, side, center):
    x, y = center
    min_x, min_y = x-2.9, y-2.2
    cam = GerberFile.open(file)
    fill = '#162933'
    native = ''.join(map(str, cam.svg_objects(fg='#ac7b4b', bg=fill)))
    report = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min_x} {min_y} 5.8 4.4">',
              f'<rect x="{min_x}" y="{min_y}" width="5.8" height="4.4" fill="{fill}"/>',
              f'<g transform="scale(1,-1)" opacity=".76">{native}</g>']
    ref = 'C172' if side == 'B' else 'C173'
    dx, dy = (0.48, 0) if side == 'B' else (0, 0.48)
    for ax, ay, label in ((x+dx, y-dy, '1'), (x-dx, y+dy, '2')):
        report.append(f'<circle cx="{ax}" cy="{ay}" r=".20" fill="none" stroke="#adf5ea" stroke-width=".035"/>'
                      f'<text x="{ax}" y="{ay+.05}" text-anchor="middle" fill="white" font-size=".17">{label}</text>')
    report.append(f'<rect x="{min_x}" y="{min_y}" width="5.8" height=".46" fill="#0d1b27" />'
                  f'<text x="{min_x+.14}" y="{min_y+.31}" fill="white" font-family="Arial" font-size=".25">'
                  f'{ref} DNP · {side}.Cu · KiCad X/Y</text></svg>')
    return svg_to_bytes(svg_string=''.join(report), width=820)


def package(trial, source, output, data, *, step_python=None):
    with ZipFile(source) as base:
        evidence = verify(trial, source)
        base_path = trial / 'baseline.kicad_pcb'
        base_path.write_bytes(base.read(PCB))
        native = trial / Path(PCB).name
        fill = base.read('CAM/A3-via-in-pad.csv')
        board = pcb.LoadBoard(str(native))
        evidence['layout'] = geometry(board, pcb.LoadBoard(str(base_path)), csv.DictReader(StringIO(fill.decode())))
        cam = {f'CAM/{p.name}': p.read_bytes() for p in (trial / 'CAM').iterdir()
               if p.suffix in ('.gbr', '.gbrjob', '.drl')}
        from build_a3_ntc_signal_drills import proximity
        from build_card_rfq import csv_bytes
        from build_a3_ntc_via_coupon import records
        table = records(base.read('CAM/A3-NTC-all-via-process.csv'))
        x, y = NTC_PLL_VIA
        table.append({'CAD x mm': x, 'CAD y mm': y, 'CAM x mm': x, 'CAM y mm': -y,
                      'design d mm': .15, 'net': BULK['C173']})
        review, extra = proximity(cam, table, via_bores_in_lands(board)[1])
        assert extra == {(float(r['CAD X mm']), float(r['CAD Y mm'])): set(r['nearby openings'].split(' / '))
                         for r in records(fill) if not r['SMT lands']}
        evidence['layout'].update(type_vii_sites=len(records(fill)), preventive_mask_fill=len(extra))
        erc, drc = (json.loads((trial / (name + '.json')).read_bytes()) for name in ('erc', 'drc'))
        assert len(erc['sheets']) == 18 and not any(sheet['violations'] for sheet in erc['sheets'])
        assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
        evidence['kicad_checks'] = {'sheets': 18, 'erc': 0, 'drc': 0, 'unconnected': 0, 'parity': 0}
        netlist = (trial/'net.xml').read_bytes()
        old_nets, old_parts = read_netlist(BytesIO(base.read('Checks/net.xml')))
        new_nets, new_parts = read_netlist(BytesIO(netlist))
        added_pins = {rail: {(ref, '1')} for ref, rail in BULK.items()}
        added_pins['GND'] = {(ref, '2') for ref in BULK}
        assert len(new_nets) == 429 and new_nets == {
            net: pins | added_pins.get(net, set()) for net, pins in old_nets.items()}
        assert old_parts.items() <= new_parts.items() and new_parts.keys() - old_parts.keys() == BULK.keys()
        evidence['netlist'] = {'nets': len(new_nets),
                               'added_pins': {net: sorted(pins) for net, pins in added_pins.items()}}
        logical = repair(native, (trial/'native.ipc').read_bytes())
        physical = bare_board_test({**cam, 'CAM/A3-60R.ipc': logical,
                                     'CAM/A3-via-in-pad.csv': fill, 'Checks/net.xml': netlist})
        ipc_report = json.loads(physical['Checks/A3-bare-board-test.json'])
        evidence['ipc'] = {key: ipc_report[key] for key in (
            'logical_ipc_net_groups', 'physical_test_net_groups', 'ipc_test_records_retained')}
        assert tuple(evidence['ipc'].values()) == (429, 422, 1992)

        old_step = trial / 'baseline.step'
        old_step.write_bytes(base.read('Assembly/A3-NTC-assembly.step'))
        if step_python is None:
            from check_a3_x61_fit import step_population_geometry

            evidence['step'] = step_population_geometry(old_step, trial/'assembly.step', trial/'options.step',
                                                        fitted_count=286, option_refs=set(BULK))
        else:
            # The system Open CASCADE wheel and KiCad's embedded Python can use different ABIs.
            evidence['step'] = json.loads(subprocess.check_output(
                [str(step_python), str(ROOT/'scripts/check_a3_x61_fit.py'), '--step-population',
                 str(old_step), str(trial/'assembly.step'), str(trial/'options.step'), '286', *BULK]))
        # The fitted stencil excludes both new option pads. Preserve raw KiCad plots for hand assembly review.
        files = {name: (trial / Path(name).relative_to('Hardware/Card')).read_bytes()
                 for name in base.namelist() if name.startswith('Hardware/Card/') and not name.endswith('/')}
        files.update({name: base.read(name) for name in base.namelist()
                      if name.startswith('review/3d/vendor/') and not name.endswith('/')})
        files.update(cam)
        files.update({
            'CAM/A3-NTC-FTDI.ipc': physical['CAM/A3-60R.ipc'], 'CAM/A3-via-in-pad.csv': fill,
            'Checks/A3-NTC-mask-gap.csv': csv_bytes(list(review[0]), review),
            'Checks/Original-KiCad.ipc': logical, 'Checks/A3-bare-board-test.json': physical['Checks/A3-bare-board-test.json'],
            'Checks/net.xml': netlist, 'Schematic/A3-NTC-FTDI-schematic.pdf': (trial / 'schematic.pdf').read_bytes(),
            'Assembly/A3-NTC-assembly.step': (trial / 'assembly.step').read_bytes(),
            'Assembly/Option-locations.step': (trial / 'options.step').read_bytes(),
            'Assembly/A3-NTC-BOM-QUOTATION.csv': base.read('Assembly/A3-NTC-BOM-QUOTATION.csv'),
            'Assembly/A3-NTC-CPL-QUOTATION.csv': base.read('Assembly/A3-NTC-CPL-QUOTATION.csv'),
            'Assembly/KiCad-BOM-with-DNP.csv': (trial / 'bom.csv').read_bytes(),
            'START-HERE.md': (ROOT / 'docs/manufacturing/a3-ntc-ftdi-options.md').read_bytes(),
        })
    for name in ('erc.json', 'drc.json', 'raw-F_Paste.gbr', 'raw-B_Paste.gbr'):
        files['Checks/' + name] = (trial / name).read_bytes()
    for side, ref in (('B', 'C172'), ('F', 'C173')):
        preview = artwork(trial / 'CAM' / f'x61_accel-{side}_Cu.gbr', side, evidence['layout']['pads'][ref]['location_mm'])
        name = f'A3-NTC-{ref}-CAM.png'
        files[f'Review/{name}'] = preview
        output.with_name(name).write_bytes(preview)
    files['Checks/A3-NTC-FTDI-verification.json'] = json_bytes(evidence)
    data.write_bytes(files['Checks/A3-NTC-FTDI-verification.json'])
    output.write_bytes(zip_bytes(files))
    with ZipFile(output) as bundled:
        assert bundled.testzip() is None and set(bundled.namelist()) == files.keys()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('trial', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('report', type=Path)
    cli.add_argument('--source', type=Path, default=BASE)
    cli.add_argument('--step-python', type=Path, help='Python with Open CASCADE available for STEP verification')
    args = cli.parse_args()
    package(args.trial, args.source, args.output, args.report, step_python=args.step_python)
