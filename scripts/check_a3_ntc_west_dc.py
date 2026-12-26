"""Read-only 2-D linear FEM of actual saved copper polygons + serial via barrels.

Use the calculated DC drops for comparisons before physical validation.
Actual polygon union avoids parallel counting of tracks already inside planes.
All pads/annuli are ideal equipotential contacts. No package/bondwire is modeled.
"""

import itertools
import math
from collections import defaultdict

import numpy as np
import pcbnew as p
import shapely
from audit_card_environment import drill_geometry, polyset
from pcb_drill_geometry import has_drilled_hole
from pcb_pdn_trace_network import RHO, pad_layer, stack
from pcb_supply_connectivity import _conductor
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree


def barrel_key(q):
    return (
        ("via", q.m_Uuid.AsString())
        if q.Type() == p.PCB_VIA_T
        else ("pad", q.GetParentFootprint().GetReference(), q.GetNumber(), q.m_Uuid.AsString())
    )


def barrel_area(q, wall=0.000016):
    if q.Type() == p.PCB_VIA_T:
        dx = dy = p.ToMM(p.Cast_to_PCB_VIA(q).GetDrillValue()) * 0.001
    else:
        dx, dy = (p.ToMM(v) * 0.001 for v in q.GetDrillSize())
    # Plated oblong as well as round holes: perimeter*t + pi*t^2.
    return (math.pi * min(dx, dy) + 2 * abs(dx - dy)) * wall + math.pi * wall * wall


def geometries(board, net):
    layers = [l for l in board.GetEnabledLayers().Seq() if p.IsCopperLayer(l)]
    items = [q for q in [*board.GetPads(), *board.GetTracks()] if q.GetNetname() == net]
    result = {}
    ports = {}
    vias = []
    for l in layers:
        shapes = [_conductor(q, l) for q in items if q.IsOnLayer(l)]
        for zone in board.Zones():
            if zone.GetNetname() == net and zone.IsOnLayer(l) and not zone.GetIsRuleArea():
                shapes.append(polyset(zone.GetFilledPolysList(l)))
        if shapes:
            # Cut out the physical bore even where a track centerline runs into it.
            holes = [d for q in items if q.IsOnLayer(l) and not (d := drill_geometry(q)).is_empty]
            result[l] = unary_union(shapes).difference(unary_union(holes))
    for q in items:
        if q.Type() == p.PCB_PAD_T:
            # A Kelvin net tie is a logical bridge, not an equipotential SMT terminal.
            # Its positive copper stays in the mesh. NT1.1 lies within a filled via.
            if q.GetParentFootprint().GetReference().startswith("NT"):
                continue
            l = pad_layer(q)
            key = barrel_key(q)
            if has_drilled_hole(q) and q.GetAttribute() != p.PAD_ATTRIB_NPTH:
                ports[key] = {l: _conductor(q, l) for l in layers if q.IsOnLayer(l)}
                vias.append(q)
            else:
                ports[key] = {l: _conductor(q, l)}
        elif q.Type() == p.PCB_VIA_T:
            v = p.Cast_to_PCB_VIA(q)
            assert v.GetViaType() == p.VIATYPE_THROUGH
            uid = v.m_Uuid.AsString()
            ports[("via", uid)] = {l: _conductor(v, l) for l in layers if v.IsOnLayer(l)}
            vias.append(v)
    return result, ports, vias


def mesh(geometry, contact_shapes, max_area):
    triangles = list(shapely.constrained_delaunay_triangles(geometry).geoms)
    # Add real contacts inside otherwise coarsely triangulated sheet interiors.
    tree = STRtree(triangles)
    extra = defaultdict(list)
    for shape in contact_shapes:
        point = shape.intersection(geometry).representative_point()
        hits = list(tree.query(point, predicate="intersects"))
        assert hits, ("Contact missing from exact copper triangulation", point.wkt)
        for hit in hits:
            extra[int(hit)].append(point)
    out = []
    for i, t in enumerate(triangles):
        if i not in extra:
            out.append(t)
            continue
        coords = list(t.exterior.coords)[:3] + [(q.x, q.y) for q in extra[i]]
        out.extend(shapely.delaunay_triangles(MultiPoint(coords)).geoms)
    # Conforming adaptive shared-edge bisection: both triangles touching a long
    # edge receive its same midpoint. Unlike centroid-only refinement this adds
    # edge DOFs and supports an h-convergence comparison of the P1 sheet model.
    h = math.sqrt(2 * max_area)
    out = [list(t.exterior.coords)[:3] for t in out]
    for _ in range(14):
        nexts = []
        count = 0
        for v in out:
            mids = {
                i: ((v[i][0] + v[(i + 1) % 3][0]) / 2, (v[i][1] + v[(i + 1) % 3][1]) / 2)
                for i in range(3)
                if math.dist(v[i], v[(i + 1) % 3]) > h * (1 + 1e-9)
            }
            if not mids:
                nexts.append(v)
                continue
            count += 1
            if len(mids) == 1:
                i = next(iter(mids))
                a, b, c = v[i], v[(i + 1) % 3], v[(i + 2) % 3]
                m = mids[i]
                nexts.extend([[a, m, c], [m, b, c]])
            elif len(mids) == 3:
                a, b, c = v
                ab, bc, ca = mids[0], mids[1], mids[2]
                nexts.extend([[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]])
            else:
                i = next(i for i in range(3) if i not in mids)
                a, b, c = v[i], v[(i + 1) % 3], v[(i + 2) % 3]
                bc, ca = mids[(i + 1) % 3], mids[(i + 2) % 3]
                nexts.extend([[c, ca, bc], [a, b, bc], [a, bc, ca]])
        out = nexts
        if not count:
            break
    out = [Polygon(v) for v in out]
    return [t for t in out if t.area > 1e-12]


def solve_sheet(board, path, net, sources, targets, max_area=0.08, *, loads=None, sense_pads=(),
                rho=RHO, outer_um=28, inner_um=24.9, wall_um=16, boundary_tol_mm=0):
    # These control pins share their supply net but do not conduct through current.
    forbidden = {"SLOT_3V3": ("U33", "5"), "SELECTED_3V3": ("U2", "1")}
    if net in forbidden and forbidden[net] in map(tuple, [*sources, *targets]):
        raise ValueError(f"{net}: {forbidden[net]} is a logic pin, not a power port")
    assert min(rho, outer_um, inner_um, wall_um) > 0
    z = stack(path, board)
    geoms, ports, vias = geometries(board, net)
    if boundary_tol_mm:
        # The return network has hundreds of round holes and lands. Reduce
        # boundary tessellation separately from the element size, preserving
        # topology. Callers compare with a tighter boundary and a finer mesh.
        assert 0 < boundary_tol_mm <= 0.002
        geoms = {layer: g.simplify(boundary_tol_mm, preserve_topology=True) for layer, g in geoms.items()}
    # Insert one high-impedance sample at a net tie, without shorting the
    # surrounding copper or treating that pad as a current-carrying port.
    for ref, number in sense_pads:
        pad = board.FindFootprintByReference(ref).FindPadByNumber(number)
        layer = pad_layer(pad)
        probe = Point(p.ToMM(pad.GetPosition()))
        assert ref.startswith("NT") and pad.GetNetname() == net and geoms[layer].contains(probe)
        assert (ref, number) not in [tuple(x) for x in [*sources, *targets]]
        ports[barrel_key(pad)] = {layer: probe}
    vertices = []
    vertex_ids = {}
    trirows = []

    def node(l, xy):
        key = (l, round(xy[0], 8), round(xy[1], 8))
        if key not in vertex_ids:
            vertex_ids[key] = len(vertices)
            vertices.append(key)
        return vertex_ids[key]

    for l, geom in geoms.items():
        triangles = mesh(geom, [row[l] for row in ports.values() if l in row], max_area)
        for t in triangles:
            vs = list(t.exterior.coords)[:3]
            ids = [node(l, q) for q in vs]
            trirows.append((l, ids, vs, t.area))
        ma = sum(t.area for t in triangles)
        assert abs(ma - geom.area) < max(1e-7, geom.area * 1e-7), (
            net,
            l,
            "mesh copper area mismatch",
            ma,
            geom.area,
        )
    print("MESH", net, "vertices", len(vertices), "triangles", len(trirows), flush=True)
    parent = list(range(len(vertices)))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def join(a, b):
        a, b = root(a), root(b)
        if a != b:
            parent[b] = a

    bylayer = defaultdict(list)
    for i, (l, x, y) in enumerate(vertices):
        bylayer[l].append(i)
    trees = {l: STRtree([Point(vertices[i][1:]) for i in ids]) for l, ids in bylayer.items()}
    portnodes = {}
    for key, rows in ports.items():
        for l, shape in rows.items():
            ids = [bylayer[l][int(i)] for i in trees[l].query(shape.buffer(1e-7), predicate="intersects")]
            assert ids, (net, key, board.GetLayerName(l), "contact has no mesh vertices")
            portnodes[key, l] = ids[0]
            for i in ids[1:]:
                join(ids[0], i)
    # Duplicate SH pad numbers are distinct physical plated holes; never
    # collapse them merely because a connector repeats the same pin label.
    pmap = {}
    for (key, l), nn in portnodes.items():
        if key[0] == "pad":
            pmap.setdefault(key[1:3], nn)
    src = pmap[tuple(sources[0])]
    for label in sources:
        join(src, pmap[tuple(label)])
    rows = []
    cols = []
    vals = []
    roots = sorted({root(i) for i in range(len(vertices))})
    idx = {r: i for i, r in enumerate(roots)}

    def add(i, j, v):
        rows.append(idx[root(i)])
        cols.append(idx[root(j)])
        vals.append(v)

    for l, ids, vs, A in trirows:
        x = np.array([q[0] for q in vs])
        y = np.array([q[1] for q in vs])
        bv = np.roll(y, -1) - np.roll(y, -2)
        cv = np.roll(x, -2) - np.roll(x, -1)
        thickness = (outer_um if l in [p.F_Cu, p.B_Cu] else inner_um) / 1000 * 0.001
        K = 0.95 * thickness / rho / (4 * A) * (np.outer(bv, bv) + np.outer(cv, cv))
        for i in range(3):
            for j in range(3):
                add(ids[i], ids[j], K[i, j])
    order = sorted(z, key=z.get)
    for via in vias:
        key = barrel_key(via)
        area = barrel_area(via, wall_um / 1e6)
        for l, n in itertools.pairwise(order):
            a, b = portnodes[key, l], portnodes[key, n]
            g = area / (rho * (z[n] - z[l]) * 0.001)
            add(a, a, g)
            add(b, b, g)
            add(a, b, -g)
            add(b, a, -g)
    G = coo_matrix((vals, (rows, cols)), shape=(len(roots), len(roots))).tocsr()
    G.sum_duplicates()
    from scipy.sparse.csgraph import connected_components

    _, labels = connected_components(G, directed=False)
    s = idx[root(src)]
    connected = np.flatnonzero(labels == labels[s])
    unknown = connected[connected != s]
    tnodes = [idx[root(pmap[tuple(t)])] for t in targets]
    missing = [t for t, n in zip(targets, tnodes) if labels[n] != labels[s]]
    assert not missing, (net, missing)

    lu = splu(G[unknown][:, unknown].tocsc())
    ui = {n: i for i, n in enumerate(unknown)}
    # A full GND extraction needs over 100 right hand sides. Keep only the
    # terminal responses so memory stays bounded when solving all FPGA returns.
    if len(targets) > 24 and not sense_pads and loads is None:
        A = G[unknown][:, unknown]
        T = np.zeros((len(targets), len(targets)))
        live = [j for j, n in enumerate(tnodes) if n != s]
        ids = [ui[tnodes[j]] for j in live]
        res = 0.0
        for start in range(0, len(live), 6):
            group = live[start : start + 6]
            I = np.zeros((len(unknown), len(group)))
            I[ids[start : start + 6], range(len(group))] = 1
            V = lu.solve(I)
            res = max(res, float(np.max(np.abs(A @ V - I))))
            T[np.ix_(live, group)] = V[ids] * 1000
        assert res < 1e-5 and np.max(abs(T - T.T)) < 1e-5
        return {"matrix": T, "residual": res, "vertices": len(vertices)}
    I = np.zeros((len(unknown), len(targets)))
    for j, n in enumerate(tnodes):
        if n != s:
            I[ui[n], j] = 1
    V = lu.solve(I)
    res = float(np.max(np.abs(G[unknown][:, unknown] @ V - I)))
    assert res < 1e-5, res
    T = np.array([np.zeros(len(targets)) if n == s else V[ui[n]] * 1000 for n in tnodes])
    assert np.max(abs(T - T.T)) < 1e-5
    result = {"matrix": T, "residual": res, "vertices": len(vertices)}
    for port in sense_pads:
        n = idx[root(pmap[tuple(port)])]
        assert labels[n] == labels[s] and n != s
        result.setdefault("sense_mOhm", {})[".".join(port)] = (V[ui[n]] * 1000).tolist()
    if loads is not None:
        # Apply a single load case to the multiport solution and recover the
        # actual current in each plated segment of each vertical conductor.
        assert len(loads) == len(tnodes)
        potentials = V @ np.asarray(loads)
        branches = []
        for via in vias:
            if via.Type() != p.PCB_VIA_T:
                continue
            key = barrel_key(via)
            area = barrel_area(via, wall_um / 1e6)
            segments = []
            for layer, other in itertools.pairwise(order):
                nodes = [idx[root(portnodes[key, level])] for level in (layer, other)]
                if labels[nodes[0]] != labels[s]:
                    assert labels[nodes[1]] != labels[s]
                    continue
                a, b = [potentials[ui[n]] if n != s else 0.0 for n in nodes]
                resistance = rho * (z[other] - z[layer]) * 0.001 / area
                segments.append(((b - a) / resistance, resistance))
            if not segments:
                continue
            branches.append({
                "xy_mm": [p.ToMM(v) for v in via.GetPosition()],
                "bore_mm": p.ToMM(p.Cast_to_PCB_VIA(via).GetDrillValue()),
                "peak_A": round(max(abs(i) for i, _ in segments), 8),
                "loss_mW": round(sum(i*i*r for i, r in segments) * 1000, 8),
            })
        result["barrels"] = sorted(branches, key=lambda row: row["xy_mm"])
    return result


def compare(previous, current):
    checks = {}
    for tag, path in [("previous", previous), ("revised", current)]:
        board = p.LoadBoard(str(path))
        pins = sorted(
            ("U1", pad.GetNumber())
            for pad in board.GetPads()
            if pad.GetNetname() == "IO_1V8" and pad.GetParentFootprint().GetReference() == "U1"
        )
        assert len(pins) == 18
        for net, source, targets, loads in (
            ("RAW_2V5", ("L3", "2"), [("FB1", "1"), ("FB2", "1")], [0.075, 0.075]),
            ("USB_MAIN_3V3", ("L4", "2"), [("U33", "6")], [0.8]),
            ("IO_1V8", ("L1", "2"), [("C8", "1"), ("U9", "5"), *pins], [0, 0.005] + [0.1 / len(pins)] * len(pins)),
        ):
            row = checks.setdefault(net, {"source": source, "targets": targets, "loads_A": loads})
            assert row["targets"] == targets
            row[tag] = []
            for area in (0.08, 0.02):
                model = solve_sheet(board, path, net, [source], targets, area)
                row[tag].append(
                    {
                        "max_triangle_mm2": area,
                        "vertices": model["vertices"],
                        "drop_mV": np.round(model["matrix"] @ loads, 7).tolist(),
                        "residual_A": model["residual"],
                    }
                )
    return {
        "assumptions": {
            "temperature_C": 85,
            "inner_Cu_um": 24.9,
            "outer_Cu_um": 28,
            "via_wall_um": 16,
            "sheet_conductivity_factor": 0.95,
            "ports": "Ideal pad and annulus spreading. Positive rails only. Excludes ground, components and ripple.",
        },
        "rails": checks,
    }


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(compare(args.previous, args.current), indent=2) + "\n", encoding="utf8")
