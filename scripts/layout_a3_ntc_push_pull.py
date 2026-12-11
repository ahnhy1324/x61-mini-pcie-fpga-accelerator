"""Stage the A3 NTC circuit on the rear-comparator placement PCB."""
import argparse
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pcbnew as pcb

from route_card_a3 import fill_zones_guarded
from stage_a3_ntc_push_pull import ROOT, connections, run
from stage_card_direct_monitor import draw, mm, set_board_field
from sync_card_metadata import _expression

REVIEW = ROOT / 'review/a3-ntc-push-pull'
SCHEMATIC = REVIEW / 'A3-NTC-THERMAL-SCHEMATIC-TRIAL.zip'
PLACEMENT = REVIEW / 'A3-NTC-U45-PLACEMENT-TRIAL.zip'
COMPACT_BYPASS = {
    'Value': '100n 10V X7S',
    'Footprint': 'Capacitor_SMD:C_0201_0603Metric',
    'Manufacturer': 'TDK',
    'MPN': 'C0603X7S1A104K030BC',
    'Datasheet': 'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC',
    'HeightMax': '0.33',
}
USB_ENABLE_PROBE = 'x61:TestPoint_Pad_D0.5mm_FineProbe'
# Keep the supervisor's pin 2 ground path. Pin 1 gets a separate cold permit.
REMOVE = {
    '24f4d7af', '4bc8be90', 'a4ab7ab7',  # Old U44 pin 1 ground
    '110fd3ed', 'c4dd54fd', '084e77db', 'b4a0e4f5',  # Removed U42 and C151 ground pads
    '14c75744', '78c2569d', 'e274279b', 'f6a95535',  # C59 branch across old U42 pad
    '21b3936d', '60160c7d', '7812165b', 'a90c47d8', 'ec3c9c65', '6df92b96',  # Removed VIN lands
    '1b69af57', '90d4e960', '494a8b2b', '21217f21', '17da05c8',  # Former TMP303 output
    '5443de51', '612b5f8b', 'b42a84df', '0cea385a', '84bfdade', 'b38e2cf3',
    '07e559f7', '0b931052',  # Pad escapes at former R167
    '327da818', '38da3545', '3d31bd12',  # Old digital-side sensor escape
    'a836c1ea', '225f81f7',  # Short approach to the J2_TMS via
    'cb6b8085', 'd88ba14a', '74f6cacb', '8e7f74ae', 'bdde4b89',
    '352c71e3',  # Clear the relocated via on In3 and In5
    'e1ffa02c',  # Free the comparator NTC escape on In2
}


def copy_projects(output):
    with ZipFile(PLACEMENT) as package:
        for member in package.infolist():
            if member.filename.startswith('Hardware/') and not member.is_dir():
                if member.filename.endswith('.kicad_pcb'):
                    (output / Path(member.filename).name).write_bytes(package.read(member))
    with ZipFile(SCHEMATIC) as package:
        for member in package.infolist():
            if member.filename.startswith('Hardware/Card/') and not member.is_dir():
                name = Path(member.filename).relative_to('Hardware/Card')
                path = output / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(package.read(member))


def schematic_instance(path, reference):
    data = path.read_text(encoding='utf8')
    for match in re.finditer(r'\(symbol\s+\(lib_id ', data):
        symbol = _expression(data, match.start())
        if f'(property "Reference" "{reference}"' in symbol:
            return data, match.start(), symbol
    raise ValueError(f'{path.name} is missing {reference}')


def edit_parts(output, cli):
    path = output / 'thermal_window.kicad_sch'
    data, start, previous = schematic_instance(path, 'C151')
    updated = previous
    for field, value in COMPACT_BYPASS.items():
        pattern = r'(\(property "' + field + r'" ")[^"]+'
        updated, count = re.subn(pattern, lambda m: m[1]+value, updated)
        if not count:
            location = re.search(r'\(lib_id [^)]+\) \(at ([^)]+)\)', updated)[1]
            pos = updated.index('(pin ')
            updated = (updated[:pos] + f'(property "{field}" "{value}" (at {location}) '
                       '(effects (font (size 1 1)) (hide yes))) ' + updated[pos:])
    path.write_text(data[:start] + updated + data[start+len(previous):], encoding='utf8')

    path = output / 'source_selection.kicad_sch'
    data, start, previous = schematic_instance(path, 'TP30')
    updated = previous.replace('TestPoint:TestPoint_Pad_D1.0mm', USB_ENABLE_PROBE)
    assert updated != previous
    path.write_text(data[:start] + updated + data[start+len(previous):], encoding='utf8')
    netlist = output / 'net.xml'
    run(cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', netlist, output/'x61_accel.kicad_sch')
    exported = netlist.read_bytes()
    with ZipFile(SCHEMATIC) as package:
        source = connections(package.read('Checks/net.xml'))
    assert source == connections(exported)
    return ET.fromstring(exported)



def part_path(part):
    sheet = part.find('sheetpath').get('tstamps').rstrip('/')
    return pcb.KIID_PATH(sheet + '/' + part.findtext('tstamps').split()[0])


def assign(board, netlist):
    pins = {}
    for row in netlist.findall('./nets/net'):
        name = row.get('name')
        net = board.FindNet(name)
        if net is None:
            net = pcb.NETINFO_ITEM(board, name)
            board.Add(net)
        for pin in row.findall('node'):
            pins[pin.get('ref'), pin.get('pin')] = net
    return pins


def update_part(fp, part, pins):
    ref = part.get('ref')
    fp.SetReference(ref)
    fp.SetValue(part.findtext('value'))
    fp.SetPath(part_path(part))
    for field in part.findall('./fields/field'):
        name = field.get('name')
        if name in ('MPN', 'Manufacturer', 'Datasheet', 'HeightMax') and field.text:
            set_board_field(fp, 'HeightMax_mm' if name == 'HeightMax' else name, field.text)
    for pad in fp.Pads():
        number = pad.GetNumber()
        if number:
            pad.SetNet(pins[ref, number])


def add_part(board, part, pins, libraries, output, side, xy, angle):
    library, name = part.findtext('footprint').split(':')
    location = output/'x61.pretty' if library == 'x61' else libraries/(library+'.pretty')
    fp = pcb.FootprintLoad(str(location), name)
    if fp is None:
        raise ValueError(f'Could not load {library}:{name}')
    fp.SetFPID(pcb.LIB_ID(library, name))
    board.Add(fp)
    if side == pcb.B_Cu:
        fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(angle)
    fp.SetPosition(mm(xy))
    fp.Reference().SetLayer(pcb.B_Fab if side == pcb.B_Cu else pcb.F_Fab)
    fp.Reference().SetVisible(True)
    fp.Value().SetVisible(False)
    update_part(fp, part, pins)


def silicon_and_sensor(board, parts, pins, libraries, output):
    tracks = {item.m_Uuid.AsString()[:8]: item for item in board.GetTracks()}
    for key in REMOVE:
        board.Delete(tracks[key])
    for ref in ('U42', 'C151', 'R167'):
        board.Delete(board.FindFootprintByReference(ref))
    for ref in ('U44', 'U45'):
        update_part(board.FindFootprintByReference(ref), parts[ref], pins)
    add_part(board, parts['TH1'], pins, libraries, output, pcb.B_Cu, (114.54, 100.57), 180)
    draw(board, 'GND', pcb.B_Cu, .15, (114.03, 100.57), (114.03, 101.05))
    # C59 uses the adjacent ground stitching via. This opens the short
    # northbound sensor escape while retaining local return access.
    draw(board, 'GND', pcb.B_Cu, .125, (113.16, 99.25), (113.16, 98.89),
         (112.82, 98.55), (112.30, 98.55))
    draw(board, 'GND', pcb.B_Cu, .125, (105.3, 103.27), (105.13, 103.10),
         (105.13, 102.70), (104.84, 102.41), (104.8, 102.41))


def east_passives(board, parts, pins, libraries, output):
    # Bypass U45.8 on the same side and return directly to its ground paddle.
    add_part(board, parts['C151'], pins, libraries, output, pcb.B_Cu, (128.87, 95.67), -90)
    draw(board, 'VIN_PROTECTED', pcb.B_Cu, .15, (127.85, 95.35), (128.87, 95.35))
    draw(board, 'GND', pcb.B_Cu, .125, (128.87, 95.99), (127.41, 95.99), (127.10, 96.30))


def comparator_supply(board):
    via, = (item for item in board.GetTracks() if item.m_Uuid.AsString().startswith('fdda27eb'))
    assert via.GetNetname() == 'J2_TMS' and via.GetPosition() == mm((126.60, 94.20))
    via.SetPosition(mm((126.60, 94.10)))
    draw(board, 'J2_TMS', pcb.B_Cu, .10, (126.75, 94.05), (126.65, 94.05), (126.60, 94.10))
    draw(board, 'J2_TMS', pcb.In3_Cu, .10, (126.60, 94.10), (126.66, 94.10),
         (127.13, 94.57), (127.13, 95.60), (126.85, 95.88), (126.85, 98.05))
    draw(board, 'JTAG_TMS', pcb.In3_Cu, .10, (126.37, 93.37), (126.55, 93.37),
         (127.00, 93.37), (127.23, 93.14), (127.92, 93.14),
         (128.105, 93.325), (128.105, 94.90), (127.46, 95.545), (127.46, 97.95), (127.55, 98.04))
    draw(board, 'USB_JTAG_ARM', pcb.In5_Cu, .10, (126.20, 94.725), (126.20, 93.82),
         (126.405, 93.615), (127.03, 93.615), (127.07, 93.575))

    # This branch supplies the comparator and its bias network. The original
    # eFuse and regulator feed copper remains the high-current path.
    net = 'VIN_PROTECTED'
    feed = (125.23, 95.06)
    thermal_via(board, net, feed, .39)
    draw(board, net, pcb.B_Cu, .10, (127.85, 95.35), (128.18, 95.02), (128.18, 94.43), (127.90, 94.15),
         (127.315, 94.15), (126.94, 94.525), (126.405, 94.525), (126.305, 94.425), (125.865, 94.425),
         feed)
    draw(board, net, pcb.In3_Cu, .16, feed, (124.09, 96.20), (120.06, 96.20),
         (119.735999, 96.524001))


def thermal_via(board, net, position, diameter):
    via = pcb.PCB_VIA(board)
    via.SetViaType(pcb.VIATYPE_THROUGH)
    via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    via.SetPosition(mm(position))
    via.SetWidth(pcb.FromMM(diameter))
    via.SetDrill(pcb.FromMM(.15))
    via.SetNet(board.FindNet(net))
    board.Add(via)


def remove_route(board, net, layer, points):
    coords = [tuple(mm(point)) for point in points]
    segments = {frozenset((a, b)) for a, b in zip(coords, coords[1:])}
    tracks = []
    for item in board.GetTracks():
        if isinstance(item, pcb.PCB_VIA) or item.GetLayer() != layer or item.GetNetname() != net:
            continue
        endpoints = frozenset(tuple(pt) for pt in (item.GetStart(), item.GetEnd()))
        if endpoints in segments:
            tracks.append(item)
    assert len(tracks) == len(segments), (net, len(tracks), len(segments))
    for item in tracks:
        board.Delete(item)


def sensor_escape(board):
    net = 'THERM_NTC'
    draw(board, net, pcb.B_Cu, .125, (114.24, 99.24), (113.40, 98.40))
    thermal_via(board, net, (113.40, 98.40), .39)
    # Detour the digital control traces on their original layers to clear the
    # north sensor via and the existing south via.
    remove_route(board, 'J2_TMS', pcb.In3_Cu, [(126.60, 94.37), (126.85, 94.62), (126.85, 98.05)])
    remove_route(board, 'JTAG_TMS', pcb.In3_Cu,
                 [(127.00, 94.35), (127.16, 94.51), (127.16, 97.65), (127.55, 98.04)])
    remove_route(board, 'USB_JTAG_ARM', pcb.In3_Cu,
                 [(126.125, 94.80), (126.45, 95.125), (126.45, 96.0), (125.85, 96.6)])
    draw(board, 'USB_JTAG_ARM', pcb.In3_Cu, .10, (126.125, 94.80), (126.40, 95.075),
         (126.40, 96.05), (125.85, 96.6))
    remove_route(board, 'J2_TCK', pcb.In5_Cu,
                 [(127.295, 92.745), (127.295, 94.85), (127.05, 95.095), (127.05, 100.0)])
    draw(board, 'J2_TCK', pcb.In5_Cu, .10, (127.295, 92.745), (127.295, 94.955),
         (127.05, 95.20), (127.05, 100.0))
    remove_route(board, 'USB_TDI_1V8_SRC', pcb.In2_Cu, [(125.55, 93.2), (125.55, 93.7), (126.50, 94.65)])
    draw(board, 'USB_TDI_1V8_SRC', pcb.In2_Cu, .10, (125.55, 93.2), (125.55, 93.57),
         (125.78, 93.80), (126.15, 93.80), (126.42, 93.53), (126.87, 93.53),
         (127.14, 93.80), (127.14, 95.12), (126.50, 95.76), (126.50, 97.04),
         (126.04, 97.50), (126.04, 98.39),
         (126.50, 98.85), (126.50, 101.90))
    draw(board, net, pcb.B_Cu, .10, (126.85, 97.25), (126.85, 97.45), (126.45, 97.85))
    thermal_via(board, net, (126.45, 97.85), .39)
    draw(board, net, pcb.In1_Cu, .125, (113.40, 98.40), (117.53, 98.40),
         (117.58, 98.35), (118.08, 98.35), (118.25, 98.52), (118.72, 98.52),
         (118.99, 98.25), (121.16, 98.25),
         (121.56, 97.85), (126.45, 97.85))
    north = (126.75, 94.90)
    thermal_via(board, net, north, .39)
    draw(board, net, pcb.B_Cu, .10, (126.85, 95.35), (126.85, 95.0), north)
    draw(board, net, pcb.In1_Cu, .125, north, (126.75, 97.55), (126.45, 97.85))


def sensor_filter(board, parts, pins, libraries, output):
    # Keep the 0402 filter by TH1 and reuse the local ground stitching via.
    add_part(board, parts['C170'], pins, libraries, output, pcb.B_Cu, (114.70, 99.40), 0)
    add_part(board, parts['R167'], pins, libraries, output, pcb.B_Cu, (116.25, 100.11), -90)
    draw(board, 'VIN_PROTECTED', pcb.B_Cu, .125, (115.80, 100.00), (115.80, 99.89),
         (116.09, 99.60), (116.25, 99.60))
    draw(board, 'THERM_NTC', pcb.B_Cu, .125, (114.22, 99.40), (114.24, 99.38), (114.24, 99.24))
    # Take the high-impedance bias branch past the local ground via without
    # cutting the FPGA decoupling copper. TH1 shares the same local node.
    draw(board, 'THERM_NTC', pcb.B_Cu, .10, (114.24, 99.38), (114.24, 99.82), (114.45, 100.03),
         (114.45, 100.11), (114.67, 100.33), (114.81, 100.33), (115.05, 100.57))
    draw(board, 'THERM_NTC', pcb.B_Cu, .10, (115.05, 100.57), (115.42, 100.57), (115.47, 100.62),
         (116.25, 100.62))
    draw(board, 'GND', pcb.B_Cu, .125, (115.18, 99.40), (115.0, 99.22), (115.0, 99.20))


def hot_permit(board, parts, pins, libraries, output):
    # Keep a probe landing on USB_MAIN_EN and clear the new thermal launch.
    old_probe = board.FindFootprintByReference('TP30')
    attributes = old_probe.GetAttributes()
    board.Delete(old_probe)
    add_part(board, parts['TP30'], pins, libraries, output, pcb.F_Cu, (127.925, 97.30), 0)
    board.FindFootprintByReference('TP30').SetAttributes(attributes)
    tracks = {item.m_Uuid.AsString()[:8]: item for item in board.GetTracks()}
    for key, net in (('3e6e6114', 'USB_MAIN_EN'), ('e0d8e921', 'JTAG_ISOLATE_N'),
                     ('a725d076', 'JTAG_ISOLATE_N'), ('2c232af2', 'JTAG_ISOLATE_N')):
        assert tracks[key].GetNetname() == net
        board.Delete(tracks[key])
    draw(board, 'USB_MAIN_EN', pcb.F_Cu, .10, (128.60, 96.95), (128.275, 96.95), (127.925, 97.30))
    draw(board, 'JTAG_ISOLATE_N', pcb.B_Cu, .10,
         (127.20, 98.07), (127.32, 97.95), (128.70, 97.95), (129.40, 97.25))

    net = 'THERM_COOL'
    west_via, east_via = (105.57, 102.69), (128.60, 97.50)
    thermal_via(board, net, west_via, .39)
    thermal_via(board, net, east_via, .39)
    draw(board, net, pcb.B_Cu, .10, (105.80, 103.27), (105.80, 102.92), west_via)
    draw(board, net, pcb.B_Cu, .10, (127.85, 97.25), (128.35, 97.25), east_via)
    draw(board, net, pcb.In1_Cu, .10,
         west_via, (106.22, 102.69), (107.08, 101.83), (108.68, 101.83),
         (109.05, 102.20), (110.55, 102.20), (110.745, 102.395), (111.58, 102.395),
         (111.86, 102.115), (112.53, 102.115), (112.81, 102.395), (114.895, 102.395),
         (115.44, 101.85), (117.50, 101.85), (117.56, 101.91), (119.88, 101.91),
         (120.175, 102.205), (120.76, 102.205), (121.19, 101.775), (123.65, 101.775),
         (124.395, 102.52), (125.30, 102.52), (125.33, 102.55), (125.42, 102.55),
         (125.98, 101.99), (125.98, 100.60),
         (126.31, 100.27), (126.88, 100.27), (127.46, 99.69), (127.46, 97.88),
         (127.84, 97.50), east_via)


def permit_pulldowns(board, parts, pins, libraries, output):
    # The two 0402 pulldowns preserve the supervisor's fail-low behavior
    # if either comparator output connection opens.
    spi_via, = (item for item in board.GetTracks()
                if isinstance(item, pcb.PCB_VIA) and item.GetNetname() == 'SPI_CS_N'
                and item.GetPosition() == mm((104.094369, 103.873947)))
    spi_via.SetPosition(mm((103.22, 104.08)))
    remove_route(board, 'SPI_CS_N', pcb.In2_Cu, [(104.094369, 103.873947), (104.60, 104.379578)])
    remove_route(board, 'SPI_CS_N', pcb.In5_Cu, [(104.094369, 103.873947), (105.024351, 103.873947)])
    draw(board, 'SPI_CS_N', pcb.In2_Cu, .10, (103.22, 104.08), (104.300422, 104.08), (104.60, 104.379578))
    draw(board, 'SPI_CS_N', pcb.In5_Cu, .10, (103.22, 104.08), (104.818298, 104.08), (105.024351, 103.873947))
    remove_route(board, 'IO_OK', pcb.In5_Cu,
                 [(103.15, 102.80), (103.67, 103.32), (103.67, 104.35), (103.60, 104.42), (103.60, 105.05)])
    draw(board, 'IO_OK', pcb.In5_Cu, .125,
         (103.15, 102.80), (102.73, 103.22), (102.73, 104.45), (103.33, 105.05), (103.60, 105.05))

    add_part(board, parts['R179'], pins, libraries, output, pcb.B_Cu, (102.50, 104.55), -90)
    draw(board, 'THERM_WARM', pcb.B_Cu, .10, (104.80, 103.295), (104.445, 103.65),
         (103.65, 103.65), (102.89, 103.65), (102.50, 104.04))
    draw(board, 'GND', pcb.B_Cu, .125, (102.50, 105.06), (102.0125, 105.06), (101.9125, 104.96))

    add_part(board, parts['R178'], pins, libraries, output, pcb.F_Cu, (129.00, 98.01), -90)
    draw(board, 'THERM_COOL', pcb.F_Cu, .10, (129.00, 97.50), (128.60, 97.50))
    draw(board, 'GND', pcb.F_Cu, .125, (129.00, 98.52), (128.333938, 98.52), (128.234327, 98.420389))


def cold_permit(board):
    west, east = (103.65, 103.65), (127.68, 94.55)

    # Clear the through-via launches while retaining the control and supply
    # branches on their existing layers. Keep the supply span at 0.30 mm.
    remove_route(board, 'USB_JTAG_OE_N', pcb.F_Cu,
                 [(127.65, 93.75), (127.65, 94.225), (128.35, 94.925), (128.35, 95.10)])
    draw(board, 'USB_JTAG_OE_N', pcb.F_Cu, .125, (127.65, 93.75), (128.35, 94.45), (128.35, 95.10))
    remove_route(board, 'SELECTED_3V3', pcb.In4_Cu,
                 [(128.10, 94.074999), (128.10, 94.60), (128.049999, 94.755),
                  (127.85, 94.954999), (127.85, 95.375)])
    draw(board, 'SELECTED_3V3', pcb.In4_Cu, .30, (128.10, 94.074999), (128.35, 94.324999),
         (128.35, 94.725), (127.85, 95.225), (127.85, 95.375))
    remove_route(board, '/debug/DONE_BUF', pcb.In4_Cu, [(102.95, 102.6), (103.65, 103.3), (103.65, 106.4)])
    draw(board, '/debug/DONE_BUF', pcb.In4_Cu, .10, (102.95, 102.6), (102.95, 103.16), (102.77, 103.34),
         (102.77, 104.36), (103.65, 105.24), (103.65, 106.4))

    # Retain the ground connection from the BGA to the adjacent bypass pad.
    old_return, new_return = (112.40, 102.80), (112.38, 102.83)
    via, = (item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)
            and item.GetNetname() == 'GND' and item.GetPosition() == mm(old_return))
    board.Delete(via)
    thermal_via(board, 'GND', new_return, .39)
    remove_route(board, 'GND', pcb.F_Cu, [(112.20, 102.80), old_return])
    draw(board, 'GND', pcb.F_Cu, .15, (112.20, 102.80), (112.35, 102.80), new_return)
    remove_route(board, 'GND', pcb.B_Cu, [old_return, (112.84, 102.80)])
    draw(board, 'GND', pcb.B_Cu, .15, new_return, (112.41, 102.80), (112.84, 102.80))
    remove_route(board, 'JTAG_TDI', pcb.In3_Cu,
                 [(111.30, 103.025), (111.60, 103.025), (112.21, 102.415), (112.65, 102.415), (112.87, 102.635)])
    draw(board, 'JTAG_TDI', pcb.In3_Cu, .10, (111.30, 103.025), (111.59, 103.025), (112.26, 102.355),
         (112.65, 102.355), (112.87, 102.575), (112.87, 102.635))

    net = 'THERM_WARM'
    thermal_via(board, net, west, .39)
    thermal_via(board, net, east, .39)
    draw(board, net, pcb.B_Cu, .10, (127.35, 95.35), (127.35, 94.88), east)
    draw(board, net, pcb.In1_Cu, .10,
         west, (104.01, 103.65), (104.38, 104.02), (105.49, 104.02), (106.315, 103.195),
         (106.58, 102.93), (107.10, 102.93), (107.24, 102.79), (109.45, 102.79), (109.59, 102.65),
         (110.47, 102.65),
         (110.75, 102.93), (111.42, 102.93), (111.83, 102.52), (111.98, 102.52), (112.11, 102.39),
         (112.48, 102.39), (112.94, 102.85), (112.94, 103.52), (113.37, 103.95), (113.52, 103.95),
         (113.95, 104.38), (114.56, 104.38), (114.83, 104.11), (114.83, 103.76), (114.99, 103.60),
         (120.98, 103.60), (121.41, 103.17), (122.00, 103.17), (122.38, 103.55), (123.92, 103.55),
         (124.19, 103.28), (125.41, 103.28), (125.78, 103.65), (125.97, 103.65), (126.28, 103.34),
         (126.28, 102.65), (126.94, 101.99), (127.24, 101.99), (127.53, 101.70), (127.53, 100.41),
         (128.10, 99.84), (128.88, 99.84), (129.10, 99.62), (129.10, 96.27), (128.44, 95.61),
         (128.44, 95.31), east)


def thermal_timer(board, parts, pins, libraries, output):
    layer = pcb.B_Cu
    bypass = board.FindFootprintByReference('C169')
    bypass.SetOrientationDegrees(180)
    bypass.SetPosition(mm((104.20, 105.94)))
    add_part(board, parts['C171'], pins, libraries, output, layer, (104.75, 104.89), 180)

    # Both capacitors now return to the adjacent existing ground via.
    old_return, local_return = (105.3375, 104.70), (104.0375, 104.51)
    via, = (item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)
            and item.GetNetname() == 'GND' and item.GetPosition() == mm(old_return))
    board.Delete(via)
    remove_route(board, 'GND', layer, [(104.67, 105.35), (104.6875, 105.35), old_return])
    draw(board, 'GND', layer, .125, local_return, (104.0375, 104.6575), (104.27, 104.89))
    draw(board, 'GND', layer, .125, (103.88, 105.94), (103.88, 104.6675), local_return)

    # Keep the bypass and timer connections local to the supervisor.
    remove_route(board, 'VIN_PROTECTED', layer,
                 [(104.80, 103.87), (104.80, 104.58), (104.03, 105.35), (103.51, 105.35),
                  (103.20, 105.04), (103.20, 106.05)])
    draw(board, 'VIN_PROTECTED', layer, .125, (104.80, 103.87), (104.80, 104.16), (104.75, 104.21),
         (104.75, 105.51), (104.52, 105.74), (104.52, 105.94))
    draw(board, 'VIN_PROTECTED', layer, .125, (104.52, 105.94), (104.52, 106.21), (104.36, 106.37),
         (103.52, 106.37), (103.20, 106.05))
    draw(board, 'CT_THERMAL_OK', layer, .10, (105.30, 103.87), (105.30, 104.45),
         (105.23, 104.52), (105.23, 104.89))
    remove_route(board, 'INPUT_OK', layer, [(105.80, 103.87), (105.80, 104.975), (105.225, 105.55)])
    draw(board, 'INPUT_OK', layer, .125, (105.80, 103.87), (105.80, 105.17), (105.42, 105.55), (105.225, 105.55))


def cold_feedback(board, parts, pins, libraries, output):
    # Pull the constant-width USB auxiliary branch away from the input launch.
    # Move the comparator power via to retain clearance to the new reference.
    front, rear, feed_layer = pcb.F_Cu, pcb.B_Cu, pcb.In3_Cu

    aux = 'USB_AUX3V3'
    remove_route(board, aux, front, [(126, 94.14), (126, 94.35), (125.65, 94.7), (125.65, 95.2), (126, 95.55), (126, 105.9)])
    draw(board, aux, front, .18, (126, 94.14), (126, 94.35), (125.65, 94.70), (125.08, 94.70), (124.83, 94.95),
         (124.83, 96.07), (125.22, 96.46), (125.68, 96.46), (126, 96.78), (126, 105.9))
    feed = 'VIN_PROTECTED'
    old = (125.23, 95.06)
    new = (125.265, 95.285)
    via, = (item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)
            and item.GetNetname() == feed and item.GetPosition() == mm(old))
    via.SetPosition(mm(new))
    remove_route(board, feed, rear, [(125.865, 94.425), old])
    draw(board, feed, rear, .10, (125.865, 94.425), (125.265, 95.025), new)
    remove_route(board, feed, feed_layer, [old, (124.09, 96.20)])
    draw(board, feed, feed_layer, .16, new, (125.005, 95.285), (124.09, 96.20))

    cold = 'THERM_COLD_REF'
    launch = (125.80, 95.30)
    thermal_via(board, cold, launch, .39)
    draw(board, cold, rear, .10, (126.35, 95.35), (126.30, 95.30), launch)

    add_part(board, parts['R177'], pins, libraries, output, front, (126.66, 96.18), 90)
    draw(board, cold, front, .10, launch, (126.13, 95.30), (126.50, 95.67), (126.66, 95.67))
    draw(board, 'THERM_WARM', front, .10, (126.66, 96.69), (127.64, 95.71), (127.64, 94.59), (127.68, 94.55))
    for label in board.GetDrawings():
        if not isinstance(label, pcb.PCB_TEXT) or label.GetLayer() != pcb.F_SilkS:
            continue
        if label.GetText() == 'OEN':
            label.SetPosition(mm((126.11, 94.32)))


def cold_divider(board, parts, pins, libraries, output):
    front, rear = pcb.F_Cu, pcb.B_Cu
    reference = 'THERM_COLD_REF'
    feed = (125.265, 95.025)
    reference_via = (123.98, 94.90)
    east_reference_via = (125.80, 95.30)

    # The rear supply resistor occupies the corridor north of the supervisor.
    # In2 crosses the outer-layer USB supply while preserving the GND planes.
    add_part(board, parts['R175'], pins, libraries, output, rear, (124.65, 94.925), 180)
    remove_route(board, 'VIN_PROTECTED', rear, [(125.865, 94.425), feed])
    draw(board, 'VIN_PROTECTED', rear, .10, (125.865, 94.425), (125.35, 94.94), feed)
    draw(board, 'VIN_PROTECTED', rear, .125, (125.16, 94.925), (125.335, 94.925), (125.35, 94.94))
    thermal_via(board, reference, reference_via, .39)
    draw(board, reference, rear, .10, reference_via, (124.005, 94.925), (124.14, 94.925))
    draw(board, reference, pcb.In2_Cu, .10, east_reference_via, (125.80, 95.10),
         (125.48, 94.78), (124.10, 94.78), reference_via)

    # Seat the lower divider resistor beside R177 and reuse the ground via.
    add_part(board, parts['R176'], pins, libraries, output, front, (125.58, 96.45), 90)
    aux = 'USB_AUX3V3'
    remove_route(board, aux, front, [(124.83, 96.07), (125.22, 96.46), (125.68, 96.46),
                                     (126.00, 96.78), (126.00, 105.90)])
    draw(board, aux, front, .18, (124.83, 96.07), (124.83, 97.35), (126.00, 98.52), (126.00, 105.90))
    draw(board, 'GND', front, .125, (125.50, 95.80), (125.58, 95.88), (125.58, 95.94))
    branch = (125.99, 95.30)
    remove_route(board, reference, front, [east_reference_via, (126.13, 95.30)])
    draw(board, reference, front, .10, east_reference_via, branch, (126.13, 95.30))
    draw(board, reference, front, .10, branch, (126.09, 95.40), (126.09, 96.45), (125.58, 96.96))
    probe_label, = (text for text in board.GetDrawings() if isinstance(text, pcb.PCB_TEXT)
                    and text.GetLayer() == pcb.F_SilkS and text.GetText() == 'UEN')
    probe_label.SetPosition(mm((126.10, 98.60)))


def hot_feedback(board, parts, pins, libraries, output):
    front = pcb.F_Cu
    add_part(board, parts['R172'], pins, libraries, output, front, (126.66, 98.39), 90)
    draw(board, 'THERM_NTC', front, .10, (126.45, 97.85), (126.63, 97.85), (126.66, 97.88))
    draw(board, 'THERM_COOL', front, .10, (128.60, 97.50), (128.60, 97.61), (128.42, 97.79),
         (127.99, 97.79), (127.81, 97.97), (127.81, 98.46), (127.37, 98.90), (126.66, 98.90))

    # Take the debug signal around the outside of the two thermal branches.
    # Route the USB auxiliary feed alongside it at the original width.
    remove_route(board, 'JTAG_TDO_MUX', front, [(127.30, 97.20), (127.30, 100.95)])
    draw(board, 'JTAG_TDO_MUX', front, .10, (127.30, 97.20), (126.30, 97.20), (126.06, 97.44),
         (126.06, 99.31), (127.30, 100.55), (127.30, 100.95))
    remove_route(board, 'USB_AUX3V3', front, [(124.83, 97.35), (126.00, 98.52), (126.00, 105.90)])
    draw(board, 'USB_AUX3V3', front, .18, (124.83, 97.35), (125.795, 98.315), (125.795, 99.68),
         (126.00, 99.885), (126.00, 105.90))
    probe_label, = (text for text in board.GetDrawings() if isinstance(text, pcb.PCB_TEXT)
                    and text.GetLayer() == pcb.F_SilkS and text.GetText() == 'UEN')
    probe_label.SetPosition(mm((128.01, 99.75)))


def hot_divider_return(board, parts, pins, libraries, output):
    front, rear = pcb.F_Cu, pcb.B_Cu
    isolate = 'JTAG_ISOLATE_N'
    io = 'IO_1V8'
    io_via = (128.520389, 100.335672)

    # Move the pull-up next to the edge so it no longer crosses the reference.
    r61 = board.FindFootprintByReference('R61')
    r61.SetPosition(mm((129.175, 99.14)))
    r61.SetOrientationDegrees(90)
    remove_route(board, isolate, rear, [(127.24, 99.75), (127.20, 99.40), (127.20, 98.07),
                                       (127.32, 97.95), (128.70, 97.95)])
    draw(board, isolate, rear, .10, (128.70, 97.95), (129.175, 98.425), (129.175, 98.63))
    remove_route(board, io, rear, [(128.259999, 99.75), io_via])
    draw(board, io, rear, .125, (129.175, 99.65), (129.175, 99.681061), io_via)

    tdo = 'JTAG_TDO'
    old_via, new_via = (128.225, 99.10), (128.33, 99.03)
    via, = (item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)
            and item.GetNetname() == tdo and item.GetPosition() == mm(old_via))
    via.SetPosition(mm(new_via))
    remove_route(board, tdo, front, [(127.55, 99.775), old_via])
    draw(board, tdo, front, .10, (127.55, 99.775), (128.295, 99.03), new_via)
    remove_route(board, tdo, rear, [old_via, (128.10, 99.10), (127.70, 99.50)])
    draw(board, tdo, rear, .10, new_via, (127.875, 99.03), (127.70, 99.205), (127.70, 99.50))

    cap = board.FindFootprintByReference('C144')
    cap.SetPosition(mm((127.20, 98.515)))
    remove_route(board, 'CT_CORE_GROUP', rear, [(126.20, 98.65), (126.72, 98.65)])
    draw(board, 'CT_CORE_GROUP', rear, .125, (126.20, 98.65), (126.335, 98.515), (126.72, 98.515))
    cap_return = (128.234327, 98.420389)
    remove_route(board, 'GND', rear, [(127.68, 98.65), cap_return])
    draw(board, 'GND', rear, .15, (127.68, 98.515), (127.774611, 98.420389), cap_return)

    add_part(board, parts['R174'], pins, libraries, output, rear, (127.645, 99.71), 0)
    draw(board, 'THERM_HOT_REF', rear, .10, (127.35, 97.25), (127.35, 97.65), (127.20, 97.80),
         (127.20, 99.645), (127.135, 99.71))
    return_via = (128.38, 99.551)
    thermal_via(board, 'GND', return_via, .39)
    draw(board, 'GND', rear, .125, (128.155, 99.71), (128.221, 99.71), return_via)
    remove_route(board, 'THERM_WARM', pcb.In1_Cu, [(127.53, 100.41), (128.10, 99.84), (128.88, 99.84)])
    draw(board, 'THERM_WARM', pcb.In1_Cu, .10, (127.53, 100.41), (128.01, 99.93),
         (128.79, 99.93), (128.88, 99.84))


def hot_divider_supply(board, parts, pins, libraries, output):
    rear = pcb.B_Cu
    vin = 'VIN_PROTECTED'
    supply_pin = (127.85, 95.35)
    cap_return = (128.97961, 94.064327)

    # Move the local bypass above the divider, sharing the existing ground via.
    cap = board.FindFootprintByReference('C151')
    cap.SetPosition(mm((128.64, 94.28)))
    cap.SetOrientationDegrees(0)
    remove_route(board, vin, rear, [supply_pin, (128.87, 95.35)])
    draw(board, vin, rear, .10, (128.18, 94.43), (128.32, 94.29), (128.32, 94.28))
    remove_route(board, 'GND', rear, [(128.87, 95.99), (127.41, 95.99)])
    draw(board, 'GND', rear, .125, (128.96, 94.28), (128.96, 94.083937), cap_return)

    add_part(board, parts['R173'], pins, libraries, output, rear, (128.94, 95.74), -90)
    draw(board, vin, rear, .10, supply_pin, (128.34, 95.35), (128.46, 95.23), (128.94, 95.23))

    isolate = 'JTAG_ISOLATE_N'
    remove_route(board, isolate, rear, [(129.10, 92.00), (129.40, 92.30), (129.40, 95.55),
                                       (129.40, 97.25), (128.70, 97.95), (129.175, 98.425), (129.175, 98.63)])
    draw(board, isolate, rear, .10, (129.10, 92.00), (129.445, 92.345), (129.445, 98.36), (129.175, 98.63))

    reference = 'THERM_HOT_REF'
    comparator = (127.35, 97.25)
    junction = (127.35, 97.46)
    remove_route(board, reference, rear, [comparator, (127.35, 97.65)])
    draw(board, reference, rear, .10, comparator, junction, (127.35, 97.65))
    draw(board, reference, rear, .10, junction, (127.89, 98.0), (128.70, 98.0), (128.98, 97.72),
         (128.98, 96.65), (128.94, 96.61), (128.94, 96.25))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cli', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('Use a trial output directory beneath build/')
    output.mkdir(parents=True, exist_ok=True)
    copy_projects(output)
    root = edit_parts(output, args.cli)
    target = output / 'x61_accel.kicad_pcb'
    project = target.with_suffix('.kicad_pro')
    settings = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(target))
    assert board.GetCopperLayerCount() == 8
    assert board.GetDesignSettings().m_TrackMinWidth == pcb.FromMM(.10)
    libraries = args.cli.parent.parent / 'share/kicad/footprints'
    parts = {part.get('ref'): part for part in root.findall('./components/comp')}
    pins = assign(board, root)
    silicon_and_sensor(board, parts, pins, libraries, output)
    east_passives(board, parts, pins, libraries, output)
    comparator_supply(board)
    sensor_escape(board)
    sensor_filter(board, parts, pins, libraries, output)
    hot_permit(board, parts, pins, libraries, output)
    permit_pulldowns(board, parts, pins, libraries, output)
    cold_permit(board)
    thermal_timer(board, parts, pins, libraries, output)
    cold_feedback(board, parts, pins, libraries, output)
    cold_divider(board, parts, pins, libraries, output)
    hot_feedback(board, parts, pins, libraries, output)
    hot_divider_return(board, parts, pins, libraries, output)
    hot_divider_supply(board, parts, pins, libraries, output)
    board.GetTitleBlock().SetTitle('A3 NTC thermal protection layout')
    board.GetTitleBlock().SetRevision('A3 NTC trial')
    board.BuildConnectivity()
    fill_zones_guarded(board)
    try:
        pcb.SaveBoard(str(target), board)
    finally:
        project.write_bytes(settings)
    run(args.cli, 'sch', 'erc', '--exit-code-violations', '--format', 'json', '-o',
        output / 'erc.json', output/'x61_accel.kicad_sch')
    run(args.cli, 'sch', 'export', 'bom', '--fields',
        'Reference,Value,Footprint,Manufacturer,MPN,${QUANTITY},${DNP}',
        '--labels', 'Reference,Value,Footprint,Manufacturer,MPN,Qty,DNP',
        '-o', output/'bom.csv', output/'x61_accel.kicad_sch')
    run(args.cli, 'pcb', 'drc', '--schematic-parity', '--exit-code-violations', '--format', 'json',
        '-o', output / 'drc.json', target)


if __name__ == '__main__':
    main()
