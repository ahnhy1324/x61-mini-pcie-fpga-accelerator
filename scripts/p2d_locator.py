"""OCCT readback of a removable, unloaded locator for P2D cold starts. Uses mm, X right, Y up."""

import json
import math
import sys
from pathlib import Path

from build_bench_mechanics import (
    BRepAlgoAPI_Common,
    BRepCheck_Analyzer,
    BRepGProp,
    GProp_GProps,
    STEPControl_Reader,
    TopAbs_SOLID,
    TopExp_Explorer,
    bbox,
    box,
    cut,
    cyl,
    nearest_clearance,
    read_step_instances,
    ring,
    transform,
    write_step,
)
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS

# Card KiCad top view. Through cuts with R1 internal corners leave a central ventilation window.
SUPPORT = [(102.9, 72.9), (127.1, 72.9)]
GUIDE = "TP11 TP7 TP8 TP9 TP10 TP35 TP36 TP37".split()
Z = 3.0
T = 2.0
# Contour described by tangent points. Signed radii on quadrants are implemented as arc centers.
PROFILES = [
    [
        (100, 70),
        (107.5, 70),
        (107.5, 76.3),
        (108.5, 77.3, 108.5, 76.3),
        (121.5, 77.3),
        (122.5, 76.3, 121.5, 76.3),
        (122.5, 70),
        (130, 70),
        (130, 114.5),
        (100, 114.5),
    ],
    [
        (118, 80.25),
        (119, 79.25, 119, 80.25),
        (127, 79.25),
        (128, 80.25, 127, 80.25),
        (128, 84.5),
        (127, 85.5, 127, 84.5),
        (119, 85.5),
        (118, 84.5, 119, 84.5),
    ],
    [
        (104.5, 91),
        (105.5, 90, 105.5, 91),
        (124.5, 90),
        (125.5, 91, 124.5, 91),
        (125.5, 109.5),
        (124.5, 110.5, 124.5, 109.5),
        (105.5, 110.5),
        (104.5, 109.5, 105.5, 109.5),
    ],
]


def segments(contour):
    for start, stop in zip(contour, contour[1:] + contour[:1]):
        yield (start[0], -start[1]), (stop[0], -stop[1]), (stop[2], -stop[3]) if len(stop) == 4 else None


def solid(poly):
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakeEdge,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_MakeWire,
    )
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.GC import GC_MakeArcOfCircle
    from OCP.gp import gp_Pnt, gp_Vec

    wire = BRepBuilderAPI_MakeWire()
    for a, b, c in segments(poly):
        p, q = (gp_Pnt(*pt, 0) for pt in (a, b))
        if c:
            mid = [z + (x + y - 2 * z) / math.sqrt(2) for x, y, z in zip(a, b, c)]
            curve = GC_MakeArcOfCircle(p, gp_Pnt(*mid, 0), q).Value()
            edge = BRepBuilderAPI_MakeEdge(curve)
        else:
            edge = BRepBuilderAPI_MakeEdge(p, q)
        wire.Add(edge.Edge())
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire.Wire()).Face(), gp_Vec(0, 0, T)).Shape()


def dxf(holes):
    lines = []

    def put(*values):
        for x in values:
            lines.append(str(x))

    put(
        0,
        "SECTION",
        2,
        "HEADER",
        9,
        "$ACADVER",
        1,
        "AC1015",
        9,
        "$INSUNITS",
        70,
        4,
        0,
        "ENDSEC",
        0,
        "SECTION",
        2,
        "ENTITIES",
    )
    for poly in PROFILES:
        for a, b, c in segments(poly):
            if not c:
                put(0, "LINE", 8, "CUT", 10, a[0], 20, a[1], 11, b[0], 21, b[1])
            else:
                u, v = [round(math.degrees(math.atan2(y - c[1], x - c[0]))) % 360 for x, y in (a, b)]
                if (v - u) % 360 != 90:
                    u, v = v, u
                assert (v - u) % 360 == 90
                put(0, "ARC", 8, "CUT", 10, c[0], 20, c[1], 40, 1, 50, u, 51, v)
    for x, y, r in holes:
        put(0, "CIRCLE", 8, "DRILL", 10, x, 20, -y, 40, r)
    put(0, "ENDSEC", 0, "EOF")
    return ("\n".join(lines) + "\n").encode("ascii")


def volume(s):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, props)
    return round(props.Mass(), 6)


def generate(root):
    data = json.loads((root / "charge.json").read_bytes())
    pads = data["pads"]["card"]
    assert [tuple(q[:2]) for q in data["pads"]["card_NPTH_mm"]] == SUPPORT
    holes = [(x, y, 1.2) for x, y in SUPPORT] + [(*pads[k]["xy_mm"], 0.6) for k in GUIDE]
    plate = solid(PROFILES[0])
    for poly in PROFILES[1:]:
        plate = cut(plate, solid(poly))
    for x, y, r in holes:
        plate = cut(plate, cyl(x, -y, -1, r, T + 2))
    file = root / "P2D-locator.step"
    write_step(file, plate)
    (root / "P2D-locator.dxf").write_bytes(dxf(holes))
    reader = STEPControl_Reader()
    assert int(reader.ReadFile(str(file))) == 1 and reader.TransferRoots() == 1
    check = reader.OneShape()
    visitor = TopExp_Explorer(check, TopAbs_SOLID)
    assert visitor.More() and BRepCheck_Analyzer(check).IsValid()
    visitor.Next()
    assert not visitor.More()
    assert abs(volume(plate) - volume(check)) < 0.0001
    faces = TopExp_Explorer(check, TopAbs_FACE)
    circles = []
    while faces.More():
        f = BRepAdaptor_Surface(TopoDS.Face_s(faces.Current()))
        if f.GetType() == GeomAbs_Cylinder:
            g = f.Cylinder()
            circles.append((round(g.Location().X(), 5), round(-g.Location().Y(), 5), round(g.Radius(), 5)))
        faces.Next()
    assert sorted(q for q in circles if q[2] != 1) == sorted(holes) and len(circles) == 20
    plate = transform(check, (0, 0, Z))
    card, models = read_step_instances(root / "Assembly/P2D.step")
    bench, rig = read_step_instances(root / "Assembly/B1.14-M-assembly.step")
    top = bbox(card)[5]
    assert len(models) == 296 and len(rig) == 133
    components = {k: transform(g, (0, 0, -top)) for k, (_, g) in models.items()}
    # Transform B1.14-M into card coordinates with the top laminate of P2D at Z=0.
    move = (33, 11.05, -bbox(bench)[5] - 4.4 - top)
    socket = transform(rig["JM1"][1], move)
    assert abs(bbox(socket)[4] + 116.45) < 0.001
    projections = {k: bbox(g) for k, (_, g) in rig.items() if k != "JM1"}
    # Check every carrier component in an expanded prism around the locator, including the spacers.
    assert all(
        any(
            (
                v[0] + move[0] > 130.5,
                v[3] + move[0] < 99.5,
                v[1] + move[1] > -69.5,
                v[4] + move[1] < -115,
                v[5] + move[2] < -0.5,
            )
        )
        for v in projections.values()
    )
    supports = {str(i): ring(x, -y, 0, 4.5, 2.4, Z) for i, (x, y) in enumerate(SUPPORT)}
    near = nearest_clearance
    tips = {k: cyl(pads[k]["xy_mm"][0], -pads[k]["xy_mm"][1], 0.001, 0.30, Z + T + 1) for k in GUIDE}
    clear = {
        "plate_to_components": near({"plate": plate}, components),
        "spacers_to_components": near(supports, components),
        "plate_to_socket": near({"plate": plate}, {"JM1": socket}),
        "probe_to_plate": near(tips, {"plate": plate}),
        "probe_to_components": near(tips, components),
    }
    assert all(v["distance_mm"] >= 0.2999 for v in clear.values())
    assert clear["plate_to_socket"]["distance_mm"] >= 1.94
    window = box(104.5, -110.5, 0, 21, 20.5, Z + T + 1)
    for case in [plate, *supports.values()]:
        for ref, component in components.items():
            u, v = bbox(case), bbox(component)
            if all(u[i] < v[i + 3] and v[i] < u[i + 3] for i in range(3)):
                assert abs(volume(BRepAlgoAPI_Common(case, component).Shape())) < 1e-7, ref
    for r in ("U1", "J3"):
        env = bbox(components[r])
        block = box(env[0], env[1], 0, env[3] - env[0], env[4] - env[1], Z + T + 1)
        clear["through_to_" + r] = near({"plate": plate}, {r: block})
        assert clear["through_to_" + r]["distance_mm"] > 0.55
    for k in ("C18", "R14", "TP39"):
        x, y = pads[k]["xy_mm"]
        distance = near({k: cyl(x, -y, 0, 0.1, Z + T + 1)}, {"plate": plate})
        assert distance["distance_mm"] > 0.70
        clear["access_" + k] = distance
    assert volume(BRepAlgoAPI_Common(window, components["U1"]).Shape()) > 0
    z = dict(
        plate_mm=bbox(check),
        above_card_mm=Z,
        holes_xy_radius_mm=holes,
        spacers_OD_ID_height_mm=[4.5, 2.4, Z],
        volume_mm3=volume(check),
        card_models=len(models),
        fixture_models=len(rig),
        socket_mm=bbox(socket),
        clearance_mm=clear,
    )
    (root / "fit.json").write_text(json.dumps(z, indent=2) + "\n")
    print(z)


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
