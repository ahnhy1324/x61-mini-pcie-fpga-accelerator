"""B1.8 steady threshold and slew timing model, using extracted U8 connectivity."""
import json

from b1_rail_reset_timing import (
    GENERAL_RESISTOR_ERROR, PRECISION_RESISTOR_ERROR, evaluate, slow_threshold,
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


def calculate():
    main_options = dict(error_v=TOTAL_LT1715_ERROR_V, current_a=LT1715_AND_SWITCH_CURRENT_A,
                        electronics_ns=RAIL_OUTPUT_PATH_NS, overdrives_mv=(5, 10, 50))
    main = evaluate(1540, 464, PRECISION_RESISTOR_ERROR, 12, 12.96, 11.04, 9.70, **main_options)
    logic = evaluate(88.7, 499, GENERAL_RESISTOR_ERROR, 3.3, 3.60, 3.00, 2.50, **main_options)
    aux = evaluate(88.7, 499, GENERAL_RESISTOR_ERROR, 3.3, 3.60, 3.00, 2.50,
                   error_v=.026, electronics_ns=RAIL_OUTPUT_PATH_NS)
    slow = {'12V': slow_threshold(20000, 1000), '3.3V': slow_threshold(4750, 1000),
            '3.3Vaux_optional': slow_threshold(47500, 10000)}
    for name, data in [('12V', main), ('3.3V', logic), ('3.3Vaux_optional', aux)]:
        assert slow[name][1] < data['trip_band_V'][0]
    return {
        'status': 'TIMING_MODEL_REQUIRES_REAL_RAMP_AND_CONTACT_MEASUREMENT',
        'U8': {'MPN': 'LT1715IMS#TRPBF', 'datasheet_max_ns': LT1715_STEP_SPEC_NS,
               'datasheet_overdrive_mV': LT1715_SMALL_OVERDRIVE_MV, 'datasheet_input_step_mV': 100,
               'datasheet_load_pF': 10, 'assumed_comparator_output_path_total_ns': RAIL_OUTPUT_PATH_NS,
               'difference_from_500ns_at_12V_1V_per_us_30pF_ns':
                   round(500 - main['timing_by_input_pF']['30']['5']['ramp_ns']['1'], 1)},
        'U8_threshold_allowance_mV': {name: value * 1000 for name, value in {
            'reference': REFERENCE_ALLOWANCE_V, 'trip_common_mode_supply': LT1715_TRIP_AND_CM_PS_ALLOWANCE_V,
            'reference_feed': REFERENCE_FEED_ALLOWANCE_V, 'ground_coupling': GROUND_AND_COUPLING_ALLOWANCE_V,
            'total_excluding_sense_bias': TOTAL_LT1715_ERROR_V}.items()},
        'U8_bias_and_mux_leakage_uA': LT1715_AND_SWITCH_CURRENT_A * 1e6,
        '12V': main, '3.3V': logic, '3.3Vaux_optional': aux, 'slow_U5_trip_band_V': slow,
        'limits': [
            'The 12 ns comparator maximum is for a 100 mV input step. It does not guarantee ramp delay.',
            'The 65 ns total comparator-to-JC1 budget requires electrical characterization.',
            'The 30 pF input model is a design envelope, not measured. Related low-power and simultaneous '
            'rail-loss cases require connector and Pi supply captures.',
        ],
    }


if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2))
