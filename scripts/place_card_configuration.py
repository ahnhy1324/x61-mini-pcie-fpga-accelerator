"""Local flash supply, source termination and PERST buffer placement.

Keep the flash fixed and reserve its bypass before general component packing.
SPI_CLK_SRC terminates at R16 near the FPGA source ball on the back face.
No live board is saved. Track/via delay still needs the routing audit.
"""
import math
import pcbnew as p


def arrange_fixed(board,parts,occupied,envelope,intersects,record,silk_safe=None):
    from place_card_usb_local import LocalPlacer
    place=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
    row=place.locate('C22','U6','8',radius=4)
    if row is None:raise RuntimeError('No local U6 flash supply bypass location')
    place.commit([row])
    f=place.fps['R16'];ball=next(a for a in place.fps['U1'].Pads() if a.GetNetname()=='SPI_CLK_SRC')
    target=(p.ToMM(ball.GetPosition().x),p.ToMM(ball.GetPosition().y))
    if not f.IsFlipped():f.Flip(f.GetPosition(),False)
    variants=[]
    for angle in (0,90,180,270):
        f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(0,0))
        pad=place.pad('R16','1');ox,oy=p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)
        variants.append((angle,ox,oy,envelope(f)))
    offsets=sorted([(i*.2,j*.2) for i in range(-15,16) for j in range(-15,16) if i*i+j*j<=225],key=lambda q:q[0]*q[0]+q[1]*q[1])
    for dx,dy in offsets:
        for angle,ox,oy,local in variants:
            x,y=target[0]+dx-ox,target[1]+dy-oy;r=(local[0]+x,local[1]+y,local[2]+x,local[3]+y)
            if r[0]<100.5 or r[2]>129.5 or r[1]<70.5 or r[3]>116.4:continue
            if any(intersects(r,q) for q,_ in occupied[p.B_Cu]):continue
            f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
            if silk_safe and not silk_safe(f):continue
            place.commit([{'ref':'R16','target':'U1','pin':ball.GetNumber(),'terminal':'1','net':'SPI_CLK_SRC','position_mm':[x,y],'angle_deg':angle,'side':'B','signal_terminal_xy_distance_mm':math.hypot(dx,dy),'envelope':r}])
            return place.rows
    raise RuntimeError('No R16 source termination position within 3mm of FPGA source ball')


def arrange_reset(board,parts,occupied,envelope,intersects,record,silk_safe=None):
    from place_card_usb_local import LocalPlacer
    place=LocalPlacer(board,parts,occupied,envelope,intersects,record,silk_safe)
    try:place.group('U7',(104.5,105.5,180,'B'),[('C5','5','1')],search_radius=19)
    except RuntimeError:
        # The reset buffer has no face-specific electrical requirement.
        # Preserve its local supply bypass when the dense B side is full.
        place.group('U7',(111.,84.5,180,'F'),[('C5','5','1')],search_radius=30)
    return place.rows
