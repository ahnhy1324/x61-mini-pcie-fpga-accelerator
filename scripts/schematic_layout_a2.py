"""Readable A2 circuits. Electrical identities are supplied by build_pcb_a2.

This is schematic presentation code; board placement is deliberately separate.
"""
import copy
import json
import re


def rework(c):
    pages, parts, symbols = c['pages'], c['parts'], c['symbols']
    old = copy.deepcopy(c['instances'])
    expected = {r: dict(p['pins']) for r, p in parts.items()}
    add, note, uid, expr = c['add'], c['note'], c['uid'], c['expr']
    serial = 0
    active = None

    def snap(v): return round(round(v / 1.27) * 1.27, 4)
    def point(x, y): return snap(x), snap(y)
    def begin(pg, title):
        nonlocal active
        active = pg
        pages[pg]['body'] = []
        pages[pg]['libs'] = set()
        note(pg, title, 20.32, 17.78, 2)
        note(pg, 'A2 - ENGINEERING REVIEW / ROUTING INCOMPLETE', 20.32, 24.13, 1.0)

    def emit(s): pages[active]['body'].append(s)
    def wire(*pts):
        nonlocal serial
        pts = [point(*p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b: continue
            assert a[0] == b[0] or a[1] == b[1], (a, b)
            serial += 1
            emit(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid(active+"/circuit/"+str(serial))}"))')

    def junction(p):
        nonlocal serial
        serial += 1
        x, y = point(*p)
        emit(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid "{uid(active+"/junction/"+str(serial))}"))')

    def label(net, p, angle=0):
        nonlocal serial
        serial += 1
        x, y = point(*p)
        if angle in (0,180): angle=180-angle
        align='right' if angle in (180,270) else 'left'
        emit(f'(global_label "{net}" (shape input) (at {x} {y} {angle}) (effects (font (size 1 1)) (justify {align})) (uuid "{uid(active+"/label/"+str(serial))}"))')

    def local(net, p):
        nonlocal serial
        if net in ('JTAG_TCK','JTAG_TMS','JTAG_TDI','JTAG_TDO','SPI_CS_N','SPI_CLK_SRC','SPI_IO2','SPI_IO3'):
            # Short tap keeps the label body off the through-wire.
            tap=(p[0],p[1]-2.54)
            wire(p,tap); junction(p); label(net,tap,180)
            return
        serial += 1
        x, y = point(*p)
        emit(f'(label "{net}" (at {x} {y} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid(active+"/local/"+str(serial))}"))')

    def p(ref, pin, unit=1): return c['instances'][ref, unit]['endpoints'][str(pin)]

    def put(ref, x, y, rotation=0, unit=1, height=None):
        q = parts[ref]
        key = old[ref, unit]['key']
        fields = None if height is None else (snap(x), snap(y-height-6.35), snap(x), snap(y-height-3.81))
        nets={n:q['pins'][n] for n,*_ in c['getpins'](key,unit)}
        add(active, key, ref, nets, x, y, q['value'], q['footprint'], unit, q['place'], q['purpose'], rotation=rotation, autowire=False, fields=fields)

    def stub(ref, pin, net, dx=-7.62, dy=0, unit=1):
        a = p(ref, pin, unit); z = point(a[0]+dx, a[1]+dy)
        wire(a, z)
        if dx==0:
            end=point(z[0]+5.08,z[1]); wire(z,end); label(net,end,180)
        else: label(net, z, 0 if dx < 0 else 180)

    def functional(key, layout, width=10.16, height=10.16, unit=1):
        """Reorder symbol graphics, preserving numbered pins and electrical types."""
        name = key.split(':')[1]
        block = symbols[key]
        pin_blocks = {}
        for m in re.finditer(r'\(pin \w+ \w+', block):
            text = expr(block, m.start())
            n = re.search(r'\(number "([^\"]+)"', text).group(1)
            pin_blocks[n] = text
        target = f'{name}_{unit}_1'
        new = [f'(symbol "{target}" (rectangle (start {-width} {height}) (end {width} {-height}) (stroke (width 0.254) (type default)) (fill (type background)))']
        for n, (dx, dy, angle) in layout.items():
            text = pin_blocks[n]
            text = re.sub(r'\(at [\d.-]+ [\d.-]+ [\d.-]+\)', f'(at {dx} {-dy} {angle})', text, count=1)
            text = re.sub(r'\(length [\d.-]+\)', '(length 5.08)', text, count=1)
            new.append(text)
        # New functional single-unit ICs have the original metadata but no pin-ordered body.
        if key != c['FPGA']:
            fp = parts[next(r for r, q in parts.items() if old.get((r, 1), {}).get('key') == key)]['footprint']
            symbols[key] = f'(symbol "{key}" (in_bom yes) (on_board yes) (pin_names (offset 0.75)) (property "Reference" "U" (at 0 0 0) (effects (font (size 1 1)))) (property "Value" "{name}" (at 0 0 0) (effects (font (size 1 1)))) (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) '+''.join(new)+'))'
        else:
            start = block.index(f'(symbol "{target}"')
            before = expr(block, start)
            symbols[key] = block[:start]+''.join(new)+')'+block[start+len(before):]

    functional(c['BUCK'], {'7':(-15.24,-5.08,0),'1':(-15.24,5.08,0),'4':(-15.24,0,0),'3':(-5.08,15.24,90),'5':(5.08,15.24,90),'6':(15.24,-5.08,180),'2':(15.24,5.08,180),'8':(15.24,0,180)})
    functional(c['SWITCH'], {'1':(-15.24,-5.08,0),'3':(-15.24,5.08,0),'5':(-5.08,15.24,90),'2':(5.08,15.24,90),'6':(15.24,-5.08,180),'4':(15.24,5.08,180)})
    functional(c['SUPERVISOR'], {'5':(-15.24,-5.08,0),'3':(-15.24,5.08,0),'6':(0,-15.24,270),'2':(0,15.24,90),'4':(5.08,15.24,90),'1':(15.24,0,180)})
    for key in (c['SCHMITT'], c['LEDBUF']):
        functional(key, {'1':(-15.24,-5.08,0),'3':(-15.24,5.08,0),'6':(15.24,-5.08,180),'4':(15.24,5.08,180),'5':(0,-15.24,270),'2':(0,15.24,90)})

    begin('power', 'Power sequence: protected input -> IO -> core (VCCA) -> auxiliary (VCCAUXA)')
    put('U2', 66.04, 50.8, height=10.16)
    put('C19', 30.48, 60.96); put('C20', 111.76, 60.96); put('R13', 60.96, 76.2)
    wire((25.4,45.72),p('U2',1)); label('SLOT_3V3',(25.4,45.72))
    wire(p('U2',3),(40.64,55.88),(40.64,45.72)); junction((40.64,45.72))
    wire(p('C19',1),(30.48,45.72)); junction((30.48,45.72))
    wire(p('U2',6),(134.62,45.72)); label('VIN_PROTECTED',(134.62,45.72),180)
    wire(p('C20',1),(111.76,45.72)); junction((111.76,45.72))
    wire(p('U2',5),p('R13',1))
    local('ILIM',(60.96,69.85))
    wire(p('C19',2),(30.48,86.36),(111.76,86.36),p('C20',2)); label('GND',(30.48,86.36))
    for r,n in [('R13',2),('U2',2)]: wire(p(r,n),(p(r,n)[0],86.36)); junction((p(r,n)[0],86.36))
    stub('U2',4,'INPUT_FAULT_N',12.7)
    put('U8', 254, 60.96, height=10.16); put('C21',309.88,60.96); put('R14',345.44,55.88); put('R15',383.54,55.88)
    for r,n in [('U8',6),('C21',1),('R14',1),('R15',1)]: stub(r,n,'IO_1V8',0,-7.62)
    stub('U8',5,'IO_1V8',-10.16)
    for r,n in [('U8',2),('C21',2)]: stub(r,n,'GND',0,7.62)
    stub('U8',3,'PG_AUX'); stub('U8',1,'PROGRAM_N',12.7)
    stub('R14',2,'PG_AUX',0,7.62); stub('R15',2,'INPUT_FAULT_N',0,7.62)
    note(active,'CT open: nominal 20 ms reset delay',222.25,91.44,1)

    groups=[('U4','IO_1V8','L1','R6','R7','C6','C7',['C8','C9'],111.76),('U3','CORE_1V1','L2','R9','R10','C10','C11',['C12','C13','C14'],172.72),('U5','RAW_2V5','L3','R11','R12','C15','C16',['C17','C18'],233.68)]
    for u,rail,l,rt,rb,cf,ci,cos,y in groups:
        put(u,71.12,y,height=10.16)
        put(l,116.84,y-5.08,90)
        put(rt,149.86,y+5.08); put(rb,149.86,y+22.86); put(cf,180.34,y+5.08); put(ci,30.48,y+5.08)
        for i,r in enumerate(cos): put(r,226.06+i*35.56,y+5.08)
        top,ground,fb=y-5.08,y+33.02,y+15.24
        wire((30.48,top),p(u,7)); label('VIN_PROTECTED',(30.48,top))
        wire(p(ci,1),(30.48,top)); junction((30.48,top))
        if u=='U4': wire(p(u,1),(45.72,y+5.08),(45.72,top)); junction((45.72,top))
        else:
            wire(p(u,1),(50.8,y+5.08),(50.8,y+15.24))
            label(parts[u]['pins']['1'],(50.8,y+15.24))
        wire(p(u,6),p(l,1)); local('SW_'+u,(91.44,top))
        wire(p(l,2),(325.12,top)); label(rail,(325.12,top),180)
        for r in [rt,cf]+cos: wire(p(r,1),(p(r,1)[0],top)); junction((p(r,1)[0],top))
        wire(p(u,2),(96.52,y+5.08),(96.52,fb),(180.34,fb),p(cf,2))
        wire(p(rt,2),(149.86,fb),p(rb,1)); junction((149.86,fb)); local('FB_'+u,(101.6,fb))
        wire((20.32,ground),(p(cos[-1],2)[0],ground)); label('GND',(20.32,ground))
        for r,n in [(u,3),(u,5),(ci,2),(rb,2)]+[(r,2) for r in cos]:
            wire(p(r,n),(p(r,n)[0],ground)); junction((p(r,n)[0],ground))
        stub(u,8,parts[u]['pins']['8'],7.62)
        note(active,{'U4':'1.800 V / first rail','U3':'1.101 V / core + SERDES analog source','U5':'2.496 V / auxiliary source'}[u],330.2,y+7.62,1)
    put('R8', 368.3, 130.81); stub('R8',1,'IO_1V8',0,-7.62); stub('R8',2,'PG_IO',0,7.62)
    put('R34',368.3,185.42); stub('R34',1,'IO_1V8',0,-7.62); stub('R34',2,'PG_CORE',0,7.62)
    put('#FLG10',350.52,190.5); stub('#FLG10',1,'CORE_1V1')
    put('#FLG11',350.52,203.2); stub('#FLG11',1,'IO_1V8')

    begin('debug', 'Hardware indicators: buffered PG and DONE, independent PWR')
    put('U10',106.68,93.98,height=10.16); put('U9',223.52,93.98,height=10.16)
    for pin,net in [('1','DONE'),('3','PG_AUX')]: stub('U10',pin,net,-25.4)
    wire(p('U10',6),p('U9',1)); local('DONE_BUF',(147.32,88.9))
    wire(p('U10',4),p('U9',3)); local('PG_BUF',(147.32,99.06))
    for r in ('U10','U9'): stub(r,5,'IO_1V8',0,-12.7); stub(r,2,'GND',0,15.24)
    for r,x in [('C84',152.4),('C85',269.24)]: put(r,x,124.46); stub(r,1,'IO_1V8',0,-7.62); stub(r,2,'GND',0,7.62)
    for r,d,x,src,name in [('R31','D1',40.64,'SLOT_3V3','PWR'),('R32','D2',358.14,'VIN_PROTECTED','PG'),('R33','D3',304.8,'VIN_PROTECTED','DONE')]:
        put(r,x,50.8); put(d,x,69.85,90)
        stub(r,1,src,0,-7.62); wire(p(r,2),p(d,2)); local('LED_'+name+'_A',(x,60.96))
        note(active,name,x-5.08,35.56,1.5)
        note(active,'RED 0603 / low current',x+7.62,72.39,0.95)
        if d=='D1': stub(d,1,'GND',0,12.7)
        else:
            pin=4 if d=='D2' else 6
            wire(p(d,1),(x,p('U9',pin)[1]),p('U9',pin)); local('LED_'+name+'_K',(254,p('U9',pin)[1]))
    note(active,'PWR: slot input present. PG: core/aux power-good released. DONE: configuration done, not PCIe link.',20.32,172.72,1.27)
    note(active,'U10 Schmitt inputs tolerate slow pull-up edges; U9 open-drain outputs sink LED current from 3.3 V.',20.32,182.88,1.27)
    note(active,'J2 uses 1.8 V VTREF sensing. Do not connect a 3.3 V or 5 V JTAG adapter.',20.32,193.04,1.27)

    functional(c['FLASH'], {'1':(-20.32,-15.24,0),'6':(-20.32,-10.16,0),'5':(-20.32,-5.08,0),'2':(-20.32,0,0),'3':(-20.32,5.08,0),'7':(-20.32,10.16,0),'8':(0,-22.86,270),'4':(0,22.86,90),'9':(5.08,22.86,90)},15.24,17.78)
    functional(c['JTAG'], {'3':(15.24,-10.16,180),'4':(15.24,-5.08,180),'5':(15.24,0,180),'6':(15.24,5.08,180),'1':(0,-20.32,270),'2':(0,20.32,90)},10.16,15.24)
    cfg_layout={}
    for i,n in enumerate(['T5','U5','R5','V4']): cfg_layout[n]=(-27.94,-45.72+i*5.08,0)
    for i,n in enumerate(['R4','T4','U4','W3','V3','Y3','R1']): cfg_layout[n]=(-27.94,-15.24+i*7.62,0)
    for i,n in enumerate(['R2','U3','W2','V2','Y2','W1']): cfg_layout[n]=(27.94,-30.48+i*5.08,180)
    remain=[n for n,*_ in c['getpins'](c['FPGA'],1) if n not in cfg_layout]
    for i,n in enumerate(remain): cfg_layout[n]=(27.94,5.08+i*3.81,180)
    functional(c['FPGA'],cfg_layout,22.86,55.88)
    begin('configuration','Configuration: direct FPGA-to-flash wiring and 1.8 V JTAG')
    put('U1',116.84,106.68,unit=1,height=55.88)
    put('U6',266.7,91.44,height=17.78)
    put('J2',35.56,71.12,height=15.24)
    for fp,jp in [('T5',3),('U5',4),('R5',5),('V4',6)]:
        wire(p('J2',jp),p('U1',fp)); local(parts['U1']['pins'][fp],(55.88,p('U1',fp)[1]))
    stub('J2',1,'IO_1V8',0,-5.08); stub('J2',2,'GND',0,5.08)
    for fp,sp in [('R2',1),('W2',5),('V2',2),('Y2',3),('W1',7)]:
        wire(p('U1',fp),p('U6',sp)); local(parts['U1']['pins'][fp],(172.72,p('U1',fp)[1]))
    put('R16',208.28,p('U1','U3')[1],90)
    # Two short field lines fit between the adjacent 5.08 mm SPI wires.
    body=pages[active]['body'][-1]
    # Replace each property anchor independently, not the symbol/pin anchors.
    body=re.sub(r'(property "Reference" "R16" \(at )[^)]*',r'\g<1>208.28 78.74 90',body)
    body=re.sub(r'(property "Value" "33" \(at )[^)]*',r'\g<1>208.28 83.82 90',body)
    pages[active]['body'][-1]=body
    wire(p('U1','U3'),p('R16',1)); wire(p('R16',2),p('U6',6)); local('SPI_CLK_SRC',(153.67,p('U1','U3')[1])); local('SPI_CLK',(222.25,p('U6',6)[1]))
    stub('U6',8,'IO_1V8',0,-10.16)
    wire(p('U6',9),(271.78,124.46),(266.7,124.46)); junction((266.7,124.46)); stub('U6',4,'GND',0,12.7)
    put('C22',322.58,96.52); stub('C22',1,'IO_1V8',0,-7.62); stub('C22',2,'GND',0,7.62)
    for fp in ['R4','T4','U4','W3','V3','Y3','R1']: stub('U1',fp,parts['U1']['pins'][fp],-12.7)
    note(active,'CFG[2:0] = 010',25.4,167.64,1.27)
    note(active,'U6: 1.8 V, 32 Mbit. J2 VTREF is sense only.',180.34,139.7,1.27)
    note(active,'One programmer at a time. JTAG is not a power input.',180.34,147.32,1.27)
    # Pull resistors are shown as connected banks, with the receiving signals named.
    banks=[(['R17','R19','R27'],'GND',25.4,185.42),(['R18','R20','R21','R22','R23','R24','R25','R26','R28','R29','R30'],'IO_1V8',25.4,218.44)]
    for refs,rail,x0,y in banks:
        xs=[x0+i*33.02 for i in range(len(refs))]
        bus=y-10.16
        wire((xs[0]-5.08,bus),(xs[-1],bus)); label(rail,(xs[0]-5.08,bus))
        for r,x in zip(refs,xs):
            put(r,x,y); wire(p(r,1),(x,bus)); junction((x,bus))
            stub(r,2,parts[r]['pins']['2'],0,5.08)
    # Named probe locations stay together, with real wires to their measurement nets.
    for i in range(11):
        r='TP'+str(i+1); x=190.5+(i%6)*33.02; y=167.64+(i//6)*25.4
        put(r,x,y); stub(r,1,parts[r]['pins']['1'],0,7.62)

    # Interface root: explicit lane direction and inline AC coupling.
    con_layout={}
    signals={'33':-40.64,'31':-30.48,'25':-15.24,'23':-5.08,'13':10.16,'11':20.32,'22':40.64,'7':50.8}
    for n,y in signals.items(): con_layout[n]=(20.32,y,180)
    for n,x in zip(['2','24','39','41','52'],[-10.16,-5.08,0,5.08,10.16]): con_layout[n]=(x,-66.04,270)
    for n,net in parts['J1']['pins'].items():
        if net=='GND': con_layout[n]=(0,66.04,90)
    remain=[n for n,*_ in c['getpins'](c['CON'],1) if n not in con_layout]
    for i,n in enumerate(remain): con_layout[n]=(-20.32,-43.18+i*3.81,0)
    functional(c['CON'],con_layout,15.24,60.96)
    serdes={'Y5':(-25.4,-40.64,0),'Y6':(-25.4,-30.48,0),'W4':(-25.4,-15.24,0),'W5':(-25.4,-5.08,0),'Y11':(-25.4,10.16,0),'Y12':(-25.4,20.32,0),'W8':(25.4,-15.24,180),'W9':(25.4,-5.08,180),'Y7':(25.4,15.24,180),'Y8':(25.4,25.4,180)}
    functional(c['FPGA'],serdes,20.32,45.72,unit=12)
    functional(c['BUFFER'],{'2':(-15.24,0,0),'4':(15.24,0,180),'5':(0,-15.24,270),'3':(0,15.24,90),'1':(-15.24,7.62,0)})
    begin('x61_accel','X61 mini PCIe: one lane, 100 MHz reference clock and reset')
    put('J1',60.96,101.6)
    put('U1',304.8,101.6,unit=12,height=45.72)
    for n in ['2','24','39','41','52']: wire(p('J1',n),(p('J1',n)[0],30.48)); junction((p('J1',n)[0],30.48))
    wire((50.8,30.48),(88.9,30.48)); label('SLOT_3V3',(88.9,30.48),180)
    stub('J1',15,'GND',0,12.7)
    for j,fp in [('33','Y5'),('31','Y6')]:
        wire(p('J1',j),p('U1',fp,12)); local(parts['J1']['pins'][j],(172.72,p('J1',j)[1]))
    note(active,'Host TX -> FPGA RX',182.88,53.34,1.27)
    for cap,j,fp,x in [('C1','25','W4',198.12),('C2','23','W5',228.6)]:
        y=p('J1',j)[1]; put(cap,x,y,270)
        wire(p('J1',j),p(cap,2)); wire(p(cap,1),p('U1',fp,12))
        local(parts[cap]['pins']['2'],(121.92,y)); local(parts[cap]['pins']['1'],(251.46,y))
    note(active,'FPGA TX -> host RX / 100 nF at transmitter side',152.4,78.74,1.0)
    for cap,j,fp,x in [('C3','13','Y11',198.12),('C4','11','Y12',228.6)]:
        y=p('J1',j)[1]; put(cap,x,y,90)
        wire(p('J1',j),p(cap,1)); wire(p(cap,2),p('U1',fp,12))
        local(parts[cap]['pins']['1'],(121.92,y)); local(parts[cap]['pins']['2'],(251.46,y))
    for r,j,x in [('R1','13',149.86),('R2','11',180.34)]:
        put(r,x,151.13); wire(p(r,1),(x,p('J1',j)[1])); junction((x,p('J1',j)[1])); wire(p(r,2),(x,167.64))
    wire((149.86,167.64),(180.34,167.64)); label('GND',(149.86,167.64))
    note(active,'R1/R2 DNP: source termination belongs to the standard host.',193.04,142.24,1.0)
    note(active,'EXTREF: DC bias ON, internal termination Hi-Z.',193.04,148.59,1.0)
    wire(p('U1','Y7',12),(350.52,p('U1','Y7',12)[1]),(350.52,p('U1','Y8',12)[1]),p('U1','Y8',12)); junction((350.52,p('U1','Y8',12)[1]))
    wire((350.52,p('U1','Y8',12)[1]),(360.68,p('U1','Y8',12)[1])); label('GND',(360.68,p('U1','Y8',12)[1]),180)
    stub('J1',22,'PERST_N',10.16)
    put('R3',106.68,162.56); wire(p('J1',7),(106.68,p('J1',7)[1]),p('R3',1)); stub('R3',2,'GND',0,7.62)
    local('CLKREQ_N',(91.44,p('J1',7)[1]))
    note(active,'Static CLKREQ# for bench',78.74,183,1.0)
    put('U7',238.76,193.04,height=10.16)
    put('R5',187.96,201.93); put('R4',289.56,177.8); put('C5',332.74,193.04)
    wire((172.72,193.04),p('U7',2)); label('PERST_N',(172.72,193.04)); wire(p('R5',1),(187.96,193.04)); junction((187.96,193.04)); stub('R5',2,'GND',0,7.62)
    wire(p('U7',4),(309.88,193.04)); label('PERST_1V8_N',(309.88,193.04),180); wire(p('R4',2),(289.56,193.04)); junction((289.56,193.04)); stub('R4',1,'IO_1V8',0,-7.62)
    stub('U7',5,'IO_1V8',0,-7.62); stub('U7',3,'GND',0,7.62); stub('C5',1,'IO_1V8',0,-7.62); stub('C5',2,'GND',0,7.62)
    put('#FLG8',71.12,30.48)
    put('#FLG9',60.96,180.34)
    note(active,'Clock / lane validation: Gen1 signal integrity, host HCSL levels and SSC are still measured acceptance items.',147.32,241.3,1.0)
    note(active,'Unused SERDES CH1: RX grounded, TX open, RX supply T9 open; shared DCU supplies stay powered.',147.32,248.92,1.0)

    # KiCad stores separate wire segments at T nodes. Merely drawing a junction
    # over an unsplit line does not establish the intended topology in its netlist.
    for pg in ('power','debug','configuration','x61_accel'):
        items=pages[pg]['body']; vertices=set(); lines=[]
        for i,item in enumerate(items):
            if item.startswith('(wire '):
                a,b=[tuple(map(float,m)) for m in re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',item)]
                lines.append((i,a,b)); vertices.update((a,b))
            elif item.startswith(('(junction ','(label ','(global_label ')):
                vertices.add(tuple(map(float,re.search(r'\(at ([\d.-]+) ([\d.-]+)',item).groups())))
        for (r,u),inst in c['instances'].items():
            if inst['page']==pg: vertices.update(inst['endpoints'].values())
        for i,a,b in lines:
            between=[v for v in vertices if min(a[0],b[0])<=v[0]<=max(a[0],b[0]) and min(a[1],b[1])<=v[1]<=max(a[1],b[1]) and (a[0]==b[0]==v[0] or a[1]==b[1]==v[1])]
            between.sort(key=lambda v:(v[0],v[1]))
            items[i]=''.join(f'(wire (pts (xy {a1[0]} {a1[1]}) (xy {b1[0]} {b1[1]})) (stroke (width 0) (type default)) (uuid "{uid(pg+"/split/"+str(i)+"/"+str(j))}"))' for j,(a1,b1) in enumerate(zip(between,between[1:])))

    # Restore metadata contract: redraw must not change any numbered pin connection.
    assert expected == {r: dict(q['pins']) for r,q in parts.items()}, 'Presentation changed a pin assignment'
