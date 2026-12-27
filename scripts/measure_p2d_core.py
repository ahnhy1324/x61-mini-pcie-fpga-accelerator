"""Evaluate an external D.2 CORE trial capture. Extract the full card package before use."""

import argparse
import csv
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    where = Path(__file__).resolve()
    if where.parent.name == "CORE":
        sys.path.insert(0, str(where.parents[2] / "Checks/Charge"))
from measure_p2d_charge import GROUP, inspect

TRIAL = dict(TP9=171, TP8=484, C18=318, TP10=1362)


def evaluate(stream, summary, **options):
    if (
        summary["rise_us"] != TRIAL
        or summary["profiles"]["CORE"]["io-core"]["uF"] != [38.6, 157.4]
        or summary["profiles"]["CORE"]["core-raw"]["uF"] != [157.4, 20.0]
    ):
        raise ValueError("Use CORE profile with 22 uF at C25 and 100 ohms at R139")
    return inspect(stream, summary, profile="CORE", rise_limits=TRIAL, **options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUP)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--current-limit", choices=["yes", "no", "unknown"], required=True)
    for flag in ("shunt-mohm", "shunt-error-mohm", "diff-error-mv", "rail-error-mv", "edge-error-us"):
        parser.add_argument("--" + flag, type=float, required=True)
    args = vars(parser.parse_args())
    try:
        file = args.pop("capture")
        path = (
            where.with_name("core.json")
            if where.parent.name == "CORE"
            else where.parents[1] / "docs/data/a3-p2d-core.json"
        )
        with file.open(encoding="utf-8-sig", newline="") as f:
            out = evaluate(f, json.loads(path.read_bytes()), **args)
        print(json.dumps(dict(out, record=file.name), indent=2, allow_nan=False))
        sys.exit({"HOLD": 2, "REVIEW": 1, "WITHIN_SAMPLED_PAIR": 0}[out["result"]])
    except (ValueError, OSError, csv.Error, KeyError) as exc:
        parser.error(str(exc))
