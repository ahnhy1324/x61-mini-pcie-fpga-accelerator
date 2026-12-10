"""Verify and package B1.5 after exporting KiCad CAD, CAM and assembly files."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from build_b1_review_package import csv_data
from check_b1_cem_monitor import ROOT, voltage_threshold
from check_b1_mini_monitor import BOARD, SENSITIVE
from check_card_core_monitor_connectivity import read_netlist
from package_b1_cem_monitor import HW_SUFFIXES, rows


PREVIOUS = ROOT / 'review/b1-mini-monitor/B1.4-MINI-CEM-ENGINEERING.zip'
REVIEW = ROOT / 'review/b1-aux-monitor'
PROOF = ROOT / 'docs/data/b1-aux-monitor.json'
HARDWARE = 'Hardware/Bench/'
MPNS = {'R33': 'RT0603BRD0747K5L', 'R34': 'RT0603BRD0710KL', 'R35': 'RT0603BRD0710KL'}


def check_nets(work, prior):
    old, old_parts = read_netlist(BytesIO(prior.read('Checks/net.xml')))
    new, parts = read_netlist(work / 'net.xml')
    assert set(parts) == set(old_parts) | MPNS.keys()
    assert all(parts[ref] == old_parts[ref] for ref in old_parts)
    assert all(parts[ref][2] == mpn for ref, mpn in MPNS.items())
    expected = {
        **old,
        'C_3V3': old['C_3V3'] - {('U5', '13'), ('U5', '14')} | {('R35', '1')},
        'C_AUX': old['C_AUX'] | {('R33', '1')},
        'C_SENSE_12V': old['C_SENSE_12V'] | {('U5', '14')},
        'C_SENSE_AUX': {('U5', '13'), ('R33', '2'), ('R34', '1'), ('R35', '2')},
        'GND': old['GND'] | {('R34', '2')},
    }
    assert new == expected
    return len(new)


def check_cam(work, prior):
    import pcbnew as pcb
    from gerbonara import ExcellonFile, GerberFile
    from gerbonara.graphic_objects import Flash, Line
    from shapely import union_all
    from shapely.geometry import LineString, Point, box
    from audit_card_environment import polyset

    baseline = work / 'baseline'
    baseline.mkdir(exist_ok=True)
    (baseline / BOARD).write_bytes(prior.read(HARDWARE + BOARD))
    old = pcb.LoadBoard(str(baseline / BOARD))
    board = pcb.LoadBoard(str(work / HARDWARE / BOARD))
    assert old.GetCopperLayerCount() == board.GetCopperLayerCount() == 4

    def xy(point):
        return tuple(round(pcb.ToMM(v), 6) for v in (point.x, point.y))

    def track_key(track):
        dimensions = ((track.GetWidth(pcb.F_Cu), track.GetDrillValue())
                      if isinstance(track, pcb.PCB_VIA) else (track.GetWidth(),))
        return (track.GetNetname().rsplit('/', 1)[-1], track.GetLayer(),
                xy(track.GetStart()), xy(track.GetEnd()), dimensions)

    before, after = ({track_key(t) for t in b.GetTracks()} for b in (old, board))
    protected = {t for t in before if t[0] in SENSITIVE}
    assert SENSITIVE == {t[0] for t in protected}
    assert protected == {t for t in after if t[0] in SENSITIVE}
    segments = [t for t in after - before if len(t[-1]) == 1]
    assert {t[-1][0] for t in segments} == {180000}
    changed_area = box(199.1, 121.1, 209.6, 160.3)
    local = changed_area.union(box(197.5, 154.4, 209.6, 160.3))
    for _, layer, (x1, y1), (x2, y2), _ in segments:
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        assert layer in (pcb.F_Cu, pcb.B_Cu) and min(dx, dy, abs(dx - dy)) < 1e-6
        assert local.covers(LineString(((x1, y1), (x2, y2))))

    corridor = union_all([(Point(*a) if a == z else LineString((a, z))).buffer(.5)
                          for _, _, a, z, _ in protected])
    planes = {}
    for layer in (pcb.In1_Cu, pcb.In2_Cu):
        base, latest = [
            union_all([polyset(zone.GetFilledPolysList(layer)) for zone in item.Zones()
                       if zone.IsOnLayer(layer) and zone.GetNetname() == 'GND'])
            for item in (old, board)
        ]
        assert base.geom_type == latest.geom_type == 'Polygon'
        delta = base.symmetric_difference(latest)
        in_corridor = delta.intersection(corridor).area
        assert in_corridor < 1e-5, (layer, in_corridor)
        assert delta.difference(local).area < 1e-5
        planes[board.GetLayerName(layer)] = {
            'changed_mm2': round(delta.area, 6),
            'changed_in_0p5mm_signal_corridors_mm2': round(in_corridor, 9),
        }

    cam = work / 'CAM'
    parsed = {f.stem.rsplit('-', 1)[-1]: GerberFile.open(f) for f in cam.glob('*.gbr')}
    previous = {
        name.rsplit('-', 1)[-1].split('.')[0]: GerberFile.from_string(prior.read(name).decode('ascii'))
        for name in prior.namelist() if name.startswith('CAM/') and name.endswith('.gbr')
    }
    assert parsed.keys() == previous.keys() and len(parsed) == 11
    for layer in ('Edge_Cuts', 'B_Mask', 'B_Paste', 'B_Silkscreen'):
        assert Counter(map(str, parsed[layer].svg_objects())) == Counter(map(str, previous[layer].svg_objects()))

    def traces(file):
        return Counter((o.attrs['.N'][0].rsplit('/', 1)[-1],
                        tuple(sorted(((o.x1, o.y1), (o.x2, o.y2)))), o.aperture.diameter)
                       for o in file.objects if isinstance(o, Line)
                       and o.attrs.get('.N', ('',))[0].rsplit('/', 1)[-1] in SENSITIVE)

    assert all(traces(parsed[layer]) == traces(previous[layer]) and traces(parsed[layer])
               for layer in ('F_Cu', 'B_Cu'))

    def centers(ref):
        return {(x, -y) for x, y in [xy(pad.GetPosition()) for pad in
                                    board.FindFootprintByReference(ref).Pads() if pad.GetNumber()]}

    def flashes(file, ref=None):
        return Counter((round(o.x, 5), round(o.y, 5)) for o in file.objects
                       if isinstance(o, Flash) and (ref is None or o.attrs.get('.P', ('',))[0] == ref))

    for ref, count in [('U5', 17), *((r, 2) for r in MPNS)]:
        assert len(centers(ref)) == count and centers(ref) == flashes(parsed['F_Cu'], ref).keys()
    assert all(centers(ref) <= flashes(parsed['F_Mask']).keys() for ref in ('U5', *MPNS))
    for layer, delta in {'F_Mask': centers('R33') | centers('R34') | centers('R35'),
                         'F_Paste': centers('R34') | centers('R35')}.items():
        new, base = flashes(parsed[layer]), flashes(previous[layer])
        # Untented new vias can add mask openings. For paste only pads are valid.
        assert delta <= (new - base).keys() and not base - new
        if layer == 'F_Paste':
            assert new - base == Counter(delta) and not centers('R33') & new.keys()

    def drill(file):
        return Counter((round(o.x, 5), round(o.y, 5), round(o.aperture.diameter, 5)) for o in file.objects)

    def vias(keys):
        return Counter((round(x, 5), round(-y, 5), round(dimensions[1] / 1e6, 5))
                       for _, _, (x, y), _, dimensions in keys if len(dimensions) == 2)

    holes = {}
    for suffix in ('PTH', 'NPTH'):
        name = 'pcie_interface_bench-' + suffix + '.drl'
        base = drill(ExcellonFile.from_string(prior.read('CAM/' + name).decode('ascii')))
        new = drill(ExcellonFile.open(cam / name))
        assert new - base == (vias(after - before) if suffix == 'PTH' else Counter())
        assert base - new == (vias(before - after) if suffix == 'PTH' else Counter())
        holes[suffix] = {'total': new.total(), 'added': (new - base).total(), 'removed': (base - new).total()}
    ipc = (cam / 'B1.5.ipc').read_bytes().splitlines()
    via_records = [row for row in ipc if row[:3] in (b'307', b'317') and row[20:32] == b'VIA        M']
    assert len(via_records) == vias(after).total()
    assert all(row[-2:] in (b'S0', b'S1', b'S2', b'S3') for row in via_records)

    step = (work / 'B1.5-assembly.step').read_bytes()
    option_step = (work / 'B1.5-option.step').read_bytes()
    assert all(b"'" + ref + b"'" in step for ref in (b'JM1', b'JC1', b'U5', b'U6', b'R34', b'R35'))
    assert b"'R32'" not in step and b"'R33'" not in step
    assert b"'R33'" in option_step and b"'R34'" in option_step and b"'R35'" not in option_step
    return {'copper_layers': 4, 'new_track_segments': len(segments), 'new_track_width_mm': .18,
            'unchanged_high_speed_conductors': len(SENSITIVE), 'ground_planes': planes,
            'gerber_files_read': len(parsed), 'U5_matching_front_copper_pads': 17,
            'R33_manual_land_without_paste': True, 'drill_objects': holes,
            'ipc_via_records': len(via_records), 'STEP_excluded_DNP': ['R32', 'R33']}


def assembly(work, prior):
    previous = rows(prior.read('Assembly/B1.4-BOM.csv'), 'Reference')
    tht = rows(prior.read('Assembly/B1.4-CPL-TH-REFERENCE.csv'), 'Ref')
    positions = rows((work / 'CPL-native.csv').read_bytes(), 'Ref')
    bom = rows((work / 'BOM-native.csv').read_bytes(), 'Reference')
    assert len(positions) == 60 and positions.keys() == previous.keys() | {'R34', 'R35'}
    assert all(positions[ref] == row for ref, row in
               (rows(prior.read('Assembly/B1.4-CPL-SMT.csv'), 'Ref') | tht).items())
    for ref in positions:
        part = bom[ref]
        loc = positions[ref]
        assert part['Value'] == loc['Val'] and part['Qty'] == '1' and not part['DNP']
        assert part['Footprint'].endswith(':' + loc['Package'])
        if ref in MPNS:
            assert part['MPN'] == MPNS[ref]
            part.update({'Quote MPN': part['MPN'], 'Quote MPN Source': part['Datasheet'], 'Placement': 'SMT'})
        else:
            assert all(part[field] == previous[ref][field] for field in part)
            part.update(previous[ref])
    assert bom['R33']['DNP'] and bom['R33']['MPN'] == MPNS['R33']
    hand = {**bom['R33'], 'Action': 'Remove R35, then fit R33 for a DUT requiring 3.3 Vaux'}
    return {
        'Assembly/B1.5-BOM.csv': csv_data([bom[ref] for ref in positions]),
        'Assembly/B1.5-CPL-SMT.csv': csv_data([row for ref, row in positions.items() if ref not in tht]),
        'Assembly/B1.5-CPL-TH-REFERENCE.csv': csv_data(list(tht.values())),
        'Assembly/B1.5-R33-HAND-OPTION.csv': csv_data([hand]),
        'Assembly/B1.5-R32-HAND-OPTION.csv': prior.read('Assembly/B1.4-R32-HAND-OPTION.csv'),
    }


def package(work):
    erc, drc = (json.loads((work / name).read_bytes()) for name in ('erc.json', 'drc.json'))
    assert len(erc['sheets']) == 7 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert not any(drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    trip = voltage_threshold(47500, 10000)
    bypass = voltage_threshold(10000, 10000)
    assert 2.5 < min(trip) < max(trip) < 3.0
    with ZipFile(PREVIOUS) as prior:
        proof = {'revision': 'B1.5', 'schematic_sheets': 7, 'nets': check_nets(work, prior),
                 'ERC': 0, 'DRC': 0, 'unconnected': 0, 'schematic_parity': 0,
                 'AUX_trip_corner_V': trip, 'default_V4_bypass_corner_V': bypass,
                 'CEM_reset_release_ms': [160, 240], 'supervisor_fall_delay_at_10_percent_us_max': 40,
                 'CEM_TFAIL_compliance': 'requires a faster reset assertion path and hardware measurements',
                 'evidence': check_cam(work, prior)}
        files = assembly(work, prior)
        files.update({name: prior.read(name) for name in prior.namelist()
                      if name.startswith(('Stackup/', 'review/3d/vendor/'))})
    PROOF.write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
    for path in (work / HARDWARE).rglob('*'):
        if path.suffix in HW_SUFFIXES or path.name in ('fp-lib-table', 'sym-lib-table'):
            data = path.read_bytes()
            checked_in = ROOT / 'hardware/b1-aux-monitor' / path.relative_to(work / HARDWARE)
            assert checked_in.read_bytes() == data, checked_in
            files[path.relative_to(work).as_posix()] = data
    for path in (work / 'CAM').iterdir():
        files[path.relative_to(work).as_posix()] = path.read_bytes()
    for name in ('net.xml', 'drc.json', 'erc.json'):
        files['Checks/' + name] = (work / name).read_bytes()
    files['Checks/B1.5-verification.json'] = PROOF.read_bytes()
    files['Checks/B1.5-mechanical.json'] = (ROOT / 'docs/data/b1-aux-mechanical.json').read_bytes()
    for name in ('B1.5-assembly.step', 'B1.5-option.step', 'B1.5-schematic.pdf',
                 'B1.5-top.png', 'B1.5-bottom.png'):
        files['Review/' + name] = (work / name).read_bytes()
    files['Review/B1.5-CEM-GERBER.png'] = (REVIEW / 'B1.5-CEM-GERBER.png').read_bytes()
    files['START-HERE.md'] = (ROOT / 'docs/manufacturing/b1-aux-monitor.md').read_bytes()
    output = REVIEW / 'B1.5-AUX-ENGINEERING.zip'
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    with ZipFile(output) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == files.keys()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    package(parser.parse_args().work)
