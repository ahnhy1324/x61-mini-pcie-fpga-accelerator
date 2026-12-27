"""Create and audit an isolated P2 engineering archive. Run in KiCad Python."""

import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from a3_reset_drawing import inspect
from a3_reset_limits import evaluate
from check_a3_fpga_balls import audit, check_ntc_cam
from extract_x61_slot import CARD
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
from stage_a3_reset_bias import INPUT, IO, OUT, PART, REVISION, SENSE


def extended_drc(root, cli):
    """Enable excluded KiCad warning categories on a copy, preserving production settings."""
    import shutil
    import subprocess
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(dir=root) as td:
        card = Path(td) / "Hardware/Card"
        shutil.copytree(root / "Hardware/Card", card)
        project = card / "x61_accel.kicad_pro"
        settings = json.loads(project.read_bytes())
        levels = settings["board"]["design_settings"]["rule_severities"]
        for k in levels:
            if levels[k] == "ignore":
                levels[k] = "warning"
        project.write_text(json.dumps(settings), encoding="utf8")
        drc = root / "extra-drc.json"
        subprocess.run(
            [
                cli,
                "pcb",
                "drc",
                "--all-track-errors",
                "--schematic-parity",
                "--format",
                "json",
                "-o",
                drc,
                project.with_suffix(".kicad_pcb"),
            ],
            check=True,
        )
        data = json.loads(drc.read_bytes())
        assert not data["schematic_parity"] and not data["unconnected_items"]
        assert not data["violations"], data["violations"]
        return drc.read_bytes()


def prepare(root, cli):
    src = root / "Hardware/Card"
    b = pcb.LoadBoard(str(root / PCB))
    files = {"Checks/extra-drc.json": extended_drc(root, cli)}
    with ZipFile(CARD) as z:
        for name in z.namelist():
            if name.startswith(("Hardware/Card/", "review/3d/")):
                files[name] = (root / name).read_bytes()
        base = root / "baseline.kicad_pcb"
        base.write_bytes(z.read(PCB))
        old = pcb.LoadBoard(str(base))
        before = {r["Ref"]: r for r in rows(z.read("Assembly/RAMP-CPL.csv"))}
        old_nets, old_parts = read_netlist(io.BytesIO(z.read("Checks/net.xml")))
    model = "review/3d/vendor/DBV0005A-maximum.step"
    files[model] = (root / model).read_bytes()
    for name in src.glob("x61.pretty/*.kicad_mod"):
        files[name.relative_to(root).as_posix()] = name.read_bytes()
    for name in ["net.xml", "drc.json", "erc.json", "logical.ipc"]:
        files["Checks/" + name] = (src / name).read_bytes()
    for name in (src / "CAM").iterdir():
        if name.suffix in (".gbr", ".gbrjob", ".drl"):
            files["CAM/" + name.name] = name.read_bytes()
    files["Drawings/P2.pdf"] = (src / "A3-NTC-C24-trial.pdf").read_bytes()
    for side in ["top", "bottom"]:
        files["Drawings/" + side + ".png"] = (root / (side + ".png")).read_bytes()
    files["Assembly/P2.step"] = (root / "P2.step").read_bytes()
    files["Checks/step.json"] = (root / "step.json").read_bytes()
    d = json.loads(files["Checks/drc.json"])
    e = json.loads(files["Checks/erc.json"])["sheets"]
    assert len(e) == 18 and not any(s["violations"] for s in e)
    assert not any(d[k] for k in ("violations", "schematic_parity", "unconnected_items"))
    nets, parts = read_netlist(src / "net.xml")
    assert len(nets) == 435 and len(parts) == 336
    assert {k for k in parts if old_parts.get(k) != parts[k]} == {
        "R4",
        "R5",
        "R183",
        "U7",
        "TP13",
        "TP39",
        "C172",
        "C8",
        "C9",
        "C7",
        "C11",
        "C16",
        "C24",
        "C144",
        "C167",
        "C140",
        "C143",
        "C146",
    }
    changed = {"U7", "R4", "R5", "C5", "R183", "TP39"}

    def stable(data):
        return {(r, p): n for n, values in data.items() for r, p in values if r not in changed}

    assert stable(nets) == stable(old_nets)
    expected = {
        INPUT: {("J1", "22"), ("R5", "1")},
        SENSE: {("R4", "1"), ("R5", "2"), ("R183", "2"), ("U7", "4")},
        OUT: {("U7", "5"), ("U1", "R1")},
        "unconnected-(U7-NC-Pad3)": {("U7", "3")},
    }
    assert all(nets[k] == pins for k, pins in expected.items())
    for n, c in [
        (IO, {("R183", "1"), ("U7", "1"), ("C5", "1")}),
        ("GND", {("U7", "2"), ("R4", "2"), ("C5", "2")}),
    ]:
        assert {pair for pair in nets[n] if pair[0] in changed} == c
    cpl = {r["Ref"]: r for r in rows((src / "positions.csv").read_bytes()) if r["Ref"] not in ("J1", "J2")}
    assert set(cpl) == set(before) | {"R183"} and len(cpl) == 295
    assert {k for k in cpl if before.get(k) != cpl[k]} == (changed - {"TP39"}) | {
        "C172",
        "R122",
        "C8",
        "C9",
        "C7",
        "C11",
        "C16",
        "C24",
        "C144",
        "C167",
        "C140",
        "C143",
        "C146",
        "C72",
        "C75",
        "C78",
        "C82",
        "C83",
        "C161",
    }
    assert json.loads(files["Checks/step.json"])["parts"].keys() == cpl.keys()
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
    assert not {"R1", "R2"}.intersection(cpl) and parts["U7"][2] == PART
    files["Assembly/P2-BOM.csv"] = csv_text(bom)
    files["Assembly/P2-CPL.csv"] = csv_text([cpl[k] for k in sorted(cpl)])
    files["Assembly/Excluded.csv"] = csv_text(
        [
            {"Ref": k, "Value": parts[k][0], "DNP": b.FindFootprintByReference(k).IsDNP()}
            for k in sorted(parts.keys() - cpl.keys())
        ]
    )
    assert high_speed(old) == high_speed(b)
    report = {
        "pcb_revision": REVISION,
        "installed": len(cpl),
        "net_count": len(nets),
        "high_speed_items_unchanged": sum(high_speed(b).values()),
        "routing": routing(b),
        "reset_pins": {k: sorted(v) for k, v in expected.items()},
        "lines": {},
    }
    for n in (INPUT, SENSE, OUT):
        traces = [t for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() == n]
        assert {t.GetWidth() for t in traces} == {127000}
        report["lines"][n] = round(sum(t.GetLength() for t in traces) / 1e6, 5)
    print(report["routing"], report["lines"], flush=True)
    assert not any(report["routing"][k] for k in ("overlaps", "sharp_joins", "unsupported_ends"))
    vip = drills(root, b, files, report, expected_vias=646)
    files["CAM/A3-60R.ipc"] = files["Checks/logical.ipc"]
    test = bare_board_test(files)
    del files["CAM/A3-60R.ipc"]
    files["CAM/P2.ipc"] = test["CAM/A3-60R.ipc"]
    files["Checks/bare-board-test.json"] = test["Checks/A3-bare-board-test.json"]
    stencil, paste = stencil_geometry(files, vip, list(cpl.values()))
    files["Checks/stencil.json"] = dump(stencil)
    for k, v in paste.items():
        files["Assembly/Stencil-Review/" + k.replace("A3-NTC", "P2")] = v
    sources = [Path(f"build/a3-ntc-ball-audit/lattice-{n}.csv") for n in (50490, 50488, 52309)]
    balls = audit(root / PCB, src / "net.xml", sources)
    files["Checks/reset.json"] = dump(evaluate(parts, nets))
    for key in ("thermal", "local"):
        files["Checks/" + key + ".json"] = (root / (key + ".json")).read_bytes()
    with ZipFile(CARD) as z:
        for key in ("Rework/R173-only.csv", "Rework/R173-location.svg"):
            files[key] = z.read(key)
        assert before["R173"] == cpl["R173"]
    save(root / "check.zip", files)
    from tempfile import TemporaryDirectory

    from check_a3_ntc_b1_interface import checked_release, end_to_end

    with TemporaryDirectory(dir=root) as temp:
        rig = Path("review/b1-cem-release-timer/B1.12-MINI-DELAY.zip")
        card = checked_release(
            Path(temp) / "card",
            cli,
            root / "check.zip",
            "Hardware/Card",
            "x61_accel",
            "Checks/net.xml",
            "Assembly/P2-CPL.csv",
        )
        bench = checked_release(
            Path(temp) / "bench",
            cli,
            rig,
            "hardware/b1-cem-release-timer",
            "pcie_interface_bench",
            "Verification/net.xml",
            "Assembly/CPL.csv",
        )
        ports = end_to_end(card, bench, mini_3v3=True, cem_aux=True)
        files["Checks/B1.12.json"] = dump(ports)
    with ZipFile(root / "check.zip") as z:
        balls["CAM"] = check_ntc_cam(z, balls["balls"])
        report["cam_review"], files["Drawings/P2.svg"] = inspect(z, report)
        contacts, copper = recover(z)
        from check_a3_reset_cap import run

        files["Checks/cap.json"] = dump(run(z))
    print(balls["CAM"], flush=True)
    files["Checks/U1.json"] = dump({k: v for k, v in balls.items() if not k.endswith("_sha256")})
    print(len(contacts), copper["conductors"], copper["barrel_contacts"], faults(contacts), flush=True)
    assert faults(contacts) == ({}, {}) and not copper["unprobed_islands"]
    assert copper["barrel_contacts"] == {8: 650} and copper["npth"] == 2 and copper["conductors"] == 428
    assert all(t[2] for t in copper["pads_over_bores"])
    report.update(ipc_contacts=len(contacts), opens=0, shorts=0, copper=copper)
    files["Checks/CAM.json"] = dump(report)
    from check_a3_reset_ramps import GROUPS, META, header
    from check_a3_reset_startup import analyze

    files.update(analyze(root, cli, files))
    files["Checks/P2-ramps.csv"] = (",".join(META) + "\n").encode()
    files["Checks/check_a3_reset_ramps.py"] = Path("scripts/check_a3_reset_ramps.py").read_bytes()
    for name in GROUPS:
        files[f"Checks/Channels/{name}.csv"] = (",".join(header(name)) + "\n").encode()
    from check_a3_reset_capture import FIELDS
    from check_a3_thermal_captures import NTC_COLUMNS, NTC_WAVEFORM_COLUMNS

    files["Checks/P2-boot.csv"] = (",".join(FIELDS) + "\n").encode()
    files["Checks/check_a3_reset_capture.py"] = Path("scripts/check_a3_reset_capture.py").read_bytes()
    files["Checks/P2-input-bias.json"] = Path("docs/data/a3-reset-p2-input-bias.json").read_bytes()
    from check_p2c_trip import COLS

    files["Checks/P2-trip.csv"] = (",".join(COLS) + "\n").encode()
    files["Checks/check_p2c_trip.py"] = Path("scripts/check_p2c_trip.py").read_bytes()
    files["Checks/thermal-capture.csv"] = (",".join(NTC_COLUMNS) + "\n").encode()
    files["Checks/thermal-waveform.csv"] = (",".join(NTC_WAVEFORM_COLUMNS) + "\n").encode()
    files["Checks/check_a3_thermal_captures.py"] = Path("scripts/check_a3_thermal_captures.py").read_bytes()
    files["README.md"] = Path("docs/manufacturing/a3-reset-p2.md").read_bytes()
    assert "u7_max_V" in json.loads(files["Checks/local.json"])["fine"]["cases"][0]
    from check_a3_reset_interfaces import interface_files
    from check_a3_reset_monitors import monitor_files
    from check_a3_reset_width import standard_files
    from package_a3_ntc_r4 import readback

    save(root / "P2.zip", files)
    files.update(standard_files(None, root / "P2.zip", cli=cli))
    files.update(monitor_files(root / "P2.zip", json.loads(files["Checks/P2-width.json"])))
    files.update(interface_files(root, cli))
    readback(cli, root / "P2.zip", files, root, plated=650)
    from check_a3_reset_x6s import add_option

    files.update(add_option(root, cli, files))
    save(root / "P2.zip", files)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run checks with Python assertions enabled")
    prepare(Path(sys.argv[1]), sys.argv[2])
