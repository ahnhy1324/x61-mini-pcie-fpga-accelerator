"""Screen the U46 board with three 60-ohm beads and staggered 1.1 V loads."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path
import json

import numpy as np

import check_a3_pdn_staggered_load as stagger
from check_a3_pdn_options import BEADS, LOCAL_CAPS, PORTS
from check_a3_tx_shared_load import BASE_COMPARISON, BEAD_CORNERS, SOURCES_MOHM, matrix
from check_a3_precision_resistors import ORIGINAL_R9, regulator


def read(path):
    return json.loads(path.read_bytes())


def mesh_rows(source, rail):
    if source.is_file():
        return read(source)['meshes'][rail]['meshes']
    if rail == 'TX-dual':
        return [read(source / f'TX-dual-{area}.json') for area in (.012, .024)]
    rows = [read(source / f'{rail}-{size}.json') for size in ('fine', 'coarse')]
    for row in rows:
        row['ports'] = ['.'.join(terminal) for terminal in (row['source'], *row['target_order'])]
    return rows


def configured_model(mesh, name, source, lc, rc, c25_uF=None):
    assert name == 'U46_60R' and c25_uF is None
    bead = BEADS['Y600']
    l_nh = [bead['estimate_L_nH'][i] for i in lc]
    dcr_mohm = [bead['estimate_DCR_mOhm'][i] for i in rc]
    core, *branches = mesh
    supply = (core, branches, (17.030675, 5., 5.),
              np.array(dcr_mohm) * .001, np.array(l_nh) * 1e-9, source, 19.19)
    return supply, LOCAL_CAPS, l_nh, dcr_mohm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--meshes', type=Path, required=True,
                        help='Copper mesh extraction directory or an earlier U46 report JSON')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    meshes = []
    evidence = {}
    for rail in ('CORE_1V1', 'SERDES_1V1', 'RX_1V1', 'TX-dual'):
        rows = mesh_rows(args.meshes, rail)
        ports = (*PORTS['TX_1V1'], 'U1.T7') if rail == 'TX-dual' else PORTS[rail]
        values, error = matrix(rows, list(ports))
        meshes.append(values)
        evidence[rail] = {'max_mesh_delta_mOhm': error, 'meshes': rows}
    bases = read(BASE_COMPARISON)
    bases['regulator_corners_V'] = regulator(ORIGINAL_R9)
    target = stagger.margins(bases)
    groups = {}
    cases = list(product(BEAD_CORNERS, BEAD_CORNERS))
    scan = partial(stagger.scan, model=configured_model)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for source in SOURCES_MOHM:
            groups[str(source)] = list(pool.map(scan, [(meshes, 'U46_60R', source, l, r) for l, r in cases]))
            print('Completed', source, 'mOhm,', len(cases), 'corner combinations', flush=True)
    result = stagger.summarize([row for group in groups.values() for row in group], target)
    # Replay the reported highest overshoot and smallest monitored margin
    # with the original circuit simulation and the actual staggered waveform.
    checks = []
    for source, channel, kind in ((5, 'T7', 'maximum'), (45, 'RX_1V1', 'minimum')):
        point = result[str(source)][channel][kind]
        checks.append(stagger.witness(meshes, 'U46_60R', source, point, channel, model=configured_model))
    report = {
        'board': 'A3 U46 sensor-rail monitor, low-resistance divider',
        'bead': BEADS['Y600'], 'C25_effective_uF': 17.030675,
        'U3_effective_reservoir_uF': 19.19, 'regulator_corners_V': bases['regulator_corners_V'],
        'edges_us': stagger.EDGES_US, 'stagger_delays_us': stagger.DELAYS_US,
        'time_window_us': stagger.SIMULATION_US, 'step_us': stagger.SAMPLE_STEP_US,
        'load_polytope_vertices': len(stagger.VERTICES),
        'corner_sets_per_source': len(cases), 'meshes': evidence, 'margin_by_source_mOhm': result,
        'load_caps_mA': [float(amps * 1000) for amps in stagger.LOAD_CAPS],
        'total_cap_mA': float(stagger.TOTAL_CAP_A * 1000),
        'shared_tx_cap_mA': float(stagger.LOAD_CAPS[-1] * 1000),
        'worst_case_replays': checks,
        'limitations': 'Positive copper and passive regulator source. Historical ground offsets; ripple and mounted capacitance need measurement.'
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    for source, channels in result.items():
        print(source, {name: [x['operating_upper_margin_mV'], x['monitor_margin_mV']] for name,x in channels.items()})

if __name__ == '__main__':
    main()
