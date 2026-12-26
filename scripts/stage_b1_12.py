"""B1.12 Mini 3V3 + CEM AUX. Hand-defined gate and routes on B1.11."""

from itertools import pairwise
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb
from build_b1_10_populations import annotate_sheet
from build_b1_mini_startup import TIMER_NATIVE, original_files

SHEET = "10b14f10-4f92-5bcd-b9e3-c1045b7a9c7e"
ROOT_ID = "2d3308a6-cba8-5751-97c5-c1bcfc252fa9"
V, G, OK, RDY = "M_3V3", "GND", "M_RAILS_OK", "M_RESET_READY"
SET, DIV = "M_TIMER_SET", "M_TIMER_DIV"
R = "Resistor_SMD:R_0603_1608Metric"
U = "Package_TO_SOT_SMD:TSOT-23-6"
C = "Capacitor_SMD:C_0603_1608Metric"
PARTS = {
    "U23": ("LTC6994IS6-1", U, "LTC6994IS6-1#TRMPBF"),
    "C31": ("100nF 50V X7R", C, "885012206095"),
    "R69": ("165k 0.1% 25ppm", R, "RT0603BRD07165KL"),
    "R70": ("100k 1%", R, "RC0603FR-07100KL"),
    "R71": ("52.3k 1%", R, "RC0603FR-0752K3L"),
    "R72": ("22k 1%", R, "RC0603FR-0722KL"),
    "R28": ("5.23k 0.1% 25ppm", R, "RT0603BRD075K23L"),
}
PINS = {
    "U23": (OK, G, SET, DIV, V, RDY),
    "C31": (V, G),
    "R69": (SET, G),
    "R70": (V, DIV),
    "R71": (DIV, G),
    "R72": (RDY, G),
}
PAPERS = {
    "U23": "https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf",
    "C31": "https://www.exc.de/files/pdf/885012206095.pdf",
}
for ref, (_, _, code) in PARTS.items():
    PAPERS.setdefault(ref, "https://yageogroup.com/component-documentation/download/specsheet/" + code)


def uid(key):
    return str(uuid5(NAMESPACE_URL, f"pcie_interface_bench/B1.12/{key}"))


def symbol():
    pins = [
        ("input", "IN", -16.51, 0, 0),
        ("power_in", "GND", 16.51, -7.62, 180),
        ("passive", "SET", -16.51, -7.62, 0),
        ("input", "DIV", -16.51, 7.62, 0),
        ("power_in", "V+", 16.51, 7.62, 180),
        ("output", "OUT", 16.51, 0, 180),
    ]
    body = "".join(
        f"(pin {kind} line (at {x} {y} {angle}) (length 3.81) "
        f'(name "{name}" (effects (font (size 1.27 1.27)))) (number "{i}" (effects (font (size 1 1)))))\n'
        for i, (kind, name, x, y, angle) in enumerate(pins, 1)
    )
    return f'''(symbol "x61_hw:LTC6994IS6-1" (pin_names (offset 0.8)) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 17.78 0) (effects (font (size 1.27 1.27))))
 (property "Value" "LTC6994IS6-1" (at 0 15.24 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "{U}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
 (symbol "LTC6994IS6-1_1_1"
 (rectangle (start -12.7 12.7) (end 12.7 -12.7) (stroke (width .254) (type default)) (fill (type background)))
 {body}))\n'''


def circuit():
    lines = []

    def item(obj):
        lines.append(f'({obj} (uuid "{uid(obj)}"))')

    def wire(x, y, a, b):
        assert (x == a) != (y == b)
        item(f"wire (pts (xy {x} {y}) (xy {a} {b})) (stroke (width 0) (type default))")

    def node(x, y):
        item(f"junction (at {x} {y}) (diameter 0) (color 0 0 0 0)")

    def label(name, x, y, left=True):
        align = "right" if left else "left"
        item(
            f'global_label "{name}" (shape passive) (at {x} {y} {0 if left else 180}) '
            f"(effects (font (size 1 1)) (justify {align}))"
        )

    def part(ref, x, y):
        value, fp, mpn = PARTS[ref]
        ic = ref == "U23"
        lib = "x61_hw:LTC6994IS6-1" if ic else "Device:" + ref[0]
        lines.append(
            f'(symbol (lib_id "{lib}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) '
            f'(dnp no) (uuid "{uid(ref)}")'
        )
        for i, (name, text) in enumerate(
            [
                ("Reference", ref),
                ("Value", value),
                ("Footprint", fp),
                ("Datasheet", PAPERS[ref]),
                ("MPN", mpn),
            ]
        ):
            size = 1.27 if ic else 1.1
            dx, dy = (0, -17.78 + 2.54 * i) if ic else (3.81, -1.27 + 2.54 * i)
            style = "" if ic else "(justify left)"
            if i > 1:
                dx, dy, style = 0, 0, "(hide yes)"
            lines.append(
                f'(property "{name}" "{text}" (at {x + dx:.2f} {y + dy:.2f} 0) '
                f"(effects (font (size {size} {size})) {style}))"
            )
        for pin in range(1, len(PINS[ref]) + 1):
            lines.append(f'(pin "{pin}" (uuid "{uid(ref + str(pin))}"))')
        lines.append(
            f'(instances (project "pcie_interface_bench" (path "/{ROOT_ID}/{SHEET}" '
            f'(reference "{ref}") (unit 1)))))'
        )

    # Divider, raw input and SET. Keep the three horizontal runs disjoint.
    part("U23", 137.16, 228.6)
    part("R70", 53.34, 210.82)
    part("R71", 53.34, 233.68)
    part("R69", 101.6, 246.38)
    part("C31", 172.72, 210.82)
    part("R72", 210.82, 246.38)
    label(V, 40.64, 203.2)
    wire(40.64, 203.2, 53.34, 203.2)
    wire(53.34, 203.2, 53.34, 207.01)
    wire(53.34, 214.63, 53.34, 220.98)
    wire(53.34, 220.98, 53.34, 229.87)
    node(53.34, 220.98)
    wire(53.34, 220.98, 120.65, 220.98)
    label(DIV, 53.34, 220.98)
    wire(53.34, 237.49, 53.34, 254)
    label(G, 53.34, 254)
    label(OK, 101.6, 228.6)
    wire(101.6, 228.6, 120.65, 228.6)
    wire(101.6, 236.22, 120.65, 236.22)
    label(SET, 101.6, 236.22)
    wire(101.6, 236.22, 101.6, 242.57)
    wire(101.6, 250.19, 101.6, 254)
    label(G, 101.6, 254)
    # Bypass across local supply, output hold-down to the right.
    wire(153.67, 220.98, 161.29, 220.98)
    wire(161.29, 220.98, 161.29, 203.2)
    wire(161.29, 203.2, 172.72, 203.2)
    wire(172.72, 207.01, 172.72, 203.2)
    label(V, 172.72, 203.2, False)
    wire(172.72, 214.63, 172.72, 220.98)
    label(G, 172.72, 220.98, False)
    wire(153.67, 236.22, 172.72, 236.22)
    label(G, 172.72, 236.22, False)
    wire(153.67, 228.6, 210.82, 228.6)
    wire(210.82, 228.6, 210.82, 242.57)
    label(RDY, 210.82, 228.6, False)
    wire(210.82, 250.19, 210.82, 254)
    label(G, 210.82, 254)
    return "\n".join(lines) + "\n"


def schematic(path):
    data = path.read_text(encoding="utf8").replace("B1.11", "B1.12")
    if path.stem in ("mini_socket", "mini_power_monitor"):
        # Left-facing labels must grow away from the lead they identify.
        data = "\n".join(
            line.replace("(justify left)", "(justify right)")
            if line.startswith("(global_label ") and ("(at 77.47 " in line or "(at 181.61 223.52 0)" in line)
            else line
            for line in data.split("\n")
        )
    if path.stem == "mini_socket":
        data = data.replace(OK, RDY).replace(
            "See sheet 7 for the 1.5 nF timer. Compare R18.1, TP1 and R27.2 with TP2.",
            "Sheet 7 delays power good only. Compare R18.1, TP1 and R72.1 with TP2.",
        )
    elif path.stem == TIMER_NATIVE.name:
        data = (
            data.replace("C12 = 1.5 nF", "U6 + U23 timer")
            .replace("JM1 requires 3.3 V. U6 + U23 timer", "JM1 3.3 V only. U6 then U23")
            .replace("CEM 12 V MONITOR / ENGINEERING REVIEW", "MINI RESET DELAY / ENGINEERING REVIEW")
        )
    elif path.stem == "mini_power_monitor":
        data = data.replace("(lib_symbols", "(lib_symbols\n" + symbol(), 1)
        data = data.replace("4.87k 0.1% 25ppm", PARTS["R28"][0]).replace("RT0603BRD074K87L", PARTS["R28"][2])
        data = data.replace("Pull-down, bypass and timing", "Pull-up, bypass and timing")
        data = data.replace(
            '"GND" (shape passive) (at 172.72 81.28', '"M_3V3" (shape passive) (at 172.72 81.28'
        )
        data = data.replace(
            "The 22k pull-down holds RST low when undriven.",
            "R27 pulls IN up. R72 holds the delayed node low if undriven.",
        )
        data = data.replace(
            "C12 sets U6 recovery. Verify 3.3 V and REFCLK before PERST# releases at TP2.",
            "C12 keeps IN low through U23 startup. Check the first edge at R27.2.",
        )
        data = data.rstrip().removesuffix("(embedded_fonts no))") + circuit() + "(embedded_fonts no))\n"
        return annotate_sheet(
            path.stem,
            data.encode(),
            [
                (25.4, 135, 1.6, "Supply selection"),
                (163.83, 135, 1.6, "Rail qualification"),
                (163.83, 147.32, 1.3, "R28 / R29 set V1 to 3.115 V nominal."),
                (163.83, 154.94, 1.3, "C12 = 1.5 nF. Recovery is typically 18 ms."),
                (163.83, 162.56, 1.3, "R27.2 is the raw U6 output. Do not probe RT."),
                (274.32, 135, 1.6, "Release path to sheet 2"),
                (274.32, 147.32, 1.3, "U3 requires Pi RST_B, PWR_EN and U23 OUT."),
                (274.32, 154.94, 1.3, "Pi reset assertion and release go directly to U3."),
                (274.32, 162.56, 1.3, "U3 does not sense REFCLK. Check it against TP2."),
                (25.4, 193.04, 1.6, "Mini power-good delay   /   rising edge only"),
                (264.16, 206, 1.5, "U23   /   LTC6994-1, TSOT-23-6"),
                (264.16, 215.9, 1.3, "DIV code 5 selects 32768 and POL = 0."),
                (264.16, 223.52, 1.3, "R69 sets 108.13 ms nominal. Leave SET and DIV unprobed."),
                (264.16, 231.14, 1.3, "Check R27.2 (IN), R72.1 (OUT) and TP2 together."),
                (264.16, 238.76, 1.3, "If IN is already high at startup, the delay can be skipped."),
                (264.16, 246.38, 1.3, "A falling IN cancels the delay and asserts reset promptly."),
            ],
        )
    return data.encode()


def pt(xy):
    return pcb.VECTOR2I(*(round(n * 1e6) for n in xy))


def xy(point):
    return point.x / 1e6, point.y / 1e6


# Center, orientation, reference location. No changes to the PCIe escape.
PLACE = {
    "U23": ((98.0625, 162.2), 0, (98.05, 164.65)),
    "C31": ((101.875, 162.2), 0, (105.35, 162.2)),
    "R69": ((94.0, 163.15), 180, (94.0, 164.6)),
    "R70": ((101.1, 164.85), -90, (100.05, 166.85)),
    "R71": ((103.8, 165.675), 0, (103.8, 167.02)),
    "R72": ((97.2, 158.3), 180, (97.2, 157.0)),
}


def set_part(f, ref):
    value, fp, code = PARTS[ref]
    f.SetReference(ref)
    f.SetValue(value)
    assert f.GetFPIDAsString() == fp
    f.GetFieldByName("Datasheet").SetText(PAPERS[ref])
    if not f.HasFieldByName("MPN"):
        field = pcb.PCB_FIELD(f, f.GetNextFieldId(), "MPN")
        field.SetVisible(False)
        field.SetPosition(f.GetPosition())
        f.AddField(field)
    f.GetFieldByName("MPN").SetText(code)


def route(path, cli):
    path.write_bytes(path.read_bytes().replace(b"B1.11", b"B1.12"))
    board = pcb.LoadBoard(str(path))
    net = board.FindNet
    find = board.FindFootprintByReference
    for name in (SET, DIV, RDY):
        board.Add(pcb.NETINFO_ITEM(board, name))
    set_part(find("R28"), "R28")
    # Move the U6 legend clear of the tented ground via at 106.75,158.30.
    find("U6").Reference().SetPosition(pt((106.75, 160.5)))
    find("R27").FindPadByNumber("1").SetNet(net(V))
    find("U3").FindPadByNumber("3").SetNet(net(RDY))
    lib = cli.parent.parent / "share/kicad/footprints"
    for ref, (pos, rotation, text) in PLACE.items():
        key = PARTS[ref][1]
        package, pattern = key.split(":")
        f = pcb.FootprintLoad(str(lib / (package + ".pretty")), pattern)
        f.SetFPIDAsString(key)
        f.SetPath(pcb.KIID_PATH("/" + SHEET + "/" + uid(ref)))
        f.SetPosition(pt(pos))
        f.SetOrientationDegrees(rotation)
        set_part(f, ref)
        f.Value().SetVisible(False)
        silk = f.Reference()
        silk.SetPosition(pt(text))
        silk.SetTextAngleDegrees(0)
        silk.SetTextSize(pt((0.85, 0.85)))
        silk.SetTextThickness(120000)
        for pad in f.Pads():
            pad.SetNet(net(PINS[ref][int(pad.GetNumber()) - 1]))
        board.Add(f)

    # Remove a duplicated length of the old B.Cu feed and the redundant
    # parallel path to C11. R27.1 is now on the same supply as DVCC.
    delete = {
        (G, (101.975, 156.18), (100.8, 156.18)),
        (G, (100.8, 156.18), (100.8, 156.18)),
        (V, (102.6, 149.3), (102.6, 156)),
        (V, (102.6, 156), (101.1, 157.5)),
        (V, (101.1, 157.5), (101.1, 158.5)),
        (V, (102.6, 149.3), (102.6, 153.7)),
        (V, (102.6, 153.7), (103.55, 154.65)),
        (V, (103.55, 154.65), (104.65, 154.65)),
        (V, (104.65, 156.7), (102.9, 156.7)),
        (V, (102.9, 156.7), (101.1, 158.5)),
        (OK, (99.2, 155.4), (99.2, 158.9)),
        (OK, (99.2, 158.9), (100.5, 160.2)),
        (OK, (100.5, 160.2), (104.9, 160.2)),
        (OK, (104.9, 160.2), (105.95, 159.15)),
    }
    for t in list(board.GetTracks()):
        k = name, a, b = t.GetNetname(), xy(t.GetStart()), xy(t.GetEnd())
        if k in delete:
            board.Delete(t)
            delete.remove(k)
        elif name == OK and max(a[0], b[0]) <= 99.2:
            t.SetNet(net(RDY))
    assert not delete

    def run(name, *points, layer=pcb.F_Cu):
        for a, b in pairwise(points):
            dx, dy = [round(abs(i - j) * 1e6) for i, j in zip(a, b)]
            assert a != b and (dx == dy or not dx or not dy), (a, b)
            t = pcb.PCB_TRACK(board)
            t.SetLayer(layer)
            t.SetStart(pt(a))
            t.SetEnd(pt(b))
            t.SetWidth(180000)
            t.SetNet(net(name))
            board.Add(t)

    def via(name, x, y):
        v = pcb.PCB_VIA(board)
        v.SetPosition(pt((x, y)))
        v.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        v.SetWidth(600000)
        v.SetDrill(300000)
        v.SetNet(net(name))
        board.Add(v)

    run(V, (102.6, 149.3), (102.6, 154.65), (102.6, 156.7), (101.1, 158.2), (101.1, 158.5), layer=pcb.B_Cu)
    for y in (154.65, 156.7):
        run(V, (102.6, y), (104.65, y), layer=pcb.B_Cu)
    run(V, (101.975, 156.18), (101.975, 157.625), (101.1, 158.5))
    run(V, (101.1, 158.5), (101.1, 162.2), (101.1, 164.025))
    run(V, (99.2, 162.2), (101.1, 162.2))
    run(RDY, (99.2, 155.4), (99.2, 158.3), (99.2, 161.25))
    run(RDY, (98.025, 158.3), (99.2, 158.3))
    run(G, (96.375, 158.3), (95.325, 158.3))
    via(G, 95.325, 158.3)
    run(OK, (105.95, 159.15), (105, 160.1), (96.925, 160.1), layer=pcb.B_Cu)
    via(OK, 96.925, 160.1)
    run(OK, (96.925, 160.1), (96.925, 161.25))
    run(G, (96.925, 162.2), (95.725, 162.2))
    via(G, 95.725, 162.2)
    run(SET, (96.925, 163.15), (94.825, 163.15))
    run(G, (93.175, 163.15), (92.1, 163.15))
    via(G, 92.1, 163.15)
    run(G, (102.65, 162.2), (103.7, 162.2))
    via(G, 103.7, 162.2)
    run(DIV, (99.2, 163.15), (99.2, 165.075), (99.8, 165.675), (101.1, 165.675), (102.975, 165.675))
    run(G, (104.625, 165.675), (105.7, 165.675))
    via(G, 105.7, 165.675)
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(path), board)


def stage(folder, cli):
    for key, data in original_files().items():
        if key.startswith(("hardware/", "review/3d/vendor/")):
            path = folder / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            if path.name == "bench_hw.kicad_sym":
                lib = data.rstrip()[:-1] + symbol().replace("x61_hw:", "").encode() + b")\n"
                path.write_bytes(lib)
            if key.endswith(".kicad_sch"):
                path.write_bytes(schematic(path))
    stem = folder / TIMER_NATIVE
    route(stem.with_suffix(".kicad_pcb"), cli)
    return stem


if __name__ == "__main__":
    import sys

    stage(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
