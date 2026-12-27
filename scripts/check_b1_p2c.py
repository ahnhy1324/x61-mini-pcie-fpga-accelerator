"""Cold-start measurements on B1.12 Mini + A3 R4.10-P2C. Python standard library."""

import argparse
import csv
import json
import math
from pathlib import Path

import check_a3_reset_capture as card

SUPPLY = (3.361575, 3.378425)
DELAY = (104.615030784, 111.670800384)
TP10_MIN_US = 1238
EXTRA = [
    "JP1_min_V",
    "JP1_max_V",
    "TP10_rise_us",
    "R28_1_valid_ms",
    "R27_2_ms",
    "R72_1_ms",
    "R18_1_ms",
    "B1_TP1_ms",
    "B1_TP2_ms",
    "Detect_ms",
    "LinkUp_ms",
    "Pi_link_check_ms",
    "extra_gate_edges",
]
FIELDS = card.FIELDS + ["start_mode"] + EXTRA


def assess(row, *, fixture="B1.12", delay=DELAY, u6_min=11.3766):
    if (
        set(row) != set(FIELDS)
        or None in row.values()
        or fixture not in ("B1.12", "B1.13")
        or row["fixture"] != fixture
        or row["start_mode"] != "cold"
    ):
        raise ValueError(f"Use a {fixture} cold-start record with the complete header")
    out = card.assess({k: row[k] for k in card.FIELDS})
    hold, review = out["hold"], out["review"]
    vals = {k: float(row[k]) for k in EXTRA if row[k].strip()}
    if any(x < 0 or not math.isfinite(x) for x in vals.values()):
        raise ValueError("Negative or non-finite value")
    review.extend("missing " + key for key in EXTRA if key not in vals)
    lo, hi, rise, t0, raw, ready, rst, en, gate, detect, link, check, edges = [vals.get(k) for k in EXTRA]
    if edges is not None:
        if not edges.is_integer():
            raise ValueError("Expected an edge count")
        if edges:
            hold.append("unexpected U6, U23 or U3 transitions")
    if lo is not None and hi is not None and lo > hi:
        raise ValueError("Reversed JP1 extrema")
    if row["voltage_error_mV"].strip():
        v = float(row["voltage_error_mV"]) * 0.001
        if (lo is not None and lo - v < SUPPLY[0] - 1e-12) or (
            hi is not None and hi + v > SUPPLY[1] + 1e-12
        ):
            hold.append("JP1 outside controlled supply range")
    if row["edge_error_us"].strip():
        e = 2 * float(row["edge_error_us"]) * 0.001
        if rise is not None and rise - 1000 * e < TP10_MIN_US - 1e-9:
            hold.append("TP10 10-90% rise below P2C screen")
        host, fpga, done = [
            float(row[k]) if row[k].strip() else None
            for k in ("J1_22_release_ms", "U7_5_release_ms", "TP3_done_ms")
        ]
        if None not in (t0, raw) and raw - t0 + e < u6_min - 1e-10:
            hold.append("U6 released too early after R28.1 crossed 3.003 V")
        if None not in (raw, ready):
            out["timer_ms"] = [ready - raw - e, ready - raw + e]
            a, b = out["timer_ms"]
            if b < delay[0] - 1e-9 or a > delay[1] + 1e-9 or a <= 0:
                hold.append("U23 bypass or delay outside expected range")
            elif a < delay[0] or b > delay[1]:
                review.append("uncertain U23 timing boundary")
        for src, label in [(rst, "RST_B"), (en, "PWR_EN"), (ready, "U23")]:
            for stamp, probe in ((gate, "U3"), (host, "J1.22")):
                if None not in (stamp, src) and stamp + e < src - 1e-10:
                    hold.append(probe + " released before " + label)
        if None not in (gate, host) and abs(host - gate) > e + 1e-10:
            review.append("B1 TP2 / J1.22 skew exceeds timestamp uncertainty")
        if None not in (done, gate) and gate - done <= e:
            hold.append("DONE not proven before U3 release")
        for a, b, label in [
            (host, detect, "PERST to Detect"),
            (fpga, detect, "U7 to Detect"),
            (detect, link, "Detect to LinkUp"),
            (rst, check, "Pi reset to actual link check"),
        ]:
            if None not in (a, b) and b + e < a - 1e-10:
                hold.append("inconsistent order " + label)
        if None not in (detect, host) and detect - host + e > 20 + 1e-10:
            review.append("Detect not demonstrated within 20 ms")
        if None not in (rst, link):
            out["nominal_Pi_remaining_min_ms"] = rst + 200 - link - e
            if out["nominal_Pi_remaining_min_ms"] <= 0:
                review.append("outside nominal Pi polling budget")
        if None not in (check, link):
            out["observed_check_margin_min_ms"] = check - link - e
            if link > check + e:
                hold.append("link missed observed Pi check")
            elif check - link <= e:
                review.append("link check order unresolved")
    out["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return out


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use P2C-events.csv")
        rows = [assess(row) for row in reader]
    if not rows or len({r["record"].strip() for r in rows}) != len(rows):
        raise ValueError("Provide at least one measurement and unique scope records")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("events", type=Path)
    try:
        rows = load(cli.parse_args().events)
    except (ValueError, OSError, csv.Error) as exc:
        cli.error(str(exc))
    print(json.dumps(rows, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in rows) else int(any(r["review"] for r in rows)))
