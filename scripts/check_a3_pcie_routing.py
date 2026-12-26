"""Inspect the live A3 PCIe tracks and the physical stitching into both GND fills."""

import argparse
from collections import defaultdict
import json
from math import dist
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import polyset, positive_copper, short, xy
from check_a3_pcie_startup import A3_NETS, PROJECTS
from route_card_highspeed import audit_board
from shapely import union_all
from shapely.ops import nearest_points


PAIRS = ('FPGA_TX', 'HOST_RX', 'HOST_TX', 'REFCLK', 'CLK_AC')
SIGNALS = {f'{name}_{side}' for name in PAIRS for side in ('P', 'N')}
SHUNT_PADS = {'REFCLK_P': 'R1.1', 'REFCLK_N': 'R2.1'}
REFCLK_TRACE_GAP_MM = .200
GEOMETRY_TOLERANCE_MM = .000002


def routing_geometry(board):
    segments, signal_vias, ground_vias = defaultdict(list), defaultdict(list), []
    for item in board.GetTracks():
        net = short(item)
        if item.Type() == pcb.PCB_VIA_T:
            via = pcb.Cast_to_PCB_VIA(item)
            if net == 'GND':
                ground_vias.append(via)
            elif net in SIGNALS:
                signal_vias[net].append(via)
        elif net in SIGNALS:
            segments[net].append(item)
    reference_layers = (pcb.In1_Cu, pcb.In6_Cu)
    fills = {
        layer: union_all([polyset(zone.GetFilledPolysList(layer)) for zone in board.Zones()
                          if zone.GetNetname() == 'GND' and not zone.GetIsRuleArea() and zone.IsOnLayer(layer)])
        for layer in reference_layers
    }
    common_ground = {}
    for via in ground_vias:
        contacts = [positive_copper(via, layer).intersection(fills[layer]).area for layer in reference_layers]
        if min(contacts) > 1e-5:
            common_ground[xy(via.GetPosition())] = contacts
    rows, trace_copper = {}, {}
    for net, tracks in sorted(segments.items()):
        layers = sorted({track.GetLayer() for track in tracks})
        lengths = {board.GetLayerName(layer): round(sum(pcb.ToMM(t.GetLength()) for t in tracks if t.GetLayer() == layer), 6)
                   for layer in layers}
        trace_copper[net] = {board.GetLayerName(layer): union_all([positive_copper(t, layer) for t in tracks if t.GetLayer() == layer])
                             for layer in layers}
        widths = sorted({pcb.ToMM(track.GetWidth()) for track in tracks})
        assert widths == [.125] and set(layers) <= {pcb.F_Cu, pcb.B_Cu}, (net, widths, layers)
        vias = []
        for via in sorted(signal_vias[net], key=lambda item: xy(item.GetPosition())):
            center = xy(via.GetPosition())
            gap, ground = min((dist(center, q), q) for q in common_ground)
            assert gap <= 2, (net, center, gap)
            vias.append({'xy_mm': center, 'common_ground_via_xy_mm': ground, 'center_distance_mm': round(gap, 6),
                         'ground_ring_overlap_with_saved_fill_mm2': {board.GetLayerName(layer): round(area, 6)
                                                                       for layer, area in zip(reference_layers, common_ground[ground])}})
        rows[net] = {'width_mm': widths[0], 'layer_lengths_mm': lengths, 'vias': vias}
    pads = {f'{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}': pad for pad in board.GetPads() if short(pad) in SIGNALS}
    for net in SIGNALS:
        expected = set(A3_NETS[f'/{net}'].split())
        actual = {label for label, pad in pads.items() if short(pad) == net}
        assert actual == expected, (net, actual, expected)
        end_counts = defaultdict(int)
        for track in segments[net]:
            for pos in (track.GetStart(), track.GetEnd()):
                end_counts[(track.GetLayer(), xy(pos))] += 1
        for via in signal_vias[net]:
            for layer in (pcb.F_Cu, pcb.B_Cu):
                end_counts[(layer, xy(via.GetPosition()))] += 1
        actual_ends = {(layer, point) for (layer, point), count in end_counts.items() if count == 1}
        endpoints = [pads[ref] for ref in actual if ref != SHUNT_PADS.get(net)]
        pad_ends = {(pad.GetLayer(), xy(pad.GetPosition())) for pad in endpoints}
        assert actual_ends == pad_ends, (net, actual_ends, pad_ends)
        rows[net]['ends'] = sorted(label for label in expected if label != SHUNT_PADS.get(net))
        if net in SHUNT_PADS:
            ref = SHUNT_PADS[net]
            pad = pads[ref]
            assert end_counts[(pad.GetLayer(), xy(pad.GetPosition()))] == 2, (net, ref)
            rows[net]['dnp_pad_in_through_route'] = ref
    return rows, trace_copper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pcb', type=Path, default=PROJECTS['A3'].with_suffix('.kicad_pcb'))
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.pcb.resolve(strict=True)))
    graph = audit_board(board)
    routes, trace_copper = routing_geometry(board)
    pairs = {}
    for pair in PAIRS:
        positive, negative = (routes[f'{pair}_{side}'] for side in ('P', 'N'))
        lengths = [round(sum(route['layer_lengths_mm'].values()), 6) for route in (positive, negative)]
        skew = round(abs(lengths[0] - lengths[1]), 6)
        assert skew <= .127 and len(positive['vias']) == len(negative['vias']), (pair, lengths)
        p_copper, n_copper = (trace_copper[f'{pair}_{side}'] for side in ('P', 'N'))
        clearances = {}
        for layer in sorted(p_copper.keys() & n_copper.keys()):
            p_point, n_point = nearest_points(p_copper[layer], n_copper[layer])
            clearances[layer] = {'distance_mm': round(p_point.distance(n_point), 6),
                                 'nearest_xy_mm': [[round(v, 6) for v in point.coords[0]] for point in (p_point, n_point)]}
        if pair == 'REFCLK':
            assert set(clearances) == {'F.Cu', 'B.Cu'}
            assert all(row['distance_mm'] >= REFCLK_TRACE_GAP_MM - GEOMETRY_TOLERANCE_MM
                       for row in clearances.values()), clearances
        pairs[pair] = {'P_mm': lengths[0], 'N_mm': lengths[1], 'length_difference_mm': skew,
                       'signal_vias_per_leg': len(positive['vias']), 'same_layer_track_copper_clearances': clearances}
    result = {
        'scope': 'KiCad track centerlines and saved copper geometry. No extracted delay, impedance, eye or jitter result.',
        'pairs': pairs, 'routes': routes, 'reference_check': graph,
    }
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
