"""B1.8 steady threshold and slew timing model, using extracted U8 connectivity."""
import json

from b1_fast_reset_timing import CEM_TFAIL_NS
from b1_rail_reset_timing import (
    CURRENT_A, GENERAL_RESISTOR_ERROR, PRECISION_RESISTOR_ERROR, divider_corners, evaluate, slow_threshold, trip_limit,
)


# Conservative assembly and temperature budgets. The duplicated bias per pin
# covers the imbalance described under LT1715 Input Bias Current.
REFERENCE_ALLOWANCE_V = .006
LT1715_TRIP_AND_CM_PS_ALLOWANCE_V = .008
REFERENCE_FEED_ALLOWANCE_V = .010
GROUND_AND_COUPLING_ALLOWANCE_V = .003
TOTAL_LT1715_ERROR_V = (REFERENCE_ALLOWANCE_V + LT1715_TRIP_AND_CM_PS_ALLOWANCE_V
                       + REFERENCE_FEED_ALLOWANCE_V + GROUND_AND_COUPLING_ALLOWANCE_V)
LT1715_AND_SWITCH_CURRENT_A = 12.05e-6
RAIL_OUTPUT_PATH_NS = 65
LT1715_SMALL_OVERDRIVE_MV = 5
LT1715_STEP_SPEC_NS = 12


def rail_boundary(channel, top_error, error_v, current_a, overdrive_mv, bulk_uf, load_A, *, electronics_ns):
    input_pf = 30
    lower = channel['slot_valid_lower_V']
    minimum, maximum = channel['trip_band_V']
    gap = lower - minimum
    corners = divider_corners(channel['divider_top_ohm'], channel['divider_bottom_ohm'], top_error)
    tau = max(r for _, r in corners) * input_pf / 1000
    budget = CEM_TFAIL_NS - electronics_ns - tau
    assert budget > 0
    # An RC charged to the initial value lags an ongoing falling ramp
    # by at most one time constant.
    target = trip_limit(corners, error_v, current_a, -1, overdrive_mv / 1000)
    slew = load_A / bulk_uf  # V/us, continuous current sink after source opens
    return {
        'input_pF': input_pf,
        'overdrive_mV': overdrive_mv,
        'comparator_input_rc_ns': round(tau, 3),
        'voltage_gap_to_worst_static_trip_mV': round(gap * 1000, 3),
        'voltage_gap_to_worst_overdrive_mV': round((lower - target) * 1000, 3),
        'sufficient_linear_slew_V_per_us': round((lower - target) * 1000 / budget, 5),
        'zero_delay_minimum_slew_to_worst_static_trip_V_per_us': round(gap * 1000 / CEM_TFAIL_NS, 5),
        'shallow_test_V': round((lower + maximum) / 2, 6),
        'bulk_case': {
            'total_capacitance_uF': bulk_uf, 'constant_load_A': load_A,
            'fall_slew_V_per_us': round(slew, 9),
            'lower_limit_to_static_trip_us': round(gap / slew, 3),
            'lower_limit_to_perst_us': round((lower - target) / slew + (electronics_ns + tau) / 1000, 3),
        },
    }


def calculate(electronics_ns=RAIL_OUTPUT_PATH_NS):
    main_options = dict(error_v=TOTAL_LT1715_ERROR_V, current_a=LT1715_AND_SWITCH_CURRENT_A,
                        electronics_ns=electronics_ns, overdrives_mv=(5, 10, 50))
    main = evaluate(1540, 464, PRECISION_RESISTOR_ERROR, 12, 12.96, 11.04, 9.70, **main_options)
    logic = evaluate(88.7, 499, GENERAL_RESISTOR_ERROR, 3.3, 3.597, 3.003, 2.50, **main_options)
    aux = evaluate(88.7, 499, GENERAL_RESISTOR_ERROR, 3.3, 3.597, 3.003, 2.50,
                   error_v=.026, electronics_ns=electronics_ns)
    slow = {'12V': slow_threshold(20000, 1000), '3.3V': slow_threshold(4750, 1000),
            '3.3Vaux_optional': slow_threshold(47500, 10000)}
    # Table 3 sets the exact lower normal bound. Figure 10 gives the
    # rounded 3.00 V upper limit for the monitor's trip window.
    assert max(logic['trip_band_V'][1], aux['trip_band_V'][1]) < 3.00
    for name, data in [('12V', main), ('3.3V', logic), ('3.3Vaux_optional', aux)]:
        assert slow[name][1] < data['trip_band_V'][0]
    return {
        'status': 'TIMING_MODEL_REQUIRES_REAL_RAMP_AND_CONTACT_MEASUREMENT',
        'U8': {'MPN': 'LT1715IMS#TRPBF', 'datasheet_max_ns': LT1715_STEP_SPEC_NS,
               'datasheet_overdrive_mV': LT1715_SMALL_OVERDRIVE_MV, 'datasheet_input_step_mV': 100,
               'datasheet_load_pF': 10, 'assumed_comparator_output_path_total_ns': electronics_ns,
               'difference_from_500ns_at_12V_1V_per_us_30pF_ns':
                   round(500 - main['timing_by_input_pF']['30']['5']['ramp_ns']['1'], 1)},
        'U8_threshold_allowance_mV': {name: value * 1000 for name, value in {
            'reference': REFERENCE_ALLOWANCE_V, 'trip_common_mode_supply': LT1715_TRIP_AND_CM_PS_ALLOWANCE_V,
            'reference_feed': REFERENCE_FEED_ALLOWANCE_V, 'ground_coupling': GROUND_AND_COUPLING_ALLOWANCE_V,
            'total_excluding_sense_bias': TOTAL_LT1715_ERROR_V}.items()},
        'U8_bias_and_mux_leakage_uA': LT1715_AND_SWITCH_CURRENT_A * 1e6,
        '12V': main, '3.3V': logic, '3.3Vaux_optional': aux, 'slow_U5_trip_band_V': slow,
        'contact_discharge_screen': {
            '12V': rail_boundary(main, PRECISION_RESISTOR_ERROR, TOTAL_LT1715_ERROR_V,
                                 LT1715_AND_SWITCH_CURRENT_A, 5, 300, .5, electronics_ns=electronics_ns),
            '3.3V': rail_boundary(logic, GENERAL_RESISTOR_ERROR, TOTAL_LT1715_ERROR_V,
                                  LT1715_AND_SWITCH_CURRENT_A, 5, 1000, 1.0, electronics_ns=electronics_ns),
            '3.3Vaux_optional': rail_boundary(aux, GENERAL_RESISTOR_ERROR, .026, CURRENT_A, 50, 150, .075,
                                              electronics_ns=electronics_ns),
        },
        'limits': [
            'The 12 ns comparator maximum is for a 100 mV input step. It does not guarantee ramp delay.',
            f'The {electronics_ns} ns total comparator-to-JC1 budget requires electrical characterization.',
            'The 30 pF input model is a design envelope, not measured. Related low-power and simultaneous '
            'rail-loss cases require connector and Pi supply captures.',
        ],
    }


if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2))
