"""B1.14 / P2D interrupted start and archive regression tests."""

import runpy
import tempfile
import unittest
from zipfile import ZipFile

from check_b1_14_package import JIG, audit
from test_a3_p2d import CAL, synth


class Fixture(unittest.TestCase):
    def test_assembly_and_CAM(self):
        self.assertEqual(len(audit()["dc"]["B1.14"]), 5)

    def test_cutoff_and_gap(self):
        with ZipFile(JIG) as z, tempfile.TemporaryDirectory() as tmp:
            namespace = runpy.run_path(z.extract("Verification/check_b1_14_restart.py", tmp))
        inspect = namespace["inspect"]
        partial = inspect(synth(), **CAL)
        self.assertEqual(partial["fixture"], "B1.14")
        self.assertEqual(partial["result"], "REVIEW")
        self.assertFalse(partial["release"])
        self.assertEqual(inspect(synth(high="5.2"), **CAL)["result"], "HOLD")
