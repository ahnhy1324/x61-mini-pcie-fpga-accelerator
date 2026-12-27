"""Export and independently reconstruct the four-layer B1.14 / A3 P2D pair."""

import argparse
import json
import subprocess
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import build_b1_12 as old
import pcbnew as pcb
from b1_14_dc import loads
from build_b1_13 import (
    ROOT,
    TIMER_NATIVE,
    capture,
    contact,
    drill_positions,
    export,
    json_bytes,
    labels,
    original_files,
    read_netlist,
    reconstruct,
    zip_bytes,
)
from check_b1_12_supply import extract
from stage_b1_14 import CARD, PREV, stage

DEST = PREV.with_name("B1.14-MINI-POR.zip")


def prepare(folder, cli, python):
    stem = folder / TIMER_NATIVE
    base = original_files()
    pcb.GetSettingsManager().LoadProject(str(stem.with_suffix(".kicad_pro")))
    board = pcb.LoadBoard(str(stem.with_suffix(".kicad_pcb")))
    files, checks = old.assembly(folder, base, board, cli, por=True, p2d=True)
    checks["routing"] = json.loads((folder / "routing.json").read_bytes())
    cam, _plots, checks["fabrication"] = old.fabrication(folder, board, base, por=True, revision="B1.14")
    files.update(cam)
    print("verified CAM", flush=True)
    with ZipFile(PREV) as prev:
        for k in prev.namelist():
            if k.startswith(("hardware/", "review/3d/vendor/")):
                files[k] = (folder / k).read_bytes()
        for key in ("net.xml", "ERC.json", "DRC.json"):
            files["Verification/" + key] = (folder / key).read_bytes()
        assert read_netlist(BytesIO(prev.read("Verification/net.xml"))) == read_netlist(folder / "net.xml")
        for key in ("Assembly/BOM.csv", "Assembly/CPL.csv"):
            assert prev.read(key) == files[key], key
        for key in files:
            if key.endswith(".drl"):
                assert drill_positions(prev.read(key)) == drill_positions(files[key])
    files["Assembly/B1.14-assembly.step"] = (folder / "B1.14-assembly.step").read_bytes()
    files["Review/B1.14.pdf"] = (folder / "B1.14-schematic.pdf").read_bytes()
    checks["labels"] = labels(folder, cli)
    checks["step"] = old.step_models(python, folder, base, files["Assembly/CPL.csv"], revision="B1.14")
    print("verified STEP", flush=True)
    checks["recovered"] = reconstruct(files)
    print("verified connected copper", flush=True)
    files["Review/B1.14-top.png"] = old.render(folder, cli, revision="B1.14")
    files["Verification/B1.14.json"] = json_bytes(checks)
    (folder.parent / "checked.zip").write_bytes(zip_bytes(files))


def supply(folder):
    from check_a3_ntc_slot import extract as card_rails

    rig = extract(folder)
    path = folder.parent / "p2d/Hardware/Card/x61_accel.kicad_pcb"
    card = card_rails(pcb.LoadBoard(str(path)), path)
    t = capture.timing()
    data = {"mesh": rig, "timing": t, "contacts": contact(rig, card, min(t["U6_V"]))}
    (folder / "supply.json").write_bytes(json_bytes(data))
    (folder / "power.json").write_bytes(json_bytes(draw_power(rig, card)))


def draw_power(rig, card):
    """What-if only. Apply the earlier linear charge windows to the actual pair."""
    from check_a3_reset_startup import draw
    from package_b1_p2c import P2

    with ZipFile(P2) as z, ZipFile(CARD) as p2d:
        ref = json.loads(z.read("Checks/P2-startup.json"))
        a, pre = read_netlist(BytesIO(z.read("Checks/net.xml")))
        b, post = read_netlist(BytesIO(p2d.read("Checks/net.xml")))
        assert set(post) - set(pre) == {"R184"} and not set(pre) - set(post)
        assert {k for k in pre if pre[k] != post[k]} == {"TP15"}
        assert set(a) == set(b)
        assert {k: a[k] ^ b[k] for k in a if a[k] != b[k]} == {
            "/filters/AUX_CT": {("R184", "1")},
            "GND": {("R184", "2")},
        }
    p = draw(card, ref["banks"], rig, ref["PWM_V"], ref["monitor_V"], ref["schedule"])
    # Only publish the controlled fixture case, never claim X61 startup from a bench bound.
    z = p["cases"]["bench_max_controlled"]
    assert all(all(v > 500 for v in x["overlaps_mA"].values()) for x in z["meshes"].values())
    return {
        "rails": card,
        "comparison": z,
        "reference": "P2C charge windows on P2D / B1.14 copper. R184 timing and actual starts are unmeasured.",
        "plan_mA": p["plan_mA"],
        "assumed_rise_ms": p["rise_10_90_ms"],
    }


def render(folder, cli):
    for side in ("top", "bottom"):
        subprocess.run(
            [
                cli,
                "pcb",
                "render",
                "--width",
                "2000",
                "--height",
                "1520",
                "--side",
                side,
                "--quality",
                "high",
                "--zoom",
                "1.28",
                "-o",
                folder / ("full-" + side + ".png"),
                (folder / TIMER_NATIVE).with_suffix(".kicad_pcb"),
            ],
            check=True,
        )


def artwork_checks(files, folder):
    from collections import Counter

    from check_a3_ntc_cam_connectivity import GerberFile, Line, shape
    from check_b1_10_channels import ROUTES
    from shapely import union_all
    from stage_b1_14 import RAILS, off, point, short, traces

    pcb.GetSettingsManager().LoadProject(str((folder / TIMER_NATIVE).with_suffix(".kicad_pro")))
    b = pcb.LoadBoard(str((folder / TIMER_NATIVE).with_suffix(".kicad_pcb")))
    checks = {"unchanged": [], "gap_mm": {}, "tracks": {}, "power_regions": {}}

    def commands(v):
        return [
            q
            for q in v.splitlines()
            if not q.startswith((b"%TF.CreationDate", b"%TF.ProjectId", b"G04 Created"))
        ]

    with ZipFile(PREV) as prev:
        for k in files:
            if k.endswith(".gbr") and commands(files[k]) == commands(prev.read(k)):
                checks["unchanged"].append(Path(k).stem.split("-")[-1])
    assert set(checks["unchanged"]) == {
        "F_Mask",
        "B_Mask",
        "F_Paste",
        "B_Paste",
        "Edge_Cuts",
        "B_Silkscreen",
        "In1_Cu",
        "In2_Cu",
    }
    for l, s in [(pcb.F_Cu, "F"), (pcb.B_Cu, "B")]:
        ob = GerberFile.from_string(files["CAM/pcie_interface_bench-" + s + "_Cu.gbr"].decode()).objects

        def key(n, a, c, w):
            return n, *sorted((a, c)), round(w, 6)

        lines = [o for o in ob if isinstance(o, Line)]
        gerber = Counter(
            key(o.attrs[".N"][0].split("/")[-1], (o.x1, -o.y1), (o.x2, -o.y2), o.aperture.diameter)
            for o in lines
        )
        expected = Counter(
            key(short(t), point(t.GetStart()), point(t.GetEnd()), pcb.ToMM(t.GetWidth()))
            for t in traces(b)
            if t.GetLayer() == l
        )
        assert expected == gerber, (
            list((expected - gerber).items())[:2],
            list((gerber - expected).items())[:2],
        )
        checks["tracks"][s] = len(lines)
        for r, *_, width, gap, _ in ROUTES:
            a, z = [
                union_all([shape(o) for o in lines if o.attrs[".N"][0].split("/")[-1] == r + "_" + pol])
                for pol in ("P", "N")
            ]
            if a.is_empty and z.is_empty:
                continue
            assert a.distance(z) >= gap - 0.000002
            checks["gap_mm"][r + "_" + s] = round(a.distance(z), 6)
        # Every supply zone is represented in the exported polygons.
        from audit_card_environment import polyset
        from check_a3_ntc_cam_connectivity import Region
        from shapely.affinity import scale

        filled = union_all(
            [
                polyset(z.GetFilledPolysList(l))
                for z in b.Zones()
                if z.IsOnLayer(l) and short(z).removesuffix("_IN") in RAILS
            ]
        )
        regions = union_all([shape(o) for o in ob if isinstance(o, Region)])
        missed = scale(filled, xfact=1, yfact=-1, origin=(0, 0)).difference(regions).area
        assert missed < 0.001, (l, missed)
        checks["power_regions"][s] = {"area_mm2": filled.area, "missing_mm2": missed}
    assert not any(off(t) > 1 for t in traces(b))
    return checks


def extra_drc(archive, cli):
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=ROOT / "build") as tmp, ZipFile(archive) as z:
        root = Path(tmp)
        z.extractall(root, [k for k in z.namelist() if k.startswith("hardware/")])
        stem = root / TIMER_NATIVE
        path = stem.with_suffix(".kicad_pro")
        settings = json.loads(path.read_bytes())
        ds = settings["board"]["design_settings"]
        assert not ds.get("drc_exclusions")
        rules = ds["rule_severities"]
        extra = [k for k, v in rules.items() if v == "ignore"]
        for k in extra:
            rules[k] = "warning"
        path.write_text(json.dumps(settings), encoding="utf8")
        subprocess.run(
            [
                cli,
                "pcb",
                "drc",
                "--all-track-errors",
                "--severity-all",
                "--schematic-parity",
                "--format",
                "json",
                "-o",
                root / "all.json",
                stem.with_suffix(".kicad_pcb"),
            ],
            check=True,
        )
        result = json.loads((root / "all.json").read_bytes())
        assert all(not result[k] for k in ("violations", "unconnected_items", "schematic_parity"))
        return result, extra


def finish(folder, cli):
    import b1_14_artwork
    from package_b1_p2c import verify

    archive = folder.parent / "checked.zip"
    with ZipFile(archive) as z, ZipFile(CARD) as card:
        files = {k: z.read(k) for k in z.namelist()}
        j = json.loads(files["Verification/B1.14.json"])
        j["probes"] = {"B1.14": verify(z, "B1.14"), "P2D": verify(card, "P2D")}
        j["card_artwork"] = json.loads(card.read("Checks/CAM.json"))["artwork"]
        # Keep the exact P2D restart algorithm. Report the actual fixture used here.
        checker = card.read("Checks/check_a3_p2d_restart.py")
        assert checker.count(b"B1.13") == 2
        files["Verification/check_b1_14_restart.py"] = checker.replace(b"B1.13", b"B1.14")
        files["Verification/B1.14-restart.csv"] = card.read("Checks/P2D-restart.csv")
    j.update(revision="B1.14", card="R4.10-P2D", release=False, measured=False)
    j["population_changes_vs_B1_13"] = []
    j["changed_vs_B1_12"] = j.pop("changed")
    result, j["extra_DRC_rules"] = extra_drc(archive, cli)
    files["Verification/extra-drc.json"] = json_bytes(result)
    j["CAM_readback"] = artwork_checks(files, folder)
    print(j["CAM_readback"], flush=True)
    j["supply"] = json.loads((folder / "supply.json").read_bytes())
    before = json.loads((folder.parent / "fixture/loss.json").read_bytes())
    after = json.loads((folder / "loss.json").read_bytes())
    j["DC"] = {"B1.13": before, "B1.14": after}
    for rail in before:
        for k, run in after[rail]["cases"].items():
            assert run["source_to_slot_mohm"] < before[rail]["cases"][k]["source_to_slot_mohm"]
            assert max(map(abs, run["pickup_mohm"])) < 1e-6 and run["max_residual_A"] < 1e-6
    aux = j["supply"]
    aux.pop("P2D_slot", None)
    aux["charge_sensitivity"] = json.loads((folder / "power.json").read_bytes())
    mesh = aux["mesh"]
    ports = mesh["local_ports_A"]
    floor = {}
    for grid, r in mesh["meshes"].items():
        q = r["sense_mOhm"]["R28.1"]
        front = mesh["shunt_ohm"] + (r["JP1_to_R7_mOhm"] + mesh["ground_budget_mOhm"]) * 0.001
        drop = (0.5 - sum(ports)) * max(q[:5]) + sum(x * y for x, y in zip(q[5:], ports, strict=True))
        floor[grid] = capture.common.SUPPLY[0] - 0.040 - 0.5 * front - 0.001 * drop
    aux["R28_floor_V"] = floor
    aux["U6_headroom_mV"] = 1000 * (min(floor.values()) - max(aux["timing"]["U6_V"]))
    drawings, j["tip_access"] = b1_14_artwork.generate(archive)
    files.update(drawings)
    files["Review/B1.14-timer.png"] = files.pop("Review/B1.14-top.png")
    for side in ("top", "bottom"):
        files[f"Review/B1.14-{side}.png"] = (folder / f"full-{side}.png").read_bytes()
    files["Verification/B1.14.json"] = json_bytes(j)
    doc = ROOT / "docs/manufacturing/b1-14-mini-por.md"
    files["START-HERE.md"] = doc.read_bytes().split(b"<!-- online -->")[0]
    encoded = zip_bytes(files)
    with ZipFile(BytesIO(encoded)) as z:
        assert z.testzip() is None and set(z.namelist()) == set(files)
    DEST.write_bytes(encoded)
    (ROOT / "docs/data/b1-14-mini-por.json").write_bytes(files["Verification/B1.14.json"])
    for k, v in files.items():
        if k.startswith("Review/") and k.endswith((".svg", ".png")):
            (DEST.parent / Path(k).name).write_bytes(v)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run with assertions")
    cli = args.cli.resolve()
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=ROOT / "build") as temp:
        work = Path(temp) / "new"
        prev = work.parent / "fixture"
        with ZipFile(PREV) as z:
            z.extractall(prev, [k for k in z.namelist() if k.startswith("hardware/")])
        stem = stage(work, cli)
        export(cli, work, stem, "B1.14")
        subprocess.run(
            [cli, "pcb", "export", "ipcd356", "-o", work / "raw.ipc", stem.with_suffix(".kicad_pcb")],
            check=True,
        )
        prepare(work, cli, args.step_python.resolve())
        render(work, cli)
        supply(work)
        loads(prev)
        loads(work)
        finish(work, cli)


if __name__ == "__main__":
    main()
