"""Stage the manually routed CEM release timer on a copy of B1.10."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree as ET

import pcbnew as pcb

from build_b1_12v_monitor_pcb import pcb_part, track, vector, xy
from build_b1_12v_monitor_schematic import PROJECT, R_FP, instance, label, nc, note, stock_symbol, wire


SOURCE = Path('hardware/b1-12v-monitor')
TARGET = Path('hardware/b1-cem-release-timer')
SHEET = '3babe2f8-987d-5590-a41b-655445ed927a'
TIMER = 'LTC6994IS6-1#TRMPBF'
TIMER_URL = 'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6994-1-6994-2.pdf'
TIMER_SYMBOL = 'Timer:LTC6994xS6-1'
PI_OK = 'C_RESTART_POR_OK'
PROGRAM = {
    'R66': ('191k 1%', 'RC0603FR-07191KL'),
    'R67': ('1M 0.1% 25ppm', 'RT0603BRD071ML'),
    'R68': ('523k 0.1% 25ppm', 'RT0603BRD07523KL'),
}


def schematic(path, symbols):
    source = path.read_text(encoding='utf-8')
    r51_start = source.index('(symbol (lib_id "Device:R") (at 228.6 252.73')
    r52_start = source.index('(symbol (lib_id "Device:R") (at 261.62 252.73')
    source = source[:r51_start] + source[r52_start:]
    ct_start = source.index('(wire (pts (xy 212.09 224.79)')
    ct_end = source.index('(symbol (lib_id "Device:R") (at 121.92 252.73')
    source = source[:ct_start] + nc((212.09, 224.79)) + '\n' + source[ct_end:]
    pullup = '(global_label "C_RESTART_OK" (shape passive) (at 261.62 266.7 270)'
    assert source.count(pullup) == 1
    source = source.replace(pullup, pullup.replace('C_RESTART_OK', PI_OK))
    output = source.index('(wire (pts (xy 212.0900 228.6000)')
    u13_gate_power = source.index('(text "U17 (sheet 9)')
    source = source[:output] + '\n'.join((
        wire((212.09, 228.60), (229.87, 228.60)), label(PI_OK, (229.87, 228.60)),
        wire((248.92, 232.41), (283.21, 232.41)), label('C_RESTART_OK', (248.92, 232.41), 180),
        '',
    )) + source[u13_gate_power:]
    source = source.replace('U12 release delay is 180 to 420 ms after PI5V_C and MR# are valid.',
                            'U12 qualifies the Pi and socket rails. U22 delays only release; U13 keeps the direct fault path.')
    source = source.replace('U12 qualifies release after the supply and socket rails recover.',
                            'U12 and U22 qualify release after the supply and socket rails recover.')
    lib = '(lib_symbols'
    source = source.replace(lib, lib + '\n' + stock_symbol(symbols, 'Timer', 'LTC6994xS6-1'), 1)
    items = [note('4. CEM recovery timer - DIV code 5, rising edge delayed', 20.32, 285.75, 1.45)]

    def link(net, p, q, direction):
        items.extend((wire(p, q), label(net, q, direction)))

    def passive(ref, value, mpn, url, pos, up, down, capacitor=False):
        x, y = pos
        pitch = 3.81
        items.append(instance('Device:C' if capacitor else 'Device:R', ref, value,
                              'Capacitor_SMD:C_0603_1608Metric' if capacitor else R_FP,
                              mpn, url, pos, '12', SHEET, (x + 5.08, y - 1.27), (x + 8.89, y + 2.54)))
        link(up, (x, y - pitch), (x, y - 8.89), 90)
        link(down, (x, y + pitch), (x, y + 8.89), 270)

    center = (205.74, 304.80)
    items.append(instance(TIMER_SYMBOL, 'U22', 'LTC6994IS6-1', 'Package_TO_SOT_SMD:TSOT-23-6',
                          TIMER, TIMER_URL, center, '123456', SHEET, (219.71, 292.10), (221.00, 295.91)))
    link('C_TIMER_DIV', (195.58, 302.26), (173.99, 302.26), 180)
    link(PI_OK, (195.58, 304.80), (173.99, 304.80), 180)
    link('C_TIMER_SET', (195.58, 307.34), (173.99, 307.34), 180)
    link('PI5V_C', (205.74, 297.18), (205.74, 288.29), 270)
    link('GND', (205.74, 312.42), (205.74, 317.50), 270)
    link('C_RESTART_OK', (215.90, 304.80), (234.95, 304.80), 0)
    for ref, loc, up, down in (
        ('R66', (264.16, 304.80), 'C_TIMER_SET', 'GND'),
        ('R67', (295.91, 304.80), 'PI5V_C', 'C_TIMER_DIV'),
        ('R68', (330.20, 304.80), 'C_TIMER_DIV', 'GND'),
    ):
        value, mpn = PROGRAM[ref]
        passive(ref, value, mpn, f'https://yageogroup.com/component-documentation/download/specsheet/{mpn}', loc, up, down)
    passive('C30', '100nF 50V X7R', '885012206095', 'https://www.exc.de/files/pdf/885012206095.pdf',
            (365.76, 304.80), 'PI5V_C', 'GND', capacitor=True)
    # Extend only this review sheet so the new circuit has its own readable row.
    source = source.replace('(paper "A3")', '(paper "User" 420 385)', 1).replace('(rev "B1.10")', '(rev "B1.11")')
    end = source.index('(embedded_fonts no))')
    path.write_text(source[:end] + '\n'.join(items) + '\n' + source[end:], encoding='utf-8', newline='\n')


def update_sheet_revisions(native):
    for sheet in sorted(native.glob('*.kicad_sch')):
        original = sheet.read_text(encoding='utf-8')
        revised = original.replace('(rev "B1.10")', '(rev "B1.11")')
        for old in ('B1.10 / ROUTED PCB', 'in B1.10.', 'B1.10 bench trial.', 'B1.10 trial. Sense'):
            revised = revised.replace(old, old.replace('B1.10', 'B1.11'))
        revised = revised.replace('B1.10 / CEM 12 V MONITOR', 'B1.11 / CEM 12 V MONITOR AND RESET TIMER')
        if revised != original:
            sheet.write_text(revised, encoding='utf-8', newline='\n')


def layout(path, netlist, footprints):
    board = pcb.LoadBoard(str(path))
    nets = {net.GetNetname(): net for net in board.GetNetsByNetcode().values()}
    unnamed = (PI_OK, 'C_TIMER_SET', 'C_TIMER_DIV')
    for name in unnamed:
        net = pcb.NETINFO_ITEM(board, name)
        board.Add(net)
        nets[name] = net
    board.Delete(board.FindFootprintByReference('R51'))
    board.FindFootprintByReference('U12').FindPadByNumber('1').SetNet(nets[PI_OK])
    board.FindFootprintByReference('R52').FindPadByNumber('2').SetNet(nets[PI_OK])
    tree = ET.parse(netlist)
    parts = {part.get('ref'): part for part in tree.findall('./components/comp')}
    placement = {
        'U22': (204.0, 70.15, 0, False), 'R66': (201.6, 71.65, 0, True),
        'R67': (207.55, 71.35, 180, False), 'R68': (207.55, 73.65, 0, False),
        'C30': (208.0, 68.3, 0, False),
    }
    for ref, at in placement.items():
        pcb_part(board, footprints, parts[ref], at)
    for ref, point in {
        'R52': (204.4, 75.20), 'U22': (204.0, 67.70), 'R66': (201.6, 73.0),
        'R67': (207.60, 70.16), 'R68': (207.55, 75.00), 'C30': (207.96, 67.10),
    }.items():
        item = board.FindFootprintByReference(ref).Reference()
        item.SetPosition(vector(*point))
        item.SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
        item.SetTextSize(vector(.8, .8))
        item.SetTextThickness(pcb.FromMM(.13))
        item.SetVisible(True)
    title = board.GetTitleBlock()
    title.SetRevision('B1.11')
    board.SetTitleBlock(title)
    for item in board.GetDrawings():
        if isinstance(item, pcb.PCB_TEXT) and 'PCIe INTERFACE BENCH B1.10' in item.GetText():
            item.SetText(item.GetText().replace('B1.10', 'B1.11'))
    for entry in tree.findall('./nets/net'):
        net = entry.get('name')
        for node in entry.findall('node'):
            ref = node.get('ref')
            if ref in placement or (ref, node.get('pin')) == ('U12', '4'):
                if net not in nets:
                    item = pcb.NETINFO_ITEM(board, net)
                    board.Add(item)
                    nets[net] = item
                board.FindFootprintByReference(ref).FindPadByNumber(node.get('pin')).SetNet(nets[net])

    def coords(ref, pin):
        return xy(board.FindFootprintByReference(ref).FindPadByNumber(str(pin)).GetPosition())

    def run(name, *points, layer=pcb.F_Cu, width=.20):
        for (xa, ya), (xb, yb) in zip(points, points[1:]):
            dx, dy = abs(xb - xa), abs(yb - ya)
            assert min(dx, dy, abs(dx-dy)) <= 1e-5, (name, points)
            assert max(dx, dy) > 0, (name, points)
        track(board, nets[name], layer, width, *points)

    def via(name, at):
        hole = pcb.PCB_VIA(board)
        hole.SetViaType(pcb.VIATYPE_THROUGH)
        hole.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        hole.SetPosition(vector(*at))
        hole.SetWidth(pcb.FromMM(.60))
        hole.SetDrill(pcb.FromMM(.30))
        hole.SetNet(nets[name])
        board.Add(hole)
        return at

    split = {(201.1375, 75.1), (201.31, 75.1)}
    for segment in list(board.GetTracks()):
        name = segment.GetNetname()
        ends = {xy(segment.GetStart()), xy(segment.GetEnd())}
        if name == 'C_RESTART_CT' or (name == 'C_RESTART_OK' and segment.GetLayer() == pcb.B_Cu):
            board.Delete(segment)
        elif name == 'C_RESTART_OK' and not ends & split and not ends <= {(201.1375, 76.05), (201.1375, 75.1)}:
            segment.SetNet(nets[PI_OK])

    timer_in = via(PI_OK, (202.8625, 68.35))
    run(PI_OK, coords('U22', 1), timer_in)
    run(PI_OK, timer_in, (204.4, 69.8875), (204.4, 73.805), (205.325, 74.73), layer=pcb.B_Cu)
    run(PI_OK, (197.38, 71.05), (197.38, 74.28), (198.8, 75.7), (204.355, 75.7),
        (205.325, 74.73), layer=pcb.B_Cu)
    timer_out = via('C_RESTART_OK', (205.6, 68.55))
    run('C_RESTART_OK', coords('U22', 6), (205.1375, 69.0125), timer_out)
    run('C_RESTART_OK', timer_out, (205.6, 70.6375), (201.1375, 75.1),
        layer=pcb.In2_Cu)
    set_via = via('C_TIMER_SET', (202.8625, 71.95))
    run('C_TIMER_SET', coords('U22', 3), set_via)
    run('C_TIMER_SET', set_via, (202.725, 71.95), coords('R66', 1), layer=pcb.B_Cu)
    run('GND', coords('U22', 2), via('GND', (203.7, 70.15)))
    run('GND', coords('R66', 2), via('GND', (200.775, 71.35)), layer=pcb.B_Cu)
    run('GND', coords('R68', 2), via('GND', (208.375, 74.6)))
    run('GND', coords('C30', 2), via('GND', (209.15, 68.3)))

    run('C_TIMER_DIV', coords('U22', 4), (206.475, 71.1), coords('R67', 2))
    run('C_TIMER_DIV', coords('R67', 2), coords('R68', 1))
    power_tap = (206.8, 70.15)
    run('PI5V_C', coords('U22', 5), power_tap, (207.675, 70.15), (208.375, 70.85),
        coords('R67', 1), width=.22)
    run('PI5V_C', power_tap, (207.225, 69.725), coords('C30', 1), width=.22)
    pwr = via('PI5V_C', (207.925, 69.0))
    run('PI5V_C', coords('C30', 1), pwr, width=.22)
    pwr_old = via('PI5V_C', (201.475, 69.45))
    run('PI5V_C', pwr_old, (201.475, 68.3), (202.125, 67.65), (206.575, 67.65),
        pwr, layer=pcb.B_Cu, width=.22)
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(path), board)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--kicad', type=Path, default=Path('C:/Program Files/KiCad/9.0'))
    args = parser.parse_args()
    root = args.stage.resolve()
    native = root / TARGET
    assert not native.exists(), native
    shutil.copytree(SOURCE, native)
    models = Path('review/3d/vendor')
    (root / models).mkdir(parents=True, exist_ok=True)
    for name in ('PCIE-164-02-F-D-TH.stp', 'c-2041262-1-d-3d.stp',
                 'readme-and-terms-of-use-3d-cad-models.txt'):
        shutil.copy2(models / name, root / models / name)
    cli = args.kicad / 'bin/kicad-cli.exe'
    data = args.kicad / 'share/kicad'
    schematic(native / 'cem_fast_reset.kicad_sch', data / 'symbols')
    update_sheet_revisions(native)
    netlist = root / 'net.xml'
    subprocess.run([cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', netlist,
                    native / f'{PROJECT}.kicad_sch'], check=True)
    project = native / f'{PROJECT}.kicad_pro'
    settings_data = json.loads(project.read_bytes())
    settings_data['text_variables']['DESIGN_STATUS'] = 'B1.11_ROUTED_ENGINEERING_REVIEW_SI_UNQUALIFIED'
    settings = (json.dumps(settings_data, indent=2) + '\n').encode()
    project.write_bytes(settings)
    pcb.GetSettingsManager().LoadProject(str(project))
    layout(native / f'{PROJECT}.kicad_pcb', netlist, data / 'footprints')
    project.write_bytes(settings)


if __name__ == '__main__':
    main()
