"""Restore ground reference offsets across the actual P2D card and B1.14 contacts."""

import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
from check_a3_ntc_slot import GROUND
from check_card_core_monitor_connectivity import read_netlist
from extract_a3_ntc_aux import MODELS, ground_rows, solve
from extract_x61_slot import caps
from stage_b1_14 import CARD


def card_return(folder, level):
    with ZipFile(CARD) as z:
        xml = z.read("Checks/net.xml")
        nets, _ = read_netlist(BytesIO(xml))
        path = Path(z.extract("Hardware/Card/x61_accel.kicad_pcb", folder))
        z.extract("Hardware/Card/x61_accel.kicad_pro", folder)
    balls = [r for r in ground_rows(xml) if r.startswith("U1.")]
    ports = (
        ["J1." + p for p in GROUND[1:]]
        + "U33.1 C134.2 TP11.1 U3.4 U4.4 U5.4 U46.5 U2.2 U20.12 U7.2".split()
        + balls
    )
    ports += sorted({r + ".2" for group in caps(nets).values() for r in group} - set(ports))
    assert len(set(ports)) == len(ports) and all(tuple(p.split(".")) in nets["GND"] for p in ports)
    a, t = MODELS[level]
    data = solve(pcb.LoadBoard(str(path)), path, "GND", "J1.4", " ".join(ports), a, t)
    mat = np.pad(np.array(data.pop("mOhm")), ((1, 0), (1, 0)))
    names = data.pop("source") + data.pop("targets")
    # For a single return finger and a single injection site compute each local voltage vs that finger.
    # Convex combinations include any nonnegative mix of these load return locations.
    ret = {}
    for pin in GROUND:
        i = names.index("J1." + pin)
        values = {}
        for ref in ("U33.1", "C134.2", "TP11.1"):
            j = names.index(ref)
            q = mat[j] - mat[i] - mat[j, i] + mat[i, i]
            values[ref] = {k: float(q[idx]) for idx, k in enumerate(names) if not k.startswith("J1.")}
        ret[pin] = values
    data.update(ports=names, return_mOhm=ret, matrix=mat[: len(GROUND)].tolist())
    (folder / f"p2d-{level}.json").write_text(json.dumps(data))
    print(
        level, data["vertices"], len(names), max(max(q["U33.1"].values()) for q in ret.values()), flush=True
    )
    return data


def jig_return(folder, level):
    from build_b1_14 import TIMER_NATIVE
    from check_a3_ntc_slot import B1_COPPER, solve_sheet

    path = (folder / TIMER_NATIVE).with_suffix(".kicad_pcb")
    b = pcb.LoadBoard(str(path))
    ports = [("JM1", k) for k in GROUND] + [
        ("D1", "1"),
        ("U6", "6"),
        ("U3", "2"),
        ("U23", "2"),
        ("R29", "2"),
        ("U6", "17"),
    ]
    for r, p in ports + [("JP1", "1")]:
        assert b.FindFootprintByReference(r).FindPadByNumber(p).GetNetname() == "GND"
    a, t = {"coarse": (0.6, 0.002), "fine": (0.25, 0.001)}[level]
    data = solve_sheet(b, path, "GND", [("JP1", "1")], ports, a, boundary_tol_mm=t, **B1_COPPER)
    m = data["matrix"]
    assert np.max(abs(m - m.T)) < 1e-5 and np.all(m.diagonal() > 0)
    result = dict(
        ports=[".".join(k) for k in ports],
        matrix=m.round(7).tolist(),
        area_mm2=a,
        boundary_tol_mm=t,
        vertices=data["vertices"],
        residual_A=data["residual"],
    )
    (folder / f"jig-{level}.json").write_text(json.dumps(result))
    print(level, data["vertices"], m.diagonal(), flush=True)
    return result


from itertools import combinations, product

from check_a3_ntc_slot import DIVIDER
from check_b1_13 import DELAY, U6_MS, half_cycle

PART_OPTIONS = {
    "B1.14": (5230, 1010, 0.001, 25),
    "wide": (8200, 1580, 0.001, 25),
    "B1.14-M": (8200, 1580, 0.0005, 10),
    "higher": (11500, 2210, 0.0005, 10),
}


def threshold(top, bottom, tolerance, ppm, extra=0):
    tol = tolerance + 65e-6 * ppm + extra
    points = []
    for r, t, i, s in product((-1, 1), repeat=4):
        a = top * (1 + r * tol)
        b = bottom * (1 + t * tol)
        v = (0.5 + 0.0025 * s) * (1 + a / b) + i * 15e-9 * a
        points.append((v, a / b))
    lo, hi = min(points), max(points)
    return dict(
        nominal=0.5 * (1 + top / bottom), low=lo[0], high=hi[0], ratio=[lo[1], hi[1]], corners=len(points)
    )


def network(card, jig, local, variants):
    ratio = variants["B1.14-M"]["ratio"]
    # Matrices reference card J1.4 and bench JP1.1 respectively. Solve all available
    # contacts together, including return current from local loads on the jig.
    # Each column represents the full card load at ONE possible return port.
    n = len(GROUND)
    a = np.array(card["matrix"])
    b = np.array(jig["matrix"])
    assert a.shape == (n, len(card["ports"])) and b.shape == (n + 6, n + 6)
    current = 0.5 - sum(local)
    rows = np.array([list(x.values()) for x in (card["return_mOhm"][pin]["U33.1"] for pin in GROUND)])
    assert (
        card["ports"][n : n + 2] == ["U33.1", "C134.2"]
        and list(card["return_mOhm"]["4"]["U33.1"]) == card["ports"][n:]
    )
    # U33.1 is the first port after the fingers. Its voltage, referenced to
    # J1.4, follows from superposition (a[0] is zero).
    m = len(card["ports"]) - n
    known = b[:, n : n + 4] @ local
    drop = a[:, n:] * current - known[:n, None]
    rt = a[:, :n] + b[:n, :n]
    u = rows[0] * current
    z = card["return_mOhm"]["4"]
    cap_delta = (np.array(list(z["C134.2"].values())) - rows[0]) * current
    extremes = {}

    def examine(label, indices, r):
        k = len(indices)
        ix = list(indices)
        mat = np.zeros((k + 1, k + 1))
        mat[:k, :k] = rt[np.ix_(ix, ix)] + np.diag(r)
        mat[k, :k] = 1
        mat[:k, k] = -1
        sol = np.linalg.solve(mat, np.vstack((drop[ix], np.full((1, m), current))))
        assert abs(sol[:-1].sum(axis=0) - current).max() < 1e-8
        # Last unknown is the absolute voltage of J1.4 relative to JP1.1
        vu = sol[-1] + u - a[ix, n] @ sol[:-1]
        gg = b[n:, ix] @ sol[:-1] + known[n:, None]
        gd = gg[1] - gg[4]
        loss = vu - gg[1] - ratio[0] * gd
        delta = cap_delta - (a[ix, n + 1] - a[ix, n]) @ sol[:-1]
        if k == 1:
            p = ix[0]
            assert np.max(abs(vu - (rows[p] + r[0] + b[p, p]) * current - known[p])) < 1e-5
        j = int(np.argmax(loss))
        entry = extremes.setdefault(
            label,
            dict(
                patterns=0, max_mV=-1, max_contact_mA=0, ref_shift_mV=0, cap_mV=[1e6, -1e6], ep_delta_mV=0
            ),
        )
        entry["patterns"] += 1
        for name, t in variants.items():
            bound = float((vu - gg[1] - t["ratio"][0] * gd).max())
            peaks = entry.setdefault("loss_mV", {})
            peaks[name] = max(peaks.get(name, -1), bound)
        if loss[j] > entry["max_mV"]:
            entry.update(
                max_mV=float(loss[j]),
                source=card["ports"][n + j],
                pins=[GROUND[p] for p in ix],
                ohm_milli=r,
                at_U33_mV=float(vu[j]),
                at_U6_mV=float(gg[1, j]),
                at_R29_mV=float(gg[4, j]),
            )
        entry["max_contact_mA"] = max(entry["max_contact_mA"], float(abs(sol[:-1]).max() * 1e3))
        entry["ref_shift_mV"] = max(entry["ref_shift_mV"], float(abs(ratio[1] * gd).max()))
        entry["ep_delta_mV"] = max(entry["ep_delta_mV"], float(abs(gg[1] - gg[5]).max()))
        entry["cap_mV"] = [
            min(entry["cap_mV"][0], float(delta.min())),
            max(entry["cap_mV"][1], float(delta.max())),
        ]

    for r in product((0.1, 75), repeat=n):
        examine("14", range(n), r)
    for k in [1, 2]:
        for ix in combinations(range(n), k):
            for r in product((0.1, 75), repeat=k):
                examine(str(k), ix, r)
    return extremes


def positive(rig, card):
    # Observe the difference between C134.1 and the U33.3 input.
    a = np.array(card["SLOT_3V3"]["transfer_mOhm"])
    b = np.array(rig["R7_to_JM1_mOhm"])
    local = np.array([0.002, 0.002, 0.001, 0.001])
    out = {}
    for n in (5, 4, 3):
        records = []
        for ix in combinations(range(5), n):
            for r in product([0.1, 75], repeat=n):
                mat = (a[:5, :5] + b[:5, :5])[np.ix_(ix, ix)] + np.diag(r)
                offset = (b[:5, 5:] @ local - a[:5, 5] * DIVIDER)[list(ix)]
                col = np.ones((n, 1))
                sol = np.linalg.solve(
                    np.block([[mat, -col], [col.T, np.zeros((1, 1))]]), np.r_[-offset, 0.5 - sum(local)]
                )
                currents = np.zeros(5)
                currents[list(ix)] = sol[:-1]
                plus = sol[-1] - np.array(rig["sense_mOhm"]["R28.1"]) @ np.r_[currents, local]
                cap = a[-1] @ np.r_[currents, -DIVIDER, 0]
                records.append((plus, cap))
        out[str(n)] = {
            "max_mV": max(x for x, y in records),
            "cap_mV": [min(y for x, y in records), max(y for x, y in records)],
        }
    return out


def compare(folder, ss, levels=("coarse", "fine")):
    local = ss["mesh"]["local_ports_A"]
    assert local == [0.002, 0.002, 0.001, 0.001]
    variants = {}
    for key, vals in PART_OPTIONS.items():
        t = threshold(*vals)
        t.update(
            values=vals,
            pi_ms={
                str(slope): 180 - (t["high"] - 3.003) * 1000 / slope - U6_MS[1] - DELAY[1]
                for slope in (1, 2, 3, 10)
            },
        )
        variants[key] = t
    new = variants["B1.14-M"]
    out = {
        "parts": variants,
        "models": {},
        "stressed": threshold(*new["values"], extra=0.001),
        "timer_ms": DELAY,
        "u6_ms": U6_MS,
        "leak_timer_ms": half_cycle(1, 0.07, 25),
    }
    for level in levels:
        card = json.loads((folder / f"card/p2d-{level}.json").read_bytes())
        jig = json.loads((folder / f"monitor/jig-{level}.json").read_bytes())
        mesh = str(card["area_mm2"])
        loss = network(card, jig, local, variants)
        plus = positive(ss["mesh"]["meshes"][mesh], ss["charge_sensitivity"]["rails"][mesh])
        summaries = {}
        for pins, d in plus.items():
            assert abs(d["max_mV"] + 75 * 0.494 - ss["contacts"]["meshes"][mesh][pins]["U33_mV"]) < 1e-6
            for g, r in loss.items():
                summaries[pins + "/" + g] = {
                    k: (v["low"] - 3.003) * 1000 - d["max_mV"] - r["loss_mV"][k]
                    for k, v in variants.items()
                }
        metadata = ("area_mm2", "boundary_tol_mm", "vertices", "residual_A", "ports")
        out["models"][level] = {
            "positive": plus,
            "ground": loss,
            "residual_mV": summaries,
            "probe_error_mV": [plus["5"]["cap_mV"][i] - loss["14"]["cap_mV"][1 - i] for i in (0, 1)],
            "card": {k: card[k] for k in metadata},
            "jig": {k: jig[k] for k in metadata},
        }
    return out
