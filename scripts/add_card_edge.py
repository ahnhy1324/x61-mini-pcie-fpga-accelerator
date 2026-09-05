"""One-time A0 -> A1 mechanical update; run with KiCad's bundled Python.

Source: PCI-SIG Mini Card CEM Rev 1.2, figures 2-3/2-5/2-6/2-7.
The card still requires electrical design, host fit check and fabrication review.
"""
import csv
import math
from pathlib import Path
import re
import pcbnew

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware' / 'x61_accel'
PRETTY = CAD / 'x61.pretty'
NAME = 'Mini_PCIe_Full_CardEdge_A1'
board = pcbnew.LoadBoard(str(CAD / 'x61_accel.kicad_pcb'))
if list(board.GetFootprints()):
    raise SystemExit('Board already contains footprints; refusing to overwrite layout.')
PRETTY.mkdir(exist_ok=True)
fp = [f'''(footprint "{NAME}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "Full-Mini card edge, CEM Rev1.2 Fig2-3/2-5; draft, verify host fit")
 (tags "Mini PCIe card edge gold fingers full mini")
 (attr smd)
 (property "Reference" "J1" (at 0 -7 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "Mini_PCIe_Full_CardEdge_A1" (at 0 -9 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))''']
for pin in range(1, 53):
    i = (pin - 1) // 2
    x = (3.2 + i * 0.8 if i < 8 else 12.8 + (i - 8) * 0.8)
    if pin % 2 == 0:
        x += 0.4
    layer = 'F' if pin % 2 else 'B'
    # Inner edge 2.55 mm from card edge; outer edge setback 0.15 mm.
    fp.append(f'(pad "{pin}" connect rect (at {x-15:.4f} -1.35) (size 0.6 2.4) '
              f'(layers "{layer}.Cu" "{layer}.Mask") (solder_mask_margin 0))')
for x in (-12.1, 12.1):
    fp.append(f'(pad "" np_thru_hole circle (at {x} -48.05) (size 2.6 2.6) '
              '(drill 2.6) (layers "*.Cu" "*.Mask"))')
fp.append(')')
(PRETTY / f'{NAME}.kicad_mod').write_text('\n'.join(fp), encoding='utf-8')
(CAD / 'fp-lib-table').write_text('''(fp_lib_table
 (version 7)
 (lib (name "x61")(type "KiCad")(uri "${KIPRJMOD}/x61.pretty")(options "")(descr "Project card-edge footprints"))
)
''', encoding='utf-8')

connector = pcbnew.FootprintLoad(str(PRETTY), NAME)
connector.SetFPID(pcbnew.LIB_ID('x61', NAME))
connector.SetReference('J1')
connector.SetValue('Bus_PCI_Express_Mini')
connector.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(115), pcbnew.FromMM(120.95)))
schematic = (CAD / 'x61_accel.kicad_sch').read_text(encoding='utf-8')
instance_start = schematic.index('(symbol (lib_id "Connector:Bus_PCI_Express_Mini")')
path = pcbnew.KIID_PATH()
for text in (schematic, schematic[instance_start:]):
    path.push_back(pcbnew.KIID(re.search(r'\(uuid "([^"]+)"\)', text).group(1)))
connector.SetPath(path)
pinmap = {r['pin']:r['draft_net'] for r in csv.DictReader((CAD / 'pin-map.csv').open())}
nets = {}
for name in set(pinmap.values()) - {'NC'}:
    net = pcbnew.NETINFO_ITEM(board, '/' + name)
    board.Add(net)
    nets[name] = net
for pad in connector.Pads():
    name = pinmap.get(pad.GetNumber(), 'NC')
    if name in nets:
        pad.SetNet(nets[name])
board.Add(connector)

# Preserve the existing non-mechanical work. Replace the A0 rectangle only.
for item in list(board.GetDrawings()):
    if item.GetLayer() == pcbnew.Edge_Cuts:
        board.Remove(item)
    elif isinstance(item, pcbnew.PCB_TEXT):
        text = item.GetText()
        if 'CARD EDGE / KEY TBD' in text:
            board.Remove(item)
        elif 'A0 -' in text:
            item.SetText('A1 - NOT FOR FABRICATION')
        elif '30 x 50.95' in text:
            item.SetText('Full-Mini Rev1.2 nominal outline\n1.0 mm / 6 layers: stackup TBD')

def xy(x,y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(100+x), pcbnew.FromMM(70+y))

def line(a,b,layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE()
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(xy(*a)); s.SetEnd(xy(*b))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(0.05))
    board.Add(s)

def arc(a,mid,b):
    s = pcbnew.PCB_SHAPE()
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(xy(*a),xy(*mid),xy(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05))
    board.Add(s)

# Top view, connector at bottom, pin 1 at left. R0.5 shoulder is <= R0.8 max.
for a,b in [((0,0),(30,0)),((30,0),(30,47.75)),((30,47.75),(28.35,47.75)),
            ((27.85,48.25),(27.85,50.95)),((27.85,50.95),(11.9,50.95)),
            ((11.9,50.95),(11.9,47.7)),((10.4,47.7),(10.4,50.95)),
            ((10.4,50.95),(2.15,50.95)),((2.15,50.95),(2.15,48.25)),
            ((1.65,47.75),(0,47.75)),((0,47.75),(0,0))]:
    line(a,b)
arc((28.35,47.75),(27.99644661,47.89644661),(27.85,48.25))
arc((11.9,47.7),(11.15,46.95),(10.4,47.7))
arc((2.15,48.25),(2.00355339,47.89644661),(1.65,47.75))

def keepout(x1,y1,x2,y2,layers,tracks=True,footprints=True):
    zone = pcbnew.ZONE(board)
    zone.SetIsRuleArea(True)
    layer_set = pcbnew.LSET()
    for layer in layers:
        layer_set.AddLayer(layer)
    zone.SetLayerSet(layer_set)
    zone.SetDoNotAllowTracks(tracks)
    zone.SetDoNotAllowVias(tracks)
    zone.SetDoNotAllowCopperPour(tracks)
    zone.SetDoNotAllowPads(tracks)
    zone.SetDoNotAllowFootprints(footprints)
    outline = zone.Outline()
    outline.NewOutline()
    for p in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:
        v=xy(*p); outline.Append(v.x,v.y)
    # Exempt only the drill itself, not a copper landing pad. The 32-sided
    # opening fully encloses the radius-1.3 mm NPTH (minimum radius > 1.3).
    hole = outline.NewHole()
    for i in range(32):
        a = -2 * math.pi * i / 32
        v = xy((x1+x2)/2 + 1.32*math.cos(a), 2.9 + 1.32*math.sin(a))
        outline.Append(v.x,v.y,-1,hole)
    board.Add(zone)

# Mounting keepouts include all copper layers. Connector component keepout
# is documented graphically: J1 itself contains contact pads and spans holes.
for x in (0,24.2):
    keepout(x,0,x+5.8,5.8,[pcbnew.F_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu,
                           pcbnew.In3_Cu,pcbnew.In4_Cu,pcbnew.B_Cu],footprints=False)
for y in (45.85,47.75):
    line((0,y),(30,y),pcbnew.Dwgs_User)
board.GetTitleBlock().SetRevision('A1-mech')
board.GetTitleBlock().SetComment(0,'Card edge draft only; FPGA/power/routing and host fit pending')
pcbnew.SaveBoard(str(CAD / 'x61_accel.kicad_pcb'),board)

# Scope this replacement to the instance, not the embedded upstream symbol.
sch_path = CAD / 'x61_accel.kicad_sch'
sch = sch_path.read_text(encoding='utf-8')
start = sch.index('(symbol (lib_id "Connector:Bus_PCI_Express_Mini")')
sch = sch[:start] + sch[start:].replace('(property "Footprint" ""',
                                       f'(property "Footprint" "x61:{NAME}"',1)
sch = sch.replace('J1 footprint pending: a card-edge pattern is required, not a socket.',
                  'J1: project card-edge footprint, CEM Rev1.2 geometry; host fit pending.')
sch = sch.replace('(rev "A0")','(rev "A1-mech")')
sch = sch.replace('FPGA / power / footprint pending','FPGA / power / routing pending')
sch_path.write_text(sch,encoding='utf-8')
print('Added 52 contact pads, 2 NPTH holes, keyed outline and mount keepouts.')
