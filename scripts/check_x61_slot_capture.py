"""Screen X61 Mini Card captures. All timestamps are relative to the first sample.

Only the input current is integrated here. The corresponding scope markers
and extrema must be exported separately on the same timebase.
"""
import argparse
import csv
import json
import math
from array import array
from pathlib import Path

TRACE = ["t_ns", "slot_mA"]
EVENTS = ["J1_3v3_valid_ms", "CN10_1v5_valid_ms", "CLKREQ_low_ms", "REFCLK_valid_ms",
          "TP1_program_ms", "TP2_init_ms", "TP3_done_ms", "J1_perst_ms", "R4_perst_ms"]
VOLTS = ["pad_min_V", "pad_max_V", "U7_vcc_min_V", "U7_vcc_max_V",
         "U7_a_low_min_V", "U7_a_low_max_V", "U7_a_high_min_V", "U7_a_high_max_V"]
FIELDS = ["trace_csv", "original_trace", "state", "current_error_mA", "edge_error_us",
          "voltage_error_mV", *EVENTS, *VOLTS]
STATES = {"boot": (2750, 1100), "running": (2750, 1100), "cold_no_wake": (None, 5)}


def finite(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Not a finite number")
    return value


def read_samples(stream):
    rows = csv.reader(stream)
    if next(rows, None) != TRACE:
        raise ValueError("Expected t_ns,slot_mA")
    data = array("d")
    dt = None
    for j, row in enumerate(rows):
        if len(row) != 2:
            raise ValueError(f"Invalid sample {j}")
        t = int(row[0])
        if j == 1:
            dt = t
            if not 0 < dt <= 5000 or 100000 % dt:
                raise ValueError("Use uniform sampling up to 5000 ns dividing 100000 ns")
        if t != (j*dt if j else 0):
            raise ValueError(f"Trace must start at zero and have no gaps at sample {j}")
        data.append(finite(row[1]))
    if len(data) < 2:
        raise ValueError("No complete sample interval")
    return data, dt


def highest(data, dt_ns, width_ns):
    """Exact sliding mean for the piecewise-linear interpolant on a uniform grid.

    Between two possible grid-aligned starts the derivative of the integral
    is I(end)-I(start), linear in the fractional shift. Check its interior
    maximum too. Accumulate incremental area with compensated summation.
    """
    n, rem = divmod(width_ns, dt_ns)
    if rem or n < 1:
        raise ValueError("Window must span a positive whole number of intervals")
    if n >= len(data):
        return None
    area = math.fsum(data[:n+1])-(data[0]+data[n])*.5
    best, at, residual = area, 0, 0.
    delta = data[n]-data[0]
    for j in range(1, len(data)-n):
        right = data[j+n]-data[j]
        if delta > 0 > right:
            x = delta/(delta-right)
            top = area+.5*delta*x
            if top > best:
                best, at = top, j-1+x
        inc = .5*(delta+right)-residual
        new = area+inc
        residual = (new-area)-inc
        area, delta = new, right
        if area > best:
            best, at = area, j
    return {"start_ms": at*dt_ns/1e6, "mean_mA": best/n}


def assess(row, stream):
    if set(row) != set(FIELDS) or any(v is None for v in row.values()):
        raise ValueError("Check event columns")
    state = row["state"]
    if state not in STATES or not row["original_trace"].strip() or not row["trace_csv"].strip():
        raise ValueError("Identify the trace and state (boot, running or cold_no_wake)")
    data, step = read_samples(stream)
    end = (len(data)-1)*step/1e6
    err = finite(row["current_error_mA"])
    if err < 0:
        raise ValueError("Invalid current uncertainty")
    review, hold = [], []
    report = {"source": row["original_trace"], "state": state, "duration_ms": end,
              "interval_ns": step, "sample_max_mA": max(data), "review": review, "hold": hold}
    if min(data) < -err:
        review.append("reverse current or probe offset")
    for width, limit, key in zip([100000, 1000000000], STATES[state], ("peak_100us", "normal_1s")):
        win = report[key] = highest(data, step, width)
        if win is None:
            review.append("short trace for "+key)
        else:
            win.update(upper_mA=win["mean_mA"]+err, limit_mA=limit)
            if limit is not None and win["upper_mA"] > limit:
                hold.append(key+" exceeds limit with measurement uncertainty")
    if state == "boot":
        vals = {k: finite(row[k]) for k in FIELDS[4:] if row[k].strip()}
        missing = [k for k in FIELDS[4:] if k not in vals]
        if missing:
            review.append("missing "+", ".join(missing))
        if any(vals.get(k, 0) < 0 for k in FIELDS[4:6]):
            raise ValueError("Invalid measurement uncertainty")
        if "voltage_error_mV" in vals:
            dv = vals["voltage_error_mV"]*.001
            for j, (lo, hi) in enumerate([(3.003, 3.597), (3., 3.6), (0., .9), (2., 3.6)]):
                a, b = VOLTS[2*j:2*j+2]
                if a in vals and b in vals and vals[a] > vals[b]:
                    raise ValueError("Reversed extrema for "+a)
                if a in vals and vals[a]-dv < lo-1e-12:
                    hold.append(a+" below lower bound with uncertainty")
                if b in vals and vals[b]+dv > hi+1e-12:
                    hold.append(b+" above upper bound with uncertainty")
        if "edge_error_us" in vals:
            u = vals["edge_error_us"]*.001
            for k in EVENTS:
                if k in vals and not u <= vals[k] <= end-u:
                    review.append("marker outside trace with uncertainty "+k)
            e = 2*u
            timing = report["timing"] = {}
            v3, v1, req, clk, prg, init, done, host, card = [vals.get(k) for k in EVENTS]
            if v3 is not None and v1 is not None:
                valid = timing["both_valid_ms"] = max(v3, v1)
                if req is not None:
                    timing["CLKREQ_latest_us"] = (req-valid+e)*1000
                    if timing["CLKREQ_latest_us"] > 100+1e-8:
                        hold.append("CLKREQ later than 100 us")
                if host is not None:
                    timing["host_reset_earliest_ms"] = host-valid-e
                    if timing["host_reset_earliest_ms"] < 1-1e-10:
                        hold.append("PERST earlier than 1 ms")
            if host is not None and clk is not None:
                timing["REFCLK_lead_min_us"] = (host-clk-e)*1000
                if timing["REFCLK_lead_min_us"] < 100-1e-8:
                    hold.append("REFCLK setup below 100 us")
            if done is not None:
                if v3 is not None:
                    timing["DONE_from_J1_max_ms"] = done-v3+e
                    if timing["DONE_from_J1_max_ms"] > 100+1e-10:
                        review.append("100 ms design target exceeded")
                recorded = [v for v in (host, card) if v is not None]
                if recorded:
                    timing["DONE_lead_min_ms"] = min(recorded)-done-e
                    if timing["DONE_lead_min_ms"] <= 1e-10:
                        hold.append("DONE not proven before recorded reset releases")
            if card is not None and host is not None:
                timing["reset_delay_ms"] = card-host
            for before, after, key in [(v3, prg, "power to PROGRAM"), (prg, init, "PROGRAM to INIT"),
                                       (init, done, "INIT to DONE"), (host, card, "reset path")]:
                if before is not None and after is not None:
                    if after < before-e:
                        hold.append("inconsistent sequence "+key)
                    elif after-before <= e and key != "reset path":
                        review.append("order unresolved "+key)
    elif any(row[k].strip() for k in FIELDS[4:]):
        raise ValueError("Use a separate boot row for timing and voltage markers")
    report["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return report


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("events", type=Path)
    args = cmd.parse_args()
    with args.events.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != FIELDS:
            raise ValueError("Use X61-events.csv")
        reports = []
        for row in rows:
            trace = (args.events.parent / row["trace_csv"]).resolve()
            if trace.parent != args.events.resolve().parent or trace.suffix.lower() != ".csv":
                raise ValueError("Use a CSV in the same directory")
            with trace.open(encoding="utf-8-sig", newline="") as waveform:
                reports.append(assess(row, waveform))
        if not reports:
            raise ValueError("Empty event sheet")
        print(json.dumps(reports, allow_nan=False, indent=2))
        if any(report["hold"] for report in reports):
            raise SystemExit(2)
        if any(report["review"] for report in reports):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
