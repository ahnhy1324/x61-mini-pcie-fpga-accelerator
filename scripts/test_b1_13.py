"""Independent packaged B1.13 checks and synthetic Pi timing records."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_b1_13 import FIELDS, assess, load, timing
from package_b1_p2c import BENCH, P2, ROOT, verify
from test_b1_p2c import sample

ARCHIVE = BENCH.with_name("B1.13-MINI-POR.zip")


def record(**changes):
    row = sample(
        fixture="B1.13",
        R27_2_ms="3.7",
        R72_1_ms="107.4",
        B1_TP2_ms="107.40001",
        J1_22_release_ms="107.40002",
        U7_5_release_ms="107.401",
        OUT_high_observed_ms="251",
        R69_2_continuity="yes",
        R69_2_ground_short="no",
    )
    row.update(changes)
    return row


class Por(unittest.TestCase):
    def test_screen(self):
        self.assertEqual(assess(record())["result"], "WITHIN_RECORDED_LIMITS")
        for kw in (
            {"R69_2_ground_short": "yes"},
            {"R69_2_continuity": "no"},
            {"R72_1_ms": "8"},
            {"extra_gate_edges": "2"},
            {"R7_peak_mA": "497.1"},
            {"R27_2_ms": "1.8"},
            {"J1_valid_ms": "8"},
            {"Pi_link_check_ms": "134"},
            {"TP10_rise_us": "1238"},
        ):
            self.assertEqual(assess(record(**kw))["result"], "HOLD", kw)
        for kw in (
            {"OUT_high_observed_ms": "250"},
            {"OUT_high_observed_ms": ""},
            {"R69_2_continuity": ""},
        ):
            self.assertEqual(assess(record(**kw))["result"], "REVIEW", kw)
        for kw in (
            {"fixture": "B1.12"},
            {"start_mode": "warm"},
            {"OUT_high_observed_ms": "inf"},
            {"OUT_high_observed_ms": "-1"},
            {"R69_2_continuity": "maybe"},
        ):
            with self.assertRaises(ValueError):
                assess(record(**kw))

    def test_package(self):
        with ZipFile(ARCHIVE) as b, ZipFile(P2) as a:
            report = json.loads(b.read("Verification/B1.13.json"))
            self.assertEqual(report, json.loads((ROOT / "docs/data/b1-13-mini-por.json").read_bytes()))
            expected = timing()
            for case in expected["ramps"].values():
                case["done_margin_ms"] = case["ready_ms"][0] - report["comparison"]["done_ms"]
            self.assertEqual(report["comparison"]["timing"], json.loads(json.dumps(expected)))
            self.assertEqual(report["probes"], {"B1.13": verify(b, "B1.13"), "P2C": verify(a, "P2C")})
            self.assertIn(
                b"B1.13_ROUTED_", b.read("hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pro")
            )
            self.assertEqual(report["probes"]["B1.13"]["R69.2"]["net"], "M_RESET_READY")
            for key in ["erc", "drc", "unconnected", "parity"]:
                self.assertEqual(report[key], 0)
            for key in ["opens", "shorts", "unprobed_islands"]:
                self.assertEqual(report["recovered"][key], 0)
            self.assertEqual(report["recovered"]["barrel_contacts"], {"4": 527})
            self.assertEqual(report["recovered"]["conductors"], report["nets"])
            self.assertEqual(report["recovered"]["synthetic_short"], [["M_3V3", "M_TIMER_DIV"]])
            self.assertEqual(report["recovered"]["synthetic_open"], ["M_RESET_READY"])
            self.assertEqual(report["step"]["count"], report["fitted"])
            self.assertEqual(sum(p["labels"] for p in report["labels"].values()), 325)
            for p in report["labels"].values():
                self.assertEqual(p["wire_hits"] + p["label_hits"], 0)
            self.assertEqual(
                b.read("START-HERE.md"),
                (ROOT / "docs/manufacturing/b1-13-mini-por.md").read_bytes().split(b"<!-- online -->")[0],
            )
            for item in ("check_b1_13", "check_b1_p2c", "check_a3_reset_capture"):
                self.assertEqual(
                    b.read("Verification/" + item + ".py"), (ROOT / "scripts" / (item + ".py")).read_bytes()
                )

    def test_limits(self):
        with ZipFile(ARCHIVE) as z:
            report = json.loads(z.read("Verification/B1.13.json"))
        c = report["comparison"]
        self.assertFalse(c["release"] or c["measured"])
        self.assertAlmostEqual(c["ramps"]["2"]["Pi_margin_ms"], 4.2217, places=3)
        self.assertLess(c["ramps"]["1"]["Pi_margin_ms"], 0)
        self.assertLess(c["ramps"]["aligned"]["done_margin_ms"], 5)
        for mesh in c["contacts"]["meshes"].values():
            self.assertGreater(mesh["5"]["U33_residual_mV"], 3)
            self.assertLess(mesh["3"]["U33_residual_mV"], 0)
        case = report["power"]["cases"]["bench_max_controlled"]
        self.assertLess(case["R7_upper_mA"], 500)
        self.assertTrue(all(x["overlaps_mA"]["U5+U46"] > 500 for x in case["meshes"].values()))

    def test_standalone(self):
        with tempfile.TemporaryDirectory() as tmp, ZipFile(ARCHIVE) as z:
            for member in z.namelist():
                if member.startswith("Verification/") and member.endswith((".py", "events.csv")):
                    z.extract(member, tmp)
            path = Path(tmp) / "Verification/B1.13-events.csv"
            with self.assertRaises(ValueError):
                load(path)
            for code, kw in [(0, {}), (1, {"OUT_high_observed_ms": "220"}), (2, {"extra_gate_edges": "1"})]:
                with path.open("w", encoding="utf8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    w.writeheader()
                    w.writerow(record(**kw))
                result = subprocess.run(
                    [sys.executable, "check_b1_13.py", path.name],
                    cwd=path.parent,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(json.loads(result.stdout), load(path))
            with path.open("a", encoding="utf8", newline="") as f:
                csv.DictWriter(f, fieldnames=FIELDS).writerow(record())
            with self.assertRaises(ValueError):
                load(path)
