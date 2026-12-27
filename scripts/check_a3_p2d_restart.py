"""P2D Rev A3, 57k6/100p/10n+15M, B1.13 Mini. One host-free capture per run."""

import argparse
import csv
import json
import math
from pathlib import Path

HEADER = ["time_us", "R7_mV", "JP1_V", "C18_V", "PG_AUX_V", "ON_V", "TP10_V"]
MAXIMUM = (3.378425, 2.625, 1.89, 3.45, 2.625)
MINIMUM = (3.361575, 2.375, 1.48, 1.8, 2.375)


def decay():
    """Passive bound with a constant opposing leakage source. No IC discharge credit."""
    rmin = 15 * 0.95 * (1 - 65 * 0.0002)
    rmax = 15 * 1.05 * (1 + 65 * 0.0002)
    cmax = 10 * 1.05 * (1 + 65 * 0.000030) + 0.010
    tau_ms = rmax * cmax
    cases = {}
    for leak in (0, 1, 5, 10):
        floor = rmax * leak / 1000
        t = None if floor >= 0.1 else tau_ms * math.log((15 - floor) / (0.1 - floor))
        cases[str(leak)] = {
            "floor_V": floor,
            "ms_to_100mV": t,
            "at_ms_mV": {
                str(ms): 1000 * (floor + (15 - floor) * math.exp(-ms / tau_ms))
                for ms in (100, 500, 1000, 1200, 1500)
            },
        }
    return {
        "rmin_Mohm": rmin,
        "rmax_Mohm": rmax,
        "cmax_nF": cmax,
        "tau_ms": tau_ms,
        "parallel_10M_min_Mohm": 1 / (1 / rmin + 0.1),
        "max_uA_15V": 15 / rmin,
        "max_uW_15V": 225 / rmin,
        "cases_nA": cases,
        "assumed_target_V": 0.10,
        "assumed_start_V": 15,
    }


def inspect(stream, *, shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv, edge_error_us):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Expected " + ",".join(HEADER))
    r, dr, dm, e, dt = shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv / 1000, edge_error_us
    if not all(math.isfinite(x) and x > 0 for x in (r, dr, dm, e, dt)) or dr >= r or e >= 0.05:
        raise ValueError("Positive calibrated uncertainties and shunt required")
    hold, review = set(), set()
    if (0.5 * (r - dr) - dm) / r < 0.4955 - 1e-10:
        review.add("R7 uncertainty too large")
    first = last = quiet = None
    stage = "pre"
    pk = -math.inf
    partial = 0
    new = []
    quiet_us = None
    source_valid = False
    first_rise = False
    re_r7 = -math.inf
    first_r7 = -math.inf
    falling = False
    previous_out = 0
    for i, row in enumerate(rows, 2):
        if len(row) != 7:
            raise ValueError(f"Bad columns at {i}")
        t, mv, *v = map(float, row)
        if not all(map(math.isfinite, (t, mv, *v))) or (last is not None and t <= last):
            raise ValueError(f"Invalid time or value at {i}")
        if first is None:
            first = t
        if last is not None and t - last > 1.000001:
            review.add("Sample gap above 1 us")
        last = t
        pk = max(mv, pk)
        if mv < -dm:
            hold.add("Reverse current at R7")
        for k, x, limit in zip(HEADER[2:], v, MAXIMUM):
            if x + e > limit or x - e < -0.05:
                hold.add(k + " outside voltage limit")
        low = all(abs(x) + e <= 0.05 for x in v) and abs(mv) <= dm
        if stage == "pre":
            if low:
                continue
            if t - first < 101 + 2 * dt:
                review.add("No quiet initial baseline")
            stage = "abort"
        if stage == "abort":
            first_r7 = max(first_r7, mv)
            if v[0] - e >= MINIMUM[0] and v[2] - e >= 0.505:
                source_valid = True
            if source_valid and v[3] - e >= 0.8 and v[1] - e >= 2.375 and v[-1] - e >= 0.25:
                first_rise = True
            if partial > v[-1] + 0.02 + 2 * e:
                falling = True
            if v[-1] - e >= 0.05 and not falling and (v[3] + e < 0.8 or v[1] + e < 2.375):
                hold.add("First ramp before valid RAW or ON")
            if falling and v[-1] > previous_out + 0.02 + 2 * e:
                hold.add("First ramp rebounded")
            if not falling or v[-1] < previous_out:
                previous_out = v[-1]
            partial = max(partial, v[-1])
            if low:
                if not first_rise or not source_valid or partial - e < 0.25 or partial + e > 2.10:
                    hold.add("Expected interrupted U46 ramp with ON and partial output")
                quiet = t
                prefix = (t, *v)
                stage = "off"
            continue
        if stage == "off":
            if low:
                prefix = (t, *v)
                continue
            quiet_us = prefix[0] - quiet - 2 * dt
            if quiet_us < 1200000:
                review.add("Less than 1.2 s observed quiet time")
            if t - quiet < 102 + 2 * dt:
                raise ValueError("No resolved off interval")
            new = [prefix]
            stage = "restart"
        if stage == "restart":
            if low:
                hold.add("Multiple restarts")
            re_r7 = max(re_r7, mv)
            new.append((t, *v))
    if stage != "restart" or new[-1][0] - new[1][0] < 1100:
        raise ValueError("Need an interrupted rise, off interval and complete restart")
    peak = (max(pk, 0) + dm) * 1000 / (r - dr)
    if peak >= 500 - 1e-10:
        hold.add("R7 reaches 500 mA")
    if min(first_r7, re_r7) <= dm:
        review.add("Unresolved R7 current on at least one rise")
    ts, *signals = zip(*new)

    def crossing(k, level, early):
        values = signals[k]
        if early:
            for i, x in enumerate(values):
                if x + e >= level:
                    return ts[max(i - 1, 0)] - dt
        else:
            for i in range(len(values) - 1, -1, -1):
                if values[i] - e < level:
                    return ts[i + 1] + dt if i + 1 < len(ts) else math.inf
        return math.nan

    tops = []
    for k, values in enumerate(signals):
        tail = [x for x, t in zip(values, ts) if t >= ts[-1] - 1000]
        top = sum(tail) / len(tail)
        tops.append(top)
        if min(tail) - e < MINIMUM[k] or max(tail) - min(tail) > 0.02:
            hold.add(HEADER[k + 2] + " missing stable last millisecond")
        high = 0
        for x in values:
            if x < high - 0.020 - 2 * e:
                hold.add(HEADER[k + 2] + " dip during restart")
            high = max(high, x)
        if not crossing(k, 0.98 * (top + e), False) <= ts[-1] - 1000:
            review.add(HEADER[k + 2] + " unresolved 98% plateau")
    delays = {}

    def guard(name, a, b, minimum):
        gap = b - a
        if math.isfinite(gap):
            delays[name] = gap
        if not math.isfinite(gap) or gap <= minimum:
            hold.add(name + " early or unresolved")

    enable = crossing(3, 0.35, True)
    guard("PG_to_ON", crossing(2, 0.505, False), enable, 628.067)
    guard("RAW98_to_ON", crossing(1, 0.98 * (tops[1] + e), False), enable, 0)
    if delays.get("RAW98_to_ON", 0) < 489.51:
        review.add("RAW settling margin low")
    guard("ON_to_TP10", crossing(3, 0.8, False), crossing(4, 0.05, True), 0)
    guard("JP1_to_RAW", crossing(0, MINIMUM[0], False), crossing(1, 0.05, True), 0)
    min_rises = {0: 500, 1: 311, 4: 1238}
    slopes = {i: 0 for i in min_rises}
    for k, limit in min_rises.items():
        guard(
            HEADER[k + 2] + "_10_90",
            crossing(k, 0.1 * (tops[k] + e), False),
            crossing(k, 0.9 * (tops[k] - e), True),
            limit,
        )
    left = 0
    joint = 0
    for i, t in enumerate(ts):
        if t - ts[0] < 50:
            continue
        while t - ts[left + 1] >= 50:
            left += 1
        span = t - ts[left] - 2 * dt
        if span <= 0:
            raise ValueError("Timing error too large")

        def delta(k, i=i, left=left):
            return max(0, signals[k][i] - signals[k][left] + 2 * e)

        for k, current in slopes.items():
            slopes[k] = max(current, 1000 * delta(k) / span)
        if t >= enable:
            joint = max(joint, 1200 * (20 * delta(1) + 20.6 * delta(4)) / span)
    if joint > 41.93:
        review.add("Joint charge screen above 41.93 mA")
    for k, m in min_rises.items():
        if slopes[k] > 800 * (3.3835 if k == 0 else 2.625) / m:
            review.add(HEADER[k + 2] + " local slew above plan")
    return {
        "revision": "R4.10-P2D",
        "fixture": "B1.13",
        "release": False,
        "scope": "single restart only",
        "result": "HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_RESTART",
        "hold": sorted(hold),
        "review": sorted(review),
        "peak_upper_mA": peak,
        "quiet_lower_us": quiet_us,
        "first_partial_peak_V": partial,
        "delays_lower_us": delays,
        "joint_upper_mA": joint,
        "slopes_V_ms": {HEADER[k + 2]: value for k, value in slopes.items()},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    for k in ("shunt-mohm", "shunt-error-mohm", "diff-error-mv", "rail-error-mv", "edge-error-us"):
        p.add_argument("--" + k, required=True, type=float)
    opts = vars(p.parse_args())
    with opts.pop("capture").open("r", encoding="utf-8-sig", newline="") as f:
        report = inspect(f, **opts)
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit({"HOLD": 2, "REVIEW": 1, "WITHIN_SAMPLED_RESTART": 0}[report["result"]])
