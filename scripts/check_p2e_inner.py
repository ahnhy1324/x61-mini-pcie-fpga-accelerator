"""Read E.1f X2 geometry and absolute Excellon XY for the inner isolation screen."""

import csv
import io
import json
from collections import defaultdict

from check_a3_ntc_cam_connectivity import LAYERS, Flash, GerberFile, Line, pieces, shape
from shapely import LineString, Point, STRtree, union_all


def inner(objects):
    # Infer region nets from touching plated flashes. Reject a missing label
    # or conflicting groups on the same inner copper island.
    solids = [shape(o) for o in objects]
    islands = list(pieces(union_all(solids)))
    index = STRtree(islands)
    labels = defaultdict(set)
    for o in objects:
        if isinstance(o, Flash):
            (g,) = index.query(Point(o.x, o.y), predicate="intersects")
            labels[g].add(o.attrs[".N"][0])
    assert len(labels) == len(islands) and all(len(names) == 1 for names in labels.values())
    for geom, o in zip(solids, objects, strict=True):
        if isinstance(o, Line):
            axis = LineString(((o.x1, o.y1), (o.x2, o.y2)))
            yield o.attrs[".N"][0], axis, o.aperture.diameter / 2
        elif isinstance(o, Flash):
            if hasattr(o.aperture, "diameter"):
                yield o.attrs[".N"][0], Point(o.x, o.y), o.aperture.diameter / 2
            else:
                # Four J3 plated slots on every inner layer.
                w, h = o.aperture.w, o.aperture.h
                dx, dy = max(w - h, 0) / 2, max(h - w, 0) / 2
                yield (
                    o.attrs[".N"][0],
                    LineString(((o.x - dx, o.y - dy), (o.x + dx, o.y + dy))),
                    min(w, h) / 2,
                )
        else:
            for poly in pieces(geom):
                (g,) = index.query(poly.representative_point(), predicate="intersects")
                yield next(iter(labels[g])), poly, 0


def inspect(files):
    rows = json.loads(files["Checks/Drill-screen.json"])["records"]
    best = [None for r in rows]
    for ly in LAYERS[1:-1]:
        objs = GerberFile.from_string(files[f"CAM/x61_accel-{ly}_Cu.gbr"].decode("ascii")).objects
        copper = list(inner(objs))
        tree = STRtree([axis for _, axis, _ in copper])
        max_radius = max(r for _, _, r in copper)
        for i, row in enumerate(rows):
            x, y = row["drill_mm"]
            p = Point(x, -y)
            # Increase the search radius until the best boundary distance
            # proves that all unexplored centerlines are too far away.
            for distance in (0.6, 1.5, 4, 60):
                found = []
                for j in tree.query(p, predicate="dwithin", distance=distance + max_radius):
                    name, axis, r = copper[j]
                    if name != row["net"]:
                        found.append((p.distance(axis) - r, ly, name))
                if found and min(found)[0] <= distance:
                    break
            else:
                raise ValueError((ly, row))
            d, _, name = min(found)
            candidate = (d - row["hole_mm"] / 2, ly, name)
            if best[i] is None or candidate < best[i]:
                best[i] = candidate
    assert len(rows) == 645
    worst = min(b[0] for b in best)
    assert worst >= 0.2286, worst
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        ["net", "CAM X mm", "CAM Y mm", "design hole mm", "Type VII", "nearest inner", "foreign net"]
        + [f"gap +{d}um (mm)" for d in (0, 32, 40, 50)]
    )
    for (gap, ly, other), r in sorted(zip(best, rows, strict=True), key=lambda a: a[0]):
        x, y = r["drill_mm"]
        writer.writerow(
            [r["net"], x, -y, r["hole_mm"], r["filled"], ly, other]
            + [f"{gap - t / 2000:.8f}" for t in (0, 32, 40, 50)]
        )
    files["Checks/P2E-inner.csv"] = stream.getvalue().encode()
    return best
