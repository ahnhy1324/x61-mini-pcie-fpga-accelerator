"""Reproduce timing comparisons and the adopted helper configuration.

This calculation does not execute the CAD generator or certify cold boot.
"""
import argparse
import json
from pathlib import Path
from calculate_card_thermal import ct_delay


def calculate():
    stage=ct_delay(1e-9)
    rows=[]
    for cap_nf,tolerance,u8_mode,u8_min,u8_nom,u8_max in [
        (15,.05,'open',12,20,28),
        (15,.05,'130pF',.75,1.25,1.75),
        (12,.05,'open',12,20,28),
        (12,.05,'130pF',.75,1.25,1.75),
        (12,.01,'130pF',.75,1.25,1.75),
        (10,.01,'130pF',.75,1.25,1.75),
    ]:
        d=ct_delay(cap_nf*1e-9,tolerance=tolerance)
        rows.append(dict(input_cap_nf=cap_nf,input_cap_tolerance=tolerance,u8_ct=u8_mode,
                         input_delay_ms=d,mask_margin_over35ms=d['minimum_ms']-35,
                         delay_subtotal_min_ms=d['minimum_ms']+3*stage['minimum_ms']+u8_min,
                         delay_subtotal_nominal_ms=d['nominal_ms']+3*stage['nominal_ms']+u8_nom,
                         delay_subtotal_max_calculated_ms=d['maximum_ms']+3*stage['maximum_ms']+u8_max))
    selected=rows[4]
    return {'status':'ADOPTED_IN_CIRCUIT_HELPER_PCB_AND_STARTUP_VERIFICATION_SEPARATE','candidates':rows,
            'selected_candidate':{'C147':'KEMET C0603C123F3GACTU / 12nF C0G1% 0603',
                                  'C152':'Murata GRT1555C1H131FA02D / 130pF C0G1% 0402',
                                  'new_net':'CT_U8_RESET: U8.4 CT to C152.1; C152.2 GND; helper removes old NC',
                                  'upper_delay_subtotal_ms':selected['delay_subtotal_max_calculated_ms'],
                                  'U8_external_capacitance_budget_pF':140,
                                  'U8_engineering_allocation_ms':1.9,
                                  'subtotal_with_U8_engineering_allocation_ms':selected['delay_subtotal_max_calculated_ms']-1.75+1.9,
                                  'qualification_target_for_rail_ramps_and_other_delays_ms':3.5,
                                  'manufacturer_complete_startup_maximum_is_proven':False},
            'mini_card_rev1p2_table3p2':{'CLKREQ_assert_after_power_valid_max_us':100,
                                        'PERST_deassert_after_power_valid_min_ms':1,
                                        'REFCLK_stable_before_PERST_min_us':100,
                                        'CEM_functional_cross_reference':'Section3.2.4.3; do not infer X61 timing from a desktop CEM100ms assumption'},
            'fpga_configuration':{'last_required_rail_to_INITN_max_ms':33,
                                   'uncompressed_Mbit_no_EBR':4.45,'uncompressed_Mbit_max_EBR':5.42,
                                   'MCLK_initial_nominal_MHz':2.4,'MCLK_tolerance_fraction':.2,
                                   'illustrative_payload_only_ms_at62MHz_minus20pct_quad':[4.45e6/(62e6*.8*4)*1000,5.42e6/(62e6*.8*4)*1000],
                                   'real_bitstream_transfer_and_SERDES_init_time_ms':None},
            'warnings':['Calculated CT delay uses current-source extrema specified at VCT=.5V; PCB leakage/parasitics and rail ramps require measurements.',
                        'U8 0.75/1.25/1.75ms is the specified130pF point.1.9ms with140pF external budget is an engineering allocation, not a new TI guaranteed maximum.',
                        'FPGA POR33ms can overlap some analog/reset delays; it must neither be omitted nor blindly double counted.',
                        'The selected candidate improves hardware startup but does not prove complete Gen1/Gen2 endpoint timing.',
                        'Host reset measurement or Linux rescan behavior is not a substitute for PCIe compliance.']}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);a=ap.parse_args()
    data=json.dumps(calculate(),ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(data,encoding='utf-8',newline='\n')
    else:print(data,end='')
