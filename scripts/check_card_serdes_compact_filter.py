"""Compare a compact 120-ohm A3 filter against the routed board's passive model."""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_card_pdn_transient import ac_screen, bead_impedance
from check_card_serdes_damping import bounds, rail_margins
from compare_card_serdes_filters import INPUTS, PORTS, RAILS, ROOT, read_json, sha256


TDK_MPN = 'MPZ1608S121ATDH5'
TDK_DATA = 'https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1'
TDK_PART = 'https://product.tdk.com/en/search/emc/emc/beads/info?part_no=MPZ1608S121ATDH5'
LOW_BULK = (12., 5., 5.)
CHECKED_BULK = (16.179, 7.025, 7.025)


def local_values(cap_uF, esr_ohm):
    # Ordered capacitor ports in the extracted matrices: C77/C81, C79, C78/C80.
    local_bulk = (cap_uF, esr_ohm)
    hf = (.070, .035)
    return ((local_bulk, hf), (hf,), (local_bulk, hf))


def tdk_impedance(frequencies):
    jw = 2j * np.pi * frequencies
    # TDK simple circuit: series DC resistance, then a shunt R/L/C model.
    return .027 + 1 / (1 / 170 + 1 / (jw * 260e-9) + jw * .5294e-12)


def corners(label, core, meshes, bulk, local, bead_L_nH, bead_R_mOhm):
    inductances = list(product(bead_L_nH, repeat=3))
    resistances = (
        (bead_R_mOhm[0],) * 3,
        (bead_R_mOhm[1],) * 3,
        (bead_R_mOhm[1], bead_R_mOhm[0], bead_R_mOhm[1]),
        (bead_R_mOhm[0], bead_R_mOhm[1], bead_R_mOhm[0]),
    )
    cases = []
    for inductance, resistance, source, reservoir in product(inductances, resistances, (5, 35), (19.19, 36)):
        peak, drop = bounds(core, meshes, bulk, np.array(inductance) * 1e-9,
                            np.array(resistance) * .001, source, reservoir, None, local_caps=local)
        cases.append({'bead_L_nH':inductance, 'bead_R_mOhm':resistance, 'source_mOhm':source,
                      'reservoir_uF':reservoir, 'peak_mV':peak.tolist(), 'drop_mV':drop.tolist()})
    peak = np.max([case['peak_mV'] for case in cases], axis=0)
    drop = np.max([case['drop_mV'] for case in cases], axis=0)
    choices = rail_margins(peak, drop)
    fit = {ref: choices[ref] for ref in ('8660+24.9','8660+64.9','8690+64.9')}
    print(f'{label}: {len(cases)} corners', flush=True)
    return {'bulk_uF':bulk, 'local_cap_uF_and_esr_ohm':local, 'corners_checked':len(cases),
            'extreme_cases':{key:[max(cases,key=lambda row:row[key][i]) for i in range(4)]
                             for key in ('peak_mV','drop_mV')}, 'choices':fit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bead-zip', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-ports', type=Path, required=True, help='FEM ports from the compact candidate PCB')
    parser.add_argument('--candidate-pcb', type=Path, required=True)
    args = parser.parse_args()
    inputs, ports = read_json(INPUTS), read_json(PORTS)
    board = ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'
    assert sha256(board) == ports['pcb_sha256']
    meshes = [np.asarray(ports['rails'][rail]['dc_transfer_mOhm']) * .001 for rail in RAILS]
    assert [ports['rails'][rail]['decouplers'] for rail in RAILS] == [['C77','C81'],['C79'],['C78','C80']]
    candidate = read_json(args.candidate_ports)
    assert sha256(args.candidate_pcb) == candidate['candidate_pcb_sha256']
    networks = candidate['networks']
    assert networks['CORE_1V1']['ports'] == inputs['core_positive_network']['port_order']
    for rail in RAILS:
        info = ports['rails'][rail]
        expected = [[ref, '1'] for ref in (info['bulk'], *info['decouplers'])] + [['U1',info['load_ball']]]
        assert networks[rail]['ports'] == expected
    revised_core = np.asarray(networks['CORE_1V1']['transfer_mOhm']) * .001
    revised_meshes = [np.asarray(networks[r]['transfer_mOhm']) * .001 for r in RAILS]
    profiles = {
        'TDK_baseline_decap':(CHECKED_BULK, local_values(.070,.035), (180,390), (15,60)),
        'TDK_C77_C78_7uF':(CHECKED_BULK, local_values(7,.015), (180,390), (15,60)),
        'TDK_C77_C78_7uF_low_bulk':(LOW_BULK, local_values(7,.015), (180,390), (15,60)),
        'TDK_C77_C78_5uF_low_bulk':(LOW_BULK, local_values(5,.015), (180,390), (15,60)),
        'Murata_C77_C78_7uF':(CHECKED_BULK, local_values(7,.015), (450,1200), (3,45)),
    }
    freq = np.sort(np.r_[np.geomspace(1e6, 110e6, 401),2.2e6,10e6,100e6])
    murata, murata_model = bead_impedance(args.bead_zip, freq, 'BLM18SG121TN1.mod')
    tdk = tdk_impedance(freq)
    ac = {}
    for label, bead, rail_meshes, bulk, local in (
            ('Murata_A3_original',murata,meshes,(6.,3.378,4.220),local_values(.070,.035)),
            ('TDK_C77_C78_7uF',tdk,revised_meshes,CHECKED_BULK,local_values(7,.015)),
            ('TDK_C77_C78_5uF_low_bulk',tdk,revised_meshes,LOW_BULK,local_values(5,.015))):
        ac[label] = {
            'bead_impedance_ohm': {str(f):float(abs(bead[np.flatnonzero(freq==f)[0]])) for f in (2.2e6,10e6,100e6)},
            'rail_filter': {rail:ac_screen(mesh,freq,bead,cap,len(loc),local_caps=loc)
                            for rail,mesh,cap,loc in zip(RAILS,rail_meshes,bulk,local)},
        }
    result = {'pcb_sha256':sha256(board), 'inputs_sha256':sha256(INPUTS), 'ports_sha256':sha256(PORTS),
              'candidate_pcb_sha256':sha256(args.candidate_pcb),'candidate_ports_sha256':sha256(args.candidate_ports),
              'rail_order':['CORE_1V1',*RAILS], 'tdk_part':TDK_MPN, 'tdk_sources':[TDK_PART,TDK_DATA],
              'murata_vendor_model':murata_model, 'aggregate_load_A':.300, 'branch_load_max_A':[.300,.100,.030,.060],
              'edges_us':[.5,10], 'peak_ripple_V':.004, 'sense_and_return_allowance_V':.006,
              'limits':['TDK L and hot DCR ranges are scenario bounds; require part and temperature measurements.',
                        'No active control loop or high-frequency package/return model.',
                        'Time-domain profiles use the same candidate copper; the original-board AC row uses original ports.',
                        'ESR and capacitance are assumed ports; check the selected assembled parts under bias and temperature.',
                        'AC compares typical small-signal models; 100 MHz is reported for bead impedance only.'],
              'ac':ac,'transient':{}}
    for label, profile in profiles.items():
        result['transient'][label] = corners(label,revised_core,revised_meshes,*profile)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')


if __name__ == '__main__':
    main()
