"""B1.14 regression. Verify the staged fixture and P2D together without loading KiCad."""

import json
from zipfile import ZipFile

from package_b1_p2c import BENCH, P2, ROOT, verify

JIG = BENCH.with_name("B1.14-MINI-POR.zip")
CARD = P2.with_name("A3-NTC-RAMP-R4-P2D.zip")
DATA = ROOT / "docs/data/b1-14-mini-por.json"
ASSEMBLY = JIG.parent / "b1-14-assembly"


def audit():
    with ZipFile(JIG) as z, ZipFile(CARD) as card, ZipFile(BENCH.with_name("B1.13-MINI-POR.zip")) as prev:
        j = json.loads(z.read("Verification/B1.14.json"))
        assert j == json.loads(DATA.read_bytes())
        assert j["probes"] == {"B1.14": verify(z, "B1.14"), "P2D": verify(card, "P2D")}
        assert not any(j[k] for k in ("release", "measured", "erc", "drc", "unconnected", "parity"))
        assert j["revision"] == "B1.14" and j["card"] == "R4.10-P2D"
        assert j["card_artwork"] == json.loads(card.read("Checks/CAM.json"))["artwork"]
        cam = json.loads(card.read("Checks/CAM.json"))
        assert (cam["installed"], cam["net_count"], cam["opens"], cam["shorts"]) == (296, 435, 0, 0)
        for k in ("Checks/drc.json", "Checks/extra-drc.json"):
            r = json.loads(card.read(k))
            assert not any(r[typ] for typ in ("violations", "unconnected_items", "schematic_parity"))
        assert (j["fitted"], j["nets"], j["step"]["count"]) == (133, 197, 133)
        for k in ("Assembly/CPL.csv", "Assembly/BOM.csv"):
            assert prev.read(k) == z.read(k)
        assert (
            z.read("START-HERE.md")
            == (ROOT / "docs/manufacturing/b1-14-mini-por.md").read_bytes().split(b"<!-- online -->")[0]
        )
        for k in z.namelist():
            if k.startswith("Review/") and k.endswith((".png", ".svg")):
                assert z.read(k) == (JIG.parent / k.split("/")[1]).read_bytes()
        assert len(j["extra_DRC_rules"]) == 5
        extra = json.loads(z.read("Verification/extra-drc.json"))
        assert all(not extra[k] for k in ("violations", "unconnected_items", "schematic_parity"))
        rr = j["routing"]
        assert rr["supply_zones"] == 20 and min(rr["kelvin_gap_mm"].values()) >= 0.25
        assert rr["before"]["via_count"] == rr["after"]["via_count"] == 350
        assert not any(
            rr["after"][k] for k in ("duplicates", "overlap_groups", "sharp_joins", "off_angle_gt_1nm")
        )
        assert sum(j["CAM_readback"]["tracks"].values()) + 2 == rr["after"]["traces"]
        assert len(j["fabrication"]["channels"]["paths"]) == 7
        assert all(q["missing_mm2"] < 0.001 for q in j["CAM_readback"]["power_regions"].values())
        v = j["recovered"]
        assert (v["plated_drills"], v["npth"], v["ipc_contacts"], v["conductors"]) == (527, 10, 1015, 197)
        assert not (v["opens"] or v["shorts"] or v["unprobed_islands"])
        assert v["synthetic_open"] == ["M_RESET_READY"] and v["synthetic_short"] == [
            ["M_3V3", "M_TIMER_DIV"]
        ]
        for g in j["supply"]["contacts"]["meshes"].values():
            assert (
                g["5"]["U33_residual_mV"] > 3
                and 0 < g["4"]["U33_residual_mV"] < 1
                and g["3"]["U33_residual_mV"] < 0
            )
        for k, b in j["DC"]["B1.14"].items():
            for area, run in b["cases"].items():
                assert (
                    run["source_to_slot_mohm"] < j["DC"]["B1.13"][k]["cases"][area]["source_to_slot_mohm"]
                )
                assert max(map(abs, run["pickup_mohm"])) < 1e-6
        assert z.read("Verification/B1.14-restart.csv") == card.read("Checks/P2D-restart.csv")
        assert z.read("Verification/check_b1_14_restart.py") == card.read(
            "Checks/check_a3_p2d_restart.py"
        ).replace(b"B1.13", b"B1.14")

    def read(name):
        return json.loads((ASSEMBLY / (name + ".json")).read_bytes())

    fit = read("fit-check")
    model = read("mechanics")
    assert (
        model["carrier_revision"] == "B1.14" and model["input_pcbs"]["card"]["revision"] == "A3 R4.10-P2D"
    )
    m = model["geometry_checks"]["mini_mated_interface"]
    assert m["fitted_carrier_models"] == 133 and m["fitted_card_models"] == 296
    assert fit["step"]["all_52"] and len(fit["cases"]) == 30 and len(fit["step_contacts"]) == 52
    assert all(q["all_52"] for q in fit["cases"] if q["tab_mm"] == 1.0188 and q["seat_mm"] >= 4.39)
    assert not any(q["all_52"] for q in fit["cases"] if q["tab_mm"] == 1.1)
    assert read("supports-check")["readback"]
    for mode in ("mini", "cem"):
        rec = read(mode + "-check")
        assert rec["mode"] == mode and rec["valid"]
    charge = j["supply"]["charge_sensitivity"]["comparison"]
    assert 486 < charge["R7_upper_mA"] < 487
    assert all(min(g["overlaps_mA"].values()) > 500 for g in charge["meshes"].values())
    return {"dc": j["DC"], "contacts": j["supply"]["contacts"]["meshes"], "cases": fit["cases"]}
