"""R4.10 quantitative hardware checks. All boot samples below are synthetic fixtures."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from a3_config_transfer import bench_reset, envelope
from check_a3_ntc_transfer import FIELDS, LANES, assess, run, verify_pins

ARCHIVE = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip")


class Transfer(unittest.TestCase):
    def test_distribution(self):
        with ZipFile(ARCHIVE) as z:
            model = json.loads(z.read("Checks/R4-transfer.json"))
            self.assertEqual(
                z.read("Checks/R4-transfer.csv").decode().strip(), ",".join(FIELDS)
            )
            self.assertEqual(
                model.pop("probe_nets"), verify_pins(z.read("Checks/net.xml"))
            )
            spi = json.loads(z.read("Checks/R4-spi.json"))
            self.assertAlmostEqual(spi["IO1_branch_mm"], 0, places=5)
            self.assertAlmostEqual(
                spi["IO1_U1_to_U6_planar_mm"] + spi["IO1_branch_mm"], 7.104773
            )
            base = json.loads(z.read("Checks/R4-C167.json"))
            trial = json.loads(z.read("Checks/R4-timing-trial.json"))
            four = json.loads(z.read("Checks/R4-four.json"))
            self.assertEqual(model, envelope(spi["budget"], base, trial, four))
            for file in (
                "a3_config_transfer.py",
                "check_a3_ntc_transfer.py",
                "check_a3_ntc_r4_events.py",
            ):
                self.assertEqual(
                    z.read("Checks/" + file), (Path("scripts") / file).read_bytes()
                )
        self.assertEqual(model["frame_subtotal_bytes"], 582274)
        self.assertEqual(model["with_56_ebr_bytes"], 712082)
        self.assertEqual(model["compressed_floor"] + 56 * model["ebr_bytes"], 228114)
        self.assertEqual(len(model["rows"]), 48)
        for r in model["rows"]:
            b = r["max_quad_bytes"]
            ms = 2 / (800 * r["MHz"])
            self.assertLess(r["fixed_ms"] + b * ms, r["deadline_ms"])
            self.assertGreaterEqual(r["fixed_ms"] + (b + 1) * ms, r["deadline_ms"])
            self.assertEqual(r["read40_ns"] > 0, r["MHz"] <= 19.4)
            if r["deadline_ms"] == 100 and r["read40_ns"] > 0:
                if r["MHz"] == 19.4:
                    table = {"default": (169273, 30), "100p_8n2": (210686, 48),
                             "four": (236149, 56), "four_late": (230922, 56)}
                    self.assertEqual((b, r["max_distinct_ebr_optimistic"]), table[r["fit"]])
                else:
                    self.assertLess(b, 228114)

    def test_pi_delay(self):
        rig = Path("review/b1-cem-release-timer/B1.12-MINI-DELAY.zip")
        with ZipFile(ARCHIVE) as card, ZipFile(rig) as b1:
            model = json.loads(card.read("Checks/R4-reset.json"))
            args = [
                card.read("Checks/net.xml"),
                b1.read("Verification/net.xml"),
                json.loads(card.read("Checks/power-check.json"))["B1_12"]["timing"],
                json.loads(card.read("Checks/R4-transfer.json")),
            ]
            self.assertEqual(model, bench_reset(*args))
            with self.assertRaises(ValueError):
                bench_reset(
                    args[0],
                    args[1].replace(b"M_PI_PERST_N", b"TEST_DISCONNECT"),
                    *args[2:],
                )
        self.assertEqual(len(model["rows"]), 12)
        self.assertAlmostEqual(model["default_19p4_ms"], 169.950, places=3)
        for r in model["rows"]:
            self.assertEqual(r["host_ms"] == 200, r["transfer_margin_ms"] > 0)
            self.assertGreater(r["link_window_left_ms"], 0)
            self.assertEqual(
                r["release_ms"], [max(r["host_ms"], v) for v in r["ready_ms"]]
            )

    def setUp(self):
        self.event = {
            "capture": "boot.csv",
            "fit": "default",
            "source_trace": "fixture",
            "issues": [],
            "missing": [],
            "status": "WITHIN_EVENT_SCREEN",
            "markers_ms": {
                "A3_TP2_INIT_ms": 72,
                "A3_TP3_DONE_ms": 89,
                "edge_error_us": 1,
            },
        }
        self.sample = {
            "capture_csv": "boot.csv",
            "source_trace": "fixture",
            "fit": "default",
            "scope_record": "synthetic",
            "U1_model": "fixture",
            "opcode": "EB",
            "mode_hex": "FF",
            "dummy_clocks": "4",
            "U6_VCC_1p7_ms": "6",
            "first_CS_low_ms": "72.00011",
            "local_INIT_ms": "72",
            "first_MCLK_ms": "72.000125",
            "EB_CS_low_ms": "72.1",
            "quad_first_ms": "72.11",
            "quad_last_ms": "88.49395",
            "quad_clocks": "327680",
            "nominal_MHz": "19.4",
            "period_min_ns": "49.5",
            "period_max_ns": "50.5",
            "high_min_ns": "24",
            "low_min_ns": "24",
            "U6_cmd_setup_ns": "4",
            "U6_cmd_hold_ns": "3",
            "U6_CS_setup_ns": "9",
            "U6_CS_hold_ns": "9",
            "edge_error_ns": "0.15",
            **{k: "7" if "setup" in k else "2" for k in LANES},
        }

    def test_synthetic_burst(self):
        result = assess(self.sample, self.event)
        self.assertEqual(result["status"], "WITHIN_CAPTURE_SCREEN", result)
        self.assertEqual(result["quad_bytes"], 163840)
        self.assertAlmostEqual(result["init_to_cs_ns"], 110)
        self.assertAlmostEqual(result["init_to_cs_range_ns"][0], 109.7)
        for first in ("72.00005", "72.0001", "72.0001002"):
            early = assess(self.sample | {"first_CS_low_ms": first}, self.event)
            self.assertEqual(early["status"], "REVIEW")
            self.assertTrue(any("tCSSPI" in e for e in early["issues"]))
        for field, value in {
            "opcode": "03",
            "mode_hex": "AF",
            "dummy_clocks": "6",
            "U1_model": "raw",
            "first_CS_low_ms": "72.00032",
            "local_INIT_ms": "71.9",
            "U6_VCC_1p7_ms": "71.981",
            "first_MCLK_ms": "72.00019",
            "quad_first_ms": "72.10001",
            "quad_last_ms": "89.2",
            "quad_clocks": "5000",
            "period_min_ns": "42",
            "high_min_ns": "4",
            "U6_cmd_hold_ns": "2.2",
            "U6_CS_setup_ns": "3.2",
            "U6_cmd_setup_ns": "1.1",
            **{k: "5.2" if "setup" in k else "1.2" for k in LANES},
        }.items():
            with self.subTest(field=field):
                self.assertEqual(
                    assess(self.sample | {field: value}, self.event)["status"], "REVIEW"
                )
        for col in FIELDS[3:]:
            self.assertEqual(
                assess(self.sample | {col: ""}, self.event)["status"], "REVIEW"
            )
        self.assertEqual(
            assess(self.sample, self.event | {"status": "HOLD"})["status"], "HOLD"
        )
        self.assertEqual(
            assess(self.sample, self.event | {"status": "REVIEW"})["status"], "REVIEW"
        )

    def test_bad_input(self):
        for bad in (
            {"quad_clocks": "51"},
            {"quad_clocks": "327680.1"},
            {"U6_VCC_1p7_ms": "-1"},
            {"edge_error_ns": "0"},
            {"period_max_ns": "nan"},
            {"first_MCLK_ms": "inf"},
            {"source_trace": "second"},
            {"fit": "100p_8n2"},
        ):
            with self.assertRaises(ValueError):
                assess(self.sample | bad, self.event)

    def test_join(self):
        with (
            TemporaryDirectory() as temp,
            patch("check_a3_ntc_transfer.run_events", return_value=[self.event]),
        ):
            path = Path(temp) / "R4-transfer.csv"
            for n in (0, 1, 2):
                with path.open("w", newline="") as out:
                    writer = csv.DictWriter(out, fieldnames=FIELDS)
                    writer.writeheader()
                    writer.writerows([self.sample] * n)
                if n == 1:
                    self.assertEqual(
                        run(None, path)[0]["status"], "WITHIN_CAPTURE_SCREEN"
                    )
                else:
                    with self.assertRaises(ValueError):
                        run(None, path)
