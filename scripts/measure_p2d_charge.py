"""Synchronized P2D D.2 cold starts, B1.14-M only. Standard library."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

GROUP = {
    "io-core": ("TP9", "TP36", "TP8"),
    "core-raw": ("TP8", "TP37", "C18"),
    "raw-ramp": ("C18", "TP39", "TP10"),
}
MAX_V = {"TP9": 1.89, "TP8": 1.155, "C18": 2.625, "TP10": 2.625}
MIN_V = {"TP9": 1.8, "TP8": 1.045, "C18": 2.375, "TP10": 2.375}
RISE = {
    "X7R": dict(TP9=171, TP8=561, C18=318, TP10=1362),
    "X5R": dict(TP9=201, TP8=561, C18=509, TP10=1362),
}


def instrument(r, dr, dm):
    """mOhm and mV. Distinguish the upper limit from a reading and the
    largest possible reading-based upper limit given a true input current."""
    if not all(math.isfinite(v) and v > 0 for v in (r, dr, dm)) or r <= dr:
        raise ValueError("Calibrate R7 and differential voltage")
    return (500 * (r - dr) - 2000 * dm) / (r + dr)


REFERENCE_MA = instrument(10, 0.05, 0.02)


def header(group):
    return ["time_us", "B1_TP8_minus_TP9_mV", *("card_" + k + "_V" for k in GROUP[group])]


def inspect(
    stream,
    summary,
    *,
    profile,
    group,
    shunt_mohm,
    shunt_error_mohm,
    diff_error_mv,
    rail_error_mv,
    edge_error_us,
    current_limit,
    rise_limits=None,
):
    if rise_limits is None:
        rise_limits = RISE[profile]
    if (summary["fixture"], summary["artwork"], summary["release"]) != ("B1.14-M", "D.2", False):
        raise ValueError("Use B1.14-M and the D.2 measurement package")
    row = summary["profiles"][profile][group]
    a, g, b = GROUP[group]
    if row["signals"] != [a, g, b] or current_limit not in ("yes", "no", "unknown"):
        raise ValueError("Check group or current-limit status")
    r, dr, dm, e, dt = shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv / 1000, edge_error_us
    if not all(math.isfinite(t) and t > 0 for t in (r, dr, dm, e, dt)) or dr >= r or e >= 0.05 or dt >= 25:
        raise ValueError("Need calibrated values, errors and a usable time base")
    hold, review = set(), set()
    if current_limit == "yes":
        hold.add("Source in current limit")
    elif current_limit != "no":
        review.add("Verify source limiting log")
    if r + dr > 10.67625:
        review.add("R7 exceeds board path budget")
    if instrument(r, dr, dm) < REFERENCE_MA - 1e-10:
        review.add("Recalculate for actual R7 and measurement errors")
    samples = csv.reader(stream, strict=True)
    if next(samples, None) != header(group):
        raise ValueError("Expected " + ",".join(header(group)))
    ts = []
    waves = {n: [] for n in (a, g, b)}
    peak = -math.inf
    maxgap = 0.0
    for j, cols in enumerate(samples, 2):
        if len(cols) != 5:
            raise ValueError(f"Sample {j}")
        t, mv, *vs = map(float, cols)
        if not all(map(math.isfinite, [t, mv, *vs])) or (ts and t <= ts[-1]):
            raise ValueError(f"Time or voltage at {j}")
        if ts:
            maxgap = max(maxgap, t - ts[-1])
        ts.append(t)
        if mv > peak:
            peak, at = mv, t
        if mv < -dm:
            hold.add("Reverse R7 voltage")
        if t - ts[0] < 100 and (abs(mv) > dm or max(map(abs, vs)) + e > 0.05):
            review.add("No quiet pretrigger")
        for n, v in zip(waves, vs, strict=True):
            waves[n].append(v)
            if v + e > MAX_V.get(n, 3.45) + 1e-10 or v - e < -0.05:
                hold.add(n + " outside bounds")
    if not ts or ts[-1] - ts[0] < 1100:
        raise ValueError("Record cold start through final plateau")
    if maxgap > 1.000001:
        review.add("Sample gap above 1 us")
    if peak <= dm:
        review.add("R7 signal unresolved")
    upper = (max(0, peak) + dm) * 1000 / (r - dr)
    if upper >= 500 - 1e-10:
        hold.add("500 mA including error")
    out = dict(
        profile=profile,
        fixture=summary["fixture"],
        artwork=summary["artwork"],
        group=group,
        release=False,
        R7_peak_upper_mA=upper,
        R7_peak_us=at,
        max_gap_us=maxgap,
        model_current_limit_mA=instrument(r, dr, dm),
        charge_budget_mW=row["charge_mW"],
        rise_lower_us={},
        plateau_V={},
        errors=dict(R7_mohm=r, R7_delta_mohm=dr, R7_delta_mV=dm, rails_mV=rail_error_mv, time_us=dt),
    )

    def early(k, level):
        for i, v in enumerate(waves[k]):
            if v + e >= level:
                return ts[max(0, i - 1)] - dt
        return math.inf

    def settled(k, level):
        for i in range(len(ts) - 1, -1, -1):
            if waves[k][i] - e < level:
                return ts[i + 1] + dt if i + 1 < len(ts) else math.inf
        return ts[0] + dt

    def margin(key, first, last, required):
        gap = last - first
        if not math.isfinite(gap):
            hold.add("Unresolved " + key)
            return
        out[key] = gap
        if gap <= required:
            hold.add(key + " short or reversed")

    start = {}
    stabilised = {}
    for n, v in waves.items():
        tail = [y for t, y in zip(ts, v, strict=True) if t >= ts[-1] - 1000]
        if (
            min(tail) - e < MIN_V.get(n, 1.8 if g == "TP39" else 2.66)
            or max(tail) - min(tail) > 0.020 + 1e-10
        ):
            review.add(n + " unstable or low final voltage")
        high = -math.inf
        for y in v:
            if y < high - 0.020 - 2 * e:
                hold.add(n + " dip or restart")
            high = max(y, high)
        if n == g:
            if settled(g, 1.8 if g == "TP39" else 2.66) > ts[-1] - 1000:
                review.add(g + " too short")
            continue
        top = out["plateau_V"][n] = sum(tail) / len(tail)
        start[n] = early(n, 0.05 * (top - e))
        stabilised[n] = settled(n, 0.98 * (top + e))
        if start[n] < ts[0] + 100 or stabilised[n] > ts[-1] - 1000:
            review.add(n + " insufficient quiet time")
        rise = early(n, 0.90 * (top - e)) - settled(n, 0.10 * (top + e))
        if not math.isfinite(rise) or rise < rise_limits[n] - 1e-8:
            hold.add(n + " short or missing rise")
        if math.isfinite(rise):
            out["rise_lower_us"][n] = rise
    en = early(g, 0.35 if g == "TP39" else 0.4)
    margin("gap_98_to_5_us", stabilised[a], start[b], 0)
    margin("before_gate_us", stabilised[a], en, 0)
    margin("gate_to_rise_us", settled(g, 0.8 if g == "TP39" else 2.66), min(early(b, 0.050), start[b]), 0)
    if out.get("before_gate_us", 0) < row["estimated_gap_us"]:
        review.add("Less settling than timing example")
    if g in ("TP36", "TP37"):
        level, delay = (1.72032, 781) if g == "TP36" else (1.057330, 790)
        margin("monitor_us", settled(a, level), en, 0)
        if out.get("monitor_us", 0) < delay:
            review.add("Short monitor qualification")
    # At ends of common 50 us windows, use the two positive rail increments.
    # A downward step on the older rail cannot pay for the charge of the newer one.
    left = 0
    worst = -1.0
    fastest = {a: 0.0, b: 0.0}
    for j, t in enumerate(ts):
        if t - ts[0] < 50:
            continue
        while t - ts[left + 1] >= 50:
            left += 1
        span = t - ts[left] - 2 * dt
        steps = [max(0, waves[n][j] - waves[n][left] + 2 * e) for n in (a, b)]
        for n, dv in zip((a, b), steps, strict=True):
            fastest[n] = max(fastest[n], 1000 * dv / span)
        if t < en:
            continue
        watts = [1200 * c * v * MAX_V[n] / span for c, v, n in zip(row["uF"], steps, (a, b), strict=True)]
        if sum(watts) > worst:
            worst = sum(watts)
            out.update(
                worst_window_us=[ts[left], t], charge_mW=worst, components_mW=dict(zip((a, b), watts))
            )
    out["slope_V_ms"] = fastest
    for n, v in fastest.items():
        if v > min(10, 800 * MAX_V[n] / rise_limits[n]):
            review.add(n + " local rise above plan")
    if worst < 0 or worst >= row["charge_mW"]:
        review.add("Joint charge unresolved or beyond model")
    return dict(
        out,
        hold=sorted(hold),
        review=sorted(review),
        result="HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_PAIR",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=RISE)
    parser.add_argument("group", choices=GROUP)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--current-limit", choices=["yes", "no", "unknown"], required=True)
    for flag in ("shunt-mohm", "shunt-error-mohm", "diff-error-mv", "rail-error-mv", "edge-error-us"):
        parser.add_argument("--" + flag, type=float, required=True)
    args = vars(parser.parse_args())
    try:
        file = args.pop("capture")
        with file.open(encoding="utf-8-sig", newline="") as f:
            out = inspect(f, json.loads(Path(__file__).with_name("charge.json").read_bytes()), **args)
        print(json.dumps(dict(out, record=file.name), indent=2, allow_nan=False))
        sys.exit({"HOLD": 2, "REVIEW": 1, "WITHIN_SAMPLED_PAIR": 0}[out["result"]])
    except (ValueError, OSError, csv.Error, KeyError) as exc:
        parser.error(str(exc))
