"""Stage the A3 right-side LP5912 placement and hand-routed supply branches."""

import argparse
from pathlib import Path
from xml.etree import ElementTree
import pcbnew as pcb
from stage_card_direct_monitor import draw, mm, set_board_field
from stage_a3_thermal_rail import EXISTING, ROOT, SENSOR, SOURCE, VIN
from route_card_a3 import fill_zones_guarded
from stage_a3_lp5912_trial import LAND, CAP_COMPACT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('footprints', type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    if not project.is_relative_to(ROOT / 'build'):
        parser.error('Stage the candidate under build/.')
    work = project.parent
    source = SOURCE / 'x61_accel.kicad_pcb'
    settings_path = project / 'x61_accel.kicad_pro'
    settings = settings_path.read_bytes()
    manager = pcb.GetSettingsManager()
    manager.LoadProject(str(settings_path))
    board = pcb.LoadBoard(str(source))
    assert board.GetDesignSettings().m_TrackMinWidth == pcb.FromMM(0.1)
    netlist = ElementTree.parse(work / 'sensor-rail.xml')
    part_nets = {}
    for net in netlist.findall('nets/net'):
        name = net.get('name')
        native = board.FindNet(name)
        if native is None:
            native = pcb.NETINFO_ITEM(board, name)
            board.Add(native)
        for node in net.findall('node'):
            part_nets[node.get('ref'), node.get('pin')] = native

    def add_part(ref, lib_id, location, angle):
        data = netlist.find(f'components/comp[@ref="{ref}"]')
        if lib_id.startswith('x61:'):
            lib, land = lib_id.split(':')
            library = project / 'x61.pretty'
        else:
            lib, land = lib_id.split(':')
            library = args.footprints.resolve() / f'{lib}.pretty'
        fp = pcb.FootprintLoad(str(library), land)
        fp.SetFPID(pcb.LIB_ID(lib, land))
        fp.SetReference(ref)
        fp.SetValue(data.findtext('value'))
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetPath(pcb.KIID_PATH(data.find('sheetpath').get('tstamps').rstrip('/') + '/' + data.findtext('tstamps').split()[0]))
        board.Add(fp)
        fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(angle)
        fp.SetPosition(mm(location))
        for metadata in ('Manufacturer', 'MPN', 'HeightMax', 'Datasheet'):
            data_field = data.findtext(f'fields/field[@name="{metadata}"]')
            set_board_field(fp, 'HeightMax_mm' if metadata == 'HeightMax' else metadata, data_field)
        for pad in fp.Pads():
            if pad.GetNumber():
                pad.SetNet(part_nets[ref, pad.GetNumber()])

    def add_track(net, layer, width, *nodes):
        draw(board, net, layer, width, *nodes)

    def add_via(net, coords, diameter=0.4, drill=0.2):
        via = pcb.PCB_VIA(board)
        via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetPosition(mm(coords))
        via.SetWidth(pcb.FromMM(diameter))
        via.SetDrill(pcb.FromMM(drill))
        via.SetNet(board.FindNet(net))
        board.Add(via)

    # Replace only the B.Cu ends formerly connected to sensor VS.
    rename = (
        '21b3936d', '60160c7d', '7812165b',
        'ec3c9c65', 'a90c47d8',
    )
    remove = (
        '65efad03', '9f408c3f', 'abce9897', '008bc9ba', '1cfdfcfa', '6196d208',
        '8552c201', '9cdc3840', 'a9f0c14f',
        'd748305c', '6df92b96', 'b5f0d44b',
    )
    tracks = {t.m_Uuid.AsString()[:8]: t for t in board.GetTracks()}
    for ref, number in EXISTING:
        board.FindFootprintByReference(ref).FindPadByNumber(number).SetNet(part_nets[ref, number])
    for key in rename:
        tracks[key].SetNet(board.FindNet(SENSOR))
    tracks['80f73084'].SetNet(board.FindNet(SENSOR))
    for key in remove:
        board.Delete(tracks[key])

    # The two fitted rail capacitors use footprints selected by the schematic.
    placements = (
        ('U45', f'x61:{LAND}', (127.025, 96.25), 180),
        ('C170', 'Capacitor_SMD:C_0402_1005Metric', (124.75, 94.95), 180),
        ('C171', f'x61:{CAP_COMPACT}', (127.85, 94.45), 180),
    )
    for ref, library, (x, y), angle in placements:
        add_part(ref, library, (x, y), angle)

    for key in ('a881ecc0', 'bf53015d', 'd89d7e4e'):
        board.Delete(tracks[key])

    outer = pcb.B_Cu
    ground = 'GND'
    jtag = 'JTAG_ISOLATE_N'

    # Retain the visible R61 branch on B.Cu and take the JTAG control around the LDO.
    add_track(jtag, outer, 0.10, (129.4, 95.55), (129.4, 97.25), (128.9, 97.75), (127.52, 97.75),
              (127.2, 98.07), (127.2, 99.4))
    add_track(VIN, outer, 0.18, (126.05, 95.60), (125.88, 95.60), (125.23, 94.95))
    add_track(SENSOR, outer, 0.18, (128.0, 95.60), (128.0, 94.78), (128.33, 94.45))
    add_track(ground, outer, 0.18, (126.05, 96.25), (128.0, 96.25))
    add_track(ground, outer, 0.18, (127.37, 94.45), (127.37, 95.905), (127.025, 96.25))

    # Keep bypass return copper on B.Cu without running through the JTAG escapes.
    add_track(ground, outer, 0.18, (124.27, 94.95), (124.0, 94.95), (123.78, 95.17))
    add_via(ground, (123.78, 95.17))

    # Bring the output bypass return to the existing right-edge ground via
    # above the capacitor lands, clear of the program select pull-up pad.
    add_track(ground, outer, 0.15, (127.37, 94.45), (127.55, 94.27), (127.67, 94.27),
              (128.05, 93.89), (128.805283, 93.89), (128.97961, 94.064327))
    # Restore the west and east sections of the original protected-input
    # distribution with a uniform width near the old sensor feed crossing.
    add_track(VIN, pcb.In3_Cu, 0.80, (114.62, 97.675), (115.799999, 98.854999),
              (115.799999, 98.900001), (116.9, 100.0), (117.28, 100.0),
              (117.66, 99.62), (118.78, 99.62), (119.57984, 98.82016), (120.48387, 98.82016))
    # Keep the input bypass via off the solder land.
    add_track(VIN, outer, 0.18, (125.23, 94.95), (125.23, 95.13), (125.25, 95.15), (125.25, 95.55))
    add_via(VIN, (125.25, 95.55))

    # Preserve the original In5 VIN branch, but bring C169 into it
    # around the bottom of R167's reserved thermal-rail pad.
    add_track(VIN, outer, 0.125, (103.2, 106.05), (103.33, 105.92),
              (103.68, 105.92), (104.03, 105.57), (104.03, 105.35))
    # A 0.10 mm escape carries only the U45 enable input.
    add_track(VIN, outer, 0.10, (126.05, 96.90), (126.02, 96.90),
              (125.647, 96.527), (125.647, 96.003), (126.05, 95.60))
    # Shift the nearby supervisor timing trace while retaining its width and layer.
    for key in ('d026ac82', 'ff74293c', '1a947e3b'):
        board.Delete(tracks[key])
    add_track('CT_CORE_GROUP', outer, 0.125, (124.53, 95.54), (125.399, 96.409),
              (125.399, 97.849), (126.2, 98.65))
    add_track(VIN, pcb.In3_Cu, 0.24, (125.25, 95.55), (124.60, 96.2),
              (120.06, 96.2), (119.735999, 96.524001))

    assert board.GetCopperLayerCount() == 8
    fill_zones_guarded(board)
    try:
        pcb.SaveBoard(str(project / 'x61_accel.kicad_pcb'), board)
    finally:
        settings_path.write_bytes(settings)


if __name__ == '__main__':
    main()
