"""Exercise startup data handling with synthetic examples only."""

import csv
import json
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


class RampCapture(unittest.TestCase):
    def test_cold_start_limits(self):
        from check_a3_ntc_ramp_capture import COLUMNS, inspect

        def case(peak=4.5, duration=1600, vcca=2100, enable=4250, early=False, early_io=False):
            buf = StringIO()
            w = csv.writer(buf)
            w.writerow(COLUMNS)
            for t in range(-150, 11200):
                t0 = t - 3000

                def ramp(edge, width, top, t=t):
                    return top * max(0, min(1, (t - edge) / width))

                output = ramp(4400, duration, 2.56, t0)
                w.writerow(
                    [
                        t,
                        ramp(0, 100, 3.35),
                        0 if t < 0 else peak,
                        ramp(300, 700, 3.18),
                        ramp(1200, 550, 1.854, t if early_io else t0),
                        ramp(2000, 550, 1.123, t0),
                        output,
                        ramp(6750, 25, 1.854, t0),
                        ramp(2900, 1050, 2.56, t0),
                        ramp(1800 if early else enable, 200, 1.854, t0),
                        ramp(vcca, 500, 1.123, t0),
                        output,
                    ]
                )
            buf.seek(0)
            return inspect(buf, 10, 0.1, 0.05)

        self.assertEqual(case()["verdict"], "WITHIN_SAMPLED_BUDGET")
        self.assertEqual(case(peak=5.1)["verdict"], "HOLD")
        self.assertIn("TP10 faster than 0.834 ms screen", case(duration=800)["issues"])
        self.assertEqual(case(duration=1100)["verdict"], "WITHIN_SAMPLED_BUDGET")
        self.assertIn("Check TP7 and TP35 for early IO enable", case(early_io=True)["issues"])
        self.assertIn("ON possible before C18 reached 98%", case(early=True)["issues"])
        self.assertIn("VCCAUXA present before VCCA settled", case(vcca=4700)["issues"])
        self.assertIn("TP10 precharge before ON", case(enable=5200)["issues"])
        with self.assertRaises(ValueError):
            inspect(StringIO(",".join(COLUMNS) + "\n0,1,2\n"), 10, 0.1, 0.05)


class Population(unittest.TestCase):
    def test_aux_trial_and_optional_thermal_rework(self):
        with ZipFile(A3_NTC_QUOTE.with_name("A3-NTC-AUX-ENGINEERING.zip")) as f:
            xml = f.read("Checks/net.xml")
            proof = json.loads(f.read("Checks/AUX-R173.json"))
            data = json.loads(f.read("Checks/a3-ntc-aux-trim.json"))
            bom = list(csv.DictReader(StringIO(f.read("Assembly/AUX-trial-BOM.csv").decode("utf-8-sig"))))
            cpl = list(csv.DictReader(StringIO(f.read("Assembly/AUX-trial-CPL.csv").decode("utf-8-sig"))))
        nets, parts = read_netlist(BytesIO(xml))
        dnp = dnp_refs(xml)
        self.assertEqual(dnp, {"R1", "R2", "C166"})
        self.assertEqual(len(bom), len(cpl))
        self.assertEqual(len(cpl), 289)
        self.assertEqual(len(nets), 429)
        self.assertEqual({r["Reference"]: r["Value"] for r in bom}, {r["Ref"]: r["Val"] for r in cpl})
        fitted = {r["Reference"]: r["Quote MPN"] for r in bom}
        for r in ("C140", "C143", "C146", "C147", "R12", "R173", "R180", "R181", "R182"):
            self.assertEqual(fitted[r], parts[r][2])
        option = {**parts, "R173": ("71.5k 0.1%", parts["R173"][1], "RT0402BRD0771K5L")}
        for name, population in [("57k6", parts), ("71k5", option)]:
            audit = inspect_a3(nets, population, dnp, aux_trim=True, r173_rework=name == "71k5")
            self.assertEqual(audit["ntc_thermal_window"]["temperatures"], proof[name]["temperatures"])
            for rail, mon in data["startup"]["monitors"].items():
                self.assertEqual(audit["undervoltage_dividers"][rail], mon)
        self.assertEqual(proof["matched_timer"], data["startup"]["timer"])
        self.assertEqual(len(proof["matching_CAM"]), 17)
        self.assertEqual(proof["physical"]["STEP_unchanged_bounds"], len(cpl))
        for wrong, rework in [(parts, True), (option, False)]:
            with self.assertRaises(ValueError):
                inspect_a3(nets, wrong, dnp, aux_trim=True, r173_rework=rework)
        invalid = {**parts, "C143": ("1n 50V C0G 5%", parts["C143"][1], "GRM0335C1H102JE01D")}
        with self.assertRaises(ValueError):
            inspect_a3(nets, invalid, dnp, aux_trim=True)
        with self.assertRaises(ValueError):
            inspect_a3(nets, parts, dnp | {"R181"}, aux_trim=True)
        for row in data["sequential_option"]["sources"].values():
            self.assertLess(row["nominal"]["split_peak_mA"], row["nominal"]["if_overlap_mA"])
        self.assertLess(data["trial_inrush"]["base"]["B1"]["bias_22u"]["source_demand_A"], 0.5)
        self.assertGreater(data["trial_inrush"]["base"]["B1"]["nominal"]["source_demand_A"], 0.5)

    def test_ramp_assembly_and_rework(self):
        with ZipFile(A3_NTC_QUOTE.with_name("A3-NTC-RAMP-EVAL.zip")) as z:
            xml = z.read("Checks/net.xml")
            power = json.loads(z.read("Checks/power-check.json"))
            cam = json.loads(z.read("Checks/RAMP-checks.json"))
            art = json.loads(z.read("Checks/RAMP-artwork.json"))
            proof = json.loads(z.read("Checks/RAMP-R173.json"))
            delta = json.loads(z.read("Checks/R2-change.json"))
            self.assertEqual(len(delta["identical_gerber_primitives_by_polarity"]), 15)
            self.assertEqual(len(delta["identical_drill_commands"]), 2)
            self.assertEqual([c["Ref"] for c in delta["changed"]], ["C24", "C147"])
            bom = list(csv.DictReader(StringIO(z.read("Assembly/RAMP-BOM.csv").decode())))
            cpl = list(csv.DictReader(StringIO(z.read("Assembly/RAMP-CPL.csv").decode())))
            self.assertEqual(sum(k.endswith(".kicad_sch") for k in z.namelist()), 18)
            self.assertEqual(sum(k.endswith(".pdf") for k in z.namelist()), 1)
            self.assertIsNone(z.testzip())
        nets, parts = read_netlist(BytesIO(xml))
        dnp = dnp_refs(xml)
        self.assertEqual(dnp, {"R1", "R2", "C166"})
        self.assertEqual(len({r["Reference"] for r in bom}), 292)
        self.assertEqual({r["Reference"]: r["Value"] for r in bom}, {r["Ref"]: r["Val"] for r in cpl})
        self.assertEqual(len(nets), 431)
        for rework in (False, True):
            lot = dict(parts)
            if rework:
                lot["R173"] = ("71.5k 0.1%", parts["R173"][1], "RT0402BRD0771K5L")
            check = inspect_a3(nets, lot, dnp, r173_rework=rework, aux_trim=True, aux_ramp=True)
            self.assertEqual(
                check["ntc_thermal_window"]["temperatures"],
                proof["71k5" if rework else "57k6"]["temperatures"],
            )
        with self.assertRaises(ValueError):
            inspect_a3(nets, parts, dnp, aux_trim=True)
        for net, node in [("RAW_2V5", ("TP10", "1")), ("PG_AUX", ("U46", "10"))]:
            with self.assertRaises(ValueError):
                inspect_a3({**nets, net: nets[net] | {node}}, parts, dnp, aux_trim=True, aux_ramp=True)
        self.assertEqual(cam["copper"]["conductors"], 424)
        self.assertEqual(cam["opens"] + cam["shorts"] + cam["copper"]["unprobed_islands"], 0)
        for layer in ("Cu", "Mask", "Paste"):
            self.assertEqual(art["U1_F_" + layer + "_matched_centers_areas"], 381)
            self.assertEqual(art["U46_F_" + layer + "_centers_sizes"], 10)
        self.assertGreater(power["timing"]["separation_example_ms"], 0.07)
        self.assertEqual(power["revision"], "NTC-RAMP-R2")
        for ref, mpn in {"C147": "GRM1555C1H102GA01D", "C24": "GRM155R60J156ME15D"}.items():
            self.assertEqual(parts[ref][2], mpn)
            self.assertEqual(next(r["Quote MPN"] for r in bom if r["Reference"] == ref), mpn)
            self.assertEqual(next(r["Val"] for r in cpl if r["Ref"] == ref), parts[ref][0])
        self.assertEqual({**proof["matched_timer"], "CT2": proof["57k6"]["CT2"]}, power["startup"]["timer"])
        self.assertGreater(proof["71k5"]["CT2"]["aligned_guard_ms"], 1.0)
        self.assertLess(proof["71k5"]["CT2"]["thermal_path_ms"], proof["57k6"]["CT2"]["thermal_path_ms"])
        self.assertGreater(power["startup"]["timer"]["CT2"]["aligned_guard_ms"], 1)
        self.assertGreater(power["capacitors"]["C17_C18_sensitivity_uF"], 10)
        self.assertGreater(power["capacitors"]["candidates"][parts["C24"][2]]["screen_uF"], 3)
        self.assertGreater(power["timing"]["completion"]["typ"]["vs_100ms"], 8)
        slow = power["timing"]["completion"]["very_slow"]
        self.assertGreater(slow["vs_100ms"], 5)
        self.assertLess(slow["vs_host_ms"]["aligned_trial"]["at_release"], 0)
        self.assertGreater(slow["vs_host_ms"]["aligned_trial"]["plus_20"], 5)
        self.assertLess(slow["vs_host_ms"]["slow_ramp_trial"]["plus_20"], -4)
        with self.assertRaises(ValueError):
            inspect_a3(
                nets,
                {**parts, "C147": ("2.2n 50V C0G 2%", parts["C147"][1], "GRM1555C1H222GA01D")},
                dnp,
                aux_trim=True,
                aux_ramp=True,
            )
        for src in ("B1", "B1_75"):
            cases = power["split"]["sources"][src]
            self.assertLess(cases["rapid"]["split_peak_mA"], 500)
            self.assertGreater(cases["half_time"]["if_overlap_mA"], 500)
            self.assertLess(cases["half_time"]["split_peak_mA"], 490)
            self.assertGreater(cases["half_time"]["efficiency_70_mA"], 500)
            self.assertTrue(0.70 < cases["half_time"]["minimum_efficiency"] < 0.75)
        self.assertGreater(slow["vs_host_ms"]["prepowered_control"]["at_release"], 200)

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
