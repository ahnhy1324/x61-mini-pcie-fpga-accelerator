"""Check and draw the R4.10 divider from the two actual CAM data sets."""

import io
import json
import math
import subprocess
from zipfile import ZipFile

import pcbnew as pcb
from check_a3_ntc_cam_connectivity import drill_data, pieces, shape
from check_a3_ntc_r4_copper import copper_objects
from shapely.geometry import box

K = "KELVIN_SERDES_2V5"
S = "SENSE_SERDES_2V5"


def sense_review(board, root, planes):
    old = "76c9eb3cec44fa2e7719490abd29435d928a47d9:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"
    assert board.GetTitleBlock().GetRevision() == "A3 NTC RAMP R4.10 evaluation"
    with (
        ZipFile(io.BytesIO(subprocess.check_output(["git", "show", old]))) as before,
        ZipFile(root / "review.zip") as after,
    ):
        data = {}
        rows = []
        for rev, z in (("R4", before), ("R4.10", after)):
            p = json.loads(z.read("Checks/power-check.json"))
            src = p["trial_ports"]["SERDES_2V5"]["sense"]
            dc = p["trial_dc"]["fine"]["SERDES_2V5"]
            g = planes if rev == "R4.10" else json.loads(z.read("Checks/RAMP-checks.json"))["planes"]
            gaps = g["remaining_gaps"]
            data[rev] = {
                "routes": src,
                "kelvin_mV": dc["kelvin_mV"],
                "ground_mV": dc["ground_mV"],
                "release_mV": dc["dc"]["65"]["release_margin_mV"],
                "windows": g["windows"],
                "nonzero": len(gaps),
                "sum_projection_mm": sum(row["mm"] for row in gaps),
            }
            layers = {l: copper_objects(z, l) for l in ["F", "B", "In4", "In5"]}
            rows.append((rev, layers, drill_data(z)))
            # Re-measure the plotted centerlines without the CAD track objects.
            for n, key in ((S, "SENSE"), (K, "KELVIN")):
                length = sum(
                    math.hypot(o.x1 - o.x2, o.y1 - o.y2)
                    for items in layers.values()
                    for o in items
                    if net(o) == n and hasattr(o, "x1")
                )
                assert abs(length - src[key]["mm"]) < 0.0001, (rev, key, length, src[key])
                data[rev]["routes"][key]["X2_mm"] = length
        assert data["R4.10"]["routes"]["SENSE"]["mm"] < 4 and data["R4.10"]["kelvin_mV"] < 0.06
        assert not any(r["net"] == S for r in planes["remaining_gaps"])
        assert (
            data["R4.10"]["release_mV"] > 0
            and data["R4.10"]["sum_projection_mm"] < data["R4"]["sum_projection_mm"]
        )
        expected = {"R112": (K, S), "R113": (S, "GND"), "R182": (S, "GND"), "TP31": ("USB_MAIN_FAULT_N",)}
        seen = {}
        for layer in ["F", "B"]:
            for o in layers[layer]:
                if not isinstance(o.attrs, dict) or ".P" not in o.attrs:
                    continue
                ref, pin, *_ = o.attrs[".P"]
                if ref not in expected and (ref, pin) not in [("NT7", "2"), ("U20", "8")]:
                    continue
                assert layer == ("B" if ref == "U20" else "F")
                n = expected[ref][int(pin) - 1] if ref in expected else S if ref == "U20" else K
                pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
                assert (
                    pad.GetNetname() == net(o) == n
                    and math.dist(pcb.ToMM(pad.GetPosition()), (o.x, -o.y)) < 0.000002
                )
                seen[ref + "." + pin] = [layer, n, o.x, -o.y]
        assert len(seen) == 9, seen
        # The 0201 has two distinct, deliberately offset paste apertures.
        from check_a3_drill_envelope import Flash, GerberFile

        openings = {}
        for side in ["F", "B"]:
            for kind in ["Mask", "Paste"]:
                got = []
                for o in GerberFile.from_string(
                    after.read(f"CAM/x61_accel-{side}_{kind}.gbr").decode("ascii")
                ).objects:
                    if not isinstance(o, Flash) or not isinstance(o.attrs, dict):
                        continue
                    ref = o.attrs.get(".C", [""])[0]
                    if ref not in expected:
                        continue
                    x0, y0, x1, y1 = shape(o).bounds
                    got.append((ref, o.x, -o.y, round(x1 - x0, 5), round(y1 - y0, 5)))
                want = []
                if side == "F":
                    for r, y in (("R112", 98.055), ("R113", 96.94)):
                        want.extend((r, x, y, 0.54, 0.64) for x in (103.34, 104.36))
                    if kind == "Mask":
                        want.append(("TP31", 104.37, 94.68, 1.0, 1.0))
                        want.extend(("R182", x, 96.1, 0.46, 0.40) for x in (103.53, 104.17))
                    else:
                        want.extend(("R182", x, 96.1, 0.318, 0.36) for x in (103.505, 104.195))
                assert sorted(got) == sorted(want), got
                openings[side + "_" + kind] = sorted(got)
        data["mask_paste_mm"] = openings
        data["X2_pads"] = seen
        return data, drawing(rows, data)


def net(o):
    return o.attrs.get(".N", ("",))[0] if isinstance(o.attrs, dict) else ""


def drawing(rows, data):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="878" viewBox="0 0 1400 878" font-family="Malgun Gothic, sans-serif"><rect width="1400" height="878" fill="#eef4f6"/>'
    ]

    def txt(x, y, s, size=18, color="#17394e", weight=500):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>'
        )

    txt(25, 41, "SerDes 2.5 V 감시 배선", 28, weight=700)
    txt(440, 39, "●  SENSE   분압점 → U20.8", 19, "#a34c00", 700)
    txt(772, 39, "●  KELVIN   NT7 → R112.1", 19, "#006d68", 700)
    txt(1124, 39, "Gerber X2  /  도금 홀", 18)
    for x, title in [
        (25, "카드 전체 경로   ·   위에서 본 투영"),
        (695, "F.Cu    /    TP31과 분압기"),
        (1035, "B.Cu    /    U20.8 인출부"),
    ]:
        txt(x, 86, title, 20, weight=700)

    def paint(g, c):
        for p in pieces(g.buffer(0).simplify(0.001)):
            d = "".join(
                "M" + " ".join(f"{x:.4f},{-y:.4f}" for x, y in r.coords) + "Z"
                for r in (p.exterior, *p.interiors)
            )
            svg.append(f'<path fill="{c}" fill-rule="evenodd" d="{d}"/>')

    for i, (rev, layers, holes) in enumerate(rows):
        y = 103 + i * 365
        for x, w, ox, oy, span, face in [
            (25, 650, 100, 92.6, 30, None),
            (695, 320, 102.37, 93.63, 5.95, "F"),
            (1035, 340, 102.37, 93.63, 6.32, "B"),
        ]:
            scale = w / span
            h = 298
            if not face:
                oy = 91.95
                scale = 15.15
            left = x if face else x + 94
            limit = box(ox, -oy - h / scale, ox + span, -oy)
            svg.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="#102c40"/><g transform="translate({left} {y}) scale({scale}) translate({-ox} {-oy})">'
            )
            for l in [face] if face else layers.keys():
                for o in layers[l]:
                    n = net(o)
                    if not face and n not in (K, S):
                        continue
                    if not box(*sum(o.bounding_box(), ())).intersects(limit):
                        continue
                    paint(
                        shape(o).intersection(limit),
                        {K: "#4bdaca", S: "#ffa852", "GND": "#65849b", "USB_MAIN_FAULT_N": "#e7ecf3"}.get(
                            n, "#3c566c"
                        ),
                    )
            if face:
                for g, plated in holes:
                    if plated and g.intersects(limit):
                        paint(g.intersection(limit), "#031826")
            svg.append("</g>")
            if not face:
                txt(x + 18, y + 31, rev, 22, "white", 700)
                txt(x + 148, y + 60, "U20", 18, "#ffc284")
                txt(x + 347, y + 199, "NT7", 18, "#82eee0")
                if not i:
                    txt(x + 484, y + 110, "R112", 17, "white")
                else:
                    txt(x + 154, y + 125, "R112", 17, "white")
        r = data[rev]["routes"]
        txt(
            25,
            y + 330,
            f"SENSE   {r['SENSE']['mm']:.2f} mm    /    비아 {r['SENSE']['vias']}개",
            19,
            "#9e4900",
            700,
        )
        txt(
            397,
            y + 330,
            f"KELVIN   {r['KELVIN']['mm']:.2f} mm    /    비아 {r['KELVIN']['vias']}개",
            19,
            "#006d68",
            700,
        )
        txt(
            803,
            y + 330,
            "R112·113 후면, R182 전면   /   우측 가장자리"
            if not i
            else "R182 · R113 · R112    /    위에서 아래로, 모두 전면",
            17,
        )
    txt(
        25,
        855,
        "전체도는 F·In4·In5·B의 두 넷만 겹쳤습니다. 확대도는 상면 기준이며 양면의 같은 비아가 연결됩니다. 길이는 분기 포함, 홀 깊이 제외.",
        17,
    )
    return ("\n".join(svg + ["</svg>"]) + "\n").encode()
