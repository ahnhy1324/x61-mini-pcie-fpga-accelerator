"""Check AUX R2 lands and compare its reference planes with the pre-edit board."""

import json
from collections import Counter, defaultdict
from math import dist
from pathlib import Path

import pcbnew as pcb
from audit_card_environment import audit, xy
from audit_pcb_track_angles import sharp_track_joins
from check_a3_drill_envelope import MM, CircleAperture, Flash, GerberFile, at
from check_a3_ntc_process import csv_text, via_bores_in_lands
from check_a3_ntc_routes import high_speed
from check_a3_ntc_slot import RFQ
from clean_a3_ntc_overlaps import runs
from reinforce_a3_ntc_aux import MOVES

DATA = Path("docs/data/a3-ntc-aux-vias.json")
ART = RFQ.parent / "A3-NTC-AUX-vias.svg"


def planes(before, after, *, local_divider=False):
    a, b = audit(before), audit(after)

    def windows(obj):
        return {
            (r["net"], r["signal_layer"], r["reference_layer"]): r
            for r in obj["sensitive_reference_plane_windows"]
        }

    new, prior = windows(b), windows(a)
    assert len(prior) == 61
    # After moving the divider, the same In4 corridor carries the Kelvin side.
    # Compare its projection to the old In4 trace directly. No budget transfer from In5.
    removed = set()
    if local_divider:
        sense = "SENSE_SERDES_2V5"
        old_key = sense, "In4.Cu", "In6.Cu"
        new_key = "KELVIN_SERDES_2V5", "In4.Cu", "In6.Cu"
        removed = {old_key, (sense, "In5.Cu", "In6.Cu")}
        timer = ("CT_AUX_PG", "B.Cu", "In6.Cu")
        assert prior.keys() - new.keys() == removed and new.keys() - prior.keys() == {new_key, timer}
        assert new[timer]["centerline_gap_outside_explicit_launches_mm"] == 0
        prior[timer] = {"centerline_gap_outside_explicit_launches_mm": 0}
        prior[new_key] = prior.pop(old_key)
        prior.pop((sense, "In5.Cu", "In6.Cu"))
    assert new.keys() == prior.keys()
    key = "centerline_gap_outside_explicit_launches_mm"
    fast = [r for r in new.values() if r["group"] in ("PCIe_data", "REFCLK")]
    assert len(fast) == 18 and not any(r[key] for r in fast)
    assert all(v[key] <= prior[k][key] for k, v in new.items())
    regions = {
        r["layer"]: r["positive_ground_copper_regions"]
        for r in b["saved_ground_planes"]
        if r["layer"].startswith("In")
    }
    assert regions == {"In1.Cu": 1, "In6.Cu": 1}
    return {
        "contiguous": regions,
        "windows": len(new),
        **(
            {
                "replaced_projections": sorted(removed),
                "added_projection": new_key,
                "timer_projection": new[timer],
            }
            if local_divider
            else {}
        ),
        "pcie_refclk": len(fast),
        "ground_missing_outside_launch_mm": max(r[key] for r in fast),
        "centerline_increases": 0,
        "remaining_gaps": [{"net": k[0], "layer": k[1], "mm": v[key]} for k, v in new.items() if v[key]],
        "switch_min_mm": min(r["edge_clearance_mm"] for r in b["switch_to_sensitive_clearance"]),
        "review_topics": sorted({r["topic"] for r in b["findings"]}),
    }


def unsupported_ends(board, lines):
    """Reject tracks terminating only by their round caps. Branches may land on fills or track interiors."""
    from audit_card_environment import polyset, positive_copper
    from shapely import Point

    ends = Counter((t.GetNetname(), t.GetLayer(), xy(p)) for t in lines for p in (t.GetStart(), t.GetEnd()))
    lands = defaultdict(list)
    for p in [*board.GetPads(), *board.GetTracks()]:
        if p.Type() != pcb.PCB_TRACE_T:
            lands[p.GetNetname()].append(p)
    count = 0
    for t in lines:
        net, layer = t.GetNetname(), t.GetLayer()
        for p in (t.GetStart(), t.GetEnd()):
            if ends[net, layer, xy(p)] > 1:
                continue
            if any(q.IsOnLayer(layer) and q.HitTest(p) for q in lands[net]):
                continue
            pt = Point(xy(p))
            if any(
                z.IsOnLayer(layer)
                and z.GetNetname() == net
                and not z.GetIsRuleArea()
                and polyset(z.GetFilledPolysList(layer)).intersects(pt)
                for z in board.Zones()
            ):
                continue
            if any(
                o.GetLayer() == layer
                and o.GetNetname() == net
                and o != t
                and positive_copper(o, layer).distance(pt) < 0.00001
                for o in lines
            ):
                continue
            count += 1
    return count


def routing(board):
    lines = [t for t in board.GetTracks() if t.Type() == pcb.PCB_TRACE_T]
    for t in lines:
        x, y = xy(t.GetStart())
        u, v = xy(t.GetEnd())
        assert t.GetLength() > 0 and min(abs(x - u), abs(y - v), abs(abs(x - u) - abs(y - v))) <= 1.01e-6
    return {
        "traces": len(lines),
        "unsupported_ends": unsupported_ends(board, lines),
        "below_100um": sum(t.GetLength() < 100000 for t in lines),
        "below_50um": sum(t.GetLength() < 50000 for t in lines),
        "sharp_joins": len(list(sharp_track_joins(board))),
        "overlaps": len(list(runs(board))),
    }


def check_lands(layers, vias, files):
    checks = {}
    for i, (lid, name) in enumerate(layers, 1):
        plot = GerberFile.from_string(
            files["CAM/x61_accel-" + name.replace(".", "_") + ".gbr"].decode("ascii")
        )
        assert plot.file_attrs[".FileFunction"][:2] == ("Copper", f"L{i}")
        flashes = Counter()
        for obj in plot.objects:
            if (
                isinstance(obj, Flash)
                and isinstance(obj.aperture, CircleAperture)
                and dict(obj.aperture.attrs or ()).get(".AperFunction") == ("ViaPad",)
            ):
                f = obj.converted(MM)
                assert f.polarity_dark
                flashes[at(f.x, -f.y), round(f.aperture.diameter, 6)] += 1
        assert flashes == Counter((p, pcb.ToMM(v.GetWidth(lid))) for p, v in vias.items())
        checks[name] = sum(flashes.values())
    return checks


def verify(root, files, records):
    before, after = [root / p / "x61_accel.kicad_pcb" for p in ("before", "local")]
    a, b = [pcb.LoadBoard(str(p)) for p in (before, after)]
    old, old_ol = via_bores_in_lands(a)
    vias, overlap = via_bores_in_lands(b)
    assert {MOVES.get(k, k): v for k, v in old_ol.items()} == overlap
    assert high_speed(a) == high_speed(b)

    def pads(bb):
        return Counter(
            (
                p.GetParentFootprint().GetReference(),
                p.GetNumber(),
                p.GetNetname(),
                xy(p.GetPosition()),
                tuple(pcb.ToMM(p.GetSize())),
            )
            for p in bb.GetPads()
        )

    assert pads(a) == pads(b)
    layers = [(l, b.GetLayerName(l)) for l in b.GetEnabledLayers().CuStack()]
    report = {
        "revision": "NTC-AUX-EVAL / via revision 2",
        "before": routing(a),
        "after": routing(b),
        "fast_items": sum(high_speed(a).values()),
        "pads": sum(pads(b).values()),
        "flashes": check_lands(layers, vias, files),
    }
    assert report["after"]["sharp_joins"] == report["after"]["overlaps"] == 0
    assert not report["after"]["unsupported_ends"]
    reverse = {v: k for k, v in MOVES.items()}
    evidence = []
    for r in records:
        p = float(r["CAD x mm"]), float(r["CAD y mm"])
        cam = float(r["CAM x mm"]), -float(r["CAM y mm"])
        q = reverse.get(p, p)
        v, prior = vias[p], old[q]
        assert prior.GetDrillValue() == v.GetDrillValue() and prior.GetNetname() == v.GetNetname()
        delta = [l for idx, l in layers if v.GetWidth(idx) > prior.GetWidth(idx)]
        assert all(v.GetWidth(idx) >= prior.GetWidth(idx) for idx, l in layers)
        row = {
            "net": v.GetNetname(),
            "old_x_mm": q[0],
            "old_y_mm": q[1],
            "x_mm": p[0],
            "y_mm": p[1],
            "shift_um": round(dist(q, p) * 1000, 5),
            "expanded_layers": " ".join(delta),
            "count": len(delta),
            "lands": " / ".join(sorted(overlap.get(p, ()))),
            "drill_rounding_um": round(dist(p, cam) * 1000, 6),
        }
        for tool in (32, 40, 50):
            # KiCad uses a 1 um drill grid. Use actual drill centres for the revised board.
            old_ring = (min(prior.GetWidth(idx) for idx, _ in layers) - prior.GetDrillValue()) / 2000 - dist(
                q, [round(z, 3) for z in q]
            ) * 1000
            row[f"old_ring_{tool}_um"] = round(old_ring - tool / 2 - 20, 5)
            row[f"ring_{tool}_um"] = round(float(r[f"ring + {tool}um"]) * 1000 - 20, 5)
            row[f"gap_{tool}_um"] = round(float(r[f"gap + {tool}um"]) * 1000 - dist(p, cam) * 1000, 5)
        evidence.append(row)
    report.update(
        vias=len(evidence),
        expanded=sum(bool(r["count"]) for r in evidence),
        edits=sum(r["count"] for r in evidence),
        moved=sum(r["shift_um"] > 0 for r in evidence),
        max_shift_um=max(r["shift_um"] for r in evidence),
        moved_in_pad=sum(bool(r["lands"]) and r["shift_um"] > 0 for r in evidence),
        bore_overlap=len(overlap),
    )
    assert (report["expanded"], report["edits"], report["moved"]) == (264, 735, 23)
    cases = {}
    for tool in (32, 40, 50):
        key = f"ring_{tool}_um"
        limited = min(evidence, key=lambda r: r[key])
        cases[str(tool)] = {
            "old_below": sum(r["old_" + key] < 76.2 for r in evidence),
            "below": sum(r[key] < 76.2 for r in evidence),
            "old_min_um": min(r["old_" + key] for r in evidence),
            "min_um": limited[key],
            "ring_at_mm": [limited["x_mm"], limited["y_mm"]],
            "gap_um": min(r[f"gap_{tool}_um"] for r in evidence),
        }
    assert not cases["40"]["below"] and cases["40"]["gap_um"] >= 152.4
    report.update(tool_added_um=cases, radial_loss_um=20, threshold_um=76.2, planes=planes(before, after))
    files["Checks/AUX-via-changes.csv"] = csv_text(evidence)
    DATA.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    files["Checks/" + DATA.name] = DATA.read_bytes()
    print("AUX via scenarios", cases, flush=True)
