"""Cross-check the two published cards and the inspection-only space model."""

import csv
import json
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from check_card_core_monitor_connectivity import read_netlist

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "review/x61-cn10-m1"
CARDS = ROOT / "review/a3-ntc-push-pull"


class ContactFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fit = json.loads((ROOT / "docs/data/a3-ntc-r4-fit.json").read_bytes())

    def test_supplementary_checks(self):
        report = json.loads(
            (ROOT / "docs/data/a3-b1-m1-supplementary-drc.json").read_bytes()
        )
        self.assertEqual(set(report), {"A3", "B1", "M1"})
        for board, row in report.items():
            with ZipFile(ROOT / "review" / row["package"]) as z:
                (name,) = (n for n in z.namelist() if n.endswith(".kicad_pro"))
                settings = json.loads(z.read(name))["board"]["design_settings"]
                self.assertFalse(settings.get("drc_exclusions"))
                self.assertEqual(
                    sorted(
                        k
                        for k, value in settings["rule_severities"].items()
                        if value == "ignore"
                    ),
                    row["enabled"],
                )
            self.assertEqual(row["errors"] + row["parity"] + row["unconnected"], 0)
            self.assertEqual(len(row["warnings"]), {"A3": 2, "B1": 0, "M1": 1}[board])
        self.assertEqual(report["A3"]["J3_top_stencil"], 18)
        self.assertEqual(report["A3"]["J3_shield_stencil_both_faces"], 0)
        self.assertEqual(len(report["A3"]["J3_plated_slots_mm"]), 4)

    def test_option_contacts(self):
        with (
            ZipFile(PROBE / self.fit["M1"]) as probe,
            ZipFile(CARDS / "A3-NTC-RAMP-R4-P2D.zip") as card,
        ):
            checks = json.loads(probe.read("Checks/Validation.json"))
            self.assertEqual(checks["revision"], "M1.2")
            self.assertEqual(checks["physical"]["conductors"], 41)
            self.assertEqual(checks["physical"]["terminal_sites"], 68)
            self.assertEqual(checks["trace_segments"], 50)
            self.assertEqual(checks["isolated_nc_contacts"], 28)
            self.assertEqual(
                checks["step"]["hole_centers_matched_to_excellon"],
                {"PTH": 17, "NPTH": 2},
            )
            self.assertEqual(
                probe.read("Checks/Contacts.csv"), (PROBE / "Contacts.csv").read_bytes()
            )
            self.assertEqual(
                probe.read("MEASUREMENT-AND-FABRICATION.md"),
                (ROOT / "docs/manufacturing/x61-cn10-probe.md").read_bytes(),
            )
            rows = list(
                csv.DictReader(StringIO(probe.read("Checks/Contacts.csv").decode()))
            )
            self.assertEqual([int(r["CN10"]) for r in rows], list(range(1, 53)))
            pn = read_netlist(BytesIO(probe.read("Checks/Netlist.xml")))[0]
            cn = read_netlist(BytesIO(card.read("Checks/net.xml")))[0]
            for row in rows:
                pin = ("J1", row["CN10"])
                (probe_group,) = [v for v in pn.values() if pin in v]
                (net,) = [k for k, v in cn.items() if pin in v]
                self.assertEqual(
                    row["A3 P2D D.2 net"],
                    "NC" if net.startswith("unconnected-") else net.lstrip("/"),
                )
                if row["M1.2 conductor"] == "NC":
                    self.assertEqual(probe_group, {pin})
                elif row["Akita option"]:
                    self.assertEqual(probe_group, {pin, (row["M1.2 conductor"], "1")})
            self.assertEqual(
                [
                    (r["CN10"], r["M1.2 conductor"], r["A3 P2D D.2 net"])
                    for r in rows
                    if r["Akita option"]
                ],
                [
                    ("37", "TP12", "GND"),
                    ("39", "TP6", "SLOT_3V3"),
                    ("41", "TP7", "SLOT_3V3"),
                    ("43", "TP13", "GND"),
                ],
            )

    def test_mouth(self):
        fit = self.fit
        with ZipFile(CARDS / fit["A3"]) as card:
            edge = json.loads(card.read("Checks/R4-edge.json"))
            cam = json.loads(card.read("Checks/RAMP-checks.json"))
            self.assertEqual(edge["new"]["revision"], cam["pcb_revision"])
            self.assertEqual(edge["new"]["routing"], cam["routing"])
            self.assertEqual(edge["unchanged_holes"], 649)
            self.assertEqual(cam["copper"]["unprobed_islands"], 0)
            self.assertEqual([edge[k]["io_segments"] for k in ("old", "new")], [15, 5])
            self.assertEqual(edge["new"]["unmodified_fast_segments"], 188)
            self.assertEqual(cam["routing"]["below_100um"], 225)
        self.assertEqual(fit["nearest_nonfinger_mm"]["B_Mask"], [5.795, "R120"])
        self.assertEqual(fit["nearest_nonfinger_mm"]["F_Mask"], [5.29, "Q1"])
        self.assertEqual(fit["shared_gold_finger_flashes"], 52)
        self.assertEqual(fit["shared_mounting_NPTHs"], 2)
        self.assertEqual(fit["shared_contact_edge_CAM_segments"], 13)
        self.assertEqual(fit["angles_deg"], [0, 2, 5, 10, 15, 20, 25, 30])
        for row in fit["mouth"]:
            self.assertEqual(len(set(row["cam_setback_mm"].values())), 1)
            if row["face"] == "bottom":
                self.assertTrue(
                    all(
                        v is None or v > 5.6
                        for v in row["lower_lip_depth_limit_by_angle_mm"]
                    )
                )
                self.assertGreaterEqual(row["mask_to_example_lip_mm"], 0.195)
        self.assertEqual(
            fit["assembly"]["connector"]["bottom"]["assembly"]["inside_assumed_5p60_mm"],
            [["U22", -0.02]],
        )

    def test_inspection_model(self):
        fit = self.fit
        with ZipFile(CARDS / fit["A3"]) as z:
            parts = {
                p["Ref"]
                for p in csv.DictReader(StringIO(z.read("Assembly/RAMP-CPL.csv").decode()))
            }
        self.assertEqual(len(parts), 294)
        self.assertEqual(fit["inspection_STEP_solids_reimported"], 295)
        rows = fit["stations"]
        self.assertEqual({r["ref"] for r in rows}, parts)
        self.assertEqual(len({(r["ref"], r["face"]) for r in rows}), 295)
        self.assertEqual({r["face"] for r in rows if r["ref"] == "J3"}, {"top", "bottom"})
        self.assertEqual(fit["assembly"]["J3_laminate_intersection_mm3"], 0)
        self.assertIsNone(fit["measured_X61_FRU"])
        for r in rows:
            self.assertAlmostEqual(
                r["inspection_gap_from_laminate_mm"] - r["projection_from_laminate_mm"],
                0.20,
            )
            self.assertGreater(r["s0_mm"], 5.10 if r["face"] == "bottom" else 4.20)
        with (ROOT / "docs/manufacturing/a3-ntc-r4-clearance.csv").open(
            encoding="utf8"
        ) as stream:
            csv_rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), len(csv_rows))
        for r, line in zip(rows, csv_rows, strict=True):
            self.assertEqual({k: str(v) for k, v in r.items()}, {k: line[k] for k in r})

    def test_e1_loaded_probe_locations(self):
        from serve_review import ASSETS, P2E

        fit = json.loads((ROOT / "docs/data/a3-p2e-fit.json").read_bytes())
        with ZipFile(ROOT / P2E) as archive:
            members = [v for src, v in ASSETS.values() if src == P2E]
            self.assertTrue(set(members) <= set(archive.namelist()))
            self.assertEqual(len([v for v in members if v.startswith("Drawings/Layers/")]), 20)
            self.assertEqual([v for v in members if v.endswith(".pdf")], ["Drawings/P2E.pdf"])
        with ZipFile(PROBE / fit["M1"]) as probe, ZipFile(CARDS / fit["A3"]) as card:
            report = json.loads(probe.read("Checks/Validation.json"))
            self.assertEqual(fit["probe_revision"], report["revision"])
            self.assertEqual(report["physical"]["P2E"]["card_reference"], fit["A3"])
            rows = list(
                csv.DictReader(StringIO(probe.read("Checks/Contacts.csv").decode()))
            )
            pn = read_netlist(BytesIO(probe.read("Checks/Netlist.xml")))[0]
            cn = read_netlist(BytesIO(card.read("Checks/net.xml")))[0]
            for row in rows:
                pin = ("J1", row["CN10"])
                (net,) = [k for k, v in cn.items() if pin in v]
                self.assertEqual(
                    row["A3 P2E E.1 net"],
                    "NC" if net.startswith("unconnected-") else net.lstrip("/"),
                )
                (group,) = [v for v in pn.values() if pin in v]
                test = row["M1.2 conductor"]
                if test.startswith("TP") and " " not in test:
                    self.assertEqual(group, {pin, (test, "1")})
            for pin, tp in [(6, 3), (28, 15), (48, 14)]:
                row = rows[pin - 1]
                self.assertEqual(row["M1.2 conductor"], f"TP{tp}")
                self.assertEqual(row["A3 P2E E.1 net"], "SLOT_1V5" if pin == 48 else "NC")
                self.assertEqual(row["A3 P2D D.2 net"], "NC")
            self.assertEqual(cn["PERST_N"], {("R5", "1"), ("J1", "22")})
            self.assertEqual(cn["PERST_1V8_N"], {("U7", "5"), ("U1", "R1")})
            self.assertTrue(
                {("R4", "2"), ("U7", "2"), ("R185", "2"), ("Q1", "2")} <= cn["GND"]
            )
            self.assertEqual(cn["SLOT_1V5"], {("D6", "2"), ("J1", "48")})
            self.assertEqual(
                cn["/source_selection/RUN_SENSE"],
                {("R185", "1"), ("U48", "3"), ("D6", "3")},
            )
            self.assertIn(("Q1", "1"), cn["SLOT_3V3"])
            for ref, pin, net in [
                ("TP7", "1", "VIN_PROTECTED"), ("TP35", "1", "INPUT_OK"),
                ("TP9", "1", "IO_1V8"), ("TP11", "1", "GND"),
                ("R178", "1", "THERM_COOL"), ("R177", "1", "THERM_WARM"),
                ("R173", "2", "THERM_HOT_REF"), ("U4", "1", "INPUT_OK"),
            ]:
                self.assertIn((ref, pin), cn[net])
            self.assertEqual(card.read("Checks/check_a3_thermal_captures.py"),
                             (ROOT / "scripts/check_a3_thermal_captures.py").read_bytes())
            self.assertEqual(cn["/CLKREQ_N"], {("J1", "7"), ("Q1", "3")})
            for k in (
                "Checks/measure_p2e_start.py",
                "Checks/P2E-start.csv",
                "Checks/P2E-stages.csv",
                "P2E-start.md",
            ):
                self.assertEqual(probe.read(k), card.read(k))
            self.assertEqual(
                card.read("Drawings/P2E-probes.svg"),
                (CARDS / "A3-P2E-probes.svg").read_bytes(),
            )
            self.assertEqual(fit["shared_contact_edge_CAM_segments"], 13)
            self.assertEqual(fit["shared_mounting_NPTHs"], 2)
            self.assertEqual(fit["shared_gold_finger_flashes"], 52)
            self.assertEqual(fit["assembly"]["J3_laminate_intersection_mm3"], 0)
            self.assertEqual(fit["inspection_STEP_solids_reimported"], 301)
            self.assertEqual(fit["nearest_nonfinger_mm"]["B_Mask"], [5.795, "R120"])
            self.assertIsNone(fit["measured_X61_FRU"])
            parts = {
                r["Ref"]
                for r in csv.DictReader(
                    StringIO(card.read("Assembly/P2E-CPL.csv").decode())
                )
            }
            self.assertEqual(len(parts), 300)
            self.assertEqual({s["ref"] for s in fit["stations"]}, parts)
            self.assertEqual(
                {s["face"] for s in fit["stations"] if s["ref"] == "J3"}, {"top", "bottom"}
            )
            with (ROOT / "docs/manufacturing/a3-p2e-clearance.csv").open(
                encoding="utf8"
            ) as stream:
                for r, line in zip(fit["stations"], csv.DictReader(stream), strict=True):
                    self.assertEqual(
                        {k: str(v) for k, v in r.items()}, {k: line[k] for k in r}
                    )
                    if r["ref"] in {"R185", "D6", "C175", "U48"}:
                        self.assertIn("oriented package", r["basis"])
