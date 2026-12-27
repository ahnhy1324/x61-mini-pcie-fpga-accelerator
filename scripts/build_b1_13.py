"""Build and check the B1.13 Mini POR jig against B1.12 and the P2C card."""

import argparse
import json
import re
import subprocess
from io import BytesIO
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import check_b1_13 as capture
import numpy as np
from build_b1_mini_startup import (
    ROOT,
    TIMER_NATIVE,
    TIMER_REVIEW,
    drill_positions,
    export,
    json_bytes,
    original_files,
    read_netlist,
    zip_bytes,
)
from check_a3_ntc_slot import DIVIDER, FINGERS
from check_a3_reset_startup import draw
from check_b1_12_supply import extract
from package_b1_p2c import BENCH, P2, verify
from stage_b1_13 import PARTS, RDY, G, stage

DEST = TIMER_REVIEW / "B1.13-MINI-POR.zip"
DATA = ROOT / "docs/data/b1-13-mini-por.json"
DOC = ROOT / "docs/manufacturing/b1-13-mini-por.md"


def inspect(svg):
    s = svg.read_text(encoding="utf8")
    tracks = []
    hits = []
    allboxes = []
    for g in re.findall('<g style="fill:none;\\s*stroke:#([\\da-fA-F]+);[^>]*>(.*?)</g>', s, re.DOTALL):
        if g[0].lower() not in ("009600", "00a000", "008000"):
            continue
        tracks.extend(
            [
                tuple(map(float, pt))
                for pt in re.findall(r"M\s*([\d.]+)[, ]([\d.]+)\s*L\s*([\d.]+)[, ]([\d.]+)", g[1])
            ]
        )
    for box in re.findall(
        r'<path style="fill:none;\s*stroke:#840000;[^>]*?d="M ([\d.,\s]+)Z"', s, re.DOTALL
    ):
        points = [tuple(map(float, x)) for x in re.findall(r"([\d.]+),([\d.]+)", box)]
        if len(points) < 5:
            continue
        x, y = points[0]
        a, b = zip(*points)
        l, t, r, d = min(a), min(b), max(a), max(b)
        allboxes.append((x, y, l, t, r, d))
        for X, Y, A, B in tracks:
            if min(r, max(X, A)) >= max(l, min(X, A)) and min(d, max(Y, B)) >= max(t, min(Y, B)):
                u = max(l + 0.05, min(X, A))
                v = max(t + 0.05, min(Y, B))
                if u <= min(r - 0.05, max(X, A)) and v <= min(d - 0.05, max(Y, B)):
                    hits.append((x, y, l, t, r, d, X, Y, A, B))
    return allboxes, tracks, hits


def labels(folder, cli):
    target = folder.parent / "svgs"
    subprocess.run(
        [
            cli,
            "sch",
            "export",
            "svg",
            "-o",
            str(target) + "/",
            (folder / TIMER_NATIVE).with_suffix(".kicad_sch"),
        ],
        check=True,
    )
    checked = {}
    for path in sorted(target.glob("*.svg")):
        boxes, wires, hits = inspect(path)
        pairs = [
            (a, b)
            for a, b in combinations(boxes, 2)
            if min(a[4], b[4]) > max(a[2], b[2]) + 0.02 and min(a[5], b[5]) > max(a[3], b[3]) + 0.02
        ]
        assert not hits and not pairs, (path, hits, pairs)
        checked[path.stem] = {
            "labels": len(boxes),
            "wires": len(wires),
            "wire_hits": len(hits),
            "label_hits": len(pairs),
        }
    assert len(checked) == 10 and sum(p["labels"] for p in checked.values()) == 325
    return checked


def contact(rig, card, minimum):
    """Force R7 to 500 mA. Solve mOhm times A for mV, including one 75 mOhm return."""
    local = np.array(rig["local_ports_A"])
    load = 0.5 - sum(local)
    margins = {}
    for g, m in rig["meshes"].items():
        a = np.array(card[g]["SLOT_3V3"]["transfer_mOhm"])
        b = np.array(m["R7_to_JM1_mOhm"])
        sense = np.array(m["sense_mOhm"]["R28.1"])
        points = {}
        for n in (5, 4, 3):
            records = []
            for ix in combinations(range(5), n):
                for r in product([0.1, 75], repeat=n):
                    mat = (a[:5, :5] + b[:5, :5])[np.ix_(ix, ix)] + np.diag(r)
                    offset = (b[:5, 5:] @ local - a[:5, 5] * DIVIDER)[list(ix)]
                    col = np.ones((n, 1))
                    sol = np.linalg.solve(
                        np.block([[mat, -col], [col.T, np.zeros((1, 1))]]), np.r_[-offset, load]
                    )
                    current = np.zeros(5)
                    current[list(ix)] = sol[:-1]
                    delta = sol[-1] - sense @ np.r_[current, local] + 75 * load
                    j1 = delta - min((a @ np.r_[current, -DIVIDER, 0])[list(ix)])
                    records.append((j1, delta, max(current) * 1000))
            j1, u33, peak = map(max, zip(*records))
            points[str(n)] = {
                "cases": len(records),
                "J1_mV": j1,
                "U33_mV": u33,
                "contact_mA": peak,
                "J1_residual_mV": (minimum - 3.003) * 1e3 - j1,
                "U33_residual_mV": (minimum - 3.003) * 1e3 - u33,
            }
        margins[g] = points
        assert points["5"]["U33_residual_mV"] > 0
    return {
        "local_A": local.tolist(),
        "pins": FINGERS,
        "contact_mOhm": [0.1, 75],
        "return_mOhm": 75,
        "meshes": margins,
    }


def comparison(files, board_data):
    with ZipFile(BENCH) as prev:
        nets, bom = read_netlist(BytesIO(prev.read("Verification/net.xml")))
        nets[G].remove(("R69", "2"))
        nets[RDY].add(("R69", "2"))
        new, parts = read_netlist(BytesIO(files["Verification/net.xml"]))
        assert nets == new and parts == {**bom, **PARTS}

        def body(b):
            return (
                b.split(b"DATA;", 1)[1]
                .split(b"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION", 1)[0]
                .replace(b"B1.12", b"B1.13")
            )

        solids = body(prev.read("Assembly/B1.12-assembly.step"))
        assert len(solids) > 10000000 and solids == body(files["Assembly/B1.13-assembly.step"])

        def drawing(data):
            return [
                line
                for line in data.splitlines()
                if not line.startswith((b"%TF.CreationDate", b"%TF.ProjectId", b"G04 Created"))
            ]

        same = []
        for k, v in files.items():
            if k.endswith(("_Paste.gbr", "_Mask.gbr", "Edge_Cuts.gbr", "B_Silkscreen.gbr")):
                assert drawing(v) == drawing(prev.read(k))
                same.append(Path(k).stem.split("-")[-1])
            if k.endswith(".drl"):
                was, now = drill_positions(prev.read(k)), drill_positions(v)
                assert not now - was
                assert [(p, d) for _, p, d in (was - now).elements()] == (
                    [] if k.endswith("-NPTH.drl") else [((92.1, 163.15), 0.3)]
                )
        assert len(same) == 6
    with ZipFile(P2) as card:
        d = json.loads(card.read("Checks/P2-startup.json"))
    time = capture.timing()
    s = d["schedule"]
    profile = s["RT"]["100"]["stress"]
    rate = 19.4 * 1000 * 0.8 * 4 / 8
    offset = profile["TP1_ms"] + 33 + s["initial_ms"] + s["reserve_ms"]
    done = offset + 163840 / rate
    assert abs(done - profile["clocks"]["19.4"]["example_ms"]) < 1e-8
    for item in time["ramps"].values():
        item["done_margin_ms"] = item["ready_ms"][0] - done
    mesh = board_data["mesh"]
    power = board_data["power"]["cases"]["bench_max_controlled"]
    assert power["source_V"] == capture.common.SUPPLY[0] and power["R7_upper_mA"] < 500
    assert power["min_rise_us"]["U46"] == capture.common.TP10_MIN_US
    floor = {}
    for step, m in mesh["meshes"].items():
        v = m["sense_mOhm"]["R28.1"]
        ports = mesh["local_ports_A"]
        sense = max(v[:5]) * (0.5 - sum(ports)) + sum(x * i for x, i in zip(v[5:], ports, strict=True))
        loss = (mesh["shunt_ohm"] + (m["JP1_to_R7_mOhm"] + mesh["ground_budget_mOhm"]) * 0.001) * 0.5
        floor[step] = power["source_V"] - 0.04 - loss - sense * 0.001
    return {
        "measured": False,
        "release": False,
        "unchanged_CAM": sorted(same),
        "identical_STEP_geometry": True,
        "timing": time,
        "offset_ms": offset,
        "bytes_per_ms": rate,
        "done_ms": done,
        "ramps": time["ramps"],
        "R28_1_floor_V": floor,
        "margin_to_U6_mV": 1000 * (min(floor.values()) - max(time["U6_V"])),
        "contacts": contact(mesh, d["card_mesh"], min(time["U6_V"])),
    }


def prepare(folder, cli, python):
    stem = folder / TIMER_NATIVE
    import build_b1_12 as old

    base = original_files()
    old.pcb.GetSettingsManager().LoadProject(str(stem.with_suffix(".kicad_pro")))
    board = old.pcb.LoadBoard(str(stem.with_suffix(".kicad_pcb")))
    files, checks = old.assembly(folder, base, board, cli, por=True)
    cam, plots, checks["fabrication"] = old.fabrication(folder, board, base, por=True)
    files.update(cam)
    checks["step"] = old.step_models(python, folder, base, files["Assembly/CPL.csv"], revision="B1.13")
    with ZipFile(BENCH) as prev:
        for k in prev.namelist():
            if k.startswith(("hardware/", "review/3d/vendor/")):
                files[k] = (folder / k).read_bytes()
    for key in ("net.xml", "ERC.json", "DRC.json"):
        files["Verification/" + key] = (folder / key).read_bytes()
    files["Assembly/B1.13-assembly.step"] = (folder / "B1.13-assembly.step").read_bytes()
    files["Review/B1.13.pdf"] = (folder / "B1.13-schematic.pdf").read_bytes()
    files["Review/B1.13-Mini-por.png"] = old.picture(plots, checks["fabrication"], por=True)
    files["Review/B1.13-top.png"] = old.render(folder, cli, revision="B1.13")
    with ZipFile(BytesIO(zip_bytes(files))) as bench, ZipFile(P2) as card:
        checks["probes"] = {"B1.13": verify(bench, "B1.13"), "P2C": verify(card, "P2C")}
    files["Verification/B1.13.json"] = json_bytes(checks)
    (folder.parent / "checked.zip").write_bytes(zip_bytes(files))


def reconstruct(files):
    """Join connected copper and drilled walls without reading net attributes."""
    from check_a3_ntc_cam_connectivity import Flash, Line, LineString, faults, recover

    def inject(layer, objects, drawn):
        if layer != "F":
            return
        # Open a middle segment of the R69 return. Bridge R70's supply and DIV.
        (cut,) = [
            i
            for i, x in enumerate(objects)
            if isinstance(x, Line) and {(x.x1, x.y1), (x.x2, x.y2)} == {(93.175, -161.525), (95.4, -159.3)}
        ]
        drawn.pop(cut)
        pads = [(x.x, x.y) for x in objects if isinstance(x, Flash) and x.attrs.get(".P", ("",))[0] == "R70"]
        assert len(pads) == 2
        drawn.append(LineString(pads).buffer(0.06))

    with ZipFile(BytesIO(zip_bytes({k: v for k, v in files.items() if k.startswith("CAM/")}))) as cam:
        layers = ("F", "In1", "In2", "B")
        pins, stats = recover(cam, stem="pcie_interface_bench", layers=layers)
        assert faults(pins) == ({}, {})
        assert len(pins) == 1015 and stats["conductors"] == 197 and stats["unprobed_islands"] == 0
        assert stats["barrel_contacts"] == {4: 527} and stats["npth"] == 10 and not stats["pads_over_bores"]
        failed, _ = recover(cam, stem="pcie_interface_bench", layers=layers, mutate=inject)
        opens, shorts = faults(failed)
        assert set(opens) == {"M_RESET_READY"} and list(shorts.values()) == [["M_3V3", "M_TIMER_DIV"]], (
            opens,
            shorts,
        )
        stats.update(
            opens=0,
            shorts=0,
            ipc_contacts=len(pins),
            synthetic_open=list(opens),
            synthetic_short=list(shorts.values()),
        )
        return stats


def package(folder, cli):
    with ZipFile(folder.parent / "checked.zip") as stage_zip:
        files = {k: stage_zip.read(k) for k in stage_zip.namelist()}
    checks = json.loads(files["Verification/B1.13.json"])
    checks["mesh"] = json.loads((folder / "mesh.json").read_bytes())
    checks["power"] = json.loads((folder / "power.json").read_bytes())
    checks["labels"] = labels(folder, cli)
    checks["comparison"] = comparison(files, checks)
    checks["recovered"] = reconstruct(files)
    files["Verification/B1.13.json"] = json_bytes(checks)
    files["Verification/B1.13-events.csv"] = (",".join(capture.FIELDS) + "\n").encode()
    for name in ("check_b1_p2c", "check_a3_reset_capture", "check_b1_13"):
        files["Verification/" + name + ".py"] = (ROOT / "scripts" / (name + ".py")).read_bytes()
    files["START-HERE.md"] = DOC.read_bytes().split(b"<!-- online -->")[0]
    encoded = zip_bytes(files)
    with ZipFile(BytesIO(encoded)) as z:
        assert z.testzip() is None and set(z.namelist()) == set(files)
    DEST.write_bytes(encoded)
    DATA.write_bytes(files["Verification/B1.13.json"])
    for name in ("B1.13-top.png", "B1.13-Mini-por.png"):
        (TIMER_REVIEW / name).write_bytes(files["Review/" + name])
    print(DEST, len(files), len(encoded))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cli", type=Path, required=True)
    cli.add_argument("--step-python", type=Path, required=True)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("Verification requires assertions")
    cli = args.cli.resolve()
    with TemporaryDirectory(dir=ROOT / "build") as temp:
        folder = Path(temp) / "open"
        folder.mkdir()
        stem = stage(folder)
        export(cli, folder, stem, "B1.13")
        subprocess.run(
            [cli, "pcb", "export", "ipcd356", "-o", folder / "raw.ipc", stem.with_suffix(".kicad_pcb")],
            check=True,
        )
        prepare(folder, cli, args.step_python.resolve())
        with ZipFile(P2) as z:
            d = json.loads(z.read("Checks/P2-startup.json"))
        rig = extract(folder)
        (folder / "mesh.json").write_text(json.dumps(rig, indent=2))
        power = draw(d["card_mesh"], d["banks"], rig, d["PWM_V"], d["monitor_V"], d["schedule"])
        (folder / "power.json").write_text(json.dumps(power, indent=2))

        package(folder, cli)


if __name__ == "__main__":
    main()
