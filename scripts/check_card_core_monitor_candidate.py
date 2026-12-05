"""Screen a lower CORE set point with gain before the four UV comparators."""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from card_power_design import regulator_limits
from compare_card_serdes_filters import INPUTS, RAILS, ROOT, PORTS, bead_impedance, read_json, sha256, simulate


LOADS_A = np.diag([.300, .100, .030, .060])
REFERENCE_V = 1.2
# Initial, temperature, line, reference output loading and assembly allocation.
REFERENCE_FRACTION = .0005 + .000012 * 65 + .000160 * 2 + .000060 * .2 + .0005
MONITOR_R_UP = 45300.
MONITOR_R_DOWN = 10000.
RESISTOR_FRACTION = .0005 + .000010 * 65 + .001
OPAMP_OFFSET_V = .000010
PCB_AND_SENSE_GROUND_V = .006
RIPPLE_V = .004


def monitor_thresholds():
    """Noninverting amplifier with feedback leg returned to the reference."""
    ratio = MONITOR_R_UP / MONITOR_R_DOWN
    ratios = [ratio * (1 + x * RESISTOR_FRACTION) / (1 - x * RESISTOR_FRACTION) for x in (-1, 1)]
    reference = [REFERENCE_V * (1 + x * REFERENCE_FRACTION) for x in (-1, 1)]
    # Allow an extra +/-1 uV for input-referred DC errors.
    voltages = {}
    for name, sense_limits in [('fall', (.396, .404)), ('rise', (.396, .414))]:
        levels = [(sense + r * ref) / (1 + r) + err
                  for sense, r, ref, err in product(sense_limits, ratios, reference,
                                                     (-OPAMP_OFFSET_V - .000001, OPAMP_OFFSET_V + .000001))]
        voltages[name] = [min(levels), max(levels)]
    voltages['nominal_fall'] = (.400 + ratio * REFERENCE_V) / (1 + ratio)
    voltages['maximum_hysteresis'] = .010 / (1 + min(ratios))
    return voltages


def reference_interlock_thresholds():
    """TPS3808G01 with 17.4k/10k, wired to the existing INPUT_OK pull-up."""
    top, bottom = 17400., 10000.
    corners = [((top * (1 + sign * RESISTOR_FRACTION), bottom * (1 - sign * RESISTOR_FRACTION)))
               for sign in (-1, 1)]
    fall = [(1 + rt / rb) * .405 * (1 + sign * .02) + sign * rt * 25e-9
            for (rt, rb), sign in zip(corners, (-1, 1))]
    rise_max = fall[1] + (1 + corners[1][0] / corners[1][1]) * .405 * 1.02 * .03
    return {'fall_V': fall, 'maximum_rise_V': rise_max,
            'reference_static_headroom_mV': (REFERENCE_V * (1 - REFERENCE_FRACTION) - rise_max) * 1000,
            'rail_fall_at_minimum_reference_interlock_fall_V':
                (.396 + MONITOR_R_UP / MONITOR_R_DOWN * fall[0]) / (1 + MONITOR_R_UP / MONITOR_R_DOWN),
            'release_delay_ms_at_130pF': [.75, 1.25, 1.75],
            'connection': 'VDD and MR_N to VIN_PROTECTED, RESET_N wired to INPUT_OK, SENSE to 17.4k/10k reference divider'}


def response_bounds(core, meshes, caps, inductance, dcr, extra_resistance, source, reservoir):
    """Envelope one transition per load, including mixed directions and timing."""
    # Same linear system for each rail. Take upper/lower extrema separately
    # before summing, so overlap of the peaks for different rails is optional.
    series_r = np.broadcast_to(np.asarray(dcr) + extra_resistance, (3,))
    series_l = np.broadcast_to(inductance, (3,))
    all_steps = []
    for step in LOADS_A:
        for edge in (.5, 10):
            _, _, _, release = simulate(core, meshes, caps, series_r, series_l, source, reservoir,
                                         step, np.zeros(4), edge, duration_us=400)
            # The step-up waveform follows from superposition about full load.
            apply = release[:1] - release
            all_steps.append((np.maximum(release.max(axis=0), apply.max(axis=0))[:4],
                              np.minimum(release.min(axis=0), apply.min(axis=0))[:4]))
    levels = np.array(all_steps).reshape(4, 2, 2, 4)
    return levels[:, :, 0, :].max(axis=1).sum(axis=0), -levels[:, :, 1, :].min(axis=1).sum(axis=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--bead-zip', required=True, type=Path)
    args = parser.parse_args()
    inputs, ports = read_json(INPUTS), read_json(PORTS)
    board = ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'
    assert sha256(board) == ports['pcb_sha256']
    core = np.array(inputs['core_positive_network']['dc_transfer_mOhm']) * .001
    meshes = [np.array(ports['rails'][rail]['dc_transfer_mOhm']) * .001 for rail in RAILS]
    caps = [inputs['candidates'][ref]['screen_uF'][0] for ref in ('C25', 'C27', 'C27')]
    monitor = monitor_thresholds()
    # 8.66 kOhm Panasonic ERA2VRW8661X plus the existing 64.9 ohm trim.
    # Add 0.5% plus 0.05 ohm qualification drift to the small trim resistor.
    trim_error = .01 + .000200 * 65 + .005 + .05 / 64.9
    feedback_error = (8660 * RESISTOR_FRACTION + 64.9 * trim_error) / 8724.9
    reg = regulator_limits(8724.9, 10000, RIPPLE_V, feedback_error, .0001 + 65 * .000005 + .0005)
    configurations = {
        '120_ohm': ('BLM18SG121TN1', [450, 1200], [3, 45], 0, caps),
        '70_ohm': ('BLM18SG700TN1', [260, 550], [3, 39], 0, caps),
        '70_ohm_and_68_milliohm': ('BLM18SG700TN1', [260, 550], [3, 39], .068, caps),
        '26_ohm': ('BLM18SG260TN1', [100, 230], [2, 16], 0, caps),
        '26_ohm_plus_22_milliohm': ('BLM18SG260TN1', [100, 230], [2, 16], .022, caps),
        '26_ohm_low_capacitance': ('BLM18SG260TN1', [100, 230], [2, 16], 0, [12., 5., 5.]),
    }
    frequency = np.array([1e6, 2.2e6, 10e6, 100e6])
    output = {'pcb_sha256': ports['pcb_sha256'], 'inputs_sha256': sha256(INPUTS),
              'rail_order': ['CORE_1V1', *RAILS], 'opamp_candidate': 'OPA2387DSGR',
              'reference_candidate': 'REF35120QDBVR', 'monitor': monitor, 'buck': reg,
              'reference_ready_interlock': reference_interlock_thresholds(),
              'allocated_ground_and_sense_space_V': PCB_AND_SENSE_GROUND_V,
              'slow_undervoltage_detection_margin_mV': (monitor['fall'][0] - PCB_AND_SENSE_GROUND_V - 1.045) * 1000,
              'pcb_and_active_regulator_dynamics': 'Same positive supply matrix as A3; two source-impedance corners, no active regulator transient model. Six mV is a provisional sense and ground allocation, not a bound from new PCB artwork.',
              'caps_uF': caps, 'ranges': {'edge_us': [.5, 10], 'core_reservoir_uF': [19.19, 36],
                                         'source_mOhm': [5, 35], 'load_max_A': np.diag(LOADS_A).tolist()},
              'configurations': {}}
    for name, (model, inductances, resistances, extra_r, installed_caps) in configurations.items():
        impedance, bead_model = bead_impedance(args.bead_zip, frequency, model + '.mod')
        cases = []
        for l_nH, dcr_mOhm, source, reservoir in product(inductances, resistances, (5, 35), (19.19, 36)):
            peak, drop = response_bounds(core, meshes, installed_caps, l_nH*1e-9, dcr_mOhm*.001,
                                          extra_r, source, reservoir)
            cases.append({'l_nH': l_nH, 'dcr_mOhm': dcr_mOhm, 'source_mOhm': source,
                          'reservoir_uF': reservoir, 'peak_mV': peak.tolist(), 'drop_mV': drop.tolist()})
        peak = np.max([case['peak_mV'] for case in cases], axis=0) * .001
        drop = np.max([case['drop_mV'] for case in cases], axis=0) * .001
        ceiling = 1.155 - reg['maximum_dc'] - RIPPLE_V - peak
        valley = reg['minimum_dc'] - RIPPLE_V - drop
        output['configurations'][name] = {
            'extra_series_ohm': extra_r, 'caps_uF': installed_caps, 'cases': cases,
            'vendor_model_25C_0A': bead_model,
            'bead_impedance_magnitude_ohm_by_Hz': dict(zip(frequency.tolist(), np.abs(impedance).tolist())),
            'upper_margin_mV': (ceiling*1000).tolist(),
            'dynamic_operating_lower_margin_mV': ((valley - PCB_AND_SENSE_GROUND_V - 1.045)*1000).tolist(),
            'dynamic_upper_fall_threshold_margin_mV': ((valley - PCB_AND_SENSE_GROUND_V - monitor['fall'][1])*1000).tolist(),
            'release_threshold_margin_using_full_dynamic_envelope_mV': ((valley - PCB_AND_SENSE_GROUND_V - monitor['rise'][1])*1000).tolist(),
        }
    mixed_cases = []
    for l_nH in product((100, 230), repeat=3):
        if len(set(l_nH)) == 1:
            continue
        # Compare mixed inductances at the two common DCR limits and at both
        # source impedances with the lower reservoir value.
        for dcr_mOhm, source in product((2, 16), (5, 35)):
            peak, drop = response_bounds(core, meshes, caps, np.array(l_nH) * 1e-9,
                                         dcr_mOhm * .001, 0, source, 19.19)
            mixed_cases.append({'l_nH': l_nH, 'dcr_mOhm': dcr_mOhm, 'source_mOhm': source,
                                'peak_mV': peak.tolist(), 'drop_mV': drop.tolist()})
    including_common = mixed_cases + output['configurations']['26_ohm']['cases']
    peak = np.max([case['peak_mV'] for case in including_common], axis=0) * .001
    drop = np.max([case['drop_mV'] for case in including_common], axis=0) * .001
    valley = reg['minimum_dc'] - RIPPLE_V - PCB_AND_SENSE_GROUND_V - drop
    output['26_ohm_mixed_branch_inductance'] = {
        'reservoir_uF': 19.19, 'cases': mixed_cases,
        'upper_margin_including_common_mV': ((1.155 - reg['maximum_dc'] - RIPPLE_V - peak) * 1000).tolist(),
        'fall_margin_including_common_mV': ((valley - monitor['fall'][1]) * 1000).tolist(),
        'release_margin_including_common_mV': ((valley - monitor['rise'][1]) * 1000).tolist(),
    }
    args.output.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
