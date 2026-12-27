"""Cross-check a single EBh read burst per synchronized B1.12 boot. This is a measurement screen only."""

import argparse
import csv
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

from a3_config_transfer import RATES


def run_events(path):
    from check_a3_ntc_r4_events import run as legacy_run

    return legacy_run(path)


PINS = {
    "SPI_CLK_SRC": "R16.1 R24.2 U1.U3",
    "SPI_CLK": "R16.2 U6.6",
    "SPI_CS_N": "R23.2 U1.R2 U6.1",
    "SPI_IO0": "R170.2 U1.W2 U6.5",
    "SPI_IO1": "R171.2 U1.V2 U6.2",
    "SPI_IO2": "R25.2 U1.Y2 U6.3",
    "SPI_IO3": "R26.2 U1.W1 U6.7",
}
KEY = ["capture_csv", "source_trace", "fit"]
LANES = [f"U1_IO{i}_{name}_ns" for i in range(4) for name in ("setup", "hold")]
FIELDS = (
    KEY
    + [
        "scope_record",
        "U1_model",
        "opcode",
        "mode_hex",
        "dummy_clocks",
        "U6_VCC_1p7_ms",
        "local_INIT_ms",
        "first_CS_low_ms",
        "first_MCLK_ms",
        "EB_CS_low_ms",
        "quad_first_ms",
        "quad_last_ms",
        "quad_clocks",
        "nominal_MHz",
        "period_min_ns",
        "period_max_ns",
        "high_min_ns",
        "low_min_ns",
        "U6_cmd_setup_ns",
        "U6_cmd_hold_ns",
        "U6_CS_setup_ns",
        "U6_CS_hold_ns",
        "edge_error_ns",
    ]
    + LANES
)


def verify_pins(xml):
    groups = {}
    for net in ET.fromstring(xml).findall("./nets/net"):
        name = net.get("name").split("/")[-1]
        if name not in PINS:
            continue
        nodes = sorted(n.get("ref") + "." + n.get("pin") for n in net.findall("node"))
        if nodes != sorted(PINS[name].split()) or name in groups:
            raise ValueError("Unexpected SPI pin assignment for " + name)
        groups[name] = nodes
    if groups.keys() != PINS.keys():
        raise ValueError("Incomplete SPI probe map")
    return groups


def key(row):
    return tuple(row[k].strip() for k in KEY)


def assess(row, event):
    if set(row) != set(FIELDS) or any(v is None for v in row.values()):
        raise ValueError("Malformed R4-transfer row")
    if key(row) != (event["capture"], event["source_trace"], event["fit"]):
        raise ValueError("SPI row and boot event refer to different records")
    text = KEY + ["scope_record", "U1_model", "opcode", "mode_hex"]
    missing = [k for k in FIELDS if not row[k].strip()]
    values = {k: float(v) for k, v in row.items() if k not in text + missing}
    if not all(math.isfinite(v) and v >= 0 for v in values.values()):
        raise ValueError("Invalid SPI measurement")
    issues = list(event["issues"])
    out = {
        "capture": event["capture"],
        "source_trace": event["source_trace"],
        "fit": event["fit"],
        "scope_record": row["scope_record"],
        "U1_model": row["U1_model"],
        "boot_status": event["status"],
        "missing": missing + event["missing"],
        "issues": issues,
        "status": "HOLD" if event["status"] == "HOLD" else "REVIEW",
    }
    if out["missing"]:
        return out
    if row["U1_model"].strip().lower() in (
        "none",
        "na",
        "n/a",
        "pad",
        "raw",
        "unknown",
        "-",
    ):
        issues.append("No calibrated FPGA receiver timing model")
    if (
        row["opcode"].strip().upper() != "EB"
        or len(row["mode_hex"].strip()) != 2
        or row["mode_hex"].strip().upper()[0] != "F"
        or row["mode_hex"].strip().upper()[1] not in "0123456789ABCDEF"
        or values["dummy_clocks"] != 4
    ):
        issues.append("Expected SPI EBh with Fxh mode and four dummy clocks")
    clocks = int(row["quad_clocks"])
    mhz = values["nominal_MHz"]
    err = 2 * values["edge_error_ns"]
    lo, hi = values["period_min_ns"], values["period_max_ns"]
    if (
        not 2 <= clocks <= 2 * 4194304
        or clocks != values["quad_clocks"]
        or clocks % 2
        or mhz not in RATES
        or err <= 0
        or not 0 < lo <= hi
        or min(values["low_min_ns"], values["high_min_ns"]) <= 0
    ):
        raise ValueError("Invalid clock count, frequency, pulse, period or uncertainty")
    markers = event["markers_ms"]
    init, done = markers["A3_TP2_INIT_ms"], markers["A3_TP3_DONE_ms"]
    align = markers["edge_error_us"] / 1000 + err / 2e6
    first, eb, q0, q1 = (
        values[k]
        for k in ("first_CS_low_ms", "EB_CS_low_ms", "quad_first_ms", "quad_last_ms")
    )
    wait = (first - values["U6_VCC_1p7_ms"]) * 1000 - err / 1000
    span = (q1 - q0) * 1e6
    local = values["local_INIT_ms"]
    initial_clk = values["first_MCLK_ms"]
    cs_ns = (first - local) * 1e6
    clk_ns = (initial_clk - local) * 1e6
    out.update(
        quad_bytes=clocks // 2,
        init_to_cs_ns=cs_ns,
        init_to_clock_ns=clk_ns,
        first_CS_wait_lower_us=wait,
        quad_span_ms=q1 - q0,
        init_to_first_data_ms=q0 - init,
        last_data_to_DONE_ms=done - q1,
    )
    if wait < 20:
        issues.append("U6 supply to first CS below 20 us including uncertainty")
    if (
        abs(local - init) > align
        or cs_ns <= err
        or eb < first
        or done - q1 <= align
        or q1 <= q0
    ):
        issues.append("Check INIT, first CS, EBh, data and DONE synchronization")
    out["init_to_cs_range_ns"] = [cs_ns - err, cs_ns + err]
    if (
        cs_ns - err < 100
        or cs_ns + err > 200
        or clk_ns + err > 150
        or (initial_clk - first) * 1e6 - err < 3
    ):
        issues.append("Check tCSSPI, tCFGX and first command CS setup")
    if eb > first and (eb - initial_clk) * 1e6 - err < 10:
        issues.append("Insufficient separation before second read")
    # Eight opcode, six address, two mode and four dummy clocks before first data.
    if (q0 - eb) * 1e6 - err < 20 * 1000 / (mhz * 1.2):
        issues.append("EBh prefix cannot fit before first data")
    if lo - err < 1000 / (mhz * 1.2) or hi + err > 1000 / (mhz * 0.8):
        issues.append("Measured clock range exceeds the selected MCLK tolerance")
    if span + err < (clocks - 1) * (lo - err) or span - err > (clocks - 1) * (hi + err):
        issues.append("Quad byte count inconsistent with the continuous burst span")
    if values["high_min_ns"] + values["low_min_ns"] > lo + 3 * err:
        issues.append("Impossible pulse widths for shortest period")
    limits = {
        "high_min_ns": max(3.5, 450 / 104),
        "low_min_ns": max(3.5, 450 / 104),
        "U6_cmd_setup_ns": 1,
        "U6_cmd_hold_ns": 2,
        "U6_CS_setup_ns": 3,
        "U6_CS_hold_ns": 3,
    }
    limits.update({k: 5 if "setup" in k else 1 for k in LANES})
    margins = {k: values[k] - err - bound for k, bound in limits.items()}
    out["margin_lower_ns"] = margins
    issues.extend(
        "Insufficient margin at " + k for k, margin in margins.items() if margin <= 0
    )
    if not issues and event["status"] == "WITHIN_EVENT_SCREEN":
        out["status"] = "WITHIN_CAPTURE_SCREEN"
    return out


def run(events, spi):
    boots = run_events(events)
    lookup = {(b["capture"], b["source_trace"], b["fit"]): b for b in boots}
    if len(lookup) != len(boots) or len({b["capture"] for b in boots}) != len(boots):
        raise ValueError("Duplicate boot capture")
    results = []
    with spi.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != FIELDS:
            raise ValueError("Use the R4-transfer.csv header")
        for row in rows:
            if None in row or None in row.values() or key(row) not in lookup:
                raise ValueError("Invalid, duplicate or unmatched SPI capture")
            results.append(assess(row, lookup.pop(key(row))))
    if lookup:
        raise ValueError("Missing SPI rows for one or more boots")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    parser.add_argument("spi", type=Path)
    args = parser.parse_args()
    try:
        result = run(args.events, args.spi)
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False))
    raise SystemExit(int(any(r["status"] != "WITHIN_CAPTURE_SCREEN" for r in result)))
