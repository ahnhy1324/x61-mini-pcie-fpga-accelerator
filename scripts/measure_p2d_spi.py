"""D.1, B1.14-M. Join one continuous EBh data burst to each calibrated cold capture."""

import argparse
import csv
import json
import math
from pathlib import Path

from check_a3_ntc_transfer import FIELDS, KEY
from check_a3_ntc_transfer import assess as burst
from check_b1_14_cold import FIELDS as BASE
from check_b1_14_cold import assess
from measure_p2d_x5r import COLUMNS, cold

SPI = FIELDS[len(KEY) :]
MORE = [
    "U1_duty_min_pct",
    "U1_duty_max_pct",
    "duty_error_pct",
    "U6_clk_high_min_ns",
    "U6_clk_low_min_ns",
    "U6_clk_edge_min_V_ns",
    "slope_error_V_ns",
    "U6_first_CS_setup_ns",
    "U6_first_high_ns",
    "U6_first_low_ns",
    "U6_deselect_min_ns",
    "U6_first_MHz",
    "freq_error_MHz",
    "extra_clock_edges",
    "extra_CS_edges",
]
HEADER = ["artwork", "population", "R173_kohm", *SPI, *MORE]


def inspect(boot, serial):
    if set(serial) != set(HEADER) or None in serial.values() or serial["artwork"] != "D.1":
        raise ValueError("Use P2D-SPI.csv for artwork D.1")
    if set(boot) == set(BASE):
        mode, result = "X7R", assess(boot)
    elif set(boot) == set(COLUMNS):
        mode, result = "P2D-X5R", cold(boot)
    else:
        raise ValueError("Use a B1.14-M or P2D-X5R cold template")
    rec = result["record"]
    if (serial["population"], serial["scope_record"].strip(), serial["R173_kohm"]) != (
        mode,
        rec,
        result["R173_kohm"],
    ):
        raise ValueError("Wrong population, R173 or scope record")
    review, hold = result["review"], result["hold"]
    result.update(artwork="D.1", population=mode)
    markers = {
        "A3_TP2_INIT_ms": "A3_TP2_init_ms",
        "A3_TP3_DONE_ms": "TP3_done_ms",
        "edge_error_us": "edge_error_us",
    }
    missing = [k for k in markers.values() if not boot[k].strip()] + [
        k for k in SPI + MORE if not serial[k].strip()
    ]
    for k in ("extra_clock_edges", "extra_CS_edges"):
        if serial[k].strip():
            edges = float(serial[k])
            if not edges.is_integer() or edges < 0:
                raise ValueError("Invalid edge count")
            if edges:
                hold.append("unexpected transitions " + k)
    if missing:
        review.append("incomplete timing " + ", ".join(missing))
    else:
        ids = dict(zip(KEY, (rec, rec, mode), strict=True))
        event = dict(
            capture=rec,
            source_trace=rec,
            fit=mode,
            issues=[],
            missing=[],
            status="WITHIN_EVENT_SCREEN",
            markers_ms={k: float(boot[v]) for k, v in markers.items()},
        )
        data = burst({k: serial[k] for k in SPI} | ids, event)
        review.extend(data["issues"])
        result["transfer"] = {
            k: data[k]
            for k in (
                "quad_bytes",
                "init_to_cs_range_ns",
                "first_CS_wait_lower_us",
                "quad_span_ms",
                "last_data_to_DONE_ms",
                "margin_lower_ns",
            )
        }
        v = {k: float(serial[k]) for k in MORE}
        if any(
            not math.isfinite(x)
            or x < 0
            or (("error" in k or k.startswith("U")) and x == 0)
            or (k.endswith("edges") and not x.is_integer())
            for k, x in v.items()
        ):
            raise ValueError("Invalid uncertainty, edge count or timing")
        if not v["U1_duty_min_pct"] <= v["U1_duty_max_pct"] <= 100:
            raise ValueError("Duty extrema")
        if (
            v["U1_duty_min_pct"] - v["duty_error_pct"] < 40
            or v["U1_duty_max_pct"] + v["duty_error_pct"] > 60
        ):
            review.append("MCLK duty")
        dt = 2 * float(serial["edge_error_ns"])
        if min(v["U6_clk_high_min_ns"], v["U6_clk_low_min_ns"]) - dt < 450 / 104:
            review.append("EBh pulse width at flash")
        if v["U6_clk_high_min_ns"] + v["U6_clk_low_min_ns"] > float(serial["period_min_ns"]) + 3 * dt:
            review.append("flash pulse widths versus shortest period")
        if v["U6_clk_edge_min_V_ns"] - v["slope_error_V_ns"] < 0.1:
            review.append("clock edge slower than 0.1 V/ns")
        if v["U6_first_CS_setup_ns"] - dt < 3 or v["U6_deselect_min_ns"] - dt < 10:
            review.append("first CS setup or read separation")
        if min(v["U6_first_high_ns"], v["U6_first_low_ns"]) - dt < 450 / 50:
            review.append("first read clock pulses")
        if abs(v["U6_first_MHz"] - 2.4) + v["freq_error_MHz"] > 0.48:
            review.append("initial clock rate")
        if float(serial["nominal_MHz"]) > 19.4:
            review.append("high rate requires separate receiver timing qualification")
        # Even a short first command needs an opcode and a 24-bit address.
        fastest = v["U6_first_MHz"] + v["freq_error_MHz"]
        gap = (float(serial["EB_CS_low_ms"]) - float(serial["first_MCLK_ms"])) * 1e6
        if gap - dt < 31 * 1000 / fastest + 3 + max(10, v["U6_deselect_min_ns"] - dt):
            review.append("insufficient room for slow address and subsequent EBh read")
        if v["U6_first_high_ns"] + v["U6_first_low_ns"] - 2 * dt > 1000 / max(
            1.92, v["U6_first_MHz"] - v["freq_error_MHz"]
        ):
            review.append("first pulse widths versus header rate")
        if boot["J1_valid_ms"].strip():
            if (
                float(serial["U6_VCC_1p7_ms"]) - float(boot["J1_valid_ms"])
                <= 0.001 * float(boot["edge_error_us"]) + dt / 2e6
            ):
                hold.append("flash power before or unresolved at J1")
        if boot["TP9_5_ms"].strip() and boot["TP1_program_ms"].strip():
            if not float(boot["TP9_5_ms"]) < float(serial["U6_VCC_1p7_ms"]) < float(boot["TP1_program_ms"]):
                review.append("U6 power versus TP9 and PROGRAM_N")
        result["transfer"]["actual_MHz_setting"] = float(serial["nominal_MHz"])
        result["transfer"]["U1_model"] = serial["U1_model"]
    result["result"] = "HOLD" if hold else "REVIEW" if review else "WITHIN_RECORDED_LIMITS"
    return result


def table(path, headers):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames not in headers:
            raise ValueError("Wrong header " + str(path))
        rows = {}
        for row in reader:
            if None in row.values() or None in row:
                raise ValueError("Malformed record")
            k = row["scope_record"].strip()
            if not k or k in rows:
                raise ValueError("Missing or duplicate record")
            rows[k] = row
        if not rows:
            raise ValueError("No captures")
        return rows


def pair(boots, transfers):
    a = table(boots, [BASE, COLUMNS])
    b = table(transfers, [HEADER])
    if a.keys() != b.keys():
        raise ValueError("Record mismatch")
    return [inspect(a[k], b[k]) for k in a]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cold", type=Path)
    p.add_argument("spi", type=Path)
    args = p.parse_args()
    try:
        results = pair(args.cold, args.spi)
    except (OSError, csv.Error, ValueError, OverflowError) as exc:
        p.error(str(exc))
    print(json.dumps(results, indent=2, allow_nan=False))
    raise SystemExit(2 if any(r["hold"] for r in results) else int(any(r["review"] for r in results)))
