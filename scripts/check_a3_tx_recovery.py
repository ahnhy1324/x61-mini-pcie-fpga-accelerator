"""Compare A3 60-ohm TX divider choices and the settled recovery envelope."""

import json
from itertools import product
from pathlib import Path

import numpy as np

from check_a3_first_article_sourcing import (
    ASSEMBLY, LOAD_ALLOWANCE_MV, RETURN_ALLOWANCE_MV, REPLACEMENTS, analyze, read,
)
from check_a3_pdn_staggered_load import VERTICES, configured_model, witness
from check_a3_tx_shared_load import BASE_COMPARISON, BEAD_CORNERS, MEASUREMENTS, SOURCES_MOHM
from compare_card_serdes_filters import simulate


ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT / 'docs/data/a3-tx-shared-copper.json'
OUTPUT = ROOT / 'docs/data/a3-tx-recovery.json'
OPTIONS = {'R110': REPLACEMENTS['R110'], 'R111': REPLACEMENTS['R111']}
MONITORS = MEASUREMENTS[:4]
TX = MONITORS.index('T10')
SENSITIVITY_STAGES = (
    'quote_as_built', 'quote_1000h_resistor_sensitivity', 'quote_8000h_divider_sensitivity',
)


def steady_drop(supply, loads):
    """Return positive DC drops in mV with inductors short and capacitors open."""
    core, branches, _, resistance, _, source_mohm, _ = supply
    branch_a = np.array((loads[1], loads[2], loads[3:].sum()))
    upstream = loads.sum() * source_mohm + 1000 * (core @ np.r_[branch_a, loads[0]])
    drops = [upstream[-1]]
    for i, current in enumerate((loads[1:2], loads[2:3], loads[3:])):
        local = branches[i][-len(current):, -len(current):] @ current
        drops.extend(upstream[i] + 1000 * (resistance[i] * branch_a[i] + local))
    return np.asarray(drops)


def settled_envelope(loads, regulator, extra_mv, returns):
    settled = {}
    ripple = regulator['allowed_ripple_peak'] * 1000
    for source in SOURCES_MOHM:
        # With settled current and finite DCR, L and C do not contribute.
        losses = []
        for corner in BEAD_CORNERS:
            supply, _, _, _ = configured_model(MESH, ASSEMBLY, source, (0, 0, 0), corner)
            losses.append([steady_drop(supply, amps) for amps in loads])
        losses = np.asarray(losses)
        settled[str(source)] = by_rail = {}
        for i, rail in enumerate(MONITORS):
            bead, vertex = np.unravel_index(losses[:, :, i].argmax(), losses.shape[:2])
            drop = losses[bead, vertex, i]
            by_rail[rail] = {
                'worst_DC_drop_mV': round(float(drop), 6),
                'load_mA': (loads[vertex] * 1000).tolist(),
                'bead_DCR_corner': list(BEAD_CORNERS[bead]),
                'lower_voltage_before_threshold_mV': round(
                    regulator['minimum_dc'] * 1000 - ripple - returns[i] - extra_mv - drop, 6),
            }
    return settled


def source_checks():
    running = read('a3-pdn-staggered.json')
    row = running['results'][ASSEMBLY]['45']['T10']['minimum']
    proof = witness(MESH, ASSEMBLY, 45, row, 'T10', c25_uF=12.)
    supply, local, _, _ = configured_model(MESH, ASSEMBLY, 45, (1, 1, 1), (1, 1, 1))
    load = np.array((.180, .050, .010, .029, .031))
    _, _, _, traces = simulate(*supply, load, load, .5, local_caps=local)
    np.testing.assert_allclose(-traces[0, :5], steady_drop(supply, load), atol=1e-8)
    return proof, min(0., proof['minimum_delta_mV'] - row['value_mV'])


def compare():
    base = read(BASE_COMPARISON.name)
    running_witness, sample_correction = source_checks()
    original = analyze()['variants']
    spatial = read('a3-voltage-sense-spatial.json')['rail_rows']
    base_case = original['original_parts']
    maximum_u43 = base['monitor_threshold_max_V']
    assert maximum_u43[TX] == base_case['u43_threshold_V']['maximum']
    tx_static = spatial['TX_1V1']['static_detection_margin_after_spatial_screen_mV']
    serdes_static = spatial['SERDES_1V1']['static_detection_margin_after_spatial_screen_mV']
    allowances = np.asarray(base['historic_monitor_ground_mV'])
    drop_allowance = base['other_allowance_mV']
    base_limits = base_case['u43_threshold_V']
    base_settled = settled_envelope(VERTICES, base_case['u3_corners_V'], drop_allowance, allowances)
    disk = {
        'scope': 'Current A3 slot-powered 60-ohm passive model. Trip is DC at rated load. '
                 'Normal hold includes modeled staggered-load transients. Recovery is voltage '
                 'headroom at already settled U3, without imposing FPGA load collapse or ramp timing.',
        'beads': 'FB3/FB4/FB5 MPZ1608Y600BTD25',
        'C25_effective_uF': sorted({row['C25_effective_uF'] for row in base_case['staggered_loads']}),
        'slot_source_resistances_mOhm': list(SOURCES_MOHM),
        'settled_load_vertices': len(VERTICES),
        'bead_DCR_corners_per_source': len(BEAD_CORNERS),
        'fit': {ref: {'original_MPN': old, 'trial_MPN': new, 'value': value}
                for ref, (old, new, value, _, _) in OPTIONS.items()},
        'LTC2962_timer': {'C144_pF': 470, 'nominal_reset_ms': round(470 / 83, 6),
                          'specified_fall_delay_max_us_at_10pct_overdrive': 40},
        'base_DC_at_45mOhm': base_settled['45'],
        'normal_TX_witness': running_witness,
        'candidates': {},
    }
    combinations = [('baseline', base_case, ())]
    combinations.extend(
        (f'{kind}_{stage.removeprefix("quote_")}', original[stage], altered)
        for kind, altered in (('TX_only', (TX,)), ('option_D', (1, TX)))
        for stage in SENSITIVITY_STAGES)
    for name, option, altered in combinations:
        is_d = name.startswith('option_D_')
        regulator = option['u3_corners_V'] if is_d else base_case['u3_corners_V']
        limits = option['u43_threshold_V']
        change_low = 1000 * (limits['minimum'] - base_limits['minimum'])
        change_high = 1000 * (limits['maximum'] - base_limits['maximum'])
        extra = LOAD_ALLOWANCE_MV if altered else 0.
        return_delta = RETURN_ALLOWANCE_MV if altered else 0.
        supply_delta = (regulator['minimum_dc'] - base_case['u3_corners_V']['minimum_dc']) * 1000
        all_hold = []
        for row, rail in product(base_case['staggered_loads'], range(len(MONITORS))):
            margin = row['margins_mV'][MONITORS[rail]]['monitor']
            margin += supply_delta - extra - (change_high + return_delta if rail in altered else 0.)
            if rail == TX and row['C25_effective_uF'] == 12. and row['source_mOhm'] == 45:
                # Validate the stored 0.1-us minimum with the 0.025-us witness.
                margin += sample_correction
            all_hold.append((margin, MONITORS[rail], row['source_mOhm'], row['C25_effective_uF']))
        tx_hold = min(row for row in all_hold if row[1] == 'T10')
        recovery = []
        for source, rail in product(SOURCES_MOHM, range(len(MONITORS))):
            voltage = base_settled[str(source)][MONITORS[rail]]['lower_voltage_before_threshold_mV']
            threshold = maximum_u43[rail] * 1000
            if rail in altered:
                threshold += change_high + return_delta
            recovery.append((voltage + supply_delta - extra - threshold, MONITORS[rail], source))
        tx_settled = min(row for row in recovery if row[1] == 'T10')
        tx_trip = tx_static + (change_low - return_delta if altered else 0.)
        limiting_hold = min(all_hold)
        limiting_recovery = min(recovery)
        disk['candidates'][name] = {
            'TX_threshold_V': limits,
            'slow_trip_T7_margin_mV': round(tx_trip, 6),
            'slow_trip_SERDES_margin_mV': round(
                serdes_static + (change_low - return_delta if is_d else 0.), 6),
            'TX_normal_hold_margin_mV': round(tx_hold[0], 6),
            'limiting_normal_hold': {
                'margin_mV': round(limiting_hold[0], 6), 'pickup': limiting_hold[1],
                'source_mOhm': limiting_hold[2], 'C25_uF': limiting_hold[3],
            },
            'TX_settled_recovery_margin_mV': round(tx_settled[0], 6),
            'limiting_settled_recovery': {
                'margin_mV': round(limiting_recovery[0], 6), 'pickup': limiting_recovery[1],
                'source_mOhm': limiting_recovery[2],
            },
            'TX_comparator_overdrive_at_T7_floor_pct': round(100 * tx_trip / (limits['minimum'] * 1000), 6),
        }
    return disk


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(compare(), indent=2) + '\n', encoding='utf-8', newline='\n')
