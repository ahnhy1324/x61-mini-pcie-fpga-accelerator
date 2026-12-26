"""Screen 4/5 mil widths on disposable A3 NTC copies. No changes to the RFQ."""

import argparse
import csv
import json
import subprocess
from collections import Counter
from pathlib import Path

import pcbnew as pcb

from build_a3_ntc_rfq import json_bytes
from route_card_a3 import fill_zones_guarded
from shape_a3_ntc_aux_feed import load_source
from check_a3_ntc_routes import HIGH_SPEED, high_speed


def screen(cli, source, work, mode):
    folder = work / mode
    path, project, settings, board = load_source(folder, source)
    initial = high_speed(board)
    updates = Counter()
    for t in board.GetTracks():
        if t.Type() != pcb.PCB_TRACE_T or t.GetNetname().rsplit("/", 1)[-1] in HIGH_SPEED:
            continue
        face = t.GetLayer() in (pcb.F_Cu, pcb.B_Cu)
        if mode == "inner_4mil" and face or mode == "outer_5mil" and not face or mode == "reference":
            continue
        target = 127000 if face else 101600
        if t.GetWidth() < target:
            updates[t.GetLayerName()] += 1
            t.SetWidth(target)
    if updates:
        fill_zones_guarded(board)
        pcb.SaveBoard(str(path), board)
        project.write_bytes(settings)
    assert high_speed(board) == initial
    report = folder / "drc.json"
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
            report,
            path,
        ],
        check=True,
    )
    data = json.loads(report.read_bytes())
    assert not data["schematic_parity"]
    hits = data["violations"]
    causes = Counter(v["type"] for v in hits)
    if mode == "reference":
        assert not hits and not data["unconnected_items"]
    return {
        "resized_segments": updates,
        "total_segments_resized": sum(updates.values()),
        "unconnected": len(data["unconnected_items"]),
        "drc_items": len(hits),
        "by_type": causes,
        "examples": [next(v for v in hits if v["type"] == k) for k in sorted(causes)],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--cli", type=Path, default=Path("C:/Program Files/KiCad/9.0/bin/kicad-cli.exe"))
    args = parser.parse_args()
    cases = {
        mode: screen(args.cli, args.source.resolve(), args.work.resolve(), mode)
        for mode in ("reference", "inner_4mil", "outer_5mil", "both")
    }
    for k, v in cases.items():
        print(k, v["total_segments_resized"], v["drc_items"], v["by_type"])
    (args.work / "screen.json").write_bytes(json_bytes(cases))
    board = pcb.LoadBoard(str(args.work.resolve() / "reference" / "Hardware/Card/x61_accel.kicad_pcb"))
    tracks = {t.m_Uuid.AsString(): t for t in board.GetTracks() if t.Type() == pcb.PCB_TRACE_T}
    with (args.work / "conflicts.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "what-if",
                "DRC type",
                "layer",
                "track",
                "from X",
                "from Y",
                "to X",
                "to Y",
                "prior width mm",
                "trial width mm",
                "other object",
                "other X",
                "other Y",
                "KiCad detail",
            ]
        )
        for mode in ("inner_4mil", "outer_5mil"):
            drc = json.loads((args.work / mode / "drc.json").read_bytes())
            for hit in drc["violations"]:
                first, second = hit["items"]
                target = 101600 if mode == "inner_4mil" else 127000

                def changed(item):
                    t = tracks.get(item["uuid"])
                    return (
                        t is not None
                        and t.GetWidth() < target
                        and t.GetNetname().rsplit("/", 1)[-1] not in HIGH_SPEED
                    )

                if not changed(first):
                    first, second = second, first
                assert changed(first)
                t = tracks[first["uuid"]]
                writer.writerow(
                    [
                        mode,
                        hit["type"],
                        t.GetLayerName(),
                        t.GetNetname(),
                        *[pcb.ToMM(k) for pos in (t.GetStart(), t.GetEnd()) for k in pos],
                        pcb.ToMM(t.GetWidth()),
                        pcb.ToMM(target),
                        second["description"],
                        second["pos"]["x"],
                        second["pos"]["y"],
                        hit["description"],
                    ]
                )
