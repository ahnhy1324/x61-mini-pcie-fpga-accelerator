"""Replay reviewed local GND repairs on a memory board, without file I/O.

prepare(board) preflights the whole necessary plan before adding copper.
audit(board, report) checks saved filled-region connectivity after the caller's
refill/save/reload. Importing this module does not load or modify a PCB.
"""
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import math
import pcbnew as p
from route_card_support import Support, pad_layer, xy
from audit_card_environment import copper, polyset
from pcb_drill_geometry import has_drilled_hole
from shapely import union_all
from shapely.geometry import Point, LineString, box
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / 'docs/data/card-ground-routes-98f.json'
TOL = .000002  # 2 nm numerical tolerance, not a manufacturing tolerance.
CONTACT_AREA = .00001  # mm²: exclude mere tangent contact with a plane.
REFERENCES = (p.In1_Cu, p.In4_Cu)


def _require(condition, message, detail=None):
    if not condition:
        raise ValueError(f'Ground repair: {message}' + (f': {detail}' if detail is not None else ''))


def _key(item):
    if item.Type() == p.PCB_VIA_T:
        v = p.Cast_to_PCB_VIA(item)
        q = v.GetPosition()
        return ('via', v.GetNetname(), q.x, q.y, v.GetWidth(p.F_Cu),
                v.GetDrillValue(), v.TopLayer(), v.BottomLayer())
    a, z = item.GetStart(), item.GetEnd()
    return ('track', item.GetNetname(), item.GetLayer(), item.GetWidth(),
            tuple(sorted(((a.x, a.y), (z.x, z.y)))))


def _object(board, entry):
    if entry['kind'] == 'via':
        item = p.PCB_VIA(board)
        item.SetPosition(p.VECTOR2I(entry['x_nm'], entry['y_nm']))
        item.SetWidth(entry['diameter_nm'])
        item.SetDrill(entry['drill_nm'])
        item.SetViaType(p.VIATYPE_THROUGH)
        item.SetLayerPair(entry['top'], entry['bottom'])
    else:
        _require(entry['kind'] == 'track', 'unknown plan object', entry)
        item = p.PCB_TRACK(board)
        item.SetStart(p.VECTOR2I(*entry['start_nm']))
        item.SetEnd(p.VECTOR2I(*entry['end_nm']))
        item.SetLayer(entry['layer'])
        item.SetWidth(entry['width_nm'])
    item.SetNet(board.FindNet('GND'))
    return item


def _hole(item):
    if item.Type() == p.PCB_VIA_T:
        v = p.Cast_to_PCB_VIA(item)
        return Point(*xy(v.GetPosition())).buffer(p.ToMM(v.GetDrillValue()) / 2, quad_segs=64)
    if item.Type() == p.PCB_PAD_T and has_drilled_hole(item):
        polygon = p.SHAPE_POLY_SET()
        item.TransformHoleToPolygon(polygon, 0, p.FromMM(.0005), p.ERROR_OUTSIDE)
        return polyset(polygon)
    return None


def _conductor(item, layer):
    if item.Type() == p.PCB_VIA_T:
        v = p.Cast_to_PCB_VIA(item)
        outer = Point(*xy(v.GetPosition())).buffer(p.ToMM(v.GetWidth(layer)) / 2, quad_segs=64)
    else:
        outer = copper(item, layer)
    hole = _hole(item)
    return outer if hole is None else outer.difference(hole)


def _connectivity(board, extra=()):
    """Native old-copper adjacency plus physical hypothetical additions/planes."""
    # KiCad BuildConnectivity can propagate a pad net onto an existing track.
    # Never let a short in an incoming candidate silently become a GND route.
    original_nets = [(item, item.GetNetCode()) for item in board.GetTracks()]
    changed = []
    try:
        board.BuildConnectivity()
    finally:
        for item, net in original_nets:
            if item.GetNetCode() != net:
                changed.append(item.m_Uuid.AsString())
                item.SetNetCode(net)
    _require(not changed, 'native connectivity would reassign existing copper nets; restored and rejected', changed)
    native = board.GetConnectivity()
    pads = {q.m_Uuid.AsString(): q for f in board.GetFootprints()
            for q in f.Pads() if q.GetNetname() == 'GND'}
    objects = dict(pads)
    objects.update({t.m_Uuid.AsString(): t for t in board.GetTracks() if t.GetNetname() == 'GND'})
    old = set(objects)
    objects.update({f'PROPOSED:{i}': t for i, t in enumerate(extra)})
    parent = {key: key for key in objects}

    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[b] = a

    for key in old:
        item = objects[key]
        for neighbor in [*native.GetConnectedTracks(item), *native.GetConnectedPads(item)]:
            uid = neighbor.m_Uuid.AsString()
            if uid in objects:
                join(key, uid)
    layers = [l for l in board.GetEnabledLayers().Seq() if p.IsCopperLayer(l)]
    shapes = {(key, layer): _conductor(item, layer)
              for key, item in objects.items() for layer in layers if item.IsOnLayer(layer)}
    # Proposed objects are deliberately NOT attached to the native board yet.
    # A spatial index joins them to existing/new conductors on each actual layer.
    if extra:
        for layer in layers:
            keys = [key for key in objects if (key, layer) in shapes]
            geometry = [shapes[key, layer] for key in keys]
            tree = STRtree(geometry)
            for key in objects.keys() - old:
                if (key, layer) not in shapes:
                    continue
                for index in tree.query(shapes[key, layer], predicate='intersects'):
                    join(key, keys[int(index)])
    regions = {}
    for zone in board.Zones():
        if zone.GetNetname() != 'GND' or zone.GetIsRuleArea():
            continue
        for layer in zone.GetLayerSet().Seq():
            if not zone.HasFilledPolysForLayer(layer):
                continue
            geometry = polyset(zone.GetFilledPolysList(layer))
            polygons = [geometry] if geometry.geom_type == 'Polygon' else list(geometry.geoms)
            for index, polygon in enumerate(polygons):
                key = f'PLANE:{zone.m_Uuid.AsString()}:{layer}:{index}'
                parent[key] = key
                regions[key] = {'layer': board.GetLayerName(layer), 'area_mm2': polygon.area}
                for uid in objects:
                    shape = shapes.get((uid, layer))
                    if shape is not None and shape.intersection(polygon).area > CONTACT_AREA:
                        join(key, uid)
    _require(regions, 'no saved GND filled polygons; refill the input board first')
    groups = defaultdict(lambda: {'pads': [], 'regions': [], 'plane_area_mm2': 0})
    for key, pad in pads.items():
        groups[find(key)]['pads'].append((pad.GetParentFootprint().GetReference(), pad.GetNumber()))
    for key, region in regions.items():
        group = groups[find(key)]
        group['regions'].append(region)
        group['plane_area_mm2'] += region['area_mm2']
    main_key = max(groups, key=lambda key: groups[key]['plane_area_mm2'])
    main = groups[main_key]
    reference_names = {board.GetLayerName(l) for l in REFERENCES}
    _require(reference_names <= {r['layer'] for r in main['regions']},
             'the main ground component must join both existing reference planes', main['regions'])
    return {'connected': set(main['pads']), 'ground_pad_count': len(pads),
            'main_plane_connected_pads': len(main['pads']),
            'isolated_pad_count': len(pads) - len(main['pads']),
            'isolated_pad_groups': [g['pads'] for k, g in groups.items() if k != main_key and g['pads']],
            'main_reference_regions': main['regions'], 'positive_plane_contact_threshold_mm2': CONTACT_AREA}


def _preflight_geometry(board, proposed):
    router = Support(board)
    # Only the two reviewed J1 off-pad vias use this small contact escape window.
    via_region = router.region.union(box(100.7, 116.3, 129.3, 117.8))
    obstacles = router.obstacles('GND')
    outline = p.SHAPE_POLY_SET()
    _require(board.GetBoardPolygonOutlines(outline), 'invalid board outline')
    inside = polyset(outline).buffer(-.5)
    planes = {layer: union_all([polyset(z.GetFilledPolysList(layer)) for z in board.Zones()
                               if z.GetNetname() == 'GND' and not z.GetIsRuleArea() and z.IsOnLayer(layer)])
              for layer in REFERENCES}
    all_items = [*board.GetPads(), *board.GetTracks()]
    holes = [(item, _hole(item)) for item in all_items]
    holes = [(item, shape) for item, shape in holes if shape is not None]
    foreign_holes = union_all([shape for item, shape in holes if item.GetNetname() != 'GND'])
    # Via drilling must clear foreign copper on EVERY copper layer, not only
    # those enabled for signal routing. Footprint net-tie primitives count too.
    foreign = [shape for nets, layer, shape in router.footprint_copper if 'GND' not in nets]
    for item in all_items:
        if item.GetNetname() == 'GND':
            continue
        for layer in board.GetEnabledLayers().Seq():
            if p.IsCopperLayer(layer) and item.IsOnLayer(layer):
                foreign.append(copper(item, layer))
    for zone in board.Zones():
        if zone.GetNetname() == 'GND' or zone.GetIsRuleArea():
            continue
        for layer in zone.GetLayerSet().Seq():
            if zone.HasFilledPolysForLayer(layer):
                foreign.append(polyset(zone.GetFilledPolysList(layer)))
    foreign = union_all(foreign)
    new_holes = []
    for item in proposed:
        if item.Type() != p.PCB_VIA_T:
            path = LineString([xy(item.GetStart()), xy(item.GetEnd())])
            radius = p.ToMM(item.GetWidth()) / 2
            _require(path.distance(obstacles[item.GetLayer()]) >= .128 + radius - TOL,
                     'reviewed track blocked by foreign copper', _key(item))
            _require(foreign_holes.is_empty or path.distance(foreign_holes) >= .255 + radius - TOL,
                     'reviewed track blocked by a foreign drilled hole', _key(item))
            _require(inside.covers(path.buffer(radius)), 'track violates 0.5 mm edge margin', _key(item))
            continue
        v = p.Cast_to_PCB_VIA(item)
        center = Point(*xy(v.GetPosition()))
        radius, drill_radius = p.ToMM(v.GetWidth(p.F_Cu)) / 2, p.ToMM(v.GetDrillValue()) / 2
        _require(center.distance(foreign) >= max(radius + .128, drill_radius + .255) - TOL,
                 'reviewed via blocked by foreign copper', xy(v.GetPosition()))
        for old, hole in holes:
            # audit() reconstructs planned vias that already exist on the PCB.
            if old.Type() == p.PCB_VIA_T and _key(old) == _key(v):
                continue
            gap = max(drill_radius + .255, radius + .255 if old.GetNetname() != 'GND' else 0)
            _require(center.distance(hole) >= gap - TOL, 'reviewed via/drill conflict', xy(v.GetPosition()))
        _require(via_region.covers(center.buffer(radius)) and inside.covers(center.buffer(radius)),
                 'reviewed via outside allowed region', xy(v.GetPosition()))
        ring = _conductor(v, p.F_Cu)
        _require(all(ring.intersection(g).area > CONTACT_AREA for g in planes.values()),
                 'new via lacks positive contact with both saved GND planes', xy(v.GetPosition()))
        hole = _hole(v)
        _require(all(hole.distance(old) >= .255 - TOL for old in new_holes), 'new ground drill pair conflict')
        new_holes.append(hole)


def prepare(board):
    """Add necessary, preflighted GND groups. No output file is written."""
    raw = PLAN.read_bytes()
    plan = json.loads(raw)
    _require(plan['schema_version'] == 1 and plan['source_net'] == 'GND', 'unsupported plan')
    _require(board.FindNet('GND') is not None, 'GND net missing')
    before = _connectivity(board)
    pads = {(f.GetReference(), d.GetNumber()): d for f in board.GetFootprints() for d in f.Pads()}
    targets = {(ref, pin): (at, face) for ref, pin, at, face in plan['targets']}
    active, skipped = [], []
    for group in plan['groups']:
        keys = [tuple(key) for key in group['targets']]
        for key in keys:
            _require(key in pads and pads[key].GetNetname() == 'GND', 'target missing or no longer GND', key)
        if all(key in before['connected'] for key in keys):
            skipped.append(group['id'])
        else:
            for key in keys:
                at, face = targets[key]
                _require(math.dist(xy(pads[key].GetPosition()), at) < TOL and
                         board.GetLayerName(pad_layer(pads[key])) == face,
                         'needed reviewed group target position/face changed', key)
            active.append(group)
    indices = sorted({i for group in active for i in group['object_indices']})
    existing = {_key(t) for t in board.GetTracks()}
    pending, duplicates = [], 0
    for index in indices:
        item = _object(board, plan['objects'][index])
        if _key(item) in existing:
            duplicates += 1
        else:
            pending.append(item)
    _preflight_geometry(board, pending)
    predicted = _connectivity(board, pending) if pending else before
    missing = sorted(set(targets) - predicted['connected'])
    _require(not missing, 'reviewed routes no longer reach the main GND planes; no copper added', missing)
    # Every possible rejection above happens before the first board.Add().
    for item in pending:
        board.Add(item)
    return {'status': 'GND_REPAIR_PREFLIGHT_PASSED', 'plan': str(PLAN.relative_to(ROOT)),
            'plan_sha256': hashlib.sha256(raw).hexdigest(), 'baseline_sha256': plan['baseline_sha256'],
            'target_pads': [list(key) for key in targets], 'active_groups': [g['id'] for g in active],
            'applied_object_indices': indices,
            'skipped_plane_connected_groups': skipped, 'duplicate_objects_skipped': duplicates,
            'new_tracks': sum(t.Type() != p.PCB_VIA_T for t in pending),
            'new_vias': sum(t.Type() == p.PCB_VIA_T for t in pending), 'new_plane_objects': 0,
            'ground_connected_before': before['main_plane_connected_pads'],
            'ground_connected_predicted': predicted['main_plane_connected_pads'],
            'ground_pad_count': before['ground_pad_count'],
            'required_followup': 'Refill/save/reload, audit(board, report), native all-severity DRC and protected-circuit audits.'}


def audit(board, report):
    """Read-only geometry/topology audit using the caller's saved plane fill."""
    raw = PLAN.read_bytes()
    _require(hashlib.sha256(raw).hexdigest() == report['plan_sha256'], 'reviewed plan changed since prepare')
    plan = json.loads(raw)
    reviewed = [_object(board, plan['objects'][i]) for i in report['applied_object_indices']]
    _preflight_geometry(board, reviewed)
    actual_keys = {_key(t) for t in board.GetTracks()}
    actual_shapes = {}
    for layer in {t.GetLayer() for t in reviewed if t.Type() != p.PCB_VIA_T}:
        actual_shapes[layer] = union_all([copper(item, layer) for item in [*board.GetPads(), *board.GetTracks()]
                                          if item.GetNetname() == 'GND' and item.IsOnLayer(layer)])
    for item in reviewed:
        if item.Type() == p.PCB_VIA_T:
            _require(_key(item) in actual_keys, 'reviewed via removed or changed', _key(item))
        else:
            # Native junction splitting is allowed; the entire reviewed copper
            # envelope must remain covered by actual same-layer GND copper.
            missing_area = copper(item, item.GetLayer()).difference(actual_shapes[item.GetLayer()].buffer(TOL)).area
            _require(missing_area < 1e-8, 'reviewed track copper removed or narrowed', _key(item))
    result = _connectivity(board)
    missing = sorted({tuple(key) for key in report['target_pads']} - result['connected'])
    _require(not missing, 'repaired target has no main-plane connection', missing)
    result.pop('connected')
    result.update({'status': 'PASS', 'pass': True,
                   'all_ground_pads_connected': result['isolated_pad_count'] == 0,
                   'reviewed_target_pads_connected': len(report['target_pads']),
                   'reviewed_copper_coverage_and_clearance_pass': True,
                   'method': 'Native same-net conductor adjacency and positive physical contact with saved GND polygon regions; hypothetical additions are joined geometrically before board mutation.',
                   'limitation': 'Continuity topology only; not ground impedance, DC plane-drop, inductance or EMC validation.'})
    return result
