"""Generate the two-layer, single-rail A3 bench damper coupon."""

import argparse
import json
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5

import pcbnew as p

from stage_card_damper_pcb import vector
from sync_card_metadata import _expression


NAME = 'a3_damper_fixture'
PART = 'T58A0107M6R3C0200'
CAP_LIBRARY = 'fixture:Vishay_T58_A0_3216'
WIRE_LIBRARY = 'fixture:BenchWire_1p2mm'
RAIL = 'DUT_1V1'
PAD = {'TP1': (102.0, 99.2, RAIL), 'TP2': (102.0, 100.8, 'GND')}
# The polygonal relief at the top and bottom of the capacitor leaves a 0.8 mm
# component-to-edge margin. Power and return are adjacent through the lead pair.
OUTLINE = ((100.0, 97.4), (107.25, 97.4), (107.65, 97.8), (107.65, 102.2),
           (107.25, 102.6), (100.0, 102.6), (99.6, 102.2), (99.6, 97.8))


def uid(name):
    return str(uuid5(NAMESPACE_URL, NAME + '/' + name))


def line(board, a, b, layer, width):
    shape = p.PCB_SHAPE(board)
    shape.SetShape(p.SHAPE_T_SEGMENT)
    shape.SetStart(vector(*a))
    shape.SetEnd(vector(*b))
    shape.SetLayer(layer)
    shape.SetWidth(p.FromMM(width))
    board.Add(shape)


def label(board, text, at):
    item = p.PCB_TEXT(board)
    item.SetLayer(p.F_SilkS)
    item.SetText(text)
    item.SetPosition(vector(*at))
    item.SetTextSize(vector(.80, .80))
    item.SetTextThickness(p.FromMM(.13))
    board.Add(item)


def routed(board, net, layer, width, points):
    for a, b in zip(points, points[1:]):
        t = p.PCB_TRACK(board)
        t.SetLayer(layer)
        t.SetStart(vector(*a))
        t.SetEnd(vector(*b))
        t.SetWidth(p.FromMM(width))
        t.SetNet(board.FindNet('/'+net))
        board.Add(t)


def via(board, net, at):
    item = p.PCB_VIA(board)
    item.SetPosition(vector(*at))
    item.SetViaType(p.VIATYPE_THROUGH)
    item.SetLayerPair(p.F_Cu, p.B_Cu)
    item.SetWidth(p.FromMM(.65))
    item.SetDrill(p.FromMM(.30))
    item.SetNet(board.FindNet('/'+net))
    board.Add(item)


def write_libraries(directory):
    library = directory / 'fixture.pretty'
    library.mkdir(exist_ok=True)
    (library/'Vishay_T58_A0_3216.kicad_mod').write_text('''(footprint "Vishay_T58_A0_3216" (version 20240108) (generator "pcbnew")
  (layer "F.Cu") (descr "Vishay T58 A0 3216 polymer. Pad 1 positive.") (attr smd)
  (fp_text reference "C" (at 0 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (fp_text value "Vishay_T58_A0_3216" (at 0 0) (layer "F.Fab") hide (effects (font (size 0.8 0.8) (thickness 0.12))))
  (fp_rect (start -1.60 -0.80) (end 1.60 0.80) (stroke (width 0.10) (type default)) (fill none) (layer "F.Fab"))
  (fp_rect (start -2.13 -1.15) (end 2.13 1.15) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
  (fp_line (start -1.30 -0.80) (end -1.30 0.80) (stroke (width 0.12) (type default)) (layer "F.Fab"))
  (pad "1" smd rect (at -1.355 0) (size 1.06 1.19) (layers "F.Cu" "F.Mask" "F.Paste"))
  (pad "2" smd rect (at 1.355 0) (size 1.06 1.19) (layers "F.Cu" "F.Mask" "F.Paste"))
  (model "${KICAD9_3DMODEL_DIR}/Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3216-10_Kemet-I.step"
    (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))
''', encoding='utf-8', newline='\n')
    (library/'BenchWire_1p2mm.kicad_mod').write_text('''(footprint "BenchWire_1p2mm" (version 20240108) (generator "pcbnew")
  (layer "F.Cu") (descr "Bench lead; soldered flying wire, no connector") (attr smd)
  (fp_text reference "TP" (at 0 0) (layer "F.Fab")
    (effects (font (size 0.5 0.5) (thickness 0.09))))
  (fp_text value "BenchWire" (at 0 0.85) (layer "F.Fab") hide
    (effects (font (size 0.5 0.5) (thickness 0.09))))
  (fp_rect (start -0.72 -0.72) (end 0.72 0.72) (stroke (width 0.05) (type default))
    (fill none) (layer "F.CrtYd"))
  (pad "1" smd circle (at 0 0) (size 1.2 1.2) (layers "F.Cu" "F.Mask")))
''', encoding='utf-8', newline='\n')
    (directory/'fp-lib-table').write_text('''(fp_lib_table
  (version 7)
  (lib (name "fixture") (type "KiCad") (uri "${KIPRJMOD}/fixture.pretty") (options "") (descr "A3 bench damper coupon lands")))
''', encoding='utf-8', newline='\n')
    return library


def build_board(directory):
    board = p.BOARD()
    board.SetCopperLayerCount(2)
    board.GetDesignSettings().SetBoardThickness(p.FromMM(.60))
    for net in (RAIL,'GND'):
        board.Add(p.NETINFO_ITEM(board, '/'+net))
    for a, b in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        line(board, a, b, p.Edge_Cuts, .05)
    library = write_libraries(directory)
    cap = p.FootprintLoad(str(library),'Vishay_T58_A0_3216')
    board.Add(cap)
    cap.SetFPID(p.LIB_ID('fixture','Vishay_T58_A0_3216'))
    cap.SetReference('C1')
    cap.SetValue('100u 6.3V Polymer')
    cap.SetPosition(vector(105.1,100.0))
    for pad in cap.Pads():
        pad.SetNet(board.FindNet('/'+(RAIL if pad.GetNumber()=='1' else 'GND')))
    cap.SetPath(p.KIID_PATH('/'+uid('sheet')+'/'+uid('C1')))
    for ref, (x,y,net) in PAD.items():
        footprint = p.FootprintLoad(str(library), 'BenchWire_1p2mm')
        board.Add(footprint)
        footprint.SetFPID(p.LIB_ID('fixture','BenchWire_1p2mm'))
        footprint.SetReference(ref)
        footprint.SetValue('DUT +1.1V' if net == RAIL else 'DUT GND')
        footprint.SetPosition(vector(x,y))
        footprint.SetPath(p.KIID_PATH('/'+uid('sheet')+'/'+uid(ref)))
        next(iter(footprint.Pads())).SetNet(board.FindNet('/'+net))
    routed(board, RAIL, p.F_Cu, .60, ((102.0,99.2),(102.945,99.2),(103.745,100.0)))
    routed(board, 'GND', p.F_Cu, .60, ((102.0,100.8),(101.9,100.9),(101.9,101.5)))
    routed(board, 'GND', p.F_Cu, .60, ((106.455,100.0),(106.455,100.8)))
    for at in ((101.9,101.5),(102.6,101.5),(106.455,100.8),(106.455,101.5)):
        via(board,'GND',at)
    routed(board,'GND',p.F_Cu,.60,((101.9,101.5),(102.6,101.5)))
    routed(board,'GND',p.F_Cu,.60,((106.455,100.8),(106.455,101.5)))
    # The back return joins the two pairs of ground vias with a wide trace.
    routed(board,'GND',p.B_Cu,1.60,((101.9,100.8),(106.455,100.8)))
    routed(board,'GND',p.B_Cu,.60,((101.9,100.8),(101.9,101.5)))
    routed(board,'GND',p.B_Cu,.60,((102.6,100.8),(102.6,101.5)))
    routed(board,'GND',p.B_Cu,.60,((106.455,100.8),(106.455,101.5)))
    label(board, '+', (100.82,99.2))
    label(board, 'G', (100.82,100.8))
    label(board, '+', (103.13,98.67))
    label(board, 'A3 DAMP', (104.18,98.10))
    p.SaveBoard(str(directory/f'{NAME}.kicad_pcb'), board)


def embedded(path, part, qualified):
    content = path.read_text(encoding='utf-8')
    match = re.search(r'\(symbol "'+part+r'"\s',content)
    if not match:
        raise ValueError(f'{part} missing from {path}')
    return _expression(content,match.start()).replace(f'(symbol "{part}"', f'(symbol "{qualified}"', 1)


def build_schematic(directory, symbols):
    cap = embedded(symbols/'Device.kicad_sym','C_Polarized','Device:C_Polarized')
    tp = embedded(symbols/'Connector.kicad_sym','TestPoint','Connector:TestPoint')
    body = []
    for name, (value, footprint, lib, x, y) in {
        'C1': ('100u 6.3V Polymer', CAP_LIBRARY,'Device:C_Polarized',104.14,76.20),
        'TP1': ('DUT +1.1V',WIRE_LIBRARY,'Connector:TestPoint',63.50,69.85),
        'TP2': ('DUT GND',WIRE_LIBRARY,'Connector:TestPoint',63.50,80.01),
    }.items():
        properties = [('Reference',name, y-7.62,''),('Value',value,y-5.08,''),('Footprint',footprint,y,'(hide yes)')]
        if name == 'C1':
            properties = [('Reference',name,y-2.54,''),('Value',value,y+2.54,''),('Footprint',footprint,y,'(hide yes)'),
                          ('MPN',PART,y,'(hide yes)')]
        prop_x = x+3.81 if name=='C1' else x
        justify='(justify left)' if name=='C1' else ''
        fields = ''.join(f'(property "{key}" "{val}" (at {prop_x} {fy} 0) '
                         f'(effects (font (size 1.27 1.27)) {justify} {hidden}))' for key,val,fy,hidden in properties)
        pins = ''.join(f'(pin "{i}" (uuid "{uid(name+str(i))}"))' for i in range(1,3 if name=='C1' else 2))
        body.append(f'(symbol (lib_id "{lib}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) '
                    f'(uuid "{uid(name)}") {fields} {pins} (instances (project "{NAME}" '
                    f'(path "/{uid("sheet")}" (reference "{name}") (unit 1)))))')
    for name, points in {'supply':((63.5,69.85),(104.14,69.85),(104.14,72.39)),
                         'return':((63.5,80.01),(104.14,80.01))}.items():
        for index,(a,b) in enumerate(zip(points,points[1:])):
            body.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) '
                        f'(uuid "{uid(name+str(index))}"))')
    for net, y in ((RAIL,69.85),('GND',80.01)):
        body.append(f'(label "{net}" (at 81.28 {y} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid(net)}"))')
    for y,text in ((97.79,'Fit on a de-energized card for external bench measurements.'),
                   (102.87,'TP1 to local rail positive; TP2 to the adjacent DUT ground.')):
        body.append(f'(text "{text}" (at 63.50 {y} 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uid(text)}"))')
    text = (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid("sheet")}") (paper "A4") '
            '(title_block (title "A3 single-rail damper test coupon") (rev "E1"))\n'
            f'(lib_symbols {cap} {tp})\n'+'\n'.join(body)+'\n(embedded_fonts no))\n')
    (directory/f'{NAME}.kicad_sch').write_text(text,encoding='utf-8',newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--symbols',type=Path,required=True,help='KiCad standard symbol library directory')
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    build_board(args.output)
    build_schematic(args.output,args.symbols)
    project = {'meta': {'filename':f'{NAME}.kicad_pro','version':1},
               'board': {'design_settings': {'rules': {'min_clearance':.15,'min_track_width':.20,'min_copper_edge_clearance':.20}}}}
    (args.output/f'{NAME}.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf-8',newline='\n')


if __name__ == '__main__':
    main()
