"""Generate drawing-derived USB package STEP models, not manufacturer CAD.

Python 3.12 + cadquery-ocp-novtk. Dimensions below are transcribed from the
manufacturer's PACKAGE OUTLINE, never from PCB copper lands. The separate
contact audit compares these solids against real normalized KiCad footprints.
This script does not read or modify an electrical design or a live PCB.
"""
import argparse
from pathlib import Path
import hashlib, json, math, sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build/cad-model-deps'))
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakePrism
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Transform
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.gp import gp_Pnt,gp_Vec,gp_Ax2,gp_Ax1,gp_Dir,gp_Trsf
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.Quantity import Quantity_Color,Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs

OUT=ROOT/'review/3d/vendor'
BODY=(.075,.14,.205) # Blue body distinguishes project-generated geometry.
METAL=(.72,.74,.76)
MARK=(.85,.79,.57)

SPECS={
 'FT232HQ':{
  'file':'DRAWING_FT232HQ_QFN48.step','refs':['U11'],
  'source':'https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf',
  'drawing':'DS_FT232H v2.2, Figure 8.1, PDF page 51',
  'body_xy_mm':[8,8],'height_mm':.85,'height_range_mm':[.8,.9],
  'standoff_mm':.02,'standoff_range_mm':[0,.05],
  'leadframe_thickness_mm':.203,'leadframe_basis':'A3 reference dimension',
  'pitch_mm':.5,'pin_width_mm':.25,'pin_width_range_mm':[.2,.3],
  'pin_length_mm':.55,'pin_length_range_mm':[.5,.6],
  'ep_square_mm':6.2,'ep_square_range_mm':[6.15,6.25],
  'pin1':'Authoring orientation is rotated 90 degrees clockwise from the datasheet top view: pin 1 is upper-left left-row in KiCad.',
  'simplifications':['Optional rounded inner lead ends use radius b/2; radius itself is not dimensioned.',
                    'Top index dot is an illustrative marker within the documented pin-one corner, not FTDI branding.',
                    'Ideal square EP; no solder, fillet, die, wire bonds, mold draft or tolerance stack.']},
 'RWB0012A':{
  'file':'DRAWING_RWB0012A.step','refs':['U12'],
  'source':'https://www.ti.com/lit/ds/symlink/tusb320lai.pdf',
  'drawing':'RWB0012A 4221631/B 07/2017, TUSB320LAI PDF page 35',
  'body_xy_mm':[1.6,1.6],'body_xy_range_mm':[1.55,1.65],
  'height_mm':.4,'height_max_mm':.4,'standoff_mm':.025,'standoff_range_mm':[0,.05],
  'leadframe_thickness_mm':.13,'leadframe_basis':'Side-view reference dimension',
  'pitch_mm':.4,'pin_width_mm':.2,'pin_width_range_mm':[.15,.25],
  'long_pin_length_mm':.5,'long_pin_length_range_mm':[.4,.6],
  'short_pin_length_mm':.3,'short_pin_length_range_mm':[.2,.4],
  'ep_square_mm':None,'pin1':'Upper-left left-row pin 1; opposite bottom-view Y convention reflected before STEP export.',
  'simplifications':['Pin 1 inner-end chamfer is shown but un-dimensioned; illustrative 0.10mm longitudinal by 0.07mm transverse cut.',
                    'Top dot shape is illustrative within the drawing index area; mold draft and un-dimensioned tie bars omitted.']},
 'DQN0004A':{
  'file':'DRAWING_DQN0004A.step','refs':['U13'],
  'source':'https://www.ti.com/lit/ds/symlink/tps7a20.pdf',
  'drawing':'DQN0004A 4215302/E 12/2016, TPS7A20 PDF page 57',
  'body_xy_mm':[1,1],'body_xy_range_mm':[.95,1.05],
  'height_mm':.4,'height_max_mm':.4,'standoff_mm':.025,'standoff_range_mm':[0,.05],
  'leadframe_thickness_mm':.11,'leadframe_basis':'Side-view reference dimension',
  'pitch_mm':.65,'pin_width_mm':.215,'pin_width_range_mm':[.15,.28],
  'pin1_length_mm':.25,'pin1_length_range_mm':[.2,.3],
  'other_pin_length_mm':.225,'other_pin_length_range_mm':[.15,.30],
  'ep_square_mm':.48,'ep_square_range_mm':[.38,.60],'ep_rotation_deg':45,
  'pin1':'Upper-left pin 1; canonical top view retained; EP is a diamond.',
  'simplifications':['Optional pin-one EP notch and optional extra pin-one triangle omitted as expressly allowed by drawing note 4.',
                    'Un-dimensioned exposed side lead shape/tie-bar quantity omitted as drawing notes 5/6 permit variation.',
                    '0.05mm outer flat and 0.07mm side flat are the drawing reference dimensions; connecting diagonal is idealized.',
                    'Top index dot is illustrative; no solder, mold draft or internal die.']},
 'RSV0016A':{
  'file':'DRAWING_RSV0016A.step','refs':['U15','U16'],
  'source':'https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf',
  'additional_source':'https://www.ti.com/lit/ds/symlink/tmux1574.pdf',
  'drawing':'RSV0016A 4220314/C 02/2020, SN74AXC4T774 PDF page 33 and TMUX1574 page 36',
  'body_xy_mm':[1.8,2.6],'body_width_range_mm':[1.75,1.85],'body_length_range_mm':[2.55,2.65],
  'height_mm':.5,'height_range_mm':[.45,.55],'standoff_mm':.025,'standoff_range_mm':[0,.05],
  'leadframe_thickness_mm':.13,'leadframe_basis':'Side-view reference dimension',
  'pitch_mm':.4,'pin_width_mm':.2,'pin_width_range_mm':[.15,.25],
  'pin1_length_mm':.5,'pin1_length_range_mm':[.45,.55],
  'other_pin_length_mm':.4,'other_pin_length_range_mm':[.35,.45],
  'pin1_chamfer_mm':.1,'ep_square_mm':None,
  'pin1':'Upper-left left-row pin 1, 0.50mm long with dimensioned 45deg x0.10mm corner; the other 15 leads are 0.40mm.',
  'simplifications':['Top index dot shape is illustrative within the drawing index area; un-dimensioned mold draft and tie bars omitted.']},
 'MICROCHIP_MN':{
  'file':'DRAWING_MICROCHIP_MN_TDFN8.step','refs':['U14'],
  'source':'https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=32',
  'drawing':'Microchip C04-129-MN Rev E, DS20001794J pages 31–32',
  'body_xy_mm':[3,2],'height_mm':.75,'height_range_mm':[.70,.80],
  'standoff_mm':.02,'standoff_range_mm':[0,.05],
  'leadframe_thickness_mm':.20,'leadframe_basis':'A3 reference dimension',
  'pitch_mm':.50,'pin_width_mm':.25,'pin_width_range_mm':[.20,.30],
  'pin_length_mm':.30,'pin_length_range_mm':[.25,.45],
  'exposed_pad_xy_mm':[1.3,1.4],
  'pin1':'Upper-left pin 1 in KiCad top view. Lead rows at the two short ends.',
  'simplifications':['Rectangular contacts and illustrative top index. Mold draft, tie bars and solder omitted.']},
 'RPW0010A':{
  'file':'DRAWING_TI_RPW0010A.step','refs':['U2'],
  'source':'https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=72',
  'drawing':'TI RPW0010A 4225183/A, package outline',
  'body_xy_mm':[2.0,2.0],'body_xy_range_mm':[1.9,2.1],
  'height_mm':1.0,'height_max_mm':1.0,'standoff_mm':.025,
  'standoff_range_mm':[0,.05],'leadframe_thickness_mm':.10,
  'leadframe_basis':'Package-drawing reference dimension',
  'pin1':'Top-view upper left, with the bottom-view Y axis reflected.',
  'simplifications':['The rounded inner lead ends use half the nominal lead width.',
                    'The top dot is illustrative. Maximum package height is modeled.']},
 'WINBOND_UU':{
  'file':'DRAWING_WINBOND_UU_USON8.step','refs':['U6'],
  'source':'https://www.mouser.com/datasheet/2/949/w25q32jw_spi_revf_09042018-1489621.pdf#page=72',
  'drawing':'W25Q32JW Rev F, Section 10.8, package code UU',
  'body_xy_mm':[3,4],'height_mm':.55,'height_range_mm':[.5,.6],
  'standoff_mm':.02,'standoff_range_mm':[0,.05],'leadframe_thickness_mm':.15,
  'leadframe_basis':'A3 reference dimension for the drawing model',
  'pitch_mm':.80,'pin_width_mm':.30,'pin_length_mm':.60,
  'pin1':'Upper left in normalized KiCad top view.',
  'simplifications':['Rectangular terminals and illustrative pin-one index.',
                    'The two optional center pads share the board ground net.',
                    'Mold draft and solder are omitted.']},
}

def box(x,y,z,w,h,d):return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),w,h,d).Shape()
def prism(poly,height):
    """Input XY uses KiCad normalized top view. Convert Y to Cartesian."""
    p=BRepBuilderAPI_MakePolygon()
    for x,y in poly:p.Add(gp_Pnt(x,-y,0))
    p.Close();return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(p.Wire()).Face(),gp_Vec(0,0,height)).Shape()
def rect(x,y,w,h):return [(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)]
def rotate(poly,angle):
    a=math.radians(angle);return [(round(x*math.cos(a)-y*math.sin(a),10),round(x*math.sin(a)+y*math.cos(a),10)) for x,y in poly]
def ft_contact(x,y,length,width):
    # Left-side lead, inner semicircle optional in FTDI Figure 8.1 note 2.
    r=width/2;cx=x+length-r
    return [(x,y-r),(cx,y-r)]+[(cx+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))) for a in range(-85,91,5)]+[(x,y+r)]

def contacts(name):
    d=SPECS[name];out={}
    if name=='FT232HQ':
        for side in range(4):
            for i in range(12):out[str(side*12+i+1)]=rotate(ft_contact(-4,-2.75+.5*i,.55,.25),-90*side)
        out['49']=rect(0,0,6.2,6.2)
    elif name=='RWB0012A':
        out={'1':[(-.8,-.3),(-.4,-.3),(-.3,-.23),(-.3,-.1),(-.8,-.1)],
             '2':rect(-.55,.2,.5,.2),'7':rect(.55,.2,.5,.2),'8':rect(.55,-.2,.5,.2)}
        for i in range(4):out[str(3+i)]=rect(-.6+.4*i,.65,.2,.3);out[str(9+i)]=rect(.6-.4*i,-.65,.2,.3)
    elif name=='DQN0004A':
        # Source's bottom-view upper-left pin2 becomes lower-left in top view.
        for number,xsign,ysign in [('1',-1,-1),('2',-1,1),('3',1,1),('4',1,-1)]:
            length=.25 if number=='1' else .225;outer=.325+.215/2;inner=.325-.215/2
            positive=[(.5,outer),(.5-length,outer),(.5-length,outer-.05),(.5-.07,inner),(.5,inner)]
            out[number]=[(x*xsign,y*ysign) for x,y in positive]
        out['5']=rotate(rect(0,0,.48,.48),45)
    elif name=='RSV0016A':
        out['1']=[(-.9,-.7),(-.5,-.7),(-.4,-.6),(-.4,-.5),(-.9,-.5)]
        for i in range(1,4):out[str(1+i)]=rect(-.7,-.6+.4*i,.4,.2)
        for i in range(4):
            out[str(5+i)]=rect(-.6+.4*i,1.1,.2,.4)
            out[str(9+i)]=rect(.7,.6-.4*i,.4,.2)
            out[str(13+i)]=rect(.6-.4*i,-1.1,.2,.4)
    elif name=='MICROCHIP_MN':
        for i in range(4):
            out[str(1+i)]=rect(-1.35,-.75+.5*i,.30,.25)
            out[str(5+i)]=rect(1.35,.75-.5*i,.30,.25)
        out['9']=rect(0,0,*d['exposed_pad_xy_mm'])
    elif name=='RPW0010A':
        for pin,side,y in [(2,1,-.225),(3,1,.225),(8,-1,.225),(9,-1,-.225)]:
            out[str(pin)]=[(side*x,py) for x,py in ft_contact(-1,y,.4,.25)]
        for pin,sx,sy in [(1,-1,-1),(4,-1,1),(7,1,1),(10,1,-1)]:
            corner=[(.60,.70),(.75,.55),(1,.55),(1,.85),(.85,.85),(.85,1),(.60,1)]
            if pin!=1:
                corner[0:2]=[(.75+.15*math.cos(math.radians(angle)),
                              .70+.15*math.sin(math.radians(angle))) for angle in range(180,271,5)]
            out[str(pin)]=[(sx*x,sy*y) for x,y in corner]
        out['5']=rect(-.25,0,.30,2.0)
        out['6']=rect(.25,0,.30,2.0)
    elif name=='WINBOND_UU':
        for i in range(4):
            out[str(1+i)]=rect(-1.2,-1.2+.8*i,.60,.30)
            out[str(5+i)]=rect(1.2,1.2-.8*i,.60,.30)
        out['9']=rect(0,-.8,.20,.80)
        out['10']=rect(0,.8,.20,.80)
    return out

def build(name):
    d=SPECS[name];w,l=d['body_xy_mm'];h=d['height_mm'];z=d['standoff_mm'];t=d['leadframe_thickness_mm']
    body=box(-w/2,-l/2,z,w,l,h-z);shapes=[]
    for pin,poly in sorted(contacts(name).items(),key=lambda v:int(v[0])):
        if name=='FT232HQ' and pin!='49':
            side,i=divmod(int(pin)-1,12);y=2.75-.5*i
            # Analytic cylinder avoids a faceted polygon and a huge STEP file.
            bar=box(-4,y-.125,0,.425,.25,t)
            cap=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-3.575,y,0),gp_Dir(0,0,1)),.125,t).Shape()
            join=BRepAlgoAPI_Fuse(bar,cap);join.SimplifyResult(True,True)
            metal=join.Shape()
            tr=gp_Trsf();tr.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,0,1)),math.radians(90*side))
            metal=BRepBuilderAPI_Transform(metal,tr,True).Shape()
        else:metal=prism(poly,t)
        body=BRepAlgoAPI_Cut(body,metal).Shape();shapes.append(('Terminal_'+pin,metal,METAL))
    # A thin, non-protruding colored dot is an explicit orientation annotation.
    r=min(w,l)*.035;mx=-w/2+max(w*.1,r*2);my=l/2-max(l*.1,r*2)
    marker=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(mx,my,h-.003),gp_Dir(0,0,1)),r,.003).Shape()
    body=BRepAlgoAPI_Cut(body,marker).Shape();shapes += [('Drawing_derived_body',body,BODY),('Illustrative_pin_one_index',marker,MARK)]
    for label,shape,_ in shapes:assert BRepCheck_Analyzer(shape).IsValid(),(name,label)
    app=XCAFApp_Application.GetApplication_s();doc=TDocStd_Document(TCollection_ExtendedString('XCAF'))
    app.NewDocument(TCollection_ExtendedString('MDTV-XCAF'),doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main());ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for label,shape,color in shapes:
        item=st.AddShape(shape,False);TDataStd_Name.Set_s(item,TCollection_ExtendedString(name+'_'+label))
        ct.SetColor(item,Quantity_Color(*color,Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorGen)
    writer=STEPCAFControl_Writer();writer.SetColorMode(True);writer.SetNameMode(True)
    assert writer.Transfer(doc,STEPControl_AsIs)
    path=OUT/d['file'];assert int(writer.Write(str(path)))==1
    # Deterministic generated timestamp: geometrical regeneration stays reviewable.
    text=path.read_text();import re
    text=re.sub(r"'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}'","'2026-09-05T00:00:00'",text)
    path.write_text(text,encoding='ascii',newline='\n')
    return {**d,'status':'drawing_derived','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'contact_count':len(contacts(name)),'designed_contact_polygons_board_xy_mm':contacts(name),
            'constructed_solid_count':len(shapes),'orientation_marker_is_illustrative':True}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',choices=SPECS,help='Generate one model without replacing the earlier four-model report')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.package:
        report={args.package:build(args.package)}
    else:
        report={name:build(name) for name in ('FT232HQ', 'RWB0012A', 'DQN0004A', 'RSV0016A')}
        (OUT/'A3-USB-drawing-model-dimensions.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:{f:v[f] for f in ['file','sha256','contact_count']} for k,v in report.items()},indent=2))
