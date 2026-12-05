"""Evaluate damper tap placement and connection inductance on the A3 PDN."""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_card_serdes_damping import bounds, rail_margins
from compare_card_serdes_filters import INPUTS, PORTS, RAILS, ROOT, read_json, sha256, simulate


CONNECTIONS = {
    'local': {'references': ('C81', 'C79', 'C80'), 'resistance_mOhm': (25, 25, 25),
              'loop_inductance_nH': (4, 4, 4), 'bulk_uF': (12, 5, 5)},
    'remote': {'references': ('FB3', 'C26', 'C27'), 'resistance_mOhm': (18, 40, 40),
               'loop_inductance_nH': (3, 7, 7), 'bulk_uF': (12, 5, 5)},
    'remote_polymer_replacing_mlcc': {'references': ('C25', 'C26', 'C27'), 'resistance_mOhm': (35, 35, 35),
                                      'loop_inductance_nH': (7, 7, 7), 'bulk_uF': (0.001, 0.001, 0.001)},
}


def tap_indices(ports, references):
    result = []
    for rail, ref in zip(RAILS, references):
        info = ports['rails'][rail]
        indices = {port: i for i, port in enumerate((info['bulk'], *info['decouplers']))}
        result.append(None if ref == info['bead'] else indices[ref])
    return result


def validate_zero_length_limit(core, meshes, local_indices):
    caps = (12, 5, 5)
    trial = (core, meshes, caps, np.full(3, .003), np.full(3, 450e-9), 35, 19.19,
             np.array((.110, .100, .030, .060)), np.zeros(4), .5)
    *_, legacy = simulate(*trial, damping=(60, .15))
    *_, near_zero = simulate(*trial, damping=(60, .15), damper_taps=local_indices, damper_series_nH=.001)
    # The inductive model must converge to the same-port RC model as L → 0.
    np.testing.assert_allclose(near_zero, legacy, atol=.025)
    return float(np.max(abs(legacy - near_zero)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()

    mesh_source, ports = read_json(INPUTS), read_json(PORTS)
    board = ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'
    assert sha256(board) == ports['pcb_sha256']
    core = np.asarray(mesh_source['core_positive_network']['dc_transfer_mOhm']) * .001
    meshes = [np.asarray(ports['rails'][rail]['dc_transfer_mOhm']) * .001 for rail in RAILS]
    limit_error = validate_zero_length_limit(core, meshes, tap_indices(ports, CONNECTIONS['local']['references']))
    output = {'pcb_sha256': sha256(board), 'port_model_sha256': sha256(PORTS),
              'max_1pH_limit_difference_mV': limit_error,
              'resistance_basis': 'Connection allocations include supply and return; ESR applies to the capacitor itself.',
              'limits': 'Connection R/L values are sensitivity inputs, not an extraction from a routed board.',
              'rail_order': ['CORE_1V1', *RAILS], 'configurations': {}}
    scenarios = {
        'component_screened': ((60, 120), (.12, .20)),
        'component_wide': ((40, 120), (.10, .28)),
    }
    bead_cases = [(450, 450, 450), (1200, 1200, 1200), (1200, 450, 1200), (450, 1200, 450)]
    for name, connection in CONNECTIONS.items():
        profiles = ('component_screened',) if name == 'remote_polymer_replacing_mlcc' else scenarios
        output['configurations'][name] = {'connection': connection, 'components': {}}
        taps = tap_indices(ports, connection['references'])
        for profile in profiles:
            capacities, esr_values = scenarios[profile]
            results = []
            for beads, bead_dcr, source, cap, esr in product(bead_cases, (3, 45), (5, 35), capacities, esr_values):
                series_resistance = esr + np.array(connection['resistance_mOhm']) * .001
                peak, drop = bounds(core, meshes, connection['bulk_uF'], np.asarray(beads) * 1e-9,
                                    bead_dcr * .001, source, 19.19, (cap, series_resistance),
                                    damper_taps=taps, damper_series_nH=connection['loop_inductance_nH'])
                results.append({'bead_L_nH': beads, 'bead_DCR_mOhm': bead_dcr, 'source_mOhm': source,
                                'damper_capacitance_uF': cap, 'component_ESR_ohm': esr,
                                'peak_mV': peak.tolist(), 'drop_mV': drop.tolist()})
            peak = np.max([case['peak_mV'] for case in results], axis=0)
            drop = np.max([case['drop_mV'] for case in results], axis=0)
            output['configurations'][name]['components'][profile] = {
                'case_count': len(results), 'peak_mV': peak.tolist(), 'drop_mV': drop.tolist(),
                'trim_8660_24p9': rail_margins(peak, drop)['8660+24.9'],
                'worst_cases': {metric: [dict(max(results, key=lambda r: r[metric][i])) for i in range(4)]
                                for metric in ('peak_mV', 'drop_mV')},
            }
            print(f'{name} {profile}: {len(results)} cases', flush=True)
    args.output.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
