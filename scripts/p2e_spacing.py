"""E.1g local corrections. Coordinates in KiCad mm. Inputs are the E.1f artwork."""

from collections import Counter

import pcbnew as pcb
from check_a3_ntc_routes import HIGH_SPEED
from route_card_a3 import track_key

points = {
    (126.47961, 77.104327): (126.471, 77.112937),
    (105.706072, 78.834628): (105.737, 78.770),
    (118.964, 82.596): (119.052, 82.595),
    (115.8075, 96.045): (115.825, 96.013),
    (101.195, 84.19): (101.185, 84.235),
    (101.83528, 84.864702): (101.87, 84.865),
    (112.4911, 77.4232): (112.4911, 77.381),
    (106.6, 115.3675): (106.6, 115.403),
    (115.55, 84.975): (115.59, 84.975),
    (105.5, 81.6): (105.47, 81.6),
    (108.20557, 76.11853): (108.235, 76.0891),
    (116.649999, 84.975): (116.62, 84.975),
    (112.2, 110.72): (112.212, 110.727),
}


def mm(x):
    return tuple(round(v, 6) for v in pcb.ToMM(x))


def vec(x):
    return pcb.VECTOR2I(*(round(v * 1e6) for v in x))


endpoints = {
    ("In5.Cu", "USB_SLEEP_N"): {(119.425, 82.285): (119.47, 82.33), (119.425, 82.775): (119.47, 82.82)},
    ("In3.Cu", "USB_AUX3V3"): {(112.399999, 76.6): (112.435, 76.6), (113.1, 77.300001): (113.1, 77.265)},
    ("B.Cu", "GND"): {
        (126.47961, 77.104327): (126.471, 77.112937),
        (105.706072, 78.834628): (105.737, 78.770),
        (105.706072, 78.05): (105.737, 78.05),
        (101.83528, 84.864702): (101.87, 84.865),
        (101.83528, 85.65): (101.87, 85.65),
        (108.20557, 76.11853): (108.235, 76.0891),
    },
    ("B.Cu", "IO_1V8"): {(115.7875, 96.05): (115.825, 96.013), (116.2875, 95.55): (116.2875, 95.5505)},
    ("F.Cu", "IO_1V8"): {(106.6, 115.3675): (106.6, 115.403)},
    ("In5.Cu", "IO_1V8"): {
        (115.7875, 96.05): (115.825, 96.013),
        (116.7625, 97.025): (116.837, 97.025),
        (106.6, 115.3675): (106.6, 115.403),
        (105.1025, 115.3675): (105.138, 115.403),
    },
    ("F.Cu", "GND"): {
        (126.47961, 77.104327): (126.471, 77.112937),
        (126.25, 76.874717): (126.25, 76.891937),
        (115.55, 84.975): (115.59, 84.975),
        (116.649999, 84.975): (116.62, 84.975),
    },
    ("In3.Cu", "AUX_EN"): {(112.2, 110.72): (112.212, 110.727), (112.61, 111.13): (112.615, 111.13)},
    ("F.Cu", "AUX_EN"): {(112.2, 110.72): (112.212, 110.727), (112.46, 110.72): (112.467, 110.727)},
    ("F.Cu", "USB_VBUS_5V"): {(112.4911, 77.4232): (112.4911, 77.381)},
    ("In4.Cu", "USB_VBUS_5V"): {(112.4911, 77.4232): (112.4911, 77.381)},
}


def spread(b, lands):
    """Remove the second OUT1 transition and move the limiting drill pairs."""
    assert lands["layout"] == "E.1f"
    old = {tuple(q["after_mm"]): q for q in lands["vias"]}

    def tracks():
        return Counter(track_key(t) for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T)

    before = tracks()
    moved = []
    deleted = []
    # Reuse existing track widths. The two adjacent ground pads fan in
    # to a single via, leaving the mask openings separate.
    edits = {
        ("GND", "F.Cu", (106.829611, 110.682889)): ((106.6, 110.682889), (107.73, 110.682889)),
        ("GND", "F.Cu", (118.443853, 77.209103)): ((118.75, 77.01525), (118.556147, 77.209103)),
        ("GND", "F.Cu", (118.443853, 76.776147)): ((118.75, 76.47), (118.75, 77.01525)),
        ("GND", "F.Cu", (119.25, 76.47)): ((119.25, 76.47), (119.25, 76.959103)),
        ("GND", "F.Cu", (119.182956, 76.47)): ((119.25, 76.959103), (119.0, 77.209103)),
        ("GND", "B.Cu", (112.443853, 91.164103)): ((112.75, 90.857956), (112.443853, 91.164103)),
        ("GND", "B.Cu", (112.443853, 90.731147)): ((112.75, 90.425), (112.75, 90.857956)),
        ("FT_TDO", "B.Cu", (121.35, 88.79)): ((121.35, 88.79), (121.35, 88.50)),
        ("IO_1V8", "B.Cu", (107.01, 110.30)): ((106.870389, 110.090389), (106.870389, 109.540672)),
        ("IO_1V8", "B.Cu", (107.559717, 110.23)): ((107.01, 110.23), (106.870389, 110.090389)),
        ("IO_1V8", "B.Cu", (108.13, 110.23)): ((108.13, 110.23), (107.01, 110.23)),
    }
    for t in list(b.GetTracks()):
        a = mm(t.GetStart())
        n = t.GetNetname()
        if t.Type() == pcb.PCB_VIA_T:
            if (n, a) == ("USB_CC_HIGH_N", (121.395, 84.155)):
                # U12.7 already reaches In2 through the via at 121.91 / 84.19.
                assert t.GetDrillValue() == 150000 and old[a]["net"] == n
                deleted.append(old.pop(a))
                b.Delete(t)
            elif a in points:
                assert old[a]["net"] == n and n.split("/")[-1] not in HIGH_SPEED
                t.SetPosition(vec(points[a]))
                moved.append(
                    dict(net=n, from_mm=a, to_mm=mm(t.GetPosition()), bore_mm=t.GetDrillValue() / 1e6)
                )
                old[a]["after_mm"] = mm(t.GetPosition())
            continue
        layer = b.GetLayerName(t.GetLayer())
        if n == "GND" and layer == "B.Cu":
            # C56.2 already joins the western branch and the SE branch.
            # Remove the parallel diagonal spur and use one 45 degree return.
            if a in [(115.95, 103.58), (116.55, 103.58), (116.875, 103.255)] and t.GetWidth() == 127000:
                assert mm(t.GetEnd()) in [(116.55, 103.58), (116.875, 103.255), (116.875, 103.465)]
                b.Delete(t)
                continue
            if a == (116.875, 102.785):
                assert mm(t.GetEnd()) == (116.875, 103.255)
                t.SetEnd(vec((116.875, 103.465)))
            if a == (116.875, 103.465):
                assert mm(t.GetEnd()) == (116.48, 103.86)
                t.SetEnd(vec((116.31, 104.03)))
            # C133.2: extend the two legs to the pad and join their via ends.
            if a == (101.29, 85.43):
                t.SetStart(vec((101.29, 85.65)))
            if a == (101.51, 85.65) and mm(t.GetEnd()) == (101.29, 85.43):
                t.SetStart(vec((101.29, 84.95)))
                t.SetEnd(vec((101.87, 84.95)))
            # C132.2: bridge the two 0.50 mm legs to close the 47 um
            # same-net etch slot, and land on both actual drill centers.
            if a == (105.19, 78.41):
                assert mm(t.GetEnd()) == (105.19, 78.975)
                t.SetStart(vec((105.194, 78.05)))
                t.SetEnd(vec((105.194, 78.98)))
            if a == (105.55, 78.05) and mm(t.GetEnd()) == (105.19, 78.41):
                t.SetStart(vec((105.194, 78.77)))
                t.SetEnd(vec((105.737, 78.77)))
        if (
            n == "GND"
            and layer == "F.Cu"
            and a in [(106.6, 110.9125), (107.500389, 110.9125), (107.25, 110.9125)]
        ):
            b.Delete(t)
            continue
        if n == "GND" and layer == "F.Cu" and a == (119.182956, 76.47):
            cross = t.Duplicate()
            cross.SetStart(vec((119, 77.209103)))
            cross.SetEnd(vec((118.443853, 77.209103)))
            b.Add(cross)
        if (n, layer, a) in edits:
            p, q = edits[n, layer, a]
            t.SetStart(vec(p))
            t.SetEnd(vec(q))
            continue
        if n == "SENSE_CORE_1V1" and layer == "B.Cu" and a in [(125.32, 101.46), (125.32, 101.63)]:
            b.Delete(t)
            continue
        if layer == "B.Cu" and n in ("SENSE_IO_1V8", "SENSE_VIN_PROTECTED", "SENSE_AUX_2V5"):
            if a[1] == 98.725 and mm(t.GetEnd())[1] == 100.0:
                t.SetEnd(vec((a[0], 99.51)))
            if a[1] == 100.0 and mm(t.GetEnd())[1] == 100.55:
                t.SetStart(vec((a[0], 99.51)))
                t.SetEnd(vec((round(a[0] + 0.55, 6), 100.06)))
            if a[1] == 100.06 and mm(t.GetEnd())[1] == 100.55:
                t.SetEnd(vec((a[0], 101.04)))
            if a[1] == 100.55 and mm(t.GetEnd())[1] == 101.04:
                b.Delete(t)
                continue
        if n == "GND" and layer == "F.Cu":
            # U4.4 to C7.2: overlap the adjacent common ground trunk.
            if a == (105.2, 81.0) and mm(t.GetEnd()) == (105.475, 81.275):
                t.SetEnd(vec((105.59, 81.39)))
            if a == (105.475, 81.275) and mm(t.GetEnd()) == (106.6, 81.275):
                t.SetStart(vec((105.59, 81.39)))
                t.SetEnd(vec((106.6, 81.39)))
        if n == "USB_VBUS_5V" and layer == "F.Cu":
            # Run straight to the land in place of the 10 um step.
            if a in [(112.25, 77.865), (112.26, 77.875), (112.25, 77.75)] and mm(t.GetEnd()) != (
                112.25,
                76.47,
            ):
                b.Delete(t)
                continue
            if a == (112.25, 77.75):
                t.SetStart(vec((112.25, 77.92)))
        if (
            n == "USB_CC_HIGH_N"
            and layer == "B.Cu"
            and a in [(121.425, 84.125), (121.85, 84.125), (122.175, 83.3)]
        ):
            b.Delete(t)
            continue
        if n == "CORE_1V1" and layer == "F.Cu" and a == (118.932533, 82.583096):
            # The new land fits inside the existing 0.8 mm L2 conductor.
            b.Delete(t)
            continue
        m = endpoints.get((layer, n), {})
        for get, set_ in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
            k = mm(get())
            if k in m:
                set_(vec(m[k]))
            if n == "CORE_1V1" and layer == "F.Cu" and k == (119.175, 82.583096):
                set_(vec((119.175, 82.595)))
    assert len(deleted) == 1 and len(moved) == len(points) == 13
    after = tracks()
    assert sum(before.values()) == 4479 and sum(after.values()) == 4461
    for _, _, _, _, x, y, u, v in after - before:
        assert x == u or y == v or abs(x - u) == abs(y - v)
    assert (
        sum(1 for *_, x, y, u, v in after.elements() if x != u and y != v and abs(x - u) != abs(y - v))
        == 73
    )
    for *_, x, y, u, v in after:
        assert x == u or y == v or abs(abs(x - u) - abs(y - v)) <= 1
    assert not any(k[1].split("/")[-1] in HIGH_SPEED for k in (before - after) + (after - before))

    def groups(a):
        return Counter(k[1:4] for k in a.elements())

    assert not groups(after) - groups(before)
    assert sum((groups(before) - groups(after)).values()) == 18
    changes = dict(
        reference="E.1f",
        moves=sorted(moved, key=lambda v: v["from_mm"]),
        removed=deleted[0],
        new_segments=sum((after - before).values()),
        old_segments=sum((before - after).values()),
        nets=sorted({k[1] for k in (before - after)}),
    )
    lands.update(layout="E.1g", vias=sorted(old.values(), key=lambda v: v["before_mm"]), spacing=changes)
    return lands
