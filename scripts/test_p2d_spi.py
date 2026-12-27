"""Artwork D.2. Only synthetic events, with separate invalid captures."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import test_a3_ntc_transfer
from check_b1_14_cold import FIELDS
from measure_p2d_spi import HEADER, SPI, inspect
from test_b1_14_monitor import trial
from test_p2d_x5r import ARCHIVE, fake


def sample(**changes):
    data = test_a3_ntc_transfer.Transfer()
    data.setUp()
    v = dict(artwork="D.2", population="X7R", R173_kohm="57.6", **{k: data.sample[k] for k in SPI})
    v.update(
        U1_duty_min_pct="47",
        U1_duty_max_pct="52",
        duty_error_pct=".5",
        U6_VCC_1p7_ms="6.8",
        U6_clk_high_min_ns="24",
        U6_clk_low_min_ns="23",
        U6_clk_edge_min_V_ns=".35",
        slope_error_V_ns=".01",
        U6_first_CS_setup_ns="8",
        U6_first_high_ns="190",
        U6_first_low_ns="189",
        U6_deselect_min_ns="120",
        U6_first_MHz="2.35",
        freq_error_MHz=".01",
        extra_clock_edges="0",
        extra_CS_edges="0",
    )
    return v | changes


class Artwork(unittest.TestCase):
    def test_capture(self):
        a = trial(A3_TP2_init_ms="72")
        b = sample()
        for boot, pop in [(a, "X7R"), (fake(A3_TP2_init_ms="72"), "P2D-X5R")]:
            result = inspect(boot, b | {"population": pop})
            self.assertFalse(result["release"])
            self.assertEqual(result["result"], "WITHIN_RECORDED_LIMITS", result)
            self.assertEqual(result["transfer"]["quad_bytes"], 163840)
        for k, v in dict(
            first_CS_low_ms="72.0001001",
            EB_CS_low_ms="72.001",
            U6_first_low_ns="300",
            U1_IO3_hold_ns="1",
            U6_clk_high_min_ns="4",
            U6_first_CS_setup_ns="3.2",
            U6_first_high_ns="8",
            U6_deselect_min_ns="9",
            U1_duty_min_pct="40",
            U6_first_MHz="3",
            U1_model="raw",
            U6_clk_edge_min_V_ns=".1",
            U1_duty_max_pct="",
            local_INIT_ms="70",
        ).items():
            self.assertEqual(inspect(a, b | {k: v})["result"], "REVIEW", k)
        self.assertEqual(inspect(a | {"A3_TP2_init_ms": ""}, b)["result"], "REVIEW")
        self.assertEqual(inspect(a | {"TP3_done_ms": "120"}, b)["result"], "HOLD")
        self.assertEqual(inspect(a, sample(extra_clock_edges="1", U1_model=""))["result"], "HOLD")
        for k, v in dict(extra_CS_edges="1", extra_clock_edges="2", U6_VCC_1p7_ms="0.3").items():
            self.assertEqual(inspect(a, b | {k: v})["result"], "HOLD", k)
        for k, v in dict(
            artwork="D.1",
            scope_record="other",
            population="P2D-X5R",
            R173_kohm="71.5",
            freq_error_MHz="0",
            U6_clk_edge_min_V_ns="nan",
            extra_CS_edges="3.5",
        ).items():
            with self.assertRaises(ValueError):
                inspect(a, b | {k: v})

    def test_package(self):
        with ZipFile(ARCHIVE) as z, TemporaryDirectory() as tmp:
            data = json.loads(z.read("Checks/SPI/review.json"))
            self.assertFalse(data["release"] or data["measured"])
            self.assertEqual(data["artwork"], "D.2")
            for k in z.namelist():
                if k.startswith("Checks/SPI/"):
                    z.extract(k, tmp)
                    if k.endswith(".py"):
                        self.assertEqual(z.read(k), (Path("scripts") / Path(k).name).read_bytes())
                if k.endswith((".kicad_sch", ".gbr", ".kicad_pcb")):
                    self.assertIn(b"Artwork D.2", z.read(k))
            self.assertEqual(
                z.read("Checks/SPI/README.md"), Path("docs/manufacturing/a3-p2d-spi.md").read_bytes()
            )
            self.assertEqual(
                z.read("Checks/SPI/review.json"), Path("docs/data/a3-p2d-spi.json").read_bytes()
            )
            self.assertEqual(
                z.read("Drawings/P2D-IO0.svg"), (ARCHIVE.parent / "A3-P2D-IO0.svg").read_bytes()
            )
            self.assertEqual(z.read("Checks/SPI/P2D-SPI.csv").decode().strip(), ",".join(HEADER))
            self.assertEqual(json.loads(z.read("Checks/CAM.json"))["routing"]["traces"], 4426)
            geo = data["geometry"]
            a, b = [geo[k] for k in ("P2C", "D.2")]
            self.assertEqual([a["layer"], b["layer"], a["count"], b["count"]], ["In4", "In5", 7, 2])
            self.assertEqual([a["USB_feed_um"], b["USB_feed_um"]], [298, 298])
            self.assertGreater(a["mm"] - b["mm"], 1.31)
            self.assertLess(b["gap_to_In6_mm"], 0.80)
            self.assertEqual(b["local_drills"], 22)
            self.assertEqual(b["pins"], a["pins"])
            for key in ("SPI_IO3", "/configuration/SPI_CLK", "SPI_CS_N"):
                direct = [
                    next(f for f in item["fields"] if f["net"].endswith("IO0"))["coupling_fF"][key]
                    for item in [a, b]
                ]
                self.assertEqual(direct[1] > direct[0], key == "SPI_IO3")
            timing = data["timing"]
            self.assertAlmostEqual(timing["board_ns"], 0.202188623)
            self.assertEqual(
                [q["MHz"] for q in timing["settings"] if q["loaded_ns"] > 0], [2.4, 4.8, 9.7, 19.4]
            )
            self.assertTrue(all(q["X7R"]["full_ms"] > 100 for q in timing["settings"]))
            self.assertEqual(timing["settings"][3]["X7R"]["bytes_before_100"], 170176)
            target = Path(tmp) / "Checks/SPI"

            def write(name, header, rows):
                with (target / name).open("w", newline="", encoding="utf8") as stream:
                    w = csv.DictWriter(stream, fieldnames=header)
                    w.writeheader()
                    w.writerows(rows)

            write("a.csv", FIELDS, [trial(A3_TP2_init_ms="72")])
            for rows, expected in [
                ([], 2),
                ([sample()], 0),
                ([sample(), sample()], 2),
                ([sample(scope_record="other")], 2),
                ([sample(first_CS_low_ms="72.00006")], 1),
            ]:
                write("b.csv", HEADER, rows)
                r = subprocess.run(
                    [sys.executable, "-E", "measure_p2d_spi.py", "a.csv", "b.csv"],
                    cwd=target,
                    capture_output=True,
                )
                self.assertEqual(r.returncode, expected, r.stderr)
