"""Electrostatic screen of P2 copper. Run under KiCad Python with SciPy and Shapely."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import shapely as sh
from check_a3_ntc_cam_connectivity import LAYERS, drill_data, shape
from check_a3_ntc_r4_copper import copper_objects
from check_a3_ntc_sense import net
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import cg

STACK = [(0.0994, 4.1), (0.10, 4.23), (0.12, 4.45), (0.10, 4.23), (0.12, 4.45), (0.10, 4.23), (0.0994, 4.1)]
EPS0 = 0.0088541878128  # pF/mm
TARGETS = ("PERST_N", "PERST_BIAS")
COUPLED = ("/debug/DONE_BUF", "IO_OK", "VIN_PROTECTED", "PERST_1V8_N", "SPI_IO3")
GROUPS = TARGETS + COUPLED


def geometry(z, *, view=None, groups=GROUPS):
    if view is None:
        view = sh.box(102, -122, 117, -105)
    layers = []
    for name in LAYERS:
        by_net = {k: [] for k in (*groups, "other")}
        for obj in copper_objects(z, name):
            g = shape(obj)
            if g.intersects(view):
                key = net(obj)
                by_net[key if key in groups else "other"].append(g.intersection(view))
        layers.append({k: sh.union_all(v) for k, v in by_net.items()})
    holes = {k: [] for k in (*groups, "other")}
    for g, plated in drill_data(z):
        if not plated or not g.intersects(view):
            continue
        # Solid equipotential cylinder to the outer edge of the plated wall.
        key = next((k for k in groups if layers[0][k].covers(g.centroid)), "other")
        holes[key].append(g.buffer(0.020))
    if groups == GROUPS:
        assert len(holes["PERST_N"]) == 2 and not holes["PERST_BIAS"]
    return layers, {k: sh.union_all(v) for k, v in holes.items()}


def stack_grid(dx, radius, scale):
    # Node spacing changes only in z. Keep exact interfaces even for coarse runs.
    mask = (0.0152, 3.8)
    air = (radius + dx * 3, 1.0)
    spans = [air, mask]
    for i in range(8):
        spans.append((0.035, 3.8 if i in (0, 7) else 4.25))
        if i < 7:
            spans.append(STACK[i])
    spans.extend([mask, air])
    z = [0.0]
    eps = []
    layers = []
    for i, (h, er) in enumerate(spans):
        if 2 <= i <= 16 and i % 2 == 0:
            layers.append(len(z) - 1)
        count = max(1, round(h / dx))
        z.extend(np.linspace(z[-1], z[-1] + h, count + 1)[1:])
        eps.extend([er * scale if er != 1 else er] * count)
    ids = np.full(len(z), -1, int)
    for j, start in enumerate(layers):
        ids[start : start + max(1, round(0.035 / dx)) + 1] = j
    return np.array(z), np.array(eps), ids


def solve(geo, key, dx, radius, *, scale=1.0, wall=True, taps=None):
    layers, holes = geo
    x0, y0, x1, y1 = sh.union_all([row[key] for row in layers]).bounds
    pad = radius + dx * 4
    x = np.arange(x0 - pad, x1 + pad, dx)[None, :]
    y = np.arange(y0 - pad, y1 + pad, dx)[:, None]
    z, eps, metal = stack_grid(dx, radius, scale)
    dz = np.diff(z)
    # xy edges see half of each adjacent dielectric slab. z edges see one slab.
    xy = 0.5 * (np.r_[0.0, eps * dz] + np.r_[eps * dz, 0.0])
    vertical = eps * dx * dx / dz

    def image(g):
        sh.prepare(g)
        return sh.intersects_xy(g, x, y)

    barrels = image(holes[key])
    other = image(sh.union_all([g for k, g in holes.items() if k != key]))
    live = [image(row[key]) for row in layers]
    ground = [image(sh.union_all([g for k, g in row.items() if k != key])) for row in layers]
    if taps is None:
        taps = [k for k in GROUPS if k != key] if key == "PERST_BIAS" else []
    tap_barrels = [image(holes[k]) for k in taps]
    tap_metal = [[image(row[k]) for k in taps] for row in layers]
    currents = [[] for _ in taps]
    distances = [
        (np.min(abs(z[:, None] - z[metal == i]), axis=1) ** 2, (distance_transform_edt(~m) * dx) ** 2)
        for i, m in enumerate(live)
        if np.any(m)
    ]
    in_halo = distance_transform_edt(~barrels) * dx <= radius if barrels.any() else barrels
    ends = np.flatnonzero(metal >= 0)[[0, -1]]
    # <= -4 grounded pickup nets, -3 truncated domain, -2 one volt, -1 grounded metal, nonnegative free nodes
    ii = []
    jj = []
    ww = []
    bb = []
    dd = []
    n = 0
    last = None
    direct = 0.0

    def edge(a, b, c):
        nonlocal direct
        keep = (a >= 0) & (b >= 0)
        ii.append(a[keep])
        jj.append(b[keep])
        ww.append(np.full(len(ii[-1]), -c))
        if not wall:
            keep = (a != -3) & (b != -3)
        else:
            keep = (a >= 0) | (b >= 0)
        for u, v in ((a, b), (b, a)):
            q = (u >= 0) & keep
            offset = p0
            dd[-1] += np.bincount(u[q] - offset, minlength=n - offset) * c
            bb[-1] += np.bincount(u[q & (v == -2)] - offset, minlength=n - offset) * c
            direct += np.count_nonzero((u == -2) & ((v == -1) | (v <= -4))) * c
            if taps:
                pick = q & (v <= -4)
                if np.any(pick):
                    indices, labels = u[pick], v[pick]
                    for j in range(len(taps)):
                        currents[j].append((indices[labels == (-4 - j)], c))

    p0 = 0
    for iz, m in enumerate(metal):
        row = np.full((len(y), x.size), -3, dtype=np.int32)
        halo = in_halo.copy() if ends[0] <= iz <= ends[1] else np.zeros_like(barrels)
        for height, r2 in distances:
            if height[iz] <= radius**2:
                halo |= r2 <= radius**2 - height[iz]
        row[halo] = 0
        if ends[0] <= iz <= ends[1]:
            row[other] = -1
            row[barrels] = -2
            for j, mask in enumerate(tap_barrels):
                row[mask] = -4 - j
        if m >= 0:
            row[ground[m]] = -1
            row[live[m]] = -2
            for j, mask in enumerate(tap_metal[m]):
                row[mask] = -4 - j
        n0 = n
        n += np.count_nonzero(row == 0)
        row[row == 0] = np.arange(n0, n, dtype=np.int32)
        dd.append(np.zeros(n - p0))
        bb.append(np.zeros(n - p0))
        edge(row[1:], row[:-1], xy[iz])
        edge(row[:, 1:], row[:, :-1], xy[iz])
        if last is not None:
            edge(row, last, vertical[iz - 1])
            dd[-2] += dd[-1][: n0 - p0]
            bb[-2] += bb[-1][: n0 - p0]
            dd[-1] = dd[-1][n0 - p0 :]
            bb[-1] = bb[-1][n0 - p0 :]
        last = row
        p0 = n0
    assert direct == 0
    d = np.concatenate(dd)
    b = np.concatenate(bb)
    u, v = np.concatenate(ii), np.concatenate(jj)
    w = np.concatenate(ww)
    assert np.all(d > 0)
    for arrays in (ii, jj, ww, dd, bb):
        arrays.clear()
    root = np.sqrt(d)
    a = coo_matrix((w / (root[u] * root[v]), (u, v)), shape=(n, n)).tocsr()
    del u, v, w
    a = a + a.T
    a.setdiag(1.0)
    rhs = b / root
    potential, info = cg(a, rhs, rtol=1.0e-7, atol=0, maxiter=1200)
    assert info == 0 and np.linalg.norm(a @ potential - rhs) < 1.1e-7 * np.linalg.norm(rhs)
    potential /= root
    assert potential.min() > -1.0e-5 and potential.max() < 1.00001
    value = EPS0 * (b @ (1.0 - potential))
    return {
        "net": key,
        "xy_mm": dx,
        "halo_mm": radius,
        "outer_boundary": "ground" if wall else "open",
        "dielectric_scale": scale,
        "unknowns": int(n),
        "pF": round(float(value), 5),
        "coupling_fF": {
            name: round(float(1000 * EPS0 * sum(potential[idx].sum() * c for idx, c in terms)), 4)
            for name, terms in zip(taps, currents, strict=True)
        },
    }


def run(z):
    geo = geometry(z)
    summary = {
        "measured": False,
        "nominal_gap_dk": STACK,
        "copper_mm": 0.035,
        "mask_mm": 0.0152,
        "mask_Dk_assumption": 3.8,
        "barrel_wall_mm_assumption": 0.020,
        "models": [],
    }
    for dx, radius, scale, wall in [
        (0.04, 0.50, 1, True),
        (0.025, 0.50, 1, True),
        (0.020, 0.50, 1, True),
        (0.025, 0.50, 1, False),
        (0.025, 0.50, 1.10, True),
    ]:
        for k in TARGETS:
            r = solve(geo, k, dx, radius, scale=scale, wall=wall)
            summary["models"].append(r)
            print(r, flush=True)
    return summary


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with ZipFile(root / "check.zip") as z:
        data = run(z)
    (root / "cap.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
