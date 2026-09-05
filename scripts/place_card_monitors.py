"""Place each precision monitor with its divider, timing and bypass parts.

Consumes the same occupied/envelope/intersects/record callbacks as the card
placer. Reserve these whole groups before the FPGA per-ball capacitors.
No live board is loaded or saved here. The two groups may translate/rotate
together; the local high-impedance connections cannot be scattered by packing.
"""
import math
import pcbnew as p

GROUPS=(('U20',0,(105.,92.)),('U21',1,(125.,94.)))


def group_local(index):
    """B.Cu, IC orientation 180; offsets in board XY, millimetres."""
    out={f'U{20+index}':(0.,0.,180.)}
    for channel in range(4):
        # Two vertical resistors face their SENSE pads toward each other.
        # Four channels retain pin order; the raw rail is the upper terminal,
        # the ground terminal is below the common sense node.
        x=-1.65+channel*1.10
        out[f'R{100+index*8+channel*2}']=(x,3.80,270.)
        out[f'R{101+index*8+channel*2}']=(x,5.80,270.)
        # C147 uses a 0603 C0G part for its specified startup tolerance.
        # Move this end capacitor outward by .60mm in X and .35mm in Y so
        # its larger courtyard clears both the IC and neighbouring C146.
        ct_x=3.70+(.60 if index==1 and channel==3 else 0.)
        ct_y=1.65-channel*1.10-(.35 if index==1 and channel==3 else 0.)
        out[f'C{140+index*4+channel}']=(ct_x,ct_y,0.)
    out[f'C{148+index}']=(-3.40,-.50,90.)
    return out


def references():
    return {ref for _,index,_ in GROUPS for ref in group_local(index)}


def _box(item):
    r=item.GetBoundingBox()
    return tuple(p.ToMM(v) for v in (r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()))


def _overlap(a,b,clearance):
    return not(a[2]+clearance<b[0] or b[2]+clearance<a[0] or
               a[3]+clearance<b[1] or b[3]+clearance<a[1])


def _silk_mask_conflict(first,second):
    """Conservative body/pin-1 silk versus foreign exposed pad box test.

    Reference text is positioned later by populate. .19mm = .16mm desired
    silk clearance + .03mm card mask expansion. This does not remove marks.
    """
    if first.GetLayer()!=second.GetLayer():return False
    layer=p.B_SilkS if first.IsFlipped() else p.F_SilkS
    mask=p.B_Mask if first.IsFlipped() else p.F_Mask
    graphics=[g for g in first.GraphicalItems() if g.GetLayer()==layer and isinstance(g,p.PCB_SHAPE)]
    pads=[a for a in second.Pads() if a.IsOnLayer(mask)]
    return any(_overlap(_box(g),_box(a),.19) for g in graphics for a in pads)


def _set_group(fps,index,center,rotation):
    rad=math.radians(rotation);cs,sn=math.cos(rad),math.sin(rad)
    for ref,(dx,dy,angle) in group_local(index).items():
        f=fps[ref]
        if not f.IsFlipped():f.Flip(f.GetPosition(),False)
        f.SetOrientationDegrees((angle-rotation)%360)
        f.SetPosition(p.VECTOR2I(p.FromMM(center[0]+dx*cs-dy*sn),
                                p.FromMM(center[1]+dx*sn+dy*cs)))


def audit(board):
    fps={f.GetReference():f for f in board.GetFootprints()}
    pads={(r,a.GetNumber()):a for r,f in fps.items() for a in f.Pads() if a.GetNumber()}
    def distance(first,second):
        a,z=pads[first].GetPosition(),pads[second].GetPosition()
        return round(math.hypot(p.ToMM(a.x-z.x),p.ToMM(a.y-z.y)),6)
    rows=[]
    for ic,index,_ in GROUPS:
        channel_rows=[]
        for channel in range(4):
            pin=str(10-channel if channel<3 else 7)
            top=f'R{100+index*8+channel*2}';bottom=f'R{101+index*8+channel*2}'
            cap=f'C{140+index*4+channel}'
            assert pads[ic,pin].GetNetname()==pads[top,'2'].GetNetname()==pads[bottom,'1'].GetNetname()
            assert pads[ic,str(5-channel)].GetNetname()==pads[cap,'1'].GetNetname()
            channel_rows.append({'sense_net':pads[ic,pin].GetNetname(),'sense_pin':pin,'top':top,'bottom':bottom,
                                 'sense_to_top_mm':distance((ic,pin),(top,'2')),
                                 'sense_to_bottom_mm':distance((ic,pin),(bottom,'1')),
                                 'divider_junction_gap_mm':distance((top,'2'),(bottom,'1')),
                                 'ct':cap,'ct_distance_mm':distance((ic,str(5-channel)),(cap,'1'))})
        rows.append({'ic':ic,'channels':channel_rows,'bypass':f'C{148+index}',
                     'bypass_distance_mm':distance((ic,'14'),(f'C{148+index}','1'))})
    return {'basis':'Pad-centre straight-line distances; local layout targets, not manufacturer mm limits or routed lengths.',
            'groups':rows}


def arrange(board,parts,occupied,envelope,intersects,record,silk_safe=None):
    fps={f.GetReference():f for f in board.GetFootprints()}
    all_group_refs=references();reports=[]
    # Search remains on the chosen left/right half and away from the board
    # edge. Expand vertically if an earlier USB cluster uses the first anchor.
    offsets=[(i*.25,j*.25) for i in range(-12,13) for j in range(-28,41)]
    offsets.sort(key=lambda q:(q[0]*q[0]+q[1]*q[1],q[1],q[0]))
    for ic,index,anchor in GROUPS:
        refs=list(group_local(index));original={r:list(parts[r]['place']) for r in refs}
        variants={}
        for rotation in (0,180,90,270):
            _set_group(fps,index,(0.,0.),rotation)
            boxes={r:envelope(fps[r]) for r in refs}
            if any(intersects(boxes[a],boxes[b]) for i,a in enumerate(refs) for b in refs[i+1:]):
                raise RuntimeError(('Monitor local courtyard pattern collides',ic,rotation))
            if any(_silk_mask_conflict(fps[a],fps[b]) for a in refs for b in refs if a!=b):
                raise RuntimeError(('Monitor local silk/pin-1 pattern collides',ic,rotation))
            def union(items,points=()):
                rects=[boxes[r] for r in items]+[(q[0],q[1],q[0],q[1]) for q in points]
                return (min(q[0] for q in rects),min(q[1] for q in rects),max(q[2] for q in rects),max(q[3] for q in rects))
            pins={a.GetNumber():(p.ToMM(a.GetPosition().x),p.ToMM(a.GetPosition().y))
                  for a in fps[ic].Pads() if a.GetNumber()}
            # The four regions protect the actual IC and sensitive local
            # routes. Empty corners of the aggregate box remain available.
            regions=[boxes[ic],
                     union([r for r in refs if r.startswith('R')],[pins[n] for n in ('7','8','9','10')]),
                     union([f'C{140+index*4+i}' for i in range(4)],[pins[n] for n in ('2','3','4','5')]),
                     union([f'C{148+index}'],[pins['14']])]
            variants[rotation]=regions
        fixed={r for _,r in occupied[p.B_Cu] if r in fps and r not in all_group_refs}
        chosen=None
        for dx,dy in offsets:
            center=(anchor[0]+dx,anchor[1]+dy)
            for rotation,local_regions in variants.items():
                regions=[(q[0]+center[0],q[1]+center[1],q[2]+center[0],q[3]+center[1]) for q in local_regions]
                area=(min(q[0] for q in regions),min(q[1] for q in regions),max(q[2] for q in regions),max(q[3] for q in regions))
                if area[0]<100.5 or area[2]>129.5 or area[1]<70.5 or area[3]>116.4:continue
                if any(intersects(region,other) for region in regions for other,_ in occupied[p.B_Cu]):continue
                _set_group(fps,index,center,rotation)
                if any(_silk_mask_conflict(fps[a],fps[b]) or _silk_mask_conflict(fps[b],fps[a])
                       for a in refs for b in fixed):continue
                if silk_safe is not None and any(not silk_safe(fps[ref]) for ref in refs):continue
                chosen=(rotation,center,area,regions);break
            if chosen:break
        if not chosen:raise RuntimeError(('No complete local monitor group location',ic,anchor))
        rotation,center,area,regions=chosen
        for label,region in zip(('IC','SENSE divider','CT','VDD bypass'),regions):
            occupied[p.B_Cu].append((region,ic+' local '+label+' group'))
        for ref in refs:record(fps[ref],original[ref])
        reports.append({'ic':ic,'rotation':rotation,'center_mm':center,'reserved_envelope_mm':area,
                        'reserved_regions_mm':dict(zip(('IC','SENSE divider','CT','VDD bypass'),regions)),
                        'members':{r:[p.ToMM(fps[r].GetPosition().x),p.ToMM(fps[r].GetPosition().y),fps[r].GetOrientationDegrees(),'B'] for r in refs}})
    return {'placement':reports,'distances':audit(board)}
