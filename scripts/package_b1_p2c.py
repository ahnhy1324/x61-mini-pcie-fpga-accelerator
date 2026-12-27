"""Verify B1.12 / P2C physical probe nets and generate their shared test plan."""

import csv
import io
import json
import math
import re
from pathlib import Path

import check_b1_p2c as capture
from check_card_core_monitor_connectivity import read_netlist

ROOT = Path(__file__).resolve().parents[1]
P2 = ROOT / "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip"
BENCH = ROOT / "review/b1-cem-release-timer/B1.12-MINI-DELAY.zip"
CHECKS = {
    "B1.12": {
        "M_3V3_IN": "R7.1 TP8.1",
        "M_3V3": "R7.2 TP9.1 R28.1 U6.3 U6.4 U23.5 U3.5 JM1.2 JM1.24 JM1.39 JM1.41 JM1.52 R32.1",
        "M_RAILS_OK": "R27.2 U6.5 U23.1",
        "M_RESET_READY": "R72.1 U23.6 U3.3",
        "M_PI_PERST_N": "R18.1 U3.1 JH1.16",
        "M_PWR_EN": "U3.6 TP1.1 JH1.13 R1.1",
        "M_PERST_N": "TP2.1 JM1.22 U3.4",
        "M_TIMER_SET": "U23.3 R69.1",
        "M_CLKREQ_N": "JM1.7 JH1.15",
        "M_DET_WAKE": "TP3.1 R2.2 R14.1",
    },
    "P2C": {
        "PERST_N": "J1.22 R5.1",
        "PERST_BIAS": "U7.4 R5.2 R183.2 R4.1",
        "GND": "R4.2 U7.2",
        "PERST_1V8_N": "U7.5 U1.R1",
        "PROGRAM_N": "TP1.1",
        "INIT_N": "TP2.1",
        "DONE": "TP3.1",
        "CLKREQ_N": "Q1.3 J1.7",
        "RAMP_2V5": "TP10.1",
        "SLOT_3V3": "J1.2 J1.24 J1.39 J1.41 J1.52",
    },
}
PROBES = {
    "B1.12": "R28.1 R27.2 R72.1 R18.1 TP1.1 TP2.1 TP3.1 TP8.1 TP9.1",
    "P2C": "R5.1 R5.2 R4.2 U7.4 U7.5 TP1.1 TP2.1 TP3.1 Q1.3 TP10.1",
}
CHECKS["B1.13"] = {**CHECKS["B1.12"], "M_RESET_READY": "R72.1 U23.6 U3.3 R69.2"}
PROBES["B1.13"] = PROBES["B1.12"] + " R69.2"
FLASH = re.compile(
    r"%TO.P,([^,]+),([^,*]+)(?:,[^*]*)?\*%\s*%TO.N,([^*]+)\*%\s*(?:D\d+\*\s*)?X(-?\d+)Y(-?\d+)D03\*"
)


CHECKS["B1.14"] = CHECKS["B1.13"]
PROBES["B1.14"] = PROBES["B1.13"]
CHECKS["P2D"] = {**CHECKS["P2C"], "AUX_CT": "R184.1 C173.1 U46.9", "GND": "R4.2 U7.2 R184.2 C173.2"}
PROBES["P2D"] = PROBES["P2C"] + " R184.1 R184.2"


def verify(a, name):
    bench = name in ("B1.12", "B1.13", "B1.14")
    nets, parts = read_netlist(io.BytesIO(a.read(("Verification" if bench else "Checks") + "/net.xml")))
    csvprefix = "Assembly/" if bench else "Assembly/P2D-" if name == "P2D" else "Assembly/P2-"

    def rows(k):
        return csv.DictReader(io.StringIO(a.read(csvprefix + k + ".csv").decode("utf-8-sig")))

    fitted = {r["Ref"] for r in rows("CPL")}
    bom = {r["References" if bench else "Reference"]: r["MPN"] for r in rows("BOM")}
    if len(fitted) != (133 if bench else 296 if name == "P2D" else 295) or set(bom) != fitted:
        raise ValueError(name + " BOM/CPL population")
    values = (
        {"R69": "165k", "R1": "100k", "R2": "3.6k", "R14": "6.8k", "R32": "10k", "U23": "LTC6994IS6-1"}
        if bench
        else {"C144": "100p", "C172": "220p", "R5": "301k", "U7": "TLV4041R5DBVR"}
    )
    if bench and "R30" in fitted:
        raise ValueError("Unexpected 1V5")
    if name == "P2D":
        values.update(R184="15M", R173="57.6k", C173="10n")
    if name in ("B1.13", "B1.14"):
        values.update(U23="LTC6995IS6-2", R69="158k", R71="18k", R29="1.01k", C12="220pF")
    for ref, value in values.items():
        if bom.get(ref) != parts[ref][2] or parts[ref][0].split()[0] != value:
            raise ValueError(name + " " + ref)
    selected = {}
    for net, nodes in CHECKS[name].items():
        pads = {tuple(n.split(".")) for n in nodes.split()}
        matches = [k for k, v in nets.items() if k.split("/")[-1] == net and pads <= set(v)]
        if len(matches) != 1:
            raise ValueError(name + " " + net)
        for ref, pin in pads:
            if not ref.startswith("TP") and ref != "J1" and ref not in fitted:
                raise ValueError("DNP " + ref)
            selected[ref + "." + pin] = net
    cu = a.read("CAM/" + ("pcie_interface_bench" if bench else "x61_accel") + "-F_Cu.gbr").decode()
    if "%FSLAX46Y46*%" not in cu or "%MOMM*%" not in cu:
        raise ValueError("Gerber units")
    result = {}
    for ref, pin, net, x, y in FLASH.findall(cu):
        key = ref + "." + pin
        if key not in PROBES[name].split():
            continue
        if selected[key] != net.split("/")[-1] or key in result:
            raise ValueError(name + " X2 net " + key)
        result[key] = {"net": selected[key], "xy_mm": [int(x) / 1e6, -int(y) / 1e6]}
    missing = set(PROBES[name].split()) - result.keys()
    if missing:
        raise ValueError(name + " missing flashes " + str(missing))
    return result


def timing(bj, d):
    t = bj["comparison"]["timing"]
    s = d["schedule"]
    cond = d["power"]["cases"]["bench_max_controlled"]
    slow = s["RT"]["100"]["stress"]
    limit = slow["clocks"]["19.4"]
    if (
        d["revision"] != "R4.10-P2C"
        or cond["source_V"] != capture.SUPPLY[0]
        or cond["min_rise_us"]["U46"] != capture.TP10_MIN_US
        or tuple(t["U23_delay_ms"]) != capture.DELAY
    ):
        raise ValueError("Revisit P2C and B1.12 screening limits")
    cost = slow["TP1_ms"] + 33 + s["initial_ms"] + s["reserve_ms"]
    rate = 19.4 * 1000 * 0.8 * 4 / 8
    done = cost + 163840 / rate
    if not math.isclose(done, limit["example_ms"]) or not math.isclose(
        cost + s["full_B"] / rate, limit["full_ms"]
    ):
        raise ValueError("Unexpected P2C budget")
    cases = {}
    for k, point in t["from_3p003V_by_ramp_mV_per_ms"].items():
        a, b = point["ready_ms"]
        cases[k] = {
            "ready_ms": [a, b],
            "done_margin_ms": a - done,
            "Pi_margin_ms": 200 - b - 20,
            "latest_R69_kohm": (180 - (b - capture.DELAY[1])) * 165 / capture.DELAY[1],
        }
    m = bj["mesh"]
    floor = {}
    for step, mesh in m["meshes"].items():
        v = mesh["sense_mOhm"]["R28.1"]
        ports = m["local_ports_A"]
        sense = max(v[:5]) * (0.5 - sum(ports)) + sum(x * i for x, i in zip(v[5:], ports, strict=True))
        loss = (m["shunt_ohm"] + (mesh["JP1_to_R7_mOhm"] + m["ground_budget_mOhm"]) * 0.001) * 0.5
        floor[step] = capture.SUPPLY[0] - 0.04 - loss - sense * 0.001
    return {
        "mode": "cold",
        "measured": False,
        "release": False,
        "offset_ms": cost,
        "bytes_per_ms": rate,
        "example_B": 163840,
        "full_B": s["full_B"],
        "done_ms": done,
        "delay_ms": capture.DELAY,
        "ramps": cases,
        "JP1_V": capture.SUPPLY,
        "minimum_R69_kohm_for_100ms": (100 - t["U6_ms"][0]) * 165 / capture.DELAY[0],
        "R28_1_floor_V": floor,
        "margin_to_U6_mV": 1000 * (min(floor.values()) - t["U6_V"][1]),
        "peak_screen_mA": cond["R7_upper_mA"],
        "TP10_min_us": capture.TP10_MIN_US,
    }


def additions(card, bench):
    proof = timing(
        json.loads(bench.read("Verification/B1.12.json")), json.loads(card.read("Checks/P2-startup.json"))
    )
    proof["probes"] = {"B1.12": verify(bench, "B1.12"), "P2C": verify(card, "P2C")}
    shared = card.read("Checks/check_a3_reset_capture.py")
    if shared != (ROOT / "scripts/check_a3_reset_capture.py").read_bytes():
        raise ValueError("P2 checker drift")
    return {
        "Verification/P2C-window.json": (json.dumps(proof, indent=2, sort_keys=True) + "\n").encode(),
        "Verification/P2C-events.csv": (",".join(capture.FIELDS) + "\n").encode(),
        "Verification/check_b1_p2c.py": Path(capture.__file__).read_bytes(),
        "Verification/check_a3_reset_capture.py": shared,
    }
