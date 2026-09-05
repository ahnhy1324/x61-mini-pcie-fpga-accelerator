"""Place the per-ball capacitors before unrelated back-side components.

The signal terminal is placed near its assigned supply ball in XY, on B.Cu.
This geometry check does not certify loop inductance; vias and planes still
need routing review. No board is saved by this helper.
"""
import math
import re
import pcbnew as p


def arrange(board, parts, occupied, envelope, intersects, record, extra_check=None):
    fps={f.GetReference():f for f in board.GetFootprints()}
    balls={a.GetNumber():a for a in fps['U1'].Pads()}
    refs=[]
    for ref,part in parts.items():
        match=re.match(r'U1 ball ([A-Z]+\d+):',part.get('purpose',''))
        if match:refs.append((ref,match.group(1)))
    assert len(refs)==49, 'Per-ball capacitor inventory changed'
    # Edge analog supplies have the fewest available choices near fixed PCIe
    # escapes. Reserve them first, then IO, then the denser core group.
    refs.sort(key=lambda q:(0 if '1V1' in parts[q[0]]['pins']['1'] and parts[q[0]]['pins']['1']!='CORE_1V1' or parts[q[0]]['pins']['1'] in ('AUX_2V5','SERDES_2V5') else 2 if parts[q[0]]['pins']['1']=='CORE_1V1' else 1,int(q[0][1:])))
    offsets=[(i*.25,j*.25) for i in range(-20,21) for j in range(-20,21) if i*i+j*j<=400]
    offsets.sort(key=lambda q:(q[0]*q[0]+q[1]*q[1],q[1],q[0]))
    # Precompute candidates against the fixed circuitry, then pack constrained
    # balls first. A thermal sensor or a reserved power via can otherwise make
    # an arbitrary reference-number order consume the last usable local site.
    fixed=list(occupied[p.B_Cu]);options={};original={r:list(parts[r]['place']) for r,_ in refs}
    for ref,ball in refs:
        f=fps[ref]
        if not f.IsFlipped():f.Flip(f.GetPosition(),False)
        a=balls[ball].GetPosition();bx,by=p.ToMM(a.x),p.ToMM(a.y)
        variants=[]
        for angle in (0,90,180,270):
            f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(0,0))
            signal=next(a for a in f.Pads() if a.GetNumber()=='1')
            ox,oy=p.ToMM(signal.GetPosition().x),p.ToMM(signal.GetPosition().y)
            variants.append((angle,ox,oy,envelope(f)))
        candidates=[]
        for dx,dy in offsets:
            for angle,ox,oy,local in variants:
                x,y=bx+dx-ox,by+dy-oy
                r=(local[0]+x,local[1]+y,local[2]+x,local[3]+y)
                if r[0]<100.5 or r[2]>129.5 or r[1]<70.5 or r[3]>116.4:continue
                if any(intersects(r,b) for b,_ in fixed):continue
                if extra_check is not None:
                    f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
                    if not extra_check(f):continue
                candidates.append((angle,x,y,r,math.hypot(dx,dy)))
        if not candidates:raise RuntimeError(('No fixed-clear local decoupling site within 5mm',ref,ball))
        options[ref]=candidates
    rank={ref:i for i,(ref,_) in enumerate(refs)}
    order=sorted(refs,key=lambda q:(len(options[q[0]]),rank[q[0]]))
    # Retry a failed greedy packing by reserving that ball first. No occupied
    # regions, CAD placement records or silk geometry are committed on failure.
    seen=set();chosen_all=None
    for attempt in range(len(refs)+1):
        key=tuple(ref for ref,_ in order)
        if key in seen:break
        seen.add(key);chosen_all={};used=[];failed=None
        for ref,ball in order:
            chosen=next((q for q in options[ref] if not any(intersects(q[3],r) for r in used)),None)
            if chosen is None:failed=(ref,ball);break
            chosen_all[ref]=chosen;used.append(chosen[3])
        if failed is None:break
        order.remove(failed);order.insert(0,failed);chosen_all=None
    if chosen_all is None or len(chosen_all)!=len(refs):
        raise RuntimeError(('No complete local decoupling packing within 5mm',failed,len(seen)))
    report=[]
    for ref,ball in refs:
        f=fps[ref];angle,x,y,r,distance=chosen_all[ref]
        f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
        occupied[p.B_Cu].append((r,ref));record(f,original[ref])
        report.append({'ref':ref,'ball':ball,'net':parts[ref]['pins']['1'],'signal_terminal_xy_distance_mm':round(distance,6),'position_mm':[x,y],'angle_deg':angle,'side':'B'})
    return report
