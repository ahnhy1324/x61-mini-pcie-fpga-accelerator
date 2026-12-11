"""Corner and ramp model for the B1.10 CEM 12 V comparator schematic."""

import json
from itertools import product

from b1_fast_reset_timing import CEM_TFAIL_NS, divider, ramp_crossing_ns, resistor_limits
from b1_source_power_good_timing import calculate as baseline_timing


POWER_RANGE_V = (11.04, 12.96)
TEMPERATURE_C = (-40, 125)
TEMPERATURE_SPAN_FROM_25_C = 100
CANDIDATE_GUARD_V = .020
DIVIDER = (1500, 499, 68)
REFERENCE_V = 3.0
REFERENCE_ERRORS_V = {
    'initial': .0006, 'solder_shift': .0006, 'temperature_from_25C': .0006,
    'line_regulation_at_4p75_to_5p25_V': .000065, 'load_regulation_30uA': .000011,
    'uncharacterized_aging_and_thermal_hysteresis_allocation': .000424,
}
INPUT_ERRORS_V = {
    'comparator_offset_at_datasheet_test_condition': .0045,
    'supply_and_common_mode_allocation': .001,
    'sense_return_and_coupling_allocation': .002,
}
HALF_HYSTERESIS_MAX_V = .00175
SENSE_LEAKAGE_A = 60e-9
REFERENCE_LEAKAGE_A = 20e-9
CAPACITANCE_PF = 30
PATH_ALLOWANCE_NS = 100


def limits(nominal, tolerance, tcr, extra=.0005):
    """Return independent resistor corners including assembly and aging allocations."""
    relative = tolerance + tcr * TEMPERATURE_SPAN_FROM_25_C + extra
    return resistor_limits(nominal, relative, .05)


def calculate():
    ref_error = sum(REFERENCE_ERRORS_V.values())
    comparator_error = sum(INPUT_ERRORS_V.values())
    rail_min, rail_max = POWER_RANGE_V
    trip_fall, trip_rise, ref_presence, tau, paths = [], [], [], [], []
    divider_tap_max, current_max, top_power_max = 0, 0, 0
    monitor_resistors = limits(10000, .01, 100e-6, .01)
    for supply, upper, lower in product((4.75, 5.25), monitor_resistors, monitor_resistors):
        threshold = supply * lower / (upper + lower)
        error = comparator_error + HALF_HYSTERESIS_MAX_V + 20e-9 * (upper * lower) / (upper + lower)
        ref_presence.extend((threshold - error, threshold + error))
    load_ranges = (
        limits(DIVIDER[0], .0001, 5e-6), limits(DIVIDER[1], .0001, 5e-6), limits(DIVIDER[2], .001, 25e-6),
        limits(390, .01, 100e-6, .01), limits(150000, .01, 100e-6, .01),
        (97000, 103000), (0, 4.5),
    )
    for top, lower, trim, isolation, bleed, sense_pulldown, switch in product(*load_ranges):
        bottom = lower + trim
        gain, resistance = divider(top, bottom, sense_pulldown, switch)
        ref_gain = bleed/(bleed+isolation)
        ref_source_z = bleed*isolation/(bleed+isolation)
        local_ref_lo = (REFERENCE_V-ref_error)*ref_gain - REFERENCE_LEAKAGE_A*ref_source_z
        local_ref_hi = (REFERENCE_V+ref_error)*ref_gain + REFERENCE_LEAKAGE_A*ref_source_z
        sense_error = comparator_error + SENSE_LEAKAGE_A*resistance
        lower_falling = (local_ref_lo - sense_error - HALF_HYSTERESIS_MAX_V)/gain
        upper_falling = (local_ref_hi + sense_error)/gain
        trip_fall.extend((lower_falling, upper_falling))
        trip_rise.extend(((local_ref_lo - sense_error)/gain,
                          (local_ref_hi + sense_error + HALF_HYSTERESIS_MAX_V)/gain))
        time_constant = resistance * CAPACITANCE_PF / 1000
        tau.append(time_constant)
        paths.append((gain, lower_falling, time_constant))
        tap = rail_max*bottom/(top+bottom)
        divider_tap_max = max(divider_tap_max, tap)
        top_power_max = max(top_power_max, top*(rail_max/(top+bottom))**2)
        current_max = max(current_max, (REFERENCE_V+ref_error)/isolation)

    def delay(slew, overdrive):
        deep_fault = 9.70
        return max(ramp_crossing_ns(slew, 12.0, deep_fault, falling - overdrive/gain, delay_ns)
                   - (12.0 - rail_min)*1000/slew + PATH_ALLOWANCE_NS
                   for gain, falling, delay_ns in paths)

    def span(data):
        return [round(min(data),6), round(max(data),6)]

    report = {
        'revision': 'B1.10',
        'design_status': 'Schematic and engineering estimate. Local fault timing awaits physical verification.',
        'power_range_V': POWER_RANGE_V,
        'temperature_C': TEMPERATURE_C,
        'reference_errors_mV': {k: v*1000 for k,v in REFERENCE_ERRORS_V.items()},
        'input_errors_mV': {k: v*1000 for k,v in INPUT_ERRORS_V.items()},
        'input_capacitance_pF': CAPACITANCE_PF,
        'path_allowance_ns': PATH_ALLOWANCE_NS,
        'sense_rc_ns': span(tau),
        'falling_trip_V': span(trip_fall),
        'rising_trip_V': span(trip_rise),
        'nominal_divider_resistors_ohm': DIVIDER,
        'normal_falling_threshold_guard_mV': round(1000*(rail_min-max(trip_fall)),3),
        'reference_presence_threshold_V_at_U18_pin5': span(ref_presence),
        'maximum_ref_discharge_bound_mA_at_VDD_zero': round(current_max*1000,3),
        'maximum_switch_input_with_switch_off_V': round(divider_tap_max,5),
        'upper_resistor_power_mW_at_12p96V': round(1000*top_power_max,3),
        'timing_ns_from_11p04V': {str(mv): {str(slew): round(delay(slew, mv/1000),3)
                                            for slew in (2,1,.5,.1,.5/300)}
                                    for mv in (5,10)},
    }
    report['baseline_B1.9_ns_at_0p5V_per_us_5mV'] = baseline_timing()[
        'socket_local_fault_without_source_warning']['12V']['timing_by_input_pF']['30']['5']['ramp_ns']['0.5']
    assert min(trip_fall) >= 9.7 and max(trip_fall) <= rail_min-CANDIDATE_GUARD_V
    assert max(trip_rise)<rail_min and report['timing_ns_from_11p04V']['10']['0.5'] < CEM_TFAIL_NS
    assert divider_tap_max < 3.6 and current_max < .010
    assert max(ref_presence) < (REFERENCE_V-ref_error) * min(load_ranges[4]) / (min(load_ranges[4])+max(load_ranges[3]))
    return report


if __name__=='__main__':
    print(json.dumps(calculate(),indent=2))
