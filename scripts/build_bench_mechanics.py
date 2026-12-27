"""Build the B1 bench baseplate, adjustable bracket and two Pi5 dock views.

Run with Python 3.12 and cadquery-ocp 7.9.3.1.1 / vtk 9.6.2.  The local
build/ocpdeps directory may provide these optional mechanical CAD dependencies.
No KiCad source file is changed.  Vendor STEP is extracted from its official ZIP
into ignored build/; raw large assembly STEP is zipped in review output.
"""
from pathlib import Path
import argparse, csv, hashlib, json, math, os, re, subprocess, sys, zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/ocpdeps'))
from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder,BRep_Tool
from OCP.TopoDS import TopoDS_Shape,TopoDS_Compound,TopoDS
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakePrism
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform,BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Pnt,gp_Vec,gp_Trsf,gp_Ax1,gp_Ax2,gp_Dir
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE,TopAbs_SOLID,TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
import vtk

from check_a3_x61_fit import read_step_instances

OUT=ROOT/'review/3d/bench-mechanics'
TMP=ROOT/'build/bench-mechanics'
KICAD=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
KIPY=KICAD.with_name('python.exe')
PI_ZIP=ROOT/'review/3d/bench-mechanics/vendor/pi5-official-step.zip'
CARD_PCB='hardware/x61_accel_a3/x61_accel.kicad_pcb'
CARRIER_PCB='hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb'
PI_NAME='rpi-5b_no_graphics.step'
PI_SOURCE='https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-010083-CA-1-rpi-5%203D%20STEP%20-%20No%20Graphics%20small%20file.zip'
PI_DRAWING='https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf'
PI_PCIE='https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf'
PLATE_W,PLATE_H,PLATE_T=190.0,235.0,3.0
PCB_TOP=14.6
MINI_SUPPORT_MM = 4.35
MINI_SUPPORT_TOLERANCE_MM = .05
MINI_SCREW_DIAMETER_MM = 2.0
MINI_CARD_HOLE_DIAMETER_TOLERANCE_MM = .10
MINI_CARD_CENTERLINE_FROM_CARRIER_MM = 4.85
PI_OFFSET_Z=12.97 # source board bottom z=.03 -> 10mm above 3mm plate
PI_NORTH_Y=100.0
PI_PCIE_X,PI_PCIE_Y,PI_PCIE_Z=3.0,30.0,5.286
COLORS={'plate':(.64,.69,.75),'carrier':(.27,.48,.34),'pi':(.72,.75,.72),
        'card':(.40,.50,.61),'hardware':(.78,.72,.53),'bracket':(.70,.72,.77),
        'ffc':(.12,.48,.86),'reference':(.25,.58,.78)}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def box(x,y,z,w,h,d):return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),w,h,d).Shape()
def cyl(x,y,z,r,h,axis=(0,0,1)):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(*axis)),r,h).Shape()
def cut(a,b):return BRepAlgoAPI_Cut(a,b).Shape()
def fuse(a,b):return BRepAlgoAPI_Fuse(a,b).Shape()
def transform(s,offset=(0,0,0),angle=0):
    t=gp_Trsf();t.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,0,1)),math.radians(angle))
    t.SetTranslationPart(gp_Vec(*offset));return BRepBuilderAPI_Transform(s,t,True).Shape()
def bbox(s):
    b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b);return [round(v,6) for v in b.Get()]
def compound(shapes):
    b=BRep_Builder();s=TopoDS_Compound();b.MakeCompound(s)
    for q in shapes:b.Add(s,q)
    return s
def read_step(path):
    cache=TMP/(Path(path).stem+'-'+sha(path)[:12]+'.brep')
    if cache.exists():
        s=TopoDS_Shape();BRepTools.Read_s(s,str(cache),BRep_Builder());return s
    r=STEPControl_Reader();status=r.ReadFile(str(path));assert int(status)==1,(path,status)
    r.TransferRoots();s=r.OneShape();BRepTools.Write_s(s,str(cache));return s
def write_step(path,shape):
    assert BRepCheck_Analyzer(shape).IsValid(),path
    w=STEPControl_Writer();w.Transfer(shape,STEPControl_AsIs);w.Write(str(path))
def slot_z(x,y,z1,z2,width,depth):
    r=width/2
    return fuse(fuse(cyl(x,y,z1,r,depth,(1,0,0)),cyl(x,y,z2,r,depth,(1,0,0))),box(x,y-r,z1,depth,width,z2-z1))
def slot_xy(x1,y1,x2,y2,width,z=-1,depth=6):
    assert x1==x2 or y1==y2
    r=width/2;s=fuse(cyl(x1,y1,z,r,depth),cyl(x2,y2,z,r,depth))
    return fuse(s,box(min(x1,x2)-r if x1==x2 else min(x1,x2),min(y1,y2)-r if y1==y2 else min(y1,y2),z,width if x1==x2 else abs(x2-x1),width if y1==y2 else abs(y2-y1),depth))

def pcb_metadata(file):
    code="""import pcbnew as p,json,sys
b=p.LoadBoard(sys.argv[1]);r={}
for f in b.GetFootprints():
 if f.GetReference() in ('H1','H2','H3','H4','H5','H6','JH1','JH2','JM1','JC1'):
  r[f.GetReference()]={'xy':[p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y)],'angle':f.GetOrientationDegrees(),'footprint':str(f.GetFPID().GetLibItemName())}
print(json.dumps(r))"""
    return json.loads(subprocess.check_output([str(KIPY),'-c',code,str(file)],text=True)),sha(file)
def to_plate(x,y):return x-40,280-y


def mini_card_support_alignment(bench):
    code = """import json, pcbnew as p, sys
board = p.LoadBoard(sys.argv[1])
edge = board.FindFootprintByReference('J1')
holes = [{'xy': list(p.ToMM(pad.GetPosition())), 'drill': list(p.ToMM(pad.GetDrillSize()))}
         for pad in edge.Pads() if pad.GetAttribute() == p.PAD_ATTRIB_NPTH]
print(json.dumps(holes))
"""
    holes = json.loads(subprocess.check_output([str(KIPY), '-c', code, str(ROOT / CARD_PCB)], text=True))
    assert len(holes) == 2, holes
    holes.sort(key=lambda hole: hole['xy'][0])
    supports = [tuple(round(value, 6) for value in to_plate(*bench[ref]['xy'])) for ref in ('H1', 'H2')]
    # KiCad STEP uses X right, Y up, with the same absolute origin as this export.
    offsets = [(round(x - hole['xy'][0], 6), round(y + hole['xy'][1], 6))
               for (x, y), hole in zip(supports, holes)]
    assert offsets[0] == offsets[1], (holes, supports)
    nominal_hole = min(min(hole['drill']) for hole in holes)
    radial = (nominal_hole - MINI_SCREW_DIAMETER_MM) / 2
    return {'source_holes_kicad_mm': holes, 'support_centers_plate_mm': supports,
            'translation_xy_mm': list(offsets[0]), 'design_screw_diameter_mm': MINI_SCREW_DIAMETER_MM,
            'minimum_nominal_radial_clearance_mm': round(radial, 4),
            'minimum_radial_clearance_at_card_hole_size_limit_mm':
                round(radial - MINI_CARD_HOLE_DIAMETER_TOLERANCE_MM / 2, 4)}


def nearest_clearance(probes, obstacles):
    """Find the nearest modeled pair using bounding boxes to skip distant solids."""
    probe_boxes = {ref: bbox(shape) for ref, shape in probes.items()}
    obstacle_boxes = {ref: bbox(shape) for ref, shape in obstacles.items()}
    pairs = []
    for probe, a in probe_boxes.items():
        for obstacle, b in obstacle_boxes.items():
            lower_bound = math.hypot(*(max(0, a[i] - b[i+3], b[i] - a[i+3]) for i in range(3)))
            pairs.append((lower_bound, probe, obstacle))
    best, closest = float('inf'), None
    for lower_bound, probe, obstacle in sorted(pairs):
        if lower_bound > best + .000002:
            break
        distance = BRepExtrema_DistShapeShape(probes[probe], obstacles[obstacle])
        if not distance.IsDone():
            raise ValueError(f'STEP distance failed for {probe} and {obstacle}')
        value = distance.Value()
        # OCCT can return a witness on an untrimmed analytic surface outside
        # the other solid. Only separated boxes give an independent lower bound.
        fallback = value + .00001 < lower_bound
        if fallback:
            assert lower_bound > 0
            value = lower_bound
        if value < best:
            best, closest = value, (probe, obstacle, fallback)
    result = {'probe': closest[0], 'obstacle': closest[1], 'distance_mm': round(best, 4)}
    if closest[2]:
        result['method'] = 'conservative separated bounding boxes, not exact solid distance'
        result['bounds_mm'] = [probe_boxes[closest[0]], obstacle_boxes[closest[1]]]
    return result


def mini_interface_checks(alignment, carrier_offset, card_offset, thermal_refs=()):
    carrier_board, carrier_models = read_step_instances(TMP/'carrier-actual.step')
    card_board, card_models = read_step_instances(TMP/'card-actual.step')
    carrier = {ref: transform(solid, carrier_offset) for ref, (_, solid) in carrier_models.items()}
    card = {ref: transform(solid, card_offset) for ref, (_, solid) in card_models.items()}
    card_body = transform(card_board, card_offset)
    sheet = bbox(card_body)
    socket = carrier.pop('JM1')
    socket_bounds = bbox(socket)
    overlap = BRepAlgoAPI_Common(card_body, socket)
    if not overlap.IsDone():
        raise ValueError('STEP solid intersection failed at JM1')
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(overlap.Shape(), props)
    carrier_bottom = bbox(transform(carrier_board, carrier_offset))[2]
    supports = {}
    spacers = {}
    for ref, (x, y) in zip(('H1', 'H2'), alignment['support_centers_plate_mm']):
        spacer = ring(x, y, PCB_TOP, 4.5, 2.7, MINI_SUPPORT_MM)
        spacers[ref] = spacer
        cap = cyl(x, y, sheet[5], 2.5, 2.4)
        lower = cyl(x, y, carrier_bottom - 3.0, 2.5, 3.0)
        supports[ref] = {
            'spacer_to_card_components': nearest_clearance({'spacer': spacer}, card),
            'head_and_washer_envelope_to_card_components': nearest_clearance({'cap': cap}, card),
            'nut_and_washer_envelope_to_carrier_components': nearest_clearance({'nut': lower}, carrier),
        }
    results = {
        'fitted_card_models': len(card),
        'fitted_carrier_models': len(carrier_models),
        'scope': 'Nominal STEP geometry. JM1 is one solid in the vendor model; contact spring travel and cam-in fit require a physical check.',
        'te_card_centerline_from_carrier_mm': MINI_CARD_CENTERLINE_FROM_CARRIER_MM,
        'card_lowest_to_carrier_laminate_plane_mm': round(min(bbox(s)[2] for s in card.values()) - PCB_TOP, 4),
        'card_edge_depth_past_modeled_mouth_mm': round(socket_bounds[4] - sheet[1], 4),
        'card_dielectric_to_jm1_common_volume_mm3': round(props.Mass(), 4),
        'card_components_to_jm1': nearest_clearance(card, {'JM1': socket}),
        'card_to_other_carrier_components': nearest_clearance({'laminate': card_body, **card}, carrier),
        'support_hardware': supports,
        'top_fastener_envelope_mm': {'diameter': 5.0, 'height': 2.4},
        'underside_fastener_envelope_mm': {'diameter': 5.0, 'height': 3.0},
    }
    if thermal_refs:
        thermal = {ref: card[ref] for ref in thermal_refs}
        results['thermal_assembly'] = {
            'fitted_references': list(thermal),
            'to_carrier_laminate_plane_mm': {ref: round(bbox(shape)[2] - PCB_TOP, 4)
                                             for ref, shape in thermal.items()},
            'to_carrier_components_or_mini_supports': {
                ref: nearest_clearance({ref: shape}, {'JM1': socket, **carrier, **spacers})
                for ref, shape in thermal.items()},
        }
        assert min(results['thermal_assembly']['to_carrier_laminate_plane_mm'].values()) > 0
        assert all(row['distance_mm'] > 0 for row in
                   results['thermal_assembly']['to_carrier_components_or_mini_supports'].values())
    return results


def pi_pose(port):return (port['xy'][0]-40-PI_PCIE_Y,PI_NORTH_Y,PI_OFFSET_Z)
def pi_holes(pose):
    return [(pose[0]+y,pose[1]-x) for x,y in [(3.5,3.5),(61.5,3.5),(3.5,52.5),(61.5,52.5)]]

def baseplate(meta):
    holes=[]
    for ref in ('H3','H4','H5','H6'):
        x,y=to_plate(*meta[ref]['xy']);holes.append(dict(id=ref,kind='carrier M3',x=x,y=y,d=3.4))
    for mode,port in [('MINI','JH1'),('CEM','JH2')]:
        for n,(x,y) in enumerate(pi_holes(pi_pose(meta[port])),1):
            holes.append(dict(id=mode+'-P'+str(n),kind='Pi5 M2.5 slot',x=x,y=y,d=2.8,slot=2.0))
    for n,(x,y) in enumerate([(8,8),(182,8),(8,227),(182,227)],1):
        holes.append(dict(id='F'+str(n),kind='M4 rubber foot',x=x,y=y,d=4.5))
    for n,y in enumerate((133,153),1):holes.append(dict(id='B'+str(n),kind='bracket M4',x=173,y=y,d=4.5))
    # Two strain-relief anchors outside the connector/FFC bending volume.
    for n,(x,y) in enumerate([(28,108),(56,108),(120,108),(148,108)],1):
        holes.append(dict(id='T'+str(n),kind='cable tie anchor M3',x=x,y=y,d=3.4))
    s=box(0,0,0,PLATE_W,PLATE_H,PLATE_T)
    for h in holes:
        tool=slot_xy(h['x']-h.get('slot',0)/2,h['y'],h['x']+h.get('slot',0)/2,h['y'],h['d']) if h.get('slot') else cyl(h['x'],h['y'],-1,h['d']/2,5)
        s=cut(s,tool)
    # Edge/neighbor clearance check operates on the actual cut envelopes.
    for h in holes:
        rx=h['d']/2+h.get('slot',0)/2;ry=h['d']/2
        assert h['x']-rx>3 and h['x']+rx<PLATE_W-3 and h['y']-ry>3 and h['y']+ry<PLATE_H-3,h
    return s,holes

def bent_upright():
    # Final formed geometry: 5052-H32, t3, Ri3, 30 wide, foot25, H150.
    # XZ section, y=128. Base foot rests on top of the 3mm baseplate.
    def pt(x,z):return gp_Pnt(x,128,z)
    wire=BRepBuilderAPI_MakeWire()
    def line(a,b):wire.Add(BRepBuilderAPI_MakeEdge(pt(*a),pt(*b)).Edge())
    line((160,3),(179,3))
    wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(pt(179,3),pt(179+6/math.sqrt(2),9-6/math.sqrt(2)),pt(185,9)).Value()).Edge())
    line((185,9),(185,153));line((185,153),(182,153));line((182,153),(182,9))
    wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(pt(182,9),pt(179+3/math.sqrt(2),9-3/math.sqrt(2)),pt(179,6)).Value()).Edge())
    line((179,6),(160,6));line((160,6),(160,3))
    s=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire.Wire()).Face(),gp_Vec(0,30,0)).Shape()
    for y in (133,153):s=cut(s,cyl(173,y,2,2.25,5))
    s=cut(s,slot_z(181,143,58,143,4.5,5))
    return s

def sliding_jaw(seat_z=134):
    # CNC 6061-T6 from 40x15x30 stock, 6mm walls. Threads are not represented.
    # Two M4 bolts 12mm apart engage upright slot. Top M3 slot clamps DUT flange.
    s=fuse(box(142,135.5,seat_z-6,40,15,6),box(176,135.5,seat_z-30,6,15,24))
    for z in (seat_z-22,seat_z-10):s=cut(s,cyl(175,143,z,2.25,8,(1,0,0)))
    s=cut(s,slot_xy(151,143,167,143,3.5,seat_z-7,9))
    return s

def ring(x,y,z,od,id,height):return cut(cyl(x,y,z,od/2,height),cyl(x,y,z-1,id/2,height+2))

def cable_route(meta,port):
    pose=pi_pose(meta[port]);x=meta[port]['xy'][0]-40
    y0=pose[1]-PI_PCIE_X;z0=pose[2]+PI_PCIE_Z
    # Installed stock FH12 geometry: front mating plane at footprint Y+4.4,
    # nominal contact height PCB+0.8. Pi entry is vertical at exact model J20.
    y3=280-(meta[port]['xy'][1]+4.4);z3=PCB_TOP+.8
    radius=6.0;vertical=z3-z0+radius;horizontal=y3-y0-3*radius
    assert vertical>0 and horizontal>0
    pts=[(x,y0,z0),(x,y0,z0+vertical)]
    z=z0+vertical;y=y0
    # Up -> toward carrier; clockwise upper turn; down -> toward carrier.
    for i in range(1,25):
        a=math.pi-i*math.pi/48;pts.append((x,y+radius+radius*math.cos(a),z+radius*math.sin(a)))
    y+=radius;z+=radius;pts.append((x,y+horizontal,z));y+=horizontal
    for i in range(1,25):
        a=math.pi/2-i*math.pi/48;pts.append((x,y+radius*math.cos(a),z-radius+radius*math.sin(a)))
    y+=radius;z-=radius
    for i in range(1,25):
        a=math.pi+i*math.pi/48;pts.append((x,y+radius+radius*math.cos(a),z+radius*math.sin(a)))
    length=vertical+horizontal+3*math.pi*radius/2
    assert abs(pts[-1][1]-y3)<1e-6 and abs(pts[-1][2]-z3)<1e-6
    assert length+8<=50
    return pts,dict(port=port,external_centerline_mm=round(length,4),end_insertion_allowance_mm=8.0,total_allocated_mm=round(length+8,4),nominal_cable_length_mm=50,bend_radius_mm=radius,connector_datum_uncertainty='Pi nominal model; FH12 mating datum/contact-height from stock package. Validate exact cable insertion lengths and both connector tolerances before ordering cable.',path_kind='routing envelope, not vendor cable CAD')

def cable_polydata(points,width=8.5):
    pts=vtk.vtkPoints();polys=vtk.vtkCellArray()
    for x,y,z in points:
        pts.InsertNextPoint(x-width/2,y,z);pts.InsertNextPoint(x+width/2,y,z)
    for i in range(len(points)-1):
        p=vtk.vtkQuad()
        for j,n in enumerate((2*i,2*i+1,2*i+3,2*i+2)):p.GetPointIds().SetId(j,n)
        polys.InsertNextCell(p)
    out=vtk.vtkPolyData();out.SetPoints(pts);out.SetPolys(polys);return out

def mesh(shape):
    BRepMesh_IncrementalMesh(shape,.12,False,.25,True)
    points=vtk.vtkPoints();triangles=vtk.vtkCellArray();exp=TopExp_Explorer(shape,TopAbs_FACE)
    while exp.More():
        face=TopoDS.Face_s(exp.Current());loc=TopLoc_Location();tri=BRep_Tool.Triangulation_s(face,loc)
        if tri:
            offset=points.GetNumberOfPoints();tr=loc.Transformation()
            for i in range(1,tri.NbNodes()+1):
                p=tri.Node(i).Transformed(tr);points.InsertNextPoint(p.X(),p.Y(),p.Z())
            for i in range(1,tri.NbTriangles()+1):
                a,b,c=tri.Triangle(i).Get()
                if face.Orientation()==TopAbs_REVERSED:b,c=c,b
                t=vtk.vtkTriangle()
                for j,n in enumerate((a,b,c)):t.GetPointIds().SetId(j,offset+n-1)
                triangles.InsertNextCell(t)
        exp.Next()
    data=vtk.vtkPolyData();data.SetPoints(points);data.SetPolys(triangles)
    normals=vtk.vtkPolyDataNormals();normals.SetInputData(data);normals.SetFeatureAngle(40);normals.Update();return normals.GetOutput()

def render(items,path,top=False,carrier_revision='B1.2',card_name='Low-profile A3'):
    renderer=vtk.vtkRenderer();renderer.SetBackground(.96,.97,.99)
    for data,color,opacity in items:
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(data)
        actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(*color);actor.GetProperty().SetOpacity(opacity)
        actor.GetProperty().SetSpecular(.15);actor.GetProperty().SetSpecularPower(25);renderer.AddActor(actor)
    camera=renderer.GetActiveCamera();camera.SetFocalPoint(95,119,35)
    if top:camera.SetPosition(95,119,650);camera.SetViewUp(0,1,0)
    else:camera.SetPosition(425,-300,345);camera.SetViewUp(0,0,1)
    camera.ParallelProjectionOn();camera.SetParallelScale(155 if not top else 136)
    renderer.ResetCameraClippingRange()
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(1800,1600);win.AddRenderer(renderer);win.Render()
    capture=vtk.vtkWindowToImageFilter();capture.SetInput(win);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.Update()
    writer=vtk.vtkPNGWriter();writer.SetFileName(str(path));writer.SetInputConnection(capture.GetOutputPort());writer.Write();win.Finalize()
    # Keep the source / envelope distinction visible when an image is shared alone.
    annotate_render(path, carrier_revision, card_name)

def annotate_render(path, carrier_revision, card_name):
    from PIL import Image,ImageDraw,ImageFont
    pic=Image.open(path);draw=ImageDraw.Draw(pic)
    mode='MINI' if '-mini-' in Path(path).name else 'CEM'
    title=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',34)
    small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
    draw.rectangle((55,30,1745,157 if mode=='CEM' else 135),fill=(245,247,252))
    draw.text((75,42),carrier_revision+' / '+mode+' DOCK ASSEMBLY',font=title,fill='#23364b')
    line = (f'{card_name} + Pi 5 | blue FFC: route envelope | nominal spacer geometry'
            if mode == 'MINI' else 'Actual Pi5 + KiCad geometry | blue FFC: route envelope | nominal spacer geometry')
    draw.text((75,87),line,font=small,fill='#42566d')
    if mode=='CEM':
        draw.text((75,125),'Transparent card: planning envelope only; actual DUT bracket must be fitted.',font=small,fill='#42566d')
    pic.save(path)

def dxf(path,outline,holes):
    pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,4),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
    def add(*p):pairs.extend(p)
    for a,b in zip(outline,outline[1:]+outline[:1]):add((0,'LINE'),(8,'CUT'),(10,a[0]),(20,a[1]),(11,b[0]),(21,b[1]))
    for h in holes:
        x,y,d=h['x'],h['y'],h['d'];l=h.get('slot',0);r=d/2
        if not l:add((0,'CIRCLE'),(8,'CUT'),(10,x),(20,y),(40,r))
        else:
            for yy in (y-r,y+r):add((0,'LINE'),(8,'CUT'),(10,x-l/2),(20,yy),(11,x+l/2),(21,yy))
            for xx,a,b in [(x-l/2,90,270),(x+l/2,270,90)]:add((0,'ARC'),(8,'CUT'),(10,xx),(20,y),(40,r),(50,a),(51,b))
    add((0,'ENDSEC'),(0,'EOF'));path.write_text('\n'.join(str(v) for p in pairs for v in p)+'\n')

def drawings(meta,holes,routes):
    def text(x,y,s,size=3,color='#24344a'):return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{s}</text>'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1220" viewBox="-22 -20 280 305">','<rect x="-22" y="-20" width="280" height="305" fill="white"/>','<g font-family="Arial, sans-serif">',text(0,-10,'B1 INTERFACE BENCH / BASEPLATE M1',6),text(0,-4,'190 x 235 x 3 mm | all coordinates in mm | datum: lower-left')]
    # Drawing display uses +Y down while coordinate labels remain CAD +Y up.
    svg.append(f'<rect x="0" y="0" width="190" height="235" fill="#edf1f5" stroke="#24344a" stroke-width=".5"/>')
    svg.append('<rect x="20" y="15" width="150" height="108" fill="#dcece2" stroke="#4e7c5e" stroke-width=".4"/>')
    svg.append(text(26,25,'CARRIER 150 x 108 / PCB TOP z=14.6'))
    for mode,port,color in [('MINI','JH1','#1265bd'),('CEM','JH2','#985b15')]:
        pose=pi_pose(meta[port]);px=pose[0];py=PLATE_H-pose[1]
        svg.append(f'<rect x="{px}" y="{py}" width="56" height="85" fill="none" stroke="{color}" stroke-dasharray="2 1" stroke-width=".5"/>')
        svg.extend([text(px+3,py+45,'Pi5 '+mode+' dock',3,color),text(px+3,py+51,'ONE host moved here',2.4,color)])
        x=meta[port]['xy'][0]-40;y=PLATE_H-(280-meta[port]['xy'][1]-4.4)
        svg.append(f'<path d="M{x},{y} L{x},{py+3}" stroke="{color}" stroke-width="8.5" opacity=".25"/>')
        svg.append(text(px+2,py-4,'50 mm controlled-impedance FFC',2.6,color))
    svg.append('<rect x="160" y="77" width="25" height="30" fill="#e8ded3" stroke="#8b745b" stroke-width=".4"/>')
    for h in holes:
        x,y=h['x'],PLATE_H-h['y'];r=h['d']/2
        if h.get('slot'):svg.append(f'<rect x="{x-r-1}" y="{y-r}" width="{h["d"]+2}" height="{h["d"]}" rx="{r}" fill="white" stroke="#111" stroke-width=".3"/>')
        else:svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="white" stroke="#111" stroke-width=".3"/>')
        svg.append(text(x+2.5,y-1.5,h['id'],2.4))
    svg.append(text(191,90,'B1/B2:',2.8));svg.append(text(191,95,'adjustable CEM',2.8));svg.append(text(191,100,'bracket support',2.8))
    notes=['Plate: 6061-T6, t=3.00 +/-0.15; flatness 0.3; edge deburr 0.2-0.4.',
           'XY hole center tolerance +/-0.10 from datum; hole diameter +0.10/0.',
           'Pi dock: 4 x 2.8 x 4.8 slots each. M2.5 screws, washers, 10 mm spacers.',
           'Carrier: M3 x 10 mm F/F spacers at H3-H6; USB/PCIe tails clear below.',
           'Cold reconnect only. Keep both FFC service corridors and Pi heatsink open.',
           'Rubber feet: 4 x M4, nominal 8 mm high; keep underside fasteners clear.',
           'Vendor drawings are nominal references; trial-fit hardware before batch production.']
    for i,n in enumerate(notes):svg.append(text(0,245+i*5,n,2.75))
    svg.append('</g></svg>');(OUT/'baseplate-drawing.svg').write_text('\n'.join(svg))
    with (OUT/'baseplate-hole-table.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','kind','x','y','d','slot']);w.writeheader();w.writerows(holes)
    # Bracket final geometry drawing, explicitly separate from CEM card vendor CAD.
    b=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="850" viewBox="0 0 300 212">','<rect width="300" height="212" fill="white"/>','<g font-family="Arial" fill="#22344a">',text(12,15,'M2 / ADJUSTABLE PCIe BRACKET SUPPORT',6),text(12,24,'Project-designed support; clamp the installed DUT original bracket flange.',3.5),'<rect x="20" y="35" width="30" height="150" fill="#e4e9ee" stroke="#222" stroke-width=".4"/>','<rect x="32.75" y="42.75" width="4.5" height="89.5" rx="2.25" fill="white" stroke="#222" stroke-width=".3"/>',text(20,195,'Upright: 30 wide x 150 high, t3 / Ri3',3.1),text(62,54,'Vertical slot: width4.5; end centers z=58 and143',3.1),text(62,63,'Foot: 25 x 30; two diameter4.5 at y=133/153',3.1),text(62,72,'5052-H32 sheet; formed STEP dimensions control',3.1),text(62,81,'Reference flat length =169.597 (K=0.40, Ri=3)',3.1),text(62,90,'Shop to compensate its actual bend tooling/springback',3.1),text(62,112,'Jaw: CNC 6061, 40 x 15 x 30 stock, 6mm walls',3.1),text(62,121,'Two diameter4.5 horizontal holes, 12mm pitch',3.1),text(62,130,'Top slot3.5 x19.5 overall for M3 flange clamp',3.1),text(62,139,'Seat height adjustable approximately80..153mm',3.1),text(62,148,'M4 x16, washers and locknuts lock the jaw',3.1),text(62,166,'CEM card length/mass is DUT-specific.',3.1),text(62,175,'This single-bracket support is for light short cards.',3.1),text(62,184,'Long/heavy cards need an additional end support.',3.1),'</g></svg>']
    (OUT/'bracket-drawing.svg').write_text('\n'.join(b))
    cable=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="620" viewBox="0 0 150 85">','<rect width="150" height="85" fill="white"/>','<g font-family="Arial">',text(5,8,'FFC CENTERLINE / BOTH DOCKS',4)]
    p,info=routes['mini'];x0=min(q[1] for q in p);z0=10
    path=' '.join(('M' if i==0 else 'L')+f'{15+(y-x0)*2:.3f},{65-(z-z0)*2:.3f}' for i,(_,y,z) in enumerate(p))
    cable.append(f'<path d="{path}" fill="none" stroke="#1265bd" stroke-width="1"/>')
    cable.extend([text(8,74,'Pi5 vertical entry',3),text(77,59,'FH12 horizontal entry',3),text(80,20,'3 x R6 bends',3.5),text(80,29,f'External path {info["external_centerline_mm"]:.2f} mm',3.1),text(80,37,'End insertion reserve 8.00 mm',3.1),text(80,45,f'Total {info["total_allocated_mm"]:.2f} / 50 mm',3.1),'</g></svg>'])
    (OUT/'ffc-route-drawing.svg').write_text('\n'.join(cable))

def find_pcb_z(shape,w,h):
    e=TopExp_Explorer(shape,TopAbs_SOLID)
    while e.More():
        b=bbox(e.Current())
        if abs(b[3]-b[0]-w)<.02 and abs(b[4]-b[1]-h)<.02 and .5<b[5]-b[2]<2.0:return b[2],b[5]
        e.Next()
    raise ValueError('Cannot identify PCB body datum')

def model_geometry_checks(pi,carrier,card):
    """Check real source datums; do not turn this into a full assembly fit claim."""
    expected={(3.5,3.5),(61.5,3.5),(3.5,52.5),(61.5,52.5)}
    actual=set();e=TopExp_Explorer(pi,TopAbs_SOLID)
    while e.More():
        b=bbox(e.Current())
        if abs(b[3]-b[0]-85)<.02 and abs(b[4]-b[1]-56)<.02 and .5<b[5]-b[2]<2:
            f=TopExp_Explorer(e.Current(),TopAbs_FACE)
            while f.More():
                a=BRepAdaptor_Surface(TopoDS.Face_s(f.Current()))
                if a.GetType()==GeomAbs_Cylinder and abs(a.Cylinder().Radius()-1.35)<1e-5:
                    p=a.Cylinder().Location();actual.add((round(p.X(),4),round(p.Y(),4)))
                f.Next()
        e.Next()
    assert actual==expected,(actual,expected)
    carrier_z=find_pcb_z(carrier,150,108)
    gap=bbox(carrier)[2]+PCB_TOP-carrier_z[1]-PLATE_T
    assert gap>0
    return {'pi_mount_holes_step_verified':sorted(actual),'pi_mount_hole_diameter_mm':2.7,
            'pi_nominal_lowest_model_to_plate_mm':round(bbox(pi)[2]+PI_OFFSET_Z-PLATE_T,4),
            'carrier_nominal_lowest_model_to_plate_mm':round(gap,4),
            'carrier_exported_dielectric_body_mm':round(carrier_z[1]-carrier_z[0],4),
            'card_exported_dielectric_body_mm':round(find_pcb_z(card,30,50.95)[1]-find_pcb_z(card,30,50.95)[0],4),
            'nominal_finished_pcb_thickness_mm':{'carrier':1.6,'card':1.0},
            'step_body_note':'Default KiCad STEP excludes conductor/mask layers. Its dielectric body thickness is not the finished PCB thickness or a tolerance certificate.',
            'validation_scope':'OCP solid validity, mounting datums and vertical base clearance. Local Mini interface results exclude production tolerances and physical fit.'}


def source_warning_connector_checks(carrier_offset):
    _, models = read_step_instances(TMP/'carrier-actual.step')
    if 'JG1' not in models:
        return None
    fitted = {ref: transform(shape, carrier_offset) for ref, (_, shape) in models.items()}
    header = fitted.pop('JG1')
    x0, y0, _, x1, y1, _ = bbox(header)
    # JST XH top entry mates at 9.8 mm above the PCB per the series datasheet.
    # Allow vertical withdrawal and a turn above the nearest edge (plate Y=220).
    mated_height = 9.8
    service_height = 20.0
    insertion = box(x0, y0, PCB_TOP + 7, x1-x0, y1-y0, service_height-7)
    wire_exit = box(x0, y0, PCB_TOP + mated_height, x1-x0, 222-y0, service_height-mated_height)
    return {
        'header_step_bounds_on_plate_mm': bbox(header),
        'JST_mated_height_above_pcb_mm': mated_height,
        'allocated_service_height_above_pcb_mm': service_height,
        'vertical_plug_envelope_to_fitted_carrier': nearest_clearance({'JG1 insertion': insertion}, fitted),
        'wire_exit_envelope_to_fitted_carrier': nearest_clearance({'JG1 wire exit': wire_exit}, fitted),
        'service_exit_direction': 'Positive plate Y, across the nearest carrier edge',
        'scope': 'Nominal open-bench CAD envelope. Confirm plug grip, exact lead bend, and cover clearance on hardware.',
    }


def underside_monitor_checks(carrier_offset, locations):
    _, models = read_step_instances(TMP / 'carrier-actual.step')
    references = ('C25', 'C26', 'C27', 'C28', 'C29', 'R44', 'R61', 'R62', 'R65',
                  'U18', 'U19', 'U20', 'U21')
    if 'R66' in models:
        references += ('R66',)
    monitor = {ref: transform(models[ref][1], carrier_offset) for ref in references}
    base_clearance = {ref: round(bbox(shape)[2] - PLATE_T, 4) for ref, shape in monitor.items()}
    bosses = {ref: cyl(*to_plate(*locations[ref]['xy']), PLATE_T, 3, 10)
              for ref in ('H3', 'H4', 'H5', 'H6')}
    clear = nearest_clearance(monitor, bosses)
    assert min(base_clearance.values()) > 0 and clear['distance_mm'] > 0
    return {'underside_fitted_references': list(references),
            'per_component_to_baseplate_top_mm': base_clearance,
            'nearest_6mm_carrier_standoff': clear}


def b111_assembly_clearances(carrier_offset, locations):
    carrier_board, models = read_step_instances(TMP / 'carrier-actual.step')
    fitted = {ref: transform(shape, carrier_offset) for ref, (_, shape) in models.items()}
    timer = {ref: fitted[ref] for ref in ('U22', 'R66', 'R67', 'R68', 'C30')}
    if 'U23' in fitted:
        timer.update({ref: fitted[ref] for ref in ('U23', 'R69', 'R70', 'R71', 'R72', 'C31', 'R27')})
    options = {ref: fitted[ref] for ref in ('R32', 'R33', 'R47') if ref in fitted}
    board_bottom = bbox(transform(carrier_board, carrier_offset))[2]
    # Model the envelope of 6 mm OD carrier spacers and heads above the laminate.
    bosses, heads = {}, {}
    for ref in ('H3', 'H4', 'H5', 'H6'):
        x, y = to_plate(*locations[ref]['xy'])
        bosses[ref] = cyl(x, y, PLATE_T, 3, 10)
        heads[ref] = cyl(x, y, PCB_TOP, 3, 2.4)
    top = {ref: shape for ref, shape in (timer | options).items() if bbox(shape)[2] > board_bottom}
    checks = {
        'R66_to_baseplate_top_mm': round(bbox(fitted['R66'])[2] - PLATE_T, 4),
        'R66_to_6mm_standoff': nearest_clearance({'R66': fitted['R66']}, bosses),
        'top_changed_parts_to_6mm_screw_head': nearest_clearance(top, heads),
        'top_changed_parts_to_16mm_driver_envelope': nearest_clearance(top, {
            ref: cyl(*to_plate(*locations[ref]['xy']), PCB_TOP + 2.4, 8, 25)
            for ref in heads
        }),
    }
    def neighbors(probes):
        candidates = [nearest_clearance({ref: shape}, {r: s for r, s in fitted.items() if r != ref})
                      for ref, shape in probes.items()]
        return min(candidates, key=lambda row: row['distance_mm'])

    checks['timer_to_nearest_fitted_component'] = neighbors(timer)
    if options:
        checks['assembly_option_to_nearest_fitted_component'] = neighbors(options)
    if 'U23' in fitted:
        active = {k:v for k,v in timer.items() if k in ('U23','R69','R70','R71','R72','C31','R27')}
        checks['mini_timer_neighbors'] = neighbors(active)
        checks['mini_timer_heads'] = nearest_clearance(active, heads)
        checks['mini_timer_driver'] = nearest_clearance(active, {
            ref: cyl(*to_plate(*locations[ref]['xy']), PCB_TOP + 2.4, 8, 25) for ref in heads
        })
    assert checks['R66_to_baseplate_top_mm'] > 0
    assert all(row['distance_mm'] > 0 for row in checks.values() if isinstance(row, dict))
    checks['scope'] = ('Nominal component and hardware envelopes. The 16 mm driver body starts above '
                       'the modeled head and does not represent a specific tool.')
    return checks


def main():
    global OUT, TMP, CARRIER_PCB, CARD_PCB, MINI_SUPPORT_MM, MINI_SUPPORT_TOLERANCE_MM
    # Restore the older assemblies' historical supports on each invocation.
    MINI_SUPPORT_MM, MINI_SUPPORT_TOLERANCE_MM = 4.35, .05
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path)
    parser.add_argument('--carrier-pcb',default=CARRIER_PCB,help='Carrier PCB path relative to the repository')
    parser.add_argument('--card-rfq', type=Path, help='Use the card PCB and assembly STEP in an A3 NTC or SPI quotation ZIP')
    parser.add_argument('--carrier-rfq', type=Path, help='Use the verified native PCB and carrier STEP in an engineering ZIP')
    parser.add_argument('--carrier-population', choices=('MINI-3V3', 'CEM-AUX', 'MINI-3V3-CEM-AUX'),
                        help='Select a profile inside the B1.11 assembly options ZIP')
    parser.add_argument('--skip-render',action='store_true')
    parser.add_argument('--skip-assembly-step',action='store_true')
    args=parser.parse_args()
    if args.carrier_population and not args.carrier_rfq:
        parser.error('--carrier-population requires --carrier-rfq')
    if args.carrier_pcb != CARRIER_PCB:
        if args.output is None:
            parser.error('--carrier-pcb requires --output to identify the assembly revision')
        TMP = TMP/Path(args.carrier_pcb).parent.name
    if args.card_rfq:
        TMP = TMP / args.card_rfq.stem.lower()
    if args.carrier_population:
        TMP = TMP / args.carrier_population.lower()
    CARRIER_PCB=args.carrier_pcb
    carrier_revision = {'b1-source-power-good': 'B1.9', 'b1-12v-monitor': 'B1.10',
                        'b1-cem-release-timer': 'B1.11'}.get(Path(CARRIER_PCB).parent.name, 'B1.2')
    if args.carrier_rfq:
        with zipfile.ZipFile(args.carrier_rfq) as source:
            options = [rev for rev in ('B1.12', 'B1.13', 'B1.14') if f'Assembly/{rev}-assembly.step' in source.namelist()]
            if options:
                assert carrier_revision == 'B1.11' and args.output is not None
                carrier_revision, = options
                TMP = TMP/carrier_revision.lower().replace('.', '-')
    if args.carrier_population and carrier_revision != 'B1.11':
        parser.error('--carrier-population requires a B1.11 --carrier-pcb')
    OUT=(args.output or OUT).resolve()
    OUT.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    (OUT/'vendor').mkdir(exist_ok=True)
    assert PI_ZIP.exists(),'Download official Pi5 STEP ZIP into '+str(PI_ZIP)
    with zipfile.ZipFile(PI_ZIP) as z:
        pi_file=TMP/PI_NAME
        if not pi_file.exists():pi_file.write_bytes(z.read(PI_NAME))
        (OUT/'vendor/PI5-LICENSE.txt').write_bytes(z.read('LICENSE.txt'))
    carrier_path = ROOT / CARRIER_PCB
    # Current actual PCB geometry is exported read-only for this assembly.
    exported={}
    card_name = 'Low-profile A3'
    thermal_refs = ()
    if args.card_rfq:
        card_member = 'Hardware/Card/x61_accel.kicad_pcb'
        with zipfile.ZipFile(args.card_rfq) as archive:
            step_member, = ({'Assembly/A3-60R-assembly.step', 'Assembly/A3-NTC-assembly.step', 'Assembly/P2.step', 'Assembly/P2D.step'}
                            & set(archive.namelist()))
            if step_member in ('Assembly/A3-NTC-assembly.step', 'Assembly/P2.step', 'Assembly/P2D.step'):
                p2 = step_member in ('Assembly/P2.step', 'Assembly/P2D.step')
                card_name = ('A3 '+json.loads(archive.read('Checks/CAM.json'))['pcb_revision']) if p2 else 'A3 NTC'
                thermal_refs = ('TH1', 'U44', 'U45', 'C151', 'C169', 'C170', 'C171', 'R167',
                                'R172', 'R173', 'R174', 'R175', 'R176', 'R177', 'R178', 'R179')
                cpl = archive.read(step_member.removesuffix('.step')+'-CPL.csv' if p2 else 'Assembly/A3-NTC-CPL-QUOTATION.csv').decode('utf-8-sig')
                fitted_card = {row['Ref'] for row in csv.DictReader(cpl.splitlines())}
            CARD_PCB = Path(archive.extract(card_member, TMP)).resolve()
            card_step = TMP / 'card-actual.step'
            card_step.write_bytes(archive.read(step_member))
            if thermal_refs:
                _, parts = read_step_instances(card_step)
                assert set(parts) == fitted_card
        exported['card'] = {
            'package': args.card_rfq.resolve().relative_to(ROOT).as_posix(),
            'pcb': card_member,
            'assembly_step': step_member,
            'pcb_sha256': sha(CARD_PCB),
            'step_sha256': sha(card_step),
        }
        if thermal_refs:
            exported['card']['revision'] = card_name
            exported['card']['fitted_placement_count'] = len(fitted_card)
    if carrier_revision in ('B1.12', 'B1.13', 'B1.14') and card_name in ('A3 R4.10-P2C','A3 R4.10-P2D'):
        # Selected pair, referenced to the socket model. Check the actual seat before clamping.
        MINI_SUPPORT_MM, MINI_SUPPORT_TOLERANCE_MM = 4.40, .01
    if args.carrier_rfq:
        prefix = args.carrier_population + '/' if args.carrier_population else ''
        step_member = prefix + f'Assembly/{carrier_revision}-assembly.step'
        pcb_member = prefix + Path(CARRIER_PCB).as_posix()
        carrier_step = TMP / 'carrier-actual.step'
        with zipfile.ZipFile(args.carrier_rfq) as archive:
            packaged_pcb = archive.read(pcb_member)
            if args.carrier_population or carrier_revision in ('B1.12', 'B1.13', 'B1.14'):
                carrier_path = Path(archive.extract(pcb_member, TMP))
                option_datum, _ = pcb_metadata(carrier_path)
                base_datum, _ = pcb_metadata(ROOT / CARRIER_PCB)
                assert option_datum == base_datum
            else:
                assert packaged_pcb.replace(b'\r\n', b'\n') == carrier_path.read_bytes().replace(b'\r\n', b'\n')
            carrier_step.write_bytes(archive.read(step_member))
            cpl = archive.read(prefix + 'Assembly/CPL.csv').decode('utf-8-sig')
        _, parts = read_step_instances(carrier_step)
        assert set(parts) == {row['Ref'] for row in csv.DictReader(cpl.splitlines())}
        exported['carrier'] = {'package': args.carrier_rfq.resolve().relative_to(ROOT).as_posix(),
                               'pcb': pcb_member, 'assembly_step': step_member,
                               'pcb_sha256': sha(carrier_path), 'step_sha256': sha(carrier_step),
                               'fitted_placement_count': len(parts)}
        if args.carrier_population:
            exported['carrier']['population'] = args.carrier_population
    meta, board_hash = pcb_metadata(carrier_path)
    assert meta['JH2']['xy'][0] - meta['JH1']['xy'][0] == 92
    for name,file in [('carrier',CARRIER_PCB),('card',CARD_PCB)]:
        if name in exported:
            continue
        dest=TMP/(name+'-actual.step');log=TMP/(name+'-export.log')
        source=ROOT/file
        snapshot=TMP/(name+'-snapshot.kicad_pcb')
        def resolve_model(match):
            model=(source.parent/match[1]).resolve(strict=True)
            return '(model '+json.dumps(model.as_posix(),ensure_ascii=False)
        snapshot.write_text(re.sub(r'\(model "\$\{KIPRJMOD\}/([^"]+)"',resolve_model,
                                   source.read_text(encoding='utf-8')),encoding='utf-8')
        with log.open('w',encoding='utf-8') as f:
            subprocess.run([str(KICAD),'pcb','export','step','--force','--subst-models','--no-dnp','--user-origin','0x0mm','--output',str(dest),str(snapshot)],stdout=f,stderr=subprocess.STDOUT,check=True)
        if b'Could not add 3D model' in log.read_bytes():
            raise RuntimeError(f'KiCad omitted a component from the {name} STEP export')
        exported[name]={'pcb':file,'pcb_sha256':sha(ROOT/file),'step_sha256':sha(dest)}
    plate,holes=baseplate(meta);upright=bent_upright();jaw=sliding_jaw()
    write_step(OUT/'baseplate-M1.step',plate);write_step(OUT/'upright-M2.step',upright);write_step(OUT/'jaw-M3.step',jaw)
    dxf(OUT/'baseplate-M1.dxf',[(0,0),(190,0),(190,235),(0,235)],holes)
    routes={mode:cable_route(meta,port) for mode,port in [('mini','JH1'),('cem','JH2')]};drawings(meta,holes,routes)
    pi=read_step(pi_file);carrier=read_step(TMP/'carrier-actual.step');card=read_step(TMP/'card-actual.step')
    geometry_checks=model_geometry_checks(pi,carrier,card)
    carrier_z=find_pcb_z(carrier,150,108);card_z=find_pcb_z(card,30,50.95)
    carrier_offset = (-40, 280, PCB_TOP - carrier_z[1])
    carrier=transform(carrier,carrier_offset)
    # Card holes and socket datum establish insertion transform, not visual alignment.
    alignment = mini_card_support_alignment(meta)
    card_dz = PCB_TOP + MINI_SUPPORT_MM - card_z[0]
    card_offset = (*alignment['translation_xy_mm'], card_dz)
    card=transform(card,card_offset)
    geometry_checks['mini_card_support_alignment'] = alignment
    geometry_checks['mini_mated_interface'] = mini_interface_checks(alignment, carrier_offset, card_offset, thermal_refs)
    source_warning = source_warning_connector_checks(carrier_offset)
    if source_warning:
        geometry_checks['source_warning_connector'] = source_warning
    if carrier_revision in ('B1.10', 'B1.11', 'B1.12', 'B1.13', 'B1.14'):
        geometry_checks['underside_monitor'] = underside_monitor_checks(carrier_offset, meta)
    if carrier_revision in ('B1.11', 'B1.12', 'B1.13', 'B1.14'):
        geometry_checks['timer_and_options'] = b111_assembly_clearances(carrier_offset, meta)
    fixed=[('plate',plate),('carrier',carrier),('bracket',upright),('bracket',jaw)]
    hardware=[]
    for ref in ('H3','H4','H5','H6'):
        x,y=to_plate(*meta[ref]['xy']);hardware.append(ring(x,y,3,6,3.2,10))
    for ref in ('H1','H2'):
        x,y=to_plate(*meta[ref]['xy']);hardware.append(ring(x,y,PCB_TOP,4.5,2.7,MINI_SUPPORT_MM))
    for x,y in [(8,8),(182,8),(8,227),(182,227)]:hardware.append(cyl(x,y,-8,6,8))
    fixed.append(('hardware',compound(hardware)))
    shared_mesh=[(mesh(s),COLORS[k],1) for k,s in fixed] if not args.skip_render else []
    results=[]
    for mode,port in [('mini','JH1'),('cem','JH2')]:
        pose=pi_pose(meta[port]);host=transform(pi,pose,-90)
        spacers=compound([ring(x,y,3,5,2.7,10) for x,y in pi_holes(pose)])
        shapes=[s for _,s in fixed]+[host,spacers]+([card] if mode=='mini' else [])
        if not args.skip_assembly_step:
            full=TMP/('assembly-'+mode+'.step');write_step(full,compound(shapes))
            with zipfile.ZipFile(OUT/('assembly-'+mode+'.step.zip'),'w',zipfile.ZIP_DEFLATED,6) as z:
                z.write(full,full.name);z.write(OUT/'vendor/PI5-LICENSE.txt','PI5-LICENSE.txt')
        if not args.skip_render:
            items=shared_mesh+[(mesh(host),COLORS['pi'],1),(mesh(spacers),COLORS['hardware'],1),(cable_polydata(routes[mode][0]),COLORS['ffc'],1)]
            if mode=='mini':items.append((mesh(card),COLORS['card'],1))
            else:
                # Separate declared planning envelope, NOT a selected DUT model.
                reference=box(10,142.2,18,160,1.6,111.15);items.append((mesh(reference),COLORS['reference'],.18))
                write_step(OUT/'REFERENCE-cem-short-card-envelope.step',reference)
            render(items,OUT/('assembly-'+mode+'-oblique.png'),carrier_revision=carrier_revision,card_name=card_name)
            render(items,OUT/('assembly-'+mode+'-top.png'),top=True,carrier_revision=carrier_revision,card_name=card_name)
        results.append({'id':mode,'pi_pose':pose,'pi_rotation_z_deg':-90,'ffc':routes[mode][1],'views':['assembly-'+mode+'-oblique.png','assembly-'+mode+'-top.png'],'assembly_export':'assembly-'+mode+'.step.zip'})
    report={'revision':'M1','units':'mm','baseplate':{'size':[190,235,3],'material':'6061-T6','xy_tolerance':.1,'thickness_tolerance':.15,'flatness':.3},'input_pcbs':exported,'bench_footprint_locations':meta,'holes':holes,'pi_source':PI_SOURCE,'pi_drawing':PI_DRAWING,'pi_pcie_spec':PI_PCIE,'pi_zip_sha256':sha(PI_ZIP),'pi_step_sha256':sha(pi_file),'pi_license':'MIT (c)2026 Raspberry Pi Ltd; original accuracy disclaimer retained','pi_original_bounds':bbox(pi),'carrier_original_pcb_z':carrier_z,'card_original_pcb_z':card_z,'mini_support_height':MINI_SUPPORT_MM,'mini_support_tolerance':MINI_SUPPORT_TOLERANCE_MM,'assemblies':results,'limitations':['Pi5 vendor drawing/model are reference geometry, not production fit certification; use mounting slots and trial fit.','FFC route is an engineering envelope with 8mm insertion allowance, not a vendor cable model; exact source must have opposite contacts, ground plane and90ohm +/-10%.','Upright supports original DUT bracket with an adjustable jaw; short/light DUT only until load tests; no GPU/full-length card support rating.','CEM translucent reference card is a declared planning envelope, omitted from physical assembly STEP.','Standard standoffs/feet are nominal simplified hardware; thread helices, washers and fastener heads are not modeled.','No enclosure or active cooler is modeled; CPU/port service volumes remain open.']}
    report['carrier_revision'] = carrier_revision
    report['geometry_checks']=geometry_checks
    report['assembly_step_validity']='OCP BRepCheck_Analyzer passed for both exported assembly compounds' if not args.skip_assembly_step else 'Assembly STEP export/validation not run during this invocation'
    files = [file for mode in ('mini','cem') for file in (
        ([] if args.skip_assembly_step else [f'assembly-{mode}.step.zip'])
        + ([] if args.skip_render else [f'assembly-{mode}-oblique.png', f'assembly-{mode}-top.png'])
    )]
    report['assembly_deliverables_sha256'] = {file: sha(OUT/file) for file in files}
    report['export_notes']='Assembly STEP excludes the FFC routing envelope and CEM reference card. Colors in PNG are presentation styling.'
    (OUT/'mechanics.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'output':str(OUT),'holes':len(holes),'ffc_allocated_mm':[r['ffc']['total_allocated_mm'] for r in results],'board_sha256':board_hash},indent=2))

if __name__=='__main__':main()
