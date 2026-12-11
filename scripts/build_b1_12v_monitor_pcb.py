"""Place and manually route the 12 V monitor in the existing four-layer B1.9 layout."""

import argparse
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

import pcbnew as pcb

from build_b1_12v_monitor_schematic import BASELINE, PROJECT, REVISION, ROOT_ID, SENSE_RESISTORS
from build_b1_12v_monitor_schematic import HOST_SENSE_ENABLE, MINI_RAIL_RESISTORS
from build_cn10_probe_card import track, vector
from stage_first_article_silkscreen import revise as revise_silkscreen


XY_PLACEMENT = {
    'R44': (201.3, 104.7, 270, True),
    'R60': (199, 104, 0, False),
    'U20': (199, 111.6, 180, True),
    'C25': (194.25, 111.5, 90, True),
    'C26': (199, 107.65, 180, True),
    'R61': (199.10, 105.05, 90, True),
    'R62': (195.5, 105.05, 0, True),
    'R63': (196.50, 107.65, 90, False),
    'R64': (198.9, 106.725, 0, False),
    'U18': (199.7, 101.2, 0, True),
    'C27': (198.65, 98.72, 180, True),
    'U19': (200.8, 95.15, 180, True),
    'C28': (204.8, 95.8, 90, True),
}

HOST_PLACEMENT = {
    'U21': (192.9, 95.95, 0, True),
    'C29': (194.8, 99.2, 270, True),
    'R65': (193.25, 92.1, 0, True),
}

def xy(position):
    return tuple(round(pcb.ToMM(n), 6) for n in position)


def pad(board, ref, number):
    return board.FindFootprintByReference(ref).FindPadByNumber(str(number))


def pcb_part(board, libraries, part, at):
    ref = part.attrib['ref']
    library, footprint = part.findtext('footprint').split(':')
    item = pcb.FootprintLoad(str((Path(board.GetFileName()).parent if library == 'bench' else libraries)/f'{library}.pretty'), footprint)
    assert item is not None, (ref, footprint)
    item.SetFPID(pcb.LIB_ID(library, footprint))
    item.SetReference(ref)
    item.SetValue(part.findtext('value'))
    x, y, rotation, back = at
    item.SetPosition(vector(x, y))
    item.SetOrientationDegrees(rotation)
    board.Add(item)
    if back:
        item.Flip(vector(x,y), False)
    sheet = part.find('sheetpath').attrib['tstamps']
    item.SetPath(pcb.KIID_PATH('/'+ROOT_ID+sheet.rstrip('/')+'/'+part.findtext('tstamps')))
    set_metadata(item, part)
    item.Reference().SetPosition(vector(x,y))
    item.Reference().SetVisible(False)
    item.Value().SetVisible(False)


def set_metadata(item, part):
    item.SetValue(part.findtext('value'))
    for field in ('MPN', 'Datasheet'):
        value = part.findtext(f'./fields/field[@name="{field}"]')
        if not value:
            continue
        graphic = item.GetFieldByName(field)
        if graphic is None:
            graphic = item.AddField(pcb.PCB_FIELD(item,item.GetNextFieldId(),field))
        graphic.SetText(value)
        graphic.SetVisible(False)


def remove_replaced_segments(board):
    for item in list(board.GetTracks()):
        name = item.GetNetname()
        nodes = {xy(item.GetStart()), xy(item.GetEnd())}
        if name == 'C_TAP_12V' and item.GetLayer() == pcb.B_Cu and (198.76,99.415) in nodes:
            board.Delete(item)
        elif name == 'GND' and (
            (183.925,81.1) in nodes or (197.0,90.85) in nodes or isinstance(item,pcb.PCB_VIA) and nodes == {(196.85,104.0)}
        ):
            board.Delete(item)
        elif name == 'C_FAST_OK_12V' and (189.9125,84.3) in nodes:
            board.Delete(item)
        elif name == 'C_FAST_SENSE_12V' and (
            nodes <= {(187.31,85.98),(185.23,85.98),(184.9,85.65),(184.53,85.28),(184.53,84.5),
                      (184.73,84.3),(185.6875,84.3),(184.9,84.955)}
            or nodes == {(182.275,82.33),(184.9,84.955)}
            or nodes == {(188.25,86.92),(187.31,85.98)}
            or nodes <= {(182.275,81.1),(182.275,82.33)}
            or nodes == {(188.25,86.92),(189.38,86.92)}
            or any(point in {(189.38,86.92),(193.12,90.66),(194.22,90.66),(195.06,91.5)} for point in nodes)
        ):
            board.Delete(item)
        elif name == 'GND' and nodes == {(195.825,104.0),(196.85,104.0)}:
            board.Delete(item)


def route_monitor(board, nets):
    F, B = pcb.F_Cu, pcb.B_Cu

    def at(ref, number):
        return xy(pad(board,ref,number).GetPosition())

    def tr(net, layer, *points, width=.20):
        track(board,nets[net],layer,width,*points)

    def hole(net, point, diameter=.65):
        via = pcb.PCB_VIA(board)
        via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetLayerPair(F,B)
        via.SetPosition(vector(*point))
        via.SetWidth(pcb.FromMM(diameter))
        via.SetDrill(pcb.FromMM(.30))
        via.SetNet(nets[net])
        board.Add(via)
        return point

    def ground(ref, number, near, layer=B):
        tr('GND',layer,at(ref,number),hole('GND',near),width=.22)

    tr('GND',F,at('U8',4),at('U8',5),(186.2,84.8),width=.20)
    branch = pad(board,'R40',2).GetNetname()
    tr(branch,F,at('R40',2),(196.12,103.705),(197.88,103.705),at('R60',1))
    tr('GND',F,at('R60',2),(199.825,104.9),hole('GND',(200.15,105.225)),width=.23)

    # Keep the reference and its output capacitance to the left of the 3.3 V rail sense route.
    ground('U20',4,(195.15,109.695))
    ground('C25',2,(194.25,109.425))
    ground('C26',2,(200.85,107.65))
    raw='C_12V_REF_RAW'
    tr(raw,B,at('U20',6),(200.66,110.965),(198.225,108.53),at('C26',1))
    tr(raw,B,at('C26',1),(198.225,106.75),at('R61',1))
    p20=hole('PI5V_C',(197.0,115.35))
    tr('PI5V_C',B,at('U20',2),(195.81,112.235),(194.45,113.595),
       (194.45,114.15),(195.65,115.35),p20,width=.23)
    tr('PI5V_C',B,at('C25',1),(195.56,112.275),(195.6,112.235),(195.81,112.235),width=.23)
    tr('PI5V_C',F,p20,(197.1,115.35),(198.05,116.3),width=.23)


    # Keep the input-side divider route distinct from the switched comparator input.
    tap='C_TAP_12V'
    at_r39=(195.825,102.35)
    tap_resume=(198.76,96.84)
    tr(tap,B,at_r39,(195.825,98.49),(196.35,97.965),(197.635,97.965),tap_resume,width=.18)

    # Reference threshold distribution. One side crosses the package body from
    # the front copper and returns through a via at the outside end of the pad.
    ref='C_12V_REF'
    tr(ref,B,at('R61',2),(198.35,104.975),(196.4,104.975),at('R62',1))
    tr(ref,B,at('R61',2),(199.1,103.125),(198.15,102.175),at('U18',5))
    ground('R62',2,(194.675,105.9))
    r_right=hole(ref,(199.60,100.875))
    tr(ref,B,at('U18',2),r_right)
    r_left=hole(ref,(198.9,102.175))
    tr(ref,F,r_right,(199.60,101.475),r_left)
    tr(ref,B,r_left,at('U18',5))
    tr('GND',B,at('U18',4),(201.8125,102.4125),hole('GND',(202.35,102.95),.60),width=.20)
    # Keep C27 and U18 on the same face. Split the incoming power at the
    # bypass land, with a dedicated via from the other land to the GND planes.
    tr('GND',B,at('C27',2),hole('GND',(199.13,97.78),.60),width=.25)
    c27=hole('PI5V_C',(197.18,98.72),.60)
    tr('PI5V_C',F,(197.725,98.0),(197.18,98.545),c27,width=.23)
    tr('PI5V_C',B,c27,at('C27',1),(198.17,99.05),(197.5875,99.6325),at('U18',8),width=.23)

    # Local logic and decoupling on the outer layers.
    tr('GND',B,at('U19',3),(199.6625,93.7375),hole('GND',(200.15,93.25)),width=.22)
    ground('C28',2,(205.825,95.025))
    p19=hole('PI5V_C',(202.0,96.99))
    c28=hole('PI5V_C',(205.825,96.575))
    tr('PI5V_C',B,at('U19',5),(201.9375,96.9275),p19,width=.23)
    tr('PI5V_C',B,at('C28',1),c28,width=.23)
    tr('PI5V_C',F,p19,(202.415,96.575),c28,width=.23)
    tr('PI5V_C',F,p19,(202.0,101.625),(201.675,101.95),width=.23)

    cmp_ok='C_12V_CMP_OK'
    tr(cmp_ok,B,at('U18',1),(201.365,100.225),(201.14,100.0),
       (201.14,97.34),(199.9,96.1),at('U19',1))
    present='C_12V_REF_PRESENT'
    present_low=hole(present,(200.43,98.97))
    present_high=hole(present,(201.03,95.15))
    tr(present,B,at('U18',7),(198.525,100.875),present_low)
    tr(present,F,present_low,(201.08,98.32),(201.08,95.20),present_high)
    tr(present,B,present_high,at('U19',2))


    tr('GND',F,at('U7',7),(196.335,90.85),
       hole('GND',(196.76,90.425)),width=.20)
    sense='C_FAST_SENSE_12V'
    sink=hole(sense,(200.25,101.525))
    s_top=hole(sense,(196.91,91.50),.60)
    s_bottom=hole(sense,(196.5,96.15))
    tr(sense,F,at('U7',6),s_top)
    tr(sense,B,s_top,(196.47,91.94),(196.47,96.12),s_bottom)
    tr(sense,F,s_bottom,(196.50,99.53),(198.18,101.21),(198.18,102.47),
       (198.60,102.89),(199.70,102.89),(200.25,102.34),sink)
    tr(sense,B,at('U18',3),sink)
    tr(sense,B,sink,(200.25,102.825),at('R44',1))
    tr('GND',B,at('R44',2),(201.3,105.8),hole('GND',(200.8,106.3)),width=.22)



    check='C_12V_REF_CHECK'
    check_via=hole(check,(196.48,101.525),.60)
    tr(check,B,at('U18',6),check_via)
    cross=hole(check,(196.70,102.95),.60)
    resume=hole(check,(197.24,104.33))
    tr(check,F,check_via,(196.48,102.73),cross)
    tr(check,B,cross,(196.70,103.79),resume)
    tr(check,F,resume,(197.24,106.085),at('R63',2))
    tr(check,F,at('R63',2),(197.975,106.825),at('R64',1))
    tr('GND',F,at('R64',2),(199.725,106.925),hole('GND',(200.15,107.35)),width=.22)
    tr('PI5V_C',F,at('R63',1),(196.5,114.85),p20,width=.23)

    ok='C_FAST_OK_12V'
    j_low=hole(ok,(202.0,93.31))
    j_high=hole(ok,(191.30,87.65))
    tr(ok,B,at('U19',4),(201.9375,93.3725),j_low)
    tr(ok,F,j_low,(202.0,92.50),(198.12,88.62),(191.92,88.62),(191.30,88.0),j_high)
    tr(ok,B,j_high,(191.30,86.8),(191.50,86.6),(191.50,84.76),(191.25,84.51))


def mark_monitor(board):
    front, back = pcb.F_SilkS, pcb.B_SilkS
    for name, position, layer in (
        ('12V MON', (207.1,104.1), front),
        ('U18', (204.75,100.2), back),
        ('U19', (200.8,91.98), back),
        ('U20', (199,115.25), back),
        ('C25', (192.35,111.5), back),
        ('C26', (202.35,107.85), back),
        ('C27', (195.10,97.78), back),
        ('C28', (207.05,95.8), back),
        ('R44', (203.05,104.05), back),
        ('R60', (197.55,105.38), front),
        ('R61', (197.35,103.7), back),
        ('R62', (193.8,103.65), back),
        ('R63', (194.4,107.65), front),
        ('R64', (198.9,108.0), front),
    ):
        graphic = pcb.PCB_TEXT(board)
        graphic.SetText(name)
        graphic.SetLayer(layer)
        graphic.SetMirrored(layer == back)
        graphic.SetTextSize(vector(.8,.8))
        graphic.SetTextThickness(pcb.FromMM(.12))
        graphic.SetPosition(vector(*position))
        board.Add(graphic)


def route_release_gate(board, libraries, element, nets):
    front, back = pcb.F_Cu, pcb.B_Cu
    old = board.FindFootprintByReference('U13')
    assert xy(old.GetPosition()) == (200., 77.) and not old.IsFlipped()
    reference = old.Reference()
    ref_pos, ref_size, ref_thickness = reference.GetPosition(), reference.GetTextSize(), reference.GetTextThickness()
    board.Delete(old)
    pcb_part(board, libraries, element, (200., 77., 0, False))
    gate = board.FindFootprintByReference('U13')
    gate.Reference().SetPosition(ref_pos)
    gate.Reference().SetTextSize(ref_size)
    gate.Reference().SetTextThickness(ref_thickness)
    gate.Reference().SetVisible(True)
    pin_nets = {'1': 'C_FAST_RAILS_OK', '2': 'GND', '3': 'PI5V_C',
                '4': 'C_FAST_RELEASE', '5': 'PI5V_C', '6': 'C_RESTART_OK'}
    for pin, net in pin_nets.items():
        gate.FindPadByNumber(pin).SetNet(nets[net])

    superseded = {
        ('GND', front): {(198.8625,77.95), (197.78,77.95)},
        ('C_RESTART_OK', front): {(198.8625,77.), (198.1,77.), (197.49,76.39)},
        ('PI5V_C', front): {(201.1375,76.05), (202.524999,76.05), (202.525,76.05)},
    }
    for item in list(board.GetTracks()):
        a, b = xy(item.GetStart()), xy(item.GetEnd())
        name, layer = item.GetNetname(), item.GetLayer()
        if ({a, b} & superseded.get((name, layer), set())
                or name == 'C_RESTART_OK' and (200.,77.) in (a,b)
                or isinstance(item,pcb.PCB_VIA) and name == 'C_RESTART_OK' and a == (197.49,74.39)):
            board.Delete(item)

    def route(net, layer, *points):
        track(board, nets[net], layer, .18, *points)

    def via(net, point):
        item = pcb.PCB_VIA(board)
        item.SetViaType(pcb.VIATYPE_THROUGH)
        item.SetLayerPair(front, back)
        item.SetPosition(vector(*point))
        item.SetWidth(pcb.FromMM(.60))
        item.SetDrill(pcb.FromMM(.30))
        item.SetNet(nets[net])
        board.Add(item)

    route('GND', front, (198.8625,77.), (197.78,77.))
    via('GND', (197.78,77.))
    route('C_RESTART_OK', back, (197.49,74.39), (198.495,75.395), (201.605,75.395))
    route('C_RESTART_OK', front, (201.1375,76.05), (201.1375,75.1))
    via('C_RESTART_OK', (201.1375,75.1))
    route('C_RESTART_OK', back, (201.1375,75.1), (201.31,75.1), (201.605,75.395))
    route('PI5V_C', front, (202.525,74.85), (202.525,76.05), (204.,77.525))
    route('PI5V_C', front, (201.1375,77.), (202.525,77.), (203.05,77.525), (204.,77.525))
    route('PI5V_C', front, (198.8625,77.95), (198.8625,78.2375), (198.,79.1))
    via('PI5V_C', (198.,79.1))
    route('PI5V_C', back, (198.,79.1), (195.58,79.1))


def shorten_perst_probe(board):
    front, back = pcb.F_Cu, pcb.B_Cu
    net = 'C_PERST_N'
    probe = board.FindFootprintByReference('TP5')
    start = (front, xy(probe.FindPadByNumber('1').GetPosition()))
    stub_end = (front, (195.5, 142.5))
    socket_feed = (188.25, 142.5)
    feed_via = (195.15, 142.5)
    new_probe = (198.0, 145.0)
    new_tap = (199.8, 143.33)
    assert start == (front, (162.0, 106.0))

    neighbors = defaultdict(lambda: defaultdict(list))
    for item in board.GetTracks():
        if item.GetNetname() != net:
            continue
        layer = item.GetLayer()
        a, b = (layer, xy(item.GetStart())), (layer, xy(item.GetEnd()))
        if isinstance(item, pcb.PCB_VIA):
            assert item.TopLayer() == front and item.BottomLayer() == back
            b = (back, a[1])
        neighbors[a][b].append(item)
        neighbors[b][a].append(item)

    # TP5 is a leaf. Follow its old branch up to the segment containing the
    # middle of the socket feed via. Keep the copper from that via to A11.
    removed = []
    previous, point = None, start
    seen = set()
    while point != stub_end:
        assert point not in seen, point
        seen.add(point)
        next_point, = set(neighbors[point]) - {previous}
        removed.extend(neighbors[point][next_point])
        previous, point = point, next_point
    shared, = neighbors[stub_end][(front, socket_feed)]
    assert socket_feed[0] < feed_via[0] < stub_end[1][0]
    assert socket_feed[1] == feed_via[1] == stub_end[1][1]
    assert (back, feed_via) in neighbors[front, feed_via]
    assert len(neighbors[front, new_tap]) == 3
    assert sum(isinstance(item, pcb.PCB_VIA) for item in removed) == 2
    signal = shared.GetNet()
    feed_width = pcb.ToMM(shared.GetWidth())

    for item in [*removed, shared]:
        board.Delete(item)
    track(board, signal, front, feed_width, socket_feed, feed_via)
    probe.SetPosition(vector(*new_probe))
    probe.Reference().SetPosition(vector(198.0, 146.8))
    track(board, signal, front, .20, new_probe, (198.13, 145.0), new_tap)


def route_supervisor_drive(board, elements, nets):
    # U5/U6 and their passive layouts share the same geometry with this offset.
    for sup, pull, supply, dx, dy in (
        ('U5', 'R22', 'C_3V3', 0, 0),
        ('U6', 'R27', 'M_3V3', -91, -3.5),
    ):
        def offset(x, y):
            return round(x + dx, 6), round(y + dy, 6)

        removed = {
            frozenset((offset(196.6, 159.25), offset(195.65, 159.25))),
            frozenset((offset(192.975, 159.68), offset(192.1, 160.555))),
            frozenset((offset(192.1, 160.555), offset(192.1, 162.0))),
        }
        ground_via = offset(195.65, 159.25)
        deleted = 0
        for item in list(board.GetTracks()):
            if isinstance(item, pcb.PCB_VIA):
                if item.GetNetname() == 'GND' and xy(item.GetPosition()) == ground_via:
                    board.Delete(item)
                    deleted += 1
            elif item.GetLayer() == pcb.F_Cu and frozenset(map(xy, (item.GetStart(), item.GetEnd()))) in removed:
                board.Delete(item)
                deleted += 1
        assert deleted == 4, (sup, deleted)
        dvcc, vcc = (pad(board, sup, number) for number in (3, 4))
        dvcc.SetNet(nets[supply])
        track(board, nets[supply], pcb.F_Cu, .20, xy(dvcc.GetPosition()), xy(vcc.GetPosition()))

        set_metadata(board.FindFootprintByReference(pull), elements[pull])
        pull_pin = pad(board, pull, 1)
        pull_pin.SetNet(nets['GND'])
        attach = offset(191.8, 159.68)
        track(board, nets['GND'], pcb.F_Cu, .20, xy(pull_pin.GetPosition()), attach)
        via = pcb.PCB_VIA(board)
        via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetPosition(vector(*attach))
        via.SetWidth(pcb.FromMM(.60))
        via.SetDrill(pcb.FromMM(.30))
        via.SetNet(nets['GND'])
        board.Add(via)


def route_host_supervisor(board, libraries, elements, nets):
    front, back = pcb.F_Cu, pcb.B_Cu
    for ref, position in HOST_PLACEMENT.items():
        pcb_part(board, libraries, elements[ref], position)

    def at(ref, number):
        return xy(pad(board, ref, number).GetPosition())

    def route(name, layer, *points):
        track(board, nets[name], layer, .20, *points)

    def via(name, point):
        item = pcb.PCB_VIA(board)
        item.SetViaType(pcb.VIATYPE_THROUGH)
        item.SetLayerPair(front, back)
        item.SetPosition(vector(*point))
        item.SetWidth(pcb.FromMM(.60))
        item.SetDrill(pcb.FromMM(.30))
        item.SetNet(nets[name])
        board.Add(item)

    supply, enable = 'PI5V_C', HOST_SENSE_ENABLE
    for ref, wiring in (
        ('U21', {1: enable, 2: supply, 3: 'GND',
                 4: 'unconnected-(U21-MR_N-Pad4)', 5: 'unconnected-(U21-CT-Pad5)'}),
        ('C29', {1: supply, 2: 'GND'}),
        ('R65', {1: enable, 2: 'GND'}),
        ('U7', {1: enable, 4: enable, 10: enable}),
    ):
        for pin, name in wiring.items():
            pad(board, ref, pin).SetNet(nets[name])

    # Replace only the shared FFC supply branches at U7. Reuse existing supply past x=196.30.
    links = (
        (at('U7', 1), at('U7', 14)), (at('U7', 1), (196.3, 94.75)),
        (at('U7', 4), (194.25, 92.8)), ((194.25, 92.8), (193.95, 93.1)),
        ((193.95, 93.1), (193.95, 94.75)), (at('U7', 10), (192.3, 92.15)),
        ((192.3, 92.15), (192.6, 92.45)), ((192.6, 92.45), (192.6, 94.75)),
        ((196.3, 94.75), (197.725, 96.175)), ((197.725, 96.175), (197.725, 98)),
    )
    removed = {frozenset(pair) for pair in links}
    for item in list(board.GetTracks()):
        if isinstance(item, pcb.PCB_VIA) or item.GetLayer() != front or item.GetNetname() != supply:
            continue
        ends = frozenset(map(xy, (item.GetStart(), item.GetEnd())))
        if ends in removed:
            board.Delete(item)
            removed.remove(ends)
    assert not removed, removed
    local_supply = (193.27, 95.95)
    route(supply, front, at('U7', 14), (192.87, 94.75), (193.27, 95.15), local_supply)
    via(supply, local_supply)
    route(supply, back, local_supply, at('U21', 2), (194.70, 95.95),
          (195.04, 96.29), (195.04, 98.185), at('C29', 1))
    route(supply, front, local_supply, (193.57, 96.25), (195.5, 96.25),
          (196.33, 95.42), (197.025, 95.42), (197.725, 96.12), (197.725, 97.0))

    # Each SEL escape has one via. All three join the same push-pull output.
    select1, select2, select3 = (195.52, 95.25), (193.95, 93.15), (191.25, 92.15)
    route(enable, front, at('U7', 1), (195.8625, 94.9075), select1)
    route(enable, front, at('U7', 4), (194.30, 92.8), select2)
    route(enable, front, at('U7', 10), select3)
    for point in (select1, select2, select3):
        via(enable, point)
    route(enable, back, at('U21', 1), (195.27, 95), select1)
    route(enable, back, at('U21', 1), (194.0375, 93.2375), select2)
    route(enable, back, select3, (191.25, 92.55), (191.85, 93.15), select2)
    route(enable, back, at('R65', 1), (194.075, 93.025), select2)

    ground = 'GND'
    for ref, number, end in (('R65', 2, (192.425, 91.25)),
                             ('U21', 3, (194.0375, 97.65))):
        route(ground, back, at(ref, number), end)
        via(ground, end)
    route(ground, back, at('C29', 2), (193.85, 99.975), (193.6, 99.725))
    via(ground, (193.6, 99.725))
    for ref, position in (('U21', (189.9, 95.8)), ('C29', (193.35, 98.85)), ('R65', (193.25, 90.85))):
        field = board.FindFootprintByReference(ref).Reference()
        field.SetPosition(vector(*position))
        field.SetTextSize(vector(.8, .8))
        field.SetTextThickness(pcb.FromMM(.12))
        field.SetVisible(True)
    for graphic in board.GetDrawings():
        if isinstance(graphic, pcb.PCB_TEXT) and graphic.GetLayer() == pcb.B_SilkS and graphic.GetText() == 'C27':
            graphic.SetPosition(vector(197.85, 97.25))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--netlist',type=Path,required=True)
    parser.add_argument('--footprints',type=Path,required=True)
    args=parser.parse_args()
    source=BASELINE/f'{PROJECT}.kicad_pcb'
    target=args.output/f'{PROJECT}.kicad_pcb'
    assert source.resolve() != target.resolve()
    manager=pcb.GetSettingsManager()
    manager.LoadProject(str(target.with_suffix('.kicad_pro').resolve()))
    board=pcb.LoadBoard(str(source))
    board.SetFileName(str(target.resolve()))
    xml=ElementTree.parse(args.netlist)
    elements={item.get('ref'):item for item in xml.findall('./components/comp')}
    for ref, coordinates in XY_PLACEMENT.items():
        previous=board.FindFootprintByReference(ref)
        if previous is not None:
            board.Delete(previous)
        pcb_part(board,args.footprints,elements[ref],coordinates)
    for ref in (*SENSE_RESISTORS, *MINI_RAIL_RESISTORS, 'R39', 'R40'):
        set_metadata(board.FindFootprintByReference(ref),elements[ref])

    nets={name:net for name,net in board.GetNetsByName().items()}
    for node in xml.findall('./nets/net'):
        name=node.get('name')
        if name not in nets:
            nets[name]=pcb.NETINFO_ITEM(board,name)
            board.Add(nets[name])
        for vertex in node.findall('node'):
            ref=vertex.get('ref')
            if ref in XY_PLACEMENT or ref in ('R40','U8'):
                pad(board,ref,vertex.get('pin')).SetNet(nets[name])

    remove_replaced_segments(board)
    for graphic in board.GetDrawings():
        if isinstance(graphic,pcb.PCB_TEXT) and 'B1.9' in graphic.GetText():
            graphic.SetText(graphic.GetText().replace('B1.9',REVISION))
    board.GetTitleBlock().SetRevision(REVISION)
    route_monitor(board,nets)
    mark_monitor(board)
    route_release_gate(board,args.footprints,elements['U13'],nets)
    shorten_perst_probe(board)
    route_supervisor_drive(board, elements, nets)
    route_host_supervisor(board, args.footprints, elements, nets)
    revise_silkscreen(board, 'b1')
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(target),board)


if __name__=='__main__':
    main()
