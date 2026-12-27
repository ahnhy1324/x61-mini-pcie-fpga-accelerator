"""Check the packaged P2 against its netlist, assembly and threshold calculations."""

import csv
import json
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from a3_reset_limits import evaluate
from build_a3_reset import ART
from check_a3_thermal_captures import NTC_COLUMNS, NTC_PROFILES, assess_row
from check_card_core_monitor_connectivity import read_netlist


class P2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = ZipFile(str(ART) + ".zip")
        cls.addClassCleanup(cls.z.close)
        cls.nets, cls.parts = read_netlist(BytesIO(cls.z.read("Checks/net.xml")))

    def data(self, name):
        return json.loads(self.z.read("Checks/" + name + ".json"))

    def test_pins(self):
        self.assertEqual(self.nets["PERST_N"], {("J1", "22"), ("R5", "1")})
        self.assertEqual(self.nets["PERST_BIAS"], {("R5", "2"), ("R4", "1"), ("R183", "2"), ("U7", "4")})
        self.assertEqual(self.nets["PERST_1V8_N"], {("U7", "5"), ("U1", "R1")})
        self.assertEqual(self.nets["unconnected-(U7-NC-Pad3)"], {("U7", "3")})
        self.assertIn(("U7", "2"), self.nets["GND"])
        self.assertTrue({("U7", "1"), ("C5", "1"), ("R183", "1")} <= self.nets["IO_1V8"])

    def test_probe_and_enable_paths(self):
        self.assertTrue({("TP14", "1"), ("U12", "7"), ("U30", "1")} <= self.nets["USB_CC_HIGH_N"])
        self.assertIn(("U12", "8"), self.nets["USB_CC_OUT2"])
        self.assertNotIn(("U30", "1"), self.nets["USB_CC_OUT2"])
        self.assertIn(("TP1", "1"), self.nets["PROGRAM_N"])
        self.assertIn(("U43", "3"), self.nets["GND"])
        self.assertIn(("U43", "4"), self.nets["VIN_PROTECTED"])
        self.assertIn(("U15", "13"), self.nets["USB_AUX3V3"])
        self.assertIn(("U11", "12"), self.nets["USB_FT3V3"])
        for r in ("R4", "R5", "R183"):
            self.assertIn("R_0402", self.parts[r][1])
        for r in self.data("cap")["models"]:
            if r["net"] == "PERST_BIAS":
                self.assertTrue(0 < r["coupling_fF"]["/debug/DONE_BUF"] < 20)

    def test_corners_and_io_trim(self):
        calc = evaluate(self.parts, self.nets)
        self.assertEqual(self.data("reset"), calc)
        self.assertEqual(calc["corners"], 128)
        self.assertGreater(calc["U4_PWM_V"][0], 1.83)
        self.assertLess(calc["U4_PWM_V"][1], 1.88)
        self.assertGreater(calc["high_margin_mV"], 85)
        self.assertGreater(calc["low_margin_mV"], 100)
        self.assertLess(calc["unpowered_resistor_model"]["sense_V"][0], 0)
        self.assertFalse(calc["measured"])
        for ref in ("R138", "R4", "R5", "R183"):
            with self.assertRaises(AssertionError):
                evaluate({**self.parts, ref: ("DNP", "", "")}, self.nets)
        altered = dict(self.nets)
        altered["/power/FB_U4"] = self.nets["/power/FB_U4"] - {("R138", "1")}
        with self.assertRaises(AssertionError):
            evaluate(self.parts, altered)

    def test_copper_supply(self):
        d = self.data("local")
        cases = d["fine"]["cases"]
        self.assertEqual(len(cases), 114)
        self.assertLess(d["max_delta_mV"], 0.02)
        self.assertGreater(min(v["u7_min_V"] for v in cases), 1.826)
        self.assertLess(max(v["u7_max_V"] for v in cases), 1.89)
        self.assertLess(max(abs(v["u7_gnd_host_mV"]) for v in cases), 5)
        self.assertLess(max(abs(v["r4_gnd_delta_mV"]) for v in cases), 0.1)

    def test_thermal_rework(self):
        t = self.data("thermal")
        self.assertEqual(
            (len(t["matching_CAM"]), t["matching_positions"], t["matching_nets"]), (17, 295, 435)
        )
        self.assertEqual(t["57k6"]["mpn"], self.parts["R173"][2])
        self.assertEqual(t["71k5"]["mpn"], "RT0402BRD0771K5L")
        for option, error, want in (("57k6", "0", False), ("71k5", "2.70", True), ("71k5", "2.71", False)):
            values = ("sample", "example", "not measured", "ntc_" + option, "58", "4", "1", error, "70")
            row = dict(zip(NTC_COLUMNS, values, strict=True))
            self.assertEqual(assess_row(row, NTC_COLUMNS, NTC_PROFILES)["passed"], want)

    def test_bench(self):
        ports = self.data("B1.12")
        self.assertEqual(ports["A3_edge_contacts_verified"], 52)
        self.assertEqual(ports["probes"]["mini_PERST_N"], ["TP2.1", "JM1.22", "A3 J1.22", "A3 R5.1"])
        self.assertEqual(ports["probes"]["mini_PERST_1V8_N"], ["A3 U7.5", "A3 U1.R1"])
        self.assertEqual(ports["B1_Mini_assembled"]["fitted"], "R32")

    def test_package(self):
        d = self.data("CAM")
        self.assertEqual((d["pcb_revision"], d["net_count"], d["installed"]), ("R4.10-P2", 435, 295))
        self.assertFalse(d["opens"] or d["shorts"] or d["copper"]["unprobed_islands"])
        self.assertEqual((d["copper"]["conductors"], d["ipc_contacts"]), (428, 2005))
        self.assertEqual(d["drills"]["type_vii"], 186)
        self.assertLess(d["lines"]["PERST_BIAS"], 3.6)
        self.assertLess(d["lines"]["PERST_N"], 20)
        self.assertGreater(d["cam_review"]["nearest_top_mm"]["SPI_IO3"], 1.6)
        self.assertEqual(self.data("reset")["R138_percent"], 3.1)
        for row in self.data("local")["fine"]["cases"]:
            self.assertAlmostEqual(
                row["u7_min_V"] + row["u7_local_loss_mV"] / 1000, self.data("reset")["U4_PWM_V"][0], 6
            )
        self.assertFalse(self.data("cap")["measured"])
        for n in ("PERST_N", "PERST_BIAS"):
            results = [r for r in self.data("cap")["models"] if r["net"] == n]
            self.assertEqual(len(results), 5)
            coarse, ref, fine, open_side, higher = [r["pF"] for r in results]
            self.assertLess(abs(coarse / ref - 1), 0.10)
            self.assertLess(abs(fine / ref - 1), 0.08)
            self.assertLess(open_side, ref)
            self.assertLess(ref, higher)
            self.assertLess(higher, 4.0 if n == "PERST_N" else 1.5)
        self.assertTrue(all(x["matched"] == 381 for x in self.data("U1")["CAM"].values()))
        self.assertEqual(d["cam_review"]["bias_center_gap_mm"], 0)
        self.assertFalse(
            any(self.data("drc")[k] for k in ("violations", "schematic_parity", "unconnected_items"))
        )
        self.assertFalse(any(s["violations"] for s in self.data("erc")["sheets"]))
        self.assertEqual(len(self.data("erc")["sheets"]), 18)
        self.assertEqual(
            sorted(v["type"] for v in self.data("extra-drc")["violations"]),
            ["footprint_type_mismatch", "missing_courtyard"],
        )
        self.assertEqual(self.z.read("README.md"), Path("docs/manufacturing/a3-reset-p2.md").read_bytes())
        self.assertEqual(len([p for p in self.z.namelist() if p.endswith(".pdf")]), 1)
        sheets = [p for p in self.z.namelist() if p.endswith(".kicad_sch")]
        self.assertEqual(len(sheets), 18)
        for path in sheets:
            self.assertIn(b'(rev "R4.10-P2")', self.z.read(path))
        bom = {
            r["Reference"]: r
            for r in csv.DictReader(self.z.read("Assembly/P2-BOM.csv").decode().splitlines())
        }
        cpl = {
            r["Ref"]: r for r in csv.DictReader(self.z.read("Assembly/P2-CPL.csv").decode().splitlines())
        }
        self.assertEqual(bom.keys(), self.data("step")["parts"].keys())
        self.assertEqual(bom.keys(), cpl.keys())
        for ref, row in bom.items():
            self.assertEqual((row["Value"], row["Footprint"], row["MPN"]), self.parts[ref])
        self.assertFalse({"R1", "R2", "C166"} & bom.keys())


if __name__ == "__main__":
    unittest.main()
