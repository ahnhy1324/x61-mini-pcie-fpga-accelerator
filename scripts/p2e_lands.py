"""E.1e land dimensions for the 8-layer P2E switched-slot card."""

import csv
import math
from collections import Counter
from pathlib import Path

import pcbnew as pcb
from audit_card_environment import xy
from check_a3_ntc_routes import HIGH_SPEED
from route_card_a3 import track_key


def clearance_paths(b):
    """Preserve widths and angles. The two changes on USB_TDI end on its original via."""

    def nudge(layer, net, pts):
        count = 0
        for t in b.GetTracks():
            if (
                t.Type() != pcb.PCB_TRACE_T
                or t.GetNetname() != net
                or b.GetLayerName(t.GetLayer()) != layer + ".Cu"
            ):
                continue
            for src, dst in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
                key = tuple(round(x, 5) for x in xy(src()))
                if key in pts:
                    dst(pcb.VECTOR2I(*(round(x * 1e6) for x in pts[key])))
                    count += 1
        assert count == len(pts) * 2, (layer, net, count)

    nudge("In3", "USB_EECLK", {(116.435, 91.25): (116.46, 91.25), (116.985, 91.8): (117.01, 91.8)})
    nudge(
        "In5",
        "USB_EECS",
        {
            (121.25, 77.125): (121.26, 77.115),
            (121.85, 77.125): (121.85, 77.115),
            (123.765, 75.21): (123.755, 75.21),
        },
    )
    nudge("In5", "J2_TCK", {(126.18, 108.28): (126.1755, 108.2755), (126.18, 115.12): (126.1755, 115.1245)})
    nudge("In4", "USB_JTAG_ARM", {(128.15, 86.7): (128.165, 86.685), (128.15, 83.9): (128.165, 83.885)})
    nudge("In2", "USB_TDI_1V8_SRC", {(126.5, 98.85): (126.485, 98.835)})
    for t in b.GetTracks():
        if (
            t.Type() == pcb.PCB_TRACE_T
            and t.GetNetname() == "USB_TDI_1V8_SRC"
            and t.GetLayer() == pcb.In2_Cu
        ):
            for get, set_ in [(t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)]:
                if xy(get()) == (126.5, 101.9):
                    set_(pcb.VECTOR2I(126485000, 101900000))
    nudge("In5", "USB_CC_HIGH_N", {(116.6, 81.35): (116.59, 81.36), (116.6, 81.9): (116.59, 81.91)})
    nudge("In5", "JTAG_TMS", {(112.025, 104.8): (112.035, 104.79), (112.745, 104.8): (112.755, 104.79)})
    nudge("In4", "USB_PWREN_N", {(127.37, 78.145): (127.38, 78.155), (127.37, 78.233): (127.38, 78.243)})
    nudge("F", "AUX_GROUP_OK", {(123.815, 106.035): (123.82, 106.04), (123.815, 108.035): (123.82, 108.03)})
    nudge("F", "USB_JTAG_SELECT", {(123.4, 115.6): (123.39, 115.59), (123.15, 115.6): (123.14, 115.59)})
    nudge("In2", "AUX_2V5", {(118.3, 98.56): (118.31, 98.57), (118.3, 99.96): (118.31, 99.95)})
    nudge("In1", "GND", {(113.53, 102.4): (113.525, 102.395), (115.2, 102.4): (115.195, 102.395)})
    nudge("In2", "J2_TDO", {(121.4, 103.4): (121.39, 103.41), (121.4, 104.2): (121.39, 104.19)})
    nudge(
        "In2",
        "J2_TDI",
        {
            (122.2, 94.1): (122.21, 94.09),
            (122.2, 105.9): (122.21, 105.9),
            (122.2, 106.85): (122.21, 106.84),
        },
    )
    nudge("In2", "JTAG_TCK", {(124.4, 85.1): (124.39, 85.11), (124.4, 86.14167): (124.39, 86.131667)})
    nudge("In2", "PG_CORE", {(125.2, 84.5): (125.21, 84.51), (125.2, 85.45): (125.21, 85.44)})


def reinforce(b):
    layers = list(b.GetEnabledLayers().CuStack())
    assert len(layers) == 8
    before = Counter(track_key(t) for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T)
    clearance_paths(b)
    after = Counter(track_key(t) for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T)

    def by_net(data):
        return Counter(key[1:4] for key in data.elements())

    assert by_net(before) == by_net(after)
    assert len({k[1] for k in (after - before)}) == 16
    assert not any(k[1].split("/")[-1] in HIGH_SPEED for k in (before - after))
    with Path(__file__).with_name("p2e_via_positions.csv").open(encoding="utf8", newline="") as f:
        targets = {(float(r["x_mm"]), float(r["y_mm"])): r for r in csv.DictReader(f)}
    assert len(targets) == 107
    modified = []
    for via in b.GetTracks():
        if via.Type() != pcb.PCB_VIA_T:
            continue
        at = xy(via.GetPosition())
        old = [via.GetWidth(l) for l in layers]
        bore = via.GetDrillValue()
        assert bore in (150000, 200000)
        diameters = [max(d, bore + 245000) for d in old]
        if old == diameters:
            continue
        assert via.GetNetname().split("/")[-1] not in HIGH_SPEED
        if len(set(diameters)) > 1:
            via.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for layer, d in zip(layers, diameters, strict=True):
            via.SetWidth(layer, d)
        if at in targets:
            row = targets.pop(at)
            assert via.GetNetname() == row["net"]
            dest = float(row["to_x_mm"]), float(row["to_y_mm"])
            assert 0 < math.dist(at, dest) < 0.016
            via.SetPosition(pcb.VECTOR2I(*(round(v * 1e6) for v in dest)))
        modified.append(
            dict(
                net=via.GetNetname(),
                before_mm=at,
                after_mm=xy(via.GetPosition()),
                hole_mm=bore / 1e6,
                previous_od_mm=[d / 1e6 for d in old],
                new_od_mm=[d / 1e6 for d in diameters],
            )
        )
    assert not targets and len(modified) == 441
    count = 0
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        if z.GetNetname() == "GND" and z.GetLayer() in (pcb.In1_Cu, pcb.In6_Cu):
            assert z.GetLocalClearance() == 140000
            z.SetLocalClearance(136000)
            count += 1
        if z.GetNetname() == "IO_1V8" and z.GetLayer() == pcb.In4_Cu:
            assert z.GetMinThickness() == 100000
            z.SetMinThickness(110000)
            count += 1
    assert count == 3
    return dict(
        layout="E.1e",
        baseline="E.1d",
        changed_traces=sum((after - before).values()),
        trace_nets=sorted({t[1] for t in (after - before)}),
        vias=sorted(modified, key=lambda r: r["before_mm"]),
    )
