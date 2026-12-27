"""Delay U46 after U5 PG without storing the enable level on an RC divider."""

import pcbnew as pcb
from stage_card_direct_monitor import draw, mm, set_board_field

CT = "/filters/CT_AUX_PG"
SUP = "SELECTED_3V3"
PART = "TPS3895ADRYR"
CAPS = {
    "C172": ("100p 50V C0G 2%", "GRM0335C1H101GA01D", "4358135"),
    "C174": ("100n 10V X5R 20%", "GRM033R61A104ME15D", "2175191"),
}


def fit(b):
    from stage_a3_ntc_ramp import EN, GATE, GND, B, xy

    find = b.FindFootprintByReference
    b.Add(pcb.NETINFO_ITEM(b, CT))
    for ref in ("R183", "R184", "C172"):
        b.Delete(find(ref))
    old_ground = {(119.98, 79.795), (120.105, 79.67), (119.67152, 79.48652)}
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        a, z = xy(t.GetStart()), xy(t.GetEnd())
        if t.GetLayer() == B and (n in (GATE, EN) or (n == GND and {a, z} & old_ground)):
            b.Delete(t)

    def copy(src, ref, x, y, nets):
        fp = find(src).Duplicate()
        fp.SetReference(ref)
        fp.SetOrientationDegrees(180)
        fp.SetPosition(mm((x, y)))
        b.Add(fp)
        for i, n in enumerate(nets, 1):
            fp.FindPadByNumber(str(i)).SetNet(b.FindNet(n))
        for field in fp.GetFields():
            field.SetVisible(False)
        return fp

    u = copy("U44", "U47", 121.17, 80.2, (SUP, GND, EN, GATE, CT, SUP))
    u.SetValue(PART)
    set_board_field(u, "MPN", PART)
    set_board_field(u, "Datasheet", "https://www.ti.com/lit/ds/symlink/tps3895.pdf")
    find("C32").SetPosition(mm((119.05, 78.66)))
    for ref, y, net in [("C174", 79.91, SUP), ("C172", 80.58, CT)]:
        c = copy("C140", ref, 119.84, y, (net, GND))
        val, mpn, key = CAPS[ref]
        c.SetValue(val)
        set_board_field(c, "MPN", mpn)
        set_board_field(c, "Manufacturer", "Murata")
        set_board_field(
            c, "Datasheet", f"https://www.digikey.com/en/products/detail/murata-electronics/{mpn}/{key}"
        )
        for i in c.GraphicalItems():
            if i.GetLayer() == pcb.B_CrtYd:
                i.SetStart(mm((119.27, y - 0.325)))
                i.SetEnd(mm((120.41, y + 0.325)))
    draw(b, SUP, B, 0.15, (120.875, 79.05), (120.875, 79.7), (121.465, 79.7))
    draw(b, SUP, B, 0.15, (120.11, 79.91), (120.545, 79.91), (120.755, 79.7), (120.875, 79.7))
    draw(b, GND, B, 0.15, (119.57, 80.58), (119.57, 79.91), (119.57, 79.486522))
    draw(b, GND, B, 0.15, (121.47, 80.2), (121.63, 80.2), (121.77, 80.06), (122.235, 80.06), (122.725, 80.55))
    draw(b, CT, B, 0.127, (120.11, 80.58), (120.325, 80.58), (120.705, 80.2), (120.87, 80.2))
    draw(b, EN, B, 0.127, (121.47, 80.7), (121.72, 80.7), (121.935, 80.485))
    draw(b, GATE, B, 0.127, (120.87, 80.7), (120.78, 80.7), (120.39, 81.09), (119.925, 81.09))
