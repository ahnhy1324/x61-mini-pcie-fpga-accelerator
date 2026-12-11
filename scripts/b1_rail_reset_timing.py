"""B1.7 comparator input and release threshold screen, using the fitted BOM."""
import json
from itertools import product
from math import log

from b1_fast_reset_timing import divider, ramp_crossing_ns, resistor_limits


REFERENCE_V = 2.5
# 6 mV reference (initial, temperature, line/load and assembly allowance),
# 10 mV comparator offset plus full hysteresis and 6 mV reference-feed drop
# and remaining board allocation. These are engineering screening bounds.
ERROR_V = .006 + .010 + .006
CURRENT_A = 5.05e-6  # Comparator and TMUX1511 signal-pin leakage
ELECTRONICS_NS = 60
REFERENCE_RESISTOR_MIN_OHM = 270 * (1 - .03)
PRECISION_RESISTOR_ERROR = .0005 + 165 * 10e-6 + .0005
GENERAL_RESISTOR_ERROR = .001 + 165 * 25e-6 + .0005


def divider_corners(top, bottom, top_error, bottom_error=PRECISION_RESISTOR_ERROR):
    return [divider(*values) for values in product(
        resistor_limits(top, top_error, .05),
        resistor_limits(bottom, bottom_error, .05),
        (97_000, 103_000), (0, 4.5))]


def trip_limit(corners, error_v, current_a, sign, overdrive=0):
    samples = [(REFERENCE_V + sign * (error_v + current_a * r) - overdrive) / ratio
               for ratio, r in corners]
    return min(samples) if sign < 0 else max(samples)


def evaluate(top, bottom, top_error, nominal, start, lower, fault, *,
             error_v=ERROR_V, current_a=CURRENT_A, electronics_ns=ELECTRONICS_NS,
             overdrives_mv=(10, 50), bottom_error=PRECISION_RESISTOR_ERROR):
    """Evaluate one rail using the specified comparator and analog tolerances."""
    corners = divider_corners(top, bottom, top_error, bottom_error)
    resistance = max(r for _, r in corners)

    def timing(cap_pf, overdrive):
        tau = resistance * cap_pf / 1000
        target = trip_limit(corners, error_v, current_a, -1, overdrive)
        return {
            'step_ns': round(tau * log((start - fault) / (target - fault)) + electronics_ns, 1),
            'ramp_ns': {
                str(slew): round(ramp_crossing_ns(slew, nominal, fault, target, tau)
                                 - (nominal - lower) * 1000 / slew + electronics_ns, 1)
                for slew in (3, 2, 1, .5, .1)
            },
        }

    bounds = [trip_limit(corners, error_v, current_a, sign) for sign in (-1, 1)]
    assert fault < bounds[0] < bounds[1] < lower
    max_power = start ** 2 / (top * (1 - top_error) + bottom * (1 - bottom_error))
    return {
        'divider_top_ohm': top, 'divider_bottom_ohm': bottom,
        'slot_valid_lower_V': lower, 'trip_band_V': [round(value, 6) for value in bounds],
        'distance_from_high_trip_to_slot_valid_mV': round((lower - bounds[1]) * 1000, 1),
        'thevenin_max_ohm': round(resistance, 2),
        'divider_total_dissipation_bound_mW': round(max_power * 1000, 1),
        'timing_by_input_pF': {
            str(cap): {str(mv): timing(cap, mv / 1000) for mv in overdrives_mv} for cap in (10, 20, 30)
        },
    }


def slow_threshold(top, bottom):
    """U5 LTC2962 adjustable input bounds, with the B1 passive allowance."""
    error = .001 + 65 * 25e-6 + .0005
    return [round((.5 + sign * .0025) *
                  (1 + (top * (1 + sign * error) + sign * .05) /
                   (bottom * (1 - sign * error) - sign * .05))
                  + sign * 15e-9 * top, 6) for sign in (-1, 1)]


def calculate():
    main = evaluate(1540, 464, PRECISION_RESISTOR_ERROR, 12.0, 12.96, 11.04, 9.70)
    aux = evaluate(88.7, 499, GENERAL_RESISTOR_ERROR, 3.3, 3.60, 3.00, 2.50)
    slow = {'12V': slow_threshold(20000, 1000), '3.3V': slow_threshold(4750, 1000),
            '3.3Vaux_optional': slow_threshold(47500, 10000)}
    assert slow['12V'][1] < main['trip_band_V'][0]
    assert max(slow['3.3V'][1], slow['3.3Vaux_optional'][1]) < aux['trip_band_V'][0]
    return {
        'status': 'ANALOG_CORNER_SCREEN_REQUIRES_CONNECTOR_MEASUREMENT',
        'reference': {'MPN': 'REF3425IDBVR', 'nominal_V': REFERENCE_V,
                      'total_threshold_voltage_error_V': ERROR_V,
                      'R54_ohm': 270,
                      'maximum_reference_discharge_current_mA_using_2p506V': round(
                          2.506 / REFERENCE_RESISTOR_MIN_OHM * 1000, 2)},
        'simultaneous_power_down_reference_limit_is_total_for_three_inputs': True,
        'electronics_allowance_ns': ELECTRONICS_NS, 'comparator_and_switch_A': CURRENT_A,
        '12V': main, '3.3V_and_AUX': aux, 'slow_U5_trip_band_V': slow,
        'limits': ['50 mV uses the comparator data-sheet overdrive condition. 60 ns is an assumed system budget.',
                   '10 mV uses typical dispersion data. It is a planning estimate, not a bound.',
                   'Steep power steps and stated linear ramps model the sensing channel, not the host, '
                   'simultaneous Pi supply loss, shallow faults, repeat pulses or REFCLK timing.'],
    }


if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2))
