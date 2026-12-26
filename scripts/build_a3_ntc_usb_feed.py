"""Update A3 NTC from the 1bdcff2 RFQ. Use KiCad Python and separate work and output paths."""

import json
import subprocess
from pathlib import Path
from zipfile import ZipFile

import build_a3_ntc_returns as routed
import build_a3_ntc_ring_margin as prev
import build_a3_ntc_via_finish as finish
import pcbnew as pcb
import reinforce_a3_ntc_padstacks as rfq
from build_a3_ntc_outer_width import clearances
from build_a3_ntc_vin import throat
from check_a3_ntc_west_dc import solve_sheet
from route_card_a3 import fill_zones_guarded
from shape_a3_ntc_aux_feed import load_source

# Coordinates are KiCad millimetres. Remove the old centerlines under the pours.

fixes = [
    [
        "In4",
        "DONE",
        0.1016,
        [(102.025, 97.7), (101.515, 98.21), (101.515, 100.85), (101.6, 100.935), (101.6, 102.8)],
    ],
    [
        "In2",
        "USB_JTAG_SELECT",
        0.125,
        [(108.49, 112.44), (112.09, 112.44), (112.475, 112.055), (113.0325, 112.055)],
    ],
    [
        "In4",
        "CORE_GROUP_OK",
        0.1016,
        [
            (117.32, 99.29),
            (117.32, 100.77),
            (117.405, 100.855),
            (117.405, 101.545),
            (117.32, 101.63),
            (117.32, 102.26),
        ],
    ],
    [
        "In4",
        "AUX_2V5",
        0.275,
        [(118.3175, 99.6099), (117.732, 100.1954), (117.732, 101.912), (118.6, 102.78)],
    ],
    [
        "In3",
        "USB_TMS_1V8_SRC",
        0.1016,
        [
            (125.85, 91.6),
            (125.85, 92.7),
            (125.475, 93.075),
            (124.945, 93.075),
            (124.89, 93.02),
            (123.88, 93.02),
            (123.15, 93.75),
        ],
    ],
    ["F", "USB_MAIN_3V3", 0.25, [(102.51, 100.4), (102.61, 100.4), (105.81, 103.6), (106.75, 103.6)]],
    [
        "In4",
        "USB_MAIN_3V3",
        0.3,
        [(124.9005, 106.25), (124.9005, 106.167225), (125.85, 105.217725), (125.85, 99.53)],
    ],
    ["B", "USB_MAIN_3V3", 0.42, [(123.76, 106.25), (125.26, 106.25)]],
    [
        "In2",
        "INIT_N",
        0.1016,
        [(100.77, 85.92), (101.15, 86.3), (101.15, 86.77), (101.225, 86.845), (101.225, 87.875)],
    ],
    [
        "In2",
        "INIT_N",
        0.1016,
        [(100.6, 95.9), (101.17, 96.47), (101.17, 98.25), (101.25, 98.33), (101.25, 100.525)],
    ],
    ["In2", "RAW_2V5", 0.25, [(104.46, 82.54), (102.96, 84.04), (102.96, 87.27), (102.635, 87.595)]],
]
cuts = [
    ["In5", "USB_MAIN_3V3", (112.571428, 105.65), (112.95, 105.75)],
    ["In5", "USB_MAIN_3V3", (112.55, 107.2), (124.9005, 106.25)],
    ["In4", "SERDES_1V1", (114.986415, 91.956915), (121.3, 82.975)],
    ["In2", "USB_MAIN_3V3", (101.51, 83.75), (102.51, 100.4)],
]
pours = [
    [
        "In5",
        "USB_MAIN_3V3",
        "east trunk",
        [
            (111.79, 105.95),
            (112.53, 105.21),
            (113.35, 105.21),
            (115.77, 107.63),
            (115.77, 108.05),
            (116.54, 108.82),
            (116.6, 108.82),
            (116.98, 108.44),
            (116.98, 107.96),
            (118.77, 106.17),
            (123.28, 106.17),
            (123.98, 105.47),
            (125.18, 105.47),
            (125.18, 106.65),
            (124.48, 107.35),
            (120, 107.35),
            (119.49, 107.86),
            (118.44, 107.86),
            (116.42, 109.88),
            (115.96, 109.88),
            (113.36, 107.28),
            (111.79, 107.28),
        ],
        0.16,
        0.2,
        5,
    ],
    [
        "In4",
        "SERDES_1V1",
        "C25",
        [
            (114.54, 91.28),
            (115.18, 90.64),
            (115.18, 84.79),
            (114.02, 83.63),
            (114.02, 78.74),
            (115.12, 77.64),
            (118.19, 77.64),
            (119.54, 78.99),
            (119.54, 80.32),
            (121.78, 82.56),
            (121.78, 83.45),
            (120.51, 83.45),
            (118.67, 81.61),
            (118.67, 79.72),
            (117.76, 78.81),
            (115.47, 78.81),
            (115.16, 79.12),
            (115.16, 82.12),
            (117.02, 83.98),
            (117.02, 90.76),
            (115.52, 92.26),
            (114.54, 92.26),
        ],
        0.16,
        0.24,
        6,
    ],
    [
        "In2",
        "USB_MAIN_3V3",
        "west trunk",
        [
            (100.84, 83.33),
            (102.53, 83.33),
            (102.53, 86.23),
            (102.29, 86.47),
            (102.29, 88.67),
            (103.15, 89.53),
            (103.15, 96.63),
            (102.3, 97.48),
            (102.3, 99.09),
            (103.12, 99.91),
            (103.12, 100.95),
            (101.98, 100.95),
            (101.16, 100.13),
            (101.16, 97.1),
            (101.55, 96.71),
            (101.55, 93.15),
            (101.99, 92.71),
            (101.99, 90.87),
            (101.19, 90.07),
            (101.19, 86.43),
            (101.78, 85.84),
            (101.78, 84.67),
            (100.84, 84.67),
        ],
        0.155,
        0.2,
        4,
    ],
    [
        "F",
        "USB_MAIN_3V3",
        "R137 feed",
        [
            (102.28, 100.18),
            (102.55, 99.91),
            (103.16, 99.91),
            (106.4, 103.15),
            (107.05, 103.15),
            (107.05, 103.92),
            (105.46, 103.92),
            (102.28, 100.74),
        ],
        0.15,
        0.18,
        4,
    ],
    [
        "In2",
        "USB_MAIN_3V3",
        "lower feed",
        [
            (106.38, 103.32),
            (107.36, 103.32),
            (108.23, 104.19),
            (108.23, 107.07),
            (109.7, 108.54),
            (110.51, 108.54),
            (111.34, 107.71),
            (111.34, 106.65),
            (112.95, 106.65),
            (112.95, 108.66),
            (111.68, 109.93),
            (108.66, 109.93),
            (106.75, 108.02),
            (106.75, 104.75),
            (106.38, 104.38),
        ],
        0.16,
        0.2,
        5,
    ],
    [
        "In2",
        "RAW_2V5",
        "west elbow",
        [
            (102.69, 83.86),
            (104.25, 82.3),
            (104.65, 82.3),
            (104.65, 82.81),
            (103.23, 84.23),
            (103.23, 87.23),
            (102.87, 87.59),
            (102.87, 88.29),
            (103.06, 88.48),
            (103.06, 88.68),
            (102.95, 88.79),
            (102.665, 88.79),
            (102.435, 88.56),
            (102.435, 87.58),
            (102.69, 87.325),
        ],
        0.155,
        0.2,
        2,
    ],
]
remove = {
    "West supply USB_MAIN_3V3 6",
    "West supply USB_MAIN_3V3 7",
    "USB_MAIN_3V3 F.Cu widened trunk",
    "USB_MAIN_3V3 lower feed",
    "West supply RAW_2V5 5",
}


SPANS = [
    (
        "In2",
        [
            ("C133 to R137", (101.51, 83.75), (102.51, 100.4)),
            ("central via to transfer via", (106.75, 103.6), (112.55, 107.2)),
        ],
    ),
    ("F", [("R137 to central via", (102.51, 100.4), (106.75, 103.6))]),
    ("In5", [("transfer via to U33", (112.55, 107.2), (124.9005, 106.25))]),
    ("In4", [("FB3 to C25", (114.723396, 91.693853), (121.3, 82.975))]),
]


def zone(brd, n, name, label, coords, gap, minimum, priority):
    prev.octilinear(coords + [coords[0]])
    layer = brd.GetLayerID(n + ".Cu")
    z = pcb.ZONE(brd)
    z.SetLayer(layer)
    z.SetNet(brd.FindNet(name))
    z.SetZoneName(name + " " + label)
    z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetLocalClearance(pcb.FromMM(gap))
    z.SetMinThickness(pcb.FromMM(minimum))
    z.SetAssignedPriority(priority)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    ring = z.Outline()
    ring.NewOutline()
    for x, y in coords:
        ring.Append(pcb.FromMM(x), pcb.FromMM(y))
    brd.Add(z)


def edit(brd, cuts, fixes, pours, remove):
    for n, net, a, d in cuts:
        group = [
            t
            for t in brd.GetTracks()
            if t.Type() == pcb.PCB_TRACE_T and t.GetLayerName() == n + ".Cu" and t.GetNetname() == net
        ]
        for t in prev.extract(group, [a, d]):
            brd.Delete(t)
    prev.revise(brd, {}, fixes, {})
    assert {a.GetZoneName() for a in brd.Zones()} >= remove
    for area in list(brd.Zones()):
        if area.GetZoneName() in remove:
            brd.Delete(area)
    for args in pours:
        zone(brd, *args)


def stage(test, source):
    path, pro, conf, brd = load_source(test, source)
    pcb.KIID.SeedGenerator(3184519)
    edit(brd, cuts, fixes, pours, remove)
    fill_zones_guarded(brd)
    pcb.SaveBoard(str(path), brd)
    pro.write_bytes(conf)
    return path


def native(cli, source, work):
    prev.native(
        cli,
        source,
        work,
        stage_board=stage,
        moves={},
        expand={},
        starting_small=348,
        changed_layers=("F", "B", "In2", "In3", "In4", "In5"),
        report_name="usb-feed",
        prerequisite="via-finish",
    )


def validate(cli, work, step_python, source):
    prev.validate(cli, work, step_python, source, report_name="usb-feed")


LAYOUT = (
    "USB test supply and SerDes decoupling",
    [
        ("In2", "West", ("USB_MAIN_3V3", "RAW_2V5"), 100, 83.15, 4.6),
        ("F", "R137", ("USB_MAIN_3V3",), 101.75, 99.25, 5.55),
        ("In5", "East", ("USB_MAIN_3V3",), 112.0, 104.9, 5.7),
        ("In4", "C25", ("SERDES_1V1",), 113.7, 77.0, 6.45),
    ],
    ["USB / RAW_2V5 (pink)", "Front copper to In2", "In2 to U33 feed", "FB3 to C25 branch"],
)


def c25_branch(work):
    """Hypothetical pad-to-pad test, independent of the two U1 loads and not a capacitor DC load."""
    values = {}
    for stage, path in [("previous", work / "previous.kicad_pcb"), ("revised", work / "base" / rfq.PCB)]:
        board = pcb.LoadBoard(str(path))
        values[stage] = []
        for area in (0.08, 0.02):
            solution = solve_sheet(
                board, path, "SERDES_1V1", [("FB3", "2")], [("C25", "1")], area, loads=[0.1]
            )
            assert solution["residual"] < 1e-6
            values[stage].append(
                {"max_triangle_mm2": area, "resistance_mOhm": round(float(solution["matrix"][0, 0]), 6)}
            )
    for a, b in zip(values["previous"], values["revised"], strict=True):
        assert b["resistance_mOhm"] < a["resistance_mOhm"]
    return values


def finalize(cli, work, output, source):
    import sys

    with ZipFile(work / "checked.zip") as archive:
        files = {k: archive.read(k) for k in archive.namelist()}
    with ZipFile(source) as archive:
        prior = {k: archive.read(k) for k in archive.namelist() if k.startswith("CAM/")}
        assert archive.read(rfq.PCB) == (work / "previous.kicad_pcb").read_bytes()
    path = work / "base" / rfq.PCB
    assert files[rfq.PCB] == path.read_bytes()
    board = pcb.LoadBoard(str(path))
    report = json.loads(files["Checks/A3-NTC-usb-feed.json"])
    report["environment"] = finish.screen_environment(work, expected_changes=0)
    finish.sync_evidence(work, files, report, board, feed=True)
    report["pcie"], report["angles_nm"] = routed.verify_routes(work, board)
    report["dc_85C"] = json.loads((work / "dc.json").read_bytes())
    assert len(report["dc_85C"]) == 14
    assert all(len(row["revised"]) == 2 for row in report["dc_85C"].values())
    report["single_layer_via_groups"] = prev.retain_groups(
        source, work / "checked.zip", board, pcb.LoadBoard(str(work / "previous.kicad_pcb")), {}
    )
    report["corridors"] = {}
    with ZipFile(source) as old, ZipFile(work / "checked.zip") as new:
        for name, window in [("center_within_0.50mm", 0.50), ("edge_within_0.12mm", None)]:
            widths = {"previous": throat(old, window, SPANS), "revised": throat(new, window, SPANS)}
            for a, b in zip(widths["previous"], widths["revised"], strict=True):
                assert a["segment"] == b["segment"] and b["corridor_mm"] >= a["corridor_mm"], (a, b)
            report["corridors"][name] = widths
    for net, r in report["dc_85C"].items():
        for a, b in zip(r["previous"], r["revised"], strict=True):
            assert a["max_triangle_mm2"] == b["max_triangle_mm2"]
            assert max(a["residual_A"], b["residual_A"]) < 1e-6
            for key in ("sources", "targets", "loads_A"):
                assert a[key] == b[key], net
            r.setdefault("delta_peak_mV", []).append(round(max(b["drop_mV"]) - max(a["drop_mV"]), 7))
    assert report["ring_screen"][1]["via_annular_ring"][0]["count"] == 0
    assert report["tool_counts"] == {"0.15": 348, "0.2": 309}
    assert max(report["dc_85C"]["USB_MAIN_3V3"]["delta_peak_mV"]) < -29
    report["c25_copper_test"] = c25_branch(work)
    report["outer_spacing"] = clearances(board)
    for layer, margins in report["outer_spacing"].items():
        for kind, dist in margins.items():
            assert dist["closest_mm_and_nets"][0] >= (0.127 if kind == "track" else 0.130), (
                layer,
                kind,
                dist,
            )
    files["Drawings/A3-NTC-usb-feed.png"] = prev.review(
        board, prior, files, pcb.LoadBoard(str(work / "previous.kicad_pcb")), layout=LAYOUT
    )
    # The C2 coupon has no product routing. Check the drill, section sites and fill schedule below.
    files["START-HERE-A3-NTC-RFQ.md"] = rfq.RFQ_GUIDE.read_bytes()
    widths = []
    for layer, info in report["gerber"].items():
        for key in ("below_4_mil", "below_5_mil"):
            widths.append(
                {
                    "layer": layer,
                    "threshold": key,
                    "segments": info[key]["segments"],
                    "total mm": info[key]["mm"],
                }
            )
    files["Checks/A3-NTC-line-widths.csv"] = rfq.csv_bytes(list(widths[0]), widths)
    routed.render_assembly(cli, work, path, files)
    files["Checks/A3-NTC-usb-feed.json"] = rfq.json_bytes(report)
    candidate = work / "candidate.zip"
    candidate.write_bytes(rfq.zip_bytes(files))
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("render_a3_ntc_review.py")),
            candidate,
            output,
            "--cli",
            cli,
        ],
        check=True,
    )
    with ZipFile(source) as previous, ZipFile(output) as updated:
        for k in (
            "Checks/A3-NTC-C2-drill-web.csv",
            "Checks/A3-NTC-C2-section-samples.csv",
            "CAM/A3-via-in-pad.csv",
            "Checks/A3-NTC-drill-changes.csv",
            f"Coupon/{rfq.NAME}.zip",
            "CAM/A3-NTC.ipc",
            "CAM/x61_accel-PTH.drl",
            "CAM/x61_accel-NPTH.drl",
        ):
            if k.endswith(".drl"):
                assert rfq.drill_positions(updated.read(k)) == rfq.drill_positions(previous.read(k))
            else:
                assert updated.read(k) == previous.read(k), k
        assert updated.testzip() is None
    print("Verified copper coverage, widths, fill, and IPC", flush=True)


if __name__ == "__main__":
    import argparse

    if not __debug__:
        raise RuntimeError("Validation requires assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cli", type=Path, default=Path("C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"))
    parser.add_argument("--step-python", type=Path, required=True)
    args = parser.parse_args()
    source, work, output = [p.resolve() for p in (args.baseline, args.work, args.output)]
    assert source != output
    work.mkdir(parents=True)
    native(args.cli, source, work)
    validate(args.cli, work, args.step_python, source)
    finish.dc_compare(work)
    finalize(args.cli, work, output, source)
