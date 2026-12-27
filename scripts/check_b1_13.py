"""Evaluate measured Mini cold starts on the Pi 5 B1.13 / P2C pair."""

import argparse
import csv
import json
import math
from pathlib import Path

import check_b1_p2c as common

FIELDS = common.FIELDS + ["OUT_high_observed_ms", "R69_2_continuity", "R69_2_ground_short"]
TOL = 0.001 + 25e-6 * 65
DIV_TOL = 0.01 + 100e-6 * 65
CAP_TOL = 0.05 + 30e-6 * 65
IDEAL = 32.768 * 158 / 50
U6_MS = (12 * 220 / 1500 * (1 - CAP_TOL), 24 * 220 / 1500 * (1 + CAP_TOL))


def half_cycle(sign, vol, leakage_nA=0):
    # First-order current perturbation for OUT-referenced SET. Positive
    # parasitic current into SET slows the oscillator. Does not bound jitter.
    k = 1 + sign * TOL
    return IDEAL * k / (1 - sign * 0.022) * 0.97 / (0.97 - vol - leakage_nA * 1e-9 * 158000 * k)


DELAY = (half_cycle(-1, 0), half_cycle(1, 0.07))


def timing():
    trip, div = [], []
    for sign in [-1, 1]:
        a = 5230 * (1 + sign * TOL)
        trip.append((0.5 + sign * 0.0025) * (1 + a / (1010 * (1 - sign * TOL))) + sign * 15e-9 * a)
        hi, lo = 100000 * (1 - sign * DIV_TOL), 18000 * (1 + sign * DIV_TOL)
        div.append((lo + sign * hi * lo * 10e-9 / 2.25) / (hi + lo))
    if not 0.15625 - 0.015 < min(div) < max(div) < 0.15625 + 0.015 or min(trip) <= 3.003:
        raise ValueError("Check DIV and U6 divider corners")
    ramps = {}
    for slope in (None, 10, 3, 2, 1):
        bounds = [
            (1000 * (v - 3.003) / slope if slope else 0) + rt + timer
            for v, rt, timer in zip(trip, U6_MS, DELAY)
        ]
        ramps[str(slope or "aligned")] = {"ready_ms": bounds, "Pi_margin_ms": 180 - bounds[1]}
    return {
        "U6_V": trip,
        "U6_ms": U6_MS,
        "DIV_fraction": div,
        "U23_delay_ms": DELAY,
        "ideal_ms": IDEAL,
        "tSTART_typ_ms": 0.5 * 158 / 50,
        "OUT_50mV_max_ms": half_cycle(1, 0.05),
        "SET_25nA_ms": [half_cycle(-1, 0, -25), half_cycle(1, 0.07, 25)],
        "ramps": ramps,
    }


def assess(row):
    if set(row) != set(FIELDS) or None in row.values():
        raise ValueError("Use B1.13-events.csv")
    result = common.assess(
        {k: row[k] for k in common.FIELDS}, fixture="B1.13", delay=DELAY, u6_min=U6_MS[0]
    )
    hold, review = result["hold"], result["review"]
    for col, answer in [("R69_2_continuity", "yes"), ("R69_2_ground_short", "no")]:
        if row[col] not in ("yes", "no", ""):
            raise ValueError(col)
        if not row[col]:
            review.append("missing " + col)
        elif row[col] != answer:
            hold.append("check feedback " + col)
    if row["OUT_high_observed_ms"].strip():
        duration = float(row["OUT_high_observed_ms"])
        if not math.isfinite(duration) or duration < 0:
            raise ValueError("Invalid observation duration")
        if row["edge_error_us"].strip() and duration - 2e-3 * float(row["edge_error_us"]) < 250:
            review.append("observe OUT for at least 250 ms after release")
    else:
        review.append("missing OUT observation")
    if row["edge_error_us"].strip() and row["B1_TP2_ms"].strip() and row["J1_valid_ms"].strip():
        lower = float(row["B1_TP2_ms"]) - float(row["J1_valid_ms"]) - 0.002 * float(row["edge_error_us"])
        result["after_J1_valid_min_ms"] = lower
        if lower < 100:
            hold.append("gate release not proven at least 100 ms after card power valid")
    result["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return result


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use B1.13-events.csv")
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
