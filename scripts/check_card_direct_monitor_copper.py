"""Bound A3 monitor error from two meshes of the actual filled PCB copper."""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_card_direct_monitor import (BASELINE, CHANNELS, PAIR_RESISTORS, digest, installed_resistances, read_json,
                                      threshold_from_resistances, two_resistor_corners)
from check_card_monitor_ground import ANALOG_LOADS, CORE_BUDGET_A, FPGA_RETURN_A, LOWER_V, REVIEW, ports, transfer


POSITIVE_PORTS = dict(zip((channel[0] for channel in CHANNELS), ('NT2', 'NT3', 'NT5', 'NT6')))
ANALOG_CURRENT_A = dict(zip(tuple(POSITIVE_PORTS)[1:], ANALOG_LOADS))
RECOVERY_ALLOWANCE_MV = .5
CORE_FEEDBACK_RATIO = (8660 + 64.9) / 10000  # R9 and R139 over R10


def ground_offsets(model, review, bottom_ref, ratios):
    # The J1 return fingers are the common source boundary of this model.
    index = ports(model)
    matrix = transfer(model)
    ball_indices = [index['U1', ball] for ball, row in review['p2']['u1_by_ball'].items()
                    if row['vendor_function'] == 'GND']
    assert len(ball_indices) == 85
    observed = {(row['ref'], row['pin']): np.asarray(row['transfer_mOhm'])
                for row in model['pads'] if row['connected']}
    supervisor = observed['U43', '6']
    bottom = observed[bottom_ref, '2']

    scenario = review['p0']['input_geometry']['x61_model']['scenarios']['canonical_output_DC_max']
    buck, io, aux, overhead = scenario['currents_A']
    fixed = {
        ('U3', '4'): buck - CORE_BUDGET_A - .000065,
        ('U4', '4'): io - .100 - .000065,
        ('U5', '4'): aux - .1205 - .000160,
        ('U20', '12'): overhead + .000500,
        ('R10', '2'): .000065,
        ('R7', '2'): .000065,
        ('R12', '2'): .000160,
    }
    current = np.zeros(len(index))
    for pad, amps in fixed.items():
        current[index[pad]] = amps

    def max_voltage(rows):
        # A linear maximum on the nonnegative 0.52 A return simplex occurs at a vertex.
        return rows @ current + FPGA_RETURN_A * rows[..., ball_indices].max(axis=-1)

    core_ground = ((1 + CORE_FEEDBACK_RATIO) * matrix[index['U3', '4']]
                   - CORE_FEEDBACK_RATIO * matrix[index['R10', '2']])
    references = [supervisor + ratio * (supervisor - bottom) for ratio in ratios]
    return {
        'detection_ground_offset_mV': max(float(max_voltage(matrix[ball_indices] - ref).max()) for ref in references),
        'recovery_ground_offset_mV': max(float(max_voltage(ref - core_ground)) for ref in references),
    }


def spatial_drop(model, rail):
    """Find the greatest positive-copper voltage loss at a ball relative to its tap."""
    index = ports(model)
    matrix = transfer(model)
    balls = [idx for (ref, _), idx in index.items() if ref == 'U1']
    assert len(balls) == {'CORE_1V1': 20, 'SERDES_1V1': 2, 'RX_1V1': 1, 'TX_1V1': 2}[rail]
    tap = index[POSITIVE_PORTS[rail], '1']
    # The transfer matrix of positive copper measures drop with the source held at zero.
    differences = matrix[balls] - matrix[tap]
    worst_ball_split = differences[:, balls].max(axis=1)
    if rail != 'CORE_1V1':
        return float(worst_ball_split.max() * ANALOG_CURRENT_A[rail])

    branches = [index[ref, '1'] for ref in ('FB3', 'FB4', 'FB5')]
    branch_loads = [ANALOG_LOADS * enabled for enabled in product((0, 1), repeat=3)]
    return max(float((differences[:, branches] @ loads
                      + worst_ball_split * (CORE_BUDGET_A - loads.sum())).max()) for loads in branch_loads)


def evaluate(ground, review, bottom, corners, positive_spatial_mV, pickup_min_V):
    # Bound positive copper and return offsets independently on each mesh.
    offsets = [ground_offsets(model, review, bottom, [upper / lower for upper, lower in corners])
               for model in ground]
    detector_ground = max(row['detection_ground_offset_mV'] for row in offsets)
    recovery_ground = max(row['recovery_ground_offset_mV'] for row in offsets)
    low, high = [threshold_from_resistances(upper, lower, sign)
                 for (upper, lower), sign in zip(corners, (-1, 1))]
    return {'ground_by_mesh_mV': offsets,
            'slow_detection_margin_mV': (low - LOWER_V) * 1000 - detector_ground - positive_spatial_mV,
            'conditional_recovery_margin_mV': (pickup_min_V - high) * 1000 - recovery_ground - RECOVERY_ALLOWANCE_MV}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    pcb_hash = digest(args.layout)
    ground_paths = [args.evidence / f'direct-ground-{mesh}.json' for mesh in ('coarse', 'fine')]
    positive_paths = {rail: args.evidence / f'direct-positive-{rail}.json' for rail in POSITIVE_PORTS}
    ground = [read_json(path) for path in ground_paths]
    positive = {rail: read_json(path) for rail, path in positive_paths.items()}
    assert all(model['pcb_sha256'] == pcb_hash for model in [*ground, *positive.values()])
    review = read_json(REVIEW)
    prior = read_json(BASELINE)['positive_transient_pickup_min_V']
    mesh_models = ground + [mesh for rail in positive.values() for mesh in rail['results']]
    assert all(model['KCL_residual_A'] < 1e-5 for model in mesh_models)
    assert len(ground[0]['source_ports']) == 14 and ground[0]['source_ports'] == ground[1]['source_ports']
    assert ground[0]['physical_process'] == ground[1]['physical_process']

    rails = {}
    for rail, _, _, bottom, _, fitted in CHANNELS:
        spatial = [spatial_drop(model, rail) for model in positive[rail]['results']]
        trims = (None, *range(114, 119)) if rail == 'TX_1V1' else (fitted,)
        cases = {str(trim) if trim is not None else 'two_resistor':
                 evaluate(ground, review, bottom, [installed_resistances(rail, trim, sign) for sign in (-1, 1)],
                          max(spatial), prior[rail]) for trim in trims}
        rails[rail] = {'fitted_trim_ohm': fitted,
                       'fitted_pair_ohm': [row[0] for row in PAIR_RESISTORS[rail]] if fitted is None else None,
                       'positive_spatial_drop_by_mesh_mV': spatial,
                       'previous_transient_pickup_min_V': prior[rail], 'cases_by_trim_ohm': cases}

    tx = rails['TX_1V1']
    pair_models = []
    for upper_ohm, lower_ohm in ((2400, 2150), (4020, 3600)):
        for tolerance_pct, tcr_ppm in ((.02, 5), (.05, 10)):
            corners = [two_resistor_corners(upper_ohm, lower_ohm, tolerance_pct, tcr_ppm, sign) for sign in (-1, 1)]
            pair_models.append({'upper_ohm': upper_ohm, 'lower_ohm': lower_ohm, 'tolerance_pct': tolerance_pct,
                                'tcr_ppm_C': tcr_ppm, **evaluate(ground, review, 'R111', corners,
                                                                max(tx['positive_spatial_drop_by_mesh_mV']),
                                                                tx['previous_transient_pickup_min_V'])})

    report = {
        'pcb_sha256': pcb_hash,
        'inputs_sha256': {path.name: digest(path) for path in [REVIEW, BASELINE, *ground_paths, *positive_paths.values()]},
        'mesh_vertices': {'GND': [mesh['mesh_vertices'] for mesh in ground], **{
            rail: [mesh['mesh_vertices'] for mesh in data['results']] for rail, data in positive.items()}},
        'maximum_KCL_residual_A': max(model['KCL_residual_A'] for model in mesh_models),
        'physical_process': ground[1]['physical_process'],
        'slot_ground_port_count': len(ground[1]['source_ports']),
        'fpga_ground_ball_count': 85,
        'fpga_total_return_A': FPGA_RETURN_A,
        'slow_detection_lower_V': LOWER_V,
        'provisional_recovery_allowance_mV': RECOVERY_ALLOWANCE_MV,
        'rails': rails,
        'tx_two_resistor_sensitivity': pair_models,
        'scope': [
            'Static layout extraction for slot mode. Copper, contact and reference corners are independently bounded.',
            'Recovery reuses the earlier low-capacitance step at the Kelvin tap. New divider loading and routing retain a provisional 0.5 mV allowance.',
            'No package, connector, high-frequency return or comparator pulse-response model. The comparison divider cases use the current R111 pads and do not establish sourcing.',
        ],
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
