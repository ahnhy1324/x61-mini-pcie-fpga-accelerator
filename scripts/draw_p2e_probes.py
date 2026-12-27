"""Generate a top-side locator from the E.1 mask, copper and netlist."""

from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from check_a3_ntc_cam_connectivity import GerberFile, pieces, shape
from shapely import box, union_all


def locator(files):
    xml = ET.fromstring(files["Checks/net.xml"])
    nodes = {
        (n.get("ref"), n.get("pin")): k.get("name")
        for k in xml.findall("./nets/net")
        for n in k.findall("node")
    }

    def objects(layer):
        return GerberFile.from_string(files["CAM/x61_accel-F_" + layer + ".gbr"].decode("ascii")).objects

    pads = {}
    for obj in objects("Cu"):
        if isinstance(obj.attrs, dict) and ".P" in obj.attrs:
            key = obj.attrs[".P"][:2]
            pads.setdefault(key, []).append(obj)
    mask = union_all([shape(o) for o in objects("Mask")])
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1340 770" width="1340" height="770" font-family="Segoe UI,Arial,sans-serif">',
        "<title>P2E E.1 • bench probe locations from Gerber and XML</title>",
        '<rect width="1340" height="770" fill="#f4f8fb"/>',
    ]

    def text(x, y, s, size=17, bold=500, fill="#112f45", anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{bold}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    text(29, 45, "E.1    /    Start and resume", 31, 700)
    text(1311, 43, "TOP VIEW     •     J1 edge below     •     KiCad X, Y in mm", 18, 600, "#2e5266", "end")
    first = [
        ("R5", "1", "PERST_N", "Host reset"),
        ("U7", "5", "PERST_1V8_N", "FPGA reset"),
        ("U7", "1", "IO_1V8", "IO supply"),
        ("U7", "2", "GND", "Ground"),
        ("R4", "2", "GND", "Ground"),
        ("Q1", "3", "/CLKREQ_N", "Clock request"),
        ("TP1", "1", "PROGRAM_N", "Program"),
    ]
    second = [
        ("D6", "2", "SLOT_1V5", "Pin 48"),
        ("R185", "1", "/source_selection/RUN_SENSE", "Sense"),
        ("R185", "2", "GND", "Ground"),
        ("U48", "4", "CARD_RUN", "Enable*"),
        ("TP33", "1", "SELECTED_3V3", "Selected rail"),
        ("TP2", "1", "INIT_N", "Init"),
        ("TP3", "1", "DONE", "Done"),
    ]
    for panel, (title, x0, y0, s, rows) in enumerate(
        [
            ("Reset and clock request", 100.6, 105.7, 48, first),
            ("Power and configuration", 123.65, 103.0, 58, second),
        ]
    ):
        left = 28 + panel * 657
        top = 122
        width = 292
        height = 500
        text(left, 95, title, 22, 650)
        out.append(f'<rect x="{left}" y="{top}" width="{width}" height="{height}" fill="#102e42" rx="7"/>')
        area = box(x0, -y0 - height / s, x0 + width / s, -y0)
        for g in pieces(mask.intersection(area)):
            pts = " ".join(
                f"{left + (x - x0) * s:.2f},{top + (-y - y0) * s:.2f}" for x, y in g.exterior.coords
            )
            out.append(f'<polygon points="{pts}" fill="#7a9baa"/>')
        for j, (ref, pin, net, name) in enumerate(rows):
            key = (ref, pin)
            (obj,) = pads[key]
            assert obj.attrs[".N"][0] == nodes[key] == net and mask.covers(shape(obj).centroid)
            idx = chr(65 + j + panel * 7)
            c = "#c6d9e6" if net == "GND" else "#ffd264" if panel == 0 else "#6ce7c2"
            x, y = left + (obj.x - x0) * s, top + (-obj.y - y0) * s
            yy = top + 30 + 70 * j

            def badge(px, py):
                out.append(
                    f'<circle cx="{px:.2f}" cy="{py:.2f}" r="12" fill="{c}" stroke="#142d3d" stroke-width="1.5"/>'
                )
                text(round(px, 2), round(py + 5.5, 2), idx, 15, 700, "#142d3d", "middle")

            if area.contains(shape(obj).centroid):
                badge(x, y)
            else:
                assert ref in ("TP2", "TP3"), ref
                c = "#ffffff"
            badge(left + 322, yy - 5)
            text(left + 344, yy, ref + "." + pin + "   ·   " + name, 18, 650)
            text(left + 345, yy + 24, f"{obj.x:.3f}    /    {-obj.y:.3f}", 16, 500, "#42647c")
    text(
        29,
        662,
        "U7.2 and R4.2 are ground. Use R5.1 for the host reset. Keep probes off the high-impedance U7.4 divider.",
        19,
        600,
    )
    text(
        29,
        697,
        "* U48.4 shares the U2.1 net. The pad is under the package. Verify at U2.1 on the reverse side using a prepared lead.",
        17,
    )
    text(
        29,
        731,
        "Gray shapes show mask openings. M and N lie outside the crop. Pad centers indicate nets only. Check access before assembly.",
        17,
    )
    return ("\n".join(out + ["</svg>"]) + "\n").encode()
