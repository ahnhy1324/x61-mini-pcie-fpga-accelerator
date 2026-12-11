"""Independently compare the B1.10 CAM and assembly data with KiCad and B1.9."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys
import warnings
from zipfile import ZipFile
from io import BytesIO, StringIO

for folder in ('routing-deps', 'fabrication-deps'):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build' / folder))

from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM, Tag
import pcbnew as pcb
from shapely import union_all
from shapely.geometry import LineString, Point

from audit_card_environment import Measurements, polyset
from audit_pcb_track_angles import off_angle_tracks, sharp_track_joins
from build_b1_12v_monitor_pcb import XY_PLACEMENT, pad
from build_b1_12v_monitor_schematic import AND_FP, C27_FP, C27_MPN, U13_MPN, U13_VALUE
from check_card_core_monitor_connectivity import read_netlist
from package_b1_rail_reset import sensitive, tracks, xy


def verify(baseline, board, baseline_zip, review, cam):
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
        change = planes[0].symmetric_difference(planes[1]).intersection(corridor).area
        assert change < .000001, (layer, change)
        plane_area[board.GetLayerName(layer)] = round(change, 8)

    with ZipFile(baseline_zip) as archive:
        old, old_parts = read_netlist(BytesIO(archive.read('Verification/Netlist.xml')))
        purchase_rows = csv.DictReader(StringIO(archive.read('Assembly/B1.9-BOM-FITTED.csv').decode('utf-8-sig')))
        old_purchase = {row['Reference']: row['MPN'] for row in purchase_rows}
        baseline_outline = GerberFile.from_string(
            archive.read('CAM/pcie_interface_bench-Edge_Cuts.gbr').decode('ascii'))
    nets, parts = read_netlist(review / 'net.xml')
    expected = {
        'C_FAST_SENSE_12V': {('U7','6'), ('R44','1'), ('U18','3')},
        'C_FAST_OK_12V': {('U19','4'), ('U11','3')},
        'C_12V_REF_CHECK': {('R63','2'), ('R64','1'), ('U18','6')},
        'C_12V_REF_RAW': {('U20','6'), ('R61','1'), ('C26','1')},
        'C_12V_REF': {('R61','2'), ('R62','1'), ('U18','2'), ('U18','5')},
        'C_12V_CMP_OK': {('U18','1'), ('U19','1')},
        'C_12V_REF_PRESENT': {('U18','7'), ('U19','2')},
        'Net-(R40-Pad2)': {('R40','2'), ('R60','1')},
        'GND': (old['GND'] - {('R40','2')}) | {
            ('U8','4'), ('U8','5'), ('R60','2'), ('U18','4'), ('U19','3'), ('U20','4'),
            ('C25','2'), ('C26','2'), ('C27','2'), ('C28','2'), ('R62','2'), ('R64','2')},
        'PI5V_C': old['PI5V_C'] | {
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
               for ref, (value, footprint, mpn) in old_parts.items() if ref not in ('R39','R40','U13'))
    assert parts['U13'] == (U13_VALUE, AND_FP, U13_MPN)
    assert set(parts) - set(old_parts) == set(XY_PLACEMENT) - {'R44'}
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

    erc = json.loads((review / 'ERC.json').read_text(encoding='utf-8'))
    drc = json.loads((review / 'DRC.json').read_text(encoding='utf-8'))
    assert all(not sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations','unconnected_items','schematic_parity'))

    gerbers = {f.stem.rsplit('-',1)[-1]: GerberFile.open(f) for f in cam.glob('*.gbr')}
    assert len(gerbers) == 11
    assert Counter(map(str,baseline_outline.svg_objects())) == Counter(map(str,gerbers['Edge_Cuts'].svg_objects()))
    pads_reviewed = Counter()
    for ref in XY_PLACEMENT.keys() | {'R39','R40'}:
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
        'u18_bypass': {'side':'B.Cu', 'ground_plane':'In2.Cu', 'mpn':C27_MPN,
                       'supply_path':supply, 'ground_paths_to_connected_plane_vias':grounds},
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cam',type=Path,required=True)
    parser.add_argument('--review',type=Path,default=Path('review/b1-12v-monitor'))
    parser.add_argument('--report',type=Path,default=Path('docs/data/b1-12v-monitor-checks.json'))
    args = parser.parse_args()
    pcb_name = 'pcie_interface_bench.kicad_pcb'
    boards = [pcb.LoadBoard(str(Path('hardware',path,pcb_name)))
              for path in ('b1-source-power-good','b1-12v-monitor')]
    data, gerbers, drills = verify(*boards, Path('review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip'),
                                    args.review, args.cam)
    for side in ('F','B'):
        preview(gerbers,drills,side,args.review/f'B1.10-CAM-{side}.png')
    args.report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
