"""Expose native vertices at connected fixed-copper branch points for DSN.

split_junctions() only mutates the supplied in-memory board. Coordinates are
integer KiCad nanometres. Each replacement partitions an existing straight
segment exactly; layer, width, net and copied track properties stay intact.
"""
from collections import defaultdict
from fractions import Fraction
import pcbnew as p


def _xy(point):return (int(point.x),int(point.y))
def _cross(a,b):return a[0]*b[1]-a[1]*b[0]
def _sub(a,b):return (a[0]-b[0],a[1]-b[1])
def _inside(point,a,z):
    return (point!=a and point!=z and _cross(_sub(point,a),_sub(z,a))==0 and
            min(a[0],z[0])<=point[0]<=max(a[0],z[0]) and
            min(a[1],z[1])<=point[1]<=max(a[1],z[1]))


def _crossing(a,z,b,w):
    """Exact non-parallel segment intersection; endpoints are permitted."""
    if (max(a[0],z[0])<min(b[0],w[0]) or max(b[0],w[0])<min(a[0],z[0]) or
        max(a[1],z[1])<min(b[1],w[1]) or max(b[1],w[1])<min(a[1],z[1])):return None
    v,u=_sub(z,a),_sub(w,b);den=_cross(v,u)
    if not den:return None # Collinear overlap is handled by endpoint nodes.
    t=Fraction(_cross(_sub(b,a),u),den);s=Fraction(_cross(_sub(b,a),v),den)
    if not(0<=t<=1 and 0<=s<=1):return None
    return (a[0]+t*v[0],a[1]+t*v[1])


def split_junctions(board):
    tracks=list(board.GetTracks())
    if any(isinstance(t,p.PCB_ARC) for t in tracks):
        raise ValueError('Native junction splitting requires the reviewed straight-segment A3 routes; arc copper was not changed')
    segments=[t for t in tracks if not isinstance(t,p.PCB_VIA)]
    groups=defaultdict(list);nodes=defaultdict(lambda:defaultdict(set))
    for t in segments:
        key=(t.GetNetCode(),t.GetLayer());groups[key].append(t)
        for q in (_xy(t.GetStart()),_xy(t.GetEnd())):nodes[key][q].add('track_endpoint')
    by_net=defaultdict(list)
    for key in groups:by_net[key[0]].append(key)
    for t in tracks:
        if not isinstance(t,p.PCB_VIA):continue
        for key in by_net.get(t.GetNetCode(),[]):
            if t.IsOnLayer(key[1]):nodes[key][_xy(t.GetPosition())].add('via_center')
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            if not pad.GetNumber() or pad.GetNetCode()<=0:continue
            for key in by_net.get(pad.GetNetCode(),[]):
                if pad.IsOnLayer(key[1]):nodes[key][_xy(pad.GetPosition())].add('pad_center')
    fractional=[]
    for key,items in groups.items():
        if key[0]<=0:continue
        for i,t in enumerate(items):
            a,z=_xy(t.GetStart()),_xy(t.GetEnd())
            for other in items[i+1:]:
                q=_crossing(a,z,_xy(other.GetStart()),_xy(other.GetEnd()))
                if q is None:continue
                if any(c.denominator!=1 for c in q):
                    fractional.append({'net':t.GetNetname(),'layer':board.GetLayerName(key[1]),
                                       'point_nm':[str(c) for c in q],
                                       'approximate_point_mm':[float(c)/1e6 for c in q],
                                       'tracks':[t.m_Uuid.AsString(),other.m_Uuid.AsString()]})
                else:nodes[key][tuple(int(c) for c in q)].add('track_crossing')
    # A non-integer intersection is already physically connected copper, but
    # cannot be a native vertex without rounding/changing the original lines.
    # Preserve it and report the exact rational coordinate; never snap copper.
    plans=[]
    for key,items in groups.items():
        if key[0]<=0:continue
        for t in items:
            a,z=_xy(t.GetStart()),_xy(t.GetEnd())
            split=[q for q in nodes[key] if _inside(q,a,z)]
            if not split:continue
            split.sort(key=lambda q:(q[0]-a[0])*(z[0]-a[0])+(q[1]-a[1])*(z[1]-a[1]))
            plans.append((t,[a,*split,z],{q:sorted(nodes[key][q]) for q in split}))
    # Do not call RecalculateRatsnest here. KiCad can propagate/rename nets
    # across shorted unanchored copper during that operation. This helper
    # must preserve even an invalid different-net fixture for later DRC.
    report={'tracks_before':len(segments),'vias_unchanged':len(tracks)-len(segments),
            'split_original_tracks':len(plans),'added_segments':sum(len(chain)-2 for _,chain,_ in plans),
            'non_native_crossings_preserved':fractional,
            'coordinate_unit':'KiCad integer nanometres','splits':[]}
    for original,chain,reasons in plans:
        a,z=_xy(original.GetStart()),_xy(original.GetEnd())
        assert chain[0]==a and chain[-1]==z
        assert all(_inside(q,a,z) for q in chain[1:-1])
        old_meta=(original.GetNetCode(),original.GetLayer(),original.GetWidth(),original.IsLocked(),original.GetFlags())
        for start,end in zip(chain,chain[1:]):
            # Installed KiCad 9 PCB_TRACK.Duplicate() copies track settings
            # and creates a fresh UUID. Endpoints are the only edits.
            child=original.Duplicate()
            assert isinstance(child,p.PCB_TRACK) and child.m_Uuid!=original.m_Uuid
            child.SetStart(p.VECTOR2I(*start));child.SetEnd(p.VECTOR2I(*end))
            assert (child.GetNetCode(),child.GetLayer(),child.GetWidth(),child.IsLocked(),child.GetFlags())==old_meta
            board.Add(child)
        report['splits'].append({'source_uuid':original.m_Uuid.AsString(),'net':original.GetNetname(),
            'layer':board.GetLayerName(original.GetLayer()),'width_nm':original.GetWidth(),
            'original_start_nm':a,'original_end_nm':z,
            'vertices':[{'xy_nm':q,'reason':reasons[q]} for q in chain[1:-1]],'replacement_segments':len(chain)-1})
        board.Remove(original)
    report['tracks_after']=len(board.GetTracks())-report['vias_unchanged']
    assert report['tracks_after']==report['tracks_before']+report['added_segments']
    report['connectivity_basis']='Exact copper partition with identical nets; connectivity rebuild remains in the normal validation stage.'
    report['invariants']={'existing_endpoints_unchanged':True,'split_points_exactly_collinear':True,
                          'same_width_layer_net_and_flags':True,'continuous_ordered_partition':True,
                          'via_and_pad_geometry_unchanged':True,'no_rounding':True}
    return report
