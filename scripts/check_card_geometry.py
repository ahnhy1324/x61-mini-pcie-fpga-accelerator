"""Read back saved KiCad geometry and compare critical dimensions with CEM figures."""
import math
import argparse
from pathlib import Path
import pcbnew
from card_stack_profiles import card_profile

CAD=Path(__file__).resolve().parents[1]/'hardware/x61_accel'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--board',type=Path,default=CAD/'x61_accel.kicad_pcb')
args=parser.parse_args()
b=pcbnew.LoadBoard(str(args.board))
f=next(x for x in b.GetFootprints() if x.GetReference()=='J1')
pads={p.GetNumber():p for p in f.Pads() if p.GetNumber()}
assert set(pads)=={str(i) for i in range(1,53)}
def close(a,b):
    assert math.isclose(a,b,abs_tol=0.00001),(a,b)
for pin,x in {1:103.2,2:103.6,15:108.8,16:109.2,17:112.8,18:113.2,51:126.4,52:126.8}.items():
    close(pcbnew.ToMM(pads[str(pin)].GetPosition().x),x)
for number,p in pads.items():
    layer=pcbnew.F_Cu if int(number)%2 else pcbnew.B_Cu
    assert p.IsOnLayer(layer)
    assert not p.IsOnLayer(pcbnew.F_Paste) and not p.IsOnLayer(pcbnew.B_Paste)
    close(pcbnew.ToMM(p.GetSize().x),0.6)
    close(pcbnew.ToMM(p.GetSize().y),2.4)
    close(pcbnew.ToMM(p.GetPosition().y),119.6)
for odd in range(1,52,2):
    close(pcbnew.ToMM(pads[str(odd+1)].GetPosition().x-pads[str(odd)].GetPosition().x),0.4)
for a,z in ((1,15),(17,51),(2,16),(18,52)):
    for pin in range(a,z,2):
        close(pcbnew.ToMM(pads[str(pin+2)].GetPosition().x-pads[str(pin)].GetPosition().x),0.8)
holes=[p for p in f.Pads() if not p.GetNumber()]
assert len(holes)==2
for p in holes:
    assert p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
    close(pcbnew.ToMM(p.GetDrillSize().x),2.6)
    close(pcbnew.ToMM(p.GetPosition().y),72.9)
close(abs(pcbnew.ToMM(holes[1].GetPosition().x-holes[0].GetPosition().x)),24.2)
assert sorted(round(pcbnew.ToMM(p.GetPosition().x),3) for p in holes)==[102.9,127.1]
profile=card_profile(b)
# These are CAD model thicknesses. Finished contact thickness remains a
# separate fabrication requirement; selecting a profile is not factory approval.
thickness=pcbnew.ToMM(b.GetDesignSettings().GetBoardThickness())
if len(profile.copper_order)==8:
    close(thickness,1.0188)
else:
    assert any(math.isclose(thickness,t,abs_tol=.00001) for t in (1.,1.0178)),thickness
edge=[x for x in b.GetDrawings() if x.GetLayer()==pcbnew.Edge_Cuts]
is_a3=b.FindFootprintByReference('U30') is not None
assert len(edge)==(20 if is_a3 else 14)
if is_a3:
    # Actual mid-mount USB-C opening; keep the 30 x 50.95 mm card envelope.
    inner=[e for e in edge if abs(pcbnew.ToMM(e.GetStart().y)-75.72)<.001 and abs(pcbnew.ToMM(e.GetEnd().y)-75.72)<.001]
    assert len(inner)==1
    close(pcbnew.ToMM(inner[0].GetStart().x),110.575)
    close(pcbnew.ToMM(inner[0].GetEnd().x),119.425)
ends=[]
for x in edge:
    ends.extend([tuple(x.GetStart()),tuple(x.GetEnd())])
for e in ends:
    assert ends.count(e)==2,'Outline endpoints do not form a closed contour'
close(pcbnew.ToMM(min(x for x,y in ends)),100)
close(pcbnew.ToMM(max(x for x,y in ends)),130)
close(pcbnew.ToMM(min(y for x,y in ends)),70)
close(pcbnew.ToMM(max(y for x,y in ends)),120.95)
key=next(x for x in edge if x.GetShape()==pcbnew.SHAPE_T_ARC and
         abs(pcbnew.ToMM(x.GetCenter().x)-111.15)<0.01)
close(pcbnew.ToMM(key.GetRadius()),0.75)
close(pcbnew.ToMM(key.GetCenter().y),117.7)
assert f.GetPath().AsString().count('/')==2,'Missing schematic association'
assert pads['33'].GetNetname().lstrip('/')=='HOST_TX_P'
assert pads['25'].GetNetname().lstrip('/')=='HOST_RX_P'
print('PASS: 52 contacts, 26 per face, 0.8 pitch / 0.4 face offset, 2 NPTH, closed keyed outline, nets and schematic UUID.')
print('Stack profile:',profile.name,'CAD copper/dielectric thickness:',thickness,'mm')
