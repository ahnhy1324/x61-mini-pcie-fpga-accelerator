"""Review the hot-resistance estimate and less damped copper against the R3 release."""

import io
import json
import subprocess
from copy import deepcopy
from zipfile import ZipFile

import numpy as np
from check_a3_ntc_aux_trim import RAILS, pulse


def previous():
    blob = subprocess.check_output(
        ["git", "show", "2d864aa4f46dfafbc77d4acef98e56a863b55cfe:review/a3-ntc-push-pull/A3-NTC-RAMP-R3.zip"]
    )
    return ZipFile(io.BytesIO(blob))


def margins(power, mesh):
    dc = power["trial_dc"]["fine"]
    z = mesh["RAW_2V5"]
    assert z["ron_mOhm"] == 7
    targets = mesh["GND"]["targets"]
    g4 = targets.index("U1.G4")
    rows = {}
    for i, rail in enumerate(RAILS):
        r = dc[rail]
        rows[rail] = {
            "switch_output_to_bead_mOhm": z["downstream"]["mOhm"][i][i],
            "raw_drop_mV": r["raw_drop_mV"],
            "release_mV": r["dc"]["65"]["release_margin_mV"],
            "slow_detect_mV": r["slow_detect_margin_mV"],
        }
    runs = []
    for factor in (1, 0.8, 0.65, 0.50):
        test = deepcopy(mesh)
        for rail in ("GND", "RAW_2V5", *RAILS):
            m = np.array(mesh[rail]["mOhm"])
            if rail == "RAW_2V5":
                m[3:, 3:] -= 7
            test[rail]["mOhm"] = (m * factor).tolist()
        for uf in (3, 4, 5):
            edge = pulse(test, [uf, uf], [15, 15], [390, 390], 0.004, 0.1)
            room = [dc[rail]["upper_headroom_mV"] - edge[i, 0] for i, rail in enumerate(RAILS)]
            if factor == 1 and uf == 3:
                for i, rail in enumerate(RAILS):
                    assert abs(room[i] - power["sweep"]["0"]["rails"][rail]["edge_100ns_headroom_mV"]) < 1e-6
            runs.append(
                {"relative_R": factor, "each_uF": uf, "room_8mV": room, "room_10mV": [v - 2 for v in room]}
            )
    return {"rails": rows, "G4_to_edge_mOhm": mesh["GND"]["mOhm"][g4][g4], "unload": runs}


def compare(files):
    with previous() as old:
        before = json.loads(old.read("Checks/power-check.json"))
        original = json.loads(old.read("Checks/trial-mesh.json"))["fine"]
    after = json.loads(files["Checks/power-check.json"])
    updated = json.loads(files["Checks/trial-mesh.json"])["fine"]
    assert before["revision"] == "NTC-RAMP-R3" and after["revision"] == "NTC-RAMP-R4.10"
    a, b = margins(before, original), margins(after, updated)
    for rail in RAILS:
        assert b["rails"][rail]["switch_output_to_bead_mOhm"] < a["rails"][rail]["switch_output_to_bead_mOhm"]
        assert b["rails"][rail]["release_mV"] > a["rails"][rail]["release_mV"]
    assert b["G4_to_edge_mOhm"] < a["G4_to_edge_mOhm"]
    b["stress_10mV_half_R"] = cold_grid(after, updated)
    with previous() as old:
        a["In2_path_um"] = corridor(old)

    class Archive:
        @staticmethod
        def read(name):
            return files[name]

    b["In2_path_um"] = corridor(Archive)
    assert b["In2_path_um"] >= 260
    return {
        "R3": a,
        "R4": b,
        "order": RAILS,
        "stress_columns": ["bulk_uF", "DCR_mOhm", "L_nH", "ESR_ohm"],
        "In2_path_method": "Erode X2 RAMP_2V5 copper equally on both sides, excluding endpoint bores. Span 128.985,84.335 to 102.825,88.575 mm between via lands. Integer um grid. No process or drill registration allowance.",
        "scope": "Sensitivity only. Scale copper R matrices including ground uniformly with switch at zero ohms. Use hot DC offsets unchanged for high-side limit. Both beads 15 mOhm, 390 nH, ESR 4 mOhm, 100 ns unload. 10 mV peak ripple is a stress case. Not a temperature or tolerance guarantee.",
    }


def copper_objects(archive, layer):
    """Reapply X2 net attributes on filled regions that gerbonara imports without attrs."""
    from check_a3_ntc_cam_connectivity import GerberFile, Region

    source = archive.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode("ascii")
    objects = GerberFile.from_string(source).objects
    regions = []
    net = None
    for line in source.splitlines():
        if line.startswith("%TO.N,"):
            net = line.removeprefix("%TO.N,").removesuffix("*%")
        elif line in ("%TD*%", "%TD.N*%"):
            net = None
        elif line == "G36*":
            regions.append(net)
    polygons = [o for o in objects if isinstance(o, Region)]
    assert len(polygons) == len(regions)
    for o, name in zip(polygons, regions, strict=True):
        if isinstance(o.attrs, dict) and ".N" in o.attrs:
            assert o.attrs[".N"][0] == name
        o.attrs = {".N": (name,)} if name else {}
    if layer == "In2":
        assert "RAMP_2V5" in regions
    return objects


def drawing(source, data):
    """Clip true X2 copper and drill polygons to identical windows in both releases."""
    from check_a3_ntc_cam_connectivity import drill_data, pieces, shape
    from shapely.geometry import box

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="817" viewBox="0 0 1320 817" font-family="Malgun Gothic, sans-serif" fill="#16364a">',
        '<rect width="1320" height="817" fill="#eff4f7"/>',
    ]

    def text(x, y, label, size=17, weight=500, color="#16364a"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{label}</text>'
        )

    text(24, 36, "2.5 V 전원과 FPGA 접지   /   거버·드릴 실물 좌표 비교", 24, 700)
    text(780, 34, "상면 기준    ·    주황  RAMP_2V5     /     청록  GND     /     원  도금 홀", 16)
    for x, title in (
        (22, "In2.Cu    /    FB1·FB2  ←  U46"),
        (727, "F.Cu    /    D4 · G4 · K6"),
        (1019, "F.Cu    /    V5 · W6"),
    ):
        text(x, 78, title, 19, 700)

    def draw(g, fill):
        for p in pieces(g.buffer(0).simplify(0.001)):
            d = "".join(
                "M" + " ".join(f"{u:.4f},{-v:.4f}" for u, v in ring.coords) + "Z"
                for ring in [p.exterior, *p.interiors]
            )
            svg.append(f'<path fill="{fill}" fill-rule="evenodd" d="{d}"/>')

    with previous() as before, ZipFile(source) as after:
        for row, (name, archive) in enumerate((("R3", before), ("R4", after))):
            holes = drill_data(archive)
            layers = {k: copper_objects(archive, k) for k in ("In2", "F")}
            y = 93 + 343 * row
            for side, x, ox, oy, w, h, span in [
                ("In2", 22, 100.05, 75.68, 687, 296, 29.95),
                ("F", 727, 107.9, 93.9, 274, 272, 6.8),
                ("F", 1019, 109.7, 104.5, 274, 272, 3.3),
            ]:
                scale = w / span
                win = box(ox, -oy - h / scale, ox + span, -oy)
                svg.append(
                    f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="#0a2535"/><g transform="translate({x} {y}) scale({scale}) translate({-ox} {-oy})">'
                )
                for item in layers[side]:
                    if not box(*sum(item.bounding_box(), ())).intersects(win):
                        continue
                    net = (item.attrs if isinstance(item.attrs, dict) else {}).get(".N", ("",))[0]
                    fill = {"GND": "#51c3bf", "RAMP_2V5": "#ff905c"}.get(net, "#395669")
                    draw(shape(item).intersection(win), fill)
                for hole, plated in holes:
                    if plated and hole.intersects(win):
                        draw(hole.intersection(win), "#051520")
                svg.append("</g>")
            a, b = [data[name]["rails"][k]["switch_output_to_bead_mOhm"] for k in RAILS]
            text(
                22,
                y + 320,
                ("R4.10" if row else name)
                + "    "
                + ("기존 배선과 구리 영역" if not row else "연속 구리 영역"),
                19,
                700,
            )
            text(325, y + 320, f"U46 → FB1   {a:.2f} mΩ     /     FB2   {b:.2f} mΩ", 17, 650)
            text(727, y + 320, f"G4 → J1   {data[name]['G4_to_edge_mOhm']:.2f} mΩ", 17, 650)
            text(1019, y + 320, "접지 폭   " + ("0.127 mm" if not row else "0.30 mm"), 17, 650)
    text(
        22,
        793,
        "동일 열의 배율은 같습니다. 전원과 접지 저항은 85°C 최소 동박 조건의 해석값입니다. 전원 영역의 가는 틈은 다른 넷과의 이격입니다.",
        16,
        500,
        "#395669",
    )
    return ("\n".join(svg + ["</svg>"]) + "\n").encode()


def cold_grid(power, mesh):
    from itertools import product

    dc = power["trial_dc"]["fine"]
    test = deepcopy(mesh)
    for rail in ("GND", "RAW_2V5", *RAILS):
        m = np.array(mesh[rail]["mOhm"])
        if rail == "RAW_2V5":
            m[3:, 3:] -= 7
        test[rail]["mOhm"] = (m * 0.5).tolist()
    result = {}
    for c in [3, 4, 5]:
        rows = []
        for left, right in product(
            product([c], [15, 65], [180, 390], [0.004, 0.025]),
            product([3, 3.356, 4, 5, 9], [15, 65], [180, 390], [0.004, 0.025]),
        ):
            edge = pulse(test, *zip(left, right), edge=0.1)
            for i, rail in enumerate(RAILS):
                rows.append((dc[rail]["upper_headroom_mV"] - edge[i, 0] - 2, rail, left, right))
        worst = min(rows)
        result[str(c)] = {
            "cases": len(rows) // 2,
            "min_room_mV": worst[0],
            "rail": worst[1],
            "C23_case": worst[2],
            "C24_case": worst[3],
        }
    return result


def corridor(archive):
    """Erode In2 positive copper and find a continuous path joining the two via lands."""
    from check_a3_ntc_cam_connectivity import drill_data, shape
    from shapely import Point, union_all

    layer = copper_objects(archive, "In2")
    region = union_all(
        [shape(o) for o in layer if isinstance(o.attrs, dict) and o.attrs.get(".N", [""])[0] == "RAMP_2V5"]
    )
    a, b = Point(128.985, -84.335), Point(102.825, -88.575)
    holes = [h for h, p in drill_data(archive) if p and h.intersects(region)]
    assert all(any(h.contains(c) for h in holes) for c in (a, b))
    other = [h for h in holes if not any(h.contains(c) for c in (a, b))]
    region = region.difference(union_all(other))

    def path(w):
        g = region.buffer(-w / 2)
        return any(
            p.intersects(a.buffer(0.22)) and p.intersects(b.buffer(0.20)) for p in getattr(g, "geoms", [g])
        )

    assert path(0.09)
    lo, hi = 90, 1000
    while hi - lo > 1:
        w = (lo + hi) // 2
        if path(w / 1000):
            lo = w
        else:
            hi = w
    return lo
