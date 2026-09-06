"""Place USB supply bypasses at their IC pins before unrelated B-side parts.

Call arrange after fixed power/USB corridors and before BGA decoupling. The
returned refs are owned by this stage and must be excluded from generic
packing. ICs and their bypasses are placed atomically. No live PCB is saved.
Distances are terminal-centre lower bounds, not routed loop-inductance claims.
"""
import math
import pcbnew as p


FT_LOCAL = (
    # Analogue pins have the fewest choices beside the fixed crystal corridor.
    ('C100', 'U11', '3', '1'), ('C101', 'U11', '8', '1'),
    ('C102', 'U11', '12', '1'), ('R46', 'U11', '5', '1'),
    ('C104', 'U11', '46', '1'), ('C95', 'U11', '40', '1'),
    ('C97', 'U11', '39', '1'), ('C99', 'U11', '38', '1'),
    ('C98', 'U11', '37', '1'), ('C103', 'U11', '24', '1'),
    ('C106', 'U11', '34', '1'),
    ('FB20', 'C100', '1', '2'), ('FB21', 'C101', '1', '2'),
    ('C94', 'U11', '40', '1'), ('C96', 'U11', '39', '1'),
)

# ref, pin, capacitor terminal. U40 CT is a timing capacitor, not VDD bypass.
GROUPS = (
    ('U13', (107.25, 74.5, 180, 'F'), [('C90', '4', '1'), ('C91', '1', '1')]),
    ('U40', (123.7, 78.1, 180, 'B'), [('C93', '4', '1'), ('R43', '5', '2')]),
    ('U12', (123.3, 82.2, 180, 'B'), [('C92', '12', '1')]),
    ('U14', (106.3, 90.3, 180, 'B'), [('C105', '6', '1')]),
    ('U15', (122.0, 87.9, 180, 'B'), [('C110', '13', '1'), ('C111', '14', '1')]),
    ('U16', (125.3, 92.2, 180, 'B'), [('C112', '14', '1')]),
    ('U41', (126.8, 85.6, 180, 'B'), [('C109', '5', '1')]),
    ('U17', (123.0, 110.9, 90, 'F'), [('C113', '5', '1')]),
    ('U18', (106.6, 112.8, 90, 'F'), [('C114', '5', '1')]),
    ('U19', (114.5, 94.4, 180, 'B'), [('C115', '5', '1')]),
)

EXTRA_LOGIC = (
    ('U8', (105.5, 109.0, 180, 'B'), [('C21', '6', '1'), ('C152', '4', '1')]),
    ('U10', (104.5, 112.5, 180, 'B'), [('C84', '5', '1')]),
    ('U9', (107.5, 114.0, 180, 'B'), [('C85', '5', '1')]),
    ('U22', (114.0, 112.3, 180, 'B'), [('C150', '14', '1')]),
)


def references():
    return {row[0] for row in FT_LOCAL} | {
        r for ic, _, caps in GROUPS for r in [ic] + [q[0] for q in caps]}


def _xy(q):
    return (p.ToMM(q.x), p.ToMM(q.y))


def _set(f, x, y, angle, side):
    if f.GetLayer() != side:
        f.Flip(f.GetPosition(), False)
    f.SetOrientationDegrees(angle)
    f.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))


def _offsets(radius, step):
    n = int(math.ceil(radius / step))
    out = [(i*step, j*step) for i in range(-n, n+1)
           for j in range(-n, n+1) if (i*step)**2+(j*step)**2 <= radius**2]
    return sorted(out, key=lambda q: (q[0]*q[0]+q[1]*q[1], q[1], q[0]))


def _inside(r):
    return r[0] >= 100.5 and r[2] <= 129.5 and r[1] >= 70.5 and r[3] <= 116.4


class LocalPlacer:
    def __init__(self, board, parts, occupied, envelope, intersects, record, silk_safe=None):
        self.fps = {f.GetReference(): f for f in board.GetFootprints()}
        self.parts, self.occupied = parts, occupied
        self.envelope, self.intersects, self.record = envelope, intersects, record
        self.silk_safe = silk_safe or (lambda f: True)
        self.rows = []
        self.original = {r: [_xy(f.GetPosition())[0], _xy(f.GetPosition())[1],
                             f.GetOrientationDegrees(), 'B' if f.IsFlipped() else 'F']
                         for r, f in self.fps.items()}

    def pad(self, ref, pin):
        return next(a for a in self.fps[ref].Pads() if a.GetNumber() == str(pin))

    def terminals(self, ref, pin):
        a = self.pad(ref, pin)
        ground = [_xy(q.GetPosition()) for q in self.fps[ref].Pads()
                  if q.GetNumber() and q.GetNetname().rsplit('/', 1)[-1] == 'GND']
        return _xy(a.GetPosition()), ground

    def safe(self, f, trial):
        from place_card_monitors import _silk_mask_conflict
        if not self.silk_safe(f):
            return False
        return not any(_silk_mask_conflict(f, self.fps[r]) or
                       _silk_mask_conflict(self.fps[r], f) for _, r in trial)

    def locate(self, ref, target, pin, terminal='1', trial=(), radius=4.0):
        f = self.fps[ref]
        target_xy, grounds = self.terminals(target, pin)
        net = self.pad(target, pin).GetNetname()
        assert self.pad(ref, terminal).GetNetname() == net, (ref, target, pin, 'net mismatch')
        side = self.fps[target].GetLayer()
        variants = []
        for angle in (0, 90, 180, 270):
            _set(f, 0, 0, angle, side)
            ox, oy = _xy(self.pad(ref, terminal).GetPosition())
            gp = [_xy(q.GetPosition()) for q in f.Pads()
                  if q.GetNumber() and q.GetNetname().rsplit('/', 1)[-1] == 'GND']
            variants.append((angle, ox, oy, self.envelope(f), gp))
        best = None
        # Both lead lengths influence orientation. Supply distance remains the
        # primary criterion; ground distance breaks nearby otherwise equal fits.
        for dx, dy in _offsets(radius, .15):
            d = math.hypot(dx, dy)
            if best is not None and d > best[0] + .05:
                break
            for angle, ox, oy, local, gp in variants:
                x, y = target_xy[0]+dx-ox, target_xy[1]+dy-oy
                rect = (local[0]+x, local[1]+y, local[2]+x, local[3]+y)
                if not _inside(rect):
                    continue
                if any(self.intersects(rect, r) for r, _ in self.occupied[side] + list(trial)):
                    continue
                gd = min((math.dist((g[0]+x, g[1]+y), q) for g in gp for q in grounds), default=0)
                score = d + .16*gd
                if best is not None and score >= best[0]:
                    continue
                _set(f, x, y, angle, side)
                if not self.safe(f, trial):
                    continue
                best = (score, x, y, angle, side, rect, d, gd if gp and grounds else None)
        if best is None:
            return None
        _, x, y, angle, side, rect, d, gd = best
        _set(f, x, y, angle, side)
        return {'ref': ref, 'target': target, 'pin': str(pin), 'terminal': terminal,
                'net': net, 'position_mm': [round(x, 6), round(y, 6)],
                'angle_deg': angle, 'side': 'B' if side == p.B_Cu else 'F',
                'signal_terminal_xy_distance_mm': round(d, 6),
                'ground_terminal_xy_distance_mm': None if gd is None else round(gd, 6),
                'envelope': rect}

    def commit(self, rows):
        for row in rows:
            ref = row['ref']
            f = self.fps[ref]
            self.occupied[f.GetLayer()].append((self.envelope(f), ref))
            self.record(f, self.original[ref])
            self.rows.append(row)

    def group(self, ic, anchor, caps, search_radius=5):
        f = self.fps[ic]
        ax, ay, base_angle, side_name = anchor
        side = p.B_Cu if side_name == 'B' else p.F_Cu
        for dx, dy in _offsets(search_radius, .5):
            for angle in (base_angle, (base_angle+90) % 360, (base_angle+180) % 360, (base_angle+270) % 360):
                _set(f, ax+dx, ay+dy, angle, side)
                env = self.envelope(f)
                if not _inside(env) or any(self.intersects(env, r) for r, _ in self.occupied[side]):
                    continue
                if not self.silk_safe(f):
                    continue
                trial = [(env, ic)]
                rows = [{'ref': ic, 'position_mm': [ax+dx, ay+dy], 'angle_deg': angle,
                         'side': side_name, 'envelope': env, 'role': 'IC with local bypass group'}]
                for ref, pin, terminal in caps:
                    row = self.locate(ref, ic, pin, terminal, trial, 3.0)
                    if row is None:
                        break
                    trial.append((row['envelope'], ref))
                    rows.append(row)
                else:
                    self.commit(rows)
                    return
        raise RuntimeError(('No complete USB local group fits', ic))


def arrange(board, parts, occupied, envelope, intersects, record, silk_safe=None):
    place = LocalPlacer(board, parts, occupied, envelope, intersects, record, silk_safe)
    fixed = ('U11', 'D4', 'R44', 'R45', 'Y1', 'C107', 'C108')
    snapshots = {r: place.original[r] for r in fixed}
    for ref, target, pin, terminal in FT_LOCAL:
        row = place.locate(ref, target, pin, terminal, radius=5.0 if ref in ('C94', 'C96') else 4.5)
        if row is None:
            raise RuntimeError(('No local FT232H support location', ref, target, pin))
        place.commit([row])
    for ic, anchor, caps in GROUPS:
        place.group(ic, anchor, caps)
    for ref, before in snapshots.items():
        f = place.fps[ref]
        after = [*_xy(f.GetPosition()), f.GetOrientationDegrees(), 'B' if f.IsFlipped() else 'F']
        assert before == after, ('Fixed USB geometry changed', ref)
    assert {r['ref'] for r in place.rows} == references()
    return place.rows


def arrange_extra_logic(board, parts, occupied, envelope, intersects, record, silk_safe=None):
    """Optional later stage: U8/U9/U10/U22 keep their bypass with them.

    Run after the larger monitor groups and before the generic packer. Return
    refs must likewise be excluded from generic packing.
    """
    place = LocalPlacer(board, parts, occupied, envelope, intersects, record, silk_safe)
    for ic, anchor, caps in EXTRA_LOGIC:
        place.group(ic, anchor, caps, search_radius=15)
    return place.rows


def audit(board):
    """Read back pad distances and USB/oscillator copper-to-local-pad clearance.

    An unrouted board explicitly reports no USB copper check. Call prepare()
    from route_card_usb only on an in-memory clean staged board if desired.
    No maximum decoupling distance is invented from manufacturer guidelines.
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build/routing-deps'))
    from shapely.geometry import Polygon
    from shapely import union_all
    from route_card_usb import OWNED_NETS
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    def pad(ref, pin):
        return next(q for q in fps[ref].Pads() if q.GetNumber() == str(pin))
    def shape(item, layer):
        poly = p.SHAPE_POLY_SET()
        item.TransformShapeToPolygon(poly, layer, 0, p.FromMM(.001), p.ERROR_OUTSIDE)
        def points(chain):
            return [_xy(chain.CPoint(i)) for i in range(chain.PointCount())]
        return union_all([Polygon(points(poly.COutline(i)),
                                  [points(poly.CHole(i,j)) for j in range(poly.HoleCount(i))])
                          for i in range(poly.OutlineCount())])
    targets = list(FT_LOCAL)
    for ic, _, caps in GROUPS + EXTRA_LOGIC:
        targets.extend((ref, ic, pin, terminal) for ref, pin, terminal in caps)
    distances = []
    for ref, target, pin, terminal in targets:
        a, z = pad(ref, terminal), pad(target, pin)
        assert a.GetNetname() == z.GetNetname(), ('Local bypass net mismatch', ref, target, pin)
        ground_a = [q for q in fps[ref].Pads() if q.GetNumber() and q.GetNetname() == 'GND']
        ground_z = [q for q in fps[target].Pads() if q.GetNumber() and q.GetNetname() == 'GND']
        ground_distance = min((math.dist(_xy(q.GetPosition()), _xy(r.GetPosition()))
                               for q in ground_a for r in ground_z), default=None)
        distances.append({'ref': ref, 'target': target, 'pin': str(pin), 'terminal': str(terminal),
                          'same_side': fps[ref].GetLayer() == fps[target].GetLayer(),
                          'signal_terminal_xy_distance_mm': math.dist(_xy(a.GetPosition()), _xy(z.GetPosition())),
                          'ground_terminal_xy_distance_mm': ground_distance})
    refs = references() | {r for ic, _, caps in EXTRA_LOGIC for r in [ic] + [q[0] for q in caps]}
    tracks = [t for t in board.GetTracks() if t.GetNetname() in OWNED_NETS]
    copper = []
    for t in tracks:
        for layer in (p.F_Cu, p.B_Cu) if isinstance(t, p.PCB_VIA) else (t.GetLayer(),):
            copper.append((t.GetNetname(), layer, shape(t, layer)))
    closest, conflicts = None, []
    for ref in sorted(refs):
        for a in fps[ref].Pads():
            if not a.GetNumber():
                continue
            for layer in (p.F_Cu, p.B_Cu):
                if not a.IsOnLayer(layer):
                    continue
                pa = shape(a, layer)
                for net, tl, ts in copper:
                    if tl != layer or net == a.GetNetname():
                        continue
                    d = pa.distance(ts)
                    row = {'ref': ref, 'pad': a.GetNumber(), 'usb_net': net,
                           'layer': board.GetLayerName(layer), 'clearance_mm': d}
                    if closest is None or d < closest['clearance_mm']:
                        closest = row
                    if d < .125 - .000002:
                        conflicts.append(row)
    return {'basis': 'Actual KiCad pad-centre lower bounds; .001mm outward copper polygon approximation',
            'local_parts': len(refs), 'targets': distances,
            'usb_copper_check': 'NOT_RUN_NO_USB_COPPER' if not tracks else 'PASS' if not conflicts else 'FAIL',
            'usb_track_and_via_count': len(tracks), 'minimum_clearance': closest, 'conflicts': conflicts,
            'limitations': ['Distances do not establish routed supply/return loop inductance.',
                           'Same-side ground XY distance may exceed signal distance; nearby ground vias and plane return still require routing review.',
                           'This USB copper check does not replace full-board KiCad DRC.']}
