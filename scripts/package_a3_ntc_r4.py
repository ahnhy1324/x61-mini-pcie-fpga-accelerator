"""Assemble the R4 review only after checking the matching B1.12 KiCad interface."""

import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_ntc_b1_interface import checked_release, end_to_end
from check_a3_ntc_r4_capture import COLUMNS, MIN_INPUT_US, MIN_RISE_US, MIN_TP10_US
from check_a3_ntc_r4_copper import compare, drawing
from check_a3_ntc_slot import RFQ
from render_a3_ntc_ramp import plot

OUT = RFQ.parent / "A3-NTC-RAMP-R4"
RIG = Path("review/b1-cem-release-timer/B1.12-MINI-DELAY.zip")


def readback(cli, package, files, root, *, plated=652):
    """Use one extracted board and CAM set for both face overlays and per-layer views."""
    import subprocess

    from render_a3_ntc_review import (
        PCB,
        LayerStack,
        compare,
        render_layers,
        render_registration,
    )

    with TemporaryDirectory(dir=root) as tmp, ZipFile(package) as source:
        work = Path(tmp)
        board = Path(source.extract(PCB, work))
        for name in source.namelist():
            if (name.startswith("CAM/") and name.endswith((".gbr", ".drl"))) or (
                name.startswith("Hardware/Card/") and name.endswith((".kicad_dru", ".kicad_pro"))
            ):
                source.extract(name, work)
        folder = work / "CAM"
        stack = LayerStack.from_files(list(folder.iterdir()))
        assert (
            len(stack.graphic_layers) == 15
            and len(stack.drill_pth.objects) == plated
            and len(stack.drill_npth.objects) == 2
        )
        for side, face in [("top", "F"), ("bottom", "B")]:
            path = work / (side + ".svg")
            subprocess.run(
                [
                    str(cli),
                    "pcb",
                    "export",
                    "svg",
                    "--layers",
                    f"{face}.Cu,{face}.Mask,{face}.Silkscreen,Edge.Cuts",
                    "--mode-single",
                    "--page-size-mode",
                    "2",
                    "--exclude-drawing-sheet",
                    "--output",
                    str(path),
                    *(["--mirror"] if side == "bottom" else []),
                    str(board),
                ],
                check=True,
            )
            files[f"Drawings/Layers/{side}.png"] = compare(stack, path.read_text(encoding="utf8"), side)
        dest = work / "layers"
        render_layers(package, dest)
        assert len(list(dest.glob("*.png"))) == 17
        render_registration(board, folder, dest / "U1.png")
        for p in dest.glob("*.png"):
            files["Drawings/Layers/" + p.name] = p.read_bytes()


def publish_r4(root, files, cli):
    from check_a3_ntc_lands import compare as check_reflow
    from check_a3_ntc_r4 import phase_current
    from check_a3_ntc_rt import verify
    from package_a3_ntc_ramp import dump, save

    with TemporaryDirectory(dir=root) as d:
        card = checked_release(
            Path(d) / "card",
            cli,
            root / "review.zip",
            "Hardware/Card",
            "x61_accel",
            "Checks/net.xml",
            "Assembly/RAMP-CPL.csv",
        )
        rig = checked_release(
            Path(d) / "rig",
            cli,
            RIG,
            "hardware/b1-cem-release-timer",
            "pcie_interface_bench",
            "Verification/net.xml",
            "Assembly/CPL.csv",
        )
        ports = end_to_end(card, rig, mini_3v3=True, cem_aux=True)
    land = "Hardware/Card/x61.pretty/TI_RYZ0010A_1.5x2.0_P0.5.kicad_mod"
    assert b"TPS22997RYZR" in files[land]
    assert all(
        b"TPS22998" not in v and b"NTC-RAMP-R2" not in v
        for k, v in files.items()
        if k.startswith("Hardware/")
    )
    ref = json.loads(Path("docs/data/b1-12-mini-delay.json").read_bytes())
    assert ports == ref["R2_interface"]
    files["Checks/R4-B1.12.json"] = dump(ports)
    from check_a3_fpga_balls import audit, check_ntc_cam, check_ntc_review_paths
    from check_card_core_monitor_connectivity import read_netlist

    netlist = root / "local/net.xml"
    sources = [Path(f"build/a3-ntc-ball-audit/lattice-{i}.csv") for i in (50490, 50488, 52309)]
    fpga = audit(root / "local/x61_accel.kicad_pcb", netlist, sources)
    with ZipFile(root / "review.zip") as archive:
        fpga["CAM"] = check_ntc_cam(archive, fpga["balls"])
        fpga["review"] = check_ntc_review_paths(
            netlist, read_netlist(netlist)[0], archive, bare_test="Checks/RAMP-bare-board-test.json"
        )
    files["Checks/R4-U1.json"] = dump({k: v for k, v in fpga.items() if not k.endswith("_sha256")})
    power = json.loads(files["Checks/power-check.json"])
    report = json.loads(files["Checks/RAMP-checks.json"])
    assert report["pcb_revision"] == "R4.10"
    assert power["revision"] == "NTC-RAMP-R4.10" and power["B1_12"]["minimum_TP10_us"] == MIN_TP10_US
    assert math.floor(power["startup"]["timer"]["CT2"]["charge_ms"][0] * 1000) == MIN_INPUT_US
    assert (
        report["net_count"] == 434 and report["installed"] == 294 and report["opens"] == report["shorts"] == 0
    )
    assert report["tool"]["32"]["ring_um"] >= 76.2 and report["tool"]["32"]["gap_um"] >= 152.4
    lands, files["Checks/R4-lands.csv"], files["Drawings/R4-lands.svg"] = check_reflow(root, files)
    files["Checks/R4-lands.json"] = dump(lands)
    from check_a3_ntc_spi import compare as spi_review

    spi, files["Drawings/R4-spi.svg"] = spi_review(root)
    files["Checks/R4-spi.json"] = dump(spi)
    from check_a3_clkreq import compare as clkreq_compare

    with ZipFile(root / "review.zip") as current:
        clkreq, files["Drawings/R4-clkreq.svg"] = clkreq_compare(current)
    files["Checks/R4-clkreq.json"] = dump(clkreq)
    from check_a3_perst import compare as perst_compare
    with ZipFile(root / "review.zip") as current:
        perst, files["Drawings/R4-perst.svg"] = perst_compare(current)
    files["Checks/R4-perst.json"] = dump(perst)
    from check_a3_io1 import compare as io1_compare
    with ZipFile(root / "review.zip") as current:
        io1, files["Drawings/R4-io1.svg"] = io1_compare(current)
    files["Checks/R4-io1.json"] = dump(io1)
    from check_a3_ntc_precharge import verify as check_precharge
    from check_a3_ntc_r4_capture import MIN_JP1_US, MIN_PRECHARGE_US, MIN_TP33_US

    precharge = check_precharge(root, files, power, spi["budget"], cli)
    assert precharge["min_TP7_10_90_us"] == MIN_PRECHARGE_US
    assert precharge["inputs"]["input_screen_us"] == {"JP1": MIN_JP1_US, "TP33": MIN_TP33_US}
    precharge["physical"] = json.loads((root / "thermal-check/C167.json").read_bytes())
    files["Rework/C167-location.svg"] = (root / "thermal-check/C167.svg").read_bytes()
    files["Checks/R4-C167.json"] = dump(precharge)
    from check_a3_ntc_window import evaluate, locator

    window, files["Rework/C144-C173-trial.csv"] = evaluate(
        root, files, power, ref["mesh"], precharge, spi["budget"], cli
    )
    window["pads"], files["Rework/C144-C173-location.svg"] = locator(files)
    files["Checks/R4-timing-trial.json"] = dump(window)
    from a3_config_transfer import bench_reset, envelope
    from check_a3_ntc_transfer import FIELDS as SPI_FIELDS, verify_pins

    from check_a3_ntc_four import evaluate as evaluate_four

    four, files["Rework/R4-four.csv"], files["Rework/R4-four.svg"] = evaluate_four(
        root, files, power, ref["mesh"], precharge, spi["budget"], cli
    )
    files["Checks/R4-four.json"] = dump(four)
    transfer = envelope(spi["budget"], precharge, window, four)
    transfer["probe_nets"] = verify_pins(files["Checks/net.xml"])
    with ZipFile(RIG) as rig:
        files["Checks/R4-reset.json"] = dump(bench_reset(
            files["Checks/net.xml"], rig.read("Verification/net.xml"), power["B1_12"]["timing"], transfer
        ))
    files["Checks/R4-transfer.json"] = dump(transfer)
    files["Checks/R4-transfer.csv"] = (",".join(SPI_FIELDS) + "\n").encode()
    phases = phase_current(files, ref["mesh"], power)
    assert phases["minimum_us"] == MIN_RISE_US
    files["Checks/R4-phases.json"] = dump(phases)
    files["Checks/R4-C144.json"] = dump(verify(root, files, power, cli))
    proof = json.loads((root / "thermal-check/R173.json").read_bytes())
    assert (
        proof["matching_nets"] == 434
        and len(proof["matching_CAM"]) == 17
        and proof["matching_positions"] == 294
    )
    assert {**proof["matched_timer"], "CT2": proof["57k6"]["CT2"]} == power["startup"]["timer"]
    assert files["Rework/R173-only.csv"] == (root / "thermal-check/only.csv").read_bytes()
    from check_a3_thermal_captures import (
        NTC_COLUMNS,
        NTC_PROFILES,
        NTC_WAVEFORM_COLUMNS,
    )

    for key, (lo, hi) in NTC_PROFILES.items():
        trip = proof[key.removeprefix("ntc_")]["temperatures"]["hot_off"]
        assert float(lo) <= trip["min_C"] < trip["max_C"] <= float(hi)
    files["Checks/R4-temperatures.csv"] = (",".join(NTC_COLUMNS) + "\n").encode()
    files["Checks/R4-inhibit.csv"] = (",".join(NTC_WAVEFORM_COLUMNS) + "\n").encode()
    files["Checks/RAMP-R173.json"] = dump(proof)
    files["Rework/R173-location.svg"] = (root / "thermal-check/location.svg").read_bytes()
    for name in (
        "check_a3_ntc_inrush_capture.py",
        "check_a3_ntc_r4_capture.py",
        "check_a3_ntc_r4_events.py",
        "check_a3_ntc_transfer.py",
        "a3_config_transfer.py",
        "check_a3_thermal_captures.py",
    ):
        files["Checks/" + name] = (Path("scripts") / name).read_bytes()
    from check_a3_ntc_r4_events import FIELDS

    from check_x61_slot_capture import TRACE, FIELDS as X61_FIELDS

    files["Checks/X61-events.csv"] = (",".join(X61_FIELDS) + "\n").encode()
    files["Checks/X61-current.csv"] = (",".join(TRACE) + "\n").encode()
    files["Checks/check_x61_slot_capture.py"] = Path("scripts/check_x61_slot_capture.py").read_bytes()
    files["docs/x61-slot-margin.md"] = Path("docs/x61-slot-margin.md").read_bytes()
    files["docs/data/a3-r410-slot.json"] = Path("docs/data/a3-r410-slot.json").read_bytes()
    contact = json.loads(files["docs/data/a3-r410-slot.json"])
    assert contact["revision"] == power["revision"] and contact["rise_ms"] == phases["rise_ms"]
    assert contact["banks_uF"] == phases["banks_uF"]
    assert precharge["inputs"]["A3_SLOT_uF"] == {"C5": 0.1, "C134": 2.2}
    files["Checks/R4-events.csv"] = (",".join(FIELDS) + "\n").encode()
    files["Checks/R4-capture.csv"] = (",".join(COLUMNS) + "\n").encode()
    files["Checks/C24-bias.json"] = Path("docs/data/a3-ntc-ramp-caps.json").read_bytes()
    files["Checks/C23-bias.json"] = Path("docs/data/a3-ntc-aux-bias.json").read_bytes()
    for face in ("top", "bottom"):
        for group in ("sense", "spi"):
            name = f"{group}-{face}.png"
            files["Drawings/" + name] = (root / "step" / name).read_bytes()
    target = root / "R4.svg"
    plot(root / "review.zip", target, r4=True)
    files["Drawings/R4.svg"] = target.read_bytes()
    copper = compare(files)
    files["Checks/R4-copper.json"] = dump(copper)
    files["Drawings/R4-copper.svg"] = drawing(root / "review.zip", copper)
    doc = Path("docs/manufacturing/a3-ntc-r4.md")
    files[doc.as_posix()] = doc.read_bytes()
    files["README.txt"] = (
        b"A3 NTC RAMP R4.10 engineering review only. Fabrication and assembly on hold.\n"
        b"R4.10 changes PERST# at U7, R4, R5 and C5. R4.9 replaced R3 with a Toshiba CST3 Q1. R4.8 moved R171, R25 and two plated holes. Do not reuse older drill, stencil or placement files. Use the new PCB. C144 220 pF, C173 10 nF. Do not interchange U46 with R2. Use only these CAM, BOM and CPL files together.\n"
        b"R23 moved to the bottom next to U6 after R4.3. Fill, planarize and cap all 188 listed vias, including R23.1, U22.7 and both faces of the shared U6.2 / R171.2 via.\n"
        b"J3 uses 18 top stencil apertures and 4 plated shield slots without paste. Include a separate soldering and inspection step for all 4 tabs.\n"
        b"Extract all, then open Hardware/Card/x61_accel.kicad_pro. See Drawings/RAMP.pdf and docs/manufacturing/a3-ntc-r4.md.\n"
        b"Check R7 from JP1 power-on. C167 820 pF. 680 pF and 1 nF are comparisons only. Read Checks/R4-C167.json.\n"
        b"C144-C173-trial.csv is a paired laboratory rework, never a BOM. Fails at JP1 3.3165 V. See R4-timing-trial.json before use.\n"
        b"R4-four.csv is an alternative four-part B1.12 experiment on the default assembly. HOLD. See Checks/R4-four.json. Keep C166 open.\n"
        b"See Checks/R4-transfer.json for frame counts. Join R4-events.csv and R4-transfer.csv using check_a3_ntc_transfer.py.\n"
        b"R173 rework only changes the thermal setpoint. RYZ0010A STEP is a maximum envelope.\n"
        b"For X61 read docs/x61-slot-margin.md. X61-events.csv and X61-current.csv contain headers only.\n"
        b"Computed estimates only. Bench B1.12 Mini 3V3 only. Do not connect bench USB-C power in the laptop.\n"
    )
    readback(cli, root / "review.zip", files, root)
    from check_a3_r4_edge import compare as compare_socket
    edge = compare_socket(root / "review.zip")
    files["Drawings/R4-edge.svg"] = OUT.with_name(OUT.name + "-edge.svg").read_bytes()
    files["Checks/R4-edge.json"] = dump(edge)
    save(OUT.with_suffix(".zip"), files)
    with ZipFile(OUT.with_suffix(".zip")) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(files)
    for suffix, member in [
        (".svg", "R4.svg"),
        ("-copper.svg", "R4-copper.svg"),
        ("-lands.svg", "R4-lands.svg"),
        ("-spi.svg", "R4-spi.svg"),
        ("-io1.svg", "R4-io1.svg"),
        ("-clkreq.svg", "R4-clkreq.svg"),
        ("-perst.svg", "R4-perst.svg"),
        ("-spi-top.png", "spi-top.png"),
        ("-spi-bottom.png", "spi-bottom.png"),
        ("-sense.svg", "R4-sense.svg"),
        ("-sense-top.png", "sense-top.png"),
        ("-sense-bottom.png", "sense-bottom.png"),
        ("-top.png", "top.png"),
        ("-bottom.png", "bottom.png"),
    ]:
        (OUT.parent / (OUT.name + suffix)).write_bytes(files["Drawings/" + member])
    OUT.with_name(OUT.name + "-four.svg").write_bytes(files["Rework/R4-four.svg"])
    OUT.with_name(OUT.name + "-timing.svg").write_bytes(files["Rework/C144-C173-location.svg"])
    OUT.with_name(OUT.name + "-C167.svg").write_bytes(files["Rework/C167-location.svg"])
    OUT.with_name(OUT.name + "-R173.svg").write_bytes(files["Rework/R173-location.svg"])
    print("R4.10", len(files), ports["A3_edge_contacts_verified"], "edge contacts")
