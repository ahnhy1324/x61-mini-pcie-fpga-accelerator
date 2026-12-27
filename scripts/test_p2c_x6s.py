"""B1.13 bench tests with simulated records. No laboratory data."""

import csv
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build_a3_reset import ART
from check_a3_reset_ramps import GROUPS, JOINT_MA, X6S_META, inspect, run
from check_card_core_monitor_connectivity import read_netlist
from p2c_x6s import CARD, PARTS, POWER, VALUE, population
from test_a3_reset_startup import meta, wave

BASE = "Assembly/X6S/"


def trial(g, **changes):
    return {**meta(g, fixture="B1.13"), "population": "P2C-X6S", **changes}


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = ZipFile(str(ART) + ".zip")
        cls.addClassCleanup(cls.z.close)
        cls.report = json.loads(cls.z.read(BASE + "Checks/results.json"))

    def test_no_new_board(self):
        z = self.z
        self.assertEqual(z.read(BASE + "p2c_x6s.py"), Path("scripts/p2c_x6s.py").read_bytes())
        for name in (CARD, POWER):
            raw = z.read(name)
            patched = population(raw)
            self.assertEqual(raw.count(b"GRM188Z71A106KA73D") - patched.count(b"GRM188Z71A106KA73D"), 4)
            with self.assertRaises(ValueError):
                population(patched)
        nets, parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
        trial_nets, alt = read_netlist(io.BytesIO(z.read(BASE + "Checks/net.xml")))
        self.assertEqual(nets, trial_nets)
        self.assertEqual({k for k in parts if alt[k] != parts[k]}, set(PARTS))
        for ref, mpn in PARTS.items():
            self.assertEqual(alt[ref], (VALUE[mpn], parts[ref][1], mpn))
        for tag, field in (("CPL", "Ref"), ("BOM", "Reference")):

            def read(name, field=field):
                rows = list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))
                self.assertEqual(len(rows), 295)
                return {r[field]: r for r in rows}

            old, new = read(f"Assembly/P2-{tag}.csv"), read(BASE + f"P2-X6S-{tag}.csv")
            self.assertEqual(old.keys(), new.keys())
            self.assertEqual({r for r in old if old[r] != new[r]}, set(PARTS))
            for ref in PARTS:
                self.assertEqual(
                    new[ref],
                    dict(old[ref], Val=alt[ref][0])
                    if tag == "CPL"
                    else dict(old[ref], Value=alt[ref][0], MPN=alt[ref][2]),
                )
        d = self.report["checks"]
        self.assertEqual(len(d["unchanged_CAM"]), 17)
        self.assertEqual(d["pads"]["flashes_per_layer"], 8)
        for key in ["erc", "drc", "unconnected", "parity"]:
            self.assertEqual(d[key], 0)
        self.assertFalse(
            any(s["violations"] for s in json.loads(z.read(BASE + "Checks/erc.json"))["sheets"])
        )
        drc = json.loads(z.read(BASE + "Checks/drc.json"))
        self.assertFalse(any(drc[k] for k in ("violations", "unconnected_items", "schematic_parity")))

    def test_power(self):
        r = self.report
        self.assertFalse(r["release"] or r["measured"])
        for rail in r["capacitance"]["rails"].values():
            for t in ("0", "-25"):
                self.assertLess(rail[t]["10+10"], 10)
                self.assertGreater(rail[t]["10+22"], 10)
        opt = r["options"]
        self.assertLess(opt["32"]["R7_upper_mA"], 500)
        self.assertGreater(opt["44"]["stage_mA"]["U5"], 500)
        self.assertGreater(min(opt["32"]["overlap_mA"].values()), 500)
        self.assertLess(max(opt["32"]["X61_overlap_mV"].values()), 0)
        self.assertGreater(min(opt["32"]["X61_margin_mV"].values()), 0)
        self.assertLess(r["timing"]["same_charge_current"]["remaining_ms"], 0)
        self.assertGreater(r["timing"]["same_slew"]["remaining_ms"], 0)
        c = r["C173_sensitivity_nF"]
        self.assertGreater(c["8.2"]["JP1_3p3165_upper_mA"], 500)
        self.assertLess(c["10"]["JP1_3p3165_upper_mA"], 500)
        self.assertEqual(r["joint"]["screen_mA"], JOINT_MA)
        self.assertLess(r["joint"]["C18_left_V_ms"], 0.27)

    def test_profiles(self):
        for group in GROUPS:
            got = inspect(trial(group), wave(group), x6s=True)
            self.assertEqual(got["result"], "WITHIN_SAMPLED_GROUP", got)
        for changes in ({"fixture": "B1.12"}, {"C144_pF": "68"}, {"population": "P2C"}):
            with self.assertRaises(ValueError):
                inspect(trial("split", **changes), wave("split"), x6s=True)
        for group, widths, rail in (("io", (1150, 20, 250), "TP9"), ("split", (550, 20, 2300), "C18")):
            self.assertEqual(
                inspect(meta(group), wave(group, widths=widths))["result"], "WITHIN_SAMPLED_GROUP"
            )
            self.assertIn(
                rail + " faster than planned",
                inspect(trial(group), wave(group, widths=widths), x6s=True)["review"],
            )

    def test_manifest(self):
        with TemporaryDirectory() as tmp:
            name = Path(tmp) / "runs.csv"
            (name.parent / "gate.csv").write_text(wave("gate").getvalue(), encoding="utf8", newline="")
            with name.open("w", newline="", encoding="utf8") as out:
                writer = csv.DictWriter(out, X6S_META)
                writer.writeheader()
                writer.writerow(trial("gate"))
            self.assertEqual(run(name, x6s=True)[0]["population"], "P2C-X6S")
            with self.assertRaises(ValueError):
                run(name)
            with self.assertRaises(ValueError):
                inspect(meta("gate"), wave("gate"), x6s=True)

    def test_late_charge(self):
        for g in ("split", "handoff"):

            def tail(t, row):
                # C18 is over 98% before ON but has 22 mV still to gain as TP10 rises.
                row[2] -= 0.022 * min(1, max(0, (t - 210) / 1150)) * min(1, max(0, (5650 - t) / 50))

            r = inspect(trial(g), wave(g, edit=tail), x6s=True)
            self.assertFalse(r["hold"])
            self.assertEqual(r["review"], ["C18 and TP10 joint charging outside plan"])
            self.assertGreater(r["joint_charge_upper_mA"], JOINT_MA)
            self.assertEqual(r["joint_window_us"], [5600, 5650])
            r = inspect(
                trial(g),
                wave(g, edit=lambda t, v: v.__setitem__(1, 4.955) if t == 4517 else None),
                x6s=True,
            )
            self.assertEqual(r["result"], "HOLD")
