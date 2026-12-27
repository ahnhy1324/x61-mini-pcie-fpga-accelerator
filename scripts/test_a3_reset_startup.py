"""Regression tests for the P2 archive and synthetic, simultaneous B1.12 and B1.13 waveforms."""

import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build_a3_reset import ART
from check_a3_reset_ramps import GROUPS, META, MIN_US, SLOPE, header, inspect, run
from check_card_core_monitor_connectivity import read_netlist


class Startup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = ZipFile(str(ART) + ".zip")
        cls.addClassCleanup(cls.z.close)
        cls.nets, cls.parts = read_netlist(io.BytesIO(cls.z.read("Checks/net.xml")))
        cls.d = json.loads(cls.z.read("Checks/P2-startup.json"))
        cls.s = cls.d["schedule"]

    def test_coupled_startup_parts(self):
        self.assertEqual(self.d["revision"], "R4.10-P2C")
        for r in ("C7", "C11", "C16", "C24"):
            self.assertEqual(self.parts[r], self.parts["C17"])
            self.assertIn((r, "1"), self.nets["SERDES_2V5" if r == "C24" else "VIN_PROTECTED"])
        values = {"C140": "270p", "C143": "270p", "C146": "270p", "C144": "100p", "C167": "560p"}
        self.assertEqual({k: self.parts[k][0].split()[0] for k in values}, values)
        path = Path("docs/data/a3-reset-p2-input-bias.json")
        self.assertEqual(self.z.read("Checks/P2-input-bias.json"), path.read_bytes())
        sample = dict(json.loads(path.read_bytes())["samples_V_uF"][self.parts["C7"][2]])
        cap = self.d["capacitors"]
        self.assertAlmostEqual(sample[3.6] * 0.9 * 0.85 * 0.95, cap["VIN_screen_uF"])
        self.assertAlmostEqual(
            (sample[2.6] + sample[2.65]) * 0.5 * 0.9 * 0.85 * 0.95, cap["C24_sensitivity_uF"]
        )
        self.assertGreater(cap["VIN_screen_uF"] * 0.8, 3)
        self.assertGreater(cap["C24_extra_20pct_loss_uF"], 4)
        self.assertGreater(cap["C167_only_upper_mA"], 680)
        self.assertLess(self.d["power"]["cases"]["bench_max_controlled"]["R7_upper_mA"], 488)
        self.assertLess(self.s["RT"]["100"]["stress"]["clocks"]["19.4"]["example_ms"], 99.2)
        self.assertGreater(self.s["RT"]["100"]["stress"]["clocks"]["19.4"]["full_ms"], 169)
        self.assertEqual(self.z.read("Drawings/P2-filter.svg"), Path(str(ART) + "-filter.svg").read_bytes())
        delta = json.loads(self.z.read("Checks/P2-width.json"))["filter_delta"]
        self.assertEqual(len(delta["changed_parts"]), 9)
        self.assertEqual(len(delta["moved"]), 7)
        self.assertEqual(len(delta["pad_bounds_mm"]), 10)
        self.assertEqual(delta["drills_unchanged"], 652)
        self.assertEqual(list(delta["removed_added"].values()).count([0, 0]), 6)

    def test_gate_pad_and_timing(self):
        r = json.loads(self.z.read("Checks/P2-gate.json"))
        self.assertEqual(r["revision"], self.d["revision"])
        self.assertFalse(r["measured"])
        self.assertEqual(r["added"], {"F_Cu": 3, "F_Mask": 1, "F_Silkscreen": 20})
        self.assertEqual(r["site_mm"]["TP39"], [120.125, 82.5])
        self.assertEqual(self.nets["/filters/AUX_GATE"], {("U46", "10"), ("U47", "4"), ("TP39", "1")})
        self.assertGreater(r["clearance_mm"]["case"], 0.70)
        self.assertGreater(r["clearance_mm"]["opening"], 0.77)
        self.assertLess(r["reference_gap_mm"], 0.4)
        self.assertEqual(self.parts["C172"][2], "GRM0335C1H221GA01D")
        self.assertEqual(self.z.read("Drawings/P2-gate.svg"), Path(str(ART) + "-gate.svg").read_bytes())
        self.assertIn(b"TP39,TestPoint", self.z.read("Assembly/Excluded.csv"))
        for name in ("BOM", "CPL"):
            self.assertNotIn(b"TP39,", self.z.read(f"Assembly/P2-{name}.csv"))
        options = r["timing"]["options"]
        self.assertEqual(options["220"]["limit_B"], 170176)
        self.assertAlmostEqual(options["220"]["double_ramp_limit_V"], 0.77205, 5)
        for pf, row in options.items():
            self.assertAlmostEqual(row["earliest_us"], float(pf) * 0.97805 * 1.08 / 0.370)
            self.assertAlmostEqual(row["guard_us"], row["earliest_us"] - 138.5572, 3)
        self.assertGreater(options["220"]["guard_us"], options["100"]["guard_us"] + 342)
        self.assertGreater(options["220"]["example_ms"], options["100"]["example_ms"] + 0.637)
        self.assertGreater(options["220"]["full_ms"], 169.8)

    def test_trial(self):
        self.assertFalse(self.d["measured"] or self.d["release"])
        trial = self.d["trial"]
        self.assertEqual([trial[k] for k in ("erc", "drc", "parity", "unconnected")], [0] * 4)
        self.assertEqual((trial["placements"], trial["nets"]), (295, len(self.nets)))
        cam = [k for k in self.z.namelist() if k.startswith("CAM/") and k.endswith((".drl", ".gbr"))]
        self.assertEqual(len(cam), 17)
        self.assertCountEqual(cam, trial["matching_CAM"])
        (row,) = csv.DictReader(self.z.read("Rework/C144-only.csv").decode().splitlines())
        self.assertEqual(
            (row["Ref"], row["Side"], row["Restore"]), ("C144", "bottom", self.parts["C144"][2])
        )
        self.assertEqual(row["Remove"], trial["original"])
        self.assertEqual(row["Restore"], row["Remove"])
        self.assertEqual(row["Trial"], "GRM1555C1H680FA01D")
        self.assertEqual(row["Trial"], trial["option"])
        self.assertEqual(self.z.read("Rework/C144-location.svg"), Path(str(ART) + "-C144.svg").read_bytes())
        for net, ref, low, high in (
            ("CT_CORE_GROUP", "C144", 0.79, 0.91),
            ("/filters/CT_AUX_PG", "C172", 0.2, 0.24),
        ):
            self.assertIn((ref, "1"), self.nets[net])
            self.assertIn((ref, "2"), self.nets["GND"])
            fields = self.d["timing_copper"][net]
            self.assertEqual(len(fields), 5)
            self.assertTrue(all(v["net"] == net and low < v["pF"] < high for v in fields))

    def test_image_and_route_limits(self):
        spi = self.d["spi"]
        nets = spi["nets"]
        self.assertEqual((len(nets), spi["segments"], spi["vias"]), (7, 76, 14))
        self.assertAlmostEqual(spi["mm"], 60.719, 3)
        for k, v in nets.items():
            self.assertEqual(
                set(v["pads"]),
                {f"{ref}.{pad}" for ref, pad in self.nets[k if k in self.nets else "/configuration/" + k]},
            )

        def span(k):
            return nets[k]["mm"] + 0.95 * nets[k]["count"]

        delay = 0.007 * (span("SPI_CLK_SRC") + span("SPI_CLK") + max(span(f"SPI_IO{i}") for i in range(4)))
        self.assertAlmostEqual(delay, self.s["read_path_ns"])
        self.assertEqual(self.s["full_B"], 712082)
        for pf in ("220", "100", "68"):
            rt = self.s["RT"][pf]
            self.assertTrue(all(v > 0 for v in rt["guard_us"].values()))
            self.assertAlmostEqual(rt["RT_min_ms"], 12 * int(pf) * 0.98805 / 1500)
            for mode in ("slow", "stress"):
                entry = rt[mode]
                self.assertAlmostEqual(sum(entry["parts_ms"].values()), entry["TP1_ms"])
                fixed = entry["TP1_ms"] + 34.105
                for nominal, row in entry["clocks"].items():
                    rate = float(nominal)
                    throughput = 400 * rate
                    self.assertAlmostEqual(fixed + 712082 / throughput, row["full_ms"])
                    self.assertAlmostEqual(fixed + 163840 / throughput, row["example_ms"])
                    self.assertLess(fixed + row["limit_B"] / throughput, 100)
                    self.assertGreaterEqual(fixed + (row["limit_B"] + 1) / throughput, 100)
                    self.assertAlmostEqual(row["read40_ns"], 400 / (1.2 * rate) - 11 - delay)
                    self.assertEqual(row["read40_ns"] > 0, rate <= 19.4)
        t = self.s["RT"]["68"]
        self.assertAlmostEqual(t["guard_us"]["last_bead_to_U5"], 390.33, 2)
        self.assertAlmostEqual(t["guard_us"]["U5_to_U46"], 489.51, 2)
        self.assertAlmostEqual(t["stress"]["clocks"]["19.4"]["example_ms"], 98.673496, 3)
        self.assertGreater(t["stress"]["clocks"]["62"]["full_ms"], 105)

    def test_current(self):
        cases = self.d["power"]["cases"]
        pre = self.s["precharge"]
        for k, expect in zip(
            ("rig", "slot", "mux", "VIN", "IO", "CORE", "U5", "U46"),
            (1.4, 2.2, 2.32, 40.72, 38.6, 182.4, 20, 20.6),
            strict=True,
        ):
            self.assertAlmostEqual(sum(self.d["banks"][k]["parts"].values()), expect)
        self.assertIn("C5", self.d["banks"]["IO"]["parts"])
        self.assertAlmostEqual(
            sum(pre[k + "_mA"] for k in ("JP1", "TP33", "VIN", "other")), pre["combined_mA"]
        )
        self.assertAlmostEqual(pre["TP7_max_slope_V_ms"], SLOPE["TP7"], 6)
        self.assertEqual(pre["TP7_min_us"], 310)
        for k in ("bench_dc", "bench_max_low", "bench_max_controlled"):
            case = cases[k]
            peak = max(
                pre["combined_mA"],
                *(
                    m[n]["mA"]
                    for m in case["meshes"].values()
                    for n in ("IO", "CORE", "U5", "U46", "steady")
                ),
            )
            upper = 1000 * (peak * 0.01 + 0.020) / 9.95
            self.assertAlmostEqual(upper, case["R7_upper_mA"])
            self.assertLess(upper, 500)
            for mesh in case["meshes"].values():
                self.assertTrue(all(v > 500 for v in mesh["overlaps_mA"].values()))
        for k, v in zip(("IO", "CORE", "U5", "U46"), ("TP9", "TP8", "C18", "TP10"), strict=True):
            self.assertEqual(cases["bench_max_controlled"]["min_rise_us"][k], MIN_US[v])
        for mesh in cases["X61_3pin_loss"]["meshes"].values():
            self.assertLess(mesh["U46"]["recover_mV"], 0)
            self.assertGreater(mesh["U46"]["hold_mV"], 0)

    def test_uvlo_sequence(self):
        uv = self.d["monitor_V"]["VIN_PROTECTED"]
        cases = self.d["power"]["cases"]
        for name in ("X61_3pin_dc", "X61_3pin_loss", "X61_3pin_max_loss"):
            for mesh in cases[name]["meshes"].values():
                steps = mesh["sequence"]
                self.assertEqual(len(steps), 6)
                for stage, row in steps.items():
                    off = stage == "TP35_low"
                    self.assertEqual(row["comparison"], "release" if off else "hold")
                    trip = uv["maximum_release" if off else "maximum_fall"] + 1e-5
                    self.assertAlmostEqual(row["required_NT8_V"], trip)
                    self.assertAlmostEqual(row["margin_mV"], 1e3 * (row["NT8_V"] - trip))
                    self.assertGreater(row["slot_priority_margin_mV"], 0)
                    self.assertGreater(row["U2_in_V"], 2.7)
                    self.assertLess(row["source_for_NT8_V"], 3.003)
                self.assertGreater(steps["TP35_low"]["margin_mV"], 108)
                self.assertLess(steps["TP35_low"]["input_mA"], 54)
                self.assertGreater(steps["U46"]["margin_mV"], 34)
                if name == "X61_3pin_max_loss":
                    self.assertLess(mesh["stress_overlap"]["U5+U46"], 1.2)
                    self.assertGreater(mesh["overlaps_mA"]["U5+U46"], 650)

    def test_u4_filter(self):
        data = self.d["io_filter"]
        comp = data["comparison"]
        bank = self.d["banks"]["IO"]
        self.assertEqual(len(bank["parts"]), 35)
        self.assertEqual(sum(v == 0.1 for v in bank["parts"].values()), 26)
        for k in ("C8", "C9", "C34"):
            self.assertEqual(bank["parts"][k], 10)
            self.assertEqual(
                self.parts[k], ("10u 10V X7R", "x61:C_Murata_0603_0p80x0p95", "GRM188Z71A106KA73D")
            )
            self.assertIn((k, "1"), self.nets["IO_1V8"])
            self.assertIn((k, "2"), self.nets["GND"])
        row = comp["fitted"]
        self.assertEqual(row["rail_uF"], bank["uF"])
        self.assertAlmostEqual(row["screen_uF"], row["dc_uF"] * 0.90 * 0.85 * 0.95)
        self.assertAlmostEqual(data["minimum_retained_fraction"] * row["screen_uF"], 10)
        self.assertAlmostEqual(data["new_extra_20pct_loss_uF"], 0.8 * row["screen_uF"])
        self.assertLess(data["new_extra_20pct_loss_uF"], 10)
        self.assertLess(comp["omit_C9"]["screen_uF"], 10)
        self.assertGreater(row["screen_uF"], 10)
        self.assertEqual(row["minimum_us"], MIN_US["TP9"])
        self.assertLess(row["io_mA"], comp["omit_C9"]["io_mA"])
        self.assertGreater(row["overlap_mA"], 500)
        self.assertTrue(all(r["R7_upper_mA"] == row["R7_upper_mA"] for r in comp.values()))

    def test_templates_blank(self):
        self.assertEqual(
            self.z.read("Checks/check_a3_reset_ramps.py"),
            Path("scripts/check_a3_reset_ramps.py").read_bytes(),
        )
        self.assertEqual(self.z.read("Checks/P2-ramps.csv").decode().splitlines(), [",".join(META)])
        self.assertEqual(len(GROUPS), 14)
        for g in GROUPS:
            self.assertEqual(
                self.z.read(f"Checks/Channels/{g}.csv").decode().splitlines(), [",".join(header(g))]
            )


def meta(group, **change):
    values = [
        "R4.10-P2C",
        "B1.12",
        "synthetic",
        "100",
        group,
        group,
        group + ".csv",
        "10",
        ".05",
        ".020",
        "1",
        ".05",
    ]
    return {**dict(zip(META, values, strict=True)), **change}


def wave(group, starts=None, widths=None, edit=None):
    # Artificial time series for checker tests only. Each group is an independent acquisition.
    high = {
        "JP1": 3.37,
        "TP33": 3.30,
        "TP9": 1.854,
        **dict.fromkeys(("TP8", "C25", "C26", "C27"), 1.123),
        **dict.fromkeys(("TP10", "C18", "C23", "C24"), 2.559),
        **dict.fromkeys(("PG_AUX", "TP1", "INIT_N", "DONE"), 1.854),
    }
    if group == "handoff":
        starts = starts or (210, 3000, 4050, 5000)
        widths = widths or (1150, 20, 20, 2300)
    starts = starts or ((210, 1500, 3000) if group == "input" else (210, 4500, 5500))
    widths = widths or (
        (1000, 1100, 1250) if group == "input" else (1150, 20, 2300 if group == "split" else 1200)
    )
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(header(group))
    ramps = [(high.get(k, 3.18), t0, w) for k, t0, w in zip(GROUPS[group], starts, widths, strict=True)]
    for t in range(9001):
        row = [t, 4.8 if t >= 200 else 0, *(v * min(1, max(0, (t - t0) / w)) for v, t0, w in ramps)]
        if edit:
            edit(t, row)
        writer.writerow(row)
    out.seek(0)
    return out


class Waveforms(unittest.TestCase):
    def test_b113(self):
        for group in GROUPS:
            result = inspect(meta(group, fixture="B1.13"), wave(group))
            self.assertEqual(result["fixture"], "B1.13")
            self.assertEqual(result["result"], "WITHIN_SAMPLED_GROUP")

    def test_groups(self):
        for g in GROUPS:
            with self.subTest(group=g):
                result = inspect(meta(g), wave(g))
                self.assertEqual(result["result"], "WITHIN_SAMPLED_GROUP", result)
                self.assertAlmostEqual(result["peak_upper_mA"], 4820 / 9.95)
                self.assertTrue(result["separation_min_us"])
                json.dumps(result, allow_nan=False)

    def test_edge_order(self):
        for g, starts, label in [
            ("direct", (210, 2000, 3500), "TP8 to TP37"),
            ("tx", (210, 900, 1080), "C27 before U5"),
            ("gate", (210, 4500, 4600), "PG before ON"),
            ("split", (210, 4500, 800), "C18 before TP10"),
            ("aux_pair", (210, 4500, 4100), "C23 and C24 before TP38"),
            ("program", (210, 5300, 4500), "ALL_RAILS_OK before PROGRAM"),
            ("boot", (210, 5300, 4500), "INIT before DONE"),
        ]:
            with self.subTest(group=g):
                r = inspect(meta(g), wave(g, starts))
                self.assertIn(label + " early or unresolved", r["hold"])
        fast = inspect(meta("direct", C144_pF="68"), wave("direct", (210, 2000, 3500)))
        self.assertEqual(fast["result"], "WITHIN_SAMPLED_GROUP")

    def test_handoff(self):
        for starts, issue in [
            ((210, 3000, 3570, 5000), "PG before ON"),
            ((210, 3000, 4050, 4000), "ON before TP10"),
            ((210, 3000, 4050, 1010), "C18 before TP10"),
        ]:
            r = inspect(meta("handoff"), wave("handoff", starts))
            self.assertIn(issue + " early or unresolved", r["hold"])
        r = inspect(meta("handoff"), wave("handoff", (210, 750, 1510, 2900)))
        self.assertIn("C18 to ON below cold-start estimate", r["review"])

    def test_shunt_and_instability(self):
        for col, val, label in [
            (1, 4.955, "R7 reaches 500 mA with uncertainty"),
            (1, -0.021, "Reverse R7 current"),
            (2, 3.4, "JP1 outside supply window"),
            (3, 2.9, "TP33 falling or restarted"),
        ]:
            r = inspect(
                meta("input"),
                wave(
                    "input",
                    edit=lambda t, v, col=col, val=val: v.__setitem__(col, val) if t == 3001 else None,
                ),
            )
            self.assertIn(label, r["hold"])

        def kink(t, row):
            # Brief acceleration with a monotonic recovery. The mean still passes.
            if 500 <= t <= 700:
                row[2] += min(0.006 * (t - 500), 0.002 * (700 - t))

        r = inspect(meta("io"), wave("io", edit=kink))
        self.assertGreater(r["rise_min_us"]["TP7"], 310)
        self.assertIn("TP7 locally faster than planned", r["review"])
        self.assertEqual(r["result"], "REVIEW")
        raw = wave("split", widths=(1150, 20, 1500))
        self.assertIn("TP10 faster than planned", inspect(meta("split"), raw)["review"])
        dead = wave("boot", edit=lambda t, v: v.__setitem__(4, 0))
        self.assertIn("DONE never settled", inspect(meta("boot"), dead)["hold"])

    def test_inputs(self):
        for fields in [
            {"fixture": "X61"},
            {"C144_pF": "100"},
            {"rail_error_mV": "nan"},
            {"R7_error_mohm": "0"},
            {"R7_mohm": "0.04"},
        ]:
            with self.assertRaises(ValueError):
                inspect(meta("input", **fields), io.StringIO(""))
        for lines in ("", "0,0,0,0,0\n1,0,0,0,0", "0,0,0,0,0\n0,0,0,0,0", "0,nan,0,0,0"):
            with self.assertRaises(ValueError):
                inspect(meta("input"), io.StringIO(",".join(header("input")) + "\n" + lines))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "index.csv"
            (out.parent / "io.csv").write_text(wave("io").getvalue(), encoding="utf8", newline="")

            def save(records):
                with out.open("w", encoding="utf8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=META)
                    w.writeheader()
                    w.writerows(records)
                return run(out)

            self.assertEqual(len(save([meta("io")])), 1)
            for records in (
                [],
                [meta("io"), meta("io", record="second", waveform="IO.csv")],
                [meta("io"), meta("core", record="io")],
                [meta("io", waveform="../io.csv")],
            ):
                with self.assertRaises(ValueError):
                    save(records)
