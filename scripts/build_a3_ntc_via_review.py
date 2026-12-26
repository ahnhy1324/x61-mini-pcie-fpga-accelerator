"""Build the offline via inspection page directly from the current A3 NTC RFQ."""

import csv
import io
import json
from math import dist
from pathlib import Path
from zipfile import ZipFile

LAYERS = ["F", "In1", "In2", "In3", "In4", "In5", "In6", "B"]
FAST = {f"{pair}_{p}" for pair in ("HOST_RX", "HOST_TX", "FPGA_TX", "REFCLK", "CLK_AC") for p in "PN"}
FAST.update(("USB_DP", "USB_DM", "USB_DP_PORT", "USB_DM_PORT"))


def build(directory: Path):
    with ZipFile(directory / "A3-NTC-FIRST-ARTICLE-RFQ.zip") as f:

        def table(name, folder="CAM"):
            return list(csv.DictReader(io.StringIO(f.read(folder + "/" + name).decode("utf-8-sig"))))

        fills = {
            (float(r["CAD X mm"]), float(r["CAD Y mm"])): r["SMT lands"] or "근접 " + r["nearby openings"]
            for r in table("A3-via-in-pad.csv")
        }
        cases = json.loads(f.read("Checks/A3-NTC-drill-envelope.json"))["board_copper_scenarios"]
        rows = table("A3-NTC-all-via-process.csv")
        inner = {
            (float(r["CAD x mm"]), float(r["CAD y mm"])): r
            for r in table("A3-NTC-inner-clearance.csv", "Checks")
        }
        assert len(inner) == len(rows) == 657

    sites = []
    for row in rows:
        at = float(row["CAD x mm"]), float(row["CAD y mm"])
        drill = float(row["CAM x mm"]), float(row["CAM y mm"])
        names = row["net"].lstrip("/")
        data = inner.pop(at)
        assert data["net"] == row["net"] and data["Type VII"] == row["Type VII"]
        old = data["prior exception gap mm"]
        ring = [
            round(
                1000 * (float(row[k + ".Cu land mm"]) - float(row["design d mm"])) / 2
                - 1000 * dist(at, (drill[0], -drill[1])),
                5,
            )
            for k in LAYERS
        ]
        sites.append(
            {
                "n": names,
                "x": at[0],
                "y": at[1],
                "cam": drill,
                "r": ring,
                "d": round(float(row["design d mm"]) * 1000),
                "high": names in FAST,
                "pin": fills.get(at, ""),
                "other": row["foreign net"],
                "side": row["layer"],
                "inner32": round(1000 * float(data["gap mm"]), 5),
                "innerSide": data["layer"],
                "innerNet": data["foreign net"],
                "old32": round(1000 * float(old), 5) if old else None,
                "gap": round(float(row["gap + 0um"]) * 1000, 5),
                "error": round(dist(at, (drill[0], -drill[1])) * 1000, 5),
            }
        )
        assert bool(sites[-1]["pin"]) == (row["Type VII"] == "True")
        for case in cases:
            delta = case["additional_tool_diameter_um"]
            assert abs(min(ring) - delta / 2 - float(row[f"ring + {delta}um"]) * 1000) <= 0.00002
    assert len(sites) == 657 and len(fills) == 190
    assert not inner and sum(q["old32"] is not None for q in sites) == 7
    for case in cases:
        delta = case["additional_tool_diameter_um"]
        low = [q for q in sites if min(q["r"]) - delta / 2 - 20 < 76.2]
        gaps = [q["inner32"] + (32 - delta) / 2 for q in sites]
        below = [q for q, gap in zip(sites, gaps, strict=True) if gap < 228.6]
        test = next(x for x in case["inner_hole_to_foreign_copper"] if x["minimum_gap_mm"] == 0.2286)
        assert len(below) == test["count"] and sum(bool(q["pin"]) for q in below) == test["type_vii_count"]
        assert abs(min(gaps) - 1000 * case["minimum_inner_hole_to_foreign_copper_mm"]) <= 0.00002
        check = case["via_annular_ring"][0]
        assert len(low) == check["count"]
        assert sum(bool(q["pin"]) for q in low) == check["type_vii_count"]
    template = Path(__file__).with_name("a3_ntc_vias.html").read_text(encoding="utf8")
    payload = json.dumps(sites, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (directory / "A3-NTC-vias.html").write_text(
        template.replace("{{SITES}}", payload), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1] / "review/a3-ntc-push-pull")
