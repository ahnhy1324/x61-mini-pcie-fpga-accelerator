"""D.2 installed CN10 cold-start record. Never grants permission to insert or manufacture."""

import argparse
import csv
import json
from pathlib import Path

from cn10_waveform import finite, highest, read_samples

EVENTS = [
    "J1_supply_ms",
    "IO_valid_ms",
    "REFCLK_valid_ms",
    "TP1_PROGRAM_N_ms",
    "TP2_INIT_N_ms",
    "TP3_DONE_ms",
    "J1_22_release_ms",
    "U7_5_release_ms",
]
BOUNDS = {"J1": (3.003, 3.597), "U7_1_to_2": (1.80, 1.89), "J1_22_low": (0, 0.8), "J1_22_high": (2.0, 3.6)}
FIELDS = [
    "revision",
    "FRU",
    "original_trace",
    "trace_csv",
    "slot_limit_mA",
    "current_error_mA",
    "voltage_error_mV",
    "edge_error_us",
    *EVENTS,
    *(k + "_" + side + "_V" for k in BOUNDS for side in ("min", "max")),
]


def assess(row, stream):
    if list(row) != FIELDS or any(v is None or not v.strip() for v in row.values()):
        raise ValueError("Use all fields of P2D-events.csv including the verified slot limit")
    if row["revision"] != "P2D-D.2":
        raise ValueError("D.2 only")
    s, dt = read_samples(stream)
    x = {k: finite(row[k]) for k in FIELDS[4:]}
    tmax = (len(s) - 1) * dt / 1e6
    u = x["edge_error_us"] / 1000
    dv = x["voltage_error_mV"] / 1000
    di = x["current_error_mA"]
    if min(u, dv, di) < 0 or x["slot_limit_mA"] <= 0:
        raise ValueError("Invalid uncertainty or current limit")
    errors = []
    review = []
    for k, (low, high) in BOUNDS.items():
        a, b = x[k + "_min_V"], x[k + "_max_V"]
        if a > b:
            raise ValueError("Reversed range " + k)
        if a - dv < low - 1e-12 or b + dv > high + 1e-12:
            errors.append(k + " outside screening range including error")
    if max(s) + di >= x["slot_limit_mA"]:
        errors.append("sample upper bound reaches specified slot stop level")
    if min(s) < -di:
        errors.append("reverse current or probe offset")
    for k in EVENTS:
        if x[k] < u or x[k] > tmax - u:
            review.append("marker outside recording " + k)
    pad, io, clk, prg, init, done, host, card = [x[k] for k in EVENTS]
    for a, b in ((pad, io), (io, prg), (prg, init), (init, done), (host, card)):
        if b < a - 2 * u:
            errors.append("inconsistent order at " + str(b) + " ms")
        elif b <= a + 2 * u:
            review.append("order unresolved at " + str(b) + " ms")
    lead = min(host, card) - done - 2 * u
    clock = (host - clk - 2 * u) * 1000
    time = done - pad + 2 * u
    if lead <= 0:
        errors.append("DONE not proven before both releases")
    if clock < 100 - 1e-8:
        errors.append("REFCLK lead below 100 us")
    if time > 100 + 1e-10:
        review.append("DONE exceeds 100 ms design target")
    windows = {}
    for key, width in (("100us", 100000), ("1s", 1000000000)):
        windows[key] = win = highest(s, dt, width)
        if win is None:
            review.append("short current record " + key)
        else:
            win["upper_mA"] = win["mean_mA"] + di
    return {
        "source": row["original_trace"],
        "FRU": row["FRU"],
        "revision": row["revision"],
        "release": False,
        "state": "HOLD" if errors else "REVIEW" if review else "WITHIN_SAMPLED_LIMITS",
        "hold": errors,
        "review": review,
        "window": windows,
        "max_mA_with_error": max(s) + di,
        "DONE_lead_min_ms": lead,
        "REFCLK_lead_min_us": clock,
        "DONE_from_pad_max_ms": time,
        "U7_delay_us": [(card - host - 2 * u) * 1000, (card - host + 2 * u) * 1000],
    }


def main(events):
    reports = []
    with events.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use P2D-events.csv")
        for row in reader:
            path = (events.parent / row["trace_csv"]).resolve()
            if path.parent != events.resolve().parent or path.suffix.lower() != ".csv":
                raise ValueError("Use a local trace CSV")
            with path.open(encoding="utf-8-sig", newline="") as f2:
                reports.append(assess(row, f2))
    if not reports:
        raise ValueError("Empty event sheet")
    print(json.dumps(reports, indent=2, allow_nan=False))
    return max(2 if r["hold"] else 1 if r["review"] else 0 for r in reports)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("events", type=Path)
    raise SystemExit(main(cli.parse_args().events))
