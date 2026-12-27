"""Read back the two E.1 production alternatives and exercise measurement boundaries."""

import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from measure_p2e_thermal import NTC_COLUMNS, PROFILES, review

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip"


class Thermal(unittest.TestCase):
    def run_one(self, *fields):
        with TemporaryDirectory() as folder:
            f = Path(folder) / "test.csv"
            with f.open("w", newline="") as out:
                w = csv.writer(out)
                w.writerow(NTC_COLUMNS)
                w.writerow(["run", "sample", "synthetic", *fields])
            result = review(f)
            self.assertFalse(result["release"])
            return result["runs"][0]["passed"]

    def test_thermal_boundaries(self):
        for name, (low, high) in PROFILES.items():
            self.assertTrue(self.run_one(name, low - 1, 75 - high, 0, 0, 75))
            self.assertFalse(self.run_one(name, low, 0, 0, 0, 75))
            self.assertFalse(self.run_one(name, low - 1, 75 - high, 0, 0.01, 75))
            self.assertFalse(self.run_one(name, low - 1, 0, 0, 0, 75.01))
            self.assertFalse(self.run_one(name, low - 1, -5, 75 - high, 0.1, 75))

    def test_incomplete(self):
        for row in [
            ["ntc_57k6"],
            ["ntc_57k6", "NaN", 1, 1, 1, 70],
            ["p2e_49k9", 51, 0, 0, -1, 75],
            ["other", 23, 1, 1, 1, 71],
        ]:
            with self.assertRaises(ValueError):
                self.run_one(*row)

    def test_rework(self):
        with ZipFile(CARD) as z:
            r = json.loads(z.read("Checks/R173-49k9.json"))
            self.assertEqual(r["model"]["corners"], 131072)
            self.assertEqual(r["changed"], ["R173"])
            for ohms in (b"49.9",b"57.6",b"71.5"):
                self.assertIn(ohms,z.read("Rework/R173-location.svg"))
            early, late = map(float, PROFILES["p2e_49k9"])
            self.assertGreater(r["model"]["temperatures"]["hot_off"]["min_C"], early)
            self.assertLess(r["model"]["temperatures"]["hot_off"]["max_C"], late)
            (row,) = csv.DictReader(io.StringIO(z.read("Rework/R173-earlier.csv").decode()))
            self.assertEqual(
                (row["Fit"], row["Remove"], row["Reference"], row["Side"]),
                ("RT0402BRD0749K9L", "RT0402BRD0757K6L", "R173", "bottom"),
            )
            self.assertEqual(
                z.read("Checks/measure_p2e_thermal.py"),
                (ROOT / "scripts/measure_p2e_thermal.py").read_bytes(),
            )

    def test_industrial(self):
        with ZipFile(CARD) as z:
            self.assertEqual([k for k in z.namelist() if k.endswith(".pdf")], ["Drawings/P2E.pdf"])
            self.assertEqual(sum(k.endswith(".kicad_pcb") for k in z.namelist()), 1)
            for doc, key in [("BOM.csv", "Reference"), ("CPL.csv", "Ref")]:

                def read(prefix):
                    rows = list(csv.DictReader(io.StringIO(z.read("Assembly/" + prefix + doc).decode())))
                    self.assertEqual(len(rows), 300)
                    return {r[key]: r for r in rows}

                base, alt = read("P2E-"), read("U1-8I/P2E-8I-")
                self.assertEqual(len(base), 300)
                self.assertEqual(base.keys(), alt.keys())
                self.assertFalse({"R1", "R2"} & set(base))
                self.assertEqual([k for k in alt if alt[k] != base[k]], ["U1"])
                self.assertEqual(
                    alt["U1"],
                    {
                        k: v.replace("LFE5UM-25F-8BG381C", "LFE5UM-25F-8BG381I")
                        for k, v in base["U1"].items()
                    },
                )
                self.assertEqual(alt["U1"].get("MPN", alt["U1"].get("Val")), "LFE5UM-25F-8BG381I")
            for part in ["U1-8I", "R173-49k9"]:
                r = json.loads(z.read("Checks/" + part + ".json"))
                self.assertFalse(
                    any(
                        r[key]
                        for key in (
                            "erc",
                            "drc",
                            "extended_drc",
                            "parity",
                            "unconnected",
                            "hardware_tested",
                            "release",
                        )
                    )
                )
                self.assertEqual(r["identical_nets"], 438)
                self.assertEqual(len(r["same_artwork"]), 17)
                self.assertSetEqual(
                    set(r["same_artwork"]),
                    {k for k in z.namelist() if k.startswith("CAM/") and k.endswith((".drl", ".gbr"))},
                )

    def test_dual_rail_jig(self):
        from check_card_core_monitor_connectivity import read_netlist

        archives = ROOT / "review/b1-cem-release-timer"
        with ZipFile(archives / "B1.14-ME.zip") as z, ZipFile(archives / "B1.14-M.zip") as base:
            self.assertIsNone(z.testzip())
            self.assertEqual(sum(k.endswith(".pdf") for k in z.namelist()), 1)
            n, p = read_netlist(io.BytesIO(z.read("Verification/net.xml")))
            m, q = read_netlist(io.BytesIO(base.read("Verification/net.xml")))
            self.assertEqual(n, m)
            self.assertEqual({k for k in p if p[k] != q[k]}, {"R30", "R32"})
            self.assertEqual(n["M_SENSE_1V5"], {("R30", "2"), ("R31", "1"), ("R32", "2"), ("U6", "15")})
            self.assertTrue({("JM1", "48"), ("TP11", "1"), ("R30", "1"), ("R8", "2")} <= n["M_1V5"])
            self.assertEqual(p["R30"][2], "RT0603BRD0719K1L")
            for key, col in [("BOM", "References"), ("CPL", "Ref")]:

                def data(source):
                    return {
                        r[col]: r
                        for r in csv.DictReader(
                            io.StringIO(source.read("Assembly/" + key + ".csv").decode())
                        )
                    }

                former, new = data(base), data(z)
                self.assertEqual(former.keys() - new.keys(), {"R32"})
                self.assertEqual(new.keys() - former.keys(), {"R30"})
                self.assertEqual(len(new), 133)
                self.assertTrue(all(new[k] == former[k] for k in former if k != "R32"))
            a = json.loads(z.read("Verification/B1.14-ME.json"))
            self.assertTrue(1.425 < min(a["TP11_trip_V"]) < max(a["TP11_trip_V"]) < 1.48)
            self.assertEqual(a["step"]["count"], 133)
            self.assertEqual(len(a["unchanged"]), 12)
            self.assertFalse(
                any(a[k] for k in ("erc", "drc", "parity", "unconnected", "release", "measured"))
            )
            self.assertEqual([r[0] for r in a["stencil"]["added"]], ["R30", "R30"])
            self.assertEqual([r[0] for r in a["stencil"]["removed"]], ["R32", "R32"])
            self.assertEqual(a["recovered"]["ipc_contacts"], 1015)
            self.assertEqual(z.read("Review/B1.14-ME.svg"), (archives / "B1.14-ME.svg").read_bytes())
            self.assertEqual(
                z.read("START-HERE.md"), (ROOT / "docs/manufacturing/b1-14-me.md").read_bytes()
            )

    def test_charge(self):
        with ZipFile(CARD) as z:
            data = z.read("Checks/CN10.json")
        self.assertEqual(data, (ROOT / "docs/data/a3-p2e-cn10.json").read_bytes())
        d = json.loads(data)
        self.assertEqual(len(d["results"]), 104)
        self.assertLess(d["all_cases"]["sense_drop_mV"]["max"][0], 1.41)
        self.assertLess(d["delta"]["sense_drop_mV"], 0.008)
        self.assertLess(d["results"]["low_extra/U5+U46"]["hold_mV"], 0)
        self.assertGreater(d["results"]["three_50/U5+U46"]["hold_mV"], 0)
        for rows in d["bench_R7"].values():
            for k, r in rows.items():
                if "+" in k:
                    self.assertGreater(r["R7_mA"], 500)
                    self.assertTrue(0 < r["tail_at_500mA"] < 1)
                else:
                    self.assertLess(r["R7_mA"], 500)
            self.assertAlmostEqual(rows["U46"]["R7_mA"], 481.42, delta=0.02)
            self.assertAlmostEqual(rows["U5+U46"]["tail_at_500mA"], 0.1875, delta=0.0002)


if __name__ == "__main__":
    unittest.main()
