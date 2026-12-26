"""Exercise startup data handling with synthetic examples only."""

import csv
import unittest
from io import BytesIO, StringIO
from zipfile import ZipFile

from check_a3_ntc_inrush_capture import HEADER, NOMINAL, screen
from check_a3_pcie_startup import A3_NTC_QUOTE, dnp_refs, inspect_a3
from check_card_core_monitor_connectivity import read_netlist


def samples(peak=4.2, change=None, end=5500):
    stream = StringIO()
    w = csv.writer(stream)
    w.writerow(HEADER)
    for t in range(-150, end):
        if change == "gap" and t == 700:
            continue
        jp, *other = [
            v * min(1, max(0, (t - a) / d))
            for v, a, d in zip(NOMINAL, [0, 300, 1200, 2000, 2900, 4300], [100, 700, 500, 500, 500, 20])
        ]
        mv = 0 if t < 0 else (peak if t == 3350 else 2.5)
        r = [t, jp, mv, *other]
        if change:
            if change == "reorder" and t == 1400:
                r[6] = 1
            if change == "restart" and t == 5100:
                r[4] = 0
            if change == "prebias" and t == -20:
                r[3] = 0.1
            if change == "negative" and t == 23:
                r[2] = -1
            if change == "sag" and t == 2790:
                r[1] = 3.28
            if change == "overshoot" and t == 2500:
                r[5] = 1.16
            if change == "duplicate" and t == 1:
                r[0] = 0
            if change == "bad" and t == 110:
                r[1] = float("nan")
            if change == "step" and t == 2960:
                r[6] = 2.4
        w.writerow(r)
    stream.seek(0)
    return stream


class Startup(unittest.TestCase):
    def test_in_budget(self):
        d = screen(samples(), 10, 0.1, 0.05)
        self.assertEqual(d["verdict"], "WITHIN_SAMPLED_BUDGET")
        self.assertAlmostEqual(d["peak_A"], 0.42)
        self.assertEqual(d["phase_since_10_percent"], "AUX")
        self.assertEqual(d["peak_time_us"], 3350)
        self.assertAlmostEqual(d["peak_upper_A"], 4.25 / 9.9)

    def test_peak_and_missing_tail(self):
        for peak, status in [(4.96, "REVIEW"), (5, "REVIEW"), (5.1, "HOLD")]:
            self.assertEqual(screen(samples(peak), 10, 0.1, 0.05)["verdict"], status)
        for peak, status in [(5.3, "HOLD"), (3.9, "REVIEW")]:
            self.assertEqual(screen(samples(peak, end=3700), 10, 0.1, 0.05)["verdict"], status)
        self.assertEqual(screen(samples(end=5150), 10, 0.1, 0.05)["verdict"], "REVIEW")

    def test_review(self):
        for change in ("gap", "reorder", "restart", "prebias", "negative", "sag", "overshoot", "step"):
            with self.subTest(change):
                self.assertEqual(screen(samples(change=change), 10, 0.1, 0.05)["verdict"], "REVIEW")

    def test_malformed(self):
        for f in [
            samples(change="duplicate"),
            samples(change="bad"),
            StringIO(",".join(HEADER)),
            StringIO("time_us,A"),
        ]:
            with self.assertRaises(ValueError):
                screen(f, 10, 0.1, 0.05)
        for r, e, m in [(10, 0, 0.05), (10, 0.1, 0), (1, 1, 1), (float("inf"), 0.01, 0.01)]:
            with self.assertRaises(ValueError):
                screen(StringIO(), r, e, m)


class Population(unittest.TestCase):
    def test_mixed_populations(self):
        with ZipFile(A3_NTC_QUOTE) as f:
            data = f.read("Small-Lot/Checks/net.xml")
            base = read_netlist(BytesIO(f.read("Checks/net.xml")))[1]
        nets, parts = read_netlist(BytesIO(data))
        dnp = dnp_refs(data)
        inspect_a3(nets, parts, dnp, small_lot=True)
        with self.assertRaises(ValueError):
            inspect_a3(nets, parts, dnp)
        for ref in ("U1", "R9", "R104", "R105", "R110", "R111"):
            with self.subTest(ref), self.assertRaises(ValueError):
                inspect_a3(nets, {**parts, ref: base[ref]}, dnp, small_lot=True)
        with self.assertRaises(ValueError):
            inspect_a3(nets, parts, dnp | {"R9"}, small_lot=True)
        with self.assertRaises(ValueError):
            inspect_a3(nets, {**parts, "C143": ("330p", parts["C143"][1], "other")}, dnp, small_lot=True)


if __name__ == "__main__":
    unittest.main()
