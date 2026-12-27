"""Regression tests use synthetic traces only."""
import csv
import io
import json
import math
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_x61_slot_capture import EVENTS, FIELDS, TRACE, VOLTS, assess, highest, read_samples
from extract_x61_slot import CARD


def row(**kw):
    r = dict.fromkeys(FIELDS, "")
    r.update(trace_csv="input.csv", original_trace="synthetic", state="boot",
             current_error_mA=".2", edge_error_us="2", voltage_error_mV="1")
    r.update(zip(EVENTS, map(str, [1, 2, 2.05, 3, 15, 25, 90, 110, 110.001])))
    r.update(zip(VOLTS, map(str, [3.2, 3.4, 3.2, 3.4, .01, .4, 2.4, 3.35])))
    r.update(kw)
    return r


def trace(count=200001, value=470):
    return io.StringIO("t_ns,slot_mA\n"+"".join(f"{j*5000},{value}\n" for j in range(count)))


class Samples(unittest.TestCase):
    def test_moving_peak_between_grid_points(self):
        result = highest([0, 10, 0], 100, 100)
        self.assertAlmostEqual(result["mean_mA"], 7.5)
        self.assertEqual(result["start_ms"], .00005)
        self.assertIsNone(highest([0, 10, 0], 100, 300))
        self.assertEqual(highest([0, 10, 0], 100, 200)["mean_mA"], 5)

    def test_last_window(self):
        r = highest([0]*12+[1, 2, 3], 500, 1000)
        self.assertEqual(r["mean_mA"], 2)
        self.assertEqual(r["start_ms"], .006)

    def test_irregular_or_nonfinite(self):
        for text in ("0,2\n10,2\n21,3", "0,nan\n10,3", "1,2\n3,3", "0,2\n10000,2", "0,1\n0,2"):
            with self.assertRaises(ValueError):
                read_samples(io.StringIO("t_ns,slot_mA\n"+text))

    def test_boot(self):
        r = assess(row(), trace())
        self.assertEqual(r["result"], "WITHIN_RECORDED_LIMITS")
        self.assertAlmostEqual(r["timing"]["CLKREQ_latest_us"], 54)
        self.assertAlmostEqual(r["timing"]["DONE_lead_min_ms"], 19.996)
        self.assertEqual(r["normal_1s"]["upper_mA"], 470.2)

    def test_missing_and_short(self):
        r = assess(row(CN10_1v5_valid_ms=""), trace(25001))
        self.assertEqual(r["result"], "REVIEW")
        self.assertTrue(any("1v5" in m for m in r["review"]))
        self.assertIsNone(r["normal_1s"])

    def test_missing_rail_cannot_hide_early_reset(self):
        r = assess(row(CN10_1v5_valid_ms="", J1_perst_ms="89"), trace(25001))
        self.assertEqual(r["result"], "HOLD")
        self.assertTrue(any("DONE" in i for i in r["hold"]))
        self.assertNotIn("both_valid_ms", r["timing"])

    def test_time_and_voltage_uncertainty(self):
        r = assess(row(J1_perst_ms="90.002", R4_perst_ms="90.003",
                       CLKREQ_low_ms="2.097", REFCLK_valid_ms="89.905",
                       U7_a_high_min_V="2.0007", U7_vcc_min_V="3.0008"), trace(25001))
        self.assertEqual(r["result"], "HOLD")
        for reason in ["CLKREQ", "REFCLK", "U7_a_high", "U7_vcc", "DONE"]:
            self.assertTrue(any(reason in n for n in r["hold"]), r)
        self.assertLess(r["timing"]["DONE_from_J1_max_ms"], 100)

    def test_time_target_is_not_host_reset(self):
        r = assess(row(TP3_done_ms="104"), trace())
        self.assertEqual(r["result"], "REVIEW")
        self.assertGreater(r["timing"]["DONE_lead_min_ms"], 0)

    def test_cold_no_wake(self):
        cold = dict.fromkeys(FIELDS, "")
        cold.update(trace_csv="cold.csv", original_trace="synthetic",
                    state="cold_no_wake", current_error_mA=".01")
        for value, wanted in [(4.99, "WITHIN_RECORDED_LIMITS"), (5, "HOLD")]:
            r = assess(cold, trace(value=value))
            self.assertEqual(r["result"], wanted)
            self.assertIsNone(r["peak_100us"]["limit_mA"])

    def test_peak_limit(self):
        r = assess(row(), trace(25001, 2749.9))
        self.assertTrue(any("peak_100us" in i for i in r["hold"]))
        with self.assertRaises(ValueError):
            assess(row(current_error_mA="-1"), trace(20))


class Model(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(Path("docs/data/a3-r410-slot.json").read_bytes())

    def test_currents(self):
        cases = self.data["cases"]
        self.assertEqual(len(cases), 13)
        for c in cases.values():
            self.assertEqual(len(c["stages"]), 6)
            for r in c["stages"].values():
                self.assertAlmostEqual(sum(r["J1_A"].values()), r["card_A"], places=9)
                self.assertAlmostEqual(sum(r["GND_A"].values()), r["card_A"]+.004007, places=9)
                self.assertLessEqual(r["U7_min_ball_V"], r["U7_V"])
                self.assertGreaterEqual(r["U7_max_ball_V"], r["U7_V"])
                self.assertAlmostEqual(r["hold_mV"]-r["release_mV"], 68.53638, places=4)
                if c["point"] != "source":
                    self.assertAlmostEqual(r["pad_"+c["point"]+"_V"], c["target_V"])
        self.assertLess(self.data["change"]["U7_V"], .00012)
        self.assertLess(self.data["change"]["release_mV"], .28)

    def test_contact_and_source_are_separate(self):
        cases = self.data["cases"]
        main = cases["three_min"]["stages"]
        self.assertAlmostEqual(main["U46"]["card_A"], .522187, places=5)
        self.assertAlmostEqual(main["overlap"]["card_A"], .626241, places=5)
        self.assertGreater(main["overlap"]["U7_min_ball_V"], 3.)
        self.assertGreater(main["U46"]["perst_high_needed_V"], 2.)
        self.assertLess(cases["low_source"]["stages"]["U46"]["U7_V"], 3.)
        low = cases["low_extra"]["stages"]
        self.assertGreater(low["U46"]["hold_mV"], 0)
        self.assertLess(low["overlap"]["hold_mV"], 0)

    def test_release(self):
        with ZipFile(CARD) as z:
            for key, columns in [("events", FIELDS), ("current", TRACE)]:
                data = io.StringIO(z.read("Checks/X61-"+key+".csv").decode())
                self.assertEqual(list(csv.reader(data)), [columns])
            for path, member in [("scripts/check_x61_slot_capture.py", "Checks/check_x61_slot_capture.py"),
                                 ("docs/x61-slot-margin.md", "docs/x61-slot-margin.md")]:
                self.assertEqual(z.read(member), Path(path).read_bytes())
            self.assertEqual(json.loads(z.read("docs/data/a3-r410-slot.json")), self.data)
            self.assertEqual(self.data["revision"], json.loads(z.read("Checks/power-check.json"))["revision"])
            pre = json.loads(z.read("Checks/R4-C167.json"))["inputs"]
            self.assertEqual(pre["A3_SLOT_uF"], {"C134": 2.2, "C5": .1})
            self.assertAlmostEqual(self.data["precharge_sensitivity"]["direct_plus20_uF"],
                                   1.2*math.fsum(pre["A3_SLOT_uF"].values()))


if __name__ == "__main__":
    unittest.main()
