"""Check the A3 fast thermal candidate's circuit, timing and placement feasibility."""

import argparse
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pcbnew as pcb

from check_card_direct_monitor import startup_timing
from stage_a3_fast_thermal import LAND, MPN, ROOT, SOURCE


def pin_map(xml):
    return {net.get('name'): {(node.get('ref'), node.get('pin')) for node in net.findall('node')}
            for net in ElementTree.fromstring(xml).findall('./nets/net')}


def placement_clearance(board, land):
    # Grid starts at the current thermometer. A3 footprints and the candidate
    # use orthogonal orientations, so courtyard AABBs give a conservative screen.
    center = board.FindFootprintByReference('U42').GetPosition()
    footprint = pcb.FootprintLoad(str(land.parent), land.stem)
    assert footprint.GetCourtyard(pcb.F_Cu).OutlineCount() == 1
    courtyard = footprint.GetCourtyard(pcb.F_Cu).BBox()
    half_x = round(pcb.ToMM(courtyard.GetWidth()) / 2, 3)
    half_y = round(pcb.ToMM(courtyard.GetHeight()) / 2, 3)
    members = {}
    for layer in (pcb.B_Cu, pcb.F_Cu):
        members[layer] = []
        for component in board.GetFootprints():
            if component.GetReference() in ('U42', 'C151'):
                continue
            shape = component.GetCourtyard(layer)
            if shape.OutlineCount():
                bb = shape.BBox()
                limits = tuple(pcb.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
                members[layer].append((component.GetReference(), limits))
    cx, cy = pcb.ToMM(center.x), pcb.ToMM(center.y)
    results = {}
    for layer, components in members.items():
        closest = None
        local = None
        free = 0
        for i in range(-140, 141):
            x = round(cx + i * .10, 2)
            for j in range(-170, 131):
                y = round(cy + j * .10, 2)
                radius = dist((x, y), (cx, cy))
                if closest is not None and radius > closest['displacement_mm']:
                    continue
                for rotation, dx, dy in ((0, half_x, half_y), (90, half_y, half_x)):
                    overlaps = [ref for ref, (left, top, right, bottom) in components
                                if x+dx+.05 >= left and x-dx-.05 <= right
                                and y+dy+.05 >= top and y-dy-.05 <= bottom]
                    candidate = {'center_mm': [x, y], 'rotation_deg': rotation,
                                 'displacement_mm': radius, 'neighbor_courtyards': sorted(overlaps)}
                    if radius <= 1 and (local is None or (len(overlaps), radius) <
                                        (len(local['neighbor_courtyards']), local['displacement_mm'])):
                        local = candidate
                    if not overlaps:
                        if closest is None or radius < closest['displacement_mm']:
                            closest = candidate
                    if radius <= 6 and not overlaps:
                        free += 1
        results[board.GetLayerName(layer)] = {'placements_within_6_mm': free,
                                              'nearest_clear_courtyard': closest,
                                              'fewest_courtyard_conflicts_within_1_mm': local}
    return results


def validate_land(land):
    footprint = pcb.FootprintLoad(str(land.parent), land.stem)
    pads = {pad.GetNumber(): pad for pad in footprint.Pads() if pad.GetNumber()}
    assert pads.keys() == {str(n) for n in range(1, 10)}
    for number in range(1, 9):
        pad = pads[str(number)]
        size = pad.GetSize()
        at = pad.GetPosition()
        x, y = (-1.15, -.75 + (number - 1) * .50) if number <= 4 else (1.15, .75 - (number - 5) * .50)
        assert (pcb.ToMM(size.x), pcb.ToMM(size.y)) == (.60, .25)
        assert (pcb.ToMM(at.x), pcb.ToMM(at.y)) == (x, y)
    ep = pads['9'].GetSize()
    assert (pcb.ToMM(ep.x), pcb.ToMM(ep.y)) == (1.10, 1.50)
    assert not pads['9'].IsOnLayer(pcb.F_Paste)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    board_path = SOURCE / 'x61_accel.kicad_pcb'
    board_hash = sha256(board_path.read_bytes()).hexdigest()
    candidate_netlist = (args.candidate / 'net.xml').read_bytes()
    erc_path = args.candidate / 'erc.json'
    errors = sum(len(sheet['violations']) for sheet in json.loads(erc_path.read_bytes())['sheets'])
    assert errors == 0
    with ZipFile(ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip') as archive:
        evidence = json.loads(archive.read('Evidence/a3-routed-review.json'))
        assert evidence['board_sha256'] == board_hash
        current = pin_map(archive.read('Evidence/net.xml'))
    candidate = pin_map(candidate_netlist)
    replacements = {
        'GND': ({('U42', '2')}, {('R167', '2'), ('R168', '2'), ('U42', '5'), ('U42', '9')}),
        'INPUT_OK': ({('U42', '3')}, {('U42', '6')}),
        'VIN_PROTECTED': ({('U42', '5'), ('U42', '6')}, set()),
        'THERMAL_SET_1': (set(), {('R167', '1'), ('U42', '2')}),
        'THERMAL_SET_2': (set(), {('R168', '1'), ('U42', '3')}),
        'unconnected-(U42-TOVER-Pad7)': (set(), {('U42', '7')}),
        'unconnected-(U42-VTEMP-Pad8)': (set(), {('U42', '8')}),
    }
    expected = current.copy()
    for net, (removed, added) in replacements.items():
        expected[net] = (current.get(net, set()) - removed) | added
    assert expected == candidate
    bom = {component.get('ref'):component for component in ElementTree.fromstring(candidate_netlist).findall('./components/comp')}
    assert bom['U42'].findtext('value') == MPN
    assert bom['C147'].findtext('value') == '2.2n 50V C0G 2%'
    assert 'dnp' in {p.get('name') for p in bom['C166'].findall('property')}
    previous = startup_timing(current)
    c0g_variation = .02 + 60 * 30e-6
    ct2_range_ms = (2.2 * (1-c0g_variation) * 1.180 / .365,
                    2.2 * (1+c0g_variation) * 1.299 / .235)
    delay_ms = previous['serial_subtotal_with_u43_estimate_ms'] - previous['u20_input_model_max_ms'] + ct2_range_ms[1]
    candidate_land = args.candidate / 'x61.pretty' / (LAND.split(':')[-1] + '.kicad_mod')
    validate_land(candidate_land)
    data = {
        'status': 'SCHEMATIC_AND_PLACEMENT_TRIAL_ONLY',
        'parent_pcb_sha256': board_hash,
        'candidate_netlist_sha256': sha256(candidate_netlist).hexdigest(),
        'sensor_land_sha256': sha256(candidate_land.read_bytes()).hexdigest(),
        'erc_violations': errors,
        'net_count_parent': len(current),
        'net_count_candidate': len(candidate),
        'net_changes': {net: {'removed': sorted(removed), 'added': sorted(added)}
                        for net, (removed, added) in replacements.items()},
        'trip': {'set_R_ohms': [226000, 499000], 'nominal_C': 60.27, 'accuracy_C': 1.5,
                 'hysteresis_C': [9.6, 10, 10.6], 'rearm_range_C': [48.17, 52.17]},
        'startup': {'ct2_capacitance_nF': 2.2, 'sensor_tEN_max_ms': 2.9,
                    'ct2_model_range_ms': ct2_range_ms,
                    'minimum_margin_to_tEN_ms': ct2_range_ms[0] - 2.9,
                    'parent_external_model_max_ms': previous['serial_subtotal_with_u43_estimate_ms'],
                    'candidate_external_model_max_ms': delay_ms,
                    'candidate_gain_ms': previous['serial_subtotal_with_u43_estimate_ms'] - delay_ms},
        'placement': placement_clearance(pcb.LoadBoard(str(board_path)), candidate_land),
        'scope': 'Footprint-courtyard screening. Copper, thermal coupling, populated fit, rail rise, FPGA configuration and link timing remain to be verified.',
    }
    args.output.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps({'nets': len(candidate), 'candidate_external_model_ms': delay_ms,
                      'placement': data['placement']}, indent=2))


if __name__ == '__main__':
    main()
