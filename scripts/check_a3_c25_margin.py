"""Quantify existing-land C25 and bead assembly options on the A3 PCB."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path

from check_a3_pdn_options import BULK_UF
from check_a3_pdn_staggered_load import (
    BASE_COMPARISON, BEAD_CORNERS, EDGES_US, MEASUREMENTS, SOURCES_MOHM,
    margins, read_json, scan, summarize, validate_source, witness,
)


ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT/'docs/data/a3-tx-shared-copper.json'
C25_SCREEN = ROOT/'docs/data/a3-c25-capacitance-screen.json'
PUBLISHED = ROOT/'docs/data/a3-pdn-staggered.json'


def minimum(rows, field):
    return min((values[field], int(source), channel)
               for source, channels in rows.items() for channel, values in channels.items()
               if values[field] is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    base = read_json(BASE_COMPARISON)
    validate_source(MESH, base)
    target = margins(base)
    fitted = read_json(C25_SCREEN)['cases']['GRM188R60J476ME15']['1.155']
    cold = fitted['-55_to_85C']['screened_uF_x0p8_x0p95']
    initial = fitted['-20_to_85C']['screened_uF_x0p8_x0p95']
    scenarios = (
        ('base_120R', cold), ('base_120R', initial),
        ('base_RX_TX_60R', cold), ('base_RX_TX_60R', initial),
        ('base_all_60R', cold), ('base_all_60R', initial),
    )
    report = read_json(PUBLISHED)
    assert report['transient_edge_us'] == list(EDGES_US)
    rows = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for assembly, capacitance in scenarios:
            tasks = ((MESH, assembly, source, l, r, capacitance)
                     for source, l, r in product(SOURCES_MOHM, BEAD_CORNERS, BEAD_CORNERS))
            intervals = summarize(list(pool.map(scan, tasks, chunksize=4)), target)
            entry = dict(assembly=assembly, c25_effective_uF=capacitance, margins={})
            for criterion, extreme in (
                    ('monitor_margin_mV', 'minimum'), ('operating_upper_margin_mV', 'maximum'),
                    ('operating_lower_margin_mV', 'minimum')):
                margin, source, channel = minimum(intervals, criterion)
                row = intervals[str(source)][channel][extreme]
                check = witness(MESH, assembly, source, row, channel, c25_uF=capacitance)
                entry['margins'][criterion] = dict(margin_mV=margin, source_mOhm=source, channel=channel,
                                                   corner=row, witness=check)
            entry['summary_by_source_mOhm'] = {
                source: {channel: {key: value for key, value in values.items() if key.endswith('_mV')}
                         for channel, values in intervals[source].items()}
                for source in intervals}
            rows.append(entry)
            print(assembly, capacitance, {key: item['margin_mV']
                                           for key, item in entry['margins'].items()}, flush=True)
    prior = {assembly: {criterion: minimum(report['results'][assembly], criterion)
                        for criterion in rows[0]['margins']}
             for assembly in dict(scenarios)}
    trim_windows = {}
    for assembly, old in prior.items():
        matching = [row['margins'] for row in rows if row['assembly'] == assembly]
        for name, group in (('curve_based', matching), ('including_12_uF', [
                *matching, {key: {'margin_mV': item[0]} for key, item in old.items()}])):
            lower_shift = -min(row[key]['margin_mV'] for row in group
                               for key in ('monitor_margin_mV', 'operating_lower_margin_mV'))
            upper_shift = min(row['operating_upper_margin_mV']['margin_mV'] for row in group)
            trim_windows.setdefault(assembly, {})[name] = {
                'lower_shift_mV': round(lower_shift, 6),
                'upper_shift_mV': round(upper_shift, 6),
                'nonempty': lower_shift <= upper_shift,
            }
    result = {
        'prior_conservative_C25_uF': BULK_UF[0],
        'replacement_used': False,
        'manufacturer_capacitance_curve': str(C25_SCREEN.relative_to(ROOT).as_posix()),
        'curve_bias_V': 1.155,
        'curve_signal_rms_mV': 10,
        'temperature_ranges_C': {'-55_to_85': cold, '-20_to_85': initial},
        'other_capacitors_and_regulator': 'Same as saved A3 staggered-load model. 19.19 uF at U3 output.',
        'measurements': MEASUREMENTS,
        'source_resistances_mOhm': SOURCES_MOHM,
        'load_constraints_mA': report['constraints_mA'],
        'bead_corners_per_source_and_case': len(BEAD_CORNERS)**2,
        'ramp_edge_us': EDGES_US,
        'ramp_start_delays_us': report['ramp_start_delays_us'],
        'published_comparison': {'values': prior, 'tuple': ['margin_mV', 'source_mOhm', 'channel']},
        'ideal_dc_shift_windows_relative_to_existing_U3': trim_windows,
        'curve_based_comparison': rows,
        'scope': 'Typical C25 curves with engineering derating. Passive model with bounded source resistance; '
                 'hardware loop impedance, capacitive tolerance and aging remain first-article measurements.',
    }
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
