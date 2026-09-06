"""Adopted AUX divider, feed-forward and load-path allowance; no CAD writes."""
import argparse
import json
from pathlib import Path
from card_power_design import AUX_COMPONENTS, REGULATORS, RAILS, regulator_limits, threshold_limits
from calculate_card_operating_envelope import calculate as input_envelope, AUX_DIVIDER_CURRENT_BOUND_A


def calculate():
    reg = regulator_limits(**REGULATORS['AUX'])
    mon = threshold_limits(RAILS['AUX_2V5']['top'], RAILS['AUX_2V5']['bottom'])
    assert (RAILS['AUX_2V5']['top'], RAILS['AUX_2V5']['bottom']) == (15000, 2980)
    assert (RAILS['SERDES_2V5']['top'], RAILS['SERDES_2V5']['bottom']) == (15000, 2980)
    total = reg['minimum_dc']-.008-mon['maximum_release']
    peak = reg['maximum_dc']+.008
    cff = 3.3e-9
    rc = REGULATORS['AUX']['bottom']*cff
    # Bound the three divider currents at the FPGA rail's maximum voltage,
    # with every resistor at its low0.25% corner. Included in150mW overhead.
    div_i = peak/(sum((REGULATORS['AUX']['top'], REGULATORS['AUX']['bottom']))*.9975)+2*2.625/((15000+2980)*.9975)
    assert div_i < AUX_DIVIDER_CURRENT_BOUND_A
    inp = input_envelope()
    result = {
        'status':'ADOPTED_COMPONENT_VALUES_WITH_EXPLICIT_ROUTING_AND_ASSEMBLY_LIMITS',
        'values':AUX_COMPONENTS,
        'regulator':reg,'monitor':mon,
        'ripple_peak_allocation_mV':8,
        'allowances_mV':{
            'RAW_plus_local_copper_plus_bead_plus_adverse_GND_offset':total*1000,
            'after_2p5mV_bead_plus_local_historical_allocation':(total-.0025)*1000,
            'after_15mV_common_and_2p5mV_bead_plus_local':(total-.015-.0025)*1000,
            'positive_FPGA_GND_minus_supervisor_GND_before_fall_protection_is_lost':(mon['minimum_fall']-2.375)*1000,
            'upper_peak_before_2p625V_limit':(2.625-peak)*1000,
        },
        'C15':{'MPN':AUX_COMPONENTS['C15']['mpn'],'nominal_F':cff,
            'initial_tolerance':.02,'ideal_F_from_TI_equation':12e-6/REGULATORS['AUX']['bottom'],
            'nominal_Rbottom_Cff_us':rc*1e6,'deviation_from_12us_percent':(rc/12e-6-1)*100,
            'RC_us_initial_R0p1pct_C2pct':[rc*.999*.98*1e6,rc*1.001*1.02*1e6],
            'RC_us_screen_R0p25pct_C2pct_temperature0p6pct':[rc*.9975*.974*1e6,rc*1.0025*1.026*1e6],
            'TI_does_not_specify_a_separate_acceptable_RC_tolerance':True,
            'selected_rounded_value_requires_transient_validation':True},
        'divider_current_and_power':{'three_divider_current_upper_A':div_i,
            'extra_AUX_current_bound_A':AUX_DIVIDER_CURRENT_BOUND_A,
            'power_bound_W':2.625*AUX_DIVIDER_CURRENT_BOUND_A,
            'already_included_in_main_150mW_overhead':True},
        'input':{'steady_state':inp['steady_state'], 'AUX_pre_dropout_screen':inp['AUX_pre_dropout_screen']},
        'scope':[
            'Independent resistor initial0.1% plus25ppm/K*60K; comparator and bias extremes included.',
            '2.5mV is an old lumped allocation, not the measured existing post-bead copper drop.',
            'For final routing, subtract actual RAW shared drop, actual local copper, bead hot DCR and GND/noise from the21.6348mV total; do not subtract the lumped2.5mV again.',
            'Absolute GND difference also moves the FPGA-relative falling threshold; the3.9711mV figure is a maximum remaining allowance, not a proven GND offset.',
            'No guarantee is made about unbounded resistor soldering drift, long-term aging, rail overshoot, abrupt shorts or arbitrary FPGA software load.',
            'Stock0402 models are package illustrations; selected manufacturer maximum body heights are procurement limits.',
        ],
    }
    assert total>0 and peak<2.625 and mon['minimum_fall']>2.375
    return result


if __name__ == '__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args()
    data=json.dumps(calculate(),indent=2)+'\n'
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(data,encoding='utf-8',newline='\n')
    else:print(data,end='')
