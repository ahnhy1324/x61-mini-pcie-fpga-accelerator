"""Extract E.1 rail drops for the small-run divider comparison (KiCad 9 Python)."""

import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew
from check_a3_ntc_west_dc import solve_sheet
from check_card_core_monitor_connectivity import read_netlist
from extract_a3_ntc_aux import pins
from extract_p2d_core import collect

CARD = Path("review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip")


def dc_ports(card=CARD):
    with ZipFile(card) as z, TemporaryDirectory() as tmp:
        path = Path(z.extract("Hardware/Card/x61_accel.kicad_pcb", tmp))
        z.extract("Hardware/Card/x61_accel.kicad_pro", tmp)
        b = pcbnew.LoadBoard(str(path))
        nets, _ = read_netlist(BytesIO(z.read("Checks/net.xml")))
        data = {}
        for net, src, dst, tap in [
            ("RAW_2V5", "L3.2", "R11.1 U46.1 U46.2 U46.3", ""),
            ("RAMP_2V5", "U46.6 U46.7 U46.8", "FB1.1 FB2.1", ""),
            ("AUX_2V5", "FB1.2", "C23.1 C35.1 C40.1 C73.1 C76.1", "NT4.1"),
            ("SERDES_2V5", "FB2.2", "C24.1 C82.1 C83.1", "NT7.1"),
            ("IO_1V8", "L1.2", "R6.1 U7.1 U9.5", "NT1.1"),
            (
                "GND",
                "J1.4",
                "U3.4 U4.4 U5.4 U43.6 U20.12 U20.21 R10.2 R7.2 R138.2 R12.2 R180.2 "
                "C23.2 C35.2 C40.2 C73.2 C76.2 C24.2 C82.2 C83.2 R101.2 R103.2 R105.2 R109.2 R111.2 R107.2 R113.2 R181.2 R182.2 U7.2 U9.2",
                "",
            ),
        ]:
            if tap or net == "GND":
                dst += " " + " ".join(sorted("U1." + p for r, p in nets[net] if r == "U1"))
            if net == "GND":
                dst += " " + " ".join(sorted("J1." + p for r, p in nets[net] if r == "J1" and p != "4"))
            if tap:
                tie, pin = tap.split(".")
                pick = {"NT1": "P9", "NT4": "P15", "NT7": "V11"}[tie]
                pad = b.FindFootprintByReference(tie).FindPadByNumber(pin)
                assert pad.GetNetname() == net
                assert (
                    pad.GetPosition()
                    == b.FindFootprintByReference("U1").FindPadByNumber(pick).GetPosition()
                )
            for name, area in (("coarse", 0.06), ("fine", 0.025)):
                print(net, name, flush=True)
                m = solve_sheet(
                    b,
                    path,
                    net,
                    pins(src),
                    pins(dst.strip()),
                    area,
                    boundary_tol_mm=(0.002 if name == "coarse" else 0.001) if net == "GND" else 0,
                )
                assert m["residual"] < 1e-6
                data.setdefault(net, {})[name] = dict(
                    source=src,
                    targets=dst.split(),
                    mOhm=m["matrix"].round(7).tolist(),
                    tap={"NT1.1": "U1.P9", "NT4.1": "U1.P15", "NT7.1": "U1.V11"}.get(tap),
                    residual=m["residual"],
                )
        return data


if __name__ == "__main__":
    target = Path("docs/data/p2e-precision-ports.json")
    target.write_text(json.dumps(collect(CARD) | dc_ports(), separators=(",", ":")) + "\n", encoding="utf8")
