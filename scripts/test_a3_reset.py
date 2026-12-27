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

    def test_jtag_and_usb_isolation(self):
        self.assertEqual(self.parts["U16"][2], "TMUX1574RSVR")
        for signal, port, switch, common, ball in [
            ("TCK", "3", "16", "2", "T5"),
            ("TMS", "4", "3", "5", "U5"),
            ("TDI", "5", "9", "7", "R5"),
            ("TDO", "6", "12", "10", "V4"),
        ]:
            self.assertEqual(self.nets["J2_" + signal], {("J2", port), ("U16", switch)})
            fpga = self.nets["JTAG_" + signal]
            self.assertIn(("U1", ball), fpga)
            self.assertFalse(any(ref == "J2" for ref, _ in fpga))
            if signal == "TDO":
                self.assertIn(("R59", "1"), fpga)
                self.assertEqual(self.nets["JTAG_TDO_MUX"], {("R59", "2"), ("U16", common)})
            else:
                self.assertIn(("U16", common), fpga)
        self.assertIn(("U16", "13"), self.nets["JTAG_ISOLATE_N"])
        for data, link, pin, contacts in [
            ("DM", "R45", "6", ("A7", "B7")),
            ("DP", "R44", "7", ("A6", "B6")),
        ]:
            self.assertEqual(self.nets["USB_" + data], {(link, "2"), ("U11", pin)})
            port = self.nets["USB_" + data + "_PORT"]
            self.assertTrue({(link, "1"), *(("J3", n) for n in contacts)} <= port)
            self.assertEqual({ref for ref, _ in port}, {link, "J3", "D4"})
            self.assertFalse(port & self.nets["USB_VBUS_5V"])
        self.assertEqual({p for r, p in self.nets["USB_VBUS_5V"] if r == "J3"}, {"A4", "A9", "B4", "B9"})
        self.assertIn(("R118", "1"), self.nets["VIN_PROTECTED"])
        self.assertTrue({("R118", "2"), ("TP37", "1"), ("U43", "5")} <= self.nets["CORE_GROUP_OK"])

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

    def test_thermal_map(self):
        report = self.data("P2-thermal-map")
        self.assertFalse(report["measured"])
        self.assertEqual(report["revision"], self.data("CAM")["pcb_revision"])
        self.assertEqual(
            self.z.read("Drawings/P2-thermal.svg"), Path(str(ART) + "-thermal.svg").read_bytes()
        )
        for r, pin, n in (("R177", "7", "THERM_WARM"), ("R178", "1", "THERM_COOL")):
            self.assertTrue({(r, "1"), ("U45", pin)} <= self.nets[n])
            self.assertEqual(report["sites"][r]["net"], n)
            self.assertGreater(report["sites"][r]["open_beyond_case_mm2"], 0.19)
        self.assertEqual(report["sites"]["TH1"]["center_mm"], [114.54, 100.57])
        self.assertEqual(report["sites"]["R173"]["center_mm"], [128.94, 95.74])
        self.assertEqual(report["sites"]["R173"]["mpn"], self.parts["R173"][2])

    def test_seating_and_screws(self):
        report = json.loads(Path("docs/data/a3-reset-p2-fit.json").read_bytes())
        self.assertEqual(report["revision"], "A3 " + self.data("CAM")["pcb_revision"])
        self.assertEqual(report["A3"], ART.name + ".zip")
        self.assertEqual(report["step_models_compared"], 295)
        self.assertEqual(report["inspection_STEP_solids_reimported"], 296)
        self.assertEqual(report["shared_gold_finger_flashes"], 52)
        self.assertEqual(report["shared_contact_edge_CAM_segments"], 13)
        self.assertEqual(report["shared_mounting_NPTHs"], 2)
        self.assertEqual(report["assembly"]["J3_laminate_intersection_mm3"], 0)
        self.assertEqual(len(report["silk"]), 4)
        for row in report["silk"]:
            self.assertGreater(row["ink_margin_to_circle_mm"], 0.15)
        self.assertIsNone(report["measured_X61_FRU"])
        with Path("docs/manufacturing/a3-reset-p2-clearance.csv").open(
            encoding="utf-8-sig", newline=""
        ) as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 296)
        from math import hypot

        refs = {k for k, (_, _, p) in self.parts.items() if p and p.startswith(("GRM188", "CL10A"))}
        self.assertEqual(len(refs), 15)
        near = {}
        for station in report["stations"]:
            ref = station["ref"]
            if ref not in refs:
                continue
            mpn = self.parts[ref][2]
            self.assertIn(mpn, report["package_dimension_sources"])
            height = 1.085 if mpn.startswith("GRM") else 1.035 if mpn.startswith("CL10A226") else 0.985
            self.assertAlmostEqual(station["projection_from_laminate_mm"], height)
            self.assertAlmostEqual(station["inspection_gap_from_laminate_mm"], height + 0.2)

            def gap(other, station=station):
                return hypot(
                    *(
                        max(
                            0,
                            station[t + "0_mm"] - other[t + "1_mm"],
                            other[t + "0_mm"] - station[t + "1_mm"],
                        )
                        for t in "xs"
                    )
                )

            near[ref] = min(
                gap(o) for o in report["stations"] if o != station and o["face"] == station["face"]
            )
        self.assertEqual(near.keys(), refs)
        self.assertAlmostEqual(min(near.values()), 0.455, 5)
        self.assertAlmostEqual(near["C8"], 0.60, 5)
        self.assertEqual({r["ref"] for r in rows}, set(self.data("step")["parts"]))
        self.assertIn(b'(gr_text "O1"', self.z.read("Hardware/Card/x61_accel.kicad_pcb"))
        for row, station in zip(rows, report["stations"], strict=True):
            for key, value in station.items():
                self.assertEqual(row[key], str(value))
        for suffix in ("-clearance.step", "-fit.svg"):
            self.assertTrue(Path(str(ART) + suffix).is_file())

    def test_bench(self):
        ports = self.data("B1.12")
        self.assertEqual(ports["A3_edge_contacts_verified"], 52)
        self.assertEqual(ports["probes"]["mini_PERST_N"], ["TP2.1", "JM1.22", "A3 J1.22", "A3 R5.1"])
        self.assertEqual(ports["probes"]["mini_PERST_1V8_N"], ["A3 U7.5", "A3 U1.R1"])
        self.assertEqual(ports["B1_Mini_assembled"]["fitted"], "R32")

    def test_powerup_evidence(self):
        from check_a3_reset_capture import FIELDS, WINDOWS, assess

        self.assertEqual(self.z.read("Checks/P2-boot.csv").decode().splitlines(), [",".join(FIELDS)])
        self.assertEqual(
            self.z.read("Checks/check_a3_reset_capture.py"),
            Path("scripts/check_a3_reset_capture.py").read_bytes(),
        )
        row = dict.fromkeys(FIELDS, "")
        row.update(
            revision="R4.10-P2C",
            fixture="B1.12",
            scope_record="synthetic",
            edge_error_us="0.05",
            voltage_error_mV="2",
            J1_valid_ms="1",
            CLKREQ_low_ms="1.03",
            REFCLK_valid_ms="74",
            TP1_program_ms="32",
            A3_TP2_init_ms="40",
            TP3_done_ms="96",
            J1_22_release_ms="116",
            U7_5_release_ms="116.001",
            J1_22_pF="5",
            cap_error_pF="0.2",
            J1_22_abs_leak_uA="8.5",
            leak_error_uA="0.3",
            R7_peak_mA="496.99",
            current_error_mA="3",
            extra_U7_5_edges="0",
            enumerated="yes",
        )
        for n, x in zip(WINDOWS, ("3.28", "1.83", "0.1", "3.2", "0.32", "0.83"), strict=True):
            row[n + "_min_V"] = row[n + "_max_V"] = x
        ok = assess(row)
        self.assertEqual(ok["result"], "WITHIN_RECORDED_LIMITS")
        self.assertEqual(ok["release_delay_us"], [0.9, 1.1])
        x61 = dict(row, fixture="X61", R7_peak_mA="", current_error_mA="")
        self.assertEqual(assess(x61)["result"], "REVIEW")
        x61["CN10_1V5_valid_ms"] = "1.01"
        self.assertEqual(assess(x61)["result"], "WITHIN_RECORDED_LIMITS")
        for change in [
            {"J1_22_pF": "6.81"},
            {"J1_22_abs_leak_uA": "9.71"},
            {"U7_4_high_min_V": "0.512"},
            {"U7_4_low_max_V": "0.4684"},
            {"U7_supply_min_V": "1.801"},
            {"TP3_done_ms": "115.99995"},
            {"U7_5_release_ms": "115"},
            {"enumerated": "no"},
            {"extra_U7_5_edges": "1"},
            {"REFCLK_valid_ms": "115.9"},
            {"R7_peak_mA": "497"},
            {"R7_peak_mA": "497.01"},
            {"R7_peak_mA": "501", "current_error_mA": ""},
            {"CLKREQ_low_ms": "1.10"},
        ]:
            self.assertEqual(assess({**row, **change})["result"], "HOLD", change)
        for change in [
            {"TP3_done_ms": "100.9999"},
            {"TP3_done_ms": "101"},
            {"U7_5_release_ms": "116.00005"},
            {"cap_error_pF": ""},
        ]:
            self.assertEqual(assess({**row, **change})["result"], "REVIEW")
        for change in [
            {"revision": "R4.10"},
            {"CN10_1V5_valid_ms": "1"},
            {"edge_error_us": "nan"},
            {"edge_error_us": "0"},
            {"cap_error_pF": "-0.1"},
            {"U7_supply_min_V": "2"},
        ]:
            with self.assertRaises(ValueError):
                assess({**row, **change})

    def test_width_pour_and_checks(self):
        project = json.loads(self.z.read("Hardware/Card/x61_accel.kicad_pro"))["board"]["design_settings"]
        self.assertEqual(project["rules"]["min_connection"], 0.1)
        self.assertEqual(project["rule_severities"]["connection_width"], "error")
        for rule in ("copper_sliver", "track_width", "clearance"):
            self.assertNotEqual(project["rule_severities"][rule], "ignore")
        report = self.data("P2-width")
        self.assertEqual(report["routing"][1], self.data("CAM")["routing"])
        self.assertEqual(report["line_matches"], 4511)
        self.assertEqual(len(report["previous_connection_errors"]), 6)
        self.assertEqual(
            sorted(v["width_mm"] for v in report["previous_connection_errors"]),
            [0.0200, 0.0200, 0.0202, 0.0442, 0.0718, 0.0790],
        )
        self.assertFalse(self.data("drc")["violations"])
        self.assertEqual(len(report["prior_unchanged_non_copper_CAM"]), 6)
        changes = report["prior_io_openings"]
        self.assertEqual(len(changes), 3)
        for layer in ("Mask", "Paste", "Silkscreen"):
            self.assertEqual(
                changes["CAM/x61_accel-F_" + layer + ".gbr"],
                {"count": 4, "length_mm": [0.9, 0.8], "positive": layer != "Silkscreen"},
            )
        self.assertEqual(len(report["pours_mm2"]), 4)
        for name in report["pours_mm2"]:
            self.assertIn(name.encode(), self.z.read("Hardware/Card/x61_accel.kicad_pcb"))
        old, new = report["straight"]
        self.assertEqual([len(old), len(new)], [83, 5])
        self.assertEqual(sum(q[0].startswith("In") for q in old), 29)
        self.assertEqual(
            [(n, p) for _, n, p, *_ in new],
            [
                ("SLOT_3V3", [126.114999, 107.725]),
                ("CORE_1V1", [113.0, 98.8]),
                ("GND", [107.399999, 84.475]),
                ("GND", [119.0, 106.8]),
                ("IO_1V8", [105.8, 82.925]),
            ],
        )
        self.assertFalse(any(row[0].startswith("In") for row in new))
        self.assertEqual(report["references"]["ground_missing_outside_launch_mm"], 0)
        self.assertEqual(report["references"]["contiguous"], {"In1.Cu": 1, "In6.Cu": 1})
        self.assertEqual(report["references"]["centerline_increases"], 0)
        self.assertEqual(len(report["references"]["remaining_gaps"]), 4)
        self.assertEqual(self.z.read("Drawings/P2-width.svg"), Path(str(ART) + "-width.svg").read_bytes())

    def test_mating_courtyards_and_probe_readback(self):
        stats = self.data("P2-interfaces")
        self.assertEqual(
            stats["collision_controls"], [["C33", "J3"], ["J1", "Q1"], ["J1", "R120"], ["J1", "TP14"]]
        )
        self.assertEqual(stats["tp14_mm"], [0.025, 0.55])
        self.assertEqual(stats["shield_slot_to_paste_mm"], 0.75)
        self.assertEqual(list(stats["grounded_slots_per_layer"].values()), [4] * 8)
        self.assertEqual(stats["masks"]["F"], {"fingers": 26, "edge_mm": 5.29, "ref": "Q1"})
        self.assertEqual(stats["masks"]["B"], {"fingers": 26, "edge_mm": 5.795, "ref": "R120"})
        self.assertEqual(min(row["mask_mm"] for row in stats["mounts"]), 0.235)
        self.assertEqual(min(row["ink_mm"] for row in stats["mounts"]), 0.17857)
        self.assertEqual(stats["probe_ink_to_bore_mm"], {"V5": 0.182, "O1": 0.5883})
        self.assertEqual(stats["probe_copper_removed_added"]["F"], [5, 6])
        self.assertEqual(list(stats["probe_copper_removed_added"].values()).count([0, 0]), 7)
        self.assertEqual(
            self.z.read("Drawings/P2-interfaces.svg"), Path(str(ART) + "-interfaces.svg").read_bytes()
        )
        rows = list(csv.DictReader(self.z.read("Checks/P2-silk-drills.csv").decode().splitlines()))
        for side, counts in stats["ink_bore_projection"].items():
            for treatment, count in counts.items():
                self.assertEqual(
                    sum(r["Face"] == side and r["Treatment"] == treatment for r in rows), count
                )
        settings = json.loads(self.z.read("Hardware/Card/x61_accel.kicad_pro"))["board"]["design_settings"]
        self.assertNotIn("ignore", settings["rule_severities"].values())

    def test_monitor_gerber_windows(self):
        review = self.data("P2-monitors")
        windows = review["windows"]
        self.assertEqual(len(windows), 61)
        improved = set()
        for r in windows:
            a, b = r["before"], r["after"]
            self.assertLessEqual(b["raw_mm"], a["raw_mm"])
            self.assertLessEqual(b["outside_mm"], a["outside_mm"])
            if (r["layer"], r["net"]) == ("B", "HOST_RX_P"):
                self.assertIsNone(a["coverage"])
                self.assertIsNone(b["coverage"])
                self.assertEqual(a, b)
                self.assertAlmostEqual(b["raw_mm"], 0.599999, 6)
                self.assertEqual(b["outside_mm"], 0)
            else:
                self.assertGreaterEqual(b["coverage"], a["coverage"])
            if a["outside_mm"] > b["outside_mm"]:
                self.assertTrue(r["net"].startswith("KELVIN_"))
                improved.add((r["layer"], r["net"]))
        self.assertEqual(len(improved), 7)
        outer = [r for r in windows if r["layer"] == "F"]
        self.assertAlmostEqual(sum(r["before"]["outside_mm"] for r in outer), 5.889893, 6)
        self.assertAlmostEqual(sum(r["after"]["outside_mm"] for r in outer), 3.1461778, 6)
        self.assertEqual(
            {
                (r["net"], r["layer"] + ".Cu"): r["after"]["outside_mm"]
                for r in windows
                if r["after"]["outside_mm"]
            },
            {
                (r["net"], r["layer"]): r["mm"]
                for r in self.data("P2-width")["references"]["remaining_gaps"]
            },
        )
        self.assertEqual(
            self.z.read("Drawings/P2-monitors.svg"), Path(str(ART) + "-monitors.svg").read_bytes()
        )
        self.assertEqual(sum(s["traces"][1] - s["traces"][0] for s in review["changes"]), -14)

    def test_cam_parser_warnings(self):
        # Check KiCad's extra macro argument and Excellon header ordering directly in shipped CAM.
        import re
        from collections import Counter

        counts = Counter()
        for path in self.z.namelist():
            if not path.startswith("CAM/") or not path.endswith((".drl", ".gbr")):
                continue
            raw = self.z.read(path).decode("ascii")
            if path.endswith(".drl"):
                rows = raw.splitlines()
                self.assertEqual(rows[rows.index("%") + 1 : rows.index("%") + 4], ["G90", "G05", "T1"])
                self.assertEqual(rows.count("G90"), 1)
                self.assertNotIn("G91", raw)
                self.assertIn("METRIC", rows)
                features = [sum(s.startswith(prefix) for s in rows) for prefix in ("X", "G00X", "G01X")]
                self.assertEqual(features, [2, 0, 0] if path.endswith("-NPTH.drl") else [646, 4, 4])
                counts["drills"] += 1
                continue
            self.assertIn("%FSLAX46Y46*%", raw)
            self.assertIn("%MOMM*%", raw)
            counts["layers"] += 1
            definitions = re.findall(r"%ADD\d+RoundRect,([^*]+)\*%", raw)
            if definitions:
                macro = re.search(r"%AMRoundRect\*(.*?)\*%", raw, re.DOTALL).group(1)
                self.assertEqual(set(re.findall(r"\$(\d+)", macro)), set("123456789"))
                for entry in definitions:
                    args = entry.split("X")
                    self.assertEqual(len(args), 10)
                    self.assertEqual(float(args[9]), 0)
                    counts["trailing_zero"] += 1
        self.assertEqual(counts, {"drills": 2, "layers": 15, "trailing_zero": 369})

    def test_p2_dc_and_feedback(self):
        d = self.data("P2-width")
        before, after = d["resistance"]
        self.assertEqual(len(before), 11)
        self.assertEqual(sum(len(v["0.02"]) for v in after.values()), 68)
        for n, v in after.items():
            self.assertEqual(before[n]["targets"], v["targets"])
            for ref in (v["source"] + " " + v["targets"]).split():
                self.assertIn(tuple(ref.split(".")), self.nets[n])
            for grid in ("0.08", "0.02"):
                self.assertEqual(len(v[grid]), len(v["targets"].split()))
        for u, t in [("U3", "C12.1"), ("U4", "C8.1"), ("U5", "C17.1")]:
            item = d["feedback"][u]
            self.assertEqual(item["tap"], t)
            self.assertGreater(item["SW_to_FB_mm"], 0.30)
            self.assertAlmostEqual(item["eq5_pF"] * item["R_lower_ohm"], 12e6)
            self.assertLess(abs(item["fitted_pF"] / item["eq5_pF"] - 1), 0.02)
        banks = self.data("P2-startup")["banks"]
        for label, rail, nom in [("CORE", "CORE_1V1", 47), ("IO", "IO_1V8", 38.6), ("U5", "RAW_2V5", 20)]:
            self.assertAlmostEqual(
                sum(v for c, v in banks[label]["parts"].items() if (c, "1") in self.nets[rail]), nom
            )

    def test_package(self):
        d = self.data("CAM")
        self.assertEqual((d["pcb_revision"], d["net_count"], d["installed"]), ("R4.10-P2C", 435, 295))
        self.assertFalse(d["opens"] or d["shorts"] or d["copper"]["unprobed_islands"])
        self.assertEqual((d["copper"]["conductors"], d["ipc_contacts"]), (428, 2006))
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
        self.assertFalse(
            any(
                self.data("extra-drc")[key]
                for key in ("violations", "unconnected_items", "schematic_parity")
            )
        )
        self.assertEqual(self.z.read("README.md"), Path("docs/manufacturing/a3-reset-p2.md").read_bytes())
        self.assertEqual(len([p for p in self.z.namelist() if p.endswith(".pdf")]), 1)
        sheets = [p for p in self.z.namelist() if p.endswith(".kicad_sch")]
        self.assertEqual(len(sheets), 18)
        from serve_review import ASSETS
        from serve_review import P2 as archive

        views = [
            member
            for path, (origin, member) in ASSETS.items()
            if origin == archive and path.startswith("/review/current/p2/")
        ]
        self.assertEqual(len(views), 20)
        self.assertCountEqual(views, [k for k in self.z.namelist() if k.startswith("Drawings/Layers/")])
        for name in views:
            self.assertTrue(self.z.read(name).startswith(b"\x89PNG\r\n"))
        for path in sheets:
            self.assertIn(b'(rev "R4.10-P2C")', self.z.read(path))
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
