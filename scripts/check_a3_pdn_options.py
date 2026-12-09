"""Compare A3 supply filter options using native-copper port reductions."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

import numpy as np

from check_a3_precision_resistors import ORIGINAL_R9, check_connectivity, regulator
from check_card_direct_monitor import installed_resistances, threshold_from_resistances
from check_card_pdn_transient import ROOT, ac_screen, read_json, sha256
from check_card_serdes_damping import bounds
from check_card_core_monitor_connectivity import read_netlist


RAILS = ('CORE_1V1', 'SERDES_1V1', 'RX_1V1', 'TX_1V1')
PORTS = {
    'CORE_1V1': ('C12.1', 'FB3.1', 'FB4.1', 'FB5.1', 'U1.N9'),
    'SERDES_1V1': ('FB3.2', 'C25.1', 'C77.1', 'C81.1', 'U1.U6'),
    'RX_1V1': ('FB4.2', 'C26.1', 'C79.1', 'U1.T8'),
    'TX_1V1': ('FB5.2', 'C27.1', 'C78.1', 'C80.1', 'C161.1', 'U1.T10'),
    'TX_T7': ('FB5.2', 'C27.1', 'C78.1', 'C80.1', 'C161.1', 'U1.T7'),
}
PARTS = {
    'C12': 'CL10A226MPCNUBE', 'C13': 'CL10A226MPCNUBE', 'C14': 'C1608X7R1C105K080AC',
    'C25': 'GRM188R60J476ME15D',
    **dict.fromkeys(('C26', 'C27', 'C77', 'C78'), 'GRM155R60J226ME11D'),
    'C79': 'C0603X7S1A104K030BC', 'C161': 'C0603X7S1A104K030BC',
}
BULK_UF = (12., 5., 5.)
LOCAL_CAPS = (((5., .015), (.070, .035)), ((.070, .035),), ((5., .015), (.070, .035), (.070, .035)))
SOURCES_MOHM = (5, 35, 45)
# Model parameters in Ω, nH, pF and Ω from the TDK equivalent circuit table.
# The L and DCR intervals are engineering sensitivities, including hot DCR.
BEADS = {
    'S121': {'mpn': 'MPZ1608S121ATDH5', 'ac': (170, 260, .5294, .027),
             'estimate_L_nH': (180, 390), 'estimate_DCR_mOhm': (15, 60)},
    'Y101': {'mpn': 'MPZ1608Y101BTD25', 'ac': (180, 220, .8500, .030),
             'estimate_L_nH': (150, 330), 'estimate_DCR_mOhm': (17, 52)},
    'Y600': {'mpn': 'MPZ1608Y600BTD25', 'ac': (120, 120, .7000, .023),
             'estimate_L_nH': (80, 180), 'estimate_DCR_mOhm': (13, 39)},
}
CONFIGS = {
    'fitted': ('S121', 'S121', 'S121'),
    'Y101_TX': ('S121', 'S121', 'Y101'),
    'Y101_RX_and_TX': ('S121', 'Y101', 'Y101'),
    'Y600_RX_and_TX': ('S121', 'Y600', 'Y600'),
    'Y600_all': ('Y600', 'Y600', 'Y600'),
}


def matrices(receipt):
    decoded = {}
    for name, ports in PORTS.items():
        current = receipt['networks'][name]
        assert current['ports'] == list(ports), name
        assert current['fine']['KCL_residual_A'] < 1e-5
        assert current['coarse']['KCL_residual_A'] < 1e-5
        fine = np.asarray(current['fine']['transfer_mOhm'])
        coarse = np.asarray(current['coarse']['transfer_mOhm'])
        np.testing.assert_allclose(fine, fine.T, atol=2e-5)
        assert np.max(abs(fine - coarse)) < .5, (name, 'mesh did not converge')
        np.linalg.cholesky(fine)
        decoded[name] = fine * .001
    return decoded


def check_ports(netlist):
    check_connectivity(netlist)
    nets, parts = read_netlist(netlist)
    assert all(parts[ref][2] == mpn for ref, mpn in PARTS.items())
    for name, labels in PORTS.items():
        rail = 'TX_1V1' if name == 'TX_T7' else name
        assert all(tuple(s.split('.')) in nets[rail] for s in labels)


def steady_ac(copper, codes):
    freq = np.sort(np.r_[np.geomspace(1e6, 20e6, 250), 2.2e6])
    jw = 2j * np.pi * freq
    result = {}
    for rail, code, cap, local in zip(RAILS[1:], codes, BULK_UF, LOCAL_CAPS):
        resistance, inductance, capacitance, dcr = BEADS[code]['ac']
        z = dcr + 1 / (1 / resistance + 1 / (jw * inductance * 1e-9) + jw * capacitance * 1e-12)
        result[rail] = ac_screen(copper[rail], freq, z, cap, len(local), local_caps=local)
    return result


def compute(task):
    filename, tx, source, ls, dcr = task
    copper = load_copper(filename)
    core = copper['CORE_1V1']
    meshes = [copper[n] for n in (*RAILS[1:3], tx)]
    capacitance = 19.19
    peak, drop = bounds(core, meshes, BULK_UF, np.asarray(ls) * 1e-9, np.asarray(dcr) * .001,
                        source, capacitance, None, local_caps=LOCAL_CAPS)
    return {'source_mOhm': source, 'reservoir_uF': capacitance, 'L_nH': ls, 'DCR_mOhm': dcr,
            'rise_mV': peak.tolist(), 'drop_mV': drop.tolist()}


@lru_cache(maxsize=1)
def load_copper(filename):
    return matrices(read_json(filename))


def run_cases(executor, filename, codes, tx='TX_1V1', sources=SOURCES_MOHM):
    models = [BEADS[code] for code in codes]
    ls = list(product(*(m['estimate_L_nH'] for m in models)))
    dcr = list(product(*(m['estimate_DCR_mOhm'] for m in models)))
    tasks = ((filename, tx, source, l, r)
             for source, l, r in product(sources, ls, dcr))
    return list(executor.map(compute, tasks, chunksize=4))


def summarize(rows, minimum_headroom, upper_headroom):
    groups = {}
    for source in sorted({r['source_mOhm'] for r in rows}):
        group = [row for row in rows if row['source_mOhm'] == source]
        high = [max(group, key=lambda row: row['rise_mV'][i]) for i in range(len(RAILS))]
        low = [max(group, key=lambda row: row['drop_mV'][i]) for i in range(len(RAILS))]
        groups[source] = {
            'cases': len(group),
            'upper_margin_mV': [round(float(upper_headroom - row['rise_mV'][i]), 6)
                                for i, row in enumerate(high)],
            'monitor_margin_mV': [round(float(minimum_headroom[i] - row['drop_mV'][i]), 6)
                                  for i, row in enumerate(low)],
            'max_unload_by_rail': [{'L_nH': row['L_nH'], 'DCR_mOhm': row['DCR_mOhm'],
                                    'rise_mV': round(row['rise_mV'][i], 6)}
                                   for i, row in enumerate(high)],
            'max_drop_by_rail': [{'L_nH': row['L_nH'], 'DCR_mOhm': row['DCR_mOhm'],
                                  'drop_mV': round(row['drop_mV'][i], 6)}
                                 for i, row in enumerate(low)],
        }
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ports', required=True, type=Path)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--pcb', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    check_ports(args.netlist)
    receipt = read_json(args.ports)
    if receipt['pcb_sha256'] != sha256(args.pcb):
        parser.error('The port extraction is for a different PCB')
    copper = load_copper(args.ports)
    dc = regulator(ORIGINAL_R9)
    thresholds = np.array([threshold_from_resistances(
        *installed_resistances(r, 118 if r == 'RX_1V1' else None, 1), 1) for r in RAILS])
    ground = np.asarray(read_json(ROOT / 'docs/data/a3-routed-pdn-transient.json')['monitor_GND_offset_mV'])
    headroom = (dc['minimum_dc'] - dc['allowed_ripple_peak'] - thresholds) * 1e3 - ground - .5
    upper = (1.155 - dc['maximum_dc'] - dc['allowed_ripple_peak']) * 1e3
    report = {'configuration': receipt['configuration'], 'rail_order': RAILS, 'bulk_uF': BULK_UF,
              'local_uF_esr_ohm': LOCAL_CAPS, 'source_reservoir_uF': 19.19, 'bead_models': BEADS,
              'regulator_corners_V': dc, 'monitor_threshold_max_V': thresholds.tolist(),
              'historic_monitor_ground_mV': ground.tolist(), 'other_allowance_mV': .5, 'results': {}}
    with ProcessPoolExecutor(args.jobs) as executor:
        for name, codes in CONFIGS.items():
            rows = run_cases(executor, args.ports, codes)
            data = {'beads': codes, 'T10_load': summarize(rows, headroom, upper),
                    'ac_screen': steady_ac(copper, codes)}
            if name in ('fitted', 'Y600_RX_and_TX'):
                t7 = run_cases(executor, args.ports, codes, tx='TX_T7', sources=(35, 45))
                data['T7_load_sensitivity'] = summarize(t7, headroom, upper)
            report['results'][name] = data
            print(name, [group['monitor_margin_mV'] for group in data['T10_load'].values()], flush=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
