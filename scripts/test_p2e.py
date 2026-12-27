"""Regression cases use generated samples, never measurements."""

import unittest
from itertools import chain

from measure_p2e import FIELDS, trial


def sample(i="4.9", length=200001, **kw):
    fields = dict(
        zip(
            FIELDS,
            [
                "P2E-E.1",
                "test",
                "synthetic",
                "wave.csv",
                *(["yes"] * 6),
                "3.20",
                "3.32",
                ".02",
                ".15",
                ".04",
                "10",
                ".1",
                "500",
            ],
            strict=True,
        )
    )
    fields.update(kw)
    return trial(fields, chain(["t_ns,slot_mA\n"], (f"{j * 5000},{i}\n" for j in range(length))))


class TestP2E(unittest.TestCase):
    def test_boundary(self):
        a = sample()
        self.assertAlmostEqual(a["window"]["margin_mA"], 0)
        self.assertEqual(a["state"], "WITHIN_SAMPLED_LIMITS")
        self.assertFalse(a["release"])

    def test_over(self):
        self.assertEqual(sample("4.901")["state"], "HOLD")

    def test_incomplete(self):
        for field in ["host_D3cold", "wake_disabled", "host_1V5_off", "aux_retained"]:
            a = sample(length=14, **{field: "unknown"})
            self.assertIsNone(a["limit_mA"])
            self.assertEqual(a["state"], "REVIEW")
        self.assertEqual(sample(length=14)["state"], "REVIEW")

    def test_rails(self):
        for field, value in [
            ("U2_1_max_V", "0.44"),
            ("VIN_PROTECTED_max_V", ".11"),
            ("D6_2_max_V", ".1"),
            ("J1_min_V", "3.01"),
            ("slot_stop_mA", "5"),
        ]:
            self.assertEqual(sample(length=8, **{field: value})["state"], "HOLD", field)
        self.assertEqual(sample("-1", 8)["state"], "HOLD")

    def test_bad_capture(self):
        for field, value in [
            ("revision", "P2D-D.2"),
            ("USB_removed", "unknown"),
            ("current_error_mA", "nan"),
            ("J1_min_V", "4"),
            ("host_D3cold", ""),
        ]:
            with self.assertRaises(ValueError):
                sample(length=4, **{field: value})
