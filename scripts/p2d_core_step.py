"""D.2 native multiport RL-C screen. Includes U43 sense pads, both TX and both VCCA balls."""

import json
from itertools import product
from pathlib import Path

import numpy as np
from check_card_pdn_transient import capacitive_ports

RAILS = ("CORE_1V1", "SERDES_1V1", "RX_1V1", "TX_1V1")
OUTPUTS = ("U1.CORE", "U1.U6", "U1.T6", "U1.T8", "U1.T10", "U1.T7", "R102.1", "NT3.1", "NT5.1", "NT6.1")
# 310 mA supply envelope, both VCCA and TX pairs share their respective limits.
LIMITS = np.array([0.31, 0.1, 0.03, 0.06])
CHOICES = np.array(list(product((False, True), repeat=6)), bool)[:, :, None]
PORTS = Path("docs/data/a3-p2d-core-ports.json")


def model(copper, reservoir, group, cap, ball):
    shared = copper[RAILS[0]]
    z = np.array(shared["mOhm"]) * 0.001
    assert shared["targets"][:5] == ["FB3.1", "FB4.1", "FB5.1", "R102.1", "R139.1"]
    assert len(z) == 25 and max(abs(z[4, 5:])) < 1e-7
    # Each full CORE load is either distributed or placed on one particular ball.
    dist = np.zeros(25)
    if ball == "uniform":
        dist[5:] = 1 / 20
    else:
        dist[shared["targets"].index(ball)] = 1
    tap = np.column_stack((np.eye(25)[:, :3], dist))
    transfer = z @ tap
    core = tap.T @ transfer
    sizes = (3, 2, 4)
    ports = []
    for k, n in zip(RAILS[1:], sizes, strict=True):
        data = copper[k]
        (sense,) = data["sense"].values()
        esr = [[0.012, 0.015, 0.035], [0.012, 0.035], [0.012, 0.015, 0.035, 0.035]][len(ports)]
        ports.append((capacitive_ports(np.array(data["mOhm"]) * 0.001, esr), np.array(sense) * 0.001))
    vols = np.r_[cap, group, 0.07, group, 0.07, group, group, 0.07, 0.07] * 1e-6
    assert min(vols) > 0

    def evaluate(state, loads):
        currents = state[:3]
        feeds = np.r_[currents, loads[0]]
        derivative = np.empty(13)
        # A and B at a reference source resistance of 1 ohm are re-stamped below.
        source = (state[-1] - 0.005 * sum(feeds)) / 1.005
        derivative[-1] = (-source - sum(feeds)) / (reservoir * 1e-6)
        output = source - core @ feeds
        monitors = [source - transfer[3] @ feeds]
        balls = [output[3]]
        for j, (loads_local, sl) in enumerate(
            zip((loads[1:3], loads[3:4], loads[4:]), (slice(3, 6), slice(6, 8), slice(8, 12)), strict=True)
        ):
            port, pickup = ports[j]
            bead, charge, load = port(currents[j], state[sl], loads_local)
            derivative[j] = output[j] - bead
            derivative[sl] = charge / vols[sl.start - 3 : sl.stop - 3]
            balls.extend(np.atleast_1d(load))
            monitors.append(bead - pickup @ np.r_[charge, loads_local])
        return derivative, np.r_[balls, monitors]

    a, c = (np.column_stack(v) for v in zip(*(evaluate(s, np.zeros(6)) for s in np.eye(13))))
    b, d = (np.column_stack(v) for v in zip(*(evaluate(np.zeros(13), s) for s in np.eye(6))))
    return a, b, c, d


def system(basis, rs, nh, mohm):
    a, b, c, d = (q.copy() for q in basis)
    # Change the resistance of the Thevenin source. Only Vreg and its shunt capacitor respond directly.
    r = rs * 0.001
    k = r / (r + 0.005) * 1.005 - 1
    da = np.zeros(13)
    da[:3] = -0.005 * k / 1.005
    da[-1] = k / 1.005
    db = np.zeros(6)
    db[0] = da[0]
    a[:3] += da
    b[:3] += db
    c[[0, 6]] += da
    d[[0, 6]] += db
    a[-1] *= 1.005 / (r + 0.005)
    a[-1, :3] *= r
    b[-1] *= 1.005 * r / (r + 0.005)
    a[:3, :3] -= np.diag(mohm) * 0.001
    factor = 1e9 / np.array(nh)
    a[:3] *= factor[:, None]
    b[:3] *= factor[:, None]
    return a, b, c, d


def unit(a, b, c, d, step=0.025, probe=None):
    # Integrate the response to finite ramps analytically. Sample from t=0, not 5 us after the first edge.
    eigen, u = np.linalg.eig(a)
    assert max(eigen.real) < 0
    w = eigen[:, None]
    v = np.linalg.solve(u, b) / w
    weights = ((c @ u)[:, None, :] * v.T[None, :, :]).reshape(-1, len(eigen))
    dc = (d - c @ np.linalg.solve(a, b)).T * 1000
    low, high = np.minimum(dc, 0), np.maximum(dc, 0)
    t = np.r_[np.arange(0, 40, step), np.arange(40, 120, step * 4), np.arange(120, 500, step * 20)] * 1e-6
    for edge in (0.5e-6, 10e-6):
        f = np.exp(w * np.maximum(0, t - edge)) * np.expm1(w * np.minimum(t, edge)) / (w * edge)
        ramp = (weights @ f).real.reshape(len(c), 6, -1).transpose(1, 0, 2) * 1000
        response = ramp + dc[:, :, None] * np.minimum(t / edge, 1)
        assert np.max(abs(response[:, :, -1] - dc)) < 0.002
        if probe is not None:
            probe(edge, t, response)
        high = np.maximum(high, response.max(axis=2))
        low = np.minimum(low, response.min(axis=2))
    return dc, low, high


def maximum(x):
    # Route each shared group's load to whichever pin produces the larger response.
    q = np.maximum(0, np.stack((x[:, 0], x[:, 1:3].max(axis=1), x[:, 3], x[:, 4:6].max(axis=1)), axis=1))
    # CORE alone can fill the 310 mA budget. All other groups combined draw <=190 mA.
    return 0.31 * q[:, 0] + np.sum(np.maximum(q[:, 1:] - q[:, 0:1], 0) * LIMITS[None, 1:, None], axis=1)


def envelope(ss, step=0.025):
    dc, low, high = unit(*ss, step=step)
    # Each branch takes a single step, with independent polarity and delay.
    # Exhaust the 64 vertices of its response box, then maximize over the two load states.
    x = np.where(CHOICES, low, high)
    return (maximum(dc - x) + maximum(x)).max(axis=0), (maximum(x - dc) + maximum(-x)).max(axis=0)


def base_data():
    q = json.loads(PORTS.read_bytes())
    return {n: v["fine"] for n, v in q.items()}


def sweep(dataset, source, cap, reservoir, local, ball, step=0.025):
    basis = model(dataset, reservoir, local, cap, ball)
    results = []
    for nh in product((80, 180), repeat=3):
        for mohm in product((13, 39), repeat=3):
            ss = system(basis, source, nh, mohm)
            maxima, minima = envelope(ss, step)
            results.append((maxima, minima, nh, mohm))
    return results
