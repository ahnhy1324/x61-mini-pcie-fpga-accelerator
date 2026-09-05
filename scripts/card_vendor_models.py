"""Reviewed A3 package models and read-only OpenCascade dimensional inspection.

Import attach_models(board) from the board generator. This module never saves CAD.
Inspect STEP using ordinary Python 3.12 with cadquery-ocp-novtk installed; the local
ignored build/cad-model-deps folder is recognized. All original models remain intact.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'review/3d/vendor'

# Supplied library packages and independently drawing-derived models retain
# distinct statuses. Geometry is checked against manufacturer dimensions and
# the real project footprint; none certifies all manufacturing tolerances.
MODEL_BINDINGS = {
    'U11': {
        'file':'DRAWING_FT232HQ_QFN48.step',
        'sha256':'5767102e8855c3133108d4f7436091bc75bf49891ee82db43092762c3c2f8b12',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('FT232HQ','FT232HQ-REEL','FT232HQ-TRAY'),
        'footprint':'QFN-48-1EP_8x8mm_P0.5mm_EP6.2x6.2mm',
        'status':'drawing_derived',
        'source':'https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf',
        'proof':'review/3d/vendor/A3-USB-drawing-model-check.json',
        'note':'Project-generated from FTDI Figure 8.1: 48 leads plus 6.2mm EP, 8x8x0.85mm nominal. Not FTDI CAD. Index dot and optional inner lead rounding are illustrative; max height is0.90mm before solder.'},
    'U12': {
        'file':'DRAWING_RWB0012A.step',
        'sha256':'c75328e080cf911b52b3f3b783c98045be5637a2e4304cf37dd7c033c73ad27b',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('TUSB320LAIRWBR',),
        'footprint':'Texas_X2QFN-12_1.6x1.6mm_P0.4mm',
        'status':'drawing_derived',
        'source':'https://www.ti.com/lit/ds/symlink/tusb320lai.pdf',
        'proof':'review/3d/vendor/A3-USB-drawing-model-check.json',
        'note':'Project-generated from TI RWB0012A:12 leads,1.6x1.6x0.4mm. Not TI CAD. Nominal rectangular contact corners have minimum98.195% copper overlap with rounded land ends; no solder-joint pass claim.'},
    'U13': {
        'file':'DRAWING_DQN0004A.step',
        'sha256':'bd12149f0945982e7db156444a9cfdb13025b134bfce2775aa5eae21c6876d2c',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('TPS7A2033PDQNR',),
        'footprint':'Texas_X2SON-4_1x1mm_P0.65mm',
        'status':'drawing_derived',
        'source':'https://www.ti.com/lit/ds/symlink/tps7a20.pdf',
        'proof':'review/3d/vendor/A3-USB-drawing-model-check.json',
        'note':'Project-generated from TI DQN0004A:4 diagonal-ended leads plus0.48mm diamond EP,1x1x0.4mm. Not TI CAD. Optional EP notch omitted; mask-defined lands expose minimum96.620% of nominal contact; copper overlap100%.'},
    **{ref: {
        'file':'DRAWING_RSV0016A.step',
        'sha256':'b99e631f7a57258e16f4cfdda695be4f28e22eec61bb3d94a5035549939ec18a',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('SN74AXC4T774RSVR',) if ref=='U15' else ('TMUX1574RSVR',),
        'footprint':'UQFN-16_1.8x2.6mm_P0.4mm',
        'status':'drawing_derived',
        'source':'https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf' if ref=='U15' else 'https://www.ti.com/lit/ds/symlink/tmux1574.pdf',
        'proof':'review/3d/vendor/A3-USB-drawing-model-check.json',
        'note':'Project-generated from shared TI RSV0016A:16 leads, longer chamfered pin1,1.8x2.6x0.5mm nominal. Not TI CAD. Electrical MPN remains distinct; max height0.55mm before solder.'
    } for ref in ('U15','U16')},
    **{ref: {
        'file':'DMQ0006A.stp',
        'sha256':'b3cdbdbf392f49faad3d6fed2423ddbe51d3cba647b87191da055b2cf5264727',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('TPS62825ADMQ','TPS62825ADMQR'),
        'footprint':'Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm',
        'status':'package_match',
        'source':'https://www.digikey.com/en/models/13627455',
        'proof':'review/3d/vendor/A3-DMQ-RGP-model-check.json',
    } for ref in ('U3','U4','U5')},
    **{ref: {
        'file':'RGP0020A.stp',
        'sha256':'008ae6fb33fbc9eaa49b04d344df3c0463cd9a5baf2f27bf84e8a4391fc37215',
        'offset_mm':(0,0,0),'rotation_deg':(0,0,0),
        'electrical_values':('TPS386000RGPR',),
        'footprint':'Texas_TPS386000_RGP20_4x4mm_EP2.15mm',
        'status':'package_match',
        'source':'https://www.digikey.ca/en/models/2232784',
        'proof':'review/3d/vendor/A3-DMQ-RGP-model-check.json',
    } for ref in ('U20','U21')},
}


def attach_models(board):
    """Apply only verified model bindings to an in-memory pcbnew board."""
    import pcbnew
    for ref, spec in MODEL_BINDINGS.items():
        path=VENDOR/spec['file']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=spec['sha256']:
            raise ValueError(f'Unreviewed 3D model content: {path}')
        footprint=board.FindFootprintByReference(ref)
        if not footprint:
            raise ValueError(f'3D binding references missing component {ref}')
        if footprint.GetValue() not in spec['electrical_values']:
            raise ValueError(f'3D binding MPN mismatch: {ref} {footprint.GetValue()}')
        if str(footprint.GetFPID().GetLibItemName()) != spec['footprint']:
            raise ValueError(f'3D binding footprint mismatch: {ref} {footprint.GetFPID()}')
        model=pcbnew.FP_3DMODEL()
        model.m_Filename='${KIPRJMOD}/../../review/3d/vendor/'+spec['file']
        model.m_Show=True; model.m_Opacity=1
        model.m_Scale.x=model.m_Scale.y=model.m_Scale.z=1
        model.m_Offset.x,model.m_Offset.y,model.m_Offset.z=spec['offset_mm']
        model.m_Rotation.x,model.m_Rotation.y,model.m_Rotation.z=spec['rotation_deg']
        footprint.Models().clear(); footprint.Models().push_back(model)


def inspect_step(path):
    """Read true STEP geometry, including assembly transforms and curved extrema.

    The source model, PCB and shared audit JSON are never modified. Plane contacts
    are measurements, not a claim that each face corresponds to one electrical pin.
    """
    local_deps=ROOT/'build/cad-model-deps'
    if local_deps.is_dir(): sys.path.insert(0,str(local_deps))
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE
    from OCP.TopoDS import TopoDS
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    path=Path(path)
    reader=STEPControl_Reader()
    if reader.ReadFile(str(path))!=IFSelect_RetDone:
        raise ValueError(f'OpenCascade cannot read {path}')
    reader.TransferRoots(); shape=reader.OneShape()
    def bounds(s):
        box=Bnd_Box(); BRepBndLib.AddOptimal_s(s,box,False,False)
        q=box.Get()
        return [[round(q[i],7),round(q[i+3],7)] for i in range(3)]
    bb=bounds(shape); solids=[]; planes=[]; cylinders=[]
    exp=TopExp_Explorer(shape,TopAbs_SOLID)
    while exp.More():
        s=exp.Current(); props=GProp_GProps()
        BRepGProp.VolumeProperties_s(s,props)
        solids.append({'bounds_mm':bounds(s),'volume_mm3':round(props.Mass(),7)})
        exp.Next()
    exp=TopExp_Explorer(shape,TopAbs_FACE)
    while exp.More():
        face=TopoDS.Face_s(exp.Current()); fbb=bounds(face)
        if fbb[2][1]-fbb[2][0]<1e-5:
            props=GProp_GProps();BRepGProp.SurfaceProperties_s(face,props)
            if props.Mass()>.0001:
                p=props.CentreOfMass()
                planes.append({'bounds_mm':fbb,'area_mm2':round(props.Mass(),7),
                               'centroid_mm':[round(p.X(),7),round(p.Y(),7),round(p.Z(),7)]})
        surf=BRepAdaptor_Surface(face)
        if surf.GetType()==GeomAbs_Cylinder:
            cy=surf.Cylinder();loc=cy.Location();axis=cy.Axis().Direction()
            cylinders.append({'bounds_mm':fbb,'radius_mm':round(cy.Radius(),7),
                'location_mm':[round(loc.X(),7),round(loc.Y(),7),round(loc.Z(),7)],
                'axis':[round(axis.X(),7),round(axis.Y(),7),round(axis.Z(),7)]})
        exp.Next()
    return {'file':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'method':'OpenCascade STEPControl_Reader + BRepBndLib.AddOptimal; source coordinates in mm',
            'bounds_mm':bb,'extent_mm':[round(q[1]-q[0],7) for q in bb],
            'solid_count':len(solids),'solids':solids,
            'horizontal_faces':sorted(planes,key=lambda f:tuple(f['centroid_mm'][::-1])),
            'cylindrical_faces':cylinders}


def contact_surfaces(path):
    """Return actual bottom metal faces and any upper circular pin-1 curves.

    The reviewed DMQ/RGP contacts are convex planar faces. OpenCascade meshes
    curves at 0.001 mm; a convex hull retains those sampled curved boundaries.
    These polygons are for nominal geometry comparison, not stencil creation.
    """
    local_deps=ROOT/'build/cad-model-deps'
    if local_deps.is_dir():sys.path.insert(0,str(local_deps))
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GeomAbs import GeomAbs_Circle
    reader=STEPControl_Reader()
    if reader.ReadFile(str(path))!=IFSelect_RetDone:raise ValueError(path)
    reader.TransferRoots();shape=reader.OneShape()
    BRepMesh_IncrementalMesh(shape,.001,False,.05,True).Perform()
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def hull(points):
        points=sorted(set(points));lower=[];upper=[]
        for dest,source in [(lower,points),(upper,reversed(points))]:
            for q in source:
                while len(dest)>=2 and cross(dest[-2],dest[-1],q)<=1e-12:dest.pop()
                dest.append(q)
        return lower[:-1]+upper[:-1]
    faces=[];ex=TopExp_Explorer(shape,TopAbs_FACE)
    while ex.More():
        face=TopoDS.Face_s(ex.Current());loc=TopLoc_Location()
        tri=BRep_Tool.Triangulation_s(face,loc)
        if tri is not None:
            nodes=[tri.Node(i).Transformed(loc.Transformation()) for i in range(1,tri.NbNodes()+1)]
            if nodes and max(abs(q.Z()) for q in nodes)<1e-6:
                polygon=hull([(round(q.X(),8),round(q.Y(),8)) for q in nodes])
                if len(polygon)>=3:faces.append(polygon)
        ex.Next()
    circles=[];ex=TopExp_Explorer(shape,TopAbs_EDGE)
    while ex.More():
        curve=BRepAdaptor_Curve(TopoDS.Edge_s(ex.Current()))
        if curve.GetType()==GeomAbs_Circle:
            circle=curve.Circle();q=circle.Location()
            if q.Z()>.5:
                item={'center_mm':[round(q.X(),7),round(q.Y(),7),round(q.Z(),7)],
                      'radius_mm':round(circle.Radius(),7)}
                if item not in circles:circles.append(item)
        ex.Next()
    return {'source_xy_convention':'3D Cartesian; KiCad F-side 0deg local board coordinates are (x,-y)',
            'mesh_linear_deflection_mm':.001,'z_contact_mm':0,
            'polygons_xy_mm':faces,'upper_circular_curves':circles}


def compare_contacts(contact_data, footprint_data):
    """Compare convex contact polygons to actual normalized KiCad pad polygons.

    Input footprint polygons must be exported from the actual PCB footprint,
    normalized to F.Cu at (0,0), zero rotation. Transform here is model offset
    zero / scale one / rotation zero; do not use this for other transforms.
    """
    def area(poly):
        return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))/2
    def clip(subject, boundary):
        # Sutherland-Hodgman; both rings are normalized counterclockwise.
        signed=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(boundary,boundary[1:]+boundary[:1]))
        if signed<0:boundary=list(reversed(boundary))
        for a,b in zip(boundary,boundary[1:]+boundary[:1]):
            if not subject:break
            def side(q):return (b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])
            out=[]
            for prev,cur in zip(subject[-1:]+subject[:-1],subject):
                dp,dc=side(prev),side(cur)
                if (dp>=-1e-10)!=(dc>=-1e-10):
                    t=dp/(dp-dc);out.append([prev[0]+t*(cur[0]-prev[0]),prev[1]+t*(cur[1]-prev[1])])
                if dc>=-1e-10:out.append(cur)
            subject=out
        return subject
    rows=[];matched=set()
    for source in contact_data['polygons_xy_mm']:
        contact=[[x,-y] for x,y in source];original=area(contact)
        choices=[]
        for pad in footprint_data['pads']:
            coverage=sum(area(clip(contact,poly)) for poly in pad['copper'])/original
            choices.append((coverage,pad))
        coverage,pad=max(choices,key=lambda q:q[0])
        mask=sum(area(clip(contact,poly)) for poly in pad['mask'])/original
        matched.add(pad['number'])
        rows.append({'pad':pad['number'],'contact_area_mm2':round(original,8),
                     'copper_coverage_fraction':round(coverage,8),'mask_coverage_fraction':round(mask,8),
                     'contact_polygon_board_xy_mm':contact})
    required={pad['number'] for pad in footprint_data['pads']}
    return {'transform':{'offset_mm':[0,0,0],'rotation_deg':[0,0,0],'scale':[1,1,1]},
            'footprint':footprint_data['footprint'],'contact_count':len(rows),'required_pad_count':len(required),
            'all_pads_matched_once':matched==required and len(rows)==len(required),
            'minimum_copper_coverage_fraction':min(q['copper_coverage_fraction'] for q in rows),
            'minimum_mask_coverage_fraction':min(q['mask_coverage_fraction'] for q in rows),
            'contacts':sorted(rows,key=lambda q:int(q['pad']))}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(inspect_step(args.inspect),indent=2))
