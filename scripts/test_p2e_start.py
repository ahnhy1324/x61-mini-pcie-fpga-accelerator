"""Synthetic regression data only. No board or slot measurements."""

import unittest
from itertools import chain
from unittest.mock import patch

from measure_p2e_start import FIELDS, FLAGS, MARKERS, PROFILES, assess


def markers(**kw):
    row = [
        "P2E-E.1",
        "mock",
        "cold",
        "synthetic",
        "aux.csv",
        "sense.csv",
        *(["yes"] * len(FLAGS)),
        "1",
        "2",
        ".7",
        "2.9",
        "1",
        "500",
        ".001",
        "1",
    ]
    row.extend(str(x) for x in [1, 1.2, 1.210, 1.22, 1.3, 2, 3, 4, 80, 20, 90, 90.01])
    row.extend(str(x) for x in [3.21, 3.32, 1.46, 1.51, 0.01, 0.04, 0.05, 0.1, 3.1, 3.3, 1.81, 1.86])
    return {**dict(zip(FIELDS, row, strict=True)), **{k: str(v) for k, v in kw.items()}}


def stream(v, n=200001):
    return chain(["t_ns,slot_mA"], (f"{5000 * i},{v}" for i in range(n)))


def fast(a=300, b=0.02, **kw):
    # Isolate event logic. The full sample reader and integrator run separately below.
    def channel(stream):
        return [stream] * 200001, 5000

    def window(values, dt, width):
        return {"mean_mA": values[0]}

    with patch("measure_p2e_start.read_samples", channel), patch("measure_p2e_start.highest", window):
        return assess(markers(**kw), a, b)


class Startup(unittest.TestCase):
    def test_full_both_rails(self):
        r = assess(markers(), stream(320), stream(0.02))
        self.assertFalse(r["release"])
        self.assertEqual(r["state"], "WITHIN_SAMPLED_LIMITS")
        self.assertAlmostEqual(r["currents"]["1V5"]["100000_ns"]["margin_mA"], 499.979)
        self.assertAlmostEqual(r["currents"]["3V3"]["1000000000_ns"]["margin_mA"], 779)
        self.assertAlmostEqual(r["bounds"]["D6_margin_mV"], 193)

    def test_boundaries(self):
        r = fast(J1_7_assert_ms=1.298, REFCLK_stable_ms=89.898)
        self.assertFalse(r["hold"])
        self.assertAlmostEqual(r["bounds"]["CLKREQ_latest_us"], 100)
        self.assertAlmostEqual(r["bounds"]["REFCLK_lead_min_us"], 100)
        for kw in [
            dict(J1_7_assert_ms=1.2981),
            dict(REFCLK_stable_ms=89.8981),
            dict(J1_48_valid_ms=89),
            dict(TP3_DONE_ms=89.998),
            dict(U7_5_release_ms=89.99),
            dict(TP2_INIT_N_ms=2.99),
            dict(J1_7_low_max_V=0.399),
            dict(J1_48_min_V=1.426),
            dict(D6_3_min_V=0.507),
            dict(U2_1_min_V=1.225),
            dict(no_gate_dropout="no"),
            dict(PERST_held="no"),
            dict(a=499),
            dict(b=0.999),
            dict(b=-0.01),
            {"1V5_stop_mA": 600, "b": 376},
        ]:
            with self.subTest(kw=kw):
                self.assertEqual(fast(**kw)["state"], "HOLD")

    def test_review(self):
        for kw in [
            dict(single_boot="unknown"),
            dict(J1_3V3_valid_ms=0),
            dict(U7_5_release_ms=90.001),
            dict(J1_22_release_ms=120, U7_5_release_ms=120.01, TP3_DONE_ms=102),
        ]:
            self.assertEqual(fast(**kw)["state"], "REVIEW")
        r = assess(markers(), stream(320, 201), stream(0.02, 201))
        self.assertEqual(r["state"], "REVIEW")
        self.assertIsNone(r["currents"]["1V5"]["1000000000_ns"])

    def test_resume(self):
        q = fast(
            cycle="resume",
            J1_7_assert_ms=0.15,
            J1_3V3_valid_ms=0.15,
            J1_48_valid_ms=18,
            D6_3_valid_ms=18.02,
            U2_1_enabled_ms=18.1,
            IO_valid_ms=19,
            TP1_PROGRAM_N_ms=20,
            TP2_INIT_N_ms=21,
            TP3_DONE_ms=115,
            J1_22_release_ms=125,
            U7_5_release_ms=125.01,
        )
        self.assertEqual(q["state"], "WITHIN_SAMPLED_LIMITS")
        self.assertAlmostEqual(q["bounds"]["DONE_from_reference_max_ms"], 97.002)

    def test_strict_project_target_and_intervals(self):
        k = dict(J1_22_release_ms=125, U7_5_release_ms=125.01)
        r = fast(TP3_DONE_ms=100.998, **k)
        self.assertEqual(r["state"], "REVIEW")
        self.assertAlmostEqual(r["bounds"]["target_room_min_ms"], 0)
        self.assertEqual(fast(TP3_DONE_ms=100.9979, **k)["state"], "WITHIN_SAMPLED_LIMITS")
        self.assertAlmostEqual(r["interval_ms"]["program_to_init"][0], 0.998)
        self.assertAlmostEqual(r["interval_ms"]["reference_to_sense"][1], 0.222)
        self.assertIsNone(r["stages"])

    def test_stages(self):
        v = dict(profile="default", C147_residual_V=0.098)
        v.update(
            {
                k + "_ms": x
                for k, x in zip(
                    MARKERS,
                    [1.6, 2.1, 2.2, 2.22, 2.23, 2.25, 2.4, 2.5, 2.6, 2.7, 2.8, 2.83, 2.65, 2.85, 2.9, 2.91],
                    strict=True,
                )
            }
        )
        for key, pf in PROFILES.items():
            r = fast(**dict(v, profile=key))
            self.assertEqual(r["state"], "WITHIN_SAMPLED_LIMITS")
            q = r["stages"]
            self.assertEqual((q["C144_pF"], q["C147_pF"]), pf)
            self.assertAlmostEqual(q["interval_ms"]["last_core_to_group"][0], 0.148)
            self.assertAlmostEqual(q["interval_ms"]["rise_10_to_90"][1], 0.102)
            self.assertFalse(r["release"])
        for k, x in [
            ("TP37_CORE_GROUP_OK_ms", 2.21),
            ("FB2_SERDES_AUX_start_ms", 2.19),
            ("TP39_AUX_GATE_ms", 2.4),
            ("TP5_ALL_RAILS_OK_ms", 2.6),
            ("FB2_SERDES_AUX_settled_ms", 3.1),
            ("TP10_90pct_ms", 2.6),
        ]:
            with self.subTest(k=k):
                self.assertEqual(fast(**{**v, k: x})["state"], "HOLD")
        for k, x in [
            ("C147_residual_V", 0.099),
            ("TP37_CORE_GROUP_OK_ms", 2.252),
            ("C18_RAW_settled_ms", 2.599),
        ]:
            self.assertEqual(fast(**{**v, k: x})["state"], "REVIEW")
        for k, x in [
            ("profile", "pair"),
            ("C147_residual_V", "NaN"),
            ("TP10_10pct_ms", "inf"),
            ("TP35_INPUT_OK_ms", ""),
        ]:
            with self.assertRaises(ValueError):
                fast(**{**v, k: x})

    def test_invalid(self):
        for kw in [
            dict(revision="P2D-D.2"),
            dict(USB_removed="unknown"),
            dict(USB_removed="no"),
            dict(J1_48_min_V="NaN"),
            dict(edge_error_us=-1),
            dict(FRU=" "),
            dict(J1_3V3_min_V=3.5),
            dict(cycle="other"),
            {"1V5_csv": "aux.csv"},
        ]:
            with self.assertRaises(ValueError):
                fast(**kw)
        with self.assertRaises(ValueError):
            assess(markers(), stream(0.2, 30), stream(0.03, 31))


if __name__ == "__main__":
    unittest.main()
