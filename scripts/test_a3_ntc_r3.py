"""Netlist mutations and synthetic R3 capture tests. No claim of bench data."""

import csv
import json
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from check_a3_ntc_r3_capture import COLUMNS, MIN_TP10_US, inspect
from check_a3_pcie_startup import dnp_refs, inspect_a3
from check_card_core_monitor_connectivity import read_netlist

R3 = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R3.zip")


class Assembly(unittest.TestCase):
    def test_pins_and_population(self):
        with ZipFile(R3) as z:
            xml = z.read("Checks/net.xml")
            self.assertEqual(
                z.read("Checks/check_a3_ntc_r3_capture.py"),
                Path("scripts/check_a3_ntc_r3_capture.py").read_bytes(),
            )
            self.assertEqual(z.read("Checks/R3-capture.csv").decode().strip(), ",".join(COLUMNS))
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
        for ref in ("U46", "R14", "R183", "R184", "C172", "C173"):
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

    def test_r3(self):
        self.assertEqual(self.capture()["verdict"], "WITHIN_SAMPLED_BUDGET")
        self.assertEqual(self.capture(peak=4.96)["verdict"], "REVIEW")
        self.assertEqual(self.capture(peak=5.1)["verdict"], "HOLD")
        self.assertIn("TP10 faster than 70% efficiency screen", self.capture(width=1500)["issues"])
        self.assertIn("ON outside guaranteed low while PG low", self.capture(pg=7300)["issues"])
        self.assertIn("U5 and U46 charging may overlap", self.capture(c18=7000)["issues"])


if __name__ == "__main__":
    unittest.main()
