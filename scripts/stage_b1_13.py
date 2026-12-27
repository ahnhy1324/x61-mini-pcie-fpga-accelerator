"""B1.13 Mini 3V3 POR. Reuse B1.12 fabrication datums, route only R69.2 by hand."""

from itertools import pairwise
from zipfile import ZipFile

import pcbnew as pcb
from package_b1_p2c import BENCH
from stage_b1_12 import RDY, TIMER_NATIVE, C, G, R, U, pt, uid, xy

PARTS = {
    "U23": ("LTC6995IS6-2", U, "LTC6995IS6-2#TRMPBF"),
    "R69": ("158k 0.1% 25ppm", R, "RT0603BRD07158KL"),
    "R71": ("18k 1%", R, "RC0603FR-0718KL"),
    "R29": ("1.01k 0.1% 25ppm", R, "RT0603BRD071K01L"),
    "C12": ("220pF 50V C0G 5%", C, "C0603C221J5GACTU"),
}
PAPER = "https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6995-6695-1-6695-2.pdf"
FEEDBACK = [(93.175, 163.15), (93.175, 161.525), (95.4, 159.3), (97.025, 159.3), (98.025, 158.3)]


def monitor(data):
    changes = {
        "LTC6994IS6-1": "LTC6995IS6-2",
        "https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6994-1-6994-2.pdf": PAPER,
        '(name "IN" (effects': '(name "~{RST}" (effects',
        "RT0603BRD071KL": PARTS["R29"][2],
        '"1k 0.1% 25ppm"': '"1.01k 0.1% 25ppm"',
        "C0603C152J5GACTU": PARTS["C12"][2],
        "https://yageogroup.com/download/specsheet/C0603C221": "https://yageogroup.com/component-documentation/download/specsheet/C0603C221",
        "1500pF 50V C0G 5%": PARTS["C12"][0],
        "RT0603BRD07165KL": PARTS["R69"][2],
        "165k 0.1% 25ppm": PARTS["R69"][0],
        "RC0603FR-0752K3L": PARTS["R71"][2],
        "52.3k 1%": PARTS["R71"][0],
        "R27 pulls IN up.": "R27 pulls U23 reset up.",
        "C12 keeps IN low through U23 startup. Check the first edge at R27.2.": "U6 qualifies the rail. U23 holds OUT low for one half cycle, then stops.",
        "3.115 V nominal.": "3.089 V nominal.",
        "C12 = 1.5 nF. Recovery is typically 18 ms.": "C12 = 220 pF. Recovery is about 2.64 ms.",
        "Mini power-good delay   /   rising edge only": "Mini power-on reset   /   OUT feedback stops the oscillator",
        "U23   /   LTC6994-1, TSOT-23-6": "U23   /   LTC6995-2, active low reset, TSOT-23-6",
        "DIV code 5 selects 32768 and POL = 0.": "DIV code 2 selects 64 and POL = 0.",
        "R69 sets 108.13 ms nominal. Leave SET and DIV unprobed.": "R69 returns to OUT. Ideal half period is 103.55 ms.",
        "Check R27.2 (IN), R72.1 (OUT) and TP2 together.": "Check R27.2 (reset), R72.1 (OUT) and TP2 together.",
        "If IN is already high at startup, the delay can be skipped.": "Keep SET and DIV unprobed. Check for repeated output edges.",
        "A falling IN cancels the delay and asserts reset promptly.": "U6 low clears the divider and starts a fresh low interval.",
    }
    for a, b in changes.items():
        if a not in data:
            raise ValueError(a)
        data = data.replace(a, b)

    # Show the complete feedback on one sheet. Return below the SET resistor and tap OUT before R72.
    def item(body):
        return f'({body} (uuid "{uid("por/" + body)}"))'

    def wire(x, y, a, b):
        return item(f"wire (pts (xy {x} {y}) (xy {a} {b})) (stroke (width 0) (type default))")

    lines = []
    for line in data.splitlines():
        if line.startswith('(global_label "GND" (shape passive) (at 101.6 254 0)'):
            lines.extend([wire(101.6, 254, 195.58, 254), wire(195.58, 254, 195.58, 228.6)])
        elif line.startswith('(global_label "M_SENSE_1V5" (shape passive) (at 337.82'):
            lines.append(
                line.replace("337.82 96.52 180", "332.74 96.52 0").replace("justify left", "justify right")
            )
        elif line.startswith("(wire (pts (xy 332.74 96.52) (xy 337.82"):
            continue
        elif line.startswith("(wire (pts (xy 370.84 96.52) (xy 337.82"):
            lines.append(line.replace("337.82 96.52", "332.74 96.52"))
        elif line.startswith("(wire (pts (xy 153.67 228.6) (xy 210.82 228.6)"):
            lines.extend(
                [
                    wire(153.67, 228.6, 195.58, 228.6),
                    wire(195.58, 228.6, 210.82, 228.6),
                    item("junction (at 195.58 228.6) (diameter 0) (color 0 0 0 0)"),
                ]
            )
        else:
            lines.append(line)
    return "\n".join(lines) + "\n"


def outward_labels(data):
    """Look at each wire leaving a global label. Keep the body on its free side."""
    import re
    from collections import defaultdict

    edges = defaultdict(set)
    for a, b, c, d in re.findall(
        r"\(wire\s+\(pts\s+\(xy ([\d.]+) ([\d.]+)\)\s+\(xy ([\d.]+) ([\d.]+)\)", data
    ):
        a, b, c, d = map(float, (a, b, c, d))
        if a == c or b == d:
            edges[a, b].add((c, d))
            edges[c, d].add((a, b))

    def fix(m):
        x, y = float(m[2]), float(m[3])
        used = set()
        for u, v in edges[x, y]:
            used.add("left" if u < x else "right" if u > x else "up" if v < y else "down")
        if not used:
            return m[0]
        old = (
            ("left" if m[6] == "right" else "right")
            if m[4] in ("0", "180")
            else ("up" if m[6] == "left" else "down")
        )
        if old not in used:
            return m[0]
        opposite = {"left": "right", "right": "left", "up": "down", "down": "up"}
        side = next(i for i in (opposite[old], "up", "down", "left", "right") if i not in used)
        ang, align = {
            "left": (0, "right"),
            "right": (180, "left"),
            "up": (90, "left"),
            "down": (270, "right"),
        }[side]
        return f"{m[1]}{m[2]} {m[3]} {ang}{m[5]}{align})"

    return re.sub(
        r'(\(global_label "[^"]+" \(shape [^)]+\) \(at )([\d.]+) ([\d.]+) ([\d.]+)(\).*?\(justify )(\w+)\)',
        fix,
        data,
    )


def stage(folder):
    with ZipFile(BENCH) as source:
        for key in source.namelist():
            if not key.startswith(("hardware/", "review/3d/vendor/")):
                continue
            path = folder / key
            path.parent.mkdir(parents=True, exist_ok=True)
            data = source.read(key)
            if path.suffix == ".kicad_pro":
                data = data.replace(b"B1.11_ROUTED_", b"B1.13_ROUTED_")
            if path.suffix in (".kicad_sch", ".kicad_pcb"):
                data = data.replace(b"B1.12", b"B1.13")
            if path.stem == "mini_power_monitor" and path.suffix == ".kicad_sch":
                data = monitor(data.decode().replace("\r", "")).encode()
            if path.name == "bench_hw.kicad_sym":
                mark = b'(symbol "LTC6994IS6-1"'
                _, b = data.rsplit(mark, 1)
                data = data.rstrip()[:-1] + (mark + b).replace(b"LTC6994IS6-1", b"LTC6995IS6-2").replace(
                    b'(name "IN"', b'(name "~{RST}"'
                )
            if path.suffix == ".kicad_sch":
                data = outward_labels(data.decode().replace("\r", "")).encode()
            path.write_bytes(data)
    stem = folder / TIMER_NATIVE
    path = stem.with_suffix(".kicad_pcb")
    board = pcb.LoadBoard(str(path))
    for ref, (value, fp, mpn) in PARTS.items():
        part = board.FindFootprintByReference(ref)
        assert part.GetFPIDAsString() == fp
        part.SetValue(value)
        if not part.HasFieldByName("MPN"):
            field = pcb.PCB_FIELD(part, part.GetNextFieldId(), "MPN")
            field.SetVisible(False)
            field.SetPosition(part.GetPosition())
            part.AddField(field)
        part.GetFieldByName("MPN").SetText(mpn)
        ds = part.GetFieldByName("Datasheet")
        ds.SetText(
            PAPER
            if ref == "U23"
            else "https://yageogroup.com/component-documentation/download/specsheet/" + mpn
        )
    # Pad functions are used for X2 attributes and IPC as well as editor inspection.
    for pin, fn in enumerate(("~{RST}", "GND", "SET", "DIV", "V+", "OUT"), 1):
        board.FindFootprintByReference("U23").FindPadByNumber(str(pin)).SetPinFunction(fn)
    end = board.FindFootprintByReference("R69").FindPadByNumber("2")
    assert end.GetNetname() == G and xy(end.GetPosition()) == FEEDBACK[0]
    assert xy(board.FindFootprintByReference("R72").FindPadByNumber("1").GetPosition()) == FEEDBACK[-1]
    old = [
        x
        for x in board.GetTracks()
        if x.GetNetname() == G and (92.1, 163.15) in (xy(x.GetStart()), xy(x.GetEnd()))
    ]
    assert len(old) == 2 and sum(isinstance(t, pcb.PCB_VIA) for t in old) == 1
    for x in old:
        board.Delete(x)
    end.SetNet(board.FindNet(RDY))
    for a, b in pairwise(FEEDBACK):
        t = pcb.PCB_TRACK(board)
        t.SetStart(pt(a))
        t.SetEnd(pt(b))
        t.SetWidth(180000)
        t.SetLayer(pcb.F_Cu)
        t.SetNet(end.GetNet())
        board.Add(t)
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(path), board)
    return stem
