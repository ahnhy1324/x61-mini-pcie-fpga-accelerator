"""Assess A3 thermal measurements exported from a synchronized test record."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from math import isfinite
from pathlib import Path
from xml.etree import ElementTree


PROFILES = {
    'tmp303c_60': (Decimal('58'), Decimal('62')),
    'lm26lv_65_study': (Decimal('62'), Decimal('68')),
}
TARGET = Decimal('75')
COLUMNS = (
    'run', 'capture', 'condition', 'profile', 'steady_u42_upper_c',
    'junction_to_u42_at_crossing_upper_c', 'junction_extra_rise_upper_c',
    'dynamic_error_c',
)
WAVEFORM_COLUMNS = ('time_us', 'u42_vs_v', 'thermal_fault_v', 'u4_en_v', 'io_1v8_v')
SENSOR_SUPPLY_RANGE_V = (1.40, 3.60)
U44_SENSE_RISING_V = (.495, .505)
U4_EN_LOW_V = .40
U4_EN_HIGH_V = 1.00
FIRST_CONVERSION_MAX_US = 35_000


def audit_first_article(netlist, quote_parts):
    tree = ElementTree.parse(netlist)
    nets = {row.attrib['name']: {f"{p.attrib['ref']}.{p.attrib['pin']}" for p in row.findall('node')}
            for row in tree.findall('./nets/net')}
    parts = {row.attrib['ref']: row.findtext('value') for row in tree.findall('./components/comp')}
    for name, pins in {
        'VIN_PROTECTED': {'C151.1', 'U42.1', 'U42.5', 'U42.6', 'U44.6', 'R167.1'},
        'GND': {'C151.2', 'U42.2', 'U42.4', 'U44.1', 'U44.2', 'U4.4', 'C8.2', 'C74.2', 'C169.2'},
        'THERMAL_FAULT_H': {'U42.3', 'R167.2', 'U44.3'},
        'INPUT_OK': {'U20.16', 'U44.4', 'U4.1', 'TP35.1', 'R116.2', 'U22.1'},
        'IO_1V8': {'TP9.1', 'C74.1'},
    }.items():
        if not pins <= nets.get(name, set()):
            raise ValueError(f'{name}: A3 first-article probe nodes do not match')
    expected = {
        'U42': ('TMP303CDRLR', 'TMP303CDRLR'),
        'U44': ('TPS3898ADRYR', 'TPS3898ADRYR'),
        'U4': ('TPS62825ADMQ', 'TPS62825ADMQR'),
    }
    for ref, (value, mpn) in expected.items():
        row = quote_parts.get(ref, {})
        if parts.get(ref) != value or row.get('Quote MPN') != mpn or row.get('DNP') != '':
            raise ValueError(f'{ref}: A3 first-article netlist or fitted quote part differs')
    return {
        'probe_nodes': {
            'u42_vs_v': ['C151.1', 'C151.2'],
            'thermal_fault_v': ['R167.2', 'C169.2'],
            'u4_en_v': ['U4.1', 'C8.2'],
            'io_1v8_v': ['C74.1', 'C74.2'],
        },
        'checked_devices': {ref: mpn for ref, (_, mpn) in expected.items()},
        'sensor_supply_range_v': SENSOR_SUPPLY_RANGE_V,
        'u44_sense_rising_v': U44_SENSE_RISING_V,
        'u4_en_low_v': U4_EN_LOW_V,
        'u4_en_high_v': U4_EN_HIGH_V,
        'sensor_first_conversion_max_us': FIRST_CONVERSION_MAX_US,
    }


def required_decimal(row, column, *, nonnegative=False):
    try:
        value = Decimal(row[column] or '')
    except InvalidOperation as error:
        raise ValueError(f'{column}: enter a finite value in °C') from error
    if not value.is_finite() or (nonnegative and value < 0):
        raise ValueError(f'{column}: enter a finite value' + (' ≥ 0' if nonnegative else ''))
    return value


def assess_row(row):
    if not all(row[name] and row[name].strip() for name in COLUMNS[:4]):
        raise ValueError('run, capture, condition and profile are required')
    if row['profile'] not in PROFILES:
        raise ValueError('unknown profile')
    early, late = PROFILES[row['profile']]
    steady = required_decimal(row, 'steady_u42_upper_c')
    gradient = required_decimal(row, 'junction_to_u42_at_crossing_upper_c')
    rise = required_decimal(row, 'junction_extra_rise_upper_c', nonnegative=True)
    uncertainty = required_decimal(row, 'dynamic_error_c', nonnegative=True)

    # Conservatively give no credit for a sensor hotter than the FPGA.
    junction_bound = late + max(Decimal(0), gradient) + rise + uncertainty
    steady_headroom = early - steady
    protection_headroom = TARGET - junction_bound
    return {
        'passed': steady_headroom > 0 and protection_headroom >= 0,
        'steady_headroom_c': str(steady_headroom),
        'junction_bound_c': str(junction_bound),
        'junction_headroom_c': str(protection_headroom),
    }


def assess_file(path):
    with path.open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or set(reader.fieldnames) != set(COLUMNS) or len(reader.fieldnames) != len(COLUMNS):
            raise ValueError('CSV headers must match the template')
        rows = []
        for row in reader:
            try:
                result = assess_row(row)
            except ValueError as error:
                raise ValueError(f'line {reader.line_num}: {error}') from error
            rows.append({**{name: row[name] for name in COLUMNS[:4]}, **result})
    if not rows:
        raise ValueError('no measurement rows')
    return {'scope': 'numeric checks for supplied cases only', 'runs': rows}


def read_waveform(path):
    with path.open(newline='', encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)) or not set(WAVEFORM_COLUMNS) <= set(headers):
            raise ValueError('waveform CSV requires ' + ', '.join(WAVEFORM_COLUMNS))
        samples = []
        for row in reader:
            try:
                sample = tuple(float(row[name]) for name in WAVEFORM_COLUMNS)
            except (ValueError, TypeError) as error:
                raise ValueError(f'line {reader.line_num}: waveform values must be numbers') from error
            if not all(isfinite(value) for value in sample):
                raise ValueError(f'line {reader.line_num}: waveform values must be finite')
            if samples and sample[0] <= samples[-1][0]:
                raise ValueError(f'line {reader.line_num}: sample times must strictly increase')
            samples.append(sample)
    if len(samples) < 3:
        raise ValueError('waveform requires at least three samples')
    return samples


def upper_limit(peak, error, limit):
    if peak - error > limit:
        return 'fail'
    return 'pass' if peak + error <= limit else 'indeterminate'


def assess_waveform(samples, mode, errors, *, max_gap_us, io_idle_limit_v=None):
    _, sensor, fault, en, io = zip(*samples)
    final_us = samples[-1][0]
    maximum_gap = max(samples[i][0] - samples[i-1][0] for i in range(1, len(samples)))
    sensor_peak = max(sensor)
    sensor_low, sensor_high = SENSOR_SUPPLY_RANGE_V
    checks = {
        'sensor_supply_upper': upper_limit(sensor_peak, errors['sensor'], sensor_high),
        'sensor_valid_supply_observed': (
            'pass' if sensor_peak - errors['sensor'] >= sensor_low else 'indeterminate'),
    }
    evidence = {
        'max_sample_gap_us': maximum_gap,
        'max_channel_peaks_v': dict(zip(WAVEFORM_COLUMNS[1:], map(max, (sensor, fault, en, io)))),
        'sensor_peak_interval_v': [sensor_peak - errors['sensor'], sensor_peak + errors['sensor']],
    }
    if mode == 'hot_inhibit':
        # Require a continuous qualified supply after the last rising edge.
        # Brownout and ringing restart this observation interval.
        last_unqualified = max((i for i, value in enumerate(sensor)
                                if value - errors['sensor'] < sensor_low), default=-1)
        if last_unqualified + 1 < len(samples):
            qualified_us = samples[last_unqualified + 1][0]
            hold_us = final_us - qualified_us
        else:
            qualified_us, hold_us = None, 0.0
        evidence['qualified_sensor_hold_us'] = hold_us
        evidence['sensor_qualified_from_us'] = qualified_us
        checks['first_conversion_window_covered'] = 'pass' if hold_us >= FIRST_CONVERSION_MAX_US else 'indeterminate'
        checks['pretrigger_sensor_below_operating_range'] = (
            'pass' if sensor[0] + errors['sensor'] < sensor_low else 'indeterminate')
        # The sensor voltage is a local net measurement. R167.2 is diagnostic
        # and is evaluated only after the first conversion could finish.
        fault_min = min((row[2] for row in samples if qualified_us is not None and
                         row[0] >= qualified_us + FIRST_CONVERSION_MAX_US), default=None)
        evidence['post_conversion_fault_min_v'] = fault_min
        fault_status = 'indeterminate'
        if fault_min is not None:
            sense_min, sense_max = U44_SENSE_RISING_V
            if fault_min - errors['fault'] >= sense_max:
                fault_status = 'pass'
            elif fault_min + errors['fault'] < sense_min:
                fault_status = 'fail'
        checks['thermal_fault_above_rising_threshold'] = fault_status
        en_peak = max(en)
        if en_peak - errors['en'] >= U4_EN_HIGH_V:
            checks['u4_en_inhibited'] = 'fail'
        else:
            checks['u4_en_inhibited'] = 'pass' if en_peak + errors['en'] <= U4_EN_LOW_V else 'indeterminate'
        checks['io_rail_inhibited'] = upper_limit(max(io), errors['io'], io_idle_limit_v)
        evidence['first_max_en_time_us'] = samples[en.index(en_peak)][0]
        evidence['io_idle_ceiling_v'] = io_idle_limit_v

    checks['time_resolution'] = 'pass' if maximum_gap <= max_gap_us else 'indeterminate'
    states = set(checks.values())
    status = 'fail' if 'fail' in states else 'indeterminate' if 'indeterminate' in states else 'pass'
    return {'mode': mode, 'status': status, 'checks': checks, **evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('template').add_argument('csv', type=Path)
    assess = actions.add_parser('assess')
    assess.add_argument('csv', type=Path)
    assess.add_argument('json', type=Path)
    waveform = actions.add_parser('waveform')
    waveform.add_argument('csv', type=Path)
    waveform.add_argument('json', type=Path)
    waveform.add_argument('--mode', choices=('hot_inhibit', 'sensor_ceiling'), required=True)
    waveform.add_argument('--max-gap-us', type=float, required=True)
    for name in ('sensor', 'fault', 'en', 'io'):
        waveform.add_argument(f'--{name}-error-v', type=float, required=True)
    waveform.add_argument('--io-idle-limit-v', type=float)
    args = parser.parse_args()
    try:
        if args.action == 'template':
            with args.csv.open('x', newline='', encoding='utf-8') as output:
                csv.writer(output).writerow(COLUMNS)
            return 0
        if args.action == 'waveform':
            errors = {name: getattr(args, name + '_error_v') for name in ('sensor', 'fault', 'en', 'io')}
            if not all(isfinite(v) and v >= 0 for v in errors.values()):
                raise ValueError('channel uncertainty must be finite and nonnegative')
            if not isfinite(args.max_gap_us) or args.max_gap_us <= 0:
                raise ValueError('sample interval limit must be positive and finite')
            if args.mode == 'hot_inhibit' and (args.io_idle_limit_v is None or
                    not isfinite(args.io_idle_limit_v) or args.io_idle_limit_v <= errors['io']):
                raise ValueError('hot_inhibit requires a measured off-state IO ceiling above channel uncertainty')
            report = assess_waveform(read_waveform(args.csv), args.mode, errors,
                                     max_gap_us=args.max_gap_us, io_idle_limit_v=args.io_idle_limit_v)
            report.update(capture=str(args.csv), channel_uncertainty_v=errors,
                          configured_sample_interval_limit_us=args.max_gap_us)
            args.json.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            return {'pass': 0, 'fail': 1, 'indeterminate': 2}[report['status']]
        report = assess_file(args.csv)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (ValueError, OSError) as error:
        parser.exit(2, f'{error}\n')
    return int(any(not row['passed'] for row in report['runs']))


if __name__ == '__main__':
    raise SystemExit(main())
