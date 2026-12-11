"""Independently compare the B1.10 CAM and assembly data with KiCad and B1.9."""

import argparse
from collections import Counter
import csv
import json
from math import dist
from pathlib import Path
import sys
import warnings
from zipfile import ZipFile
from io import BytesIO, StringIO

for folder in ('routing-deps', 'fabrication-deps'):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build' / folder))

from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import MM, Tag
import pcbnew as pcb
from shapely import union_all
from shapely.geometry import LineString, Point

from audit_card_environment import Measurements, polyset
from audit_pcb_track_angles import off_angle_tracks, sharp_track_joins
from check_b1_10_channels import electrical_test, render_channels, repair_via_masks, verify_channels, via_mask_flags
from build_b1_12v_monitor_pcb import HOST_PLACEMENT, XY_PLACEMENT, pad
from build_b1_12v_monitor_schematic import (
    AND_FP, C27_FP, C27_MPN, C_FP, HOST_BYPASS, HOST_SENSE_ENABLE, HOST_SUPERVISOR,
    MINI_RAIL_RESISTORS, R_FP, RESET_PULLDOWN, SENSE_RESISTORS, U13_FP, U13_MPN, U13_VALUE,
)
from check_card_core_monitor_connectivity import read_netlist
from package_b1_rail_reset import sensitive, tracks, xy


LOCAL_12V_PROBES = {
    ('R44', '1'): ('C_FAST_SENSE_12V', 'Sense input (U18.3)'),
    ('U18', '2'): ('C_12V_REF', 'Reference input'),
    ('U19', '1'): ('C_12V_CMP_OK', 'Comparator output (U18.1)'),
    ('C27', '1'): ('PI5V_C', 'Local Pi 5 V'),
    ('C27', '2'): ('GND', 'Local ground'),
    ('U19', '4'): ('C_FAST_OK_12V', '12 V gate output'),
}


def local_12v_probes(board, nets, gerbers):
    result = {}
    for (ref, pin), (net, label) in LOCAL_12V_PROBES.items():
        footprint = board.FindFootprintByReference(ref)
        contact = footprint.FindPadByNumber(pin)
        position = xy(contact.GetPosition())
        assert footprint.IsFlipped() and contact.GetNetname() == net and (ref, pin) in nets[net]
        for layer, identifier in (('B_Cu', ('.P', (ref, pin))), ('B_Mask', ('.C', (ref,)))):
            flash, = [obj for shape in gerbers[layer].objects
                      if isinstance(shape, Flash) and shape.attrs.get(identifier[0]) == identifier[1]
                      for obj in (shape.converted(MM),) if (obj.x, -obj.y) == position]
            assert flash.polarity_dark, (ref, pin, layer)
        result[f'{ref}.{pin}'] = {'net': net, 'label': label, 'side': 'B.Cu', 'xy_mm': position}
    return result


def check_perst_probe(paths, old_tracks, new_tracks, gerbers):
    net = 'C_PERST_N'
    probe = paths.pad('TP5', 1)
    ground = paths.pad('C22', 2)
    a, g = (xy(item.GetPosition()) for item in (probe, ground))
    assert a == (198., 145.) and ground.GetNetname() == 'GND'
    branch = paths.path(net, pcb.F_Cu, a, [(199.8, 143.33)])
    assert branch['minimum_track_width_mm'] == .20 and 2.49 <= branch['length_mm'] < 2.50
    assert len(branch['points_mm']) == 3 and branch['edge_types'] == ['track', 'track']

    def centerlines(rows, layer):
        return union_all([LineString((a, b)) for n, l, a, b, _ in rows
                          if n == net and l == layer and a != b])

    removed = {}
    for layer in (pcb.F_Cu, pcb.B_Cu):
        before, after = (centerlines(rows, layer) for rows in (old_tracks, new_tracks))
        removed[paths.b.GetLayerName(layer)] = round(before.difference(after).length, 4)
        assert after.difference(before).length < (2.50 if layer == pcb.F_Cu else .000001)
    removed_vias = sorted(a for n, _, a, b, _ in old_tracks - new_tracks if n == net and a == b)
    assert removed_vias == [(163.25, 106.5), (194., 128.25)]
    assert not [row for row in new_tracks - old_tracks if row[0] == net and row[2] == row[3]]
    assert all(xy(via.GetPosition()) not in removed_vias for via in paths.vias)

    def gerber_flashes(layer, ref, pin):
        key, identifier = ('.P', (ref, pin)) if layer == 'F_Cu' else ('.C', (ref,))
        return [shape.converted(MM) for shape in gerbers[layer].objects
                if isinstance(shape, Flash) and shape.attrs.get(key) == identifier]

    for layer in ('F_Cu', 'F_Mask'):
        flash, = gerber_flashes(layer, 'TP5', '1')
        assert (flash.x, -flash.y, flash.aperture.diameter) == (*a, 1.5)
        assert any((flash.x, -flash.y) == g for flash in gerber_flashes(layer, 'C22', '2'))
    assert not gerber_flashes('F_Paste', 'TP5', '1')
    lines = {frozenset(((o.x1,-o.y1),(o.x2,-o.y2))): o.aperture.diameter
             for shape in gerbers['F_Cu'].objects
             if isinstance(shape, Line) and shape.attrs.get('.N') == (net,)
             for o in (shape.converted(MM),)}
    points = [tuple(point) for point in branch['points_mm']]
    assert all(lines[frozenset((start, stop))] == .2 for start, stop in zip(points, points[1:]))
    return {
        'net': net, 'test_pad': 'TP5.1', 'local_ground_pad': 'C22.2',
        'ground_pad_mm': g, 'pad_center_spacing_mm': round(dist(a, g), 4),
        'track': branch, 'old_copper_centerline_removed_mm': removed,
        'removed_through_vias_mm': removed_vias,
        'local_ground_return': paths.ground_return(ground)['track_path_to_connected_plane_via'],
        'gerber_top_copper_and_mask_diameter_mm': 1.5, 'gerber_has_no_paste_at_tp5': True,
    }


def verify(baseline, board, baseline_zip, review, cam, raw_ipc=None):
    old_tracks, new_tracks = map(tracks, (baseline, board))

    def high_speed(row):
        return sensitive(row[0]) or row[0] in ('M_USB_N', 'M_USB_P')

    old_high_speed, new_high_speed = (
        Counter({row: n for row, n in values.items() if high_speed(row)})
        for values in (old_tracks, new_tracks)
    )
    assert old_high_speed == new_high_speed
    assert baseline.GetCopperLayerCount() == board.GetCopperLayerCount() == 4
    assert not list(sharp_track_joins(board))
    old_off_angle = {row['id']: row for row in off_angle_tracks(baseline, .002)}
    assert all(row == old_off_angle[row['id']] for row in off_angle_tracks(board, .002))
    directions = Counter()
    for net, layer, a, b, sizes in new_tracks - old_tracks:
        if len(sizes) != 1:
            continue
        assert layer in (pcb.F_Cu, pcb.B_Cu), net
        dx, dy = (abs(pcb.FromMM(x) - pcb.FromMM(y)) for x, y in zip(a, b))
        assert min(dx, dy, abs(dx-dy)) <= 2, (net, a, b)
        directions[board.GetLayerName(layer)] += 1

    corridor = union_all(
        [(Point(*a) if a == b else LineString((a, b))).buffer(.5)
         for _, _, a, b, _ in new_high_speed]
    )
    plane_area = {}
    for layer in (pcb.In1_Cu, pcb.In2_Cu):
        planes = [union_all([polyset(zone.GetFilledPolysList(layer)) for zone in layout.Zones()
                            if zone.IsOnLayer(layer) and zone.GetNetname() == 'GND'])
                  for layout in (baseline, board)]
        lost = planes[0].difference(planes[1]).intersection(corridor).area
        restored = planes[1].difference(planes[0]).intersection(corridor)
        # The removed TP5 via next to C_HOST_TX frees its former antipad.
        # A change anywhere else in the high-speed corridor needs review.
        former_antipad = Point(194., 128.25).buffer(.56)
        assert lost < .000001 and restored.difference(former_antipad).area < .000001
        assert .32 < restored.area < .34, (layer, restored.area)
        plane_area[board.GetLayerName(layer)] = {
            'lost_mm2': round(lost, 8), 'restored_mm2': round(restored.area, 8),
        }

    with ZipFile(baseline_zip) as archive:
        old, old_parts = read_netlist(BytesIO(archive.read('Verification/Netlist.xml')))
        purchase_rows = csv.DictReader(StringIO(archive.read('Assembly/B1.9-BOM-FITTED.csv').decode('utf-8-sig')))
        old_purchase = {row['Reference']: row['MPN'] for row in purchase_rows}
        baseline_outline = GerberFile.from_string(
            archive.read('CAM/pcie_interface_bench-Edge_Cuts.gbr').decode('ascii'))
    nets, parts = read_netlist(review / 'net.xml')
    expected = {
        'C_RESTART_OK': (old['C_RESTART_OK'] - {('U13','2')}) | {('U13','6')},
        'C_FAST_SENSE_12V': {('U7','6'), ('R44','1'), ('U18','3')},
        'C_FAST_OK_12V': {('U19','4'), ('U11','3')},
        'C_12V_REF_CHECK': {('R63','2'), ('R64','1'), ('U18','6')},
        'C_12V_REF_RAW': {('U20','6'), ('R61','1'), ('C26','1')},
        'C_12V_REF': {('R61','2'), ('R62','1'), ('U18','2'), ('U18','5')},
        'C_12V_CMP_OK': {('U18','1'), ('U19','1')},
        'C_12V_REF_PRESENT': {('U18','7'), ('U19','2')},
        'Net-(R40-Pad2)': {('R40','2'), ('R60','1')},
        'C_3V3': (old['C_3V3'] - {('R22','1')}) | {('U5','3')},
        'M_3V3': (old['M_3V3'] - {('R27','1')}) | {('U6','3')},
        HOST_SENSE_ENABLE: {('U7','1'), ('U7','4'), ('U7','10'), ('U21','1'), ('R65','1')},
        'GND': (old['GND'] - {('R40','2'), ('U13','3'), ('U5','3'), ('U6','3')}) | {
            ('R22','1'), ('R27','1'),
            ('U13','2'),
            ('U8','4'), ('U8','5'), ('R60','2'), ('U18','4'), ('U19','3'), ('U20','4'),
            ('C25','2'), ('C26','2'), ('C27','2'), ('C28','2'), ('R62','2'), ('R64','2'),
            ('U21','3'), ('C29','2'), ('R65','2')},
        'PI5V_C': (old['PI5V_C'] - {('U7','1'), ('U7','4'), ('U7','10')}) | {
            ('U13','3'), ('U21','2'), ('C29','1'),
            ('U18','8'), ('U19','5'), ('U20','2'), ('C25','1'), ('C27','1'), ('C28','1'), ('R63','1')},
    }
    assert all(nets.get(net) == pins for net, pins in expected.items()), {
        net: (nets.get(net, set()) ^ pins) for net, pins in expected.items() if nets.get(net) != pins}
    original = {name: pins for name, pins in old.items() if name not in expected}
    actual = {name: pins for name, pins in nets.items() if name not in expected}
    for name in set(original) | set(actual):
        if name.startswith('unconnected-'):
            continue
        assert actual.get(name) == original.get(name), name
    assert all(parts[ref] == (value, footprint, mpn or old_purchase.get(ref))
               for ref, (value, footprint, mpn) in old_parts.items()
               if ref not in (*SENSE_RESISTORS, *MINI_RAIL_RESISTORS, 'R22', 'R27', 'R39', 'R40', 'U13'))
    assert all(parts[ref] == (value, old_parts[ref][1], mpn)
               for ref, (value, mpn, _) in (SENSE_RESISTORS | MINI_RAIL_RESISTORS).items())
    assert parts['U13'] == (U13_VALUE, U13_FP, U13_MPN)
    assert all(parts[ref] == (RESET_PULLDOWN[0], old_parts[ref][1], RESET_PULLDOWN[1])
               for ref in ('R22', 'R27'))
    assert set(parts) - set(old_parts) == (XY_PLACEMENT.keys() | HOST_PLACEMENT.keys()) - {'R44'}
    assert parts['U21'] == (HOST_SUPERVISOR, AND_FP, HOST_SUPERVISOR)
    assert parts['C29'] == (HOST_BYPASS[0], C_FP, HOST_BYPASS[1])
    assert parts['R65'] == (RESET_PULLDOWN[0], R_FP, RESET_PULLDOWN[1])
    for pin, pin_name in (('4','MR_N'), ('5','CT')):
        assert nets[f'unconnected-(U21-{pin_name}-Pad{pin})'] == {('U21',pin)}
    assert {ref: (parts[ref][0], parts[ref][2]) for ref in ('R39', 'R40', 'R60')} == {
        'R39': ('1.50k 0.01%', 'RNCF0603TKY1K50'),
        'R40': ('499R 0.01%', 'RNCF0603TKY499R'),
        'R60': ('68R 0.1%', 'RT0603BRD0768RL'),
    }
    assert parts['C27'] == ('100nF 16V X7R', C27_FP, C27_MPN)

    bypass = board.FindFootprintByReference('C27')
    assert bypass.IsFlipped() and board.FindFootprintByReference('U18').IsFlipped()
    paths = Measurements(board)
    paths.reference_map[pcb.B_Cu] = pcb.In2_Cu
    supply = paths.path('PI5V_C', pcb.B_Cu, xy(pad(board, 'C27', 1).GetPosition()),
                        [xy(pad(board, 'U18', 8).GetPosition())])
    grounds = {ref: paths.ground_return(pad(board, ref, pin))['track_path_to_connected_plane_via']
               for ref, pin in (('C27', 2), ('U18', 4))}
    assert supply['length_mm'] < 2 and supply['minimum_track_width_mm'] == .23
    assert all(path['length_mm'] <= 1 for path in grounds.values())
    u13_supply = paths.path('PI5V_C', pcb.F_Cu, xy(paths.pad('U13', 5).GetPosition()),
                           [xy(paths.pad('C20', 1).GetPosition())])
    assert u13_supply['length_mm'] < 3.10 and u13_supply['minimum_track_width_mm'] == .18
    supervisor_drive = {}
    for ref, resistor, supply_net in (('U5', 'R22', 'C_3V3'), ('U6', 'R27', 'M_3V3')):
        dvcc, vcc = (paths.pad(ref, pin) for pin in (3, 4))
        local_supply = paths.path(supply_net, pcb.F_Cu, xy(dvcc.GetPosition()), [xy(vcc.GetPosition())])
        pull_return = paths.ground_return(paths.pad(resistor, 1))['track_path_to_connected_plane_via']
        assert local_supply['length_mm'] == .5 and local_supply['minimum_track_width_mm'] == .20
        assert pull_return['length_mm'] == 1.175, pull_return
        supervisor_drive[ref] = {'DVCC_supply': local_supply, 'pulldown_ref': resistor,
                                 'pulldown_ground': pull_return}
    assert all(board.FindFootprintByReference(ref).IsFlipped() for ref in HOST_PLACEMENT)
    host_bypass = paths.path('PI5V_C', pcb.B_Cu, xy(paths.pad('U21', 2).GetPosition()),
                             [xy(paths.pad('C29', 1).GetPosition())])
    host_ground = {ref: paths.ground_return(paths.pad(ref, pin))['track_path_to_connected_plane_via']
                   for ref, pin in (('U21', 3), ('C29', 2), ('R65', 2))}
    assert host_bypass['length_mm'] < 3.45 and host_bypass['minimum_track_width_mm'] == .20, host_bypass
    assert all(path['length_mm'] < 1.31 for path in host_ground.values()), host_ground

    erc = json.loads((review / 'ERC.json').read_text(encoding='utf-8'))
    drc = json.loads((review / 'DRC.json').read_text(encoding='utf-8'))
    assert all(not sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations','unconnected_items','schematic_parity'))

    gerbers = {f.stem.rsplit('-',1)[-1]: GerberFile.open(f) for f in cam.glob('*.gbr')}
    assert len(gerbers) == 11
    assert Counter(map(str,baseline_outline.svg_objects())) == Counter(map(str,gerbers['Edge_Cuts'].svg_objects()))
    channels = verify_channels(board, review/'net.xml', gerbers, paths)
    via_masks = via_mask_flags(board, gerbers)
    ipc = cam/'B1.10.ipc'
    if raw_ipc is not None:
        repair_via_masks(raw_ipc, ipc, via_masks)
    ipc_test = electrical_test(board, ipc, via_masks)
    perst_probe = check_perst_probe(paths, old_tracks, new_tracks, gerbers)
    pads_reviewed = Counter()
    for ref in sorted(XY_PLACEMENT.keys() | HOST_PLACEMENT.keys() | SENSE_RESISTORS.keys()
                      | MINI_RAIL_RESISTORS.keys() | {'R39','R40','U13'}):
        part = board.FindFootprintByReference(ref)
        side = 'B' if part.IsFlipped() else 'F'
        expected_cu = Counter((round(x,6),round(-y,6)) for x,y in (xy(p.GetPosition()) for p in part.Pads()))
        for name in ('Cu','Mask','Paste'):
            flashes = Counter((round(o.x,6),round(o.y,6))
                              for shape in gerbers[f'{side}_{name}'].objects
                              if isinstance(shape,Flash) and
                              (name != 'Cu' or shape.attrs.get('.P', ('',))[0] == ref)
                              for o in (shape.converted(MM),))
            assert expected_cu <= flashes, (ref, name, expected_cu - flashes)
        pads_reviewed[side] += expected_cu.total()

    physical_holes = {'PTH': Counter(), 'NPTH': Counter()}
    for item in [*board.GetTracks(), *board.GetPads()]:
        if isinstance(item,pcb.PCB_VIA):
            kind, size = 'PTH', pcb.ToMM(item.GetDrillValue())
        elif isinstance(item,pcb.PAD) and item.GetDrillSize().x:
            kind = 'NPTH' if item.GetAttribute() == pcb.PAD_ATTRIB_NPTH else 'PTH'
            dx, dy = xy(item.GetDrillSize())
            assert dx == dy, (item.GetParentFootprint().GetReference(), item.GetNumber())
            size = dx
        else:
            continue
        x, y = xy(item.GetPosition())
        physical_holes[kind][(x,-y,size)] += 1
    parsed_drills = {}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','.*G90 header statement found after end of header',SyntaxWarning)
        for kind in physical_holes:
            drill = ExcellonFile.open(cam / f'pcie_interface_bench-{kind}.drl')
            parsed_drills[kind] = drill
            hits = Counter((round(o.x,6),round(o.y,6),round(o.aperture.diameter,6))
                           for obj in drill.objects for o in (obj.converted(MM),))
            observed = list((hits - physical_holes[kind]).elements())
            for expected_hole in (physical_holes[kind] - hits).elements():
                match = next((p for p in observed if max(abs(a-b) for a,b in zip(p,expected_hole)) <= .00051),None)
                assert match is not None, (kind,expected_hole)
                observed.remove(match)
            assert not observed, (kind,observed)

    with (review / 'BOM.csv').open(encoding='utf-8-sig',newline='') as file:
        bom = list(csv.DictReader(file))
    with (review / 'CPL.csv').open(encoding='utf-8-sig',newline='') as file:
        positions = {row['Ref']: row for row in csv.DictReader(file)}
    stuff = {fp.GetReference(): fp for fp in board.GetFootprints()
             if not fp.GetAttributes() & (pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES)}
    assert set(positions) == set(stuff), (set(positions)-set(stuff),set(stuff)-set(positions))
    by_mpn = Counter()
    sites = Counter()
    feeder_mpns = {'top': set(), 'bottom': set()}
    for ref, footprint in stuff.items():
        x,y = xy(footprint.GetPosition())
        row = positions[ref]
        assert (float(row['PosX']),float(row['PosY'])) == (x,-y)
        assert row['Side'] == ('bottom' if footprint.IsFlipped() else 'top')
        if ref in parts:
            value, package, mpn = parts[ref]
            assert value == row['Val'] and package.split(':')[-1] == row['Package']
            assert mpn, ref
            by_mpn[(value,package,mpn)] += 1
            pads = [pad for pad in footprint.Pads() if pad.GetNumber() and pad.GetAttribute() != pcb.PAD_ATTRIB_NPTH]
            process = 'through_hole' if any(pad.GetDrillSize().x for pad in pads) else row['Side']
            sites[process] += len(pads)
            if process in feeder_mpns:
                feeder_mpns[process].add(mpn)
    bom_qty = Counter({(row['Value'],row['Footprint'],row['MPN']): int(row['Qty'])
                       for row in bom if not row['DNP']})
    assert not by_mpn-bom_qty, by_mpn-bom_qty

    return {
        'revision':'B1.10', 'schematic_sheets':len(erc['sheets']), 'nets_including_nc':len(nets),
        'erc':0, 'drc':0, 'unrouted':0, 'schematic_parity':0,
        'copper_layers':4, 'new_track_segments':dict(directions),
        'unchanged_high_speed_segments_and_vias':new_high_speed.total(),
        'reference_plane_change_mm2_within_0p5mm':plane_area,
        'connector_channels': channels,
        'ipc_d356': ipc_test,
        'u18_bypass': {'side':'B.Cu', 'ground_plane':'In2.Cu', 'mpn':C27_MPN,
                       'supply_path':supply, 'ground_paths_to_connected_plane_vias':grounds},
        'u13_c20_supply_path': u13_supply,
        'supervisor_push_pull_paths': supervisor_drive,
        'host_supervisor': {'enable_pins': ['U7.1','U7.4','U7.10','U21.1','R65.1'],
                            'no_connect_pins': ['U21.4','U21.5'],
                            'bypass_supply_path': host_bypass, 'ground_paths': host_ground},
        'cem_perst_probe': perst_probe,
        'cem_local_12V_probes': local_12v_probes(board, nets, gerbers),
        'edge_cuts_matches_B1p9':True, 'gerber_layers':len(gerbers),
        'cad_pads_verified_in_copper_mask_paste':dict(pads_reviewed),
        'drill_positions_and_diameters':{side: holes.total() for side,holes in physical_holes.items()},
        'cpl_including_through_hole':dict(Counter(row['Side'] for row in positions.values())),
        'stuffed_bom_quantities_matched_to_cpl':sum(by_mpn.values()),
        'unique_orderable_mpns':len({mpn for _,_,mpn in by_mpn}),
        'assembly_pad_counts':dict(sites),
        'feeder_part_numbers_by_side':{side: len(numbers) for side, numbers in feeder_mpns.items()},
        'unique_smt_feeder_part_numbers':len(feeder_mpns['top'] | feeder_mpns['bottom']),
    }, gerbers, parsed_drills


def preview(gerbers, drills, side, output):
    layers = (
        ('Cu','#d88b60','Copper'), ('Mask','#dfcc84','Mask openings'),
        ('Silkscreen','#f5f5f0','Silkscreen'),
    )
    backdrop = '#101923'
    def group(layer,color):
        return str(Tag('g',list(layer.svg_objects(fg=color,bg=backdrop))))
    image = ''.join(group(gerbers[f'{side}_{name}'],color) for name,color,_ in layers)
    image += group(gerbers['Edge_Cuts'],'#6be4dc') + group(drills['PTH'],'#702c80') + group(drills['NPTH'],'#c85b9b')
    legend = ' / '.join(label for _,_,label in layers)
    transform = 'scale(1 -1)' if side == 'F' else 'translate(390 0) scale(-1 -1)'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="173 57 44 63">
<rect x="173" y="57" width="44" height="63" fill="{backdrop}"/>
<svg x="173" y="62" width="44" height="58" viewBox="173 62 44 58" overflow="hidden">
<g transform="{transform}">{image}</g></svg>
<g fill="#f5f5f0" font-family="sans-serif">
<text x="174.5" y="59.15" font-size="1.05">B1.10 / {side}.Cu / 12 V monitor</text>
<text x="174.5" y="60.8" font-size=".61">{legend} / Edge.Cuts / PTH / NPTH</text>
</g></svg>'''
    from resvg_py import svg_to_bytes
    output.write_bytes(svg_to_bytes(svg_string=svg,width=1100))


def preview_perst(gerbers, drills, probe, output):
    bg = '#101923'
    layers = ((gerbers['F_Cu'], '#9f644c'), (gerbers['F_Mask'], '#dfcc84'),
              (gerbers['F_Silkscreen'], '#f5f5f0'), (drills['PTH'], '#702c80'))
    image = ''.join(str(Tag('g', list(layer.svg_objects(fg=color, bg=bg)))) for layer, color in layers)
    points = ' '.join(f'{x},{y}' for x,y in probe['track']['points_mm'])
    sx, sy = probe['track']['points_mm'][0]
    gx, gy = probe['ground_pad_mm']
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="183 130 27 23">
<rect x="183" y="130" width="27" height="23" fill="{bg}"/>
<svg x="183" y="134" width="27" height="15" viewBox="183 134 27 15" overflow="hidden">
<g transform="scale(1 -1)">{image}</g>
<polyline points="{points}" fill="none" stroke="#2ce3db" stroke-width=".20"/>
<circle cx="{sx}" cy="{sy}" r=".91" fill="none" stroke="#2ce3db" stroke-width=".10"/>
<circle cx="{gx}" cy="{gy}" r=".78" fill="none" stroke="#8de9a8" stroke-width=".10"/>
<path d="M{sx-.6},{sy+.7} L195.4,147.4 H192.6 M{gx+.72},{gy+.26} L206.1,147.4" fill="none" stroke="#f5f5f0" stroke-width=".07"/>
<circle cx="185" cy="138.25" r=".95" fill="none" stroke="#2ce3db" stroke-width=".10"/>
<text x="184" y="136.5" fill="#2ce3db" font-family="sans-serif" font-size=".62">JC1 A11</text>
</svg>
<g fill="#f5f5f0" font-family="sans-serif">
<text x="184" y="131.75" font-size=".92">B1.10 / CEM PERST# probe</text>
<text x="184" y="133.0" font-size=".57">Top copper, mask, silkscreen and plated drill overlay</text>
<text x="184" y="150.5" font-size=".65" fill="#2ce3db">TP5 · PERST# · 2.49 mm tap</text>
<text x="184" y="151.8" font-size=".65" fill="#8de9a8">C22 pin 2 · nearby ground</text>
</g></svg>'''
    from resvg_py import svg_to_bytes
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1350))


def preview_release_gate(gerbers, drills, supply, output):
    bg = '#101923'
    layers = ((gerbers['F_Cu'], '#9f644c'), (gerbers['F_Mask'], '#dfcc84'),
              (gerbers['F_Silkscreen'], '#f5f5f0'), (drills['PTH'], '#702c80'))
    image = ''.join(str(Tag('g', list(layer.svg_objects(fg=color, bg=bg)))) for layer, color in layers)
    points = ' '.join(f'{x},{y}' for x,y in supply['points_mm'])
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="194 67 14.5 18.3">
<rect x="194" y="67" width="14.5" height="18.3" fill="{bg}"/>
<svg x="194" y="69.3" width="14.5" height="12.2" viewBox="194 69.3 14.5 12.2" overflow="hidden">
<g transform="scale(1 -1)">{image}</g>
<polyline points="{points}" fill="none" stroke="#2ce3db" stroke-width=".16"/>
<rect x="200.39" y="75.68" width="1.495" height=".74" rx=".13" fill="none" stroke="#f2a7ff" stroke-width=".095"/>
<rect x="198.115" y="77.58" width="1.495" height=".74" rx=".13" fill="none" stroke="#8de9a8" stroke-width=".095"/>
</svg>
<g fill="#f5f5f0" font-family="sans-serif">
<text x="194.5" y="68.05" font-size=".57">B1.10 / U13 Schmitt-trigger AND</text>
<text x="194.5" y="68.83" font-size=".39">Top copper, mask, silkscreen and plated drill</text>
<text x="194.5" y="82.8" font-size=".43" fill="#2ce3db">U13 pin 5 to C20 pin 1 · 3.08 mm</text>
<text x="194.5" y="83.6" font-size=".43" fill="#f2a7ff">U13 pin 6 · RESET# from U12</text>
<text x="194.5" y="84.4" font-size=".43" fill="#8de9a8">U13 pin 3 · HIGH selects AND</text>
</g></svg>'''
    from resvg_py import svg_to_bytes
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1000))


def preview_supervisor_drive(gerbers, drills, paths, output):
    bg = '#101923'
    layers = ((gerbers['F_Cu'], '#9f644c'), (gerbers['F_Mask'], '#dfcc84'),
              (gerbers['F_Silkscreen'], '#f5f5f0'), (drills['PTH'], '#702c80'))
    image = ''.join(str(Tag('g', list(layer.svg_objects(fg=color, bg=bg)))) for layer, color in layers)
    panels = []
    for i, (ref, title) in enumerate((('U5', 'CEM'), ('U6', 'Mini PCIe'))):
        data = paths[ref]
        x, y = data['DVCC_supply']['points_mm'][0]
        x0, y0 = x - 6.5, y - 2.15
        highlighted = []
        for path, color in (('DVCC_supply', '#2ce3db'), ('pulldown_ground', '#8de9a8')):
            row = data[path]
            points = ' '.join(f'{a},{b}' for a, b in row['points_mm'])
            highlighted.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width=".20"/>')
        gx, gy = data['pulldown_ground']['end_mm']
        highlighted.append(f'<circle cx="{gx}" cy="{gy}" r=".33" fill="none" stroke="#8de9a8" stroke-width=".065"/>')
        panels.append(f'<text x="{28+i*500}" y="80" fill="#f5f5f0" font-size="19">{title} · {ref} / {data["pulldown_ref"]}</text>'
                      f'<svg x="{28+i*500}" y="93" width="440" height="275" viewBox="{x0} {y0} 9.35 5.85">'
                      f'<g transform="scale(1 -1)">{image}</g>{"".join(highlighted)}</svg>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 425" font-family="sans-serif">
<rect width="1000" height="425" fill="{bg}"/>
<text x="28" y="40" font-size="29" fill="#f5f5f0">B1.10 · Power supervisor outputs</text>
{"".join(panels)}
<text x="28" y="398" font-size="17" fill="#2ce3db">DVCC to VCC · 0.50 mm</text>
<text x="498" y="398" font-size="17" fill="#8de9a8">22 kΩ pull-down ground · 1.175 mm</text>
</svg>'''
    from resvg_py import svg_to_bytes
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1350))


def preview_host_supervisor(gerbers, drills, result, output):
    bg = '#101923'
    layers = ((gerbers['B_Cu'], '#9f644c'), (gerbers['B_Mask'], '#dfcc84'),
              (gerbers['B_Silkscreen'], '#f5f5f0'), (drills['PTH'], '#702c80'))
    artwork = ''.join(str(Tag('g', list(layer.svg_objects(fg=color, bg=bg)))) for layer, color in layers)
    overlays = []
    for path, color in ((result['bypass_supply_path'], '#2ce3db'),
                        *((path, '#8de9a8') for path in result['ground_paths'].values())):
        points = ' '.join(f'{-x},{y}' for x, y in path['points_mm'])
        overlays.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width=".20"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 565" font-family="sans-serif">
<rect width="900" height="565" fill="{bg}"/>
<text x="25" y="39" font-size="28" fill="#f5f5f0">B1.10 · Pi 5 V monitor · bottom Gerber</text>
<svg x="24" y="58" width="852" height="449" viewBox="-200 89.5 13 12">
<g transform="scale(-1 -1)">{artwork}</g>{"".join(overlays)}
</svg>
<text x="25" y="540" font-size="18" fill="#2ce3db">U21.2 to C29.1 · {result['bypass_supply_path']['length_mm']:.2f} mm</text>
<text x="600" y="540" font-size="18" fill="#8de9a8">Local ground returns</text></svg>'''
    from resvg_py import svg_to_bytes
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1350))


def preview_local_12v_probes(gerbers, drills, probes, output):
    from resvg_py import svg_to_bytes

    bg = '#101923'
    x0, x1, y0, y1 = 192.2, 206.5, 92.5, 106.5
    # The mask file is negative. Draw its openings as filled gold geometry.
    openings = []
    for item in gerbers['B_Mask'].objects:
        if not isinstance(item, Flash) or not item.polarity_dark:
            continue
        flash = item.converted(MM)
        if x0-2 < flash.x < x1+2 and -y1-2 < flash.y < -y0+2:
            openings.extend(shape.to_svg(fg='#dfcb89', bg=bg, tag=Tag)
                            for shape in flash.to_primitives(unit=MM))
    copper = list(gerbers['B_Cu'].svg_objects(fg='#93634c', bg=bg))
    silk = list(gerbers['B_Silkscreen'].svg_objects(fg='#f5f5f0', bg=bg))
    holes = list(drills['PTH'].svg_objects(fg='#702c80', bg=bg))
    artwork = ''.join(map(str, (*copper, *silk, *openings, *holes)))
    markers, legend = [], []
    for i, (ref, item) in enumerate(probes.items(), 1):
        x, y = item['xy_mm']
        color = '#7de5ef' if item['net'] != 'GND' else '#a4e8b2'
        markers.append(f'<circle cx="{-x}" cy="{y}" r=".20" fill="{bg}" stroke="{color}" stroke-width=".043"/>'
                       f'<text x="{-x}" y="{y+.071}" fill="{color}" font-size=".21" text-anchor="middle">{i}</text>')
        legend.append(f'<text x="585" y="{170+i*61}" font-size="22" fill="{color}">'
                      f'{i}   {ref}  ·  {item["label"]}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 785" font-family="sans-serif">
<rect width="1050" height="785" fill="{bg}"/>
<text x="33" y="55" font-size="33" fill="#f5f5f0">B1.10 · 12 V fault probe points</text>
<text x="33" y="92" font-size="19" fill="#cad6df">Bottom outside view · Copper, mask openings, silk and plated drills</text>
<svg x="30" y="112" width="520" height="628" viewBox="{-x1} {y0} {x1-x0} {y1-y0}">
<g transform="scale(-1 -1)">{artwork}</g>{"".join(markers)}
</svg>
<text x="585" y="165" font-size="24" fill="#f5f5f0">Comparator and reset chain</text>
{"".join(legend)}
<text x="585" y="630" font-size="19" fill="#cad6df">Measure 1 minus 2 for the differential input.</text>
<text x="585" y="665" font-size="19" fill="#cad6df">Take 12 V and A11 at the inserted P2 card.</text>
</svg>'''
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1400))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cam',type=Path,required=True)
    parser.add_argument('--review',type=Path,default=Path('review/b1-12v-monitor'))
    parser.add_argument('--report',type=Path,default=Path('docs/data/b1-12v-monitor-checks.json'))
    parser.add_argument('--raw-ipc',type=Path,help='KiCad 9.0.7 IPC export to correct and verify')
    parser.add_argument('--board',type=Path,default=Path('hardware/b1-12v-monitor/pcie_interface_bench.kicad_pcb'))
    args = parser.parse_args()
    pcb_name = 'pcie_interface_bench.kicad_pcb'
    baseline = pcb.LoadBoard(str(Path('hardware','b1-source-power-good',pcb_name)))
    board_path = args.board.resolve()
    pcb.GetSettingsManager().LoadProject(str(board_path.with_suffix('.kicad_pro')))
    board = pcb.LoadBoard(str(board_path))
    data, gerbers, drills = verify(baseline, board, Path('review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip'),
                                    args.review, args.cam, args.raw_ipc)
    for side in ('F','B'):
        preview(gerbers,drills,side,args.review/f'B1.10-CAM-{side}.png')
    preview_perst(gerbers,drills,data['cem_perst_probe'],args.review/'B1.10-CAM-PERST.png')
    preview_release_gate(gerbers,drills,data['u13_c20_supply_path'],args.review/'B1.10-CAM-U13.png')
    preview_supervisor_drive(gerbers, drills, data['supervisor_push_pull_paths'],
                             args.review/'B1.10-CAM-supervisors.png')
    preview_host_supervisor(gerbers, drills, data['host_supervisor'], args.review/'B1.10-CAM-U21.png')
    preview_local_12v_probes(gerbers, drills, data['cem_local_12V_probes'], args.review/'B1.10-CAM-12V-probes.png')
    render_channels(gerbers,args.review/'B1.10-channel-map.png')
    args.report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
