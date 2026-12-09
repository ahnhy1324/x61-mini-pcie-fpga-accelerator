"""Find two staggered load ramps that obey the A3 current limits throughout."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, product
import csv
import json
from pathlib import Path

import numpy as np

from check_a3_tx_shared_load import (
    BASE_COMPARISON, BEAD_CORNERS, CONFIGS, LOAD_CAP_A, MEASUREMENTS,
    SOURCES_MOHM, TOTAL_CAP_A, passive_model, read_json, validate_source,
)
from compare_card_serdes_filters import simulate


CONFIGURATIONS = {name: CONFIGS[name] for name in (
    'base_120R', 'base_RX_TX_60R', 'base_all_60R', 'RX_C171_TX_C80_C170_RX_TX_60R'
)}
CONFIGURATIONS['base_FB3_100_FB4_FB5_60R'] = ('base', 0, ('Y101', 'Y600', 'Y600'))
CONFIGURATIONS['base_RX_TX_60R_C25_24uF'] = CONFIGURATIONS['base_RX_TX_60R']
C25_EFFECTIVE_UF = {'base_RX_TX_60R_C25_24uF': 24.}
EDGES_US = (.5, 10.)
DELAYS_US = (0., .5, 1., 2., 4., 8., 12., 16., 24., 32., 48., 64.)
LOAD_CAPS = np.r_[LOAD_CAP_A, LOAD_CAP_A[-1]]
SIMULATION_US = 255.
MODEL_STEP_US = .025
SAMPLE_STEP_US = .1


def feasible_vertices():
    """Enumerate vertices under per-load, aggregate and shared-TX limits."""
    identity = np.eye(len(LOAD_CAPS))
    constraints = np.vstack((-identity, identity, np.ones(5), [0, 0, 0, 1, 1]))
    limits = np.r_[np.zeros(5), LOAD_CAPS, TOTAL_CAP_A, LOAD_CAP_A[-1]]
    vertices = set()
    for rows in combinations(range(len(limits)), len(LOAD_CAPS)):
        active = list(rows)
        try:
            load = np.linalg.solve(constraints[active], limits[active])
        except np.linalg.LinAlgError:
            continue
        if np.all(constraints @ load <= limits + 1e-10):
            vertices.add(tuple(np.round(load, 10) + 0.))
    return np.array(sorted(vertices))


VERTICES = feasible_vertices()


def delayed(step, samples):
    if samples == 0:
        return step
    return np.concatenate((np.zeros_like(step[:samples]), step[:-samples]))


def response(supply, local, edge):
    sample_ratio = round(SAMPLE_STEP_US / MODEL_STEP_US)
    traces = []
    for load in np.diag(LOAD_CAPS):
        _, _, time, values = simulate(*supply, load, np.zeros(5), edge,
                                      local_caps=local, duration_us=SIMULATION_US)
        np.testing.assert_allclose(np.diff(time)[0], MODEL_STEP_US, atol=1e-12)
        traces.append(values[::sample_ratio, :5] / load.sum())
    release = np.stack(traces, axis=1)
    dc = release[0]
    return dc, dc - release


def find_extrema(dc, step, delay):
    shift = delayed(step, round(delay / SAMPLE_STEP_US))
    coefficients = (dc - step, step - shift, shift)
    # Each basis row is one allowed current state. The three states can be
    # optimized separately: both ramps combine them with nonnegative weights.
    v = [np.einsum('vl,tlo->tov', VERTICES, group, optimize=True) for group in coefficients]
    upper = sum(a.max(axis=2) for a in v)
    lower = sum(a.min(axis=2) for a in v)
    best = []
    for minimize, array in ((False, upper), (True, lower)):
        where = array.argmin(axis=0) if minimize else array.argmax(axis=0)
        indices = np.arange(len(MEASUREMENTS))
        points = []
        for row in v:
            active = row[where, indices, :]
            points.append(active.argmin(axis=1) if minimize else active.argmax(axis=1))
        best.append((array[where, indices], where, np.stack(points, axis=1)))
    return best


def configured_model(mesh, name, source, lc, rc, c25_uF=None):
    supply, local, l, r = passive_model(mesh, CONFIGURATIONS[name], source, lc, rc)
    if c25_uF is None:
        c25_uF = C25_EFFECTIVE_UF.get(name)
    if c25_uF is not None:
        core, branches, bulk, *regulator = supply
        supply = core, branches, (c25_uF, *bulk[1:]), *regulator
    return supply, local, l, r


def scan(task, *, model=configured_model):
    mesh, name, source, lc, rc, *capacitance = task
    supply, local, l, r = model(mesh, name, source, lc, rc, *capacitance)
    # Each entry retains the voltage plus a legal witness: A, B and C load,
    # common ramp time, offset of ramp starts and observation time.
    high = [None] * len(MEASUREMENTS)
    low = high.copy()
    for edge in EDGES_US:
        dc, step = response(supply, local, edge)
        for delay in DELAYS_US:
            for dst, sign, extrema in zip((high, low), (1, -1), find_extrema(dc, step, delay)):
                values, times, loads = extrema
                for i, val in enumerate(values):
                    if dst[i] is None or sign * val > sign * dst[i]['value_mV'] + 1e-10:
                        dst[i] = {'value_mV': float(val), 'edge_us': edge, 'delay_us': delay,
                                  'observation_us': float(times[i] * SAMPLE_STEP_US),
                                  'load_states_mA': (VERTICES[loads[i]] * 1000).tolist(),
                                  'bead_inductance_nH': l, 'bead_DCR_mOhm': r,
                                  'L_corner': lc, 'DCR_corner': rc}
    return source, high, low


def margins(base):
    reg = base['regulator_corners_V']
    ripple = reg['allowed_ripple_peak']
    ground = np.asarray([*base['historic_monitor_ground_mV'], base['historic_monitor_ground_mV'][3]])
    low_bias = (reg['minimum_dc'] - ripple) * 1e3 - ground - base['other_allowance_mV']
    monitor = low_bias[:4] - np.asarray(base['monitor_threshold_max_V']) * 1e3
    operating = low_bias - 1.045 * 1e3
    upper = (1.155 - reg['maximum_dc'] - ripple) * 1e3
    return monitor, operating, upper


def summarize(corners, target):
    monitor, operating, upper = target
    result = {}
    for source in SOURCES_MOHM:
        cases = [(high, low) for s, high, low in corners if s == source]
        assert len(cases) == 64
        summary = {}
        for i, channel in enumerate(MEASUREMENTS):
            high = max((points[i] for points, _ in cases), key=lambda point: point['value_mV'])
            low = min((points[i] for _, points in cases), key=lambda point: point['value_mV'])
            summary[channel] = {
                'operating_lower_margin_mV': round(float(operating[i] + low['value_mV']), 6),
                'operating_upper_margin_mV': round(float(upper - high['value_mV']), 6),
                'monitor_margin_mV': round(float(monitor[i] + low['value_mV']), 6) if i < 4 else None,
                'minimum': low, 'maximum': high,
            }
        result[str(source)] = summary
    return result


def witness(mesh, name, source, row, channel, csv_path=None, *, c25_uF=None, model=configured_model):
    supply, local, _, _ = model(
        mesh, name, source, row['L_corner'], row['DCR_corner'], c25_uF)
    a, b, c = np.asarray(row['load_states_mA']) * .001
    edge, delay = row['edge_us'], row['delay_us']
    _, _, time, voltage = simulate(*supply, a, b, edge, duration_us=SIMULATION_US,
                                   second_transition=(delay, c), local_caps=local)
    phases = np.clip((time[:, None] - [5, 5 + delay]) / edge, 0, 1)
    load = a + phases[:, :1] * (b - a) + phases[:, 1:] * (c - b)
    assert np.all(load >= -1e-12) and np.all(load <= LOAD_CAPS + 1e-12)
    assert np.all(load.sum(axis=1) <= TOTAL_CAP_A + 1e-12)
    assert np.all(load[:, 3:].sum(axis=1) <= LOAD_CAP_A[-1] + 1e-12)
    i = MEASUREMENTS.index(channel)
    at = round(row['observation_us'] / MODEL_STEP_US)
    assert abs(row['value_mV'] - voltage[at, i]) < 1e-7, (name, source, channel)
    if csv_path is not None:
        with csv_path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['time_us', *(f'load_{name}_mA' for name in MEASUREMENTS), 'load_total_mA',
                             *(f'delta_{name}_mV' for name in MEASUREMENTS)])
            for t, amps, dp in zip(time[::4], load[::4], voltage[::4, :5]):
                writer.writerow([round(t, 2), *np.round(amps * 1e3, 6), round(amps.sum() * 1e3, 6),
                                 *np.round(dp, 9)])
    return {'name': name, 'source_mOhm': source, 'channel': channel, 'waveform': csv_path.name if csv_path else None,
            'worst_load_total_mA': round(float(load.sum(axis=1).max()*1e3), 6),
            'worst_TX_load_mA': round(float(load[:, 3:].sum(axis=1).max()*1e3), 6),
            'minimum_delta_mV': round(float(voltage[:, i].min()), 6),
            'maximum_delta_mV': round(float(voltage[:, i].max()), 6)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--meshes', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--waveforms', required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    base = read_json(BASE_COMPARISON)
    validate_source(args.meshes, base)
    target = margins(base)
    report = {
        'model': 'A3 passive load transfer with a shared intermediate state',
        'constraints_mA': {name: float(a * 1000) for name, a in zip(MEASUREMENTS, LOAD_CAPS)} |
                          {'TX_T7_plus_T10': float(LOAD_CAP_A[-1] * 1000), 'total': float(TOTAL_CAP_A * 1000)},
        'load_polytope_vertices': len(VERTICES), 'transient_edge_us': EDGES_US, 'ramp_start_delays_us': DELAYS_US,
        'simulation_duration_us': SIMULATION_US, 'observation_step_us': SAMPLE_STEP_US,
        'bead_corners_per_source_and_assembly': 64,
        'C25_effective_uF': {name: C25_EFFECTIVE_UF.get(name, 12.) for name in CONFIGURATIONS},
        'model_limits': ('All three load states obey current limits. Between states, equal-duration ramps '
                         'preserve the limits through convex mixing. Finite delay and timestamp grid. '
                         'Passive circuit only, no active regulator or supervisor trigger model.'),
        'results': {},
    }
    with ProcessPoolExecutor(args.jobs) as executor:
        for name in CONFIGURATIONS:
            tasks = product((args.meshes,), (name,), SOURCES_MOHM, BEAD_CORNERS, BEAD_CORNERS)
            corners = list(executor.map(scan, tasks, chunksize=4))
            computed = summarize(corners, target)
            report['results'][name] = computed
            print(name, [computed[str(s)]['T10']['monitor_margin_mV'] for s in SOURCES_MOHM], flush=True)
    args.waveforms.mkdir(parents=True, exist_ok=True)
    report['waveforms'] = {}
    for label, source, channel, kind in (('tx-min', 45, 'T10', 'minimum'),
                                          ('rx-min', 45, 'RX_1V1', 'minimum'),
                                          ('serdes-max', 5, 'SERDES_1V1', 'maximum')):
        row = report['results']['base_120R'][str(source)][channel][kind]
        out = args.waveforms / f'a3-pdn-staggered-{label}.csv'
        report['waveforms'][label] = witness(args.meshes, 'base_120R', source, row, channel, out)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
