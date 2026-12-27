"""Recover CN10 conductors from CAM geometry, then compare against the A3 card."""

import csv
from collections import defaultdict
from stage_b1_14 import CARD
from xml.etree import ElementTree
from zipfile import ZipFile

import pcbnew as pcb
from check_a3_ntc_cam_connectivity import pieces, shape
from gerbonara.utils import MM
from shapely import Point, union_all

TP = {2: 1, 7: 2, 6: 3, 22: 4, 24: 5, 39: 6, 41: 7, 52: 8, 37: 12, 43: 13, 48: 14, 28: 15}
E1 = CARD.with_name("A3-NTC-RAMP-R4-P2E.zip")
GROUND = {4, 9, 15, 18, 21, 26, 27, 29, 34, 35, 40, 50}
OPTIONS = {37, 39, 41, 43}


def verify_contacts(board, plots, drills, folder):
    # Coordinates identify the probe sites. No X2 net, pad or component names
    # participate in polygon union, drill subtraction or barrel connectivity.
    holes = defaultdict(list)
    for key, drill in drills.items():
        for obj in drill.objects:
            o = obj.converted(MM)
            holes[key].append(Point(o.x, o.y).buffer(o.tool.diameter / 2, quad_segs=48))
    voids = union_all(holes["PTH"] + holes["NPTH"])
    labels = defaultdict(set)
    links = defaultdict(set)
    coords = {}
    for side, layer in [("F", pcb.F_Cu), ("B", pcb.B_Cu)]:
        copper = union_all([shape(o) for o in plots[side + "_Cu"].objects])
        islands = [p for p in pieces(copper.difference(voids)) if p.area > 1e-12]
        for i in range(len(islands)):
            labels[side, i] = set()
        for j, hole in enumerate(holes["PTH"]):
            (i,) = [
                i
                for i, region in enumerate(islands)
                if region.intersection(hole.boundary).length > 1e-5
            ]
            links["via", j].add((side, i))
            links[side, i].add(("via", j))
        for pad in board.GetPads():
            if pad.GetNumber() and pad.IsOnLayer(layer):
                x, y = (round(pcb.ToMM(v), 6) for v in pad.GetPosition())
                (i,) = [
                    i for i, region in enumerate(islands) if region.covers(Point(x, -y))
                ]
                ref = pad.GetParentFootprint().GetReference()
                key = f"{ref}.{pad.GetNumber()}"
                assert key not in coords
                coords[key] = (x, y)
                labels[side, i].add(key)
    groups = []
    seen = set()
    for island in labels:
        if island in seen:
            continue
        stack = [island]
        pads = set()
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(links[node])
                pads.update(labels.get(node, ()))
        assert pads, "Orphan conductor"
        groups.append(frozenset(pads))
    expected = [frozenset({f"J1.{n}" for n in GROUND} | {"TP9.1", "TP10.1", "TP11.1", "TP16.1"})]
    for n in sorted(set(range(1, 53)) - GROUND):
        expected.append(
            frozenset({f"J1.{n}"} | ({f"TP{TP[n]}.1"} if n in TP else set()))
        )
    assert len(coords) == 68 and len(groups) == 41 and set(groups) == set(expected)
    for signal, ground in [(2, 9), (4, 10), (8, 11), (15, 16)]:
        x, y = coords[f"TP{ground}.1"]
        assert coords[f"TP{signal}.1"] == (round(x + 2.54, 6), y)
    assert coords["TP14.1"] == (round(coords["TP11.1"][0] - 2.54, 6), coords["TP11.1"][1])
    assert len(holes["PTH"]) == 17 and len(holes["NPTH"]) == 2
    options = [coords[f"TP{TP[n]}.1"] for n in sorted(OPTIONS)]
    assert options == [(117.2, 106), (120.4, 106), (123.6, 106), (126.8, 106)]
    with ZipFile(CARD) as archive:
        xml = ElementTree.fromstring(archive.read("Checks/net.xml"))
    nets = {
        int(t.get("pin")): net.get("name").lstrip("/")
        for net in xml.findall("./nets/net")
        for t in net.findall('./node[@ref="J1"]')
    }
    assert set(nets) == set(range(1, 53))
    assert {n for n in nets if nets[n] == "GND"} == GROUND | {37, 43}
    assert {n for n in nets if nets[n] == "SLOT_3V3"} == {2, 24, 39, 41, 52}
    assert (nets[7], nets[22]) == ("CLKREQ_N", "PERST_N")
    with ZipFile(E1) as archive:
        e1 = ElementTree.fromstring(archive.read("Checks/net.xml"))
    new = {
        int(t.get("pin")): net.get("name").lstrip("/")
        for net in e1.findall("./nets/net")
        for t in net.findall('./node[@ref="J1"]')
    }
    assert nets[48].startswith("unconnected-") and new == {**nets, 48:"SLOT_1V5"}
    with (folder / "Contacts.csv").open("w", encoding="utf-8", newline="") as stream:
        rows = csv.writer(stream, lineterminator="\n")
        rows.writerow(
            [
                "CN10",
                "M1.2 conductor",
                "A3 P2E E.1 net",
                "A3 P2D D.2 net",
                "Akita option",
                "FRU",
                "unpowered check",
                "powered V",
                "scope or photo ID",
                "disposition",
            ]
        )
        for n in range(1, 53):
            (group,) = [g for g in groups if f"J1.{n}" in g]
            test = (
                " ".join(sorted(p.split(".")[0] for p in group if p.startswith("TP")))
                or "NC"
            )
            rows.writerow(
                [
                    n,
                    test,
                    "NC" if new[n].startswith("unconnected-") else new[n],
                    "NC" if nets[n].startswith("unconnected-") else nets[n],
                    "yes" if n in OPTIONS else "",
                    "",
                    "",
                    "",
                    "",
                    "",
                ]
            )
    return {
        "conductors": len(groups),
        "terminal_sites": len(coords),
        "barrels": len(holes["PTH"]),
        "option_order": sorted(OPTIONS),
        "option_pitch_mm": 3.2,
        "signal_return_pitch_mm": 2.54,
        "card_reference": CARD.name,
    }
