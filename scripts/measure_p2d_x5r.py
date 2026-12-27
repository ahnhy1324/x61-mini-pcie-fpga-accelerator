"""B1.14-M and P2D-X5R. Synchronized, calibrated cold-start records only."""

import argparse
import csv
import json
import math
from pathlib import Path

from check_b1_14_cold import FIELDS, assess

PROFILE = {"population": "P2D-X5R", "C147_pF": "820", "C144_pF": "100", "R173_kohm": "57.6"}
RISE = {"TP9": 198, "TP8": 545, "C18": 497, "TP10": 1238}
TIMES = [
    "TP7_2V694_ms",
    "R177_1_1V4_ms",
    "R178_1_505mV_ms",
    "TP35_400mV_ms",
    "TP35_1V_ms",
    "TP39_350mV_ms",
    "TP39_800mV_ms",
]
COLUMNS = [*PROFILE.keys(), *TIMES, *[k for k in FIELDS if k not in PROFILE]]
RAW = ["time_us", "R7_mV", "C18_V", "PG_AUX_V", "ON_V", "TP10_V"]
RESTART = ["time_us", "R7_mV", "JP1_V", "C18_X5R_V", "PG_AUX_V", "ON_V", "TP10_V"]
JOINT_MA = 41.93


def cold(row):
    if set(row) != set(COLUMNS) or None in row.values() or any(row[k] != v for k, v in PROFILE.items()):
        raise ValueError("Use the P2D-X5R cold template, C147 820 pF, C144 100 pF and R173 57.6k")
    result = assess({k: row[k] for k in FIELDS})
    result.update(PROFILE)
    hold, review = result["hold"], result["review"]
    for name, limit in RISE.items():
        if result["rise_min_us"].get(name, math.inf) < limit - 1e-8:
            msg = "charge ramp faster than plan " + name
            if msg not in hold:
                hold.append(msg)
    for name in TIMES:
        if not row[name]:
            review.append("missing " + name)
        elif not math.isfinite(float(row[name])) or float(row[name]) < 0:
            raise ValueError(name)
    limits = result["qualification_min_us"] = {}
    for a, b, lo in [
        ("TP7_2V694_ms", "TP35_400mV_ms", 2333.37888),
        ("R177_1_1V4_ms", "TP35_400mV_ms", 1067.605),
        ("R178_1_505mV_ms", "TP35_400mV_ms", 1067.605),
        ("TP35_400mV_ms", "TP35_1V_ms", 0),
        ("TP35_1V_ms", "TP9_5_ms", 0),
        ("C18_98_ms", "TP39_350mV_ms", 0),
        ("TP39_350mV_ms", "TP39_800mV_ms", 0),
        ("TP39_800mV_ms", "TP10_5_ms", 0),
    ]:
        if not all(row[k] for k in (a, b, "edge_error_us")):
            continue
        lower = 1000 * (float(row[b]) - float(row[a])) - 2 * float(row["edge_error_us"])
        key = a + " to " + b
        limits[key] = lower
        if lower <= 0 and lo:
            hold.append("early or unresolved " + key)
        elif lower <= 0 and (a, b) in ((TIMES[3], TIMES[4]), (TIMES[5], TIMES[6])):
            if float(row[b]) < float(row[a]):
                hold.append("reversed edge " + key)
            else:
                review.append("resolve edge timing " + key)
        elif lower <= 0:
            hold.append("early or unresolved " + key)
        elif lower < lo:
            review.append("short qualification " + key)
    if all(row[k] for k in ("TP39_350mV_ms", "TP10_98_ms", "edge_error_us")):
        delay = float(row["TP10_98_ms"]) - float(row["TP39_350mV_ms"]) + 0.002 * float(row["edge_error_us"])
        result["ON_to_98_upper_ms"] = delay
        if delay >= 17.536:
            review.append("U46 reaches 98% beyond example full-rise budget")
    result["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return result


def handoff(stream, *, shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv, edge_error_us):
    """C18 and TP10 charge, bounded on each common 50 us window. One start at a time."""
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != RAW:
        raise ValueError("Expected " + ",".join(RAW))
    r, dr, dm, e, dt = shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv / 1000, edge_error_us
    if not all(math.isfinite(x) and x > 0 for x in (r, dr, dm, e, dt)) or dr >= r or e >= 0.05 or dt >= 25:
        raise ValueError("Calibration")
    review, hold = set(), set()
    ts = []
    signals = [[] for _ in RAW[2:]]
    peak = -math.inf
    for index, row in enumerate(rows, 2):
        if len(row) != len(RAW):
            raise ValueError(f"Bad columns at {index}")
        t, mv, *v = map(float, row)
        if not all(math.isfinite(x) for x in [t, mv, *v]) or (ts and ts[-1] >= t):
            raise ValueError(index)
        if ts and t - ts[-1] > 1.000001:
            review.add("Sampling gap above 1 us")
        ts.append(t)
        peak = max(mv, peak)
        if mv < -dm:
            hold.add("Reverse current")
        if t - ts[0] < 100 and (abs(mv) > dm or max(map(abs, v)) + e > 0.05):
            review.add("No quiet pretrigger")
        for k, x in enumerate(v):
            if x + e > (2.625, 1.89, 3.45, 2.625)[k] or x - e < -0.05:
                hold.add(RAW[k + 2] + " voltage")
            signals[k].append(x)
    if not ts or ts[-1] - ts[0] < 1100:
        raise ValueError("Missing pretrigger or final plateau")
    upper = (max(0, peak) + dm) * 1000 / (r - dr)
    if peak <= dm:
        review.add("Unresolved R7 current")
    if (0.5 * (r - dr) - dm) / r < 0.4955 - 1e-10:
        review.add("R7 uncertainty too large")
    if upper >= 500 - 1e-10:
        hold.add("R7 at or above 500 mA")

    def early(k, v):
        return next((ts[max(i - 1, 0)] - dt for i, x in enumerate(signals[k]) if x + e >= v), -math.inf)

    def late(k, v):
        for i in range(len(ts) - 1, -1, -1):
            if signals[k][i] - e < v:
                return ts[i + 1] + dt if i + 1 < len(ts) else math.inf
        return ts[0] + dt

    tops = []
    for k, v in enumerate(signals):
        tail = [x for t, x in zip(ts, v) if t >= ts[-1] - 1000]
        top = sum(tail) / len(tail)
        tops.append(top)
        if min(tail) - e < (2.375, 1.48, 1.8, 2.375)[k] or max(tail) - min(tail) > 0.02:
            hold.add(RAW[k + 2] + " unstable plateau")
        high = 0
        for x in v:
            if x < high - 0.02 - 2 * e:
                hold.add(RAW[k + 2] + " dip")
            high = max(high, x)
    enable = early(2, 0.35)
    checks = {}
    for name, gap, limit in [
        ("PG_to_ON", enable - late(1, 0.505), 628.067),
        ("C18_to_ON", enable - late(0, 0.98 * (tops[0] + e)), 0),
        ("ON_to_TP10", early(3, 0.05) - late(2, 0.8), 0),
        ("C18_rise", early(0, 0.9 * (tops[0] - e)) - late(0, 0.1 * (tops[0] + e)), RISE["C18"]),
        ("TP10_rise", early(3, 0.9 * (tops[3] - e)) - late(3, 0.1 * (tops[3] + e)), RISE["TP10"]),
    ]:
        if not math.isfinite(gap) or gap <= limit:
            hold.add(name + " early or unresolved")
        if math.isfinite(gap):
            checks[name] = gap
    if checks.get("C18_to_ON", 0) < 430.299:
        review.add("C18 settling margin low")
    worst = 0
    left = 0
    when = None
    for i, t in enumerate(ts):
        if t - ts[0] < 50:
            continue
        while t - ts[left + 1] >= 50:
            left += 1
        span = t - ts[left] - 2 * dt
        a, b = [1000 * max(0, signals[k][i] - signals[k][left] + 2 * e) / span for k in (0, 3)]
        if a > 2100 / RISE["C18"] or b > 2100 / RISE["TP10"]:
            review.add("Local slope above plan")
        if t >= enable:
            joint = 1.2 * (32 * a + 20.6 * b)
            if joint > worst:
                worst, when = joint, [ts[left], t]
    if when is None or worst > JOINT_MA:
        review.add("Joint charge outside plan")
    return dict(
        PROFILE,
        fixture="B1.14-M",
        release=False,
        hold=sorted(hold),
        review=sorted(review),
        peak_upper_mA=upper,
        delays_lower_us=checks,
        joint_upper_mA=worst,
        worst_window_us=when,
        result="HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_GROUP",
    )


def run(opts):
    mode = opts.pop("mode")
    with opts.pop("capture").open(encoding="utf-8-sig", newline="") as stream:
        if mode == "cold":
            data = csv.DictReader(stream, strict=True)
            if data.fieldnames != COLUMNS:
                raise ValueError("Use P2D-X5R-cold.csv")
            rows = [cold(row) for row in data]
            if not rows or len({v["record"] for v in rows}) != len(rows):
                raise ValueError("Use distinct scope records")
            return rows
        if not all(opts.values()):
            raise ValueError("Include shunt and instrument errors")
        if mode == "handoff":
            return [handoff(stream, **opts)]
        from restart_x5r import inspect

        return [inspect(stream, **opts)]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["cold", "handoff", "restart"])
    cli.add_argument("capture", type=Path)
    for k in ("shunt-mohm", "shunt-error-mohm", "diff-error-mv", "rail-error-mv", "edge-error-us"):
        cli.add_argument("--" + k, type=float)
    try:
        rows = run(vars(cli.parse_args()))
    except (ValueError, OSError, csv.Error) as exc:
        cli.error(str(exc))
    print(json.dumps(rows, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in rows) else int(any(r["review"] for r in rows)))
