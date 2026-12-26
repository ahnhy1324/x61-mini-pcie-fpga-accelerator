"""Screen a B1.11 NTC-RAMP R2 cold start. Supply calibrated R7 and absolute errors. No firmware."""

import argparse
import csv
import io
import json
import math
from pathlib import Path

from check_a3_ntc_inrush_capture import HEADER, screen

COLUMNS = [*HEADER, "c18_v", "c172_v", "c25_v", "c24_v"]
# Ceiling of the R2 B1_75 model. No inference about peak current from slope alone.
MIN_TP10_US = 834
MIN_INPUT_US = 3162  # C147 charge only. Use the early falling corner as a conservative start.

# VCCA is measured at C25. VCCAUXA at C24. TP10 is the load switch output in this assembly.
PROBES = {
    "C18": (8, 2.560735, 2.375, 2.625),
    "TP10": (6, 2.560735, 2.375, 2.625),
    "C25": (10, 1.123, 1.045, 1.155),
    "C24": (11, 2.560735, 2.375, 2.625),
}


def inspect(stream, r_mohm, r_error_mohm, mv_error):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != COLUMNS:
        raise ValueError("Expected " + ",".join(COLUMNS))
    base = io.StringIO()
    writer = csv.writer(base)
    writer.writerow(HEADER)
    warnings = set()
    start = {}
    crossed = {}
    high = {}
    t0 = None
    for line, row in enumerate(rows, 2):
        if len(row) != len(COLUMNS):
            raise ValueError(f"Column count at row {line}")
        values = list(map(float, row))
        if not all(map(math.isfinite, values)):
            raise ValueError(f"Non-finite sample at row {line}")
        writer.writerow(row[: len(HEADER)])
        t = values[0]
        if t0 is None:
            t0 = t
        if t - t0 < 100 and max(map(abs, values[8:])) > 0.05:
            warnings.add("RAMP probes not quiet before JP1")
        if not -0.05 <= values[9] <= 1.95:
            warnings.add("ON voltage outside probe window")
        if values[3] >= 2.69386:
            start.setdefault("TP7_early", t)
        if values[9] >= 0.765:
            start.setdefault("ON_low_threshold", t)
        if values[9] >= 1.035:
            crossed.setdefault("ON_high_threshold", t)
        if "ON_high_threshold" in crossed and values[9] < 0.805:
            warnings.add("ON fell after crossing")
        for probe, (col, nom, lo, hi) in PROBES.items():
            v = values[col]
            if v > hi or v < -0.05:
                warnings.add(probe + " outside voltage window")
            if high.get(probe, 0) - v > 0.020:
                warnings.add(probe + " fall > 20 mV")
            high[probe] = max(high.get(probe, 0), v)
            if v >= nom * 0.1:
                start.setdefault(probe, t)
            if v >= nom * 0.9:
                crossed.setdefault(probe, t)
            if probe in crossed and t >= crossed[probe] + 500 and v < lo:
                warnings.add(probe + " did not settle")
            if probe in ("TP10", "C24") and v > 0.05 and "ON_low_threshold" not in start:
                warnings.add(probe + " precharge before ON")
        if values[9] >= 0.765 and values[8] < 0.98 * PROBES["C18"][1]:
            warnings.add("ON possible before C18 reached 98%")
        if values[11] > 0.05 and values[10] < 1.045:
            warnings.add("VCCAUXA present before VCCA settled")
    base.seek(0)
    result = screen(base, r_mohm, r_error_mohm, mv_error)
    # TP7 is a proxy for NT8. An early IO ramp calls for a direct TP35 measurement.
    io_start = result["crossing_10_us"].get("IO")
    guard = None if io_start is None or "TP7_early" not in start else io_start - start["TP7_early"]
    if guard is None or guard < MIN_INPUT_US:
        warnings.add("Check TP7 and TP35 for early IO enable")
    for name in (*PROBES, "ON_high_threshold"):
        if name not in crossed:
            warnings.add("Missing crossing at " + name)
    rise = {k: crossed[k] - start[k] for k in PROBES if k in crossed}
    if rise.get("TP10", 0) < MIN_TP10_US:
        warnings.add(f"TP10 faster than {MIN_TP10_US / 1000:.3f} ms screen")
    for k in ("C24", "C25"):
        if k in rise and not 0.08 * PROBES[k][1] * 1000 <= rise[k] <= 80 * PROBES[k][1] * 1000:
            warnings.add(k + " average slope outside diagnostic range")
    if warnings and result["verdict"] != "HOLD":
        result["verdict"] = "REVIEW"
    result["issues"] = sorted(set(result["issues"]) | warnings)
    result["ramp"] = {
        "rise_us": rise,
        "TP7_to_IO_us": guard,
        "early_crossings_us": start,
        "late_crossings_us": crossed,
        "max_V": high,
        "scope": f"RAMP R2 sampled cold start only. TP10 {MIN_TP10_US} us screen uses 75 mOhm and +20%. Verify probe uncertainty, rapid restart and host timing separately.",
    }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    for flag in ["--r-mohm", "--r-error-mohm", "--mv-error"]:
        p.add_argument(flag, type=float, required=True)
    args = p.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            r = inspect(f, args.r_mohm, args.r_error_mohm, args.mv_error)
        print(json.dumps(r, indent=2, allow_nan=False))
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        p.error(str(exc))
    raise SystemExit(0 if r["verdict"] == "WITHIN_SAMPLED_BUDGET" else 1)
