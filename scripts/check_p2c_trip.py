"""Evaluate one P2C hot-inhibit cycle on powered B1.13 with no PCIe host. Python 3.10+."""

import argparse
import csv
import json
import math
from pathlib import Path

COLS = ("time_us", "TP7_V", "R178_1_V", "R177_1_V", "TP35_V", "TP9_V", "bench_TP2_V", "bench_R7_mV")
LIMITS = {"COOL": (0.4, 0.505), "EN": (0.4, 1.0), "IO": (0.05, 1.8)}
# These are acquisition windows. They are not maximum delays guaranteed by the ICs.
PRE, HOLD, POST = 2000, 15000, 5000


def cycle(stream, *, profile, rail_error_mv, edge_error_us, shunt_mohm, shunt_error_mohm, diff_error_mv):
    if profile not in ("57k6", "71k5"):
        raise ValueError("Use P2C, C144 100 pF and R173 57k6 or 71k5")
    if (
        not all(
            math.isfinite(x) and x > 0
            for x in (rail_error_mv, edge_error_us, shunt_mohm, shunt_error_mohm, diff_error_mv)
        )
        or shunt_error_mohm >= shunt_mohm
    ):
        raise ValueError("Supply positive finite instrument errors and a calibrated shunt")
    e, dt = rail_error_mv * 0.001, edge_error_us
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != list(COLS):
        raise ValueError("Expected " + ",".join(COLS))
    samples = []
    stop, review = set(), set()
    for i, row in enumerate(rows, 2):
        if len(row) != len(COLS):
            raise ValueError(f"Invalid channel count at line {i}")
        t, vin, cool, warm, en, io, reset, mv = values = tuple(map(float, row))
        if not all(map(math.isfinite, values)) or (samples and t <= samples[-1][0]):
            raise ValueError(f"Invalid sample or time at line {i}")
        if samples and t - samples[-1][0] > 1.000001:
            review.add("Sampling gap exceeds 1 us")
        if vin - e < 2.84 or vin + e > 3.39:
            stop.add("TP7 outside powered operating window")
        if warm - e < 1.4:
            stop.add("WARM not continuously HIGH")
        if reset + e > 0.8:
            stop.add("B1.13 PERST# not held LOW")
        if (
            min(cool, warm, en, io, reset) - e < -0.05
            or io + e > 1.89
            or max(cool, warm, en) + 2 * e > vin + 0.1
        ):
            stop.add("Signal outside voltage screen")
        if mv < -diff_error_mv:
            stop.add("Possible backfeed at R7")
        samples.append(values)
    if len(samples) < 3:
        raise ValueError("Missing cycle samples")
    ts, volts, cools, _, ens, ios, _, current = zip(*samples, strict=True)
    peak = (max(0, max(current)) + diff_error_mv) * 1000 / (shunt_mohm - shunt_error_mohm)
    if not math.isfinite(peak) or not math.isfinite(ts[-1] - ts[0]):
        raise ValueError("Out of range")
    if peak >= 500 - 1e-10:
        stop.add("R7 reaches 500 mA with uncertainty")
    if (0.5 * (shunt_mohm - shunt_error_mohm) - diff_error_mv) / shunt_mohm < 0.4955 - 1e-10:
        review.add("R7 uncertainty exceeds design comparison")
    if max(current) <= diff_error_mv:
        review.add("No resolved R7 current")
    report = {
        "fixture": "B1.13",
        "population": "P2C",
        "R173": profile,
        "peak_upper_mA": peak,
        "TP7_min_V": min(volts) - e,
        "edges_us": {},
    }

    def edges(signal, name):
        low, high = LIMITS[name]

        def state(v):
            if v + e <= low:
                return -1
            return 1 if v - e >= high else 0

        states = [state(v) for v in signal]
        resolved = [j for j, x in enumerate(states) if x == -1]
        if not resolved:
            stop.add(name + " never reached a resolved LOW")
            return None
        first, last = resolved[0], resolved[-1]
        if states[0] != 1 or states[-1] != 1:
            stop.add(name + " missing active state before or after trip")
            return None
        if any(v == 1 for v in states[first : last + 1]):
            stop.add(name + " reasserted inside the off interval")
        if any(v == 0 for v in states[first : last + 1]):
            review.add(name + " ambiguous inside the off interval")
        down = max(j for j in range(first) if states[j] == 1)
        up = next(j for j in range(last + 1, len(states)) if states[j] == 1)
        if any(v != 1 for v in states[: down + 1] + states[up:]):
            review.add(name + " extra or unresolved edge")
        pre = ts[down] - ts[0] - 2 * dt
        post = ts[-1] - ts[up] - 2 * dt
        hold = ts[last] - ts[first] - 2 * dt
        if pre < PRE or post < POST or hold < HOLD:
            review.add(name + " insufficient pretrigger, hold or recovery")
        if name == "IO":
            for end in (
                [v for t, v in zip(ts, signal, strict=True) if t <= ts[0] + PRE],
                [v for t, v in zip(ts, signal, strict=True) if t >= ts[-1] - POST],
            ):
                if max(end) - min(end) > 0.02:
                    review.add("IO plateau varies over 20 mV")
            for section in (reversed(signal[: first + 1]), signal[last:]):
                peak_v = -math.inf
                for v in section:
                    if v < peak_v - 0.020 - 2 * e:
                        stop.add("IO ramp reverses")
                    peak_v = max(v, peak_v)
        result = {
            "fall": [ts[down] - dt, ts[first] + dt],
            "rise": [ts[last] - dt, ts[up] + dt],
            "low_min": hold,
        }
        report["edges_us"][name] = result
        return result

    results = [edges(sig, k) for sig, k in ((cools, "COOL"), (ens, "EN"), (ios, "IO"))]
    if all(results):
        for direction in ("fall", "rise"):
            for j, tag in enumerate(("COOL_to_EN", "EN_to_IO")):
                a, b = results[j][direction], results[j + 1][direction]
                interval = [b[0] - a[1], b[1] - a[0]]
                report[tag + "_" + direction + "_us"] = interval
                if interval[1] < 0:
                    stop.add(tag + " " + direction + " reversed")
                elif interval[0] <= 0:
                    review.add(tag + " " + direction + " order unresolved")
        start = max(item["fall"][1] for item in results)
        end = min(item["rise"][0] for item in results)
        report["common_low_min_us"] = end - start
        if end - start < HOLD:
            review.add("Less than 15 ms of simultaneous inhibit")
        if report["COOL_to_EN_rise_us"][0] < 1067.605:
            review.add("U44 recovery earlier than discharged C171 estimate")
    return {
        **report,
        "hold": sorted(stop),
        "review": sorted(review),
        "result": "HOLD" if stop else "REVIEW" if review else "WITHIN_SAMPLED_CYCLE",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("--profile", choices=("57k6", "71k5"), required=True)
    for flag in ("rail-error-mv", "edge-error-us", "shunt-mohm", "shunt-error-mohm", "diff-error-mv"):
        p.add_argument("--" + flag, type=float, required=True)
    opts = vars(p.parse_args())
    try:
        with opts.pop("csv").open(newline="", encoding="utf-8-sig") as stream:
            r = cycle(stream, **opts)
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        p.error(str(exc))
    print(json.dumps(r, indent=2, allow_nan=False))
    raise SystemExit(2 if r["hold"] else int(bool(r["review"])))
