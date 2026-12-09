"""Compare two simultaneously loaded TX balls on A3 using saved copper meshes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from check_a3_pdn_options import BEADS, BULK_UF, LOCAL_CAPS, RAILS, ROOT, load_copper
from check_card_pdn_transient import sha256
from check_card_serdes_damping import LOAD_CAP_A, TOTAL_CAP_A, bounds


BASE_PORTS = ROOT / 'docs/data/a3-current-pdn-ports.json'
BASE_COMPARISON = ROOT / 'docs/data/a3-current-pdn-comparison.json'
RX_ARCHIVE = ROOT / 'review/a3-direct-monitor/A3-RX-TX-C171-REVIEW-ONLY.zip'
BALLS = ('T10', 'T7')
MEASUREMENTS = (*RAILS[:3], *BALLS)
BEAD_CORNERS = list(product((0, 1), repeat=3))
SOURCES_MOHM = (5, 35, 45)
FITTED = ('S121', 'S121', 'S121')
RX_TX_60R = ('S121', 'Y600', 'Y600')
CONFIGS = {
    'base_120R': ('base', 0, FITTED),
    'base_RX_TX_60R': ('base', 0, RX_TX_60R),
    'base_all_60R': ('base', 0, ('Y600', 'Y600', 'Y600')),
    'TX_C80_C170_120R': ('trial', 0, FITTED),
    'RX_C171_TX_C80_C170_120R': ('trial', 2, FITTED),
    'RX_C171_TX_C80_C170_RX_TX_60R': ('trial', 2, RX_TX_60R),
}


def read_json(path):
    return json.loads(path.read_bytes())


def matrix(rows, ports):
    assert len(rows) == 2 and all(row['ports'] == ports and row['KCL_residual_A'] < 1e-5 for row in rows)
    fine, coarse = (np.asarray(row['transfer_mOhm']) for row in rows)
    np.testing.assert_allclose(fine, fine.T, atol=2e-5)
    np.linalg.cholesky(fine)
    error = float(np.max(abs(fine - coarse)))
    assert error < .5
    return fine * .001, error


def tx_model(source, key):
    ports = ['FB5.2', 'C27.1', 'C78.1', 'C80.1', 'C161.1']
    if key == 'trial':
        ports.append('C170.1')
    ports.extend(f'U1.{ball}' for ball in BALLS)
    return matrix(source[key]['rows'], ports)


@lru_cache(maxsize=2)
def tx_model_from_file(path, key):
    return tx_model(read_json(path), key)


@lru_cache(maxsize=1)
def rx_model(path):
    with ZipFile(path) as archive:
        rows = [json.loads(archive.read(f'Evidence/Copper/RX-T8-{mesh}.json')) for mesh in ('0.012', '0.024')]
    return matrix(rows, ['FB4.2', 'C26.1', 'C79.1', 'C171.1', 'U1.T8'])[0]


def passive_model(mesh_path, config, source, l_corner, r_corner):
    tx_key, extra_rx_cap, codes = config
    copper = load_copper(BASE_PORTS)
    tx, _ = tx_model_from_file(mesh_path, tx_key)
    rx = rx_model(RX_ARCHIVE) if extra_rx_cap else copper['RX_1V1']
    models = [BEADS[code] for code in codes]
    l = [model['estimate_L_nH'][end] for model, end in zip(models, l_corner)]
    r = [model['estimate_DCR_mOhm'][end] for model, end in zip(models, r_corner)]
    rx_caps = (*LOCAL_CAPS[1], (extra_rx_cap, .020)) if extra_rx_cap else LOCAL_CAPS[1]
    tx_caps = ((5., .015), (5., .015), (.070, .035), (.070, .035)) if tx_key == 'trial' else LOCAL_CAPS[2]
    supply = (copper['CORE_1V1'], [copper['SERDES_1V1'], rx, tx], BULK_UF,
              np.asarray(r)*.001, np.asarray(l)*1e-9, source, 19.19)
    return supply, (LOCAL_CAPS[0], rx_caps, tx_caps), l, r


def solve(task):
    mesh, name, source, l_corner, r_corner = task
    supply, local, l, r = passive_model(mesh, CONFIGS[name], source, l_corner, r_corner)
    core, branches, bulk, resistance, inductance, source, reservoir = supply
    limits = bounds(core, branches, bulk, inductance, resistance, source, reservoir, None,
                    dual_tx=True, synchronous=True, local_caps=local)
    return source, l, r, limits


def check_single_ball_reduction(mesh_path, reference):
    copper = load_copper(BASE_PORTS)
    tx, _ = tx_model_from_file(mesh_path, 'base')
    source = 35
    inductance = np.asarray([390, 390, 390]) * 1e-9
    resistance = np.asarray([60, 60, 60]) * .001
    # A source-grounded admittance reduction with one unloaded output is
    # precisely the original single-output form.
    for i, ball in enumerate(BALLS):
        selection = [*range(len(tx) - 2), len(tx) - 2 + i]
        physical = tx[np.ix_(selection, selection)]
        key = 'TX_1V1' if ball == 'T10' else 'TX_T7'
        np.testing.assert_allclose(physical, copper[key], atol=3e-7)
        observed = bounds(copper['CORE_1V1'], [copper['SERDES_1V1'], copper['RX_1V1'], physical],
                          BULK_UF, inductance, resistance, source, 19.19, None, local_caps=LOCAL_CAPS)
        original = bounds(copper['CORE_1V1'], [copper['SERDES_1V1'], copper['RX_1V1'], copper[key]],
                          BULK_UF, inductance, resistance, source, 19.19, None, local_caps=LOCAL_CAPS)
        np.testing.assert_allclose(observed, original, atol=.025)
        previous = reference['results']['fitted']['T10_load' if ball == 'T10' else 'T7_load_sensitivity']['35']
        assert np.all(observed[0] <= [entry['rise_mV'] + .025 for entry in previous['max_unload_by_rail']])
        assert np.all(observed[1] <= [entry['drop_mV'] + .025 for entry in previous['max_drop_by_rail']])


def validate_source(mesh_path, base_comparison):
    source = read_json(mesh_path)
    pcb = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
    assert source['base']['pcb_sha256'] == read_json(BASE_PORTS)['pcb_sha256'] == sha256(pcb)
    with ZipFile(RX_ARCHIVE) as archive:
        assert source['trial']['pcb_sha256'] == hashlib.sha256(
            archive.read('Hardware/Card/x61_accel.kicad_pcb')).hexdigest()
    check_single_ball_reduction(mesh_path, base_comparison)
    return {key: tx_model_from_file(mesh_path, key)[1] for key in source}


def summarize(rows, monitor_headroom, lower_headroom, upper_headroom, *, synchronous=False):
    index = 2 if synchronous else 0
    results = {}
    for source in SOURCES_MOHM:
        cases = [(l, r, limits[index], limits[index + 1]) for s, l, r, limits in rows if s == source]
        assert len(cases) == 64
        channel_summary = {}
        for i, label in enumerate(MEASUREMENTS):
            _, _, peak, _ = max(cases, key=lambda case: case[2][i])
            l, r, _, dip = max(cases, key=lambda case: case[3][i])
            channel_summary[label] = {
                'upper_margin_mV': round(float(upper_headroom - peak[i]), 6),
                'operating_lower_margin_mV': round(float(lower_headroom[i] - dip[i]), 6),
                'monitor_margin_mV': round(float(monitor_headroom[i] - dip[i]), 6) if i < 4 else None,
                'T10_threshold_comparison_mV': round(float(monitor_headroom[3] - dip[i]), 6) if i == 4 else None,
                'greatest_dip_corner': {'bead_L_nH': l, 'bead_DCR_mOhm': r},
            }
        results[source] = channel_summary
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--meshes', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    base = read_json(BASE_COMPARISON)
    mesh_errors = validate_source(args.meshes, base)
    reg = base['regulator_corners_V']
    ripple = reg['allowed_ripple_peak']
    monitor_headroom = (reg['minimum_dc'] - ripple - np.asarray(base['monitor_threshold_max_V'])) * 1000
    monitor_headroom -= np.asarray(base['historic_monitor_ground_mV']) + base['other_allowance_mV']
    # The same PCB return allowance is carried to T7. Lattice permits RX down
    # to 0.300 V. Its independent board monitor remains configured near 1.06 V.
    lower_limit = np.asarray([1.045, 1.045, .300, 1.045, 1.045])
    ground = [*base['historic_monitor_ground_mV'], base['historic_monitor_ground_mV'][3]]
    lower_headroom = (reg['minimum_dc'] - ripple - lower_limit) * 1000 - np.asarray(ground) - base['other_allowance_mV']
    upper_headroom = (1.155 - reg['maximum_dc'] - ripple) * 1000
    report = {
        'configuration': 'A3 low-profile base and routed C80/C170/C171 comparison',
        'rails_and_tx_ball_order': MEASUREMENTS,
        'shared_limit_mA': float(TOTAL_CAP_A * 1000),
        'individual_limit_mA': {k: float(i*1000) for k, i in zip(MEASUREMENTS[:3], LOAD_CAP_A[:3])},
        'TX_T7_plus_T10_limit_mA': float(LOAD_CAP_A[3]*1000),
        'transient_edge_us': [.5, 10],
        'source_reservoir_effective_uF': 19.19,
        'bead_L_DCR_corner_combinations_per_source': 64,
        'fine_to_coarse_mesh_maximum_difference_mOhm': mesh_errors,
        'T7_monitor': 'T7 has no separate U43 input. T10 threshold comparison is for location sensitivity.',
        'method': {
            'independent_phases': 'Independent load phases with constrained initial and final currents. Intermediate aggregate current may exceed the endpoint limits.',
            'synchronous': 'One ramp on a common timebase preserves the 300 mA total and 60 mA TX constraints throughout the transition.',
            'model_limits': 'Passive bounds. Monitor trip dynamics, the active regulator control loop and package parasitics are not modeled.',
        },
        'results': {},
    }
    with ProcessPoolExecutor(args.jobs) as pool:
        for name, (board, rx_uF, codes) in CONFIGS.items():
            tasks = product((args.meshes,), (name,), SOURCES_MOHM, BEAD_CORNERS, BEAD_CORNERS)
            rows = list(pool.map(solve, tasks, chunksize=4))
            results = summarize(rows, monitor_headroom, lower_headroom, upper_headroom)
            synchronous = summarize(rows, monitor_headroom, lower_headroom, upper_headroom, synchronous=True)
            for source in SOURCES_MOHM:
                for channel in MEASUREMENTS:
                    for key in ('upper_margin_mV', 'operating_lower_margin_mV'):
                        assert synchronous[source][channel][key] >= results[source][channel][key] - 1e-6
            report['results'][name] = {'board': board, 'C171_effective_uF': rx_uF, 'bead_codes': codes,
                                       'independent_phase_bounds_mOhm': results,
                                       'synchronous_ramp_bounds_mOhm': synchronous}
            print(name, [row['monitor_margin_mV'] for row in results[45].values()], flush=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
