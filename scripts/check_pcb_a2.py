"""Independent CAD read-back checks. Does not certify a routable or functional PCB."""
import argparse
import hashlib
from pathlib import Path
import csv
import json
import xml.etree.ElementTree as ET
import pcbnew as pcb
from card_stack_profiles import card_profile

root=Path(__file__).resolve().parents[1]
cad=root/'hardware/x61_accel'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--board', type=Path, default=cad/'x61_accel-manual-review.kicad_pcb')
parser.add_argument('--netlist', type=Path, default=root/'build/x61_accel.xml')
args = parser.parse_args()
tree=ET.parse(args.netlist)
board=pcb.LoadBoard(str(args.board))
fps={f.GetReference():f for f in board.GetFootprints()}
is_a3='U30' in fps
schematic_refs={x.get('ref') for x in tree.findall('.//components/comp')}
assert set(fps)==schematic_refs,(set(fps)-schematic_refs,schematic_refs-set(fps))
expected={}
for net in tree.findall('.//nets/net'):
    for node in net.findall('node'):
        if node.get('ref') in fps:
            expected[node.get('ref'),node.get('pin')]=net.get('name')
checked=0
for ref,f in fps.items():
    actual_pins={pad.GetNumber() for pad in f.Pads() if pad.GetNumber()}
    expected_pins={pin for (r,pin) in expected if r==ref}
    assert actual_pins==expected_pins,(ref,'missing/extra pad numbers',expected_pins-actual_pins,actual_pins-expected_pins)
    for pad in f.Pads():
        if not pad.GetNumber(): continue
        assert pad.GetNetname()==expected.get((ref,pad.GetNumber()),''),(ref,pad.GetNumber(),pad.GetNetname(),expected.get((ref,pad.GetNumber())))
        checked+=1

def net(ref,pin): return next(p.GetNetname().rsplit('/',1)[-1] for p in fps[ref].Pads() if p.GetNumber()==pin)

def nodes(name):
    return {(ref, pin) for (ref, pin), net_name in expected.items() if net_name == name}


def resistor_ohms(ref):
    value = fps[ref].GetValue().split()[0].upper()
    factor = {'R': 1, 'K': 1000, 'M': 1000000}
    return float(value[:-1]) * factor[value[-1]] if value[-1] in factor else float(value)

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
assert net('U3','1')==('CORE_EN' if is_a3 else 'PG_IO') and net('U3','2' if is_a3 else '8')=='PG_CORE'
assert net('U5','1')==('AUX_EN' if is_a3 else 'PG_CORE') and net('U5','2' if is_a3 else '8')=='PG_AUX'
assert net('R34','1')=='IO_1V8' and net('R34','2')=='PG_CORE'
assert fps['R1'].IsDNP() and fps['R2'].IsDNP()
assert net('U4','2' if is_a3 else '8')=='PG_IO' and net('U4','1')==('INPUT_OK' if is_a3 else 'VIN_PROTECTED')
assert net('U8','3')==('ALL_RAILS_OK' if is_a3 else 'PG_AUX') and net('U8','1')=='PROGRAM_N'
assert net('U7','2')=='PERST_N' and net('U7','4')=='PERST_1V8_N'
assert net('U6','8')=='IO_1V8'
assert net('U6','9')=='GND'
assert fps['U6'].GetValue()=='W25Q32JWZPIQ'
assert fps['U1'].GetLayer()==pcb.F_Cu and 1.76<=2.4
assert fps['U6'].GetLayer()==pcb.B_Cu and 0.80<=1.35
for pin,n in {'1':'DONE_BUF','2':'GND','3':'PG_BUF','4':'LED_PG_K','5':'IO_1V8','6':'LED_DONE_K'}.items():
    assert net('U9',pin)==n
for pin,n in {'1':'DONE','2':'GND','3':'ALL_RAILS_OK' if is_a3 else 'PG_AUX','4':'PG_BUF','5':'IO_1V8','6':'DONE_BUF'}.items():
    assert net('U10',pin)==n
for ref,k in [('D1','GND'),('D2','LED_PG_K'),('D3','LED_DONE_K')]:
    assert net(ref,'1')==k and net(ref,'2').startswith('LED_')
nc_rows=list(csv.DictReader((cad/'nc-audit.csv').open()))
for row in nc_rows:
    assert net(row['Reference'],row['Pin']).startswith('unconnected-')
planes=[z for z in board.Zones() if not z.GetIsRuleArea()]
ground_planes=[z for z in planes if z.GetNetname()=='GND']
assert len(ground_planes)==2
profile=card_profile(board)
assert {z.GetLayer() for z in ground_planes}==set(profile.ids(board,profile.ground))
other_planes=[z for z in planes if z.GetNetname()!='GND']
assert not other_planes or is_a3 and {(z.GetNetname(),z.GetLayer()) for z in other_planes}=={('CORE_1V1',board.GetLayerID(profile.core)),('IO_1V8',board.GetLayerID(profile.io))}
if is_a3:
    assert all(fps[r].GetValue()=='TPS62825ADMQ' for r in ('U3','U4','U5'))
    assert net('U2','1')==net('U33','2')==net('U33','7')=='SELECTED_3V3'
    assert net('U33','3')=='SLOT_3V3' and net('U33','6')=='USB_MAIN_3V3'
    for p,expected_net in {'1':'USB_CC_HIGH_N','3':'USB_AUX3V3','4':'USB_MAIN_EN','6':'USB_PWREN_N'}.items():assert net('U30',p)==expected_net
    assert net('U12','7')==net('U30','1')=='USB_CC_HIGH_N'
    assert net('U12','8')=='USB_CC_OUT2' and net('U12','5').startswith('unconnected-')
    assert net('U31','3')=='USB_MAIN_EN' and net('U32','3')=='USB_SWITCHED_5V'
    for pin,mux_input,mux_common,ball,signal in [('3','16','2','T5','TCK'),('4','3','5','U5','TMS'),('5','9','7','R5','TDI'),('6','12','10','V4','TDO')]:
        assert net('J2',pin)==net('U16',mux_input)=='J2_'+signal
        assert nodes('J2_'+signal)=={('J2',pin),('U16',mux_input)}, (signal, 'J2 must terminate at U16')
        assert net('U1',ball)=='JTAG_'+signal
        assert net('U16',mux_common)==('JTAG_TDO_MUX' if signal=='TDO' else net('U1',ball))
    assert net('R59','2')=='JTAG_TDO_MUX' and net('R59','1')=='JTAG_TDO'
    assert net('U16','13')==net('U19','4')==net('R61','2')=='JTAG_ISOLATE_N'
    assert net('J3','A6')==net('J3','B6')=='USB_DP_PORT'
    assert net('J3','A7')==net('J3','B7')=='USB_DM_PORT'
    assert net('J3','A4')==net('J3','B4')=='USB_VBUS_5V'
    assert net('R45','1')=='USB_DM_PORT' and net('R45','2')==net('U11','6')=='USB_DM'
    assert nodes('USB_DM')=={('R45','2'),('U11','6')}
    assert nodes('USB_DM_PORT')=={('R45','1'),('J3','A7'),('J3','B7'),('D4','2'),('D4','9')}
    assert net('J3','A5')=='USB_CC1' and net('J3','B5')=='USB_CC2'
    for a,b,n in [('10','1','USB_DP_PORT'),('9','2','USB_DM_PORT'),('7','4','USB_CC1'),('6','5','USB_CC2')]:
        assert net('D4',a)==net('D4',b)==n,'D4 external straight-through copper connection missing from circuit'
    assert net('U11','39')=='USB_FT3V3' and net('U15','14')=='IO_1V8'
    assert net('U22','8')==net('U8','3')=='ALL_RAILS_OK'
    assert net('U8','4')==net('C152','1')=='CT_U8_RESET' and net('C152','2')=='GND'
    assert net('R15','1')=='SELECTED_3V3' and net('R15','2')==net('U2','4')==net('TP6','1')=='INPUT_FAULT_N'
    for i, rail in enumerate(('IO_1V8', 'CORE_1V1', 'SERDES_1V1', 'AUX_2V5',
                              'RX_1V1', 'TX_1V1', 'SERDES_2V5', 'VIN_PROTECTED')):
        tie, top, bottom = f'NT{i+1}', f'R{100+2*i}', f'R{101+2*i}'
        supervisor = 'U20' if i < 4 else 'U21'
        assert net(tie,'1')==rail
        assert nodes('KELVIN_'+rail)=={(tie,'2'),(top,'1')}
        assert nodes('SENSE_'+rail)=={(top,'2'),(bottom,'1'),(supervisor,str(10-i%4))}
        assert net(bottom,'2')=='GND'
    for pin, rail in {'T6':'SERDES_1V1','U6':'SERDES_1V1','T7':'TX_1V1',
                      'T8':'RX_1V1','V10':'SERDES_2V5','V11':'SERDES_2V5',
                      'Y7':'GND','Y8':'GND'}.items():
        assert net('U1',pin)==rail
    assert all(net('U1',pin).startswith('unconnected-') for pin in ('W8','W9'))
selected_parts=0
if is_a3:
    definitions=json.loads((cad/'a2-connectivity.json').read_text())['parts']
    bom={r['Reference']:r for r in csv.DictReader((cad/'bom-a2.csv').open(encoding='utf-8'))}
    for part in definitions:
        if not part.get('mpn'):continue
        ref=part['ref'];f=fps[ref]
        for field,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('Datasheet','datasheet')]:
            assert f.GetFieldByName(field) and f.GetFieldByName(field).GetText()==part[key],(ref,field,'PCB procurement field differs')
            assert bom[ref][field]==part[key],(ref,field,'BOM procurement field differs')
        assert float(bom[ref]['HeightMax_mm'])==part['component_height_max_mm']
        assert part['component_height_max_mm']<=(1.35 if f.IsFlipped() else 2.4),(ref,'component body exceeds Mini Card height envelope')
        selected_parts+=1
voltage = {'IO':0.6*(1+200/100),'CORE':0.6*(1+83.5/100),'AUX_RAW':0.6*(1+316/100)}
if is_a3:
    io_bottom = resistor_ohms('R7')
    core_top = resistor_ohms('R9')
    if 'R138' in fps:
        assert net('R138','1') == net('R7','1') and net('R138','2') == net('R7','2')
        io_bottom = 1/(1/io_bottom + 1/resistor_ohms('R138'))
    if 'R139' in fps:
        assert net('R139','2') == net('R9','1') and net('R139','1') == 'CORE_1V1'
        core_top += resistor_ohms('R139')
    voltage = {'IO':0.6*(1+resistor_ohms('R6')/io_bottom), 'CORE':0.6*(1+core_top/resistor_ohms('R10')),
               'AUX_RAW':0.6*(1+resistor_ohms('R11')/resistor_ohms('R12'))}
report={'status':'CAD_CONSISTENCY_ONLY_NOT_FABRICATION_PASS','components':len(fps),'pads_compared_to_kicad_netlist':checked,'fpga_balls':381,'schematic_sheets':len(tree.findall('.//design/sheet')),'tracks':sum(not isinstance(t,pcb.PCB_VIA) for t in board.GetTracks()),'vias':sum(isinstance(t,pcb.PCB_VIA) for t in board.GetTracks()),'ground_planes':len(ground_planes),'power_planes':len(other_planes),'selected_mpn_fields_checked':selected_parts,
        'pcb':str(args.board),'pcb_sha256':hashlib.sha256(args.board.read_bytes()).hexdigest(),
        'regulator_nominal_volts':voltage,
        'current_limit_mA_30k1_1pct':{'min':25230/(30.1*1.01)**1.016,'typ':23950/30.1**0.977,'max':22980/(30.1*0.99)**0.94}}
(root/'build/a2-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
