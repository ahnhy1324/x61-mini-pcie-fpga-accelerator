"""Check the delivered population and both Gerber and measurement links."""

import csv
import io
import json
from zipfile import ZipFile

from check_b1_14_cold import FIELDS, PROXY_MIN_MV, RISE_US
from check_b1_14_package import CARD, JIG, ROOT
from check_card_core_monitor_connectivity import read_netlist

ARCHIVE = JIG.with_name("B1.14-M.zip")
DATA = ROOT / "docs/data/b1-14-monitor.json"


def audit_monitor():
    with ZipFile(JIG) as old, ZipFile(ARCHIVE) as z, ZipFile(CARD) as c:
        assert z.testzip() is None
        j = json.loads(z.read("Verification/B1.14-M.json"))
        assert j == json.loads(DATA.read_bytes())
        assert j["revision"] == "B1.14-M" and j["card"] == "R4.10-P2D"
        assert j["card_artwork"] == json.loads(c.read("Checks/CAM.json"))["artwork"]
        assert (
            z.read("START-HERE.md")
            == (ROOT / "docs/manufacturing/b1-14-monitor.md").read_bytes().split(b"<!-- online -->")[0]
        )
        assert j["thermal"] == json.loads(c.read("Checks/thermal.json"))
        assert j["thermal_access"]["revision"] == "R4.10-P2D"
        assert j["thermal_access"]["trip_fixture"]["host"] == "B1.14-M without FFC"
        assert len(j["thermal"]["matching_CAM"]) == 17
        assert len(j["probes"]) == 5 and min(p["radius_mm"] for p in j["probes"].values()) >= 0.09
        for name in ("B1.14-M-probes.svg", "B1.14-M-thermal.svg"):
            assert z.read("Review/" + name) == (JIG.parent / name).read_bytes()
        for key in ("check_b1_14_cold.py", "check_a3_thermal_captures.py"):
            assert z.read("Verification/" + key) == (ROOT / "scripts" / key).read_bytes()
        assert z.read("Verification/B1.14-M-cold.csv").decode().splitlines() == [",".join(FIELDS)]
        assert z.read("Verification/check_b1_14_m_restart.py") == c.read(
            "Checks/check_a3_p2d_restart.py"
        ).replace(b"B1.13", b"B1.14-M")
        assert z.read("Verification/B1.14-M-restart.csv") == c.read("Checks/P2D-restart.csv")
        assert not any(j[k] for k in ("release", "measured", "erc", "drc", "unconnected", "parity"))
        assert all(not r["violations"] for r in json.loads(z.read("Verification/ERC.json"))["sheets"])
        for key in ("DRC.json", "extra-drc.json"):
            drc = json.loads(z.read("Verification/" + key))
            assert not any(drc[x] for x in ("violations", "unconnected_items", "schematic_parity"))
        assert len(j["extra_DRC_rules"]) == 5
        assert (j["fitted"], j["nets"], j["step"]["count"], len(j["same_plots"])) == (133, 197, 133, 11)
        assert len([k for k in z.namelist() if k.endswith(".kicad_sch")]) == 10
        assert len([k for k in z.namelist() if k.endswith(".kicad_pcb")]) == 1
        assert len([k for k in z.namelist() if k.endswith(".drl")]) == 2
        for key in z.namelist():
            if key.endswith((".drl", ".gbr")):

                def artwork(a):
                    return [
                        line
                        for line in a.read(key).splitlines()
                        if not line.startswith(
                            (b"%TF.CreationDate", b"%TF.ProjectId", b"G04 Created", b";")
                        )
                    ]

                assert artwork(old) == artwork(z), key

        def rows(a, file, key):
            return {r[key]: r for r in csv.DictReader(io.StringIO(a.read(file).decode("utf-8-sig")))}

        prev, parts = read_netlist(io.BytesIO(old.read("Verification/net.xml")))
        nets, new = read_netlist(io.BytesIO(z.read("Verification/net.xml")))
        assert prev == nets and set(parts) == set(new)
        swapped = {"R28": "ERA-3VRW8201V", "R29": "ERA-3VRW1581V"}
        assert {k: v[2] for k, v in new.items() if v != parts[k]} == swapped
        bom = rows(z, "Assembly/BOM.csv", "References")
        pos = rows(z, "Assembly/CPL.csv", "Ref")
        rework = rows(z, "Rework/B1.14-to-M.csv", "Reference")
        assert len(pos) == 133 and set(pos) == set(bom)
        before = rows(old, "Assembly/CPL.csv", "Ref")
        for k in pos:
            assert bom[k]["MPN"] == new[k][2] and bom[k]["Value"] == new[k][0] == pos[k]["Val"]
            if k in swapped:
                before[k]["Val"] = new[k][0]
                assert rework[k]["Fit"] == swapped[k] and rework[k]["Remove"] == parts[k][2]
                assert float(rework[k]["X_mm"]) == float(pos[k]["PosX"]) and float(
                    rework[k]["Y_mm"]
                ) == -float(pos[k]["PosY"])
        assert before == pos
        d = j["recovered"]
        assert (d["plated_drills"], d["npth"], d["ipc_contacts"], d["conductors"]) == (527, 10, 1015, 197)
        assert not (d["opens"] or d["shorts"] or d["unprobed_islands"])
        assert d["synthetic_open"] == ["M_RESET_READY"] and d["synthetic_short"] == [
            ["M_3V3", "M_TIMER_DIV"]
        ]
        a = j["contact_analysis"]
        for key, p in a["parts"].items():
            x, y, t, ppm = p["values"]
            e = t + 65 * ppm / 1e6
            for sign, limit in ((-1, "low"), (1, "high")):
                high = x * (1 + sign * e)
                assert (
                    abs(
                        (0.5 + sign * 0.0025) * (1 + high / (y * (1 - sign * e)))
                        + sign * 15e-9 * high
                        - p[limit]
                    )
                    < 1e-10
                )
            for slope, margin in p["pi_ms"].items():
                assert (
                    abs(
                        margin
                        + 1000 * (p["high"] - 3.003) / float(slope)
                        + max(a["timer_ms"])
                        + max(a["u6_ms"])
                        - 180
                    )
                    < 1e-8
                )
        assert a["parts"]["B1.14-M"]["pi_ms"]["1"] < 0 < a["parts"]["B1.14-M"]["pi_ms"]["2"]
        for model in a["models"].values():
            assert model["probe_error_mV"][1] <= PROXY_MIN_MV
            assert len(model["card"]["ports"]) == 186
            assert [model["ground"][x]["patterns"] for x in ("14", "2", "1")] == [16384, 364, 28]
            for key, v in model["residual_mV"].items():
                pos, ret = key.split("/")
                for label, result in v.items():
                    expected = (
                        (a["parts"][label]["low"] - 3.003) * 1000
                        - model["positive"][pos]["max_mV"]
                        - model["ground"][ret]["loss_mV"][label]
                    )
                    assert abs(result - expected) < 1e-8
            vals = model["residual_mV"]
            assert (
                49 < vals["5/14"]["B1.14-M"] < 50 and vals["5/1"]["B1.14"] < 0 < vals["5/1"]["B1.14-M"] < 3
            )
            assert vals["4/1"]["B1.14-M"] < 0
        assert {q["pad"].split(".")[0]: q["screen_us"] for q in j["charge_probes"].values()} == RISE_US
        assert min(j["overlap_pairs_mA"].values()) > 500 > j["R7_nonoverlap_mA"]
        return {
            "parts": a["parts"],
            "residual": {k: v["residual_mV"] for k, v in a["models"].items()},
            "probes": j["charge_probes"],
            "overlap": j["overlap_pairs_mA"],
            "normal": j["R7_nonoverlap_mA"],
        }


if __name__ == "__main__":
    print(audit_monitor()["residual"]["fine"]["5/14"])
