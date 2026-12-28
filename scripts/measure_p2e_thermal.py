"""Check measured E.1 thermal bounds. Use only the profile actually fitted on that sample."""

import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path

from check_a3_thermal_captures import NTC_COLUMNS, assess_row

PROFILES = {
    "ntc_57k6": (Decimal("55.90"), Decimal("62.65")),
    "ntc_71k5": (Decimal("61.15"), Decimal("68.85")),
    "pair_2870_499": (Decimal("55.85"), Decimal("62.65")),
    "p2e_49k9": (Decimal("52.45"), Decimal("58.70")),
}


def review(path):
    runs = []
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(NTC_COLUMNS):
            raise ValueError("Use the E.1 thermal capture template")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Incomplete or extra columns")
            verdict = assess_row(row, NTC_COLUMNS, PROFILES)
            runs.append({**{key: row[key] for key in NTC_COLUMNS[:4]}, **verdict})
    if not runs:
        raise ValueError("No measured cases")
    return dict(board="P2E E.1", release=False, runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("json", type=Path)
    args = parser.parse_args()
    try:
        report = review(args.csv)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    except (ValueError, OSError) as e:
        parser.exit(2, f"{e}\n")
    raise SystemExit(int(any(not r["passed"] for r in report["runs"])))
