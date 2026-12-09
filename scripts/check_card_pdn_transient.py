"""Screen the A3 post-bead branches with the archived copper port reductions.

Requires NumPy and SciPy. Supply Murata's BLM18 SPICE ZIP for the optional
small-signal AC calculation. The vendor model stays outside the repository.
"""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.signal import StateSpace, lsim


ROOT = Path(__file__).resolve().parents[1]
PORTS = ROOT / 'docs/data/card-pdn-ports.json'
FINDINGS = ROOT / 'docs/data/a3-review-findings.json'
PART_MODEL = 'BLM18SG121TN1.mod'


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def bead_impedance(archive, frequencies, part_model=PART_MODEL):
    with ZipFile(archive) as files:
        member, = [name for name in files.namelist() if Path(name).name == part_model]
        model = files.read(member)
    rows = [line.split() for line in model.decode('ascii').splitlines()
            if line and line[0] in 'RLC' and len(line.split()) == 4]
    nodes = sorted({node for row in rows for node in row[1:3]} - {'port2'})
    assert nodes and 'port1' in nodes
    index = {node: i for i, node in enumerate(nodes)}
    laplace = 2j * np.pi * frequencies
    admittance = np.zeros((len(frequencies), len(nodes), len(nodes)), dtype=complex)
    for name, a, b, value in rows:
        value = float(value)
        branch = {'R': lambda: np.full_like(laplace, 1 / value), 'L': lambda: 1 / (laplace * value),
                  'C': lambda: laplace * value}[name[0]]()
        vector = np.array([(node == a) - (node == b) for node in nodes], dtype=float)
        admittance += branch[:, None, None] * np.outer(vector, vector)
    drive = np.zeros((len(frequencies), len(nodes), 1), dtype=complex)
    drive[:, index['port1'], 0] = 1
    impedance = np.linalg.solve(admittance, drive)[:, index['port1'], 0]
    assert np.all(impedance.real > 0)
    return impedance, {'archive_sha256': sha256(archive),
                       'member_sha256': hashlib.sha256(model).hexdigest()}


def branch_transient(copper, capacitances, resistance, inductance, step, rise_us):
    """Nodal reduction for a stiff regulator, series bead RL and shunt C + ESR.

    Currents are positive from the bead toward capacitors and the load. The
    last port is the FPGA, all other ports terminate into their assigned C.
    """
    n = len(capacitances)
    at_ports = capacitive_ports(copper, np.array([.012] + [.035]*(n-1)))

    def evaluate(state, load):
        bead_current, *cap_voltage = state
        v_bead, cap_currents, v_load = at_ports(bead_current, cap_voltage, load)
        ds = np.r_[(-resistance * bead_current - v_bead) / inductance, cap_currents / capacitances]
        return ds, v_load

    basis = np.eye(n+1)
    response = [evaluate(row, 0.) for row in basis]
    b, d = evaluate(np.zeros(n+1), 1.)
    system = StateSpace(np.column_stack([r[0] for r in response]), b[:, None],
                        [[r[1] for r in response]], [[d]])
    time = np.linspace(0., 530., 10601)
    stimulus = step * np.clip((time - 5.) / rise_us, 0., 1.)
    stimulus -= step * np.clip((time - 265.) / rise_us, 0., 1.)
    _, load_voltage, _ = lsim(system, U=stimulus, T=time*1e-6)
    steady = (resistance + copper[-1, -1]) * step
    assert abs(load_voltage[np.searchsorted(time, 264.9)] + steady) < .0002
    assert abs(load_voltage[-1]) < .0002
    falling = np.flatnonzero((time >= 5.) & (time < 265.))
    rising = np.flatnonzero(time >= 265.)
    trough = falling[np.argmin(load_voltage[falling])]
    peak = rising[np.argmax(load_voltage[rising])]
    return {'step_A': step, 'edge_us': rise_us, 'bulk_uF': float(capacitances[0]*1e6),
            'series_mOhm': resistance*1e3, 'effective_series_nH': inductance*1e9,
            'steady_drop_mV': steady*1e3, 'peak_turn_on_drop_mV': -float(load_voltage[trough])*1e3,
            'extra_dip_past_loaded_DC_mV': max(0., (-float(load_voltage[trough])-steady)*1e3),
            'unload_overshoot_mV': float(load_voltage[peak])*1e3,
            'time_to_peak_turn_on_us': float(time[trough]-5.)}, time, load_voltage


def capacitive_ports(copper, esr):
    """Reduce local copper with shunt capacitor ports followed by load ports."""
    n = len(esr)
    conductance = np.linalg.inv(copper[:n, :n] + np.diag(esr))
    source_row = conductance.sum(axis=0)
    port_coupling = copper[:n, n:]

    def evaluate(bead_current, cap_voltage, load):
        load = np.atleast_1d(load)
        uncoupled = cap_voltage + port_coupling @ load
        v_bead = (bead_current - load.sum() + source_row @ uncoupled) / source_row.sum()
        currents = conductance @ (v_bead - uncoupled)
        assert abs(bead_current - currents.sum() - load.sum()) < 1e-8
        v_load = v_bead - copper[n:, :n] @ currents - copper[n:, n:] @ load
        return v_bead, currents, v_load.squeeze()

    return evaluate


def ac_screen(copper, frequencies, bead, bulk_uF, small_count, local_caps=None):
    n = small_count+1
    jomega = 2j*np.pi*frequencies
    local = local_caps if local_caps is not None else [(.070, .035)] * small_count
    assert len(local) == small_count
    cap_c = np.r_[bulk_uF, [c for c, _ in local]] * 1e-6
    cap_z = (np.r_[.012, [r for _, r in local]] + jomega[:, None] * np.r_[1.5, [.8]*small_count] * 1e-9
             + 1 / (jomega[:, None] * cap_c))
    impedance = copper + (bead + .020 + jomega*3e-9)[:, None, None]
    matrix = impedance[:, :n, :n].copy()
    matrix[:, range(n), range(n)] += cap_z
    mutual = impedance[:, :n, -1]
    parallel = np.linalg.solve(matrix, mutual[:, :, None])[:, :, 0]
    driving = impedance[:, -1, -1] - np.sum(mutual*parallel, axis=1)
    common_drive = np.linalg.solve(matrix, np.ones_like(mutual)[:, :, None])[:, :, 0]
    insertion = 1 - np.sum(mutual*common_drive, axis=1)
    # Evaluate only within the vendor's declared frequency range. The reduced
    # board return assumptions limit the useful upper end well below 3 GHz.
    i = np.argmin(abs(frequencies-2.2e6))
    band = frequencies <= 8e6
    peak = np.flatnonzero(band)[np.argmax(abs(insertion[band]))]
    return {'bulk_uF': bulk_uF, 'transfer_2p2MHz_dB': float(20*np.log10(abs(insertion[i]))),
            'load_Z_2p2MHz_mOhm': float(1e3*abs(driving[i])),
            'maximum_transfer_1_to_8MHz_dB': float(20*np.log10(abs(insertion[peak]))),
            'maximum_transfer_frequency_MHz': float(frequencies[peak]/1e6)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bead-zip', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--waveforms', type=Path)
    args = parser.parse_args()
    ports = read_json(PORTS)
    findings = read_json(FINDINGS)
    board = ROOT / findings['source']
    netlist = ROOT / 'review/fabrication/card-review-netlist.xml'
    assert sha256(board) == ports['pcb_sha256'] == findings['source_sha256']
    assert sha256(netlist) == ports['netlist_sha256']
    frequency = np.sort(np.r_[np.geomspace(1e6, 20e6, 420), 2.2e6])
    bead, vendor = bead_impedance(args.bead_zip, frequency) if args.bead_zip else (None, None)
    dc = findings['p0']['static_rails']['smaller_observed_margins_by_bead_dcr_mOhm']['45.0']
    aux = findings['p0']['static_aux_rails']['results']
    data = {'pcb_sha256': sha256(board), 'netlist_sha256': sha256(netlist), 'ports_sha256': sha256(PORTS),
            'vendor_ac_model': vendor,
            'transient_assumptions': {'series_before_rail_mOhm':60, 'bulk_esr_mOhm':12, 'pin_esr_mOhm':35,
                                      'pin_capacitor_uF':.070, 'inductance_sweep_nH':[450,850,1200],
                                      'rise_fall_time_us':[.5,10],
                                      'threshold_conversion':'The static recovery corner already uses the maximum SENSE hysteresis (10 mV). Remove that allowance at the minimum allocated divider gain to bound the maximum falling threshold. The static corner retains its existing ripple allowance.',
                                      'scope':'Passive low-frequency sensitivity with stiff upstream source and selected RL values. No measured hot bead, active regulator, package or board loop ESL.'},
            'ac_assumptions': {'frequency_Hz':[1e6,20e6], 'ordinary_temperature_C':25, 'bead_dc_bias_A':0,
                               'prebead_copper_R_mOhm':20, 'prebead_inductance_nH':3,
                               'bulk_mount_and_part_esl_nH':1.5, 'pin_mount_and_part_esl_nH':.8,
                               'scope':'Vendor impedance model at room temperature and 0 A bias. Board resistance from native copper model. ESL is lumped sensitivity. No loop gain or compliance result.'},
            'rails':{}}
    waves = {}
    for rail in ports['rail_order']:
        port = ports['rails'][rail]
        copper = np.array(port['dc_transfer_mOhm'])*1e-3
        np.testing.assert_allclose(copper, copper.T, atol=1e-8)
        count = len(port['decouplers'])
        snap = {'capacitor':port['bulk'], 'load_ball':port['load_ball'], 'transient':[], 'ac':[]}
        release = dc[rail]['worst_load_release_margin_mV'] if rail in dc else aux[rail]['rising_margin_by_bead_DCR_mOhm']['45.0']
        divider_bound = 2.65 if rail in dc else 6.0
        snap['conservative_loaded_dc_to_max_falling_threshold_mV'] = release + 10*divider_bound
        assert snap['conservative_loaded_dc_to_max_falling_threshold_mV'] > 0
        for value in port['bulk_screen_uF']:
            if vendor:
                snap['ac'].append(ac_screen(copper, frequency, bead, value, count))
            for nominal_nh in (450,850,1200):
                for rise in (.5,10.):
                    result,t,v = branch_transient(copper, np.r_[value,[.070]*count]*1e-6,
                                                  .060, nominal_nh*1e-9, port['full_load_step_A'], rise)
                    result['remaining_falling_threshold_budget_mV'] = (
                        snap['conservative_loaded_dc_to_max_falling_threshold_mV']-result['extra_dip_past_loaded_DC_mV'])
                    snap['transient'].append(result)
                    if value == port['bulk_screen_uF'][0] and nominal_nh == 850 and rise == .5:
                        waves[rail] = np.column_stack((t[::4], v[::4]*1e3)).tolist()
        snap['largest_extra_dip'] = max(snap['transient'], key=lambda r: r['extra_dip_past_loaded_DC_mV'])
        data['rails'][rail]=snap
    args.output.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8', newline='\n')
    if args.waveforms:
        args.waveforms.write_text(json.dumps(waves), encoding='utf-8')


if __name__ == '__main__':
    main()
