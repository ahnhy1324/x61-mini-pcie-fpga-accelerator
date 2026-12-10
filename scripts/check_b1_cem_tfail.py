"""Assess synchronized CEM socket voltage and PERST# oscilloscope CSV samples."""

import argparse
import csv
from bisect import bisect_left
import json
from math import isfinite
from pathlib import Path


RAIL_LIMITS_V = {"12V": (11.04, 12.96), "3.3V": (3.003, 3.597), "3.3Vaux": (3.003, 3.597)}
P1_RAIL = {"12V": "TP1-TP2", "3.3V": "TP3-TP4", "3.3Vaux": "TP5-TP6"}
PERST_LOW_V = .8
PERST_HIGH_V = 2.0
TFAIL_NS = 500
RESET_HOLD_NS = 100_000
COLUMNS = ("time_ns", "rail_V", "perst_V")


def read_capture(path, columns=COLUMNS):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not set(columns) <= set(reader.fieldnames or ()):
            raise ValueError("CSV requires columns " + ", ".join(columns))
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("CSV column names must be unique")
        samples = [tuple(float(row[key]) for key in columns) for row in reader]
    if len(samples) < 3 or any(not isfinite(value) for row in samples for value in row):
        raise ValueError("Capture requires at least three samples with finite values")
    if any(after[0] <= before[0] for before, after in zip(samples, samples[1:])):
        raise ValueError("Sample times must be strictly increasing")
    return samples


def falling_crossing(samples, column, threshold):
    for before, after in zip(samples, samples[1:]):
        if before[column] > threshold >= after[column]:
            fraction = (before[column] - threshold) / (before[column] - after[column])
            return (before[0], before[0] + fraction * (after[0] - before[0]), after[0])
    return None


def result(status, reason, **measurements):
    return {"status": status, "reason": reason, **measurements}


def assess(samples, rail, rail_error, perst_error, deskew):
    end = samples[-1][0]
    lower, upper = RAIL_LIMITS_V[rail]
    _, initial_rail, initial_perst = samples[0]
    if not (lower + rail_error < initial_rail <= upper - rail_error
            and initial_perst - perst_error >= PERST_HIGH_V):
        return result("indeterminate", "capture must start with a valid rail and PERST# high")
    rail_nominal = falling_crossing(samples, 1, lower)
    if rail_nominal is None:
        return result("indeterminate", "rail never crossed its valid lower bound")
    possible_rail = falling_crossing(samples, 1, lower + rail_error)
    definite_rail = falling_crossing(samples, 1, lower - rail_error)
    if definite_rail is None:
        return result("indeterminate", "rail excursion does not clear its voltage uncertainty")
    rail_earliest, rail_time, rail_latest = possible_rail[0], rail_nominal[1], definite_rail[2]
    times = [row[0] for row in samples]
    deadline = rail_latest + deskew + TFAIL_NS
    # Include the first sample beyond the deadline when checking a sustained fault.
    last = bisect_left(times, deadline)
    rail_after = samples[bisect_left(times, rail_latest):last + 1]
    if not all(row[1] <= lower - rail_error for row in rail_after):
        return result("indeterminate", "rail recovered within the timing window",
                      rail_crossing_ns=round(rail_time, 3))
    nominal_low = falling_crossing(samples, 2, PERST_LOW_V)
    possible_low = falling_crossing(samples, 2, PERST_LOW_V + perst_error)
    definite_low = falling_crossing(samples, 2, PERST_LOW_V - perst_error)
    if possible_low is None or definite_low is None:
        if end >= deadline and (possible_low is None or possible_low[0] > deadline):
            return result("fail", "sustained undervoltage without PERST# low by the deadline",
                          rail_crossing_ns=round(rail_time, 3))
        return result("indeterminate", "PERST# low or sustained fault was not captured")
    minimum = possible_low[0] - rail_latest - deskew
    maximum = definite_low[2] - rail_earliest + deskew
    nominal = nominal_low[1] - rail_time
    evidence = {"rail_crossing_ns": round(rail_time, 3), "perst_crossing_ns": round(nominal_low[1], 3),
                "nominal_delay_ns": round(nominal, 3), "delay_interval_ns": [round(minimum, 3), round(maximum, 3)]}
    if maximum < 0:
        return result("indeterminate", "PERST# asserted before the observed surprise power loss", **evidence)
    if minimum > TFAIL_NS:
        return result("fail", "delay exceeds 500 ns during sustained undervoltage", **evidence)
    if minimum < 0 or maximum > TFAIL_NS:
        return result("indeterminate", "delay uncertainty overlaps the event or the 500 ns limit", **evidence)
    # Confirm the reset remains low before reporting a complete pass. Voltage
    # uncertainty is applied to every acquired sample in this interval.
    if any(row[2] > PERST_LOW_V + perst_error
           for row in samples[bisect_left(times, possible_low[2]):bisect_left(times, definite_low[2])]):
        return result("indeterminate", "multiple PERST# transitions before definite assertion", **evidence)
    low_start = definite_low[2]
    hold_end = low_start + RESET_HOLD_NS
    index = bisect_left(times, low_start)
    for position in range(index, len(samples)):
        timestamp, _, perst = samples[position]
        if perst + perst_error > PERST_LOW_V:
            return result("indeterminate", "PERST# did not stay provably low for the hold interval",
                          **evidence)
        if timestamp >= hold_end:
            return result("pass", "asserted within 500 ns and held low for at least 100 us", **evidence)
    return result("indeterminate", "capture ends before the 100 us reset hold is verified", **evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--rail", choices=RAIL_LIMITS_V, required=True)
    parser.add_argument("--rail-error-v", type=float, required=True)
    parser.add_argument("--perst-error-v", type=float, required=True)
    parser.add_argument("--deskew-ns", type=float, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if any(not isfinite(value) or value < 0 for value in (args.rail_error_v, args.perst_error_v, args.deskew_ns)):
        parser.error("uncertainties must be finite and nonnegative")
    try:
        samples = read_capture(args.capture)
        findings = assess(samples, args.rail, args.rail_error_v, args.perst_error_v, args.deskew_ns)
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    lower, upper = RAIL_LIMITS_V[args.rail]
    data = {"capture": str(args.capture), "rail": args.rail, "rail_lower_V": lower, "rail_upper_V": upper,
            "power_probe": P1_RAIL[args.rail], "perst_probe": "P1.TP7 / JC1.A11",
            "perst_low_V": PERST_LOW_V, "sample_count": len(samples),
            "rail_error_V": args.rail_error_v, "perst_error_V": args.perst_error_v,
            "deskew_ns": args.deskew_ns, **findings}
    report = json.dumps(data, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8", newline="\n")
    else:
        print(report, end="")
    raise SystemExit({"pass": 0, "fail": 1, "indeterminate": 2}[data["status"]])


if __name__ == "__main__":
    main()
