"""B0 independent PCIe interface-bench carrier. KiCad 9 bundled Python.
Manual CAD changes are protected by hashes. This is an unrouted engineering draft.
"""
from pathlib import Path
import json,re,uuid,hashlib,csv,subprocess
import xml.etree.ElementTree as ET
import pcbnew as pcb
from bench_capacitor_metadata import annotate_output, annotate_parts
ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/'hardware/pcie_interface_bench';CAD.mkdir(parents=True,exist_ok=True)
if (CAD/'connectivity.json').exists() and json.loads((CAD/'connectivity.json').read_text()).get('status','').startswith(('B0.1','B1')):
    raise RuntimeError('B0 bootstrap is superseded. Use redraw_bench_schematic.py or KiCad; refusing to regress reviewed B0.1/B1 wiring and routing.')
BUILD=ROOT/'build/bench';BUILD.mkdir(parents=True,exist_ok=True)
LIB=Path('C:/Program Files/KiCad/9.0/share/kicad')
CLI=LIB.parents[1]/'bin/kicad-cli.exe'
symbols={};pages={};parts={}
root_id=str(uuid.uuid5(uuid.NAMESPACE_URL,'x61-bench-b0'))
def uid(key): return str(uuid.uuid5(uuid.NAMESPACE_URL,'x61-bench-b0/'+key))
def save(name,data):
    data=annotate_output(name,data)
    if isinstance(data,str): data=data.encode()
    p=CAD/name
    if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()!=old.get(name) and p.read_bytes()!=data:
        raise RuntimeError('Refusing overwrite of manual CAD edits: '+str(p))
    p.write_bytes(data); hashes[name]=hashlib.sha256(data).hexdigest();stamp.write_text(json.dumps(old|hashes,indent=2)+'\n')
stamp=CAD/'generated-sha256.json';old=json.loads(stamp.read_text()) if stamp.exists() else {};hashes={}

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

def page(name,title,paper='A3'):
    pages[name]={'id':root_id if name=='pcie_interface_bench' else uid(name),'sheet':uid('sheet/'+name),'title':title,'paper':paper,'body':[],'libs':set()}
    note(name,'B0 ENGINEERING DRAFT - NOT FOR FABRICATION',20,17,2)
    note(name,title,20,24,1.5)
    return name

def note(pg,text,x,y,size=1.1):
    pages[pg]['body'].append(f'(text {json.dumps(text)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{uid(pg+text)}"))')

def add(pg,key,ref,nets,x,y,value=None,fp='',place=None):
    x,y=round(round(x/1.27)*1.27,4),round(round(y/1.27)*1.27,4)
    p=pages[pg];p['libs'].add(key);sid=uid(ref);path='/'+root_id+('' if pg=='pcie_interface_bench' else '/'+p['sheet'])
    pins=getpins(key,1);assert pins or key.endswith(':MountingHole');assert set(nets)<={n for n,*_ in pins},(ref,set(nets)-{n for n,*_ in pins})
    value=value or key.split(':')[1]
    rx,ry,vx,vy=x+5,y-8,x+5,y-5
    if key in (RES,CAP):rx,ry,vx,vy=x+6,y-1.5,x+8,y+1.5
    p['body'].append(f'''(symbol (lib_id "{key}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "{sid}")
     (property "Reference" "{ref}" (at {rx} {ry} 0) (effects (font (size 1 1))))
     (property "Value" "{value}" (at {vx} {vy} 0) (effects (font (size 0.9 0.9))))
     (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
     {''.join(f'(pin "{n}" (uuid "{uid(ref+n)}"))' for n,*_ in pins)}
     (instances (project "pcie_interface_bench" (path "{path}" (reference "{ref}") (unit 1)))))''')
    seen=set()
    for n,fn,px,py,a in pins:
        xx,yy=round(x+px,4),round(y-py,4)
        if (xx,yy) in seen: continue
        seen.add((xx,yy));net=nets.get(n)
        if net is None: p['body'].append(f'(no_connect (at {xx} {yy}) (uuid "{uid(ref+n+"nc")}"))');continue
        dx,dy={0:(-7.62,0),180:(7.62,0),90:(0,7.62),270:(0,-7.62)}[int(a)]
        ex,ey=round(xx+dx,4),round(yy+dy,4);angle=0 if dx>0 else 180 if dx<0 else 90 if dy>0 else 270
        p['body'].append(f'(wire (pts (xy {xx} {yy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{uid(ref+n+"wire")}"))')
        p['body'].append(f'(global_label "{net}" (shape input) (at {ex} {ey} {angle}) (effects (font (size 0.9 0.9)) (justify left)) (uuid "{uid(ref+n+"net")}"))')
    parts[ref]={'ref':ref,'value':value,'footprint':fp,'pins':{n:nets.get(n) for n,*_ in pins},'path':path+'/'+sid,'place':place,'sheet':pg}

HOLE=stock('Mechanical','MountingHole')
RES=stock('Device','R');CAP=stock('Device','C');LED=stock('Device','LED');TP=stock('Connector','TestPoint')
MINI=stock('Connector','Bus_PCI_Express_Mini');PCIE=stock('Connector','Bus_PCI_Express_x16')
for orig in (MINI,PCIE):
    short=orig.split(':')[1];key='x61_hw:Bench_'+short
    symbols[key]=re.sub(r'\(pin \w+ ', '(pin passive ',symbols[orig]).replace(orig,key).replace('"'+short+'_','"Bench_'+short+'_')
MINI='x61_hw:Bench_Bus_PCI_Express_Mini';PCIE='x61_hw:Bench_Bus_PCI_Express_x16'
# Independent upstreams: connect the Pi 5 to exactly one port with power off.
FFC=box('Pi5_PCIe_FFC_16',[(str(n),fn,'passive') for n,fn in enumerate(['5V_NC','5V_NC','GND','CLK_P','CLK_N','GND','HOST_RX_P','HOST_RX_N','GND','HOST_TX_P','HOST_TX_N','GND','PWR_EN','DET_WAKE','CLKREQ_N','PERST_N'],1)]+[('MP','SHIELD','passive')],'')
P3=box('DC_3PIN',[(str(n),fn,'passive') for n,fn in enumerate(['GND','3V3','1V5'],1)],'')
P4=box('DC_4PIN',[(str(n),fn,'passive') for n,fn in enumerate(['GND','3V3','12V','3V3_AUX'],1)],'')
USB=box('USB2_TEST_4PIN',[(str(n),fn,'passive') for n,fn in enumerate(['VBUS_NC','D_MINUS','D_PLUS','GND'],1)],'')
root=page('pcie_interface_bench','Independent host links - Raspberry Pi 5 reference host')
mini=page('mini_socket','Mini PCIe DUT socket - PCIe x1 and optional USB 2.0')
cem=page('pcie_socket','Physical x16 DUT socket - lane 0 only','A2')
power=page('bench_power','External current-limited rails, Kelvin shunts and status')
R=0;C=0;T=0

def resistor(pg,value,a,b,x,y,bx,by):
    global R
    R+=1;add(pg,RES,'R'+str(R),{'1':a,'2':b},x,y,value,'Resistor_SMD:R_0603_1608Metric',(bx,by,0))

def test(pg,net,x,y,bx,by):
    global T
    T+=1;add(pg,TP,'TP'+str(T),{'1':net},x,y,net,'TestPoint:TestPoint_Pad_D1.5mm',(bx,by,0))

for i,pre in enumerate(['M','C']):
    base={3:'GND',6:'GND',9:'GND',12:'GND',4:pre+'_CLK_P',5:pre+'_CLK_N',7:pre+'_HOST_RX_P',8:pre+'_HOST_RX_N',10:pre+'_HOST_TX_P',11:pre+'_HOST_TX_N',13:pre+'_PWR_EN',14:pre+'_WAKE_N',15:pre+'_CLKREQ_N',16:pre+'_PERST_N'}
    add(root,FFC,'JH'+str(i+1),{str(n):v for n,v in base.items()}|{'MP':'GND'},75+i*190,50,fp='Connector_FFC-FPC:Hirose_FH12-16S-0.5SH_1x16-1MP_P0.50mm_Horizontal',place=((82 if i==0 else 174),153,0))
    resistor(root,'100k',pre+'_PWR_EN','GND',45+i*190,135,112+i*45,100)
    resistor(root,'2.2k',pre+'_3V3_IN',pre+'_WAKE_N',100+i*190,135,117+i*45,100)
    if i==1: resistor(root,'0',pre+'_CLKREQ_N','GND',155+i*190,135,167,100)
    test(root,pre+'_PWR_EN',45+i*190,170,112+i*45,106)
    test(root,pre+'_PERST_N',100+i*190,170,117+i*45,106)
    test(root,pre+'_WAKE_N',155+i*190,170,122+i*45,106)
note(root,'Connect only ONE upstream FFC. Power off Pi and DUT supplies before moving cables or cards.',20,187)
note(root,'Pi5 5V pins 1/2 intentionally isolated. Use its own PSU. DUT rails come from protected bench supplies.',20,195)
note(root,'B0 uses manual cold-start rail sequencing. PWR_EN is observed only; no automatic HAT+ power control.',20,203)
note(root,'No passive lane fanout, PCIe switch, high-speed testpoint stubs or extra AC coupling capacitors.',20,211)

mgnd=['4','9','15','18','21','26','27','29','34','35','37','40','43','50','MP']
mn={p:'GND' for p in mgnd}|{p:'M_3V3' for p in ['2','24','39','41','52']}|{p:'M_1V5' for p in ['6','28','48']}|{'1':'M_WAKE_N','7':'M_CLKREQ_N','11':'M_CLK_N','13':'M_CLK_P','22':'M_PERST_N','23':'M_HOST_RX_N','25':'M_HOST_RX_P','31':'M_HOST_TX_N','33':'M_HOST_TX_P','36':'M_USB_N','38':'M_USB_P'}
add(mini,MINI,'JM1',mn,85,105,value='TE_2041262-1',fp='bench:MiniPCIe_TE_2041262_1_H6_8',place=(82,132,0))
add(mini,USB,'JU1',{'2':'M_USB_N','3':'M_USB_P','4':'GND'},240,55,fp='Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',place=(105,110,0))
note(mini,'Full Mini Card support: 30 x 50.95mm. Supply BOTH 3.3V and 1.5V for generic Mini PCIe cards.',180,135)
note(mini,'JU USB VBUS is NC: optional host USB D+/D-/GND only. Mini Card has no USB 5V input.',180,145)
note(mini,'SIM/UIM, SMBus, W_DISABLE and RF-specific pins are NC in B0. USB function is not PCIe.',180,155)
note(mini,'52-pin socket is TE 2041262-1, 6.8mm height. Full-card supports require separate hardware.',180,165)

cn={}
for n,fn,*_ in getpins(PCIE,1):
    if fn=='GND': cn[n]='GND'
    elif '12V' in fn: cn[n]='C_12V'
    elif '3.3Vaux' in fn or '3V3aux' in fn: cn[n]='C_AUX'
    elif '3.3V' in fn or '+3V3' in fn: cn[n]='C_3V3'
cn.update({'A1':'GND','B17':'C_PRSNT_N','B31':'C_PRSNT_N','B48':'C_PRSNT_N','B81':'C_PRSNT_N','A9':'C_3V3','A10':'C_3V3','B8':'C_3V3','B10':'C_AUX','A2':'C_12V','A3':'C_12V','B1':'C_12V','B2':'C_12V','B3':'C_12V','A11':'C_PERST_N','A13':'C_CLK_P','A14':'C_CLK_N','B11':'C_WAKE_N','B14':'C_HOST_TX_P','B15':'C_HOST_TX_N','A16':'C_HOST_RX_P','A17':'C_HOST_RX_N'})
add(cem,PCIE,'JC1',cn,105,190,value='PCIE-164-02-F-D-TH',fp='bench:PCIE_Samtec_164_02_F_D_TH',place=(195,137,0))
resistor(cem,'10k','C_3V3_IN','C_PRSNT_N',260,70,172,100)
test(cem,'C_PRSNT_N',305,70,177,106)
note(cem,'Physical x16 socket, only lane 0 wired: endpoint must negotiate x1.',230,115,1.4)
note(cem,'A1 is GND on this HOST-side receptacle. PRSNT2 pins are sensed, never shorted on the carrier.',230,125)
note(cem,'No 75W slot capability claimed. B0 protected external PSU limits and actual DUT budget govern.',230,135)
note(cem,'Higher lanes, JTAG, SMBus and auxiliary controls are NC. No hot-plug controller.',230,145)
note(cem,'Catapult3/U50/high-power cards need separately verified pinout, power and link-width support.',230,155)

add(power,P3,'JP1',{'1':'GND','2':'M_3V3_IN','3':'M_1V5_IN'},60,55,fp='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3_1x03_P5.00mm_Horizontal',place=(115,75,0))
add(power,P4,'JP2',{'1':'GND','2':'C_3V3_IN','3':'C_12V_IN','4':'C_AUX_IN'},240,55,fp='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4_1x04_P5.00mm_Horizontal',place=(160,75,0))
for i,(pre,rail) in enumerate([('M','3V3'),('M','1V5'),('C','3V3'),('C','12V'),('C','AUX')]):
    a,b=f'{pre}_{rail}_IN',f'{pre}_{rail}';sx=35+i*77;bx=113+i*16
    resistor(power,'0.05 1% 0.25W',a,b,sx,135,bx,87)
    parts['R'+str(R)]['footprint']='Resistor_SMD:R_1206_3216Metric'
    # Update the explicit schematic footprint too.
    pages[power]['body']=[x.replace('Resistor_SMD:R_0603_1608Metric','Resistor_SMD:R_1206_3216Metric') if f'(reference "R{R}")' in x else x for x in pages[power]['body']]
    test(power,a,sx,175,bx-2,94);test(power,b,sx+25,175,bx+3,94)
    C+=1;add(power,CAP,'C'+str(C),{'1':b,'2':'GND'},sx,215,'1u 25V X7R','Capacitor_SMD:C_0805_2012Metric',(bx+6,87,90))
for i,pre in enumerate(['M','C'],1):
    resistor(power,'2.2k',pre+'_3V3','LED_'+pre,80+i*100,240,135+i*15,115)
    add(power,LED,'D'+str(i),{'1':'GND','2':'LED_'+pre},125+i*100,240,'3V3_PRESENT_RED','LED_SMD:LED_0603_1608Metric',(135+i*15,120,0))
test(power,'GND',35,255,110,120)
note(power,'B0 external CURRENT-LIMITED supplies required. Shunts measure current; they are NOT fuses.',20,282)

for i,(bx,by) in enumerate([(69.9,83.95),(94.1,83.95),(64,64),(206,64),(64,164),(206,164)],1):
    add(mini,HOLE,'H'+str(i),{},185+(i%3)*55,205+(i//3)*28,'M2.5 SUPPORT' if i<=2 else 'M3 BASEPLATE','MountingHole:MountingHole_2.7mm_M2.5' if i<=2 else 'MountingHole:MountingHole_3.2mm_M3',(bx,by,0))
for i,(name,p) in enumerate((k,v) for k,v in pages.items() if k!='pcie_interface_bench'):
    x=35+i*115;y=235
    pages[root]['body'].append(f'''(sheet (at {x} {y}) (size 95 15) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid "{p['sheet']}")
    (property "Sheetname" "{name}" (at {x} {y-1} 0) (effects (font (size 1 1)) (justify left bottom)))
    (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+16} 0) (effects (font (size 0.9 0.9)) (justify left top)))
    (instances (project "pcie_interface_bench" (path "/{root_id}" (page "{i+2}")))))''')
annotate_parts(parts)
for name,p in pages.items():
    s=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{p['id']}") (paper "{p['paper']}")
     (title_block (title "{p['title']}") (rev "B0") (comment 1 "NOT FOR FABRICATION - HOST MODULE REQUIRED"))
     (lib_symbols {''.join(symbols[k] for k in sorted(p['libs']))})
     {''.join(p['body'])} {'(sheet_instances (path "/" (page "1")))' if name==root else ''} (embedded_fonts no))'''
    save(name+'.kicad_sch',s)
save('fp-lib-table','(fp_lib_table (version 7) (lib (name "bench") (type "KiCad") (uri "${KIPRJMOD}/bench.pretty") (options "") (descr "Verified connector drawing geometry")))')
# Embed local symbols to preserve host/socket electrical pin intent.
custom=[]
for key,block in symbols.items():
    if key.startswith('x61_hw:'):custom.append(block.replace('(symbol "x61_hw:','(symbol "',1))
save('bench_hw.kicad_sym','(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+''.join(custom)+')')
save('sym-lib-table','(sym_lib_table (version 7) (lib (name "x61_hw") (type "KiCad") (uri "${KIPRJMOD}/bench_hw.kicad_sym") (options "") (descr "Bench connectors")))')
subprocess.run([str(CLI),'sch','export','netlist','--format','kicadxml','-o',str(BUILD/'net.xml'),str(CAD/(root+'.kicad_sch'))],check=True)
(BUILD/'parts.json').write_text(json.dumps(parts,indent=2))
# PCB assembly placement; all electrical connectivity comes from KiCad export.
print('Starting PCB',flush=True)
b=pcb.BOARD();b.SetCopperLayerCount(4);b.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.6))
def pos(x,y):return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
nets={};netmap={}
for net in ET.parse(BUILD/'net.xml').findall('.//nets/net'):
    n=net.get('name');obj=pcb.NETINFO_ITEM(b,n);b.Add(obj);nets[n]=obj
    for node in net.findall('node'):netmap[node.get('ref'),node.get('pin')]=n
for ref,p in parts.items():
    lib,name=p['footprint'].split(':');folder=CAD/'bench.pretty' if lib=='bench' else LIB/'footprints'/(lib+'.pretty')
    f=pcb.FootprintLoad(str(folder),name)
    if not f:raise RuntimeError(p['footprint'])
    b.Add(f);f.SetReference(ref);f.SetValue(p['value']);f.SetFPID(pcb.LIB_ID(lib,name));x,y,angle=p['place'];f.SetPosition(pos(x,y));f.SetOrientationDegrees(angle)
    path=pcb.KIID_PATH()
    for k in p['path'].strip('/').split('/'):path.push_back(pcb.KIID(k))
    f.SetPath(path);f.SetAttributes(f.GetAttributes() & ~pcb.FP_EXCLUDE_FROM_BOM)
    for pad in f.Pads():
        if not pad.GetNumber():continue
        name=netmap.get((ref,pad.GetNumber()))
        if name:pad.SetNet(nets[name])
        else:assert pad.GetNumber() not in p['pins'] or p['pins'][pad.GetNumber()] is None,(ref,pad.GetNumber())
    f.Value().SetVisible(False);f.Reference().SetVisible(True);f.Reference().SetTextSize(pos(0.8,0.8));f.Reference().SetTextThickness(pcb.FromMM(0.1));f.Reference().SetPosition(pos(*( {'JM1':(99,132),'JC1':(201,137),'JP1':(108,75),'JP2':(182,75)}.get(ref,(x,y-3)) )))
for a,z in [((60,60),(210,60)),((210,60),(210,168)),((210,168),(60,168)),((60,168),(60,60))]:
    line=pcb.PCB_SHAPE(b);line.SetShape(pcb.SHAPE_T_SEGMENT);line.SetStart(pos(*a));line.SetEnd(pos(*z));line.SetLayer(pcb.Edge_Cuts);line.SetWidth(pcb.FromMM(.05));b.Add(line)
# Independent grounded planes; no lane fanout or raw probe stubs.
for layer in [pcb.In1_Cu,pcb.In2_Cu]:
    zone=pcb.ZONE(b);zone.SetLayer(layer);zone.SetNet(nets['GND']);zone.SetLocalClearance(pcb.FromMM(.25));zone.SetMinThickness(pcb.FromMM(.15));outline=zone.Outline();outline.NewOutline()
    for x,y in [(60.5,60.5),(209.5,60.5),(209.5,167.5),(60.5,167.5)]:outline.Append(pcb.FromMM(x),pcb.FromMM(y))
    b.Add(zone)
for label,x,y,size in [('PCIe INTERFACE BENCH B0',130,64,1.5),('LINUX HOST REQUIRED / ONE DUT AT A TIME',130,67,1),('MINI PCIe',82,126,1),('PCIe x16 SOCKET / x1 ELECTRICAL',155,129,1),('PI5 HOST -> MINI',82,160,1),('PI5 HOST -> CEM',174,160,1),('POWER OFF BEFORE CABLE / CARD CHANGE',135,164,1),('REGULATED / CURRENT LIMITED DC ONLY',179,65,1),('GND 3V3 1V5',120,82.5,1),('GND 3V3 12V AUX',168,81,1)]:
    t=pcb.PCB_TEXT(b);t.SetText(label);t.SetPosition(pos(x,y));t.SetTextSize(pos(size,size));t.SetTextThickness(pcb.FromMM(.15));t.SetLayer(pcb.F_SilkS);b.Add(t)
for i,p in enumerate(x for x in parts.values() if x['ref'].startswith('TP')):
    t=pcb.PCB_TEXT(b);t.SetText(p['ref']+' '+p['value']);t.SetPosition(pos(85+(i//10)*75,90+(i%10)*4));t.SetTextSize(pos(1,1));t.SetTextThickness(pcb.FromMM(.15));t.SetLayer(pcb.B_SilkS);t.SetMirrored(True);b.Add(t)
for text,x,y in [('NOT mSATA',82,123),('M 3V3',150,123),('C 3V3',165,123),('B0: LOW POWER COLD BOOT TEST ONLY',155,111)]:
    t=pcb.PCB_TEXT(b);t.SetText(text);t.SetPosition(pos(x,y));t.SetTextSize(pos(.8,.8));t.SetTextThickness(pcb.FromMM(.1));t.SetLayer(pcb.F_SilkS);b.Add(t)
# DUT outline/support targets are assembly drawings, not electrical pads.
for a,z in [((67,81.05),(97,81.05)),((67,81.05),(67,130)),((97,81.05),(97,130))]:
    line=pcb.PCB_SHAPE(b);line.SetShape(pcb.SHAPE_T_SEGMENT);line.SetStart(pos(*a));line.SetEnd(pos(*z));line.SetLayer(pcb.Dwgs_User);line.SetWidth(pcb.FromMM(.15));b.Add(line)
print('Filling',flush=True)
pcb.SaveBoard(str(BUILD/'pre-fill.kicad_pcb'),b);b=pcb.LoadBoard(str(BUILD/'pre-fill.kicad_pcb'))
b.BuildConnectivity();pcb.ZONE_FILLER(b).Fill(b.Zones());b.GetTitleBlock().SetTitle('PCIe bench carrier - external Linux host');b.GetTitleBlock().SetRevision('B0')
pcb.SaveBoard(str(BUILD/'board.kicad_pcb'),b);save(root+'.kicad_pcb',(BUILD/'board.kicad_pcb').read_bytes())
project=json.loads((ROOT/'hardware/x61_accel/x61_accel.kicad_pro').read_text());project['text_variables']={'DESIGN_STATUS':'B0_UNROUTED_HOST_CARRIER_DRAFT'};project['net_settings']={'classes':[{'bus_width':12,'clearance':.2,'diff_pair_gap':.2,'diff_pair_via_gap':.25,'diff_pair_width':.2,'line_style':0,'microvia_diameter':.3,'microvia_drill':.1,'name':'Default','pcb_color':'rgba(0, 0, 0, 0.000)','schematic_color':'rgba(0, 0, 0, 0.000)','track_width':.25,'via_diameter':.6,'via_drill':.3,'wire_width':6}],'meta':{'version':4},'net_colors':None,'netclass_assignments':None,'netclass_patterns':[]}
save(root+'.kicad_pro',json.dumps(project,indent=2)+'\n')
save('connectivity.json',json.dumps({'status':'B0_UNROUTED','parts':list(parts.values())},indent=2)+'\n')
with (BUILD/'bom.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint']);w.writerows((p['ref'],p['value'],p['footprint']) for p in parts.values())
save('bom.csv',(BUILD/'bom.csv').read_bytes());stamp.write_text(json.dumps(hashes,indent=2)+'\n')
print('B0 carrier:',len(parts),'parts,',len(pages),'sheets. Unrouted; external host and PSU required.')
