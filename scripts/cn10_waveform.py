"""Read the CN10 current channel and integrate linearly interpolated samples."""

import csv
import math
from array import array

TRACE = ["t_ns", "slot_mA"]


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
        if t != (j * dt if j else 0):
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
    area = math.fsum(data[: n + 1]) - (data[0] + data[n]) * 0.5
    best, at, residual = area, 0, 0.0
    delta = data[n] - data[0]
    for j in range(1, len(data) - n):
        right = data[j + n] - data[j]
        if delta > 0 > right:
            x = delta / (delta - right)
            top = area + 0.5 * delta * x
            if top > best:
                best, at = top, j - 1 + x
        inc = 0.5 * (delta + right) - residual
        new = area + inc
        residual = (new - area) - inc
        area, delta = new, right
        if area > best:
            best, at = area, j
    return {"start_ms": at * dt_ns / 1e6, "mean_mA": best / n}
