"""Redraw B0 as wired circuits. Explicit reviewed electrical deltas are recorded.
Run only with KiCad bundled Python. Existing manual changes are hash-protected.
"""
from pathlib import Path
import re,json,uuid,math,hashlib,subprocess,csv
import xml.etree.ElementTree as ET
import pcbnew as pcb
from bench_capacitor_metadata import annotate_output, annotate_parts
ROOT=Path(__file__).resolve().parents[1];CAD=ROOT/'hardware/pcie_interface_bench'
BUILD=ROOT/'build/schematic-review';BUILD.mkdir(parents=True,exist_ok=True)
LIB=Path('C:/Program Files/KiCad/9.0/share/kicad');CLI=LIB.parents[1]/'bin/kicad-cli.exe'
parts={p['ref']:p for p in json.loads((CAD/'connectivity.json').read_text())['parts']}
annotate_parts(parts)
for shunt in ['R7','R8','R9','R10','R11']:
    parts[shunt].update(value='0.01 1% 1W',footprint='bench:R_Vishay_WSLP1206_10mOhm',mpn='WSLP1206R0100FEA',datasheet='https://www.vishay.com/docs/30122/wslp.pdf')
STATUS='B1_ROUTED_ENGINEERING_REVIEW_SI_UNQUALIFIED'
rootid='2d3308a6-cba8-5751-97c5-c1bcfc252fa9';symbols={};pages={};ends={};instances={};serial=0
stamp=CAD/'generated-sha256.json';hashes=json.loads(stamp.read_text())
def uid(k):return str(uuid.uuid5(uuid.NAMESPACE_URL,'bench-schematic-b1/'+k))
def snap(x):return round(round(x/1.27)*1.27,4)
def save(name,text):
    text=annotate_output(name,text)
    if isinstance(text,str) and name.endswith('.kicad_sch'):text=re.sub(r'(?m)[ \t]+$','',text)
    data=text.encode() if isinstance(text,str) else text;p=CAD/name
    if p.exists():
        current=p.read_bytes();lf=current.replace(b'\r\n',b'\n')
        # Git may convert line endings during checkout; that is not a manual circuit edit.
        candidates={hashlib.sha256(v).hexdigest() for v in (current,lf,lf.replace(b'\n',b'\r\n'))}
        if hashes.get(name) not in candidates and lf!=data.replace(b'\r\n',b'\n'):raise RuntimeError('Manual CAD edits: '+str(p))
    p.write_bytes(data);hashes[name]=hashlib.sha256(data).hexdigest();stamp.write_text(json.dumps(hashes,indent=2)+'\n')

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

# Reviewed electrical change: Pi-sourced presence/wake dividers, no DUT-to-host pull-up.
for idx,(href,rref,newref,prefix,x) in enumerate([('JH1','R2','R14','M',127),('JH2','R4','R15','C',182)]):
    parts[href]['pins'].update({'1':'PI5V_'+prefix,'2':'PI5V_'+prefix})
    parts[rref]['value']='3.6k 1%';parts[rref]['pins']={'1':'PI5V_'+prefix,'2':prefix+'_WAKE_N'}
    parts[newref]={'ref':newref,'value':'6.8k 1%','footprint':'Resistor_SMD:R_0603_1608Metric','pins':{'1':prefix+'_WAKE_N','2':'GND'},'path':'','place':[x,100,0],'sheet':''}

R=stock('Device','R');C=stock('Device','C');D=stock('Device','LED');TP=stock('Connector','TestPoint');HOLE=stock('Mechanical','MountingHole')
raw_mini=stock('Connector','Bus_PCI_Express_Mini');raw_cem=stock('Connector','Bus_PCI_Express_x16')
names={ref:{n:fn for n,fn,*_ in getpins(k,1)} for ref,k in [('JM1',raw_mini),('JC1',raw_cem)]}

def custom(name,units,width=22.86):
    key='x61_hw:'+name;items=[f'(symbol "{key}" (pin_names (offset 0.8)) (in_bom yes) (on_board yes)',f'(property "Reference" "J" (at 0 5.08 0) (effects (font (size 1.27 1.27))))',f'(property "Value" "{name}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))']
    for unit,spec in enumerate(units,1):
        height=max(p[3] for p in spec)+5.08
        items.append(f'(symbol "{name}_{unit}_1" (rectangle (start {-width} 5.08) (end {width} {-height}) (stroke (width .254) (type default)) (fill (type background)))')
        for n,fn,side,y in spec:
            x,a=(-width-2.54,0) if side=='L' else (width+2.54,180)
            items.append(f'(pin passive line (at {x} {-y} {a}) (length 2.54) (name {json.dumps(fn)} (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))')
        items.append(')')
    items.append(')');symbols[key]='\n'.join(items);return key

def page(name,title):
    pages[name]={'title':title,'sheet':uid('sheet/'+name),'id':rootid if name=='pcie_interface_bench' else uid(name),'libs':set(),'body':[]}
    note(name,title,20.32,15.24,2.0);note(name,'B1 / ROUTED PCB - IMPEDANCE AND PHYSICAL TEST QUALIFICATION OPEN',20.32,22.86,1.1)
    return name

def note(pg,text,x,y,size=1.1):
    pages[pg]['body'].append(f'(text {json.dumps(text)} (at {snap(x)} {snap(y)} 0) (effects (font (size {size} {size})) (justify left)) (uuid "{uid(pg+text+str(x)+str(y))}"))')

def wire(pg,*points):
    points=[(snap(x),snap(y)) for x,y in points]
    for a,b in zip(points,points[1:]):
        if a==b:continue
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        pages[pg]['body'].append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid(pg+str(a)+str(b))}"))')

def junction(pg,pt):
    pages[pg]['body'].append(f'(junction (at {snap(pt[0])} {snap(pt[1])}) (diameter 0) (color 0 0 0 0) (uuid "{uid(pg+str(pt)+"junction")}"))')

def glabel(pg,net,pt,direction='R'):
    angle={'R':180,'L':0,'U':270,'D':90}[direction]
    pages[pg]['body'].append(f'(global_label "{net}" (shape passive) (at {snap(pt[0])} {snap(pt[1])} {angle}) (effects (font (size 1 1)) (justify left)) (uuid "{uid(pg+net+str(pt)+direction)}"))')

def local(pg,net,pt):
    pages[pg]['body'].append(f'(label "{net}" (at {snap(pt[0])} {snap(pt[1])} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid(pg+net+str(pt)+"local")}"))')

def add(pg,ref,key,x,y,unit=1,angle=0):
    x,y=snap(x),snap(y);p=parts[ref];q=pages[pg];q['libs'].add(key)
    sid=(p['path'].split('/')[-1] if p['path'] else uid(ref)) if unit==1 else uid(ref+str(unit))
    path='/'+rootid+('' if pg=='pcie_interface_bench' else '/'+q['sheet'])
    if unit==1:p['path']=path+'/'+sid;p['sheet']=pg
    pins=getpins(key,unit);value=p['value'];rx,ry,vx,vy=x,y-10.16,x,y-6.35;align=''
    if key in (R,C):
        if angle==90:rx,ry,vx,vy=x,y-5.08,x,y+5.08
        else:rx,ry,vx,vy=x+3.81,y-1.27,x+3.81,y+1.27;align='(justify left)'
    if key in (TP,HOLE):rx,ry,vx,vy=x+3.81,y-1.27,x+3.81,y+1.27;align='(justify left)'
    if key==TP and angle==180:rx,ry,vx,vy=x+12.7,y-1.27,x+12.7,y+1.27;align=''
    if key==D:rx,ry,vx,vy=x+16.51,y-1.27,x+16.51,y+1.27;align=''
    q['body'].append(f'''(symbol (lib_id "{key}") (at {x} {y} {angle}) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{sid}")
     (property "Reference" "{ref}" (at {rx} {ry} {angle%180}) (effects (font (size 1.1 1.1)) {align}))
     (property "Value" "{value}" (at {vx} {vy} {angle%180}) (effects (font (size .95 .95)) {align}))
     (property "Footprint" "{p['footprint']}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
     (property "MPN" "{p.get('mpn','')}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
     (property "Datasheet" "{p.get('datasheet','')}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))
     {''.join(f'(pin "{n}" (uuid "{uid(ref+str(unit)+n)}"))' for n,*_ in pins)}
     (instances (project "pcie_interface_bench" (path "{path}" (reference "{ref}") (unit {unit})))))''')
    coords={};cos=round(math.cos(math.radians(angle)));sin=round(math.sin(math.radians(angle)))
    for n,fn,px,py,a in pins:
        pt=(snap(x+px*cos-py*sin),snap(y-px*sin-py*cos));coords[n]=pt;ends[ref,n]=pt
        if p['pins'].get(n) is None:q['body'].append(f'(no_connect (at {pt[0]} {pt[1]}) (uuid "{uid(ref+n+"nc")}"))')
    instances[ref,unit]=(pg,coords);return coords

def gend(pg,pt,net,direction='R',length=7.62):
    dx,dy={'R':(length,0),'L':(-length,0),'U':(0,-length),'D':(0,length)}[direction];end=(pt[0]+dx,pt[1]+dy);wire(pg,pt,end);glabel(pg,net,end,direction)

def bus(pg,pts,net,x,direction='R'):
    ys=sorted(set(p[1] for p in pts));wire(pg,(x,ys[0]),(x,ys[-1]))
    for p in pts:wire(pg,p,(x,p[1]));junction(pg,(x,p[1]))
    if direction=='D':gend(pg,(x,ys[-1]),net,'D')
    else:gend(pg,(x,ys[0]),net,direction)

root=page('pcie_interface_bench','PCIe interface bench - system and sheet index')
mini=page('mini_socket','Mini PCIe path - host to DUT, power and sideband')
cem=page('pcie_socket','PCIe lane 0 path - physical x16 socket')
unused=page('unused_connectors','Unused lanes and connector NC / mechanical parts')
power=page('bench_power','DUT power distribution - shunts and Kelvin measurement')

# Arrange signal pins in functional order so the signal path can be drawn directly.
signal_rows=[('4','CLK_P',0),('5','CLK_N',2.54),('10','HOST_TX_P',10.16),('11','HOST_TX_N',12.7),('7','HOST_RX_P',20.32),('8','HOST_RX_N',22.86),('16','PERST_N',33.02),('15','CLKREQ_N',40.64),('14','WAKE_N',48.26),('13','PWR_EN',55.88)]
ffc=custom('Pi5_PCIe_Functional',[[ (n,'DET_WAKE' if n=='14' else fn,'R',dy) for n,fn,dy in signal_rows]+[('1','5V','L',33.02),('2','5V','L',35.56)]+[(n,'GND','L',50.8+i*2.54) for i,n in enumerate(['3','6','9','12','MP'])]])
mini_signal_map={'4':'13','5':'11','10':'33','11':'31','7':'25','8':'23','16':'22','15':'7','14':'1'}
mspec=[(mini_signal_map[n],names['JM1'][mini_signal_map[n]],'L',dy) for n,fn,dy in signal_rows if n in mini_signal_map]
mspec += [('36','USB_D-','L',55.88),('38','USB_D+','L',58.42)]
mini_power=[n for n,v in parts['JM1']['pins'].items() if v in ('M_3V3','M_1V5','GND')]
mpspec=[]
for rail,start in [('M_3V3',0),('M_1V5',22.86)]:
    mpspec +=[(n,names['JM1'][n],'L',start+i*2.54) for i,n in enumerate(n for n in mini_power if parts['JM1']['pins'][n]==rail)]
mpspec +=[(n,'GND','R',i*2.54) for i,n in enumerate(n for n in mini_power if parts['JM1']['pins'][n]=='GND')]
mncs=[n for n,v in parts['JM1']['pins'].items() if v is None]
mnc=[(n,names['JM1'][n],'R',i*2.54) for i,n in enumerate(mncs)]
mk=custom('Mini_PCIe_Functional',[mspec,mpspec,mnc])
csigmap={'4':'A13','5':'A14','10':'B14','11':'B15','7':'A16','8':'A17','16':'A11','14':'B11'}
cspec=[(csigmap[n],names['JC1'][csigmap[n]],'L',dy) for n,fn,dy in signal_rows if n in csigmap]
# Presence pins stay in the functional unit, vertically connected as a bus.
cspec +=[(n,'PRSNT2#','R',35.56+i*2.54) for i,n in enumerate(['B17','B31','B48','B81'])]+[('A1','PRSNT1#','R',53.34)]
cpower=[n for n,v in parts['JC1']['pins'].items() if v in ('C_12V','C_3V3','C_AUX')]
cps=[]
for rail,start in [('C_3V3',0),('C_12V',17.78),('C_AUX',40.64)]:cps +=[(n,names['JC1'][n],'L',start+i*2.54) for i,n in enumerate(n for n in cpower if parts['JC1']['pins'][n]==rail)]
remaining=[n for n in parts['JC1']['pins'] if n not in {p[0] for p in cspec+cps}]
# Remaining contacts are all GND or intentional NC; grouped in four readable units.
groups=[remaining[i:i+36] for i in range(0,len(remaining),36)]
csunits=[cspec,cps]+[[(n,names['JC1'][n],('L' if parts['JC1']['pins'][n]=='GND' else 'R'),i*2.54) for i,n in enumerate(group)] for group in groups]
ck=custom('PCIe_x16_Functional',csunits)

# Two real point-to-point links, with local labels above uninterrupted wires.
for pg,prefix,href,dref,key,mapping in [(mini,'M','JH1','JM1',mk,mini_signal_map),(cem,'C','JH2','JC1',ck,csigmap)]:
    hp=add(pg,href,ffc,63.5,50.8);dp=add(pg,dref,key,241.3,50.8)
    for h,d in mapping.items():
        wire(pg,hp[h],dp[d]);local(pg,prefix+'_'+next(fn for n,fn,dy in signal_rows if n==h),(137.16,hp[h][1]))
    bus(pg,[hp[n] for n in ['3','6','9','12','MP']],'GND',25.4,'D')
    bus(pg,[hp['1'],hp['2']],'PI5V_'+prefix,30.48,'L')
    # Power-enable monitor, pulldown and scope point drawn as an actual node.
    pn=prefix+'_PWR_EN';tp='TP1' if prefix=='M' else 'TP4';rr='R1' if prefix=='M' else 'R3'
    pt=(109.22,hp['13'][1]);wire(pg,hp['13'],pt);local(pg,pn,(91.44,pt[1]))
    rp=add(pg,rr,R,109.22,121.92);wire(pg,pt,rp['1']);gend(pg,rp['2'],'GND','D')
    t=add(pg,tp,TP,127,113.03);wire(pg,pt,(127,pt[1]),t['1']);junction(pg,pt)
    # Reset/wake probes are inline branches; no high-speed probe branches.
    for pin,tref,x in [('16','TP2' if prefix=='M' else 'TP5',119.38),('14','TP3' if prefix=='M' else 'TP6',175.26)]:
        at=(x,hp[pin][1]);t=add(pg,tref,TP,x,at[1]+2.54,angle=180);wire(pg,at,t['1']);junction(pg,at)
    # Wake divider follows official Pi circuit, powered only by host FFC 5V.
    top='R2' if prefix=='M' else 'R4';bot='R14' if prefix=='M' else 'R15'
    a=add(pg,top,R,193.04,124.46);gend(pg,a['1'],'PI5V_'+prefix,'U')
    b=add(pg,bot,R,193.04,147.32);node=(193.04,134.62);wire(pg,a['2'],node,b['1']);wire(pg,node,(205.74,node[1]));local(pg,prefix+'_WAKE_N',(205.74,node[1]));junction(pg,node);gend(pg,b['2'],'GND','D')
    if prefix=='C':
        r=add(pg,'R5',R,142.24,121.92);wire(pg,hp['15'],(142.24,hp['15'][1]),r['1']);local(pg,'C_CLKREQ_N',(104.14,hp['15'][1]));gend(pg,r['2'],'GND','D')
    note(pg,'Clock and data: host to DUT and DUT to host; direct wires, no passive fanout.',20.32,38.1)

# Mini power unit and optional USB connector, all on the same sheet.
mp=add(mini,'JM1',mk,78.74,170.18,2)
for net,x,d in [('M_3V3',33.02,'L'),('M_1V5',38.1,'L'),('GND',114.3,'D')]:bus(mini,[mp[n] for n in mp if parts['JM1']['pins'][n]==net],net,x,d)
uspec=[('2','D-','L',0),('3','D+','L',2.54),('4','GND','R',10.16),('1','VBUS unused','R',15.24)]
uk=custom('USB_Test_Port',[uspec]);up=add(mini,'JU1',uk,322.58,170.18)
for n,dpn in [('2','36'),('3','38')]:
    # USB routes stay on this sheet but local aliases avoid crossings over the main PCIe link.
    gend(mini,ends['JM1',dpn],parts['JM1']['pins'][dpn],'L');gend(mini,up[n],parts['JU1']['pins'][n],'L')
gend(mini,up['4'],'GND','D')
note(mini,'Mini slot requires 3.3V and 1.5V according to the selected DUT.',20.32,231.14)
note(mini,'JU1: external USB host only; VBUS is NC. No USB 5V injection into Mini PCIe.',20.32,239)
note(mini,'PWR_EN is monitored only. Manual cold-start rail sequencing remains required.',20.32,246.38)

# CEM power and insertion sensing.
cp=add(cem,'JC1',ck,78.74,170.18,2)
for net,x in [('C_3V3',33.02),('C_12V',38.1),('C_AUX',43.18)]:bus(cem,[cp[n] for n in cp if parts['JC1']['pins'][n]==net],net,x,'L')
dp=instances['JC1',1][1];bus(cem,[dp[n] for n in ['B17','B31','B48','B81']],'C_PRSNT_N',287.02,'R')
r=add(cem,'R6',R,287.02,63.5);gend(cem,r['1'],'C_3V3_IN','U');wire(cem,r['2'],(287.02,dp['B17'][1]));junction(cem,(287.02,dp['B17'][1]))
t=add(cem,'TP7',TP,322.58,81.28);wire(cem,t['1'],(322.58,dp['B17'][1]),(287.02,dp['B17'][1]));gend(cem,dp['A1'],'GND','D')
note(cem,'A1 is grounded on the HOST receptacle. Card presence pulls PRSNT2# low.',180.34,175.26)
note(cem,'B12 is NC. R5 requests a continuous host clock; dynamic power management is not tested.',180.34,185.42)
note(cem,'Only lane 0 is connected. Higher lanes and remaining grounds are shown on the NC sheet.',20.32,239)
note(cem,'A physical x16 socket does not imply x16 bandwidth or 75W power support.',20.32,246.38)

# Unused contacts and actual ground buses, not blanket no-connect labels.
for unit in range(3,len(csunits)+1):
    x=58.42+(unit-3)*91.44;coords=add(unused,'JC1',ck,x,53.34,unit)
    gp=[pt for n,pt in coords.items() if parts['JC1']['pins'][n]=='GND']
    if gp:bus(unused,gp,'GND',x-30.48,'D')
add(unused,'JM1',mk,58.42,185.42,3)
for i in range(1,7):add(unused,'H'+str(i),HOLE,154.94+((i-1)%3)*71.12,187.96+((i-1)//3)*30.48)
note(unused,'X markers mean intentionally unused pins. Unused lane GND contacts remain connected.',20.32,38.1)

# Genuine power paths: terminal → current shunt → output rail with Kelvin TP branches and bypass.
terminal_specs=[('JP1',[('2','3.3V IN','R',0),('3','1.5V IN','R',35.56),('1','RETURN','R',57.15)],50.8),('JP2',[('2','3.3V IN','R',0),('3','12V IN','R',35.56),('4','3.3Vaux IN','R',71.12),('1','RETURN','R',93.98)],147.32)]
for ref,spec,y in terminal_specs:
    kp=custom(ref+'_Regulated_Input',[spec],17.78);pts=add(power,ref,kp,45.72,y);gend(power,pts['1'],'GND','R')
paths=[('JP1','2','R7','C1','TP8','TP9','M_3V3',50.8),('JP1','3','R8','C2','TP10','TP11','M_1V5',86.36),('JP2','2','R9','C3','TP12','TP13','C_3V3',147.32),('JP2','3','R10','C4','TP14','TP15','C_12V',182.88),('JP2','4','R11','C5','TP16','TP17','C_AUX',218.44)]
for j,pin,rr,cc,ta,tb,rail,y in paths:
    rp=add(power,rr,R,142.24,y,angle=90);wire(power,ends[j,pin],rp['1']);wire(power,rp['2'],(241.3,y));glabel(power,rail,(241.3,y),'R')
    if rail!='C_3V3':local(power,rail+'_IN',(80.01,y))
    # The detector pull-up source is no longer on these rails; only presence uses C_3V3_IN off-sheet.
    if rail=='C_3V3':
        wire(power,(80.01,y),(80.01,y-13.97));glabel(power,rail+'_IN',(80.01,y-13.97),'U')
    ca=add(power,cc,C,215.9,y+13.97);wire(power,(215.9,y),ca['1']);junction(power,(215.9,y));gend(power,ca['2'],'GND','D',3.81)
    for ref,x in [(ta,109.22),(tb,185.42)]:
        tp=add(power,ref,TP,x,y-6.35);wire(power,(x,y),tp['1']);junction(power,(x,y))
for i,prefix in enumerate(['M','C']):
    x=325.12+i*40.64;rr=add(power,'R'+str(12+i),R,x,170.18);gend(power,rr['1'],prefix+'_3V3','U');dd=add(power,'D'+str(i+1),D,x,194.31,angle=90);wire(power,rr['2'],dd['2']);gend(power,dd['1'],'GND','D')
    local(power,'LED_'+prefix,(x,182.88))
t=add(power,'TP18',TP,325.12,236.22);gend(power,t['1'],'GND','D')
note(power,'External current-limited PSU required. 50 milliohm shunts measure current; they do not limit it.',20.32,257.81)
note(power,'10mOhm shunts: current = differential TP voltage / 0.01 Ohm; separate Kelvin traces to pads.',20.32,265.43)

# Root is an honest system index; child sheets contain the actual circuits.
note(root,'HOST MODULE: Raspberry Pi 5 + 64-bit Linux. This carrier contains no CPU or Root Complex.',20.32,45.72,1.4)
note(root,'One 50mm-or-shorter PCIe FFC is moved between JH1 and JH2 with all power OFF.',20.32,55.88,1.4)
note(root,'M and C links are separate. They cannot share a passive Y branch or test two DUTs at once.',20.32,66.04,1.4)
for i,(name,p) in enumerate((k,v) for k,v in pages.items() if k!=root):
    x=25.4+(i%2)*190.5;y=91.44+(i//2)*58.42
    pages[root]['body'].append(f'''(sheet (at {x} {y}) (size 165.1 35.56) (stroke (width .254) (type default)) (fill (color 0 0 0 0)) (uuid "{p['sheet']}")
     (property "Sheetname" "{p['title']}" (at {x} {y-1.27} 0) (effects (font (size 1 1)) (justify left bottom)))
     (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+36.83} 0) (effects (font (size 1 1)) (justify left top)))
     (instances (project "pcie_interface_bench" (path "/{rootid}" (page "{i+2}")))))''')
    summaries={
      'mini_socket':['JH1 to JM1: one PCIe lane + clock + reset / wake','Mini 3.3V / 1.5V and optional USB data connection'],
      'pcie_socket':['JH2 to JC1: lane 0 + clock + reset / wake','CEM power pins and card-presence measurement'],
      'unused_connectors':['Unused data lanes: individual NC markers','All remaining socket grounds and mounting holes'],
      'bench_power':['JP1 / JP2 to shunts R7-R11 to DUT supply rails','Kelvin current measurement, bypass and power LEDs']}
    note(root,'PAGE '+str(i+2),x+7.62,y+8.89,1.8)
    for j,line in enumerate(summaries[name]):note(root,line,x+7.62,y+19.05+j*6.35,1.2)
note(root,'External supplies: Mini 3.3V / 1.5V; CEM 3.3V / 12V / 3.3Vaux. See power sheet for exact pins.',20.32,223.52)
note(root,'PWR_EN is not an automatic power gate. No hot-plug, suspend or 75W qualification in B0.',20.32,233.68)
note(root,'Netlist and ERC checks validate connectivity only. Hardware, SI/PI and fabrication review remain open.',20.32,243.84)

def split_wires(p):
    """KiCad requires explicit segment endpoints at junctions and T branches."""
    segments=[];points=set();remaining=[]
    for item in p['body']:
        if item.startswith('(wire '):
            a,b=[tuple(map(float,xy)) for xy in re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',item)]
            segments.append((a,b));points.update((a,b))
        else:
            remaining.append(item)
            if item.startswith(('(junction ','(label ','(global_label ')):
                points.add(tuple(map(float,re.search(r'\(at ([\d.-]+) ([\d.-]+)',item).groups())))
    emitted=set()
    for a,b in segments:
        along=sorted(t for t in points if min(a[0],b[0])<=t[0]<=max(a[0],b[0]) and min(a[1],b[1])<=t[1]<=max(a[1],b[1]))
        for c,d in zip(along,along[1:]):
            if (c,d) in emitted:continue
            emitted.add((c,d))
            remaining.append(f'(wire (pts (xy {c[0]} {c[1]}) (xy {d[0]} {d[1]})) (stroke (width 0) (type default)) (uuid "{uid(p["id"]+str(c)+str(d))}"))')
    p['body']=remaining

for name,p in pages.items():
    split_wires(p)
    text=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid "{p['id']}") (paper "A3")
     (title_block (title "{p['title']}") (rev "B1") (comment 1 "ROUTED ENGINEERING REVIEW / SI UNQUALIFIED"))
     (lib_symbols {''.join(symbols[k] for k in sorted(p['libs']))}) {''.join(p['body'])}
     {'(sheet_instances (path "/" (page "1")))' if name==root else ''} (embedded_fonts no))'''
    save(name+'.kicad_sch',text)
localblocks=[s.replace('(symbol "x61_hw:','(symbol "',1) for k,s in symbols.items() if k.startswith('x61_hw:')]
save('bench_hw.kicad_sym','(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")'+''.join(localblocks)+')')
subprocess.run([str(CLI),'sch','export','netlist','--format','kicadxml','-o',str(BUILD/'bench-after.xml'),str(CAD/(root+'.kicad_sch'))],check=True)
# Copy annotation-only path/name changes to existing PCB; preserve positions, geometry and planes.
b=pcb.LoadBoard(str(CAD/(root+'.kicad_pcb')));fps={f.GetReference():f for f in b.GetFootprints()};netmap={};netobj={}
for net in ET.parse(BUILD/'bench-after.xml').findall('.//nets/net'):
    name=net.get('name');obj=b.FindNet(name)
    if obj is None:obj=pcb.NETINFO_ITEM(b,name);b.Add(obj)
    netobj[name]=obj
    for node in net.findall('node'):netmap[node.get('ref'),node.get('pin')]=name
for ref,p in parts.items():
    if ref not in fps:
        lib,name=p['footprint'].split(':');f=pcb.FootprintLoad(str(LIB/'footprints'/(lib+'.pretty')),name);b.Add(f);f.SetReference(ref);x,y,angle=p['place'];f.SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y)));f.SetOrientationDegrees(angle);f.SetFPID(pcb.LIB_ID(lib,name));f.Reference().SetVisible(True);f.Reference().SetTextSize(pcb.VECTOR2I(pcb.FromMM(.8),pcb.FromMM(.8)));f.Reference().SetTextThickness(pcb.FromMM(.1));f.Reference().SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y-3)));f.Value().SetVisible(False);fps[ref]=f
    f=fps[ref];f.SetValue(p['value']);path=pcb.KIID_PATH()
    for item in p['path'].strip('/').split('/'):path.push_back(pcb.KIID(item))
    f.SetPath(path)
    for pad in f.Pads():
        if not pad.GetNumber():continue
        name=netmap.get((ref,pad.GetNumber()));pad.SetNet(netobj[name] if name else b.FindNet(0))
for drawing in b.GetDrawings():
    if isinstance(drawing,pcb.PCB_TEXT):
        text=drawing.GetText()
        if text in ('PCIe INTERFACE BENCH B0','B0: LOW POWER COLD BOOT TEST ONLY'):drawing.SetText(text.replace('B0','B0.1'))
b.BuildConnectivity();pcb.ZONE_FILLER(b).Fill(b.Zones());b.GetTitleBlock().SetRevision('B1');pcb.SaveBoard(str(BUILD/'bench-redrawn.kicad_pcb'),b);save(root+'.kicad_pcb',(BUILD/'bench-redrawn.kicad_pcb').read_bytes())
project=json.loads((CAD/(root+'.kicad_pro')).read_text());project['text_variables']['DESIGN_STATUS']=STATUS;save(root+'.kicad_pro',json.dumps(project,indent=2)+'\n')
save('connectivity.json',json.dumps({'status':STATUS,'parts':list(parts.values())},indent=2)+'\n')
with (BUILD/'bench-bom.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','Footprint','MPN','Datasheet']);w.writerows((p['ref'],p['value'],p['footprint'],p.get('mpn',''),p.get('datasheet','')) for p in parts.values())
save('bom.csv',(BUILD/'bench-bom.csv').read_bytes())
print('Wired B1 schematic:',len(pages),'pages,',len(parts),'parts; host-sourced detector dividers applied.')
