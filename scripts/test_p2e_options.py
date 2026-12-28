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
            for ohms in (b"49.9", b"57.6", b"71.5"):
                self.assertIn(ohms, z.read("Rework/R173-location.svg"))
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

    def test_drilled_reference_planes(self):
        with ZipFile(CARD) as z:
            raw = z.read("Checks/Reference.json")
            diagram = z.read("Drawings/P2E-planes.svg")
        self.assertEqual(raw, (ROOT / "docs/data/a3-p2e-planes.json").read_bytes())
        self.assertEqual(diagram, (CARD.parent / "A3-P2E-planes.svg").read_bytes())
        d = json.loads(raw)
        self.assertEqual(d["layout"], "E.1h")
        rows = d["windows"]
        self.assertEqual(len({(r["net"], r["layer"], r["plane"]) for r in rows}), 77)
        self.assertFalse(any(r["CAM_mm"] or r["KiCad_mm"] for r in rows))
        edges = [r for r in rows if r["projected_trace_gap_mm2"] > 0]
        self.assertEqual(len(edges), d["edge_windows"])
        self.assertEqual(edges, [])
        self.assertEqual(set(d["plane_clearance"]), {"In1", "In6"})
        for plane in d["plane_clearance"].values():
            self.assertEqual(plane["foreign_vias"], 476)
            self.assertGreaterEqual(plane["min_land_mm"], 0.125)
            self.assertGreaterEqual(plane["min_hole_mm"], 0.21)
            self.assertAlmostEqual(plane["min_hole_mm"] - 0.02, plane["plus40_diameter_min_hole_mm"])
        self.assertEqual(set(d["additional_details"]), {"KELVIN_SERDES_2V5", "CT_U20_1", "REFCLK_N"})
        for a, b in d["additional_details"].values():
            self.assertGreater(a["projected_trace_gap_mm2"], 0)
            self.assertEqual(b["projected_trace_gap_mm2"], 0)
            self.assertGreater(b["edge_margin_mm"], 0.010)
        with ZipFile(CARD) as z:
            cam = json.loads(z.read("Checks/CAM.json"))
        self.assertEqual(cam["refclk"]["changed_segments"], 12)
        self.assertAlmostEqual(cam["refclk"]["min_back_gap_mm"], 0.20)
        self.assertLess(cam["refclk"]["skew_mm"], 0.00001)
        self.assertEqual(cam["high_speed_items_unchanged"], 157)
        self.assertEqual(cam["refclk"]["via_sites"], 19)
        self.assertEqual(cam["refclk"]["via_land_mm"], [0.4, 0.406])
        with ZipFile(CARD) as z:
            vias = list(csv.DictReader(io.StringIO(z.read("Checks/RAMP-vias.csv").decode())))
        self.assertEqual(len(vias), 644)
        gate = [v for v in vias if v["net"] in ("SLOT_1V5", "CARD_RUN")]
        self.assertEqual(len(gate), 3)
        for v in gate:
            self.assertAlmostEqual(float(v["minimum inner land mm"]), 0.456)
            self.assertAlmostEqual(float(v["minimum outer land mm"]), 0.456)
            self.assertAlmostEqual(float(v["design d mm"]), 0.20)
        for tool in (32, 40, 50):
            minimum = min(float(v[f"ring + {tool}um"]) for v in vias) * 1000 - 20
            self.assertAlmostEqual(minimum, cam["tool"][str(tool)]["ring_um"], delta=0.0001)
            self.assertGreaterEqual(minimum, 76.2)
        for r in rows:
            self.assertEqual(bool(r["outside_geometry"]), r["projected_trace_gap_mm2"] > 0)
        self.assertEqual(len(d["changes"]), 7)
        for name, (a, b) in d["changes"].items():
            self.assertGreater(a["centerline_gap_mm"], b["centerline_gap_mm"], name)
            self.assertGreater(a["projected_trace_gap_mm2"], b["projected_trace_gap_mm2"], name)
            self.assertEqual(a["width_mm"], b["width_mm"])
        aux = d["changes"]["KELVIN_AUX_2V5"][1]
        self.assertEqual(aux["width_mm"], [0.1016, 0.125])
        self.assertAlmostEqual(aux["gap_to_plane_boundary_mm"], 0.062)
        self.assertAlmostEqual(aux["edge_margin_mm"], 0.0112)
        before, after = d["tx_escape"]
        self.assertEqual(before["track_mm"], after["track_mm"])
        self.assertGreater(after["edge_margin_mm"], before["edge_margin_mm"])
        self.assertEqual(after["projected_trace_gap_mm2"], 0)

    def test_registration_mask_and_shift(self):
        import math

        with ZipFile(CARD) as z:
            rows = json.loads(z.read("Checks/Reference.json"))["registration"]
        self.assertEqual(len(rows), 77)
        self.assertEqual(sum(r["center_um"] is None for r in rows), 5)
        boundary = [r for r in rows if r["status"] == "contact_boundary"]
        self.assertEqual(len(boundary), 5)
        for r in boundary:
            self.assertEqual(r["at_mm"][1], 118.05)
            self.assertEqual(r["center_um"], 0)
        inside = [r for r in rows if r["status"] == "interior" and r["kind"] == "adjacent_ground"]
        self.assertEqual(len(inside), 65)
        for r in inside:
            self.assertAlmostEqual(math.hypot(*r["plane_shift_to_touch_um"]), r["center_um"], delta=0.0002)
            self.assertLessEqual(r["edge_um"], r["center_um"])
            self.assertEqual(len(r["edge_at_mm"]), 2)
            self.assertAlmostEqual(
                math.hypot(*r["edge_plane_shift_to_touch_um"]), r["edge_um"], delta=0.0002
            )
        self.assertEqual(
            [sum(r["center_um"] <= n for r in inside) for n in (0, 10, 25, 50, 75)], [0, 0, 0, 0, 6]
        )
        self.assertEqual(
            [sum(r["edge_um"] <= n for r in inside) for n in (0, 10, 25, 50, 75)], [0, 0, 8, 19, 26]
        )

    def test_via_land_map(self):
        import math
        from itertools import combinations

        with ZipFile(CARD) as z:
            cam = json.loads(z.read("Checks/CAM.json"))
            land = json.loads(z.read("Checks/Lands.json"))
            raw = z.read("Checks/Drill-screen.json")
            self.assertEqual(raw, (ROOT / "docs/data/a3-p2e-drill.json").read_bytes())
        info = json.loads(raw)
        self.assertEqual(land["baseline"], "E.1g")
        self.assertEqual(len(land["vias"]), 644)
        self.assertEqual(info["layout"], cam["layout_revision"])
        self.assertEqual(info["via_flashes"], 8 * 644)
        data = info["records"]
        self.assertEqual(len({tuple(v["before_mm"]) for v in data}), 644)
        self.assertEqual(len({tuple(v["drill_mm"]) for v in data}), 644)
        self.assertEqual(sum(r["filled"] for r in data), 186)
        self.assertEqual(sum(r["prior_min_mm"] < r["min_mm"] for r in data), 644)
        moved = [r for r in data if r["before_mm"] != r["after_mm"]]
        self.assertEqual(len(moved), 238)
        self.assertLess(max(math.dist(r["before_mm"], r["after_mm"]) for r in moved), 0.699)
        self.assertEqual(sum(r["filled"] for r in moved), 58)
        gaps = sorted(
            math.dist(a["drill_mm"], b["drill_mm"]) * 1000 - 500 * (a["hole_mm"] + b["hole_mm"])
            for a, b in combinations(data, 2)
        )
        gap = gaps[0]
        self.assertAlmostEqual(gap, 380.23788, places=4)
        change = info["spacing"]
        self.assertEqual(change, land["spacing"])
        self.assertEqual(change["reference"], "E.1g")
        self.assertEqual((change["old_segments"], change["new_segments"]), (113, 110))
        self.assertEqual(len(change["nets"]), 23)
        holes = {tuple(r["drill_mm"]): r for r in data}
        sites = {tuple(r["after_mm"]): r for r in data}
        self.assertEqual(len({tuple(m["from_mm"]) for m in change["moves"]}), 238)
        self.assertEqual(len({tuple(m["to_mm"]) for m in change["moves"]}), 238)
        self.assertEqual(sum(sites[tuple(m["to_mm"])]["filled"] for m in change["moves"]), 58)
        for m in change["moves"]:
            site = sites[tuple(m["to_mm"])]
            self.assertEqual(site["net"], m["net"])
            self.assertEqual(site["hole_mm"], m["bore_mm"])
            self.assertLess(math.dist(m["from_mm"], m["to_mm"]), 0.699)
            self.assertNotIn(tuple(m["from_mm"]), sites)
            for a, b in zip(site["after_mm"], site["drill_mm"], strict=True):
                self.assertLessEqual(abs(a - b), 0.000501)
            self.assertEqual(m["from_mm"], site["before_mm"])
        self.assertTrue(all(v["min_mm"] - v["hole_mm"] >= 0.256 - 1e-9 for v in data))
        self.assertEqual(holes[125.55, 111.275]["net"], "GND")
        self.assertEqual(holes[100.71, 97.86]["net"], "KELVIN_SERDES_2V5")
        self.assertNotIn((121.395, 84.155), holes)
        self.assertEqual(holes[121.91, 84.19]["net"], "USB_CC_HIGH_N")
        self.assertEqual(info["all_pairs"], math.comb(650, 2))
        other = {tuple(q["kinds"]): q for q in info["non_via_pairs"]}
        self.assertEqual(sum(q["count"] for q in other.values()) + len(gaps), info["all_pairs"])
        self.assertAlmostEqual(other["via", "J3"]["minimum_mm"], 0.51359308)
        self.assertAlmostEqual(other["via", "NPTH"]["minimum_mm"], 1.77514285)
        for q in other.values():
            self.assertGreater(q["minimum_mm"], 0.5)
        with ZipFile(CARD) as z:
            self.assertEqual(
                z.read("Drawings/P2E-spacing.svg"), (CARD.parent / "A3-P2E-spacing.svg").read_bytes()
            )
        self.assertEqual(
            [round(g, 5) for g in gaps if g <= 385.0 + 1e-8], [p["nominal_um"] for p in info["close_pairs"]]
        )
        self.assertEqual(info["closest"], info["close_pairs"][0])
        expected = {32: [0] * 7, 40: [0] * 7, 50: [0] * 7}
        self.assertEqual(info["pairs"], math.comb(644, 2))
        for t in (32, 40, 50):
            self.assertAlmostEqual(gap - t, info["closest"]["tool_gap_um"][str(t)], places=4)
            self.assertGreaterEqual(gap - t, 279.4)
            self.assertEqual(
                [
                    sum(p["tool_gap_um"][str(t)] - d < 279.4 for p in info["close_pairs"])
                    for d in info["separation_loss_um"]
                ],
                expected[t],
            )
            rings = [
                (v["min_mm"] - v["hole_mm"]) * 500
                - math.dist(v["after_mm"], v["drill_mm"]) * 1000
                - t / 2
                - 20
                for v in data
            ]
            self.assertAlmostEqual(min(rings), cam["tool"][str(t)]["ring_um"], places=4)
            self.assertGreaterEqual(min(rings) - 5, 76.2)

    def test_etch_and_track_geometry(self):
        with ZipFile(CARD) as z:
            report = z.read("Checks/Etch.json")
            cam = json.loads(z.read("Checks/CAM.json"))
        self.assertEqual(report, (ROOT / "docs/data/a3-p2e-etch.json").read_bytes())
        etch = json.loads(report)
        self.assertEqual(etch["layout"], cam["layout_revision"])
        self.assertEqual(etch["narrow_parallel_gaps"], [])
        self.assertEqual(etch["small_enclosed_voids"], [])
        self.assertEqual(
            etch["layer_holes_before_drilling"],
            {"F": 0, "In1": 231, "In2": 6, "In3": 25, "In4": 74, "In5": 2, "In6": 245, "B": 2},
        )
        self.assertEqual(
            cam["routing"],
            dict(
                traces=4458, below_100um=173, below_50um=62, sharp_joins=0, overlaps=0, unsupported_ends=0
            ),
        )

    def test_native_dnp_and_fabrication_scope(self):
        import re
        from collections import Counter

        with ZipFile(CARD) as z:

            def rows(key):
                return list(csv.DictReader(io.StringIO(z.read(key).decode())))

            self.assertEqual(z.read("P2E-rfq.md"), (ROOT / "docs/manufacturing/a3-p2e-rfq.md").read_bytes())
            self.assertEqual(
                z.read("Checks/P2E-inner.csv"), (ROOT / "docs/manufacturing/a3-p2e-inner.csv").read_bytes()
            )
            self.assertEqual(
                z.read("Drawings/P2E-stencil.svg"), (CARD.parent / "A3-P2E-stencil.svg").read_bytes()
            )
            r = rows("Checks/P2E-inner.csv")
            self.assertEqual(len(r), 644)
            self.assertEqual(len({(p["CAM X mm"], p["CAM Y mm"]) for p in r}), 644)
            self.assertEqual(Counter(p["design hole mm"] for p in r), {"0.15": 344, "0.2": 300})
            self.assertEqual(
                [sum(float(p[f"gap +{d}um (mm)"]) < 0.2286 for p in r) for d in (0, 32, 40, 50)],
                [0, 0, 0, 23],
            )
            self.assertAlmostEqual(min(float(p["gap +0um (mm)"]) for p in r), 0.25297848, places=7)
            self.assertEqual(
                Counter(p["CAD hole mm"] for p in rows("CAM/A3-via-in-pad.csv")), {"0.15": 75, "0.2": 111}
            )
            self.assertEqual(len({p["MPN"] for p in rows("Assembly/P2E-BOM.csv")}), 114)
            cpl = rows("Assembly/P2E-CPL.csv")
            self.assertEqual(Counter(p["Side"] for p in cpl), {"top": 88, "bottom": 212})
            dnp = {p["Ref"] for p in rows("Assembly/Excluded.csv") if p["DNP"] == "True"}
            self.assertEqual(dnp, {"C166", "R1", "R2"})
            mod = "R_0402_1005Metric_REFCLK_NoPaste"
            self.assertNotIn(b"F.Paste", z.read("Hardware/Card/x61.pretty/" + mod + ".kicad_mod"))
            for ext in ("sch", "pcb"):
                self.assertEqual(
                    z.read("Hardware/Card/x61_accel.kicad_" + ext).decode().count("x61:" + mod), 2
                )
            for face, side in (("F", "top"), ("B", "bottom")):
                paste = z.read(f"CAM/x61_accel-{face}_Paste.gbr")
                self.assertEqual(paste, z.read(f"Assembly/Stencil-Review/P2E-{face}_Paste.gbr"))
                refs = set(re.findall(r"%TO\.C,([^*]+)\*%", paste.decode()))
                self.assertFalse(dnp & refs)
                self.assertEqual(refs, {p["Ref"] for p in cpl if p["Side"] == side})
                mask = z.read(f"CAM/x61_accel-{face}_Mask.gbr").decode()
                for name in ["R1", "R2"] if face == "F" else ["C166"]:
                    self.assertIn(f"%TO.C,{name}*%", mask)

    def test_charge(self):
        with ZipFile(CARD) as z:
            data = z.read("Checks/CN10.json")
        self.assertEqual(data, (ROOT / "docs/data/a3-p2e-cn10.json").read_bytes())
        d = json.loads(data)
        self.assertEqual(len(d["results"]), 104)
        # Track the layout-specific regression separately from the 30 mV
        # J1.48 budget. The fine mesh includes the changed In1 ground return.
        self.assertEqual(d["layout_revision"], "E.1h")
        loss, case = d["all_cases"]["sense_drop_mV"]["max"]
        self.assertEqual(case, "low_extra/U5+U46")
        self.assertAlmostEqual(loss, 1.395464, places=6)
        trace_uV = d["meshes"]["fine"]["sense_trace_uV"]
        self.assertAlmostEqual(trace_uV, 1.656738, places=6)
        for name, r in d["results"].items():
            with self.subTest(name=name):
                expected = r["ground_mV"] + trace_uV / 1000
                self.assertAlmostEqual(expected, r["sense_drop_mV"], places=7)
                self.assertAlmostEqual(30 - expected, r["remaining_mV"], places=7)
                self.assertLessEqual(expected, loss + 1e-8)
                self.assertGreater(r["remaining_mV"], d["delta"]["sense_drop_mV"])
                self.assertGreater(r["EN_high_margin_mV"], 0)
                self.assertGreater(r["EN_low_margin_mV"], 0)
        self.assertLess(d["delta"]["sense_drop_mV"], 0.008)
        self.assertLess(d["results"]["low_extra/U5+U46"]["hold_mV"], 0)
        self.assertGreater(d["results"]["three_50/U5+U46"]["hold_mV"], 0)
        for mesh, rows in d["bench_R7"].items():
            for k, r in rows.items():
                if "+" in k:
                    self.assertGreater(r["R7_mA"], 500)
                    self.assertTrue(0 < r["tail_at_500mA"] < 1)
                else:
                    self.assertLess(r["R7_mA"], 500)
            self.assertAlmostEqual(
                rows["U46"]["R7_mA"], {"coarse": 488.38643, "fine": 488.40044}[mesh], places=5
            )
            self.assertAlmostEqual(
                rows["U5+U46"]["tail_at_500mA"], {"coarse": 0.117108, "fine": 0.116957}[mesh], places=6
            )


if __name__ == "__main__":
    unittest.main()
