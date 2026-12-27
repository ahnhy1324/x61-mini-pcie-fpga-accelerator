"""P2 physical mating areas and two manually routed top-side probe lands."""

import pcbnew as pc
from shape_a3_reset_power import mm, point, replace, track


def mating_areas(b, folder, ref, rects):
    fp = b.FindFootprintByReference(ref)
    lib = folder / "x61.pretty"
    name = str(fp.GetFPID().GetLibItemName())
    path = lib / (name + ".kicad_mod")
    data = path.read_text(encoding="utf8").rstrip()
    assert data.endswith(")")
    if ref == "J3":
        # Four plated shield anchors on an SMT connector. Preserve nets, slots and masks.
        key = '(layers "*.Cu" "*.Mask")'
        assert data.count(key) == 4
        data = data.replace(key, "(property pad_prop_mechanical) " + key)
        anchors = [pad for pad in fp.Pads() if pad.GetNumber() == "SH"]
        assert len(anchors) == 4
        for pad in anchors:
            assert pad.GetNetname() == "GND" and pad.GetAttribute() == pc.PAD_ATTRIB_PTH
            pad.SetProperty(pc.PAD_PROP_MECHANICAL)
    shapes = []
    for side, x, y, u, v in rects:
        shapes.append(
            f"(fp_rect (start {x} {y}) (end {u} {v}) (stroke (width 0.05) "
            f'(type default)) (fill none) (layer "{side}.CrtYd"))'
        )
    path.write_text(data[:-1] + "\n".join(shapes) + "\n)\n", encoding="utf8", newline="\n")
    model = pc.FootprintLoad(str(lib.resolve()), name)
    model.SetOrientation(fp.GetOrientation())
    model.SetPosition(fp.GetPosition())
    items = [
        item
        for item in model.GraphicalItems()
        if item.GetLayer() in ([pc.B_CrtYd] if ref == "J3" else [pc.F_CrtYd, pc.B_CrtYd])
    ]
    assert len(items) == len(rects)
    for item in items:
        q = pc.PCB_SHAPE(fp)
        q.SetLayer(item.GetLayer())
        q.SetShape(pc.SHAPE_T_RECT)
        q.SetWidth(item.GetWidth())
        q.SetStart(item.GetStart())
        q.SetEnd(item.GetEnd())
        q.SetFilled(False)
        fp.Add(q)


def shape_interfaces(b, folder):
    mating_areas(
        b,
        folder,
        "J1",
        [
            ("F", -15, -4.2, 15, 0),
            ("B", -15, -5.6, 15, 0),
            *((s, x, -50.95, y, -45.15) for s in "FB" for x, y in [(-15, -9.2), (9.2, 15)]),
        ],
    )
    mating_areas(b, folder, "J3", [("B", -6.2, -4.8, 6.2, 3.0)])
    tee, vbus = (123.4, 78.55), (123.4, 77.525)
    out1_via, out1 = (124.725, 76.075), (124.725, 76.6)
    for n, before, after in [("TP12", (123.7, 77.4), vbus), ("TP14", out1_via, out1)]:
        probe = b.FindFootprintByReference(n)
        assert point(probe.GetPosition()) == before
        probe.SetPosition(mm(after))
    replace(
        b,
        "F.Cu",
        "USB_VBUS_5V",
        (122.5, 77.4, 123.7125, 78.55),
        3,
        0.50,
        [(122.5, 78.55), tee, (123.7125, 78.55)],
    )
    track(b, "F.Cu", "USB_VBUS_5V", 0.30, [tee, vbus])
    track(b, "F.Cu", "USB_CC_HIGH_N", 0.127, [out1_via, out1])
    (ink,) = [
        t
        for t in b.GetDrawings()
        if t.GetLayer() == pc.F_SilkS and isinstance(t, pc.PCB_TEXT) and t.GetText() == "O1"
    ]
    ink.SetPosition(mm((124.85, 77.54)))
    (v5,) = [
        t
        for t in b.GetDrawings()
        if t.GetLayer() == pc.F_SilkS and isinstance(t, pc.PCB_TEXT) and t.GetText() == "V5"
    ]
    assert point(v5.GetPosition()) == (123.35, 78.95)
    v5.SetPosition(mm((122.85, 78.95)))
