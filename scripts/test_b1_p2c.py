"""Synthetic cases only. No board, Pi or acquisition gear is assumed."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import check_a3_reset_capture as card
from check_b1_p2c import FIELDS, assess, load
from package_b1_p2c import BENCH, P2, additions


def sample(**changes):
    row = dict.fromkeys(FIELDS, "")
    row.update(
        revision="R4.10-P2C",
        fixture="B1.12",
        start_mode="cold",
        scope_record="synthetic",
        edge_error_us="0.05",
        voltage_error_mV="2",
        J1_valid_ms="1",
        CLKREQ_low_ms="1.03",
        REFCLK_valid_ms="74",
        TP1_program_ms="32",
        A3_TP2_init_ms="40",
        TP3_done_ms="96",
        J1_22_release_ms="124.00002",
        U7_5_release_ms="124.001",
        J1_22_pF="5",
        cap_error_pF=".2",
        J1_22_abs_leak_uA="8.5",
        leak_error_uA=".3",
        R7_peak_mA="496.99",
        current_error_mA="3",
        extra_U7_5_edges="0",
        enumerated="yes",
        JP1_min_V="3.366",
        JP1_max_V="3.375",
        TP10_rise_us="1240",
        R28_1_valid_ms=".95",
        R27_2_ms="16",
        R72_1_ms="124",
        R18_1_ms="15",
        B1_TP1_ms="11",
        B1_TP2_ms="124.00001",
        Detect_ms="125",
        LinkUp_ms="137",
        Pi_link_check_ms="140",
        extra_gate_edges="0",
    )
    for name, x in zip(card.WINDOWS, ("3.28", "1.83", "0.1", "3.2", "0.32", "0.83"), strict=True):
        row[name + "_min_V"] = row[name + "_max_V"] = x
    row.update(changes)
    return row


class TestPair(unittest.TestCase):
    def test_cold(self):
        out = assess(sample())
        self.assertEqual(out["result"], "WITHIN_RECORDED_LIMITS")
        self.assertAlmostEqual(out["timer_ms"][0], 107.9999)
        self.assertAlmostEqual(out["observed_check_margin_min_ms"], 2.9999)

    def test_review(self):
        for change in [
            {"LinkUp_ms": "220", "Pi_link_check_ms": "221"},
            {"Detect_ms": ""},
            {"R27_2_ms": ""},
            {"Pi_link_check_ms": ""},
            {"Detect_ms": "144", "LinkUp_ms": "149", "Pi_link_check_ms": "151"},
            {"B1_TP2_ms": "124.1"},
        ]:
            with self.subTest(change=change):
                self.assertEqual(assess(sample(**change))["result"], "REVIEW")

    def test_holds(self):
        for key, x in {
            "R7_peak_mA": "497",
            "TP10_rise_us": "1238",
            "JP1_min_V": "3.363",
            "JP1_max_V": "3.377",
            "R27_2_ms": "124",
            "R72_1_ms": "16",
            "R18_1_ms": "124.001",
            "B1_TP1_ms": "125",
            "B1_TP2_ms": "122",
            "TP3_done_ms": "124",
            "Pi_link_check_ms": "136",
            "extra_gate_edges": "1",
            "extra_U7_5_edges": "1",
            "REFCLK_valid_ms": "123.999",
            "enumerated": "no",
            "R28_1_valid_ms": "10",
            "Detect_ms": "120",
        }.items():
            with self.subTest(key=key):
                self.assertEqual(assess(sample(**{key: x}))["result"], "HOLD")

    def test_invalid(self):
        for key, x in {
            "extra_gate_edges": "0.1",
            "revision": "R2",
            "start_mode": "warm",
            "fixture": "X61",
            "R18_1_ms": "nan",
            "B1_TP2_ms": "-1",
            "JP1_max_V": "3.1",
        }.items():
            with self.assertRaises(ValueError):
                assess(sample(**{key: x}))

    def test_engineering_package(self):
        with ZipFile(BENCH) as b, ZipFile(P2) as a, tempfile.TemporaryDirectory() as tmp:
            for k, v in additions(a, b).items():
                self.assertEqual(b.read(k), v)
                b.extract(k, tmp)
            d = json.loads(b.read("Verification/P2C-window.json"))
            self.assertEqual(d["probes"]["P2C"]["R4.2"]["net"], "GND")
            self.assertEqual(d["probes"]["P2C"]["R5.1"]["xy_mm"], [105.025, 106.83])
            self.assertAlmostEqual(d["ramps"]["aligned"]["done_margin_ms"], 16.8081352)
            self.assertLess(d["ramps"]["2"]["latest_R69_kohm"], d["minimum_R69_kohm_for_100ms"])
            self.assertGreater(d["margin_to_U6_mV"], 150)
            path = Path(tmp) / "Verification/P2C-events.csv"
            with self.assertRaises(ValueError):
                load(path)
            for expected, change in [(0, {}), (1, {"Detect_ms": ""}), (2, {"TP10_rise_us": "1000"})]:
                with path.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerow(sample(**change))
                cmd = [sys.executable, "-E", "check_b1_p2c.py", path.name]
                out = subprocess.run(cmd, cwd=path.parent, capture_output=True, check=False)
                self.assertEqual(out.returncode, expected, out.stderr)
                self.assertEqual(json.loads(out.stdout)[0], assess(sample(**change)))
            with path.open("a", encoding="utf-8", newline="") as f:
                csv.DictWriter(f, fieldnames=FIELDS).writerow(sample())
            with self.assertRaises(ValueError):
                load(path)
