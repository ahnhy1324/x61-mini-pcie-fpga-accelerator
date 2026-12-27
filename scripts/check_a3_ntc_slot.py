"""Validate the fitted A3 NTC against CN10 and solve the static positive supply path.

Use KiCad Python with routing and fabrication dependencies. The contact model is independent of
the five ideal fingers used for the artwork-only drop comparison.
"""

import argparse
import csv
import io
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np
import pcbnew as pcb
import shapely
from card_power_design import (
    AUX_RESISTOR_ERRORS,
    INPUT_RESISTOR_ERRORS,
    regulator_limits,
    threshold_limits,
)
from check_a3_ntc_b1_interface import check_ports, checked_release
from check_a3_ntc_west_dc import barrel_area, polyset, solve_sheet
from check_a3_pcie_startup import B1_11, B1_PREFIX, require_pins
from check_card_core_monitor_connectivity import read_netlist
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu

PCB = "Hardware/Card/x61_accel.kicad_pcb"
RFQ = Path("review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip")
FINGERS = ("2", "24", "39", "41", "52")
MAIN = ("2", "24", "52")
SLOT = "SLOT_3V3"
SEL = "SELECTED_3V3"
VIN = "VIN_PROTECTED"
MESHES = (0.08, 0.02)
SUPPLY = 3.003
OTHER_V = 0.040
U33 = 0.050
U2 = 0.045
LED = 0.002
# Model PR1 leakage separately in its voltage threshold; 15 uA bounds the
# additional positive copper load near 3 V, including the divider.
DIVIDER = 0.000015
PR_MIN = 1.08 * (1 + 151500 / 99000) + 50e-9 * 151500
STAGES = {
    SLOT: ([("U33", "3")], [("J1", i) for i in FINGERS] + [("R134", "1"), ("C134", "1")]),
    SEL: ([("U33", "2"), ("U33", "7")], [("U2", "5"), ("R31", "1"), ("TP33", "1")]),
    VIN: (
        [("U2", "6")],
        [(r, "6") for r in ("U3", "U4", "U5")] + [("U20", "14"), ("U43", "4"), ("U45", "8"), ("TP7", "1")],
    ),
}


def extract(board, path):
    result = {}
    for area in MESHES:
        batch = {}
        for net, (src, dst) in STAGES.items():
            data = solve_sheet(
                board, path, net, src, dst, area, sense_pads=[("NT8", "1")] if net == VIN else []
            )
            t = data["matrix"]
            assert data["residual"] < 1e-6 and np.isfinite(t).all()
            assert np.min(np.linalg.eigvalsh(t)) > -1e-5
            batch[net] = {
                "sources": src,
                "targets": dst,
                "transfer_mOhm": t.tolist(),
                "sense_mOhm": data.get("sense_mOhm", {}),
                "vertices": data["vertices"],
                "residual_A": data["residual"],
            }
        result[str(area)] = batch
    return result


RHO_B = 1.724e-8 * (1 + 0.00393 * 40)
B1_COPPER = {"rho": RHO_B, "outer_um": 30, "inner_um": 13, "wall_um": 20}
GROUND = ("4", "9", "15", "18", "21", "26", "27", "29", "34", "35", "37", "40", "43", "50")
B1_SHUNT = 0.01 * (1 + 0.01 + 75e-6 * 35) + 0.01 * 0.005 + 0.0005
B1_LOCAL = 0.005


def ground_budget(board, step):
    # Parallel 13 um sheets, cut back to their shared filled area. Solve every
    # Mini ground escape independently with the full return current at that site.
    def point(obj):
        return pcb.ToMM(obj.GetPosition())

    def pad(ref, pin):
        return board.FindFootprintByReference(ref).FindPadByNumber(pin)

    source = point(pad("JP1", "1"))
    planes = []
    for layer in (pcb.In1_Cu, pcb.In2_Cu):
        zones = [
            polyset(q.GetFilledPolysList(layer))
            for q in board.Zones()
            if q.IsOnLayer(layer) and q.GetNetname() == "GND" and not q.GetIsRuleArea()
        ]
        assert zones
        planes.append(shapely.union_all(zones))
    tracks = [q for q in board.GetTracks() if q.GetNetname() == "GND"]
    vias = {point(q): pcb.Cast_to_PCB_VIA(q) for q in tracks if q.Type() == pcb.PCB_VIA_T}
    pads = [q for q in board.GetPads() if q.GetNetname() == "GND" and q.HasDrilledHole()]
    lands = [shapely.Point(pt).buffer(pcb.ToMM(v.GetWidth(pcb.In1_Cu)) / 2) for pt, v in vias.items()]
    lands.extend(shapely.Point(point(q)).buffer(min(pcb.ToMM(q.GetSize())) / 2) for q in pads)
    sheet = shapely.union_all([planes[0].intersection(planes[1]), *lands])
    shapely.prepare(sheet)
    x0, y0, x1, y1 = sheet.bounds
    x, y = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
    mask = shapely.contains_xy(sheet, x, y)
    ids = np.full(mask.shape, -1, dtype=int)
    ids[mask] = np.arange(mask.sum())
    edges = []
    for a, b in [(np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])]:
        ok = mask[a] & mask[b] & shapely.contains_xy(sheet, (x[a] + x[b]) / 2, (y[a] + y[b]) / 2)
        edges.append((ids[a][ok], ids[b][ok]))
    rows, cols = (np.concatenate(k) for k in zip(*edges, strict=True))
    a = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(mask.sum(), mask.sum())).tocsr()
    a = a + a.T
    from scipy.sparse.csgraph import connected_components

    _, labels = connected_components(a)
    keep = labels == np.argmax(np.bincount(labels))
    coords = np.column_stack((x[mask], y[mask]))[keep]
    a = a[keep][:, keep]
    live = np.linalg.norm(coords - source, axis=1) > 1.05
    assert live.sum() < len(coords)
    coords = coords[live]
    l = (diags(np.asarray(a.sum(axis=1)).ravel()) - a)[live][:, live].tocsc()
    lu = splu(l)
    entries = {}
    for pin in GROUND:
        q = pad("JM1", pin)
        assert q.GetNetname() == "GND"
        # Follow each unbranched F.Cu escape, including 45-degree bends.
        end, used, squares = point(q), set(), 0.0
        while end not in vias:
            leads = [
                t for t in tracks
                if t.Type() == pcb.PCB_TRACE_T and t.GetLayer() == pcb.F_Cu
                and t.m_Uuid.AsString() not in used
                and end in (pcb.ToMM(t.GetStart()), pcb.ToMM(t.GetEnd()))
            ]
            (track,) = leads
            used.add(track.m_Uuid.AsString())
            squares += track.GetLength() / track.GetWidth()
            (end,) = [pt for pt in (pcb.ToMM(track.GetStart()), pcb.ToMM(track.GetEnd())) if pt != end]
        assert used
        v = vias[end]
        ids = np.flatnonzero(np.linalg.norm(coords - end, axis=1) <= 0.32)
        assert len(ids)
        rhs = np.zeros(len(coords))
        rhs[ids] = 1 / len(ids)
        voltage = lu.solve(rhs)
        assert np.max(abs(l @ voltage - rhs)) < 1e-7
        plane = voltage[ids].mean() * RHO_B / (2 * 13e-6)
        escape = RHO_B * squares / (0.95 * 30e-6)
        barrel = RHO_B * 0.0016 / barrel_area(v, 20e-6)
        entries[pin] = {
            "plane_mOhm": 1e3 * plane,
            "escape_mOhm": 1e3 * (escape + barrel),
            "allowance_mOhm": 1e3 * (1.5 * plane + escape + barrel),
        }
    return entries


def bench(work):
    with ZipFile(B1_11) as f:
        path = Path(
            f.extract(B1_PREFIX + "hardware/b1-cem-release-timer/pcie_interface_bench.kicad_pcb", work)
        )
        nets, parts = read_netlist(io.BytesIO(f.read(B1_PREFIX + "Verification/net.xml")))
        assert parts["R7"][2] == "WSLP1206R0100FEA" and parts["JM1"][0] == "TE_2041262-1"
        assert all(
            not json.loads(f.read(B1_PREFIX + "Verification/DRC.json"))[k]
            for k in ("violations", "unconnected_items", "schematic_parity")
        )
    b = pcb.LoadBoard(str(path))
    inp = b.FindFootprintByReference("R7").FindPadByNumber("1").GetNetname()
    out = "M_3V3"
    assert {("JP1", "2"), ("R7", "1"), ("TP8", "1")} == nets[inp]
    dst = [("JM1", n) for n in FINGERS] + [("R12", "1"), ("U6", "4"), ("U3", "5")]
    assert {("R7", "2"), ("TP9", "1"), ("R32", "1"), *dst} <= nets[out]
    assert b.FindFootprintByReference("R30").IsDNP() and not b.FindFootprintByReference("R32").IsDNP()
    results = {}
    for area in MESHES:
        front = solve_sheet(b, path, inp, [("JP1", "2")], [("R7", "1")], area, **B1_COPPER)
        card = solve_sheet(b, path, out, [("R7", "2")], dst, area, **B1_COPPER)
        results[str(area)] = {
            "JP1_to_R7_mOhm": float(front["matrix"][0, 0]),
            "R7_to_JM1_mOhm": card["matrix"].tolist(),
            "max_residual_A": max(front["residual"], card["residual"]),
        }
    returns = {str(step): ground_budget(b, step) for step in (0.25, 0.2)}
    for pin in GROUND:
        ris = [r[pin]["plane_mOhm"] for r in returns.values()]
        assert max(ris) / min(ris) < 1.2
    return {
        "source": B1_11.name,
        "population": B1_PREFIX,
        "metal": B1_COPPER,
        "targets": dst,
        "meshes": results,
        "ground": returns,
        "ground_budget_mOhm": max(point["allowance_mOhm"] for r in returns.values() for point in r.values()),
        "shunt_budget_mOhm": 1e3 * B1_SHUNT,
        "local_A": B1_LOCAL,
    }


POP = {
    "U33": "TPS2117DRLR",
    "U2": "TPS259470ARPWR",
    "U20": "TPS386000RGPR",
    "U3": "TPS62825ADMQR",
    "U4": "TPS62825ADMQR",
    "U5": "TPS62825ADMQR",
    "R13": "RC0402FR-073K92L",
    "C167": "GRM1555C1H681JA01D",
    "R134": "RC0402FR-07150KL",
    "R135": "RC0402FR-07100KL",
    "R6": "ERA-2ARB2052X",
    "R7": "RNCF0402TKY10K0",
    "R138": "RC0201FR-07523KL",
    "R139": "RC0201FR-0764R9L",
    "R10": "RNCF0402TKY10K0",
    "R11": "RN73R1ETTP1292B25",
    "R12": "ERA2VRW3921X",
    "R114": "RN73R1ETTP5832B25",
    "R115": "RNCF0402TKY10K0",
}


def probe_access(board):
    from check_a3_ntc_cam_connectivity import MM, GerberFile, shape
    from check_a3_power_probes import pad_inventory, probe_geometry

    pads = pad_inventory(board)
    exposed = {
        "TP7.1": VIN,
        "TP11.1": "GND",
        "TP33.1": SEL,
        "TP35.1": "INPUT_OK",
        "R114.1": "KELVIN_VIN_PROTECTED",
        "R115.2": "GND",
        "C134.1": SLOT,
        "C134.2": "GND",
        "TP1.1": "PROGRAM_N",
        "TP6.1": "INPUT_FAULT_N",
        "R178.1": "THERM_COOL",
        "R179.1": "THERM_WARM",
    }
    rows = probe_geometry(board, pads, exposed.items())
    with ZipFile(RFQ) as archive:
        for side in ("F", "B"):

            def regions(layer, side=side):
                gerber = GerberFile.from_string(
                    archive.read(f"CAM/x61_accel-{side}_{layer}.gbr").decode("ascii")
                )
                return shapely.union_all([shape(obj.converted(MM)) for obj in gerber.objects])

            mask = regions("Mask")
            for name, row in rows.items():
                if row["face"] != side + ".Cu":
                    continue
                x, y = row["xy_mm"]
                pt = shapely.Point(x, -y)
                assert mask.contains(pt), name
                row["mask_edge_um"] = round(pt.distance(mask.boundary) * 1000, 2)
            if side == "F":
                for pin in ("NT8.1", "NT8.2"):
                    q = pads[pin]
                    assert not q.IsOnLayer(pcb.F_Mask)
                    x, y = pcb.ToMM(q.GetPosition())
                    pt = shapely.Point(x, -y)
                    assert not mask.intersects(pt)
                    rows[pin] = {
                        "net": q.GetNetname(),
                        "face": "F.Cu",
                        "xy_mm": [x, y],
                        "masked": True,
                        "nearest_opening_um": round(pt.distance(mask) * 1000, 2),
                    }
    return rows


def validate(work, cli, small):
    prefix = "Small-Lot/" if small else ""
    label = "small" if small else "base"
    work = work / label
    xml = prefix + "Checks/net.xml"
    result = checked_release(
        work,
        cli,
        RFQ,
        prefix + "Hardware/Card",
        "x61_accel",
        xml,
        prefix + "Assembly/A3-NTC-CPL-QUOTATION.csv",
    )
    nets, parts, dnp, _pads, cpl = result
    fitted = POP | {"R9": "ERA-2ARB8661X" if small else "ERA-2VRW8661X"}
    with ZipFile(RFQ) as f:
        bom = {
            r["Reference"]: r
            for r in csv.DictReader(
                io.StringIO(f.read(prefix + "Assembly/A3-NTC-BOM-QUOTATION.csv").decode("utf-8-sig"))
            )
        }
        pinname = {
            r.get("ref") + "." + r.get("pin"): r.get("pinfunction")
            for r in ElementTree.fromstring(f.read(xml)).iter("node")
        }
    for ref, mpn in fitted.items():
        assert bom[ref]["Quote MPN"] == mpn and bom[ref]["Value"] == parts[ref][0] and ref in cpl - dnp, ref
    assert {"R1", "R2"} <= dnp and {"R1", "R2"}.isdisjoint(cpl | set(bom))
    assert parts["R3"][0] == "0" and {"R3", "C1", "C2", "C3", "C4"} <= cpl - dnp
    pins = {
        "U33.3": "VIN1_SLOT",
        "U33.5": "MODE",
        "U33.2": "VOUT",
        "U33.7": "VOUT_PARALLEL",
        "U2.5": "IN",
        "U2.1": "EN/UVLO",
        "U2.6": "OUT",
        "U3.6": "VIN",
        "U4.6": "VIN",
        "U5.6": "VIN",
        "U20.14": "VDD",
        "U43.4": "VCC",
        "U45.8": "VCC",
    }
    assert pins.items() <= pinname.items()
    expected = {
        SLOT: "C134.1 J1.2 J1.24 J1.39 J1.41 J1.52 R134.1 U33.3 U33.5",
        SEL: "C136.1 C168.1 C19.1 R136.1 R15.1 R31.1 TP33.1 U2.1 U2.5 U33.2 U33.7",
        "SLOT_PRIORITY_SENSE": "R134.2 R135.1 U33.4",
        "KELVIN_VIN_PROTECTED": "NT8.2 R114.1",
        "SENSE_VIN_PROTECTED": "R114.2 R115.1 U20.9",
        "/power/ILIM": "U2.9 R13.1",
        "/power/U2_DVDT": "U2.7 C167.1",
        "/power/FB_U3": "C10.2 R10.1 R9.2 U3.3",
        "/power/FB_U5": "C15.2 R11.2 R12.1 U5.3",
        "INPUT_OK": "R116.2 TP35.1 U20.16 U22.1 U4.1 U44.4",
        "/power/FB_U4": "R6.2 R7.1 R138.1 U4.3 C6.2",
        "/power/CORE_FB_TRIM": "R139.2 R9.1",
        "/CLKREQ_N": "J1.7 R3.1",
        "PERST_N": "J1.22 R5.1 U7.2",
        "/HOST_TX_P": "J1.33 U1.Y5",
        "/HOST_TX_N": "J1.31 U1.Y6",
        "/HOST_RX_P": "J1.25 C1.2",
        "/HOST_RX_N": "J1.23 C2.2",
        "/FPGA_TX_P": "C1.1 U1.W4",
        "/FPGA_TX_N": "C2.1 U1.W5",
        "/REFCLK_P": "J1.13 C3.1 R1.1",
        "/REFCLK_N": "J1.11 C4.1 R2.1",
        "/CLK_AC_P": "C3.2 U1.Y11",
        "/CLK_AC_N": "C4.2 U1.Y12",
    }
    for n, line in expected.items():
        require_pins(nets, n, line, exact=True)
    require_pins(nets, VIN, "U2.6 NT8.1 U3.6 U4.6 U5.6 U20.14 U43.4 U45.8 TP7.1")
    require_pins(nets, "GND", "R3.2 R135.2 R115.2 U43.3 R7.2 R138.2 C167.2 R13.2")
    require_pins(nets, "GND", " ".join(f"J1.{pin}" for pin in GROUND))
    for supply, top in [("IO_1V8", "R6.1"), ("CORE_1V1", "R139.1"), ("RAW_2V5", "R11.1")]:
        require_pins(nets, supply, top)
    require_pins(nets, "GND", "R10.2 R12.2")
    cap = {}
    for ref, pin in sorted(nets[VIN]):
        if not ref.startswith("C"):
            continue
        assert pin == "1" and (ref, "2") in nets["GND"] and ref in cpl - dnp
        num = parts[ref][0].split()[0]
        assert bom[ref]["Value"] == parts[ref][0]
        cap[ref] = float(num[:-1]) * {"u": 1, "n": 0.001}[num[-1]]
    total = sum(cap.values())
    assert abs(total - 76.72) < 1e-9 and parts["C167"][0].startswith("680p ")
    check_ports(
        result, set(fitted) | set(cap) | {"J1", "U1", "NT8", "U43", "U45", "C1", "C2", "C3", "C4", "R3"}
    )
    path = work / (prefix + PCB)
    for mode, command in [
        ("erc", ["sch", "erc"]),
        ("drc", ["pcb", "drc", "--all-track-errors", "--schematic-parity"]),
    ]:
        filename = work / (mode + ".json")
        source = path.with_suffix(".kicad_sch") if mode == "erc" else path
        subprocess.run(
            [
                str(cli),
                *command,
                "--format",
                "json",
                "--severity-all",
                "--exit-code-violations",
                "-o",
                str(filename),
                str(source),
            ],
            check=True,
        )
    erc, drc = (json.loads((work / f).read_bytes()) for f in ("erc.json", "drc.json"))
    assert len(erc["sheets"]) == 18 and not any(s["violations"] for s in erc["sheets"])
    assert not any(drc[k] for k in ("violations", "schematic_parity", "unconnected_items"))
    board = pcb.LoadBoard(str(path))
    for ref in set(fitted) | set(cap):
        assert board.FindFootprintByReference(ref).GetValue() == parts[ref][0], ref
    return path, {
        "ERC": 0,
        "sheets": len(erc["sheets"]),
        "DRC": 0,
        "parity": 0,
        "unconnected": 0,
        "access": probe_access(board),
        "parts": len(parts),
        "nets": len(nets),
        "fitted": fitted,
        "pin_functions": pins,
        "exact": expected,
        "VIN_uF": cap,
        "total_uF": total,
        "cap_only_A": total * 2 / 680,
        "cap_only_plus20_minus5_A": total * 2 * 1.2 / (680 * 0.95),
        "nominal_limit_A": 3334 / 3920,
    }


def limits(small):
    def parallel(a, b):
        return a * b / (a + b)

    b = parallel(10000, 523000)
    be = max(
        abs(parallel(10000 * (1 + s * 0.001), 523000 * (1 + s * 0.028) + s * 0.05) / b - 1) for s in (-1, 1)
    )
    regs = {
        "CORE": regulator_limits(
            8724.9,
            10000,
            0.004,
            (8660 * (0.00265 if small else 0.00215) + 64.9 * 0.028 + 0.05) / 8724.9,
            0.001,
        ),
        "IO": regulator_limits(20500, b, 0.008, 0.00265, be),
        "AUX": regulator_limits(12900, 3920, 0.008, AUX_RESISTOR_ERRORS["R11"], AUX_RESISTOR_ERRORS["R12"]),
    }
    uv = threshold_limits(
        58300, 10000, 0.001 + 65 * 25e-6 + 0.0005 + 0.05 / 58300, INPUT_RESISTOR_ERRORS["R115"]
    )
    return {
        "regulators_V": regs,
        "threshold_V": uv,
        "min_PR1_source_V": PR_MIN,
        "required_U5_V": regs["AUX"]["maximum_dc"] + 0.008 + 0.12066 * (0.100 + 0.04 * (1 + 0.00393 * 65)),
    }


AUXILIARY = 0.00071
MUX_IQ = 0.00005
LOADS = (0.300, 0.100, 0.120)
OVERHEAD = 0.150
EFF = 0.75
B_LOCAL = np.array([0.002, 0.002, 0.001])
assert abs(B_LOCAL.sum() - B1_LOCAL) < 1e-12
SENSE_ERROR = 0.00001


def network(mesh, b1, area, pins, rc, use_b1, *, gate=None):
    copper = mesh[str(area)]
    a, s, v = [np.array(copper[n]["transfer_mOhm"]) * 0.001 for n in (SLOT, SEL, VIN)]
    k = np.array(copper[VIN]["sense_mOhm"]["NT8.1"]) * 0.001
    rig = b1["meshes"][str(area)]
    b = np.array(rig["R7_to_JM1_mOhm"]) * 0.001 if use_b1 else np.zeros((8, 8))
    local = np.asarray(b1.get("local_ports_A", B_LOCAL)) if use_b1 else np.zeros(3)
    assert b.shape == (5 + len(local),) * 2 and min(local) >= 0
    path = B1_SHUNT + 0.001 * (rig["JP1_to_R7_mOhm"] + b1["ground_budget_mOhm"]) if use_b1 else 0
    ix = [FINGERS.index(i) for i in pins]
    # One voltage equation per mated contact and one current balance. The same
    # branch current leaves the bench contact and enters the corresponding finger.
    z = (a[:5, :5] + b[:5, :5] + np.diag(rc))[np.ix_(ix, ix)]
    divider = DIVIDER if gate is None else gate.divider
    offset = (b[:5, 5:] @ local - a[:5, 5] * divider)[ix]
    col = np.ones((len(ix), 1))
    mat = np.block([[z, -col], [col.T, np.zeros((1, 1))]])
    lin = np.linalg.solve(mat, np.column_stack([np.r_[np.zeros(len(ix)), 1], np.r_[-offset, 0]]))

    def state(power, source, extra=0):
        volts = np.full(7, source)
        current = np.zeros(5)
        for _ in range(100):
            iv = power / volts
            load = iv.sum()
            isel = load + AUXILIARY + (LED if gate is None else gate.led + gate.selected_A)
            card = isel + divider + MUX_IQ
            total = card + local.sum()
            result = lin[:, 0] * card + lin[:, 1]
            current[ix] = result[:-1]
            av = a @ np.r_[current, -divider, 0]
            bv = b @ np.r_[current, local]
            # Conservative single effective return contact in the bench case.
            base = source - OTHER_V - total * (path + extra) - card * (max(rc) if use_b1 else 0)
            u33 = base - result[-1]
            selected = u33 - isel * U33
            sv = s @ np.array([load + AUXILIARY, LED, 0]) if gate is None else gate.drops(load + AUXILIARY)
            ein = selected - sv[0]
            out = ein - load * U2
            updated = out - v @ iv
            assert min(updated) > 2
            if max(abs(updated - volts)) < 1e-11:
                break
            volts = updated
        else:
            raise ArithmeticError("constant-power model failed to converge")
        kvl = max(abs((base - bv[:5] - rc * current - u33 - av[:5])[ix]))
        assert kvl < 1e-9 and min(current) >= 0 and abs(current.sum() - card) < 1e-10
        nt8 = out - k @ iv
        return {
            "J1_A": dict(zip(FINGERS, current, strict=True)),
            "peak_pin_A": max(current),
            "card_A": card,
            "total_A": total,
            "U33_IN_V": u33,
            "PR1_top_V": u33 + av[5],
            "C134_V": u33 + av[6],
            "TP33_V": selected - sv[2],
            "U2_IN_V": ein,
            "U2_OUT_V": out,
            "TP7_V": updated[6],
            "NT8_V": nt8,
            "U5_IN_V": updated[2],
            "VIN_ports_A": iv.tolist(),
            "VIN_ports_V": updated.tolist(),
            "max_loop_residual_V": kvl,
        }

    return state, lin[-1, 0] * 1000, 0.7 * max(v[2, :6] - k[:6]), lin[:-1, 0] * 0.70 + lin[:-1, 1]


def scenario(mesh, b1, area, limits, pins, contact, source=SUPPLY, rig=False, extra=0):
    rc = np.broadcast_to(np.array(contact, dtype=float), (5,)) * 0.001
    state, rpath, mismatch, stress = network(mesh, b1, area, pins, rc, rig)
    uv = limits["threshold_V"]
    required = limits["required_U5_V"]
    power = np.zeros(7)
    power[:3] = [
        limits["regulators_V"][name]["maximum_dc"] * amp / EFF
        for name, amp in zip(("CORE", "IO", "AUX"), LOADS, strict=True)
    ]
    normal = power.copy()
    normal[:4] += OVERHEAD / 4

    def margins(q):
        return {
            name: 1000 * val
            for name, val in {
                "priority": q["PR1_top_V"] - PR_MIN,
                "efuse": q["U2_IN_V"] - 2.7,
                "recover": q["NT8_V"] - uv["maximum_release"] - SENSE_ERROR,
                "hold": q["NT8_V"] - uv["maximum_fall"] - SENSE_ERROR,
                "aux": q["U5_IN_V"] - required - 0.005,
            }.items()
        }

    q = state(normal, source, extra * 0.001)
    q["margins_mV"] = margins(q)
    low, high = 2.80, 3.45
    for _ in range(34):
        mid = (low + high) / 2
        if min(margins(state(normal, mid)).values()) >= 0:
            high = mid
        else:
            low = mid
    cut = state(normal, high)
    assert abs(margins(cut)["recover"]) < 1e-6
    floor = high + cut["total_A"] * extra * 0.001
    assert abs(margins(state(normal, floor, extra * 0.001))["recover"]) < 1e-6
    # Move the entire fixed overhead to one input at a time as a sensitivity check.
    sensitivity = []
    for i in range(6):
        var = power.copy()
        var[i] += OVERHEAD
        sensitivity.append(margins(state(var, source, extra * 0.001))["recover"])
    return {
        "pins": pins,
        "positive_contact_mOhm": dict(zip(FINGERS, rc * 1000, strict=True)),
        "pin_A_if_card_700mA": dict(zip(pins, stress, strict=True)),
        "bench": rig,
        "upstream_V": source,
        "external_mOhm": extra,
        "differential_contact_and_positive_copper_mOhm": rpath,
        "at_load": q,
        "release_floor_V": floor,
        "current_at_floor_A": cut["total_A"],
        "additional_series_budget_mOhm": 1000 * (source - floor) / cut["total_A"],
        "overhead_cases_recovery_mV": sensitivity,
        "max_NT8_minus_U5_at_700mA_mV": mismatch * 1000,
        "U5_falling_margin_mV": (uv["minimum_fall"] - SENSE_ERROR - 0.005 - mismatch - required) * 1000,
    }


def cases(mesh, b1, small):
    lm = limits(small)
    variants = {
        "X61_3": (MAIN, 50),
        "X61_aged": (MAIN, 100),
        "X61_5": (FINGERS, 50),
        "B1_55": (FINGERS, 55, 3.3165, True),
        "B1_75": (FINGERS, 75, 3.3165, True),
        "B1_low": (FINGERS, 55, 3.003, True),
    }
    for pin in MAIN:
        variants["X61_open_" + pin] = (tuple(i for i in MAIN if i != pin), 50)
        variants["X61_low_R_" + pin] = (MAIN, [20 if i == pin else 100 for i in FINGERS])
    for pin in FINGERS:
        variants["B1_open_" + pin] = (tuple(i for i in FINGERS if i != pin), 75, 3.3165, True)
    variants["B1_low_75"] = (FINGERS, 75, 3.003, True)
    for contact in (50, 100):
        for r in (25, 33, 36, 50, 75, 100):
            variants[f"X61_{contact}_{r}"] = (MAIN, contact, SUPPLY, False, r)
    out = {}
    for name, args in variants.items():
        coarse, fine = [scenario(mesh, b1, a, lm, *args) for a in MESHES]
        error = abs(coarse["release_floor_V"] - fine["release_floor_V"]) * 1e3
        fine["mesh_floor_delta_mV"] = error
        assert error < 1
        out[name] = fine
    return {"limits": lm, "cases": out}


def contact_stress(mesh, b1):
    from itertools import combinations

    rows = []
    for count in (5, 4):
        for pins in combinations(FINGERS, count):
            for low in pins:
                rc = np.array([0 if i == low else 0.075 for i in FINGERS])
                shares = network(mesh, b1, MESHES[-1], pins, rc, True)[-1]
                assert abs(sum(shares) - 0.7) < 1e-10
                rows.append(
                    {
                        "mated": pins,
                        "ideal": low,
                        "peak_A": max(shares),
                        "pin_A": dict(zip(pins, shares, strict=True)),
                    }
                )
    assert len(rows) == 25
    return {"cases": len(rows), "worst_at_700mA": max(rows, key=lambda r: r["peak_A"])}


def run(work, cli):
    for net, bad in [(SLOT, ("U33", "5")), (SEL, ("U2", "1"))]:
        try:
            solve_sheet(None, None, net, [], [bad])
        except ValueError as err:
            assert "logic pin" in str(err)
        else:
            raise AssertionError(bad)
    b1 = bench(work)
    out = {
        "scope": "DC comparison only. No measured host, startup, local ground model on A3 or approval.",
        "assumptions": {
            "output_A": dict(zip(("CORE", "IO", "AUX"), LOADS, strict=True)),
            "efficiency": EFF,
            "overhead_W": OVERHEAD,
            "U33_ohm": U33,
            "U2_ohm": U2,
            "PR1_A": DIVIDER,
            "mux_A": MUX_IQ,
            "efuse_plus_other_A": AUXILIARY,
            "led_A": LED,
            "GND_ripple_other_V": OTHER_V,
            "B1_allocation_A": B_LOCAL.tolist(),
            "A3": {
                "temperature_C": 85,
                "inner_um": 24.9,
                "outer_um": 28,
                "wall_um": 16,
                "width_factor": 0.95,
            },
        },
        "B1": b1,
    }
    for small in (False, True):
        path, check = validate(work, cli, small)
        mesh = extract(pcb.LoadBoard(str(path)), path)
        if small:
            for area in mesh:
                for n in STAGES:
                    for x in ["transfer_mOhm", "sense_mOhm"]:
                        a, b = (item[area][n][x] for item in (mesh, out["copper"]))
                        if x == "sense_mOhm":
                            a, b = list(a.values()), list(b.values())
                        np.testing.assert_allclose(a, b, atol=1e-6, rtol=0)
        else:
            out["copper"] = mesh
            out["B1_contact_sensitivity"] = contact_stress(mesh, b1)
            out["artwork_mV"] = {}
            for area in MESHES:
                sel = np.array(mesh[str(area)][SEL]["transfer_mOhm"]) @ [0.80, 0.002, 0]
                out["artwork_mV"][str(area)] = {
                    "ideal_5": network(mesh, b1, area, FINGERS, np.zeros(5), False)[1] * 0.8,
                    "ideal_3": network(mesh, b1, area, MAIN, np.zeros(5), False)[1] * 0.8,
                    "selected": sel[0],
                }
            fine = out["artwork_mV"]["0.02"]
            np.testing.assert_allclose(
                [fine["ideal_5"], fine["selected"]], [13.028818, 13.1665612], rtol=0, atol=0.000001
            )
        report = cases(mesh, b1, small)
        key = "small" if small else "base"
        out[key] = {"validation": check, **report}
        c = report["cases"]
        assert c["B1_75"]["at_load"]["total_A"] < 0.5
        assert c["X61_3"]["U5_falling_margin_mV"] > 0
        assert (
            c["X61_100_100"]["at_load"]["margins_mV"]["recover"]
            < 0
            < c["X61_100_100"]["at_load"]["margins_mV"]["hold"]
        )
        print(key, len(c), "cases, X61 mV:", c["X61_3"]["at_load"]["margins_mV"]["recover"], flush=True)
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("docs/data/a3-ntc-slot-input.json"))
    parser.add_argument("--cli", type=Path, default=Path(sys.executable).with_name("kicad-cli.exe"))
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        report = run(Path(work), args.cli)
    args.output.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(args.output)
