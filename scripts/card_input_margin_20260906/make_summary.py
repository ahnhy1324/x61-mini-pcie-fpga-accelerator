"""Compact review record suitable for Git; the complete sweeps remain in build."""
from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent
N=json.loads((W/'network.json').read_text());B=json.loads((W/'budget.json').read_text())
R=json.loads((W/'repro-manifest.json').read_text());V=json.loads((W/'verification.json').read_text())
M=N['models']['reduced'];vin=M['VIN'];c11=vin['targets'].index('C11.1')
cases=[]
for c in B['cases']:
    if c['geometry_model']!='reduced' or c['each_contact_ohm']!=0:continue
    rows=[]
    for q in c['boundaries']:
        if q['output_corner']!='maximum_dc' or q['R114_ohm']==60400:continue
        rows.append({'R114_ohm':q['R114_ohm'],'unallocated_loss_sensitivity_V':q['extra_V'],
                     'CORE_hold_max_A':q['normal_hold']['CORE_max_A'],
                     'CORE_loaded_release_max_A':q['loaded_release']['CORE_max_A'],
                     'hold_limiting_condition':q['normal_hold']['limiter'],
                     'release_limiting_condition':q['loaded_release']['limiter']})
    keep=[q for q in c['profiles'] if q['output_voltage_corner']=='maximum_dc' and
          ((q['CORE_output_current_A']==.90 and q['unallocated_loss_sensitivity_V']==0) or
           (q['CORE_output_current_A'] in (.65,.80) and q['unallocated_loss_sensitivity_V']==.02) or
           (q['CORE_output_current_A']==.50 and q['unallocated_loss_sensitivity_V']==.04))]
    samples=[{'CORE_A':q['CORE_output_current_A'],'extra_V':q['unallocated_loss_sensitivity_V'],
              'input_A':q['input_current_total_A'],'C11_V':q['node_voltage_V']['C11.1'],
              'U5_VIN_V':q['node_voltage_V']['U5.6'],'threshold_margins':q['threshold_margins']}
             for q in keep] if c['mux_Ron_ohm'] in (.068,.037) else []
    cases.append({'mux_case':c['mux_case'],'mux_model_ohm':c['mux_Ron_ohm'],
                  'common_SOURCE_R_with_U2_ohm':c['common_source_R_ohm'],
                  'CORE_boundaries':rows,'conditional_profile_examples':samples})
summary={'schema_version':1,'status':'MANUFACTURING_BLOCKED_CURRENT_60p4k_AND_0p90A_PROFILE',
    'CAD_or_BOM_changed':False,'input':{
        'review_source_sha256':N['source_pcb_sha256'],
        'canonical_Git_path':R['canonical_input']['path'],
        'canonical_LF_sha256':R['canonical_input']['sha256'],
        'only_CRLF_to_LF_difference_verified':V['canonical_LF_reconstructs_exact_original_CRLF']},
    'conditions':{'host_slot_voltage_V':3.003,'geometry_model':'reduced explicit-centreline network; no pad/annulus shortcut conductance',
        'copper_temperature_C':85,'nominal_copper_um':{'outer':35,'inner':15.2},'assumed_via_wall_um':20,
        'assumed_efficiency':.8,'regulator_output_corner':'maximum DC','IO_output_A':.10,'AUX_output_A':.12,
        'main_input_current_allocation_A':.70,'constant_power_overhead_W':.1188,
        'contact_resistance_in_main_table_ohm':0,'extra_loss_rows_V':[0,.02,.04],
        'extra_loss_rows_are_unallocated_sensitivity_not_approved_budget':True,
        'loaded_release_keeps_loads_present_not_actual_coldboot':True},
    'physical_network':{'SLOT_5contacts_drop_mV_at_0p7A':M['slot'][0]['drop_mV_at_0p7A'],
        'SELECTED_drop_mV_at_0p7A':M['selected']['drop_mV_at_0p7A'],
        'slot_terminal_current_fractions':M['slot'][0]['terminal_current_fraction'],
        'C11_transfer_mohm_per_VIN_input_load':dict(zip(vin['targets'],vin['transfer_mOhm'][c11])),
        'shared_via_barrels_modeled_as_serial_depth_segments':True,
        'overlapping_SELECTED_copper_counted_once_mm':.375001},
    'thresholds':B['thresholds'],'U2_model':{'MPN':'TPS2553DBVR','max_Ron_ohm':.135,'basis':'DBV package; TJ -40..125C; TI §7.5'},
    'budget_comparisons':cases,'AUX_pre_dropout_screen':B['AUX_dropout_screen'],
    'decisions':[
        'Current R11460.4k + CORE0.90A is a fabrication approval blocker at the existing low-source planning condition.',
        'R11457.6k is a candidate when retaining INPUT pre-dropout margin; pair with qualified load reduction.',
        'R11456.2k improves loaded release but does not guarantee INPUT fault precedes AUX dropout. Keep output monitors.',
        'TPS2117DRLR has compatible pins/package and lower modeled RON; switchover/RCB still require review; no part change made.',
        'CORE0.65A/extra20mV or CORE0.50A/extra40mV are conditional initial profiles for current mux/57.6k, not product ratings.'],
    'open_conditions':['Actual contact resistance/current distribution','GND return and local sense offset',
        'Input and output ripple/transients','Fabrication minimum copper/plating','Conversion efficiency and actual FPGA load',
        'Mux RON at actual voltage/current/temperature','Startup and reverse-current dynamics'],
    'verification':{'original_source_unchanged':True,'KCL_and_energy_pass':True,
        'VIN_transfer_symmetry_pass':True,'nonlinear_solver_max_residual_V':V['constant_power_max_residual_V'],
        'native_DRC_does_not_close_power_budget':True},
    'sources':{'TPS2553':'https://www.ti.com/lit/ds/symlink/tps2553.pdf',
        'TPS2116':'https://www.ti.com/lit/ds/symlink/tps2116.pdf','TPS2117':'https://www.ti.com/lit/ds/symlink/tps2117.pdf',
        'TPS386000':'https://www.ti.com/lit/ds/symlink/tps386000.pdf','TPS62825A':'https://www.ti.com/lit/ds/symlink/tps62825a.pdf'},
    'reproduction_manifest':'repro-manifest.json',
    'full_sweep_build_artifact':{'path':'budget.json','sha256':hashlib.sha256((W/'budget.json').read_bytes()).hexdigest()}}
(W/'review-summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
print('Compact review bytes:',(W/'review-summary.json').stat().st_size)
