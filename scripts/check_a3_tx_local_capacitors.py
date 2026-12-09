"""Compare the routed A3 TX decoupling candidate with saved copper port matrices."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_a3_pdn_options import BEADS, BULK_UF, LOCAL_CAPS, RAILS, load_copper, summarize
from check_card_pdn_transient import ac_screen
from check_card_serdes_damping import bounds


FITTED = ('S121', 'S121', 'S121')
RX_TX_60R = ('S121', 'Y600', 'Y600')
# Each case sets the TX observation ball, bead codes, upstream reservoir,
# and effective capacitance at C80. New C170 is modeled at 70 nF.
CASES = {
    'T10_120R_low_C': ('T10', FITTED, 19.19, 5.),
    'T7_120R_low_C': ('T7', FITTED, 19.19, 5.),
    'T10_60R_low_C': ('T10', RX_TX_60R, 19.19, 5.),
    'T7_60R_low_C': ('T7', RX_TX_60R, 19.19, 5.),
    'T10_120R_low_output_high_C': ('T10', FITTED, 19.19, 13.),
    'T10_120R_high_output_low_C': ('T10', FITTED, 50., 5.),
    'T10_120R_high_C': ('T10', FITTED, 50., 13.),
    'T7_120R_high_C': ('T7', FITTED, 50., 13.),
    'T10_120R_C12_low_C': ('T10', FITTED, 25.75, 5.),
    'T10_60R_C12_low_C': ('T10', RX_TX_60R, 25.75, 5.),
}


@lru_cache(maxsize=2)
def tx_mesh(trial_dir, ball):
    rows = [json.loads((trial_dir / f'TX-{ball}-{mesh}.json').read_bytes())
            for mesh in ('0.012', '0.024')]
    expected = ['FB5.2', 'C27.1', 'C78.1', 'C80.1', 'C161.1', 'C170.1', f'U1.{ball}']
    assert all(row['ports'] == expected and row['KCL_residual_A'] < 1e-5 for row in rows)
    fine, coarse = (np.array(row['transfer_mOhm']) for row in rows)
    np.testing.assert_allclose(fine, fine.T, atol=2e-5)
    np.linalg.cholesky(fine)
    assert np.max(abs(fine - coarse)) < .5
    return fine * .001


def tx_cap_ports(c80_uF):
    return ((5., .015), (c80_uF, .015), (.070, .035), (.070, .035))


def calculate(work):
    ports, trial_dir, case, source, inductance_corner, resistance_corner = work
    ball, codes, upstream_uF, c80_uF = case
    copper = load_copper(ports)
    models = [BEADS[code] for code in codes]
    inductance_nH = [model['estimate_L_nH'][end] for model, end in zip(models, inductance_corner)]
    resistance_mOhm = [model['estimate_DCR_mOhm'][end] for model, end in zip(models, resistance_corner)]
    branches = [copper[RAILS[1]], copper[RAILS[2]], tx_mesh(trial_dir, ball)]
    rise, drop = bounds(copper[RAILS[0]], branches, BULK_UF, np.array(inductance_nH) * 1e-9,
                        np.array(resistance_mOhm) * .001, source, upstream_uF, None,
                        local_caps=(*LOCAL_CAPS[:2], tx_cap_ports(c80_uF)))
    return {'source_mOhm': source, 'L_nH': inductance_nH, 'DCR_mOhm': resistance_mOhm,
            'rise_mV': rise.tolist(), 'drop_mV': drop.tolist()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-ports', required=True, type=Path)
    parser.add_argument('--base-comparison', required=True, type=Path)
    parser.add_argument('--trial-ports-dir', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--jobs', default=4, type=int)
    args = parser.parse_args()
    trial_dir = args.trial_ports_dir
    base = json.loads(args.base_comparison.read_bytes())
    reg = base['regulator_corners_V']
    ripple = reg['allowed_ripple_peak']
    lower = (reg['minimum_dc'] - ripple - np.asarray(base['monitor_threshold_max_V'])) * 1000
    lower -= np.asarray(base['historic_monitor_ground_mV']) + base['other_allowance_mV']
    upper = (1.155 - reg['maximum_dc'] - ripple) * 1000
    frequencies = np.sort(np.r_[np.geomspace(1e6, 50e6, 1000), 2.2e6])
    omega = 2j * np.pi * frequencies
    corners = list(product((0, 1), repeat=3))
    summary = {}
    with ProcessPoolExecutor(args.jobs) as pool:
        for name, case in CASES.items():
            ball, codes, upstream_uF, c80_uF = case
            tasks = product((args.base_ports,), (trial_dir,), (case,), (5, 35, 45), corners, corners)
            result = summarize(list(pool.map(calculate, tasks, chunksize=4)), lower, upper)
            r, l, c, dcr = BEADS[codes[-1]]['ac']
            impedance = dcr + 1 / (1 / r + 1 / (omega * l * 1e-9) + omega * c * 1e-12)
            ac = ac_screen(tx_mesh(trial_dir, ball), frequencies, impedance, BULK_UF[2], 4,
                           local_caps=tx_cap_ports(c80_uF))
            summary[name] = {'source_reservoir_uF': upstream_uF, 'C80_effective_uF': c80_uF,
                             'bead_codes': codes, 'ball': ball, 'margins': result, 'ac': ac}
            print(name, result[45]['monitor_margin_mV'], flush=True)
    args.output.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
