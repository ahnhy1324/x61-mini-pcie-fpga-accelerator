"""Build the A3 FT232H bypass layout from a first-article KiCad project."""

import argparse
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pcbnew as pcb

from layout_a3_ntc_push_pull import add_part, assign
from route_card_a3 import fill_zones_guarded, pad_keys, track_key
from stage_a3_ntc_push_pull import BASE, ROOT, connections, label, run
from stage_card_direct_monitor import draw, mm, symbol, wire

FOOTPRINT = 'Capacitor_SMD:C_0402_1005Metric'
FIELDS = {
    'Manufacturer': 'Murata',
    'MPN': 'GRM155R61A475MEAAJ',
    'Datasheet': 'https://www.mouser.com/datasheet/2/281/1/GRM155R61A475MEAA_01A-1983870.pdf',
    'HeightMax': '0.65',
}
BULK = {'C172': 'USB_VPHY3V3', 'C173': 'USB_VPLL3V3'}
PLL_VIA = (119.70, 83.60)
NTC_PLL_VIA = (119.62, 83.52)


def extract(output, source):
    with ZipFile(source) as package:
        for member in package.infolist():
            if member.is_dir() or not member.filename.startswith('Hardware/Card/'):
                continue
            target = output / Path(member.filename).relative_to('Hardware/Card')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(member))
        return connections(package.read('Checks/net.xml'))


def edit_bridge(path):
    source = path.read_text(encoding='utf-8')
    sheet_path = re.search(r'\(path "([^"]+)" \(reference "FB20"', source)[1]
    old_note = ('VPHY/VPLL use 100 nF after each bead per FTDI Fig. 6.1. '
                'Its 4.7 uF options are not fitted.')
    new_note = 'C172 and C173 are optional 4.7 uF bypass capacitors. Keep both DNP for the baseline assembly.'
    assert source.count(old_note) == 1
    source = source.replace(old_note, new_note)
    nodes = []
    for (ref, net), x in zip(BULK.items(), (254.00, 279.40)):
        y = 265.43
        part = symbol(ref, 'Device:C', '4.7u 10V X5R', FOOTPRINT, x, y,
                      (f'{x+8.89:g} {y-1.27:g} 0', f'{x+8.89:g} {y+1.27:g} 0'),
                      FIELDS, (1, 2), sheet_path)
        nodes.append(part.replace('(dnp no)', '(dnp yes)', 1))
        nodes.extend((
            wire(x, y-3.81, x, y-8.89, f'{ref}-bypass-rail'),
            wire(x, y-8.89, x+3.81, y-8.89, f'{ref}-rail-stub'),
            label(net, x+3.81, y-8.89, 0, f'{ref}-filtered-rail'),
            wire(x, y+3.81, x, y+8.89, f'{ref}-bypass-return'),
            wire(x, y+8.89, x+3.81, y+8.89, f'{ref}-return-stub'),
            label('GND', x+3.81, y+8.89, 0, f'{ref}-bypass-ground'),
        ))
    path.write_text(source.rstrip()[:-1] + '\n'.join(nodes) + '\n)\n', encoding='utf-8')


def route(board, parts, pins, libraries, output):
    ntc = board.FindFootprintByReference('TH1') is not None
    phy_position, phy_angle = ((108.00, 83.70), 180) if ntc else ((108.70, 84.10), -90)
    pll_position, pll_angle = ((120.05, 83.60), 270) if ntc else ((120.10, 83.10), 90)
    for ref, layer, position, angle in (
            ('C172', pcb.B_Cu, phy_position, phy_angle), ('C173', pcb.F_Cu, pll_position, pll_angle)):
        add_part(board, parts[ref], pins, libraries, output, layer, position, angle)
        fp = board.FindFootprintByReference(ref)
        fp.SetAttributes(fp.GetAttributes() | pcb.FP_DNP)
    if ntc:
        # Keep both lands clear of the existing open PHY feed and GND drills.
        draw(board, BULK['C172'], pcb.B_Cu, .15, (108.48, 83.70), (108.87975, 83.70), (109.060896, 83.881146))
        draw(board, 'GND', pcb.B_Cu, .15, (107.52, 83.70), (107.52, 83.795002), (108.199998, 84.475))
    else:
        draw(board, BULK['C172'], pcb.B_Cu, .15, (108.70, 83.62), (108.745, 83.575), (109.80, 83.575))
        draw(board, 'GND', pcb.B_Cu, .15, (108.70, 84.58), (108.745, 84.535), (109.20, 84.535))

    # Pick up the existing filtered feed on In4 and use the adjacent GND stitch.
    pll = BULK['C173']
    via = pcb.PCB_VIA(board)
    via.SetViaType(pcb.VIATYPE_THROUGH)
    via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    via.SetPosition(mm(NTC_PLL_VIA if ntc else PLL_VIA))
    via.SetWidth(pcb.FromMM(.39))
    via.SetDrill(pcb.FromMM(.15))
    via.SetNet(board.FindNet(pll))
    board.Add(via)
    if ntc:
        draw(board, pll, pcb.In4_Cu, .15, NTC_PLL_VIA, (118.8618, 83.52), (117.00, 81.6582))
        draw(board, pll, pcb.F_Cu, .15, (120.05, 83.12), (119.65, 83.52), NTC_PLL_VIA)
        draw(board, 'GND', pcb.F_Cu, .15, (120.05, 84.08), (119.971177, 84.158823), (119.971177, 85.267635))
    else:
        draw(board, pll, pcb.In4_Cu, .15, PLL_VIA, (118.9418, 83.60), (117.00, 81.6582))
        draw(board, pll, pcb.F_Cu, .15, (120.10, 83.58), (119.72, 83.58), PLL_VIA)
        draw(board, 'GND', pcb.F_Cu, .15, (120.10, 82.62), (120.200249, 82.62), (120.806146, 82.014103))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cli', required=True, type=Path)
    parser.add_argument('--source', type=Path, default=BASE)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('Use an output directory under build/')
    output.mkdir(parents=True, exist_ok=True)
    expected = extract(output, args.source)
    edit_bridge(output/'usb_bridge.kicad_sch')
    sch = output/'x61_accel.kicad_sch'
    netlist = output/'net.xml'
    run(args.cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', netlist, sch)
    for ref, net in BULK.items():
        expected[net].add((ref, '1'))
        expected['GND'].add((ref, '2'))
    assert connections(netlist.read_bytes()) == expected
    parts_root = ET.parse(netlist)
    parts = {part.get('ref'): part for part in parts_root.findall('./components/comp')}

    target = output/'x61_accel.kicad_pcb'
    project = target.with_suffix('.kicad_pro')
    settings = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(target))
    assert board.GetCopperLayerCount() == 8
    old_tracks = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    old_pads = pad_keys(board)
    pins = assign(board, parts_root)
    route(board, parts, pins, args.cli.parent.parent/'share/kicad/footprints', output)
    assert old_pads == [row for row in pad_keys(board) if row[0] not in BULK]
    updated_tracks = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    assert old_tracks.items() <= updated_tracks.items()
    new_vias = {t.GetNetname(): t.GetPosition() for t in board.GetTracks()
                if isinstance(t, pcb.PCB_VIA) and t.m_Uuid.AsString() not in old_tracks}
    assert new_vias == {BULK['C173']: mm(NTC_PLL_VIA if board.FindFootprintByReference('TH1') else PLL_VIA)}
    board.BuildConnectivity()
    fill_zones_guarded(board)
    try:
        pcb.SaveBoard(str(target), board)
    finally:
        project.write_bytes(settings)
    run(args.cli, 'sch', 'erc', '--exit-code-violations', '--format', 'json', '-o', output/'erc.json', sch)
    run(args.cli, 'pcb', 'drc', '--schematic-parity', '--format', 'json', '-o', output/'drc.json', target)
    drc = json.loads((output/'drc.json').read_bytes())
    assert not (drc['violations'] or drc['unconnected_items'] or drc['schematic_parity']), drc
    run(args.cli, 'sch', 'export', 'bom', '--fields',
        'Reference,Value,Footprint,Manufacturer,MPN,${QUANTITY},${DNP}',
        '--labels', 'Reference,Value,Footprint,Manufacturer,MPN,Qty,DNP', '-o', output/'bom.csv', sch)


if __name__ == '__main__':
    main()
