"""Synthetic restart records. No physical qualification."""

import io
import json
import unittest
from pathlib import Path

from measure_p2e_cycle import HEADER, PROFILES, inspect, verify_fit
from measure_p2e_thermal import PROFILES as THERMAL


def data():
    p = Path(__file__).with_name("Cycle.json")
    if not p.exists():
        p = Path(__file__).resolve().parents[1] / "docs/data/a3-p2e-cycle.json"
    return json.loads(p.read_bytes())


def synthetic(change=None, *, quiet=1200100, sparse=False):
    yield ",".join(HEADER) + "\n"
    flat = ",.1,3.370,0,0,0,0,0,0,0,0,0,0,0\n"

    def ramp(t):
        return [
            hi * min(1, max(0, (t - start) / span))
            for start, span, hi in (
                (0, 100, 1.5),
                (45, 55, 0.86),
                (205, 10, 3.3),
                (280, 1100, 3.28),
                (1900, 500, 1.84),
                (3280, 880, 1.132),
                (5100, 750, 2.55),
                (6110, 10, 1.82),
                (6920, 10, 3.3),
                (7370, 3000, 2.54),
            )
        ]

    def one(t, v):
        a = [t, 4.57 if v[2] > 1 else 0.1, 3.37, 0, *v]
        if change:
            change(a)
        return ",".join(map(str, a)) + "\n"

    for t in range(-120, 8400):
        yield one(t, ramp(t))
    for t in range(200):
        # Remove slot power before the downstream supply decays.
        y = ramp(8399)
        y[0] *= max(0, 1 - t / 10)
        for j in range(1, len(y)):
            y[j] *= 1 - max(0, t - 10) / 190
        yield one(8400 + t, y)
    for t in range(8600, 8600 + quiet, 5000 if sparse else 1):
        yield one(t, [0] * 10) if change else str(t) + flat
    for t in range(11600):
        yield one(8600 + quiet + t, ramp(t))


def assess(change=None, quiet=500, sparse=False, **kwargs):
    defaults = dict(
        profile="pair",
        ohms=(2870, 499),
        relative_error=0.0005,
        shunt_mohm=10,
        shunt_error_mohm=0.05,
        diff_error_mv=0.02,
        rail_error_mv=0.5,
        edge_error_us=0.1,
        current_limit="no",
    )
    return inspect(synthetic(change, quiet=quiet, sparse=sparse), data(), **{**defaults, **kwargs})


class TestInterrupted(unittest.TestCase):
    def test_fit(self):
        for p, v in PROFILES.items():
            verify_fit(p, v, 0.0005)
        for v in [(57600, 499), (2870, 10000), (499, 2870), (float("nan"), 499)]:
            with self.assertRaises(ValueError):
                verify_fit("pair", v, 0.0005)

    def test_complete(self):
        report = assess(quiet=1200100)
        self.assertEqual(report["result"], "WITHIN_SAMPLED_CYCLE", report)
        self.assertFalse(report["release"])
        self.assertGreater(report["quiet_lower_us"], 1200000)
        self.assertLess(report["joint_mA"], report["model_joint_mA"])

    def test_quiet(self):
        a = assess()
        self.assertEqual(a["hold"], [])
        self.assertEqual(len(a["review"]), 1)
        self.assertEqual(a["result"], "REVIEW")

    def test_current(self):
        for mv in (-0.021, 4.955):
            r = assess(lambda a: a.__setitem__(1, mv) if a[0] == 5300 else None)
            self.assertEqual(r["result"], "HOLD")
        self.assertIn("Supply in current limit", assess(current_limit="yes")["hold"])

    def test_enables(self):
        for t, k, v in (
            (-12, 7, 0.13),
            (600, 3, 0.81),
            (1250, 2, 3.3),
            (6100, 12, 1.0),
            (6250, 13, 1.0),
            (9000, 10, 0.9),
            (11400, 12, 3.2),
            (19200, 8, 1.66),
        ):
            with self.subTest(t=t):
                self.assertEqual(
                    assess(lambda a: a.__setitem__(k, v) if a[0] == t else None)["result"], "HOLD"
                )

    def test_unpowered_diode(self):
        for start, stage in [(0, "first rise"), (9100, "restart")]:

            def feed(a):
                if start + 10 <= a[0] < start + 100:
                    a[5] = 0.86

            self.assertIn("D6.3 exceeds 1V5 during " + stage, assess(feed)["hold"])

    def test_shape(self):
        with self.assertRaises(ValueError):
            inspect(
                io.StringIO(""),
                data(),
                profile="pair",
                ohms=(2870, 499),
                relative_error=0.0005,
                shunt_mohm=10,
                shunt_error_mohm=0.05,
                diff_error_mv=0.02,
                rail_error_mv=1,
                edge_error_us=0.2,
                current_limit="unknown",
            )
        for v in (float("nan"), -1, 0, 25):
            with self.assertRaises(ValueError):
                assess(edge_error_us=v)
        with self.assertRaises(ValueError):
            assess(lambda a: a.__setitem__(1, float("nan")))
        with self.assertRaises(ValueError):
            assess(lambda a: a.__setitem__(0, 1))

    def test_missing_off_samples(self):
        r = assess(sparse=True, quiet=1205100)
        self.assertIn("Sample gap above 1 us", r["review"])

    def test_stress(self):
        model = data()
        self.assertFalse(model["release"])
        self.assertFalse(model["measured"])
        for name, profile in zip(
            ("default", "late", "early", "pair"),
            ("ntc_57k6", "ntc_71k5", "p2e_49k9", "pair_2870_499"),
            strict=True,
        ):
            q = model["options"][name]
            a, b = map(float, THERMAL[profile])
            t = q["stress"]["temperatures"]["hot_off"]
            self.assertLess(a, t["min_C"])
            self.assertGreater(b, t["max_C"])
            for v in q["mesh"].values():
                self.assertEqual(v["n"], 104)
                self.assertLess(v["R7_U46_upper_mA"], 500)
                self.assertGreater(v["bench"]["U5+U46"]["R7_mA"], 500)
            timing = q["timing"]
            self.assertGreater(timing["cold"]["0"]["room_ms"], 0)
            self.assertGreater(timing["cold"]["3.5"]["room_ms"], 3)
            self.assertGreater(timing["cold"]["5"]["room_ms"], 1.6)
            self.assertLess(timing["cold"]["10"]["room_ms"], 0)
            self.assertLess(timing["C172_gap_us"]["1"], 0)
        d, p = [model["options"][n]["rail"]["cases_uA"] for n in ("default", "pair")]
        self.assertIsNone(d["3"]["ms_to_100mV"])
        self.assertLess(p["30"]["mV_at_1200ms"], 100)
        self.assertIsNone(p["35"]["ms_to_100mV"])


if __name__ == "__main__":
    unittest.main()
