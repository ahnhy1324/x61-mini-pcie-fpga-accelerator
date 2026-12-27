"""Cross-check B1.12 reset and R4.10 configuration markers against the actual synchronized cold-start capture."""

import argparse
import csv
import json
import math
from pathlib import Path

from check_a3_ntc_r4_capture import inspect

FIELDS = [
    "capture_csv",
    "r_mohm",
    "r_error_mohm",
    "mv_error",
    "fit",
    "jp1_error_mv",
    "R28_1_3p003_ms",
    "R27_2_ms",
    "R72_1_ms",
    "Pi_RST_B_ms",
    "Pi_PWR_EN_ms",
    "REFCLK_valid_ms",
    "B1_TP2_PERST_ms",
    "A3_TP2_INIT_ms",
    "A3_TP3_DONE_ms",
    "A3_R4_2_PERST_ms",
    "Detect_ms",
    "LinkUp_ms",
    "A3_J1_3p003_ms",
    "A3_J1_7_LOW_ms",
    "edge_error_us",
    "source_trace",
]


def assess(row, capture):
    """All channels on the same timebase. Keep the 100 ms design target distinct from actual PERST."""
    if set(row) != set(FIELDS) or any(row[k] is None for k in FIELDS):
        raise ValueError("Invalid R4.10 event columns")
    if not row["source_trace"].strip() or not row["capture_csv"].strip():
        raise ValueError(
            "Provide both the original scope trace name and capture CSV name"
        )
    if row["fit"] not in ("default", "100p_8n2", "four"):
        raise ValueError("fit must be default, 100p_8n2 or four")
    trial = row["fit"] == "100p_8n2"
    four = row["fit"] == "four"
    if not (trial or four) and row["jp1_error_mv"].strip():
        raise ValueError("jp1_error_mv is for bench trials only")
    raw = inspect(
        capture,
        float(row["r_mohm"]),
        float(row["r_error_mohm"]),
        float(row["mv_error"]),
        trial=trial,
        four=four,
        jp1_error_mv=float(row["jp1_error_mv"]) if trial or four else None,
    )
    issues = list(raw["issues"])
    missing = [k for k in FIELDS[6:-1] if not row[k].strip()]
    t = {k: float(row[k]) for k in FIELDS[6:-1] if k not in missing}
    if not all(math.isfinite(v) for v in t.values()) or t.get("edge_error_us", 1) <= 0:
        raise ValueError("Use finite markers and a positive absolute edge error")
    stop = raw["verdict"] == "HOLD" or raw["peak_upper_A"] >= 0.5
    result = {
        "capture": row["capture_csv"],
        "source_trace": row["source_trace"],
        "fit": row["fit"],
        "issues": issues,
        "missing": missing,
        "waveform": raw,
        "markers_ms": t,
    }
    program = raw["crossing_90_us"].get("PROGRAM_N")
    if program is None:
        missing.append("A3_TP1_PROGRAM_90")
    release = t.get("B1_TP2_PERST_ms")
    for key in ["R72_1_ms", "Pi_RST_B_ms", "Pi_PWR_EN_ms"]:
        if release is not None and key in t and t[key] > release:
            issues.append("Mini PERST preceded " + key)
            stop = True
    if {"R27_2_ms", "R72_1_ms"} <= t.keys():
        result["U23_ms"] = delta = t["R72_1_ms"] - t["R27_2_ms"]
        uncertainty = 2 * t.get("edge_error_us", 0) / 1000
        if delta - uncertainty < 104.6150 or delta + uncertainty > 111.6709:
            issues.append("Check U23 timing and retrigger")
        if delta <= 0:
            stop = True
    # A3 sees the rail after the fixture and socket. R28 is upstream.
    # B1.12 in 3.3 V-only mode has no second rail to wait for.
    if {"A3_J1_3p003_ms", "edge_error_us"} <= t.keys():
        valid = t["A3_J1_3p003_ms"]
        e = 2 * t["edge_error_us"] / 1000
        if valid + e < raw["crossing_10_us"].get("JP1", math.inf) / 1000:
            issues.append("Slot valid marker precedes input power")
        if "A3_J1_7_LOW_ms" in t:
            low = t["A3_J1_7_LOW_ms"]
            if low + e < raw["crossing_10_us"].get("JP1", math.inf) / 1000:
                issues.append("CLKREQ already low before the supply rose. Check off-state leakage")
            # The request may be asserted during the rising ramp.
            result["CLKREQ_delay_upper_us"] = upper = (low - valid + e) * 1000
            if upper > 100 and not math.isclose(upper, 100, abs_tol=1e-9, rel_tol=0):
                issues.append("CLKREQ assertion later than 100 us including uncertainty")
        if release is not None:
            result["slot_to_PERST_lower_ms"] = hold = release - valid - e
            if hold < 1 and not math.isclose(hold, 1, abs_tol=1e-12, rel_tol=0):
                issues.append("Mini PERST less than 1 ms after slot power including uncertainty")
                if release + e < valid:
                    stop = True
    if not missing:
        # Two independent marker errors. PROGRAM is the first 90% sample, not an interpolated edge.
        err = 2 * t["edge_error_us"] / 1000
        zero, u6, rst, clk = (
            t[k]
            for k in ("R28_1_3p003_ms", "R27_2_ms", "Pi_RST_B_ms", "REFCLK_valid_ms")
        )
        init, done, card, detect, link = (t[k] for k in FIELDS[13:18])
        start = program / 1000
        first_reset = min(card, release)
        gates = {
            "R72_1": t["R72_1_ms"],
            "Pi_RST_B": rst,
            "Pi_PWR_EN": t["Pi_PWR_EN_ms"],
        }
        gate = max(gates.values())
        result["last_gate_candidates"] = [
            pin for pin, ts in gates.items() if gate - ts <= err
        ]
        result["B1_after_last_gate_ms"] = release - gate
        result["Pi_reset_from_R28_ms"] = rst - zero
        if raw["ramp"]["last_sample_us"] < 1000 * link + t["edge_error_us"]:
            issues.append("R7 waveform ends before LinkUp with uncertainty")
        if card + err < max(t["R72_1_ms"], rst, t["Pi_PWR_EN_ms"]):
            issues.append("A3 reset release precedes the last gate input")
            stop = True
        result.update(
            program_ms=start,
            program_to_INIT_ms=init - start,
            INIT_to_DONE_ms=done - init,
            DONE_from_R28_ms=done - zero,
            target_margin_lower_ms=100 - (done - zero) - err,
            DONE_before_reset_lower_ms=first_reset - done - err,
            REFCLK_setup_lower_ms=first_reset - clk - err,
            Pi_remaining_lower_ms=200 - (link - rst) - err,
            card_minus_B1_reset_ms=card - release,
        )
        if (
            zero + err < raw["crossing_10_us"].get("JP1", math.inf) / 1000
            or zero >= start
        ):
            issues.append("Check timebase alignment between JP1, R28 and A3 PROGRAM")
        if u6 - zero - err < 11.3766:
            issues.append("U6 release too early or unresolved")
        if start - zero <= err or init - start <= err or done - init <= err:
            issues.append("Check A3 PROGRAM, INIT and DONE sequence on the scope")
        if result["target_margin_lower_ms"] <= 0:
            issues.append(
                "100 ms comparison has no margin, independent of delayed B1 reset"
            )
        result["target_100ms_met"] = result["target_margin_lower_ms"] > 0
        if result["DONE_before_reset_lower_ms"] <= 0:
            issues.append("DONE not resolved before both reset releases")
        if result["REFCLK_setup_lower_ms"] < 0.1:
            issues.append("REFCLK setup below 100 us including uncertainty")
        if card < release - err:
            issues.append("A3 reset appears to precede B1 output")
        if (
            detect - max(release, card) < err
            or detect - card + err > 20
            or link - detect < err
            or result["Pi_remaining_lower_ms"] <= 0
        ):
            issues.append("Check reset, Detect, LinkUp and Pi timeout")
    result["status"] = (
        "HOLD" if stop else "REVIEW" if issues or missing else "WITHIN_EVENT_SCREEN"
    )
    result["delayed_bench_only"] = bool(
        not stop
        and not missing
        and issues
        == ["100 ms comparison has no margin, independent of delayed B1 reset"]
    )
    return result


def run(path):
    results = []
    with path.open(newline="", encoding="utf-8-sig") as stream:
        data = csv.DictReader(stream, strict=True)
        if data.fieldnames != FIELDS:
            raise ValueError("Use the R4.10 events CSV with both TP2 and both J1 markers")
        for row in data:
            name = row["capture_csv"]
            if not name or Path(name).name != name:
                raise ValueError("Provide a CSV filename in the same directory")
            with (path.parent / name).open(newline="", encoding="utf-8-sig") as capture:
                results.append(assess(row, capture))
    if not results:
        raise ValueError("No measured events to check")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        results = run(args.csv)
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(results, indent=2, allow_nan=False, ensure_ascii=False))
    raise SystemExit(int(any(r["status"] != "WITHIN_EVENT_SCREEN" for r in results)))
