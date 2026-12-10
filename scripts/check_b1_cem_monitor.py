"""Verify the B1.3 CEM trial against the B1.2 schematic, PCB and manufacturing files."""

import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from check_card_core_monitor_connectivity import read_netlist


ROOT = Path(__file__).resolve().parents[1]
BASE_BOARD = ROOT / 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb'
BASE_ARCHIVE = ROOT / 'review/b1-cam-assembly-rfq.zip'
OUTPUT = ROOT / 'docs/data/b1-cem-monitor.json'
MPNS = {
    'U4': 'SN74LVC1G11DBVR', 'U5': 'LTC2962HUD#PBF', 'C10': '885012206095',
    'R22': 'RC0603FR-0747KL', 'R23': 'RT0603BRD075K23L', 'R24': 'RT0603BRD071KL',
    'R25': 'RT0603BRD0721K5L', 'R26': 'RT0603BRD071KL',
}


def voltage_threshold(upper, lower):
    # Initial 0.1%, 65 K at 25 ppm/K, and 0.05% + 0.05 ohm assembly allowance.
    corner = .001 + 65 * 25e-6 + .0005
    values = []
    for sign in (-1, 1):
        top = upper * (1 + sign * corner) + sign * .05
        bottom = lower * (1 - sign * corner) - sign * .05
        values.append(round((.5 + sign * .0025) * (1 + top / bottom)
                            + sign * 15e-9 * top, 6))
    return values


def check_nets(work, archive):
    old, old_parts = read_netlist(BytesIO(archive.read('Checks/net.xml')))
    new, parts = read_netlist(work / 'net.xml')
    assert {k for k in old_parts if old_parts[k] != parts[k]} == {'U4'}
    assert set(parts) - set(old_parts) == MPNS.keys() - {'U4'}
    assert all(parts[ref][2] == mpn for ref, mpn in MPNS.items())
    assert {k for k in old if old[k] != new[k]} == {'C_3V3', 'C_12V', 'GND'}
    assert new['C_3V3'] == old['C_3V3'] | {
        ('C10', '1'), ('R22', '1'), ('R23', '1'),
        *(('U5', p) for p in ('1', '2', '4', '7', '13', '14')),
    }
    assert new['C_12V'] == old['C_12V'] | {('R25', '1')}
    assert new['GND'] == (old['GND'] - {('U4', '3')}) | {
        ('C10', '2'), ('R24', '2'), ('R26', '2'), ('U5', '3'), ('U5', '6'), ('U5', '17')}
    added = {
        'C_RAILS_OK': {('U5', '5'), ('U4', '3'), ('R22', '2')},
        'C_SENSE_3V3': {('R23', '2'), ('R24', '1'), ('U5', '16')},
        'C_SENSE_12V': {('R25', '2'), ('R26', '1'), ('U5', '15')},
        '/CEM main power supervision/C_MON_REF': {('U5', str(i)) for i in range(8, 13)},
    }
    assert {k: v for k, v in new.items() if k not in old} == added
    return len(new)


def check_board_and_cam(work, archive):
    import pcbnew as pcb
    from gerbonara import ExcellonFile, GerberFile
    from gerbonara.graphic_objects import Flash, Line
    from shapely import union_all
    from shapely.geometry import LineString, Point, box
    from audit_card_environment import polyset

    old = pcb.LoadBoard(str(BASE_BOARD))
    board = pcb.LoadBoard(str(work / 'Hardware/Bench' / BASE_BOARD.name))
    xy = lambda point: tuple(round(pcb.ToMM(v), 6) for v in (point.x, point.y))
    short_name = lambda track: track.GetNetname().rsplit('/', 1)[-1]
    pairs = {
        prefix + '_' + signal + '_' + polarity
        for prefix in ('C', 'M') for signal in ('CLK', 'HOST_TX', 'HOST_RX')
        for polarity in ('P', 'N')
    } | {'M_USB_N', 'M_USB_P'}

    def track_key(track):
        return (short_name(track), track.GetLayer(), xy(track.GetStart()), xy(track.GetEnd()),
                (track.GetWidth(pcb.F_Cu), track.GetDrillValue())
                if isinstance(track, pcb.PCB_VIA) else (track.GetWidth(),))

    before = {track_key(track) for track in old.GetTracks()}
    after = {track_key(track) for track in board.GetTracks()}
    assert {t for t in before if t[0] in pairs} == {t for t in after if t[0] in pairs}
    added = after - before
    for name, layer, (x1, y1), (x2, y2), dimensions in added:
        if len(dimensions) == 2:
            continue
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        assert min(dx, dy, abs(dx - dy)) < 1e-6, (name, layer, x1, y1, x2, y2)
    assert board.GetCopperLayerCount() == 4

    sensitive = union_all([
        (Point(*start) if start == end else LineString((start, end))).buffer(.5)
        for name, _, start, end, _ in before if name in pairs])
    change_box = box(190.5, 142.5, 209, 165)
    plane_results = []
    for layer in (pcb.In1_Cu, pcb.In2_Cu):
        base, trial = [
            union_all([polyset(zone.GetFilledPolysList(layer)) for zone in item.Zones()
                       if zone.IsOnLayer(layer) and zone.GetNetname() == 'GND'])
            for item in (old, board)]
        assert trial.geom_type == 'Polygon'
        delta = base.symmetric_difference(trial)
        assert delta.difference(change_box).area < 1e-5
        assert delta.intersection(sensitive).area < 1e-5
        plane_results.append({'layer': board.GetLayerName(layer), 'change_area_mm2': round(delta.area, 6),
                              'difference_in_0p5mm_pair_corridors_mm2': round(delta.intersection(sensitive).area, 9)})

    cam = work / 'CAM'
    paths = list(cam.glob('*.gbr'))
    assert len(paths) == 11
    parsed = {path.stem.rsplit('-', 1)[-1]: GerberFile.open(path) for path in paths}
    base_cam = {
        name.rsplit('-', 1)[-1].split('.')[0]: GerberFile.from_string(archive.read(name).decode('ascii'))
        for name in archive.namelist() if name.startswith('CAM-REVIEW-ONLY/') and name.endswith('.gbr')}
    geom = lambda gerber: Counter(map(str, gerber.svg_objects(fg='#fff', bg='#000')))
    for name in ('Edge_Cuts', 'B_Mask', 'B_Paste', 'B_Silkscreen'):
        assert geom(parsed[name]) == geom(base_cam[name]), name

    def traces(gerber):
        return Counter((o.attrs['.N'][0].rsplit('/', 1)[-1],
                        sorted(((o.x1, o.y1), (o.x2, o.y2)))[0],
                        sorted(((o.x1, o.y1), (o.x2, o.y2)))[1],
                        o.aperture.diameter)
                       for o in gerber.objects if isinstance(o, Line) and
                       o.attrs.get('.N', ('',))[0].rsplit('/', 1)[-1] in pairs)

    assert all(traces(parsed[name]) == traces(base_cam[name]) and traces(parsed[name])
               for name in ('F_Cu', 'B_Cu'))
    u5 = board.FindFootprintByReference('U5')
    pads = {(xy(p.GetPosition())[0], -xy(p.GetPosition())[1]) for p in u5.Pads() if p.GetNumber()}
    located = {
        (round(o.x, 5), round(o.y, 5))
        for o in parsed['F_Cu'].objects if isinstance(o, Flash) and o.attrs.get('.P', ('',))[0] == 'U5'
    }
    assert len(pads) == 17 and pads == located
    mask_and_paste = {}
    for layer, increment in (('F_Mask', 29), ('F_Paste', 32)):
        # Normalize nominal geometry, since equivalent Gerber macro apertures
        # can be assigned new numbers when the parts are added.
        def local(gerber):
            return [(round(o.x, 5), round(o.y, 5)) for o in gerber.objects
                    if isinstance(o, Flash) and 190 < o.x < 209 and -165 < o.y < -149]
        latest, prior = Counter(local(parsed[layer])), Counter(local(base_cam[layer]))
        assert not prior - latest
        assert (latest - prior).total() == increment, (layer, latest.total(), prior.total())
        if layer == 'F_Mask':
            assert pads <= set(latest)
        else:
            assert pads - {(198., -159.)} <= set(latest)
            assert all((round(198+x,3), round(-159+y,3)) in latest
                       for x in (-.36,.36) for y in (-.36,.36))
        mask_and_paste[layer] = increment

    def drill_records(path, source):
        openings = ExcellonFile.open(path) if path else ExcellonFile.from_string(source.decode('ascii'))
        return Counter((round(o.x, 5), round(o.y, 5), round(o.aperture.diameter, 5)) for o in openings.objects)

    holes = {}
    for label in ('PTH', 'NPTH'):
        new_path = cam / (BASE_BOARD.stem + '-' + label + '.drl')
        ref = archive.read('CAM-REVIEW-ONLY/REVIEW_ONLY_' + new_path.name)
        current, previous = drill_records(new_path, None), drill_records(None, ref)
        assert not previous - current
        holes[label] = {'total': current.total(), 'added': (current - previous).total()}
    assert holes == {'PTH': {'total': 328, 'added': 18}, 'NPTH': {'total': 10, 'added': 0}}
    new_refs = set(MPNS) - {'U4'}
    mount = board.FindFootprintByReference('H6')
    hardware = Point(*xy(mount.GetPosition())).buffer(3.)
    def footprint_bounds(footprint):
        bounds = footprint.GetBoundingBox(False, False)
        return box(*xy(bounds.GetOrigin()), *xy(bounds.GetEnd()))
    nearest = min((hardware.distance(footprint_bounds(board.FindFootprintByReference(ref))), ref)
                  for ref in new_refs)
    assert nearest[0] > 1.
    ipc = (cam / 'B1.3.ipc').read_bytes().splitlines()
    records = [line for line in ipc if line.startswith((b'317', b'327', b'367'))]
    via_records = [row for row in records if row[20:32] == b'VIA        M']
    assert len(via_records) == 153 and all(row[-2:] in (b'S0', b'S1', b'S2', b'S3') for row in via_records)
    return {'copper_layers': board.GetCopperLayerCount(), 'GERBER_files_read': len(parsed),
            'U5_matching_F_Cu_centers': len(located), 'additional_front_mask_and_paste_flashes': mask_and_paste,
            'drill_objects': holes, 'high_speed_conductors_compared_in_CAD_and_CAM': len(pairs),
            'ground_references': plane_results, 'added_45_degree_or_axis_trace_segments': sum(len(k[-1]) == 1 for k in added),
            'H6_6mm_fastener_nominal_gap_mm': round(nearest[0], 4), 'H6_nearest_new_part': nearest[1],
            'IPC_D356_records': len(records), 'IPC_D356_via_records': len(via_records)}


def run(work):
    erc, drc = (json.loads((work / k).read_bytes()) for k in ('erc.json', 'drc.json'))
    assert len(erc['sheets']) == 6 and not any(row['violations'] for row in erc['sheets'])
    assert not any(drc[k] for k in ('violations', 'unconnected_items', 'schematic_parity'))
    v33, v12 = voltage_threshold(5230, 1000), voltage_threshold(21500, 1000)
    assert 3.003 < min(v33) <= max(v33) < 3.20 and 11.04 < min(v12) <= max(v12) < 11.50
    with ZipFile(BASE_ARCHIVE) as archive:
        nets = check_nets(work, archive)
        proof = check_board_and_cam(work, archive)
    return {
        'revision': 'B1.3 CEM hardware engineering trial', 'schematic_sheets': 6, 'nets': nets,
        'ERC': 0, 'DRC': 0, 'unconnected': 0, 'schematic_parity': 0,
        'CEM_falling_and_rising_threshold_corner_V': {'3.3V': v33, '12V': v12},
        'U5_R_T_strapped_to_VCC_reset_timeout_ms': [160, 200, 240],
        'at_10_percent_overdrive_fall_delay_us_max': 40,
        'evidence': proof,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.write_text(json.dumps(run(args.work), indent=2) + '\n', encoding='utf-8', newline='\n')
