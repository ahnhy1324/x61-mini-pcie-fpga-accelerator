"""Screen one steady no-wake D3cold interval of a P2E E.1 card. No release decision."""

import argparse
import csv
import json
from pathlib import Path

from cn10_waveform import finite, highest, read_samples

FIELDS = [
    "revision",
    "FRU",
    "source_capture",
    "trace_csv",
    "host_D3cold",
    "wake_disabled",
    "USB_removed",
    "aux_retained",
    "host_1V5_off",
    "CLKREQ_checked",
    "J1_min_V",
    "J1_max_V",
    "D6_2_max_V",
    "U2_1_max_V",
    "VIN_PROTECTED_max_V",
    "voltage_error_mV",
    "current_error_mA",
    "slot_stop_mA",
]


def trial(row, stream):
    if (
        list(row) != FIELDS
        or any(not v or not v.strip() for v in row.values())
        or row["revision"] != "P2E-E.1"
    ):
        raise ValueError("Complete every field of P2E-sleep.csv with E.1 data")
    flags = [row[k] for k in FIELDS[4:10]]
    if not all(v in ("yes", "no", "unknown") for v in flags):
        raise ValueError("Use yes, no or unknown")
    if row["USB_removed"] != "yes":
        raise ValueError("Disconnect USB and repeat the slot test")
    lo, hi, slot, enable, rail, dv, di, stop = [finite(row[k]) for k in FIELDS[10:]]
    if min(lo, hi, slot, enable, rail, dv, di) < 0 or stop <= 0 or lo > hi:
        raise ValueError("Invalid bounds or uncertainty")
    dv /= 1000
    data, dt = read_samples(stream)
    window = highest(data, dt, 1_000_000_000)
    hold = []
    review = [k for k in FIELDS[4:10] if row[k] != "yes"]
    if min(data) < -di:
        hold.append("reverse current or offset")
    if max(data) + di >= stop:
        hold.append("slot stop current reached")
    if window is None:
        review.append("less than 1 s")
    else:
        window["upper_mA"] = window["mean_mA"] + di
    applies = all(v == "yes" for v in flags[:5])
    if row["aux_retained"] == "yes" and (lo - dv < 3.003 - 1e-12 or hi + dv > 3.597 + 1e-12):
        hold.append("3V3 outside limits")
    if applies:
        if slot + dv > 0.10:
            hold.append("1V5 residual above 100 mV test target")
        if enable + dv >= 0.45:
            hold.append("EN shutdown level not proven")
        if rail + dv > 0.10:
            hold.append("protected rail above 100 mV test target")
        if window is not None:
            window["margin_mA"] = 5 - window["upper_mA"]
            if window["margin_mA"] < -1e-9:
                hold.append("exceeds 5 mA in 1 s")
    return dict(
        revision=row["revision"],
        FRU=row["FRU"],
        source=row["source_capture"],
        trace=row["trace_csv"],
        window=window,
        limit_mA=5 if applies else None,
        hold=hold,
        review=review,
        state="HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_LIMITS",
        release=False,
    )


def main(path):
    results = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use P2E-sleep.csv")
        for r in reader:
            p = (path.parent / (r["trace_csv"] or "")).resolve()
            if p.parent != path.parent.resolve() or p.suffix.lower() != ".csv":
                raise ValueError("Expected a local trace CSV")
            with p.open(encoding="utf-8-sig", newline="") as stream:
                results.append(trial(r, stream))
    if not results:
        raise ValueError("No captures")
    print(json.dumps(results, indent=2, allow_nan=False))
    return max(2 if r["hold"] else 1 if r["review"] else 0 for r in results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    raise SystemExit(main(parser.parse_args().events))
