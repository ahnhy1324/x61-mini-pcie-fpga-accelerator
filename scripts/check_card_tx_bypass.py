"""Screen the two TX balls on the compact board and the C161 artwork trial."""

import argparse
import json
from pathlib import Path

import numpy as np

from check_card_pdn_transient import ROOT, read_json, sha256
from check_card_serdes_compact_filter import tdk_impedance


FREQUENCIES_MHZ = (2.2, 10, 20, 40, 50, 80, 100)
C161_ESL_NH = (.4, 1., 2., 3., 4.)
CAPS = ((7.025, .012, 1.5), (7., .015, .8), (.070, .035, .8))
ARTWORK = ROOT/'docs/data/card-serdes-compact-artwork.json'


def response(transfer, c161_esl_nh, frequency_mhz):
    frequency = np.asarray(frequency_mhz)*1e6
    jw = 2j*np.pi*frequency
    parts = CAPS if c161_esl_nh is None else (*CAPS, (.070, .035, c161_esl_nh))
    cap_uF, esr, esl_nH = np.asarray(parts).T
    impedance = transfer*.001 + (tdk_impedance(frequency)+.020+jw*3e-9)[:, None, None]
    n = len(parts)
    cap_z = esr + jw[:, None]*esl_nH*1e-9 + 1/(jw[:, None]*cap_uF*1e-6)
    cap_system = impedance[:, :n, :n].copy()
    cap_system[:, range(n), range(n)] += cap_z
    mutual = impedance[:, :n, n:]
    driving = np.diagonal(impedance[:, n:, n:], axis1=1, axis2=2) - np.sum(
        mutual*np.linalg.solve(cap_system, mutual), axis=1)
    insertion = 1 - np.sum(
        mutual*np.linalg.solve(cap_system, np.ones_like(mutual)), axis=1)
    return {ball: {'driving_impedance_mOhm': (1000*np.abs(driving[:, i])).tolist(),
                   'insertion_dB': (20*np.log10(np.abs(insertion[:, i]))).tolist()}
            for i, ball in enumerate(('T7', 'T10'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ports', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--plot', type=Path)
    args = parser.parse_args()
    artwork = read_json(ARTWORK)
    data = read_json(args.ports)
    basic, bypass = data['variants']
    assert basic['candidate_pcb_sha256'] == artwork['candidate_pcb_sha256']
    assert bypass['candidate_pcb_sha256'] == artwork['local_tx_bypass']['pcb_sha256']
    capacitors = [('C27', '1'), ('C78', '1'), ('C80', '1')]
    loads = [('U1', 'T7'), ('U1', 'T10')]
    for variant, caps in ((basic, capacitors), (bypass, [*capacitors, ('C161', '1')])):
        assert [tuple(q) for q in variant['port_order']] == caps + loads
        assert variant['source'] == ['FB5', '2']
        transfer = np.asarray(variant['transfer_mOhm'])
        np.testing.assert_allclose(transfer, transfer.T, atol=.0002)
        np.linalg.cholesky(transfer)
    frequency = np.unique(np.r_[np.geomspace(2.2, 100., 500), FREQUENCIES_MHZ])
    original = response(np.asarray(basic['transfer_mOhm']), None, frequency)
    trials = {str(esl): response(np.asarray(bypass['transfer_mOhm']), esl, frequency) for esl in C161_ESL_NH}
    sample_indices = np.searchsorted(frequency, FREQUENCIES_MHZ)
    assert np.all(frequency[sample_indices] == FREQUENCIES_MHZ)

    def sampled_response(result):
        return {ball: {name: np.asarray(values)[sample_indices].tolist()
                       for name, values in row.items()} for ball, row in result.items()}

    result = {'ports_sha256':sha256(args.ports), 'frequency_MHz':FREQUENCIES_MHZ,
              'existing_capacitor_uF_ESR_ohm_ESL_nH':CAPS,
              'c161_effective_uF':.070, 'c161_esr_ohm':.035, 'c161_total_branch_esl_nH':C161_ESL_NH,
              'assumptions': [
                  'TDK typical bead ESR/RLC model and 20 mOhm plus 3 nH common source impedance.',
                  'Board positive copper from the saved layout. Other loop and package inductances are lumped estimates.',
                  'C161 ESL accounts for a sensitivity range of its capacitor and mounting/return path in series.',
                  'The rail is an AC-grounded source for driving impedance and an ideal voltage drive for insertion.',
                  'This is a lumped small-signal comparison. The higher-frequency values are not field-solver or measured results.',
              ],
              'baseline':sampled_response(original),
              'with_c161_by_esl_nH':{esl:sampled_response(row) for esl, row in trials.items()}}
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    if args.plot:
        plot_response(args.plot, frequency, original, trials)


def plot_response(path, frequency, original, trials):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FormatStrFormatter

    fig, axes = plt.subplots(1, 2, figsize=(10.7, 4.6), sharey=True)
    for axis, ball in zip(axes, ('T7', 'T10')):
        field = 'driving_impedance_mOhm'
        values = np.array([entry[ball][field] for entry in trials.values()])
        axis.fill_between(frequency, values.min(axis=0), values.max(axis=0),
                          alpha=.23, color='#088579', label='C161 · 0.4–4 nH')
        axis.plot(frequency, trials['2.0'][ball][field], color='#088579', lw=1.3, label='C161 · 2 nH')
        axis.plot(frequency, original[ball][field], color='#233e55', lw=1.8, label='Without C161')
        axis.set(title=f'FPGA ball {ball}', xscale='log', xlim=(2.2,100), xlabel='Frequency (MHz)')
        axis.set_xticks((2.2, 5, 10, 20, 40, 100))
        axis.xaxis.set_major_formatter(FormatStrFormatter('%g'))
        axis.spines[['right','top']].set_visible(False)
        axis.grid(alpha=.18)
    axes[0].set_ylabel('Driving-point impedance (mΩ)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=3, loc='lower center', frameon=False, bbox_to_anchor=(.5,.025))
    fig.suptitle('A3 TX supply impedance near the FPGA', x=.095, y=.98, ha='left', fontweight='bold')
    fig.text(.095,.89,'Lumped model from saved KiCad copper with a sweep of C161 branch inductance',
             color='#485564', fontsize=10)
    fig.subplots_adjust(left=.095, right=.975, top=.79, bottom=.25, wspace=.12)
    fig.savefig(path, dpi=150, facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    main()
