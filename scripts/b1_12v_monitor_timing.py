"""Corner and ramp model for the B1.10 CEM 12 V comparator schematic."""

import json
from itertools import product
from math import fsum

from b1_fast_reset_timing import CEM_TFAIL_NS, divider, ramp_crossing_ns, resistor_limits
from b1_cem_low_overdrive_timing import LT1715_AND_SWITCH_CURRENT_A, TOTAL_LT1715_ERROR_V
from b1_rail_reset_timing import CURRENT_A, evaluate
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
LOW_VOLTAGE_DIVIDER = (499, 2870)
LOW_VOLTAGE_RESISTOR_ERROR = .001 + 25e-6 * TEMPERATURE_SPAN_FROM_25_C + .0005


def partial_power():
    """Bound clamp currents and recheck the 3.3 V/AUX trip and RC delay."""
    rail_max = 3.597
    channels = {}
    for name, error, bias in (
        ('3.3V', TOTAL_LT1715_ERROR_V, LT1715_AND_SWITCH_CURRENT_A),
        ('3.3Vaux_optional', .026, CURRENT_A),
    ):
        top, bottom = LOW_VOLTAGE_DIVIDER
        top_min, _ = limits(top, .001, 25e-6)
        bottom_min, bottom_max = limits(bottom, .001, 25e-6)
        result = evaluate(top, bottom, LOW_VOLTAGE_RESISTOR_ERROR, 3.3, rail_max, 3.003, 2.50,
                          error_v=error, current_a=bias, electronics_ns=PATH_ALLOWANCE_NS,
                          overdrives_mv=(5, 10, 50), bottom_error=LOW_VOLTAGE_RESISTOR_ERROR)
        current = rail_max / top_min
        # Ideal zero-volt clamp, switch ON and zero on-resistance. At
        # VDD=0 the mux opens; this bound covers its preceding transition.
        result['old_sense_clamp_bound_mA'] = round(1e3 * rail_max / limits(88.7, .001, 25e-6)[0], 3)
        result['sense_clamp_current_bound_mA'] = round(1e3 * current, 3)
        result['upper_resistor_clamp_power_mW'] = round(1e3 * rail_max * current, 3)
        result['maximum_input_V_with_switch_off'] = round(rail_max * bottom_max / (top_min + bottom_max), 5)
        result['max_total_divider_dissipation_mW'] = round(1e3 * rail_max**2 / (top_min + bottom_min), 3)
        assert result['trip_band_V'][1] < 3.00
        assert result['timing_by_input_pF']['30']['50']['ramp_ns']['0.5'] < CEM_TFAIL_NS
        assert current < .010 and result['maximum_input_V_with_switch_off'] < 3.6
        channels[name] = result
    return channels


def ffc_supply():
    """Planning allocations for the fitted CEM 5 V branch and its input charge."""
    voltage = 5.25
    # U8 combines both stages and channels. U9 includes the unused channel.
    active_mA = {'U7':.07, 'U8':25, 'U9':15, 'U10':.15, 'U11':1.5, 'U12':.03,
                 'U13':1.5, 'U14':1, 'U16':.035, 'U17':1.5, 'U18':.7, 'U19':1.5, 'U20':.98,
                 'U21':.0007}
    # Include R53 via its driving output. Treat each path as pulling LOW
    # simultaneously, even where the topology prevents that combination.
    pull_ohms = {'R4':3600, 'R46':10000, 'R49':95300, 'R51':100000,
                 'R52':10000, 'R53':10000, 'R57':33000, 'R63':10000, 'R65':22000}
    pull_mA = {ref: 1000 * voltage / (ohms * .99) for ref, ohms in pull_ohms.items()}
    cem = sum(active_mA.values()) + sum(pull_mA.values())
    mini = 1000 * voltage / (3600 * .99)
    direct_uF = {'C14':4.7, 'C16':.01, **dict.fromkeys(
        ('C13','C17','C18','C19','C20','C21','C23','C24','C25','C27','C28'), .1), 'C29':1.0}
    total_uF = fsum(direct_uF.values())
    charge_uC = voltage * total_uF
    return {
        'planning_continuous_mA': {'CEM':round(cem,3), 'Mini':round(mini,3)},
        'pi_and_carrier_contact_rating_mA_each':500,
        'single_contact_current_margin_ratio':round(500/cem,2),
        'conditions_max_supply_V':voltage,
        'cem_active_allocations_mA':active_mA, 'cem_resistive_path_mA':pull_mA,
        'direct_cem_capacitance_uF_by_ref':direct_uF, 'direct_cem_nominal_uF':round(total_uF,2),
        'direct_cem_nominal_charge_uC':round(charge_uC,3),
        'linear_ramp_direct_cem_capacitor_current_mA': {str(ms):round(charge_uC/ms,3) for ms in (.1,1,10)},
    }


def host_isolation():
    fall = (4.3 * .985, 4.3 * 1.015)
    rise = (fall[0] + .175, fall[1] + .225)
    assert rise[1] < 4.75
    return {
        'U21_falling_trip_V': list(map(lambda value: round(value, 4), fall)),
        'U21_rising_trip_V': list(map(lambda value: round(value, 4), rise)),
        'rise_margin_to_4p75V_min_mV': round(1e3 * (4.75 - rise[1]), 1),
        'U21_cold_start_max_us': 350,
        'U21_fall_max_us_for_datasheet_test': 30,
        'U21_fall_test_condition': 'VIT+ to VIT- minus 10%, slew below 0.1 V/us, 10 pF output',
        'U7_select_transition_max_ns_for_datasheet_test': 55,
        'U7_select_test_condition': 'VDD 2.5 to 5.5 V, VS equals VDD, 200 ohm and 15 pF load',
        'U7_VDD_zero_input_limit_V': 3.6,
        'bench_required': ['Slow fall and return', 'Hard removal and driven discharge',
                           'Reverse current at JH2 with DUT power maintained', 'PERST# and recovery'],
    }


def limits(nominal, tolerance, tcr, extra=.0005):
    """Return independent resistor corners including assembly and aging allocations."""
    relative = tolerance + tcr * TEMPERATURE_SPAN_FROM_25_C + extra
    return resistor_limits(nominal, relative, .05)


def comparator_corners(sense_leakage_a=SENSE_LEAKAGE_A, precision_drift=.0005):
    """Return bounds for each combination of the fitted 12 V monitor parts."""
    ref_error = sum(REFERENCE_ERRORS_V.values())
    comparator_error = sum(INPUT_ERRORS_V.values())
    load_ranges = (
        limits(DIVIDER[0], .0001, 5e-6, precision_drift),
        limits(DIVIDER[1], .0001, 5e-6, precision_drift), limits(DIVIDER[2], .001, 25e-6),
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
        sense_error = comparator_error + sense_leakage_a*resistance
        yield {
            'gain': gain, 'resistance': resistance, 'top': top, 'bottom': bottom,
            'falling': ((local_ref_lo - sense_error - HALF_HYSTERESIS_MAX_V)/gain,
                        (local_ref_hi + sense_error)/gain),
            'rising': ((local_ref_lo - sense_error)/gain,
                       (local_ref_hi + sense_error + HALF_HYSTERESIS_MAX_V)/gain),
            'minimum_local_ref_V': (REFERENCE_V-ref_error)*ref_gain,
            'reference_discharge_A': (REFERENCE_V+ref_error)/isolation,
        }


def local_ramp_input_ns(corners, slew, overdrive_v, capacitance_pf, end_v=9.70):
    """Time from 11.04 V until every modeled input reaches the requested overdrive."""
    targets = [(corner['falling'][0] - overdrive_v/corner['gain'],
                corner['resistance'] * capacitance_pf / 1000) for corner in corners]
    if any(target <= end_v for target, _ in targets):
        return None
    rail_crossing_ns = (12.0 - POWER_RANGE_V[0])*1000/slew
    return max(ramp_crossing_ns(slew, 12.0, end_v, target, tau_ns) - rail_crossing_ns
               for target, tau_ns in targets)


def fault_sensitivity(corners, top_power_mw):
    """Show the margin for shallow faults, probing, and reduced resistor power."""
    ramp_limits = {}
    for capacitance in (10, 30, 45, 60):
        ramp_limits[str(capacitance)] = {}
        for slew in (.1, .25, .5, .75, 1, 2):
            input_ns = local_ramp_input_ns(corners, slew, .010, capacitance)
            ramp_limits[str(capacitance)][str(slew)] = {
                'input_ns': round(input_ns, 3),
                'remaining_to_500ns_ns': round(CEM_TFAIL_NS - input_ns, 3),
                'modeled_total_ns': round(input_ns + PATH_ALLOWANCE_NS, 3),
            }
    # The lowest falling threshold and the lowest 10 mV target apply across all corners.
    shallow_targets = {
        str(mv): round(min(c['falling'][0] - mv/1000/c['gain'] for c in corners), 6)
        for mv in (0, 5, 10)
    }
    combined_stress = list(comparator_corners(sense_leakage_a=110e-9, precision_drift=.001))
    stressed_fall = [value for c in combined_stress for value in c['falling']]
    stressed_rise = [value for c in combined_stress for value in c['rising']]

    # Stackpole RNCF0603 100 mW to 70 C, linearly reducing to zero at 155 C.
    derating = {str(temp): round(100 * min(1.0, (155 - temp)/(155 - 70)), 3)
                for temp in (25, 70, 85, 100, 105, 125)}
    return {
        'overdrive_10mV_deep_ramps_by_input_pF_and_V_per_us': ramp_limits,
        'steady_end_voltage_must_be_below_V_by_overdrive_mV': shallow_targets,
        'extra_drift_and_leakage_sensitivity': {
            'precision_resistor_drift_budget_fraction': .001,
            'sense_leakage_A': 110e-9,
            'falling_trip_V': [round(min(stressed_fall), 6), round(max(stressed_fall), 6)],
            'rising_trip_V': [round(min(stressed_rise), 6), round(max(stressed_rise), 6)],
            'modeled_total_ns_at_0p5V_per_us_10mV_30pF': round(
                local_ramp_input_ns(combined_stress, .5, .010, CAPACITANCE_PF) + PATH_ALLOWANCE_NS, 3),
        },
        'R39_RNCF0603TKY1K50': {
            'continuous_limit_mW_by_local_ambient_C': derating,
            'headroom_mW_at_85C': round(derating['85'] - top_power_mw, 3),
            'ambient_ceiling_C_for_12p96V_dc_model': round(155 - top_power_mw / 100 * (155 - 70), 3),
            'zero_volt_clamp_transient_bound_mW': round(
                1000 * POWER_RANGE_V[1]**2 / min(c['top'] for c in corners), 3),
        },
    }


def calculate():
    comparator_error = sum(INPUT_ERRORS_V.values())
    rail_min, rail_max = POWER_RANGE_V
    corners = list(comparator_corners())
    trip_fall = [bound for corner in corners for bound in corner['falling']]
    trip_rise = [bound for corner in corners for bound in corner['rising']]
    tau = [corner['resistance'] * CAPACITANCE_PF / 1000 for corner in corners]
    ref_presence = []
    divider_tap_max, current_max, top_power_max = 0, 0, 0
    monitor_resistors = limits(10000, .01, 100e-6, .01)
    for supply, upper, lower in product((4.75, 5.25), monitor_resistors, monitor_resistors):
        threshold = supply * lower / (upper + lower)
        error = comparator_error + HALF_HYSTERESIS_MAX_V + 20e-9 * (upper * lower) / (upper + lower)
        ref_presence.extend((threshold - error, threshold + error))
    for corner in corners:
        top, bottom = corner['top'], corner['bottom']
        tap = rail_max*bottom/(top+bottom)
        divider_tap_max = max(divider_tap_max, tap)
        top_power_max = max(top_power_max, top*(rail_max/(top+bottom))**2)
        current_max = max(current_max, corner['reference_discharge_A'])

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
        'partial_power_3p3V_channels': partial_power(),
        'host_5V_sense_isolation': host_isolation(),
        'pi_5V_ffc_budget': ffc_supply(),
        'timing_ns_from_11p04V': {str(mv): {str(slew): round(
                                              local_ramp_input_ns(corners, slew, mv/1000, CAPACITANCE_PF)
                                              + PATH_ALLOWANCE_NS, 3)
                                            for slew in (2,1,.5,.1,.5/300)}
                                    for mv in (5,10)},
    }
    report['baseline_B1.9_ns_at_0p5V_per_us_5mV'] = baseline_timing()[
        'socket_local_fault_without_source_warning']['12V']['timing_by_input_pF']['30']['5']['ramp_ns']['0.5']
    report['12V_fault_sensitivity'] = fault_sensitivity(corners, 1000*top_power_max)
    assert min(trip_fall) >= 9.7 and max(trip_fall) <= rail_min-CANDIDATE_GUARD_V
    assert max(trip_rise)<rail_min and report['timing_ns_from_11p04V']['10']['0.5'] < CEM_TFAIL_NS
    assert divider_tap_max < 3.6 and current_max < .010
    assert max(ref_presence) < min(corner['minimum_local_ref_V'] for corner in corners)
    return report


if __name__=='__main__':
    print(json.dumps(calculate(),indent=2))
