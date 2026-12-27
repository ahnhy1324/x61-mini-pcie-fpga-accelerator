"""Recover electrical groups from A3 NTC Gerber copper and Excellon only.

Use IPC-D-356 contact coordinates as probes. No KiCad board, X2 net
attributes or logical net names participate in joining copper.
"""

import csv
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

from check_a3_bare_board_test import IPC_UNIT_MM, Record, aperture_shape
from gerbonara import GerberFile
from gerbonara.excellon import ExcellonFile
from gerbonara.graphic_objects import Flash, Line, Region
from gerbonara.utils import MM
from shapely import LineString, Point, Polygon, STRtree, union_all

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "review/a3-ntc-push-pull"
LAYERS = ["F", *(f"In{i}" for i in range(1, 7)), "B"]


def drill_data(files, stem="x61_accel"):
    holes = []
    for label in ("PTH", "NPTH"):
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", ".*G90.*header statement found", SyntaxWarning)
            drill = ExcellonFile.from_string(files.read(f"CAM/{stem}-{label}.drl").decode("ascii"))
        for ob in drill.objects:
            obj = ob.converted(MM)
            if isinstance(obj, Flash):
                center = Point(obj.x, obj.y)
            else:
                assert isinstance(obj, Line)
                center = LineString(((obj.x1, obj.y1), (obj.x2, obj.y2)))
            holes.append((center.buffer(obj.tool.diameter / 2, quad_segs=48), label == "PTH"))
    return holes


def shape(o):
    assert o.polarity_dark and o.unit == MM
    if isinstance(o, Flash):
        return aperture_shape(o)
    if isinstance(o, Line):
        return LineString(((o.x1, o.y1), (o.x2, o.y2))).buffer(o.aperture.diameter / 2, quad_segs=48)
    assert isinstance(o, Region) and not any(o.arc_centers)
    return Polygon(o.outline).buffer(0)


def pieces(g):
    if not g.is_empty:
        if isinstance(g, Polygon):
            yield g
        else:
            for item in g.geoms:
                yield from pieces(item)


def recover(files, exercise=False, *, stem="x61_accel", layers=LAYERS, mutate=None):
    holes = drill_data(files, stem)
    drills = STRtree([h for h, _ in holes])
    centers = STRtree([h.centroid for h, _ in holes])
    # A separate node for each plated barrel. A nonplated bore only removes copper.
    parents = {i: i for i, (_, plated) in enumerate(holes) if plated}

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    def join(i, j):
        x, y = root(i), root(j)
        if x != y:
            parents[max(x, y)] = min(x, y)

    faces = {}
    touches = defaultdict(set)
    counts = {}
    start = len(holes)
    for layer in layers:
        plot = GerberFile.from_string(files.read(f"CAM/{stem}-{layer}_Cu.gbr").decode("ascii"))
        drawn = [shape(o) for o in plot.objects]
        if mutate is not None:
            mutate(layer, plot.objects, drawn)
        if exercise and layer == "B":
            # Deliberately remove one link of USB_TDO_1V8, and short the two TCK
            # legs of U16 with synthetic copper. Only mutate in-memory polygons.
            (cut,) = [
                i
                for i, o in enumerate(plot.objects)
                if isinstance(o, Line)
                and {(o.x1, o.y1), (o.x2, o.y2)} == {(123.96, -88.50), (124.25, -88.79)}
            ]
            drawn.pop(cut)
            pads = {
                o.attrs[".P"][1]: (o.x, o.y)
                for o in plot.objects
                if isinstance(o, Flash) and o.attrs.get(".P", ("",))[0] == "U16"
            }
            drawn.append(LineString([pads["16"], pads["2"]]).buffer(0.05))
        # Drill after merging positive images, including overlapping flashes, fills and tracks.
        merged = union_all(drawn)
        groups = []
        for g in pieces(merged):
            hits = drills.query(g, predicate="intersects")
            solid = g.difference(union_all([holes[i][0] for i in hits])) if len(hits) else g
            groups.extend(p for p in pieces(solid) if p.area > 1e-12)
        counts[layer] = len(groups)
        nodes = STRtree(groups)
        for j, g in enumerate(groups):
            parents[start + j] = start + j
            # A shared drilled wall must have nonzero length, not a near miss.
            for i in drills.query(g, predicate="intersects"):
                if holes[i][1] and g.intersection(holes[i][0].boundary).length > 1e-5:
                    join(int(i), start + j)
                    touches[int(i)].add(layer)
        if layer in ("F", "B"):
            faces[layer] = (start, nodes)
        start += len(groups)
    pins = []
    over_drills = []
    identified = set()
    max_error = [0.0, 0.0]
    filled = (
        set()
        if "CAM/A3-via-in-pad.csv" not in files.namelist()
        else {
            (float(r["CAM X mm"]), float(r["CAM Y mm"]))
            for r in csv.DictReader(files.read("CAM/A3-via-in-pad.csv").decode("utf-8-sig").splitlines())
            if r["operation"] == "IPC-4761 Type VII"
        }
    )

    def capped(i):
        pos = holes[i][0].centroid
        return any(abs(pos.x - x) <= 0.000501 and abs(pos.y - y) <= 0.000501 for x, y in filled)

    (ipc,) = [k for k in files.namelist() if k.startswith("CAM/") and k.endswith(".ipc")]
    for line in files.read(ipc).decode("ascii").splitlines():
        if line[:3] not in ("317", "327", "367"):
            continue
        rec = Record(line)
        at = Point(*(v * IPC_UNIT_MM for v in rec.xy))
        if line[:3] == "327":
            off, tree = faces[{"01": "F", f"{len(layers):02d}": "B"}[line[39:41]]]
            candidates = [off + int(j) for j in tree.query(at, predicate="intersects")]
            if not candidates:
                # A via can be under an IPC pad center. Only attribute a center in a
                # drilled void to an actual plated barrel at that point.
                (i,) = drills.query(at, predicate="intersects")
                assert holes[i][1]
                candidates = [int(i)]
                over_drills.append((line[39:41], ".".join(rec.ref_pin), capped(i), line[72]))
            (node,) = candidates
        else:
            # Independent half-step rounding on each axis of both IPC and Excellon grids.
            limit = (IPC_UNIT_MM + 0.001) / 2 + 1e-8
            (i,) = [
                int(j)
                for j in centers.query(at, predicate="dwithin", distance=limit * 2**0.5)
                if max(abs(a - b) for a, b in zip(at.coords[0], holes[j][0].centroid.coords[0])) <= limit
            ]
            assert i not in identified
            identified.add(i)
            for axis, (a, b) in enumerate(zip(at.coords[0], holes[i][0].centroid.coords[0])):
                max_error[axis] = max(max_error[axis], abs(a - b))
            assert (
                abs(
                    int(line[33:37]) * IPC_UNIT_MM - 2 * holes[i][0].centroid.distance(holes[i][0].boundary)
                )
                < 0.002
            )
            assert holes[i][1] == (line[:3] == "317")
            if line[:3] == "367":
                continue
            node = int(i)
        pins.append((rec, root(node)))
    assert len(identified) == len(holes)
    labels = {root(i) for i in parents}
    return pins, {
        "max_ipc_drill_offset_xy_mm": [round(v, 7) for v in max_error],
        "pads_over_bores": over_drills,
        "conductors": len(labels),
        "unprobed_islands": len(labels - {node for _, node in pins}),
        "islands_per_layer": counts,
        "plated_drills": sum(t for g, t in holes),
        "npth": sum(not t for g, t in holes),
        "barrel_contacts": dict(sorted(Counter(len(sides) for sides in touches.values()).items())),
    }


def faults(pins):
    by_net = defaultdict(set)
    by_group = defaultdict(set)
    for rec, node in pins:
        by_net[rec.alias].add(node)
        by_group[node].add(rec.alias)
    return (
        {k: sorted(v) for k, v in by_net.items() if len(v) > 1},
        {k: sorted(v) for k, v in by_group.items() if len(v) > 1},
    )


def verify(archive, *, exercise=False):
    with ZipFile(archive) as files:
        pins, stats = recover(files)
        opens, shorts = faults(pins)
        assert not opens and not shorts, (opens, shorts)
        assert not stats["unprobed_islands"]
        assert stats["barrel_contacts"] == {8: stats["plated_drills"]}
        assert stats["npth"] == 2
        extra = "FTDI" in archive.name
        assert len(pins) == (1990 if extra else 1985)
        assert stats["plated_drills"] == (662 if extra else 661)
        assert len(stats["pads_over_bores"]) == 78
        assert all(p[2] for p in stats["pads_over_bores"])
        aliases = {r.alias: node for r, node in pins}
        assert len(aliases) == stats["conductors"] == 422
        # Separately check the labels used on the two sides of U16 and the USB port.
        checks = [
            ["J2_" + name, "JTAG_" + name + ("_MUX" if name == "TDO" else ""), "USB_" + name + "_1V8"]
            for name in ("TCK", "TMS", "TDI", "TDO")
        ]
        checks.append(["USB_VBUS_5V", "USB_DM", "USB_DM_PORT", "USB_DP", "USB_DP_PORT"])
        for row in checks:
            assert len({aliases[k] for k in row}) == len(row)
        stats.update(ipc_contacts=len(pins), opens=0, shorts=0, separate_conductors=checks)
        # A contact here describes connectivity only, not needle access through mask.
        stats["pads_over_bores"] = [
            {"layer": {"01": "F", "08": "B"}[side], "pad": pad, "type_vii": fill, "ipc_mask": mask}
            for side, pad, fill, mask in stats["pads_over_bores"]
        ]
        if exercise:
            failed, _ = recover(files, exercise=True)
            opens, shorts = faults(failed)
            assert set(opens) == {"USB_TDO_1V8"} and len(opens["USB_TDO_1V8"]) == 2
            assert list(shorts.values()) == [sorted(checks[0])]
            stats["synthetic_faults_detected"] = {"split": sorted(opens), "merged": list(shorts.values())}
    return stats


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require Python assertions")
    output = {}
    for suffix in ("FIRST-ARTICLE-RFQ", "330PF-TIMING-TRIAL", "FTDI-BYPASS-ENGINEERING"):
        path = PACKAGES / f"A3-NTC-{suffix}.zip"
        report = verify(path, exercise=suffix == "FIRST-ARTICLE-RFQ")
        output[path.name] = report
        print(
            path.name,
            report["conductors"],
            "groups,",
            report["ipc_contacts"],
            "contacts,",
            len(report["pads_over_bores"]),
            "pad centers over capped vias",
            flush=True,
        )
    (ROOT / "docs/data/a3-ntc-cam-connectivity.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
