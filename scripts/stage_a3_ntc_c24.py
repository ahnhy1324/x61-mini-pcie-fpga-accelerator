"""Build a separate, non-orderable C24 layout trial using three existing library lands."""

import argparse
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from check_a3_ntc_slot import RFQ
from route_card_a3 import fill_zones_guarded, track_key
from stage_card_direct_monitor import draw, mm

NET = "SERDES_2V5"
PLACES = {"C24": ("C77", 115.08, 106.0), "C82": ("C161", 115.285, 106.87), "C83": ("C161", 115.285, 107.62)}
ROOT = "Hardware/Card/"


def stamp(folder):
    for name in folder.glob("*.kicad_sch"):
        original = name.read_text(encoding="utf8")
        src, count = re.subn(r'\(rev "A3(?: NTC)?"\)', '(rev "NTC-C24-EVAL")', original)
        assert count == 1
        src = src.replace('(date "2026-09-05")', '(date "2026-12-27")')
        name.write_text(src, encoding="utf8", newline="\n")


def change(board, folder, ref, sibling, x, y):
    old = board.FindFootprintByReference(ref)
    assert old.FindPadByNumber("1").GetNetname() == NET
    part = board.FindFootprintByReference(sibling).Duplicate()
    part.SetPath(old.GetPath())
    part.SetReference(ref)
    part.SetPosition(mm((x, y)))
    part.SetOrientationDegrees(0.0)
    for k, net in [("1", NET), ("2", "GND")]:
        part.FindPadByNumber(k).SetNet(board.FindNet(net))
    path = folder / ("filters.kicad_sch" if ref == "C24" else "decoupling.kicad_sch")
    src = path.read_text(encoding="utf8")
    start = src.index(f'(property "Reference" "{ref}"')
    end = src.index('(pin "1"', start)
    block = src[start:end]
    for field in ("Value", "Footprint"):
        value = part.GetValue() if field == "Value" else "x61:" + str(part.GetFPID().GetLibItemName())
        block, n = re.subn(r'(\(property "' + field + r'" )"[^"]+"', r'\1"' + value + '"', block)
        assert n == 1
    for q in part.GetFields():
        if q.GetName() in ("Manufacturer", "MPN", "HeightMax", "HeightMax_mm", "Datasheet"):
            block += f'(property "{q.GetName()}" "{q.GetText()}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))\n      '
    path.write_text(src[:start] + block + src[end:], encoding="utf8", newline="\n")
    board.Delete(old)
    board.Add(part)


def stage(folder):
    with ZipFile(RFQ) as z:
        for item in z.namelist():
            if item.startswith(ROOT) and not item.endswith("/"):
                target = folder / item[len(ROOT) :]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(item))
    stamp(folder)
    path = folder / "x61_accel.kicad_pcb"
    board = pcb.LoadBoard(str(path))
    keep = {}
    removed = []
    for tr in list(board.GetTracks()):
        via = tr.Type() == pcb.PCB_VIA_T
        start = pcb.ToMM(tr.GetStart())
        name = tr.GetNetname()
        if (
            name == NET
            and (
                (via and start == (108.3, 73.725))
                or (
                    not via
                    and (
                        tr.GetLayerName() == "In3.Cu"
                        or tr.GetLayer() == pcb.B_Cu
                        and (start[0] > 110 or start[1] < 80)
                    )
                )
            )
        ) or (
            name == "GND"
            and tr.GetLayer() == pcb.B_Cu
            and start
            in [
                (107.5, 75.275),
                (107.5, 76.0),
                (115.4, 107.96),
                (115.5, 107.96),
                (115.56, 106.0),
                (116.18, 106.0),
            ]
        ):
            removed.append([name, tr.GetLayerName(), start, pcb.ToMM(tr.GetEnd())])
            board.Delete(tr)
        else:
            keep[tr.m_Uuid.AsString()] = track_key(tr)
    assert len(removed) == 23, removed
    for ref, placement in PLACES.items():
        change(board, folder, ref, *placement)
    draw(board, NET, pcb.B_Cu, 0.18, (114.6, 106.0), (114.6, 106.46), (115.01, 106.87), (115.01, 107.62))
    draw(board, "GND", pcb.B_Cu, 0.18, (115.56, 106.02), (116.2, 106.02))
    draw(board, "GND", pcb.B_Cu, 0.18, (115.56, 107.62), (115.56, 106.87), (115.56, 106.02))
    board.GetTitleBlock().SetRevision("A3 NTC C24 evaluation")
    board.BuildConnectivity()
    fill_zones_guarded(board)
    tracks = {t.m_Uuid.AsString(): track_key(t) for t in board.GetTracks()}
    assert all(tracks[k] == v for k, v in keep.items())
    project = path.with_suffix(".kicad_pro")
    settings = project.read_bytes()
    try:
        pcb.SaveBoard(str(path), board)
    finally:
        project.write_bytes(settings)
    print(
        len(keep),
        "tracks/vias unchanged,",
        len(removed),
        "removed,",
        len(tracks) - len(keep),
        "new",
        flush=True,
    )
    return path


def trial_mesh(path, extra_ground=()):
    from extract_a3_ntc_aux import GROUND, MODELS, RAILS, ground_rows, solve

    board = pcb.LoadBoard(str(path))
    raw = (path.parent / "net.xml").read_bytes()
    total = {}
    for label, (area, tol) in MODELS.items():
        m = {
            "GND": solve(
                board,
                path,
                "GND",
                " ".join("J1." + k for k in GROUND),
                " ".join([*ground_rows(raw), *extra_ground]),
                area,
                tol,
            )
        }
        m.update({rail: solve(board, path, rail, src, dst, area / 2) for rail, (src, dst) in RAILS.items()})
        total[label] = m
        (path.parent / "trial-mesh.json").write_text(json.dumps(total, allow_nan=False), encoding="utf8")


def generate(path, cli):
    base = path.parent
    plots = base / "CAM"
    plots.mkdir(exist_ok=True)
    layers = [
        "F.Cu",
        *[f"In{n}.Cu" for n in range(1, 7)],
        "B.Cu",
        "F.Mask",
        "B.Mask",
        "F.Paste",
        "B.Paste",
        "F.Silkscreen",
        "B.Silkscreen",
        "Edge.Cuts",
    ]

    def run(fmt, out, *args):
        subprocess.run(
            [cli, "pcb", "export", fmt, *args, "-o", out, path], check=True, stdout=subprocess.DEVNULL
        )

    run(
        "gerbers",
        str(plots) + "/",
        "--layers",
        ",".join(layers),
        "--no-protel-ext",
        "--precision",
        "6",
        "--subtract-soldermask",
    )
    run(
        "drill",
        str(plots) + "/",
        "--format",
        "excellon",
        "--excellon-units",
        "mm",
        "--excellon-separate-th",
        "--excellon-oval-format",
        "route",
    )
    from repair_ipcd356_via_mask import repair

    run("ipcd356", base / "native.ipc")
    (base / "logical.ipc").write_bytes(repair(path, (base / "native.ipc").read_bytes()))
    run("pos", base / "positions.csv", "--format", "csv", "--units", "mm", "--exclude-dnp")
    assert len(list(plots.glob("*.gbr"))) == 15
    subprocess.run(
        [cli, "sch", "export", "pdf", "-o", base / "A3-NTC-C24-trial.pdf", path.with_suffix(".kicad_sch")],
        check=True,
        stdout=subprocess.DEVNULL,
    )


def verify_cam(path, updated=frozenset(), added=None, moves=None):
    moves = moves or {}
    added = added or {}
    import csv
    from io import BytesIO, StringIO

    from check_a3_ntc_cam_connectivity import faults, recover
    from check_a3_ntc_process import (
        bare_board_test,
        csv_text,
        stencil_geometry,
        via_bores_in_lands,
    )
    from check_card_core_monitor_connectivity import read_netlist

    folder = path.parent
    board = pcb.LoadBoard(str(path))
    n, parts = read_netlist(folder / "net.xml")

    def rows(data):
        return list(csv.DictReader(StringIO(data.decode("utf-8-sig"))))

    with ZipFile(RFQ) as z:
        original, old_parts = read_netlist(BytesIO(z.read("Checks/net.xml")))
        expected = {k: set(v) for k, v in original.items()}
        for ref, sibling in added.items():
            for pin in ("1", "2"):
                (name,) = [k for k, v in original.items() if (sibling, pin) in v]
                expected[name].add((ref, pin))
        assert n == expected and len(n) == 429 and parts.keys() == old_parts.keys() | added.keys()
        assert {k for k in old_parts if parts[k] != old_parts[k]} == PLACES.keys() | updated
        filled = rows(z.read("CAM/A3-via-in-pad.csv"))
        bom = rows(z.read("Assembly/A3-NTC-BOM-QUOTATION.csv"))
        cpl = rows(z.read("Assembly/A3-NTC-CPL-QUOTATION.csv"))
        old = {
            (round(float(r["CAD x mm"]), 6), round(float(r["CAD y mm"]), 6))
            for r in rows(z.read("CAM/A3-NTC-all-via-process.csv"))
        }
    vias, overlap = via_bores_in_lands(board)
    assert moves.keys() <= old
    old = {moves.get(p, p) for p in old}
    assert old - set(vias) == {(108.3, 73.725)} and set(vias) < old
    coords = set()
    for r in filled:
        pos = float(r["CAD X mm"]), float(r["CAD Y mm"])
        if pos in moves:
            pos = moves[pos]
            # Every relocated filled hole is exactly on the 1 um Excellon grid.
            assert all(x == round(x, 3) for x in pos)
            r["CAD X mm"], r["CAD Y mm"] = pos
            r["CAM X mm"], r["CAM Y mm"] = pos[0], -pos[1]
        r["Cu OD mm"] = pcb.ToMM(vias[pos].GetWidth(pcb.F_Cu))
        coords.add(pos)
        r["SMT lands"] = r["SMT lands"].replace("B.Cu C82.1", "B.Cu C24.1")
        if pos in overlap:
            assert " / ".join(sorted(overlap[pos])) == r["SMT lands"]
        for k in ["CAM X mm", "CAM Y mm"]:
            r[k] = float(r[k])
    assert overlap.keys() < coords <= vias.keys() and len(coords) == 190
    pos = {r["Ref"]: r for r in rows((folder / "positions.csv").read_bytes())}
    assert len(cpl) == len(bom) == 286 and set(pos) - {"J1", "J2"} - added.keys() == {
        r["Ref"] for r in cpl
    } == {r["Reference"] for r in bom}
    for ref in added:
        bom.append({"Reference": ref, "Qty": "1", "DNP": ""})
        cpl.append(pos[ref].copy())
    assert set(pos) - {"J1", "J2"} == {r["Ref"] for r in cpl} == {r["Reference"] for r in bom}
    for r in bom:
        ref = r["Reference"]
        if ref in updated or ref in added:
            v, f, m = parts[ref]
            p = board.FindFootprintByReference(ref)
            assert p.GetFieldByName("MPN").GetText() == m and p.GetValue() == v
            r.update(
                {
                    "Value": v,
                    "Footprint": f,
                    "Manufacturer": p.GetFieldByName("Manufacturer").GetText(),
                    "MPN": m,
                    "Quote MPN": m,
                    "Quote MPN Source": p.GetFieldByName("Datasheet").GetText(),
                }
            )
        assert not board.FindFootprintByReference(ref).IsDNP()
        if ref in PLACES:
            v, f, m = parts[ref]
            donor = next(q for q in bom if q["Reference"] == PLACES[ref][0])
            r.update({**donor, "Reference": ref})
            assert (r["Value"], r["Footprint"], r["Quote MPN"]) == (v, f, m)
    for r in cpl:
        ref = r["Ref"]
        if ref not in PLACES and ref not in updated and ref not in added:
            assert r == pos[ref], (r, pos[ref])
        else:
            r.update(pos[ref])
            assert (r["Val"], "x61:" + r["Package"]) == (parts[ref][0], "x61:" + parts[ref][1].split(":")[1])
    cam = {
        "CAM/" + p.name: p.read_bytes()
        for p in (folder / "CAM").iterdir()
        if p.suffix in (".gbr", ".drl", ".gbrjob")
    }
    cam.update(
        {
            "CAM/A3-via-in-pad.csv": csv_text(filled),
            "CAM/A3-60R.ipc": (folder / "logical.ipc").read_bytes(),
            "Checks/net.xml": (folder / "net.xml").read_bytes(),
        }
    )
    physical = bare_board_test(cam)
    test = json.loads(physical["Checks/A3-bare-board-test.json"])
    assert (test["logical_ipc_net_groups"], test["physical_test_net_groups"]) == (429, 422)
    del cam["CAM/A3-60R.ipc"]
    cam["CAM/C24-trial.ipc"] = physical["CAM/A3-60R.ipc"]
    stencil, paste = stencil_geometry(cam, filled, cpl)
    cam["Assembly/C24-trial-BOM.csv"] = csv_text(bom)
    cam["Assembly/C24-trial-CPL.csv"] = csv_text(cpl)
    for name, gbr in paste.items():
        cam["Assembly/Stencil-Review/" + name.replace("A3-NTC", "C24-trial")] = gbr
    for name in ("erc.json", "drc.json", "logical.ipc"):
        cam["Checks/" + name] = (folder / name).read_bytes()
    with ZipFile(folder / "CAM-review.zip", "w", compression=8) as z:
        for k, v in cam.items():
            z.writestr(k, v)
    with ZipFile(folder / "CAM-review.zip") as z:
        contacts, stats = recover(z)
    assert faults(contacts) == ({}, {})
    assert stats["unprobed_islands"] == 0 and stats["conductors"] == 422 and stats["npth"] == 2
    assert stats["barrel_contacts"] == {8: 660} and stats["plated_drills"] == 660
    assert all(q[2] for q in stats["pads_over_bores"])
    stats.update(
        {
            "ipc_contacts": len(contacts),
            "opens": 0,
            "shorts": 0,
            "stencil": stencil,
            "type_vii": len(filled),
            "smt": len(cpl),
        }
    )
    (folder / "cam-check.json").write_text(
        json.dumps(stats, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )
    print(len(contacts), "IPC contacts", stats["barrel_contacts"], len(filled), "Type VII", flush=True)


def check(path, cli):
    folder = path.parent
    sch = path.with_suffix(".kicad_sch")

    def run(*args):
        subprocess.run([cli, *args], check=True)

    run("sch", "erc", "--format", "json", "--output", folder / "erc.json", sch)
    run("sch", "export", "netlist", "--format", "kicadxml", "--output", folder / "net.xml", sch)
    run(
        "pcb",
        "drc",
        "--all-track-errors",
        "--schematic-parity",
        "--format",
        "json",
        "--output",
        folder / "drc.json",
        path,
    )
    erc = json.loads((folder / "erc.json").read_bytes())
    drc = json.loads((folder / "drc.json").read_bytes())
    errors = [q for s in erc["sheets"] for q in s["violations"]] + [
        q for k in ("violations", "unconnected_items", "schematic_parity") for q in drc[k]
    ]
    for row in errors[:8]:
        print(row["type"], row["description"], [q["description"] for q in row["items"]])
    assert not errors and len(erc["sheets"]) == 18


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    args = ap.parse_args()
    assert args.folder.resolve().is_relative_to(Path("build").resolve())
    path = stage(args.folder)
    check(path, args.cli)
    generate(path, args.cli)
    verify_cam(path)
    trial_mesh(path)
