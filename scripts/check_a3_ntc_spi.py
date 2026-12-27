"""Measure configuration traces in both X2 sets and compare read and boot-time budgets."""

import csv
import io
import json
import math
import subprocess
from collections import Counter
from zipfile import ZipFile

import pcbnew as pcb
from a3_config_transfer import MEGABITS, SCOPE, START_MS
from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from route_a3_ntc_spi import CS, D0, D1, D2, D3
from shapely import Point, union_all

PREVIOUS = "8c19dfcdfa0b052e747c8aa51d35134558789eea:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
CLK = "/configuration/SPI_CLK"
SRC = "SPI_CLK_SRC"
PINS = {
    CS: "U1.R2 U6.1 R23.2",
    D0: "U1.W2 U6.5 R170.2",
    D1: "U1.V2 U6.2 R171.2",
    D2: "U1.Y2 U6.3 R25.2",
    D3: "U1.W1 U6.7 R26.2",
    SRC: "U1.U3 R16.1 R24.2",
    CLK: "U6.6 R16.2",
}
COLORS = dict(
    zip(PINS, ["#ba4144", "#15765e", "#165db1", "#8c4caf", "#ab6100", "#465066", "#465066"], strict=True)
)
LAYERS = ["F", "In1", "In2", "In3", "In4", "In5", "In6", "B"]


def drill_changes(old, new):
    def holes(src):
        # Compare all round holes and both ends of each slot, including tool and plating.
        return Counter(
            (plated, *(round(v, 5) for v in g.bounds), round(g.area, 6)) for g, plated in drill_data(src)
        )

    def bore(x, y, d=0.15):
        r = d / 2
        return (
            True,
            round(x - r, 5),
            round(-y - r, 5),
            round(x + r, 5),
            round(-y + r, 5),
            round(Point(x, -y).buffer(r, quad_segs=48).area, 6),
        )

    a, b = holes(old), holes(new)
    gone = [
        (103.25, 114.225),  # R4.7 moves the USB_JTAG_OE_N via away from R120.
        (103.22, 104.08, 0.2),
        (113.487, 110.48, 0.2),  # R4.2 drill file has 1 um resolution.
        (101.95, 115.525),
        (104.592, 114.208),
        (124.85, 115.3),
        (116.2, 114.75),
        (113.4, 114.85),
        (116, 110.55),
        (100.825, 113.525),
        (129.304, 102.224),
        (108.6, 107.2),
        (112.85, 111.65),
        (127.5, 102.51, 0.2),
    ]
    added = [(103.25, 114.182), (113.685, 110.32, 0.2), (108.04, 111.25), (112.892, 111.632), (107.225, 107.8), (111.35, 111.55)]
    assert a - b == Counter(bore(*v) for v in gone) and b - a == Counter(bore(*v) for v in added)
    return {
        "unchanged": (a & b).total(),
        "removed_xy_mm": [v[:2] for v in gone],
        "added_xy_mm": [v[:2] for v in added],
    }


def feed(layer, z):
    copper = union_all([shape(o) for o in layer if net(o) == "USB_MAIN_3V3"])
    pts = [Point(106.75, -103.6), Point(112.55, -107.2)]
    other = [
        g for g, p in drill_data(z) if p and g.intersects(copper) and not any(g.contains(c) for c in pts)
    ]
    area = copper.difference(union_all(other))

    def passes(w):
        g = area.buffer(-w / 2000)
        return any(all(s.intersects(c.buffer(0.20)) for c in pts) for s in getattr(g, "geoms", [g]))

    lo, hi = 90, 1000
    assert passes(lo) and not passes(hi)
    while hi - lo > 1:
        k = (hi + lo) // 2
        if passes(k):
            lo = k
        else:
            hi = k
    return lo


def key(l, a, c, d, e, w):
    return (l, *sorted([(round(a, 6), round(c, 6)), (round(d, 6), round(e, 6))]), round(w, 6))


def read(z, board=None):
    rows = {}
    for n in PINS:
        rows[n] = {"lines": [], "vias": [], "pads": {}}
    for l in LAYERS:
        objects = copper_objects(z, l)
        if l == "In2":
            width = feed(objects, z)
        for o in objects:
            n = net(o)
            if n not in rows:
                continue
            r = rows[n]
            if isinstance(o, Line):
                r["lines"].append(key(l, o.x1, -o.y1, o.x2, -o.y2, o.aperture.diameter))
            else:
                assert isinstance(o, Flash)
                if ".P" in o.attrs:
                    r["pads"][".".join(o.attrs[".P"][:2])] = (l, o.x, -o.y)
                elif l == "In1":
                    r["vias"].append((o.x, -o.y))
    for n, r in rows.items():
        assert set(r["pads"]) == set(PINS[n].split())
        r["mm"] = round(sum(math.dist(a, b) for _, a, b, _ in r["lines"]), 6)
        r["count"] = len(r["vias"])
        r["segments"] = len(r["lines"])
        if board:
            tracks = [t for t in board.GetTracks() if t.GetNetname() == n]
            lines = [t for t in tracks if t.Type() == pcb.PCB_TRACE_T]
            vias = [pcb.ToMM(t.GetPosition()) for t in tracks if t.Type() == pcb.PCB_VIA_T]
            assert Counter(r["vias"]) == Counter(vias)
            assert Counter(r["lines"]) == Counter(
                key(
                    board.GetLayerName(t.GetLayer()).split(".")[0],
                    *pcb.ToMM(t.GetStart()),
                    *pcb.ToMM(t.GetEnd()),
                    pcb.ToMM(t.GetWidth()),
                )
                for t in lines
            ), n
            if n not in [CLK, SRC]:
                for _, (a, b), (c, d), w in r["lines"]:
                    assert (
                        w == 0.125
                        and math.hypot(a - c, b - d) >= 0.09999
                        and min(abs(a - c), abs(b - d), abs(abs(a - c) - abs(b - d))) < 0.000002
                    )
    return rows, width


def timing(routes, power):
    def path(n):
        r = routes[n]
        return r["mm"] + 0.95 * r["count"]

    delay = (path(SRC) + path(CLK) + max(map(path, (D0, D1, D2, D3)))) * 0.007
    timer = power["startup"]["timer"]
    mbits = MEGABITS[1]
    payload = mbits * 1000 / (62 * 0.8 * 4)
    assert abs(timer["payload_ms"][1] - timer["TP1_ms"] - payload) < 1e-6
    extra = START_MS
    rig = power["B1_12"]["timing"]["from_3p003V_by_ramp_mV_per_ms"]["aligned"]["ready_ms"][0]
    rows = []
    for freq in [19.4, 38.8, 62]:
        fast, slow = freq * 1.2, freq * 0.8
        period = 1000 / fast
        rate = slow * 4 / 1000
        base = {k: t["end_example_ms"] - payload + extra for k, t in power["timing"]["completion"].items()}
        rows.append(
            {
                "MHz": freq,
                "fast_MHz": fast,
                "slow_MHz": slow,
                "low_ns": 0.4 * period,
                "read40_ns": 0.4 * period - 11 - delay,
                "read50_ns": 0.5 * period - 11 - delay,
                "read100_ns": period - 11 - delay,
                "payload_ms": mbits / rate,
                "finish_ms": {k: v + mbits / rate for k, v in base.items()},
                "max_Mbit_100": (100 - base["delay_x2"]) * rate,
                "max_Mbit_rig": (rig - base["delay_x2"]) * rate,
            }
        )
    return {
        "board_ns": delay,
        "frame_model": SCOPE,
        "payload_Mbit": mbits,
        "extra_ms": extra,
        "aligned_min_ms": rig,
        "rows": rows,
        "scope": "Sensitivity only. 7 ps/mm, 0.95 mm per via, full trees including pull-ups. No R16 RC, jitter, package, crossing threshold or IBIS. Assumed 192 initial cycles, 5 us tVMC, 56 distinct EBR writes at quad rate and separate 33 ms initialization allowance. No guaranteed capture phase, compression or endpoint-ready time.",
    }


def summary(rows):
    return {
        "mm": round(sum(r["mm"] for r in rows.values()), 6),
        "segments": sum(r["segments"] for r in rows.values()),
        "vias": sum(r["count"] for r in rows.values()),
        "nets": {
            n.split("/")[-1]: {k: v for k, v in r.items() if k not in ("lines", "vias")}
            for n, r in rows.items()
        },
    }


def diagram(before, after):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="760" viewBox="0 0 1360 760" font-family="Malgun Gothic, sans-serif"><rect width="1360" height="760" fill="#f0f4f7"/>'
    ]

    def label(x, y, msg, size=17, color="#17364d", weight=500, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" font-size="{size}" text-anchor="{anchor}">{msg}</text>'
        )

    label(28, 42, "FPGA 구성 플래시   /   배선과 풀업 저항 위치", 26, weight=700)
    label(1328, 40, "Gerber X2    ·    같은 축척    ·    상면에서 본 8층 중첩", 17, anchor="end")
    for x, rev, nets in ((24, "R4.2", before), (696, "R4.7", after)):
        s = summary(nets)
        svg.append(f'<rect x="{x}" y="69" width="640" height="463" rx="12" fill="white"/>')
        label(x + 20, 104, rev, 22, weight=700)
        label(
            x + 615,
            103,
            f"{s['mm']:.2f} mm     /     선분 {s['segments']}개     /     비아 {s['vias']}개",
            19,
            anchor="end",
        )

        def pt(a, c, x=x):
            return (x + 20 + (a - 100) * 20, 115 + (c - 98.5) * 20)

        def box(a, c, w, h, fill):
            px, py = pt(a, c)
            svg.append(f'<rect x="{px}" y="{py}" width="{20 * w}" height="{20 * h}" rx="4" fill="{fill}"/>')

        box(105.5, 98.5, 19, 11, "#eef2f5")
        box(108, 109.95, 4, 4, "#dce5ec")
        label(x + 276, 151, "U1   /   FPGA", 17, "#536c7b", 700)
        if rev == "R4.7":
            label(x + 220, 389, "U6", 17, "#374f62", 700, "middle")
        paths = []
        for n, r in reversed(nets.items()):
            color = COLORS[n]
            for _, p, q, w in r["lines"]:
                a, c = pt(*p)
                d, e = pt(*q)
                paths.append((color, f"M{a:.2f} {c:.2f}L{d:.2f} {e:.2f}", 20 * w))
        for col, path, w in paths:
            svg.append(f'<path d="{path}" stroke="{col}" stroke-width="{w:.3f}" stroke-linecap="round"/>')
        for n, r in nets.items():
            color = COLORS[n]
            for name, (_, a, c) in r["pads"].items():
                px, py = pt(a, c)
                svg.append(f'<rect x="{px - 4}" y="{py - 4}" width="8" height="8" rx="1.5" fill="{color}"/>')
                ref = name.split(".")[0]
                if ref in ("R23", "R25", "R26"):
                    dx, dy, anchor = {
                        "R23": (-10, -11, "end"),
                        "R25": (10, -9, "start"),
                        "R26": (-10, 16, "end"),
                    }[ref]
                    if rev == "R4.2" and ref == "R25":
                        dx, dy, anchor = -48, 32, "end"
                    if rev == "R4.2" and ref == "R26":
                        dx, dy, anchor = 19, 28, "start"
                    if rev == "R4.7" and ref == "R23":
                        dx, dy, anchor = 24, -10, "start"
                    if rev == "R4.7" and ref == "R25":
                        dx, dy = 33, 5
                    label(px + dx, py + dy, ref, 16, color, 700, anchor)
            for pos in r["vias"]:
                a, c = pt(*pos)
                svg.append(
                    f'<circle cx="{a}" cy="{c}" r="3.6" fill="white" stroke="{color}" stroke-width="2.2"/>'
                )
        label(x + 20, 512, "○   비아       ■   패드 중심", 15, "#4e6879")
        svg.append(f'<path d="M{x + 514} 501v7h100v-7" stroke="#344e60" stroke-width="2" fill="none"/>')
        label(x + 564, 497, "5 mm", 15, anchor="middle")
    for i, n in enumerate([CS, D0, D1, D2, D3, CLK]):
        x = 26 + i * 221
        color = COLORS[n]
        svg.append(f'<rect x="{x}" y="550" width="203" height="126" rx="10" fill="white"/>')
        label(x + 13, 582, "CLK + SRC" if n == CLK else n.split("/")[-1], 19, color, 700)
        a, b = [
            summary({k: v for k, v in nets.items() if k == n or (n == CLK and k == SRC)})
            for nets in (before, after)
        ]
        label(x + 13, 618, f"{a['mm']:.2f} → {b['mm']:.2f} mm", 17, weight=700)
        label(x + 13, 651, f"비아   {a['vias']} → {b['vias']}개", 16)
    label(
        28,
        712,
        "풀업 분기를 포함한 전체 트랙 길이입니다. 홀 깊이와 패드 안의 전파 경로는 별도입니다. 다른 넷과 구리 영역은 표시에서 제외했습니다.",
        17,
    )
    label(
        28,
        741,
        "겹쳐 보이는 선은 서로 다른 층에 있을 수 있습니다. R23.1, R25.2와 U6.2의 패드 내 비아는 충전·평탄화 후 도금합니다.",
        17,
    )
    return ("\n".join(svg + ["</svg>"]) + "\n").encode()


def pullup_clearance(archive):
    """Check the data trace between the two pull-up lands on the actual bottom layers."""
    from gerbonara import GerberFile

    gaps = {}
    pads = {}
    for layer in ("Cu", "Mask", "Paste"):
        objects = GerberFile.from_string(archive.read(f"CAM/x61_accel-B_{layer}.gbr").decode()).objects
        if layer == "Cu":
            data = union_all([shape(o) for o in objects if isinstance(o, Line) and net(o) == D1])
            pads = {
                o.attrs[".P"][1]: shape(o)
                for o in objects
                if isinstance(o, Flash) and o.attrs.get(".P", (None,))[0] == "R23"
            }
            assert set(pads) == {"1", "2"} and not data.is_empty
        for pin, pad in pads.items():
            hits = [
                shape(o)
                for o in objects
                if isinstance(o, Flash) and pad.centroid.distance(Point(o.x, o.y)) < 0.001
            ]
            assert len(hits) == 1 and pad.hausdorff_distance(hits[0]) < 0.001
            gap = hits[0].distance(data)
            assert 0.15 <= gap <= 0.18, (layer, pin, gap)
            gaps[f"B.{layer}_R23.{pin}"] = round(gap, 6)
    return gaps


def compare(root):
    board = pcb.LoadBoard(str(root / "local/x61_accel.kicad_pcb"))
    with (
        ZipFile(io.BytesIO(subprocess.check_output(["git", "show", PREVIOUS]))) as old,
        ZipFile(root / "review.zip") as new,
    ):
        a, lo = read(old)
        b, hi = read(new, board)
        holes = drill_changes(old, new)
        assert hi >= lo >= 290
        assert all(a[k] == b[k] for k in (CLK, SRC))
        assert all(b[n]["mm"] < a[n]["mm"] and b[n]["count"] <= a[n]["count"] for n in (CS, D0, D1, D2, D3))
        def material(src):
            rows = list(csv.DictReader(io.StringIO(src.read("Assembly/RAMP-BOM.csv").decode("utf-8-sig"))))
            by_ref = {r["Reference"]: r for r in rows}
            assert len(by_ref) == len(rows) == 294
            return by_ref

        previous, current = material(old), material(new)
        assert previous.keys() - current.keys() == {"R183", "R184"}
        assert current.keys() - previous.keys() == {"C174", "U47"}
        assert {r for r in current.keys() & previous.keys() if previous[r] != current[r]} == {"C167", "C172"}
        assert previous["C167"]["MPN"] == "GRM1555C1H681JA01D"
        assert current["C167"]["MPN"] == "GRM1555C1H821GA01D"
        pull, flash = (b[CS]["pads"][ref] for ref in ("R23.2", "U6.1"))
        assert pull[0] == flash[0] == "B" and math.dist(pull[1:], flash[1:]) < 1.65
        branch = [(x, y) for layer, x, y, _ in b[D1]["lines"] if layer == "B"]
        ends = Counter(p for pair in branch for p in pair)
        assert set(ends.values()) == {1, 2}
        start, stop = (b[D1]["pads"][name][1:] for name in ("U6.2", "R171.2"))
        assert {p for p, degree in ends.items() if degree == 1} == {start, stop}
        length = 0
        at = start
        while branch:
            link = next(pair for pair in branch if at in pair)
            branch.remove(link)
            length += math.dist(*link)
            at = link[1] if at == link[0] else link[0]
        assert at == stop
        results = {
            "IO1_branch_mm": round(length, 6),
            "IO1_U1_to_U6_planar_mm": round(b[D1]["mm"] - length, 6),
            "IO1_to_R23_mm": pullup_clearance(new),
            "CS_pad_distance_mm": math.dist(pull[1:], flash[1:]),
            "R4.2": summary(a),
            "R4.7": summary(b),
            "In2_USB_MAIN_3V3_um": [lo, hi],
            "holes": holes,
            "budget": timing(b, json.loads(new.read("Checks/power-check.json"))),
        }
        return results, diagram(a, b)
