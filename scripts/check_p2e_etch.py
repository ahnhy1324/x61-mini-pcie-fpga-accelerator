"""Flag long, narrow slots left between parallel tracks on the same net in X2."""

import json
import math
from collections import defaultdict

from check_a3_ntc_cam_connectivity import LAYERS, GerberFile, Line, pieces, shape
from check_p2e_planes import net
from shapely import Polygon, STRtree, union_all


def screen(z):
    """Use projected overlap and equivalent open length, not DRC on different nets.
    Subtract pads, pours and bridges from each candidate gap.
    Return (layer,net,x,y,width_um,uncovered_area_divided_by_width_mm).
    """
    hits = []
    for layer in LAYERS:
        objects = GerberFile.from_string(z.read(f"CAM/x61_accel-{layer}_Cu.gbr").decode()).objects
        copper = [shape(o) for o in objects]
        tree = STRtree(copper)
        groups = defaultdict(list)
        for o in objects:
            if not isinstance(o, Line) or not net(o):
                continue
            dx, dy = o.x2 - o.x1, o.y2 - o.y1
            if math.hypot(dx, dy) < 0.15:
                continue
            angle = round(math.atan2(dy, dx) * 4 / math.pi) % 4
            u, v = math.cos(angle * math.pi / 4), math.sin(angle * math.pi / 4)
            assert abs(dx * v - dy * u) < 0.00001
            lo, hi = sorted((o.x1 * u + o.y1 * v, o.x2 * u + o.y2 * v))
            b = o.y1 * u - o.x1 * v
            groups[net(o), angle].append((b, o.aperture.diameter / 2, lo, hi))
        for (name, angle), group in groups.items():
            u, v = math.cos(angle * math.pi / 4), math.sin(angle * math.pi / 4)

            def xy(a, b):
                return (a * u - b * v, a * v + b * u)

            group.sort()
            for i, (b, r, x1, x2) in enumerate(group):
                for c, t, y1, y2 in group[i + 1 :]:
                    lower, upper = b + r, c - t
                    w = upper - lower
                    start, end = max(x1, y1), min(x2, y2)
                    if w <= 0.000001 or w >= 0.1016 - 1e-8 or end - start < 0.15 - 1e-8:
                        continue
                    strip = Polygon(
                        [xy(a, d) for a, d in ((start, lower), (end, lower), (end, upper), (start, upper))]
                    )
                    solid = union_all([copper[j] for j in tree.query(strip)])
                    void = strip.difference(solid)
                    if void.area / w > 0.15 - 1e-8:
                        p = void.representative_point()
                        hits.append(
                            (
                                layer,
                                name,
                                round(p.x, 4),
                                round(-p.y, 4),
                                round(w * 1e3, 2),
                                round(void.area / w, 4),
                            )
                        )
    return hits


def inspect(files):
    class Reader:
        def read(self, k):
            return files[k]

    channels = screen(Reader())
    cavities = []
    checked = {}
    for layer in LAYERS:
        obs = GerberFile.from_string(files[f"CAM/x61_accel-{layer}_Cu.gbr"].decode()).objects
        merged = union_all([shape(o) for o in obs])
        count = 0
        for g in pieces(merged):
            for r in g.interiors:
                p = Polygon(r)
                if p.area <= 1e-8:
                    continue
                count += 1
                if p.buffer(-0.05079).is_empty:
                    cavities.append(
                        (layer, round(p.centroid.x, 4), round(-p.centroid.y, 4), round(p.area, 8))
                    )
        checked[layer] = count
    result = dict(
        layout="E.1g",
        layer_holes_before_drilling=checked,
        method="Positive X2 copper before drilling, XY KiCad mm. Check individual same-net parallel segments with gap < 0.1016 mm and remaining gap area / width >= 0.15 mm. Check enclosed voids > 1e-8 mm2 that vanish under 0.05079 mm inward offset. Process review still required for open tips, cap plating and etch tolerance.",
        narrow_parallel_gaps=channels,
        small_enclosed_voids=cavities,
    )
    files["Checks/Etch.json"] = (json.dumps(result, indent=2) + "\n").encode()
    return result
