"""D.2 CORE trial construction, placements, PDN and metering checks."""

import csv
import json
import unittest
from io import BytesIO, StringIO
from zipfile import ZipFile

from check_card_core_monitor_connectivity import read_netlist
from measure_p2d_core import TRIAL, evaluate
from p2d_core_trial import CHANGE, SITES, change
from test_p2d_charge import CAL, CAM, ROOT, sample

PREFIX = "Assembly/CORE/"


def read(key=""):
    return json.loads((ROOT / ("docs/data/a3-p2d-core" + key + ".json")).read_bytes())


class CoreTrial(unittest.TestCase):
    def test_one_layout(self):
        with ZipFile(CAM) as z:
            for k in SITES:
                raw = z.read(k)
                trial = change(k, raw)
                for ref in SITES[k]:
                    self.assertIn(CHANGE[ref]["MPN"][1].encode(), trial)
                with self.assertRaises(ValueError):
                    change(k, trial)
            self.assertEqual(sum(k.endswith(".kicad_pcb") for k in z.namelist()), 1)
            for s in ("p2d_core_trial.py", "measure_p2d_core.py"):
                self.assertEqual(z.read(PREFIX + s), (ROOT / "scripts" / s).read_bytes())
            self.assertEqual(json.loads(z.read(PREFIX + "core.json")), read())
            for key in ("curves", "step", "ports"):
                self.assertEqual(json.loads(z.read(PREFIX + "Checks/" + key + ".json")), read("-" + key))
            n, p = read_netlist(BytesIO(z.read("Checks/net.xml")))
            nn, pp = read_netlist(BytesIO(z.read(PREFIX + "Checks/net.xml")))
            self.assertEqual(n, nn)
            self.assertEqual({k for k in p if p[k] != pp[k]}, set(CHANGE))
            for form, field in [("BOM", "Reference"), ("CPL", "Ref")]:

                def items(path):
                    rows = list(csv.DictReader(StringIO(z.read(path + form + ".csv").decode("utf-8-sig"))))
                    self.assertEqual(len(rows), 296)
                    return {q[field]: q for q in rows}

                a, b = items("Assembly/P2D-"), items(PREFIX + "P2D-CORE-")
                self.assertEqual(len(b), 296)
                self.assertEqual(a.keys(), b.keys())
                self.assertEqual({k for k in b if b[k] != a[k]}, set(CHANGE))
                for ref in CHANGE:
                    self.assertEqual(b[ref]["Value" if form == "BOM" else "Val"], pp[ref][0])
                    if form == "BOM":
                        self.assertEqual(b[ref]["MPN"], pp[ref][2])
                    else:
                        self.assertEqual(dict(b[ref], Val=a[ref]["Val"]), a[ref])
            proof = read()["CAD"]
            self.assertEqual(proof["gerber"]["U1"], dict(F_Cu=381, F_Mask=381, F_Paste=381))
            self.assertEqual(len(proof["CAM"]), 17)
            self.assertEqual(proof["lands"]["R139"]["Paste"]["gap_mm"], 0.372)
            self.assertEqual(proof["lands"]["C25"]["Mask"]["gap_mm"], 0.75)
            self.assertEqual(proof["nets"], len(nn))
            self.assertEqual(proof["gerber"]["ipc_contacts"], 2004)
            self.assertTrue(proof["logical_IPC_equal"])

    def test_currents_and_guard(self):
        model = read()
        self.assertFalse(model["measured"] or model["release"])
        vals = model["current_mA"]
        for case in vals["base"]:
            b, t, s = [vals[k][case] for k in ("base", "trial", "shorter")]
            self.assertAlmostEqual(s["CORE"], b["CORE"], delta=0.02)
            self.assertGreater(b["CORE"] - t["CORE"], 23)
            self.assertEqual(b["U46"], t["U46"])
            self.assertTrue(t["U46"] > max(t[k] for k in ("IO", "CORE", "U5")))
        self.assertLess(vals["trial"]["bench"]["U46"], 500)
        self.assertGreater(vals["trial"]["bench"]["CORE+U5"], 500)
        self.assertGreater(vals["trial"]["three_50"]["U46"], 500)
        for n, t in model["C173_nF"].items():
            self.assertEqual(t["example_ms"] < 100, n == "10")
            self.assertEqual(t["residual_1200ms_mV"] < 100, n == "10")
            self.assertEqual(t["guard_us"] > 0, int(n) < 18)
            self.assertGreater(t["full_ms"], 100)

    def test_pdn(self):
        s = read("-step")
        self.assertEqual(len(s["placements"]), 21)
        self.assertEqual(len(s["T10_expm"]), 5)
        for check in s["checks"].values():
            self.assertLess(check["dt_delta_mV"], 0.00036)
            self.assertLess(check["mesh_delta_mV"], 0.055)
        for name, entry in s["sets"].items():
            self.assertEqual(entry["C25_uF"], 10.21 if name.startswith("new") else 17.61)
            self.assertEqual(entry["local_uF"], 5 if name.endswith("_low") else 7.15)
            for r, row in entry["margins"].items():
                dc = s["pwm"][r]
                self.assertAlmostEqual(dc["nominal"], 0.6 * (1 + (8660 + float(r)) / 10000))
                for key, m in row.items():
                    port = m["port"]
                    rec = entry["values"][str(m["source_mOhm"])][port]
                    if key == "high":
                        bound = 1155 - dc["maximum_dc"] * 1000 - rec["peak_mV"]
                    else:
                        floor = s["threshold_V"][s["ports"].index(port) - 6] if key == "monitor" else 1.045
                        bound = (dc["minimum_dc"] - floor) * 1000 - rec["dip_mV"]
                    self.assertAlmostEqual(m["mV"], bound - 5.5)
        low = s["sets"]["new_low"]["margins"]
        self.assertLess(low["64.9"]["monitor"]["mV"], 0)
        self.assertGreater(low["100"]["monitor"]["mV"], 1)
        self.assertEqual(max(low, key=lambda r: min(m["mV"] for m in low[r].values())), "100")

    def test_measurement(self):
        cfg = read()
        self.assertEqual(TRIAL, cfg["rise_us"])
        for g in cfg["profiles"]["CORE"]:
            out = evaluate(sample(g), cfg, group=g, **CAL)
            self.assertEqual(out["result"], "WITHIN_SAMPLED_PAIR", out)
            self.assertFalse(out["release"])
            self.assertEqual(evaluate(sample(g, peak=5), cfg, group=g, **CAL)["result"], "HOLD")
        cfg["profiles"]["CORE"]["io-core"]["uF"][1] = 182.4
        with self.assertRaises(ValueError):
            evaluate(sample("io-core"), cfg, group="io-core", **CAL)
