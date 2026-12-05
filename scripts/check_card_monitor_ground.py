"""Compose A3 monitor DC thresholds with extracted slot-mode copper transfers."""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_card_pdn_transient import ROOT, read_json, sha256
from check_card_core_monitor_candidate import MONITOR_R_DOWN, MONITOR_R_UP, RESISTOR_FRACTION


REVIEW = ROOT/'docs/data/a3-review-findings.json'
TRANSIENT = ROOT/'docs/data/card-serdes-compact-filter.json'
PLACEMENT = ROOT/'docs/data/card-core-monitor-placement.json'
MONITOR = ROOT/'docs/data/card-core-monitor-candidate.json'
LOW_CAPACITANCE_CASE = 'TDK_C77_C78_5uF_low_bulk'
ANALOG_LOADS = np.array((.100, .030, .060))
FPGA_RETURN_A = .520
CORE_BUDGET_A = .300
LOWER_V = 1.045


def ports(model):
    return {tuple(name): index for index, name in enumerate(model['targets'])}


def transfer(model):
    matrix = np.asarray(model['transfer_mOhm'])
    np.testing.assert_allclose(matrix, matrix.T, atol=.0001)
    return matrix


def return_budget(model, review):
    """Use independent input loads and the worst nonnegative FPGA return split."""
    nodes = ports(model)
    matrix = transfer(model)
    balls = [ball for ball, item in review['p2']['u1_by_ball'].items()
             if item['vendor_function'] == 'GND']
    indices = [nodes['U1', ball] for ball in balls]
    assert len(indices) == 85
    input_model = review['p0']['input_geometry']['x61_model']['scenarios']['canonical_output_DC_max']
    buck_a, io_a, aux_a, overhead_a = input_model['currents_A']
    fixed = {
        ('U3', '4'): buck_a - CORE_BUDGET_A - .000065,
        ('U4', '4'): io_a - .100 - .000065,
        ('U5', '4'): aux_a - .1205 - .000160,
        ('U20', '12'): overhead_a + .000500,
        ('R10', '2'): .000065,
        ('R7', '2'): .000065,
        ('R12', '2'): .000160,
    }
    current = np.zeros(len(nodes))
    for label, amps in fixed.items():
        current[nodes[label]] = amps

    observed = {(row['ref'], row['pin']): np.asarray(row['transfer_mOhm'])
                for row in model['pads'] if row['connected']}
    ground = {label: label in observed for label in
              (('U43', '4'), ('U44', '4'), ('U45', 'B1'), ('U46', '5'), ('C154', '2'))}
    assert all(ground.values()), ground
    reference = observed['U45', 'B1']
    regulator = 1.87249 * matrix[nodes['U3', '4']] - .87249 * matrix[nodes['R10', '2']]

    def bounds(row):
        return row @ current + FPGA_RETURN_A * np.array([min(row[indices]), max(row[indices])])

    result = {}
    for supervisor in ('U20', 'U21'):
        common = observed[supervisor, '12']
        # Both endpoints of the precision resistor ratio envelope are included.
        effective = [(common + k * reference) / (1 + k) for k in gain_ratio_corners()]
        result[supervisor] = {
            'max_ground_offset_at_any_fpga_gnd_ball_mV': max(
                float(bounds(matrix[i] - ref)[1]) for i in indices for ref in effective),
            'max_ground_loss_during_recovery_mV': max(
                float(bounds(ref - regulator)[1]) for ref in effective),
            'max_u45_minus_supervisor_gnd_mV': float(bounds(reference - common)[1]),
        }
    return {'effective_reference_by_supervisor': result,
            'connected_pad_checks': {'.'.join(key): value for key, value in ground.items()},
            'fixed_non_fpga_return_A': {'.'.join(key): value for key, value in fixed.items()}}


def gain_ratio_corners():
    ratio = MONITOR_R_UP / MONITOR_R_DOWN
    error = RESISTOR_FRACTION
    return (ratio * (1 - error) / (1 + error), ratio * (1 + error) / (1 - error))


def core_spatial_budget(model):
    nodes = ports(model)
    matrix = transfer(model)
    pickup = nodes['NT2', '1']
    balls = {ball: index for (ref, ball), index in nodes.items() if ref == 'U1'}
    branch_ports = [nodes[ref, '1'] for ref in ('FB3', 'FB4', 'FB5')]
    assert len(balls) == 20
    branch_currents = [ANALOG_LOADS * enabled for enabled in product((0, 1), repeat=3)]

    def worst_drops(sense_port):
        by_ball = {}
        for ball, index in balls.items():
            difference = matrix[index] - matrix[sense_port]
            full_current = max(difference[source] for source in balls.values())
            # Evaluate all vertices of the three branch loads at the 300 mA sum.
            by_ball[ball] = max(float(difference[branch_ports] @ current
                                      + (CORE_BUDGET_A - sum(current)) * full_current)
                                for current in branch_currents)
        return by_ball

    by_ball = worst_drops(pickup)
    worst = max(by_ball, key=by_ball.get)
    alternate = {ball: max(worst_drops(index).values()) for ball, index in balls.items()}
    best = min(alternate, key=alternate.get)
    return {'positive_pickup': 'NT2.1', 'maximum_pad_minus_pickup_mV': by_ball[worst],
            'worst_ball': worst, 'by_ball_mV': by_ball,
            'lowest_max_spatial_error_direct_u1_pickup_ball': best,
            'max_spatial_error_by_direct_u1_pickup_ball_mV': alternate}


def reference_guard():
    """Upper bound on what divider precision can rescue with a TPS3808G01."""
    r = min(gain_ratio_corners())
    # Required minimum VREF to keep a local threshold at or above 1.045 V + 6 mV.
    minimum_healthy_ref = ((LOWER_V + .006 + .000011) * (1 + r) - .396) / r
    # An ideal divider is already limited by the IC threshold and hysteresis.
    # Bias, ratio and separate-reference ground errors only tighten the bound.
    release_over_trip = .405 * 1.02 * 1.03 / (.405 * .98)
    necessary_upper = minimum_healthy_ref * release_over_trip
    return {'minimum_required_reference_before_fault_V': minimum_healthy_ref,
            'minimum_possible_worst_case_release_V_ideal_divider': necessary_upper,
            'nominal_reference_V': 1.2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ground', nargs=2, required=True, type=Path)
    parser.add_argument('--core', nargs=2, required=True, type=Path)
    parser.add_argument('--placement', type=Path, default=PLACEMENT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    pcb_sha = read_json(args.placement)['candidate_pcb_sha256']
    ground = [read_json(path) for path in args.ground]
    core = [read_json(path) for path in args.core]
    assert all(model['pcb_sha256'] == pcb_sha for model in ground + core)
    review = read_json(REVIEW)
    transient = read_json(TRANSIENT)
    monitor = read_json(MONITOR)['monitor']
    dc_ground = return_budget(ground[1], review)
    dc_core = core_spatial_budget(core[1])
    case = transient['transient'][LOW_CAPACITANCE_CASE]['choices']['8660+64.9']
    min_at_pickup = LOWER_V + transient['sense_and_return_allowance_V'] + np.asarray(
        case['operating_lower_margin_mV']) / 1000
    result = {
        'pcb_sha256': pcb_sha,
        'inputs': {path.name: sha256(path) for path in (REVIEW, TRANSIENT, MONITOR)},
        'mesh_inputs': {path.name: sha256(path) for path in args.ground + args.core},
        'mesh': {
            'ground_vertices': [q['mesh_vertices'] for q in ground],
            'core_vertices': [q['mesh_vertices'] for q in core],
            'ground_port_max_change_mOhm': float(np.max(abs(transfer(ground[0]) - transfer(ground[1])))),
            'core_port_max_change_mOhm': float(np.max(abs(transfer(core[0]) - transfer(core[1])))),
            'kcl_residual_A': [q['KCL_residual_A'] for q in ground + core],
            'ground_ports': ground[1]['source_ports'],
            'physical_process': ground[1]['physical_process'],
        },
        'return_budget': dc_ground,
        'core_positive_spatial_budget': dc_core,
        'reference_guard': reference_guard(),
        'positive_transient_pickup_min_V': dict(zip(transient['rail_order'], min_at_pickup)),
        'core_slow_detection_margin_mV_after_independent_dc_spatial_bounds':
            1000 * (monitor['fall'][0] - LOWER_V)
            - dc_core['maximum_pad_minus_pickup_mV']
            - dc_ground['effective_reference_by_supervisor']['U20']['max_ground_offset_at_any_fpga_gnd_ball_mV'],
        'scope': [
            'Linear DC FEM return and positive copper screen; independently maximized spatial terms.',
            'All 85 vendor GND balls can share the declared 0.52 A return. The two unused receiver inputs tied to GND are not current-injection ports in the budget.',
            '3.3 V slot return at the PCB fingers. No common connector impedance, package model or AC return estimate.',
            'Recovery ground loss is a conditional static term. Previously calculated transient pickup minima are shown for context and still use the separate 6 mV allocation in the transient model.',
            'A negative conservative margin identifies an unresolved test corner; independent worst cases do not predict an observed trip.',
        ],
    }
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
