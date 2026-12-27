"""P2D X5R package regression. All waveforms below are synthetic."""

import csv
import io
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from measure_p2d_x5r import COLUMNS, PROFILE, RAW, RESTART, TIMES, cold, handoff
from p2d_x5r import PARTS, SITES, SPECS, population
from test_a3_p2d import CAL, synth
from test_b1_14_monitor import trial

ROOT = Path("review/a3-ntc-push-pull")
ARCHIVE = ROOT / "A3-NTC-RAMP-R4-P2D.zip"
BASE = "Assembly/X5R/"


def fake(**changes):
    row = dict(
        trial(), **dict(zip(TIMES, ["2", "2", "2", "5", "5.01", "11.6", "11.62"], strict=True)), **PROFILE
    )
    row.update(changes)
    return row


def trace(start=2300, raw=900, on=1980, duration=2150, high=3.8, gap=False):
    yield ",".join(RAW) + "\n"
    for i in range(5800):
        if gap and 600 < i < 621:
            continue

        def rise(at, width, top, i=i):
            return top * max(0, min(1, (i - at) / width))

        yield (
            ",".join(
                map(
                    str,
                    [
                        i,
                        0 if i < 120 else high,
                        rise(180, raw, 2.55),
                        rise(1090, 20, 1.85),
                        rise(on, 20, 3.3),
                        rise(start, duration, 2.55),
                    ],
                )
            )
            + "\n"
        )


class P2DX5R(unittest.TestCase):
    def test_measurements(self):
        self.assertEqual(cold(fake())["result"], "WITHIN_RECORDED_LIMITS")
        for kw in (
            {"C147_pF": "1000"},
            {"R173_kohm": "71.5"},
            {"population": "P2C-X6S"},
            {"TP7_2V694_ms": "nan"},
        ):
            with self.assertRaises(ValueError):
                cold(fake(**kw))
        for kw in (
            {"TP9_90_ms": "6.27"},
            {"C18_90_ms": "10.53"},
            {"TP39_800mV_ms": "12.02"},
            {"R7_peak_mA": "501"},
            {"TP35_400mV_ms": "1.99"},
        ):
            self.assertEqual(cold(fake(**kw))["result"], "HOLD", kw)
        for kw in ({"TP7_2V694_ms": "3"}, {"R177_1_1V4_ms": "4.1"}, {"R178_1_505mV_ms": ""}):
            self.assertEqual(cold(fake(**kw))["result"], "REVIEW")

    def test_synchronized(self):
        ok = handoff(trace(), **CAL)
        self.assertEqual(ok["result"], "WITHIN_SAMPLED_GROUP", ok)
        self.assertFalse(ok["release"])
        self.assertLess(ok["joint_upper_mA"], 41.93)
        for kw in (
            {"raw": 580},
            {"high": 4.96},
            {"start": 1850},
            {"on": 1400},
            {"duration": 1200},
            {"high": -0.12},
        ):
            self.assertEqual(handoff(trace(**kw), **CAL)["result"], "HOLD", kw)
        self.assertEqual(handoff(trace(gap=True), **CAL)["result"], "REVIEW")
        joint = handoff(trace(start=2100, on=2050, raw=2030, duration=1580), **CAL)
        self.assertGreater(joint["joint_upper_mA"], 41.93)
        self.assertIn("Joint charge outside plan", joint["review"])
        with self.assertRaises(ValueError):
            handoff(io.StringIO(",".join(RAW) + "\n0,nan,0,0,0,0\n"), **CAL)

    def test_packaged(self):
        with ZipFile(ARCHIVE) as z, tempfile.TemporaryDirectory() as tmp:
            for name in z.namelist():
                if name.startswith((BASE, "Hardware/Card/", "review/3d/")):
                    z.extract(name, Path(tmp) / "src")
            src = Path(tmp) / "src" / BASE
            out = Path(tmp) / "trial"
            cmd = [sys.executable, str(src / "p2d_x5r.py"), str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            for k in SITES:
                raw = (out / k).read_bytes()
                self.assertEqual(raw, population(k, z.read(k)))
                with self.assertRaises(ValueError):
                    population(k, raw)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual((src / "p2d_x5r.py").read_bytes(), Path("scripts/p2d_x5r.py").read_bytes())
            checks = src / "Checks"
            cmd = [sys.executable, str(checks / "measure_p2d_x5r.py")]
            for mode, fields in (("cold", COLUMNS), ("handoff", RAW), ("restart", RESTART)):
                path = checks / f"P2D-X5R-{mode}.csv"
                self.assertEqual(path.read_text().splitlines(), [",".join(fields)])
                if mode == "cold":
                    with path.open("a", newline="") as f:
                        csv.DictWriter(f, fieldnames=fields).writerow(fake())
                    res = subprocess.run([*cmd, mode, str(path)], check=True, capture_output=True)
                    self.assertFalse(json.loads(res.stdout)[0]["release"])
                else:
                    wave = trace() if mode == "handoff" else synth()
                    next(wave)
                    with path.open("a", newline="") as f:
                        f.writelines(wave)
                    args = [item for k, v in CAL.items() for item in ("--" + k.replace("_", "-"), str(v))]
                    res = subprocess.run([*cmd, mode, str(path), *args], capture_output=True)
                    r = json.loads(res.stdout)[0]
                    self.assertEqual(r["population"], "P2D-X5R")
                    self.assertEqual(r["fixture"], "B1.14-M")
                    self.assertEqual(res.returncode, 0 if mode == "handoff" else 2, r)
            inspect = runpy.run_path(str(checks / "restart_x5r.py"))["inspect"]
            with self.assertRaises(ValueError):
                inspect(synth(), **CAL)

    def test_exports(self):
        with ZipFile(ARCHIVE) as z:
            data = json.loads(z.read(BASE + "Checks/results.json"))
            self.assertFalse(data["release"] or data["measured"])
            cad = data["CAD"]
            self.assertEqual(
                [cad[k] for k in ("erc", "drc", "extra_drc", "unconnected", "parity")], [0] * 5
            )
            self.assertEqual(len(cad["matching_CAM"]), 17)
            self.assertEqual(cad["readback"]["ipc_contacts"], 2004)
            self.assertEqual([cad["readback"][key] for key in ("opens", "shorts", "islands")], [0, 0, 0])
            self.assertEqual(cad["readback"]["U1"], {"F_Cu": 381, "F_Mask": 381, "F_Paste": 381})
            self.assertEqual(len(cad["readback"]["distinct"]), 6)
            self.assertEqual(set(cad["lands"]), set(PARTS))
            self.assertEqual(data["timing"]["same_charge_current"]["example"]["limit_B"], 168911)
            self.assertGreater(data["timing"]["same_charge_current"]["stretched_5pct_DONE_ms"], 100)
            self.assertLess(data["timing"]["same_charge_current"]["example"]["example_ms"], 100)
            self.assertLess(data["current"]["trial"]["R7_upper_mA"], 500)
            self.assertGreater(min(data["current"]["trial"]["overlap_mA"].values()), 500)
            for k in ("U4", "U5", "C23", "C24", "VIN_each"):
                self.assertGreater(data["capacitance"][k]["0"]["margin_uF"], 0)
            for name, fid in [("BOM", "Reference"), ("CPL", "Ref")]:

                def rows(k, z=z, fid=fid):
                    return {q[fid]: q for q in csv.DictReader(io.StringIO(z.read(k).decode("utf-8-sig")))}

                a = rows(f"Assembly/P2D-{name}.csv")
                b = rows(BASE + f"P2D-X5R-{name}.csv")
                self.assertEqual(a.keys(), b.keys())
                self.assertEqual(len(a), 296)
                self.assertEqual({r for r in a if a[r] != b[r]}, set(PARTS))
                for ref, part in PARTS.items():
                    self.assertEqual(b[ref]["Val" if name == "CPL" else "Value"], SPECS[part][0])
                    if name == "CPL":
                        self.assertEqual(dict(a[ref], Val=b[ref]["Val"]), b[ref])
                    else:
                        self.assertEqual(b[ref]["MPN"], part)

    def test_height(self):
        for f in (ARCHIVE, ROOT / "A3-NTC-RAMP-R4-P2.zip"):
            with ZipFile(f) as z:
                for name in z.namelist():
                    if not name.endswith("net.xml"):
                        continue
                    root = ElementTree.fromstring(z.read(name))
                    h = [
                        float(q.text)
                        for q in root.findall("./components/comp[@ref='C24']/fields/field")
                        if q.attrib["name"].startswith("HeightMax")
                    ]
                    self.assertEqual(h, [0.95] if name.startswith(BASE) else [1.0])
