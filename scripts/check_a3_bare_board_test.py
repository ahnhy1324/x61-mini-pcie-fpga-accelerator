"""Create the physical A3 electrical test nets and inspect probe land access."""

from collections import Counter
import csv
from dataclasses import dataclass
from io import StringIO
import json
from math import dist
from xml.etree import ElementTree

from check_a3_stencil import Flash, GerberFile, MM, flash_polygon, geometry
from gerbonara.graphic_objects import Region
from shapely.geometry import Point, Polygon


IPC_UNIT_MM = .00254
RECORDS = ('317', '327', '367')
FACES = {'00': 'FB', '01': 'F', '08': 'B'}
TIES = {
    'NT1': 'IO_1V8', 'NT3': 'SERDES_1V1', 'NT4': 'AUX_2V5',
    'NT5': 'RX_1V1', 'NT6': 'TX_1V1', 'NT7': 'SERDES_2V5', 'NT8': 'VIN_PROTECTED',
}


def ipc_xy(x, y):
    return round(x / IPC_UNIT_MM), round(y / IPC_UNIT_MM)


@dataclass(frozen=True)
class Record:
    raw: str

    @property
    def alias(self):
        return self.raw[3:17].strip()

    @property
    def ref_pin(self):
        return self.raw[20:26].strip(), self.raw[27:31].strip()

    @property
    def xy(self):
        return int(self.raw[42:49]), int(self.raw[50:57])


def aperture_shape(flash):
    kind, dimensions, _, _ = geometry(flash)
    return flash_polygon(flash, kind, dimensions)


def read_gerber(files, layer):
    return GerberFile.from_string(files[f'CAM/x61_accel-{layer}.gbr'].decode('ascii')).objects


def bridge_dimensions(shape):
    outline = list(shape.minimum_rotated_rectangle.exterior.coords)
    return sorted(round(dist(outline[0], vertex), 6) for vertex in (outline[1], outline[-2]))


def preview(tie, u13):
    """Enlarge a hidden Kelvin bridge and the four mask-visible U13 pads."""
    a, bridge, b = tie
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 360" width="980" height="360"'
        ' role="img" aria-labelledby="title desc">',
        '<title id="title">A3 bare-board test artwork</title>',
        '<desc id="desc">F.Cu geometry at NT8 and the copper and mask envelopes of U13 pins 1 to 4.</desc>',
        '<rect width="980" height="360" fill="#f4f7fa"/>',
        '<path d="M490 30V327" stroke="#c8d4dd"/>',
    ]

    def label(x, y, value, size=17):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="#183149"'
                     f' font-family="Segoe UI,Arial,sans-serif">{value}</text>')

    def plot(shape, cx, cy, xy, scale, fill, stroke):
        x0, y0 = xy
        points = ' '.join(f'{cx+(x-x0)*scale:.2f},{cy-(y-y0)*scale:.2f}'
                          for x, y in shape.exterior.coords)
        parts.append(f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')

    label(28, 43, 'NT8 · Kelvin connection on F.Cu', 23)
    label(28, 75, 'VIN_PROTECTED and KELVIN_VIN_PROTECTED')
    center = bridge.centroid.coords[0]
    for shape, shade in ((a, '#b5d5e8'), (b, '#b5d5e8'), (bridge, '#347865')):
        plot(shape, 232, 192, center, 300, shade, '#294959')
    width, length = bridge_dimensions(bridge)
    label(28, 309, f'Copper bridge · {length:.3f} × {width:.3f} mm')
    label(28, 332, 'Both net-tie lands are covered by solder mask.')

    label(518, 43, 'U13 · Four chamfered surface lands', 23)
    label(518, 75, 'F.Cu and F.Mask openings shown at the same scale')
    means = [sum(item[1].centroid.coords[0][i] for item in u13) / len(u13) for i in (0, 1)]
    for pad_number, metal, opening, contact, suggested in u13:
        plot(opening, 745, 192, means, 175, '#d8ece6', '#347865')
        plot(metal, 745, 192, means, 175, '#b5d5e8', '#294959')
        plot(contact, 745, 192, means, 175, '#89b6d0', '#294959')
        x, y = metal.centroid.coords[0]
        plot(suggested.buffer(.014), 745, 192, means, 175, '#f2bf59', '#6c4a10')
        label(740 + (x-means[0])*175, 170 - (y-means[1])*175, pad_number, 13)
    label(518, 309, 'Blue: exposed copper    Green outline: mask opening')
    label(518, 332, 'Gold: shifted contacts with a nominal Ø0.210 mm envelope')
    return ('\n'.join([*parts, '</svg>', ''])).encode('utf-8')


def bare_board_test(files):
    """Merge only seven independently confirmed copper ties in a copy of the CAD IPC."""
    xml = ElementTree.fromstring(files['Checks/net.xml'])
    logical = {(n.get('ref'), n.get('pin')): net.get('name')
               for net in xml.findall('./nets/net') for n in net.findall('node')}
    lines = files['CAM/A3-60R.ipc'].decode('ascii').splitlines()
    if 'P  UNITS CUST 0' not in lines or lines[-1] != '999':
        raise ValueError('Expected a complete inch-unit KiCad IPC-D-356 netlist')
    records = [Record(line) for line in lines if line[:3] in RECORDS]
    alias_to_logical = {}
    for record in records:
        if record.raw[:3] != '367' and record.ref_pin[0] != 'VIA':
            name = logical[record.ref_pin]
            assert alias_to_logical.setdefault(record.alias, name) == name, record.raw
    assert len(alias_to_logical) == len(set(alias_to_logical.values()))
    tie_records = {r.ref_pin: r for r in records if r.ref_pin[0] in TIES}
    if len(tie_records) != 2 * len(TIES):
        raise ValueError('Expected two IPC records for each A3 copper net tie')

    copper, mask = {}, {}
    front = read_gerber(files, 'F_Cu')
    for face in 'FB':
        copper[face] = {}
        mask[face] = {}
        for flash in front if face == 'F' else read_gerber(files, 'B_Cu'):
            if isinstance(flash, Flash) and flash.polarity_dark and '.P' in flash.attrs:
                flash = flash.converted(MM)
                key = (*flash.attrs['.P'][:2], *ipc_xy(flash.x, flash.y))
                assert key not in copper[face], key
                copper[face][key] = flash
        for flash in read_gerber(files, f'{face}_Mask'):
            if not isinstance(flash, Flash) or not flash.polarity_dark:
                raise ValueError('A3 mask audit expects positive opening flashes')
            flash = flash.converted(MM)
            key = (*flash.attrs['.C'], *ipc_xy(flash.x, flash.y))
            assert key not in mask[face], key
            mask[face][key] = flash

    bridge_regions = [Polygon([tuple(obj.unit.convert_to(MM, v) for v in xy) for xy in obj.outline])
                      for obj in front
                      if isinstance(obj, Region) and obj.polarity_dark and not any(obj.arc_centers)]
    merge, ties = {}, []
    for ref, rail in TIES.items():
        pins = [(ref, '1'), (ref, '2')]
        names = [logical[pin] for pin in pins]
        assert names == [rail, 'KELVIN_' + rail], (ref, names)
        a, b = (tie_records[pin] for pin in pins)
        flashes = [copper['F'][(*r.ref_pin, *r.xy)] for r in (a, b)]
        assert [f.attrs['.N'][0] for f in flashes] == names
        pads = [aperture_shape(f) for f in flashes]
        candidates = [(region, areas) for region in bridge_regions
                      if region.is_valid
                      and min(areas := [region.intersection(pad).area for pad in pads]) > .001]
        if len(candidates) != 1 or b.alias in merge or a.alias == b.alias:
            raise ValueError(f'{ref}: could not verify a distinct copper net tie and IPC alias')
        bridge, overlaps = candidates[0]
        if ref == 'NT8':
            nt8_geometry = pads[0], bridge, pads[1]
        merge[b.alias] = a.alias
        ties.append({'net_tie': ref, 'logical_rail': names[0], 'logical_sense': names[1],
                     'retained_ipc_alias': a.alias, 'merged_ipc_alias': b.alias,
                     'bridge_xy_mm_CAM': [round(v, 6) for v in bridge.centroid.coords[0]],
                     'bridge_area_mm2': round(bridge.area, 6),
                     'bridge_width_length_mm': bridge_dimensions(bridge),
                     'pad_overlaps_mm2': [round(v, 6) for v in overlaps]})

    capped = {land for row in csv.DictReader(StringIO(files['CAM/A3-via-in-pad.csv'].decode('utf-8-sig')))
              for land in row['SMT lands'].split(' / ')}
    contacts, mask_review, mask_updates, u13_geometry = [], Counter(), {}, []
    mask_centers = {face: {(x, y) for _, x, y in openings} for face, openings in mask.items()}
    for record in records:
        ref, pin = record.ref_pin
        if record.raw[:3] == '367':
            continue
        if ref == 'VIA':
            assert record.raw[71:] == 'S3', record.raw
            if any(record.xy in mask_centers[face] for face in 'FB'):
                mask_review['tented via centers coincident with a pad opening'] += 1
            mask_review['IPC tented vias'] += 1
            continue
        measured_mask = 3
        for face in FACES[record.raw[39:41]]:
            metal = copper[face][(ref, pin, *record.xy)]
            opening = mask[face].get((ref, *record.xy))
            if opening is None:
                assert ref in TIES, record.raw
                mask_review['covered net-tie land faces'] += 1
                continue
            measured_mask &= ~(1 if face == 'F' else 2)
            kind = 'plated slot annulus' if record.raw.startswith('317') else 'surface land'
            metal_shape, mask_shape = aperture_shape(metal), aperture_shape(opening)
            geometry_at_contact = metal_shape.intersection(mask_shape)
            assert not geometry_at_contact.is_empty, record.raw
            origin = Point(metal.x, metal.y)
            assert geometry_at_contact.covers(origin), record.raw
            diameter = None if kind == 'plated slot annulus' else round(2*origin.distance(
                geometry_at_contact.boundary), 6)
            mask_review[f'{face} exposed {kind} faces'] += 1
            contacts.append({
                'ipc_net': merge.get(record.alias, record.alias),
                'ref': ref, 'pin': pin, 'face': face, 'x_mm_CAM': round(origin.x, 6),
                'y_mm_CAM': round(origin.y, 6), 'kind': kind,
                'nominal_centered_diameter_mm': diameter,
                'suggested_contact_x_mm_CAM': '',
                'suggested_contact_y_mm_CAM': '',
                'suggested_contact_diameter_mm': '',
                'land_overlaps_Type_VII': f'{face}.Cu {ref}.{pin}' in capped,
            })
            if ref == 'U13' and pin in ('1', '2', '3', '4'):
                # Move the nominal contact 65 µm towards the wider portion of
                # each chamfered land and evaluate that exact point in the CAM.
                offset = .065 if pin in ('1', '2') else -.065
                suggested = Point(round(metal.x + offset, 6), round(metal.y, 6))
                assert geometry_at_contact.covers(suggested)
                suggested_diameter = round(2*suggested.distance(geometry_at_contact.boundary), 6)
                assert suggested_diameter >= .209, (pin, suggested_diameter)
                contacts[-1].update(suggested_contact_x_mm_CAM=suggested.x,
                                    suggested_contact_y_mm_CAM=suggested.y,
                                    suggested_contact_diameter_mm=suggested_diameter)
                u13_geometry.append((pin, metal_shape, mask_shape, geometry_at_contact, suggested))
        if measured_mask != int(record.raw[72]):
            if ref != 'U13' or record.raw[71:] != 'S3' or measured_mask != 2:
                raise ValueError(f'{ref}.{pin}: unexpected IPC pad mask and Gerber disagreement')
            mask_updates[record.raw] = f'S{measured_mask}'
    assert len(mask_updates) == 4
    contacts.sort(key=lambda c: (c['ipc_net'], c['ref'], c['pin'], c['face'],
                                 c['x_mm_CAM'], c['y_mm_CAM']))
    surface = [c for c in contacts if c['kind'] == 'surface land']
    per_net = Counter(c['ipc_net'] for c in surface)
    logical_aliases = {r.alias for r in records if r.raw[:3] != '367'}
    assert logical_aliases == alias_to_logical.keys()
    assert set(per_net) == logical_aliases - merge.keys()

    for tie in ties:
        rail, sense = tie['logical_rail'], tie['merged_ipc_alias']
        sense_keys = {r.ref_pin for r in records if r.alias == sense}
        candidates = [c for c in contacts if c['ipc_net'] == rail]
        choices = []
        for want_sense in (False, True):
            probe = max((c for c in candidates if ((c['ref'], c['pin']) in sense_keys) == want_sense
                         and c['kind'] == 'surface land'),
                        key=lambda c: (not c['land_overlaps_Type_VII'], c['nominal_centered_diameter_mm']))
            choices.append({k: probe[k] for k in ('ref', 'pin', 'face', 'x_mm_CAM', 'y_mm_CAM',
                                                   'nominal_centered_diameter_mm', 'land_overlaps_Type_VII')})
        tie['suggested_continuity_contacts_rail_then_sense'] = choices

    output = []
    for line in lines:
        if line[:3] in RECORDS:
            alias = Record(line).alias
            mask_code = mask_updates.get(line, line[71:])
            line = f'{line[:3]}{merge.get(alias, alias):<14}{line[17:71]}{mask_code}'
        output.append(line)
    alias_changes = sum(a[3:17] != b[3:17] for a, b in zip(lines, output))
    assert alias_changes == sum(r.alias in merge for r in records)
    assert {Record(line).alias for line in output if line[:3] in ('317', '327')} == per_net.keys()
    report = {
        'scope': 'Bare PCB continuity and isolation data. Probe envelope and actual test coverage require CAM review.',
        'logical_ipc_net_groups': len(logical_aliases), 'physical_test_net_groups': len(per_net),
        'ipc_test_records_retained': len(records), 'ipc_alias_records_changed': alias_changes,
        'ipc_pad_mask_records_changed': [
            {'ref': Record(line).ref_pin[0], 'pin': Record(line).ref_pin[1],
             'from': line[71:], 'to': code} for line, code in sorted(mask_updates.items())],
        'u13_shifted_probe_contacts': [c for c in contacts if c['suggested_contact_diameter_mm'] != ''],
        'net_ties': ties, 'mask_crosscheck': dict(sorted(mask_review.items())),
        'nominal_surface_land_candidates': sum(per_net.values()),
        'groups_with_one_nominal_surface_land': sum(n == 1 for n in per_net.values()),
        'nominal_surface_land_geometry': {
            'candidate_faces_at_or_above_diameter_mm': {
                str(d): sum(c['nominal_centered_diameter_mm'] >= d for c in surface)
                for d in (.15, .20, .25, .30, .50)},
            'groups_with_a_candidate_face_at_or_above_diameter_mm': {
                str(d): len({c['ipc_net'] for c in surface if c['nominal_centered_diameter_mm'] >= d})
                for d in (.15, .20, .25, .30, .50)},
            'nominal_surface_land_faces_at_Type_VII': sum(c['land_overlaps_Type_VII'] for c in surface),
        },
    }
    csv_out = StringIO(newline='')
    writer = csv.DictWriter(csv_out, fieldnames=list(contacts[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(contacts)
    return {
        'CAM/A3-60R.ipc': ('\n'.join(output) + '\n').encode('ascii'),
        'Checks/A3-60R-KiCad-logical.ipc': files['CAM/A3-60R.ipc'],
        'Checks/A3-bare-board-test.json': (json.dumps(report, indent=2) + '\n').encode(),
        'Checks/A3-bare-board-probe-lands.csv': csv_out.getvalue().encode(),
        'Drawings/A3-bare-board-access.svg': preview(nt8_geometry, u13_geometry),
    }
