"""Create a review library from Lattice document 50490, not another FPGA model.

Download the vendor CSV to build/sources/ecp5um25-pinout.csv first. This exports
factual ball mappings; the source document itself is not redistributed.
"""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import pcbnew

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware' / 'x61_accel'
SOURCE = ROOT / 'build/sources/ecp5um25-pinout.csv'
LIB = CAD / 'x61_fpga.kicad_sym'
NAME = 'LFE5UM-25F-8BG381C'
FOOTPRINT = 'Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm'
if LIB.exists():
    raise SystemExit('Review symbol already exists; refusing overwrite.')
raw = SOURCE.read_bytes()
rows = list(csv.DictReader(raw.decode('utf-8-sig').splitlines()[4:]))
rows = [r for r in rows if r['CABGA381'] != '-']
balls = [r['CABGA381'] for r in rows]
assert len(balls) == len(set(balls)) == 381
package = pcbnew.FootprintLoad('C:/Program Files/KiCad/9.0/share/kicad/footprints/Package_BGA.pretty', FOOTPRINT)
assert set(balls) == {p.GetNumber() for p in package.Pads()}, 'Vendor / footprint pad mismatch'

groups = defaultdict(list)
for r in rows:
    fn = r['Pin/Ball Function']
    if fn == 'GND':
        group = 'GROUND'
    elif fn.startswith('VCC'):
        group = 'POWER'
    elif fn in ('NC','RESERVED'):
        group = 'UNUSED'
    elif r['Bank'] == '50':
        group = 'SERDES_DCU0'
    elif r['Bank'] in ('8','40'):
        group = 'CONFIG_JTAG'
    else:
        group = 'IO_BANK_' + r['Bank']
    groups[group].append(r)

def key(r):
    ball = r['CABGA381']
    return re.match(r'[A-Z]+',ball).group(), int(re.search(r'\d+',ball).group())

units=[]
for group in sorted(groups):
    entries=sorted(groups[group],key=key)
    # Split large groups to keep each unit usable on A4 sheets.
    for start in range(0,len(entries),48):
        units.append((group + (f'_{start//48+1}' if len(entries)>48 else ''),entries[start:start+48]))

out=[f'''(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")
 (symbol "{NAME}" (pin_names (offset 0.508)) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 5.08 0) (effects (font (size 1.27 1.27))))
 (property "Value" "{NAME}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "Package_BGA:{FOOTPRINT}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Datasheet" "https://www.latticesemi.com/view_document?document_id=50461" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Description" "Draft 381-ball mapping verified against vendor CSV 50490; electrical review pending" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))''']
normalized=[]
for unit,(group,entries) in enumerate(units,1):
    height=(max(1,(len(entries)+1)//2)+2)*2.54
    out.append(f'''(symbol "{NAME}_{unit}_1"
      (rectangle (start -22.86 0) (end 22.86 {-height}) (stroke (width 0.254) (type default)) (fill (type background)))
      (text "{group}" (at 0 -2.54 0) (effects (font (size 1 1))))''')
    for i,r in enumerate(entries):
        ball,fn=r['CABGA381'],r['Pin/Ball Function']
        side=i%2
        x=25.4 if side else -25.4
        y=-(i//2+2)*2.54
        angle=180 if side else 0
        # Conservative types for configuration pins until protocol review.
        typ='passive'
        if fn.startswith('VCC') or fn=='GND': typ='power_in'
        elif fn=='NC': typ='no_connect'
        elif fn.startswith(('HDRX','REFCLK')): typ='input'
        elif fn.startswith('HDTX') or fn=='TDO': typ='output'
        elif re.fullmatch(r'P[LRBT]\d+[A-D]',fn): typ='bidirectional'
        out.append(f'''(pin {typ} line (at {x} {y} {angle}) (length 2.54)
          (name "{fn}" (effects (font (size 0.9 0.9))))
          (number "{ball}" (effects (font (size 0.9 0.9)))))''')
        normalized.append([ball,fn,r['Bank'],r['Dual Function'],unit,group,typ])
    out.append(')')
out.append('))')
LIB.write_text('\n'.join(out)+'\n',encoding='utf-8',newline='\n')
(CAD / 'sym-lib-table').write_text('''(sym_lib_table
 (version 7)
 (lib (name "x61_fpga")(type "KiCad")(uri "${KIPRJMOD}/x61_fpga.kicad_sym")(options "")(descr "Vendor ball map review symbols"))
)
''',encoding='utf-8')
with (CAD/'fpga-ball-map.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.writer(f)
    w.writerow(['ball','function','bank','dual_function','symbol_unit','unit_name','draft_electrical_type'])
    w.writerows(normalized)
report={'source_url':'https://www.latticesemi.com/view_document?document_id=50490',
        'source_sha256':hashlib.sha256(raw).hexdigest(),'source_header':raw.decode().splitlines()[:3],
        'candidate_mpn':NAME,'balls':len(balls),'unique_balls':len(set(balls)),
        'footprint':f'Package_BGA:{FOOTPRINT}','pad_set_matches_vendor':True,
        'units':{str(i):name for i,(name,_) in enumerate(units,1)},
        'status':'Ball numbers checked. Electrical types, voltages, footprint geometry and connections pending.'}
(CAD/'fpga-pin-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
