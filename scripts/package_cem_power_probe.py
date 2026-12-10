"""Package a CEM probe card and compare independent CAM imports to the saved board."""

import argparse
from collections import Counter
import csv
import json
from math import pi
from pathlib import Path
from shutil import copyfile
import subprocess
import warnings
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as pcb

from build_cem_power_probe import NAME, PINS, P2_RAILS, P2_TERMINALS, RAILS, TERMINALS, net_name
from package_cn10_probe_card import (
    Arc, ExcellonFile, Flash, GerberFile, LAYERS, LayerStack, Line, MM, Region, ROOT,
    cam_point, ends, flash_shape, pad_shape, svg_to_bytes, xy,
)


LOADS = {'SLOT_12V': .50, 'SLOT_3V3': 1.00, 'SLOT_AUX': .075}
B1_NETS = {
    'SLOT_12V': 'C_12V', 'SLOT_3V3': 'C_3V3', 'SLOT_AUX': 'C_AUX',
    'PERST_N': '/PCIe lane 0 path - physical x16 socket/C_PERST_N',
    'WAKE_N': 'C_DUT_WAKE_N', 'GND': 'GND',
}


def verify_connections(board, netlist, revision):
    rails, terminals = (P2_RAILS, P2_TERMINALS) if revision == 'P2' else (RAILS, TERMINALS)
    actual = {net.get('name'): {(pin.get('ref'), pin.get('pin')) for pin in net.findall('node')}
              for net in ElementTree.parse(netlist).findall('./nets/net')}
    expected = {'/'+name: {('J1', finger) for finger in fingers}
                for name, fingers in rails.items()}
    for ref, name, *_ in terminals:
        expected['/'+name].add((ref, '1'))
    nc = [pin for pin in PINS if net_name(pin, rails) is None]
    expected.update({f'unconnected-(J1-Pad{pin})': {('J1', pin)} for pin in nc})
    assert actual == expected
    assert {(pad.GetNetname(), pad.GetParentFootprint().GetReference(), pad.GetNumber())
            for pad in board.GetPads()} == {
                (net, ref, pin) for net, nodes in actual.items() for ref, pin in nodes}
    carrier_folder = 'b1-source-power-good' if revision == 'P2' else 'pcie_interface_bench'
    carrier = pcb.LoadBoard(str(ROOT/'hardware'/carrier_folder/'pcie_interface_bench.kicad_pcb'))
    socket = carrier.FindFootprintByReference('JC1')
    carrier_nets = {pin: socket.FindPadByNumber(pin).GetNetname() for pin in PINS}
    names = {**B1_NETS}
    if revision == 'P2':
        names.update(PERST_N='C_PERST_N', REFCLK_P='/PCIe lane 0 path - physical x16 socket/C_CLK_P',
                     REFCLK_N='/PCIe lane 0 path - physical x16 socket/C_CLK_N')
    for name, pins in rails.items():
        if name == 'PRSNT_LOOP':
            continue
        for pin in pins:
            assert carrier_nets[pin] == names[name], (pin, carrier_nets[pin], name)
    assert carrier_nets['A1'] == 'GND'
    assert carrier_nets['B17'] == socket.FindPadByNumber('B81').GetNetname() == 'C_PRSNT_N'
    return nc, carrier_nets


def verify_fingers(board):
    edge = board.FindFootprintByReference('J1')
    contacts = list(edge.Pads())
    assert len(contacts) == 36
    for pad in contacts:
        pin = pad.GetNumber()
        number = int(pin[1:])
        x, y = xy(pad.GetPosition())
        width, length = xy(pad.GetSize())
        short = pin in ('A1', 'B17')
        assert width == .70 and length == (3.20 if short else 3.91), pin
        assert round(103.45 - (y + .5*length), 6) == (2.40 if short else 1.69), pin
        assert round(103.45 - (y - .5*length), 6) == 5.60, pin
        assert x == 99 + number + 2*(number >= 12), pin
        assert pad.IsOnLayer(pcb.F_Cu) == pin.startswith('B'), pin
    return contacts


def verify_cam(board, plots, drills):
    pads = list(board.GetPads())
    vias = [track for track in board.GetTracks() if isinstance(track, pcb.PCB_VIA)]
    traces = [track for track in board.GetTracks() if not isinstance(track, pcb.PCB_VIA)]
    flash_counts = {}
    for index, (side, cu, mask) in enumerate(
            (('F', pcb.F_Cu, pcb.F_Mask), ('B', pcb.B_Cu, pcb.B_Mask)), 1):
        copper, soldermask = plots[f'{side}_Cu'], plots[f'{side}_Mask']
        x2_side = 'Top' if side == 'F' else 'Bot'
        assert copper.file_attrs['.FileFunction'] == ('Copper', f'L{index}', x2_side)
        assert soldermask.file_attrs['.FileFunction'] == ('Soldermask', x2_side)
        assert soldermask.file_attrs['.FilePolarity'] == ('Negative',)
        assert plots[f'{side}_Silkscreen'].file_attrs['.FileFunction'] == ('Legend', x2_side)
        assert any(obj.polarity_dark for obj in plots[f'{side}_Silkscreen'].objects)
        assert not plots[f'{side}_Paste'].objects
        flashes = [obj.converted(MM) for obj in copper.objects if isinstance(obj, Flash)]
        native = {(pad.GetParentFootprint().GetReference(), pad.GetNumber()):
                  (xy(pad.GetPosition()), pad_shape(pad), pad.GetNetname())
                  for pad in pads if pad.IsOnLayer(cu)}
        artwork = {obj.attrs['.P']: (cam_point(obj.x, obj.y), flash_shape(obj), obj.attrs['.N'][0])
                   for obj in flashes if '.P' in obj.attrs}
        assert len(artwork) == sum('.P' in obj.attrs for obj in flashes) and artwork == native
        assert Counter((cam_point(obj.x, obj.y), flash_shape(obj), obj.attrs['.N'][0])
                       for obj in flashes if '.P' not in obj.attrs) == Counter(
                           (xy(via.GetPosition()), ('circle', round(pcb.ToMM(via.GetWidth(cu)), 6)), via.GetNetname())
                           for via in vias)
        assert all(isinstance(obj, Flash) for obj in soldermask.objects)
        assert Counter((cam_point(obj.x, obj.y), flash_shape(obj))
                       for obj in (obj.converted(MM) for obj in soldermask.objects)) == Counter(
                           (xy(pad.GetPosition()), pad_shape(pad)) for pad in pads if pad.IsOnLayer(mask))
        native_lines = Counter((ends(xy(t.GetStart()), xy(t.GetEnd())), t.GetNetname(),
                                round(pcb.ToMM(t.GetWidth()), 6)) for t in traces if t.GetLayer() == cu)
        gerber_lines = Counter((ends(cam_point(obj.x1, obj.y1), cam_point(obj.x2, obj.y2)),
                                obj.attrs['.N'][0], round(obj.aperture.diameter, 6))
                               for obj in (o.converted(MM) for o in copper.objects if isinstance(o, Line)))
        assert native_lines == gerber_lines
        for (a, b), _, _ in gerber_lines:
            dx, dy = (abs(b[j] - a[j]) for j in (0, 1))
            assert min(dx, dy) < .000002 or abs(dx - dy) < .000002, (a, b)
        flash_counts[side] = len(artwork)

    ground_regions = [obj for obj in plots['B_Cu'].objects if isinstance(obj, Region)]
    ground_zones = list(board.Zones())
    assert len(ground_zones) == 1
    zone = ground_zones[0]
    assert zone.GetNetname() == '/GND' and zone.GetLayer() == pcb.B_Cu
    filled = zone.GetFilledPolysList(pcb.B_Cu)
    native_regions = Counter(
        frozenset(xy(ring.CPoint(i)) for i in range(ring.PointCount()))
        for ring in (filled.COutline(n) for n in range(filled.OutlineCount())))
    assert all(region.polarity_dark for region in ground_regions)
    cam_regions = Counter(frozenset(cam_point(*point) for point in region.outline)
                          for region in ground_regions)
    assert native_regions == cam_regions, (len(native_regions), len(cam_regions))
    assert not any(isinstance(obj, Region) for obj in plots['F_Cu'].objects)
    plated_pads = [pad for pad in pads if pad.GetAttribute() == pcb.PAD_ATTRIB_PTH]
    design_drills = [(xy(pad.GetPosition()), xy(pad.GetDrillSize())[0]) for pad in plated_pads]
    design_drills.extend((xy(via.GetPosition()), round(pcb.ToMM(via.GetDrillValue()), 6)) for via in vias)
    assert Counter(diameter for _, diameter in design_drills) == {.3: 11, 1.2: 6}
    assert all(isinstance(obj, Flash) for obj in drills['PTH'].objects)
    assert not drills['NPTH'].objects
    assert Counter((cam_point(obj.x, obj.y), round(obj.tool.diameter, 6))
                   for obj in (o.converted(MM) for o in drills['PTH'].objects)) == Counter(design_drills)

    edge = plots['Edge_Cuts']
    assert edge.file_attrs['.FileFunction'] == ('Profile', 'NP')
    shapes = list(board.GetDrawings()) + list(board.FindFootprintByReference('J1').GraphicalItems())
    profile = [shape for shape in shapes if shape.GetLayer() == pcb.Edge_Cuts]
    native = Counter((ends(xy(s.GetStart()), xy(s.GetEnd())),
                      xy(s.GetCenter()) if s.GetShape() == pcb.SHAPE_T_ARC else None)
                     for s in profile)
    assert all(isinstance(obj, (Line, Arc)) for obj in edge.objects)
    artwork = Counter((ends(cam_point(obj.x1, obj.y1), cam_point(obj.x2, obj.y2)),
                       cam_point(*obj.center) if isinstance(obj, Arc) else None)
                      for obj in (obj.converted(MM) for obj in edge.objects))
    assert artwork == native
    return dict(copper_pad_flashes=flash_counts, ground_regions=len(ground_regions),
                pth_wire_terminals=len(plated_pads),
                pth_vias=len(vias), npth=len(drills['NPTH'].objects), profile_items=len(profile),
                trace_segments=len(traces), trace_directions_deg=[0,45,90],
                track_widths_mm=sorted({round(pcb.ToMM(t.GetWidth()), 6) for t in traces}))


def positive_drop_envelopes(board, voltage_sense_segments=()):
    """Bound load drop by placing every current-carrying track and via in series."""
    rho = 1.724e-8 * (1 + .00393 * 40)  # 60 C copper
    rows = {}
    for name, amps in LOADS.items():
        resistance = 0
        for item in board.GetTracks():
            if item.GetNetname() != '/'+name:
                continue
            if isinstance(item, pcb.PCB_VIA):
                radius = pcb.ToMM(item.GetDrillValue()) / 2000
                wall = .020 / 1000
                length = 1.535 / 1000
                area = pi * (radius**2 - (radius-wall)**2)
            else:
                if name == 'SLOT_12V' and item.GetLayer() == pcb.B_Cu:
                    endpoints = frozenset((xy(item.GetStart()), xy(item.GetEnd())))
                    if endpoints in voltage_sense_segments:
                        continue
                length = pcb.ToMM(item.GetLength()) / 1000
                area = (pcb.ToMM(item.GetWidth())*.95/1000) * (.030/1000)
            resistance += rho * length / area
        rows[name] = dict(load_A=amps, positive_copper_upper_bound_mV=round(1000*amps*resistance, 3))
    return rows


def verify_contact_probes(board):
    finger = board.FindFootprintByReference('J1')
    tracks = [item for item in board.GetTracks() if not isinstance(item, pcb.PCB_VIA)]
    lengths = {}
    for net, pin, ref in (('REFCLK_P','A13','TP10'),('REFCLK_N','A14','TP11')):
        segments = [item for item in tracks if item.GetNetname() == '/'+net]
        points = {xy(point): point for item in segments for point in (item.GetStart(), item.GetEnd())}
        endpoints = Counter(xy(point) for item in segments for point in (item.GetStart(), item.GetEnd()))
        probe = board.FindFootprintByReference(ref).FindPadByNumber('1')
        contact = finger.FindPadByNumber(pin)
        assert len(segments) == 3 and all(item.GetLayer() == pcb.B_Cu for item in segments)
        assert set(endpoints.values()) == {1,2} and sum(value == 2 for value in endpoints.values()) == 2
        tip = xy(probe.GetPosition())
        assert endpoints[tip] == 1
        entry, = [points[point] for point, value in endpoints.items() if value == 1 and point != tip]
        assert contact.HitTest(entry)
        assert not any(isinstance(item,pcb.PCB_VIA) and item.GetNetname() == '/'+net for item in board.GetTracks())
        lengths[net] = round(sum(pcb.ToMM(item.GetLength()) for item in segments), 6)
    assert lengths['REFCLK_P'] == lengths['REFCLK_N']
    sense_paths = {}
    for ref, pin in (('TP13', 'A2'), ('TP14', 'A4')):
        pad = board.FindFootprintByReference(ref).FindPadByNumber('1')
        contact = finger.FindPadByNumber(pin)
        point = pad.GetPosition()
        remaining = [item for item in tracks if item.GetNetname() == pad.GetNetname()
                     and item.GetLayer() == pcb.B_Cu]
        path = []
        while not contact.HitTest(point):
            segment, = [item for item in remaining if point in (item.GetStart(), item.GetEnd())]
            path.append(frozenset((xy(segment.GetStart()), xy(segment.GetEnd()))))
            point = segment.GetEnd() if point == segment.GetStart() else segment.GetStart()
            remaining.remove(segment)
        assert path, (ref, pin)
        sense_paths[ref] = path
    facts = {'clock_tip_pitch_mm': 1.5, 'clock_bottom_track_lengths_mm': lengths,
             'sense_fingers': {'TP13': 'A2', 'TP14': 'A4'}, 'clock_fingers': {'TP10': 'A13', 'TP11': 'A14'},
             'clock_input_loading': 'Passive open-ended traces. Use a low-capacitance differential probe.'}
    return facts, sense_paths['TP13']


def package(args):
    output, review = args.output.resolve(), args.review.resolve()
    revision = args.revision
    terminals = P2_TERMINALS if revision == 'P2' else TERMINALS
    source = ROOT/'hardware'/('b1_cem_power_probe_p2' if revision == 'P2' else 'b1_cem_power_probe')
    cam, checks, preview = (output/group for group in ('CAM', 'Checks', 'Preview'))
    for directory in (cam, checks, preview, review):
        directory.mkdir(parents=True, exist_ok=True)
    board_path = source/f'{NAME}.kicad_pcb'
    schematic = source/f'{NAME}.kicad_sch'

    def run(options, source_path):
        subprocess.run([str(args.cli), *options, str(source_path)], check=True)

    run(['sch','erc','--severity-all','--exit-code-violations','--format','json',
         '-o',str(checks/'ERC.json')], schematic)
    run(['sch','export','netlist','--format','kicadxml','-o',str(checks/'Netlist.xml')], schematic)
    run(['sch','export','bom','--exclude-dnp','-o',str(checks/'BOM.csv')], schematic)
    run(['sch','export','pdf','-o',str(preview/f'{revision}-schematic.pdf')], schematic)
    run(['pcb','drc','--severity-all','--all-track-errors','--schematic-parity','--exit-code-violations',
         '--format','json','-o',str(checks/'DRC.json')], board_path)
    run(['pcb','export','pos','--format','csv','--units','mm','-o',str(checks/'CPL.csv')], board_path)
    run(['pcb','export','gerbers','--no-protel-ext','--precision','6','--subtract-soldermask',
         '--layers',','.join(LAYERS),'-o',str(cam)+'/'], board_path)
    run(['pcb','export','drill','--format','excellon','--excellon-units','mm',
         '--excellon-separate-th','--excellon-oval-format','route','-o',str(cam)+'/'], board_path)
    run(['pcb','export','step','--force','--board-only','--cut-vias-in-body','--user-origin','100x100mm',
         '-o',str(preview/f'{revision}-board.step')], board_path)
    run(['pcb','render','--width','900','--height','880','--zoom','.90','--side','top',
         '-o',str(preview/f'{revision}-top.png')], board_path)

    board = pcb.LoadBoard(str(board_path))
    assert board.GetCopperLayerCount() == 2 and pcb.ToMM(board.GetDesignSettings().GetBoardThickness()) == 1.57
    assert all(f.IsExcludedFromBOM() and f.IsExcludedFromPosFiles() for f in board.GetFootprints())
    assert json.loads(board_path.with_suffix('.kicad_pro').read_bytes()
                      )['board']['design_settings']['rules']['min_copper_edge_clearance'] == .35
    erc, drc = (json.loads((checks/f'{name}.json').read_bytes()) for name in ('ERC','DRC'))
    assert not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations','schematic_parity','unconnected_items'))
    for name in ('BOM.csv','CPL.csv'):
        with (checks/name).open(encoding='utf-8-sig', newline='') as stream:
            assert len([row for row in csv.reader(stream) if row]) == 1, name

    gerbers = {layer.replace('.','_'): cam/f'{NAME}-{layer.replace(".","_")}.gbr' for layer in LAYERS}
    drill_paths = {layer: cam/f'{NAME}-{layer}.drl' for layer in ('PTH','NPTH')}
    inventory = {*gerbers.values(), *drill_paths.values(), cam/f'{NAME}-job.gbrjob'}
    assert set(cam.iterdir()) == inventory
    plots = {name: GerberFile.open(path) for name, path in gerbers.items()}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','.*G90 header statement found after end of header',SyntaxWarning)
        drills = {name: ExcellonFile.open(path) for name, path in drill_paths.items()}
        stack = LayerStack.from_files(list(gerbers.values()) + list(drill_paths.values()))
    facts = verify_cam(board, plots, drills)
    for side in ('top','bottom'):
        svg = str(stack.to_pretty_svg(side=side, margin=.5))
        (preview/f'{revision}-{side}-gerber.png').write_bytes(
            svg_to_bytes(svg_string=svg, height=1000, dpi=96, background='#f6f8f8'))
    nc, carrier_nets = verify_connections(board, checks/'Netlist.xml', revision)
    contacts = verify_fingers(board)
    step = subprocess.run([str(args.step_python), str(Path(__file__).with_name('check_cem_power_probe_step.py')),
                           str(preview/f'{revision}-board.step'), str(drill_paths['PTH'])],
                          capture_output=True, text=True)
    if step.returncode:
        raise RuntimeError(step.stderr)
    voltage_sense_segments = ()
    if revision == 'P2':
        facts['contact_probes'], voltage_sense_segments = verify_contact_probes(board)
    facts.update(revision=revision, kicad=drc['kicad_version'], erc=0, drc=0, unconnected=0, schematic_parity=0,
                 independent_cam_reader='Gerbonara', gerber_layers=len(plots), plated_fingers=len(contacts),
                 nc_fingers=nc, carrier_jc1_comparison=carrier_nets, loads=positive_drop_envelopes(board, voltage_sense_segments),
                 theoretical_simultaneous_nominal_load_W=9.5475, step=json.loads(step.stdout),
                 assembly_bom_rows=0, placement_rows=0, real_hardware_measured=False)
    (checks/'Validation.json').write_text(json.dumps(facts, indent=2)+'\n', encoding='utf-8')
    with (checks/'Probe-map.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow([f'{revision} reference',f'{revision} copper net','Silkscreen','PCB X mm','PCB Y mm','Accessible side'])
        writer.writerows((ref,name,label,x,y,'bottom' if back else 'top')
                         for ref,name,label,x,y,back in terminals)
    archive_path = review/f'B1-CEM-{revision}-ENGINEERING.zip'
    preview_names = tuple(f'{revision}-{suffix}' for suffix in ('top.png','top-gerber.png','bottom-gerber.png','schematic.pdf'))
    with ZipFile(archive_path, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(inventory):
            archive.write(path, f'CAM/{path.name}')
        for path in sorted(checks.iterdir()):
            archive.write(path, f'Checks/{path.name}')
        for name in (*preview_names,f'{revision}-board.step'):
            archive.write(preview/name, f'Preview/{name}')
        for path in sorted(source.rglob('*')):
            if path.suffix in ('.kicad_pro','.kicad_pcb','.kicad_sch','.kicad_sym','.kicad_mod') or path.name in (
                    'fp-lib-table','sym-lib-table'):
                archive.write(path, 'KiCad/'+path.relative_to(source).as_posix())
        for name in ('b1-cem-power-probe.md','b1-cem-power-probe-fab.txt'):
            archive.write(ROOT/'docs/manufacturing'/name, name)
        if revision == 'P2':
            archive.write(ROOT/'docs/manufacturing/b1-cem-power-probe-p2.md', 'b1-cem-power-probe-p2.md')
        archive.write(ROOT/'THIRD_PARTY.md', 'THIRD_PARTY.md')
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
    for name in preview_names:
        copyfile(preview/name, review/name)
    copyfile(checks/'Validation.json', review/'validation.json')
    print(json.dumps(facts, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', type=Path, required=True)
    parser.add_argument('--step-python', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--revision', choices=('P1','P2'), default='P1')
    package(parser.parse_args())


if __name__ == '__main__':
    main()
