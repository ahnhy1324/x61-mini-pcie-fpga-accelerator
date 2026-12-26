"""Screen synchronized B1.11 / A3 NTC cold-start samples, before Pi power-up.

CSV time in us, B1 JP1.2 to JP1.1 in V, offset-corrected B1 TP8 minus TP9
in mV, then A3 TP7, TP9, TP8, TP10 and TP1 to TP11 in V. No interpolation.
Provide measured shunt resistance and absolute error bounds. Keep unsmoothed
data from >=100 us before JP1 to >=1 ms after PROGRAM_N. See inrush guide.
This is a sampled-current diagnostic only, never an electrical qualification.
"""

import argparse
import csv
import json
import math
from pathlib import Path

HEADER = ["time_us", "jp1_v", "r7_mv", "tp7_v", "io_v", "core_v", "aux_v", "program_v"]
RAILS = ["JP1", "TP7", "IO", "CORE", "AUX", "PROGRAM_N"]
# 10 and 90 percent crossings identify phases. The other two columns are
# observation windows at the probes, not a test of the FPGA supply pins.
NOMINAL = (3.35, 3.18, 1.854, 1.123, 2.574, 1.854)
LOW = (3.3165, 2.84, 1.71, 1.045, 2.375, 1.48)
HIGH = (3.3835, 3.39, 1.89, 1.155, 2.625, 1.89)
BUDGET_A = 0.500


def screen(stream, r_mohm, r_error_mohm, mv_error):
    if not all(math.isfinite(x) for x in (r_mohm, r_error_mohm, mv_error)) or not (
        0 < r_error_mohm < r_mohm and mv_error > 0
    ):
        raise ValueError("Need positive finite calibrated R7, absolute R7 error < R7 and mV error")
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Expected " + ",".join(HEADER))
    issues = set()
    first = last = None
    started, reached = {}, {}
    high_water = [0.0] * len(RAILS)
    maxima = {}
    peak = -math.inf
    minimum = math.inf
    for n, row in enumerate(rows, 2):
        if len(row) != len(HEADER):
            raise ValueError(f"Column count at row {n}")
        t, jp1, mv, *rest = map(float, row)
        if not all(math.isfinite(x) for x in (t, jp1, mv, *rest)):
            raise ValueError(f"Non-finite sample at row {n}")
        if first is None:
            first = t
        if last is not None:
            if t <= last:
                raise ValueError(f"Time did not increase at row {n}")
            if t - last > 1.000001:
                issues.add("sample gap > 1 us")
        last = t
        if mv < -mv_error:
            issues.add("negative R7 drop beyond error")
        minimum = min(mv, minimum)
        for i, v in enumerate([jp1, *rest]):
            name = RAILS[i]
            if 2 <= i <= 4 and high_water[i] - v > 0.02:
                issues.add(name + " fall > 20 mV")
            high_water[i] = max(v, high_water[i])
            if v < -0.05 or v > HIGH[i]:
                issues.add(name + " outside probe window")
            if v >= 0.10 * NOMINAL[i] and name not in started:
                started[name] = t
                if i and RAILS[i - 1] not in reached:
                    issues.add(name + " started before previous rail reached 90%")
            if v >= 0.90 * NOMINAL[i]:
                reached.setdefault(name, t)
                if 2 <= i <= 4 and not (
                    0.08 * NOMINAL[i] * 1000 <= reached[name] - started[name] <= 80 * NOMINAL[i] * 1000
                ):
                    issues.add(name + " 10-90% rise outside diagnostic range")
            if name in started and v < 0.10 * NOMINAL[i]:
                issues.add(name + " restarted or fell")
            if name in reached and (v < 0.90 * NOMINAL[i] or (t >= reached[name] + 500 and v < LOW[i])):
                issues.add(name + " dipped or failed to settle")
        if t - first < 100 and (abs(mv) > mv_error or max(map(abs, [jp1, *rest])) > 0.05):
            issues.add("pretrigger not quiet")
        if "JP1" not in started and max(map(abs, rest)) > 0.05:
            issues.add("prebiased card")
        phase = next((s for s in reversed(RAILS) if s in started), "before JP1 10%")
        maxima[phase] = max(maxima.get(phase, -math.inf), mv / r_mohm)
        if mv > peak:
            peak, peak_time, peak_phase = mv, t, phase
    if first is None:
        raise ValueError("No data rows")
    if started.get("JP1", first) - first < 100:
        issues.add("need 100 us before JP1")
    for name in RAILS:
        if name not in reached:
            issues.add(name + " missing 90% crossing")
    if last - reached.get("PROGRAM_N", last) < 1000:
        issues.add("need 1 ms after PROGRAM_N 90%")
    if list(started) != RAILS or any(b <= a for a, b in zip(started.values(), list(started.values())[1:])):
        issues.add("unresolved sequence")
    if peak <= mv_error:
        issues.add("no resolved positive R7 current")
    bound = (max(0, peak) + mv_error) / (r_mohm - r_error_mohm)
    verdict = "WITHIN_SAMPLED_BUDGET"
    if peak / r_mohm > BUDGET_A:
        verdict = "HOLD"
        issues.add("observed peak over budget")
    elif bound >= BUDGET_A or issues:
        verdict = "REVIEW"
    if bound >= BUDGET_A:
        issues.add("uncertainty envelope reaches budget")
    return {
        "verdict": verdict,
        "issues": sorted(issues),
        "peak_A": peak / r_mohm,
        "peak_upper_A": bound,
        "peak_time_us": peak_time,
        "phase_since_10_percent": peak_phase,
        "minimum_A": minimum / r_mohm,
        "phase_peaks_A": maxima,
        "crossing_10_us": started,
        "crossing_90_us": reached,
        "duration_us": last - first,
        "samples": n - 1,
        "budget_A": BUDGET_A,
        "calibration": {"r_mohm": r_mohm, "r_error_mohm": r_error_mohm, "mv_error": mv_error},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    for flag in ["--r-mohm", "--r-error-mohm", "--mv-error"]:
        parser.add_argument(flag, type=float, required=True)
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as stream:
            data = screen(stream, args.r_mohm, args.r_error_mohm, args.mv_error)
        print(json.dumps(data, indent=2, allow_nan=False))
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))
    return 0 if data["verdict"] == "WITHIN_SAMPLED_BUDGET" else 1


if __name__ == "__main__":
    raise SystemExit(main())
