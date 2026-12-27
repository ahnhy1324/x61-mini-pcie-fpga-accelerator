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

COLUMNS = [*HEADER, "c18_v", "u46_on_v", "c25_v", "c24_v", "pg_aux_v", "tp33_v", "c172_ct_v"]
MIN_TP10_US = 1301  # legacy 300 mA comparison
MIN_RISE_US = {"IO": 272, "CORE": 529, "U5": 302, "U46": 1429}
TRIAL_JP1_V = (3.361575, 3.378425)
TRIAL_RT_US = 790
TRIAL_RISE_US = 1260
FOUR_INPUT_US = 2593
FOUR_RISE_US = 1093
MIN_INPUT_US = 3162
MIN_JP1_US = 500
MIN_TP33_US = 650
MIN_PRECHARGE_US = 531  # TP7 0.318 to 2.862 V, 92.064 uF, reserve 58.787 mA
AUX = 2.558989
base_checks.NOMINAL = tuple(
    AUX if n == "AUX" else v for n, v in zip(base_checks.RAILS, base_checks.NOMINAL, strict=True)
)


def inspect(stream, r_mohm, r_error_mohm, mv_error, *, trial=False, four=False, jp1_error_mv=None):
    if four and trial:
        raise ValueError("Select one assembly")
    trial = trial or four
    input_us = FOUR_INPUT_US if four else MIN_INPUT_US
    if trial:
        if jp1_error_mv is None or not math.isfinite(jp1_error_mv) or jp1_error_mv <= 0:
            raise ValueError("A bench trial requires an absolute JP1 voltage error in mV")
    elif jp1_error_mv is not None:
        raise ValueError("Select the matching bench assembly to use --jp1-error-mv")
    rt_us = TRIAL_RT_US if trial else 1738
    minima = dict(MIN_RISE_US)
    if trial:
        minima["U46"] = FOUR_RISE_US if four else TRIAL_RISE_US
    jp1_bounds = None
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != COLUMNS:
        raise ValueError("Expected " + ",".join(COLUMNS))
    base = io.StringIO()
    writer = csv.writer(base)
    writer.writerow(HEADER)
    issues = set()
    if four:
        # CT2 prebias, U44 operation and C24 at bias cannot be inferred from TP7 and C24 waveforms.
        issues.add("Four-part bench only: verify CT2, U44, TP35 and effective capacitance separately")
        if (.5 * (r_mohm - r_error_mohm) - mv_error) < .4955 * r_mohm - 1e-12:
            issues.add("R7 uncertainty exceeds four-part planning allowance")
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
        t, jp1, _, tp7, _, core, tp10, program, c18, on, c25, c24, pg, tp33, ct = values
        if first is None:
            first = t
        if t - first < 100 and max(map(abs, values[8:])) > 0.05:
            issues.add("Pretrigger not quiet")
        for k, v, top, bottom in [
            ("TP33", tp33, 3.45, 3.0),
            ("C18", c18, 2.625, 2.375),
            ("C25", c25, 1.155, 1.045),
            ("C24", c24, 2.625, 2.375),
            ("ON", on, 3.45, 0.8),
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
            ("TP33_10", tp33, 0.335),
            ("TP33_90", tp33, 3.015),
            ("TP7_start", tp7, 0.05),
            ("TP10_start", tp10, 0.05),
            ("TP7", tp7, 2.69386),
            ("CORE_pair", min(core, c25), 1.045),
            ("C18_start", c18, 0.05),
            ("C18_10", c18, 0.1 * AUX),
            ("C18_90", c18, 0.9 * AUX),
            ("C18_98", c18, 0.98 * AUX),
            ("PG_possible", pg, 0.495),
            ("CT_threshold", ct, 1.18),
            ("ON_possible", on, 0.35),
            ("ON_high", on, 0.8),
            ("TP10_10", tp10, 0.1 * AUX),
            ("TP10_90", tp10, 0.9 * AUX),
            ("C24_90", c24, 0.9 * AUX),
        ]:
            if v >= edge:
                start.setdefault(k, t)
        if trial:
            upper = jp1 + jp1_error_mv / 1000
            if upper > TRIAL_JP1_V[1]:
                issues.add("JP1 above trial ceiling including measurement error")
            # Require regulation before the delayed IO, CORE, U5 and U46 ramps.
            if "TP7" in start:
                lower = jp1 - jp1_error_mv / 1000
                if lower < TRIAL_JP1_V[0]:
                    issues.add("JP1 below trial floor including measurement error")
                if jp1_bounds is None:
                    jp1_bounds = [lower, upper]
                else:
                    jp1_bounds = [min(jp1_bounds[0], lower), max(jp1_bounds[1], upper)]
        if ct < -0.05 or ct > tp33 + 0.3:
            issues.add("CT outside supply limits")
        if "PG_possible" not in start and ct > 0.10:
            issues.add("C172 prebias exceeds timing model")
        if on > 0.35 and (tp33 < 2.25 or on > tp33 + 0.05):
            issues.add("U47 output without valid supply")
        if on > 0.35 and c18 < 0.98 * AUX:
            issues.add("ON before C18 settles")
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
    required = {
        "TP33_10",
        "TP33_90",
        "TP7_start",
        "TP10_start",
        "CORE_pair",
        "C18_start",
        "C18_10",
        "C18_90",
        "TP7",
        "C18_98",
        "PG_possible",
        "CT_threshold",
        "ON_possible",
        "ON_high",
        "TP10_10",
        "TP10_90",
        "C24_90",
    }
    for key in required - start.keys():
        issues.add("No crossing at " + key)
    guard = None
    if {"PG_possible", "ON_possible", "CT_threshold"} <= start.keys():
        delay = start["ON_possible"] - start["PG_possible"]
        if delay < 285 or delay > 664:
            issues.add("U47 delay outside CT screen")
        if start["CT_threshold"] > start["ON_possible"]:
            issues.add("ON before C172 threshold")
        if "C18_98" in start:
            guard = start["ON_possible"] - start["C18_98"]
    vin10, vin90 = (result[f"crossing_{edge}_us"].get("TP7") for edge in ("10", "90"))
    vin_us = None if vin10 is None or vin90 is None else vin90 - vin10
    if vin_us is None or vin_us < MIN_PRECHARGE_US:
        issues.add("Check TP7 slope and C167 against the precharge budget")
    jp10, jp90 = (result[f"crossing_{edge}_us"].get("JP1") for edge in ("10", "90"))
    jp_us = None if jp10 is None or jp90 is None else jp90 - jp10
    tp33_us = None
    if {"TP33_10", "TP33_90"} <= start.keys():
        tp33_us = start["TP33_90"] - start["TP33_10"]
    if jp_us is None or jp_us < MIN_JP1_US:
        issues.add("JP1 faster than input overlap screen")
    if tp33_us is None or tp33_us < MIN_TP33_US:
        issues.add("TP33 faster than input overlap screen")
    if "TP7_start" in start and start["TP7_start"] < start.get("TP33_90", math.inf):
        issues.add("Check TP33 and TP7 charging overlap")
    io10 = result["crossing_10_us"].get("IO")
    if io10 is None or "TP7" not in start or io10 - start["TP7"] < input_us:
        issues.add("Check TP7 and TP35 for early IO enable")
    # Only a proxy. Check TP37 and all four monitored rails before attributing an early start to U43.
    if "C18_start" in start and ("CORE_pair" not in start or start["C18_start"] - start["CORE_pair"] < rt_us):
        issues.add("Check early AUX enable at TP37 and all U43 inputs")
    rises = {}
    for name, probe in [("IO", "IO"), ("CORE", "CORE"), ("U5", "C18"), ("U46", "TP10")]:
        if name in ("IO", "CORE"):
            before, after = (result[f"crossing_{edge}_us"].get(name) for edge in ("10", "90"))
        else:
            before, after = (start.get(f"{probe}_{edge}") for edge in ("10", "90"))
        if before is not None and after is not None:
            rises[name] = after - before
            if rises[name] < minima[name]:
                issues.add(probe + " faster than 70% efficiency screen")
    result["issues"] = sorted(issues | set(result["issues"]))
    if issues and result["verdict"] != "HOLD":
        result["verdict"] = "REVIEW"
    result["ramp"] = {
        "crossing_us": start,
        "first_sample_us": first,
        "last_sample_us": t,
        "C18_98_to_ON_us": guard,
        "rise_us": rises.get("U46"),
        "rail_rise_us": rises,
        "minimum_us": minima,
        "RT_proxy_min_us": rt_us,
        "input_proxy_min_us": input_us,
        "fit": "four" if four else "100pF / 8.2nF trial" if trial else "220pF / 10nF default",
        "regulated_JP1_bounds_V": jp1_bounds,
        "regulated_JP1_window_V": TRIAL_JP1_V if trial else None,
        "input_10_90_us": {"JP1": jp_us, "TP33": tp33_us},
        "input_screen_us": {"JP1": MIN_JP1_US, "TP33": MIN_TP33_US},
        "precharge_us": vin_us,
        "minimum_precharge_us": MIN_PRECHARGE_US,
        "max_V": high,
        "scope": "R4.10 only. 310 mA CORE. 75 mohm per contact, 70 percent efficiency, +20 percent load capacitance. Check local slope, restart and PCIe timing separately.",
    }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    for flag in ["--r-mohm", "--r-error-mohm", "--mv-error"]:
        p.add_argument(flag, type=float, required=True)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--four", action="store_true", help="Bench C144 100p, C147 820p, C173 6.8n, C24 10u")
    group.add_argument("--timing-trial", action="store_true", help="Both C144 100 pF and C173 8.2 nF fitted")
    p.add_argument(
        "--jp1-error-mv", type=float, help="Absolute source measurement error at JP1 for timing trial"
    )
    args = p.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as f:
            result = inspect(
                f,
                args.r_mohm,
                args.r_error_mohm,
                args.mv_error,
                trial=args.timing_trial,
                four=args.four,
                jp1_error_mv=args.jp1_error_mv,
            )
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        p.error(str(exc))
    raise SystemExit(0 if result["verdict"] == "WITHIN_SAMPLED_BUDGET" else 1)
