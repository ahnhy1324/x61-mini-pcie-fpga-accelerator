"""Estimate B1.6 CEM undervoltage timing for rails at the socket.

The RC calculation and component tolerances are reproducible. The electronics
allowance and capacitances are test assumptions, not a compliance guarantee.
"""

import json
from itertools import product
from math import exp, log


REFERENCE_V = 1.25
REFERENCE_AND_COMPARATOR_ERROR_V = 0.018
COMPARATOR_BIAS_A = 5e-6
OVERDRIVE_V = 0.050
ELECTRONICS_ALLOWANCE_NS = 60
CEM_TFAIL_NS = 500


def resistor_limits(nominal, relative, assembly=0):
    return (nominal * (1 - relative) - assembly, nominal * (1 + relative) + assembly)


def divider(top, bottom, shunt, switch):
    """Return open-circuit ratio and Thevenin resistance at the comparator."""
    parallel = top * bottom / (top + bottom)
    ratio = bottom / (top + bottom) * shunt / (shunt + switch + parallel)
    resistance = shunt * (switch + parallel) / (shunt + switch + parallel)
    return ratio, resistance


def ramp_crossing_ns(slew_v_per_us, start_v, end_v, target_v, tau_ns):
    """Find the threshold time for a falling ramp with a constant final value."""
    slope = slew_v_per_us / 1000
    fall_ns = (start_v - end_v) / slope

    def voltage(time_ns):
        ramp_ns = min(time_ns, fall_ns)
        filtered_at_ramp_end = start_v - slope * (
            ramp_ns - tau_ns * (1 - exp(-ramp_ns / tau_ns))
        )
        return end_v + (filtered_at_ramp_end - end_v) * exp(
            -(time_ns - ramp_ns) / tau_ns
        )

    low, high = 0.0, fall_ns + 30 * tau_ns
    for _ in range(60):
        middle = (low + high) / 2
        if voltage(middle) > target_v:
            low = middle
        else:
            high = middle
    return high


def rail_result(top, nominal, high_limit, cem_minimum, deep_fault):
    relative = 0.001 + 25e-6 * 165 + 0.0005
    corners = [
        divider(*values)
        for values in product(
            resistor_limits(top, relative, 0.05),
            resistor_limits(1000, relative, 0.05),
            resistor_limits(100_000, 0.03),
            (0, 4.5),
        )
    ]
    falling_thresholds = [
        (REFERENCE_V + voltage_error + bias * resistance) / ratio
        for (ratio, resistance), voltage_error, bias in product(
            corners,
            (-REFERENCE_AND_COMPARATOR_ERROR_V, REFERENCE_AND_COMPARATOR_ERROR_V),
            (-COMPARATOR_BIAS_A, COMPARATOR_BIAS_A),
        )
    ]
    overdrive_targets = [
        (REFERENCE_V - REFERENCE_AND_COMPARATOR_ERROR_V - OVERDRIVE_V
         - COMPARATOR_BIAS_A * resistance) / ratio
        for ratio, resistance in corners
    ]
    last_target = min(overdrive_targets)
    max_resistance = max(resistance for _, resistance in corners)

    def timings(capacitance_pf):
        tau_ns = max_resistance * capacitance_pf / 1000
        step_ns = tau_ns * log((high_limit - deep_fault) / (last_target - deep_fault))
        def elapsed_from_minimum(slew, target):
            crossing = ramp_crossing_ns(slew, nominal, deep_fault, target, tau_ns)
            return crossing - (nominal - cem_minimum) * 1000 / slew

        slews = (3, 2, 1, 0.5, 0.1)
        min_trip = min(falling_thresholds)
        return {
            "hard_step_worst_ns": round(step_ns + ELECTRONICS_ALLOWANCE_NS, 1),
            "ramp_ns_from_cem_minimum_by_slew_v_per_us": {
                str(slew): round(elapsed_from_minimum(slew, last_target) + ELECTRONICS_ALLOWANCE_NS, 1)
                for slew in slews
            },
            "worst_corner_time_to_0mv_without_electronics_ns_by_slew_v_per_us": {
                str(slew): round(elapsed_from_minimum(slew, min_trip), 1) for slew in slews
            },
        }

    ratio_nominal, _ = divider(top, 1000, 100_000, 2)
    return {
        "cem_invalid_reference_v": cem_minimum,
        "step_start_maximum_v": high_limit,
        "deep_fault_v": deep_fault,
        "falling_threshold_nominal_v": round(REFERENCE_V / ratio_nominal, 4),
        "falling_threshold_range_v": [round(min(falling_thresholds), 4),
                                      round(max(falling_thresholds), 4)],
        "rail_target_for_50mv_overdrive_v": round(last_target, 4),
        "max_thevenin_ohm": round(max_resistance, 2),
        "timing_by_input_capacitance_pf": {str(cap): timings(cap) for cap in (10, 20, 30)},
    }


def host_supply_thresholds():
    thresholds = [
        threshold * (1 + top / bottom) + current * top
        for top, bottom, threshold, current in product(
            resistor_limits(95_300, 0.027),
            resistor_limits(10_200, 0.027),
            resistor_limits(0.405, 0.02),
            (-25e-9, 25e-9),
        )
    ]
    return {
        "falling_range_v": [round(min(thresholds), 4), round(max(thresholds), 4)],
        "rising_upper_v": round(max(thresholds) * 1.03, 4),
    }


def output_checks():
    pull_min, pull_max = resistor_limits(3300, 0.01)
    series_min, series_max = resistor_limits(470, 0.01)
    parallel = pull_min * series_max / (pull_min + series_max)
    # CEM endpoint input plus U14 off-state leakage.
    high_min = 2.4 * pull_min / (pull_min + series_max) - 20e-6 * parallel
    # CEM endpoint and Ioff from both output drivers after both rails are off.
    floor = 30e-6 * pull_max
    return {
        "high_minimum_v_at_valid_3v3": round(high_min, 4),
        "driver_overlap_upper_ma": round(3.6 / series_min * 1000, 2),
        "passive_fall_to_0_8_v_ns_after_drivers_high_z_at_30pf":
            round(pull_max * 30 / 1000 * log((3.6 - floor) / (0.8 - floor)), 1),
    }


def divider_screen(top_range, nominal, high, cem_minimum, deep_fault, slew):
    """Find resistor-only limits with B1.6 tolerances and 30 pF input loading."""
    cases = []
    for top in top_range:
        result = rail_result(top, nominal, high, cem_minimum, deep_fault)
        times = result['timing_by_input_capacitance_pf']['30']
        low, high_threshold = result['falling_threshold_range_v']
        cases.append({
            'top_ohm': top,
            'falling_threshold_V': [low, high_threshold],
            'threshold_only_ns': times[
                'worst_corner_time_to_0mv_without_electronics_ns_by_slew_v_per_us'][str(slew)],
            'overdrive_and_electronics_ns': times['ramp_ns_from_cem_minimum_by_slew_v_per_us'][str(slew)],
        })
    legal_thresholds = [case for case in cases if case['falling_threshold_V'][1] < cem_minimum]
    latest_legal = legal_thresholds[-1]
    earliest_ideal = next(case for case in cases if case['threshold_only_ns'] <= CEM_TFAIL_NS)
    earliest_screen = next(case for case in cases if case['overdrive_and_electronics_ns'] <= CEM_TFAIL_NS)
    return {
        'slew_V_per_us': slew,
        'divider_top_sweep_ohm': [top_range.start, top_range.stop - 1, top_range.step],
        'highest_top_below_CEM_minimum': latest_legal,
        'lowest_top_to_cross_in_500ns_even_with_ideal_electronics': earliest_ideal,
        'lowest_top_for_50mV_overdrive_plus_60ns_in_500ns': earliest_screen,
        'legal_threshold_and_500ns_to_cross': any(
            case['threshold_only_ns'] <= CEM_TFAIL_NS for case in legal_thresholds),
        'legal_threshold_and_500ns_full_screen': any(
            case['overdrive_and_electronics_ns'] <= CEM_TFAIL_NS for case in legal_thresholds),
        'latest_legal_threshold_crossing_ns_with_zero_input_RC': round(
            (cem_minimum - latest_legal['falling_threshold_V'][0]) * 1000 / slew, 1),
    }


def main():
    data = {
        "cem_limit_ns": CEM_TFAIL_NS,
        "engineering_allowance_after_sense_ns": ELECTRONICS_ALLOWANCE_NS,
        "3v3_and_aux": rail_result(1300, 3.3, 3.6, 3.0, 2.5),
        "12v": rail_result(7500, 12.0, 12.96, 11.04, 9.70),
        "top_resistor_screen_only": {
            "12v": divider_screen(range(7400, 8351), 12.0, 12.96, 11.04, 9.70, 1),
            "3v3_and_aux": divider_screen(range(1240, 1441), 3.3, 3.6, 3.0, 2.5, 0.5),
        },
        "pi5v_uvlo": host_supply_thresholds(),
        "perst": output_checks(),
    }
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
