"""Apply the reviewed E.1g -> E.1h coordinates. All dimensions in the tables are mm."""

import csv
from pathlib import Path

import pcbnew as pcb
from check_a3_ntc_routes import HIGH_SPEED
from p2e_spacing import mm, vec


def table(name):
    with Path(__file__).with_name("p2e_annular_" + name + ".csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def apply(b, lands):
    assert lands["layout"] == "E.1g"
    move = {
        (r["net"], float(r["x"]), float(r["y"])): (float(r["to_x"]), float(r["to_y"]))
        for r in table("vias")
    }
    assert len(move) == 238
    changes = {}
    nets = set()

    def endpoints(row, prefix):
        return tuple(tuple(float(row[prefix + axis + i]) for axis in "xy") for i in "12")

    for r in table("tracks"):
        n = r["net"]
        assert n.split("/")[-1] not in HIGH_SPEED
        nets.add(n)
        dest = endpoints(r, "to_") if r["to_x1"] else None
        if dest:
            a, d = [vec(p) for p in dest]
            assert a != d and (a.x == d.x or a.y == d.y or abs(a.x - d.x) == abs(a.y - d.y))
        key = n, b.GetLayerID(r["layer"]), round(float(r["width_mm"]) * 1e6)
        if not r["x1"]:
            # U2 pin 8. Bring the ground via off the pad.
            assert key == ("GND", pcb.B_Cu, 180000) and dest == ((125.55, 111.275), (125.95, 111.275))
            g = pcb.PCB_TRACK(b)
            g.SetNet(b.FindNet(n))
            g.SetLayer(key[1])
            g.SetWidth(key[2])
            g.SetStart(vec(dest[0]))
            g.SetEnd(vec(dest[1]))
            b.Add(g)
        else:
            changes[key + endpoints(r, "")] = dest
    assert len(nets) == 23 and len(changes) == 113 and sum(v is not None for v in changes.values()) == 109
    layers = list(b.GetEnabledLayers().CuStack())
    assert len(layers) == 8
    moves = []
    vias = []
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        a = mm(t.GetStart())
        if t.Type() == pcb.PCB_VIA_T:
            hole = t.GetDrillValue()
            old = [t.GetWidth(l) for l in layers]
            new = [max(d, hole + 256000) for d in old]
            if (n, *a) in move:
                assert n.split("/")[-1] not in HIGH_SPEED
                to = move.pop((n, *a))
                t.SetPosition(vec(to))
                moves.append(dict(net=n, from_mm=a, to_mm=to, bore_mm=hole / 1e6))
            for l, d in zip(layers, new):
                t.SetWidth(l, d)
            vias.append(
                dict(
                    net=n,
                    hole_mm=hole / 1e6,
                    before_mm=a,
                    after_mm=mm(t.GetPosition()),
                    previous_od_mm=[d / 1e6 for d in old],
                    new_od_mm=[d / 1e6 for d in new],
                )
            )
            continue
        key = n, t.GetLayer(), t.GetWidth(), a, mm(t.GetEnd())
        if key in changes:
            target = changes.pop(key)
            if target:
                t.SetStart(vec(target[0]))
                t.SetEnd(vec(target[1]))
            else:
                b.Delete(t)
    assert not move and not changes and len(vias) == 644, (move, changes, len(vias))
    planes = set()
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetLayer() in (pcb.In1_Cu, pcb.In6_Cu):
            assert z.GetLocalClearance() == 136000
            z.SetLocalClearance(129500)
            planes.add(z.GetLayer())
    assert len(planes) == 2
    return dict(
        layout="E.1h",
        baseline="E.1g",
        vias=sorted(vias, key=lambda r: r["before_mm"]),
        spacing=dict(
            reference="E.1g",
            moves=sorted(moves, key=lambda r: r["from_mm"]),
            old_segments=113,
            new_segments=110,
            nets=sorted(nets),
        ),
    )
