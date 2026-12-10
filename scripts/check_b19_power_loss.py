"""Assess a single B1.9 CEM socket power-loss event from synchronized CSV samples."""

import argparse
from bisect import bisect_left
import json
from math import isfinite
from pathlib import Path

from b1_source_power_good_timing import MINIMUM_WARNING_LEAD_US, SOURCE_HI_V, SOURCE_LO_V
from check_b1_cem_tfail import (
    P1_RAIL, PERST_HIGH_V, PERST_LOW_V, RAIL_LIMITS_V, RESET_HOLD_NS, TFAIL_NS,
    falling_crossing, read_capture, result,
)


RAIL_COLUMNS = {"12V": "v12_V", "3.3V": "v33_V", "3.3Vaux": "aux_V"}
FIXTURE_RAILS = {"P1": P1_RAIL, "P2": {**P1_RAIL, "12V": "TP13-TP14"}}
MAX_SAMPLE_GAP_NS = 20
PERST = 1
JG1 = 2


def intervals(samples, column, earliest_level, latest_level):
    possible = falling_crossing(samples, column, earliest_level)
    definite = falling_crossing(samples, column, latest_level)
    return (possible[0] if possible else None, definite[2] if definite else None)


def delta(later, earlier, deskew):
    return [later[0] - earlier[1] - deskew, later[1] - earlier[0] + deskew]


def assess(samples, mode, rail_errors, perst_error, jg1_error, deskew):
    times = [row[0] for row in samples]
    evidence = {}

    def report(status, reason):
        return result(status, reason, **evidence)

    evidence["max_sample_gap_ns"] = max(after - before for before, after in zip(times, times[1:]))
    if evidence["max_sample_gap_ns"] > MAX_SAMPLE_GAP_NS:
        return report("indeterminate", "sample spacing exceeds 20 ns")
    if samples[0][PERST] - perst_error < PERST_HIGH_V or samples[0][JG1] <= SOURCE_HI_V + jg1_error:
        return report("indeterminate", "capture must start with confirmed PERST# and JG1 HIGH")
    rails = []
    for column, (name, error) in enumerate(rail_errors.items(), start=3):
        lower, upper = RAIL_LIMITS_V[name]
        if not lower + error < samples[0][column] <= upper - error:
            return report("indeterminate", f"capture must start with {name} in range")
        if any(row[column] + error > upper for row in samples):
            return report("indeterminate", f"{name} upper limit cannot be excluded in this power-down test")
        earliest, latest = intervals(samples, column, lower + error, lower - error)
        rails.append((name, column, lower - error, earliest, latest))

    evidence["rail_invalid_intervals_ns"] = {name: [earliest, latest] for name, _, _, earliest, latest in rails}
    confirmed = [rail for rail in rails if rail[4] is not None]
    if not confirmed:
        return report("indeterminate", "no installed rail confirmed below its limit")
    first = min(confirmed, key=lambda rail: rail[4])
    rail_event = (min(rail[3] for rail in rails if rail[3] is not None), first[4])
    evidence["first_possible_rail_invalid_ns"], evidence["first_confirmed_rail_invalid_ns"] = rail_event
    evidence["first_confirmed_rail"] = first[0]
    rail_deadline = rail_event[1] + TFAIL_NS + deskew
    deadline_index = bisect_left(times, rail_deadline)
    if deadline_index == len(times):
        return report("indeterminate", "capture ends before the sustained fault can be checked")
    if any(row[first[1]] > first[2]
           for row in samples[bisect_left(times, rail_event[1]):deadline_index + 1]):
        return report("indeterminate", "first confirmed rail recovered within the timing window")

    perst = intervals(samples, PERST, PERST_LOW_V + perst_error, PERST_LOW_V - perst_error)
    evidence["perst_low_interval_ns"] = perst
    hold_index = bisect_left(times, perst[1] + RESET_HOLD_NS) if perst[1] is not None else deadline_index
    stop = min(max(hold_index, deadline_index), len(times) - 1)

    if mode == "source":
        jg1 = intervals(samples, JG1, SOURCE_HI_V + jg1_error, SOURCE_LO_V - jg1_error)
        evidence["jg1_deassertion_interval_ns"] = jg1
        if jg1[1] is None:
            return report("indeterminate", "source mode requires a confirmed JG1 LOW")
        if any(row[JG1] + jg1_error > SOURCE_LO_V for row in samples[bisect_left(times, jg1[1]):stop + 1]):
            return report("indeterminate", "JG1 did not stay provably LOW through the observation")
        warning = delta(rail_event, jg1, deskew)
        evidence["warning_lead_interval_ns"] = warning
        if perst[1] is not None:
            response = delta(perst, jg1, deskew)
            evidence["jg1_to_perst_interval_ns"] = response
            if response[0] < 0:
                return report("indeterminate", "capture does not establish that JG1 fell before PERST#")
        warning_minimum = MINIMUM_WARNING_LEAD_US * 1000
        if warning[1] < warning_minimum:
            return report("fail", "source warning lead is below the B1.9 50 us operating limit")
        if warning[0] < warning_minimum:
            return report("indeterminate", "warning lead uncertainty straddles 50 us")
        limit = 0
    else:
        if any(row[JG1] - jg1_error < SOURCE_HI_V for row in samples[:stop + 1]):
            return report("indeterminate", "local mode requires JG1 HIGH through the observation")
        limit = TFAIL_NS

    if perst[1] is None:
        if perst[0] is None or perst[0] - rail_event[1] - deskew > limit:
            return report("fail", "PERST# did not reach LOW by the applicable deadline")
        return report("indeterminate", "PERST# LOW is within voltage uncertainty")
    delay = delta(perst, rail_event, deskew)
    evidence["rail_invalid_to_perst_interval_ns"] = delay
    if delay[0] > limit:
        return report("fail", "PERST# went LOW after the applicable deadline")
    if delay[1] > limit or (mode == "local" and delay[0] < 0):
        return report("indeterminate", "PERST# transition timing overlaps the acceptance boundary")
    first_possible = bisect_left(times, perst[0])
    first_confirmed = bisect_left(times, perst[1])
    if any(before[PERST] <= PERST_LOW_V + perst_error < after[PERST]
           for before, after in zip(samples[first_possible:first_confirmed], samples[first_possible + 1:first_confirmed + 1])):
        return report("indeterminate", "multiple PERST# transitions before confirmed LOW")
    if hold_index == len(times):
        return report("indeterminate", "capture ends before the 100 us reset hold can be checked")
    hold = samples[first_confirmed:stop + 1]
    if any(row[PERST] + perst_error > PERST_LOW_V for row in hold):
        return report("indeterminate", "PERST# did not stay provably LOW through the hold and fault window")
    evidence["verified_reset_hold_ns"] = hold[-1][0] - hold[0][0]
    return report("pass", "power-down timing and 100 us reset hold met")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--mode", choices=("source", "local"), required=True)
    parser.add_argument("--fixture", choices=FIXTURE_RAILS, default="P1",
                        help="Select the probe card used for the capture (default P1)")
    for flag in ("rail-12v-error-v", "rail-33v-error-v", "perst-error-v", "jg1-error-v", "deskew-ns"):
        parser.add_argument("--" + flag, type=float, required=True)
    parser.add_argument("--aux-error-v", type=float, help="Include the installed 3.3 Vaux rail")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rail_errors = {"12V": args.rail_12v_error_v, "3.3V": args.rail_33v_error_v}
    if args.aux_error_v is not None:
        rail_errors["3.3Vaux"] = args.aux_error_v
    if any(not isfinite(value) or value < 0 for value in
           (*rail_errors.values(), args.perst_error_v, args.jg1_error_v, args.deskew_ns)):
        parser.error("uncertainties must be finite and nonnegative")
    try:
        columns = ("time_ns", "perst_V", "jg1_V", *(RAIL_COLUMNS[name] for name in rail_errors))
        samples = read_capture(args.capture, columns)
        findings = assess(samples, args.mode, rail_errors, args.perst_error_v, args.jg1_error_v, args.deskew_ns)
        data = {
            "capture": str(args.capture), "mode": args.mode, "sample_count": len(samples),
            "fixture": args.fixture,
            "rail_probes": {name: FIXTURE_RAILS[args.fixture][name] for name in rail_errors},
            "perst_probe": f"{args.fixture}.TP7 / JC1.A11", "warning_probe": "JG1.1-JG1.2",
            "rail_error_V": rail_errors, "perst_error_V": args.perst_error_v,
            "jg1_error_V": args.jg1_error_v, "deskew_ns": args.deskew_ns, **findings,
        }
        output = json.dumps(data, indent=2) + "\n"
        if args.output:
            args.output.write_text(output, encoding="utf-8", newline="\n")
        else:
            print(output, end="")
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    raise SystemExit({"pass": 0, "fail": 1, "indeterminate": 2}[findings["status"]])


if __name__ == "__main__":
    main()
