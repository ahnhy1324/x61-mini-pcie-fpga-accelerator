"""D.2 host checker, fixture binding, current conservation and cold-start error cases."""

import csv
import json
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from check_b1_14_package import CARD
from check_card_core_monitor_connectivity import read_netlist
from measure_p2d_cn10 import FIELDS, SLEEP_FIELDS, assess, assess_sleep

ROOT = Path(__file__).resolve().parents[1]
M1 = ROOT / "review/x61-cn10-m1/X61-CN10-M1-ENGINEERING.zip"


class D2CN10(unittest.TestCase):
    def test_drive_and_reset(self):
        with ZipFile(CARD) as card, ZipFile(M1) as probe:
            model = json.loads(probe.read("Checks/P2D-CN10.json"))
            report = json.loads(probe.read("Checks/Validation.json"))
            self.assertEqual(model, json.loads((ROOT / "docs/data/a3-p2d-cn10.json").read_bytes()))
            self.assertEqual(model["card"], report["physical"]["card_reference"])
            self.assertEqual(model["card"], CARD.name)
            self.assertEqual(model["artwork"], "D.2")
            self.assertFalse(model["measured"] or model["release"])
            self.assertEqual(probe.read("Checks/P2D-events.csv").decode().strip().split(","), FIELDS)
            self.assertEqual(probe.read("Checks/P2D-sleep.csv").decode().strip().split(","), SLEEP_FIELDS)
            for f in ["cn10_waveform.py", "measure_p2d_cn10.py"]:
                self.assertEqual(probe.read("Checks/" + f), (ROOT / "scripts" / f).read_bytes())
            nets, parts = read_netlist(BytesIO(card.read("Checks/net.xml")))
            for key, val in model["signals"].items():
                self.assertEqual({r + "." + pin for r, pin in nets[key]}, set(val.split()))
            self.assertEqual(model["U7"], parts["U7"][2])
            self.assertTrue({("U2", "1"), ("U2", "5"), ("R31", "1"), ("U33", "2")} <= nets["SELECTED_3V3"])
            self.assertTrue({("Q1", "1"), ("U33", "3")} <= nets["SLOT_3V3"])
            for pin in ("1", "6", "28", "48"):
                self.assertTrue(
                    any(k.startswith("unconnected-") and v == {("J1", pin)} for k, v in nets.items())
                )
            self.assertIn(("U7", "1"), nets["IO_1V8"])
            self.assertIn(("U7", "2"), nets["GND"])
            self.assertIn(("R4", "2"), nets["GND"])
            self.assertEqual(nets["PERST_1V8_N"], {("U7", "5"), ("U1", "R1")})
            for pin in (6, 28, 48, 36, 38):
                self.assertTrue(
                    any(
                        k.startswith("unconnected-") and ("J1", str(pin)) in nodes
                        for k, nodes in nets.items()
                    )
                )
            fit = json.loads((ROOT / "docs/data/a3-p2d-fit.json").read_bytes())
            stations = list(
                csv.DictReader(
                    (ROOT / "docs/manufacturing/a3-p2d-clearance.csv")
                    .read_text(encoding="utf8")
                    .splitlines()
                )
            )
            self.assertEqual(len(stations), 297)
            self.assertEqual(fit["inspection_STEP_solids_reimported"], len(stations))
            self.assertEqual(fit["A3"], CARD.name)
            self.assertEqual(fit["shared_gold_finger_flashes"], 52)
            mounted = {
                r["Ref"]
                for r in csv.DictReader(StringIO(card.read("Assembly/P2D-CPL.csv").decode("utf-8-sig")))
            }
            self.assertEqual({r["ref"] for r in stations}, mounted)
            self.assertEqual(len(mounted), 296)
            self.assertFalse(mounted & set(model["DNP"]))
            self.assertEqual(fit["assembly"]["J3_laminate_intersection_mm3"], 0)

    def test_envelopes(self):
        model = json.loads((ROOT / "docs/data/a3-p2d-cn10.json").read_bytes())
        self.assertEqual(set(model["assemblies"]), {"X7R", "X5R"})
        for fit in model["assemblies"].values():
            self.assertEqual(len(fit["cases"]), 13)
            self.assertLess(fit["max_mesh_delta"]["card_A"], 0.000045)
            for case in fit["cases"].values():
                self.assertEqual(len(case["stages"]), 8)
                for name, r in case["stages"].items():
                    self.assertAlmostEqual(sum(r["J1_A"].values()), r["card_A"])
                    self.assertAlmostEqual(sum(r["GND_A"].values()), r["card_A"] + 0.004010)
                    self.assertLess(r["U7_contact_mV"], 5)
                    self.assertLess(abs(r["R4_delta_mV"]), 0.1)
                    if "IO" in name:
                        self.assertIsNone(r["U7_min_V"])
                    else:
                        self.assertGreater(r["U7_min_V"], 1.8)
                        self.assertLess(r["U7_max_V"], 1.89)
                    if case["point"] != "source":
                        self.assertAlmostEqual(r["pad_" + case["point"] + "_V"], case["target_V"])
            cases = fit["cases"]
            self.assertLess(cases["typ_source"]["stages"]["U46"]["card_A"], 0.5)
            self.assertGreater(cases["three_50"]["stages"]["CORE"]["card_A"], 0.5)
            self.assertGreater(cases["three_50"]["stages"]["U46"]["card_A"], 0.5)
            self.assertLess(cases["low_extra"]["stages"]["U5+U46"]["hold_mV"], 0)
            self.assertLess(cases["low_source"]["stages"]["U46"]["pad_min_V"], 3.003)
            self.assertGreater(cases["three_50"]["at_500_mA"]["U46"]["equality_us"], 2900)

    def setUp(self):
        vals = [
            "P2D-D.2",
            "synthetic",
            "trial",
            "a.csv",
            500,
            1,
            1,
            0.2,
            1,
            4,
            92,
            23,
            24,
            95,
            97,
            97.001,
            3.1,
            3.3,
            1.83,
            1.87,
            0.1,
            0.5,
            2.1,
            3.3,
        ]
        self.sample = dict(zip(FIELDS, map(str, vals), strict=True))

    def trace(self, end=101):
        return StringIO("t_ns,slot_mA\n" + "".join(f"{i * 5000},480\n" for i in range(end * 200 + 1)))

    def test_stream(self):
        result = assess(self.sample, self.trace(1000))
        self.assertEqual(result["state"], "WITHIN_SAMPLED_LIMITS")
        self.assertFalse(result["release"])
        self.assertAlmostEqual(result["window"]["1s"]["upper_mA"], 481)
        self.assertEqual(assess(self.sample, self.trace())["state"], "REVIEW")

    def test_mini_card_windows_and_independent_stop(self):
        for level, duration, window in [(2750, 101, "100us"), (1100, 1000, "1s")]:
            sample = dict(self.sample, slot_limit_mA="3100")
            trace = StringIO(self.trace(duration).getvalue().replace(",480\n", f",{level}\n"))
            result = assess(sample, trace)
            self.assertEqual(result["state"], "HOLD")
            self.assertAlmostEqual(result["window"][window]["margin_mA"], -1)
            self.assertEqual(result["hold"], ["3.3Vaux active current window exceeded " + window])

    def test_stops(self):
        for name, v in (
            ("slot_limit_mA", "481"),
            ("U7_1_to_2_max_V", "1.89"),
            ("U7_1_to_2_min_V", "1.80"),
            ("TP3_DONE_ms", "97"),
            ("REFCLK_valid_ms", "96.900"),
            ("J1_22_high_min_V", "2.0"),
        ):
            with self.subTest(name=name):
                self.assertEqual(assess({**self.sample, name: v}, self.trace())["state"], "HOLD")

    def test_retained_3v3_and_sleep_classification(self):
        values = [
            "P2D-D.2",
            "lab",
            "synthetic",
            "zz.csv",
            "yes",
            "yes",
            "yes",
            "retained",
            "500",
            "0.2",
            "1",
            "3.1",
            "3.3",
        ]
        row = dict(zip(SLEEP_FIELDS, values, strict=True))

        def capture(level, duration=1000):
            return StringIO(self.trace(duration).getvalue().replace(",480\n", f",{level}\n"))

        within = assess_sleep(row, capture(4.8))
        self.assertEqual(within["state"], "WITHIN_SAMPLED_SLEEP_LIMIT")
        self.assertFalse(within["release"])
        self.assertEqual(assess_sleep(row, capture(4.81))["state"], "HOLD")
        self.assertEqual(assess_sleep(row, capture(1, 999))["state"], "REVIEW")
        self.assertEqual(assess_sleep(dict(row, J1_min_V="3.003"), capture(0, 10))["state"], "HOLD")
        for data in [
            dict(row, host_1V5_absent="unknown"),
            dict(row, host_D3cold_verified="no"),
            dict(row, wake_disabled="no"),
            dict(row, aux_state="off", J1_min_V="0", J1_max_V="0.01"),
        ]:
            unknown = assess_sleep(data, capture(0, 40))
            self.assertIsNone(unknown["no_wake_limit_mA"])
            self.assertEqual(unknown["state"], "REVIEW")
        with self.assertRaises(ValueError):
            assess_sleep(self.sample, self.trace())

    def test_reject_stale_sheet(self):
        for row in (
            {**self.sample, "revision": "R4.10"},
            {**self.sample, "slot_limit_mA": ""},
            {**self.sample, "R4_perst_ms": "97"},
            {**self.sample, "voltage_error_mV": "nan"},
        ):
            with self.assertRaises(ValueError):
                assess(row, self.trace())
