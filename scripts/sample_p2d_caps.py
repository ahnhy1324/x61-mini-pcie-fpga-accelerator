"""Refresh the typical operating-point samples manually, outside CAD generation."""

import json
from pathlib import Path

from p2d_x5r import LARGE, MEDIUM, SMALL
from sample_p2c_caps import SIM, TEMP, read

CURVES = Path("docs/data/a3-p2d-x5r-curves.json")
BIAS = {SMALL: ([1.89], 1.0), MEDIUM: ([1.89, 2.625, 3.597], 0.5), LARGE: ([1.89, 2.625], 0.1)}


def collect():
    out = {
        "source": SIM,
        "type": TEMP,
        "scope": "Murata typical data only. Separate minima over 0 and -25 through 85 degC, 0.5 degC grid.",
        "parts": {},
    }
    for part, (dc, high) in BIAS.items():
        rows = out["parts"][part] = []
        for c in read(part, TEMP, dc, [0.01, high]):
            if (
                c["x_unit"] != "degC"
                or c["caption2"] != f"capacitance, DC{c['dc']}V, AC{float(c['ac'])}Vrms"
            ):
                raise ValueError(c["caption2"])
            points = {float(t[0]): float(v[0]) for t, v, _ in c["data"]}
            if not set(points) >= {i / 2 for i in range(-50, 171)}:
                raise ValueError("Incomplete temperature sweep")
            keep = {-25, 0, 25, 50, 60, 65, 75, 85}
            for low in (-25, 0):
                keep.add(min((t for t in points if low <= t <= 85), key=points.get))
            rows.append(
                {
                    "DC_V": float(c["dc"]),
                    "AC_Vrms": float(c["ac"]),
                    "C_uF": [[t, round(points[t], 8)] for t in sorted(keep)],
                }
            )
        if {(q["DC_V"], q["AC_Vrms"]) for q in rows} != {(v, a) for v in dc for a in (0.01, high)}:
            raise ValueError(part)
    return out


if __name__ == "__main__":
    CURVES.write_text(
        json.dumps(collect(), indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
