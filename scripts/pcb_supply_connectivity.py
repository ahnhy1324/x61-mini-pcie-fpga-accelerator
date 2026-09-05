"""Read-only source-to-load connectivity through saved KiCad copper/fill.

audit(board, net, (reference, pin)) selects the connected component containing
the specified supply output, never the largest filled island. Import performs
no PCB/file I/O. No fill, save, route, or cross-net component transfer occurs.
Native BuildConnectivity may propagate a net across a short: every existing
track/pad/zone assignment is restored before such an input is rejected.
"""
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
import sys
import pcbnew as p

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/routing-deps'))
from shapely.geometry import Point
from shapely.strtree import STRtree
from audit_card_environment import copper, polyset
from pcb_drill_geometry import has_drilled_hole

SOURCES = {'CORE_1V1': ('L2', '2'), 'IO_1V8': ('L1', '2')}
CONDUCTOR_CONTACT_AREA_MM2 = 1e-8
PLANE_CONTACT_AREA_MM2 = 1e-5
POLYGON_ERROR_MM = .0005


@contextmanager
def _native_read_only(board):
    """Restore and reject native net propagation, including exceptional exits."""
    objects = list(board.GetTracks()) + list(board.GetPads()) + list(board.Zones())
    original = [(item, item.GetNetCode(), item.GetNetname()) for item in objects]
    try:
        board.BuildConnectivity()
        changed = [item.m_Uuid.AsString() for item, code, name in original
                   if (item.GetNetCode(), item.GetNetname()) != (code, name)]
        if changed:
            raise ValueError('Supply connectivity: native net propagation; '
                             'original assignments restored, candidate rejected: '
                             + ', '.join(changed))
        yield board.GetConnectivity()
    finally:
        changed = []
        for item, code, name in original:
            if (item.GetNetCode(), item.GetNetname()) != (code, name):
                changed.append(item.m_Uuid.AsString())
                item.SetNetCode(code)
        if changed:
            # Do not leave reassigned copper in the caller's in-memory board.
            # The native cache is not reused after a rejection.
            assert all((item.GetNetCode(), item.GetNetname()) == (code, name)
                       for item, code, name in original)
            raise ValueError('Supply connectivity: native net propagation; '
                             'original assignments restored, candidate rejected: '
                             + ', '.join(changed))


def _conductor(item, layer):
    """Positive physical copper; drilled interiors are never contacts."""
    if not item.IsOnLayer(layer):
        raise ValueError('Requested conductor outside actual layer/span')
    hole = None
    if item.Type() == p.PCB_VIA_T:
        via = p.Cast_to_PCB_VIA(item)
        at = via.GetPosition()
        center = Point(p.ToMM(at.x), p.ToMM(at.y))
        outer = center.buffer(p.ToMM(via.GetWidth(layer)) / 2, quad_segs=64)
        hole = center.buffer(p.ToMM(via.GetDrillValue()) / 2, quad_segs=64)
    else:
        # Native transform retains actual roundrect/custom pads and track arcs.
        outer = copper(item, layer)
        if item.Type() == p.PCB_PAD_T and has_drilled_hole(item):
            shape = p.SHAPE_POLY_SET()
            item.TransformHoleToPolygon(shape, 0, p.FromMM(POLYGON_ERROR_MM),
                                        p.ERROR_OUTSIDE)
            hole = polyset(shape)
    return outer if hole is None else outer.difference(hole)


def _audit(board, native, net, source, include_groups):
    source = (str(source[0]), str(source[1]))
    pads = {q.m_Uuid.AsString(): q for q in board.GetPads()
            if q.GetNetname() == net}
    sources = [uid for uid, q in pads.items()
               if (q.GetParentFootprint().GetReference(), q.GetNumber()) == source]
    if len(sources) != 1:
        raise ValueError(f'Supply connectivity: expected one {net} source pad '
                         f'{source}, found {len(sources)}')
    objects = dict(pads)
    objects.update({q.m_Uuid.AsString(): q for q in board.GetTracks()
                    if q.GetNetname() == net})
    parent = {uid: uid for uid in objects}

    def find(uid):
        while parent[uid] != uid:
            parent[uid] = parent[parent[uid]]
            uid = parent[uid]
        return uid

    def join(a, z):
        a, z = find(a), find(z)
        if a != z:
            parent[z] = a

    edge_counts = defaultdict(int)
    for uid, item in objects.items():
        for other in [*native.GetConnectedTracks(item),
                      *native.GetConnectedPads(item)]:
            other_id = other.m_Uuid.AsString()
            if other_id in objects and uid < other_id:
                join(uid, other_id)
                edge_counts['native_same_net_object_pairs'] += 1

    layers = [l for l in board.GetEnabledLayers().Seq() if p.IsCopperLayer(l)]
    by_layer = defaultdict(list)
    via_spans = []
    for uid, item in objects.items():
        actual_layers = [l for l in layers if item.IsOnLayer(l)]
        for layer in actual_layers:
            shape = _conductor(item, layer)
            if not shape.is_empty:
                by_layer[layer].append((uid, shape, False))
        if item.Type() == p.PCB_VIA_T:
            via = p.Cast_to_PCB_VIA(item)
            via_spans.append({'uuid': uid,
                              'top': board.GetLayerName(via.TopLayer()),
                              'bottom': board.GetLayerName(via.BottomLayer()),
                              'copper_layers': [board.GetLayerName(l)
                                                for l in actual_layers]})

    regions = {}
    unfilled = []
    for zone in board.Zones():
        if zone.GetNetname() != net or zone.GetIsRuleArea():
            continue
        for layer in layers:
            if not zone.IsOnLayer(layer):
                continue
            if not zone.HasFilledPolysForLayer(layer):
                unfilled.append({'zone_uuid': zone.m_Uuid.AsString(),
                                 'layer': board.GetLayerName(layer)})
                continue
            geom = polyset(zone.GetFilledPolysList(layer))
            polygons = ([geom] if geom.geom_type == 'Polygon'
                        else list(geom.geoms))
            for index, polygon in enumerate(polygons):
                if polygon.is_empty:
                    continue
                uid = f'PLANE:{zone.m_Uuid.AsString()}:{layer}:{index}'
                parent[uid] = uid
                regions[uid] = {'layer': board.GetLayerName(layer),
                                'index': index, 'area_mm2': polygon.area,
                                'bounds_mm': list(polygon.bounds)}
                by_layer[layer].append((uid, polygon, True))
    if unfilled:
        raise ValueError('Supply connectivity: no saved fill for net zone/layer; '
                         'caller must refill/save/reload before audit: ' + str(unfilled))

    # One distinct node per saved plane island and layer. Touching/overlapping
    # same-layer zone islands may join; separate layers join only through real
    # plated pads/vias or native copper adjacency, never equal net names alone.
    for layer, rows in by_layer.items():
        geometry = [row[1] for row in rows]
        tree = STRtree(geometry)
        for i, (uid, shape, is_plane) in enumerate(rows):
            for j in tree.query(shape, predicate='intersects'):
                j = int(j)
                if j <= i:
                    continue
                other_id, other_shape, other_plane = rows[j]
                area = shape.intersection(other_shape).area
                plane_contact = is_plane or other_plane
                minimum = (PLANE_CONTACT_AREA_MM2 if plane_contact
                           else CONDUCTOR_CONTACT_AREA_MM2)
                if area > minimum:
                    join(uid, other_id)
                    edge_counts['positive_plane_contact_pairs' if plane_contact
                                else 'positive_conductor_contact_pairs'] += 1

    source_root = find(sources[0])
    groups = defaultdict(lambda: {'pads': [], 'pad_objects': [], 'regions': [],
                                  'objects': [], 'plane_area_mm2': 0.})
    for uid, pad in pads.items():
        group = groups[find(uid)]
        label = (pad.GetParentFootprint().GetReference(), pad.GetNumber())
        group['pads'].append(label)
        group['pad_objects'].append({'ref': label[0], 'pin': label[1], 'uuid': uid})
    for uid, region in regions.items():
        group = groups[find(uid)]
        group['regions'].append({'key': uid, **region})
        group['plane_area_mm2'] += region['area_mm2']
    for uid in objects:
        if uid not in pads:
            groups[find(uid)]['objects'].append(uid)
    for root, group in groups.items():
        group['source_connected'] = root == source_root
        group['pads'].sort()
        group['pad_objects'].sort(key=lambda q: (q['ref'], q['pin'], q['uuid']))
        group['objects'].sort()
        group['regions'].sort(key=lambda q: q['key'])
    reached = groups[source_root]
    disconnected = sorted(q for root, group in groups.items() if root != source_root
                          for q in group['pads'])
    disconnected_objects = sorted(
        (q for root, group in groups.items() if root != source_root
         for q in group['pad_objects']), key=lambda q: (q['ref'], q['pin'], q['uuid']))
    result = {'net': net, 'source_pad': source, 'source_pad_uuid': sources[0],
              'total_pads': len(pads),
              'source_connected_pad_count': len(reached['pads']),
              'source_connected_pads': reached['pads'],
              'source_connected_pad_objects': reached['pad_objects'],
              'disconnected_pads': disconnected,
              'disconnected_pad_objects': disconnected_objects,
              'pass': not disconnected,
              'source_connected_regions': reached['regions'],
              'source_connected_plane_area_mm2': reached['plane_area_mm2'],
              'connected_component_count': len(groups),
              'via_spans': sorted(via_spans, key=lambda q: q['uuid']),
              'edge_counts': dict(edge_counts),
              'native_net_assignments_unchanged': True,
              'method': ('Native same-net adjacency + positive actual same-layer '
                         'pad/track/via copper overlap + saved filled-island contact. '
                         'Component selected from regulator source pad; no '
                         'largest-region assumption or cross-net transfer.'),
              'contact_thresholds_mm2': {'conductor': CONDUCTOR_CONTACT_AREA_MM2,
                                         'plane': PLANE_CONTACT_AREA_MM2},
              'scope': ('Saved-fill topological DC connectivity only. No refill, '
                        'IR/current capacity/noise/reference-plane guarantee. '
                        'Repeated pad numbers remain separate UUID objects.')}
    if include_groups:
        result['groups'] = sorted(groups.values(),
                                  key=lambda q: (-q['plane_area_mm2'], q['pads']))
    return result


def audit(board, net, source, *, include_groups=True):
    """Return source-connected pad objects; restore/reject native net changes."""
    with _native_read_only(board) as native:
        return _audit(board, native, str(net), source, include_groups)


def audit_supplies(board, sources=None, *, include_groups=True):
    """Audit named supply outputs with one guarded native connectivity build."""
    if sources is None:
        sources = SOURCES
    with _native_read_only(board) as native:
        return {net: _audit(board, native, net, source, include_groups)
                for net, source in sources.items()}
