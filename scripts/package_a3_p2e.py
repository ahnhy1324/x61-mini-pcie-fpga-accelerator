"""Build and read back a single-source P2E engineering package with KiCad 9, OCCT and Gerbonara."""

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
from stage_a3_p2e import CARD, EN, NC, NEW, NO_PASTE, R31, R185, REV, SEL, SLOT, models, stage


def check_clock_change(old,b):
    # Retain the D.2 high-speed drill map. Enlarge the via lands by 6 um.
    from collections import Counter
    def partition(board, width):
        traces, sites = Counter(), Counter()
        for k in high_speed(board).elements():
            if k[0] == 'via':
                assert k[4:6] == (width,150000), k
                sites[k[:4]+k[5:]] += 1
            else:
                traces[k] += 1
        return traces,sites
    from shapely import LineString,union_all
    before,original=partition(old,400000)
    after,current=partition(b,406000)
    assert original==current and sum(current.values())==19
    names=("/REFCLK_P","/REFCLK_N")
    for delta in (before-after,after-before):
        assert sum(delta.values())==12
        assert all(t[0]=="track" and t[1] in names and t[2]==pcb.B_Cu and t[3]==125000 for t in delta)
    lengths={}
    legs=[]
    for n in names:
        tracks=[t for t in b.GetTracks() if t.GetNetname()==n and t.Type()==pcb.PCB_TRACE_T]
        def segment(t):
            return LineString([pcb.ToMM(t.GetStart()),pcb.ToMM(t.GetEnd())])
        lengths[n]=sum(segment(t).length for t in tracks)
        lines=[segment(t)for t in tracks if t.GetLayer()==pcb.B_Cu]
        assert len(lines)==6
        legs.append(union_all(lines))
    gap=legs[0].distance(legs[1])-.125
    skew=abs(lengths[names[0]]-lengths[names[1]])
    assert abs(gap-.2)<1e-6 and skew<.001
    return sum((before & after).values()),dict(lengths_mm=lengths,skew_mm=skew,min_back_gap_mm=gap,changed_segments=12,via_sites=19,via_land_mm=[.400,.406])


def inputs(root, cli):
    src = root / "Hardware/Card"
    b = pcb.LoadBoard(str(root / PCB))
    files = {"Checks/extra-drc.json": extended_drc(root, cli)}
    with ZipFile(CARD) as z:
        for k in z.namelist():
            if k.startswith(("Hardware/Card/", "review/3d/")):
                files[k] = (root / k).read_bytes()
        mod = "Hardware/Card/x61.pretty/" + NO_PASTE + ".kicad_mod"
        files[mod] = (root / mod).read_bytes()
        base = root / "base.kicad_pcb"
        base.write_bytes(z.read(PCB))
        old = pcb.LoadBoard(str(base))
        before = {r["Ref"]: r for r in rows(z.read("Assembly/P2D-CPL.csv"))}
        oldnets, oldparts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
        for k in ("Rework/R173-only.csv", "Rework/R173-location.svg"):
            files[k] = z.read(k)
    for k in ["net.xml", "drc.json", "erc.json", "logical.ipc"]:
        files["Checks/" + k] = (src / k).read_bytes()
    for k in (src / "CAM").iterdir():
        if k.suffix in {".gbr", ".gbrjob", ".drl"}:
            files["CAM/" + k.name] = k.read_bytes()
    files["Drawings/P2E.pdf"] = (src / "A3-NTC-C24-trial.pdf").read_bytes()
    for side in ["top", "bottom"]:
        files["Drawings/" + side + ".png"] = (root / (side + ".png")).read_bytes()
    files["review/3d/vendor/SOT883-envelope.step"] = (
        root / "review/3d/vendor/SOT883-envelope.step"
    ).read_bytes()
    files["Checks/step.json"] = (root / "step.json").read_bytes()
    files["Assembly/P2E.step"] = (root / "P2.step").read_bytes()
    erc = json.loads(files["Checks/erc.json"])["sheets"]
    assert len(erc) == 18 and not any(p["violations"] for p in erc)
    for name in ["drc", "extra-drc"]:
        drc = json.loads(files["Checks/" + name + ".json"])
        assert not any(drc[k] for k in ("violations", "schematic_parity", "unconnected_items"))
    nets, parts = read_netlist(src / "net.xml")
    oldnets[SEL].remove(("U2", "1"))
    oldnets[EN] = {("U2", "1")}
    del oldnets["unconnected-(J1-+1V5-Pad48)"]
    oldnets[SLOT] = {("J1", "48")}
    for ref, pins in NEW.items():
        for i, net in enumerate(pins, 1):
            oldnets.setdefault(net, set()).add((ref, str(i)))
    assert nets == oldnets and len(nets) == 438
    assert set(parts) == set(oldparts) | set(NEW)
    from p2e_s2 import FIT, FILTER, verify
    changes = FIT | FILTER
    verify(parts)
    assert {r for r in oldparts if oldparts[r] != parts[r]} == {"R31", "R1", "R2"} | changes.keys()
    for ref in ("R1", "R2"):
        assert parts[ref] == (oldparts[ref][0], "x61:" + NO_PASTE, oldparts[ref][2])
    assert [parts[r][2] for r in ("R31", "R185", "D6", "C175", "U48")] == [
        R31,
        R185,
        "BAV70M,315",
        "GRM033R61A104ME15D",
        "TPS3895ADRYR",
    ]
    cpl = {r["Ref"]: r for r in rows((src / "positions.csv").read_bytes()) if r["Ref"] not in ("J1", "J2")}
    assert (
        set(cpl) == set(before) | set(NEW)
        and len(cpl) == 300
        and all(cpl[k] == (dict(v, Val="4.7k 1%") if k == "R31" else dict(v,Val=changes[k][0]) if k in changes else v) for k, v in before.items())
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
    files["Assembly/P2E-BOM.csv"] = csv_text(bom)
    files["Assembly/P2E-CPL.csv"] = csv_text([cpl[k] for k in sorted(cpl)])
    files["Assembly/Excluded.csv"] = csv_text(
        [
            {"Ref": k, "Value": parts[k][0], "DNP": b.FindFootprintByReference(k).IsDNP()}
            for k in sorted(parts.keys() - cpl.keys())
        ]
    )
    unchanged,clock=check_clock_change(old,b)
    assert b.GetCopperLayerCount() == 8
    assert not any(
        t.GetLayer() not in (pcb.F_Cu, pcb.B_Cu, pcb.In4_Cu) or round(pcb.ToMM(t.GetWidth()), 5) != 0.127
        for t in b.GetTracks()
        if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() in (SLOT, EN, NEW["D6"][2])
    )
    report = {
        "pcb_revision": REV,
        "artwork": "E.1",
        "layout_revision": "E.1h",
        "installed": len(cpl),
        "net_count": len(nets),
        "high_speed_items_unchanged": unchanged,
        "refclk": clock,
        "routing": routing(b),
        "before": routing(old),
        "gates": {k: sorted(nets[k]) for k in (SEL, SLOT, EN, NC, NEW["D6"][2])},
        "nearest": {r: step["nearest_same_side"][r] for r in NEW},
        "erc": 0,
        "drc": 0,
        "parity": 0,
        "unconnected": 0,
    }
    assert not any(report["routing"][k] for k in ("overlaps", "sharp_joins", "unsupported_ends"))
    vip = drills(root, b, files, report, expected_vias=644)
    for stats in report["tool"].values():
        assert stats["ring_um"] >= 81.2 and stats["gap_um"] >= 152.4
    files["Checks/Lands.json"] = (root / "lands.json").read_bytes()
    files["CAM/A3-60R.ipc"] = files["Checks/logical.ipc"]
    test = bare_board_test(files)
    del files["CAM/A3-60R.ipc"]
    files["CAM/P2E.ipc"] = test["CAM/A3-60R.ipc"]
    files["Checks/bare-board-test.json"] = test["Checks/A3-bare-board-test.json"]
    stencil, paste = stencil_geometry(files, vip, list(cpl.values()))
    files["Checks/stencil.json"] = dump(stencil)
    for k, v in paste.items():
        assert v == files["CAM/" + k.replace("A3-NTC", "x61_accel")]
        files["Assembly/Stencil-Review/" + k.replace("A3-NTC", "P2E")] = v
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
    assert copper["barrel_contacts"] == {8: 648} and copper["npth"] == 2 and copper["conductors"] == 431
    assert all(t[2] for t in copper["pads_over_bores"])
    report.update(ipc_contacts=len(contacts), opens=0, shorts=0, copper=copper)
    files["Checks/U1.json"] = dump(balls)
    files["Checks/CAM.json"] = dump(report)
    save(root / "checked.zip", files)
    return files


def add_start_checks(files):
    from cn10_waveform import TRACE
    from check_a3_thermal_captures import NTC_COLUMNS, NTC_WAVEFORM_COLUMNS
    from draw_p2e_probes import locator
    from measure_p2e_start import FIELDS

    for path in ("measure_p2e_start.py", "test_p2e_start.py", "test_p2e_card.py", "check_a3_thermal_captures.py"):
        files["Checks/" + path] = Path("scripts", path).read_bytes()
    # Keep the original registration, replacing the D.2 legend with the E.1 rework choices.
    with ZipFile(CARD) as source:
        svg = source.read("Rework/R173-location.svg").decode()
    for before, after in [
        ("A3 NTC RAMP   /   R173 thermal trip setting", "E.1   /   R173 thermal trip setting"),
        ("Trial          71.5 kΩ", "Later        71.5 kΩ"),
        ("Yageo RT0402BRD0771K5L    /    0.1%    /    1.00 × 0.50 mm",
         "Earlier     49.9 kΩ     56.1 °C off     46.0 °C restart"),
        ("Keep R172 at 464 kΩ and R174 at 10 kΩ.", "See P2E-limits.md for part numbers. Keep R172 and R174."),
        ("The 71.5 kΩ trial leaves 7.70 °C for the junction-to-sensor",
         "Allow for sensor lag, error and heating after shutdown."),
        ("difference, additional heating after trip and measurement error.",
         "Earlier 16.30 °C     /     Control 12.35 °C     /     Later 6.15 °C"),
    ]:
        assert svg.count(before) == 1
        svg = svg.replace(before, after)
    files["Rework/R173-location.svg"] = svg.encode()
    files["Checks/measure_p2e_thermal.py"] = Path("scripts/measure_p2e_thermal.py").read_bytes()
    files["P2E-limits.md"] = Path("docs/manufacturing/a3-p2e-limits.md").read_bytes()
    files["P2E-start.md"] = Path("docs/manufacturing/a3-p2e-start.md").read_bytes()
    for name, header in (
        ("start", FIELDS), ("3V3", TRACE), ("1V5", TRACE),
        ("thermal", NTC_COLUMNS), ("inhibit", NTC_WAVEFORM_COLUMNS),
    ):
        files[f"Checks/P2E-{name}.csv"] = (",".join(header) + "\n").encode()
    files["Drawings/P2E-probes.svg"] = locator(files)


def options(root, files, cli, card):
    from check_p2e_cn10 import analyze
    from check_p2e_cycle import extract
    from qualify_p2e_industrial import populate

    populate(files, cli)
    populate(files, cli, early_trip=True)
    populate(files, cli, bleed_pair=True)
    from check_p2e_timers import qualify
    files["Checks/Timer-options.json"] = dump(qualify(files, cli))
    extract(root / "slot-dc", card)
    screen = analyze(root / "slot-dc", files)
    files["Checks/CN10.json"] = (json.dumps(screen, indent=1, allow_nan=False) + "\n").encode()


def finish(root, files, planes):
    from draw_p2e import art
    from measure_p2e import FIELDS

    cam = json.loads(files["Checks/CAM.json"])
    temp = json.loads((root / "thermal.json").read_bytes())
    assert temp["matching_nets"] == cam["net_count"] == 438
    assert temp["matching_positions"] == 300 and len(temp["matching_CAM"]) == 17
    assert len(json.loads(files["Checks/U1.json"])["balls"]) == 381
    assert len([k for k in files if k.startswith("Drawings/Layers/")]) == 20
    assert cam["drills"] == dict(count=650, overlap=164, near=22, type_vii=186)
    assert planes["pcie_refclk"] == 18 and planes["ground_missing_outside_launch_mm"] == 0
    d = dict(
        revision=REV,
        artwork="E.1",
        layout_revision=cam["layout_revision"],
        release=False,
        measured=False,
        checks={k: v for k, v in cam.items() if k != "copper"},
        conductors=cam["copper"]["conductors"],
        thermal=temp,
        planes=planes,
        slot_V=[1.425, 1.5, 1.575],
        sense_max_V=0.505,
        assumed_return_V=0.03,
        assumed_diode_V=[0.715, 0.85, 0.9],
        gate_high_screen_V=0.8 * 2.44,
        gate_high_required_V=1.223,
        gate_low_screen_V=0.30,
        shutdown_max_exclusive_V=0.45,
        resistor_screen_mA={
            r: 3.597 / (k * 0.99) for r, k in [("R31", 4.7), ("R15", 10), ("R136", 100), ("R134_R135", 250)]
        },
    )
    files["Checks/E1.json"] = dump(d)
    files["Drawings/P2E.svg"] = art(files)
    for name in ["cn10_waveform.py", "measure_p2e.py", "test_p2e.py"]:
        files["Checks/" + name] = (Path("scripts") / name).read_bytes()
    files["Checks/P2E-sleep.csv"] = (
        ",".join(FIELDS) + "\nP2E-E.1" + "," * (len(FIELDS) - 1) + "\n"
    ).encode()
    add_start_checks(files)
    from check_p2e_cycle import add_cycle
    add_cycle(files, root / "slot-dc")
    from check_p2e_timers import attach
    attach(files, json.loads(files.pop("Checks/Timer-options.json")))
    from audit_card_environment import audit as environment
    from check_p2e_planes import verify
    board=environment(root/PCB,e1=True)
    board["candidate"]="review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip!/"+PCB
    verify(files,board)
    from check_p2e_drill import check as verify_drills
    verify_drills(files)
    from check_p2e_inner import inspect as inspect_inner
    inspect_inner(files)
    from check_p2e_etch import inspect as inspect_etch
    etch=inspect_etch(files)
    assert not etch["narrow_parallel_gaps"] and not etch["small_enclosed_voids"]
    from draw_p2e_spacing import draw as spacing_drawing
    files["Drawings/P2E-spacing.svg"] = spacing_drawing(files)
    from draw_p2e_stencil import draw as stencil_drawing
    files["Drawings/P2E-stencil.svg"] = stencil_drawing(files)
    files["P2E-rfq.md"] = Path("docs/manufacturing/a3-p2e-rfq.md").read_bytes()
    Path("docs/data/a3-p2e-emi.json").write_text(json.dumps(board)+"\n",encoding="utf8",newline="\n")
    from p2e_s2 import attach as attach_resistors
    attach_resistors(files)
    files["README.md"] = Path("docs/manufacturing/a3-p2e.md").read_bytes()
    files["review/3d/vendor/README.md"] += (
        b"\nP2E D6 uses a simplified SOT883 clearance envelope. See Nexperia BAV70M Fig. 7.\n"
    )
    dst = CARD.parent / "A3-NTC-RAMP-R4-P2E.zip"
    save(root / "P2E.zip", files)
    with ZipFile(root / "P2E.zip") as z:
        assert z.testzip() is None
        assert [k for k in z.namelist() if k.endswith(".kicad_pcb")] == [PCB]
        assert [k for k in z.namelist() if k.endswith(".pdf")] == ["Drawings/P2E.pdf"]
        for name, path in [
            ("Checks/E1.json", Path("docs/data/a3-p2e.json")),
            ("Checks/Reference.json", Path("docs/data/a3-p2e-planes.json")),
            ("Checks/Drill-screen.json", Path("docs/data/a3-p2e-drill.json")),
            ("Checks/P2E-inner.csv", Path("docs/manufacturing/a3-p2e-inner.csv")),
            ("Drawings/P2E-planes.svg", CARD.parent / "A3-P2E-planes.svg"),
            ("Checks/Etch.json", Path("docs/data/a3-p2e-etch.json")),
            ("Drawings/P2E-spacing.svg", CARD.parent / "A3-P2E-spacing.svg"),
            ("Drawings/P2E-stencil.svg", CARD.parent / "A3-P2E-stencil.svg"),
            ("Rework/PAIR-ONLY.svg", CARD.parent / "A3-P2E-pair.svg"),
            ("Checks/Cycle.json", Path("docs/data/a3-p2e-cycle.json")),
            ("Checks/P2E-timers.json", Path("docs/data/a3-p2e-timers.json")),
            ("Rework/P2E-timers.csv", Path("docs/manufacturing/a3-p2e-timers.csv")),
            ("Rework/P2E-timers.svg", CARD.parent / "A3-P2E-timers.svg"),
            ("Checks/CN10.json", Path("docs/data/a3-p2e-cn10.json")),
            ("Drawings/P2E-probes.svg", CARD.parent / "A3-P2E-probes.svg"),
            ("Drawings/P2E.svg", CARD.parent / "A3-P2E.svg"),
            ("Drawings/top.png", CARD.parent / "A3-P2E-top.png"),
            ("Drawings/bottom.png", CARD.parent / "A3-P2E-bottom.png"),
            ("Drawings/Layers/U1.png", CARD.parent / "A3-P2E-registration.png"),
        ]:
            path.write_bytes(z.read(name))
    dst.write_bytes((root / "P2E.zip").read_bytes())


def build(root, cli, ocp):
    from check_a3_ntc_aux_vias import planes
    from check_a3_reset_thermal import audit as thermal
    from package_a3_ntc_r4 import readback

    root = root.resolve()
    root.mkdir(parents=True, exist_ok=False)
    path = stage(root, cli)
    models(root, cli, ocp)
    thermal(root, cli, 300, net_count=438)
    files = inputs(root, cli)
    readback(cli, root / "checked.zip", files, root, plated=648)
    options(root, files, cli, root / "checked.zip")
    finish(root, files, planes(root / "base.kicad_pcb", path))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "cli", "ocp"):
        parser.add_argument(key, type=Path)
    build(**vars(parser.parse_args()))
