"""Screen measured B1.12 + R2 cold starts on one timebase. No synthetic substitution."""

import argparse
import csv
import json
import math
from pathlib import Path

FIELDS = [
    "test",
    "JP1_V",
    "R28_1_3p003_ms",
    "R27_2_ms",
    "R72_1_ms",
    "Pi_RST_B_ms",
    "Pi_PWR_EN_ms",
    "REFCLK_valid_ms",
    "TP2_ms",
    "card_PROGRAM_N_ms",
    "card_DONE_ms",
    "Detect_ms",
    "LinkUp_ms",
    "TP10_rise_us",
    "R7_peak_upper_mA",
    "source_trace",
    "notes",
]


def screen(row):
    if None in row or set(row) != set(FIELDS) or any(row[k] is None for k in FIELDS):
        raise ValueError("Invalid event columns")
    if not row["test"].strip() or not row["source_trace"].strip():
        raise ValueError("Provide the test ID and original trace name")
    missing = [k for k in FIELDS[1:-2] if not row[k].strip()]
    values = {k: float(row[k]) for k in FIELDS[1:-2] if k not in missing}
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("Non-finite entry")
    if any(values.get(k, 0) < 0 for k in ("R7_peak_upper_mA", "TP10_rise_us")):
        raise ValueError("Invalid current or rise time")
    issues = []
    stop = False
    result = {"test": row["test"], "missing": missing, "issues": issues}
    if values.get("R7_peak_upper_mA", 0) >= 500:
        issues.append("No current margin at the 500 mA screen")
        stop = True
    if "JP1_V" in values and not 3.3165 <= values["JP1_V"] <= 3.3835:
        issues.append("JP1 outside the loaded 3.35 V +/-1% test range")
        stop = True
    if values.get("TP10_rise_us", math.inf) < 1303:
        issues.append("TP10 faster than the 70% efficiency screen")
    if {"R27_2_ms", "R72_1_ms"} <= values.keys():
        delta = values["R72_1_ms"] - values["R27_2_ms"]
        result["U23_ms"] = delta
        if not 104.6150 <= delta <= 111.6709:
            issues.append("Check startup bypass, retrigger and U23 delay")
        if delta <= 0:
            stop = True
    if "TP2_ms" in values and any(
        values[k] > values["TP2_ms"] for k in ("R72_1_ms", "Pi_RST_B_ms", "Pi_PWR_EN_ms") if k in values
    ):
        issues.append("Release preceded a gate input")
        stop = True
    if not missing:
        _, t0, raw, ready, rst, en, clk, out, prog, done, detect, link, _, _ = [
            values[k] for k in FIELDS[1:-2]
        ]
        result.update(
            gate_latency_ms=out - max(ready, rst, en),
            DONE_margin_ms=out - done,
            REFCLK_setup_ms=out - clk,
            after_reset_to_Detect_ms=detect - out,
            Pi_remaining_ms=200 - (link - rst),
        )
        if raw - t0 < 11.3766:
            issues.append("U6 released early or capture began late")
        if out - clk < 0.1 - 1e-9:
            issues.append("Check reference clock setup")
        if not t0 <= prog <= done <= out:
            issues.append("Check R2 configuration vs reset release")
        if not out <= detect <= out + 20 or link < detect or link - rst >= 200:
            issues.append("Check Detect, LinkUp and Pi timeout")
    result["status"] = "HOLD" if stop else "REVIEW" if issues or missing else "WITHIN_EVENT_SCREEN"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as file:
        data = csv.DictReader(file, strict=True)
        if data.fieldnames != FIELDS:
            parser.error("Use the provided startup-events.csv header")
        rows = [screen(r) for r in data]
        if not rows:
            parser.error("No measured events to check")
    print(json.dumps(rows, indent=2, ensure_ascii=False, allow_nan=False))
    return int(any(q["status"] != "WITHIN_EVENT_SCREEN" for q in rows))


if __name__ == "__main__":
    raise SystemExit(main())
