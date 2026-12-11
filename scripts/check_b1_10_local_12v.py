"""Assess a B1.10 local 12 V fault and locate delay around U18."""

import argparse
import json
from math import isfinite
from pathlib import Path

from check_b19_power_loss import RAIL_COLUMNS, assess, delta, intervals
from check_b1_cem_tfail import RAIL_LIMITS_V, TFAIL_NS, read_capture, result


DIAGNOSTIC_COLUMNS = ("pi5_V", "diff_V", "u18_out_V")
# Diagnostic markers only. P2 rail voltage and A11 determine the timing result.
DIFFERENTIAL_MARKER_V = -.010
OUTPUT_MARKER_V = 2.50


def diagnose(samples, rail_errors, perst_error, jg1_error, deskew, pi5_error, diff_error, output_error):
    # The CSV reports U18.3 minus U18.2. A falling 12 V moves this negative.
    pi5 = 3 + len(rail_errors)
    diff, output = pi5 + 1, pi5 + 2
    if any(not 4.75 + pi5_error <= row[pi5] <= 5.25 - pi5_error for row in samples):
        return result("indeterminate", "U18 supply was not demonstrably within 4.75–5.25 V")
    for column, (name, error) in enumerate(rail_errors.items(), start=3):
        if name == "12V":
            continue
        lower, upper = RAIL_LIMITS_V[name]
        if any(not lower + error <= row[column] <= upper - error for row in samples):
            return result("indeterminate", f"{name} was not demonstrably in range during the isolated 12 V test")

    findings = assess(samples, "local", rail_errors, perst_error, jg1_error, deskew)
    rail = findings.get("rail_invalid_intervals_ns", {}).get("12V")
    perst = findings.get("perst_low_interval_ns")
    milestones = {"P2_12V_11p04V": rail, "P2_A11_0p8V": perst}
    for key, column, threshold, uncertainty in (
        ("U18_Vplus_minus_Vminus_minus10mV", diff, DIFFERENTIAL_MARKER_V, diff_error),
        ("U18_out_2p5V", output, OUTPUT_MARKER_V, output_error),
    ):
        crossing = (None, None)
        if samples[0][column] > threshold + uncertainty:
            crossing = intervals(samples, column, threshold + uncertainty, threshold - uncertainty)
        milestones[key] = crossing
    findings["milestones_ns"] = milestones
    overdrive = milestones["U18_Vplus_minus_Vminus_minus10mV"]
    comparison = milestones["U18_out_2p5V"]

    def measured(later, earlier):
        if later is None or earlier is None or None in (*later, *earlier):
            return None
        return [round(value, 3) for value in delta(later, earlier, deskew)]

    analog = measured(overdrive, rail)
    findings["diagnostic_intervals_ns"] = {
        "12V_invalid_to_input_diff_minus10mV": analog,
        "input_diff_minus10mV_to_U18_out_midpoint": measured(comparison, overdrive),
        "U18_out_midpoint_to_A11_low": measured(perst, comparison),
        "input_diff_minus10mV_to_A11_low": measured(perst, overdrive),
        "deadline_budget_after_input_diff_minus10mV": (
            [round(TFAIL_NS - value, 3) for value in reversed(analog)] if analog is not None else None
        ),
    }
    findings["minimum_observed_12V_V"] = min(row[3] for row in samples)
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    for flag in ("rail-12v-error-v", "rail-33v-error-v", "perst-error-v", "jg1-error-v",
                 "pi5-error-v", "diff-error-v", "u18-out-error-v", "deskew-ns"):
        parser.add_argument("--" + flag, type=float, required=True)
    parser.add_argument("--aux-error-v", type=float, help="Include the installed 3.3 Vaux rail")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    rail_errors = {"12V": args.rail_12v_error_v, "3.3V": args.rail_33v_error_v}
    if args.aux_error_v is not None:
        rail_errors["3.3Vaux"] = args.aux_error_v
    errors = (args.perst_error_v, args.jg1_error_v, args.deskew_ns, args.pi5_error_v,
              args.diff_error_v, args.u18_out_error_v)
    if any(not isfinite(value) or value < 0 for value in (*rail_errors.values(), *errors)):
        parser.error("uncertainties must be finite and nonnegative")
    columns = ("time_ns", "perst_V", "jg1_V", *(RAIL_COLUMNS[name] for name in rail_errors),
               *DIAGNOSTIC_COLUMNS)
    try:
        samples = read_capture(args.capture, columns)
        findings = diagnose(samples, rail_errors, *errors)
        report = {
            "capture": str(args.capture), "sample_count": len(samples), "fixture": "P2",
            "uncertainty_V": {**rail_errors, "perst_V": args.perst_error_v, "jg1_V": args.jg1_error_v,
                              "pi5_V": args.pi5_error_v, "diff_V": args.diff_error_v,
                              "u18_out_V": args.u18_out_error_v},
            "deskew_ns": args.deskew_ns, **findings,
        }
        payload = json.dumps(report, indent=2) + "\n"
        if args.output:
            args.output.write_text(payload, encoding="utf-8", newline="\n")
        else:
            print(payload, end="")
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    raise SystemExit({"pass": 0, "fail": 1, "indeterminate": 2}[findings["status"]])


if __name__ == "__main__":
    main()
