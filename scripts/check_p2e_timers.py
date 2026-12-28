"""Check reversible changes on the default P2E card. KiCad Python, from the repository root."""

import json
import math
from pathlib import Path
from zipfile import ZipFile

from check_p2e_cycle import CARD, E1, baseline, inspect_pins, model, ready, schedule
from package_a3_ntc_ramp import csv_text, dump, rows
from qualify_p2e_industrial import TIMER, TRIALS, populate


def qualify(files, cli):
    return {key: populate(files, cli, timers=key) for key in TRIALS}


def evaluate(files, proof):
    inspect_pins(files)
    assert set(proof) == set(TRIALS)
    fitted = {p["Ref"]: p for p in rows(files["Assembly/P2E-CPL.csv"])}
    assert len(fitted) == 300 and "C166" not in fitted
    assert any(p["Ref"] == "C166" and p["DNP"] == "True" for p in rows(files["Assembly/Excluded.csv"]))
    for key, refs in TRIALS.items():
        result = proof[key]
        assert result["fitted"] == 300 and result["identical_nets"] == 438 and result["balls"] == 381
        assert len(result["same_artwork"]) == 17
        assert set(result["same_artwork"]) == {
            k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl"))
        }
        assert not any(result[k] for k in ("erc", "drc", "extended_drc", "parity", "unconnected"))
        for r, item in zip(refs, result["parts"], strict=True):
            val, remove, new, add = TIMER[r]
            assert item["Reference"] == r and item["Profile"] == key
            assert item["Remove"] == remove and (item["Value"], item["Fit"]) == (new, add)
            assert val == fitted[r]["Val"] and fitted[r]["Side"] == item["Side"] == "bottom"
            assert all(fitted[r]["Pos" + s] == item["Pos" + s + "_mm"] for s in "XY")
    old = json.loads(files["Checks/Cycle.json"])["options"]["default"]["timing"]
    _, bank = baseline(files)
    bank["mux"]["uF"] += 0.1
    with ZipFile(CARD) as z:
        _, x = model(z)
    from p2e_s2 import update_model, SLEW
    update_model(x)
    therm = json.loads(files["Checks/E1.json"])["thermal"]["57k6"]["model"]
    profiles = {}
    for key, refs in {"default": (), **TRIALS, "excluded_820": ()}.items():
        rt = 68 if "C144" in refs else 100
        ct, tol = (820, 0.01) if key == "excluded_820" else (910, 0.05) if "C147" in refs else (1000, 0.02)
        plan = schedule(x["monitor_V"], therm, x["PWM_V"], bank, x["route_ns"], ct2_pf=ct, ct2_tol=tol, **SLEW)
        t = ready(plan, rt)
        t.pop("precharge")
        if key == "default":
            assert t == old
        assert t["slow_B_ms"] == 7760 and t["example_B"] == 163840
        cmin = ct * (1 - tol - 0.00195)
        heat = plan["thermal_ms"] + 0.080
        margin = {
            str(v): 1000 * (cmin * (1.18 - v) / 375 - heat) for v in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35)
        }
        assert math.isclose(margin["0.1"], t["guard_us"]["thermal_to_IO"])
        stages = t["late_ms"]
        u46 = stages["U46_to_10"] + stages["U46_from_10"]
        cold = t["cold"]["3.5"]
        fixed = cold["DONE_ms"] - t["example_B"] / t["slow_B_ms"]
        assert math.isclose(fixed, cold["TP1_ms"] + 33 + plan["initial_ms"] + plan["reserve_ms"])
        cap = cold["bytes_below_100ms"]
        assert fixed + cap / 7760 < 100 <= fixed + (cap + 1) / 7760
        profiles[key] = dict(
            C144_pF=rt,
            C147_pF=ct,
            C147_tol=tol,
            CT2_min_pF=cmin,
            reserve_thermal_ms=heat,
            thermal_by_residual_us=margin,
            CT2_boundary_V=1.18 - heat * 375 / cmin,
            U46_ms=u46,
            DONE_3p5_U46_extra5_ms=cold["DONE_ms"] + 0.05 * u46,
            saved_ms=old["cold"]["3.5"]["DONE_ms"] - cold["DONE_ms"],
            timing=t,
        )
    rejected = profiles.pop("excluded_820")
    assert rejected["thermal_by_residual_us"]["0.15"] < 0
    assert all(p["DONE_3p5_U46_extra5_ms"] < 100 for p in profiles.values())
    assert profiles["default"]["timing"]["cold"]["5"]["room_ms"] > 1
    return dict(
        artwork="E.1",
        measured=False,
        release=False,
        thermal_divider_ohm=[57600, 10000],
        profiles=profiles,
        excluded_820=rejected,
        qualification=proof,
    )


def attach(files, proof):
    from draw_p2e_timers import draw
    from measure_p2e_start import DETAIL

    data = evaluate(files, proof)
    files["Checks/P2E-timers.json"] = dump(data)
    files["Rework/P2E-timers.csv"] = csv_text([r for key in TRIALS for r in proof[key]["parts"]])
    files["Rework/P2E-timers.svg"] = draw(files)
    files["Checks/P2E-stages.csv"] = (",".join(DETAIL) + "\n").encode()
    files["P2E-timers.md"] = Path("docs/manufacturing/a3-p2e-timers.md").read_bytes()


if __name__ == "__main__":
    import sys

    with ZipFile(E1) as z:
        files = {k: z.read(k) for k in z.namelist()}
    before = files.copy()
    attach(files, qualify(files, Path(sys.argv[1])))
    for k, v in files.items():
        assert before[k] == v, k
    print("Reproduced all three isolated assembly trials and the default timing model.")
