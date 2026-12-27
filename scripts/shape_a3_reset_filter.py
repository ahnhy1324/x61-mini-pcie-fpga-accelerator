"""P2B capacitor changes. Keep all plated bores and high speed paths in place."""

import pcbnew as pc
from shape_a3_reset_power import mm, point, replace, track
from stage_card_serdes_compact_filter import update_schematic


def correct_c24_height(t):
    """Drop the old 0402 height copied into the P2C 0603 symbol."""
    start = t.index('(property "Reference" "C24"')
    end = t.index('(pin "1"', start)
    block = t[start:end]
    assert '(property "HeightMax" "1.0"' in block
    lines = [line for line in block.splitlines(keepends=True) if '(property "HeightMax_mm" "0.65"' not in line]
    block = "".join(lines)
    assert block.count('(property "HeightMax') == 1
    return t[:start] + block + t[end:]


def filter24(b, folder):
    fp = b.FindFootprintByReference
    old = fp("C24")
    obj = fp("C23").Duplicate()
    obj.SetReference("C24")
    obj.SetPath(old.GetPath())
    obj.SetOrientationDegrees(0)
    obj.SetPosition(mm((115.24, 106.12)))
    obj.FindPadByNumber("1").SetNet(b.FindNet("SERDES_2V5"))
    b.Delete(old)
    b.Add(obj)
    fields = {"Footprint": obj.GetFPIDAsString(), "Value": obj.GetValue()}
    for field in ("MPN", "Manufacturer", "Datasheet", "HeightMax_mm"):
        fields["HeightMax" if field == "HeightMax_mm" else field] = obj.GetFieldByName(field).GetText()
    # The inherited 0402 symbol also has an older HeightMax_mm field.
    # Keep the same single height property as C23 on this sheet.
    path = folder / "filters.kicad_sch"
    update_schematic(path, {"C24": fields})
    path.write_text(correct_c24_height(path.read_text(encoding="utf8")), encoding="utf8", newline="\n")
    for ref, pt in {
        "C78": (113.30, 105.63),
        "C72": (117.24, 105.95),
        "C75": (118.70, 105.8),
        "C82": (115.285, 107.225),
        "C83": (115.285, 107.955),
        "C161": (114.35, 107.545),
    }.items():
        fp(ref).SetPosition(mm(pt))
    L = "B.Cu"
    replace(
        b,
        L,
        "SERDES_2V5",
        (114.6, 106, 115.01, 107.62),
        3,
        0.18,
        [(114.6, 106), (114.6, 106.815), (115.01, 107.225), (115.01, 107.955)],
    )
    replace(
        b,
        L,
        "GND",
        (115.56, 106.02, 116.2, 107.62),
        4,
        0.18,
        [(116.2, 106.02), (116.2, 106.585), (115.56, 107.225), (115.56, 107.955)],
    )
    replace(b, L, "GND", (113.3, 106.11, 114.35, 107.27), 4, 0.15, [(113.3, 106.11), (113.3, 107.27)])
    track(b, L, "GND", 0.15, [(113.3, 107.27), (114.35, 107.27)])
    for t in list(b.GetTracks()):
        if t.Type() != pc.PCB_TRACE_T or t.GetLayer() != pc.B_Cu:
            continue
        if t.GetNetname() == "TX_1V1" and point(t.GetStart()) == (114.35, 107.405):
            b.Delete(t)
        elif t.GetNetname() == "GND" and point(t.GetStart()) == (116.64, 106.46):
            t.SetEnd(mm((117.24, 106.46)))
        elif t.GetNetname() == "CORE_1V1" and point(t.GetStart()) == (117, 105.5):
            t.SetStart(mm((117.24, 105.5)))
        elif t.GetNetname() == "GND" and point(t.GetStart()) == (119.06, 105.8):
            t.SetStart(mm((119.15, 105.8)))
    replace(
        b,
        L,
        "IO_1V8",
        (118.1, 105.8, 119.805, 106.4),
        2,
        0.18,
        [(118.25, 105.8), (118.85, 106.4), (119.805, 106.4)],
    )


def timers(b, folder):
    values = {
        "C167": ("820p", "560p", "GRM1555C1H561GA01D", 2544105, "power"),
        "C144": ("220p", "100p", "GRM1555C1H101FA01D", 3693919, "power_sense_analog"),
        **{
            r: (
                "330p",
                "270p",
                "GRM0335C1E271GA01D",
                7363117,
                "power_sense_analog" if r == "C146" else "power_sense_main",
            )
            for r in ("C140", "C143", "C146")
        },
    }
    updates = {}
    for r, (previous, token, mpn, pid, sheet) in values.items():
        fp = b.FindFootprintByReference(r)
        assert fp.GetValue().split()[0] == previous
        fp.SetValue(fp.GetValue().replace(previous, token))
        changes = {
            "MPN": mpn,
            "Datasheet": f"https://www.digikey.com/en/products/detail/murata-electronics/{mpn}/{pid}",
        }
        for k, v in changes.items():
            fp.GetFieldByName(k).SetText(v)
        updates.setdefault(sheet, {})[r] = dict(changes, Value=fp.GetValue())
    for sheet, changes in updates.items():
        update_schematic(folder / (sheet + ".kicad_sch"), changes)
