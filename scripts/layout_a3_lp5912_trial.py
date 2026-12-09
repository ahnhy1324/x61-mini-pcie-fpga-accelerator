"""Rebuild the rejected A3 LP5912 placement for review and regression checks."""
import argparse
from pathlib import Path
from xml.etree import ElementTree
import pcbnew as pcb

from stage_card_direct_monitor import draw, mm, set_board_field
from stage_a3_thermal_rail import EXISTING, ROOT, SENSOR, SOURCE, VIN
from route_card_a3 import fill_zones_guarded

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('footprints', type=Path)
    args = parser.parse_args()
    assert args.project.resolve().is_relative_to(ROOT / 'build'), 'Stage under build/'

    project = args.project.resolve()
    work = project.parent
    stock = args.footprints.resolve()
    source = SOURCE / 'x61_accel.kicad_pcb'
    manager = pcb.GetSettingsManager()
    settings_path = project / 'x61_accel.kicad_pro'
    settings = settings_path.read_bytes()
    manager.LoadProject(str(settings_path))
    b = pcb.LoadBoard(str(source.resolve()))
    xml = ElementTree.parse(work / 'sensor-rail.xml')
    part_nets = {}
    for net in xml.findall('nets/net'):
        name = net.get('name')
        native = b.FindNet(name)
        if native is None:
            native = pcb.NETINFO_ITEM(b, name)
            b.Add(native)
        for node in net.findall('node'):
            part_nets[node.get('ref'), node.get('pin')] = native

    def add_part(ref, location, angle):
        data = xml.find(f'components/comp[@ref="{ref}"]')
        lib, land = data.findtext('footprint').split(':')
        library = project / 'x61.pretty' if lib == 'x61' else stock / (lib + '.pretty')
        f = pcb.FootprintLoad(str(library), land)
        f.SetFPID(pcb.LIB_ID(lib, land))
        f.SetReference(ref)
        f.SetValue(data.findtext('value'))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        f.SetPath(pcb.KIID_PATH(data.find('sheetpath').get('tstamps').rstrip('/') + '/' + data.findtext('tstamps').split()[0]))
        b.Add(f)
        f.Flip(f.GetPosition(), False)
        f.SetOrientationDegrees(angle)
        f.SetPosition(mm(location))
        for key in ('Manufacturer', 'MPN', 'HeightMax', 'Datasheet'):
            value = data.findtext(f'fields/field[@name="{key}"]')
            set_board_field(f, 'HeightMax_mm' if key == 'HeightMax' else key, value)
        for pad in f.Pads():
            num = pad.GetNumber()
            if num:
                pad.SetNet(part_nets[ref, num])

    placements = {
        'U45': ((122.4, 71.7), 270),
        'C170': ((121.3, 73.6), 180),
        'C171': ((120.56, 71.32), 270),
    }
    r51 = b.FindFootprintByReference('R51')
    r51.SetPosition(mm((123.06, 74.92)))
    r51.SetOrientationDegrees(270)
    r51.Reference().SetVisible(False)
    for ref, (location, angle) in placements.items():
        add_part(ref, location, angle)
    track_by_id = {t.m_Uuid.AsString()[:8]: t for t in b.GetTracks()}
    # Existing pad escapes now belong to the dedicated sensor rail.
    rename = (
        '80f73084', 'b479dd34', '21b3936d', '60160c7d', '6df92b96', '7812165b',
        'b5f0d44b', 'ec3c9c65',
    )
    # Shared feed branches and the displaced USB control escapes remain open.
    remove = (
        '65efad03', '9f408c3f', 'abce9897', '008bc9ba', '1cfdfcfa', '6196d208',
        '8552c201', '9cdc3840', 'a9f0c14f', 'a753a44a', '9b8652f2', '1759f697',
        '192d0aac', 'd83797d8', '128399b3', '538b2fd9', '2307b03a', '3d3e88ef',
        'd748305c', '0ec2cafc', 'a0819e57',
    )
    for ref, pin in EXISTING:
        b.FindFootprintByReference(ref).FindPadByNumber(pin).SetNet(part_nets[ref, pin])
    for uid in rename:
        track_by_id[uid].SetNet(b.FindNet(SENSOR))
    for uid in remove:
        b.Delete(track_by_id[uid])

    def route(net, layer, *points, width=0.15):
        draw(b, net, layer, width, *points)

    def via(net, at, diameter=.40, drill=.20):
        item = pcb.PCB_VIA(b)
        item.SetViaType(pcb.VIATYPE_THROUGH)
        item.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        item.SetPosition(mm(at))
        item.SetWidth(pcb.FromMM(diameter))
        item.SetDrill(pcb.FromMM(drill))
        item.SetNet(b.FindNet(net))
        b.Add(item)

    bottom, inner3 = pcb.B_Cu, pcb.In3_Cu
    ground = 'GND'

    route(VIN, bottom, (121.75, 72.675), (121.75, 73.57), (121.78, 73.6), width=0.20)
    route(ground, bottom, (122.4, 70.725), (122.4, 72.675), width=0.20)
    route(SENSOR, bottom, (120.56, 70.84), (121.635, 70.84), (121.75, 70.725), width=0.15)
    route('USB_EECS', bottom, (123.06, 75.43), (123.28, 75.21), (123.95, 75.21), width=0.125)

    # The two capacitor ground lands overlap the J3 slot in this rejected layout.
    # Keep the exposed-pad ground via outside the copper and stencil lands.
    via(ground, (121.4, 71.7))
    route(ground, bottom, (122.4, 71.7), (121.4, 71.7), width=0.18)
    route(ground, bottom, (120.56, 71.8), (120.56, 72.46), (120.4, 72.62), width=0.18)
    route(ground, bottom, (120.82, 73.6), (120.82, 73.22), (120.4, 72.8), (120.4, 72.62), width=0.18)
    # Escape to the existing stack for later connection to the distributed rails.
    via(SENSOR, (121.33, 70.84))
    via(VIN, (123.9, 72.65))
    route(VIN, bottom, (123.05, 72.675), (123.875, 72.675), (123.9, 72.65), width=0.18)
    via(VIN, (121.5, 73.1))
    route(VIN, bottom, (121.5, 73.1), (121.5, 73.32), (121.78, 73.6), width=0.18)
    route(VIN, inner3, (121.5, 73.1), (122.05, 72.55), (123.8, 72.55), (123.9, 72.65), width=0.18)

    assert b.GetCopperLayerCount() == 8
    fill_zones_guarded(b)
    try:
        pcb.SaveBoard(str(project / 'x61_accel.kicad_pcb'), b)
    finally:
        # pcbnew can save defaults to the staged project after loading the bare source board.
        settings_path.write_bytes(settings)

if __name__ == '__main__':
    main()
