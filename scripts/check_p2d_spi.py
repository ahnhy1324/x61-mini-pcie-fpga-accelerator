"""Measure P2D artwork D.2 on the actual KiCad/Gerber pair. No FPGA tools."""

import json
import math
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from a3_config_transfer import FULL_BYTES, RATES, RESERVE_MS, START_MS
from check_a3_ntc_cam_connectivity import LAYERS, drill_data, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from check_a3_ntc_spi import CLK, D0, D1, D2, D3, PINS, SRC, read
from check_a3_ntc_transfer import verify_pins
from check_a3_reset_cap import STACK, geometry, solve
from package_a3_ntc_ramp import PCB, dump, read_netlist
from package_b1_p2c import P2
from shapely import LineString, Point, box, union_all

D = [D0, D1, D2, D3]
GROUPS = [
    *PINS,
    "PERST_N",
    "PERST_BIAS",
    "PERST_1V8_N",
    "INPUT_OK",
    "IO_OK",
    "INIT_N",
    "CFG0",
    "DONE",
    "USB_MAIN_3V3",
    "ALL_RAILS_OK",
    "IO_1V8",
    "GND",
    "PROGRAM_N",
    "JTAG_TCK",
]
DEST = Path("review/a3-ntc-push-pull/A3-P2D-IO0.svg")
REPORT = Path("docs/data/a3-p2d-spi.json")


def study(z, path, layer):
    path.write_bytes(z.read(PCB))
    b = pcb.LoadBoard(str(path))
    routes, w = read(z, b)
    assert w >= 298
    pins = verify_pins(z.read("Checks/net.xml"))
    nets, parts = read_netlist(BytesIO(z.read("Checks/net.xml")))
    assert [parts[k][2] for k in ("U1", "U6", "R16")] == [
        "LFE5UM-25F-8BG381C",
        "W25Q32JWUUIQ",
        "RC0201FR-0733RL",
    ]
    assert all(
        (r, "1") in nets["IO_1V8"] and parts[r][0] == v
        for r, v in zip(
            ("R23", "R24", "R25", "R26", "R170", "R171"),
            ("4.7k", "1k", "10k", "10k", "10k", "10k"),
            strict=True,
        )
    )
    assert {("U6", "8"), ("U1", "P9"), ("U1", "P10")} <= nets["IO_1V8"]
    for name, ref, pin, source, value in (
        ("CFG2", "R17", "R4", "GND", "470R"),
        ("CFG1", "R18", "T4", "IO_1V8", "4.7k"),
        ("CFG0", "R19", "U4", "GND", "470R"),
    ):
        assert (
            nets[name] == {("U1", pin), (ref, "2")}
            and parts[ref][0] == value
            and (ref, "1") in nets[source]
        )
    chosen = [line for line in routes[D0]["lines"] if line[0] == layer]
    assert len(chosen) == (2 if layer == "In5" else 7)
    lengths = [math.dist(a, c) for _, a, c, _ in chosen]
    assert all(l[-1] == 0.125 for l in chosen)
    # Project the changed centerline onto In6. In4 also has an intervening layer.
    line = union_all([LineString(((x, -y), (u, -v))) for _, (x, y), (u, v), _ in chosen])
    ref = union_all([shape(o) for o in copper_objects(z, "In6") if net(o) == "GND"])
    if layer == "In5":
        voids = line.difference(ref)
        assert len(voids.geoms) == 2 and all(
            any(s.distance(pt) < 1e-5 for pt in [Point(108.2, -106.8), Point(106.7, -107.25)])
            for s in voids.geoms
        )
    view = box(104, -117, 116, -101)
    geo = geometry(z, view=view, groups=GROUPS)
    fields = []
    for step, scale, wall in [(0.025, 1, True), (0.04, 1, True), (0.025, 1, False), (0.025, 1.10, True)]:
        keys = PINS if layer == "In5" and step == 0.025 and wall and scale == 1 else [D0, CLK]
        for key in keys:
            r = solve(geo, key, step, 0.5, scale=scale, wall=wall, taps=[k for k in GROUPS if k != key])
            fields.append(r)
            print(layer, key, r["xy_mm"], r["pF"], flush=True)
    return dict(
        layer=layer,
        count=len(chosen),
        mm=sum(lengths),
        gap_to_In6_mm=line.difference(ref).length,
        USB_feed_um=w,
        fields=fields,
        pins=pins,
        routes=routes,
        IO_1V8_In4_mm2=geo[0][4]["IO_1V8"].area,
    )


def compare(root):
    with ZipFile(P2) as old, ZipFile(root / "layers.zip") as new:
        data = {}
        for label, z, layer in [("P2C", old, "In4"), ("D.2", new, "In5")]:
            data[label] = study(z, root / (label + ".kicad_pcb"), layer)
            (root / "spi.json").write_bytes(dump(data))
        a, b = data.values()
        assert a["pins"] == b["pins"]
        for n in PINS:
            x, y = a["routes"][n], b["routes"][n]
            assert sorted(x["vias"]) == sorted(y["vias"]) and x["pads"] == y["pads"]
            assert sorted(t for t in x["lines"] if n != D0 or t[0] != "In4") == sorted(
                t for t in y["lines"] if n != D0 or t[0] != "In5"
            )
        assert a["USB_feed_um"] == b["USB_feed_um"] and a["IO_1V8_In4_mm2"] < b["IO_1V8_In4_mm2"]
        for x, y in zip(
            [f for f in a["fields"] if f["net"] == D0],
            [f for f in b["fields"] if f["net"] == D0],
            strict=True,
        ):
            assert x["pF"] > y["pF"] and x["coupling_fF"][CLK] > y["coupling_fF"][CLK]
        # The removed PG via at (106.3,104.65) had a land inside this window.
        # Verify the exact delta and recovered GND on both adjacent reference planes.
        region = box(105.5, -109.5, 110, -104.8)
        for l in LAYERS:

            def local(z):
                objs = [(net(o), shape(o)) for o in copper_objects(z, l)]
                return {
                    n: union_all([s for k, s in objs if k == n and s.intersects(region)]).intersection(
                        region
                    )
                    for n in {k for k, s in objs if s.intersects(region)}
                }

            x, y = local(old), local(new)
            changed = {
                n
                for n in set(x) | set(y)
                if n not in x or n not in y or x[n].symmetric_difference(y[n]).area > 1e-7
            }
            other = {
                "In4": {D0, "IO_1V8"},
                "In5": {D0},
                "In1": {"GND"},
                "In6": {"GND"},
                "In3": {"ALL_RAILS_OK"},
            }
            pg = "/debug/PG_BUF"
            assert changed == other.get(l, set()) | {pg}, (l, changed)
            assert pg not in y and box(105.49, -105.12, 106.5, -104.79).contains(x[pg])
            if l in ("In1", "In6"):
                assert x["GND"].difference(y["GND"]).area < 1e-7
            if l == "In3":
                assert box(105.60, -105, 105.82, -104.79).contains(
                    x["ALL_RAILS_OK"].symmetric_difference(y["ALL_RAILS_OK"])
                )
            if l == "In4":
                # Refilled outlines round to the 1 nm Gerber grid. Limit local
                # recession to two grid steps and record both actual areas.
                feed = y["IO_1V8"]
                assert feed.buffer(0.000002).covers(x["IO_1V8"])
                b["window_io_mm2"] = {
                    "lost": x["IO_1V8"].difference(feed).area,
                    "added": feed.difference(x["IO_1V8"]).area,
                }

        def holes(z):
            return sorted((g.bounds, p) for g, p in drill_data(z) if region.intersects(g))

        assert holes(old) == holes(new)
        b["local_drills"] = len(holes(new))
        (root / "spi.json").write_bytes(dump(data))
        return data


def clock(src, clk, driver, probe, series=33.33):
    """Two nodes, cap in pF. Ideal source step at driver input. Output times in ns."""
    import numpy as np
    from scipy.optimize import brentq

    g, p, s = 1 / driver, 1 / 990, 1 / series
    m = np.diag([1000 / (src + 8), 1000 / (clk + 6 + probe)]) @ np.array([[-(g + p + s), s], [s, -s]])
    rates = np.linalg.eigvals(m)
    fast, slow = sorted(map(float, rates))
    assert fast < slow < 0

    def residual(ns):
        return (slow * math.exp(fast * ns) - fast * math.exp(slow * ns)) / (slow - fast)

    low = p / (g + p)

    def edge(target):
        return brentq(lambda x: residual(x) - target, 0, 100)

    rise = edge(0.3 / (1 - low))
    fall = edge((0.3 - low) / (1 - low))
    return dict(
        driver_ohm=driver,
        probe_pF=probe,
        series_ohm=series,
        clock_low_ratio=low,
        rise70_ns=rise,
        fall30_ns=fall,
    )


def budget(data, power):
    rows = data["D.2"]["routes"]

    def travel(n):
        return 0.007 * (rows[n]["mm"] + 0.95 * rows[n]["count"])

    board = travel(SRC) + travel(CLK) + max(map(travel, D))

    def pf(n):
        return max(f["pF"] for f in data["D.2"]["fields"] if f["net"] == n)

    trials = [clock(pf(SRC), pf(CLK), r, c) for r in (15, 40, 80) for c in (0, 1, 10)]
    d = max(t["fall30_ns"] for t in trials if t["probe_pF"] <= 1)
    rows = []
    for f in RATES:
        low = 400 / (f * 1.2)
        work = low - 6 - 5 - board
        row = dict(
            MHz=f,
            short_phase_ns=low,
            flight_only_ns=work,
            loaded_ns=work - d,
            low_pulse_reserve_ns=low - d - max(3.5, 450 / 104),
            loaded_half_ns=work + 100 / (f * 1.2) - d,
        )
        for name, k in [("X7R", "base"), ("X5R", "same_charge_current")]:
            fixed = power[k]["TP1_ms"] + 33 + START_MS + RESERVE_MS
            rate = f * 0.8 * 500
            row[name] = dict(
                fixed_ms=fixed,
                bytes_before_100=math.ceil((100 - fixed) * rate) - 1,
                full_ms=fixed + FULL_BYTES / rate,
                example_ms=fixed + 163840 / rate,
            )
            if f == 19.4:
                assert row[name]["bytes_before_100"] == power[k]["example"]["limit_B"]
        rows.append(row)
    return dict(
        assumptions=dict(
            ps_mm=7,
            via_mm=0.95,
            driver_pin_pF=8,
            flash_input_pF=6,
            R24_ohm=990,
            initial_ms=START_MS,
            extra_ms=RESERVE_MS,
            tICFG_serial_ms=33,
            uncompressed_B=FULL_BYTES,
            example_B=163840,
            low_fraction=0.4,
        ),
        board_ns=board,
        source_board_pF=pf(SRC),
        load_board_pF=pf(CLK),
        clock_sweep=trials,
        extra_fall_ns=d,
        settings=rows,
    )


def drawing(data, budget):
    from html import escape

    from check_a3_ntc_cam_connectivity import pieces
    from shapely.affinity import scale

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1260 760" width="1260" height="760" role="img" aria-label="P2D artwork D.2, IO0 and MCLK routing"><rect width="1260" height="760" fill="#f1f5f8"/>'
    ]

    def text(x, y, msg, size=19, co="#152d44", bold=500):
        svg.append(
            f'<text x="{x}" y="{y}" font-family="Malgun Gothic,Arial,sans-serif" font-size="{size}" font-weight="{bold}" fill="{co}">{escape(str(msg))}</text>'
        )

    text(32, 46, "P2D   /   D.2     구성 플래시 IO0 배선", 30, bold=700)
    text(
        33,
        82,
        "거버 X2 상면 기준    ·    주황은 IO0, 청록은 In4 클럭, 파랑은 In6 접지면    ·    단위 mm",
        19,
    )
    view = box(105.98, -107.95, 108.71, -105.97)
    with ZipFile(P2) as z:
        g = union_all([shape(o) for o in copper_objects(z, "In6") if net(o) == "GND"]).intersection(view)
    for i, (label, v) in enumerate(data.items()):
        x = 32 + i * 612

        def xx(a, x=x):
            return x + 210 * (a - 105.98)

        def yy(c):
            return 144 + 210 * (c - 105.97)

        text(
            x,
            123,
            ("P2C  ·  In4" if not i else "P2D  ·  In5")
            + f"       {v['count']}개 선분    /    {v['mm']:.3f} mm",
            22,
            bold=700,
        )
        svg.append(
            f'<rect x="{x}" y="144" width="573.3" height="415.8" fill="#142438"/><clipPath id="clip{i}"><rect x="{x}" y="144" width="573.3" height="415.8"/></clipPath><g clip-path="url(#clip{i})">'
        )
        for piece in pieces(scale(g, yfact=-1, origin=(0, 0)).simplify(0.002)):
            d = "".join(
                "M" + " ".join(f"{xx(a):.2f},{yy(c):.2f}" for a, c in p.coords) + "Z"
                for p in [piece.exterior, *piece.interiors]
            )
            svg.append(f'<path d="{d}" fill="#255172" fill-rule="evenodd"/>')
        for k, col in [(D0, "#ffad48"), (CLK, "#60e1df"), (D3, "#c6d3e5")]:
            for layer, a, b, w in v["routes"][k]["lines"]:
                if layer != ("In4" if k == CLK else v["layer"]):
                    continue
                svg.append(
                    f'<path d="M{xx(a[0])} {yy(a[1])} L{xx(b[0])} {yy(b[1])}" stroke="{col}" stroke-width="{w * 210}" stroke-linecap="round"/>'
                )
            for a, c in v["routes"][k]["vias"]:
                if not view.intersects(box(a - 0.01, -c - 0.01, a + 0.01, -c + 0.01)):
                    continue
                r = 0.2 if (a, c) in [(106.7, 107.25), (106.825, 106.7)] else 0.195
                svg.append(
                    f'<circle cx="{xx(a)}" cy="{yy(c)}" r="{r * 210}" fill="{col}"/><circle cx="{xx(a)}" cy="{yy(c)}" r="15.75" fill="#0d1929"/>'
                )
        svg.append("</g>")
        for px, py, t in [
            (x + 379, 272, "U1.W2"),
            (x + 7, 428, "IO0"),
            (x + 221, 296, "MCLK"),
            (x + 315, 534, "IO3"),
        ]:
            text(px, py, t, 17, "white", 700)
        svg.append(f'<path d="M{x + 14} 516v7h105v-7" stroke="#fff" stroke-width="2" fill="none"/>')
        text(x + 26, 510, "0.5 mm", 16, "white")
        a = next(f for f in v["fields"] if f["net"] == D0)
        text(
            x,
            598,
            f"IO0 전체 길이  {v['routes'][D0]['mm']:.3f} mm     ·     동박 용량  {a['pF']:.3f} pF",
            20,
            bold=700,
        )
        text(
            x,
            633,
            f"결합 용량     클럭   {a['coupling_fF'][CLK]:.1f} fF      /      IO3   {a['coupling_fF'][D3]:.1f} fF",
        )
    text(
        32,
        691,
        "두 도면에서 좌표와 배율은 같습니다. D.2에서 IO0는 In5로 이동하며 In4 클럭과 절연됩니다.",
        20,
        bold=700,
    )
    text(
        32,
        728,
        "검토용 계산   ·   25 µm 격자   ·   전체 길이는 풀업 분기 포함   ·   비아 지름과 홀을 표시하고 주변 신호는 생략했습니다.",
        17,
    )
    return ("\n".join(svg + ["</svg>"]) + "\n").encode()


def include(files, root, studies):
    from measure_p2d_spi import HEADER

    model = budget(studies, json.loads(files["Assembly/X5R/Checks/results.json"])["timing"])
    data = dict(artwork="D.2", measured=False, release=False, stack=STACK, geometry=studies, timing=model)
    svg = drawing(studies, model)
    files["Drawings/P2D-IO0.svg"] = svg
    files["Checks/SPI/review.json"] = dump(data)
    files["Checks/SPI/P2D-SPI.csv"] = (",".join(HEADER) + "\n").encode()
    files["Checks/SPI/README.md"] = Path("docs/manufacturing/a3-p2d-spi.md").read_bytes()
    for s in (
        "measure_p2d_spi",
        "check_a3_ntc_transfer",
        "a3_config_transfer",
        "check_b1_14_cold",
        "measure_p2d_x5r",
    ):
        files[f"Checks/SPI/{s}.py"] = Path(f"scripts/{s}.py").read_bytes()
    DEST.write_bytes(svg)
    REPORT.write_bytes(dump(data))
