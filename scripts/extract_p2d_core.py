"""Extract native D.2 supply port resistances for the C25 comparison."""

import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import pcbnew
from check_a3_ntc_west_dc import solve_sheet
from check_card_core_monitor_connectivity import read_netlist
from extract_a3_ntc_aux import pins
from stage_b1_14 import CARD

PORTS = {
    "CORE_1V1": "C12.1 FB3.1 FB4.1 FB5.1 R102.1 R139.1",
    "SERDES_1V1": "FB3.2 C25.1 C77.1 C81.1 U1.U6 U1.T6",
    "RX_1V1": "FB4.2 C26.1 C79.1 U1.T8",
    "TX_1V1": "FB5.2 C27.1 C78.1 C80.1 C161.1 U1.T10 U1.T7",
}


def collect(card=CARD):
    with ZipFile(card) as z, TemporaryDirectory() as tmp:
        assert json.loads(z.read("Checks/CAM.json"))["artwork"] in ("D.2", "E.1")
        path = Path(z.extract("Hardware/Card/x61_accel.kicad_pcb", tmp))
        z.extract("Hardware/Card/x61_accel.kicad_pro", tmp)
        board = pcbnew.LoadBoard(str(path))
        output = {}
        nets, _ = read_netlist(BytesIO(z.read("Checks/net.xml")))
        for net, ports in PORTS.items():
            if net == "CORE_1V1":
                balls = sorted("U1." + pin for ref, pin in nets[net] if ref == "U1")
                assert len(balls) == 20
                ports += " " + " ".join(balls)
            probe = {"CORE_1V1": "", "SERDES_1V1": "NT3.1", "RX_1V1": "NT5.1", "TX_1V1": "NT6.1"}[net]
            src, rest = ports.split(" ", 1)
            r = output[net] = {}
            for label, area in (("coarse", 0.024), ("fine", 0.012)):
                print(net, area, flush=True)
                t = solve_sheet(board, path, net, pins(src), pins(rest), area, sense_pads=pins(probe))
                a = t["matrix"]
                assert np.max(abs(a - a.T)) < 1e-5 and np.min(np.linalg.eigvalsh(a)) > -1e-5
                r[label] = dict(
                    source=src,
                    targets=rest.split(),
                    mOhm=a.round(7).tolist(),
                    sense=t.get("sense_mOhm", {}),
                    area_mm2=area,
                    residual_A=t["residual"],
                    vertices=t["vertices"],
                )
                assert r[label]["residual_A"] < 1e-6
            r["delta_mOhm"] = abs(np.array(r["coarse"]["mOhm"]) - r["fine"]["mOhm"]).max()
            print("delta", r["delta_mOhm"], flush=True)
        return output


if __name__ == "__main__":
    import sys

    Path(sys.argv[1]).write_text(json.dumps(collect(), allow_nan=False, indent=2) + "\n", encoding="utf8")
