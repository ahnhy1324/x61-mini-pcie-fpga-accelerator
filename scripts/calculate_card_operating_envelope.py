"""Historical six-layer input network and original generic input thresholds.

Current 8-layer/R115 solder qualification is calculate_card_input_eight.py.
No CAD I/O. Current output-voltage values are only a historical-network comparison.
"""
import argparse, json, hashlib
from pathlib import Path
from card_power_design import design_limits, threshold_limits, INPUT_COMPONENTS

CORE_CURRENT_A = .30
IO_CURRENT_A = .10
AUX_CURRENT_A = .12
# Post-bead monitor allowance: two225uA dividers plus50uA residual. Local
# regulator feedback power is separately included in150mWoverhead; the old
# fixed6layer network here is historical, not the final GND distribution model.
AUX_DIVIDER_CURRENT_BOUND_A = .0005
AUX_REGULATOR_FEEDBACK_CURRENT_BOUND_A = .000160
INPUT_TOP_OHM = 57600
MUX_MPN = 'TPS2117DRLR'
# These are acceptance/design bounds, not undocumented semiconductor guarantees.
EFFICIENCY_FLOOR = .75
MUX_RON_BOUND_OHM = .050
COMMON_EXTRA_DROP_V = .040
OVERHEAD_W = .150
NETWORK_FACTOR = 1.25
# Extracted reduced network, frozen integrated11 source2c627 / LF07e22d.
# Five equal 50mOhm contacts included exactly once in SLOT network.
SLOT_WITH_CONTACT_R_OHM = .03704794323718877
SELECTED_R_OHM = .0225678949485697
VIN_TRANSFER_OHM = [[v/1000 for v in row] for row in (
    (31.562774451529137,27.662159895558975,26.776110713077035,29.174120214748637),
    (27.662159895558975,48.99282544553188,26.776110713078022,27.662159895558975),
    (26.77611071307702,26.77611071307799,43.599667449814454,26.77611071307702),
    (29.174120214748633,27.662159895558972,26.776110713077035,29.174120214748633))]
TARGETS = ['U3.6','U4.6','U5.6','C11.1']

def profile(core=CORE_CURRENT_A, mux_ron=MUX_RON_BOUND_OHM,
            efficiency=EFFICIENCY_FLOOR, extra=COMMON_EXTRA_DROP_V):
    regs = design_limits()['regulators']
    currents = [core,IO_CURRENT_A,AUX_CURRENT_A]
    # 0.15W overhead exceeds earlier0.1188W planning value. Equal 0.0375W
    # at each buck and C11; this is an envelope allocation, not measured IQ.
    powers = [regs[k]['maximum_dc']*i/efficiency+OVERHEAD_W/4
              for k,i in zip(('CORE','IO','AUX'),currents)]+[OVERHEAD_W/4]
    common = NETWORK_FACTOR*(SLOT_WITH_CONTACT_R_OHM+SELECTED_R_OHM)+mux_ron+.135
    matrix = [[common+NETWORK_FACTOR*r for r in row]for row in VIN_TRANSFER_OHM]
    source = 3.003-extra
    voltage = [source]*4
    for it in range(200):
        inputs=[w/v for w,v in zip(powers,voltage)]
        nxt=[source-sum(r*i for r,i in zip(row,inputs))for row in matrix]
        if min(nxt)<2:raise ValueError('Load outside useful operating branch')
        if max(abs(v-z)for v,z in zip(voltage,nxt))<1e-12:
            voltage=nxt;break
        voltage=nxt
    else:raise ValueError('Constant-power solve failed')
    inputs=[w/v for w,v in zip(powers,voltage)]
    residual=max(abs(v-(source-sum(r*i for r,i in zip(row,inputs))))for v,row in zip(voltage,matrix))
    assert residual<1e-10
    threshold=threshold_limits(INPUT_TOP_OHM)
    return {'CORE_total_output_A':core,'IO_output_A':IO_CURRENT_A,'AUX_total_output_A':AUX_CURRENT_A,
            'regulator_maximum_dc_V':{k:regs[k]['maximum_dc']for k in ('CORE','IO','AUX')},
            'input_current_by_target_A':dict(zip(TARGETS,inputs)),'input_current_A':sum(inputs),
            'VIN_by_target_V':dict(zip(TARGETS,voltage)),
            'hold_margin_mV':(voltage[3]-threshold['maximum_fall'])*1000,
            'loaded_release_margin_mV':(voltage[3]-threshold['maximum_release'])*1000,
            'input_allocation_remaining_A':.7-sum(inputs),'input_power_before_upstream_loss_W':sum(powers),
            'maximum_dc_rail_output_power_W':sum(regs[k]['maximum_dc']*i for k,i in zip(('CORE','IO','AUX'),currents)),
            'C11_minus_U5_V':voltage[3]-voltage[2],
            'combined_transfer_ohm':matrix,'solver_residual_V':residual,'iterations':it+1}

def calculate():
    from card_power_design import RAILS
    assert RAILS['VIN_PROTECTED']['top']==INPUT_TOP_OHM, 'Schematic divider and envelope differ'
    row=profile();limits=threshold_limits(INPUT_TOP_OHM);regs=design_limits()['regulators']
    l3=.04*(1+.00393*65)
    required_aux=regs['AUX']['maximum_dc']+.008+(AUX_CURRENT_A+AUX_DIVIDER_CURRENT_BOUND_A+AUX_REGULATOR_FEEDBACK_CURRENT_BOUND_A)*(.100+l3)
    max_distribution=max(VIN_TRANSFER_OHM[2][j]-VIN_TRANSFER_OHM[3][j]for j in range(4))*NETWORK_FACTOR*.7
    aux_margin=limits['minimum_fall']-max_distribution-.005-required_aux
    assert row['input_current_A']<.7 and row['loaded_release_margin_mV']>15
    assert aux_margin>0
    return {'status':'HISTORICAL_SIX_LAYER_GENERIC_INPUT_THRESHOLD_COMPARISON',
       'network_basis':{'source_pcb_sha256':'2c6270d03ae7550dba685ab7d08698d7fbec938b258c296622ba0b065d90ea8b',
         'equivalent_tracked_LF_pcb_sha256':'07e22d1cd13c505aa7f82d4e8cad636b3b75cabf5ee267780181685ee2b2d22b',
         'source_copper_layer_count':6,'current_eight_layer_geometry_recomputed':False,
         'input_threshold_basis':'Historical R114/R115 generic independent0.25% error, not current selected65K+manufacturer solder',
         'current_input_report':'docs/data/card-input-eight-review.json',
         'scope':'Historical six-layer input network with current canonical voltage/load values. Positive margins here do not qualify the final eight-layer SOURCE/VIN copper.',
         'reproduction':'scripts/card_input_margin_20260906/reproduce.py',
         'geometry_model':'reduced centreline network, shared via segments, physically deduplicated SELECTED copper'},
       'calculation_source_sha256':{name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                                   for name in ('card_power_design.py','calculate_card_operating_envelope.py')},
       'applied_values':{'U33':MUX_MPN,'R114':'57.6k 0.1% 25ppm','R114_MPN':INPUT_COMPONENTS['R114']['mpn'],'R115_calculation_only':'Historical generic10k0.1%25ppm; current Stackpole not modeled here'},
       'calculated_design_envelope':{'CORE_total_A':CORE_CURRENT_A,'CORE_analog_branches_A':.19,
         'CORE_fabric_arithmetic_remainder_A':CORE_CURRENT_A-.19,'IO_A':IO_CURRENT_A,'AUX_total_A':AUX_CURRENT_A,
         'main_input_continuous_allocation_A':.7,'FPGA_junction_C':[0,85],'project_junction_target_C':75,
         'mux_local_temperature_C':[0,85],'each_slot_contact_resistance_assumed_Ohm':.05,
         'effective_buck_efficiency_required_min':EFFICIENCY_FLOOR,'overhead_power_required_max_W':OVERHEAD_W,
         'mux_effective_Ron_required_max_Ohm':MUX_RON_BOUND_OHM,'U2_DBV_Ron_datasheet_max_Ohm':.135,
         'source_voltage_min_V':3.003,'common_GND_ripple_other_drop_budget_V':COMMON_EXTRA_DROP_V,
         'relative_C11_to_U5_GND_other_budget_V':.005,'effective_network_multiplier_bound':NETWORK_FACTOR,
         'AUX_divider_extra_current_bound_A':AUX_DIVIDER_CURRENT_BOUND_A,
         'AUX_regulator_feedback_current_bound_A':AUX_REGULATOR_FEEDBACK_CURRENT_BOUND_A,
         'AUX_divider_power_included_in_overhead':True,
         'FPGA_workload_current_not_hardware_limited':True},
       'steady_state':row,'thresholds':limits,
       'AUX_pre_dropout_screen':{'assumed_HS_FET_Ron_Ohm':.1,'L3_85C_DCR_screen_Ohm':l3,
         'AUX_current_including_divider_bound_A':AUX_CURRENT_A+AUX_DIVIDER_CURRENT_BOUND_A+AUX_REGULATOR_FEEDBACK_CURRENT_BOUND_A,
         'required_U5_VIN_V':required_aux,'C11_to_U5_drop_bound_at_total_input_0p7A_V':max_distribution,
         'remaining_margin_after_local_5mV_V':aux_margin,
         'steady_state_U5_margin_V':row['VIN_by_target_V']['U5.6']-required_aux,
         'comparison_if_arbitrary_fixed_200mV_drop_were_required_V':row['VIN_by_target_V']['U5.6']-regs['AUX']['maximum_dc']-.008-.2,
         'TI_dropout_equation':'VIN_min = VOUT + IOUT*(R_HS + R_L); no fixed 200mV maximum specified',
         'TI_does_not_specify_HS_FET_maximum_Ron':True},
       'comparison_same_engineering_bounds':{'obsolete_CORE0p90A':profile(.9),'CORE0p40A':profile(.40),'adopted_CORE0p30A':row},
       'limitations':['The selected load envelope is a calculated design condition, not completed qualification or a guarantee about arbitrary FPGA software.',
         '50mOhm contacts, 75% efficiency, 50mOhm mux, 40mV common loss, 5mV local offset, 150mW overhead and1.25 network multiplier are declared engineering bounds.',
         'SLOT+SELECTED+VIN physical copper is from the frozen2c627/07e22d reduced network; new copper may not invalidate these resistance bounds.',
         'TPS2117 published RON max37mOhm is tested at1.6V/200mA/-40..85C, not a direct700mA bound.50mOhm is a design acceptance ceiling.',
         'The mux is break-before-make. Seamless powered host switching/hot insertion is not an operating requirement. Input power must be stable before sequencing.',
         'Output Kelvin supervisors, input supervisor, TMP302 inhibit and TPS2553 fault limiting remain hardware protection; DC calculations do not bound abrupt shorts or every transient.']}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args();result=calculate();data=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(data,encoding='utf-8',newline='\n')
    else:print(data,end='')
