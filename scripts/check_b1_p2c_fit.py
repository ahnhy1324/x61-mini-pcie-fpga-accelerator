"""Read back B1.12 through B1.14 assemblies or test TE 2041262 against the selected card's J1 flashes."""

import argparse
import json
import re
import tempfile
import zipfile
from pathlib import Path

from build_bench_mechanics import (
    BRepAlgoAPI_Common,
    BRepCheck_Analyzer,
    BRepGProp,
    GProp_GProps,
    TopAbs_SOLID,
    TopExp_Explorer,
    bbox,
    read_step_instances,
    transform,
)
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from OCP.gp import gp_GTrsf
from OCP.STEPControl import STEPControl_Reader
from package_b1_p2c import BENCH, P2


def solids(shape):
    it = TopExp_Explorer(shape, TopAbs_SOLID)
    while it.More():
        yield it.Current()
        it.Next()


def readback(out, mode):
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(out / f"assembly-{mode}.step.zip") as z:
        name = z.extract(f"assembly-{mode}.step", tmp)
        reader = STEPControl_Reader()
        if int(reader.ReadFile(name)) != 1 or reader.TransferRoots() != 1:
            raise ValueError(name)
        shape = reader.OneShape()
        del reader
        if shape.IsNull():
            raise ValueError("Empty assembly")
    large = []
    n = 0
    for solid in solids(shape):
        n += 1
        a = bbox(solid)
        if a[3] - a[0] > 25 and a[4] - a[1] > 40:
            large.append([round(i, 4) for i in a])
    pi = 12 if mode == "mini" else 104
    expected = [
        [0, 0, 0, 190, 235, 3],
        [20, 112, 13.1058, 170, 220, 14.6],
        [pi, 15, 13, pi + 56, 100, 14.276],
    ]
    if mode == "mini":
        expected.append([27, 148, 19, 57, 198.95, 19.9488])
    if sorted(large) != sorted(expected) or not BRepCheck_Analyzer(shape).IsValid():
        raise ValueError((mode, large))
    return {
        "mode": mode,
        "solids": n,
        "boards_and_base_mm": large,
        "envelope_mm": bbox(shape),
        "valid": True,
    }


def fingers(z, xy):
    result = {}
    for side in "FB":
        cu = z.read(f"CAM/x61_accel-{side}_Cu.gbr").decode().replace("\r", "")
        assert "%FSLAX46Y46*%" in cu and "%MOMM*%" in cu
        apertures = dict(re.findall(r"%ADD(\d+)R,([^*]+)\*%", cu))
        aperture = pin = None
        for line in cu.splitlines():
            if match := re.fullmatch(r"D(\d+)\*", line):
                aperture = match[1]
            if line.startswith("%TO.P,"):
                pin = None
                if line.startswith("%TO.P,J1,"):
                    pin = int(line.split(",")[2].split("*")[0])
            if pin and (match := re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line)):
                assert apertures[aperture] == "0.600000X2.400000"
                assert side == ("F" if pin % 2 else "B") and pin not in result
                result[pin] = (xy[0] + int(match[1]) / 1e6, xy[1] + int(match[2]) / 1e6)
                pin = None
    assert set(result) == set(range(1, 53))
    return result


def check(out):
    r = json.loads((out / "mechanics.json").read_bytes())
    xy = r["geometry_checks"]["mini_card_support_alignment"]["translation_xy_mm"]
    rev = r["carrier_revision"]
    assert rev in ("B1.12", "B1.13", "B1.14")
    bench = BENCH if rev == "B1.12" else BENCH.with_name(f"{rev}-MINI-POR.zip")
    selected = r["input_pcbs"]["card"]
    member = selected["assembly_step"]
    path, expected = {
        "A3 R4.10-P2C": (P2, "Assembly/P2.step"),
        "A3 R4.10-P2D": (P2.with_name("A3-NTC-RAMP-R4-P2D.zip"), "Assembly/P2D.step"),
    }[selected["revision"]]
    assert member == expected and path.name == Path(selected["package"]).name
    with tempfile.TemporaryDirectory() as work, zipfile.ZipFile(path) as a, zipfile.ZipFile(bench) as b:
        board, _ = read_step_instances(Path(a.extract(member, work)))
        _, parts = read_step_instances(Path(b.extract(f"Assembly/{rev}-assembly.step", work)))
        pads = fingers(a, xy)
    socket = transform(parts["JM1"][1], (-40, 280, 13.1058))
    body = transform(board, (*xy, 0))
    assert bbox(body) == [27, 148, 0, 57, 198.95, 0.9488]

    def simulate(thickness, seat):
        tr = gp_GTrsf()
        tr.SetValue(3, 3, thickness / 0.9488)
        tr.SetValue(3, 4, 14.6 + seat)
        shape = (
            BRepBuilderAPI_GTransform(body, tr, True).Shape()
            if thickness != 0.9488
            else transform(body, (0, 0, 14.6 + seat))
        )
        c = BRepAlgoAPI_Common(shape, socket)
        if not c.IsDone():
            raise ValueError("intersection")
        hits = {}
        other = []
        vol = 0
        for solid in solids(c.Shape()):
            props = GProp_GProps()
            BRepGProp.VolumeProperties_s(solid, props)
            vol += props.Mass()
            bounds = bbox(solid)
            x, y, l, u, v, h = bounds
            # A box spanning multiple fingers or outside its face cannot be a single point of contact.
            match = [
                (pin, min(x - px + 0.3, px + 0.3 - u), min(y - py + 1.2, py + 1.2 - v))
                for pin, (px, py) in pads.items()
                if px - 0.3 <= x <= u <= px + 0.3
                and py - 1.2 <= y <= v <= py + 1.2
                and (l > 14.6 + seat + thickness / 2 if pin % 2 else h < 14.6 + seat + thickness / 2)
            ]
            if len(match) == 1 and u - x <= 0.151:
                pin, dx, dy = match[0]
                if pin in hits:
                    raise ValueError(pin)
                hits[pin] = {"box_mm": bounds, "x_margin_mm": round(dx, 6), "y_margin_mm": round(dy, 6)}
            else:
                other.append(bounds)
        return {
            "tab_mm": thickness,
            "seat_mm": seat,
            "common_mm3": round(vol, 6),
            "single_finger_boxes": len(hits),
            "other_boxes_mm": sorted(other),
            "all_52": set(hits) == set(pads) and not other,
        }, hits

    step, hits = simulate(0.9488, 4.40)
    assert (
        step["all_52"]
        and abs(
            step["common_mm3"]
            - r["geometry_checks"]["mini_mated_interface"]["card_dielectric_to_jm1_common_volume_mm3"]
        )
        < 0.0001
    )
    tabs = [0.9, 1.0188, 1.1] if rev == "B1.12" else [0.9, 0.95, 1.0, 1.0188, 1.04, 1.1]
    cases = [simulate(t, h)[0] for t in tabs for h in [4.35, 4.375, 4.39, 4.40, 4.41]]
    assert all(c["all_52"] for c in cases if c["tab_mm"] == 1.0188 and c["seat_mm"] >= 4.39)
    return {
        "reference": "Rigid board lower face above carrier STEP dielectric. Actual support seat depends on surface stack, solder, tilt and hardware.",
        "step": step,
        "finger_centres_mm": pads,
        "step_contacts": hits,
        "cases": cases,
        "measured": False,
        "limitations": "Uniform Z extrusion of the board outline. No spring deflection, bevel, tolerances or mating force model. A single box per pad is not proof of contact.",
    }


def supports(out):
    """Removable shims, no PCB change. Same OD and bore as the solid placeholder."""
    import math

    from build_bench_mechanics import dxf, ring, write_step

    target = out / "supports"
    target.mkdir(exist_ok=True)
    dxf(target / "H1-H2-annulus.dxf", [], [{"x": 0, "y": 0, "d": size} for size in (4.50, 2.70)])
    result = []
    for name, height in [
        ("insulator", 4.35),
        ("shim-25um", 0.025),
        ("shim-50um", 0.05),
        ("shim-75um", 0.075),
    ]:
        f = target / (name + ".step")
        write_step(f, ring(0, 0, 0, 4.50, 2.70, height))
        # Read the newly exported file directly. Do not accept a failed translation.
        step = STEPControl_Reader()
        if int(step.ReadFile(str(f))) != 1 or step.TransferRoots() != 1:
            raise ValueError(name)
        part = step.OneShape()
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(part, props)
        assert BRepCheck_Analyzer(part).IsValid()
        assert bbox(part) == [-2.25, -2.25, 0, 2.25, 2.25, height]
        assert math.isclose(props.Mass(), math.pi * (2.25**2 - 1.35**2) * height, abs_tol=1e-7)
        result.append(
            [
                name,
                "PEEK" if name == "insulator" else "insulating polyimide film without adhesive",
                2,
                height,
                4.50,
                2.70,
                "base" if name == "insulator" else "select at most one per side after measuring free seat",
            ]
        )
    import csv

    with (target / "options.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["part", "material", "pair_qty", "thickness_mm", "OD_mm", "ID_mm", "use"])
        writer.writerows(result)
    return {"options": len(result), "readback": True, "nominal_combination": ["insulator", "shim-50um"]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("task", choices=["mini", "cem", "fit", "supports"])
    args = cli.parse_args()
    if args.task == "supports":
        result = supports(args.output)
    else:
        result = check(args.output) if args.task == "fit" else readback(args.output, args.task)
    print(str(result)[:312])
    (args.output / (args.task + "-check.json")).write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
