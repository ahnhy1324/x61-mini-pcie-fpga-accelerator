"""Reviewed local CORE/IO BGA power rework; no CAD I/O occurs on import.

prepare(board) applies the static, reviewed 03 -> cap-swap delta in memory.
It returns (report, retired_objects); retain the latter until board save.
Unknown old geometry, added C64 old-GND routing or foreign copper conflicts
fail with the caller's board restored. After success the caller MUST refill
zones and run native DRC, net parity, Kelvin and reference-plane audits.
"""
from pathlib import Path
import json, math
import pcbnew as p
from route_card_support import Support, xy, pos, pad_layer, pad_geometry
from shapely.geometry import Point, LineString, box
from shapely import union_all

DATA=Path(__file__).resolve().parents[1]/'docs/data/card-bga-power-rework.json'


def _data():
    data=json.loads(DATA.read_text(encoding='utf-8'))
    assert data['format_version']==1 and len(data['remove'])==4
    return data


def _key(t):
    if t.Type()==p.PCB_VIA_T:
        v=p.Cast_to_PCB_VIA(t)
        return ('via',v.GetNetname(),v.GetPosition().x,v.GetPosition().y,v.GetWidth(p.F_Cu),v.GetDrillValue(),v.TopLayer(),v.BottomLayer())
    ends=sorted((tuple(t.GetStart()),tuple(t.GetEnd())))
    return ('track',t.GetNetname(),t.GetLayer(),t.GetWidth(),*ends[0],*ends[1])


def _pads(board):
    return sorted((f.GetReference(),d.GetNumber(),d.GetNetname(),tuple(d.GetPosition()),tuple(d.GetSize()),tuple(d.GetDrillSize()),d.GetShape(),d.GetAttribute(),d.GetOrientationDegrees()) for f in board.GetFootprints() for d in f.Pads())


def managed_pads():
    return [('U1','L6'),('U1','L7'),('U1','L8'),('C42','1'),('C59','1'),('C64','1'),('C64','2')]


def _check_parts(board,data):
    fps={f.GetReference():f for f in board.GetFootprints()}
    for row in data['footprint_moves']:
        f=fps[row['ref']]
        assert f.GetValue()==row['value'] and board.GetLayerName(f.GetLayer())==row['layer'],('Part identity/side changed',row['ref'])
        assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==row['footprint']
        actual={d.GetNumber():d for d in f.Pads()};assert set(actual)=={q['number'] for q in row['pads']}
        for q in row['pads']:
            d=actual[q['number']]
            assert d.GetNetname()==q['net'] and list(d.GetSize())==q['size_nm'] and list(d.GetDrillSize())==q['drill_nm'],('Pad identity changed',row['ref'],q['number'])
    return fps


def _position_matches(f,row,prefix):
    return xy(f.GetPosition())==tuple(row[prefix+'_position_mm']) and abs(f.GetOrientationDegrees()-row[prefix+'_angle_deg'])<1e-7


def _new_item(board,k):
    net=board.FindNet(k[1]);assert net is not None and net.GetNetCode()>0,('Unknown net',k[1])
    if k[0]=='via':
        t=p.PCB_VIA(board);t.SetPosition(p.VECTOR2I(k[2],k[3]));t.SetWidth(k[4]);t.SetDrill(k[5]);t.SetViaType(p.VIATYPE_THROUGH);t.SetLayerPair(k[6],k[7])
    else:
        t=p.PCB_TRACK(board);t.SetLayer(k[2]);t.SetWidth(k[3]);t.SetStart(p.VECTOR2I(k[4],k[5]));t.SetEnd(p.VECTOR2I(k[6],k[7]))
    t.SetNet(net);board.Add(t);return t


def _court(f):
    layer=p.B_CrtYd if f.IsFlipped() else p.F_CrtYd
    rectangles=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
    if not rectangles:return None
    return box(min(p.ToMM(q.GetLeft()) for q in rectangles),min(p.ToMM(q.GetTop()) for q in rectangles),max(p.ToMM(q.GetRight()) for q in rectangles),max(p.ToMM(q.GetBottom()) for q in rectangles))


def _validate_geometry(board,data):
    """Physical copper/hole checks, including new-to-new and moved lands.

    Uses the repository's native pad polygons and conservative via-hole
    obstacles. Native DRC remains mandatory (zones/silk/net-tie semantics).
    """
    support=Support(board);bykey={_key(t):t for t in board.GetTracks()};new=[bykey[tuple(q['geometry'])] for q in data['add']];rows=[]
    for t in new:
        obs=support.obstacles(t.GetNetname().rsplit('/',1)[-1])
        if t.Type()==p.PCB_VIA_T:
            v=p.Cast_to_PCB_VIA(t);q=xy(v.GetPosition());foreign=union_all(list(obs.values()));distance=Point(*q).distance(foreign)
            required=max(p.ToMM(v.GetDrillValue())/2+.25,p.ToMM(v.GetWidth(p.F_Cu))/2+.127)
            assert distance>=required-.000002,('Rework via hits foreign copper/hole clearance',q,t.GetNetname(),distance,required)
            for other in board.GetTracks():
                if other.Type()!=p.PCB_VIA_T or other.m_Uuid==t.m_Uuid:continue
                ov=p.Cast_to_PCB_VIA(other);minimum=(p.ToMM(v.GetDrillValue())+p.ToMM(ov.GetDrillValue()))/2+.25
                assert math.dist(q,xy(ov.GetPosition()))>=minimum-.000002,('Rework via-to-via hole conflict',q,xy(ov.GetPosition()))
            assert support.region.covers(Point(*q).buffer(p.ToMM(v.GetWidth(p.F_Cu))/2))
            rows.append({'type':'via','net':t.GetNetname(),'xy_mm':q,'minimum_foreign_obstacle_distance_mm':distance})
        else:
            line=LineString([xy(t.GetStart()),xy(t.GetEnd())]);clearance=line.distance(obs[t.GetLayer()])-p.ToMM(t.GetWidth())/2
            assert clearance>=.128-.000002,('Rework track conflicts with existing/new copper or hole',_key(t),clearance)
            rows.append({'type':'track','net':t.GetNetname(),'layer':board.GetLayerName(t.GetLayer()),'width_mm':p.ToMM(t.GetWidth()),'minimum_foreign_obstacle_clearance_mm':clearance})
    fps={f.GetReference():f for f in board.GetFootprints()};moved={q['ref'] for q in data['footprint_moves']}
    for ref in moved:
        f=fps[ref];court=_court(f)
        if court is not None:
            for other in board.GetFootprints():
                if other.GetReference()==ref or other.GetLayer()!=f.GetLayer():continue
                othercourt=_court(other)
                assert othercourt is None or court.intersection(othercourt).area<=1e-9,('Moved capacitor courtyard overlap',ref,other.GetReference())
        for d in f.Pads():
            shape=pad_geometry(d);obs=support.obstacles(d.GetNetname().rsplit('/',1)[-1])[pad_layer(d)]
            assert shape.distance(obs)>=.127-.000002,('Moved capacitor copper or hole conflict',ref,d.GetNumber(),shape.distance(obs))
    return rows


def audit(board):
    data=_data();fps=_check_parts(board,data);keys={_key(t) for t in board.GetTracks()}
    present=all(tuple(q['geometry']) in keys for q in data['add']);retired=all(tuple(q['geometry']) not in keys for q in data['remove']);position=all(_position_matches(fps[q['ref']],q,'new') for q in data['footprint_moves'])
    return {'static_geometry_present':present,'retired_geometry_absent':retired,'target_placements':position,'pass':present and retired and position,'known_pending_ground_pads':data['known_pending_ground_pads'],'scope':'Static local rework only; call native refill/DRC and full topology audits after integration.'}


def prepare(board):
    data=_data();fps=_check_parts(board,data);oldmap={t.m_Uuid.AsString():_key(t) for t in board.GetTracks()};pad_before=_pads(board);oldpositions={r:(f.GetPosition(),f.GetOrientationDegrees()) for r,f in fps.items() if r in {q['ref'] for q in data['footprint_moves']}}
    oldkeys={v for v in oldmap.values()};newkeys={tuple(q['geometry']) for q in data['add']};removedkeys={tuple(q['geometry']) for q in data['remove']}
    if newkeys.issubset(oldkeys) and not removedkeys.intersection(oldkeys) and all(_position_matches(fps[q['ref']],q,'new') for q in data['footprint_moves']):
        physical=_validate_geometry(board,data)
        return {'status':'ALREADY_APPLIED','managed_pads':managed_pads(),'audit':audit(board),'physical_precheck':physical},[]
    assert all(_position_matches(fps[q['ref']],q,'old') for q in data['footprint_moves']), 'Not the reviewed old placement or a complete idempotent result'
    retired=[]
    for row in data['remove']:
        k=tuple(row['geometry']);matches=[t for t in board.GetTracks() if _key(t)==k]
        assert len(matches)==1,('Reviewed removal net/layer/width/endpoints changed',k,len(matches));retired.append(matches[0])
    assert not newkeys.intersection(oldkeys),'Partial application/new geometry already present; inspect caller integration'
    oldg=next(d for d in fps['C64'].Pads() if d.GetNumber()=='2');ground_shape=pad_geometry(oldg)
    for existing in board.GetTracks():
        if existing.GetNetname()!='GND' or not existing.IsOnLayer(p.B_Cu):continue
        if existing.Type()==p.PCB_VIA_T:
            v=p.Cast_to_PCB_VIA(existing);shape=Point(*xy(v.GetPosition())).buffer(p.ToMM(v.GetWidth(p.B_Cu))/2)
        else:shape=LineString([xy(existing.GetStart()),xy(existing.GetEnd())]).buffer(p.ToMM(existing.GetWidth())/2)
        assert shape.distance(ground_shape)>.000002, 'C64 old GND pad already has a route; coordinate that ground delta before rotating'
    added=[]
    try:
        for t in retired:board.Remove(t)
        for q in data['footprint_moves']:
            f=fps[q['ref']];f.SetPosition(pos(q['new_position_mm']));f.SetOrientationDegrees(q['new_angle_deg'])
        for q in data['add']:added.append(_new_item(board,tuple(q['geometry'])))
        physical=_validate_geometry(board,data)
        after={t.m_Uuid.AsString():_key(t) for t in board.GetTracks()};allowed={t.m_Uuid.AsString() for t in retired}
        assert all(after.get(k)==v for k,v in oldmap.items() if k not in allowed)
        assert sorted((r,n,net) for r,n,net,*_ in pad_before)==sorted((r,n,net) for r,n,net,*_ in _pads(board)), 'Pad net names changed'
        result=audit(board);assert result['pass']
    except Exception:
        for t in added:board.Remove(t)
        for ref,(q,angle) in oldpositions.items():fps[ref].SetPosition(q);fps[ref].SetOrientationDegrees(angle)
        for t in retired:board.Add(t)
        assert {t.m_Uuid.AsString():_key(t) for t in board.GetTracks()}==oldmap and _pads(board)==pad_before, 'Rollback failed: caller must discard this board'
        raise
    return {'status':'APPLIED_NEEDS_NATIVE_INTEGRATION_CHECKS','reviewed_baseline_sha256':data['baseline_sha256'],'reviewed_candidate_sha256':data['reviewed_candidate_sha256'],'removed_geometry':[q['geometry'] for q in data['remove']],'added_copper_count':len(added),'managed_pads':managed_pads(),'physical_precheck':physical,'audit':result,'must_revalidate':['Native zone refill and all-severity DRC including silk/net ties','Complete pad net parity','All eight Kelvin and sixteen local SENSE/CT paths','CORE/IO actual filled-island supply connectivity','HS/USB ground reference geometry','C42/C59 GND completion and parallel ground/rail deltas']},retired
