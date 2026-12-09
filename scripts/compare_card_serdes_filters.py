"""Compare A3 SERDES filters on the shared CORE rail.

The regulator is a bounded Thevenin source in this engineering screen. The
source resistance is a scenario input. It does not represent TI loop gain.
"""

import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.signal import StateSpace, lsim

from check_card_pdn_transient import (
    FINDINGS, PORTS, ROOT, ac_screen, bead_impedance, capacitive_ports,
    read_json, sha256,
)


INPUTS = ROOT / 'docs/data/card-serdes-filter-inputs.json'
RAILS = ('SERDES_1V1', 'RX_1V1', 'TX_1V1')
BEADS = {
    'BLM18SG121TN1': (45, (450, 1200)),
    'BLM18SG700TN1': (39, (260, 550)),
    'BLM18SG260TN1': (16, (100, 230)),
}
CONFIGURATIONS = {
    'baseline': ('BLM18SG121TN1', False),
    'larger_c_only': ('BLM18SG121TN1', True),
    '70ohm_and_larger_c': ('BLM18SG700TN1', True),
    '26ohm_and_larger_c': ('BLM18SG260TN1', True),
}
REFERENCE_STEP_A = (0, .050, .0005, .013)


def plot_release(output, waves, high_budget):
    import matplotlib.pyplot as plt

    names = [
        ('baseline', 'A3: 120 Ω + baseline C', '#284a65'),
        ('larger_c_only', '120 Ω + 47/22 µF', '#027b74'),
        ('70ohm_and_larger_c', '70 Ω + 47/22 µF', '#ad6034'),
        ('26ohm_and_larger_c', '26 Ω + 47/22 µF', '#65539b'),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11.1, 4.7), sharey=True)
    for axis, rail, column in zip(axes, ('SERDES_1V1', 'TX_1V1'), (2, 4)):
        axis.axhline(high_budget[column - 1], color='#ac253c', linestyle='--', linewidth=1.2,
                    label='Upper headroom after DC and ripple budget')
        for key, label, color in names:
            samples = np.asarray(waves[key])
            axis.plot(samples[:, 0] - 5, samples[:, column], label=label, color=color, linewidth=1.8)
        axis.set_title(rail, loc='left', fontweight='bold')
        axis.set_xlabel('Time from load release (µs)')
        axis.set_xlim(-2, 110)
        axis.grid(alpha=.22)
        axis.spines[['top', 'right']].set_visible(False)
    axes[0].set_ylabel('Change from unloaded DC (mV)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles[1:] + handles[:1], labels[1:] + labels[:1], ncol=3, loc='lower center',
               frameon=False, fontsize=9, bbox_to_anchor=(.5, .01))
    fig.suptitle('A3 · Simulated release of simultaneous CORE and SERDES loads',
                 x=.10, y=.97, ha='left', fontsize=15, fontweight='bold')
    fig.text(.10, .88, '0.5 µs edge · 35 mΩ source · 19.19 µF CORE reservoir · high-L case',
             color='#4a5964', fontsize=10)
    fig.subplots_adjust(left=.10, right=.975, top=.79, bottom=.24, wspace=.18)
    fig.savefig(output, dpi=155, facecolor='white')
    plt.close(fig)


def simulate(core_copper, rail_copper, bulk_uF, series_r, series_l,
             source_mOhm, core_uF, initial_A, final_A, edge_us, damping=None, duration_us=140,
             bulk_esr_ohm=.012, damper_taps=None, damper_series_nH=None, local_caps=None,
             second_transition=None):
    """Solve the shared reservoir and post-bead branches over one or two ramps.

    second_transition is the delay after the first ramp starts and the final load
    vector. Both ramps have the same duration.
    """
    tx_load_count = len(initial_A) - 3
    assert tx_load_count in (1, 2) and len(initial_A) == len(final_A)
    if tx_load_count == 2 and damping is not None:
        raise ValueError('The two-port TX model expects the native PCB capacitor ports')
    sizes = [len(mesh) - count for mesh, count in zip(rail_copper, (1, 1, tx_load_count))]
    local = local_caps if local_caps is not None else [[(.070, .035)] * (n - 1) for n in sizes]
    assert [len(row) + 1 for row in local] == sizes
    caps = [np.r_[bulk, [c for c, _ in row]] for bulk, row in zip(bulk_uF, local)]
    esr = [np.r_[value, [r for _, r in row]]
           for value, row in zip(np.broadcast_to(bulk_esr_ohm, (3,)), local)]
    has_series_damper = damper_series_nH is not None
    if damping is not None and not has_series_damper:
        damping_uF, damping_ohm = damping
        # Duplicate the closest existing decoupler port. This represents an
        # ideal very short RC branch there while keeping the 100 nF in place.
        selection = [np.r_[np.arange(n), n - 1, n] for n in sizes]
        rail_copper = [mesh[np.ix_(nodes, nodes)] for mesh, nodes in zip(rail_copper, selection)]
        caps = [np.r_[branch, value] for branch, value in zip(caps, np.broadcast_to(damping_uF, (3,)))]
        esr = [np.r_[branch, value] for branch, value in zip(esr, np.broadcast_to(damping_ohm, (3,)))]
    ends = np.r_[3, 3 + np.cumsum([len(branch) for branch in caps])]
    blocks = [slice(a, b) for a, b in zip(ends, ends[1:])]
    caps = [branch * 1e-6 for branch in caps]
    if has_series_damper:
        if damping is None or damper_taps is None or len(damper_taps) != len(rail_copper):
            raise ValueError('A series damper needs its RC values and one tap per rail')
        ports = [inductive_damper_port(mesh, resistance, tap)
                 for mesh, resistance, tap in zip(rail_copper, esr, damper_taps)]
        capacitance, resistance = [np.broadcast_to(x, (3,)) for x in damping]
        inductance = np.broadcast_to(damper_series_nH, (3,)) * 1e-9
        assert np.all(inductance > 0)
    else:
        ports = [capacitive_ports(mesh, resistance) for mesh, resistance in zip(rail_copper, esr)]

    # The direct CORE load is placed at NT2. The shared array includes mutual
    # resistance from the regulator/output reservoir out to all four ports.
    source_ohm = source_mOhm * 1e-3
    capacitor_esr_ohm = .005

    def evaluate(state, loads):
        bead_currents = state[:3]
        core_current = loads[0] + sum(bead_currents)
        reservoir_voltage = state[ends[-1]]
        v_reg = (source_ohm * reservoir_voltage - source_ohm * capacitor_esr_ohm * core_current) / (
            source_ohm + capacitor_esr_ohm)
        upstream = v_reg - core_copper @ np.r_[bead_currents, loads[0]]
        bias = state[-6:-3] if has_series_damper else np.zeros(3)
        tx_load = loads[3] if tx_load_count == 1 else loads[3:]
        args = zip(ports, bead_currents, blocks, (loads[1], loads[2], tx_load), bias)
        if has_series_damper:
            local = [port(ib, state[branch], iout, damper_i) for port, ib, branch, iout, damper_i in args]
        else:
            local = [port(ib, state[branch], iout) for port, ib, branch, iout, _ in args]
        bead_derivatives = (upstream[:3] - series_r * bead_currents
                            - np.array([branch[0] for branch in local])) / series_l
        cap_derivatives = [branch[1] / cap for branch, cap in zip(local, caps)]
        i_reservoir = -v_reg / source_ohm - core_current
        derivatives = np.r_[bead_derivatives, *cap_derivatives, i_reservoir / (core_uF * 1e-6)]
        if has_series_damper:
            tap_voltage = np.array([branch[3] for branch in local])
            derivatives = np.r_[derivatives, (tap_voltage - resistance * bias - state[-3:]) / inductance,
                                bias / (capacitance * 1e-6)]
        load_voltages = np.concatenate([np.atleast_1d(branch[2]) for branch in local])
        return derivatives, np.r_[upstream[-1], load_voltages, v_reg]

    n_states = int(ends[-1] + 1 + (6 if has_series_damper else 0))
    load_count = len(initial_A)
    with_state = [evaluate(s, np.zeros(load_count)) for s in np.eye(n_states)]
    with_load = [evaluate(np.zeros(n_states), u) for u in np.eye(load_count)]
    a, c = (np.column_stack(values) for values in zip(*with_state))
    b, d = (np.column_stack(values) for values in zip(*with_load))
    assert np.all(np.linalg.eigvals(a).real < 0)
    x0 = np.linalg.solve(a, -b @ initial_A)
    t_us = np.linspace(0, duration_us, round(duration_us / .025) + 1)
    loads = initial_A + np.clip((t_us - 5) / edge_us, 0, 1)[:, None] * (final_A - initial_A)
    if second_transition is not None:
        delay_us, settled_A = second_transition
        assert delay_us >= 0 and 5 + delay_us + edge_us < duration_us
        loads += np.clip((t_us - 5 - delay_us) / edge_us, 0, 1)[:, None] * (settled_A - final_A)
        final_A = settled_A
    x_end = np.linalg.solve(a, -b @ final_A)
    _, traces, _ = lsim(StateSpace(a, b, c, d), U=loads, T=t_us*1e-6, X0=x0)
    steady_start = c @ x0 + d @ initial_A
    steady_end = c @ x_end + d @ final_A
    np.testing.assert_allclose(traces[0], steady_start, atol=1e-8)
    np.testing.assert_allclose(traces[-1], steady_end, atol=.001)
    peak_above_no_load = np.maximum(0, traces.max(axis=0)) * 1000
    # Compare the transient minimum to steady state with the higher current
    # endpoint in this direction. Async branches may have mixed endpoints.
    extra_dip = np.maximum(0, np.minimum(steady_start, steady_end) - traces.min(axis=0)) * 1000
    return peak_above_no_load, extra_dip, t_us, traces * 1000


def inductive_damper_port(mesh, esr, tap):
    """Local DC transfer matrix with a known instantaneous damper current."""
    # The bead output is the reference node of the transfer matrix.
    z_tap = np.zeros(mesh.shape[0]) if tap is None else mesh[tap]
    conductance = np.linalg.inv(mesh[:-1, :-1] + np.diag(esr))
    weighted = conductance.sum(axis=0)

    def port(bead_current, cap_voltage, load, damper_i):
        offset = cap_voltage + mesh[:-1, -1] * load + z_tap[:-1] * damper_i
        v_bead = (bead_current - load - damper_i + weighted @ offset) / weighted.sum()
        cap_i = conductance @ (v_bead - offset)
        sinks = np.r_[cap_i, load]
        v_load = v_bead - mesh[-1] @ sinks - z_tap[-1] * damper_i
        v_tap = v_bead - z_tap @ sinks - (0 if tap is None else z_tap[tap]) * damper_i
        return v_bead, cap_i, v_load, v_tap

    return port


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bead-zip', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--waveforms', type=Path)
    parser.add_argument('--plot', type=Path, help='Render the selected unload scenario with Matplotlib')
    args = parser.parse_args()

    ports, detail, findings = (read_json(p) for p in (PORTS, INPUTS, FINDINGS))
    assert sha256(ROOT / findings['source']) == ports['pcb_sha256'] == findings['source_sha256']
    assert sha256(ROOT/'review/fabrication/card-review-netlist.xml') == ports['netlist_sha256']
    model = detail['core_positive_network']
    voltage = findings['p0']['static_rails']
    assert model['native_mesh_sha256'] == voltage['fine_mesh_comparison']['model_shas']['CORE_1V1']
    assert model['port_order'] == [[ports['rails'][rail]['bead'], '1'] for rail in RAILS] + [['NT2', '1']]
    meshes = [np.array(ports['rails'][r]['dc_transfer_mOhm']) * 1e-3 for r in RAILS]
    core = np.asarray(model['dc_transfer_mOhm']) * 1e-3
    np.testing.assert_allclose(core, core.T, atol=1e-8)
    np.linalg.cholesky(core)
    static = voltage['smaller_observed_margins_by_bead_dcr_mOhm']['45.0']
    high_budget = np.array([static[r]['high_voltage_margin_mV'] for r in ('CORE_1V1', *RAILS)])
    low_budget = np.array([static[r]['worst_load_release_margin_mV'] + 26.5
                           for r in ('CORE_1V1', *RAILS)])
    slow_budget = np.array([static[r]['minimum_slow_falling_margin_mV'] for r in ('CORE_1V1', *RAILS)])
    frequency = np.sort(np.r_[np.geomspace(1e6, 20e6, 400), 2.2e6])
    fractions = {
        'SERDES only': (0, .100, 0, 0),
        'TX only': (0, 0, 0, .060),
        'all filtered rails': (0, .100, .030, .060),
        'CORE and all filtered rails': (.300, .100, .030, .060),
        'datasheet per-channel sensitivity': REFERENCE_STEP_A,
    }
    report = {}
    waves = {}
    for name, (bead, changed) in CONFIGURATIONS.items():
        hot_mOhm, inductances = BEADS[bead]
        # Lower DCR reduces DC drop. The release budget adjustment only
        # applies to the two branches whose nominal bead changes.
        release_budget = low_budget.copy()
        release_budget[[1, 3]] += (45 - hot_mOhm) * np.array([.100, .060])
        capacities = [6., 3.378, 4.220]
        if changed:
            capacities[0] = detail['candidates']['C25']['screen_uF'][0]
            capacities[2] = detail['candidates']['C27']['screen_uF'][0]
        derived = {}
        for part in dict.fromkeys([bead, 'BLM18SG121TN1']):
            derived[part] = bead_impedance(args.bead_zip, frequency, part+'.mod')
        results = []
        for high_l, source_mOhm, core_uF, edge_us, (label, step) in product(
                (False, True), (5, 35), (19.19, 36), (.5, 10), fractions.items()):
            inductance = np.array([inductances[high_l], BEADS['BLM18SG121TN1'][1][high_l],
                                   inductances[high_l]]) * 1e-9
            series_r = np.array([hot_mOhm, 45, hot_mOhm]) * 1e-3
            # Exercise both edges and preserve the other rails' concurrent
            # loads in the synchronous scenario.
            end = np.array(step)
            for direction, initial, final in [('apply', np.zeros(4), end), ('release', end, np.zeros(4))]:
                upper, extra_dip, t, v = simulate(core, meshes, capacities, series_r,
                                                  inductance, source_mOhm, core_uF,
                                                  initial, final, edge_us)
                limits = {'upper_margin_mV': (high_budget - upper[:4]).tolist(),
                          'falling_margin_mV': (release_budget - extra_dip[:4]).tolist(),
                          'peak_above_unloaded_mV': upper[:4].tolist(),
                          'extra_dip_below_endpoint_mV': extra_dip[:4].tolist()}
                results.append({'step': label, 'direction': direction, 'edge_us': edge_us,
                                'inductance_nH': (inductance*1e9).tolist(),
                                'source_mOhm': source_mOhm, 'core_uF': core_uF, **limits})
                if (high_l and source_mOhm == 35 and core_uF == 19.19 and edge_us == .5
                        and direction == 'release' and label == 'CORE and all filtered rails'):
                    waves[name] = np.column_stack([t[::4], v[::4]]).tolist()
        stress = [r for r in results if r['step'] != 'datasheet per-channel sensitivity']
        sensitivity = [r for r in results if r['step'] == 'datasheet per-channel sensitivity']
        upper = np.min([r['upper_margin_mV'] for r in stress], axis=0)
        # This is only a necessary condition. Generously credit the full slow
        # falling allowance to an independent monitor change on every rail.
        required_shift = max(0., -min(upper))
        available_shift = min(release_budget - 26.5 + slow_budget)
        report[name] = {
            'FB3_FB5_part': bead, 'estimated_hot_bead_DCR_mOhm': hot_mOhm,
            'bulk_uF': capacities, 'runs': results,
            'worst_upper_margin_mV': upper.tolist(),
            'worst_falling_margin_mV': np.min([r['falling_margin_mV'] for r in stress], axis=0).tolist(),
            'reference_step_worst_upper_margin_mV': np.min([r['upper_margin_mV'] for r in sensitivity], axis=0).tolist(),
            'reference_step_worst_falling_margin_mV': np.min([r['falling_margin_mV'] for r in sensitivity], axis=0).tolist(),
            'ideal_setpoint_and_threshold_shift_mV': {
                'required_setpoint_drop_for_upper_limit': float(required_shift),
                'maximum_setpoint_drop_after_full_slow_detect_allowance': float(available_shift),
                'uncovered_gap': float(required_shift - available_shift),
            },
            'ac': {rail: ac_screen(mesh, frequency, derived[bead if k != 1 else 'BLM18SG121TN1'][0],
                                   capacities[k], len(mesh)-2)
                   for k, (rail, mesh) in enumerate(zip(RAILS, meshes))},
            'vendor_models': {p: data[1] for p, data in derived.items()},
        }

    damping_screen = []
    # Sweep a short, separate series-RC shunt on each branch with 120-ohm
    # beads still fitted. Use the larger bulk only on SERDES and TX.
    caps = report['larger_c_only']['bulk_uF']
    zero, full = np.zeros(4), np.array(fractions['CORE and all filtered rails'])
    for cap, resistance in product((4., 8., 16., 24., 32.), (.10, .18, .27, .39, .56, .82)):
        settings = (core, meshes, caps, np.full(3, .045), np.full(3, 1.2e-6), 35, 19.19)
        release_peak, release_dip, _, _ = simulate(*settings, full, zero, .5, (cap, resistance))
        _, apply_dip, _, _ = simulate(*settings, zero, full, .5, (cap, resistance))
        damping_screen.append({
            'effective_capacitance_per_branch_uF': cap,
            'total_resistance_including_ESR_ohm': resistance,
            'upper_margin_mV': (high_budget - release_peak[:4]).tolist(),
            'falling_margin_mV': (low_budget - np.maximum(release_dip[:4], apply_dip[:4])).tolist(),
        })

    damping_corners = []
    # The 32 uF case cleared the search condition. Check it against the
    # full modeled source/edge range and test upper capacitance sensitivity.
    for cap, resistance in ((32., .18), (32., .27), (40., .22), (48., .22), (64., .22)):
        peaks, dips = [], []
        for l, source, reservoir, edge, step in product(
                (450, 1200), (5, 35), (19.19, 36), (.5, 10), fractions.values()):
            for start, end in ((zero, np.array(step)), (np.array(step), zero)):
                peak, dip, _, _ = simulate(core, meshes, caps, np.full(3, .045), np.full(3, l*1e-9),
                                            source, reservoir, start, end, edge, (cap, resistance))
                peaks.append(peak[:4])
                dips.append(dip[:4])
        damping_corners.append({
            'effective_capacitance_per_branch_uF': cap,
            'total_resistance_including_ESR_ohm': resistance,
            'run_count': len(peaks),
            'worst_upper_margin_mV': (high_budget - np.max(peaks, axis=0)).tolist(),
            'worst_falling_margin_mV': (low_budget - np.max(dips, axis=0)).tolist(),
        })

    args.output.write_text(json.dumps({
        'pcb_sha256': ports['pcb_sha256'], 'netlist_sha256': ports['netlist_sha256'],
        'inputs_sha256': sha256(INPUTS), 'ports_sha256': sha256(PORTS),
        'rail_order': ['CORE_1V1', *RAILS], 'model': {
            'scope': 'Shared passive copper, three ferrites and local capacitors. Fixed source with scenario impedance, no measured U3 closed-loop response, temperature-dependent ferrite L, or package/plane ESL. Upper and lower limits use separate static worst corners. Room-temperature vendor bead AC models are valid from 1 MHz.',
            'source_scenarios_mOhm': [5, 35], 'core_reservoir_scenarios_uF': [19.19, 36],
            'core_capacitor_ESR_mOhm': 5, 'filter_capacitor_ESR_mOhm': [12, 35],
            'bead_DCR_and_L_scenarios': BEADS,
            'steps_A': fractions,
        }, 'configurations': report, 'series_rc_screen': {
            'conditions': '0.5 us simultaneous full step, 120-ohm bead (1,200 nH and 45 mOhm), 35 mOhm source and 19.19 uF reservoir. Ideal short shunt at C81/C79/C80, installed 100 nF remains. No new landing or proven component fit.',
            'runs': damping_screen,
            'source_and_edge_corners': damping_corners,
        },
    }, indent=2)+'\n', encoding='utf-8', newline='\n')
    if args.waveforms:
        args.waveforms.write_text(json.dumps(waves), encoding='utf-8')
    if args.plot:
        plot_release(args.plot, waves, high_budget)


if __name__ == '__main__':
    main()
