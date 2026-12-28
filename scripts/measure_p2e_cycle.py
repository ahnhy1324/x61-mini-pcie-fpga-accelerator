"""Review one B1.14-ME + P2E E.1 power-only interruption. Standard library, no instrument control."""

import argparse
import csv
import json
import math
from pathlib import Path

PINS = ["ME_TP11", "D6_3", "U2_1", "TP7", "TP9", "TP8", "C18_1", "R14_2", "TP39", "TP10"]
HEADER = ["time_us", "ME_TP8_minus_TP9_mV", "ME_JP1_2_V", "ME_TP2_V", *(p + "_V" for p in PINS)]
MIN = (1.480, 0.505, 1.223, 3.003, 1.80, 1.045, 2.375, 1.48, 1.8, 2.375)
MAX = (1.575, 1.575, 3.45, 3.45, 1.89, 1.155, 2.625, 1.89, 3.45, 2.625)
PROFILES = {"default": (57600, 10000), "pair": (2870, 499), "early": (49900, 10000), "late": (71500, 10000)}


def verify_fit(profile, ohms, relative_error):
    """Cold, isolated component values, before fitting. Check the actual pair against one profile."""
    if profile not in PROFILES or len(ohms) != 2 or not 0 < relative_error < 0.001:
        raise ValueError("Specify both isolated resistor readings, profile and instrument uncertainty")
    for i, (v, r) in enumerate(zip(ohms, PROFILES[profile], strict=True)):
        if not math.isfinite(v) or abs(v - r) + abs(v) * relative_error > r * (0.001 + 5 * 25e-6):
            raise ValueError(f"Check R{173 + i} before installation. Do not energize a mixed pair.")


def inspect(
    source,
    model,
    *,
    profile,
    ohms,
    relative_error,
    shunt_mohm,
    shunt_error_mohm,
    diff_error_mv,
    rail_error_mv,
    edge_error_us,
    current_limit,
):
    verify_fit(profile, ohms, relative_error)
    if (model["board"], model["fixture"], model["release"]) != ("P2E E.1", "B1.14-ME", False):
        raise ValueError("Use P2E E.1 with B1.14-ME")
    cfg = model["options"][profile]
    if tuple(cfg["rail"]["ohm"]) != PROFILES[profile]:
        raise ValueError("Check the fitted pair and assembly data")
    r, dr, dm, e, dt = shunt_mohm, shunt_error_mohm, diff_error_mv, rail_error_mv / 1000, edge_error_us
    if (
        not all(math.isfinite(x) and x > 0 for x in (r, dr, dm, e, dt))
        or dr >= r
        or e >= 0.008425
        or dt >= 25
    ):
        raise ValueError("Calibrate the shunt, voltage and time channels")
    hold, review = set(), set()
    if current_limit == "yes":
        hold.add("Supply in current limit")
    elif current_limit != "no":
        review.add("Verify current limit log")
    if r + dr > 10.67625 or (500 * (r - dr) - 2000 * dm) / (r + dr) < model["R7_model_mA"] - 1e-7:
        review.add("Recalculate R7 margin with actual uncertainties")
    reader = csv.reader(source, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError("Expected " + ",".join(HEADER))
    peak = -math.inf
    begin = last = prev = quiet = down = pre = active = None
    stage = "idle"
    high = [0] * len(PINS)
    partial = 0
    maxgap = 0
    rows = []
    progress = 0
    first_falling = False
    minimum_output = math.inf
    rising_peak = [0.0, 0.0]
    for count, line in enumerate(reader, start=2):
        if len(line) != len(HEADER):
            raise ValueError(f"Missing columns at {count}")
        t, mv, jp, rst, *v = map(float, line)
        if not all(map(math.isfinite, (t, mv, jp, rst, *v))) or (last is not None and t <= last):
            raise ValueError(f"Non-finite sample or time reversal at {count}")
        if begin is None:
            begin = t
        else:
            maxgap = max(maxgap, t - last)
        last = t
        if mv > peak:
            peak = mv
            when = t
        if mv < -dm:
            hold.add("Reverse current across R7")
        if jp - e < 3.361575 or jp + e > 3.378425:
            hold.add("3V3 not retained in range")
        if rst - e < -0.05 or rst + e > 0.8:
            hold.add("Fixture reset not held")
        for k, y in enumerate(v):
            if y - e < -0.05 or y + e > MAX[k] + 1e-9:
                hold.add(PINS[k] + " outside bounds")
        slot, sense, en, vin, io, core, raw, pg, on, out = v
        low = slot + e < 0.1
        disabled = en + e < 0.45 and sense + e < 0.1 and on + e < 0.35 and pg + e < 0.1
        dark = disabled and max(vin, io, core, raw, out) + e < 0.1
        if stage == "idle":
            if low:
                if not dark:
                    hold.add("Pretrigger backfeed or enable")
                prev = (t, *v)
                continue
            if prev is None or prev[0] - begin - 2 * dt < 100:
                raise ValueError("Need 100 us quiet pretrigger at 3V3 only")
            stage = "rise"
        if stage == "rise":
            if (active is None or slot + e >= 1.480) and sense - e > slot + e + 0.030:
                hold.add("D6.3 exceeds 1V5 during first rise")
            rising_peak[0] = max(rising_peak[0], mv)
            partial = max(partial, out)
            if active is None and slot - e >= 1.480:
                active = t
            if active is not None and slot + e < 1.480:
                stage = "fall"
                if progress < 4 or partial - e < 0.25 or partial + e > 2.10:
                    hold.add("Interrupt only during the U46 ramp")
                down = t
                minimum = list(v)
                was_low = False
            else:
                for k, y in enumerate(v):
                    if y < high[k] - 0.020 - 2 * e:
                        hold.add("First rise dip " + PINS[k])
                    high[k] = max(high[k], y)
                if (
                    (io - e > 0.10 and vin + e < 2.66)
                    or (core - e > 0.10 and io + e < 1.72)
                    or (raw - e > 0.10 and core + e < 1.045)
                ):
                    hold.add("First buck sequencing")
                if progress == 0 and sense - e > 0.505:
                    progress = 1
                if en - e > 1.223 and progress == 1:
                    progress = 2
                if (
                    progress == 2
                    and raw - e >= 2.375
                    and pg - e > 0.505
                    and io - e >= 1.8
                    and core - e >= 1.045
                ):
                    progress = 3
                if on - e >= 0.8 and progress == 3 and pg - e > 0.505:
                    progress = 4
                if (
                    (en - e > 1.223 and progress < 2)
                    or (vin - e > 0.05 and progress < 2)
                    or (on - e >= 0.35 and progress < 3)
                    or (on - e >= 0.8 and progress < 4)
                    or (out - e >= 0.05 and progress < 4)
                ):
                    hold.add("Unexpected first enable sequence")
                continue
        if stage == "fall":
            for k, y in enumerate(v):
                if y > minimum[k] + 0.020 + 2 * e and k != 9:
                    hold.add("Shutdown rebound " + PINS[k])
                minimum[k] = min(y, minimum[k])
            first_falling |= out < partial - 0.020 - 2 * e
            if first_falling:
                minimum_output = min(minimum_output, out)
                if out > minimum_output + 0.020 + 2 * e:
                    hold.add("Interrupted ramp rebound")
            partial = max(partial, out)
            if partial + e > 2.10:
                hold.add("First ramp not interrupted below 2.10 V")
            if was_low and not low:
                hold.add("Early restart before discharge")
            was_low |= low
            if low and dark:
                quiet = prev = (t, *v)
                stage = "quiet"
            elif slot - e >= 1.480:
                hold.add("Re-enabled before residual rails were low")
            continue
        if stage == "quiet":
            if low:
                if not dark:
                    hold.add("Off interval rebound")
                prev = (t, *v)
                continue
            pre = prev[0] - quiet[0] - 2 * dt
            if pre < 1200000:
                review.add("Less than 1.2 s with residual rails below 100 mV")
            rows.append(prev)
            stage = "restart"
        if stage == "restart":
            if sense - e > slot + e + 0.030:
                hold.add("D6.3 exceeds 1V5 during restart")
            if low:
                hold.add("Multiple interruptions")
            rising_peak[1] = max(rising_peak[1], mv)
            rows.append((t, *v))
    if stage != "restart" or len(rows) < 3 or rows[-1][0] - rows[1][0] < 1100:
        raise ValueError("Incomplete rise, interrupted ramp, quiet interval or restart")
    if maxgap > 1.000001:
        review.add("Sample gap above 1 us")
    if min(rising_peak) <= dm:
        review.add("Unresolved current on at least one start")
    upper = (max(0, peak) + dm) * 1000 / (r - dr)
    if upper >= 500 - 1e-9:
        hold.add("500 mA including error")
    ts, *vs = zip(*rows)

    def early(k, level):
        for j, y in enumerate(vs[k]):
            if y + e >= level:
                return ts[max(0, j - 1)] - dt
        return math.inf

    def settled(k, level):
        for j in range(len(ts) - 1, -1, -1):
            if vs[k][j] - e <= level:
                return ts[j + 1] + dt if j + 1 < len(ts) else math.inf
        return ts[0] + dt

    tops = []
    for k, wave in enumerate(vs):
        tail = [y for x, y in zip(ts, wave, strict=True) if x >= ts[-1] - 1000]
        top = sum(tail) / len(tail)
        tops.append(top)
        if (
            min(tail) - e < MIN[k]
            or max(tail) - min(tail) > 0.02
            or settled(k, 0.98 * (top + e)) > ts[-1] - 1000
        ):
            hold.add(PINS[k] + " unstable last millisecond")
        best = 0.0
        for y in wave:
            if y < best - 0.02 - 2 * e:
                hold.add("Restart dip " + PINS[k])
            best = max(best, y)
    delays = {}

    def guard(name, start, end, minimum=0.0):
        gap = end - start
        if math.isfinite(gap):
            delays[name] = gap
        if not math.isfinite(gap) or gap <= minimum:
            hold.add(name + " short or unresolved")

    if not any(y - e >= 1.48 for y in vs[0]):
        hold.add("No 1V5 supply")
    guard("sense_to_enable", settled(1, 0.505), early(2, 1.223))
    guard("enable_to_VIN", settled(2, 1.223), early(3, 0.10))
    for i, j in ((3, 4), (4, 5), (5, 6), (6, 8)):
        guard(
            PINS[i] + "_to_" + PINS[j], settled(i, 0.98 * (tops[i] + e)), early(j, 0.35 if j == 8 else 0.10)
        )
    guard("PG_to_ON", settled(7, 0.505), early(8, 0.35))
    guard("ON_to_output", settled(8, 0.8), early(9, 0.10))
    if delays.get("C18_1_to_TP39", 0) < cfg["timing"]["guard_us"]["U5_to_U46"]:
        review.add("RAW to ON shorter than charge separation estimate")
    for k in (3, 4, 5, 6, 9):
        guard(
            PINS[k] + "_10_90",
            settled(k, 0.10 * (tops[k] + e)),
            early(k, 0.90 * (tops[k] - e)),
            cfg["rise_us"][PINS[k]],
        )
    joint = 0.0
    left = 0
    gate = early(8, 0.35)
    for i, t in enumerate(ts):
        if t < gate or t - ts[0] < 50:
            continue
        while t - ts[left + 1] >= 50:
            left += 1
        span = t - ts[left] - 2 * dt
        joint = max(
            joint,
            1200 * sum(c * max(0, vs[j][i] - vs[j][left] + 2 * e) for j, c in ((6, 20), (9, 20.6))) / span,
        )
    if joint >= cfg["joint_mA"]:
        review.add("Joint positive 50 us charge reaches model budget")
    return dict(
        board=model["board"],
        fixture=model["fixture"],
        profile=profile,
        release=False,
        result="HOLD" if hold else "REVIEW" if review else "WITHIN_SAMPLED_CYCLE",
        hold=sorted(hold),
        review=sorted(review),
        peak_upper_mA=upper,
        peak_us=when,
        partial_peak_V=partial,
        quiet_lower_us=pre,
        off_to_quiet_us=quiet[0] - down,
        max_gap_us=maxgap,
        delays_lower_us=delays,
        joint_mA=joint,
        model_joint_mA=cfg["joint_mA"],
        readings_ohm=ohms,
        relative_error=relative_error,
        shunt_mohm=r,
        shunt_error_mohm=dr,
        diff_error_mv=dm,
        rail_error_mv=rail_error_mv,
        edge_error_us=dt,
        current_limit=current_limit,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--ohms", type=float, nargs=2, required=True, metavar=("R173", "R174"))
    parser.add_argument("--current-limit", choices=["yes", "no", "unknown"], required=True)
    for name in (
        "relative-error",
        "shunt-mohm",
        "shunt-error-mohm",
        "diff-error-mv",
        "rail-error-mv",
        "edge-error-us",
    ):
        parser.add_argument("--" + name, type=float, required=True)
    kw = vars(parser.parse_args())
    try:
        path = Path(__file__).with_name("Cycle.json")
        if not path.exists():
            path = Path(__file__).resolve().parents[1] / "docs/data/a3-p2e-cycle.json"
        with kw.pop("capture").open(newline="", encoding="utf-8-sig") as source:
            result = inspect(source, json.loads(path.read_bytes()), **kw)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, csv.Error, OSError, KeyError) as exc:
        parser.exit(2, f"{exc}\n")
    raise SystemExit(2 if result["hold"] else 1 if result["review"] else 0)
