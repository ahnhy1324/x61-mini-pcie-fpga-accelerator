"""U2 precharge sensitivity and same-land comparison, separate from C144/R173 trials."""

import csv
import io
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from a3_config_transfer import MEGABITS
from check_a3_ntc_rt import commands
from check_card_core_monitor_connectivity import read_netlist

LEGACY = "GRM1555C1H681JA01D"
DEFAULT = "GRM1555C1H821GA01D"
OPTION = "GRM1555C1H102GA01D"


def inputs(nets, parts):
    """Only capacitors shunted to ground. R7 sees both boards, including U33 input."""
    from check_a3_ntc_inrush import cap_uF

    with ZipFile("review/b1-cem-release-timer/B1.12-MINI-DELAY.zip") as rig:
        bn, bp = read_netlist(io.BytesIO(rig.read("Verification/net.xml")))
    assert {("JP1", "2"), ("R7", "1"), ("TP8", "1")} in bn.values()
    assert ("JP1", "1") in bn["GND"] and {("R7", "2"), ("TP9", "1")} <= bn["M_3V3"]
    for n, rail, ref in [(bn, "M_3V3", "JM1"), (nets, "SLOT_3V3", "J1")]:
        assert {p for r, p in n[rail] if r == ref} == {"2", "24", "39", "41", "52"}
    assert parts["U33"][2] == "TPS2117DRLR" and ("U33", "3") in nets["SLOT_3V3"]
    assert {("U33", "2"), ("TP33", "1"), ("U2", "1"), ("U2", "5")} <= nets["SELECTED_3V3"]

    def caps(n, p, rail):
        bank = {}
        for ref, pin in sorted(n[rail]):
            if ref.startswith("C"):
                assert pin == "1" and (ref, "2") in n["GND"]
                bank[ref] = cap_uF(p[ref][0])
        return bank

    rig = caps(bn, bp, "M_3V3")
    slot = caps(nets, parts, "SLOT_3V3")
    mux = caps(nets, parts, "SELECTED_3V3")
    assert rig == {"C1": 1, **dict.fromkeys(["C6", "C8", "C11", "C31"], 0.1)}
    assert slot == {"C134": 2.2, "C5": 0.1} and mux == {"C136": 1, "C19": 1, "C168": 0.22, "C174": 0.1}
    direct = 1.2 * (sum(rig.values()) + sum(slot.values()))
    selected = 1.2 * sum(mux.values())
    return {
        "B1_M_3V3_uF": rig,
        "A3_SLOT_uF": slot,
        "A3_SELECTED_uF": mux,
        "direct_plus20_uF": direct,
        "selected_plus20_uF": selected,
        "input_screen_us": {"JP1": 500, "TP33": 650},
        "JP1_500us_mA": direct * 0.8 * 3.3835 * 1000 / 500,
        "TP33_650us_mA": selected * 0.8 * 3.3835 * 1000 / 650,
    }


def exposure(nets, parts, power, budget):
    from check_a3_ntc_inrush import cap_uF
    from check_a3_ntc_slot import AUXILIARY, DIVIDER, LED, MUX_IQ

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
    # The B1.12 host includes U23 and has four local loads, unlike the earlier B1.
    local = power["B1_12"]["conditions"]["local_mA"]
    assert local == 6 and parts["U47"][2] == "TPS3895ADRYR"
    reserved = local + 1000 * (MUX_IQ + DIVIDER + LED + AUXILIARY + 0.05 + 12e-6)
    max_slope = (500 - reserved) / (load * 1.2)
    timer = power["startup"]["timer"]
    reference = timer["NT8_cross_ms"] - timer["U2_begin_ms"]
    assert timer["dvdt_pf"] == 820 and parts["C167"][0] == "820p 50V C0G 2%"
    threshold = reference * 2000 / timer["dvdt_pf"]
    assert 2.83 < threshold < 2.85
    quad = next(r for r in budget["rows"] if r["MHz"] == 62)
    trials = []
    bus = inputs(nets, parts)
    post_rail = timer["TP1_ms"] - timer["AUX_EN_ms"] - (0.25 + 1 / 0.95)
    rise = power["timing"]["completion"]["delay_x2"]["rise_ms"]
    transfer = budget["extra_ms"] + quad["payload_ms"]
    assert 4 < post_rail < 5
    for c, mpn, tol in ((680, LEGACY, 0.05), (820, DEFAULT, 0.02), (1000, OPTION, 0.02)):
        tol += 65 * 30e-6
        fast = 2000 / (c * (1 - tol))
        slow = 2000 / (c * (1 + tol)) * 0.81 / 2.21
        high = fast * 3.82 / 2.21
        shift = threshold / slow - reference
        tail = (3.3835 - 2.69386) / slow
        assert tail < timer["CT2"]["charge_ms"][0]
        end = quad["finish_ms"]["delay_x2"] + shift
        # TP1-last-rail gap. No assumption of overlap for the main decision.
        program = end - transfer - 33
        full = program - post_rail
        por = full - (1 - 2.2 / 2.375) * rise / 0.8
        stress = high * 1.2 * load + reserved
        room = 500 - stress - bus["TP33_650us_mA"]
        trials.append(
            {
                "MPN": mpn,
                "selected": mpn == DEFAULT,
                "stacked_mA": stress + bus["TP33_650us_mA"] + bus["JP1_500us_mA"],
                "JP1_min_us_at_3V35": math.ceil(bus["direct_plus20_uF"] * 0.8 * 3.35 * 1000 / room)
                if room > 0
                else None,
                "program_ms": program,
                "last_full_ms": full,
                "por_2V20_ms": por,
                "overlap_full_ms": max(full + 33, program) + transfer,
                "overlap_2V20_ms": max(por + 33, program) + transfer,
                "serial_no_ebr_ms": end - (MEGABITS[1] - MEGABITS[0]) * 1000 / (quad["slow_MHz"] * 4),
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
        "inputs": bus,
        "post_rail_ms": post_rail,
        "caps_uF": bank,
        "bank_uF": load,
        "bench_local_mA": local,
        "reserve_mA": reserved,
        "slope_limit_V_ms": max_slope,
        "min_TP7_10_90_us": math.ceil(0.8 * 3.18 * 1000 / max_slope),
        "trials": trials,
        "scope": "B1.12 cold start only. TPS25947 Eq 4 scaled by dVdt current ratios at 12 V as a sensitivity only. Independent fast/slow cases, +20% load, 50 mA pre-enable allowance. Stacked sensitivity adds JP1 500 us and TP33 650 us linear 10-90% at 3.3835 V. POR overlap illustrative only, assuming last AUX input follows TP10 to 2.375 V and no extra PROGRAM_N reinitialization. Does not include startup commands beyond model, Detect, prebias, restart, nonlinear slew or parasitics. No measured results.",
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
    for mpn, val in [(LEGACY, "680p 50V C0G 5%"), (OPTION, "1n 50V C0G 2%")]:
        with TemporaryDirectory(dir=root) as tmp:
            work = Path(tmp) / "Hardware/Card"
            for key, data in files.items():
                if not key.startswith("Hardware/Card/"):
                    continue
                path = Path(tmp) / key
                path.parent.mkdir(exist_ok=True, parents=True)
                if path.name in ("power.kicad_sch", "x61_accel.kicad_pcb"):
                    assert data.count(DEFAULT.encode()) == 2 and data.count(b"820p 50V C0G 2%") == 1
                    data = data.replace(DEFAULT.encode(), mpn.encode()).replace(
                        b"820p 50V C0G 2%", val.encode()
                    )
                    new_url = f"https://www.digikey.com/en/products/detail/murata-electronics/{mpn}/2544258".encode()
                    assert new_url in data
                    data = data.replace(
                        new_url, b"" if mpn == LEGACY else new_url.replace(b"2544258", b"4380474")
                    )
                path.write_bytes(data)
            board = work / "x61_accel.kicad_pcb"
            check(board, cli)
            generate(board, cli)
            other, parts2 = read_netlist(work / "net.xml")
            assert nets == other and len(nets) == 434
            assert parts2 == {**parts, "C167": (val, parts["C167"][1], mpn)}
            assert len(old) == 294 and cpl((work / "positions.csv").read_bytes()) == {
                **old,
                "C167": dict(old["C167"], Val=val),
            }
            cam = [k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl"))]
            assert len(cam) == 17
            for k in cam:
                assert commands(files[k]) == commands((work / k).read_bytes()), k
    return {
        **report,
        "checked_substitutions": [LEGACY, OPTION],
        "matching_CAM": sorted(cam),
        "matching_positions": len(old),
        "matching_nets": len(nets),
        "C167": old["C167"],
        "erc": 0,
        "drc": 0,
        "parity": 0,
        "unconnected": 0,
    }
