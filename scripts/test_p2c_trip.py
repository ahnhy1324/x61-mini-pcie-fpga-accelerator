"""Simulated thermal cycle records. These are not thermal measurements."""

import io
import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from build_a3_reset import ART
from check_p2c_trip import COLS, cycle


def waveform(edit=None):
    s = io.StringIO()
    s.write(",".join(COLS) + "\n")
    for t in range(32001):
        row = [
            t,
            3.19,
            0.03 if 3000 <= t < 22000 else 3.12,
            3.12,
            0.03 if 3020 <= t < 23300 else 3.18,
            0.01 if 3190 <= t < 23580 else 1.85,
            0.01,
            1.0 if 3190 <= t < 23580 else 4.8,
        ]
        if edit:
            edit(t, row)
        s.write(",".join(map(str, row)) + "\n")
    s.seek(0)
    return s


def screen(file, **kw):
    options = {
        "profile": "57k6",
        "rail_error_mv": 3,
        "edge_error_us": 0.1,
        "shunt_mohm": 10,
        "shunt_error_mohm": 0.05,
        "diff_error_mv": 0.02,
    }
    return cycle(file, **(options | kw))


class HotTrip(unittest.TestCase):
    def test_archive(self):
        with ZipFile(str(ART) + ".zip") as z:
            self.assertEqual(
                z.read("Checks/check_p2c_trip.py"), Path("scripts/check_p2c_trip.py").read_bytes()
            )
            self.assertEqual(z.read("Checks/P2-trip.csv").decode().splitlines(), [",".join(COLS)])
            r = json.loads(z.read("Checks/P2-thermal-map.json"))["trip_fixture"]
            self.assertEqual(r["R172.2"]["net"], "THERM_NTC")
            self.assertEqual(r["R178.2"]["net"], "GND")
            self.assertEqual(r["R172.2"]["pad_mm"], [126.66, 97.88])
            self.assertEqual(r["R178.2"]["pad_mm"], [129, 98.52])
            for key in ("57k6", "71k5"):
                for m in r["cases"][key]:
                    self.assertGreater(m["force_margin_mV"], 104)
                    self.assertGreater(m["rearm_margin_mV"], 310)
                    self.assertLess(m["max_bias_uA"], 28)

    def test_event_bounds(self):
        for fit in ("57k6", "71k5"):
            r = screen(waveform(), profile=fit)
            self.assertEqual(r["result"], "WITHIN_SAMPLED_CYCLE")
            self.assertAlmostEqual(r["COOL_to_EN_fall_us"][0], 18.8)
            self.assertAlmostEqual(r["COOL_to_EN_rise_us"][1], 1301.2)
            self.assertAlmostEqual(r["common_low_min_us"], 18808.8)

    def test_anomalies(self):
        for i, t0, x in (
            (1, 7000, 2.65),
            (2, 8000, 3.1),
            (3, 8600, 0.1),
            (4, 7000, 3.1),
            (5, 5000, 1.85),
            (6, 4000, 0.8),
            (7, 25600, 4.955),
            (7, 24000, -0.1),
        ):
            record = waveform(lambda t, row, i=i, t0=t0, x=x: row.__setitem__(i, x) if t == t0 else None)
            self.assertEqual(screen(record)["result"], "HOLD", (i, x))

        def early(t, row):
            if 22200 <= t < 23300:
                row[4] = 3.18

        self.assertEqual(screen(waveform(early))["result"], "REVIEW")

        def spike(t, row):
            if t == 5200:
                row[4] = 0.7

        self.assertEqual(screen(waveform(spike))["result"], "REVIEW")

        def reversed_order(t, row):
            if 22100 <= t < 23580:
                row[5] = 1.85

        self.assertEqual(screen(waveform(reversed_order))["result"], "HOLD")

    def test_ramps(self):
        def linear(t, row):
            if 3060 <= t < 3450:
                row[5] = 1.85 - 1.84 * (t - 3060) / 390
            if 23580 <= t <= 24780:
                row[5] = 0.01 + 1.84 * (t - 23580) / 1200

        self.assertEqual(screen(waveform(linear))["result"], "WITHIN_SAMPLED_CYCLE")

        def dip(t, row):
            linear(t, row)
            if t == 24050:
                row[5] -= 0.15

        self.assertIn("IO ramp reverses", screen(waveform(dip))["hold"])
        self.assertEqual(screen(waveform(linear), shunt_error_mohm=0.1)["result"], "REVIEW")

    def test_reject(self):
        for opts in (
            {"shunt_error_mohm": 10},
            {"profile": "hot"},
            {"rail_error_mv": float("nan")},
            {"edge_error_us": 0},
        ):
            with self.assertRaises(ValueError):
                screen(io.StringIO(""), **opts)
        for body in ("", "0,1\n", "0,1,2,3,4,5,6,nan\n", "0,1,2,3,4,5,6,7\n" * 4):
            with self.assertRaises(ValueError):
                screen(io.StringIO(",".join(COLS) + "\n" + body))
