"""Screen A3 R4.10-P2C cold-start measurements. Python standard library only."""

import argparse
import csv
import json
import math
from pathlib import Path

EVENTS = [
    "J1_valid_ms",
    "CN10_1V5_valid_ms",
    "CLKREQ_low_ms",
    "REFCLK_valid_ms",
    "TP1_program_ms",
    "A3_TP2_init_ms",
    "TP3_done_ms",
    "J1_22_release_ms",
    "U7_5_release_ms",
]
WINDOWS = {
    "J1_3V3": (3.003, 3.597),
    "U7_supply": (1.8, 1.89),
    "J1_22_low": (-0.5, 0.8),
    "J1_22_high": (2.0, 3.6),
    "U7_4_low": (0, 0.4704),
    "U7_4_high": (0.510, 5.5),
}
FIELDS = [
    "revision",
    "fixture",
    "scope_record",
    "edge_error_us",
    "voltage_error_mV",
    *EVENTS,
    *(f"{n}_{p}_V" for n in WINDOWS for p in ("min", "max")),
    "J1_22_pF",
    "cap_error_pF",
    "J1_22_abs_leak_uA",
    "leak_error_uA",
    "R7_peak_mA",
    "current_error_mA",
    "extra_U7_5_edges",
    "enumerated",
]


def assess(row):
    if set(row) != set(FIELDS) or any(v is None for v in row.values()):
        raise ValueError("Malformed P2 row")
    fixture = row["fixture"]
    if row["revision"] != "R4.10-P2C" or fixture not in ("B1.12", "B1.13", "X61") or not row["scope_record"].strip():
        raise ValueError("Specify R4.10-P2C, B1.12, B1.13 or X61 and the source scope record")
    skip = {"CN10_1V5_valid_ms"} if fixture != "X61" else {"R7_peak_mA", "current_error_mA"}
    if any(row[k].strip() for k in skip):
        raise ValueError("Wrong fixture fields: " + ", ".join(sorted(skip)))
    if row["enumerated"] not in ("yes", "no", ""):
        raise ValueError("Use yes, no or empty for enumeration")
    needed = [k for k in FIELDS[3:-1] if k not in skip]
    v = {k: float(row[k]) for k in needed if row[k].strip()}
    for k, x in v.items():
        if ("error" in k and x <= 0) or not math.isfinite(x) or (not k.endswith("_V") and x < 0):
            raise ValueError("Invalid measurement " + k)
    hold = []
    review = ["missing " + k for k in needed if k not in v]
    report = {"fixture": fixture, "record": row["scope_record"], "review": review, "hold": hold}
    if row["enumerated"] == "no":
        hold.append("PCIe enumeration failed")
    elif not row["enumerated"]:
        review.append("enumeration not recorded")
    if "extra_U7_5_edges" in v:
        if not v["extra_U7_5_edges"].is_integer():
            raise ValueError("Expected an edge count")
        if v["extra_U7_5_edges"]:
            hold.append("unexpected U7.5 transitions")
    for key, err, limit in [
        ("J1_22_pF", "cap_error_pF", 7),
        ("J1_22_abs_leak_uA", "leak_error_uA", 10),
        ("R7_peak_mA", "current_error_mA", 500),
    ]:
        if key in v and v[key] > limit:
            hold.append(key + " already over limit")
        if key in v and err in v:
            report[key + "_upper"] = v[key] + v[err]
            if v[key] <= limit < report[key + "_upper"]:
                hold.append(key + " over limit with uncertainty")
            elif key == "R7_peak_mA" and report[key + "_upper"] == limit:
                hold.append("R7 reaches 500 mA including uncertainty")
    for name, (lo, hi) in WINDOWS.items():
        a, b = name + "_min_V", name + "_max_V"
        if a in v and b in v and v[a] > v[b]:
            raise ValueError("Reversed extrema " + name)
        if "voltage_error_mV" in v:
            d = v["voltage_error_mV"] * 0.001
            if a in v and (v[a] - d < lo - 1e-12 or name == "U7_4_high" and v[a] - d <= lo + 1e-12):
                hold.append(a + " below required minimum or no rising margin")
            if b in v and (v[b] + d > hi + 1e-12 or name == "U7_4_low" and v[b] + d >= hi - 1e-12):
                hold.append(b + " above permitted maximum or no falling margin")
    if "edge_error_us" in v:
        e = 2 * v["edge_error_us"] * 0.001
        rail, aux, req, clk, prog, init, done, host, card = (v.get(k) for k in EVENTS)
        if rail is not None and (fixture != "X61" or aux is not None):
            valid = max(rail, aux) if aux is not None else rail
            if req is not None and req - valid + e > 0.100 + 1e-10:
                hold.append("CLKREQ# later than 100 us")
            if host is not None and host - valid - e < 1 - 1e-10:
                hold.append("J1.22 released before 1 ms")
        if host is not None and clk is not None:
            report["REFCLK_setup_min_us"] = round(1000 * (host - clk - e), 6)
            if host - clk - e < 0.100 - 1e-10:
                hold.append("REFCLK lead below 100 us")
        if rail is not None and done is not None:
            report["done_elapsed_max_ms"] = done - rail + e
            if done - rail + e >= 100 - 1e-10:
                review.append("No margin to 100 ms design target")
        for stamp, label in [(host, "J1_22"), (card, "U7_5")]:
            if stamp is not None and done is not None:
                report["DONE_before_" + label + "_min_ms"] = stamp - done - e
                if stamp - done - e <= 1e-10:
                    hold.append("DONE not proven before " + label)
        if host is not None and card is not None:
            report["release_delay_us"] = [round(1000 * (card - host + t), 6) for t in (-e, e)]
        for a, b, name in [
            (rail, prog, "power to PROGRAM"),
            (prog, init, "PROGRAM to INIT"),
            (init, done, "INIT to DONE"),
            (host, card, "J1.22 to U7.5"),
        ]:
            if a is not None and b is not None:
                if b < a - e - 1e-10:
                    hold.append("inconsistent order " + name)
                elif b - a <= e + 1e-10:
                    review.append("unresolved order " + name)
    report["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return report


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use P2-boot.csv")
        results = [assess(r) for r in reader]
    if not results:
        raise ValueError("No measurements")
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("events", type=Path)
    try:
        results = load(cli.parse_args().events)
    except (ValueError, OSError, csv.Error) as exc:
        cli.error(str(exc))
    print(json.dumps(results, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in results) else int(any(r["review"] for r in results)))
