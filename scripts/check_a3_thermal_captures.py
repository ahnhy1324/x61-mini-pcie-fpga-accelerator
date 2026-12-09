"""Assess A3 thermal measurements exported from a synchronized test record."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('template').add_argument('csv', type=Path)
    assess = actions.add_parser('assess')
    assess.add_argument('csv', type=Path)
    assess.add_argument('json', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'template':
            with args.csv.open('x', newline='', encoding='utf-8') as output:
                csv.writer(output).writerow(COLUMNS)
            return 0
        report = assess_file(args.csv)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (ValueError, OSError) as error:
        parser.exit(2, f'{error}\n')
    return int(any(not row['passed'] for row in report['runs']))


if __name__ == '__main__':
    raise SystemExit(main())
