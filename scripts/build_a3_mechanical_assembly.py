"""Apply drawing dimensions to the current A3 assembly for interference review."""

import argparse
from collections import Counter
import json
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_a3_first_article_fit import SOURCE
from check_a3_x61_fit import ROOT, name, read_step, read_step_instances, rows

from OCP.BRep import BRep_Builder
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopoDS import TopoDS_Compound
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Vec

DRAWINGS = ROOT / 'review/assets/manufacturing'
OUTPUT = DRAWINGS / 'a3-60r-mechanical-assembly.step'
REPORT = ROOT / 'docs/data/a3-mechanical-assembly.json'
PREVIEW = DRAWINGS / 'a3-60r-mechanical-bottom.png'
U22 = 'SN74HCS08PWR'
SAM = {'CL21A475KOCLRNC', 'CL21A226MOCLRNC'}
CHANGE = {'U22', 'C94', 'C132', 'C133', 'C137', 'C138', 'C139'}

COLORS = {
    'case': (.09, .11, .14),
    'ceramic': (.64, .42, .26),
    'lead': (.73, .75, .77),
}


def box(x, y, z, w, d, h):
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), w, d, h).Shape()


def cap():
    # Package maximums, including the end caps. The notional 0.50 mm wrap
    # position is within the drawing tolerance and is for visual context.
    return [(box(-.60, -.725, 0, 1.20, 1.45, .95), 'ceramic'),
            (box(-1.10, -.725, 0, .50, 1.45, .95), 'lead'),
            (box(.60, -.725, 0, .50, 1.45, .95), 'lead')]


def tssop():
    # PW0014A overall limits. Leads are shown with a simple gull-wing section.
    # Toe-to-heel shape and exposed solder are evaluated on real assemblies.
    body = box(-2.25, -2.55, .15, 4.50, 5.10, 1.05)
    dimple = BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(-1.60, 1.85, 1.17), gp_Dir(0, 0, 1)), .24, .10).Shape()
    body = BRepAlgoAPI_Cut(body, dimple).Shape()
    parts = [(body, 'case')]
    lead_side = [(2.25, .40), (2.70, .40), (2.90, .10), (3.30, .10),
                 (3.30, 0), (2.80, 0), (2.60, .30), (2.25, .30)]
    for pin in range(1, 15):
        side = -1 if pin <= 7 else 1
        y = (4-pin)*.65 if pin <= 7 else (pin-11)*.65
        outline = BRepBuilderAPI_MakePolygon()
        for x, z in lead_side:
            outline.Add(gp_Pnt(side*x, y-.15, z))
        outline.Close()
        face = BRepBuilderAPI_MakeFace(outline.Wire()).Face()
        parts.append((BRepPrimAPI_MakePrism(face, gp_Vec(0, .30, 0)).Shape(), 'lead'))
    return parts


def replace_document_models(source, target, mpn):
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    assert reader.ReadFile(str(source)) == IFSelect_RetDone
    doc = TDocStd_Document(TCollection_ExtendedString('BinXCAF'))
    assert reader.Transfer(doc)
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    roots = TDF_LabelSequence()
    shapes.GetFreeShapes(roots)
    assert roots.Length() == 1
    root = roots.Value(1)
    components = TDF_LabelSequence()
    shapes.GetComponents_s(root, components, False)
    instances = {}
    for i in range(1, components.Length()+1):
        label = components.Value(i)
        model = TDF_Label()
        assert shapes.GetReferredShape_s(label, model)
        instances[name(label)] = model
    assert {ref for ref, part in mpn.items() if part in SAM | {U22}} == CHANGE
    assert all(ref in instances for ref in CHANGE)
    by_shape = Counter(model.Tag() for model in instances.values())
    assert by_shape[instances['U22'].Tag()] == 1
    assert len({instances[ref].Tag() for ref in CHANGE - {'U22'}}) == 1
    assert by_shape[instances['C94'].Tag()] == 6
    for ref, code, solids in [('U22', 'TI_PW0014A_MAX', tssop()), ('C94', 'SAMSUNG_0805_LOW_PROFILE_MAX', cap())]:
        label = instances[ref]
        builder, assembly = BRep_Builder(), TopoDS_Compound()
        builder.MakeCompound(assembly)
        for solid, _ in solids:
            assert BRepCheck_Analyzer(solid).IsValid()
            builder.Add(assembly, solid)
        shapes.SetShape(label, assembly)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(code))
        # The underlying package is a single shared prototype. Assign its
        # solid colors to the new subshapes without touching the other parts.
        for solid, role in solids:
            child = shapes.AddSubShape(label, solid)
            if not child.IsNull():
                color = Quantity_Color(*COLORS[role], Quantity_TOC_RGB)
                colors.SetColor(child, color, XCAFDoc_ColorType.XCAFDoc_ColorGen)
    TDataStd_Name.Set_s(root, TCollection_ExtendedString('A3_60R_MECHANICAL_MAX_DIMENSIONS'))
    shapes.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    assert writer.Transfer(doc, STEPControl_AsIs) and writer.Write(str(target)) == IFSelect_RetDone


def compare(source, corrected, mpn):
    laminate, before = read_step(source)
    next_laminate, after = read_step(corrected)
    assert before.keys() == after.keys() == mpn.keys()
    assert laminate == next_laminate
    assert {ref for ref in before if before[ref] != after[ref]} == CHANGE
    report = {}
    for ref in sorted(CHANGE):
        old_class, old = before[ref]
        new_class, new = after[ref]
        length, width, height = (6.60, 5.10, 1.20) if ref == 'U22' else (1.45, 2.20, .95)
        x0, y0, z0, x1, y1, z1 = new
        assert [round(d, 6) for d in (x1-x0, y1-y0, z1-z0)] == [length, width, height]
        assert isclose(x0+x1, old[0]+old[3], rel_tol=0, abs_tol=1e-6)
        assert isclose(y0+y1, old[1]+old[4], rel_tol=0, abs_tol=1e-6)
        assert isclose(z1, old[5], rel_tol=0, abs_tol=1e-6)
        report[ref] = {'mpn': mpn[ref], 'old_model': old_class, 'new_model': new_class,
                       'old_xyz_bounds_mm': old, 'new_xyz_bounds_mm': new,
                       'below_laminate_mm': round(laminate[2]-z0, 6)}
    return {
        'source_archive': SOURCE.name, 'source_member': 'Assembly/A3-60R-assembly.step',
        'model_count': len(after), 'unchanged_model_bounds': len(after)-len(report),
        'laminate_bounds_mm': laminate, 'updated_parts': report,
        'sources': {
            U22: 'https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf#page=30',
            'CL21A475KOCLRNC': 'https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber=CL21A475KOCLRN',
            'CL21A226MOCLRNC': 'https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21A226MOCLRNC_Spec.pdf#page=1',
        },
    }


def render(path):
    from build_bench_mechanics import mesh, vtk

    board, parts = read_step_instances(OUTPUT)
    changed = CHANGE
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(.95,.97,.98)
    items = [(board,(.15,.38,.34))]
    items.extend((s, (.85,.41,.19) if ref in changed else (.44,.54,.56)) for ref, (_, s) in parts.items())
    for shape,color in items:
     data = mesh(shape)
     mapper = vtk.vtkPolyDataMapper()
     mapper.SetInputData(data)
     actor = vtk.vtkActor()
     actor.SetMapper(mapper)
     actor.GetProperty().SetColor(*color)
     actor.GetProperty().SetSpecular(.18)
     actor.GetProperty().SetSpecularPower(20)
     renderer.AddActor(actor)
    cam = renderer.GetActiveCamera()
    cam.SetFocalPoint(115,-95,-.1)
    cam.SetPosition(122,-122,-92)
    cam.SetViewUp(0, 1, 0)
    cam.ParallelProjectionOn()
    cam.SetParallelScale(29)
    renderer.ResetCameraClippingRange()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(8)
    window.SetSize(1020,1050)
    window.AddRenderer(renderer)
    window.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetInputBufferTypeToRGB()
    capture.ReadFrontBufferOff()
    capture.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(capture.GetOutputPort())
    writer.Write()
    window.Finalize()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render', action='store_true', help='Also render the underside with VTK')
    args = parser.parse_args()
    with TemporaryDirectory() as temp, ZipFile(SOURCE) as package:
        original = Path(temp) / 'original.step'
        original.write_bytes(package.read('Assembly/A3-60R-assembly.step'))
        mpn = {ref: row['Quote MPN'] for ref, row in
               rows(package.read('Assembly/A3-BOM-QUOTATION.csv'), 'Reference').items()}
        target = Path(temp) / OUTPUT.name
        replace_document_models(original, target, mpn)
        result = compare(original, target, mpn)
        OUTPUT.write_bytes(target.read_bytes())
    REPORT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8', newline='\n')
    if args.render:
        render(PREVIEW)


if __name__ == '__main__':
    main()
