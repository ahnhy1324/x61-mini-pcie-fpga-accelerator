"""Atomic placement of source switches, mux, local bypass and sense resistors.

TI TPS2116 SLVSFG1A 9/10.1; TPS2553 SLVS841F 12.1; SN74LVC1G98.
Uses actual package courtyards and the card placement callbacks. No live CAD
is loaded or saved; these are placement targets, not routed loop lengths.
"""
import math
import pcbnew as p
from place_card_usb_local import LocalPlacer,_set,_offsets,_inside,_xy

# ref, target reference, target pin, passive terminal, local search radius mm.
# Put current/supply-selection sensing first so it cannot be pushed out by
# the larger bypass capacitors. R135 meets R134's actual PR1-side terminal.
MEMBERS={
    'U33': [('R134','U33','4','2',2.4),('R135','R134','2','1',1.8),
            ('C134','U33','3','1',3.0),('C135','U33','6','1',3.0),('C136','U33','2','1',3.0)],
    'U2': [('R13','U2','5','1',2.4),('C19','U2','1','1',3.0),('C20','U2','6','1',3.0)],
    'U31': [('R131','U31','5','1',2.4),('C131','U31','1','1',3.0)],
    'U30': [('C130','U30','5','1',3.0)],
}

# B-side source mux avoids the FPGA top courtyard. U31 prefers the USB buck
# vicinity. Alternative anchors are physical placement candidates, not a
# change to slot priority or the USB current-grant truth table.
ANCHORS={
    'U33': [(126.,106.,180.,'B'),(125.8,112.,180.,'B'),(123.5,111.8,0.,'F')],
    'U2': [(126.8,109.,90.,'B'),(104.,104.,90.,'B'),(124.8,112.5,0.,'F'),(123.5,105.,180.,'B')],
    'U31': [(104.,104.,180.,'B'),(122.,73.5,90.,'F'),(105.,88.5,180.,'B'),(106.,87.,180.,'F'),(123.8,102.,180.,'B')],
    'U30': [(122.7,74.,90.,'F'),(104.,109.5,180.,'B'),(112.,87.2,90.,'F'),(118.,87.2,90.,'F'),(106.,86.8,180.,'B'),(106.,87.,0.,'F'),(120.8,106.,180.,'B')],
}

def references():return set(MEMBERS)|{r[0] for rows in MEMBERS.values() for r in rows}

def audit(board):
    fps={f.GetReference():f for f in board.GetFootprints()}
    pads={(r,d.GetNumber()):d for r,f in fps.items() for d in f.Pads() if d.GetNumber()}
    rows=[]
    for ic,members in MEMBERS.items():
        for ref,target,pin,terminal,_ in members:
            a,z=pads[ref,terminal],pads[target,pin]
            assert a.GetNetname()==z.GetNetname(),('Source local-net identity changed',ref,target,pin)
            assert fps[ref].GetLayer()==fps[ic].GetLayer(),('Source bypass/sense changed side',ref,ic)
            grounds=[d for d in fps[ic].Pads() if d.GetNetname().rsplit('/',1)[-1]=='GND']
            own=[d for d in fps[ref].Pads() if d.GetNetname().rsplit('/',1)[-1]=='GND']
            rows.append({'ic':ic,'ref':ref,'target':target,'pin':pin,'terminal':terminal,'net':a.GetNetname(),
                'signal_pad_distance_mm':round(math.dist(_xy(a.GetPosition()),_xy(z.GetPosition())),6),
                'ground_pad_distance_mm':round(min(math.dist(_xy(d.GetPosition()),_xy(g.GetPosition())) for d in own for g in grounds),6) if own and grounds else None})
    return {'basis':'Actual same-face pad-centre lower bounds; no vendor millimetre limit or routed-loop claim.', 'connections':rows}

def arrange(board,parts,occupied,envelope,intersects,record,silk_safe=None):
    place=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
    groups=[]
    for ic,members in MEMBERS.items():
        f=place.fps[ic];chosen=None
        for ax,ay,base,side_name in ANCHORS[ic]:
            side=p.B_Cu if side_name=='B' else p.F_Cu
            for dx,dy in _offsets(5,.5):
                for angle in (base,(base+90)%360,(base+180)%360,(base+270)%360):
                    _set(f,ax+dx,ay+dy,angle,side);env=envelope(f)
                    if not _inside(env) or any(intersects(env,q) for q,_ in occupied[side]):continue
                    if not place.silk_safe(f):continue
                    trial=[(env,ic)];rows=[{'ref':ic,'position_mm':[ax+dx,ay+dy],'angle_deg':angle,'side':side_name,'envelope':env,'role':'source IC with local bypass and sense group'}]
                    for ref,target,pin,terminal,radius in members:
                        row=place.locate(ref,target,pin,terminal,trial,radius)
                        if row is None:break
                        trial.append((row['envelope'],ref));rows.append(row)
                    else:
                        chosen=(rows,side);break
                if chosen:break
            if chosen:break
        if chosen is None:raise RuntimeError(('No complete source local group fits',ic))
        rows,side=chosen
        # Reserve only the short signal/ILIM/PR1 lead envelope; leave empty
        # corners available to the rest of the dense card. These are placement
        # reservations, not copper keepouts or unverified autorouted tracks.
        corridors=[]
        for ref,target,pin,terminal,_ in members:
            a=_xy(place.pad(ref,terminal).GetPosition());z=_xy(place.pad(target,pin).GetPosition())
            rect=(min(a[0],z[0])-.22,min(a[1],z[1])-.22,max(a[0],z[0])+.22,max(a[1],z[1])+.22)
            corridors.append(rect)
        place.commit(rows)
        for region in corridors:occupied[side].append((region,ic+' local source signal corridor'))
        groups.append({'ic':ic,'members':[r['ref'] for r in rows],'side':'B' if side==p.B_Cu else 'F','reserved_regions_mm':corridors})
    assert {r['ref'] for r in place.rows}==references()
    return {'placement':place.rows,'groups':groups,'distances':audit(board)}
