"""Electrical cross-checks on the published E.1h data, or on an unpacked design in Checks."""

import csv
import io
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


class E1Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if HERE.name == "Checks":

            def read(name):
                return (HERE.parent / name).read_bytes()
        else:
            z = ZipFile(HERE.parent / "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip")
            cls.addClassCleanup(z.close)
            read = z.read
        cls.file = staticmethod(read)
        xml = ET.fromstring(read("Checks/net.xml"))
        cls.nodes = {
            n.get("name"): {p.get("ref") + "." + p.get("pin") for p in n.findall("node")}
            for n in xml.findall("./nets/net")
        }

        def records(name):
            return list(csv.DictReader(io.StringIO(read("Assembly/" + name + ".csv").decode("utf-8-sig"))))

        cls.bom = {r["Reference"]: r for r in records("P2E-BOM")}
        cls.cpl = {r["Ref"]: r for r in records("P2E-CPL")}
        cls.dnp = {r["Ref"] for r in records("Excluded") if r["DNP"] == "True"}

    def paths(self, expected, exact=True):
        for net, pins in expected.items():
            with self.subTest(net=net):
                if exact:
                    self.assertEqual(self.nodes[net], set(pins.split()))
                else:
                    self.assertFalse(set(pins.split()) - self.nodes[net])

    def test_card(self):
        self.assertEqual(len(self.nodes), 438)
        pins = [p for group in self.nodes.values() for p in group]
        self.assertEqual(len(pins), len(set(pins)))
        self.assertEqual(len(self.cpl), 300)
        self.assertEqual(self.bom.keys(), self.cpl.keys())
        self.assertEqual(self.dnp, {"R1", "R2", "C166"})
        self.assertFalse(self.dnp & self.cpl.keys())
        for k, r in self.bom.items():
            self.assertEqual(r["Value"], self.cpl[k]["Val"])
        erc = json.loads(self.file("Checks/erc.json"))["sheets"]
        self.assertEqual(len(erc), 18)
        self.assertFalse(any(r["violations"] for r in erc))
        for name in ("drc", "extra-drc"):
            r = json.loads(self.file("Checks/" + name + ".json"))
            for k in ("violations", "unconnected_items", "schematic_parity"):
                self.assertFalse(r[k])

    def test_mux_usb_and_clock(self):
        self.paths(
            {
                "J2_TCK": "J2.3 U16.16",
                "J2_TMS": "J2.4 U16.3",
                "J2_TDI": "J2.5 U16.9",
                "J2_TDO": "J2.6 U16.12",
                "JTAG_TCK": "R27.2 U1.T5 U16.2",
                "JTAG_TMS": "R29.2 U1.U5 U16.5",
                "JTAG_TDI": "R28.2 U1.R5 U16.7",
                "JTAG_TDO": "R30.2 R59.1 U1.V4",
                "JTAG_TDO_MUX": "R59.2 U16.10",
                "JTAG_ISOLATE_N": "R61.2 U16.13 U19.4",
                "USB_DM": "R45.2 U11.6",
                "USB_DM_PORT": "J3.A7 J3.B7 D4.2 D4.9 R45.1",
                "USB_CC_HIGH_N": "R41.2 TP14.1 U12.7 U30.1",
                "USB_CC_OUT2": "R42.2 TP15.1 U12.8",
                "USB_PWREN_N": "R55.2 TP16.1 U30.6 U41.4",
                "USB_MAIN_EN": "R130.1 TP30.1 U30.4 U31.4",
                "USB_VPHY3V3": "C100.1 FB20.2 U11.3",
                "USB_VPLL3V3": "C101.1 FB21.2 U11.8",
                "USB_JTAG_OE_N": "R60.2 TP19.1 U15.7 U18.4",
                "FT_TDO": "U11.15 U15.9",
                "/REFCLK_P": "J1.13 R1.1 C3.1",
                "/REFCLK_N": "J1.11 R2.1 C4.1",
                "/CLK_AC_P": "C3.2 U1.Y11",
                "/CLK_AC_N": "C4.2 U1.Y12",
            }
        )
        self.paths(
            {
                "USB_VBUS_5V": "TP12.1 J3.A4 J3.B4 J3.A9 J3.B9",
                "USB_BRIDGE_5V": "C94.1 U11.40",
                "USB_AUX3V3": "U13.1 U15.13 C110.1 TP13.1 U30.3",
                "USB_FT3V3": "C96.1 U11.12 U11.24 U11.39 U11.46 FB20.1 FB21.1",
                "IO_1V8": "U15.14 R60.1 U1.P9 U1.P10",
                "GND": "R1.2 R2.2",
            },
            False,
        )

    def test_rails_and_probes(self):
        self.paths(
            {
                "CT_CORE_GROUP": "U43.7 C144.1",
                "CT_VIN_MONITOR": "U20.4 C147.1 C166.1",
                "CT_U8_RESET": "U8.3 C152.1",
                "/filters/CT_AUX_PG": "C172.1 U47.5",
                "/filters/AUX_CT": "C173.1 U46.9 R184.1",
                "CORE_GROUP_OK": "TP37.1 R118.2 U22.5 U43.5",
                "INPUT_OK": "TP35.1 U20.16 U44.4 U4.1 U22.1 R116.2",
                "IO_OK": "TP36.1 U20.15 U22.2 R117.2",
                "/filters/AUX_GATE": "U47.4 U46.10 TP39.1",
                "AUX_GROUP_OK": "U20.17 U20.18 TP38.1 R119.2 U22.10",
                "/power/ILIM": "R13.1 U2.9",
                "USB_ILIM": "R131.1 U31.2",
                "INPUT_FAULT_N": "TP6.1 R15.2 U2.4",
            }
        )
        self.paths(
            {
                "GND": "U43.3 C147.2 C144.2",
                "VIN_PROTECTED": "U43.4 R118.1",
                "SELECTED_3V3": "R15.1",
                "CORE_1V1": "TP8.1 FB3.1 FB4.1 FB5.1",
                "SERDES_1V1": "FB3.2 U1.T6 U1.U6",
                "RX_1V1": "FB4.2 U1.T8",
                "TX_1V1": "FB5.2 U1.T10 U1.T7",
                "RAW_2V5": "C18.1 U46.1",
                "RAMP_2V5": "TP10.1 FB1.1 FB2.1",
                "AUX_2V5": "C23.1 FB1.2",
                "SERDES_2V5": "FB2.2 U1.V10 U1.V11",
                "ALL_RAILS_OK": "TP5.1 U22.8 U8.4 U18.6",
            },
            False,
        )
        for r, v in {
            "C100": "100n",
            "C101": "100n",
            "C94": "4.7u",
            "C96": "4.7u",
            "C144": "100p",
            "C147": "1n",
            "C152": "130p",
            "C172": "220p",
            "C173": "8.2n",
            "R13": "3.92k",
            "R131": "30.1k",
            "R118": "100k",
            "R173": "57.6k",
            "R174": "10k",
        }.items():
            self.assertEqual(self.bom[r]["Value"].split()[0], v, r)
        for r, mpn in {
            "U2": "TPS259470ARPWR",
            "FB1": "MPZ1608Y600BTD25",
            "FB2": "MPZ1608S121ATDH5",
            "C173": "GRM1555C1H822GE01D",
            "U31": "TPS2553DRVT",
            "U43": "LTC2962HUD#PBF",
            "U15": "SN74AXC4T774RSVR",
            "U12": "TUSB320LAIRWBR",
        }.items():
            self.assertEqual(self.bom[r]["MPN"], mpn, r)

    def test_trial_limits(self):
        info = json.loads(self.file("Checks/P2E-timers.json"))
        self.assertFalse(info["measured"] or info["release"])
        for sheet in ("x61_accel", "power", "power_sense_main", "power_sense_analog", "filters"):
            content = self.file(f"Hardware/Card/{sheet}.kicad_sch")
            self.assertIn(b"Artwork E.1h / S2", content)
        self.assertEqual(set(info["qualification"]), {"rt68", "ct910", "rt68_ct910"})
        for key, p in info["profiles"].items():
            self.assertGreater(p["thermal_by_residual_us"]["0.1"], 0)
            self.assertLess(p["DONE_3p5_U46_extra5_ms"], 100)
            self.assertLess(p["timing"]["cold"]["5"]["DONE_ms"], 100)
            self.assertGreater(p["timing"]["cold"]["10"]["DONE_ms"], 100)
            for row in p["timing"]["cold"].values():
                cap = row["bytes_below_100ms"]

                def end(n):
                    return row["TP1_ms"] + 33 + 1.105 + n / 7760

                self.assertLess(end(cap), 100)
                self.assertGreaterEqual(end(cap + 1), 100)
                self.assertAlmostEqual(row["DONE_ms"], end(163840))
            if key != "default":
                self.assertLess(p["timing"]["cold"]["3.5"]["DONE_ms"], 100)
        self.assertLess(info["profiles"]["ct910"]["thermal_by_residual_us"]["0.25"], 0)
        self.assertLess(info["excluded_820"]["thermal_by_residual_us"]["0.15"], 0)


if __name__ == "__main__":
    unittest.main()
