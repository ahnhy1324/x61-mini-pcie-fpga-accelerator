"""Review the actual plated holes and X2 layer geometry before and after the AUX edit."""

import subprocess
from io import BytesIO
from zipfile import ZipFile

from check_a3_ntc_aux_vias import ART
from check_a3_ntc_cam_connectivity import GerberFile, drill_data, pieces, shape
from gerbonara.graphic_objects import Line
from shapely import LineString, box

VIEWS = [
    ("In5_Cu", 101.53, 95.63, 1.68, "DONE", "In5.Cu   /   DONE", "계단 제거 · 0.1016 mm"),
    ("F_Cu", 118.61, 106.5, 2.64, "GND", "F.Cu   /   V14–V16, W15·16", "0.25 mm 접지 연결"),
    ("B_Cu", 107.10, 101.95, 1.76, "GND", "B.Cu   /   R107–R181", "중복 제거 · 중심선 표시"),
    ("In4_Cu", 117.0, 101.2, 0.64, "CORE_1V1", "In4.Cu   /   U1.M13", "Ø 0.425 → 0.435 mm"),
]


def old_cam(root, cli):
    folder = root / "before"
    board = folder / "x61_accel.kicad_pcb"
    args = [cli, "pcb", "export"]
    suffix = ["-o", str(folder) + "/", board]
    subprocess.run(
        [
            *args,
            "gerbers",
            "--layers",
            "In5.Cu,In4.Cu,F.Cu,B.Cu",
            "--no-protel-ext",
            "--precision",
            "6",
            *suffix,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            *args,
            "drill",
            "--format",
            "excellon",
            "--excellon-units",
            "mm",
            "--excellon-separate-th",
            "--excellon-oval-format",
            "route",
            *suffix,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for ext in ("*.gbr", "*.drl"):
            for f in folder.glob(ext):
                archive.write(f, "CAM/" + f.name)
    return stream


def draw(root, cli):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="808" viewBox="0 0 1280 808" font-family="Malgun Gothic, sans-serif" fill="#193549">',
        '<rect width="1280" height="808" rx="12" fill="#f1f5f8"/>',
    ]

    def text(x, y, s, size=18, bold=600, color="#193549"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" fill="{color}">{s}</text>')

    def path(g, color, stroke="none", w=0):
        for poly in pieces(g.buffer(0)):
            d = "".join(
                "M" + " ".join(f"{x:.5f},{-y:.5f}" for x, y in ring.coords) + "Z"
                for ring in [poly.exterior, *poly.interiors]
            )
            svg.append(
                f'<path d="{d}" fill="{color}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{w}"/>'
            )

    text(24, 38, "AUX  /  Gerber X2 + Excellon", 25, 700)
    text(493, 37, "위는 변경 전, 아래는 변경 후    ·    황색은 검토 넷    ·    검은 원은 도금 홀", 18, 500)
    for row, source in enumerate([old_cam(root, cli), root / "local/CAM-review.zip"]):
        with ZipFile(source) as arc:
            drills = drill_data(arc)
            for i, (sheet, x, y, width, highlight, label, change) in enumerate(VIEWS):
                left, top = 24 + i * 312, 90 + 324 * row
                window = box(x - width / 2, -y - width / 2, x + width / 2, -y + width / 2)
                objects = GerberFile.from_string(
                    arc.read("CAM/x61_accel-" + sheet + ".gbr").decode("ascii")
                ).objects
                text(left, top - 11, change if row else label, 18, 700, "#0b715d" if row else "#193549")
                svg.append(f'<rect x="{left}" y="{top}" width="294" height="294" fill="#112e40"/>')
                svg.append(
                    f'<g transform="translate({left + 147},{top + 147}) scale({294 / width}) translate({-x},{-y})">'
                )
                target = 0
                traces = []
                for obj in objects:
                    if not box(*sum(obj.bounding_box(), ())).intersects(window):
                        continue
                    geom = shape(obj).intersection(window)
                    attrs = obj.attrs if isinstance(obj.attrs, dict) else {}
                    active = attrs.get(".N", ("",))[0].rsplit("/", 1)[-1] == highlight
                    target += active
                    path(geom, "#f8be50" if active else "#4c778a")
                    if active and sheet == "B_Cu" and isinstance(obj, Line):
                        line = geom.intersection(LineString(((obj.x1, obj.y1), (obj.x2, obj.y2))))
                        if line.geom_type == "LineString" and not line.is_empty:
                            points = " ".join(f"{a},{-b}" for a, b in line.coords)
                            traces.append(
                                f'<polyline points="{points}" stroke="#69460e" stroke-width="0.012" fill="none"/>'
                            )
                svg.extend(traces)
                assert target
                for hole, plated in drills:
                    if plated and hole.intersects(window):
                        path(hole.intersection(window), "#05141d", "#b6d2e2", width / 345)
                svg.append("</g>")
                if row:
                    text(left, 738, f"시야 폭 {width:.2f} mm", 16, 500)
    text(
        24,
        783,
        "상면 기준  ·  같은 열은 동일 좌표와 배율  ·  마스크와 페이스트는 숨김  ·  M13의 홀 지름은 0.20 mm로 유지",
        17,
        500,
    )
    ART.write_text("\n".join(svg + ["</svg>"]) + "\n", encoding="utf8", newline="\n")
