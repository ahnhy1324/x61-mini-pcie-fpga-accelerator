"""Independent S2 BOM, shopping and voltage regression checks."""

import csv
import io
import json
import unittest
from decimal import Decimal
from zipfile import ZipFile

from p2e_s2 import EXPECTED, FIT
from p2e_me_budget import DATA, ROOT, SOURCES, OUTPUT, shopping, summary


class SmallLot(unittest.TestCase):
    def setUp(self):
        z = ZipFile(ROOT / "review" / SOURCES["E.1h"][0])
        self.addCleanup(z.close)
        self.z = z
        self.report = json.loads(z.read("Checks/S2.json"))

    def test_exact_fit_and_price(self):
        def rows(name):
            return list(
                csv.DictReader(io.StringIO(self.z.read("Assembly/" + name + ".csv").decode("utf-8-sig")))
            )

        self.assertEqual(len(FIT), 20)
        self.assertEqual(len(EXPECTED), 28)
        for stem in ["P2E-", "U1-8I/P2E-8I-"]:
            bom = {r["Reference"]: r for r in rows(stem + "BOM")}
            cpl = {r["Ref"]: r for r in rows(stem + "CPL")}
            self.assertEqual(
                {k for k, v in bom.items() if "0.01%" in v["Value"]},
                set("R10 R11 R107 R113".split()),
            )
            for ref, mpn in EXPECTED.items():
                self.assertEqual(bom[ref]["MPN"], mpn)
                self.assertEqual(cpl[ref]["Val"], bom[ref]["Value"])
        info = json.loads(OUTPUT.read_bytes())
        self.assertEqual(self.z.read("Assembly/P2E-resistors.csv"), shopping(info))
        self.assertEqual((ROOT / "docs/manufacturing/p2e-resistors.csv").read_bytes(), shopping(info))
        self.assertEqual(
            self.z.read("P2E-resistors.md"), (ROOT / "docs/manufacturing/a3-p2e-resistors.md").read_bytes()
        )
        sources = json.loads((DATA / "p2e-resistor-sourcing.json").read_bytes())["parts"]
        self.assertEqual(set(sources), set(EXPECTED.values()))
        cart = rows("P2E-resistors")
        self.assertEqual(len(cart), 19)
        for lot in summary()["E.1h"]["lots"]:
            n = lot["quantity"]
            self.assertEqual(sum(int(r[f"{n} boards qty"]) for r in cart), 28 * n)
            for r in cart:
                src = sources[r["MPN"]]
                q = int(r[f"{n} boards qty"])
                self.assertGreaterEqual(src["stock_snapshot"], q)
                self.assertEqual(r["URL"], src["source"])
                self.assertEqual(
                    float(r[f"{n} boards USD/unit"]), max(t for t in src["tiers_usd"] if t[0] <= q)[1]
                )
            self.assertEqual(
                sum(Decimal(r[f"{n} boards USD"]) for r in cart), Decimal(str(lot["resistors_usd"]))
            )

    def test_corner_screens(self):
        self.assertEqual(self.report, json.loads((DATA / "p2e-resistance.json").read_bytes()))
        self.assertFalse(self.report["release"] or self.report["measured"])
        variants = self.report["results"]
        x = variants["S2"]
        for name, v in zip(
            ("CORE", "IO", "AUX"),
            (
                0.6 * (1 + 8780 / 10000),
                0.6 * (1 + 20000 / 10000 + 20000 / 226000),
                0.6 * (1 + 10000 / 3090 + 10000 / 309000),
            ),
        ):
            self.assertAlmostEqual(x["PWM_V"][name]["nominal"], v)
        for rail, row in x["margin_mV"].items():
            self.assertGreater(row["detect"], 0)
            self.assertGreater(row.get("release", row.get("monitor_5uF")), 0)
        aux = x["margin_mV"]["AUX_2V5"]
        self.assertLess(variants["S1"]["margin_mV"]["AUX_2V5"]["upper_0.5x_3uF"], 0)
        self.assertGreater(aux["upper_0.5x_3uF"], 3.7)
        self.assertGreater(aux["release"], 1.75)
        self.assertGreater(aux["detect"], 1.8)
        for key in ("S2_with_S1_filter", "S2_r106_25", "S2_r107_25", "S2_r11_10"):
            self.assertLess(variants[key]["margin_mV"]["AUX_2V5"]["release"], 0)
        self.assertGreater(aux["upper_0.5x_4uF"], 2)
        self.assertLess(variants["all_25"]["margin_mV"]["AUX_2V5"]["release"], 0)
        self.assertLess(variants["S1_relax_r10"]["margin_mV"]["CORE_1V1"]["ball_5uF"]["high"]["mV"], 0)
        self.assertLess(variants["S1_no_CORE_trim"]["margin_mV"]["TX_1V1"]["monitor_7.15uF"], 0)
        self.assertGreater(x["margin_mV"]["TX_1V1"]["detect"], 0.6)
        self.assertAlmostEqual(x["monitor_V"]["IO_1V8"]["nominal_fall"], 0.4 * (1 + 47 / 14))
        self.assertAlmostEqual(x["monitor_V"]["AUX_2V5"]["nominal_fall"], 0.4 * (1 + 5 + 10 / 332))

    def test_aux_sweep_and_start(self):
        x = json.loads(self.z.read("Checks/S2-load.json"))
        self.assertEqual(x, json.loads((DATA / "p2e-s2-checks.json").read_bytes()))
        self.assertEqual(x["pdn"]["count"], 1024)
        for name in ["AUX_2V5", "SERDES_2V5"]:
            cases = x["pdn"]["cases"]
            self.assertGreater(cases[name + "/unload"]["remaining_mV"], 3.7)
            self.assertGreater(cases[name + "/load"]["double_counted_DC_floor_mV"], 2375)
        a = x["timing"]["8.2"]
        self.assertLess(a["R7_upper_mA"], 500)
        self.assertGreater(x["timing"]["6.8"]["R7_upper_mA"], 500)
        self.assertGreater(x["timing"]["9.1"]["DONE_5_ms"], 100)
        self.assertLess(a["DONE_5_extra10_ms"], 100)
        t = json.loads(self.z.read("Checks/Cycle.json"))["options"]["default"]
        self.assertAlmostEqual(t["mesh"]["fine"]["R7_U46_upper_mA"], a["R7_upper_mA"])
        self.assertAlmostEqual(t["timing"]["cold"]["3.5"]["DONE_ms"], a["DONE_3p5_ms"])
        self.assertLess(t["rise_us"]["TP10"], a["rise_fast_ms"] * 1000)
