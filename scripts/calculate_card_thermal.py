"""Engineering thermal/power envelopes, never a claim of measured temperatures.

Uses no PCB mutation or FPGA software. Run with --output to write the report.
All efficiencies and load profiles are explicit assumptions, not IC guarantees.
"""
import argparse
import json
import hashlib
from pathlib import Path

SOURCES = {
    'fpga_operating_limits':'https://www.latticesemi.com/view_document?document_id=50461',
    'fpga_package_reference':'https://www.latticesemi.com/view_document?document_id=210',
    'buck':'https://www.ti.com/lit/gpn/tps62825',
    'usb_buck':'https://www.ti.com/lit/gpn/tps62160',
    'ft232h':'https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf',
    'thermal_switch':'https://www.ti.com/lit/gpn/tmp302',
    'input_monitor':'https://www.ti.com/lit/ds/symlink/tps386000.pdf',
    'reset':'https://www.ti.com/lit/ds/symlink/tps3808.pdf',
    'timing_capacitor':'https://search.kemet.com/download/specsheet/C0603C123F3GACTU',
    'reset_capacitor':'https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRT1555C1H131FA02-01A-EN_PDF_CERAMICCAPACITORSMD',
    'thermal_metrics':'https://www.ti.com/lit/an/spra953c/spra953c.pdf',
}


def ct_delay(cap_f, channel=4, tolerance=.05, temperature_change_c=60):
    # TPS386000: min/max ICT tested at VCT=.5V; no added PCB leakage/parasitic.
    # Datasheet current-source nonlinearity remains a qualification condition.
    imin, imax = ((245e-9,355e-9) if channel == 1 else (235e-9,365e-9))
    drift = 30e-6*temperature_change_c
    return {'minimum_ms':cap_f*(1-tolerance)*(1-drift)*1.18/imax*1000,
            'nominal_ms':cap_f*1.238/300e-9*1000,
            'maximum_ms':cap_f*(1+tolerance)*(1+drift)*1.299/imin*1000}


def calculate():
    from card_power_design import design_limits
    from calculate_card_operating_envelope import CORE_CURRENT_A, IO_CURRENT_A, AUX_CURRENT_A, OVERHEAD_W
    regulator_limits = design_limits()['regulators']
    rails = [dict(ref='U3',net='CORE_1V1',voltage_v=1.1322,current_a=CORE_CURRENT_A),
             dict(ref='U4',net='IO_1V8',voltage_v=1.848,current_a=IO_CURRENT_A),
             dict(ref='U5',net='AUX_2V5',voltage_v=regulator_limits['AUX']['nominal'],current_a=AUX_CURRENT_A)]
    for rail in rails:
        rail['output_w'] = rail['voltage_v']*rail['current_a']
        rail['maximum_dc_voltage_v'] = regulator_limits[rail['net'].split('_')[0]]['maximum_dc']
        rail['maximum_dc_output_w'] = rail['maximum_dc_voltage_v']*rail['current_a']
        rail['local_loss_planning_w_at_80pct'] = rail['output_w']*(1/.8-1)+3.3*.008
    fpga = sum(rail['output_w'] for rail in rails)
    fpga_high = sum(rail['maximum_dc_output_w'] for rail in rails)
    efficiency_cases = []
    for efficiency in (.8,.75,.7):
        main = fpga/efficiency + OVERHEAD_W
        efficiency_cases.append({'assumed_efficiency':efficiency,'main_input_w_before_upstream_loss':main,
                                 'input_current_at_3V_a':main/3.,'profile_0p7A_headroom_w_at_3V':2.1-main,
                                 'maximum_dc_rail_case_w_before_upstream_loss':fpga_high/efficiency+OVERHEAD_W})
    # Treating all FPGA rail output as FPGA heat is conservative for this
    # limited load profile. It cannot bound an arbitrary FPGA configuration.
    targets = [{'ambient_c':ambient,
                'maximum_effective_rtheta_for_85C_K_per_W':(85-ambient)/fpga_high,
                'maximum_effective_rtheta_for_75C_target_K_per_W':(75-ambient)/fpga_high}
               for ambient in (35,50,60,70)]
    cin = ct_delay(12e-9,tolerance=.01)
    stage = ct_delay(1e-9)
    return {
        'status':'DESIGN_ENVELOPE_NOT_PHYSICAL_QUALIFICATION',
        'calculation_revision':5,'sources':SOURCES,
        'calculation_source_sha256':{name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                                    for name in ('card_power_design.py','calculate_card_operating_envelope.py','calculate_card_thermal.py')},
        'geometry_basis':{'PCB_geometry_used':False,'thermal_field_solution':False,
                          'scope':'Canonical rail voltage/load heat envelope only; no six- or eight-layer PCB temperature or PDN qualification is inferred.'},
        'input_envelope_document':'docs/card-input-operating-envelope.md',
        'main_overhead_planning_W':OVERHEAD_W,
        'RAW_current_bookkeeping':{'long_feed_C17_FB1_A':.080275,'long_feed_C17_FB2_A':.040225,'long_feed_total_A':.1205,
            'local_regulator_feedback_bound_A':.000160,'source_total_A':.12066,
            'scope':'Local R11/R12 feedback is inside150mW overhead; do not add its power again or put its160uA into both long branches. Final GND assigns that return to R12.2 instead of the U5 lump.'},
        'fpga_mpn':'LFE5UM-25F-8BG381C','fpga_recommended_junction_c':[0,85],
        'fpga_absolute_max_junction_c':125,'project_junction_target_c':75,
        'fpga_assigned_heat_w':fpga,'fpga_maximum_dc_rail_heat_w':fpga_high,'rails':rails,
        'main_efficiency_sensitivity':efficiency_cases,
        'usb_external_mode':{
            'VREGIN_54mA_typical_row_at_5V_w':5*.054,
            'PHY_separate_current_typical_max_mA':[30,60],
            'VREGIN_typical_plus_PHY_max_conservative_sensitivity_at_5p5V_w':5.5*(.054+.060),
            'bridge_branch_planning_allowance_w':5.5*.100,
            'main_stage_output_profile_w':3.3*.7,
            'U32_loss_at_80pct_w':3.3*.7*(1/.8-1),
            'high_voltage_main_output_planning_w':3.465*.7,
            'U32_loss_at_75pct_high_voltage_w':3.465*.7*(1/.75-1),
            'combined_high_voltage_75pct_100mA_planning_w':3.465*.7/.75+5.5*.100,
            'combined_high_voltage_75pct_114mA_sensitivity_w':3.465*.7/.75+5.5*.114,
            'basis':'0.7A main and 0.1A bridge/controller are operational allocations, not hard limits. Ireg54mA is typical in a table labelled exceptPHY; the separate PHY maximum must not disappear from a worst-case audit. Adding54+60mA is a conservative sensitivity, not a guaranteed maximum. Assumed efficiency is not a guaranteed floor. Do not add this whole-card total to component losses again.'},
        'allowable_effective_thermal_resistance':targets,
        'JEDEC_reference_only':{'device':'LFE5UM-25F caBGA 17x17mm 381',
                                'theta_JA_0lfm_K_per_W':21.5,'theta_JA_200lfm_K_per_W':15.8,
                                'theta_JA_500lfm_K_per_W':13.9,'theta_JB_K_per_W':11.7,
                                'theta_JC_K_per_W':6.8,
                                'not_actual_card_prediction':True},
        'thermal_inhibit':{'part':'TMP302ADRLR','trip_nominal_c':60,'trip_accuracy_max_c':2,
                           'release_nominal_c':50,'hysteresis_typical_only_c':10,
                           'sensor_to_junction_gradient_plus_overshoot_plus_uncertainty_budget_c':75-62,
                           'example_measurement_model_uncertainty_allowance_c':3,
                           'remaining_gradient_plus_overshoot_example_c':75-62-3,
                           'startup_design_basis_ms':35,'startup_note':'Typical in section8.2.3; within35ms in section9 application text; no electrical-characteristic maximum response delay.',
                           'periodic_update_rate_hz':None,'response_time_guaranteed_max_ms':None,
                           'automatic_restart':True,'firmware_dependency':False},
        'startup_timing':{'input_CT12nF_1pct_ms':cin,'conservative_downstream_CT1nF_ms':stage,
                          'U8_reset_delay_at130pF_ms':[.75,1.25,1.75],
                          'U8_engineering_allocation_ms':1.9,
                          'subtotal_nominal_ms':cin['nominal_ms']+3*stage['nominal_ms']+1.25,
                          'subtotal_max_calculated_ms':cin['maximum_ms']+3*stage['maximum_ms']+1.75,
                          'subtotal_with_U8_engineering_allocation_ms':cin['maximum_ms']+3*stage['maximum_ms']+1.9,
                          'excluded':'Supply rise; three actual rail ramps; sense and logic propagation; PCB CT leakage/parasitics; FPGA configuration and PCIe initialization. This is not a bounded complete startup maximum.',
                          'hot_start_mask_minimum_exceeds_sensor_basis':cin['minimum_ms']>35,
                          'thermal_only_release_restarts_input_CT':False},
        'open_items':['Actual X61 closed-cover local ambient and thermal resistance',
                      'Measured FPGA junction estimate with calibrated thermal model; IR surface alone is insufficient',
                      'Sensor placement gradient and dynamic thermal overshoot',
                      'Hot start, auto-restart behavior and independent USB bridge heating',
                      'Loss/efficiency, rail ripple and load profile at the qualified temperature',
                      'PCIe host reset/configuration readiness after the longer input qualification']}


if __name__ == '__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args()
    result=calculate()
    assert result['startup_timing']['hot_start_mask_minimum_exceeds_sensor_basis']
    assert result['fpga_assigned_heat_w'] < 1.512
    data=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(data,encoding='utf-8',newline='\n')
    else:print(data,end='')
