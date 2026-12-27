"""P2 cold-start waveforms on B1.12 and B1.13 Mini. Standard library, one synchronized group at a time."""

import argparse
import csv
import json
import math
from pathlib import Path

# Each acquisition uses a Kelvin differential R7 channel plus three or four local voltages.
# Independently triggered acquisitions never share event timestamps.
GROUPS = {
    "input": ("JP1", "TP33", "TP7"),
    "io": ("TP7", "TP35", "TP9"),
    "core": ("TP9", "TP36", "TP8"),
    "direct": ("TP8", "TP37", "C18"),
    "serdes": ("C25", "TP37", "C18"),
    "rx": ("C26", "TP37", "C18"),
    "tx": ("C27", "TP37", "C18"),
    "gate": ("C18", "PG_AUX", "ON"),
    "handoff": ("C18", "PG_AUX", "ON", "TP10"),
    "split": ("C18", "ON", "TP10"),
    "analog": ("C25", "C24", "TP1"),
    "aux_pair": ("C23", "C24", "TP38"),
    "program": ("TP38", "TP5", "TP1"),
    "boot": ("TP1", "INIT_N", "DONE"),
}
META = [
    "revision",
    "fixture",
    "board",
    "C144_pF",
    "group",
    "record",
    "waveform",
    "R7_mohm",
    "R7_error_mohm",
    "differential_error_mV",
    "rail_error_mV",
    "edge_error_us",
]
WINDOW = {
    "JP1": (3.361575, 3.378425),
    "TP33": (3, 3.45),
    "TP7": (2.84, 3.39),
    "TP9": (1.8, 1.89),
    **dict.fromkeys(("TP8", "C25", "C26", "C27"), (1.045, 1.155)),
    **dict.fromkeys(("C18", "TP10", "C23", "C24"), (2.375, 2.625)),
    **dict.fromkeys(("TP1", "INIT_N", "DONE", "PG_AUX"), (1.48, 1.89)),
    **dict.fromkeys(("TP35", "TP36", "TP37", "TP38", "TP5", "ON"), (1.8, 3.45)),
}
# The phase-current calculation uses fixed upper voltages. Test slope separately
# over >=50 us sections, since the whole ramp can hide a steep local section.
SLOPE = {
    "JP1": 0.8 * 3.3835 / 0.50,
    "TP33": 0.8 * 3.3835 / 0.65,
    "TP7": 8.221447597098383,
    "TP9": 0.8 * 1.89 / 0.169,
    "TP8": 0.8 * 1.155 / 0.548,
    "C18": 0.8 * 2.625 / 0.311,
    "TP10": 0.8 * 2.625 / 1.238,
}
# 10-90% at the locally measured plateau and the pessimistic 3.361575 V corner.
MIN_US = {"JP1": 500, "TP33": 650, "TP9": 169, "TP8": 548, "C18": 311, "TP10": 1238}
X6S_META = ["population", *META]
X6S_MIN_US = dict(MIN_US, TP9=222, C18=497)
X6S_SLOPE = dict(SLOPE, TP9=0.8 * 1.89 / 0.222, C18=0.8 * 2.625 / 0.497)
# Round down the limiting U46 incremental current at the controlled B1.13 supply corner.
JOINT_MA = 41.93
SENSORS = {
    "direct": ("TP8", 1.057331),
    "serdes": ("C25", 1.051651),
    "rx": ("C26", 1.052454),
    "tx": ("C27", 1.051651),
}


def header(group):
    return ["time_us", "R7_mV", *(k + "_V" for k in GROUPS[group])]


def inspect(row, stream, *, x6s=False):
    fields, slopes, minima = (X6S_META, X6S_SLOPE, X6S_MIN_US) if x6s else (META, SLOPE, MIN_US)
    if x6s and (
        row.get("population") != "P2C-X6S" or row.get("fixture") != "B1.13" or row.get("C144_pF") != "100"
    ):
        raise ValueError("Use P2C-X6S only with B1.13 and C144 100 pF")
    if set(row) != set(fields) or any(not v or not v.strip() for v in row.values()):
        raise ValueError("Incomplete P2 measurement metadata")
    g = row["group"]
    pf = row["C144_pF"]
    if (
        row["revision"] != "R4.10-P2C"
        or row["fixture"] not in ("B1.12", "B1.13")
        or pf not in ("100", "68")
        or g not in GROUPS
    ):
        raise ValueError("Use B1.12 or B1.13, R4.10-P2C and either 100 or 68 pF")
    r, dr, dm, err, dt = (float(row[k]) for k in META[-5:])
    if not all(math.isfinite(x) and x > 0 for x in (r, dr, dm, err, dt)) or dr >= r:
        raise ValueError("Use positive calibrated values and uncertainties")
    err /= 1000
    traces = {k: [] for k in GROUPS[g]}
    samples = csv.reader(stream, strict=True)
    if next(samples, None) != header(g):
        raise ValueError("Expected columns " + ",".join(header(g)))
    ts = []
    peak = -math.inf
    issues = set()
    stop = set()
    for i, raw in enumerate(samples, 2):
        if len(raw) != 2 + len(GROUPS[g]):
            raise ValueError(f"Invalid sample columns at {i}")
        t, mv, *v = map(float, raw)
        if not all(map(math.isfinite, [t, mv, *v])) or (ts and t <= ts[-1]):
            raise ValueError(f"Invalid time or value at {i}")
        if ts and t - ts[-1] > 1.000001:
            issues.add("Sampling gap exceeds 1 us")
        ts.append(t)
        if mv > peak:
            peak, peak_time = mv, t
        if mv < -dm:
            stop.add("Reverse R7 current")
        for k, x in zip(traces, v, strict=True):
            traces[k].append(x)
            if x + err > WINDOW[k][1] + 1e-10 or x - err < -0.05:
                stop.add(k + " outside supply window")
        if t - ts[0] < 100 and (abs(mv) > dm or any(abs(x) + err > 0.05 for x in v)):
            issues.add("Pretrigger not quiet")
    if len(ts) < 2 or ts[-1] - ts[0] < 1100:
        raise ValueError("Need cold-start pretrigger and settled tail")
    upper = (max(0, peak) + dm) * 1000 / (r - dr)
    if upper >= 500 - 1e-10:
        stop.add("R7 reaches 500 mA with uncertainty")
    if peak <= dm:
        issues.add("No resolved R7 current")
    if (0.5 * (r - dr) - dm) / r < 0.4955 - 1e-10:
        issues.add("R7 uncertainty exceeds design comparison")
    report = {
        "population": "P2C-X6S" if x6s else "P2C",
        "fixture": row["fixture"],
        "group": g,
        "scope_record": row["record"],
        "C144_pF": pf,
        "peak_us": peak_time,
        "peak_upper_mA": upper,
        "rise_min_us": {},
        "slope_upper_V_ms": {},
        "separation_min_us": {},
    }
    events = {}

    def cross(k, limit, early):
        if early:
            # First possibly high sample could already have crossed after the previous sample.
            for j, x in enumerate(traces[k]):
                if x + err >= limit:
                    return ts[max(0, j - 1)] - dt
        else:
            # Last sample not demonstrably above the threshold. A second excursion
            # invalidates any apparent early settling.
            for j in range(len(ts) - 1, -1, -1):
                if traces[k][j] - err < limit:
                    return ts[j + 1] + dt if j + 1 < len(ts) else math.inf
            return ts[0] + dt
        return -math.inf

    for k, v in traces.items():
        # Reference final level over the final millisecond. Reject short or unstable captures.
        tail = [x for t, x in zip(ts, v) if t >= ts[-1] - 1000]
        if min(tail) - err < WINDOW[k][0] or max(tail) - min(tail) > 0.02:
            issues.add(k + " missing stable final millisecond")
        top = sum(tail) / len(tail)
        if top <= WINDOW[k][0] * 0.90:
            stop.add(k + " never settled")
            continue
        onset = cross(k, 0.05, True)
        late98 = cross(k, 0.98 * (top + err), False)
        if not math.isfinite(late98) or late98 > ts[-1] - 1000:
            issues.add(k + " unresolved 98% plateau")
        if onset < ts[0] + 100:
            issues.add(k + " early or prebiased")
        events[k] = onset, late98
        high = 0
        for x in v:
            if x < high - 0.020 - 2 * err:
                stop.add(k + " falling or restarted")
            high = max(high, x)
        if k in slopes:
            left = 0
            steepest = 0
            for j, t in enumerate(ts):
                if t - ts[0] < 50:
                    continue
                while t - ts[left + 1] >= 50:
                    left += 1
                elapsed = t - ts[left] - 2 * dt
                if elapsed <= 0:
                    issues.add("Time uncertainty too high to assess local slope")
                    break
                steepest = max(steepest, 1000 * (v[j] - v[left] + 2 * err) / elapsed)
            report["slope_upper_V_ms"][k] = steepest
            if steepest > slopes[k]:
                issues.add(k + " locally faster than planned")
        if k in minima or k == "TP7":
            low, high = (0.318, 2.862) if k == "TP7" else (0.1 * (top + err), 0.9 * (top - err))
            rise = cross(k, high, True) - cross(k, low, False)
            if not math.isfinite(rise):
                issues.add(k + " missing ramp crossing")
            else:
                report["rise_min_us"][k] = rise
                if rise < (310 if k == "TP7" else minima[k]):
                    issues.add(k + " faster than planned")

    if g in ("handoff", "split"):
        # Both capacitors charge from U5 once U46 starts to conduct. Over the same
        # 50 us interval, bound each positive dV independently including probe error.
        # Do not subtract a dip on RAW_2V5 from the switched rail's rising charge.
        enabled = cross("ON", 0.35, True)
        left = 0
        worst = 0.0
        when = None
        for j, t in enumerate(ts):
            if t < enabled or t - ts[0] < 50:
                continue
            while t - ts[left + 1] >= 50:
                left += 1
            elapsed = t - ts[left] - 2 * dt
            if elapsed <= 0:
                issues.add("Time uncertainty too high to assess joint charge")
                break
            charge = sum(
                cap * max(0, traces[k][j] - traces[k][left] + 2 * err)
                for k, cap in (("C18", 32 if x6s else 20), ("TP10", 20.6))
            )
            current = 1200 * charge / elapsed
            if current > worst:
                worst, when = current, [ts[left], t]
        report["joint_charge_upper_mA"] = worst
        report["joint_window_us"] = when
        if when is None or worst > JOINT_MA:
            issues.add("C18 and TP10 joint charging outside plan")

    def guard(label, first, last, minimum=0):
        gap = last - first
        if math.isfinite(gap):
            report["separation_min_us"][label] = gap
        if not math.isfinite(gap) or gap <= minimum:
            stop.add(label + " early or unresolved")

    if len(events) == len(GROUPS[g]):
        a, b, c = GROUPS[g][:3]

        def start(k):
            return events[k][0]

        def settled(k):
            return events[k][1]

        if g == "input":
            guard("JP1 valid before NT8 proxy", cross(a, WINDOW[a][0], False), cross(c, 2.69386, True))
            if start(c) < start(b):
                stop.add("TP7 ahead of TP33")
            if start(c) < settled(b):
                issues.add("TP7 may overlap TP33")
        elif g in SENSORS:
            guard(a + " before U5", settled(a), start(c))
            guard(
                a + " to TP37",
                cross(a, SENSORS[g][1], False),
                cross(b, 0.4, True),
                537 if pf == "68" else 790,
            )
            guard("TP37 before C18", cross(b, 1.8, False), start(c))
        elif g in ("io", "core"):
            guard(a + " before " + c, settled(a), start(c))
            guard(b + " before " + c, cross(b, 1.0, False), start(c))
            if g == "io":
                guard("VIN before TP35", cross(a, 2.69386, False), cross(b, 0.4, True), 2816)
            else:
                guard("IO before TP36", cross(a, 1.72032, False), cross(b, 0.4, True), 781)
        elif g in ("gate", "handoff"):
            guard("C18 before ON", settled(a), cross(c, 0.35, True))
            guard("PG before ON", cross(b, 0.505, False), cross(c, 0.35, True), 628.067)
            if cross(c, 0.35, True) - settled(a) < 489.51:
                issues.add("C18 to ON below cold-start estimate")
            if g == "handoff":
                guard("C18 before TP10", settled(a), start("TP10"))
                guard("ON before TP10", cross(c, 0.8, False), start("TP10"))
        elif g == "split":
            guard("C18 before TP10", settled(a), start(c))
            guard("ON before TP10", cross(b, 0.8, False), start(c))
        elif g == "analog":
            guard("VCCA before VCCAUXA", settled(a), start(b))
            guard("C24 before PROGRAM", settled(b), cross(c, 0.65 * 1.8, True))
        elif g == "aux_pair":
            guard("C23 and C24 before TP38", max(settled(a), settled(b)), cross(c, 0.4, True))
        elif g == "program":
            guard("ALL_RAILS_OK before PROGRAM", cross(b, 1.8, False), cross(c, 0.65 * 1.8, True))
            guard("TP38 before PROGRAM", cross(a, 1.8, False), cross(c, 0.65 * 1.8, True))
        elif g == "boot":
            guard("PROGRAM before INIT", cross(a, 1.48, False), cross(b, 0.65 * 1.8, True))
            guard("INIT before DONE", cross(b, 1.48, False), cross(c, 0.65 * 1.8, True))
    return dict(
        report,
        hold=sorted(stop),
        review=sorted(issues),
        result="HOLD" if stop else "REVIEW" if issues else "WITHIN_SAMPLED_GROUP",
    )


def run(path, *, x6s=False):
    fields = X6S_META if x6s else META
    seen = set()
    records = set()
    checks = []
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != fields:
            raise ValueError("Check the P2-ramps.csv header and --x6s selection")
        for row in rows:
            f = row["waveform"]
            if (
                set(row) != set(fields)
                or not f
                or Path(f).name != f
                or f in (".", "..")
                or any(c in f for c in "/\\:")
                or f.strip().casefold() in seen
                or not row["record"]
                or row["record"].strip() in records
            ):
                raise ValueError("Use distinct, local files and source records")
            seen.add(f.strip().casefold())
            records.add(row["record"].strip())
            with (path.parent / f).open(newline="", encoding="utf-8-sig") as raw:
                result = inspect(row, raw, x6s=x6s)
            checks.append(dict(result, board=row["board"]))
    if not checks:
        raise ValueError("No waveform data")
    return checks


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--x6s", action="store_true", help="P2C-X6S manifest with explicit population column")
    args = p.parse_args()
    try:
        result = run(args.manifest, x6s=args.x6s)
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in result) else int(any(r["review"] for r in result)))
