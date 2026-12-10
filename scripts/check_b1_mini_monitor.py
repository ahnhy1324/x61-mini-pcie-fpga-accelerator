
"""Check B1.4 Mini rail supervision against the archived B1.3 carrier."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from check_b1_cem_monitor import ROOT, voltage_threshold
from check_card_core_monitor_connectivity import read_netlist

PREVIOUS = ROOT / 'review/b1-cem-monitor/B1.3-CEM-ENGINEERING.zip'
REVIEW = ROOT / 'review/b1-mini-monitor'
OUTPUT = ROOT / 'docs/data/b1-mini-monitor.json'
BOARD = 'pcie_interface_bench.kicad_pcb'
MPNS = {
    'U3': 'SN74LVC1G11DBVR', 'U6': 'LTC2962HUD#PBF', 'C11': '885012206095',
    'C12': 'C0603C152J5GACTU', 'R27': 'RC0603FR-0747KL', 'R28': 'RT0603BRD075K23L',
    'R29': 'RT0603BRD071KL', 'R30': 'RT0603BRD0719K1L', 'R31': 'RT0603BRD0710KL',
    'R32': 'RT0603BRD0710KL',
}
SENSITIVE = {f'{socket}_{signal}_{end}' for socket in ('C', 'M')
             for signal in ('CLK', 'HOST_TX', 'HOST_RX') for end in ('P', 'N')}
SENSITIVE.update(('M_USB_P', 'M_USB_N'))


def net_changes(work, prev):
    old, old_parts = read_netlist(BytesIO(prev.read('Checks/net.xml')))
    new, parts = read_netlist(work / 'net.xml')
    assert set(old_parts) <= set(parts)
    assert {ref for ref in old_parts if old_parts[ref] != parts[ref]} == {'U3'}
    assert set(parts) - set(old_parts) == MPNS.keys() - {'U3'}
    assert all(parts[ref][2] == mpn for ref, mpn in MPNS.items())
    old_changes = {
        'GND': old['GND'] - {('U3', '3')} | {('U6','3'), ('U6','6'), ('U6','17'),
                                              ('R29','2'), ('R31','2'), ('C11','2'), ('C12','2')},
        'M_1V5': old['M_1V5'] | {('R30','1')},
        'M_3V3': old['M_3V3'] | {('R27','1'), ('R28','1'), ('R32','1'), ('C11','1'),
                                 *(('U6', str(n)) for n in (1,2,4,13,14))},
    }
    assert {net: new.get(net) for net in old if old[net] != new.get(net)} == old_changes
    assert {net: new[net] for net in new.keys() - old.keys()} == {
        'M_RAILS_OK': {('U3','3'), ('U6','5'), ('R27','2')},
        'M_SENSE_3V3': {('U6','16'), ('R28','2'), ('R29','1')},
        'M_SENSE_1V5': {('U6','15'), ('R30','2'), ('R31','1'), ('R32','2')},
        'M_RST_DELAY': {('U6','7'), ('C12','1')},
        '/Mini PCIe power supervision/M_MON_REF': {('U6', str(n)) for n in range(8,13)},
    }
    return len(new)


def check_geometry(work, prev):
    import pcbnew as pcb
    from gerbonara import ExcellonFile, GerberFile
    from gerbonara.graphic_objects import Flash, Line
    from shapely import union_all
    from shapely.geometry import LineString, Point, box
    from audit_card_environment import polyset

    old = pcb.LoadBoard(str(work / 'baseline' / BOARD))
    new = pcb.LoadBoard(str(work / 'Hardware/Bench' / BOARD))
    assert new.GetCopperLayerCount() == old.GetCopperLayerCount() == 4

    def xy(point):
        return tuple(round(pcb.ToMM(v), 6) for v in (point.x, point.y))

    def track_key(t):
        return (t.GetNetname().rsplit('/', 1)[-1], t.GetLayer(), xy(t.GetStart()), xy(t.GetEnd()),
                (t.GetWidth(pcb.F_Cu), t.GetDrillValue())
                if isinstance(t, pcb.PCB_VIA) else (t.GetWidth(),))

    before, after = ({track_key(t) for t in b.GetTracks()} for b in (old, new))
    protected = {t for t in before if t[0] in SENSITIVE}
    assert protected == {t for t in after if t[0] in SENSITIVE}
    assert {t[0] for t in protected} == SENSITIVE
    added = [t for t in after - before if len(t[-1]) == 1]
    assert {t[-1][0] for t in added} == {150000, 180000}
    for _, _, (x1,y1), (x2,y2), _ in added:
        dx, dy = abs(x2-x1), abs(y2-y1)
        assert min(dx, dy, abs(dx-dy)) < 1e-6

    # Verify that new antipads leave the ground under each high-speed corridor intact.
    corridor = union_all([(Point(*a) if a == z else LineString((a,z))).buffer(.5)
                          for _, _, a, z, _ in protected])
    planes = []
    for layer in (pcb.In1_Cu, pcb.In2_Cu):
        base, trial = [union_all([polyset(z.GetFilledPolysList(layer)) for z in b.Zones()
                                 if z.IsOnLayer(layer) and z.GetNetname() == 'GND']) for b in (old,new)]
        assert base.geom_type == trial.geom_type == 'Polygon'
        delta = base.symmetric_difference(trial)
        in_corridor = delta.intersection(corridor).area
        assert delta.difference(box(86, 121, 114, 162)).area < 1e-5
        assert in_corridor < 1e-5, (layer, in_corridor)
        planes.append({'layer': new.GetLayerName(layer), 'changed_mm2': round(delta.area,6),
                       'changed_in_0p5mm_signal_corridors_mm2': round(in_corridor,9)})

    cam = work / 'CAM'
    parsed = {p.stem.rsplit('-',1)[-1]: GerberFile.open(p) for p in cam.glob('*.gbr')}
    base_cam = {m.rsplit('-',1)[-1].split('.')[0]: GerberFile.from_string(prev.read(m).decode('ascii'))
                for m in prev.namelist() if m.startswith('CAM/') and m.endswith('.gbr')}
    assert parsed.keys() == base_cam.keys() and len(parsed) == 11

    def shape(gerber):
        return Counter(map(str, gerber.svg_objects(fg='#fff',bg='#000')))

    for layer in ('Edge_Cuts', 'B_Mask', 'B_Paste', 'B_Silkscreen'):
        assert shape(parsed[layer]) == shape(base_cam[layer]), layer

    def traces(gerber):
        return Counter((o.attrs['.N'][0].rsplit('/',1)[-1], tuple(sorted(((o.x1,o.y1),(o.x2,o.y2)))),
                        o.aperture.diameter) for o in gerber.objects if isinstance(o,Line)
                       and o.attrs.get('.N', ('',))[0].rsplit('/',1)[-1] in SENSITIVE)

    assert all(traces(parsed[l]) == traces(base_cam[l]) and traces(parsed[l])
               for l in ('F_Cu', 'B_Cu'))

    def footprint_centers(ref):
        return {(x,-y) for x,y in map(lambda pad: xy(pad.GetPosition()),
                                     (p for p in new.FindFootprintByReference(ref).Pads() if p.GetNumber()))}

    def flash_centers(gerber):
        return Counter((round(o.x,5),round(o.y,5)) for o in gerber.objects if isinstance(o,Flash))

    u6, option = footprint_centers('U6'), footprint_centers('R32')
    assert len(u6) == 17
    assert u6 == {(round(o.x,5),round(o.y,5)) for o in parsed['F_Cu'].objects
                  if isinstance(o,Flash) and o.attrs.get('.P', ('',))[0] == 'U6'}
    assert u6 | option <= flash_centers(parsed['F_Mask']).keys()
    paste = flash_centers(parsed['F_Paste'])
    assert not option & paste.keys()
    assert u6 - {(107.,-155.5)} <= paste.keys()
    assert all((round(107+x,3),round(-155.5+y,3)) in paste
               for x in (-.36,.36) for y in (-.36,.36))
    flashes = {l: (flash_centers(parsed[l]) - flash_centers(base_cam[l])).total()
               for l in ('F_Mask','F_Paste')}

    def drill_key(data):
        return Counter((round(o.x,5),round(o.y,5),round(o.aperture.diameter,5))
                       for o in data.objects)

    holes = {}
    for layer in ('PTH','NPTH'):
        label = f'pcie_interface_bench-{layer}.drl'
        base = drill_key(ExcellonFile.from_string(prev.read('CAM/'+label).decode('ascii')))
        latest = drill_key(ExcellonFile.open(cam / label))
        assert not base - latest
        holes[layer] = {'total':latest.total(), 'added':(latest-base).total()}
        if layer == 'PTH':
            new_vias = Counter((round(x, 5), round(-y, 5), round(dimensions[1] / 1e6, 5))
                               for _, _, (x, y), _, dimensions in after - before if len(dimensions) == 2)
            assert latest - base == new_vias
    assert holes['NPTH'] == {'total':10, 'added':0}
    assert holes['PTH']['added'] == 20

    ipc = (cam/'B1.4.ipc').read_bytes().splitlines()
    records = [row for row in ipc if row.startswith((b'317',b'327',b'367'))]
    vias = [row for row in records if row[20:32] == b'VIA        M']
    assert len(vias) == sum(isinstance(t,pcb.PCB_VIA) for t in new.GetTracks())
    assert all(row[-2:] in (b'S0', b'S1', b'S2', b'S3') for row in vias)
    step = (work/'B1.4-assembly.step').read_bytes()
    assert all((b"'"+ref+b"'") in step for ref in (b'JM1',b'JC1',b'U6',b'C12'))
    assert b"'R32'" not in step

    return {'copper_layers':4, 'new_track_segments':len(added), 'new_track_widths_mm':[.15,.18],
            'high_speed_conductors_compared_in_CAD_and_Gerber':len(SENSITIVE),
            'ground_planes':planes, 'gerber_files_read':len(parsed), 'U6_matching_F_Cu_centers':len(u6),
            'additional_front_mask_and_paste_flashes':flashes, 'R32_manual_land_without_paste':True,
            'drill_objects':holes, 'ipc_records':len(records), 'ipc_via_records':len(vias),
            'STEP_population_checked':['JM1','JC1','U6','C12'],
            'STEP_DNP_excluded':['R32']}


def main(work):
    erc, drc = (json.loads((work / name).read_bytes()) for name in ('erc.json','drc.json'))
    assert len(erc['sheets']) == 7 and not any(s['violations'] for s in erc['sheets'])
    assert not any(drc[key] for key in ('violations','unconnected_items','schematic_parity'))
    v33, v15 = voltage_threshold(5230,1000), voltage_threshold(19100,10000)
    vb = voltage_threshold(10000,10000)
    assert 3.003 < min(v33) <= max(v33) < 3.20
    assert 1.425 < min(v15) <= max(v15) < 1.49
    assert max(vb) < min(v33)
    with ZipFile(PREVIOUS) as prev:
        (work/'baseline').mkdir(exist_ok=True)
        (work/'baseline'/BOARD).write_bytes(prev.read('Hardware/Bench/'+BOARD))
        return {'revision':'B1.4 Mini PCIe and CEM engineering trial',
                'schematic_sheets':7, 'nets':net_changes(work,prev),
                'ERC':0,'DRC':0,'unconnected':0,'schematic_parity':0,
                'Mini_rail_threshold_corner_V':{'3.3 V':v33,'1.5 V':v15,'bypass_channel':vb},
                'Mini_1500pF_reset_timeout_ms_datasheet':[12,18,24],
                'Mini_estimated_reset_timeout_with_capacitor_tolerance_ms':[11.4,25.2],
                'at_10_percent_overdrive_fall_delay_us_max':40,
                'evidence':check_geometry(work,prev)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.output.write_text(json.dumps(main(args.work),indent=2)+'\n',encoding='utf-8',newline='\n')
