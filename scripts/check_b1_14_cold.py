"""Measured cold starts only. B1.14-M with P2D on the Mini socket, USB-C detached."""

import argparse
import csv
import json
import math
from pathlib import Path

WINDOWS = {
    "J1_3V3": (3.003, 3.597),
    "U7_supply": (1.8, 1.89),
    "J1_22_low": (-0.5, 0.8),
    "J1_22_high": (2.0, 3.6),
    "U7_4_low": (0, 0.4704),
    "U7_4_high": (0.510, 5.5),
    "JP1": (3.361575, 3.378425),
    "C134": (3.003, 3.597),
}
EVENTS = """J1_valid_ms CLKREQ_low_ms REFCLK_valid_ms TP1_program_ms A3_TP2_init_ms TP3_done_ms
J1_22_release_ms U7_5_release_ms R28_1_valid_ms R27_2_ms R72_1_ms R18_1_ms
B1_TP1_ms B1_TP2_ms Detect_ms LinkUp_ms Pi_link_check_ms""".split()
CHECKS = {
    "R69_2_continuity": "yes",
    "R69_2_ground_short": "no",
    "all_contacts_verified": "yes",
    "USB_C_attached": "no",
    "enumerated": "yes",
    "current_limit_engaged": "no",
}
# The 10–90% screen uses the installed order, independent of naming on the jig.
RISE_US = {"TP9": 169, "TP8": 545, "C18": 311, "TP10": 1238}
NUMBERS = [
    "edge_error_us",
    "voltage_error_mV",
    "C134_allowance_mV",
    *EVENTS,
    *(f"{n}_{p}_V" for n in WINDOWS for p in ("min", "max")),
    "J1_22_pF",
    "cap_error_pF",
    "J1_22_abs_leak_uA",
    "leak_error_uA",
    "R7_peak_mA",
    "current_error_mA",
    "extra_U7_5_edges",
    "extra_gate_edges",
    "OUT_high_observed_ms",
    *(f"{pad}_{pct}_ms" for pad in RISE_US for pct in (5, 10, 90, 98)),
]
FIELDS = ["revision", "fixture", "start_mode", "scope_record", "R173_kohm", *NUMBERS, *CHECKS]
# Calculated endpoints, rounded outward, excluding unknown board leakage/jitter.
U23_WINDOW = (101.0519, 114.4106)
PROXY_MIN_MV = 2.25


def assess(row):
    if set(row) != set(FIELDS) or None in row.values():
        raise ValueError("Use B1.14-M-cold.csv")
    if (row["revision"], row["fixture"], row["start_mode"]) != ("R4.10-P2D", "B1.14-M", "cold"):
        raise ValueError("Wrong assembly or restart mode")
    if row["R173_kohm"] not in ("57.6", "71.5") or not row["scope_record"].strip():
        raise ValueError("Identify the fitted R173 and scope capture")
    v = {k: float(row[k]) for k in NUMBERS if row[k].strip()}
    for k, x in v.items():
        if not math.isfinite(x) or (not k.endswith("_V") and x < 0) or ("error" in k and x == 0):
            raise ValueError(k)
    hold = []
    review = ["missing " + k for k in NUMBERS if k not in v]
    out = {
        "record": row["scope_record"].strip(),
        "revision": row["revision"],
        "fixture": row["fixture"],
        "R173_kohm": row["R173_kohm"],
        "release": False,
        "hold": hold,
        "review": review,
    }
    for k, expected in CHECKS.items():
        if row[k] not in ("yes", "no", ""):
            raise ValueError(k)
        if not row[k]:
            review.append("missing " + k)
        elif row[k] != expected:
            hold.append(k + " must be " + expected)
    for k in ("extra_gate_edges", "extra_U7_5_edges"):
        if k in v and not v[k].is_integer():
            raise ValueError(k)
        if v.get(k):
            hold.append("unexpected transitions " + k)
    for k, uncertainty, limit in (
        ("J1_22_pF", "cap_error_pF", 7),
        ("J1_22_abs_leak_uA", "leak_error_uA", 10),
        ("R7_peak_mA", "current_error_mA", 500),
    ):
        if k in v:
            worst = v[k] + v.get(uncertainty, 0)
            if worst > limit or (k == "R7_peak_mA" and worst >= limit):
                hold.append(k + " outside limit")
            if uncertainty in v:
                out[k + "_upper"] = worst
    allowance = v.get("C134_allowance_mV", 0)
    if "C134_allowance_mV" in v and allowance < PROXY_MIN_MV:
        hold.append("C134 allowance below modeled DC offset")
    for k, (lo, hi) in WINDOWS.items():
        a, b = f"{k}_min_V", f"{k}_max_V"
        if a in v and b in v and v[a] > v[b]:
            raise ValueError("Reversed extrema " + k)
        dv = (v.get("voltage_error_mV", 0) + (max(allowance, PROXY_MIN_MV) if k == "C134" else 0)) / 1000
        if a in v and (v[a] - dv < lo - 1e-12 or (k == "U7_4_high" and v[a] - dv <= lo + 1e-12)):
            hold.append(k + " low")
        if b in v and (v[b] + dv > hi + 1e-12 or (k == "U7_4_low" and v[b] + dv >= hi - 1e-12)):
            hold.append(k + " high")
    err = 2 * v.get("edge_error_us", 0) * 0.001

    def interval(a, b):
        return v[b] - v[a] - err, v[b] - v[a] + err

    def have(*keys):
        return set(keys) <= v.keys()

    for a, b in [
        ("J1_valid_ms", "TP1_program_ms"),
        ("TP1_program_ms", "A3_TP2_init_ms"),
        ("A3_TP2_init_ms", "TP3_done_ms"),
        ("J1_22_release_ms", "U7_5_release_ms"),
        ("J1_22_release_ms", "Detect_ms"),
        ("U7_5_release_ms", "Detect_ms"),
        ("Detect_ms", "LinkUp_ms"),
        ("R18_1_ms", "Pi_link_check_ms"),
        ("LinkUp_ms", "Pi_link_check_ms"),
    ]:
        if have(a, b):
            lower, upper = interval(a, b)
            if upper < 0:
                hold.append("reversed order " + a + " / " + b)
            elif lower <= 0:
                review.append("resolve order " + a + " / " + b)
    for released in ("B1_TP2_ms", "J1_22_release_ms", "U7_5_release_ms"):
        for event in ("R18_1_ms", "B1_TP1_ms", "R72_1_ms"):
            if have(event, released) and interval(event, released)[1] < 0:
                hold.append(released + " before " + event)
        if have("TP3_done_ms", released) and interval("TP3_done_ms", released)[0] <= 0:
            hold.append("DONE not proven before " + released)
        if have("J1_valid_ms", released) and interval("J1_valid_ms", released)[0] < 100 - 1e-10:
            hold.append("100 ms from card valid not proven for " + released)
    if have("B1_TP2_ms", "J1_22_release_ms") and abs(v["B1_TP2_ms"] - v["J1_22_release_ms"]) > err + 1e-10:
        review.append("probe skew TP2 / J1.22")
    if have("R28_1_valid_ms", "R27_2_ms") and interval("R28_1_valid_ms", "R27_2_ms")[1] < 1.66856:
        hold.append("early U6 release")
    if have("R27_2_ms", "R72_1_ms"):
        a, b = interval("R27_2_ms", "R72_1_ms")
        out["timer_ms"] = [a, b]
        if b < U23_WINDOW[0] or a > U23_WINDOW[1] or a <= 0:
            hold.append("U23 outside timing window")
        elif a < U23_WINDOW[0] or b > U23_WINDOW[1]:
            review.append("U23 boundary unresolved")
    rise = out["rise_min_us"] = {}
    spacing = out["gap_min_us"] = {}
    previous = None
    for pad, limit in RISE_US.items():
        start, lo, hi, end = [f"{pad}_{pct}_ms" for pct in (5, 10, 90, 98)]
        for left, right in ((start, lo), (lo, hi), (hi, end)):
            if have(left, right):
                if v[right] < v[left]:
                    raise ValueError("reversed ramp at " + pad)
                if interval(left, right)[0] <= 0:
                    review.append("unresolved threshold order " + pad)
        if have(lo, hi):
            rise[pad] = 1000 * interval(lo, hi)[0]
            if rise[pad] < limit - 1e-8:
                hold.append("charge ramp faster than plan " + pad)
        if previous:
            last = previous + "_98_ms"
            label = previous + " to " + pad
            if have(start, last):
                lower, upper = interval(last, start)
                spacing[label] = 1000 * lower
                if upper <= 0:
                    hold.append("overlapping charge stages " + label)
                elif lower <= 0:
                    review.append("unresolved charge separation " + label)
        previous = pad
    for left, right in (("J1_valid_ms", "TP9_5_ms"), ("TP10_98_ms", "TP1_program_ms")):
        if have(left, right):
            lower, upper = interval(left, right)
            if upper <= 0:
                hold.append("startup order " + left + " / " + right)
            elif lower <= 0:
                review.append("startup boundary " + left + " / " + right)
    if have("OUT_high_observed_ms") and v["OUT_high_observed_ms"] - err < 250:
        review.append("observe U23 OUT for 250 ms")
    if have("J1_valid_ms", "CLKREQ_low_ms") and interval("J1_valid_ms", "CLKREQ_low_ms")[1] > 0.1 + 1e-10:
        hold.append("late CLKREQ")
    if (
        have("REFCLK_valid_ms", "J1_22_release_ms")
        and interval("REFCLK_valid_ms", "J1_22_release_ms")[0] < 0.1 - 1e-10
    ):
        hold.append("insufficient REFCLK lead")
    if have("J1_valid_ms", "TP3_done_ms") and interval("J1_valid_ms", "TP3_done_ms")[1] >= 100 - 1e-10:
        review.append("DONE beyond project target")
    if have("J1_22_release_ms", "Detect_ms") and interval("J1_22_release_ms", "Detect_ms")[1] > 20 + 1e-10:
        review.append("Detect beyond 20 ms")
    if have("LinkUp_ms", "Pi_link_check_ms"):
        out["observed_check_margin_min_ms"] = interval("LinkUp_ms", "Pi_link_check_ms")[0]
    if have("R18_1_ms", "LinkUp_ms") and interval("R18_1_ms", "LinkUp_ms")[1] >= 200:
        review.append("outside nominal Pi budget")
    out["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return out


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Use B1.14-M-cold.csv")
        rows = [assess(row) for row in reader]
    if not rows or len({r["record"] for r in rows}) != len(rows):
        raise ValueError("Provide measurements and unique scope records")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("events", type=Path)
    try:
        rows = load(cli.parse_args().events)
    except (ValueError, OSError, csv.Error) as exc:
        cli.error(str(exc))
    print(json.dumps(rows, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in rows) else int(any(r["review"] for r in rows)))
