"""Create the initial editable KiCad scaffold once, using KiCad's bundled Python."""
from pathlib import Path
import csv
import json
import re
import uuid
import pcbnew

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware' / 'x61_accel'
LIB = Path('C:/Program Files/KiCad/9.0/share/kicad')

def uid():
    return str(uuid.uuid4())

def expr_at(text, start):
    depth, quoted, escaped = 0, False, False
    for i in range(start, len(text)):
        c = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if not depth:
                return text[start:i + 1]
    raise ValueError('Unbalanced library expression')

for extension in ('kicad_pro', 'kicad_sch', 'kicad_pcb'):
    if (CAD / f'x61_accel.{extension}').exists():
        raise SystemExit('CAD files already exist; edit them in KiCad. Refusing overwrite.')

library = (LIB / 'symbols' / 'Connector.kicad_sym').read_text(encoding='utf-8')
symbol = expr_at(library, library.index('(symbol "Bus_PCI_Express_Mini"'))
pins = []
for match in re.finditer(r'\(pin (?:input|output|bidirectional|passive|power_in|power_out|open_collector|no_connect)\s', symbol):
    pin = expr_at(symbol, match.start())
    number = re.search(r'\(number "([^"]+)"', pin).group(1)
    name = re.search(r'\(name "([^"]+)"', pin).group(1)
    pos = re.search(r'\(at ([\d.-]+) ([\d.-]+) ([\d.-]+)\)', pin)
    pins.append((int(number) if number.isdigit() else number, name, *map(float, pos.groups())))
assert sorted(p[0] for p in pins if isinstance(p[0], int)) == list(range(1, 53)), 'Expected 52 contacts'

nets = {31:'HOST_TX_N',33:'HOST_TX_P',23:'HOST_RX_N',25:'HOST_RX_P',
        11:'REFCLK_N',13:'REFCLK_P',22:'PERST_N',7:'CLKREQ_N'}
for n in (2,24,39,41,52):
    nets[n] = 'SLOT_3V3'
for n in (4,9,15,18,21,26,27,29,34,35,37,40,43,50):
    nets[n] = 'GND'
with (CAD / 'pin-map.csv').open('w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['pin','kicad_symbol_name','draft_net','status'])
    for n, name, *_ in sorted(pins, key=lambda p: p[0] if isinstance(p[0], int) else 99):
        writer.writerow([n,name,nets.get(n,'NC'),'DRAFT_VERIFY_AGAINST_STANDARD_AND_HOST'])

root_id, j_id = uid(), uid()
cached = symbol.replace('(symbol "Bus_PCI_Express_Mini"', '(symbol "Connector:Bus_PCI_Express_Mini"', 1)
sch = [f'''(kicad_sch (version 20250114) (generator "eeschema")
  (uuid "{root_id}") (paper "A4")
  (title_block (title "X61 Mini PCIe FPGA Accelerator - INTERFACE DRAFT")
    (date "2026-09-05") (rev "A0") (comment 1 "NOT FOR FABRICATION - FPGA / power / footprint pending"))
  (lib_symbols {cached})''']

def note(text, x, y, size=1.27):
    sch.append(f'(text {json.dumps(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{uid()}"))')

note('A0: CONNECTOR INTERFACE ONLY', 25, 24, 2)
note('No FPGA, power circuit, coupling or clock circuitry implemented.', 25, 30)
note('J1 footprint pending: a card-edge pattern is required, not a socket.', 25, 35)
sx, sy = 76.2, 91.44
sch.append(f'''(symbol (lib_id "Connector:Bus_PCI_Express_Mini") (at {sx} {sy} 0)
  (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{j_id}")
  (property "Reference" "J1" (at 108 48 0) (effects (font (size 1.27 1.27))))
  (property "Value" "Bus_PCI_Express_Mini" (at 108 52 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)) (hide yes)))
  {''.join(f'(pin "{p[0]}" (uuid "{uid()}"))' for p in pins)}
  (instances (project "x61_accel" (path "/{root_id}" (reference "J1") (unit 1)))))''')
used_positions = {}
for n, name, px, py, angle in pins:
    x, y = round(sx + px, 4), round(sy - py, 4)
    net = nets.get(n)
    pos = (x, y)
    if pos in used_positions:
        assert used_positions[pos] == net, 'Stacked pin net mismatch'
        continue
    used_positions[pos] = net
    if not net:
        sch.append(f'(no_connect (at {x} {y}) (uuid "{uid()}"))')
        continue
    dx, dy = {0:(-10.16,0),180:(10.16,0),90:(0,10.16),270:(0,-10.16)}[int(angle)]
    ex, ey = round(x + dx, 4), round(y + dy, 4)
    sch.append(f'(wire (pts (xy {x} {y}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
    # Labels at their outer endpoint point toward the wire for readability.
    label_angle = (90 if dy else 0) if dx >= 0 else 180
    sch.append(f'(label "{net}" (at {ex} {ey} {label_angle}) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))')

note('PLANNED IMPLEMENTATION', 152, 55, 1.8)
for i, text in enumerate([
    'HOST_TX -> FPGA SERDES RX',
    'FPGA SERDES TX -> HOST_RX (TX AC coupling TBD)',
    'REFCLK -> input conditioning -> SERDES clock',
    'PERST + rail-good + config-done -> endpoint reset',
    'CLKREQ: open-drain circuit to be designed',
    'SLOT_3V3 -> protection -> sequenced rails',
    'LFE5UM-25 / -45 candidate; final MPN pending',
    'SPI flash + JTAG recovery + test points',
    'BAR registers <-> BRAM <-> CRC32 engine',
    'All electrical / mechanical details require review',
]):
    note(text, 152, 63 + i * 6)
note('DRAFT: verify pin numbering, connector faces and host wiring before layout.', 25, 151)
note('See docs/design.md, docs/interface.md and docs/verification.md.', 25, 158)
sch.append('(embedded_fonts no))')
(CAD / 'x61_accel.kicad_sch').write_text('\n'.join(sch), encoding='utf-8')

pro = json.loads((LIB / 'template' / 'kicad.kicad_pro').read_text(encoding='utf-8'))
pro['meta']['filename'] = 'x61_accel.kicad_pro'
pro['text_variables'] = {'DESIGN_STATUS':'A0_NOT_FOR_FABRICATION'}
(CAD / 'x61_accel.kicad_pro').write_text(json.dumps(pro, indent=2)+'\n', encoding='utf-8')

board = pcbnew.BOARD()
board.SetCopperLayerCount(6)
board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.0))
title = board.GetTitleBlock()
title.SetTitle('X61 FPGA - provisional placement study')
title.SetRevision('A0')
title.SetDate('2026-09-05')
title.SetComment(0,'NOT FOR FABRICATION - no card edge, key or mounting holes')

def line(x1,y1,x2,y2,layer):
    item = pcbnew.PCB_SHAPE()
    item.SetShape(pcbnew.SHAPE_T_SEGMENT)
    item.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1),pcbnew.FromMM(y1)))
    item.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2),pcbnew.FromMM(y2)))
    item.SetLayer(layer)
    item.SetWidth(pcbnew.FromMM(0.1))
    board.Add(item)

def rectangle(x,y,w,h,layer):
    for a,b,c,d in [(x,y,x+w,y),(x+w,y,x+w,y+h),(x+w,y+h,x,y+h),(x,y+h,x,y)]:
        line(a,b,c,d,layer)

def board_text(text,x,y,size=1):
    item = pcbnew.PCB_TEXT(board)
    item.SetText(text)
    item.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x),pcbnew.FromMM(y)))
    item.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size),pcbnew.FromMM(size)))
    item.SetTextThickness(pcbnew.FromMM(0.15))
    item.SetLayer(pcbnew.Dwgs_User)
    board.Add(item)

rectangle(100,70,30,50.95,pcbnew.Edge_Cuts)
rectangle(106.5,85,17,17,pcbnew.Dwgs_User)
board_text('FPGA AREA\n17 x 17 mm\nNO FOOTPRINT',115,93.5)
board_text('POWER / FLASH / JTAG\nPLACEMENT TBD',115,77,0.9)
board_text('CARD EDGE / KEY TBD\nNO PADS',115,115,0.9)
board_text('A0 - NOT FOR FABRICATION',115,64,1.2)
board_text('30 x 50.95 mm PROVISIONAL\n1.0 mm / 6 layers: assumptions only',115,127,0.9)
assert pcbnew.SaveBoard(str(CAD / 'x61_accel.kicad_pcb'), board)
print(f'Created {CAD}; 52 connector pins; PCB has no footprints or tracks.')
