"""R4.2 Murata reflow lands. Keep the original part origins and assembly orientations."""

import csv
import io
import itertools
import re
import sys
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb
from stage_card_direct_monitor import set_board_field
from stage_card_serdes_compact_filter import update_schematic

# Dimensions from Murata reflow table 2. a = gap, b = land length, c = land width.
# Common 0402 lands are 0.45 x 0.58 mm with a 0.45 mm gap.
SMALL = "C_Murata_0201_0p30x0p35"
AUX = SMALL + "_Aux"
CHIP = "C_Murata_0402_0p45x0p58"
WIDE = "C_Murata_0402_0p50x0p62"
BULK = "C_Murata_0603_0p80x0p95"
TIMER = CHIP + "_Timer"
EMPTY = WIDE + "_NoPaste"
GEOMETRY = {
    AUX: (0.24, 0.30, 0.35),
    SMALL: (0.24, 0.30, 0.35),
    CHIP: (0.45, 0.45, 0.58),
    TIMER: (0.45, 0.45, 0.58),
    WIDE: (0.46, 0.50, 0.62),
    EMPTY: (0.46, 0.50, 0.62),
    BULK: (0.75, 0.80, 0.95),
}
# C144 and C173 are a joint fit. C147 (CT2) and thermal R173 have not changed.
RT = "GRM1555C1H221FA01D"


def package(ref, mpn):
    if ref == "C147":
        return TIMER
    if ref == "C166":
        assert mpn == "GRM1555C1H682GE01D"
        return EMPTY
    if mpn.startswith("GRM033"):
        return AUX if ref in {"C172", "C174"} else SMALL
    if mpn.startswith("GRM188"):
        return BULK
    if mpn.startswith(("GRM155", "GRT155", "GJM155")):
        return WIDE if ref in {"C24", "C26", "C27", "C77", "C78", "C172", "C173"} else CHIP
    raise ValueError((ref, mpn))


def library(folder):
    lib = folder / "x61.pretty"

    def save(src, dest, raw):
        raw = raw.replace(f'(footprint "{src}"', f'(footprint "{dest}"', 1)
        raw = re.sub(
            r'\(descr "[^"]*"\)',
            f'(descr "Murata reflow Table 2. Land dimensions a, b, c in mm {GEOMETRY[dest]}")',
            raw,
            count=1,
        )
        (lib / (dest + ".kicad_mod")).write_text(raw, encoding="utf-8", newline="\n")

    wide = (lib / (WIDE + ".kicad_mod")).read_text(encoding="utf-8")
    save(WIDE, WIDE, wide)
    save(BULK, BULK, (lib / (BULK + ".kicad_mod")).read_text(encoding="utf-8"))
    save(WIDE, CHIP, wide.replace("0.48 0)", "0.45 0)").replace("(size 0.5 0.62)", "(size 0.45 0.58)"))
    save(WIDE, EMPTY, wide.replace(' "F.Paste"', "").replace('"F.SilkS"', '"F.Fab"'))
    save(
        CHIP, TIMER, (lib / (CHIP + ".kicad_mod")).read_text(encoding="utf8").replace('"F.SilkS"', '"F.Fab"')
    )
    ref = Path(sys.executable).parents[1]
    src = "C_0201_0603Metric"
    sm = (ref / "share/kicad/footprints/Capacitor_SMD.pretty" / (src + ".kicad_mod")).read_text(
        encoding="utf-8"
    )
    sm = sm[: sm.index('(pad ""')] + sm[sm.index('(pad "1"') :]
    sm = sm.replace("0.32 0)", "0.27 0)").replace("(size 0.46 0.4)", "(size 0.3 0.35)")
    save(src, SMALL, sm.replace('(layers "F.Cu" "F.Mask")', '(layers "F.Cu" "F.Mask" "F.Paste")'))
    # Keep 0.15 mm around the 0.84 x 0.35 mm populated pair of lands.
    tight = (lib / (SMALL + ".kicad_mod")).read_text(encoding="utf8")
    save(SMALL, AUX, tight.replace("0.7 0.35)", "0.57 0.325)").replace("-0.7 -0.35)", "-0.57 -0.325)"))
    for name, (a, b, c) in GEOMETRY.items():
        cap = pcb.FootprintLoad(str(lib.resolve()), name)
        assert len(list(cap.Pads())) == 2
        for p in cap.Pads():
            assert abs(p.GetPosition().x) == pcb.FromMM((a + b) / 2)
            assert p.GetSize() == pcb.VECTOR2I(pcb.FromMM(b), pcb.FromMM(c))
            assert p.IsOnLayer(pcb.F_Paste) == (name != EMPTY)


def populate(board, folder, origin):
    library(folder)
    with ZipFile(origin) as z:
        legacy = {
            r["Reference"]: r
            for r in csv.DictReader(io.StringIO(z.read("Assembly/AUX-trial-BOM.csv").decode("utf-8-sig")))
        }
        picks = {
            r: p["Quote MPN"] for r, p in legacy.items() if p["Quote MPN"].startswith(("GRM", "GRT", "GJM"))
        }
    from route_a3_ntc_delay import CAPS
    from route_a3_ntc_r4 import VALUES

    overrides = {
        **CAPS,
        "C144": ("220p C0G 1%", RT, "2543940"),
        "C167": ("820p 50V C0G 2%", "GRM1555C1H821GA01D", "2544258"),
        "C173": VALUES["C173"],
    }
    changes = {}
    for r in sorted(set(picks) | {"C166", "C172", "C173", "C174"}):
        fp = board.FindFootprintByReference(r)
        if r in overrides:
            val, mpn, key = overrides[r]
            fp.SetValue(val)
            set_board_field(
                fp, "Datasheet", f"https://www.digikey.com/en/products/detail/murata-electronics/{mpn}/{key}"
            )
        elif r in ("C24", "C147", "C166", "C172"):
            mpn = fp.GetFieldByName("MPN").GetText()
        else:
            mpn = picks[r]
            if fp.GetFieldByName("MPN"):
                assert fp.GetFieldByName("MPN").GetText() == mpn, r
        name = package(r, mpn)
        a, x, y = GEOMETRY[name]
        for p in list(fp.Pads()):
            if not p.GetNumber():
                assert name in (SMALL, AUX) and p.IsOnLayer(pcb.B_Paste) and not p.IsOnLayer(pcb.B_Cu)
                fp.Remove(p)
                continue
            offset = p.GetPosition() - fp.GetPosition()
            assert (offset.x == 0) != (offset.y == 0)
            d = pcb.FromMM((a + x) / 2)
            p.SetPosition(
                fp.GetPosition() + pcb.VECTOR2I(*[d * ((u > 0) - (u < 0)) for u in (offset.x, offset.y)])
            )
            p.SetSize(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
            if name in (SMALL, AUX):
                layers = p.GetLayerSet()
                layers.AddLayer(pcb.B_Paste if fp.IsFlipped() else pcb.F_Paste)
                p.SetLayerSet(layers)
        fp.SetFPID(pcb.LIB_ID("x61", name))
        fields = {"Manufacturer": "Murata", "MPN": mpn}
        if r in overrides:
            fields["Datasheet"] = fp.GetFieldByName("Datasheet").GetText()
        for k, v in fields.items():
            set_board_field(fp, k, v)
        changes[r] = {**fields, "Footprint": "x61:" + name, "Value": fp.GetValue()}
    assert len(changes) == 113
    # Pin previously quote-only order codes to the actual part instances.
    brands = {
        "RC0402": "YAGEO",
        "CRCW": "Vishay",
        "CL05": "Samsung Electro-Mechanics",
        "TPD": "Texas Instruments",
        "SN74": "Texas Instruments",
        "TPS": "Texas Instruments",
        "TUSB": "Texas Instruments",
        "TMUX": "Texas Instruments",
        "CX90M": "Hirose Electric",
        "BLM": "Murata",
        "DFE": "Murata",
        "ABM8N": "Abracon",
        "FT232": "FTDI",
    }
    for r, row in legacy.items():
        if r in changes or r == "R14":
            continue
        fp = board.FindFootprintByReference(r)
        part = row["Quote MPN"]
        if r == "U11":
            assert part == "FT232HQ"
            part = "FT232HQ-REEL"
        make = row["Manufacturer"] or next(m for prefix, m in brands.items() if part.startswith(prefix))
        if fp.GetFieldByName("MPN"):
            assert fp.GetFieldByName("MPN").GetText() == part, r
        fields = {"Manufacturer": make, "MPN": part}
        for k, v in fields.items():
            set_board_field(fp, k, v)
        if not row["MPN"]:
            changes[r] = fields

    for path in folder.glob("*.kicad_sch"):
        s = path.read_text(encoding="utf8")
        subset = {r: changes.pop(r) for r in list(changes) if f'(property "Reference" "{r}"' in s}
        if subset:
            update_schematic(path, subset)
    assert not changes, changes


def finish(b):
    from stage_a3_ntc_ramp import B, F, draw, xy

    def change(net, old, new, width=0.15, l=B):
        for a, z in itertools.pairwise(old):
            items = [
                t
                for t in b.GetTracks()
                if t.GetLayer() == l
                and t.GetNetname() == net
                and t.Type() == pcb.PCB_TRACE_T
                and {xy(t.GetStart()), xy(t.GetEnd())} == {a, z}
            ]
            assert len(items) == 1, (a, z)
            b.Delete(items[0])
        if new:
            draw(b, net, l, width, *new)

    g = "GND"
    # Follow the U20 timing leads. The unpopulated C166 still has no paste.
    change(
        "CT_VIN_MONITOR",
        [(107.54, 96.06), (108.22, 96.06), (108.22, 97)],
        [(107.54, 96.06), (108.25, 96.06), (108.25, 97)],
        0.125,
    )
    change(
        "CT_U20_4",
        [(107.27, 95.25), (108.23, 94.29), (108.23, 94.1)],
        [(107.27, 95.25), (108.28, 94.24), (108.28, 94.1)],
        0.125,
    )
    change(
        "CT_SERDES_AUX_MONITOR",
        [(106.9, 95.75), (107.58, 95.75), (108.23, 95.1)],
        [(106.9, 95.75), (107.63, 95.75), (108.28, 95.1)],
        0.125,
    )
    change("CT_U20_1", [(107.98, 97.83), (108.08, 97.83)], [(107.98, 97.83), (108.13, 97.83)], 0.125)
    change(
        g,
        [(109.9, 94.1), (108.87, 94.1), (108.87, 95.1), (108.87, 95.75), (109.18, 96.06), (109.18, 97)],
        [(109.9, 94.1), (108.82, 94.1), (108.82, 95.1), (108.82, 95.73), (109.15, 96.06), (109.15, 97)],
        0.127,
    )
    change(
        g,
        [(108.72, 97.83), (109.18, 97.37), (109.18, 97)],
        [(108.67, 97.83), (109.15, 97.35), (109.15, 97)],
        0.127,
    )
    change(
        g,
        [(109.37887, 96.11887), (109.91887, 95.57887), (110.55887, 95.57887)],
        [(109.15, 96.06), (109.63113, 95.57887), (110.55887, 95.57887)],
        0.127,
    )
    # Eliminate a stub under C21. Keep separate VIN and CORE entries on their own faces.
    change(
        "VIN_PROTECTED",
        [(100.75, 110.4375), (101.2, 109.9875), (101.35, 110.1375)],
        [(100.75, 110.4375), (101.2, 109.9875)],
        0.125,
    )
    change(
        "CORE_1V1",
        [(113.8, 84.91), (113.8, 84.03), (114.695, 84.03), (115.3, 83.425)],
        [(113.8, 84.91), (113.8, 84), (114.725, 84), (115.3, 83.425)],
        0.15,
        F,
    )
    # C74 to C68, C115 to C36 and U19.
    change(
        g,
        [(112.41, 102.8), (112.84, 102.8), (112.84, 103.71)],
        [(112.41, 102.8), (112.87, 102.8), (112.87, 104)],
    )
    change(
        g,
        [(112.39994, 95.52805), (113.88805, 95.52805), (114.76, 96.4)],
        [(112.1125, 95.52805), (113.85805, 95.52805), (114.73, 96.4)],
        0.127,
    )
    change(
        g,
        [(114.92805, 96.11256), (114.92805, 94.85945), (115.3875, 94.4)],
        [(114.73, 96.4), (115.03, 96.10), (115.03, 94.4)],
        0.15,
    )
    # One return through C46, one through C62 and C76. Avoid parallel sections with narrow gaps.
    change(
        g, [(118.6, 95.44), (118.6, 94.87939), (118.94195, 94.53744)], [(118.6, 95.47), (118.6, 94.76)], 0.127
    )
    change(g, [(117.82, 80.275), (118.50921, 80.275)], [(117.82, 80.275), (118.8, 80.275)], 0.127)
    change(g, [(118.8, 80.365), (118.8, 80.285), (119.59848, 79.48652)], [])
    change(
        g,
        [(119.78571, 101.14596), (119.86404, 101.14596), (120.71, 100.3)],
        [(119.53, 101.4), (120.63, 100.3)],
    )
    change(g, [(119.4, 101.2), (119.56, 101.36), (119.56, 101.4)], [])
    change(
        g,
        [(119.74916, 102.72975), (119.74916, 103.50916), (120.7, 104.46)],
        [(119.53, 103.55), (119.82, 103.55), (120.7, 104.43)],
        0.15,
    )
    change(g, [(119.46, 104.7), (119.46, 102.715)], [(119.53, 104.7), (119.53, 103.55)], 0.18)
    change(
        g,
        [(119.4, 101.2), (119.4, 102.29), (119.56, 102.45), (119.56, 103.55)],
        [(119.4, 101.2), (119.53, 101.33), (119.53, 102.45), (119.53, 103.55)],
        0.18,
    )
