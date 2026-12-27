"""Rebuild P2 with KiCad 9 Python and an Open Cascade interpreter."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from extract_x61_slot import CARD

ART = CARD.with_name("A3-NTC-RAMP-R4-P2")
STEM = "Hardware/Card/x61_accel"


def publish(root):
    data = (root / "P2.zip").read_bytes()
    with ZipFile(root / "P2.zip") as z:
        assert (
            z.testzip() is None
            and z.read("README.md") == Path("docs/manufacturing/a3-reset-p2.md").read_bytes()
        )
        for name, suffix in (("P2.svg", ".svg"), ("top.png", "-top.png"), ("bottom.png", "-bottom.png")):
            Path(str(ART) + suffix).write_bytes(z.read("Drawings/" + name))
        Path(str(ART) + "-thermal.svg").write_bytes(z.read("Drawings/P2-thermal.svg"))
        Path(str(ART) + "-x6s.svg").write_bytes(z.read("Assembly/X6S/locations.svg"))
        Path("docs/data/a3-p2c-x6s.json").write_bytes(z.read("Assembly/X6S/Checks/results.json"))
        Path(str(ART) + "-gate.svg").write_bytes(z.read("Drawings/P2-gate.svg"))
        Path(str(ART) + "-filter.svg").write_bytes(z.read("Drawings/P2-filter.svg"))
        Path(str(ART) + "-interfaces.svg").write_bytes(z.read("Drawings/P2-interfaces.svg"))
        Path(str(ART) + "-monitors.svg").write_bytes(z.read("Drawings/P2-monitors.svg"))
        Path(str(ART) + "-width.svg").write_bytes(z.read("Drawings/P2-width.svg"))
        Path(str(ART) + "-C144.svg").write_bytes(z.read("Rework/C144-location.svg"))
    Path(str(ART) + ".zip").write_bytes(data)


def rebuild(root, cli, step_python):
    if root.exists() and any(root.iterdir()):
        raise ValueError("Use an empty build directory to isolate all manufacturing outputs")
    if not root.resolve().is_relative_to(Path("build").resolve()):
        raise ValueError("Use a working folder under build")
    root.mkdir(parents=True, exist_ok=True)

    def stage(script, *args, step=False):
        env = dict(os.environ)
        env["OPENBLAS_NUM_THREADS"] = "1"
        deps = ["ocpdeps"] if step else ["routing-deps", "fabrication-deps"]
        # KiCad's embedded Python on Windows may ignore PYTHONPATH.
        paths = ["scripts", *(str(Path("build", s)) for s in deps)]
        bootstrap = (
            "import runpy,sys; sys.path[:0]="
            + repr(paths)
            + "; sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')"
        )
        subprocess.run(
            [
                step_python if step else sys.executable,
                "-c",
                bootstrap,
                Path("scripts", script + ".py"),
                root,
                *args,
            ],
            check=True,
            env=env,
        )

    stage("check_a3_reset_step", "--model", step=True)
    stage("stage_a3_reset_bias", "--cli", cli)
    pcb = root / (STEM + ".kicad_pcb")
    subprocess.run(
        [
            cli,
            "pcb",
            "export",
            "step",
            "--force",
            "--cut-vias-in-body",
            "--no-dnp",
            "--subst-models",
            "-o",
            root / "P2.step",
            pcb,
        ],
        check=True,
    )
    stage("check_a3_reset_step", step=True)
    for side in ("top", "bottom"):
        subprocess.run(
            [
                cli,
                "pcb",
                "render",
                "--side",
                side,
                "--width",
                "1240",
                "--height",
                "1740",
                "--quality",
                "high",
                "--zoom",
                "0.94",
                "-o",
                root / (side + ".png"),
                pcb,
            ],
            check=True,
        )
    stage("check_a3_reset_thermal", cli)
    stage("check_a3_reset_dc")
    stage("package_a3_reset", cli)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--cli", default="kicad-cli")
    parser.add_argument("--step-python", default="python")
    parser.add_argument("--publish", action="store_true")
    opts = parser.parse_args()
    rebuild(opts.root, opts.cli, opts.step_python)
    if opts.publish:
        publish(opts.root)
