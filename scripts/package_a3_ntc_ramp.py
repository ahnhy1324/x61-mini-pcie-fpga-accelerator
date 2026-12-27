"""Build a self-contained RAMP design evaluation. Check CAM continuity independently of the layout."""

import argparse
import csv
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from build_a3_ntc_signal_drills import proximity
from check_a3_drill_envelope import write_all_via_screen_from_centers
from check_a3_ntc_aux_vias import check_lands, high_speed, planes, routing
from check_a3_ntc_cam_connectivity import drill_data, faults, recover
from check_a3_ntc_process import (
    bare_board_test,
    csv_text,
    stencil_geometry,
    via_bores_in_lands,
)
from check_a3_ntc_slot import RFQ
from check_card_core_monitor_connectivity import read_netlist
from shapely.affinity import rotate
from shapely.geometry import LineString, Point

BASE = RFQ.parent / "A3-NTC-AUX-ENGINEERING.zip"
ART = RFQ.parent / "A3-NTC-RAMP"
PCB = "Hardware/Card/x61_accel.kicad_pcb"


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def dump(x):
    return (json.dumps(x, indent=1, allow_nan=False) + "\n").encode()


def design(root, files):
    src = root / "local"
    board = pcb.LoadBoard(str(src / "x61_accel.kicad_pcb"))
    with ZipFile(BASE) as z:
        before = root / "aux.kicad_pcb"
        before.write_bytes(z.read(PCB))
        old = pcb.LoadBoard(str(before))
        assert high_speed(old) == high_speed(board)
        base, old_parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
        bom = {r["Reference"]: r for r in rows(z.read("Assembly/AUX-trial-BOM.csv"))}
        cpl = {r["Ref"]: r for r in rows(z.read("Assembly/AUX-trial-CPL.csv"))}
        for k in z.namelist():
            if k.startswith("review/3d/vendor/"):
                files[k] = z.read(k)
        files["Rework/R173-only.csv"] = z.read("Rework/R173-only.csv")
    xml = src / "net.xml"
    nets, parts = read_netlist(xml)
    add = {"U46", "C172", "R183"}
    r4 = "C173" in parts
    if r4:
        add = {"U46", "U47", "C172", "C173", "C174", "Q1"}
        for index in (old_parts, cpl, bom):
            index.pop("R3")
    assert parts.keys() == old_parts.keys() | add
    changed = {r for r in old_parts if old_parts[r] != parts[r]}
    lands = set()
    if r4:
        from a3_ntc_lands import package as land_name

        lands = {r for r, p in bom.items() if p["Quote MPN"].startswith(("GRM", "GRT", "GJM"))} | {"C166"}
        assert len(lands) == 110 and len(changed) == 192
        assert changed - lands == {"R14", "U7", "R5"} | {r for r in bom if not bom[r]["MPN"] and r not in lands}
        assert {r for r in old_parts if parts[r][1] != old_parts[r][1]} <= lands
        assert bom["U11"]["Quote MPN"] == "FT232HQ"
        bom["U11"]["Quote MPN"] = "FT232HQ-REEL"
        for r, row in bom.items():
            if r not in {"C24", "C144", "C147", "C167", "R14", "R5", "U7"}:
                assert row["Quote MPN"] == parts[r][2], r
        assert {r for r in old_parts if parts[r][0] != old_parts[r][0]} == {
            "R14", "R5", "U7",
            "C24",
            "C144",
            "C147",
            "C167",
        }
        for ref in lands | {"C172", "C173", "C174"}:
            value, fp, mpn = parts[ref]
            assert fp == "x61:" + land_name(ref, mpn)
            if ref in bom and ref not in ("C24", "C144", "C147", "C167"):
                assert mpn == bom[ref]["Quote MPN"] and value == bom[ref]["Value"], ref
    else:
        assert changed == {"R180", "C24", "C147"}
    expected = {k: set(s) for k, s in base.items()}
    expected["RAMP_2V5"] = {("FB1", "1"), ("FB2", "1"), ("TP10", "1")}
    expected["RAW_2V5"] -= expected["RAMP_2V5"]
    expected["RAW_2V5"].update(("U46", str(i)) for i in (1, 2, 3, 4))
    expected["RAMP_2V5"].update(("U46", str(i)) for i in (6, 7, 8))
    expected["GND"].update({("C172", "2"), ("U46", "5"), ("U46", "9")})
    expected["PG_AUX"].add(("R183", "1"))
    expected["/filters/AUX_GATE"] = {("R183", "2"), ("C172", "1"), ("U46", "10")}
    if r4:
        from check_a3_clkreq import replace_strap

        replace_strap(expected)
        from check_a3_perst import reset_supply
        reset_supply(expected)
        expected["PG_AUX"].remove(("R183", "1"))
        expected["PG_AUX"].add(("U47", "3"))
        expected["/filters/AUX_GATE"] = {("U47", "4"), ("U46", "10")}
        expected["SELECTED_3V3"].update({("U47", "1"), ("U47", "6"), ("C174", "1")})
        expected["/filters/CT_AUX_PG"] = {("U47", "5"), ("C172", "1")}
        expected["RAW_2V5"].remove(("U46", "4"))
        expected["unconnected-(U46-PG-Pad4)"] = {("U46", "4")}
        expected["GND"].remove(("U46", "9"))
        expected["GND"].update({("U47", "2"), ("C173", "2"), ("C174", "2")})
        expected["/filters/AUX_CT"] = {("U46", "9"), ("C173", "1")}
    assert nets == expected and len(nets) == (434 if r4 else 431)
    positions = {
        r["Ref"]: r for r in rows((src / "positions.csv").read_bytes()) if r["Ref"] not in ("J1", "J2")
    }
    assert positions.keys() == cpl.keys() | add == bom.keys() | add and len(positions) == (294 if r4 else 292)
    for ref, row in cpl.items():
        assert parts[ref][0] == positions[ref]["Val"] and parts[ref][1].endswith(
            ":" + positions[ref]["Package"]
        )
        if ref not in {"C17", "C18"} | (
            {"C32", "R4", "R5", "R22", "R120", "R23", "R25", "R26", "R112", "R113", "R171", "R182"} if r4 else set()
        ):
            assert all(row[k] == positions[ref][k] for k in ("PosX", "PosY", "Rot", "Side")), ref
    assert {r for r in cpl if cpl[r] != positions[r]} == (lands & changed & cpl.keys()) | {
        "C17",
        "C18",
        "C24",
        "C147",
    } | ({"R14", "R4", "R5", "U7", "R22", "R120", "R23", "R25", "R26", "R112", "R113", "R171", "R182"} if r4 else {"R180"})
    for ref, pos in positions.items():
        value, footprint, mpn = parts[ref]
        part = board.FindFootprintByReference(ref)
        assert (
            part.GetValue() == pos["Val"] == value
            and footprint.endswith(":" + pos["Package"])
            and not part.IsDNP()
        )
        if ref in add | lands | {"R180", "C24", "C147"} or (r4 and ref in changed):
            assert part.GetFieldByName("MPN").GetText() == mpn
            bom[ref] = {
                "Reference": ref,
                "Value": value,
                "Footprint": footprint,
                "Manufacturer": part.GetFieldByName("Manufacturer").GetText(),
                "MPN": mpn,
                "Qty": 1,
                "DNP": "",
                "Quote MPN": mpn,
                "Quote MPN Source": part.GetFieldByName("Datasheet").GetText()
                or bom[ref]["Quote MPN Source"],
            }
        assert bom[ref]["Quote MPN"] and bom[ref]["Value"] == value
        if r4:
            assert bom[ref]["MPN"] == bom[ref]["Quote MPN"] == mpn == part.GetFieldByName("MPN").GetText()
            assert (
                bom[ref]["Manufacturer"] == part.GetFieldByName("Manufacturer").GetText()
                and bom[ref]["Manufacturer"]
            )
    files["Assembly/RAMP-BOM.csv"] = csv_text([bom[k] for k in sorted(bom)])
    files["Assembly/RAMP-CPL.csv"] = csv_text([positions[k] for k in sorted(positions)])
    files["Checks/net.xml"] = xml.read_bytes()
    for f in src.rglob("*"):
        if f.is_file() and (
            f.suffix in (".kicad_sch", ".kicad_sym", ".kicad_pcb", ".kicad_mod", ".kicad_dru", ".kicad_pro")
            or f.name in ("sym-lib-table", "fp-lib-table")
        ):
            files["Hardware/Card/" + f.relative_to(src).as_posix()] = f.read_bytes()
    for name in (
        "drc.json",
        "erc.json",
        "trial-mesh.json",
        "trial-input.json",
        "power-check.json",
        "logical.ipc",
    ):
        files["Checks/" + name] = (src / name).read_bytes()
    for f in (src / "CAM").iterdir():
        if f.suffix in (".gbr", ".drl", ".gbrjob"):
            files["CAM/" + f.name] = f.read_bytes()
    files["Drawings/RAMP.pdf"] = (src / "A3-NTC-C24-trial.pdf").read_bytes()
    files["review/3d/vendor/RYZ0010A-envelope.step"] = (
        root / "step/review/3d/vendor/RYZ0010A-envelope.step"
    ).read_bytes()
    if r4:
        filename = "review/3d/vendor/CST3-envelope.step"
        files[filename] = (root / "step" / filename).read_bytes()
    files["Assembly/RAMP.step"] = (root / "step/ramp.step").read_bytes()
    files["Checks/step-check.json"] = (root / "step/step-check.json").read_bytes()
    for side in ("top", "bottom"):
        files["Drawings/" + side + ".png"] = (root / "step" / (side + ".png")).read_bytes()
    stats = {
        "net_count": len(nets),
        "installed": len(positions),
        "unchanged_high_speed": sum(high_speed(board).values()),
        "routing": routing(board),
    }
    assert all(stats["routing"][k] == 0 for k in ("overlaps", "sharp_joins", "unsupported_ends"))
    print(stats, flush=True)
    return board, stats, list(positions.values())


def drills(root, board, files, stats, *, expected_vias=None):
    via, overlap = via_bores_in_lands(board)
    layers = [(v, board.GetLayerName(v)) for v in board.GetEnabledLayers().CuStack()]
    stats["flashes"] = check_lands(layers, via, files)
    native = {
        p: (Point(p[0], -p[1]).buffer(pcb.ToMM(v.GetDrillValue()) / 2, quad_segs=48), True)
        for p, v in via.items()
    }
    for pad in board.GetPads():
        w, l = sorted(pcb.ToMM(pad.GetDrillSize()))
        if w <= 0:
            continue
        x, y = pcb.ToMM(pad.GetPosition())
        half = (l - w) / 2
        line = (
            Point(x, -y)
            if half == 0
            else rotate(
                LineString([(x - half, -y), (x + half, -y)]),
                pad.GetOrientationDegrees() - (90 if pad.GetDrillSize().y > pad.GetDrillSize().x else 0),
                origin=(x, -y),
            )
        )
        native[x, y] = (line.buffer(w / 2, quad_segs=48), pad.GetAttribute() == pcb.PAD_ATTRIB_PTH)

    class Data:
        def read(self, k):
            return files[k]

    holes = drill_data(Data())
    centers = {}
    for shape, plated in holes:
        x, y = shape.centroid.coords[0]
        (p,) = [p for p in native if math.dist(p, (x, -y)) < 0.002]
        match, kind = native[p]
        assert (
            kind == plated
            and shape.hausdorff_distance(match) < 0.002
            and abs(shape.area - match.area) < 1e-6
            and p not in centers
        )
        centers[p] = round(x, 6), round(-y, 6)
    count = expected_vias if expected_vias is not None else (648 if stats["net_count"] == 434 else 659)
    assert len(centers) == len(native) == count + 6 and len(via) == count
    table = root / "vias.csv"
    write_all_via_screen_from_centers(board, centers, overlap, table)
    records = rows(table.read_bytes())
    evidence, close = proximity(files, records, overlap)
    filled = []
    for r in records:
        p = float(r["CAD x mm"]), float(r["CAD y mm"])
        r["Type VII"] = p in overlap or p in close
        if not r["Type VII"]:
            continue
        filled.append(
            {
                "CAD X mm": p[0],
                "CAD Y mm": p[1],
                "CAM X mm": centers[p][0],
                "CAM Y mm": -centers[p][1],
                "CAD hole mm": float(r["design d mm"]),
                "Cu OD mm": float(r["land d mm"]),
                "SMT lands": " / ".join(sorted(overlap.get(p, ()))),
                "operation": "IPC-4761 Type VII",
                "basis": "SMT overlap" if p in overlap else "mask proximity",
                "nearby openings": " / ".join(sorted(close.get(p, ()))),
            }
        )
    stats["drills"] = {
        "count": len(centers),
        "overlap": len(overlap),
        "near": len(close),
        "type_vii": len(filled),
    }
    stats["tool"] = {
        s: {
            "ring_um": round(min(float(r["ring + " + s + "um"]) for r in records) * 1000 - 20, 4),
            "gap_um": round(min(float(r["gap + " + s + "um"]) for r in records) * 1000, 4),
        }
        for s in ("32", "40", "50")
    }
    print(stats["drills"], stats["tool"], flush=True)
    files["CAM/A3-via-in-pad.csv"] = csv_text(filled)
    files["Checks/RAMP-vias.csv"] = csv_text(records)
    files["Checks/RAMP-mask.csv"] = csv_text(evidence)
    return filled


def save(path, files):
    with ZipFile(path, "w", compression=8) as z:
        for k in sorted(files):
            z.writestr(k, files[k])


def package(root):
    files = {}
    board, stats, positions = design(root, files)
    filled = drills(root, board, files, stats)
    files["CAM/A3-60R.ipc"] = files["Checks/logical.ipc"]
    raw = bare_board_test(files)
    test = json.loads(raw["Checks/A3-bare-board-test.json"])
    print("CAM test groups", test["logical_ipc_net_groups"], test["physical_test_net_groups"], flush=True)
    expected = (434, 427) if stats["net_count"] == 434 else (431, 424)
    assert (test["logical_ipc_net_groups"], test["physical_test_net_groups"]) == expected
    del files["CAM/A3-60R.ipc"]
    files["CAM/RAMP.ipc"] = raw["CAM/A3-60R.ipc"]
    files["Checks/RAMP-bare-board-test.json"] = dump(test)
    stencil, paste = stencil_geometry(files, filled, positions)
    files["Checks/RAMP-stencil.json"] = dump(stencil)
    for name, layer in paste.items():
        files["Assembly/Stencil-Review/" + name.replace("A3-NTC", "RAMP")] = layer
    save(root / "review.zip", files)
    with ZipFile(root / "review.zip") as z:
        contacts, details = recover(z)
    print(
        len(contacts),
        details["conductors"],
        details["barrel_contacts"],
        details["unprobed_islands"],
        faults(contacts),
        flush=True,
    )
    assert (
        faults(contacts) == ({}, {})
        and details["unprobed_islands"] == 0
        and details["conductors"] == expected[1]
    )
    assert (
        details["npth"] == 2
        and details["barrel_contacts"] == {8: 652 if expected[0] == 434 else 663}
        and all(s[2] for s in details["pads_over_bores"])
    )
    stats.update(ipc_contacts=len(contacts), opens=0, shorts=0, copper=details)
    stats["planes"] = planes(
        root / "aux.kicad_pcb", root / "local/x61_accel.kicad_pcb", local_divider=stats["net_count"] == 434
    )
    if stats["net_count"] == 434:
        from check_a3_ntc_sense import sense_review

        stats["pcb_revision"] = "R4.10"
        proof, diagram = sense_review(board, root, stats["planes"])
        files["Checks/R4-sense.json"] = dump(proof)
        files["Drawings/R4-sense.svg"] = diagram
    files["Checks/RAMP-checks.json"] = dump(stats)
    (root / "cam.json").write_bytes(dump(stats))
    save(root / "review.zip", files)
    print(stats["planes"], flush=True)


def verify_rework(files, previous):
    """Compare two real RAMP assemblies, including mask, paste and drill commands."""
    import subprocess
    from collections import Counter
    from itertools import groupby

    from gerbonara import GerberFile
    from gerbonara.utils import MM

    def layers(raw):
        plot = GerberFile.from_string(raw.decode("ascii"))
        seq = (p for obj in plot.objects for p in obj.to_primitives(unit=MM))
        return [Counter(map(str, group)) for _, group in groupby(seq, key=lambda p: p.polarity_dark)]

    def drill(raw):
        return [
            line
            for line in raw.splitlines()
            if not line.startswith((b"; DRILL file ", b"; #@! TF.CreationDate,"))
        ]

    def check_parts(before, after, key):
        a, b = [{r[key]: r for r in rows(data)} for data in (before, after)]
        assert len(a) == 292 and a.keys() == b.keys()
        assert {r for r in a if a[r] != b[r]} == {"C24", "C147"}
        if key == "Ref":
            assert all(dict(a[r], Val=b[r]["Val"]) == b[r] for r in a)
        return a, b

    if previous is None:
        previous = io.BytesIO(
            subprocess.check_output(["git", "show", "91db9f3:review/a3-ntc-push-pull/A3-NTC-RAMP-EVAL.zip"])
        )
    counts, drills = {}, []
    with ZipFile(previous) as old:
        assert json.loads(old.read("Checks/power-check.json"))["revision"] == "NTC-RAMP-EVAL"
        before, a = read_netlist(io.BytesIO(old.read("Checks/net.xml")))
        after, b = read_netlist(io.BytesIO(files["Checks/net.xml"]))
        assert before == after and len(after) == 431
        assert a.keys() == b.keys() and {r for r in a if a[r] != b[r]} == {"C24", "C147"}
        key = "Assembly/RAMP-BOM.csv"
        old_bom, new_bom = check_parts(old.read(key), files[key], "Reference")
        key = "Assembly/RAMP-CPL.csv"
        _, positions = check_parts(old.read(key), files[key], "Ref")
        changes = []
        for ref in ("C24", "C147"):
            row = positions[ref]
            assert old_bom[ref]["Footprint"] == new_bom[ref]["Footprint"]
            changes.append(dict(Before=old_bom[ref]["MPN"], After=new_bom[ref]["MPN"], **row))
        files["Rework/R2-change.csv"] = csv_text(changes)
        for name, raw in files.items():
            if name.startswith("CAM/") and name.endswith(".gbr"):
                result = layers(raw)
                assert layers(old.read(name)) == result, name
                counts[name] = sum(sum(c.values()) for c in result)
            if name.startswith("CAM/") and name.endswith(".drl"):
                assert drill(old.read(name)) == drill(raw), name
                drills.append(name)
    assert len(counts) == 15 and len(drills) == 2
    files["Checks/R2-change.json"] = dump(
        {
            "baseline": "NTC-RAMP-EVAL",
            "revision": "NTC-RAMP-R2",
            "nets": len(after),
            "placements": len(positions),
            "changed": changes,
            "identical_gerber_primitives_by_polarity": counts,
            "identical_drill_commands": drills,
        }
    )


def publish(root, previous=None, cli="kicad-cli"):
    from check_a3_ntc_cam_connectivity import Flash, GerberFile, shape
    from package_a3_ntc_c24 import compare_artwork
    from render_a3_ntc_ramp import OUTPUT, plot, rework_view

    with ZipFile(root / "review.zip") as z:
        files = {k: z.read(k) for k in z.namelist()}
    for k in ("net.xml", "power-check.json", "drc.json", "erc.json"):
        assert files["Checks/" + k] == (root / "local" / k).read_bytes()
    assert files[PCB] == (root / "local/x61_accel.kicad_pcb").read_bytes()
    r4 = json.loads(files["Checks/power-check.json"])["revision"] == "NTC-RAMP-R4.10"
    compare_artwork(files, reflow=r4)
    if not r4:
        verify_rework(files, previous)
    artwork = json.loads(files.pop("Checks/C24-artwork.json"))
    # Compare actual copper apertures against the TI RYZ0010A pattern after rotation.
    lands = [
        (128.99, -82.3375, 0.25, 0.575),
        (128.49, -82.4625, 0.25, 0.825),
        (127.99, -82.4625, 0.25, 0.825),
        (127.49, -82.3375, 0.25, 0.575),
        (127.3275, -83, 0.575, 0.25),
        (127.49, -83.6625, 0.25, 0.575),
        (127.99, -83.5375, 0.25, 0.825),
        (128.49, -83.5375, 0.25, 0.825),
        (128.99, -83.6625, 0.25, 0.575),
        (129.1525, -83, 0.575, 0.25),
    ]
    for layer, extra in (("Cu", 0), ("Mask", 0.1), ("Paste", 0)):
        plot_layer = GerberFile.from_string(files[f"CAM/x61_accel-F_{layer}.gbr"].decode("ascii"))
        seen = []
        for q in plot_layer.objects:
            if not isinstance(q, Flash) or not isinstance(q.attrs, dict):
                continue
            if q.attrs.get(".P", q.attrs.get(".C", [""]))[0] != "U46":
                continue
            x0, y0, x1, y1 = shape(q).bounds
            seen.append((q.x, q.y, round(x1 - x0, 6), round(y1 - y0, 6)))
        assert sorted(seen) == sorted(
            (x, y, round(w + extra, 6), round(h + extra, 6)) for x, y, w, h in lands
        )
        artwork["U46_F_" + layer + "_centers_sizes"] = len(seen)
    if r4:
        # TI DRY0006A uses mask-defined lands. Pin 1 is 50 um longer.
        for layer, path in [
            ("Cu", "CAM/x61_accel-B_Cu.gbr"),
            ("Mask", "CAM/x61_accel-B_Mask.gbr"),
            ("Paste", "CAM/x61_accel-B_Paste.gbr"),
            ("Stencil", "Assembly/Stencil-Review/RAMP-B_Paste.gbr"),
        ]:
            hits = []
            for obj in GerberFile.from_string(files[path].decode("ascii")).objects:
                if not isinstance(obj, Flash) or not obj.attrs:
                    continue
                if obj.attrs.get(".P", obj.attrs.get(".C", [""]))[0] != "U47":
                    continue
                x0, y0, x1, y1 = shape(obj).bounds
                hits.append((obj.x, obj.y, round(x1 - x0, 6), round(y1 - y0, 6)))
            extra = 0.1 if layer == "Cu" else 0
            assert sorted(hits) == sorted(
                (x, y, round(w + extra, 6), round(0.2 + extra, 6))
                for x, y, w in [
                    (121.445, -79.7, 0.35),
                    (121.47, -80.2, 0.3),
                    (121.47, -80.7, 0.3),
                    (120.87, -80.7, 0.3),
                    (120.87, -80.2, 0.3),
                    (120.87, -79.7, 0.3),
                ]
            ), (path, hits)
            artwork["U47_B_" + layer + "_centers_sizes"] = len(hits)
    files["Checks/RAMP-artwork.json"] = dump(artwork)
    if r4:
        from package_a3_ntc_r4 import publish_r4

        return publish_r4(root, files, cli)
    from math import ceil, floor

    from check_a3_ntc_ramp_capture import COLUMNS, MIN_INPUT_US, MIN_TP10_US

    power = json.loads(files["Checks/power-check.json"])
    assert power["revision"] == "NTC-RAMP-R2"
    assert floor(power["startup"]["timer"]["CT2"]["charge_ms"][0] * 1000) == MIN_INPUT_US
    assert ceil(power["split"]["sources"]["B1_75"]["min_tr_plus20_ms"] * 1000) == MIN_TP10_US
    files["Checks/C24-bias.json"] = Path("docs/data/a3-ntc-ramp-caps.json").read_bytes()

    for name in ("check_a3_ntc_ramp_capture.py", "check_a3_ntc_inrush_capture.py"):
        files["Checks/" + name] = (Path("scripts") / name).read_bytes()
    files["Checks/RAMP-capture.csv"] = (",".join(COLUMNS) + "\n").encode()
    report = json.loads(files["Checks/RAMP-checks.json"])
    assert report["tool"]["32"]["ring_um"] >= 76.2 and report["tool"]["32"]["gap_um"] >= 152.4
    assert report["opens"] == report["shorts"] == 0
    assert files["Rework/R173-only.csv"] == (root / "thermal-check/only.csv").read_bytes()
    proof = json.loads((root / "thermal-check/R173.json").read_bytes())
    assert (
        proof["matching_nets"] == 431
        and len(proof["matching_CAM"]) == 17
        and proof["matching_positions"] == 292
    )
    assert {**proof["matched_timer"], "CT2": proof["57k6"]["CT2"]} == power["startup"]["timer"]
    files["Checks/RAMP-R173.json"] = dump(proof)
    files["Rework/R173-location.svg"] = (root / "thermal-check/location.svg").read_bytes()
    files["Rework/R2-locations.svg"] = rework_view(files)
    (RFQ.parent / "A3-NTC-RAMP-locations.svg").write_bytes(files["Rework/R2-locations.svg"])
    plot(root / "review.zip")
    files["Drawings/RAMP.svg"] = OUTPUT.read_bytes()
    for face in ("top", "bottom"):
        (RFQ.parent / ("A3-NTC-RAMP-" + face + ".png")).write_bytes(files["Drawings/" + face + ".png"])
    doc = Path("docs/manufacturing/a3-ntc-ramp.md")
    files[doc.as_posix()] = doc.read_bytes()
    files["README.txt"] = (
        b"A3 NTC RAMP R2 evaluation. Do not fabricate or assemble. See docs/manufacturing/a3-ntc-ramp.md.\n"
        b"Open Hardware/Card/x61_accel.kicad_pro after extracting this entire archive. Keep relative model paths.\n"
        b"Use only the enclosed RAMP BOM and CPL for review. Do not mix with the AUX or quotation assemblies.\n"
        b"Only C24 and C147 change from the first RAMP. See Rework/R2-locations.svg and R2-change.csv.\n"
        b"R173 is an optional rework. U46 STEP represents the maximum package envelope only.\n"
        b"Checks/power-check.json contains model estimates, no bench results.\n"
    )
    save(RFQ.parent / "A3-NTC-RAMP-EVAL.zip", files)
    print("RAMP evaluation", len(files), "members")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--publish", action="store_true")
    p.add_argument("--previous", type=Path, help="Original RAMP ZIP if the Git history is unavailable")
    p.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    args = p.parse_args()
    if args.publish:
        publish(args.root, args.previous, args.cli)
    else:
        package(args.root)
