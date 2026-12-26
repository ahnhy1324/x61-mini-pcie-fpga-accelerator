"""Re-evaluate archived A3 NTC input comparisons from their individual KiCad boards.

Run under KiCad Python at the repository root with the usual routing dependencies.
No checkout or history rewriting. Output is staged in a separate directory.
"""

import io
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from build_a3_ntc_ring_margin import rails
from check_a3_ntc_west_dc import solve_sheet

RFQ = Path("review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip")
PCB = "Hardware/Card/x61_accel.kicad_pcb"
STAGES = {
    "inner-width": ("eaf7a70", "ec7d43c"),
    "outer-width": ("ec7d43c", "ca951c9"),
    "returns": ("326b9d4", "bf2a097"),
    "ring-margin": ("bf2a097", "38ae35d"),
    "via-finish": ("38ae35d", "1bdcff2"),
    "usb-feed": ("1bdcff2", "ee9a0f6"),
}


def recalculate(work):
    work.mkdir(exist_ok=True, parents=True)
    seen = {}
    with ZipFile(RFQ) as current:
        for stage, versions in STAGES.items():
            filename = f"A3-NTC-{stage}.json"
            report = json.loads(current.read("Checks/" + filename))
            for net in ("SLOT_3V3", "SELECTED_3V3"):
                if net not in report["dc_85C"]:
                    continue
                prior = report["dc_85C"][net]
                for which, version in zip(("previous", "revised"), versions, strict=True):
                    if (version, net) not in seen:
                        path = work / (version + ".kicad_pcb")
                        with ZipFile(
                            io.BytesIO(
                                subprocess.check_output(["git", "show", version + ":" + RFQ.as_posix()])
                            )
                        ) as archive:
                            path.write_bytes(archive.read(PCB))
                            if version == "ee9a0f6":
                                assert archive.read(PCB) == current.read(PCB)
                        board = pcb.LoadBoard(str(path))
                        src, dst, amps = rails(board)[net]
                        settings = {"sources": src, "targets": dst, "loads_A": amps}
                        entries = []
                        for area in (0.08, 0.02):
                            data = solve_sheet(board, path, net, src, dst, area, loads=amps)
                            assert data["residual"] < 1e-6
                            entries.append(
                                {
                                    "max_triangle_mm2": area,
                                    "drop_mV": (data["matrix"] @ amps).round(7).tolist(),
                                    "residual_A": data["residual"],
                                    "barrels": data["barrels"],
                                }
                            )
                        seen[version, net] = settings, entries
                    settings, entries = seen[version, net]
                    if "targets" in prior:
                        prior.update(settings)
                    for old, new in zip(prior[which], entries, strict=True):
                        assert old["max_triangle_mm2"] == new["max_triangle_mm2"]
                        old.update({k: v for k, v in {**settings, **new}.items() if k in old})
                if "delta_peak_mV" in prior:
                    prior["delta_peak_mV"] = [
                        round(max(b["drop_mV"]) - max(a["drop_mV"]), 7)
                        for a, b in zip(prior["previous"], prior["revised"], strict=True)
                    ]
                print(stage, net, prior["previous"][1]["drop_mV"], prior["revised"][1]["drop_mV"], flush=True)
            (work / filename).write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable validation assertions")
    recalculate(Path(sys.argv[1]).resolve())
