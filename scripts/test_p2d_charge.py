"""Synthetic electrical examples and independent checks of the shipping P2D fixture."""

import io
import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from measure_p2d_charge import GROUP, header, inspect, instrument

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/data/a3-p2d-charge.json"
CAM = ROOT / "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip"
V = {"TP9": 1.85, "TP8": 1.138, "C18": 2.56, "TP10": 2.55}
CAL = dict(
    shunt_mohm=10,
    shunt_error_mohm=0.05,
    diff_error_mv=0.02,
    rail_error_mv=0.25,
    edge_error_us=0.1,
    current_limit="no",
)


def sample(g="raw-ramp", *, gate=2900, peak=4.82, dip=0, late=0, missing=False, spike=0):
    def ramp(t, length):
        return max(0, min(1, t / length))

    a, en, b = GROUP[g]
    rows = [",".join(header(g))]
    for t in range(6850):
        if missing and t == 1200:
            continue
        x = V[a] * ramp(t - 200, 1500) - dip * (1880 <= t < 1890) - late * max(0, min(1, (3750 - t) / 50))
        y = 3 * ramp(t - gate, 10)
        z = V[b] * ramp(t - 3100, 2350) + spike * (t == 5800)
        mv = 0 if t < 180 else peak
        rows.append(f"{t},{mv},{max(0, x)},{y},{z}")
    return io.StringIO("\n".join(rows))


class TestCharge(unittest.TestCase):
    def runpair(self, g="raw-ramp", profile="X7R", cal=CAL, **kw):
        return inspect(sample(g, **kw), json.loads(DOC.read_bytes()), group=g, profile=profile, **cal)

    def test_all_pairs(self):
        for g in GROUP:
            for p in ("X7R", "X5R"):
                v = self.runpair(g, p)
                self.assertEqual(v["result"], "WITHIN_SAMPLED_PAIR", v)
                self.assertFalse(v["release"])
                self.assertGreater(v["charge_mW"], 0)
                self.assertLess(v["charge_mW"], v["charge_budget_mW"])

    def test_late_charge(self):
        a = self.runpair(late=0.017)
        b = self.runpair(late=0.017, profile="X5R")
        self.assertGreater(b["gap_98_to_5_us"], 0)
        self.assertGreater(b["charge_mW"], a["charge_mW"])
        self.assertIn("Joint charge unresolved or beyond model", b["review"])
        self.assertNotIn("Joint charge unresolved or beyond model", a["review"])

    def test_trigger_and_limits(self):
        for opt in (
            dict(gate=1120),
            dict(peak=4.955),
            dict(dip=0.022),
            dict(peak=-0.05),
            dict(spike=0.1),
            dict(cal=dict(CAL, current_limit="yes")),
        ):
            self.assertEqual(self.runpair(**opt)["result"], "HOLD", opt)
        for opt in (
            dict(missing=True),
            dict(peak=0.001),
            dict(cal=dict(CAL, current_limit="unknown")),
            dict(cal=dict(CAL, diff_error_mv=0.05)),
        ):
            self.assertEqual(self.runpair(**opt)["result"], "REVIEW", opt)
        self.assertAlmostEqual(instrument(10, 0.05, 0.02), 491.0447761)
        self.assertLess(instrument(10, 0.12625, 0.05), 482)

    def test_bad_record(self):
        d = json.loads(DOC.read_bytes())
        for f in [
            sample("io-core"),
            io.StringIO(",".join(header("raw-ramp")) + "\n1,0,0,0,nan\n"),
            io.StringIO(""),
            io.StringIO(",".join(header("raw-ramp")) + "\n1,0,0,0,0\n1,0,0,0,0\n"),
        ]:
            with self.assertRaises(ValueError):
                inspect(f, d, group="raw-ramp", profile="X7R", **CAL)
        with self.assertRaises(ValueError):
            self.runpair(cal=dict(CAL, edge_error_us=25))

    def test_files(self):
        with ZipFile(CAM) as z:

            def read(k):
                return z.read("Checks/Charge/" + k)

            for k, p in (
                ("charge.json", DOC),
                ("measure_p2d_charge.py", ROOT / "scripts/measure_p2d_charge.py"),
                ("README.md", ROOT / "docs/manufacturing/a3-p2d-charge.md"),
                ("P2D-charge.svg", CAM.parent / "A3-P2D-charge.svg"),
            ):
                self.assertEqual(read(k), p.read_bytes())
            for g in GROUP:
                self.assertEqual(read(g + ".csv").decode().splitlines(), [",".join(header(g))])
            self.assertIn(b"MANIFOLD_SOLID_BREP", read("P2D-locator.step"))
            s = json.loads(read("charge.json"))
            self.assertFalse(s["measured"] or s["release"])
            with (
                ZipFile(ROOT / "review/b1-cem-release-timer/B1.14-MINI-POR.zip") as first,
                ZipFile(ROOT / "review/b1-cem-release-timer/B1.14-M.zip") as trial,
            ):
                pic = first.read("Review/B1.14-probes.svg")
                self.assertEqual(pic, trial.read("Review/B1.14-probes.svg"))
                self.assertIn(b"82.64", pic)
                probes = json.loads(first.read("Verification/B1.14.json"))["tip_access"]["P2D"]
                self.assertEqual(probes["C18.1"]["xy_mm"], s["pads"]["card"]["C18"]["xy_mm"])
                self.assertGreaterEqual(s["pads"]["card"]["C18"]["body_margin_50um_placement_mm"], 0.11)
            holes = s["locator"]["holes_xy_radius_mm"]
            self.assertEqual(len(holes), 10)
            self.assertEqual(sum(r == 0.6 for x, y, r in holes), 8)
            self.assertEqual(s["locator"]["socket_mm"][4], -116.45)
            self.assertGreater(min(z["distance_mm"] for z in s["locator"]["clearance_mm"].values()), 0.29)
            f = read("P2D-locator.dxf").decode().splitlines()
            circles = [
                (float(f[i + 5]), -float(f[i + 7]), float(f[i + 9]))
                for i in range(0, len(f), 2)
                if f[i + 1] == "CIRCLE"
            ]
            self.assertEqual(circles, list(map(tuple, holes)))
            self.assertLess(s["R7"]["calibrated"]["worst_report_mA"], 500)
            self.assertGreater(s["R7"]["one_percent_35K_50uV"]["worst_report_mA"], 500)
