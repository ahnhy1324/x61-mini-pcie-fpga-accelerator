"""Verify the R4.8 IO1 barrel from independent X2, stencil and drill output."""

import csv
import io
import math
import subprocess
from zipfile import ZipFile

from check_a3_ntc_cam_connectivity import Flash, Line, drill_data, pieces, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from check_card_core_monitor_connectivity import read_netlist
from gerbonara import GerberFile
from shapely import Point, box, union_all

BASE = "cc1ff92116a62a298ebcf847c3bd92b6883a842f:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
IO1 = "/configuration/SPI_IO1"
IO2 = "SPI_IO2"
VCC = "IO_1V8"
POS = (111.6, -111.55)
SHARED = Point(*POS)
COLORS = {
    IO1: "#ffbf58",
    IO2: "#60c5fa",
    VCC: "#ff8794",
    "GND": "#568196",
    "SPI_CS_N": "#a895f4",
    "/HOST_RX_N": "#5adab2",
    "/HOST_RX_P": "#5adab2",
}


def verify(z, copper):
    lands = {}
    for side, refs in [("B", {"U6", "R23"}), ("F", {"R171", "R25"})]:
        pads = {
            ".".join(o.attrs[".P"][:2]): shape(o)
            for o in copper[side]
            if isinstance(o, Flash)
            and o.attrs.get(".P", ("",))[0] in refs
            and o.attrs[".P"][1] != "9"
        }
        assert len(pads) == (10 if side == "B" else 4)
        for layer in ("Mask", "Paste", "Stencil"):
            path = (
                f"Assembly/Stencil-Review/RAMP-{side}_Paste.gbr"
                if layer == "Stencil"
                else f"CAM/x61_accel-{side}_{layer}.gbr"
            )
            apertures = [
                o
                for o in GerberFile.from_string(z.read(path).decode()).objects
                if isinstance(o, Flash)
            ]
            for pin, pad in pads.items():
                match = [
                    o
                    for o in apertures
                    if pad.centroid.distance(Point(o.x, o.y)) < 0.001
                ]
                assert len(match) == 1 and match[0].attrs[".C"] == (
                    pin.split(".")[0],
                ), (side, layer, pin)
                opening = shape(match[0])
                assert opening.hausdorff_distance(pad) < 0.001, (side, layer, pin)
                lands.setdefault(pin, {"side": side, "Cu_mm2": round(pad.area, 6)})[
                    layer + "_mm2"
                ] = round(opening.area, 6)
        common = "R171.2" if side == "F" else "U6.2"
        assert pads[common].contains(SHARED.buffer(0.075))
        lands[common]["nominal_hole_edge_to_pad_edge_mm"] = round(
            pads[common].boundary.distance(SHARED) - 0.075, 6
        )
        assert not any(
            isinstance(o, Line) and net(o) == IO1 and shape(o).distance(SHARED) < 3
            for o in copper[side]
        )
    drills = [g for g, p in drill_data(z) if p and g.contains(SHARED)]
    assert len(drills) == 1 and math.isclose(
        drills[0].bounds[2] - drills[0].bounds[0], 0.15
    )
    for layer in ("F", "In1", "In2", "In3", "In4", "In5", "In6", "B"):
        objects = copper[layer] if layer in copper else copper_objects(z, layer)
        sites = [
            o
            for o in objects
            if isinstance(o, Flash)
            and (o.x, o.y) == POS
            and dict(o.aperture.attrs or ()).get(".AperFunction") == ("ViaPad",)
        ]
        assert (
            len(sites) == 1
            and net(sites[0]) == IO1
            and math.isclose(sites[0].aperture.diameter, 0.39)
        ), layer
    table = csv.DictReader(io.StringIO(z.read("CAM/A3-via-in-pad.csv").decode("utf8")))
    shared = [r for r in table if (float(r["CAM X mm"]), float(r["CAM Y mm"])) == POS]
    assert len(shared) == 1 and shared[0]["SMT lands"] == "B.Cu U6.2 / F.Cu R171.2"
    assert shared[0]["operation"] == "IPC-4761 Type VII"
    return lands


def spacings(copper):
    checks = {}
    for side, pairs in {
        "F": [
            (VCC, "/HOST_RX_N"),
            (IO1, "/HOST_RX_N"),
            (IO1, IO2),
            (VCC, IO2),
            (VCC, "/REFCLK_P"),
        ],
        "B": [(IO1, VCC), (IO1, "SPI_CS_N"), (IO1, "CORE_EN")],
        "In2": [(IO2, "USB_JTAG_SELECT"), (IO1, "IO_OK")],
    }.items():
        names = set(sum(pairs, ()))
        groups = {n: [] for n in names}
        for o in copper[side]:
            k = net(o)
            if k in groups and isinstance(o, (Flash, Line)):
                part = shape(o)
                if part.distance(SHARED) < 3.4:
                    groups[k].append(part)
        for a, b in pairs:
            gap = union_all(groups[a]).distance(union_all(groups[b]))
            assert math.isfinite(gap) and gap >= 0.13, (side, a, b, gap)
            checks[side + " " + a.split("/")[-1] + " / " + b.split("/")[-1]] = round(
                gap, 6
            )
    return checks


def compare(z):
    def cpl(src):
        return {
            r["Ref"]: r
            for r in csv.DictReader(
                io.StringIO(src.read("Assembly/RAMP-CPL.csv").decode())
            )
        }

    def local(src):
        return {l: copper_objects(src, l) for l in ("F", "B", "In2")}

    with ZipFile(io.BytesIO(subprocess.check_output(["git", "show", BASE]))) as old:
        assert old.read("Assembly/RAMP-BOM.csv") == z.read("Assembly/RAMP-BOM.csv")
        assert read_netlist(io.BytesIO(old.read("Checks/net.xml"))) == read_netlist(
            io.BytesIO(z.read("Checks/net.xml"))
        )
        before, after = cpl(old), cpl(z)
        assert len(before) == 294 and before.keys() == after.keys()
        assert {ref for ref in before if before[ref] != after[ref]} == {"R25", "R171"}
        earlier, now = local(old), local(z)
        regs = verify(z, now)
        lengths = []
        for objects in [earlier["B"], now["B"]]:
            lengths.append(
                round(
                    sum(
                        math.hypot(o.x2 - o.x1, o.y2 - o.y1)
                        for o in objects
                        if isinstance(o, Line) and net(o) == IO1
                    ),
                    6,
                )
            )
        assert lengths == [8.429188, 0]
        report = {
            "CPL": {ref: [before[ref], after[ref]] for ref in ("R171", "R25")},
            "R4.7_mm": spacings(earlier),
            "R4.8_mm": spacings(now),
            "branch_mm": lengths,
            "lands": regs,
            "shared_via_xy_mm": [POS[0], -POS[1]],
            "via_layers": 8,
            "nominal_bore_mm": 0.15,
            "via_copper_mm": 0.39,
            "scope": "Line and flash gaps for objects within 3.4 mm of R171.2. No zone, impedance, assembly yield or timing inference.",
        }
        return report, draw(earlier, now, drill_data(old), drill_data(z))


def draw(old, new, old_drills, new_drills):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="918" viewBox="0 0 1340 918" font-family="Malgun Gothic,sans-serif"><rect width="100%" height="100%" fill="#f1f5f8"/>'
    ]

    def label(x, y, words, size=17, color="#153648", weight=500, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{words}</text>'
        )

    label(25, 40, "구성 플래시 IO1과 풀업 저항 R171", 26, weight=700)
    label(
        1310,
        39,
        "Gerber X2 · PTH     /     두 면 모두 위에서 내려다본 좌표",
        17,
        anchor="end",
    )
    ox, oy, unit = 107.7, 109.85, 59
    w, h = 630, 338
    window = box(ox, -oy - h / unit, ox + w / unit, -oy)
    for i, (side, data, holes, title) in enumerate(
        [
            ("B", old, old_drills, "R4.7  ·  하면     /     풀업 분기 8.429 mm"),
            ("B", new, new_drills, "R4.8  ·  하면     /     U6.2에서 바로 연결"),
            ("F", old, old_drills, "R4.7  ·  상면     /     IO1 신호 비아"),
            ("F", new, new_drills, "R4.8  ·  상면     /     R171과 R25 전원 연결"),
        ]
    ):
        x = 25 + 660 * (i % 2)
        y = 95 + 382 * (i // 2)
        label(x, y - 11, title, 19, weight=700)
        svg.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#112738"/><g transform="translate({x},{y}) scale({unit}) translate({-ox},{-oy})">'
        )

        def paint(geo, color):
            for p in pieces(geo.intersection(window).buffer(0).simplify(0.001)):
                out = "".join(
                    "M" + " ".join(f"{a:.4f},{-b:.4f}" for a, b in ring.coords) + "Z"
                    for ring in [p.exterior, *p.interiors]
                )
                svg.append(f'<path d="{out}" fill="{color}" fill-rule="evenodd"/>')

        for o in data[side]:
            if box(*sum(o.bounding_box(), ())).intersects(window):
                paint(shape(o), COLORS.get(net(o), "#3d5366"))
        for h0, plated in holes:
            if plated and h0.intersects(window):
                paint(h0, "#07131f")
        svg.append("</g>")
        if i in (1, 3):
            cx, cy = x + (111.6 - ox) * unit, y + (111.55 - oy) * unit
            svg.append(
                f'<circle cx="{cx}" cy="{cy}" r="25" fill="none" stroke="#fff" stroke-dasharray="5 3" stroke-width="2"/>'
            )
        labels = [
            [(110.0, 110.4, "U6"), (110.75, 113.95, "R171"), (113.9, 111.93, "R23")],
            [(110.0, 110.4, "U6"), (111.6, 111.00, "IO1"), (113.9, 111.93, "R23")],
            [(112.95, 112.05, "R25")],
            [(111.6, 110.85, "R171"), (113.67, 111.78, "R25")],
        ][i]
        for a, b, ref in labels:
            px, py = x + (a - ox) * unit, y + (b - oy) * unit
            svg.append(
                f'<rect x="{px - 25}" y="{py - 16}" width="50" height="21" fill="#0b1a27" rx="4"/>'
            )
            label(px, py, ref, 15, "#ffffff", 700, "middle")
        svg.append(
            f'<rect x="{x + 538}" y="{y + 291}" width="85" height="42" fill="#0b1a27"/><path d="M{x + 549},{y + 318}v5h59v-5" stroke="#eee" fill="none" stroke-width="2"/>'
        )
        label(x + 578, y + 312, "1 mm", 14, "#fff", 500, "middle")
    for i, n in enumerate((IO1, IO2, VCC, "SPI_CS_N", "/HOST_RX_N", "GND")):
        x = 25 + i * 216
        svg.append(f'<rect x="{x}" y="840" width="21" height="15" fill="{COLORS[n]}"/>')
        label(
            x + 30,
            854,
            "HOST_RX ±" if n == "/HOST_RX_N" else n.split("/")[-1],
            17,
            weight=700,
        )
    label(
        25,
        892,
        "점선 원은 U6.2와 R171.2가 공유하는 도금홀입니다. 홀 0.15 mm, 동박 지름 0.39 mm. 양면 충전·평탄화·캡 도금을 확인합니다.",
        18,
    )
    return ("\n".join(svg + ["</svg>"]) + "\n").encode()
