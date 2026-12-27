"""Exercise one alternate U43 RT fit without modifying the default KiCad or production files."""

import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from check_card_core_monitor_connectivity import read_netlist

BASE = "GRM1555C1H221FA01D"
ALT = "GRT1555C1H471FA02D"


def rt_range(pf):
    term = pf / 1500
    m = 0.01 + 60 * 30e-6
    return 12 * term * (1 - m), math.ceil(100 * 24 * term * (1 + m)) / 100


def scenarios(power):
    """Sensitivity only. Scale ADI's 1500 pF test points just as in the baseline model."""
    start = power["startup"]["timer"]
    assert math.isclose(start["AUX_EN_ms"] - start["CORE_EN_ms"] - (0.25 + 1 / 0.95), 3.57)
    table = []
    for pf in [470, 220]:
        lower, upper = rt_range(pf)
        saved = 3.57 - upper
        bench = power["B1_12"]
        for mpn, trial in bench["C173_trials"].items():
            currents = bench["per_mesh_mm2"]["0.02"]["C173_trials"][mpn]
            result = {key: values["end_example_ms"] - saved for key, values in trial["completion"].items()}
            table.append(
                {
                    "C144_pF": pf,
                    "C173_nF": trial["C173_nF"],
                    "rt_low_ms": lower,
                    "rt_nom_ms": pf / 83,
                    "rt_high_ms": upper,
                    "earlier_ms": saved,
                    "completion_ms": result,
                    "margin_100_ms": 100 - result["delay_x2"],
                    "fast_300_mA": currents["fast_70_mA"],
                    "fast_310_mA": currents["fast_70_core310_mA"],
                }
            )
    assert len(table) == 6
    return table


def commands(raw):
    return [
        r
        for r in raw.splitlines()
        if not r.startswith(
            (b"G04 Created by", b"%TF.CreationDate,", b"; DRILL file ", b"; #@! TF.CreationDate,")
        )
    ]


def verify(root, files, power, cli):
    from stage_a3_ntc_c24 import check, generate

    with TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp) / "Hardware/Card"
        for key, data in files.items():
            if not key.startswith("Hardware/Card/"):
                continue
            path = Path(tmp) / key
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.name in ("power_sense_analog.kicad_sch", "x61_accel.kicad_pcb"):
                assert data.count(BASE.encode()) == 2 and data.count(b"220p C0G 1%") == 1
                data = (
                    data.replace(BASE.encode(), ALT.encode())
                    .replace(b"2543940", b"16033935")
                    .replace(b"220p C0G 1%", b"470p C0G 1%")
                )
            path.write_bytes(data)
        board = work / "x61_accel.kicad_pcb"
        check(board, cli)
        generate(board, cli)
        before, a = read_netlist(io.BytesIO(files["Checks/net.xml"]))
        after, b = read_netlist(work / "net.xml")
        assert before == after and len(after) == 434
        assert after["CT_CORE_GROUP"] == {("C144", "1"), ("U43", "7")}
        assert {("U43", "5"), ("U22", "5"), ("TP37", "1")} <= after["CORE_GROUP_OK"]
        assert a.keys() == b.keys() and {r for r in a if a[r] != b[r]} == {"C144"}
        assert a["C144"][2] == BASE and b["C144"] == ("470p C0G 1%", a["C144"][1], ALT)

        def cpl(raw):
            return {
                r["Ref"]: r
                for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
                if r["Ref"] not in ("J1", "J2")
            }

        old = cpl(files["Assembly/RAMP-CPL.csv"])
        new = cpl((work / "positions.csv").read_bytes())
        assert (
            old["C144"]["Side"] == "bottom"
            and float(old["C144"]["PosX"]) == 127.2
            and float(old["C144"]["PosY"]) == -98.515
        )
        assert len(old) == 294 and new == {**old, "C144": dict(old["C144"], Val="470p C0G 1%")}
        cam = [k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl"))]
        assert len(cam) == 17
        for k in cam:
            assert commands(files[k]) == commands((work / k).read_bytes()), k
        return {
            "scope": "Evaluation only. Never load this as a BOM. Model uses 1.5 nF RT scaling and a 2.56 V switch extrapolation. No measured timing or settling data.",
            "C144_default": BASE,
            "C144_trial": ALT,
            "position": old["C144"],
            "matching_nets": len(after),
            "matching_positions": len(old),
            "matching_CAM": sorted(cam),
            "erc": 0,
            "drc": 0,
            "parity": 0,
            "unconnected": 0,
            "scenarios": scenarios(power),
        }
