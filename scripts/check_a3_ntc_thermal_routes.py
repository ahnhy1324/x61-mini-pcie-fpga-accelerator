"""Check the six thermal nets in all A3 NTC assemblies, using KiCad 9 Python."""

import json
from collections import defaultdict
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb
from audit_card_environment import positive_copper, xy
from check_card_core_monitor_connectivity import read_netlist
from shapely import union_all

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "review/a3-ntc-push-pull"
PINS = {
    "THERM_NTC": "TH1.1 C170.1 R167.2 R172.2 U45.3 U45.6",
    "THERM_COOL": "U45.1 U44.3 R172.1 R178.1",
    "THERM_WARM": "U45.7 U44.1 R177.1 R179.1",
    "THERM_HOT_REF": "U45.2 R173.2 R174.1",
    "THERM_COLD_REF": "U45.5 R175.2 R176.1 R177.2",
    "CT_THERMAL_OK": "U44.5 C171.1",
}
ASSEMBLIES = [
    ("FIRST-ARTICLE-RFQ", ""),
    ("FIRST-ARTICLE-RFQ", "Small-Lot/"),
    ("R173-71K5-REWORK", ""),
    ("330PF-TIMING-TRIAL", ""),
    ("FTDI-BYPASS-ENGINEERING", ""),
]


def route(board, net, logical):
    """Join positive copper by layer and link its islands only at plated vias."""
    expected = set(PINS[net].split())
    assert expected == {".".join(p) for p in logical}
    pads = {
        p.GetParentFootprint().GetReference() + "." + p.GetNumber(): p
        for p in board.GetPads()
        if p.GetNetname() == net
    }
    assert set(pads) == expected
    assert not any(z.GetNetname() == net for z in board.Zones())
    items = [v for v in board.GetTracks() if v.GetNetname() == net]
    vias = [v for v in items if isinstance(v, pcb.PCB_VIA)]
    wires = [v for v in items if v.Type() == pcb.PCB_TRACE_T]
    assert len(wires) + len(vias) == len(items)
    layers = {}
    links = defaultdict(set)
    for layer in board.GetEnabledLayers().CuStack():
        name = board.GetLayerName(layer)
        tracks = [t for t in wires if t.GetLayer() == layer]
        lands = {k: p for k, p in pads.items() if p.IsOnLayer(layer)}
        if not tracks and not lands:
            continue
        width = 0.125 if net == "THERM_NTC" else 0.1016
        if name.startswith("In"):
            assert {pcb.ToMM(t.GetWidth()) for t in tracks} == {width}
        for t in tracks:
            dx, dy = xy(t.GetEnd() - t.GetStart())
            assert min(abs(dx), abs(dy), abs(abs(dx) - abs(dy))) <= 0.000002
        nodes = {**lands, **{f"via {xy(v.GetPosition())}": v for v in vias}}
        shapes = {k: positive_copper(t, layer) for k, t in nodes.items()}
        copper = union_all([*shapes.values(), *(positive_copper(t, layer) for t in tracks)])
        for island in getattr(copper, "geoms", [copper]):
            connected = {key for key, shape in shapes.items() if island.intersection(shape).area > 1e-8}
            assert connected, (name, net)
            for key in connected:
                links[key].update(connected)
        layers[name] = {
            "widths_mm": sorted({pcb.ToMM(t.GetWidth()) for t in tracks}),
            "sum_of_segments_mm": round(sum(pcb.ToMM(t.GetLength()) for t in tracks), 6),
        }
    reached = set()
    pending = {min(expected)}
    while pending:
        k = pending.pop()
        reached.add(k)
        pending.update(links[k] - reached)
    assert set(links) == reached and expected <= reached, (net, sorted(expected - reached))
    return {"pins": sorted(expected), "vias_mm": sorted(xy(v.GetPosition()) for v in vias), "tracks": layers}


def main():
    rows = []
    reference = None
    open_tests = {}
    for variant, prefix in ASSEMBLIES:
        file = FOLDER / f"A3-NTC-{variant}.zip"
        with ZipFile(file) as z, TemporaryDirectory() as tmp:
            nets, parts = read_netlist(BytesIO(z.read(prefix + "Checks/net.xml")))
            path = z.extract(prefix + "Hardware/Card/x61_accel.kicad_pcb", tmp)
            b = pcb.LoadBoard(str(path))
            value, mpn = (
                ("71.5k 0.1%", "RT0402BRD0771K5L")
                if variant.startswith("R173")
                else ("57.6k 0.1%", "RT0402BRD0757K6L")
            )
            assert parts["R173"][2] == mpn
            for ref, nominal in {
                "R173": value,
                "R172": "464k 1%",
                "R174": "10k 0.1%",
                "U45": "TLV1812DSGR",
                "U44": "TPS3897ADRYR",
                "TH1": "100k NTC 4250K 1%",
            }.items():
                assert parts[ref][0] == nominal == b.FindFootprintByReference(ref).GetValue(), (variant, ref)
            layout = {net: route(b, net, nets[net]) for net in PINS}
            if reference is None:
                reference = layout
                # Exercise real copper discontinuities on the in-memory board only.
                for net in PINS:
                    wire = max(
                        (t for t in b.GetTracks() if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() == net),
                        key=lambda t: t.GetLength(),
                    )
                    record = {
                        "layer": wire.GetLayerName(),
                        "removed_segment_mm": [xy(wire.GetStart()), xy(wire.GetEnd())],
                    }
                    b.Remove(wire)
                    try:
                        route(b, net, nets[net])
                    except AssertionError as err:
                        assert err.args and err.args[0][0] == net and err.args[0][1], err
                        record["unreachable_from_first_pin"] = err.args[0][1]
                    else:
                        raise AssertionError(f"Open trace was missed on {net}")
                    finally:
                        b.Add(wire)
                    open_tests[net] = record
                assert reference == {net: route(b, net, nets[net]) for net in PINS}
            assert reference == layout, variant
            rows.append({"archive": file.name, "folder": prefix, "R173": value, "MPN": mpn})
    result = {
        "assemblies": rows,
        "thermal_paths": reference,
        "simulated_opens": open_tests,
        "hardware_measured": False,
    }
    (ROOT / "docs/data/a3-ntc-thermal-routes.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print("Connected thermal nets verified", len(rows), len(reference))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    main()
