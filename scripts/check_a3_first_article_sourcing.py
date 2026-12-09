
"""Screen the A3 60-ohm sourcing option against saved load and return models."""

import json
from pathlib import Path

from check_a3_precision_resistors import ORIGINAL_PAIR, ORIGINAL_R9, STOCK_R9, regulator, thresholds
from check_card_direct_monitor import threshold_from_resistances


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/data'
OUTPUT = DATA / 'a3-first-article-sourcing.json'
ASSEMBLY = 'base_all_60R'
CHANNELS = {'SERDES_1V1': 'SERDES_1V1', 'T10': 'TX_1V1'}
MEASUREMENTS = ('CORE_1V1', *CHANNELS, 'RX_1V1', 'T7')
# Small allocations for changing divider current and ratio while reusing the saved PDN.
LOAD_ALLOWANCE_MV = .02
RETURN_ALLOWANCE_MV = .05
REPLACEMENTS = {
    'U1': ('LFE5UM-25F-8BG381C', 'LFE5UM-25F-7BG381I', 'LFE5UM-25F-7BG381I', 'Lattice',
           'https://www.latticesemi.com/api/document/download?id=50461'),
    'R9': (ORIGINAL_R9[0], STOCK_R9[0], '8.66k 0.10% 10ppm', 'Panasonic',
           'https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/AOA0000C307.pdf'),
}
VISHAY_DATA = 'https://www.vishay.com/docs/28758/tnpw_e3.pdf'
for ref in ('R104', 'R110'):
    REPLACEMENTS[ref] = (ORIGINAL_PAIR[0], 'TNPW04022K70BYEP', '2.70k 0.10% 10ppm',
                         'Vishay Dale', VISHAY_DATA)
for ref in ('R105', 'R111'):
    REPLACEMENTS[ref] = (ORIGINAL_PAIR[1], 'TNPW04022K40BYEP', '2.40k 0.10% 10ppm',
                         'Vishay Dale', VISHAY_DATA)


def read(name):
    return json.loads((DATA / name).read_bytes())


def divider(upper, lower, tcr_ppm, solder_pct, solder_ohm, drift_pct=0., drift_ohm=0.):
    error = (.10 + solder_pct + drift_pct) / 100 + 65 * tcr_ppm / 1e6
    absolute = solder_ohm + drift_ohm
    return tuple(threshold_from_resistances(
        upper * (1 + sign * error) + sign * absolute,
        lower * (1 - sign * error) - sign * absolute, sign,
    ) for sign in (-1, 1))


def evaluate(divider_limits, r9, baseline, static, loads, extra_mv, additional_return_mv):
    ref_low, ref_high = thresholds(ORIGINAL_PAIR)
    low, high = divider_limits
    delta_low = (low - ref_low) * 1000
    delta_high = (high - ref_high) * 1000
    r9_corners = regulator(r9)
    supply_low = (r9_corners['minimum_dc'] - baseline['minimum_dc']) * 1000
    supply_high = (r9_corners['maximum_dc'] - baseline['maximum_dc']) * 1000
    return {
        'u3_corners_V': r9_corners,
        'u43_threshold_V': {'minimum': low, 'maximum': high},
        'slow_fault_margin_mV': {
            rail: static[rail]['slow_detection_margin_mV'] + delta_low - additional_return_mv
            for rail in CHANNELS.values()},
        'prior_120ohm_conditional_recovery_mV': {
            rail: static[rail]['conditional_recovery_margin_mV'] + supply_low - delta_high
                  - additional_return_mv - extra_mv
            for rail in CHANNELS.values()},
        'staggered_loads': [
            {'C25_effective_uF': cap, 'source_mOhm': int(source), 'margins_mV': {
                channel: {
                    'operating_lower': row['operating_lower_margin_mV'] + supply_low - extra_mv,
                    'operating_upper': row['operating_upper_margin_mV'] - supply_high - extra_mv,
                    'monitor': (None if row['monitor_margin_mV'] is None else
                                row['monitor_margin_mV'] + supply_low - extra_mv
                                - (delta_high + additional_return_mv if channel in CHANNELS else 0.)),
                }
                for channel, row in channels.items()
            }}
            for cap, groups in loads for source, channels in groups.items()
        ],
    }


def analyze():
    staggered = read('a3-pdn-staggered.json')
    c25 = read('a3-c25-load-margins.json')
    base = read('a3-current-pdn-comparison.json')
    static = read('a3-routed-review.json')['dc_monitor_margin']['rails']
    baseline = regulator(ORIGINAL_R9)
    assert baseline == base['regulator_corners_V']
    assert all(base['monitor_threshold_max_V'][i] == thresholds(ORIGINAL_PAIR)[1] for i in (1, 3))
    assert c25['source_resistances_mOhm'] == [5, 35, 45]
    loads = [(c25['prior_conservative_C25_uF'], staggered['results'][ASSEMBLY])]
    loads.extend((row['c25_effective_uF'], row['summary_by_source_mOhm'])
                 for row in c25['curve_based_comparison'] if row['assembly'] == ASSEMBLY)
    assert len(loads) == 3
    assert all(set(groups) == {'5', '35', '45'} and
               all(set(rows) == set(MEASUREMENTS) for rows in groups.values()) for _, groups in loads)
    r9_twice = (*STOCK_R9[:3], 2 * STOCK_R9[3])
    r9_endurance = (*r9_twice[:3], r9_twice[3] + .10)
    # Sum the solder-bath allowance per pass for two passes. The endurance rows
    # use tests at 70 C for the dividers and at 85 C for the R9 shift sensitivity.
    cases = (
        ('original_parts', thresholds(ORIGINAL_PAIR), ORIGINAL_R9, False),
        ('yageo_same_ratio_as_built', divider(2400, 2150, 25, .50, .05), r9_twice, True),
        ('vishay_same_ratio_as_built', divider(2400, 2150, 25, .04, .02), r9_twice, True),
        ('quote_as_built', divider(2700, 2400, 10, .04, .02), r9_twice, True),
        ('quote_1000h_resistor_sensitivity',
         divider(2700, 2400, 10, .04, .02, .05, .01), r9_endurance, True),
        ('quote_8000h_divider_sensitivity',
         divider(2700, 2400, 10, .04, .02, .10, .02), r9_endurance, True),
    )
    result = {
        'scope': 'Passive load envelope, engineering quote only. Fixed saved return and copper models. '
                 'The prior conditional recovery row uses the historical 120-ohm pickup, not the '
                 '60-ohm load envelope. Measure fault recovery, release timing and actual capacitor '
                 'and U3 loop response. Endurance rows vary changed resistors only.',
        'temperature_excursion_K': 65,
        'allowances_mV': {'divider_load': LOAD_ALLOWANCE_MV, 'divider_return': RETURN_ALLOWANCE_MV},
        'copper_criterion_V': [1.045, 1.155],
        'replacements': {ref: {'baseline_MPN': data[0], 'quote_MPN': data[1], 'value': data[2],
                               'manufacturer': data[3], 'datasheet': data[4]}
                         for ref, data in REPLACEMENTS.items()},
        'variants': {},
    }
    for name, limits, r9, alternate in cases:
        case = evaluate(limits, r9, baseline, static, loads,
                        LOAD_ALLOWANCE_MV if alternate else 0., RETURN_ALLOWANCE_MV if alternate else 0.)
        margins = [(value, row['source_mOhm'], row['C25_effective_uF'], channel, criterion)
                   for row in case['staggered_loads'] for channel, values in row['margins_mV'].items()
                   for criterion, value in values.items() if value is not None]
        case['limiting_load_margin'] = dict(zip(
            ('mV', 'source_mOhm', 'C25_effective_uF', 'channel', 'criterion'), min(margins)))
        result['variants'][name] = case
    return result


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(analyze(), indent=2) + '\n', encoding='utf-8', newline='\n')
