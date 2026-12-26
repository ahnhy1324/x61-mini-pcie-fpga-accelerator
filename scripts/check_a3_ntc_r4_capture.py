"""Screen a synchronized B1.12 + NTC-RAMP R4 cold start. This does not qualify a board."""

import argparse
import csv
import importlib.util
import io
import json
import math
from pathlib import Path

# Load the legacy RFQ checks in an isolated module. Do not change their
# thresholds for the other assemblies when importing this reader.
spec = importlib.util.spec_from_file_location(
    "r4_base", Path(__file__).with_name("check_a3_ntc_inrush_capture.py")
)
base_checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base_checks)
HEADER = base_checks.HEADER
screen = base_checks.screen

COLUMNS = [*HEADER, "c18_v", "c172_v", "c25_v", "c24_v", "pg_aux_v"]
MIN_TP10_US = 1301
MIN_INPUT_US = 3162
AUX = 2.558989
base_checks.NOMINAL = tuple(
    AUX if n == "AUX" else v for n, v in zip(base_checks.RAILS, base_checks.NOMINAL, strict=True)
)


def inspect(stream, r_mohm, r_error_mohm, mv_error):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != COLUMNS:
        raise ValueError("Expected " + ",".join(COLUMNS))
    base = io.StringIO()
    writer = csv.writer(base)
    writer.writerow(HEADER)
    issues = set()
    start = {}
    high = {}
    first = None
    for i, row in enumerate(rows, 2):
        if len(row) != len(COLUMNS):
            raise ValueError(f"Column count at row {i}")
        values = list(map(float, row))
        if not all(map(math.isfinite, values)):
            raise ValueError(f"Non-finite sample at row {i}")
        writer.writerow(row[: len(HEADER)])
        t, _, _, tp7, _, _, tp10, program, c18, on, c25, c24, pg = values
        if first is None:
            first = t
        if t - first < 100 and max(map(abs, values[8:])) > 0.05:
            issues.add("Pretrigger not quiet")
        for k, v, top, bottom in [
            ("C18", c18, 2.625, 2.375),
            ("C25", c25, 1.155, 1.045),
            ("C24", c24, 2.625, 2.375),
            ("ON", on, 1.95, 0.8),
            ("PG", pg, 1.95, 0.8),
        ]:
            if v > top or v < -0.05:
                issues.add(k + " out of range")
            if high.get(k, 0) - v > 0.020:
                issues.add(k + " falling during startup")
            high[k] = max(v, high.get(k, 0))
            if program > 1.48 and v < bottom:
                issues.add(k + " low at PROGRAM_N release")
        for k, v, edge in [
            ("TP7", tp7, 2.69386),
            ("C18_98", c18, 0.98 * AUX),
            ("ON_possible", on, 0.35),
            ("ON_high", on, 0.8),
            ("TP10_10", tp10, 0.1 * AUX),
            ("TP10_90", tp10, 0.9 * AUX),
            ("C24_90", c24, 0.9 * AUX),
        ]:
            if v >= edge:
                start.setdefault(k, t)
        if on > 0.35 and pg <= 0.4:
            issues.add("ON outside guaranteed low while PG low")
        if max(tp10, c24) > 0.05:
            if c18 < 0.98 * AUX:
                issues.add("U5 and U46 charging may overlap")
            if on <= 0.35:
                issues.add("Output present with ON low")
        if c24 > 0.05 and c25 < 1.045:
            issues.add("VCCAUXA before VCCA")
    base.seek(0)
    result = screen(base, r_mohm, r_error_mohm, mv_error)
    required = {"TP7", "C18_98", "ON_possible", "ON_high", "TP10_10", "TP10_90", "C24_90"}
    for key in required - start.keys():
        issues.add("No crossing at " + key)
    io10 = result["crossing_10_us"].get("IO")
    if io10 is None or "TP7" not in start or io10 - start["TP7"] < MIN_INPUT_US:
        issues.add("Check TP7 and TP35 for early IO enable")
    rise = None
    if "TP10_90" in start:
        rise = start["TP10_90"] - start["TP10_10"]
        if rise < MIN_TP10_US:
            issues.add("TP10 faster than 70% efficiency screen")
    result["issues"] = sorted(issues | set(result["issues"]))
    if issues and result["verdict"] != "HOLD":
        result["verdict"] = "REVIEW"
    result["ramp"] = {
        "crossing_us": start,
        "rise_us": rise,
        "max_V": high,
        "scope": "R4.1 only. 75 mohm per contact, 70 percent efficiency, +20 percent load capacitance. Check local slope, restart and PCIe timing separately.",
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
            result = inspect(f, args.r_mohm, args.r_error_mohm, args.mv_error)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        p.error(str(exc))
    raise SystemExit(0 if result["verdict"] == "WITHIN_SAMPLED_BUDGET" else 1)
