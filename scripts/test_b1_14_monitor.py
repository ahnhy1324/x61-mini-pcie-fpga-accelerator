"""B1.14-M population, cold and interrupted starts. Synthetic tests only."""

import csv
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_b1_14_cold import FIELDS, assess, load
from check_b1_14_monitor import ARCHIVE, audit_monitor
from test_a3_p2d import CAL, synth
from test_b1_13 import record


def trial(**changes):
    base = record(
        revision="R4.10-P2D",
        fixture="B1.14-M",
        C134_min_V="3.28",
        C134_max_V="3.38",
        C134_allowance_mV="3",
        all_contacts_verified="yes",
        USB_C_attached="no",
        R173_kohm="57.6",
        current_limit_engaged="no",
    )
    base.pop("CN10_1V5_valid_ms")
    base.pop("TP10_rise_us")
    for pad, marks in {
        "TP9": (6, 6.08, 6.75, 6.84),
        "TP8": (8, 8.08, 8.75, 8.84),
        "C18": (10, 10.08, 10.75, 10.84),
        "TP10": (12, 12.2, 13.44, 13.6),
    }.items():
        base.update({f"{pad}_{pct}_ms": str(t) for pct, t in zip((5, 10, 90, 98), marks, strict=True)})
    base.update(changes)
    return base


class Monitor(unittest.TestCase):
    def test_archive(self):
        self.assertEqual(set(audit_monitor()["residual"]), {"coarse", "fine"})

    def test_cold(self):
        ok = assess(trial())
        self.assertEqual(ok["result"], "WITHIN_RECORDED_LIMITS", ok)
        self.assertFalse(ok["release"])
        for kw in (
            dict(R7_peak_mA="497"),
            dict(USB_C_attached="yes"),
            dict(current_limit_engaged="yes"),
            dict(R69_2_continuity="no"),
            dict(R69_2_ground_short="yes"),
            dict(all_contacts_verified="no"),
            dict(C134_min_V="3.007"),
            dict(C134_allowance_mV="2.24"),
            dict(J1_3V3_min_V="3.004"),
            dict(TP10_90_ms="13.438"),
            dict(REFCLK_valid_ms="107.302"),
            dict(extra_gate_edges="1"),
            dict(J1_valid_ms="7.41"),
            dict(R27_2_ms="1.1"),
            dict(R72_1_ms="5"),
            dict(Pi_link_check_ms="136"),
            dict(enumerated="no"),
            dict(TP3_done_ms="108"),
        ):
            self.assertEqual(assess(trial(**kw))["result"], "HOLD", kw)
        for kw in (
            dict(C134_allowance_mV=""),
            dict(OUT_high_observed_ms="250"),
            dict(extra_gate_edges=""),
            dict(Pi_link_check_ms="137"),
            dict(R7_peak_mA=""),
        ):
            self.assertEqual(assess(trial(**kw))["result"], "REVIEW", kw)
        for kw in (
            dict(fixture="B1.14"),
            dict(revision="R4.10-P2C"),
            dict(C134_min_V="nan"),
            dict(edge_error_us="0"),
            dict(current_error_mA="inf"),
            dict(extra_gate_edges="0.1"),
            dict(R173_kohm="75"),
        ):
            with self.assertRaises(ValueError):
                assess(trial(**kw))

    def test_stage_gaps(self):
        for first, second, t in (("TP9", "TP8", 8), ("TP8", "C18", 10), ("C18", "TP10", 12)):
            for dt, result in ((0.01, "HOLD"), (0, "REVIEW"), (-0.01, "WITHIN_RECORDED_LIMITS")):
                q = assess(trial(**{first + "_98_ms": str(t + dt)}))
                self.assertEqual(q["result"], result, q)
                self.assertAlmostEqual(q["gap_min_us"][first + " to " + second], -dt * 1000 - 0.1)
        for pad in ("TP9", "TP8", "C18", "TP10"):
            incomplete = trial(**{pad + "_5_ms": ""})
            self.assertEqual(assess(incomplete)["result"], "REVIEW")
            with self.assertRaises(ValueError):
                assess(trial(**{pad + "_90_ms": "0"}))

    def test_cli(self):
        with ZipFile(ARCHIVE) as z, tempfile.TemporaryDirectory() as tmp:
            prefix = "Verification/"
            script = Path(z.extract(prefix + "check_b1_14_cold.py", tmp))
            path = Path(z.extract(prefix + "B1.14-M-cold.csv", tmp))
            with self.assertRaises(ValueError):
                load(path)
            for result, kw in ((0, {}), (1, dict(C134_allowance_mV="")), (2, dict(TP10_90_ms="12.4"))):
                with path.open("w", newline="") as f:
                    w = csv.DictWriter(f, FIELDS)
                    w.writeheader()
                    w.writerow(trial(**kw))
                p = subprocess.run([sys.executable, "-I", script, path], capture_output=True)
                self.assertEqual(p.returncode, result, p.stderr)
                self.assertFalse(json.loads(p.stdout)[0]["release"])
            with path.open("a", newline="") as f:
                csv.DictWriter(f, FIELDS).writerow(trial())
            with self.assertRaises(ValueError):
                load(path)
            restart = runpy.run_path(z.extract(prefix + "check_b1_14_m_restart.py", tmp))["inspect"]
            self.assertEqual(restart(synth(), **CAL)["fixture"], "B1.14-M")
            self.assertEqual(restart(synth(high="5.2"), **CAL)["result"], "HOLD")
            thermal = runpy.run_path(z.extract(prefix + "check_a3_thermal_captures.py", tmp))
            with self.assertRaises(ValueError):
                thermal["assess_file"](Path(z.extract(prefix + "P2D-thermal.csv", tmp)))
            for profile, steady, gradient, ok in (
                ("ntc_57k6", "57.05", "6", False),
                ("ntc_71k5", "60", "5.7", True),
                ("ntc_71k5", "60", "5.71", False),
            ):
                row = dict(
                    zip(
                        thermal["NTC_COLUMNS"],
                        ["test", "trace", "synthetic", profile, steady, gradient, "1", "1", "72"],
                        strict=True,
                    )
                )
                self.assertEqual(
                    thermal["assess_row"](row, thermal["NTC_COLUMNS"], thermal["NTC_PROFILES"])["passed"],
                    ok,
                )
