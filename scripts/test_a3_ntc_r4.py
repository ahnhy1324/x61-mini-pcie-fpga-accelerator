"""Netlist mutations and synthetic R4 capture tests. No claim of bench data."""

import csv
import json
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_r4_capture import AUX, COLUMNS, MIN_TP10_US, inspect
from check_a3_pcie_startup import dnp_refs, inspect_a3
from check_card_core_monitor_connectivity import read_netlist

R4 = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip")


class Assembly(unittest.TestCase):
    def test_copper_and_cam(self):
        with ZipFile(R4) as z:
            data = json.loads(z.read("Checks/R4-copper.json"))
            cam = json.loads(z.read("Checks/RAMP-checks.json"))
            art = json.loads(z.read("Checks/RAMP-artwork.json"))
            vias = list(csv.DictReader(StringIO(z.read("CAM/A3-via-in-pad.csv").decode())))
            parts = json.loads(z.read("Checks/power-check.json"))["capacitors"]
            self.assertEqual(
                z.read("Drawings/R4-copper.svg"), R4.with_name("A3-NTC-RAMP-R4-copper.svg").read_bytes()
            )
            self.assertEqual(
                z.read("Checks/C23-bias.json"), Path("docs/data/a3-ntc-aux-bias.json").read_bytes()
            )
        self.assertEqual(cam["opens"] + cam["shorts"] + cam["copper"]["unprobed_islands"], 0)
        self.assertEqual(cam["planes"]["ground_missing_outside_launch_mm"], 0)
        self.assertEqual(cam["unchanged_high_speed"], 188)
        self.assertEqual(len(vias), 193)
        self.assertIn("F.Cu R113.2", [r["SMT lands"] for r in vias])
        self.assertIn("B.Cu C44.2", [r["SMT lands"] for r in vias])
        for layer in ("Cu", "Mask", "Paste"):
            self.assertEqual(art[f"U1_F_{layer}_matched_centers_areas"], 381)
            self.assertEqual(art[f"U46_F_{layer}_centers_sizes"], 10)
        self.assertGreaterEqual(data["R4"]["In2_path_um"], 260)
        for n in data["order"]:
            for key in ("release_mV", "slow_detect_mV"):
                self.assertGreater(data["R4"]["rails"][n][key], data["R3"]["rails"][n][key])
        grid = data["R4"]["stress_10mV_half_R"]
        self.assertEqual(sum(r["cases"] for r in grid.values()), 960)
        self.assertLess(grid["3"]["min_room_mV"], 0)
        self.assertGreater(grid["4"]["min_room_mV"], 2.7)
        self.assertGreater(parts["C23_sensitivity_uF"], parts["C23_screen_min_uF"])

    def test_divider_cam(self):
        with ZipFile(R4) as z:
            result = json.loads(z.read("Checks/R4-sense.json"))
            report = json.loads(z.read("Checks/RAMP-checks.json"))
            self.assertEqual(
                z.read("Drawings/R4-sense.svg"), R4.with_name("A3-NTC-RAMP-R4-sense.svg").read_bytes()
            )
            self.assertEqual(json.loads(z.read("Checks/power-check.json"))["revision"], "NTC-RAMP-R4.1")
            for row in csv.DictReader(StringIO(z.read("Assembly/RAMP-CPL.csv").decode())):
                if row["Ref"] in {"R112", "R113", "R182"}:
                    self.assertEqual(row["Side"], "top")
        self.assertEqual(report["pcb_revision"], "R4.1")
        self.assertEqual(report["drills"]["count"], 665)
        self.assertEqual(report["planes"]["windows"], 60)
        self.assertEqual(report["planes"]["pcie_refclk"], 18)
        self.assertTrue(all(r["net"].startswith("KELVIN_") for r in report["planes"]["remaining_gaps"]))
        new = result["R4.1"]
        self.assertLess(new["routes"]["SENSE"]["X2_mm"], 4)
        self.assertEqual(new["routes"]["SENSE"]["vias"], 1)
        self.assertLess(new["kelvin_mV"], 0.06)
        self.assertGreater(new["release_mV"], result["R4"]["release_mV"])
        self.assertEqual(result["X2_pads"]["U20.8"][:2], ["B", "SENSE_SERDES_2V5"])
        self.assertEqual(result["X2_pads"]["NT7.2"][:2], ["F", "KELVIN_SERDES_2V5"])

    def test_rt_trial_does_not_replace_bom(self):
        from check_a3_ntc_rt import ALT, BASE, scenarios

        with ZipFile(R4) as z:
            results = json.loads(z.read("Checks/R4-C144.json"))
            rows = scenarios(json.loads(z.read("Checks/power-check.json")))
            bom = z.read("Assembly/RAMP-BOM.csv")
        self.assertEqual(rows, results["scenarios"])
        self.assertEqual(
            (results["matching_nets"], results["matching_positions"], len(results["matching_CAM"])),
            (433, 294, 17),
        )
        self.assertIn(BASE.encode(), bom)
        self.assertNotIn(ALT.encode(), bom)
        self.assertFalse(any(r["margin_100_ms"] >= 0 and r["fast_310_mA"] < 500 for r in rows))
        default, trial = sorted([r for r in rows if r["C173_nF"] == 8.2], key=lambda r: -r["C144_pF"])
        self.assertAlmostEqual(trial["margin_100_ms"] - default["margin_100_ms"], 4.04)
        self.assertLess(default["margin_100_ms"], 0)
        self.assertGreater(trial["margin_100_ms"], 0)
        self.assertLess(trial["rt_low_ms"], 1.75)

    def test_pins_and_population(self):
        with ZipFile(R4) as z:
            xml = z.read("Checks/net.xml")
            self.assertEqual(
                z.read("Checks/check_a3_ntc_r4_capture.py"),
                Path("scripts/check_a3_ntc_r4_capture.py").read_bytes(),
            )
            self.assertEqual(z.read("Checks/R4-capture.csv").decode().strip(), ",".join(COLUMNS))
            bom = {
                r["Reference"]: r["MPN"]
                for r in csv.DictReader(StringIO(z.read("Assembly/RAMP-BOM.csv").decode()))
            }
            cpl = {r["Ref"] for r in csv.DictReader(StringIO(z.read("Assembly/RAMP-CPL.csv").decode()))}
            power = json.loads(z.read("Checks/power-check.json"))
            proof = json.loads(z.read("Checks/RAMP-R173.json"))
        nets, parts = read_netlist(BytesIO(xml))
        dnp = dnp_refs(xml)
        self.assertEqual(dnp, {"R1", "R2", "C166"})
        self.assertEqual(cpl, set(bom))
        self.assertEqual((len(nets), len(cpl)), (433, 294))
        self.assertEqual(proof["matching_nets"], len(nets))
        self.assertEqual(proof["matching_positions"], len(bom))
        self.assertEqual(power["B1_12"]["minimum_TP10_us"], MIN_TP10_US)
        self.assertLess(power["B1_12"]["per_mesh_mm2"]["0.02"]["fast_70"]["total_mA"], 500)
        self.assertGreater(power["B1_12"]["per_mesh_mm2"]["0.02"]["overlap_70"]["total_mA"], 500)
        self.assertLess(power["timing"]["completion"]["delay_x2"]["vs_100ms"], 0)
        trials = power["B1_12"]["per_mesh_mm2"]["0.02"]["C173_trials"]
        self.assertGreater(trials["GRM1555C1H682GE01D"]["fast_70_mA"], 500)
        self.assertLess(trials["GRM1555C1H103JE01D"]["fast_70_core310_mA"], 500)
        self.assertAlmostEqual(
            trials[bom["C173"]]["fast_70_mA"], power["B1_12"]["per_mesh_mm2"]["0.02"]["fast_70"]["total_mA"]
        )

        def audit(n=nets, p=parts, d=dnp):
            inspect_a3(n, p, d, aux_trim=True, aux_ramp=True)

        audit()
        self.assertAlmostEqual(AUX, power["limits"]["U5"]["nominal"], places=6)
        self.assertEqual(bom["R180"], "RC0201FR-07348KL")
        with self.assertRaises(ValueError):
            audit(p={**parts, "R180": ("316k 1%", parts["R180"][1], "RC0201FR-07316KL")})
        for ref in ("U46", "R14", "R180", "C23", "R183", "R184", "C172", "C173"):
            self.assertEqual(bom[ref], parts[ref][2])
            with self.assertRaises(ValueError):
                audit(d=dnp | {ref})
        for pin, n, target in [
            ("4", "unconnected-(U46-PG-Pad4)", "RAW_2V5"),
            ("6", "RAMP_2V5", "GND"),
            ("9", "/filters/AUX_CT", "GND"),
        ]:
            node = ("U46", pin)
            self.assertIn(node, nets[n])
            with self.assertRaises(ValueError):
                audit(n={**nets, n: nets[n] - {node}, target: nets[target] | {node}})
        with self.assertRaises(ValueError):
            audit(p={**parts, "U46": (*parts["U46"][:2], "TPS22998RYZR")})


class ColdStart(unittest.TestCase):
    def capture(self, peak=4.5, width=2000, pg=6900, c18=5700):
        stream = StringIO()
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for t in range(-150, 11900):

            def ramp(start, dt, v, t=t):
                return min(1, max(0, (t - start) / dt)) * v

            out = ramp(7400, width, 2.56)
            writer.writerow(
                [
                    t,
                    ramp(0, 100, 3.35),
                    peak if t >= 0 else 0,
                    ramp(300, 700, 3.18),
                    ramp(4200, 550, 1.854),
                    ramp(5000, 550, 1.123),
                    out,
                    ramp(10000, 25, 1.854),
                    ramp(c18, 1050, 2.56),
                    ramp(7000, 230, 1.05),
                    ramp(5100, 500, 1.123),
                    out,
                    ramp(pg, 130, 1.55),
                ]
            )
        stream.seek(0)
        return inspect(stream, 10, 0.1, 0.05)

    def test_r4(self):
        sample = self.capture()
        self.assertEqual(sample["verdict"], "WITHIN_SAMPLED_BUDGET")
        for edge in ("10", "90"):
            self.assertEqual(
                sample[f"crossing_{edge}_us"]["AUX"], sample["ramp"]["crossing_us"][f"TP10_{edge}"]
            )
        self.assertEqual(self.capture(peak=4.96)["verdict"], "REVIEW")
        self.assertEqual(self.capture(peak=5.1)["verdict"], "HOLD")
        self.assertIn("TP10 faster than 70% efficiency screen", self.capture(width=1500)["issues"])
        self.assertIn("ON outside guaranteed low while PG low", self.capture(pg=7300)["issues"])
        self.assertIn("U5 and U46 charging may overlap", self.capture(c18=7000)["issues"])


if __name__ == "__main__":
    unittest.main()
