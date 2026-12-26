"""U2 precharge sensitivity and same-land comparison, separate from C144/R173 trials."""

import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from check_a3_ntc_rt import commands
from check_card_core_monitor_connectivity import read_netlist

DEFAULT = "GRM1555C1H681JA01D"
OPTION = "GRM1555C1H102GA01D"


def exposure(nets, parts, power, budget):
    from check_a3_ntc_inrush import cap_uF
    from check_a3_ntc_slot import AUXILIARY, B1_LOCAL, DIVIDER, LED, MUX_IQ

    assert nets["/power/U2_DVDT"] == {("C167", "1"), ("U2", "7")}
    assert {("TP7", "1"), ("U2", "6")} <= nets["VIN_PROTECTED"] and ("C167", "2") in nets["GND"]
    assert parts["U2"][2] == "TPS259470ARPWR" and parts["C167"][2] == DEFAULT and parts["C147"][2] == OPTION
    bank = {
        r: cap_uF(parts[r][0])
        for r, p in sorted(nets["VIN_PROTECTED"])
        if r.startswith("C") and p == "1" and (r, "2") in nets["GND"]
    }
    load = round(sum(bank.values()), 5)
    assert load == 76.72 and len(bank) == 10
    reserved = 1000 * (B1_LOCAL + MUX_IQ + DIVIDER + LED + AUXILIARY + 0.05)
    max_slope = (500 - reserved) / (load * 1.2)
    timer = power["startup"]["timer"]
    reference = timer["NT8_cross_ms"] - timer["U2_begin_ms"]
    threshold = reference * 2000 / 680
    assert 2.83 < threshold < 2.85
    quad = next(r for r in budget["rows"] if r["MHz"] == 62)
    trials = []
    for ref, tol in (("C167", 0.05), ("C147", 0.02)):
        c = round(cap_uF(parts[ref][0]) * 1e6)
        tol += 65 * 30e-6
        fast = 2000 / (c * (1 - tol))
        slow = 2000 / (c * (1 + tol)) * 0.81 / 2.21
        high = fast * 3.82 / 2.21
        shift = threshold / slow - reference
        tail = (3.3835 - 2.69386) / slow
        assert tail < timer["CT2"]["charge_ms"][0]
        end = quad["finish_ms"]["delay_x2"] + shift
        trials.append(
            {
                "MPN": parts[ref][2],
                "pF": c,
                "C_min_pF": c * (1 - tol),
                "C_max_pF": c * (1 + tol),
                "Eq4_mA_at_Cmin": fast * 1.2 * load + reserved,
                "fast_sensitivity_mA": high * 1.2 * load + reserved,
                "fast_V_ms": high,
                "slow_V_ms": slow,
                "nominal_to_NT8_ms": threshold * c / 2000,
                "slow_to_NT8_ms": threshold / slow,
                "slow_tail_ms": tail,
                "extra_slow_ms": shift,
                "slow_finish_ms": end,
                "aligned_rig_room_ms": budget["aligned_min_ms"] - end,
                "max_Mbit_100": quad["max_Mbit_100"] - shift * quad["slow_MHz"] * 4 / 1000,
            }
        )
    return {
        "caps_uF": bank,
        "bank_uF": load,
        "reserve_mA": reserved,
        "slope_limit_V_ms": max_slope,
        "min_TP7_10_90_us": math.ceil(0.8 * 3.18 * 1000 / max_slope),
        "trials": trials,
        "scope": "B1.12 cold start only. TPS25947 Eq 4 scaled by dVdt current ratios at 12 V as a sensitivity only. Independent fast/slow cases, +20% load, 50 mA pre-enable allowance. Excludes simultaneous ramps, JP1 and U33 spikes, prebias, restart, nonlinear slew and parasitics. No measured results.",
    }


def verify(root, files, power, budget, cli):
    from stage_a3_ntc_c24 import check, generate

    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    report = exposure(nets, parts, power, budget)

    def cpl(raw):
        return {
            r["Ref"]: r
            for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            if r["Ref"] not in ("J1", "J2")
        }

    old = cpl(files["Assembly/RAMP-CPL.csv"])
    with TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp) / "Hardware/Card"
        for key, data in files.items():
            if not key.startswith("Hardware/Card/"):
                continue
            path = Path(tmp) / key
            path.parent.mkdir(exist_ok=True, parents=True)
            if path.name in ("power.kicad_sch", "x61_accel.kicad_pcb"):
                assert data.count(DEFAULT.encode()) == data.count(b"680p 50V C0G 5%") == 1
                data = data.replace(DEFAULT.encode(), OPTION.encode()).replace(
                    b"680p 50V C0G 5%", b"1n 50V C0G 2%"
                )
            path.write_bytes(data)
        board = work / "x61_accel.kicad_pcb"
        check(board, cli)
        generate(board, cli)
        other, parts2 = read_netlist(work / "net.xml")
        assert nets == other and len(nets) == 433
        assert parts2 == {**parts, "C167": ("1n 50V C0G 2%", parts["C167"][1], OPTION)}
        assert len(old) == 294 and cpl((work / "positions.csv").read_bytes()) == {
            **old,
            "C167": dict(old["C167"], Val="1n 50V C0G 2%"),
        }
        cam = [k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl"))]
        assert len(cam) == 17
        for k in cam:
            assert commands(files[k]) == commands((work / k).read_bytes()), k
    return {
        **report,
        "matching_CAM": sorted(cam),
        "matching_positions": len(old),
        "matching_nets": len(nets),
        "C167": old["C167"],
        "erc": 0,
        "drc": 0,
        "parity": 0,
        "unconnected": 0,
    }
