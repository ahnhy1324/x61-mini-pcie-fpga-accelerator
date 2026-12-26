"""Compare FT232H option artwork with its independently parsed base RFQ."""

import argparse
from collections import Counter
import csv
from dataclasses import replace
from io import StringIO
import json
from pathlib import Path
import re
import warnings
from zipfile import ZipFile

from check_a3_stencil import ExcellonFile, GerberFile, MM, flash_objects
from gerbonara.apertures import ApertureMacroInstance
from gerbonara.graphic_objects import Flash, Region

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
LANDS = {
    'B': {'C172': [(108.7, 83.62), (108.7, 84.58)]},
    'F': {'C173': [(120.1, 82.62), (120.1, 83.58)]},
}
NEW_VIA = (119.7, 83.6)


def without_options(data, references):
    ref_pattern = '|'.join(sorted(references)).encode('ascii')
    pattern = rb'(?m)^%TO\.C,(' + ref_pattern + rb')\*%\r?\n((?:X[+-]?\d+Y[+-]?\d+D03\*\r?\n)+)%TD\*%\r?\n'
    return re.sub(pattern, b'', data)


def flash_positions(gerber, property_name, reference):
    return sorted((round(item.x, 6), round(-item.y, 6))
                  for src in gerber.objects if isinstance(src, Flash)
                  and (item := src.converted(MM)).attrs.get(property_name, [None])[0] == reference)


def drill_positions(data):
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90.*header statement found', SyntaxWarning)
        drill = ExcellonFile.from_string(data.decode('ascii'))
    return Counter((repr(shape), (round(shape.x, 6), round(-shape.y, 6)) if isinstance(shape, Flash) else None,
                    round(shape.tool.diameter, 6))
                   for obj in drill.objects for shape in (obj.converted(MM),))


def gerber_geometry(plot):
    def geometry(shape):
        if isinstance(shape, Region):
            return repr((shape.outline, shape.arc_centers, shape.polarity_dark))
        # An added footprint can renumber D-codes and KiCad's generated macros.
        aperture = replace(shape.aperture, original_number=None, _bounding_box=None)
        if isinstance(aperture, ApertureMacroInstance):
            aperture = replace(aperture, macro=replace(aperture.macro, name=None))
        return repr(replace(shape, aperture=aperture))

    return Counter(map(geometry, plot.objects))


def verify(trial, source):
    cam = trial/'CAM'
    with ZipFile(source) as baseline:
        ntc = 'Assembly/A3-NTC-assembly.step' in baseline.namelist()
        options = {
            'B': {'C172': [(107.52, 83.70), (108.48, 83.70)]},
            'F': {'C173': [(120.05, 83.12), (120.05, 84.08)]},
        } if ntc else LANDS
        added_via = (119.62, 83.52) if ntc else NEW_VIA
        flash_check = {}
        stencils = {}
        for side, lands in options.items():
            for role, attr in (('Cu', '.P'), ('Mask', '.C')):
                layer = f'{side}_{role}'
                plot = GerberFile.open(cam/f'x61_accel-{layer}.gbr')
                checked = {ref: flash_positions(plot, attr, ref) for ref in lands}
                assert checked == lands, (layer, checked)
                flash_check[layer] = checked
            name = f'x61_accel-{side}_Paste.gbr'
            raw_path = trial/f'raw-{side}_Paste.gbr'
            candidate = (cam/name).read_bytes()
            raw = candidate if any(ref in {row[1] for row in flash_objects(candidate)} for ref in lands) else raw_path.read_bytes()
            raw_rows = flash_objects(raw)
            skipped = {ref for _, ref, _, _, _ in raw_rows} & ({'R1', 'R2', 'C166'} | lands.keys())
            assert lands.keys() <= skipped
            clean = without_options(raw, skipped)
            rows = flash_objects(clean)
            removed = Counter(ref for _, ref, _, _, _ in raw_rows if ref in skipped)
            baseline_rows = flash_objects(baseline.read('CAM/'+name))
            assert Counter(row[2] for row in rows) == Counter(row[2] for row in baseline_rows), name
            raw_path.write_bytes(raw)
            (cam/name).write_bytes(clean)
            stencils[side] = {'aperture_flashes': len(rows), 'new_and_old_DNP_flash_removals': dict(removed)}

        holes = {}
        for kind in ('PTH', 'NPTH'):
            name = f'x61_accel-{kind}.drl'
            old_holes = drill_positions(baseline.read('CAM/'+name))
            new_holes = drill_positions((cam/name).read_bytes())
            assert not old_holes-new_holes
            added = list((new_holes-old_holes).elements())
            assert [record[1:] for record in added] == ([(added_via, .15)] if kind == 'PTH' else [])
            holes[kind] = {'retained': old_holes.total(), 'added': len(added)}

        cpl, = {n for n in baseline.namelist() if n.startswith('Assembly/') and n.endswith('-CPL-QUOTATION.csv')}
        order = {row['Ref']: row for row in csv.DictReader(StringIO(baseline.read(cpl).decode('utf-8-sig')))}
        with (trial/'positions.csv').open(newline='', encoding='utf-8-sig') as stream:
            reader = csv.DictReader(stream)
            # Built-in edge contacts and pogo lands are part of the PCB itself.
            rows = [row for row in reader if row['Ref'] not in {'J1', 'J2'}]
            fieldnames = reader.fieldnames
            placements = {row['Ref']: row for row in rows}
        assert placements == order
        with (trial/'bom.csv').open(newline='', encoding='utf-8-sig') as stream:
            bom = {ref: row for row in csv.DictReader(stream) for ref in row['Reference'].split(',')}
        for refs in options.values():
            for ref in refs:
                assert bom[ref]['DNP'] == 'DNP' and bom[ref]['MPN'] == 'GRM155R61A475MEAAJ'
        with (trial/'fitted-positions.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(placements[ref] for ref in order)

        cam_delta = {}
        for path in sorted(cam.glob('*.gbr')):
            old = GerberFile.from_string(baseline.read('CAM/'+path.name).decode('ascii'))
            new = GerberFile.open(path)
            assert old.file_attrs.get('.FileFunction') == new.file_attrs.get('.FileFunction')
            assert old.file_attrs.get('.FilePolarity') == new.file_attrs.get('.FilePolarity')
            before, after = gerber_geometry(old), gerber_geometry(new)
            cam_delta[path.stem] = {'removed': (before-after).total(), 'added': (after-before).total()}
        assert len(cam_delta) == 15 and cam_delta['x61_accel-Edge_Cuts'] == {'removed': 0, 'added': 0}
        if ntc:
            for side in 'FB':
                layer = f'x61_accel-{side}_Mask'
                assert cam_delta[layer] == {'removed': 0, 'added': 2}, (layer, cam_delta[layer])

    environments = [json.loads((trial/name).read_bytes()) for name in ('baseline-environment.json', 'environment.json')]
    environment_checks = {}
    for key in ('sensitive_reference_plane_windows', 'switch_to_sensitive_clearance'):
        for a, b in zip(environments[0][key], environments[1][key], strict=True):
            if a == b:
                continue
            # GEOS can retain an extra collinear vertex in a clipped polygon.
            # Keep every metric, layer and other field exact. Test both the
            # boundary and filled area far below KiCad's 1e-6 mm grid.
            from shapely.geometry import shape
            assert key == 'sensitive_reference_plane_windows'
            left, right = dict(a), dict(b)
            u, v = (shape(item.pop('missing_window_geometry')) for item in (left, right))
            assert left == right and u.is_valid and v.is_valid
            assert u.geom_type == v.geom_type
            assert u.boundary.hausdorff_distance(v.boundary) < 1e-10
            assert u.symmetric_difference(v).area < 1e-12
        environment_checks[key] = len(environments[1][key])

    evidence = {'option_land_coordinates_mm': flash_check, 'stencils': stencils, 'holes_and_slots': holes,
                'unchanged_fitted_positions': len(placements), 'gerber_object_delta': cam_delta,
                'unchanged_environment_geometry': environment_checks}
    (trial/'cam-verification.json').write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('--source', type=Path, default=BASE)
    args = parser.parse_args()
    verify(args.trial, args.source)
