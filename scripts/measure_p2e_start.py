"""P2E E.1 only. Review measured start/resume markers with synchronized current samples."""

import argparse
import csv
import json
from pathlib import Path

from cn10_waveform import finite, highest, read_samples

FLAGS = ["USB_removed", "PERST_held", "CLKREQ_continuous", "no_gate_dropout", "single_boot"]
EVENTS = [
    "J1_3V3_valid",
    "J1_48_valid",
    "J1_7_assert",
    "D6_3_valid",
    "U2_1_enabled",
    "IO_valid",
    "TP1_PROGRAM_N",
    "TP2_INIT_N",
    "TP3_DONE",
    "REFCLK_stable",
    "J1_22_release",
    "U7_5_release",
]
# Mini Card 1.2 tables 3-7 and 3-9, plus the narrower U7 bias design window.
RANGES = {
    "J1_3V3": (3.003, 3.597),
    "J1_48": (1.425, 1.575),
    "J1_7_low": (-0.5, 0.4),
    "J1_22_low": (-0.5, 0.8),
    "J1_22_high": (2, 3.6),
    "U7_1_to_2": (1.8, 1.89),
}
LIMITS = {"3V3": (2750, 1100), "1V5": (500, 375)}
NUMBERS = [
    "edge_error_us",
    "voltage_error_mV",
    "D6_3_min_V",
    "U2_1_min_V",
    *(rail + suffix for rail in LIMITS for suffix in ("_error_mA", "_stop_mA")),
    *(signal + "_ms" for signal in EVENTS),
    *(signal + suffix for signal in RANGES for suffix in ("_min_V", "_max_V")),
]
FIELDS = [
    "revision",
    "FRU",
    "cycle",
    "source_capture",
    "3V3_csv",
    "1V5_csv",
    *FLAGS,
    *NUMBERS,
]


def assess(row, aux, sense):
    if list(row) != FIELDS or any(not v or not v.strip() for v in row.values()):
        raise ValueError("Complete P2E-start.csv including both current channels")
    if row["revision"] != "P2E-E.1" or row["cycle"] not in ("cold", "resume"):
        raise ValueError("Expected P2E-E.1 and cold or resume")
    if row["USB_removed"] != "yes" or row["3V3_csv"] == row["1V5_csv"]:
        raise ValueError("Disconnect USB and measure each rail separately")
    if any(row[k] not in ("yes", "no", "unknown") for k in FLAGS):
        raise ValueError("Use yes, no or unknown")
    hold = [k for k in FLAGS if row[k] == "no"]
    review = [k for k in FLAGS if row[k] == "unknown"]
    x = {k: finite(row[k]) for k in NUMBERS}
    dv = x["voltage_error_mV"] / 1000
    u = x["edge_error_us"] / 1000
    if min(dv, u) < 0:
        raise ValueError("Negative uncertainty")
    for signal, (lo, hi) in RANGES.items():
        a, b = (x[signal + suffix] for suffix in ("_min_V", "_max_V"))
        if a > b:
            raise ValueError("Reversed range " + signal)
        if a - dv < lo - 1e-12 or b + dv > hi + 1e-12:
            hold.append(signal + " outside range")
    margins = {"D6_3": x["D6_3_min_V"] - dv - 0.505, "U2_1": x["U2_1_min_V"] - dv - 1.223}
    for signal, margin in margins.items():
        if margin <= 1e-12:
            hold.append(signal + " startup threshold not cleared")
    if x["D6_3_min_V"] > x["J1_48_max_V"] + 2 * dv or x["U2_1_min_V"] > x["J1_3V3_max_V"] + 2 * dv:
        hold.append("unexpected gate voltage or backfeed")

    results = {}
    sample_grid = None
    for rail, stream in zip(LIMITS, (aux, sense), strict=True):
        samples, dt = read_samples(stream)
        if sample_grid is not None and sample_grid != (len(samples), dt):
            raise ValueError("Both currents must use the same time grid")
        sample_grid = len(samples), dt
        duration = (len(samples) - 1) * dt / 1e6
        di, stop = x[rail + "_error_mA"], x[rail + "_stop_mA"]
        if di < 0 or stop <= 0:
            raise ValueError("Invalid current uncertainty or stop point")
        info = results[rail] = {"max_with_error_mA": max(samples) + di}
        if info["max_with_error_mA"] >= stop or min(samples) < -di:
            hold.append(rail + " stop point or reverse current")
        for width, limit in zip((100000, 1000000000), LIMITS[rail], strict=True):
            win = highest(samples, dt, width)
            if win is None:
                review.append(f"{rail} missing {width} ns window")
            else:
                win.update(limit_mA=limit, margin_mA=limit - (win["mean_mA"] + di))
                if win["margin_mA"] < -1e-8:
                    hold.append(f"{rail} exceeded {width} ns average")
            info[str(width) + "_ns"] = win

    for signal in EVENTS:
        t = x[signal + "_ms"]
        if t < u or t > duration - u:
            review.append(signal + " outside record or insufficient pretrigger")
    v3, v15, req, run, en, io, prg, init, done, clk, host, card = (x[k + "_ms"] for k in EVENTS)
    # A retained auxiliary rail and an already asserted CLKREQ# may predate resume.
    # Compare the confirmed valid plateau, not a fictitious second rising edge.
    for a, b in (
        ("U2_1_enabled", "IO_valid"),
        ("IO_valid", "TP1_PROGRAM_N"),
        ("TP1_PROGRAM_N", "TP2_INIT_N"),
        ("TP2_INIT_N", "TP3_DONE"),
        ("J1_22_release", "U7_5_release"),
    ):
        delta = x[b + "_ms"] - x[a + "_ms"]
        if delta < -2 * u:
            hold.append(b + " precedes " + a)
        elif delta <= 2 * u:
            review.append(a + " and " + b + " unresolved")
    if en < run - 2 * u:
        review.append("enable precedes confirmed SENSE margin, inspect ramp")
    valid = max(v3, v15)
    worst = {
        "CLKREQ_latest_us": (req - valid + 2 * u) * 1000,
        "power_to_host_min_ms": host - valid - 2 * u,
        "REFCLK_lead_min_us": (min(host, card) - clk - 2 * u) * 1000,
        "DONE_lead_min_ms": min(host, card) - done - 2 * u,
        "DONE_from_valid_max_ms": done - valid + 2 * u,
        "D6_margin_mV": margins["D6_3"] * 1000,
        "EN_margin_mV": margins["U2_1"] * 1000,
    }
    if worst["CLKREQ_latest_us"] > 100 + 1e-8:
        hold.append("CLKREQ later than 100 us")
    if worst["power_to_host_min_ms"] < 1 - 1e-10:
        hold.append("host reset before 1 ms")
    if worst["REFCLK_lead_min_us"] < 100 - 1e-8:
        hold.append("REFCLK lead below 100 us")
    if worst["DONE_lead_min_ms"] <= 1e-10:
        hold.append("DONE not proven before both releases")
    if done < valid - 2 * u:
        review.append("DONE before both rails valid, inspect ramp")
    reference = v3 if row["cycle"] == "cold" else v15
    worst["DONE_from_reference_max_ms"] = done - reference + 2 * u
    if worst["DONE_from_reference_max_ms"] > 100 + 1e-10:
        review.append("100 ms design target exceeded")
    return dict(
        revision=row["revision"],
        FRU=row["FRU"],
        cycle=row["cycle"],
        source=row["source_capture"],
        state="HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_LIMITS",
        release=False,
        bounds=worst,
        currents=results,
        hold=hold,
        review=review,
    )


def main(path):
    reports = []
    folder = path.resolve().parent
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use P2E-start.csv")
        for row in reader:
            paths = [(folder / (row[k + "_csv"] or "")).resolve() for k in LIMITS]
            if any(p.parent != folder or p.suffix.lower() != ".csv" for p in paths) or paths[0].samefile(
                paths[1]
            ):
                raise ValueError("Use two distinct local CSV files")
            with (
                paths[0].open(encoding="utf-8-sig", newline="") as aux,
                paths[1].open(encoding="utf-8-sig", newline="") as sense,
            ):
                reports.append(assess(row, aux, sense))
    if not reports:
        raise ValueError("No E.1 captures")
    print(json.dumps(reports, indent=2, allow_nan=False))
    return max(2 if r["hold"] else 1 if r["review"] else 0 for r in reports)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("events", type=Path)
    try:
        raise SystemExit(main(cli.parse_args().events))
    except (OSError, ValueError, csv.Error) as exc:
        cli.error(str(exc))
