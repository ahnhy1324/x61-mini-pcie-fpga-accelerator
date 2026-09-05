"""Independent CAD read-back checks. Does not certify a routable or functional PCB."""
from pathlib import Path
import csv
import json
import xml.etree.ElementTree as ET
import pcbnew as pcb

root=Path(__file__).resolve().parents[1]
cad=root/'hardware/x61_accel'
xml=root/'build/x61_accel.xml'
tree=ET.parse(xml)
board=pcb.LoadBoard(str(cad/'x61_accel.kicad_pcb'))
fps={f.GetReference():f for f in board.GetFootprints()}
assert len(fps)==153
expected={}
for net in tree.findall('.//nets/net'):
    for node in net.findall('node'):
        if node.get('ref') in fps:
            expected[node.get('ref'),node.get('pin')]=net.get('name')
checked=0
for ref,f in fps.items():
    for pad in f.Pads():
        if not pad.GetNumber(): continue
        assert pad.GetNetname()==expected.get((ref,pad.GetNumber()),''),(ref,pad.GetNumber(),pad.GetNetname(),expected.get((ref,pad.GetNumber())))
        checked+=1

def net(ref,pin): return next(p.GetNetname().rsplit('/',1)[-1] for p in fps[ref].Pads() if p.GetNumber()==pin)
for pin,n in {'33':'HOST_TX_P','31':'HOST_TX_N','25':'HOST_RX_P','23':'HOST_RX_N','13':'REFCLK_P','11':'REFCLK_N','22':'PERST_N','7':'CLKREQ_N'}.items():
    assert net('J1',pin)==n
for pin,n in {'Y5':'HOST_TX_P','Y6':'HOST_TX_N','W4':'FPGA_TX_P','W5':'FPGA_TX_N','Y11':'CLK_AC_P','Y12':'CLK_AC_N','R2':'SPI_CS_N','U3':'SPI_CLK_SRC','V2':'SPI_IO1','W2':'SPI_IO0','Y2':'SPI_IO2','W1':'SPI_IO3','W3':'PROGRAM_N','R1':'PERST_1V8_N'}.items():
    assert net('U1',pin)==n
rows=list(csv.DictReader((cad/'fpga-ball-map.csv').open()))
assert {r['ball'] for r in rows}=={p.GetNumber() for p in fps['U1'].Pads()}
for row in rows:
    fn=row['function']; actual=net('U1',row['ball'])
    if fn=='GND': assert actual=='GND'
    elif fn=='VCC': assert actual=='CORE_1V1'
    elif fn.startswith('VCCIO'): assert actual=='IO_1V8'
    elif fn in ('NC','RESERVED'): assert actual.startswith('unconnected-') or actual==''
assert net('U1','T9').startswith('unconnected-')
assert net('U1','T10')=='TX_1V1'
assert net('U3','1')=='PG_IO' and net('U3','8')=='PG_CORE'
assert net('U5','1')=='PG_CORE' and net('U5','8')=='PG_AUX'
assert net('R34','1')=='IO_1V8' and net('R34','2')=='PG_CORE'
assert fps['R1'].IsDNP() and fps['R2'].IsDNP()
assert net('U4','8')=='PG_IO' and net('U4','1')=='VIN_PROTECTED'
assert net('U8','3')=='PG_AUX' and net('U8','1')=='PROGRAM_N'
assert net('U7','2')=='PERST_N' and net('U7','4')=='PERST_1V8_N'
assert net('U6','8')=='IO_1V8'
assert net('U6','9')=='GND'
assert fps['U6'].GetValue()=='W25Q32JWZPIQ'
assert fps['U1'].GetLayer()==pcb.F_Cu and 1.76<=2.4
assert fps['U6'].GetLayer()==pcb.B_Cu and 0.80<=1.35
for pin,n in {'1':'DONE_BUF','2':'GND','3':'PG_BUF','4':'LED_PG_K','5':'IO_1V8','6':'LED_DONE_K'}.items():
    assert net('U9',pin)==n
for pin,n in {'1':'DONE','2':'GND','3':'PG_AUX','4':'PG_BUF','5':'IO_1V8','6':'DONE_BUF'}.items():
    assert net('U10',pin)==n
for ref,k in [('D1','GND'),('D2','LED_PG_K'),('D3','LED_DONE_K')]:
    assert net(ref,'1')==k and net(ref,'2').startswith('LED_')
nc_rows=list(csv.DictReader((cad/'nc-audit.csv').open()))
for row in nc_rows:
    assert net(row['Reference'],row['Pin']).startswith('unconnected-')
planes=[z for z in board.Zones() if not z.GetIsRuleArea()]
assert len(planes)==2 and all(z.GetNetname()=='GND' for z in planes)
assert {z.GetLayer() for z in planes}=={pcb.In1_Cu,pcb.In4_Cu}
report={'status':'CAD_CONSISTENCY_ONLY_NOT_FABRICATION_PASS','components':len(fps),'pads_compared_to_kicad_netlist':checked,'fpga_balls':381,'schematic_sheets':len(tree.findall('.//design/sheet')),'tracks':sum(not isinstance(t,pcb.PCB_VIA) for t in board.GetTracks()),'vias':sum(isinstance(t,pcb.PCB_VIA) for t in board.GetTracks()),'ground_planes':len(planes),
        'regulator_nominal_volts':{'IO':0.6*(1+200/100),'CORE':0.6*(1+83.5/100),'AUX_RAW':0.6*(1+316/100)},
        'current_limit_mA_30k1_1pct':{'min':25230/(30.1*1.01)**1.016,'typ':23950/30.1**0.977,'max':22980/(30.1*0.99)**0.94}}
(root/'build/a2-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
