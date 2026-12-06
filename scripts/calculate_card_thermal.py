"""Engineering thermal/power envelopes, never a claim of measured temperatures.

Uses no PCB mutation or FPGA software. Run with --output to write the report.
All efficiencies and load profiles are explicit assumptions, not IC guarantees.
"""
import argparse
import json
import hashlib
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from check_card_direct_monitor import read_netlist, startup_timing

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'hardware/x61_accel_a3'
REVIEW = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'
PROJECT_TARGET_C = 75
FPGA_LIMIT_C = 85

SOURCES = {
    'fpga_operating_limits':'https://www.latticesemi.com/view_document?document_id=50461',
    'fpga_package_reference':'https://www.latticesemi.com/view_document?document_id=210',
    'buck':'https://www.ti.com/lit/gpn/tps62825',
    'usb_buck':'https://www.ti.com/lit/gpn/tps62160',
    'ft232h':'https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf',
    'thermal_switch':'https://www.ti.com/lit/gpn/tmp302',
    'input_monitor':'https://www.ti.com/lit/ds/symlink/tps386000.pdf',
    'reset':'https://www.ti.com/lit/ds/symlink/tps3808.pdf',
    'core_monitor':'https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf',
    'input_timing_capacitors':'https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2608.ashx?la=en-us#page=169',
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


def checked_thermal_circuit(fresh_netlist):
    with ZipFile(REVIEW) as archive:
        manifest = json.loads(archive.read('Evidence/a3-routed-review.json'))
        source_hashes = {name: digest for name, digest in manifest['project_files_sha256'].items()
                         if name.endswith(('.kicad_sch', '.kicad_sym')) or name == 'sym-lib-table'}
        assert sum(name.endswith('.kicad_sch') for name in source_hashes) == 17
        for name, digest in source_hashes.items():
            live = (PROJECT / name).read_bytes()
            assert live == archive.read(f'Hardware/Card/{name}')
            assert hashlib.sha256(live).hexdigest() == digest, name
        archive_netlist = archive.read('Evidence/net.xml')
        assert hashlib.sha256(archive_netlist).hexdigest() == manifest['output_sha256']['net.xml']
    nets, parts = read_netlist(BytesIO(archive_netlist))
    if fresh_netlist is not None:
        assert read_netlist(fresh_netlist) == (nets, parts), 'Fresh KiCad netlist differs from the review archive'

    connections = {
        'GND': {'U42.1', 'U42.2', 'C151.2', 'TP11.1', 'U8.5', 'U8.7'},
        'VIN_PROTECTED': {'U42.4', 'U42.5', 'U42.6', 'C151.1', 'R116.1', 'U20.1', 'U20.14', 'TP7.1'},
        'INPUT_OK': {'U42.3', 'U20.16', 'R116.2', 'U4.1', 'U22.1', 'TP35.1'},
        'SENSE_VIN_PROTECTED': {'U20.9', 'R114.2', 'R115.1'},
        'CT_VIN_MONITOR': {'U20.4', 'C147.1', 'C166.1'},
        'CT_U20_1': {'U20.5', 'C140.1'},
        'CT_SERDES_AUX_MONITOR': {'U20.3', 'C146.1'},
        'CT_U20_4': {'U20.2', 'C143.1'},
        'CT_CORE_GROUP': {'U43.7', 'C144.1'},
        'CT_U8_RESET': {'U8.3', 'C152.1'},
        'PROGRAM_N': {'U8.6', 'U1.W3', 'TP1.1'},
    }
    assert 'U21' not in parts
    assert parts['U1'][2] == 'LFE5UM-25F-8BG381C'
    assert parts['U42'][2] == 'TMP302ADRLR' and parts['U20'][0] == 'TPS386000RGPR'
    assert parts['U43'][2] == 'LTC2962HUD#PBF' and parts['U8'][0] == 'TPS3808G18DRVR'
    assert parts['R116'][0] == '91k 1%' and parts['C151'][0] == '100n 10V X7R'
    assert {('U42', str(pin)) for pin in range(1, 7)} == {pin for pins in nets.values()
                                                            for pin in pins if pin[0] == 'U42'}
    for name, pins in connections.items():
        actual = {'.'.join(pin) for pin in nets[name]}
        assert pins <= actual, (name, pins - actual)
        if name.startswith('CT_') or name == 'INPUT_OK':
            assert pins == actual, (name, actual - pins)
    timing_parts = {
        'C147': 'GRM1555C1H562GE01D', 'C166': 'GRM1555C1H682GE01D',
        'C140': 'GRM0335C1H102JE01D', 'C143': 'GRM0335C1H102JE01D', 'C146': 'GRM0335C1H102JE01D',
        'C144': 'GRT1555C1H471FA02D', 'C152': 'GRT1555C1H131FA02D',
    }
    for ref, mpn in timing_parts.items():
        assert parts[ref][2] == mpn and (ref, '2') in nets['GND'], ref
    timing = startup_timing(nets, supervisor_mr_pin='4')
    assert timing == manifest['verification']['startup_timing'], 'The archive timing evidence needs regeneration'
    proof = {'netlist_member': 'Evidence/net.xml', 'schematic_inputs_sha256': source_hashes,
             'connections': {net: sorted(pins) for net, pins in connections.items()},
             'timing_capacitors': {ref: {'mpn': mpn, 'value': parts[ref][0]} for ref, mpn in timing_parts.items()}}
    return proof, timing


def calculate(fresh_netlist=None):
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
                'maximum_effective_rtheta_for_85C_K_per_W':(FPGA_LIMIT_C-ambient)/fpga_high,
                'maximum_effective_rtheta_for_75C_target_K_per_W':(PROJECT_TARGET_C-ambient)/fpga_high}
               for ambient in (35,50,60,70)]
    circuit, timing = checked_thermal_circuit(fresh_netlist)
    uncertainty_c = 3
    accuracy_c = 2
    typical_hysteresis_c = 10
    trip_screen = []
    # TI TMP302 Table 1. Alternate settings use the same HYSTSET=VS.
    for variant, base in (('TMP302A', 50), ('TMP302B', 70)):
        for offset, strap in ((0, ('GND', 'GND')), (5, ('GND', 'VS')),
                              (10, ('VS', 'GND')), (15, ('VS', 'VS'))):
            nominal = base + offset
            late_trip = nominal + accuracy_c
            trip_screen.append({'variant': variant, 'tripset1': strap[0], 'tripset0': strap[1],
                                'trip_nominal_c': nominal, 'trip_range_c': [nominal - accuracy_c, late_trip],
                                'typical_release_c': nominal - typical_hysteresis_c,
                                'budget_to_target_c': PROJECT_TARGET_C - late_trip,
                                'budget_to_limit_c': FPGA_LIMIT_C - late_trip,
                                'budget_to_target_after_example_uncertainty_c': PROJECT_TARGET_C - late_trip - uncertainty_c,
                                'installed': variant == 'TMP302A' and strap == ('VS', 'GND')})
    installed = next(row for row in trip_screen if row['installed'])
    timing['hot_start_mask_model_margin_ms'] = timing['u20_input_model_min_ms'] - timing['tmp302_typical_startup_ms']
    # TPS386000 eq. 8 adds 0.5 ms in its typical CT programming relation.
    # Apply as a sensitivity to the three serial TPS386000 stages.
    timing['serial_subtotal_with_typical_ct_offsets_ms'] = timing['serial_subtotal_with_u43_estimate_ms'] + 3 * .5
    timing['thermal_only_release_restarts_input_CT'] = False
    timing['thermal_only_release_condition'] = ('U20 supply and SENSE2 remain valid. U42 pulls the shared RESET2 output net, '
                                               'and is not connected to the SENSE2 divider or MR input. MR acts on channel 1 only.')
    timing['excluded'] = ('Actual ramp and propagation, CT source nonlinearity, offset and leakage/parasitics, '
                          'FPGA configuration and PCIe initialization. The sum is a timing estimate.')
    return {
        'status':'DESIGN_ENVELOPE_NOT_PHYSICAL_QUALIFICATION',
        'calculation_revision':6,'sources':SOURCES,
        'calculation_source_sha256':{name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                                    for name in ('card_power_design.py','calculate_card_operating_envelope.py',
                                                 'check_card_direct_monitor.py','calculate_card_thermal.py')},
        'verified_circuit': circuit,
        'geometry_basis':{'PCB_geometry_used':False,'thermal_field_solution':False,
                          'scope':'Canonical rail voltage/load heat envelope only; no six- or eight-layer PCB temperature or PDN qualification is inferred.'},
        'input_envelope_document':'docs/card-input-operating-envelope.md',
        'main_overhead_planning_W':OVERHEAD_W,
        'RAW_current_bookkeeping':{'long_feed_C17_FB1_A':.080275,'long_feed_C17_FB2_A':.040225,'long_feed_total_A':.1205,
            'local_regulator_feedback_bound_A':.000160,'source_total_A':.12066,
            'scope':'Local R11/R12 feedback is inside150mW overhead; do not add its power again or put its160uA into both long branches. Final GND assigns that return to R12.2 instead of the U5 lump.'},
        'fpga_mpn':'LFE5UM-25F-8BG381C','fpga_recommended_junction_c':[0, FPGA_LIMIT_C],
        'fpga_absolute_max_junction_c':125,'project_junction_target_c':PROJECT_TARGET_C,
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
        'thermal_inhibit':{'part':'TMP302ADRLR','trip_nominal_c':installed['trip_nominal_c'],'trip_accuracy_max_c':accuracy_c,
                           'release_nominal_c':installed['typical_release_c'],'hysteresis_typical_only_c':typical_hysteresis_c,
                           'sensor_to_junction_gradient_plus_overshoot_plus_uncertainty_budget_c':installed['budget_to_target_c'],
                           'example_measurement_model_uncertainty_allowance_c':uncertainty_c,
                           'remaining_gradient_plus_overshoot_example_c':installed['budget_to_target_after_example_uncertainty_c'],
                           'startup_design_basis_ms':timing['tmp302_typical_startup_ms'],
                           'startup_note':'35 ms typical in section 8.2.3. Section 9 describes operation after VS reaches 1.4 V.',
                           'periodic_update_rate_hz':None,'response_time_guaranteed_max_ms':None,
                           'automatic_restart':True,'firmware_dependency':False,'trip_screen':trip_screen},
        'startup_timing':timing,
        'open_items':['Actual X61 closed-cover local ambient and thermal resistance',
                      'Measured FPGA junction estimate with calibrated thermal model; IR surface alone is insufficient',
                      'Sensor placement gradient and dynamic thermal overshoot',
                      'Hot start, auto-restart behavior and independent USB bridge heating',
                      'Loss/efficiency, rail ripple and load profile at the qualified temperature',
                      'PCIe host reset/configuration readiness after the longer input qualification']}


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path)
    ap.add_argument('--netlist', type=Path, help='Also compare a fresh KiCad XML netlist with the reviewed netlist.')
    args=ap.parse_args()
    result=calculate(args.netlist)
    assert result['startup_timing']['hot_start_mask_model_margin_ms'] > 0
    assert result['fpga_assigned_heat_w'] < 1.512
    data=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(data,encoding='utf-8',newline='\n')
    else:print(data,end='')
