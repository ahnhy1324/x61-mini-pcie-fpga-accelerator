"""Assess measured PERST# release at a B1 Mini or CEM socket.

Use synchronized rail/PERST CSV samples and an observed REFCLK-valid interval
on the same timebase. Voltage/time uncertainty and sample brackets are carried
through to the verdict. An optional Pi RST_B channel reports how much of the
driver's nominal link wait the carrier uses before releasing socket PERST#.
"""
import argparse
from csv import reader
import json
from math import isfinite
from pathlib import Path

from check_b1_cem_tfail import PERST_HIGH_V, PERST_LOW_V, RAIL_LIMITS_V, read_capture, result


POWER_DELAY_NS = {'cem': 100_000_000, 'mini': 1_000_000}
CLOCK_DELAY_NS = 100_000
MAX_GAP_NS = 10_000
PI_LINK_WAIT_NS = 200_000_000
RAILS = {
    'cem': {'v12_V': RAIL_LIMITS_V['12V'], 'v33_V': RAIL_LIMITS_V['3.3V'], 'aux_V': RAIL_LIMITS_V['3.3Vaux']},
    'mini': {'v33_V': RAIL_LIMITS_V['3.3V'], 'v15_V': (1.425, 1.575)},
}


def valid(row, index, limits, error):
    voltage = row[index]
    low, high = limits
    if voltage + error < low or voltage - error > high:
        return False
    if low <= voltage - error and voltage + error <= high:
        return True
    return None


def stable_rail(samples, index, release_start, release_end, limits, error):
    """Bracket the start of the final in-range interval at the reset edge."""
    states = [valid(row, index, limits, error) for row in samples[:release_end + 1]]
    last_invalid = next((i for i in range(release_start, -1, -1) if states[i] is False), None)
    last_unconfirmed = next((i for i in range(release_end, -1, -1) if states[i] is not True), -1)
    earliest = samples[last_invalid][0] if last_invalid is not None else None
    latest = samples[last_unconfirmed + 1][0] if last_unconfirmed < release_end else None
    return earliest, latest


def high_edge(samples, index, error):
    if samples[0][index] + error > PERST_LOW_V:
        return None, 'capture must start with confirmed LOW'
    possible = next((i for i, row in enumerate(samples) if row[index] + error >= PERST_HIGH_V), None)
    confirmed = next((i for i, row in enumerate(samples) if row[index] - error >= PERST_HIGH_V), None)
    if confirmed is None:
        return None, 'no confirmed deassertion captured'
    if any(row[index] + error < PERST_HIGH_V for row in samples[possible:confirmed]):
        return None, 'possible early HIGH followed by a return below HIGH; isolate one event'
    return (possible - 1, confirmed), None


def pi_link_window(samples, host_index, host_error, socket_edge, perst_error, deskew):
    evidence = {'nominal_wait_ns': PI_LINK_WAIT_NS}

    def report(screen, **details):
        return {'screen': screen, **evidence, **details}

    host_edge, error = high_edge(samples, host_index, host_error)
    if error:
        return report('indeterminate', reason=f'Pi RST_B: {error}')
    first, last = host_edge
    host = [samples[first][0], samples[last][0]]
    evidence['host_high_interval_ns'] = host
    if any(row[host_index] - host_error < PERST_HIGH_V for row in samples[last:]):
        return report('indeterminate', reason='Pi RST_B did not remain confirmed HIGH; isolate one event')
    if socket_edge is None:
        # Include deskew before concluding socket PERST# stayed below the
        # analysis threshold for the entire nominal wait.
        observed = samples[-1][0] - host[1] - deskew
        if observed >= PI_LINK_WAIT_NS and all(row[1] + perst_error < PERST_HIGH_V for row in samples):
            return report('held_through_nominal_wait', observed_hold_lower_ns=observed)
        return report('indeterminate', reason='no unambiguous socket edge or full hold observed')

    first_socket, last_socket = socket_edge
    if any(row[1] - perst_error < PERST_HIGH_V for row in samples[last_socket:]):
        return report('indeterminate', reason='socket PERST# did not remain confirmed HIGH; isolate one event')
    hold = [samples[first_socket][0] - host[1] - deskew, samples[last_socket][0] - host[0] + deskew]
    evidence['host_to_socket_high_ns'] = hold
    evidence['remaining_nominal_wait_ns'] = [PI_LINK_WAIT_NS - hold[1], PI_LINK_WAIT_NS - hold[0]]
    if hold[1] < 0:
        return report('socket_before_host')
    if hold[0] >= PI_LINK_WAIT_NS:
        return report('at_or_after_nominal_deadline')
    if hold[1] >= PI_LINK_WAIT_NS:
        return report('straddles_nominal_deadline')
    return report('within_nominal_wait')


def assess(samples, profile, errors, perst_error, deskew, clock, observed, *, host_error=None):
    t = [s[0] for s in samples]
    evidence = {'maximum_sample_gap_ns': max(b - a for a, b in zip(t, t[1:]))}

    def report(status, reason):
        return result(status, reason, **evidence)

    if evidence['maximum_sample_gap_ns'] > MAX_GAP_NS:
        return report('indeterminate', 'sample spacing exceeds 10 us')
    edge, error = high_edge(samples, 1, perst_error)
    if host_error is not None:
        evidence['Pi_RST_B_link_wait_screen'] = pi_link_window(
            samples, 2 + len(errors), host_error, edge, perst_error, deskew)
    if error:
        return report('indeterminate', f'socket PERST#: {error}')
    before, confirmed = edge
    # Bracket the HIGH transition without interpolation. This conservatively
    # includes voltage error and a sample period on the early side.
    release = [t[before], t[confirmed]]
    evidence['PERST_high_interval_ns'] = release
    evidence['clock_stable_interval_ns'] = list(clock)
    evidence['clock_valid_observed_through_ns'] = observed
    if not t[0] <= clock[0] <= clock[1] <= observed or observed < release[1] + deskew:
        return report('indeterminate', 'clock interval and observation must cover the same release acquisition')

    def delay(start):
        earliest, latest = start
        low = release[0] - latest - deskew if latest is not None else None
        high = release[1] - earliest + deskew if earliest is not None else None
        return [low, high]

    def verdict(interval, limit):
        low, high = interval
        if high is not None and high < limit:
            return 'fail'
        if low is not None and low >= limit:
            return 'pass'
        return 'indeterminate'

    checks = {}
    for index, (name, error) in enumerate(errors.items(), start=2):
        start = stable_rail(samples, index, before, confirmed, RAILS[profile][name], error)
        interval = delay(start)
        checks[name] = {'start_interval_ns': list(start), 'setup_interval_ns': interval,
                        'required_ns': POWER_DELAY_NS[profile],
                        'status': verdict(interval, POWER_DELAY_NS[profile])}
    interval = delay(clock)
    checks['REFCLK'] = {'setup_interval_ns': interval, 'required_ns': CLOCK_DELAY_NS,
                       'status': verdict(interval, CLOCK_DELAY_NS)}
    evidence['checks'] = checks
    if any(check['status'] == 'fail' for check in checks.values()):
        return report('fail', 'at least one minimum setup time was violated')
    if any(check['status'] != 'pass' for check in checks.values()):
        return report('indeterminate', 'at least one setup time is unresolved within the capture or uncertainty')
    return report('pass', 'all supplied rails and observed REFCLK meet the reset release setup screen')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--profile', choices=POWER_DELAY_NS, required=True)
    for channel in ('v33', 'v12', 'aux', 'v15'):
        parser.add_argument(f'--{channel}-error-v', type=float)
    parser.add_argument('--host-rst-error-v', type=float,
                        help='include the synchronized host_rst_V trace from Pi RST_B')
    for flag in ('perst-error-v', 'deskew-ns', 'clk-stable-earliest-ns',
                 'clk-stable-latest-ns', 'clk-observed-through-ns'):
        parser.add_argument('--' + flag, type=float, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    required = {'v33', 'v12'} if args.profile == 'cem' else {'v33'}
    optional = 'aux' if args.profile == 'cem' else 'v15'
    rail_errors = {f'{channel}_V': getattr(args, f'{channel}_error_v')
                   for channel in ('v33', 'v12', 'aux', 'v15')
                   if getattr(args, f'{channel}_error_v') is not None}
    chosen = {name.removesuffix('_V') for name in rail_errors}
    if not required <= chosen <= required | {optional}:
        parser.error(f'{args.profile} needs {sorted(required)} and supports optional {optional}')
    host_columns = ('host_rst_V',) if args.host_rst_error_v is not None else ()
    voltage_errors = dict(rail_errors, perst_V=args.perst_error_v)
    if host_columns:
        voltage_errors['host_rst_V'] = args.host_rst_error_v
    errors = (*voltage_errors.values(), args.deskew_ns)
    clock = (args.clk_stable_earliest_ns, args.clk_stable_latest_ns)
    if any(not isfinite(v) or v < 0 for v in errors):
        parser.error('uncertainties must be finite and nonnegative')
    if not all(map(isfinite, (*clock, args.clk_observed_through_ns))):
        parser.error('clock times must be finite')
    try:
        samples = read_capture(args.capture, ('time_ns', 'perst_V', *rail_errors, *host_columns))
        # Ensure an optional measurement present in the instrument file is not missed.
        with args.capture.open(encoding='utf-8-sig') as capture:
            supplied = set(next(reader(capture))) & {'v33_V', 'v12_V', 'aux_V', 'v15_V', 'host_rst_V'}
        if supplied != set(rail_errors).union(host_columns):
            raise ValueError('Each rail or host reset column must match the selected channels and have an error value')
        data = assess(samples, args.profile, rail_errors, args.perst_error_v,
                      args.deskew_ns, clock, args.clk_observed_through_ns, host_error=args.host_rst_error_v)
        text = json.dumps({'profile': args.profile, 'capture': str(args.capture),
                           'voltage_errors_V': voltage_errors,
                           'deskew_ns': args.deskew_ns, **data}, indent=2) + '\n'
        if args.output:
            args.output.write_text(text, encoding='utf-8', newline='\n')
        else:
            print(text, end='')
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    raise SystemExit({'pass': 0, 'fail': 1, 'indeterminate': 2}[data['status']])


if __name__ == '__main__':
    main()
