"""Independent B0 netlist/PCB and connector-contract checks; not a fabrication pass."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import pcbnew as pcb

root = Path(__file__).resolve().parents[1]
cad = root / 'hardware/pcie_interface_bench'
board = pcb.LoadBoard(str(cad / 'pcie_interface_bench.kicad_pcb'))
fps = {f.GetReference(): f for f in board.GetFootprints()}
tree = ET.parse(root / 'build/bench/net.xml')
expected = {(n.get('ref'), n.get('pin')): net.get('name')
            for net in tree.findall('.//nets/net') for n in net.findall('node')}
checked = 0
for ref, f in fps.items():
    for p in f.Pads():
        if not p.GetNumber():
            continue
        assert p.GetNetname() == expected.get((ref, p.GetNumber()), ''), (ref, p.GetNumber())
        checked += 1

def net(ref, pin):
    # Local labels are scoped by the functional sheet; the physical net contract is unchanged.
    return next(p.GetNetname().rsplit('/',1)[-1] for p in fps[ref].Pads() if p.GetNumber() == pin)

def check(ref, mapping):
    for pin, name in mapping.items():
        assert net(ref, pin) == name, (ref, pin, name, net(ref, pin))

check('JM1', {'33':'M_HOST_TX_P', '31':'M_HOST_TX_N', '25':'M_HOST_RX_P',
             '23':'M_HOST_RX_N', '13':'M_CLK_P', '11':'M_CLK_N',
             '22':'M_PERST_N', '7':'M_CLKREQ_N', '1':'M_WAKE_N',
             '6':'M_1V5', '28':'M_1V5', '48':'M_1V5',
             '36':'M_USB_N', '38':'M_USB_P'})
check('JC1', {'B14':'C_HOST_TX_P', 'B15':'C_HOST_TX_N', 'A16':'C_HOST_RX_P',
             'A17':'C_HOST_RX_N', 'A13':'C_CLK_P', 'A14':'C_CLK_N',
             'A11':'C_PERST_N', 'B11':'C_WAKE_N', 'A1':'GND',
             'B17':'C_PRSNT_N', 'B31':'C_PRSNT_N', 'B48':'C_PRSNT_N', 'B81':'C_PRSNT_N',
             'A9':'C_3V3', 'A10':'C_3V3', 'B8':'C_3V3', 'B10':'C_AUX',
             'A2':'C_12V', 'A3':'C_12V', 'B1':'C_12V', 'B2':'C_12V', 'B3':'C_12V'})
# Visual Figure 1, official Pi 5 connector specification; host-perspective TX/RX.
for ref, prefix in [('JH1','M'), ('JH2','C')]:
    check(ref, {'3':'GND', '6':'GND', '9':'GND', '12':'GND',
                '4':prefix+'_CLK_P', '5':prefix+'_CLK_N',
                '7':prefix+'_HOST_RX_P', '8':prefix+'_HOST_RX_N',
                '10':prefix+'_HOST_TX_P', '11':prefix+'_HOST_TX_N',
                '13':prefix+'_PWR_EN', '14':prefix+'_WAKE_N',
                '15':prefix+'_CLKREQ_N', '16':prefix+'_PERST_N'})
    check(ref, {'1':'PI5V_'+prefix,'2':'PI5V_'+prefix})
for top,bottom,prefix in [('R2','R14','M'),('R4','R15','C')]:
    check(top, {'1':'PI5V_'+prefix,'2':prefix+'_WAKE_N'})
    check(bottom, {'1':prefix+'_WAKE_N','2':'GND'})
    assert fps[top].GetValue() == '3.6k 1%'
    assert fps[bottom].GetValue() == '6.8k 1%'
assert net('JU1','1').startswith('unconnected-')
assert net('JC1','B12').startswith('unconnected-'), 'B0 uses explicit static host clock request'
assert len([p for p in fps['JC1'].Pads() if p.GetNumber()]) == 164
assert {p.GetNumber() for p in fps['JM1'].Pads() if p.GetNumber()} == {str(n) for n in range(1,53)} | {'MP'}
assert len(fps) == 53
assert len(tree.findall('.//design/sheet')) == 5
assert len(list(board.GetTracks())) == 0, 'B0 has no reviewed routing yet'
assert len([r for r in fps if r.startswith('H')]) == 6
for prefix in ('M','C'):
    for signal in ('HOST_TX_P','HOST_TX_N','HOST_RX_P','HOST_RX_N','CLK_P','CLK_N'):
        nodes = [n for n in tree.findall('.//nets/net') if n.get('name').rsplit('/',1)[-1] == prefix+'_'+signal][0].findall('node')
        assert len(nodes) == 2, 'No raw high-speed testpoint stub or passive fanout'
# Compare complete pin membership, including all supply/ground and intended NC pins.
# Manifest pin contracts were retained from B0, with only the reviewed divider deltas.
contracts=json.loads((cad/'connectivity.json').read_text())['parts']
groups={};actual={}
for part in contracts:
    for pin,name in part['pins'].items():
        key=(part['ref'],pin)
        if name is None:
            assert expected[key].startswith('unconnected-'), ('NC became connected',key)
            continue
        groups.setdefault(name,set()).add(key)
for key,name in expected.items():
    if not name.startswith('unconnected-'):actual.setdefault(name,set()).add(key)
assert {frozenset(v) for v in groups.values()} == {frozenset(v) for v in actual.values()}, 'Physical pin partition changed'
for prefix,href,top in [('M','JH1','R2'),('C','JH2','R4')]:
    assert groups['PI5V_'+prefix] == {(href,'1'),(href,'2'),(top,'1')}, 'Host 5V may only feed detector divider'
report = {'status':'B0.1_UNROUTED_NOT_FABRICATION_PASS', 'parts':len(fps),
          'sheets':5, 'pads_compared':checked, 'tracks':0,
          'host_links':2, 'simultaneous_duts':1, 'electrical_lanes_per_port':1,
          'high_speed_contract':'six two-node nets per independent socket'}
(root/'build/bench/check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
