"""Confirm the B1.10 connector paths and their adjacent copper from the shipped CAM."""

from collections import Counter, defaultdict
from math import dist
from xml.etree import ElementTree

from audit_card_environment import p as pcb, polygon_parts, positive_copper, short, xy
from check_b1_refclk_probe import WINDOWS
from gerbonara.graphic_objects import Flash, Line, Region
from gerbonara.utils import MM, Tag
from shapely import union_all
from shapely.geometry import LineString, Point, Polygon, box


ROUTES = (
    ('M_HOST_TX', 'JH1', ('10','11'), 'JM1', ('33','31'), .125, .20, 'PCIE100'),
    ('M_HOST_RX', 'JH1', ('7','8'), 'JM1', ('25','23'), .125, .20, 'PCIE100'),
    ('M_CLK', 'JH1', ('4','5'), 'JM1', ('13','11'), .125, .20, 'REFCLK100'),
    ('C_HOST_TX', 'JH2', ('10','11'), 'JC1', ('B14','B15'), .143, .15, 'PCIE90'),
    ('C_HOST_RX', 'JH2', ('7','8'), 'JC1', ('A16','A17'), .143, .15, 'PCIE90'),
    ('C_CLK', 'JH2', ('4','5'), 'JC1', ('A13','A14'), .125, .20, 'REFCLK100'),
    ('M_USB', 'JU1', ('3','2'), 'JM1', ('38','36'), .143, .15, 'PCIE90'),
)
REF = {pcb.F_Cu: pcb.In1_Cu, pcb.B_Cu: pcb.In2_Cu}
IPC_UNIT_MM = .00254  # 0.0001 inch


def ipc_position(x, y):
    return round(x / IPC_UNIT_MM), round(-y / IPC_UNIT_MM)


def via_mask_flags(board, gerbers):
    """Determine the test masks from the routed vias and opening flashes."""
    masks = {layer: {ipc_position(o.x, -o.y) for item in gerbers[name].objects
                     if isinstance(item, Flash) and item.polarity_dark
                     for o in (item.converted(MM),)}
             for layer, name in ((pcb.F_Mask, 'F_Mask'), (pcb.B_Mask, 'B_Mask'))}
    flags = {}
    for via in (item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)):
        pos = ipc_position(*xy(via.GetPosition()))
        front = via.IsTented(pcb.F_Mask)
        back = via.IsTented(pcb.B_Mask)
        assert front == (pos not in masks[pcb.F_Mask]), pos
        assert back == (pos not in masks[pcb.B_Mask]), pos
        assert pos not in flags, pos
        flags[pos] = int(front) + 2 * int(back)
    return flags


def repair_via_masks(raw, output, flags):
    """Replace the uninitialized via mask field in the KiCad 9.0.7 export."""
    lines = raw.read_text(encoding='ascii').splitlines()
    fixed = []
    for line in lines:
        if line.startswith('317') and line[20:26].strip() == 'VIA':
            assert line[71] == 'S', line
            pos = int(line[42:49]), int(line[50:57])
            line = f'{line[:72]}{flags[pos]}'
        fixed.append(line)
    output.write_text('\n'.join(fixed) + '\n', encoding='ascii', newline='\n')


def electrical_test(board, ipc, via_masks):
    """Compare IPC-D-356 test locations and net groups, including the drilled hits."""
    lines = ipc.read_text(encoding='ascii').splitlines()
    assert 'P  UNITS CUST 0' in lines and lines[-1] == '999'
    def key(ref, pin, point):
        return ref, pin, *ipc_position(*xy(point))

    pending = {}
    for item in [*board.GetPads(), *(t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA))]:
        if isinstance(item, pcb.PCB_VIA):
            entry = key('VIA', '', item.GetPosition())
            code, drill = '317', pcb.ToMM(item.GetDrillValue())
            mask = via_masks[entry[2:]]
        else:
            attr = item.GetAttribute()
            if not item.IsOnCopperLayer() and attr != pcb.PAD_ATTRIB_NPTH:
                continue
            entry = key(item.GetParentFootprint().GetReference(), item.GetNumber(), item.GetPosition())
            code = {pcb.PAD_ATTRIB_NPTH:'367', pcb.PAD_ATTRIB_PTH:'317'}.get(attr, '327')
            drill = pcb.ToMM(item.GetDrillSize().x)
            mask = int(not item.IsOnLayer(pcb.F_Mask)) + 2 * int(not item.IsOnLayer(pcb.B_Mask))
        assert entry not in pending, entry
        pending[entry] = (item.GetNetname(), code, round(drill / IPC_UNIT_MM), mask)
    aliases, actual, masks = defaultdict(set), Counter(), Counter()
    for line in lines:
        code = line[:3]
        if code not in ('317','327','367'):
            continue
        entry = (line[20:26].strip(), line[27:31].strip(), int(line[42:49]), int(line[50:57]))
        net, expected_code, tool, mask = pending.pop(entry)
        assert code == expected_code and (not tool or int(line[33:37]) == tool), entry
        assert line[71:] == f'S{mask}', (entry, line[71:])
        alias = line[3:17].strip()
        if net:
            aliases[net].add(alias)
        else:
            assert alias == 'N/C'
        actual[('via' if entry[0] == 'VIA' else {'317':'through_pad','327':'smd_pad','367':'npth'}[code])] += 1
        if entry[0] == 'VIA':
            masks[f'S{mask}'] += 1
    assert not pending, list(pending)[:8]
    assert all(len(group) == 1 for group in aliases.values())
    assert len(aliases) == len(set.union(*aliases.values()))
    return {'records':sum(actual.values()), 'by_type':dict(actual), 'unique_net_groups':len(aliases),
            'via_soldermask_codes_verified_against_gerber':dict(masks)}


def check_refclk_windows(board, gerbers, paths, planes):
    checked = []
    for mode, net, (x,y), outer, mask in WINDOWS:
        dx, dy = (.10,.40) if mode == 'Mini' else (.40,.10)
        window = box(x-dx, y-dy, x+dx, y+dy)
        openings = [Polygon([(MM(value,item.unit), -MM(other,item.unit)) for value,other in item.outline])
                    for item in gerbers[board.GetLayerName(mask).replace('.', '_')].objects
                    if isinstance(item, Region) and item.polarity_dark]
        found = [shape for shape in openings if shape.symmetric_difference(window).area < .000003]
        assert len(found) == 1 and planes[REF[outer]].covers(window)
        trace = paths.geometry(net, outer)
        assert abs(trace.intersection(window).area - .125*.8) < .000001
        checked.append({'signal':net, 'layer':board.GetLayerName(outer), 'center_mm':[x,y],
                        'aperture_mm':[2*dx,2*dy], 'reference_copper_covers_window':True})
    return checked


def verify_channels(board, netlist, gerbers, paths):
    xml = ElementTree.parse(netlist)
    nodes = {net.get('name').rsplit('/',1)[-1]:
             {(node.get('ref'),node.get('pin')) for node in net.findall('node')}
             for net in xml.findall('./nets/net')}
    planes = {layer: paths.reference_copper[layer] for layer in REF.values()}
    assert all(len(polygon_parts(plane)) == 1 for plane in planes.values())
    assert all(len(polygon_parts(paths.planes[layer])) == 1 for layer in planes)
    ground_vias = [via for via in paths.vias if short(via) == 'GND' and all(
        positive_copper(via,layer).intersection(paths.planes[layer]).area > .00001 for layer in planes)]
    registered = {}
    for route, host, host_pins, dut, dut_pins, width, gap, netclass in ROUTES:
        pair = {'netclass':netclass, 'design_width_mm':width, 'design_edge_gap_mm':gap, 'signals':{}}
        track_lengths = []
        for pol, source, target in zip('PN', host_pins, dut_pins):
            name = f'{route}_{pol}'
            a, b = paths.pad(host, source), paths.pad(dut, target)
            assert nodes[name] == {(host,source), (dut,target)} and short(a) == short(b) == name
            assignment = str(board.GetNetsByName()[a.GetNetname()].GetNetClassName())
            assert netclass in assignment.split(','), (name, assignment)
            # A topology check over the real segment and via endpoints.
            layers = defaultdict(list)
            vias = [via for via in paths.vias if short(via) == name]
            graph = defaultdict(set)

            def edge(u, v):
                assert v not in graph[u], (name,u,v)
                graph[u].add(v)
                graph[v].add(u)

            for item in paths.tracks:
                if short(item) != name:
                    continue
                layer = item.GetLayer()
                u, v = xy(item.GetStart()), xy(item.GetEnd())
                assert pcb.ToMM(item.GetWidth()) == width
                edge((layer,u),(layer,v))
                layers[layer].append((u,v))
            for via in vias:
                point = xy(via.GetPosition())
                assert via.TopLayer() == pcb.F_Cu and via.BottomLayer() == pcb.B_Cu
                edge((pcb.F_Cu,point),(pcb.B_Cu,point))
            ends = {node for node, adj in graph.items() if len(adj) == 1}
            assert len(ends) == 2 and max(map(len,graph.values())) == 2
            assert all(sum(node[1] == xy(pad.GetPosition()) and pad.IsOnLayer(node[0]) for node in ends) == 1
                       for pad in (a,b)), (name, ends)
            visited, pending = set(), [next(iter(ends))]
            while pending:
                point = pending.pop()
                visited.add(point)
                pending.extend(graph[point]-visited)
            assert visited == graph.keys()

            routing = {}
            for outer, segments in layers.items():
                ref = REF[outer]
                copper = board.GetLayerName(outer)
                plotted = gerbers[copper.replace('.', '_')]
                normalized = Counter((frozenset((u,v)),width) for u,v in segments)
                actual = Counter((frozenset(((o.x1,-o.y1),(o.x2,-o.y2))),o.aperture.diameter)
                                 for item in plotted.objects if isinstance(item, Line)
                                 and item.attrs.get('.N',('',))[0].rsplit('/',1)[-1] == name
                                 for o in (item.converted(MM),))
                assert actual == normalized, (name,copper)
                center = union_all([LineString(segment) for segment in segments])
                excluded = union_all([Point(xy(pad.GetPosition())).buffer(1.6) for pad in (a,b)
                                      if pad.IsOnLayer(outer)] +
                                     [Point(xy(via.GetPosition())).buffer(.8) for via in vias])
                gaps = center.difference(planes[ref])
                outside = gaps.difference(excluded).length
                assert outside < .0001, (name,copper,outside)
                routing[copper] = {'length_mm':round(center.length,7), 'reference':board.GetLayerName(ref),
                                   'raw_centerline_gap_mm':round(gaps.length,7),
                                   'outside_launch_gap_mm':round(outside,7)}
            return_vias = []
            for via in vias:
                coord = xy(via.GetPosition())
                spacing, ground = min((dist(coord,xy(g.GetPosition())),xy(g.GetPosition())) for g in ground_vias)
                assert spacing < 2.2
                return_vias.append({'signal_mm':coord, 'ground_mm':ground, 'center_spacing_mm':round(spacing,4)})
            length = sum(dist(u,v) for segments in layers.values() for u,v in segments)
            track_lengths.append(length)
            pair['signals'][pol] = {'from':f'{host}.{source}', 'to':f'{dut}.{target}',
                                    'track_length_mm':round(length,7), 'through_signal_vias':return_vias,
                                    'layers':routing}
        skew = abs(track_lengths[0]-track_lengths[1])
        assert skew <= .127 and len(pair['signals']['P']['through_signal_vias']) == len(
            pair['signals']['N']['through_signal_vias'])
        pair['skew_mm'] = round(skew,7)
        registered[route] = pair

    ffc_grounds = {}
    paths.reference_map[pcb.B_Cu] = pcb.In2_Cu
    for connector in ('JH1','JH2'):
        pins = {}
        for pin in ('3','6','9','12'):
            ground = paths.ground_return(paths.pad(connector,pin))['track_path_to_connected_plane_via']
            assert ground and ground['length_mm'] < 1.5
            assert tuple(ground['end_mm']) in {xy(via.GetPosition()) for via in ground_vias}
            pins[pin] = {'length_mm':ground['length_mm'], 'via_mm':ground['end_mm']}
        ffc_grounds[connector] = pins
    for pin in ('A12','A18','B16'):
        pad = paths.pad('JC1',pin)
        assert short(pad) == 'GND'
        assert all(positive_copper(pad,layer).intersection(paths.planes[layer]).area > 1 for layer in planes)
    return {'paths':registered, 'ffc_ground_paths':ffc_grounds,
            'cem_direct_ground_barrels':['A12','A18','B16'],
            'refclk_windows':check_refclk_windows(board,gerbers,paths,planes),
            'launch_exclusions_mm':{'signal_via_radius':.8,'signal_pad_radius':1.6}}


def render_channels(gerbers, output):
    from resvg_py import svg_to_bytes

    bg = '#12212b'
    colors = {'M_HOST_TX':'#fbb176','M_HOST_RX':'#90dac9','M_CLK':'#e9db86','M_USB':'#e492ed',
              'C_HOST_TX':'#fbb176','C_HOST_RX':'#90dac9','C_CLK':'#e9db86'}
    group_columns = []
    for i, (prefix, x, label, annotations) in enumerate((
        ('M',66,'Mini PCIe', (('JU1',104,109.5),('JM1',72,133),('JH1',78,149.3))),
        ('C',160,'CEM x16 / lane 0', (('JC1',185,140.4),('JH2',169,149.1))),
    )):
        primitives = []
        for side in ('F','B'):
            for item in gerbers[f'{side}_Cu'].objects:
                net = item.attrs.get('.N',('',))[0].rsplit('/',1)[-1]
                group = net.rsplit('_',1)[0]
                if not group.startswith(prefix+'_') or group not in colors:
                    continue
                primitives.extend(str(shape.to_svg(fg=colors[group],bg=bg,tag=Tag))
                                  for shape in item.to_primitives(unit=MM))
        # Plot both faces in top-side coordinates so the two via transitions register.
        start = 3+50*i
        captions = ''.join(f'<text x="{ax}" y="{ay}">{name}</text>' for name,ax,ay in annotations)
        group_columns.append(f'<text x="{start}" y="7">{label}</text>'
                             f'<svg x="{start}" y="9" width="44" height="54" viewBox="{x} 107 44 54">'
                             f'<rect x="{x}" y="107" width="44" height="54" fill="{bg}"/>'
                             f'<g transform="scale(1 -1)">{"".join(primitives)}</g>'
                             f'<g fill="#f4f9fa" font-size="1.35">{captions}</g></svg>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 101 71">'
           '<rect width="101" height="71" fill="#e9f0f2"/>'
           '<g fill="#172d38" font-family="sans-serif" font-size="2.7">'
           + ''.join(group_columns)
           + '<text x="3" y="67" font-size="2">B1.10 · TX orange · RX teal · REFCLK yellow · USB purple · two copper faces</text></g></svg>')
    output.write_bytes(svg_to_bytes(svg_string=svg, width=1240))
