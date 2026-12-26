"""B1.12 synthetic edge cases and package correspondence. No measurements."""

import csv
import json
import unittest
from io import StringIO
from pathlib import Path
from zipfile import ZipFile

from check_b1_12_events import FIELDS, screen

ROOT = Path(__file__).resolve().parents[1]


def example(**changes):
    values = "cold,3.35,0,18,126,0,0,1,126.01,28,94,130,159,1450,490,fixture,synthetic"
    return dict(zip(FIELDS, values.split(","), strict=True)) | changes


class TestB112(unittest.TestCase):
    def test_nominal(self):
        result = screen(example())
        self.assertEqual(result["status"], "WITHIN_EVENT_SCREEN")
        self.assertEqual(result["U23_ms"], 108)
        self.assertEqual(result["Pi_remaining_ms"], 41)

    def test_hold_even_if_incomplete(self):
        for changes in ({"R7_peak_upper_mA": "500"}, {"R7_peak_upper_mA": "522.36"}, {"JP1_V": "3.4"}):
            self.assertEqual(screen(example(card_DONE_ms="", **changes))["status"], "HOLD")

    def test_invalid(self):
        for changes in ({"R7_peak_upper_mA": "nan"}, {"TP10_rise_us": "-1"}, {"source_trace": ""}):
            with self.assertRaises(ValueError):
                screen(example(**changes))

    def test_early_release(self):
        for changes in (
            {"R72_1_ms": "18"},
            {"TP2_ms": "125"},
            {"Pi_RST_B_ms": "128"},
            {"Pi_PWR_EN_ms": "128"},
        ):
            self.assertEqual(screen(example(**changes))["status"], "HOLD")
            self.assertEqual(screen(example(Detect_ms="", **changes))["status"], "HOLD")
        self.assertEqual(screen(example(REFCLK_valid_ms="125.91"))["status"], "WITHIN_EVENT_SCREEN")

    def test_review(self):
        for changes in (
            {"R72_1_ms": "18.001"},
            {"REFCLK_valid_ms": "126"},
            {"card_DONE_ms": "127"},
            {"TP10_rise_us": "1302"},
            {"LinkUp_ms": "200"},
            {"Detect_ms": "148"},
            {"LinkUp_ms": ""},
            {"R27_2_ms": "10"},
            {"R7_peak_upper_mA": ""},
        ):
            with self.subTest(**changes):
                self.assertEqual(screen(example(**changes))["status"], "REVIEW")

    def test_assembly(self):
        with ZipFile(ROOT / "review/b1-cem-release-timer/B1.12-MINI-DELAY.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(
                z.read("Verification/check_b1_12_events.py"),
                (ROOT / "scripts/check_b1_12_events.py").read_bytes(),
            )
            data = list(csv.reader(StringIO(z.read("Verification/startup-events.csv").decode())))
            self.assertEqual(data, [FIELDS])
            doc = (ROOT / "docs/manufacturing/b1-12-mini-delay.md").read_bytes()
            self.assertEqual(z.read("START-HERE.md"), doc.split(b"<!-- online -->")[0])
            proof = json.loads(z.read("Verification/B1.12.json"))
            self.assertEqual(proof, json.loads((ROOT / "docs/data/b1-12-mini-delay.json").read_bytes()))
            self.assertEqual(proof["step"]["count"], 133)
            self.assertEqual(len(proof["fabrication"]["channels"]["paths"]), 7)
            self.assertEqual(proof["nodes"]["M_RESET_READY"], ["R72.1", "U23.6", "U3.3"])
            self.assertEqual(proof["nodes"]["M_RAILS_OK"], ["R27.2", "U23.1", "U6.5"])
            rows = proof["comparison"]["per_mesh_mm2"]["0.02"]
            self.assertLess(rows["fast_75"]["total_mA"], 500)
            self.assertGreater(rows["fast_70"]["total_mA"], 500)
            self.assertLess(rows["required_rise_ms_at_70"], 1.303)
            self.assertGreater(rows["required_rise_ms_at_70"], 1.302)
            self.assertEqual([k for k in z.namelist() if k.endswith(".pdf")], ["Review/B1.12.pdf"])


if __name__ == "__main__":
    unittest.main()
