"""Screen A3 branch damping with the total CORE supply current constrained."""

import argparse
from itertools import chain, product
import json
from pathlib import Path

import numpy as np

from card_power_design import CORE_IO_RESISTOR_ERRORS, regulator_limits, threshold_limits
from check_card_core_monitor_candidate import monitor_thresholds
from compare_card_serdes_filters import INPUTS, PORTS, RAILS, ROOT, read_json, sha256, simulate


LOAD_CAP_A = np.array([.300, .100, .030, .060])
TOTAL_CAP_A = .300
UPPER_V = 1.155
LOWER_V = 1.045
RIPPLE_V = .004
SENSE_SPACE_V = .006
# 8.66 kOhm and 8.87 kOhm are practical E96 values. Intermediate
# values interpolate the feasible range; they are not approved parts.
R9_VALUES = (8660, 8690, 8720, 8760, 8800, 8870)
FEEDBACK_CHOICES_OHM = tuple((r9, 64.9) for r9 in R9_VALUES) + ((8660, 24.9),)


def voltage_envelope(coefficients, load_caps=LOAD_CAP_A):
    """Maximize each voltage with aggregate current limits of 300 mA and 60 mA TX."""
    maxima = np.zeros(coefficients.shape[1])
    for out, row in enumerate(coefficients.T):
        available = TOTAL_CAP_A
        tx_available = LOAD_CAP_A[-1]
        for branch in np.argsort(-row):
            if available <= 0 or row[branch] <= 0:
                break
            current = min(available, load_caps[branch])
            if branch >= 3:
                current = min(current, tx_available)
                tx_available -= current
            maxima[out] += row[branch] * current
            available -= current
    return maxima


def synchronous_envelope(dc, step, load_caps):
    """Voltage bounds with one ramp shared by all changing loads."""
    def maximum(coefficients):
        order = np.argsort(-coefficients, axis=1)
        chosen = np.take_along_axis(coefficients, order, axis=1)
        available = np.full((chosen.shape[0], chosen.shape[2]), TOTAL_CAP_A)
        tx_available = np.full_like(available, LOAD_CAP_A[-1])
        result = np.zeros_like(available)
        for i in range(chosen.shape[1]):
            port = order[:, i, :]
            current = np.minimum(available, load_caps[port])
            current = np.where(chosen[:, i, :] > 0, current, 0)
            is_tx = port >= 3
            current = np.where(is_tx, np.minimum(current, tx_available), current)
            tx_available -= np.where(is_tx, current, 0)
            result += chosen[:, i, :] * current
            available -= current
        return result

    initial = dc - step
    rise = (maximum(initial) + maximum(step)).max(axis=0)
    dip = (maximum(-initial) + maximum(-step)).max(axis=0)
    return rise, dip


def bounds(core, meshes, caps, inductance, resistance, source, reservoir, damper,
           *, dual_tx=False, synchronous=False, **simulation_options):
    load_caps = np.r_[LOAD_CAP_A, LOAD_CAP_A[-1]] if dual_tx else LOAD_CAP_A
    load_count = len(load_caps)
    dc = np.empty((load_count, load_count))
    step_min = np.full_like(dc, np.inf)
    step_max = np.full_like(dc, -np.inf)
    steps = {} if synchronous else None
    for branch, full_step in enumerate(np.diag(load_caps)):
        for edge in (.5, 10):
            _, _, _, v = simulate(core, meshes, caps, np.broadcast_to(resistance, (3,)), inductance,
                                   source, reservoir, full_step, np.zeros(load_count), edge,
                                   damping=damper, duration_us=310, **simulation_options)
            release = v[:, :load_count] / load_caps[branch]
            dc[branch] = release[0]
            step = dc[branch] - release
            if synchronous:
                steps.setdefault(edge, []).append(step)
            step_min[branch] = np.minimum(step_min[branch], step.min(axis=0))
            step_max[branch] = np.maximum(step_max[branch], step.max(axis=0))
    # For each branch the contribution is dc*initial + step*(final-initial).
    # Maxima over arbitrary timing occur at a low or high step coefficient.
    # Using the same coefficient for both endpoints prevents counting a
    # transient on a branch whose current never changes.
    upper, drop = np.zeros(load_count), np.zeros(load_count)
    for limit in product((False, True), repeat=load_count):
        step = np.where(np.array(limit)[:, None], step_max, step_min)
        upper = np.maximum(upper, voltage_envelope(dc - step, load_caps) + voltage_envelope(step, load_caps))
        drop = np.maximum(drop, voltage_envelope(step - dc, load_caps) + voltage_envelope(-step, load_caps))
    if synchronous:
        phase_results = [synchronous_envelope(dc, np.stack(samples, axis=1), load_caps)
                         for samples in steps.values()]
        return upper, drop, *np.max(phase_results, axis=0)
    return upper, drop


def rail_margins(peak_mV, drop_mV):
    divider = threshold_limits(16700, bottom_error=CORE_IO_RESISTOR_ERRORS['R103'] + .0005,
                               top_error=CORE_IO_RESISTOR_ERRORS['R102'] + .0005 + .05 / 16700)
    amp = monitor_thresholds()
    monitors = {'existing': (divider['minimum_fall'], divider['maximum_fall'], divider['maximum_release']),
                'amplified': (amp['fall'][0], amp['fall'][1], amp['rise'][1])}
    results = {}
    for r9, trim in FEEDBACK_CHOICES_OHM:
        total = r9 + trim
        top_error = (r9 * .00215 + trim * .028 + .05) / total
        reg = regulator_limits(total, 10000, RIPPLE_V, top_error,
                               CORE_IO_RESISTOR_ERRORS['R10'] + .0005)
        upper = UPPER_V - reg['maximum_dc'] - RIPPLE_V - peak_mV * .001
        valley = reg['minimum_dc'] - RIPPLE_V - SENSE_SPACE_V - drop_mV * .001
        results[f'{r9:g}+{trim:g}'] = {'r9_ohm': r9, 'r139_ohm': trim,
                       'regulator': reg, 'upper_margin_mV': (1000 * upper).tolist(),
                       'operating_lower_margin_mV': (1000 * (valley - LOWER_V)).tolist(),
                       'monitors': {name: {
                           'slow_detection_margin_mV': 1000 * (fall_min - SENSE_SPACE_V - LOWER_V),
                           'fall_margin_mV': (1000 * (valley - fall_max)).tolist(),
                           'dynamic_recovery_margin_mV': (1000 * (valley - rise_max)).tolist(),
                       } for name, (fall_min, fall_max, rise_max) in monitors.items()}}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data, ports = read_json(INPUTS), read_json(PORTS)
    source = ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'
    assert sha256(source) == ports['pcb_sha256']
    core = np.array(data['core_positive_network']['dc_transfer_mOhm']) * .001
    meshes = [np.array(ports['rails'][rail]['dc_transfer_mOhm']) * .001 for rail in RAILS]
    configurations = {
        '120_existing': ((6., 3.378, 4.220), (450, 1200), (3, 45), None, None),
        '120_larger_mlcc': ((16.179, 7.025, 7.025), (450, 1200), (3, 45), None, None),
        '120_47uF_polymer': ((12., 5., 5.), (450, 1200), (3, 45), (15, 57), (.13, .40)),
        '120_100uF_polymer': ((12., 5., 5.), (450, 1200), (3, 45), (40, 120), (.10, .32)),
        '120_100uF_ESR_screened': ((12., 5., 5.), (450, 1200), (3, 45), (60, 120), (.12, .23)),
        '70_47uF_polymer': ((12., 5., 5.), (260, 550), (3, 39), (15, 57), (.13, .40)),
        '26_low_capacitance': ((12., 5., 5.), (100, 230), (2, 16), None, None),
    }
    output = {'pcb_sha256': ports['pcb_sha256'], 'port_model_sha256': sha256(PORTS),
              'passive_model_inputs_sha256': sha256(INPUTS),
              'rail_order': ['CORE_1V1', *RAILS], 'load_max_A': LOAD_CAP_A.tolist(),
              'aggregate_max_A': TOTAL_CAP_A, 'source_impedance_mOhm': [5, 35],
              'source_reservoir_uF': [19.19, 36], 'branch_edge_us': [.5, 10],
              'ripple_peak_allocation_V': RIPPLE_V, 'sense_and_ground_allocation_V': SENSE_SPACE_V,
              'timing_bound': 'Independent phase for one linear ramp per branch; each endpoint obeys 300 mA.',
              'limits': 'Common bead DCR, common damper C/ESR, passive buck and copper model, ideal short damper tap.',
              'configurations': {}}
    for name, (caps, inductance_nH, dcr, damp_C, damp_R) in configurations.items():
        cases = []
        damping_cases = list(product(damp_C, damp_R)) if damp_C else [(None, None)]
        common_inductance = [(l,) * 3 for l in inductance_nH]
        combinations = ((ls, r, src, reservoir, c, esr)
                        for ls, r, src, reservoir, (c, esr) in product(
                            common_inductance, dcr, (5, 35), (19.19, 36), damping_cases))
        # Separate branch inductance corners with a common minimum reservoir.
        mixed = ((ls, r, src, 19.19, c, esr)
                 for ls, r, src, (c, esr) in product(product(inductance_nH, repeat=3), dcr,
                                                     (5, 35), damping_cases)
                 if len(set(ls)) > 1)
        for ls, r, src, reservoir, c, esr in chain(combinations, mixed):
            peak, drop = bounds(core, meshes, caps, np.array(ls) * 1e-9, r * .001, src, reservoir,
                                (c, esr) if c is not None else None)
            cases.append({'l_nH': ls, 'common_dcr_mOhm': r, 'source_mOhm': src, 'reservoir_uF': reservoir,
                          'damper_uF_each': c, 'damper_esr_ohm_each': esr,
                          'peak_mV': peak.tolist(), 'drop_mV': drop.tolist()})
        peak = np.max([case['peak_mV'] for case in cases], axis=0)
        drop = np.max([case['drop_mV'] for case in cases], axis=0)
        output['configurations'][name] = {'main_bulk_uF': caps, 'case_count': len(cases),
                                          'peak_mV': peak.tolist(), 'drop_mV': drop.tolist(),
                                          'parts_and_tolerances': rail_margins(peak, drop),
                                          'extreme_cases': {key: [dict(max(cases, key=lambda row: row[key][i]))
                                                                  for i in range(4)] for key in ('peak_mV', 'drop_mV')}}
        print(f'Completed {name}: {len(cases)} cases', flush=True)
    args.output.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
