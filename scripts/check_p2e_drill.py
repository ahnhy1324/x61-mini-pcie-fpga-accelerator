"""Cross-check all P2E plated vias using Gerber land flashes and actual Excellon centers."""

import csv
import io
import json
import math
from collections import Counter
from itertools import combinations

from check_a3_ntc_cam_connectivity import LAYERS, Flash, GerberFile, drill_data
from check_p2e_planes import net


def check(files):
    class Reader:
        def read(self, k):
            return files[k]

    lands = json.loads(files["Checks/Lands.json"])
    edits = {tuple(r["after_mm"]): r for r in lands["vias"]}
    holes = [g for g, pth in drill_data(Reader()) if pth]
    assert len(holes) == 649
    drill = {}
    for g in holes:
        x, y = g.centroid.coords[0]
        x0, y0, x1, y1 = g.bounds
        if abs(x1 - x0 - y1 + y0) < 1e-6 and x1 - x0 < 0.25:
            key = (round(x, 3), round(-y, 3))
            assert key not in drill
            drill[key] = round(x1 - x0, 6)
    assert len(drill) == 645
    positions = {}
    for layer in LAYERS:
        obs = GerberFile.from_string(files["CAM/x61_accel-" + layer + "_Cu.gbr"].decode("ascii")).objects
        for o in obs:
            if not isinstance(o, Flash) or dict(o.aperture.attrs or ()).get(".AperFunction") != ("ViaPad",):
                continue
            p = round(o.x, 6), round(-o.y, 6)
            name = net(o)
            item = positions.setdefault(p, dict(net=name, od={}))
            assert name == item["net"] and layer not in item["od"]
            item["od"][layer] = round(o.aperture.diameter, 6)
    assert len(positions) == 645
    previous = {}
    current = {}
    data = list(csv.DictReader(io.StringIO(files["Checks/RAMP-vias.csv"].decode())))
    groups = Counter()
    for r in data:
        p = float(r["CAD x mm"]), float(r["CAD y mm"])
        h = float(r["CAM x mm"]), -float(r["CAM y mm"])
        assert h in drill and h not in current and math.dist(p, h) < 0.00071
        od = positions[p]["od"]
        assert list(od) == LAYERS and all(od[k] == float(r[k + ".Cu land mm"]) for k in LAYERS)
        assert drill[h] == float(r["design d mm"])
        assert positions[p]["net"] == r["net"].split("/")[-1]
        edit = edits.pop(p, None)
        if edit:
            assert edit["net"] == r["net"] and edit["hole_mm"] == drill[h]
            assert edit["new_od_mm"] == list(od.values())
            assert all(
                new >= old for old, new in zip(edit["previous_od_mm"], edit["new_od_mm"], strict=True)
            )
            groups["moved" if edit["before_mm"] != edit["after_mm"] else "land_only"] += 1
        else:
            groups["unchanged"] += 1
        current[h] = (drill[h], p, r["net"])
        prev = tuple(edit["before_mm"]) if edit else p
        diameter = drill[h]
        smallest = min(od.values())
        for t in (32, 40, 50):
            expected = (smallest - diameter) / 2 - math.dist(p, h) - t / 2000
            assert abs(expected - float(r[f"ring + {t}um"])) < 1e-8
        prior = min(edit["previous_od_mm"]) if edit else smallest
        previous[prev] = dict(
            net=r["net"],
            before_mm=prev,
            after_mm=p,
            drill_mm=h,
            hole_mm=diameter,
            prior_min_mm=prior,
            min_mm=smallest,
            filled=r["Type VII"] == "True",
        )
    assert not edits and current.keys() == drill.keys() and len(previous) == 645
    assert groups == dict(moved=107, land_only=334, unchanged=204)

    # Keep every pair that could cross 11 mil at the largest two perturbations.
    near = []
    for a, b in combinations(current, 2):
        gap = 1000 * math.dist(a, b) - 500 * (current[a][0] + current[b][0])
        if gap <= 279.4 + 50 + 50 + 1e-8:
            near.append(
                dict(
                    positions_mm=[a, b],
                    nets=[current[a][2], current[b][2]],
                    nominal_um=round(gap, 5),
                    tool_gap_um={str(t): round(gap - t, 5) for t in (32, 40, 50)},
                )
            )
    near.sort(key=lambda p: p["nominal_um"])
    pair = near[0]
    assert pair["tool_gap_um"]["50"] >= 279.4
    out = dict(
        layout=lands["layout"],
        baseline=lands["baseline"],
        counts=groups,
        pairs=math.comb(645, 2),
        closest=pair,
        close_pairs=near,
        separation_loss_um=[0, 5, 10, 15, 20, 25, 50],
        via_flashes=sum(len(v["od"]) for v in positions.values()),
        note="XY KiCad mm. Correct both tool diameters equally. Subtract the relative approach of the two centers once per pair. Listed gaps precede that reduction. All pairs within 379.4 um are included. See Checks/RAMP-vias.csv for per-layer data.",
        records=list(previous.values()),
    )
    files["Checks/Drill-screen.json"] = (json.dumps(out, indent=1, allow_nan=False) + "\n").encode()
    return out
