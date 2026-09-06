"""Create the current A3 hardware review from the committed A1 mechanics.

KiCad bundled Python required. Refuses to overwrite manual edits to generated CAD.
No FPGA software is generated, built or modified by this script.
"""
from pathlib import Path
from collections import defaultdict
import csv
import hashlib
import json
import re
import subprocess
import uuid
import math
import sys
import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware/x61_accel'
if '--legacy-a2' not in sys.argv and '--a3' not in sys.argv:
    sys.argv.append('--a3')
if '--schematic-only' not in sys.argv and '--reset-placement' not in sys.argv and (CAD/'x61_accel.kicad_pcb').exists():
    existing=pcb.LoadBoard(str(CAD/'x61_accel.kicad_pcb'))
    if len(existing.GetTracks())>12:
        raise RuntimeError('Routed PCB exists. Use --schematic-only, or explicitly --reset-placement to rebuild and rerun all routing stages.')
LIB = Path('C:/Program Files/KiCad/9.0/share/kicad')
BASE = 'e7494a8'
BUILD = ROOT / 'build/a2'
BUILD.mkdir(parents=True, exist_ok=True)
STAMP = CAD / 'a2-generated-sha256.json'
old_hashes = json.loads(STAMP.read_text()) if STAMP.exists() else {}
outputs = dict(old_hashes)

def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'x61-pcb-a2/' + key))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def base_file(name):
    return subprocess.check_output(['git', 'show', f'{BASE}:hardware/x61_accel/{name}'], cwd=ROOT)

def save(name, data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    # These outputs are text CAD/BOM files. Match .gitattributes so source
    # checksums remain valid after Git checkout on either Windows or Linux.
    data=data.replace(b'\r\n',b'\n')
    path = CAD / name
    if path.exists():
        raw=path.read_bytes()
        current = sha(raw)
        lf=raw.replace(b'\r\n',b'\n')
        equivalent={current,sha(lf),sha(lf.replace(b'\n',b'\r\n'))}
        if name == 'x61_accel.kicad_pro':
            prior_project=json.loads(raw)
            prior_project['net_settings']['classes']=sorted(prior_project['net_settings']['classes'],
                key=lambda item:(item['name']!='Default',item['priority'],item['name']))
            prior_bytes=(json.dumps(prior_project,indent=2)+'\n').encode('utf-8')
            equivalent.add(sha(prior_bytes))
            equivalent.add(sha(prior_bytes.replace(b'\n',b'\r\n')))
        allowed = old_hashes.get(name)
        # KiCad CLI may alphabetize net-class rows when it saves the project.
        # Accept only a semantically identical project, ignoring that row order;
        # all rule values, priorities and other fields must still match exactly.
        if name == 'x61_accel.kicad_pro':
            def normalized_project(blob):
                project = json.loads(blob)
                classes = project.get('net_settings', {}).get('classes')
                if classes is not None:
                    project['net_settings']['classes'] = sorted(classes, key=lambda item:item['name'])
                return project
            if normalized_project(raw) == normalized_project(data):
                allowed = current
        if not allowed and name in ('x61_accel.kicad_sch', 'x61_accel.kicad_pcb', 'x61_accel.kicad_pro', 'sym-lib-table'):
            allowed = sha(base_file(name))
            if path.read_bytes().replace(b'\r\n', b'\n') == base_file(name).replace(b'\r\n', b'\n'):
                allowed = current
        if allowed not in equivalent and current != sha(data):
            raise RuntimeError(f'Manual edits or unknown file: {path}; refusing overwrite')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    outputs[name] = sha(data)
    # A later CLI failure must not misclassify our already-written files as edits.
    STAMP.write_bytes((json.dumps(outputs,indent=2)+'\n').encode('utf-8'))

def expr(text, start):
    depth = 0
    quoted = escaped = False
    for i in range(start, len(text)):
        c = text[i]
        if quoted:
            if escaped: escaped = False
            elif c == '\\': escaped = True
            elif c == '"': quoted = False
        elif c == '"': quoted = True
        elif c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return text[start:i+1]
    raise ValueError('Unbalanced expression')

symbols = {}
def stock(lib, name):
    key = lib + ':' + name
    if key in symbols: return key
    t = (LIB / 'symbols' / (lib + '.kicad_sym')).read_text(encoding='utf-8')
    block = expr(t, t.index(f'(symbol "{name}"'))
    assert '(extends ' not in block, key
    symbols[key] = block.replace(f'(symbol "{name}"', f'(symbol "{key}"', 1)
    return key

def box(name, pins, footprint):
    key = 'x61_hw:' + name
    h = (len(pins) + 1) * 2.54
    s = [f'(symbol "{key}" (in_bom yes) (on_board yes) (pin_names (offset 0.5))',
         f'(property "Reference" "U" (at 0 5 0) (effects (font (size 1 1))))',
         f'(property "Value" "{name}" (at 0 2.5 0) (effects (font (size 1 1))))',
         f'(property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))',
         f'(symbol "{name}_1_1" (rectangle (start -12.7 0) (end 12.7 {-h}) (stroke (width 0.254) (type default)) (fill (type background)))']
    for i, (n, fn, typ) in enumerate(pins):
        side = i % 2
        x, angle = (15.24, 180) if side else (-15.24, 0)
        y = -(i+1) * 2.54
        s.append(f'(pin {typ} line (at {x} {y} {angle}) (length 2.54) (name "{fn}" (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))')
    s.append('))')
    symbols[key] = '\n'.join(s)
    return key

LED = stock('Device', 'LED')
RES = stock('Device', 'R')
CAP = stock('Device', 'C')
IND = stock('Device', 'L')
BEAD = stock('Device', 'FerriteBead')
stock_con = stock('Connector', 'Bus_PCI_Express_Mini')
CON = 'x61_hw:Mini_PCIe_Card_A2'
symbols[CON] = symbols[stock_con].replace('Connector:Bus_PCI_Express_Mini',CON).replace('Bus_PCI_Express_Mini_','Mini_PCIe_Card_A2_')
for m in list(re.finditer(r'\(pin \w+ \w+',symbols[CON]))[::-1]:
    pin=expr(symbols[CON],m.start())
    n=re.search(r'\(number "([^"]+)"',pin).group(1)
    if n=='MP':
        symbols[CON]=symbols[CON][:m.start()]+symbols[CON][m.start()+len(pin):]
        continue
    typ='output' if n in ('31','33','11','13','22') else 'input' if n in ('23','25','7') else None
    if typ: symbols[CON]=symbols[CON][:m.start()]+re.sub(r'^\(pin \w+','(pin '+typ,pin)+symbols[CON][m.start()+len(pin):]
TEST = stock('Connector', 'TestPoint')
FLAG = stock('power', 'PWR_FLAG')
BUCK_FP = 'Package_SON:Texas_VSON-HR-8_1.5x2mm_P0.5mm'
BUCK = box('TPS62822DLCR', [('1','EN','input'),('2','FB','input'),('3','AGND','power_in'),('4','NC','no_connect'),('5','PGND','power_in'),('6','SW','power_out'),('7','VIN','power_in'),('8','PG','open_collector')], BUCK_FP)
SWITCH = box('TPS2553DBVR', [('1','IN','power_in'),('2','GND','power_in'),('3','EN','input'),('4','FAULT_N','open_collector'),('5','ILIM','passive'),('6','OUT','power_out')], 'Package_TO_SOT_SMD:SOT-23-6')
SUPERVISOR = box('TPS3808G18DBVR', [('1','RESET_N','open_collector'),('2','GND','power_in'),('3','MR_N','input'),('4','CT','passive'),('5','SENSE','input'),('6','VDD','power_in')], 'Package_TO_SOT_SMD:SOT-23-6')
BUFFER = box('SN74LVC1G07DCKR_PERST' if '--a3' in sys.argv else 'SN74LVC1G07DBVR', [('1','NC','no_connect'),('2','A','input'),('3','GND','power_in'),('4','Y','open_collector'),('5','VCC','power_in')], 'Package_TO_SOT_SMD:SOT-353_SC-70-5' if '--a3' in sys.argv else 'Package_TO_SOT_SMD:SOT-23-5')
FLASH = box('W25Q32JWZPIQ', [('1','CS_N','input'),('2','IO1_DO','bidirectional'),('3','IO2_WP_N','bidirectional'),('4','GND','power_in'),('5','IO0_DI','bidirectional'),('6','CLK','input'),('7','IO3_HOLD_N','bidirectional'),('8','VCC','power_in'),('9','EP','power_in')], 'Package_SON:WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm')
LEDBUF = box('SN74LVC2G06DCKR', [('1','1A','input'),('2','GND','power_in'),('3','2A','input'),('4','2Y','open_collector'),('5','VCC','power_in'),('6','1Y','open_collector')], 'Package_TO_SOT_SMD:SOT-363_SC-70-6')
SCHMITT = box('SN74LVC2G17DCKR', [('1','1A','input'),('2','GND','power_in'),('3','2A','input'),('4','2Y','output'),('5','VCC','power_in'),('6','1Y','output')], 'Package_TO_SOT_SMD:SOT-363_SC-70-6')
JTAG = box('JTAG_1V8_POGO', [(str(i), n, 'passive') for i,n in enumerate(['VTREF','GND','TCK','TMS','TDI','TDO'],1)], 'x61:JTAG_Pogo_2x03_P1.27_A2')
FPGA_NAME = 'LFE5UM-25F-8BG381C'
FPGA = 'x61_hw:' + FPGA_NAME
t = (CAD/'x61_fpga.kicad_sym').read_text()
symbols[FPGA] = expr(t,t.index(f'(symbol "{FPGA_NAME}"')).replace(f'(symbol "{FPGA_NAME}"', f'(symbol "{FPGA}"',1)
# Configuration-specific types in the embedded A2 instance only.
for m in list(re.finditer(r'\(pin \w+ line', symbols[FPGA]))[::-1]:
    pin = expr(symbols[FPGA], m.start())
    fn = re.search(r'\(name "([^"]+)"',pin).group(1)
    typ = {'TDI':'input','TMS':'input','TCK':'input','CCLK':'output','PROGRAMN':'input','CFG_0':'input','CFG_1':'input','CFG_2':'input','INITN':'open_collector','DONE':'open_collector'}.get(fn)
    if typ:
        symbols[FPGA] = symbols[FPGA][:m.start()] + re.sub(r'^\(pin \w+', '(pin '+typ, pin) + symbols[FPGA][m.start()+len(pin):]

root_text = base_file('x61_accel.kicad_sch').decode()
root_id = re.search(r'\(uuid "([^"]+)"', root_text).group(1)
j1_start = root_text.index('(symbol (lib_id')
j1_id = re.search(r'\(uuid "([^"]+)"', expr(root_text,j1_start)).group(1)
pages = {}
parts = {}
instances = {}

def page(name, title):
    pages[name] = {'title':title, 'body':[], 'libs':set(), 'id':root_id if name=='x61_accel' else uid(name), 'sheet':uid('sheet/'+name)}
    return name

def note(pg, text, x, y, size=1.27):
    pages[pg]['body'].append(f'(text {json.dumps(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{uid(pg+text)}"))')

def getpins(key, unit):
    block = symbols[key]
    result = []
    for m in re.finditer(r'\(symbol "[^"\n]+_(\d+)_(\d+)"',block):
        if int(m[1]) not in (0,unit): continue
        sub = expr(block,m.start())
        for p in re.finditer(r'\(pin \w+ \w+', sub):
            pin = expr(sub,p.start())
            n = re.search(r'\(number "([^"]+)"',pin).group(1)
            fn = re.search(r'\(name "([^"]+)"',pin).group(1)
            xyz = tuple(map(float,re.search(r'\(at ([\d.-]+) ([\d.-]+) ([\d.-]+)\)',pin).groups()))
            result.append((n,fn,*xyz))
    return result

def add(pg, key, ref, nets, x, y, value=None, fp=None, unit=1, place=None, purpose='', rotation=0, autowire=True, fields=None):
    x,y=round(round(x/1.27)*1.27,4),round(round(y/1.27)*1.27,4)
    p = pages[pg]
    p['libs'].add(key)
    pins = getpins(key,unit)
    assert pins, (key,unit)
    assert set(nets) <= {a[0] for a in pins}, (ref,set(nets)-{a[0] for a in pins})
    sid = j1_id if ref=='J1' else uid(ref+':'+str(unit))
    path = '/'+root_id + ('' if pg=='x61_accel' else '/'+p['sheet'])
    footprint = fp or (re.search(r'\(property "Footprint" "([^"]*)"',symbols[key]).group(1) if '(property "Footprint"' in symbols[key] else '')
    value = value or key.split(':')[1]
    rx,ry,vx,vy=x,y-7.62,x,y-5.08
    align=''
    if key in (RES,CAP,IND,BEAD,TEST):
        rx,ry,vx,vy=x+3.81,y-1.27,x+3.81,y+1.27
        align='(justify left)'
    if ref=='J1': rx,ry,vx,vy=85.09,40.64,85.09,43.18
    if rotation and key in (RES,CAP,IND,BEAD,LED): rx,ry,vx,vy,align=x,y-5.08,x,y-2.54,''
    if rotation and key==LED: rx,ry,vx,vy,align=x+5.08,y-1.27,x+5.08,y+1.27,'(justify left)'
    if fields: rx,ry,vx,vy=fields
    hidden='(hide yes)' if ref.startswith(('#','TP')) else ''
    if key==LED and rotation: hidden='(hide yes)'
    p['body'].append(f'''(symbol (lib_id "{key}") (at {x} {y} {rotation}) (unit {unit}) (in_bom {'no' if ref.startswith('#') else 'yes'}) (on_board {'no' if ref.startswith('#') else 'yes'}) (dnp {'yes' if ref in ('R1','R2') else 'no'}) (uuid "{sid}")
      (property "Reference" "{ref}" (at {rx} {ry} {rotation}) (effects (font (size 1.0 1.0)) {align} {'(hide yes)' if ref.startswith('#') else ''}))
      (property "Value" "{value}" (at {vx} {vy} {rotation}) (effects (font (size 0.85 0.85)) {align} {hidden}))
      (property "Footprint" "{footprint}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
      {''.join(f'(pin "{n}" (uuid "{uid(ref+str(unit)+n)}"))' for n,*_ in pins)}
      (instances (project "x61_accel" (path "{path}" (reference "{ref}") (unit {unit})))))''')
    seen = {}
    endpoints={}
    for n,fn,px,py,a in pins:
        c,s=math.cos(math.radians(rotation)),math.sin(math.radians(rotation))
        xx, yy = round(x+px*c-py*s,4),round(y-px*s-py*c,4)
        a=(a+rotation)%360
        endpoints[n]=(xx,yy)
        net = nets.get(n)
        if (xx,yy) in seen:
            assert seen[xx,yy]==net
            continue
        seen[xx,yy]=net
        pid = uid(ref+str(unit)+n+'wire')
        if net is None:
            p['body'].append(f'(no_connect (at {xx} {yy}) (uuid "{pid}"))')
        elif autowire:
            dx,dy = {0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[int(a)]
            ex,ey=round(xx+dx,4),round(yy+dy,4)
            angle = 0 if dx>0 else 180 if dx<0 else 270 if dy>0 else 90
            p['body'].append(f'(wire (pts (xy {xx} {yy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{pid}"))')
            if dx==0:
                bx=round(ex+5.08,4)
                p['body'].append(f'(wire (pts (xy {ex} {ey}) (xy {bx} {ey})) (stroke (width 0) (type default)) (uuid "{uid(pid+"bend")}"))')
                ex,angle=bx,0
            justify='right' if angle in (180,270) else 'left'
            p['body'].append(f'(global_label "{net}" (shape input) (at {ex} {ey} {angle}) (effects (font (size 0.85 0.85)) (justify {justify})) (uuid "{uid(pid+net)}"))')
    if ref not in parts:
        parts[ref]={'ref':ref,'value':value,'footprint':footprint,'pins':{},'path':path+'/'+sid,'place':place,'purpose':purpose}
    parts[ref]['pins'].update({n:nets.get(n) for n,*_ in pins})
    if ref in ('R1','R2'): parts[ref]['dnp']=True
    instances[ref,unit]={'page':pg,'key':key,'endpoints':endpoints,'x':x,'y':y,'rotation':rotation}

counts=defaultdict(int)
def passive(pg,kind,value,a,b,x,y,place=None,purpose='',fp=None):
    prefix,key,default = {'R':('R',RES,'Resistor_SMD:R_0402_1005Metric'),'C':('C',CAP,'Capacitor_SMD:C_0402_1005Metric'),'L':('L',IND,'Inductor_SMD:L_Murata_DFE201610P'),'FB':('FB',BEAD,'Inductor_SMD:L_0603_1608Metric')}[kind]
    counts[prefix]+=1
    ref=prefix+str(counts[prefix])
    add(pg,key,ref,{'1':a,'2':b},x,y,value,fp or default,place=place,purpose=purpose)
    return ref

main=page('x61_accel','X61 Mini PCIe - interface and SerDes')
power=page('power','Protected input and sequenced rails')
config=page('configuration','FPGA boot flash and 1.8V JTAG')
supply=page('fpga_supply','FPGA power and ground balls')
filters=page('filters','Analog filters and bank bulk capacitors')
decap=page('decoupling','Per-ball FPGA decoupling')
io=page('unused_io','Unused FPGA IO banks')
io2=page('unused_io_2','Unused IO and reserved balls')
debug=page('debug','Hardware status LEDs - no FPGA application required')
for pg in pages:
    note(pg,'A2 HARDWARE REVIEW - NOT FOR FABRICATION',20,17,2)
    note(pg,pages[pg]['title'],20,24,1.5)

pinmap={r['pin']:r['draft_net'] for r in csv.DictReader((CAD/'pin-map.csv').open())}
add(main,CON,'J1',{k:v for k,v in pinmap.items() if v!='NC'},65,91.44,fp='x61:Mini_PCIe_Full_CardEdge_A1')
rows=list(csv.DictReader((CAD/'fpga-ball-map.csv').open()))
fnets={}
for row in rows:
    fn,ball=row['function'],row['ball']
    if fn=='GND': fnets[ball]='GND'
    elif fn=='VCC': fnets[ball]='CORE_1V1'
    elif fn.startswith('VCCIO'): fnets[ball]='IO_1V8'
    elif fn=='VCCAUX': fnets[ball]='AUX_2V5'
    elif fn=='VCCA0': fnets[ball]='SERDES_1V1'
    elif fn=='VCCAUXA0': fnets[ball]='SERDES_2V5'
    elif fn.startswith('VCCHTX'): fnets[ball]='TX_1V1'
    elif fn=='VCCHRX0_D0CH0': fnets[ball]='RX_1V1'
fnets.update({'Y5':'HOST_TX_P','Y6':'HOST_TX_N','W4':'FPGA_TX_P','W5':'FPGA_TX_N','Y11':'CLK_AC_P','Y12':'CLK_AC_N','Y7':'GND','Y8':'GND',
              'R5':'JTAG_TDI','T5':'JTAG_TCK','U5':'JTAG_TMS','V4':'JTAG_TDO','R4':'CFG2','T4':'CFG1','U4':'CFG0',
              'U3':'SPI_CLK_SRC','R2':'SPI_CS_N','V2':'SPI_IO1','W2':'SPI_IO0','Y2':'SPI_IO2','W1':'SPI_IO3',
              'V3':'INIT_N','W3':'PROGRAM_N','Y3':'DONE','R1':'PERST_1V8_N'})
for unit in range(1,14):
    if unit==1: pg,x,y=config,70,48
    elif unit==12: pg,x,y=main,220,48
    elif unit in (2,3,10,11): pg,x,y=supply,75+145*((unit in (3,11))),45+105*(unit>=10)
    elif unit in (4,5,6): pg,x,y=io,65+135*(unit-4),50
    else: pg,x,y=io2,65+135*([7,8,9,13].index(unit)%3),45+110*(unit==13)
    unitnets={r['ball']:fnets[r['ball']] for r in rows if int(r['symbol_unit'])==unit and r['ball'] in fnets}
    add(pg,FPGA,'U1',unitnets,x,y,unit=unit,place=(115,100,0,'F') if unit==1 else None,purpose='FPGA candidate, all 381 balls accounted for')

passive(main,'C','100n 10V X7R','FPGA_TX_P','HOST_RX_P',160,115,(109,110,90,'F'),'TX AC coupling')
passive(main,'C','100n 10V X7R','FPGA_TX_N','HOST_RX_N',195,115,(110.5,110,90,'F'),'TX AC coupling')
passive(main,'C','100n 10V X7R','REFCLK_P','CLK_AC_P',270,115,(118,112,90,'F'),'Reference AC coupling; internal DC bias required')
passive(main,'C','100n 10V X7R','REFCLK_N','CLK_AC_N',310,115,(119.5,112,90,'F'),'Reference AC coupling; internal DC bias required')
passive(main,'R','49.9 1%','REFCLK_P','GND',270,145,(117.5,114,0,'F'),'HCSL shunt, host clock topology must be verified')
passive(main,'R','49.9 1%','REFCLK_N','GND',310,145,(120,114,0,'F'),'HCSL shunt, host clock topology must be verified')
passive(main,'R','0','CLKREQ_N','GND',160,150,(105,115,0,'F'),'Static clock request for bench; dynamic power management excluded')
add(main,BUFFER,'U7',{'2':'PERST_N','3':'GND','4':'PERST_1V8_N','5':'IO_1V8'},220,175,value='SN74LVC1G07DCKR' if '--a3' in sys.argv else 'SN74LVC1G07DBVR',place=(103,109.5,0,'F'))
passive(main,'R','4.7k','IO_1V8','PERST_1V8_N',275,185,(103,112.3,0,'F'))
passive(main,'R','100k','PERST_N','GND',310,185,(101.5,113.8,0,'F'),'Fail-safe reset if host signal absent')
passive(main,'C','100n 10V X7R','IO_1V8','GND',345,185,(101.3,109.5,90,'F'))
note(main,'Clock: 49R9 shunts BEFORE AC caps; EXTREF DC bias enabled, termination Hi-Z.',140,240)
note(main,'Host HCSL topology/levels/SSC require measurement. No high-speed routing sign-off.',140,246)
note(main,'Unused CH1 RX grounded, TX open, RX supply T9 open; shared DCU supplies remain powered.',140,252)

# Buck regulators: IO first; PG_IO enables core and auxiliary.
for i,(ref,rail,rtop,xy) in enumerate([('U4','IO_1V8','200k',(105,80)),('U3','CORE_1V1','83.5k',(115,80)),('U5','RAW_2V5','316k',(125,80))]):
    sx=65+i*130
    bx,by=xy
    pg='PG_IO' if ref=='U4' else 'PG_CORE_AUX'
    enable='VIN_PROTECTED' if ref=='U4' else 'PG_IO'
    fb='FB_'+ref
    add(power,BUCK,ref,{'1':enable,'2':fb,'3':'GND','5':'GND','6':'SW_'+ref,'7':'VIN_PROTECTED','8':pg},sx,45,place=(bx,by,0,'F'))
    passive(power,'L','DFE201610P-R47M=P2','SW_'+ref,rail,sx+30,95,(bx+2.5,by,0,'F'),'470nH 20%, 40mOhm max DCR; saturation/transient review')
    passive(power,'R',rtop+' 0.1%',rail,fb,sx-30,105,(bx-2,by+2.3,90,'F'))
    passive(power,'R','100k 0.1%',fb,'GND',sx,110,(bx,by+2.3,90,'F'))
    passive(power,'C','120p C0G',rail,fb,sx+30,125,(bx+2.2,by+2.3,90,'F'))
    passive(power,'C','4.7u 10V X7R','VIN_PROTECTED','GND',sx-30,140,(bx+0.5,by-2.6,0,'F'),fp='Capacitor_SMD:C_0603_1608Metric')
    for j in range(2 if rail!='CORE_1V1' else 3):
        passive(power,'C','10u 10V X7R',rail,'GND',sx+j*30-30,170,(bx-2.3+j*2.7,by+5,90,'F'),fp='Capacitor_SMD:C_0603_1608Metric')
    if ref=='U4': passive(power,'R','100k','IO_1V8','PG_IO',sx,200,(bx-2.2,by,90,'F'))
add(power,SWITCH,'U2',{'1':'SLOT_3V3','2':'GND','3':'SLOT_3V3','4':'INPUT_FAULT_N','5':'ILIM','6':'VIN_PROTECTED'},70,220,place=(125.5,112,0,'F'))
passive(power,'R','30.1k 1%','ILIM','GND',115,230,(127.8,114.5,0,'F'),'Initial current limit, not measured X61 capacity')
passive(power,'C','1u 10V X7R','SLOT_3V3','GND',30,235,(125,114.8,0,'F'))
passive(power,'C','10u 10V X7R','VIN_PROTECTED','GND',150,235,(128,109,90,'F'),fp='Capacitor_SMD:C_0603_1608Metric')
add(power,SUPERVISOR,'U8',{'1':'PROGRAM_N','2':'GND','3':'PG_CORE_AUX','5':'IO_1V8','6':'IO_1V8'},245,220,place=(120,88.5,0,'F'))
passive(power,'R','100k','IO_1V8','PG_CORE_AUX',290,225,(123,88.5,90,'F'))
passive(power,'C','100n 10V X7R','IO_1V8','GND',330,225,(117.8,88.5,90,'F'))
passive(power,'R','10k','IO_1V8','INPUT_FAULT_N',365,225,(125,109,0,'B'))
note(power,'U8 CT timing is set by C152 after all-rail qualification; see power-startup-timing.md.' if '--a3' in sys.argv else 'U8 CT intentionally open: nominal 20ms release delay. PG thresholds do not prove final rail tolerance.',175,267)
note(power,'0.6V feedback: IO=1.800V, CORE=1.101V, RAW_AUX=2.496V. Host current/thermal validation pending.',20,275)

add(config,FLASH,'U6',{'1':'SPI_CS_N','2':'SPI_IO1','3':'SPI_IO2','4':'GND','5':'SPI_IO0','6':'SPI_CLK','7':'SPI_IO3','8':'IO_1V8','9':'GND'},225,50,place=(110,112,0,'B'))
add(config,JTAG,'J2',{'1':'IO_1V8','2':'GND','3':'JTAG_TCK','4':'JTAG_TMS','5':'JTAG_TDI','6':'JTAG_TDO'},335,50,place=(115,73,0,'F'))
passive(config,'R','33','SPI_CLK_SRC','SPI_CLK',160,110,(105,110,0,'B'),'Source series termination; 33 ohm 1% 0201, 50mW at 70C; docs/card-rx-tx-near-layout.md',fp='Resistor_SMD:R_0201_0603Metric')
parts['R16'].update(manufacturer='YAGEO',mpn='RC0201FR-0733RL',component_height_max_mm=.26,
                   datasheet='https://www.yageogroup.com/component-documentation/download/specsheet/RC0201FR-0733RL')
passive(config,'C','100n 10V X7R','IO_1V8','GND',225,110,(110,108.4,0,'B'))
pulls=[('CFG2','GND','4.7k'),('CFG1','IO_1V8','4.7k'),('CFG0','GND','4.7k'),('PROGRAM_N','IO_1V8','10k'),('INIT_N','IO_1V8','4.7k'),('DONE','IO_1V8','4.7k'),('SPI_CS_N','IO_1V8','4.7k'),('SPI_CLK_SRC','IO_1V8','1k'),('SPI_IO2','IO_1V8','4.7k'),('SPI_IO3','IO_1V8','4.7k'),('JTAG_TCK','GND','4.7k'),('JTAG_TDI','IO_1V8','4.7k'),('JTAG_TMS','IO_1V8','4.7k'),('JTAG_TDO','IO_1V8','4.7k')]
for i,(net,rail,val) in enumerate(pulls):
    passive(config,'R',val,rail,net,40+(i%7)*52,155+(i//7)*42,(102+(i%4)*2.4,92+(i//4)*2.4,0,'B'))
note(config,'CFG[2:0]=010. 1.8V flash with IO0..3 connected; JTAG VTREF is sense-only, never an input supply.',20,245)
note(config,'PROGRAM_N pull-up is 10k to respect U8 RESET recommendation; check rise time during bring-up.',20,251)
note(config,'Flash startup/configuration completion before PCIe enumeration remains a measured acceptance item.',20,257)

for i,(source,net) in enumerate([('RAW_2V5','AUX_2V5'),('RAW_2V5','SERDES_2V5'),('CORE_1V1','SERDES_1V1'),('CORE_1V1','RX_1V1'),('CORE_1V1','TX_1V1')]):
    sx=45+i*75
    passive(filters,'FB','BLM18PG121SN1D',source,net,sx,55,(102+i*5.5,89,0,'B'),'120R@100MHz, DCR max 0.05Ohm; rail droop and noise review')
    passive(filters,'C','10u 10V X7R',net,'GND',sx,95,(102+i*5.5,86,0,'B'),fp='Capacitor_SMD:C_0603_1608Metric')
    add(filters,FLAG,'#FLG'+str(i),{'1':net},sx,125)
for i,bank in enumerate([0,1,2,3,6,7,8]):
    passive(filters,'C','10u 10V X7R' if bank==8 else '1u 10V X7R','IO_1V8','GND',40+i*52,185,(102+i*3.7,82,0,'B'),f'Bank {bank} bulk',fp='Capacitor_SMD:C_0603_1608Metric' if bank==8 else None)
note(filters,'All unused VCCIO banks powered at 1.8V. Bead DCR and bias derating must be checked before routing release.',20,240)
add(main,FLAG,'#FLG8',{'1':'SLOT_3V3'},30,170)
add(main,FLAG,'#FLG9',{'1':'GND'},65,170)
add(power,FLAG,'#FLG10',{'1':'CORE_1V1'},175,200)
add(power,FLAG,'#FLG11',{'1':'IO_1V8'},210,200)

# Resolve courtyard conflicts from the first placement pass.
parts['C1']['place']=(109,111,90,'F')
parts['C2']['place']=(110.5,111,90,'F')
parts['C5']['place']=(103,106.5,0,'F')
parts['C21']['place']=(116.9,88.5,90,'F')
for ref in ('L1','L2','L3'):
    x,y,a,side=parts[ref]['place']; parts[ref]['place']=(x+0.3,y,a,side)
for i,ref in enumerate(['R'+str(n) for n in range(17,31)]):
    parts[ref]['place']=(102+(i%2)*2.4,92+(i//2)*2.1,0,'B')

# One capacitor per connected supply ball, grouped on one readable sheet.
power_rows=[r for r in rows if r['function'].startswith('VCC') and r['ball'] in fnets]
for i,r in enumerate(power_rows):
    passive(decap,'C','100n 10V X7R',fnets[r['ball']],'GND',34+(i%10)*39,50+(i//10)*37,
            (108+(i%8)*2.1,94+(i//8)*2,0,'B'),f'U1 ball {r["ball"]}: {r["function"]}')
    note(decap,f'U1.{r["ball"]}',20+(i%10)*39,65+(i//10)*37,0.95)
note(decap,'Placement is a review grid below U1. Final via/loop inductance and DC-bias capacitance require layout review.',20,275)

for i,net in enumerate(['PROGRAM_N','INIT_N','DONE','PG_IO','PG_CORE_AUX','INPUT_FAULT_N','VIN_PROTECTED','CORE_1V1','IO_1V8','RAW_2V5','GND']):
    add(config,TEST,'TP'+str(i+1),{'1':net},25+i*34,225,fp=('x61:TestPoint_Pad_D0.5mm_FineProbe' if i == 0 else 'TestPoint:TestPoint_Pad_D1.0mm'),place=(102+(i%6)*4.5,76+(i//6)*3,0,'B'),purpose='Bring-up measurement')
parts['TP1']['place']=(102.75,108.1,0,'F')
parts['TP6']['place']=(122,74,0,'B')

# Buffered status indication: never draw LED current from DONE or PG pull-ups.
add(debug,SCHMITT,'U10',{'1':'DONE','2':'GND','3':'PG_CORE_AUX','4':'PG_BUF','5':'IO_1V8','6':'DONE_BUF'},75,55,place=(104,88.5,0,'F'),purpose='Schmitt inputs for slow open-drain PG/DONE edges')
passive(debug,'C','100n 10V X7R','IO_1V8','GND',135,75,(101.5,88.5,90,'F'),'U10 local bypass')
add(debug,LEDBUF,'U9',{'1':'DONE_BUF','2':'GND','3':'PG_BUF','4':'LED_PG_K','5':'IO_1V8','6':'LED_DONE_K'},210,55,place=(110,88.5,0,'F'),purpose='1.8V inputs, open-drain LED sinks, Ioff protection')
passive(debug,'C','100n 10V X7R','IO_1V8','GND',280,75,(112.5,88.5,90,'F'),'U9 local bypass')
for i,(name,src,cathode,bx) in enumerate([('PWR','SLOT_3V3','GND',108),('PG','VIN_PROTECTED','LED_PG_K',111),('DONE','VIN_PROTECTED','LED_DONE_K',119)],1):
    sx=70+(i-1)*120
    passive(debug,'R','1k 1%',src,'LED_'+name+'_A',sx,135,(bx,74.5,90,'F'),'LED current limit; low-current red LED engineering candidate')
    add(debug,LED,'D'+str(i),{'1':cathode,'2':'LED_'+name+'_A'},sx,180,value='APT1608LSECK/J3-PRV',fp='LED_SMD:LED_0603_1608Metric',place=(bx,71.5,0,'F'),purpose=name+' hardware indicator; low-current red, characterized at 2mA; actual 1k drive brightness requires bench check')
    parts['D'+str(i)].update(manufacturer='Kingbright',mpn='APT1608LSECK/J3-PRV',component_height_max_mm=.85,
        datasheet='https://www.kingbrightusa.com/images/catalog/SPEC/APT1608LSECK-J3-PRV.pdf')
    note(debug,name+': '+('slot input present' if i==1 else 'core/aux PG released (IO enabled)' if i==2 else 'DONE released; NOT PCIe link status'),sx-35,205)
note(debug,'U10 Schmitt + U9 isolate open-drain DONE/PG pull-ups from LED current. LEDs use 3.3V, logic uses 1.8V.',20,235)
note(debug,'PWR/PG are independent of FPGA configuration. DONE is not proof of working PCIe or user logic.',20,243)
note(debug,'J2: 1 VTREF (sense only), 2 GND, 3 TCK, 4 TMS, 5 TDI, 6 TDO. One 1.8V programmer at a time.',20,251)
note(debug,'NC crosses are in unused_io/unused_io_2 and local sheets; see nc-audit.csv for every intentionally open pin.',20,259)

# Datasheet 50461 section 3.5 requires VCCA before VCCAUXA.
# Split the old tied PG outputs: IO -> core PG -> auxiliary -> reset release.
for q in parts.values():
    q['pins']={n:('PG_AUX' if v=='PG_CORE_AUX' else v) for n,v in q['pins'].items()}
for p in pages.values(): p['body']=[s.replace('PG_CORE_AUX','PG_AUX') for s in p['body']]
parts['U3']['pins']['8']='PG_CORE'
parts['U5']['pins']['1']='PG_CORE'
passive(power,'R','100k','IO_1V8','PG_CORE',368.3,188,(121,80,0,'F'),'Core PG pull-up: VCCA before VCCAUXA')
parts['R1']['purpose']=parts['R2']['purpose']='DNP by default: standard host supplies source-side REFCLK termination; populate only for verified unterminated clock fixture'
pages[main]['body']=[s.replace('Clock: 49R9 shunts BEFORE AC caps; EXTREF DC bias enabled, termination Hi-Z.','Clock: R1/R2 DNP for a standard host. AC caps fitted; EXTREF bias ON, termination Hi-Z.') for s in pages[main]['body']]

# Build readable circuits while retaining every original component/pin identity.
from schematic_layout_a2 import rework
rework(globals())

# A3 hardware additions are applied after the original presentation pass. Each
# module owns its circuit sheet and updates old pin/net identities explicitly.
if '--a3' in sys.argv:
    from card_source_design import add_to_design as add_sources
    from card_usb_design import add_to_design as add_usb
    from card_power_design import add_to_design as add_power_supervision
    from card_capacitor_design import add_to_design as select_capacitors
    from card_led_design import add_to_design as select_leds
    from card_thermal_design import add_to_design as add_thermal_inhibit
    from route_card_monitor_sense import add_to_design as add_load_pickups
    add_sources(globals())
    add_usb(globals())
    add_power_supervision(globals())
    select_capacitors(globals())
    select_leds(globals())
    add_thermal_inhibit(globals())
    add_load_pickups(globals())

# Preserve selected procurement identities in native KiCad component fields.
# Circuit helpers may already have emitted these; do not duplicate properties.
for ref,part in parts.items():
    metadata=[(name,part[key]) for name,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('Datasheet','datasheet'),('HeightMax','component_height_max_mm')] if key in part]
    if not metadata:continue
    for page in pages.values():
        for i,symbol in enumerate(page['body']):
            if symbol.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in symbol:
                fields=''.join(f'(property {json.dumps(name)} {json.dumps(str(value))} (at 0 0 0) (effects (font (size 1 1)) (hide yes)))\n' for name,value in metadata if f'(property "{name}" ' not in symbol)
                page['body'][i]=symbol.replace('(instances ',fields+'(instances ',1)

# Hierarchy references; global labels intentionally connect between pages.
sheet_guide = {
    'power': ('Power sequence', 'Input protection + 3 bucks', 'IO -> core -> auxiliary'),
    'configuration': ('Flash / JTAG', 'Boot straps + 1.8 V JTAG', 'SPI flash + test points'),
    'fpga_supply': ('FPGA supplies', 'All power and ground balls', '381-ball package inventory'),
    'filters': ('Rail filters', 'Analog ferrites + bulk caps', 'Bank supply distribution'),
    'decoupling': ('Decoupling', '49 local 100 nF capacitors', 'Supply-ball assignments'),
    'unused_io': ('Unused I/O - 1', 'Intentionally open I/O', 'NC marks retained'),
    'unused_io_2': ('Unused I/O - 2', 'Other I/O + reserved balls', 'NC marks retained'),
    'debug': ('Status LEDs', 'PWR / PG / DONE indicators', 'Schmitt + open-drain drive'),
}
is_a3='--a3' in sys.argv
note(main, 'SHEET GUIDE - open a box in KiCad, or use the PDF page number',430 if is_a3 else 20,30 if is_a3 else 188,1.1)
for i,(name,p) in enumerate((k,v) for k,v in pages.items() if k!='x61_accel'):
    if is_a3:
        x=430+(i%2)*78; y=40+(i//2)*26
        sheet_width=70
    elif i < 9:
        x=20+(i%3)*39; y=195+(i//3)*23
        sheet_width=35
    else:
        x=147+(i-9)%3*43; y=224+(i-9)//3*23
        sheet_width=35
    pages[main]['body'].append(f'''(sheet (at {x} {y}) (size {sheet_width} 15) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{p['sheet']}")
     (property "Sheetname" "{name}" (at {x} {y-1} 0) (effects (font (size 1 1)) (justify left bottom)))
     (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+16} 0) (effects (font (size 0.8 0.8)) (justify left top)))
     (instances (project "x61_accel" (path "/{root_id}" (page "{i+2}")))))''')
    title, line1, line2 = sheet_guide.get(name, (p.get('guide_title',name.replace('_',' ')[:22]),
        p.get('guide_line1','Hardware circuit sheet'),p.get('guide_line2','Open for pin connections')))
    note(main, f'{i+2:02d} - {title}', x+1.5, y+3.5, 1.1)
    note(main, line1, x+1.5, y+8, 0.9)
    note(main, line2, x+1.5, y+12, 0.9)
note(main, 'These boxes link to existing circuit sheets; they are not empty circuit placeholders.',20,267,1.0)
note(main, 'Sheet references: matching global net labels connect signals between pages.',20,272,1.0)
for name,p in pages.items():
    paper='(paper "User" 594 297)' if is_a3 and name=='x61_accel' else '(paper "A3")'
    revision='A3' if is_a3 else 'A2'
    if is_a3:
        p['body']=[re.sub(r'\bA2\b','A3',s) if s.lstrip().startswith('(text ') else s for s in p['body']]
    text=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{p['id']}") {paper}
    (title_block (title "{p['title']}") (date "2026-09-05") (rev "{revision}") (comment 1 "PCB HARDWARE REVIEW - NOT FOR FABRICATION"))
    (lib_symbols {''.join(symbols[k] for k in sorted(p['libs']))})
    {''.join(p['body'])} {'(sheet_instances (path "/" (page "1")))' if name=='x61_accel' else ''} (embedded_fonts no))'''
    save(name+'.kicad_sch',re.sub(r'(?m)^[ \t]+$', '', text))
custom='\n'.join(v.replace('(symbol "x61_hw:', '(symbol "',1) for k,v in symbols.items() if k.startswith('x61_hw:'))
save('x61_hw.kicad_sym','(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+custom+'\n)')
save('sym-lib-table','''(sym_lib_table (version 7)
 (lib (name "x61_fpga") (type "KiCad") (uri "${KIPRJMOD}/x61_fpga.kicad_sym") (options "") (descr "Vendor 381-ball review library"))
 (lib (name "x61_hw") (type "KiCad") (uri "${KIPRJMOD}/x61_hw.kicad_sym") (options "") (descr "A2 hardware candidates")))''')

# Run pcbnew in a dedicated process so CAD ownership stays isolated.
(BUILD/'parts.json').write_text(json.dumps(parts))
if is_a3:
    (BUILD/'a3-settings.json').write_text(json.dumps({'connector_notch':USB_CONNECTOR_NOTCH},indent=2)+'\n')
subprocess.run([str(LIB.parents[1]/'bin/kicad-cli.exe'),'sch','export','netlist','--format','kicadxml','-o',str(BUILD/'net.xml'),str(CAD/'x61_accel.kicad_sch')],check=True)
if '--schematic-only' not in sys.argv:
    subprocess.run([sys.executable,str(ROOT/'scripts/populate_pcb_a2.py')],check=True,cwd=ROOT)
    if is_a3:
        for moved in json.loads((BUILD/'a3-placement.json').read_text())['moves']:
            parts[moved['ref']]['place']=moved['new']
    save('x61_accel.kicad_pcb',(BUILD/'x61_accel.kicad_pcb').read_bytes())
    save('x61.pretty/JTAG_Pogo_2x03_P1.27_A2.kicad_mod',(BUILD/'custom.pretty/JTAG_Pogo_2x03_P1.27_A2.kicad_mod').read_bytes())
save('a2-connectivity.json',json.dumps({'revision':revision,'status':'schematic and placement snapshot; current routing state comes from PCB and audit reports','parts':list(parts.values())},indent=2)+'\n')
with (BUILD/'bom.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['Reference','Value','Footprint','Manufacturer','MPN','Datasheet','HeightMax_mm','Purpose','Status'])
    for p in parts.values():
        if not p['ref'].startswith('#') and not p.get('exclude_from_bom'): w.writerow([p['ref'],p['value'],p['footprint'],p.get('manufacturer',''),p.get('mpn',''),p.get('datasheet',''),p.get('component_height_max_mm',''),p['purpose'],'DNP_ENGINEERING_REVIEW_NOT_RELEASED' if p.get('dnp') else 'ENGINEERING_REVIEW_NOT_RELEASED'])
save('bom-a2.csv',(BUILD/'bom.csv').read_bytes())
with (BUILD/'nc.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['Reference','Pin','Function','Sheet','Reason'])
    for p in parts.values():
        for pin,net in p['pins'].items():
            if net is not None: continue
            row=next((r for r in rows if p['ref']=='U1' and r['ball']==pin),None)
            fn=row['function'] if row else 'See symbol'
            reason='Unused IO / dedicated pin, intentionally open'
            if fn in ('NC','RESERVED'): reason='Vendor NC / reserved: leave open'
            if p['ref']=='U1' and pin=='T9': reason='Unused SERDES RX channel supply: leave open per checklist'
            if p['ref']=='U8' and pin=='4':
                assert not is_a3, 'A3 U8.4 must connect to C152, not remain NC'
                reason='A2-only CT open selects nominal 20ms reset delay'
            if p['ref']=='J1': reason='Unused Mini Card function'
            w.writerow([p['ref'],pin,fn,p['path'],reason])
save('nc-audit.csv',(BUILD/'nc.csv').read_bytes())
project=json.loads(base_file('x61_accel.kicad_pro'))
project['text_variables']['DESIGN_STATUS']='A2_HARDWARE_ROUTING_IN_PROGRESS'
if is_a3:
    from card_layout_rules import project_settings, DRU
    project=project_settings(project)
    project['text_variables']['DESIGN_STATUS']='A3_HARDWARE_ROUTING_IN_PROGRESS'
    save('x61_accel.kicad_dru',DRU)
save('x61_accel.kicad_pro',json.dumps(project,indent=2)+'\n')
STAMP.write_bytes((json.dumps(outputs,indent=2)+'\n').encode('utf-8'))
print(f'{revision}: {len(pages)} schematic sheets, {sum(not r.startswith("#") for r in parts)} PCB components, {len(power_rows)} per-ball capacitors. Check current routing separately.')
