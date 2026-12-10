"""Read the A3/B1 routing and estimate straight-pair impedance and probe-window effects."""

import argparse
from collections import defaultdict, deque
import json
from math import log10, sqrt
from pathlib import Path

from audit_card_environment import p as pcb, polyset, positive_copper, short, xy
from card_stack_display import read_stack
from check_a3_pcie_routing import PAIRS as A3_PCIE
from check_b1_refclk_probe import WINDOWS
import numpy as np
from scipy.constants import epsilon_0, speed_of_light
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely import LineString, union_all


ROOT = Path(__file__).resolve().parents[1]
A3_PCB = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
B1_PCB = ROOT / 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb'
JLC = B1_PCB.parent / 'jlc-primary-sources'
TARGETS = {100: (.125, .200), 90: (.143, .150)}
REGISTRATION_MM = .05


def trace_geometry(path, card):
    stack = read_stack(path, card=card)
    rows = {row['name']: row for row in stack['rows']}
    reference = dict(zip(('F.Cu','B.Cu'), stack['ground_layers']))
    return stack, rows, reference, pcb.LoadBoard(str(path))


def measure(path, pairs, card):
    stack, rows, reference, board = trace_geometry(path, card)
    tracks, vias = defaultdict(lambda: defaultdict(list)), defaultdict(list)
    nets = {net for _, p, n in pairs for net in (p,n)}
    for item in board.GetTracks():
        net = short(item)
        if net not in nets:
            continue
        if item.Type() == pcb.PCB_VIA_T:
            vias[net].append(xy(item.GetPosition()))
        else:
            assert item.Type() == pcb.PCB_TRACE_T and item.GetLayerName() in reference
            tracks[net][item.GetLayerName()].append(item)
    pair_data = {}
    for (name, a, b), target in pairs.items():
        width, gap = TARGETS[target]
        assert tracks[a].keys() == tracks[b].keys()
        layers = {}
        for layer in reference:
            if layer not in tracks[a]:
                continue
            pt, nt = tracks[a][layer], tracks[b][layer]
            assert all(pcb.ToMM(t.GetWidth()) == width for t in [*pt,*nt]), name
            copper = [union_all([positive_copper(t, board.GetLayerID(layer)) for t in leg])
                      for leg in (pt,nt)]
            lengths = [sum(pcb.ToMM(t.GetLength()) for t in leg) for leg in (pt,nt)]
            layers[layer] = {'length_mm_P_N': [round(length,6) for length in lengths],
                             'min_track_edge_gap_mm': round(copper[0].distance(copper[1]),6),
                             'reference': reference[layer]}
        lengths = [sum(data['length_mm_P_N'][i] for data in layers.values()) for i in (0,1)]
        pair_data[name] = {'target_ohms': target, 'artwork_width_mm': width, 'design_gap_mm': gap,
                           'measured_layers': layers, 'via_count_P_N': [len(vias[a]),len(vias[b])],
                           'total_track_length_difference_mm': round(abs(lengths[0]-lengths[1]),6)}
    outer = {}
    dielectric = ('dielectric 1',f'dielectric {stack["layer_count"]-1}')
    for layer, row_name in zip(reference,dielectric):
        outer[layer] = {
            'reference': reference[layer],
            'dielectric_mm': rows[row_name]['thickness_mm'],
            'Dk': rows[row_name]['Dk'],
            'outer_copper_mm': rows[layer]['thickness_mm'],
            'stored_mask_mm': rows[layer[0]+'.Mask']['thickness_mm'],
        }
    result = {'outer_section':outer, 'pairs':pair_data}
    if card:
        result['usb_connector_paths'] = usb_connector_paths(board, tracks, vias)
    else:
        result['refclk_windows'] = probe_geometry(board, reference)
    return result


def usb_connector_paths(board, tracks, vias):
    """Measure each active connector pin to its series resistor through the branch."""
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}
    result = {}
    for net, suffix, resistor in (('USB_DP_PORT','6','R44'), ('USB_DM_PORT','7','R45')):
        edges = defaultdict(list)
        for layer, items in tracks[net].items():
            for item in items:
                start = (layer,xy(item.GetStart()))
                end = (layer,xy(item.GetEnd()))
                span = pcb.ToMM(item.GetLength())
                edges[start].append((end,span,0))
                edges[end].append((start,span,0))
        for point in vias[net]:
            top, bottom = ('F.Cu',point), ('B.Cu',point)
            edges[top].append((bottom,0,1))
            edges[bottom].append((top,0,1))
        sink_pad = next(pad for pad in footprints[resistor].Pads() if pad.GetNumber() == '1')
        sinks = {('F.Cu' if layer == pcb.F_Cu else 'B.Cu',xy(sink_pad.GetPosition()))
                 for layer in (pcb.F_Cu,pcb.B_Cu) if sink_pad.IsOnLayer(layer)}
        assert len(sinks) == 1, resistor
        assert sum(len(items) for items in edges.values()) == 2*(len(edges)-1), net
        for pin in ('A'+suffix,'B'+suffix):
            source_pad = next(pad for pad in footprints['J3'].Pads() if pad.GetNumber() == pin)
            assert source_pad.IsOnLayer(pcb.F_Cu)
            start = ('F.Cu',xy(source_pad.GetPosition()))
            queue, seen = deque([(start,0.,0.,0)]), {start}
            while queue:
                node, front, back, transitions = queue.popleft()
                if node in sinks:
                    result[pin] = {'to':resistor+'.1','front_mm':round(front,6),'back_mm':round(back,6),
                                   'planar_total_mm':round(front+back,6),'through_vias':transitions}
                    break
                for end, span, via in edges[node]:
                    if end not in seen:
                        seen.add(end)
                        queue.append((end,front+(span if node[0]=='F.Cu' else 0),
                                      back+(span if node[0]=='B.Cu' else 0),transitions+via))
            assert pin in result, (net,pin)
    return result


def probe_geometry(board, reference):
    windows = {}
    for mode, net, point, layer, mask in WINDOWS:
        contacts = [d for d in board.GetDrawings()
                    if d.GetLayer() == mask and d.GetShape() == pcb.SHAPE_T_RECT and d.IsFilled()
                    and abs((xy(d.GetStart())[0]+xy(d.GetEnd())[0])/2-point[0]) < 1e-6
                    and abs((xy(d.GetStart())[1]+xy(d.GetEnd())[1])/2-point[1]) < 1e-6]
        assert len(contacts) == 1, net
        opening = contacts[0]
        x1,y1 = xy(opening.GetStart())
        x2,y2 = xy(opening.GetEnd())
        across,along = (abs(x2-x1),abs(y2-y1)) if mode == 'Mini' else (abs(y2-y1),abs(x2-x1))
        assert abs(across-.20) <= 2e-6 and abs(along-.80) <= 2e-6, (mode, net, across, along)
        axis = ((point[0],point[1]-along/2),(point[0],point[1]+along/2)) if mode == 'Mini' else (
                (point[0]-along/2,point[1]),(point[0]+along/2,point[1]))
        layer_name = board.GetLayerName(layer)
        plane_layer = board.GetLayerID(reference[layer_name])
        plane = union_all([polyset(zone.GetFilledPolysList(plane_layer)) for zone in board.Zones()
                           if zone.GetNetname() == 'GND' and not zone.GetIsRuleArea()
                           and zone.IsOnLayer(plane_layer)])
        section = LineString(axis)
        assert plane.covers(section.buffer(.0625))
        actual = [item for item in board.GetTracks() if short(item) == net and item.Type() == pcb.PCB_TRACE_T
                  and item.GetLayer() == layer and LineString((xy(item.GetStart()),xy(item.GetEnd()))).covers(section)]
        assert len(actual) == 1 and pcb.ToMM(actual[0].GetWidth()) == .125, net
        windows.setdefault(mode,{'layer':layer_name,'reference':reference[layer_name],
                                'window_mm':[round(across,6),round(along,6)],'centers_mm':{}})
        windows[mode]['centers_mm'][net] = point
    for mode, result in windows.items():
        pts = list(result['centers_mm'].values())
        pitch = np.linalg.norm(np.subtract(*pts))
        width, gap = TARGETS[100]
        assert abs(pitch-width-gap) < 1e-7
        result.update(pitch_mm=round(pitch,6),
                      mask_web_mm=round(pitch-result['window_mm'][0],6),
                      nominal_trace_edge_to_window_edge_mm=round((result['window_mm'][0]-width)/2,6),
                      registration_case_mask_on_trace_mm=round(
                          max(0.,REGISTRATION_MM-(result['window_mm'][0]-width)/2),6))
    return windows


def cross_section(h, width, gap, copper, dk, roof, film, mask_dk, taper, *, step=.002, extent=7,
                  window=None):
    """Solve the differential 2D capacitance by energy, with and without dielectric.

    The (+0.5, -0.5) drive defines capacitance directly between the traces
    at one volt differential. The lower plane and remote box walls are at 0 V.
    The two solves use an identical copper grid.
    """
    right = round(extent*h/step)
    x = np.arange(-right,right+1)*step
    y = np.arange(round((extent*h+h+copper)/step)+1)*step
    xx, yy = np.meshgrid(x,y)
    center = (width+gap)/2
    lower, upper = h, h+copper
    actual_width = width-taper*np.clip((yy-lower)/(upper-lower),0,1)
    horizontal = np.abs(np.abs(xx)-center)
    trace = (horizontal <= actual_width/2+1e-10) & (yy >= lower-1e-10) & (yy <= upper+1e-10)
    potential = .5*np.sign(xx)*trace
    fixed = trace.copy()
    fixed[[0,-1],:] = True
    fixed[:,[0,-1]] = True
    substrate = yy < lower-1e-10
    above = yy >= lower-1e-10
    film_cells = above & (yy <= lower+film+1e-10)
    coat = above & (yy <= upper+roof+1e-10) & (horizontal <= actual_width/2+roof+1e-10)
    mask = film_cells|coat
    if window:
        mask &= horizontal >= window/2-1e-10
    dielectric = np.where(substrate,dk,np.where(mask,mask_dk,1.0))

    idx = np.arange(fixed.size).reshape(fixed.shape)
    a = np.r_[idx[:-1,:].ravel(),idx[:,:-1].ravel()]
    b = np.r_[idx[1:,:].ravel(),idx[:,1:].ravel()]
    i, j = np.r_[a,b,a,b], np.r_[a,b,b,a]
    interior = ~fixed.ravel()
    values = []
    for eps in (np.ones_like(dielectric),dielectric):
        flat = eps.ravel()
        coupling = 2*flat[a]*flat[b]/(flat[a]+flat[b])
        coeff = np.r_[coupling,coupling,-coupling,-coupling]
        system = coo_matrix((coeff,(i,j)),shape=(idx.size,idx.size)).tocsr()
        volts = potential.ravel().copy()
        volts[interior] = spsolve(system[interior,:][:,interior],-(system@volts)[interior])
        values.append(epsilon_0*np.sum(coupling*(volts[a]-volts[b])**2))
    c0, c = values
    return {'Zdiff_ohms':float(1/(speed_of_light*sqrt(c*c0))),
            'delay_ps_per_mm':sqrt(c/c0)/speed_of_light*1e9}


def atlas(section, target):
    """Check stored geometry against JLC's saved coated reference and bracket process sensitivity."""
    width,gap = TARGETS[target]
    lookup = f'data{target}_{round(width*1000)}_{round(gap*1000)}.json'
    data = json.loads((JLC/lookup).read_bytes())
    request = data['request']['impedance_calc_arg']
    official = data['response']['impedance_calc_result']
    assert official['dResultValid'] == 1
    assert (request['H1']*.0254,request['Er1']) == (section['dielectric_mm'],section['Dk'])
    assert abs(request['W1']*.0254-width) < 1e-9 and abs(request['S1']*.0254-gap) < 1e-9
    taper = (request['W1']-request['W2'])*.0254
    roi = {'h':section['dielectric_mm'],'width':width,'gap':gap,
           'copper':section['outer_copper_mm'],'dk':section['Dk'],
           'roof':section['stored_mask_mm'],'film':request['C3']*.0254,
           'mask_dk':request['CEr'],'taper':taper}
    native = cross_section(**roi,step=.00125)
    coarse = cross_section(**roi,step=.0015)
    box_default = cross_section(**roi)
    box_wider = cross_section(**roi,extent=9)
    mesh_delta = abs(native['Zdiff_ohms']-coarse['Zdiff_ohms'])
    box_delta = abs(box_default['Zdiff_ohms']-box_wider['Zdiff_ohms'])
    reference = cross_section(**(roi | {'copper':request['T1']*.0254,'roof':request['C2']*.0254}),step=.0015)
    case = {}
    for label, adjustments in {
        'thin_low_Dk_narrow':{'h':.090,'dk':3.90,'width':width-.010,'gap':gap+.010,'copper':.028},
        'thick_low_Dk_narrow':{'h':.110,'dk':3.90,'width':width-.010,'gap':gap+.010,'copper':.028},
        'thin_high_Dk_wide':{'h':.090,'dk':4.30,'width':width+.010,'gap':gap-.010,'copper':.041},
        'thick_high_Dk_wide':{'h':.110,'dk':4.30,'width':width+.010,'gap':gap-.010,'copper':.041},
    }.items():
        case[label] = cross_section(**(roi | adjustments)) | {'input':roi | adjustments}
    result = {'model_input':roi,'native_nominal_2D':native,'native_coarse_2D':coarse,
              'manufacturer_profile_2D':reference,'JLC_saved_SI9000_ohms':official['dImpedance'],
              'mesh_delta_ohms':mesh_delta,'box_delta_ohms':box_delta,
              'process_sensitivity_cases':case,
              'requested_tolerance_ohms':[round(target*.9),round(target*1.1)]}
    assert mesh_delta < 1.5, (target,native,coarse)
    assert box_delta < 1.0, (target,box_default,box_wider)
    assert abs(reference['Zdiff_ohms']-official['dImpedance']) < 3.0
    if target == 100:
        uncovered = cross_section(**roi,window=.200,step=.00125)
        completely_bare = cross_section(**(roi | {'mask_dk':1}),step=.00125)
        result['probe_window_2D'] = {'local_opening':uncovered,'fully_uncoated_comparison':completely_bare}
        assert native['Zdiff_ohms'] < uncovered['Zdiff_ohms'] < completely_bare['Zdiff_ohms']
    return result


def section_reflection(normal, window, length):
    """Symmetric short lossless section, terminated in the coated line at both ends."""
    z, q = normal['Zdiff_ohms'], window['Zdiff_ohms']
    delay = window['delay_ps_per_mm'] * length * 1e-12
    result = {}
    for f in (.1,1.25,2.5,5):
        phase = 2*np.pi*f*1e9*delay
        gamma = (q*q-z*z)*1j*np.sin(phase) / (2*z*q*np.cos(phase)+1j*(q*q+z*z)*np.sin(phase))
        result[str(f)] = round(20*log10(abs(gamma)),3)
    return result


def run(output):
    a3 = {(name,name+'_P',name+'_N'):100 for name in A3_PCIE}
    a3.update({('USB at port','USB_DP_PORT','USB_DM_PORT'):90,('USB at bridge','USB_DP','USB_DM'):90})
    b1 = {(name,name+'_P',name+'_N'):target for name, target in (
        ('M_HOST_TX',100),('M_HOST_RX',100),('M_CLK',100),('C_HOST_TX',90),('C_HOST_RX',90),('C_CLK',100),('M_USB',90))}
    a3_report,b1_report = measure(A3_PCB,a3,True),measure(B1_PCB,b1,False)
    sections = [tuple(row[k] for k in ('dielectric_mm','Dk','outer_copper_mm','stored_mask_mm'))
                for report in (a3_report,b1_report) for row in report['outer_section'].values()]
    assert len(set(sections)) == 1
    case = {str(target):atlas(a3_report['outer_section']['F.Cu'],target) for target in TARGETS}
    ref = case['100']
    for window in b1_report['refclk_windows'].values():
        window['open_section_model_s11_dB_vs_coated'] = section_reflection(
            ref['native_nominal_2D'],ref['probe_window_2D']['local_opening'],window['window_mm'][1])
    report = {'scope':'Straight symmetric 2D cross sections. Allows comparing stackup and unprobed mask windows. '
                      'Launches, active probes, loss, via delay and actual process tolerances require measurement.',
              'A3':a3_report,'B1.2':b1_report,'cross_sections':case}
    output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(parser.parse_args().output)
