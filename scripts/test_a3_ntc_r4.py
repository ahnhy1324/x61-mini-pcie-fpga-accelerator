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
    def test_perst_domains(self):
        with ZipFile(R4) as z:
            xml = z.read("Checks/net.xml")
            nets, parts = read_netlist(BytesIO(xml))
            dnp = dnp_refs(xml)
            proof = json.loads(z.read("Checks/R4-perst.json"))
            self.assertEqual(proof["pads_checked_per_layer"], 11)
            self.assertLess(proof["DC"]["powered_85C_uA"], 10)
            self.assertEqual(proof["new_mm"], {"PERST_N": 19.14522, "PERST_1V8_N": 13.29258})
            self.assertEqual(z.read("Drawings/R4-perst.svg"), R4.with_name(R4.stem+"-perst.svg").read_bytes())
            inspect_a3(nets, parts, dnp, aux_trim=True, aux_ramp=True)
            for key in (("U7", "5"), ("C5", "1")):
                bad = {k: set(v) for k, v in nets.items()}
                bad["SLOT_3V3"].remove(key)
                bad["IO_1V8"].add(key)
                with self.assertRaises(ValueError):
                    inspect_a3(bad, parts, dnp, aux_trim=True, aux_ramp=True)
            for ref, old in (("R5", "RC0402FR-07100KL"), ("U7", "SN74LVC1G07DCKR")):
                bad = {**parts, ref: (*parts[ref][:2], old)}
                with self.assertRaises(ValueError):
                    inspect_a3(nets, bad, dnp, aux_trim=True, aux_ramp=True)

    def test_clkreq_open_drain(self):
        from check_a3_clkreq import PART
        with ZipFile(R4) as z:
            xml = z.read("Checks/net.xml")
            nets, parts = read_netlist(BytesIO(xml))
            dnp = dnp_refs(xml)
            evidence = json.loads(z.read("Checks/R4-clkreq.json"))
            self.assertEqual(parts["Q1"], PART)
            self.assertNotIn("R3", parts)
            self.assertNotIn("Q1", dnp)
            self.assertEqual(nets["/CLKREQ_N"], {("J1", "7"), ("Q1", "3")})
            self.assertEqual(evidence["CST3_matching_Cu_Mask_Paste_Stencil"], 3)
            self.assertEqual(evidence["common_bom_cpl_unchanged"], 290)
            self.assertFalse(evidence["hardware_measured"])
            for name, pin in (("GND", "2"), ("SLOT_3V3", "1"), ("/CLKREQ_N", "3")):
                altered = dict(nets)
                altered[name] = nets[name] - {("Q1", pin)}
                with self.assertRaises(ValueError):
                    inspect_a3(altered, parts, dnp, aux_trim=True, aux_ramp=True)

    def test_u1_and_review_paths(self):
        with ZipFile(R4) as z:
            data = json.loads(z.read("Checks/R4-U1.json"))
            nets, parts = read_netlist(BytesIO(z.read("Checks/net.xml")))
            self.assertEqual(
                (data["part"], data["ball_count"], data["open_land_count"]), (parts["U1"][0], 381, 222)
            )
            self.assertEqual(len(data["review"]["kelvin_links"]), 7)
            self.assertTrue(data["review"]["usb_data_minus_vbus_separate"])
            self.assertEqual(set(data["review"]["DNP"]), {"R1", "R2", "C166"})
            self.assertEqual(
                {k: len(v["fpga_balls"]) for k, v in data["rails"].items()},
                {
                    "GND": 87,
                    "CORE_1V1": 20,
                    "AUX_2V5": 4,
                    "IO_1V8": 18,
                    "RX_1V1": 1,
                    "TX_1V1": 2,
                    "SERDES_1V1": 2,
                    "SERDES_2V5": 2,
                },
            )
            self.assertEqual(
                {r["ball"] for r in data["balls"] if r["category"] == "reserved"}, {"W10", "W11"}
            )
            for row in data["balls"]:
                if row["net"]:
                    self.assertIn(("U1", row["ball"]), nets[row["net"]])
            self.assertTrue(all(v["matched"] == 381 for v in data["CAM"].values()))

    def test_four_part_bench(self):
        with ZipFile(R4) as z:
            d = json.loads(z.read("Checks/R4-four.json"))
            parts = list(csv.DictReader(StringIO(z.read("Rework/R4-four.csv").decode())))
            bom = {r["Reference"]:r["MPN"] for r in csv.DictReader(StringIO(z.read("Assembly/RAMP-BOM.csv").decode("utf-8-sig")))}
            self.assertEqual(z.read("Rework/R4-four.svg"), R4.with_name(R4.stem+"-four.svg").read_bytes())
        self.assertEqual({r["Ref"] for r in parts}, {"C24", "C144", "C147", "C173"})
        self.assertEqual(len(parts), 4)
        for r in parts:
            self.assertEqual(r["Remove"], bom[r["Ref"]])
            self.assertNotEqual(r["Fit"], r["Remove"])
        self.assertEqual(d["pads"]["C147"]["nearest_mask"], "C166")
        self.assertNotIn("C166", bom)
        self.assertEqual(len(d["cad"]["matching_CAM"]), 17)
        self.assertEqual((d["cad"]["positions"], d["cad"]["nets"]), (294,434))
        self.assertEqual(d["pdn"]["cases"], 5760)
        self.assertLess(d["pdn"]["C24"]["screen_uF"], 3)
        self.assertGreater(d["pdn"]["results"]["3"]["AUX_2V5"]["high_margin_mV"], 2.8)
        self.assertLess(d["timing"]["early_stress_guard_ms"]["750"], 0)
        self.assertGreater(d["timing"]["early_stress_guard_ms"]["820"], .075)
        for key in ("four", "four_late"):
            r = d["timing"]["cases"][key]["rows"][-1]
            self.assertLess(r["finish_ms"], 100)
            self.assertLess(r["read40_ns"], 0)
        c = d["current"]["cases"]
        self.assertLess(c["low"]["upper_mA"], 497)
        self.assertGreater(c["low"]["coarse_mA"], 500)
        self.assertGreater(c["B1.12"]["upper_mA"], 500)
        self.assertGreater(c["X61_three"]["U46_mA"], 530)
        keep = d["current"]["C24_15uF"]
        self.assertAlmostEqual(keep["6.8"]["top"]["U46_mA"], 501.5745, places=3)
        self.assertLess(keep["10"]["B1.12"]["upper_mA"], 500)
        self.assertGreater(keep["8.2"]["B1.12"]["upper_mA"], 500)
        self.assertLess(keep["8.2"]["low"]["upper_mA"], 500)

    def test_paired_trial(self):
        from check_a3_ntc_r4_events import FIELDS

        with ZipFile(R4) as z:
            data = json.loads(z.read("Checks/R4-timing-trial.json"))
            parts = list(csv.DictReader(StringIO(z.read("Rework/C144-C173-trial.csv").decode())))
            self.assertEqual(z.read("Checks/R4-events.csv").decode().strip(), ",".join(FIELDS))
            self.assertEqual(
                z.read("Checks/check_a3_ntc_r4_events.py"),
                Path("scripts/check_a3_ntc_r4_events.py").read_bytes(),
            )
            self.assertEqual(
                z.read("Rework/C144-C173-location.svg"),
                R4.with_name("A3-NTC-RAMP-R4-timing.svg").read_bytes(),
            )
            bom = {
                r["Reference"]: r["MPN"]
                for r in csv.DictReader(StringIO(z.read("Assembly/RAMP-BOM.csv").decode("utf-8-sig")))
            }
        self.assertEqual([r["Ref"] for r in parts], ["C144", "C173"])
        self.assertEqual([r["Fit"] for r in parts], ["GRM1555C1H101FA01D", "GRM1555C1H822GE01D"])
        for r in parts:
            self.assertEqual(bom[r["Ref"]], r["Remove"])
            self.assertGreater(data["pads"][r["Ref"]]["gap_mm"], 0.59)
        self.assertEqual(len(data["cad"]["matching_CAM"]), 17)
        clock = data["timing"]["clock"]
        self.assertAlmostEqual(clock["minimum_MHz"], 63.239, places=3)
        self.assertLess(clock["zero_trace_max_40_MHz"], clock["minimum_MHz"])
        timing = data["timing"]["rows"]
        self.assertAlmostEqual(timing[-1]["trial_ms"], 100.5627, places=4)
        self.assertTrue(all(x["margin_ms"] < 0 or x["setup_ns"]["40"] < 0 for x in timing))
        cases = data["phases"]["cases"]
        for k, row in cases["B1.12"]["meshes"].items():
            self.assertGreater(row["U46"]["total_mA"], 500)
            self.assertAlmostEqual(row["U46"]["JP1_at_500mA_V"], 3.325, places=3)
            self.assertLess(cases["low"]["meshes"][k]["U46"]["total_mA"], 495)
            self.assertLess(cases["X61_stress"]["meshes"][k]["U46"]["release_mV"], 0)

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
        self.assertEqual(art["reflowed_signal_flashes_C1_C4"], 8)
        self.assertEqual(len(vias), 188)
        for target in ("F.Cu R25.2", "B.Cu U6.2 / F.Cu R171.2", "B.Cu R23.1", "B.Cu U22.7"):
            self.assertIn(target, [r["SMT lands"] for r in vias])
        self.assertIn("F.Cu R113.2", [r["SMT lands"] for r in vias])
        self.assertIn("B.Cu C44.2", [r["SMT lands"] for r in vias])
        for layer in ("Cu", "Mask", "Paste"):
            self.assertEqual(art[f"U1_F_{layer}_matched_centers_areas"], 381)
            self.assertEqual(art[f"U46_F_{layer}_centers_sizes"], 10)
            self.assertEqual(art[f"U47_B_{layer}_centers_sizes"], 6)
        self.assertEqual(art["U47_B_Stencil_centers_sizes"], 6)
        self.assertGreaterEqual(data["R4"]["In2_path_um"], 260)
        for n in data["order"]:
            for key in ("release_mV", "slow_detect_mV"):
                self.assertGreater(data["R4"]["rails"][n][key], data["R3"]["rails"][n][key])
        grid = data["R4"]["stress_10mV_half_R"]
        self.assertEqual(sum(r["cases"] for r in grid.values()), 960)
        self.assertLess(grid["3"]["min_room_mV"], 0)
        self.assertGreater(grid["4"]["min_room_mV"], 2.7)
        self.assertGreater(parts["C23_sensitivity_uF"], parts["C23_screen_min_uF"])

    def test_shared_io1_barrel_and_stencil(self):
        with ZipFile(R4) as z:
            d = json.loads(z.read("Checks/R4-io1.json"))
            holes = {
                (float(r["CAD x mm"]), float(r["CAD y mm"])): r
                for r in csv.DictReader(StringIO(z.read("Checks/RAMP-vias.csv").decode()))
            }
            self.assertEqual(
                z.read("Drawings/R4-io1.svg"), R4.with_name("A3-NTC-RAMP-R4-io1.svg").read_bytes()
            )
        self.assertEqual(d["branch_mm"], [8.429188, 0])
        self.assertEqual((d["via_layers"], d["nominal_bore_mm"], d["via_copper_mm"]), (8, 0.15, 0.39))
        self.assertEqual(d["shared_via_xy_mm"], [111.6, 111.55])
        self.assertEqual(len(d["lands"]), 14)
        for pos, name, gap in [
            ((111.6, 111.55), "/configuration/SPI_IO1", 0.25449),
            ((112.5, 112.45), "SPI_IO2", 0.244),
        ]:
            hole = holes[pos]
            self.assertEqual((hole["net"], hole["Type VII"]), (name, "True"))
            self.assertGreaterEqual(float(hole["gap + 32um"]), gap)
            self.assertAlmostEqual(float(hole["ring + 32um"]) - 0.020, 0.084)
        for ref, side in (("R171.2", "F"), ("U6.2", "B")):
            pad = d["lands"][ref]
            self.assertEqual(pad["side"], side)
            self.assertGreaterEqual(pad["nominal_hole_edge_to_pad_edge_mm"], 0.075)
        for pad in d["lands"].values():
            for opening in ("Mask", "Paste", "Stencil"):
                self.assertEqual(pad[opening + "_mm2"], pad["Cu_mm2"])
        self.assertGreaterEqual(d["R4.10_mm"]["F IO_1V8 / HOST_RX_N"], 0.2775)
        self.assertGreaterEqual(d["R4.10_mm"]["F SPI_IO1 / SPI_IO2"], 0.1949)

    def test_configuration_cam_and_read_timing(self):
        with ZipFile(R4) as z:
            data = json.loads(z.read("Checks/R4-spi.json"))
            self.assertEqual(
                z.read("Drawings/R4-spi.svg"), R4.with_name("A3-NTC-RAMP-R4-spi.svg").read_bytes()
            )
            lands = json.loads(z.read("Checks/R4-lands.json"))
            for side in ["top", "bottom"]:
                self.assertEqual(
                    z.read(f"Drawings/spi-{side}.png"),
                    R4.with_name(f"A3-NTC-RAMP-R4-spi-{side}.png").read_bytes(),
                )
        self.assertEqual(lands["changed_CPL_positions"], ["C172", "C174", "C32", "Q1", "R120", "R171", "R22", "R23", "R25", "R26", "R4", "R5", "U47"])
        self.assertEqual(lands["PTH_changes"], data["holes"])
        self.assertEqual(data["In2_USB_MAIN_3V3_um"], [298, 298])
        a, b = data["R4.2"], data["R4.10"]
        self.assertEqual((b["vias"], b["segments"]), (14, 76))
        cs = b["nets"]["SPI_CS_N"]
        self.assertEqual(cs["count"], 3)
        self.assertLess(cs["mm"], 13.1)
        pull, flash = (cs["pads"][ref] for ref in ("R23.2", "U6.1"))
        self.assertEqual((pull[0], flash[0]), ("B", "B"))
        self.assertLess(sum((x - y) ** 2 for x, y in zip(pull[1:], flash[1:], strict=True)), 1.65**2)
        self.assertAlmostEqual(data["CS_pad_distance_mm"], 1.628, places=3)
        for layer in ("Cu", "Mask", "Paste"):
            for pin, gap in (("1", 0.781), ("2", 0.980664)):
                self.assertAlmostEqual(data["IO1_to_R23_mm"][f"B.{layer}_R23.{pin}"], gap)
        self.assertLess(b["mm"], 0.4 * a["mm"])
        for n, row in b["nets"].items():
            if "CLK" in n:
                self.assertEqual(row, a["nets"][n])
            else:
                self.assertLess(row["mm"], a["nets"][n]["mm"])
        budget = data["budget"]
        for r in budget["rows"]:
            self.assertAlmostEqual(r["read40_ns"], 400 / (r["MHz"] * 1.2) - 11 - budget["board_ns"])
            self.assertAlmostEqual(r["payload_ms"], 5696.656 / (r["MHz"] * 0.8 * 4))
            self.assertLess(r["max_Mbit_100"], 5.42)
            self.assertGreater(r["finish_ms"]["delay_x2"], 100)
        self.assertGreater(budget["rows"][0]["read40_ns"], 0)
        self.assertLess(budget["rows"][-1]["read40_ns"], 0)

    def test_u2_same_lands(self):
        from check_a3_ntc_r4_capture import MIN_PRECHARGE_US

        with ZipFile(R4) as z:
            p = json.loads(z.read("Checks/R4-C167.json"))
            self.assertEqual(
                z.read("Rework/C167-location.svg"), R4.with_name("A3-NTC-RAMP-R4-C167.svg").read_bytes()
            )
            self.assertEqual(p["physical"]["underside_gap"]["R136"]["mask_mm"], 0.33)
            self.assertEqual(p["physical"]["underside_gap"]["R119"]["body_mm"], 0.55)
            bom = {
                r["Reference"]: r for r in csv.DictReader(StringIO(z.read("Assembly/RAMP-BOM.csv").decode()))
            }
        old, base, trial = p["trials"]
        self.assertEqual((old["pF"], base["pF"], trial["pF"]), (680, 820, 1000))
        self.assertEqual(bom["C167"]["MPN"], base["MPN"])
        self.assertEqual(bom["C147"]["MPN"], trial["MPN"])
        self.assertEqual(
            (p["matching_nets"], p["matching_positions"], len(p["matching_CAM"])), (434, 294, 17)
        )
        self.assertAlmostEqual(sum(p["caps_uF"].values()), 76.72)
        self.assertEqual(p["min_TP7_10_90_us"], MIN_PRECHARGE_US)
        self.assertGreater(old["fast_sensitivity_mA"], 500)
        self.assertTrue(base["selected"])
        self.assertEqual(p["checked_substitutions"], [old["MPN"], trial["MPN"]])
        self.assertEqual(p["bench_local_mA"], 6)
        self.assertAlmostEqual(p["reserve_mA"], 58.787)
        self.assertAlmostEqual(p["inputs"]["direct_plus20_uF"], 4.44)
        self.assertAlmostEqual(p["inputs"]["selected_plus20_uF"], 2.784)
        self.assertAlmostEqual(base["stacked_mA"], 491.257, places=3)
        self.assertAlmostEqual(base["slow_finish_ms"], 105.899, places=3)
        self.assertGreater(base["overlap_full_ms"], 100)
        self.assertGreater(base["overlap_2V20_ms"], 100)
        self.assertAlmostEqual(base["serial_no_ebr_ms"], 100.665, places=3)
        self.assertAlmostEqual(base["slow_finish_ms"] - base["overlap_full_ms"], p["post_rail_ms"])
        self.assertLess(trial["fast_sensitivity_mA"], 400)
        self.assertLess(base["slow_finish_ms"], trial["slow_finish_ms"])
        self.assertGreater(trial["aligned_rig_room_ms"], 0)

    def test_divider_cam(self):
        with ZipFile(R4) as z:
            result = json.loads(z.read("Checks/R4-sense.json"))
            report = json.loads(z.read("Checks/RAMP-checks.json"))
            self.assertEqual(
                z.read("Drawings/R4-sense.svg"), R4.with_name("A3-NTC-RAMP-R4-sense.svg").read_bytes()
            )
            self.assertEqual(json.loads(z.read("Checks/power-check.json"))["revision"], "NTC-RAMP-R4.10")
            for row in csv.DictReader(StringIO(z.read("Assembly/RAMP-CPL.csv").decode())):
                if row["Ref"] in {"R112", "R113", "R182"}:
                    self.assertEqual(row["Side"], "top")
        self.assertEqual(report["pcb_revision"], "R4.10")
        self.assertEqual(report["drills"]["count"], 654)
        self.assertEqual(report["planes"]["windows"], 61)
        self.assertEqual(report["planes"]["pcie_refclk"], 18)
        trace = report["planes"]["timer_projection"]
        self.assertEqual((trace["net"], trace["reference_layer"]), ("CT_AUX_PG", "In6.Cu"))
        self.assertEqual(trace["raw_centerline_without_plane_mm"], 0)
        self.assertLess(trace["trace_length_mm"], 1.0)
        self.assertTrue(all(r["net"].startswith("KELVIN_") for r in report["planes"]["remaining_gaps"]))
        new = result["R4.10"]
        self.assertLess(new["routes"]["SENSE"]["X2_mm"], 4)
        self.assertEqual(new["routes"]["SENSE"]["vias"], 1)
        self.assertLess(new["kelvin_mV"], 0.06)
        self.assertGreater(new["release_mV"], result["R4"]["release_mV"])
        self.assertEqual(result["X2_pads"]["U20.8"][:2], ["B", "SENSE_SERDES_2V5"])
        self.assertEqual(result["X2_pads"]["NT7.2"][:2], ["F", "KELVIN_SERDES_2V5"])

    def test_rt_reversion_does_not_replace_bom(self):
        from check_a3_ntc_rt import ALT, BASE, scenarios

        with ZipFile(R4) as z:
            results = json.loads(z.read("Checks/R4-C144.json"))
            rows = scenarios(json.loads(z.read("Checks/power-check.json")))
            bom = z.read("Assembly/RAMP-BOM.csv")
        self.assertEqual(rows, results["scenarios"])
        self.assertEqual(
            (results["matching_nets"], results["matching_positions"], len(results["matching_CAM"])),
            (434, 294, 17),
        )
        self.assertIn(BASE.encode(), bom)
        self.assertNotIn(ALT.encode(), bom)
        self.assertFalse(any(r["margin_100_ms"] >= 0 and r["fast_310_mA"] < 500 for r in rows))
        default, slower = sorted([r for r in rows if r["C173_nF"] == 10], key=lambda r: r["C144_pF"])
        self.assertAlmostEqual(default["margin_100_ms"] - slower["margin_100_ms"], 4.04)
        self.assertLess(default["margin_100_ms"], 0)
        self.assertLess(default["completion_ms"]["very_slow"], 100)
        self.assertLess(default["fast_310_mA"], 500)
        self.assertLess(default["rt_low_ms"], 1.75)

    def test_assembly_lands_and_rail_limits(self):
        from check_a3_ntc_r4_capture import MIN_RISE_US

        with ZipFile(R4) as z:
            lands = json.loads(z.read("Checks/R4-lands.json"))
            phases = json.loads(z.read("Checks/R4-phases.json"))
            self.assertEqual(
                z.read("Drawings/R4-lands.svg"), R4.with_name("A3-NTC-RAMP-R4-lands.svg").read_bytes()
            )
            rows = list(csv.DictReader(StringIO(z.read("Checks/R4-lands.csv").decode())))
        self.assertEqual(
            (len(rows), lands["changed"], lands["Cu"], lands["Mask"], lands["Paste"]),
            (113, 106, 226, 226, 224),
        )
        self.assertEqual([r["ref"] for r in rows if r["stencil_count"] == "0"], ["C166"])
        self.assertGreater(lands["min_area_ratio_80um"], 0.66)
        self.assertEqual(phases["minimum_us"], MIN_RISE_US)
        for mesh in phases["cases"]["B1.12"]["meshes"].values():
            self.assertLess(max(p["total_mA"] for p in mesh.values()), 500)
        weak = phases["cases"]["X61_stress"]["meshes"]["0.02"]["U46"]
        self.assertLess(weak["release_mV"], 0)
        self.assertGreater(weak["hold_mV"], 0)

    def test_thermal_package_is_board_specific(self):
        from check_a3_thermal_captures import (
            NTC_COLUMNS,
            NTC_PROFILES,
            NTC_WAVEFORM_COLUMNS,
            assess_row,
        )

        with ZipFile(R4) as z:
            for name, fields in [("temperatures", NTC_COLUMNS), ("inhibit", NTC_WAVEFORM_COLUMNS)]:
                self.assertEqual(z.read(f"Checks/R4-{name}.csv").decode().strip(), ",".join(fields))
            self.assertEqual(
                z.read("Rework/R173-location.svg"), R4.with_name("A3-NTC-RAMP-R4-R173.svg").read_bytes()
            )
            self.assertEqual(
                z.read("Checks/check_a3_thermal_captures.py"),
                Path("scripts/check_a3_thermal_captures.py").read_bytes(),
            )
            report = json.loads(z.read("Checks/RAMP-R173.json"))
            self.assertEqual(
                (len(report["matching_CAM"]), report["matching_nets"], report["matching_positions"]),
                (17, 434, 294),
            )
        for name, expected in [("ntc_57k6", False), ("ntc_71k5", True)]:
            row = dict(
                zip(
                    NTC_COLUMNS,
                    ["synthetic", "example", "simulation", name, "58", "4", "1", "2.7", "70"],
                    strict=True,
                )
            )
            self.assertEqual(assess_row(row, NTC_COLUMNS, NTC_PROFILES)["passed"], expected)
            row["dynamic_error_c"] = "2.71"
            self.assertFalse(assess_row(row, NTC_COLUMNS, NTC_PROFILES)["passed"])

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
        self.assertEqual(bom["C144"], "GRM1555C1H221FA01D")
        self.assertEqual(bom["C173"], "GRM1555C1H103JE01D")
        self.assertEqual(bom["U11"], "FT232HQ-REEL")
        for ref, code in bom.items():
            self.assertTrue(code and code == parts[ref][2], ref)
        self.assertEqual((len(nets), len(cpl)), (434, 294))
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
            model = inspect_a3(n, p, d, aux_trim=True, aux_ramp=True)
            self.assertAlmostEqual(model["timer_model_ms"]["u43_nominal_estimate_ms"], 220 / 83)

        audit()
        self.assertFalse({"R183", "R184"} & set(parts))
        self.assertEqual(nets["/filters/AUX_GATE"], {("U47", "4"), ("U46", "10")})
        tm = power["timing"]
        self.assertAlmostEqual(tm["gate"]["early_ms"], 0.285485, places=6)
        self.assertAlmostEqual(tm["modeled_guard_ms"], 0.146928, places=6)
        self.assertLess(tm["gate"]["max_off_V"], 0.35)
        self.assertGreater(tm["gate"]["min_on_V"], 0.8)
        for pin, net in enumerate(
            ["SELECTED_3V3", "GND", "PG_AUX", "/filters/AUX_GATE", "/filters/CT_AUX_PG", "SELECTED_3V3"], 1
        ):
            node = ("U47", str(pin))
            self.assertIn(node, nets[net])
            with self.assertRaises(ValueError):
                audit(n={**nets, net: nets[net] - {node}})
        with self.assertRaises(ValueError):
            audit(p={**parts, "U47": (*parts["U47"][:2], "TPS3897ADRYR")})
        self.assertAlmostEqual(AUX, power["limits"]["U5"]["nominal"], places=6)
        self.assertEqual(bom["R180"], "RC0201FR-07348KL")
        with self.assertRaises(ValueError):
            audit(p={**parts, "R180": ("316k 1%", parts["R180"][1], "RC0201FR-07316KL")})
        with self.assertRaises(ValueError):
            audit(p={**parts, "C167": ("680p 50V C0G 5%", *parts["C167"][1:])})
        for ref in ("U46", "R14", "R180", "C23", "U47", "C174", "C167", "C172", "C173"):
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
    def capture(
        self,
        peak=4.5,
        width=2000,
        pg=9580,
        on=10065,
        ct_bias=0,
        c18=8740,
        core=750,
        vin=700,
        jp=650,
        mux=850,
        supply=3.35,
        trial=False,
        error=None,
        raw=False,
        droop=0,
        end=13900,
        late_peak=None,
    ):
        stream = StringIO()
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for t in range(-150, end):

            def ramp(start, dt, v, t=t):
                return min(1, max(0, (t - start) / dt)) * v

            out = ramp(10200, width, 2.56)
            writer.writerow(
                [
                    t,
                    ramp(0, jp, supply) - (droop if t == 11010 else 0),
                    late_peak if late_peak is not None and t == 158000 else peak if t >= 0 else 0,
                    ramp(1600, vin, 3.18),
                    ramp(5500, 550, 1.854),
                    ramp(6230, core, 1.123),
                    out,
                    ramp(12600, 25, 1.854),
                    ramp(c18, 1050, 2.56),
                    ramp(on, 3, 3.30),
                    ramp(6300, 750, 1.123),
                    out,
                    ramp(pg, 130, 1.55),
                    ramp(670, mux, 3.30),
                    ramp(pg + 42, 400, 1.24) + (ct_bias if t > 8000 else 0),
                ]
            )
        stream.seek(0)
        if raw:
            return stream
        return inspect(stream, 10, 0.1, 0.05, trial=trial, jp1_error_mv=error)

    def test_four_capture(self):
        def read(dr=.05, dv=.02, **args):
            raw = self.capture(**({"raw":True, "supply":3.37, "width":1400, "c18":8000} | args))
            return inspect(raw, 10, dr, dv, four=True, jp1_error_mv=2)
        with self.assertRaises(ValueError):
            inspect(None, 10, .05, .02, four=True, trial=True, jp1_error_mv=2)
        with self.assertRaises(ValueError):
            inspect(None, 10, .05, .02, four=True)
        r = read()
        self.assertEqual(r["verdict"], "REVIEW")
        self.assertEqual(len(r["issues"]), 1, r["issues"])
        self.assertIn("TP35", r["issues"][0])
        self.assertEqual(r["ramp"]["input_proxy_min_us"], 2593)
        self.assertEqual(r["ramp"]["minimum_us"]["U46"], 1093)
        for kwargs in ({"width":1300}, {"supply":3.355}, {"dr":.1, "dv":.05}):
            self.assertGreater(len(read(**kwargs)["issues"]), 1)
        self.assertEqual(read(peak=5.1)["verdict"], "HOLD")

    def test_timing_trial(self):
        with self.assertRaises(ValueError):
            self.capture(trial=True)
        args = {"supply": 3.37, "trial": True, "error": 2.0, "width": 1700, "c18": 8000}
        result = self.capture(**args)
        self.assertEqual(result["verdict"], "WITHIN_SAMPLED_BUDGET", result["issues"])
        self.assertEqual(result["ramp"]["RT_proxy_min_us"], 790)
        self.assertEqual(result["ramp"]["minimum_us"]["U46"], 1260)
        self.assertEqual(self.capture(**args, droop=0.007)["verdict"], "REVIEW")
        for bad in [{"supply": 3.35}, {"supply": 3.377}, {"width": 1500}, {"c18": 7700}]:
            self.assertEqual(self.capture(**(args | bad))["verdict"], "REVIEW")
        self.assertEqual(self.capture(**args, peak=5.1)["verdict"], "HOLD")
        self.assertEqual(self.capture(width=1700, c18=8000)["verdict"], "REVIEW")

    def test_r4_events(self):
        from check_a3_ntc_r4_events import FIELDS, assess

        fields = "raw.csv,10,0.1,0.05,default,,0.6,18,126,0,0,1,126.01,18,95,126.0101,130,159,0.620,0.440,1,fixture"
        row = dict(zip(FIELDS, fields.split(","), strict=True))

        def check(**mods):
            return assess(row | mods, self.capture(raw=True))

        self.assertIn("R7 waveform ends before LinkUp with uncertainty", check()["issues"])
        self.assertEqual(check(fit="four", jp1_error_mv="2")["waveform"]["ramp"]["fit"], "four")
        full = self.capture(raw=True, end=159100)
        nominal = assess(row, full)
        self.assertEqual(nominal["status"], "WITHIN_EVENT_SCREEN")
        self.assertEqual(nominal["last_gate_candidates"], ["R72_1"])
        self.assertAlmostEqual(nominal["CLKREQ_delay_upper_us"], -178.0)
        self.assertAlmostEqual(nominal["slot_to_PERST_lower_ms"], 125.388)
        self.assertIn("A3_J1_7_LOW_ms", check(A3_J1_7_LOW_ms="")["missing"])
        self.assertFalse(any(x.startswith("CLKREQ") for x in check(A3_J1_7_LOW_ms="0.718")["issues"]))
        for bad in ("0.719", "-0.01"):
            self.assertTrue(any(x.startswith("CLKREQ") for x in check(A3_J1_7_LOW_ms=bad)["issues"]))
        self.assertTrue(any("1 ms after slot" in x for x in check(B1_TP2_PERST_ms="1.621")["issues"]))
        self.assertTrue(nominal["target_100ms_met"])
        self.assertFalse(nominal["delayed_bench_only"])
        slow = assess(row | {"A3_TP3_DONE_ms": "110"}, self.capture(raw=True, end=159100))
        self.assertTrue(slow["delayed_bench_only"])
        self.assertEqual(slow["status"], "REVIEW")
        self.assertFalse(slow["target_100ms_met"])
        pulse = self.capture(raw=True, end=159100, late_peak=5.1)
        self.assertEqual(assess(row, pulse)["status"], "HOLD")
        self.assertEqual(check(A3_TP2_INIT_ms="")["status"], "REVIEW")
        self.assertIn(
            "Check A3 PROGRAM, INIT and DONE sequence on the scope", check(A3_TP2_INIT_ms="9")["issues"]
        )
        self.assertTrue(
            any(issue.startswith("100 ms") for issue in check(A3_TP3_DONE_ms="100.599")["issues"])
        )
        self.assertEqual(check(B1_TP2_PERST_ms="16")["status"], "HOLD")
        self.assertTrue(
            any(issue.startswith("REFCLK") for issue in check(REFCLK_valid_ms="125.91")["issues"])
        )
        self.assertEqual(check(mv_error="0.46", A3_TP3_DONE_ms="")["status"], "HOLD")
        self.assertTrue(
            any("trial floor" in issue for issue in check(fit="100p_8n2", jp1_error_mv="2")["issues"])
        )
        with self.assertRaises(ValueError):
            check(edge_error_us="nan")

    def test_r4(self):
        sample = self.capture()
        self.assertEqual(sample["verdict"], "WITHIN_SAMPLED_BUDGET")
        for edge in ("10", "90"):
            self.assertEqual(
                sample[f"crossing_{edge}_us"]["AUX"], sample["ramp"]["crossing_us"][f"TP10_{edge}"]
            )
        self.assertEqual(sample["ramp"]["precharge_us"], 560)
        self.assertEqual(sample["ramp"]["input_10_90_us"]["JP1"], 520)
        self.assertIn("JP1 faster than input overlap screen", self.capture(jp=580)["issues"])
        self.assertIn("TP33 faster than input overlap screen", self.capture(mux=700)["issues"])
        self.assertIn("Check TP33 and TP7 charging overlap", self.capture(mux=1400)["issues"])
        self.assertEqual(self.capture(vin=600)["verdict"], "REVIEW")
        self.assertIn(
            "Check TP7 slope and C167 against the precharge budget", self.capture(vin=600)["issues"]
        )
        self.assertEqual(self.capture(peak=4.96)["verdict"], "REVIEW")
        self.assertEqual(self.capture(peak=5.1)["verdict"], "HOLD")
        self.assertIn("TP10 faster than 70% efficiency screen", self.capture(width=1700)["issues"])
        self.assertIn("CORE faster than 70% efficiency screen", self.capture(core=550)["issues"])
        self.assertIn("Check early AUX enable at TP37 and all U43 inputs", self.capture(c18=6200)["issues"])
        self.assertIn("ON outside guaranteed low while PG low", self.capture(pg=10300)["issues"])
        self.assertIn("U47 delay outside CT screen", self.capture(on=9875)["issues"])
        self.assertIn("ON before C172 threshold", self.capture(on=9960)["issues"])
        self.assertIn("C172 prebias exceeds timing model", self.capture(ct_bias=0.12)["issues"])
        self.assertGreater(sample["ramp"]["C18_98_to_ON_us"], 0)
        self.assertIn("U5 and U46 charging may overlap", self.capture(c18=9700)["issues"])


if __name__ == "__main__":
    unittest.main()
