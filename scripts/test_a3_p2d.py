"""Regression tests for cooling / restart separation and actual P2D CAD exports."""

import io
import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from check_a3_p2d_restart import HEADER, decay, inspect

CAL = {
    "shunt_mohm": 10,
    "shunt_error_mohm": 0.05,
    "diff_error_mv": 0.02,
    "rail_error_mv": 1,
    "edge_error_us": 0.1,
}


def synth(off=200, high="3.8", on=2400, gap=False, final=2.55):
    # Synthetic checker fixture. No generated data is shipped as a measurement.
    yield ",".join(HEADER) + "\n"
    for i in range(130):
        yield f"{i},0,0,0,0,0,0\n"
    for i in range(130, 150):
        yield f"{i},3.8,3.37,2.55,1.85,3.3,{(i - 130) / 20}\n"
    for i in range(150, 150 + off):
        if not gap or i in (150, 149 + off):
            yield f"{i},0,0,0,0,0,0\n"
    for i in range(6100):

        def ramp(start, width, top, i=i):
            return max(0, min(1, (i - start) / width)) * top

        v = [
            ramp(0, 900, 3.37),
            ramp(1000, 540, 2.55),
            ramp(1520, 12, 1.85),
            ramp(on, 10, 3.3),
            ramp(2520, 2100, final),
        ]
        yield f"{i + 150 + off},{high}," + ",".join(map(str, v)) + "\n"


class Restart(unittest.TestCase):
    def test_conservative_rc(self):
        d = decay()
        self.assertGreater(d["rmin_Mohm"], 10)
        self.assertLess(d["parallel_10M_min_Mohm"], 10)
        self.assertAlmostEqual(d["cases_nA"]["0"]["ms_to_100mV"], 841.842, places=3)
        self.assertLess(d["cases_nA"]["5"]["at_ms_mV"]["1200"], 100)
        self.assertIsNone(d["cases_nA"]["10"]["ms_to_100mV"])

    def test_valid_trace(self):
        d = inspect(synth(1200010), **CAL)
        self.assertEqual(d["result"], "WITHIN_SAMPLED_RESTART", d)
        self.assertFalse(d["release"])

    def test_partial_coverage(self):
        self.assertIn("Less than 1.2 s observed quiet time", inspect(synth(), **CAL)["review"])
        self.assertEqual(inspect(synth(1200100, gap=True), **CAL)["result"], "REVIEW")
        self.assertEqual(inspect(synth(high="0"), **CAL)["result"], "REVIEW")

    def test_interrupt_and_limit(self):
        for args in ({"high": "4.96"}, {"on": 1690}, {"final": 1.8}, {"high": "-.10"}):
            self.assertEqual(inspect(synth(**args), **CAL)["result"], "HOLD")
        for body in (
            "",
            ",".join(HEADER) + "\n0,0,0,0,nan,0,0\n",
            ",".join(HEADER) + "\n0,0,0,0,0,0,0\n" * 2,
        ):
            with self.assertRaises(ValueError):
                inspect(io.StringIO(body), **CAL)
        with self.assertRaises(ValueError):
            inspect(synth(), **dict(CAL, edge_error_us=0))

    def test_archive(self):
        path = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip")
        with ZipFile(path) as z:
            from serve_review import ASSETS, P2D

            self.assertIsNone(z.testzip())
            served = [item for origin, item in ASSETS.values() if origin == P2D]
            self.assertEqual(len(served), 34)
            self.assertEqual(sum(item.startswith("Assembly/X5R/") for item in served), 7)
            self.assertTrue(all(item in z.namelist() for item in served))
            self.assertEqual(sum(item.startswith("Drawings/Layers/") for item in served), 20)
            self.assertEqual(
                z.read("Checks/check_a3_p2d_restart.py"),
                Path("scripts/check_a3_p2d_restart.py").read_bytes(),
            )
            self.assertEqual(z.read("README.md"), Path("docs/manufacturing/a3-reset-p2d.md").read_bytes())
            self.assertEqual(z.read("Drawings/P2D.svg"), path.with_suffix(".svg").read_bytes())
            self.assertEqual(
                z.read("Checks/restart.json"), Path("docs/data/a3-reset-p2d.json").read_bytes()
            )
            self.assertEqual(json.loads(z.read("Checks/restart.json"))["rc"], decay())
            for k in ("erc", "drc", "extra-drc"):
                r = json.loads(z.read("Checks/" + k + ".json"))
                if k == "erc":
                    self.assertEqual(len(r["sheets"]), 18)
                    self.assertFalse(any(s["violations"] for s in r["sheets"]))
                else:
                    self.assertFalse(
                        any(r[i] for i in ("violations", "unconnected_items", "schematic_parity"))
                    )
            self.assertEqual(len(json.loads(z.read("Checks/thermal.json"))["matching_CAM"]), 17)
            self.assertEqual(len([k for k in z.namelist() if k.endswith(".kicad_pcb")]), 1)
            sheets = [k for k in z.namelist() if k.endswith(".kicad_sch")]
            self.assertEqual(len(sheets), 18)
            for k in sheets:
                self.assertIn(b'(rev "R4.10-P2D")', z.read(k))
            c = json.loads(z.read("Checks/CAM.json"))
            self.assertEqual((c["opens"], c["shorts"], c["installed"], c["net_count"]), (0, 0, 296, 435))
            self.assertEqual(c["ct"], [["C173", "1"], ["R184", "1"], ["U46", "9"]])
            self.assertEqual(c["copper"]["barrel_contacts"], {"8": 646})
            self.assertEqual(c["drills"], {"count": 648, "overlap": 165, "near": 21, "type_vii": 186})
            self.assertEqual(c["ipc_contacts"], 2004)
            self.assertEqual(c["high_speed_items_unchanged"], 188)
            self.assertLess(c["routing"]["below_100um"], c["before"]["below_100um"])
            self.assertEqual(c["routing"]["sharp_joins"], 0)

    def test_debug_artwork(self):
        import csv
        from collections import Counter

        archive = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip")
        with ZipFile(archive) as z:
            reports = json.loads(z.read("Checks/Routing/summary.json"))
            self.assertEqual(reports, json.loads(Path("docs/data/a3-p2d-routing.json").read_bytes()))
            self.assertEqual(
                z.read("Drawings/P2D-routing.svg"), (archive.parent / "A3-P2D-routing.svg").read_bytes()
            )
            old = reports["D.1"]
            new = reports["D.2"]
            self.assertEqual((old["count"], new["count"]), (213, 180))
            rows = list(csv.DictReader(io.StringIO(z.read("Checks/Routing/short.csv").decode())))
            self.assertEqual(Counter(r["coverage"] for r in rows), new["short"])
            self.assertEqual(new["short"]["exposed"], 38)
            self.assertTrue(all(float(r["length_mm"]) < 0.1 <= float(r["width_mm"]) for r in rows))
            for n, v, m in [
                ("/debug/PG_BUF", 5, 46.4),
                ("/debug/DONE_BUF", 5, 50.6),
                ("ALL_RAILS_OK", 7, 78.2),
            ]:
                route = new["routes"][n]
                self.assertEqual(route["vias"], v)
                self.assertLess(route["mm"], m)
                self.assertLess(route["segments"], old["routes"][n]["segments"])
            self.assertEqual(reports["zone_mm2"]["In5 IO_1V8"]["lost"], 0)
            for layer in ("In1", "In6"):
                self.assertLess(reports["zone_mm2"][layer + " GND"]["loss_under_high_speed"], 1e-7)
            self.assertEqual(
                len(json.loads(z.read("Checks/restart.json"))["cam_delta"]["drills_before"]), 9
            )
