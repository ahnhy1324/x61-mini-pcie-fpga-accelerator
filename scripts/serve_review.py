"""Serve the tracked review on loopback. Read current drawings directly from their design ZIPs."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from urllib.parse import urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CARD = "review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
BENCH = "review/b1-cem-release-timer/B1.12-MINI-DELAY.zip"
P2 = "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2.zip"
POR = "review/b1-cem-release-timer/B1.13-MINI-POR.zip"
P2D = "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2D.zip"
P2E = "review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip"
B114 = "review/b1-cem-release-timer/B1.14-MINI-POR.zip"
MONITOR = "review/b1-cem-release-timer/B1.14-M.zip"
ASSETS = {
    "/review/current/P2E.pdf": (P2E, "Drawings/P2E.pdf"),
    "/review/current/P2E.step": (P2E, "Assembly/P2E.step"),
    "/review/current/P2E-BOM.csv": (P2E, "Assembly/P2E-BOM.csv"),
    "/review/current/P2E-CPL.csv": (P2E, "Assembly/P2E-CPL.csv"),
    "/review/current/P2E-start.csv": (P2E, "Checks/P2E-start.csv"),
    "/review/current/P2E-sleep.csv": (P2E, "Checks/P2E-sleep.csv"),
    "/review/current/P2E-R173.svg": (P2E, "Rework/R173-location.svg"),
    "/review/current/B1.14-M.pdf": (MONITOR, "Review/B1.14-M.pdf"),
    "/review/current/B1.14-M.step": (MONITOR, "Assembly/B1.14-M-assembly.step"),
    "/review/current/B1.14-M-BOM.csv": (MONITOR, "Assembly/BOM.csv"),
    "/review/current/B1.14-M-CPL.csv": (MONITOR, "Assembly/CPL.csv"),
    "/review/current/B1.14-M-cold.csv": (MONITOR, "Verification/B1.14-M-cold.csv"),
    "/review/current/B1.14-M-restart.csv": (MONITOR, "Verification/B1.14-M-restart.csv"),
    "/review/current/P2D-thermal.csv": (MONITOR, "Verification/P2D-thermal.csv"),
    "/review/current/P2D-inhibit.csv": (MONITOR, "Verification/P2D-inhibit.csv"),
    "/review/current/B1.14.pdf": (B114, "Review/B1.14.pdf"),
    "/review/current/B1.14.step": (B114, "Assembly/B1.14-assembly.step"),
    "/review/current/B1.14-BOM.csv": (B114, "Assembly/BOM.csv"),
    "/review/current/B1.14-CPL.csv": (B114, "Assembly/CPL.csv"),
    "/review/current/B1.14-restart.csv": (B114, "Verification/B1.14-restart.csv"),
    "/review/current/P2D.pdf": (P2D, "Drawings/P2D.pdf"),
    "/review/current/P2D.step": (P2D, "Assembly/P2D.step"),
    "/review/current/P2D-BOM.csv": (P2D, "Assembly/P2D-BOM.csv"),
    "/review/current/P2D-CPL.csv": (P2D, "Assembly/P2D-CPL.csv"),
    "/review/current/P2D-restart.csv": (P2D, "Checks/P2D-restart.csv"),
    "/review/current/P2D-top.png": (P2D, "Drawings/top.png"),
    "/review/current/P2D-bottom.png": (P2D, "Drawings/bottom.png"),
    "/review/current/B1.13.pdf": (POR, "Review/B1.13.pdf"),
    "/review/current/B1.13.step": (POR, "Assembly/B1.13-assembly.step"),
    "/review/current/B1.13-BOM.csv": (POR, "Assembly/BOM.csv"),
    "/review/current/B1.13-CPL.csv": (POR, "Assembly/CPL.csv"),
    "/review/current/B1.13-events.csv": (POR, "Verification/B1.13-events.csv"),
    "/review/current/P2.pdf": (P2, "Drawings/P2.pdf"),
    "/review/current/P2.step": (P2, "Assembly/P2.step"),
    "/review/current/P2-BOM.csv": (P2, "Assembly/P2-BOM.csv"),
    "/review/current/P2-CPL.csv": (P2, "Assembly/P2-CPL.csv"),
    "/review/current/A3-R4.pdf": (CARD, "Drawings/RAMP.pdf"),
    "/review/current/B1.12.pdf": (BENCH, "Review/B1.12.pdf"),
    "/review/current/A3-R4.step": (CARD, "Assembly/RAMP.step"),
    "/review/current/B1.12.step": (BENCH, "Assembly/B1.12-assembly.step"),
    "/review/current/R173.svg": (CARD, "Rework/R173-location.svg"),
    **{
        "/review/current/" + f: (CARD, "Drawings/Layers/" + f)
        for f in [
            "top.png",
            "bottom.png",
            "U1.png",
            "x61_accel-F_Cu.png",
            "x61_accel-In1_Cu.png",
            "x61_accel-In2_Cu.png",
            "x61_accel-In3_Cu.png",
            "x61_accel-In4_Cu.png",
            "x61_accel-In5_Cu.png",
            "x61_accel-In6_Cu.png",
            "x61_accel-B_Cu.png",
            "x61_accel-F_Mask.png",
            "x61_accel-B_Mask.png",
            "x61_accel-F_Paste.png",
            "x61_accel-B_Paste.png",
            "x61_accel-F_Silkscreen.png",
            "x61_accel-B_Silkscreen.png",
            "x61_accel-Edge_Cuts.png",
            "x61_accel-PTH.png",
            "x61_accel-NPTH.png",
        ]
    },
}


ASSETS.update(
    {
        f"/review/current/{prefix}/" + Path(member).name: (variant, member)
        for prefix, variant in (("p2", P2), ("p2d", P2D), ("p2e", P2E))
        for archive, member in ASSETS.values()
        if archive == CARD and member.startswith("Drawings/Layers/")
    }
)


for name in ("2-5-15.pdf", "BOM.csv", "CPL.csv", "handoff.csv", "cold.csv", "restart.csv"):
    file = "P2D-X5R-" + name
    folder = "Checks/" if name in ("handoff.csv", "cold.csv", "restart.csv") else ""
    ASSETS["/review/current/" + file] = (P2D, "Assembly/X5R/" + folder + file)
ASSETS["/review/current/P2D-X5R-changes.csv"] = (P2D, "Assembly/X5R/changes.csv")


def tracked_files():
    return set(
        check_output(
            ["git", "ls-files", "-z", "--", "review", "docs", "hardware", "scripts", "README.md"], cwd=ROOT
        )
        .decode()
        .split("\0")
    )


class Review(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        if self.headers.get("Host") not in ("127.0.0.1:8765", "localhost:8765"):
            return self.send_error(403)
        url = urlsplit(self.path).path
        if url in ("/", "/review", "/review/"):
            self.send_response(302)
            self.send_header("Location", "/review/index.html#p2e")
            self.end_headers()
            return None
        if url in ASSETS:
            archive, member = ASSETS[url]
            with ZipFile(ROOT / archive) as z:
                data = z.read(member)
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(member))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return BytesIO(data)
        file = Path(self.translate_path(self.path)).resolve()
        # The server can outlive an export. Refresh the allowlist when Git updates its index.
        global TRACKED, INDEX_TIME
        modified = INDEX.stat().st_mtime_ns
        if INDEX_TIME != modified:
            TRACKED = tracked_files()
            INDEX_TIME = modified
        if (
            not file.is_relative_to(ROOT)
            or file.relative_to(ROOT).as_posix() not in TRACKED
            or not file.is_file()
        ):
            return self.send_error(404)
        return super().send_head()


if __name__ == "__main__":
    INDEX = ROOT / check_output(["git", "rev-parse", "--git-path", "index"], cwd=ROOT, text=True).strip()
    INDEX_TIME = INDEX.stat().st_mtime_ns
    TRACKED = tracked_files()
    with ThreadingHTTPServer(("127.0.0.1", 8765), Review) as server:
        print("http://127.0.0.1:8765/review/index.html#p2e", flush=True)
        server.serve_forever()
