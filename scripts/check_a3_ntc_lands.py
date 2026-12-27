"""Read final X2 copper, mask and stencil for every Murata chip capacitor, including C166."""

import csv
import io
import math
import subprocess
from collections import Counter, defaultdict
from zipfile import ZipFile

import pcbnew as pcb
from a3_ntc_lands import GEOMETRY, package
from check_a3_ntc_cam_connectivity import Flash, GerberFile, pieces, shape
from check_a3_ntc_process import csv_text
from check_a3_ntc_rt import commands
from check_a3_stencil import geometry
from check_card_core_monitor_connectivity import read_netlist

PREV = "8c6a3a8b8fce623bd8c97b1098664ae429f467e3:review/a3-ntc-push-pull/A3-NTC-RAMP-R4.zip"


def extract(source, refs, stencil=False):
    result = defaultdict(list)
    for face in "FB":
        for material in ("Cu", "Mask", "Paste"):
            name = f"CAM/x61_accel-{face}_{material}.gbr"
            if stencil and material == "Paste":
                name = f"Assembly/Stencil-Review/RAMP-{face}_Paste.gbr"
            for o in GerberFile.from_string(source.read(name).decode("ascii")).objects:
                if not isinstance(o, Flash) or not isinstance(o.attrs, dict):
                    continue
                attrs = o.attrs.get(".P" if material == "Cu" else ".C")
                if attrs and attrs[0] in refs:
                    result[(attrs[0], material)].append((face, o, shape(o)))
    return result


def compare(root, files):
    class New:
        @staticmethod
        def read(k):
            return files[k]

    def cpl(archive):
        return {
            r["Ref"]: (r["PosX"], r["PosY"], r["Side"], r["Rot"])
            for r in csv.DictReader(io.StringIO(archive.read("Assembly/RAMP-CPL.csv").decode("utf-8-sig")))
        }

    board = pcb.LoadBoard(str(root / "local/x61_accel.kicad_pcb"))
    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    refs = {r for r, p in parts.items() if (p[2] or "").startswith(("GRM", "GRT", "GJM"))}
    assert len(refs) == 112
    from xml.etree import ElementTree

    fields = {
        e.attrib["ref"]: {f.attrib["name"]: f.text for f in e.findall("./fields/field")}
        for e in ElementTree.fromstring(files["Checks/net.xml"]).findall("./components/comp")
    }
    bom = list(csv.DictReader(io.StringIO(files["Assembly/RAMP-BOM.csv"].decode("utf-8-sig"))))
    assert len(bom) == 294 and set(cpl(New)) == {row["Reference"] for row in bom}
    for row in bom:
        ref = row["Reference"]
        fp = board.FindFootprintByReference(ref)
        assert row["MPN"] == row["Quote MPN"] and row["Value"] == parts[ref][0] == fp.GetValue(), ref
        for key in ("Manufacturer", "MPN"):
            assert row[key] and row[key] == fields[ref][key] == fp.GetFieldByName(key).GetText(), (ref, key)
    with ZipFile(io.BytesIO(subprocess.check_output(["git", "show", PREV]))) as prev:
        old_pos, new_pos = cpl(prev), cpl(New)
        assert old_pos.keys() == new_pos.keys() and len(new_pos) == 294
        moved = {k: v for k, v in new_pos.items() if old_pos[k] != v}
        assert moved == {
            "R23": ("112.976000", "-111.190000", "bottom", "90.000000"),
            "R25": ("113.010000", "-112.585000", "top", "180.000000"),
            "R26": ("107.010000", "-110.810000", "bottom", "-90.000000"),
        }, moved
        assert nets == read_netlist(io.BytesIO(prev.read("Checks/net.xml")))[0]
        from check_a3_ntc_spi import drill_changes

        name = "CAM/x61_accel-NPTH.drl"
        assert commands(prev.read(name)) == commands(files[name])
        holes = drill_changes(prev, New)
        before = extract(prev, refs, True)
    result = extract(New, refs, True)
    rows = []
    for ref in sorted(refs, key=lambda s: int(s[1:])):
        _val, fp, mpn = parts[ref]
        comp = board.FindFootprintByReference(ref)
        ident = package(ref, mpn)
        a, b, c = GEOMETRY[ident]
        assert fp == comp.GetFPIDAsString() == "x61:" + ident
        axis = int(abs(comp.GetOrientationDegrees()) == 90)
        face = "B" if comp.IsFlipped() else "F"
        dims = [b, c][:: 1 - 2 * axis]
        for k in ("Cu", "Mask", "Paste"):
            assert len(result[ref, k]) == (0 if ref == "C166" and k == "Paste" else 2), (ref, k)
        old = sorted(before[ref, "Cu"], key=lambda v: v[1].attrs[".P"][1])
        new = sorted(result[ref, "Cu"], key=lambda v: v[1].attrs[".P"][1])
        assert len(old) == len(new) == 2
        area_ratio = []
        for i, ((side, o, poly), (old_side, oo, prior)) in enumerate(zip(new, old, strict=True), 1):
            pin = str(i)
            p = comp.FindPadByNumber(pin)
            x, y = pcb.ToMM(p.GetPosition())
            assert side == old_side == face and o.attrs[".P"][:2] == oo.attrs[".P"][:2] == (ref, pin)
            assert o.attrs[".N"] == oo.attrs[".N"] == (p.GetNetname(),)
            assert math.dist((x, -y), (o.x, o.y)) < 0.000002
            extent = [poly.bounds[j + 2] - poly.bounds[j] for j in (0, 1)]
            assert max(abs(u - v) for u, v in zip(extent, dims, strict=True)) < 0.000002, (ref, extent, dims)
            for k in ["Mask"] + ([] if ref == "C166" else ["Paste"]):
                (opening,) = [
                    f for ff, f, g in result[ref, k] if ff == face and poly.hausdorff_distance(g) < 0.000002
                ]
                if k == "Paste":
                    _, _, area, perimeter = geometry(opening)
                    area_ratio.append(area / (perimeter * 0.08))
        gap = new[0][2].distance(new[1][2])
        assert abs(gap - a) < 0.000002, (ref, gap, a)
        assert ref == "C166" or min(area_ratio) > 0.66
        old_shape = old[0][2].bounds
        old_dims = [round(old_shape[j + 2] - old_shape[j], 5) for j in [axis, 1 - axis]]
        rows.append(
            {
                "ref": ref,
                "mpn": mpn,
                "side": face,
                "old_b_mm": old_dims[0],
                "old_c_mm": old_dims[1],
                "old_gap_mm": round(old[0][2].distance(old[1][2]), 5),
                "gap_mm": a,
                "b_mm": b,
                "c_mm": c,
                "changed": old_dims != [b, c],
                "stencil_count": len(area_ratio),
                "ratio_at_80um": round(min(area_ratio), 5) if area_ratio else "DNP",
            }
        )
    assert sum(r["changed"] for r in rows) == 106
    for x, y in (("C1", "C2"), ("C3", "C4")):
        for j in range(2):
            a, b = [sorted(result[r, "Cu"], key=lambda v: v[1].attrs[".P"][1])[j][1] for r in (x, y)]
            assert abs(a.y - b.y) < 0.000002 and abs(b.x - a.x - 1.25) < 0.000002
    report = {
        "revision": "R4.5",
        "references": len(refs),
        "changed": sum(r["changed"] for r in rows),
        "Cu": 2 * len(rows),
        "Mask": 2 * len(rows),
        "Paste": sum(r["stencil_count"] for r in rows),
        "types": dict(Counter(package(r["ref"], r["mpn"]) for r in rows)),
        "min_area_ratio_80um": min(r["ratio_at_80um"] for r in rows if r["stencil_count"]),
        "matched_assembly_fields": len(bom),
        "matched_nets": len(nets),
        "matched_CPL_positions": len(new_pos) - len(moved),
        "changed_CPL_positions": sorted(moved),
        "matched_drill_files": 1,
        "PTH_changes": holes,
        "scope": "Murata GRM, GRT and GJM only. Measures flash outlines, excludes trace extensions. Artwork checks do not determine assembled SI or yield.",
    }
    return report, csv_text(rows), drawing(before, result, rows)


def drawing(before, after, rows):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="682" viewBox="0 0 1320 682" font-family="Malgun Gothic, sans-serif"><rect width="1320" height="682" fill="#eff5f6"/>'
    ]

    def text(x, y, s, size=18, weight=500, color="#16374a"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>'
        )

    text(26, 42, "커패시터 패드와 스텐실", 28, 700)
    text(466, 40, "거버 X2   /   같은 배율, 카드 위에서 본 방향", 18)
    text(909, 40, "■  R4.1", 19, 700, "#984400")
    text(1037, 40, "■  R4.5", 19, 700, "#08786c")
    text(1162, 40, "⋯  스텐실", 18)
    for i, (refs, label) in enumerate(
        [
            (("C1", "C2"), "PCIe 송신   ·   C1, C2"),
            (("C173",), "U46 상승 시간   ·   C173"),
            (("C140",), "U20 감시   ·   C140"),
            (("C23",), "AUX 벌크   ·   C23"),
        ]
    ):
        x = 24 + i * 324
        text(x, 88, label, 19, 700)
        r = next(r for r in rows if r["ref"] == refs[0])
        from shapely.ops import unary_union

        coords = unary_union([p for ref in refs for _, _, p in after[ref, "Cu"]]).centroid
        for j, (src, col) in enumerate(((before, "#eea769"), (after, "#49caba"))):
            y = 108 + j * 246
            svg.append(f'<rect x="{x}" y="{y}" width="300" height="197" rx="5" fill="#102c40"/>')
            for ref in refs:
                for kind in ("Cu", "Paste"):
                    for _, _, g in src[ref, kind]:
                        for p in pieces(g):
                            d = (
                                "M"
                                + " ".join(
                                    f"{x + 150 + (u - coords.x) * 72:.2f},{y + 100 - (v - coords.y) * 72:.2f}"
                                    for u, v in p.exterior.coords
                                )
                                + "Z"
                            )
                            style = (
                                f'fill="{col}"'
                                if kind == "Cu"
                                else 'fill="none" stroke="white" stroke-width="1.8" stroke-dasharray="4 3"'
                            )
                            svg.append(f'<path d="{d}" {style}/>')
            prefix = "old_" if j == 0 else ""
            text(
                x + 8,
                y + 226,
                "{:.2f} × {:.2f}   ·   간격 {:.2f} mm".format(
                    r[prefix + "b_mm"], r[prefix + "c_mm"], r[prefix + "gap_mm"]
                ),
                18,
                600,
            )
    text(
        24,
        631,
        "실장 111개와 미실장 C166의 패드 224개를 확인했습니다. 106개 부품의 패드가 바뀌었고 C166에는 페이스트가 없습니다.",
        20,
        700,
    )
    text(
        24,
        662,
        "형상은 패드와 스텐실 개구입니다. 배선과 근접 동박은 별도 레이어에서 확인하세요. 점선이 경계와 겹치면 두 개구가 같은 크기입니다.",
        17,
    )
    return ("".join(svg) + "</svg>").encode("utf8")
