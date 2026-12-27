"""Build and read back a single-source P2D engineering package with KiCad 9, OCCT and Gerbonara."""

import io
import json
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from check_a3_fpga_balls import audit, check_ntc_cam
from package_a3_ntc_ramp import (
    PCB,
    bare_board_test,
    csv_text,
    drills,
    dump,
    faults,
    high_speed,
    read_netlist,
    recover,
    routing,
    rows,
    save,
    stencil_geometry,
)
from package_a3_reset import extended_drc
from stage_a3_p2d import CT, MPN, P2, REV, TP


def inputs(root, cli):
    src = root / "Hardware/Card"
    b = pcb.LoadBoard(str(root / PCB))
    files = {"Checks/extra-drc.json": extended_drc(root, cli)}
    with ZipFile(P2) as z:
        for k in z.namelist():
            if k.startswith(("Hardware/Card/", "review/3d/")):
                files[k] = (root / k).read_bytes()
        base = root / "base.kicad_pcb"
        base.write_bytes(z.read(PCB))
        old = pcb.LoadBoard(str(base))
        before = {r["Ref"]: r for r in rows(z.read("Assembly/P2-CPL.csv"))}
        oldnets, oldparts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
        for k in ("Rework/R173-only.csv", "Rework/R173-location.svg"):
            files[k] = z.read(k)
    for k in ["net.xml", "drc.json", "erc.json", "logical.ipc"]:
        files["Checks/" + k] = (src / k).read_bytes()
    for k in (src / "CAM").iterdir():
        if k.suffix in {".gbr", ".gbrjob", ".drl"}:
            files["CAM/" + k.name] = k.read_bytes()
    files["Drawings/P2D.pdf"] = (src / "A3-NTC-C24-trial.pdf").read_bytes()
    for side in ["top", "bottom"]:
        files["Drawings/" + side + ".png"] = (root / (side + ".png")).read_bytes()
    for k in ["step", "thermal", "local"]:
        files["Checks/" + k + ".json"] = (root / (k + ".json")).read_bytes()
    files["Assembly/P2D.step"] = (root / "P2.step").read_bytes()
    erc = json.loads(files["Checks/erc.json"])["sheets"]
    assert len(erc) == 18 and not any(p["violations"] for p in erc)
    for name in ["drc", "extra-drc"]:
        drc = json.loads(files["Checks/" + name + ".json"])
        assert not any(drc[k] for k in ("violations", "schematic_parity", "unconnected_items"))
    nets, parts = read_netlist(src / "net.xml")
    assert nets[CT] == {("U46", "9"), ("R184", "1"), ("C173", "1")}
    oldnets[CT].add(("R184", "1"))
    oldnets["GND"].add(("R184", "2"))
    assert nets == oldnets and len(nets) == 435
    assert set(parts) == set(oldparts) | {"R184"} and {k for k in oldparts if oldparts[k] != parts[k]} == {
        "TP15"
    }
    assert parts["R184"][2] == MPN and parts["C173"][2] == "GRM1555C1H103JE01D"
    cpl = {r["Ref"]: r for r in rows((src / "positions.csv").read_bytes()) if r["Ref"] not in ("J1", "J2")}
    assert (
        set(cpl) == set(before) | {"R184"}
        and len(cpl) == 296
        and all(cpl[k] == v for k, v in before.items())
    )
    step = json.loads(files["Checks/step.json"])
    assert step["parts"].keys() == cpl.keys()
    bom = []
    for ref, row in sorted(cpl.items()):
        f = b.FindFootprintByReference(ref)
        val, fp, mpn = parts[ref]
        maker = f.GetFieldByName("Manufacturer").GetText()
        assert mpn and maker and not f.IsDNP()
        assert (
            mpn == f.GetFieldByName("MPN").GetText()
            and val == f.GetValue() == row["Val"]
            and fp == f.GetFPIDAsString()
            and fp.endswith(":" + row["Package"])
        ), ref
        bom.append(
            {"Reference": ref, "Value": val, "Footprint": fp, "MPN": mpn, "Manufacturer": maker, "Qty": 1}
        )
    assert not {"R1", "R2"}.intersection(cpl)
    files["Assembly/P2D-BOM.csv"] = csv_text(bom)
    files["Assembly/P2D-CPL.csv"] = csv_text([cpl[k] for k in sorted(cpl)])
    files["Assembly/Excluded.csv"] = csv_text(
        [
            {"Ref": k, "Value": parts[k][0], "DNP": b.FindFootprintByReference(k).IsDNP()}
            for k in sorted(parts.keys() - cpl.keys())
        ]
    )
    assert high_speed(old) == high_speed(b)
    report = {
        "pcb_revision": REV,
        "artwork": "D.2",
        "installed": len(cpl),
        "net_count": len(nets),
        "high_speed_items_unchanged": sum(high_speed(b).values()),
        "routing": routing(b),
        "before": routing(old),
        "ct": sorted(nets[CT]),
        "TP15_mm": TP,
        "nearest": step["nearest_same_side"]["R184"],
        "erc": 0,
        "drc": 0,
        "parity": 0,
        "unconnected": 0,
    }
    assert not any(report["routing"][k] for k in ("overlaps", "sharp_joins", "unsupported_ends"))
    vip = drills(root, b, files, report, expected_vias=642)
    files["CAM/A3-60R.ipc"] = files["Checks/logical.ipc"]
    test = bare_board_test(files)
    del files["CAM/A3-60R.ipc"]
    files["CAM/P2D.ipc"] = test["CAM/A3-60R.ipc"]
    files["Checks/bare-board-test.json"] = test["Checks/A3-bare-board-test.json"]
    stencil, paste = stencil_geometry(files, vip, list(cpl.values()))
    files["Checks/stencil.json"] = dump(stencil)
    for k, v in paste.items():
        files["Assembly/Stencil-Review/" + k.replace("A3-NTC", "P2D")] = v
    balls = audit(
        root / PCB,
        src / "net.xml",
        [Path(f"build/a3-ntc-ball-audit/lattice-{n}.csv") for n in (50490, 50488, 52309)],
    )
    save(root / "snapshot.zip", files)
    with ZipFile(root / "snapshot.zip") as z:
        balls["CAM"] = check_ntc_cam(z, balls["balls"])
        contacts, copper = recover(z)
    print(len(contacts), copper["conductors"], copper["barrel_contacts"], faults(contacts), flush=True)
    assert faults(contacts) == ({}, {}) and not copper["unprobed_islands"]
    assert copper["barrel_contacts"] == {8: 646} and copper["npth"] == 2 and copper["conductors"] == 428
    assert all(t[2] for t in copper["pads_over_bores"])
    report.update(ipc_contacts=len(contacts), opens=0, shorts=0, copper=copper)
    files["Checks/U1.json"] = dump(balls)
    files["Checks/CAM.json"] = dump(report)
    save(root / "checked.zip", files)
    return files


def cap_screen(root):
    from check_a3_reset_cap import geometry, solve
    from shapely import box

    results = {}
    for key, path in [("P2C", P2), ("P2D", root / "layers.zip")]:
        with ZipFile(path) as z:
            adj = ["USB_CC_OUT2", "SELECTED_3V3", "USB_CC2", "USB_MAIN_EN", "RAMP_2V5"]
            geo = geometry(z, view=box(126, -89, 131, -82), groups=[CT, *adj])
            assert (
                not geo[0][0][CT].is_empty
                and all(row[CT].is_empty for row in geo[0][1:])
                and geo[1][CT].is_empty
            )
            results[key] = []
            for dx, scale in [(0.04, 1), (0.025, 1), (0.025, 1.1)]:
                r = solve(geo, CT, dx, 0.50, scale=scale, taps=adj)
                results[key].append(r)
                print(key, r, flush=True)
    (root / "cap.json").write_bytes(dump(results))
    return results


def cam_delta(a, b):
    from collections import Counter

    from check_a3_ntc_cam_connectivity import LAYERS, shape
    from check_a3_reset_interfaces import (
        Flash,
        Line,
        art,
        drill_data,
        evidence,
        graphic,
    )
    from route_a3_ntc_spi import D0
    from shape_p2d_debug import DB, DROPPED, MOVED, OK, PG
    from shapely import box

    limits = {
        PG: (set(LAYERS), (100.5, -116, 112, -81)),
        DB: (set(LAYERS), (102.5, -112, 109.5, -72)),
        OK: (set(LAYERS), (100.5, -114, 110, -92)),
        "/debug/LED_PWR_A": ({"F"}, (109, -88, 111, -77)),
        "/debug/LED_PG_K": ({"In3", "In5"}, (104, -93, 112, -82)),
        "/debug/LED_DONE_K": ({"In2"}, (103, -91, 105, -88)),
        "INIT_N": ({"In2", "In3"}, (100.5, -104, 107, -71)),
        "INPUT_OK": ({"In2", "In4", "B"}, (103, -116, 118, -93)),
        "JTAG_TMS": ({"In3"}, (125.5, -105, 129, -93)),
        "USB_EECLK": ({"In3"}, (109, -92, 123, -85)),
        "DONE": ({"In5"}, (101, -94, 102, -90)),
        D0: ({"In4", "In5"}, (106, -108, 109, -106)),
    }
    allowed = {"SELECTED_3V3", "USB_CC_OUT2", "GND", CT, *limits}
    seen = set()
    stats = {}
    for layer in ["F", *[f"In{i}" for i in range(1, 7)], "B"]:

        def index(z, layer=layer):
            return {next(evidence([o])): o for o in art(z, layer + "_Cu") if isinstance(o, (Line, Flash))}

        old, new = index(a), index(b)
        diff = [old[k] for k in old.keys() - new.keys()] + [new[k] for k in new.keys() - old.keys()]
        names = {o.attrs[".N"][0] for o in diff}
        assert names <= allowed
        for o in diff:
            key = o.attrs[".N"][0]
            seen.add(key)
            if key in limits:
                permitted, window = limits[key]
                assert layer in permitted and box(*window).contains(shape(o)), (layer, key)
            else:
                assert box(126, -90, 130, -79.8).contains(shape(o))
        stats[layer] = {
            "changed_nets": sorted(names),
            "removed": len(old.keys() - new.keys()),
            "added": len(new.keys() - old.keys()),
        }

    def bores(z):
        return Counter(
            (round(g.centroid.x, 4), round(g.centroid.y, 4), round(g.area, 6), p) for g, p in drill_data(z)
        )

    old, new = bores(a), bores(b)
    removed = list((old - new).elements())
    added = list((new - old).elements())
    assert seen == allowed
    from stage_a3_p2d import CV, GV, SV

    moves = {
        (129.17, 85.8): GV,
        (129.02, 86.46): CV,
        (128.95, 87.6): SV,
        **{p: t for (_, p), t in MOVED.items()},
    }
    src = {(x, -y): (s, h) for x, y, s, h in removed}
    dst = {(x, -y): (s, h) for x, y, s, h in added}
    assert len(removed) == 9 and len(added) == 5
    assert src.keys() == moves.keys() | {p for _, p in DROPPED}
    assert dst == {v: src[k] for k, v in moves.items()} and all(h for _, h in src.values())

    def outline(z):
        return Counter(graphic(o).normalize().wkb for o in art(z, "Edge_Cuts"))

    assert outline(a) == outline(b)
    return {"flashes_and_lines": stats, "drills_before": removed, "drills_after": added, "same_edge": True}


def publish(root, cli, ocp):
    from a3_p2d_drawing import drawing
    from check_a3_p2d_restart import HEADER, decay
    from check_p2d_charge import include as charge_report
    from package_p2d_core import include as core_report
    from check_p2d_spi import compare
    from check_p2d_spi import include as spi_report
    from package_p2d_x5r import include

    layers = root / "layers.zip"
    geo, svg = drawing(P2, layers)
    with ZipFile(layers) as z, ZipFile(P2) as old:
        files = {k: z.read(k) for k in z.namelist()}
        delta = cam_delta(old, z)
    c = json.loads(files["Checks/CAM.json"])
    thermal = json.loads(files["Checks/thermal.json"])
    assert len(thermal["matching_CAM"]) == 17 and thermal["matching_positions"] == 296
    assert c["installed"] == 296 and c["net_count"] == 435 and c["high_speed_items_unchanged"] == 188
    for key in ["F_Cu", "F_Paste", "F_Mask"]:
        assert json.loads(files["Checks/U1.json"])["CAM"][key]["matched"] == 381
    for k, body in files.items():
        if k.endswith(".kicad_sch"):
            assert body.count(b'(rev "R4.10-P2D")') == 1
        if k.startswith("CAM/") and k.endswith(".gbr"):
            assert REV.encode() in body and b"Artwork D.2" in body
    assert json.loads(files["CAM/x61_accel-job.gbrjob"])["GeneralSpecs"]["LayerNumber"] == 8
    assert len([k for k in files if k.startswith("Drawings/Layers/")]) == 20
    assert len([k for k in files if k.endswith(".kicad_sch")]) == 18
    checks = {
        k: c[k]
        for k in (
            "artwork",
            "net_count",
            "installed",
            "high_speed_items_unchanged",
            "erc",
            "drc",
            "parity",
            "unconnected",
            "opens",
            "shorts",
            "ipc_contacts",
            "drills",
            "routing",
            "ct",
            "TP15_mm",
            "nearest",
        )
    }
    report = {
        "revision": REV,
        "measured": False,
        "release": False,
        "checks": checks,
        "thermal": {k: thermal[k]["model"]["temperatures"] for k in ("57k6", "71k5")},
        "rc": decay(),
        "cam_delta": delta,
        "land_gaps_mm": geo,
        "ct_mesh": json.loads((root / "cap.json").read_bytes()),
    }
    files["Drawings/P2D.svg"] = svg
    files["Checks/restart.json"] = dump(report)
    files["Checks/check_a3_p2d_restart.py"] = Path("scripts/check_a3_p2d_restart.py").read_bytes()
    files["Checks/P2D-restart.csv"] = (",".join(HEADER) + "\n").encode()
    files["README.md"] = Path("docs/manufacturing/a3-reset-p2d.md").read_bytes()
    include(files, root, cli)
    from check_p2d_routing import include as routing_report

    routing_report(files, root)
    spi_report(files, root, compare(root))
    charge_report(files, root, ocp)
    core_report(files, root, cli)
    save(root / "P2D.zip", files)
    with ZipFile(root / "P2D.zip") as z:
        assert z.testzip() is None
    out = P2.with_name("A3-NTC-RAMP-R4-P2D.zip")
    out.write_bytes((root / "P2D.zip").read_bytes())
    out.with_suffix(".svg").write_bytes(svg)
    Path("docs/data/a3-reset-p2d.json").write_bytes(files["Checks/restart.json"])
    print(out, geo, flush=True)


def build(root, cli, ocp):
    from check_a3_reset_dc import screen
    from check_a3_reset_thermal import audit as thermal
    from package_a3_ntc_r4 import readback
    from stage_a3_p2d import export_models, stage

    if root.exists() and any(root.iterdir()):
        raise ValueError("Use an empty directory under build")
    stage(root, cli)
    export_models(root, cli, ocp)
    thermal(root, cli, 296)
    screen(root)
    files = inputs(root, cli)
    readback(cli, root / "checked.zip", files, root, plated=646)
    save(root / "layers.zip", files)
    cap_screen(root)
    publish(root, cli, ocp)


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise RuntimeError("Enable assertions for hardware checks")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cli", default="kicad-cli")
    parser.add_argument("--ocp-python", required=True)
    opts = parser.parse_args()
    build(opts.folder, opts.cli, opts.ocp_python)
