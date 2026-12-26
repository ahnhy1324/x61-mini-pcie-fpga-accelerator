"""Build the A3 NTC quotation package from the verified KiCad review archive."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import json
import csv
import re
import warnings

import pcbnew as pcb

from check_a3_fabrication_edge import audit
from check_a3_drill_envelope import ExcellonFile, measure, render_map, summary
from check_a3_first_article_sourcing import REPLACEMENTS, analyze as analyze_small_lot
from check_card_core_monitor_connectivity import read_netlist
from build_card_rfq import csv_bytes
from check_a3_ntc_routes import high_speed
from calculate_assembly_cost import scan
from card_stack_display import read_stack
from current_manufacturing_budget import (
    build as budget, cents, csv_rows, current_parts, estimate_assembly, line_price, read, usd,
)
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash, Region
from gerbonara.utils import MM
from package_a3_ntc_thermal_checks import MAP as THERMAL_MAP, add_thermal_checks
from stage_a3_first_article_sourcing import export_checks, stage
from stage_a3_ntc_push_pull import connections


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review/a3-ntc-push-pull'
SOURCE = REVIEW / 'A3-NTC-CIRCUIT-LAYOUT-TRIAL.zip'
OUTPUT = REVIEW / 'A3-NTC-FIRST-ARTICLE-RFQ.zip'
LOCAL_DFM = REVIEW / 'A3-NTC-LOCAL-DFM-ENGINEERING.zip'
SPI = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
PCB = 'Hardware/Card/x61_accel.kicad_pcb'
BOM = 'A3-NTC-BOM-QUOTATION.csv'
CPL = 'A3-NTC-CPL-QUOTATION.csv'
U45_SGD = ((1, '2.06'), (10, '1.495'), (25, '1.3564'))
U45_FX = {
    'date': '2026-12-10', 'usd_per_eur': '1.0855', 'sgd_per_eur': '1.4035',
    'source': 'https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261210.pdf',
}
U45_OBSERVATION = {
    'mpn': 'TLV1812DSGR',
    'source': 'https://www.digikey.sg/en/products/detail/texas-instruments/TLV1812DSGR/22119545',
    'sku': '296-TLV1812DSGRCT-ND', 'stock_display': 920, 'tiers_sgd': U45_SGD, 'fx': U45_FX,
    'tiers_usd': [[start, str((usd(price) * usd(U45_FX['usd_per_eur']) / usd(U45_FX['sgd_per_eur']))
                              .quantize(Decimal('.00001')))] for start, price in U45_SGD],
    'minimum': 1, 'multiple': 1, 'availability': 'indexed_singapore_cut_tape_observation_not_reserved',
}


def catalog_price(mpn, product, tiers):
    return {'mpn': mpn, 'source': 'https://www.digikey.com/en/products/detail/' + product,
            'tiers_usd': tiers, 'minimum': 1, 'multiple': 1,
            'availability': 'public_cut_tape_observation_stock_not_reserved'}


PRICE_OBSERVATIONS = (
    U45_OBSERVATION,
    catalog_price('C0603X7S1A104K030BC', 'tdk/C0603X7S1A104K030BC/3648561',
                  [[1, '.11'], [10, '.043'], [50, '.0292']]),
    catalog_price('GRM1555C1H331FA01D', 'murata-electronics/GRM1555C1H331FA01D/3845430',
                  [[1, '.11'], [10, '.056'], [50, '.038']]),
    catalog_price('NCU15WF104F6SRC', 'murata-electronics/NCU15WF104F6SRC/13693243',
                  [[1, '.10'], [5, '.072'], [10, '.068'], [25, '.0624']]),
    catalog_price('TPS3897ADRYR', 'texas-instruments/TPS3897ADRYR/2770708?s=N4Ig7CBcoIYE5QIwA5EGYA0IYBcmZAAcBLKMNAVjGQBYBfOoA',
                  [[1, '1.07'], [10, '.77'], [25, '.6948']]),
)
ALLOWANCES = (
    {'mpns': ['RT0402BRD07180KL', 'RT0402BRD0757K6L', 'RT0402BRD0710KL',
              'RT0402BRD0720KL', 'RT0402BRD07174KL', 'RT0402BRD07237KL', 'ERJ-2RKF4643X'],
     'unit_usd_range': ['.05', '.20'], 'availability': 'representative_cut_tape_price_allowance',
     'source': 'https://www.digikey.com/en/products/detail/yageo/RT0402BRD0757K6L/1069333'},
)


def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def zip_bytes(files):
    data = BytesIO()
    with ZipFile(data, 'w', ZIP_DEFLATED, compresslevel=7) as archive:
        for name, contents in sorted(files.items()):
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED, compresslevel=7)
    return data.getvalue()


def bundled_step_models(board_data, prior):
    paths = sorted(set(re.findall(r'\(model "\$\{KIPRJMOD\}/\.\./\.\./(review/3d/vendor/[^"\r\n]+)"',
                                  board_data.decode('utf-8'))))
    assert paths, 'Missing A3 model references in KiCad PCB'
    files = {path: prior.read(path) for path in paths}
    provenance = 'review/3d/vendor/README.md'
    files[provenance] = (ROOT / provenance).read_bytes()
    return files


def bga_flashes(data, attribute):
    art = GerberFile.from_string(data.decode('ascii'))
    return Counter(repr(item.converted(MM)) for item in art.objects
                   if isinstance(item, Flash) and item.attrs.get(attribute, ('',))[0] == 'U1')


def plotted_geometry(data, parser):
    plot = parser.from_string(data.decode('ascii'))
    return Counter(repr((item.outline, item.arc_centers, item.polarity_dark))
                   if isinstance(item, Region) else repr(item.converted(MM)) for item in plot.objects)


def cad_and_cam(files):
    cam = {}
    for name, data in files.items():
        path = Path(name)
        if path.parent.as_posix() != 'CAM-Review' or not path.name.startswith('REVIEW_ONLY_x61_accel-'):
            continue
        if path.suffix in ('.gbr', '.drl', '.gbrjob'):
            cam['CAM/' + path.name.removeprefix('REVIEW_ONLY_')] = data
    assert len(cam) == 18
    job_name = 'CAM/x61_accel-job.gbrjob'
    job = json.loads(cam[job_name])
    for member in job['FilesAttributes']:
        member['Path'] = member['Path'].removeprefix('REVIEW_ONLY_')
    assert {'CAM/' + row['Path'] for row in job['FilesAttributes']} == {
        name for name in cam if name.endswith('.gbr')}
    cam[job_name] = json_bytes(job)
    cam['CAM/A3-via-in-pad.csv'] = files['CAM-Review/A3-NTC-via-in-pad.csv']
    cam['CAM/A3-NTC.ipc'] = files['CAM-Review/A3-NTC.ipc']
    for side in 'FB':
        name = f'x61_accel-{side}_Paste.gbr'
        cam['Checks/Raw-' + name.removeprefix('x61_accel-')] = cam['CAM/' + name]
        cam['CAM/' + name] = files[f'Assembly/Stencil-Review/A3-NTC-{side}_Paste.gbr']
    return cam


def add_small_lot_option(files, source, work, cli, cost, *, native_source=None):
    """Check the alternate population against the same NTC fabrication files."""
    option = work / 'small-lot'
    project = stage(option, source=native_source or Path(source.filename))
    artifacts = option / 'Checks'
    artifacts.mkdir()
    export_checks(cli, project, artifacts)
    base_nets, base_parts = read_netlist(BytesIO(files['Checks/net.xml']))
    new_nets, new_parts = read_netlist(artifacts / 'net.xml')
    assert base_nets == new_nets and base_parts.keys() == new_parts.keys()
    assert {ref for ref in new_parts if new_parts[ref] != base_parts[ref]} == REPLACEMENTS.keys()

    # The plots can order apertures and object attributes differently.
    # Compare actual drawing features and the size and shape of drill features.
    for path in (artifacts / 'cam').iterdir():
        if path.suffix == '.gbr':
            suffix = path.name.removeprefix('x61_accel-')
            name = ('Checks/Raw-' + suffix if suffix in ('F_Paste.gbr', 'B_Paste.gbr') else 'CAM/' + path.name)
            assert plotted_geometry(files[name], GerberFile) == plotted_geometry(path.read_bytes(), GerberFile), suffix
        elif path.suffix == '.drl':
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
                assert plotted_geometry(files['CAM/' + path.name], ExcellonFile) == plotted_geometry(
                    path.read_bytes(), ExcellonFile), path.name
    assert sum(p.suffix == '.gbr' for p in (artifacts / 'cam').iterdir()) == 15
    assert sum(p.suffix == '.drl' for p in (artifacts / 'cam').iterdir()) == 2

    bom = csv_rows(source, BOM)
    locations = csv_rows(source, CPL)
    exported_cpl = {row['Ref']: row for row in csv.DictReader(
        StringIO((artifacts / 'pos.csv').read_text(encoding='utf-8-sig')))}
    assert set(exported_cpl) - {'J1', 'J2'} == {row['Ref'] for row in locations}
    for row in bom:
        ref = row['Reference']
        if ref in REPLACEMENTS:
            old, mpn, value, maker, data = REPLACEMENTS[ref]
            assert row['Quote MPN'] == old
            assert new_parts[ref] == (value, row['Footprint'], mpn)
            row.update(Value=value, MPN=mpn, Manufacturer=maker,
                       **{'Quote MPN': mpn, 'Quote MPN Source': data})
    for row in locations:
        if row['Ref'] in REPLACEMENTS:
            row['Val'] = REPLACEMENTS[row['Ref']][2]
        assert row == exported_cpl[row['Ref']], row['Ref']
    for rows, name in ((bom, BOM), (locations, CPL)):
        files['Small-Lot/Assembly/' + name] = csv_bytes(list(rows[0]), rows)
    for path in (option / 'Hardware').rglob('*'):
        if path.is_file() and path.suffix != '.kicad_prl':
            files['Small-Lot/' + path.relative_to(option).as_posix()] = path.read_bytes()
    for name in ('erc.json', 'drc.json', 'net.xml'):
        files['Small-Lot/Checks/' + name] = (artifacts / name).read_bytes()
    files['Small-Lot/A3-NTC-small-lot-schematic.pdf'] = (artifacts / 'A3-small-lot-schematic.pdf').read_bytes()
    model = analyze_small_lot()
    assert model['variants']['quote_as_built']['limiting_load_margin']['mV'] > 0
    assert all(value > 0 for value in model['variants']['quote_as_built']['slow_fault_margin_mV'].values())
    files['Small-Lot/Checks/A3-small-lot-power-model.json'] = json_bytes(model)
    sources = {row['mpn']: next(offer for offer in row['offers'] if offer['currency'] == 'USD')
               for row in read('current-bom-price-observations.json')['prototype_options']
               if row['mpn'] in {part[1] for part in REPLACEMENTS.values()}}
    lots = []
    for lot in cost['boards']['A3']['lots']:
        count = lot['quantity']
        increments = Counter(part[1] for part in REPLACEMENTS.values())
        fpga = next(row for row in lot['lines'] if row['references'] == ['U1'])
        assert fpga['low_usd'] == fpga['high_usd']
        part_cost = {mpn: line_price(sources[mpn]['tiers'], per * count)[2] for mpn, per in increments.items()}
        delta = sum(part_cost.values()) - usd(fpga['low_usd'])
        lots.append({'quantity': count, 'increment_usd': float(delta),
                     'replacement_parts_usd': {mpn: float(price) for mpn, price in part_cost.items()},
                     'planning_usd_range': [float(cents(usd(price) + delta)) for price in lot['planning_usd_range']]})
    cost['small_lot'] = {'status': 'engineering_quote_only_pending_power_and_pcie_validation',
                         'common_CAM': True, 'catalog_observations': sources, 'lots': lots}
    files['Small-Lot/Checks/verification.json'] = json_bytes({
        'same_logical_nets': len(new_nets), 'matching_fitted_placements': len(locations),
        'matching_gerbers': 15, 'matching_drill_files': 2,
        'fitted_changes': {ref: part[1] for ref, part in REPLACEMENTS.items()},
    })


def section_samples(files, drill):
    def records(data):
        return list(csv.DictReader(StringIO(data.decode('utf-8-sig'))))

    fill = {(float(row['CAD X mm']), float(row['CAD Y mm'])): row['SMT lands'] or 'near ' + row['nearby openings']
            for row in records(files['CAM/A3-via-in-pad.csv'])}
    vias = records(files['CAM/A3-NTC-all-via-process.csv'])
    assert len(vias) == 657
    samples = []
    for diameter in ('0.15', '0.2'):
        candidates = [row for row in vias if row['Type VII'] == 'True' and row['design d mm'] == diameter]
        low = min(candidates, key=lambda row: float(row['ring + 32um']))
        representative = min(candidates, key=lambda row: (
            float(row['ring + 32um']) < .103, float(row['ring + 32um'])))
        for purpose, row in (('limiting Type VII ring', low), ('Type VII process reference', representative)):
            center = float(row['CAD x mm']), float(row['CAD y mm'])
            assert center in fill
            samples.append({
                'section purpose': purpose, 'CAM x mm': row['CAM x mm'], 'CAM y mm': row['CAM y mm'],
                'nominal bore mm': diameter, 'modeled tool mm': format(float(diameter) + .032, '.3f'),
                'limiting layer': row['smallest land layer'], 'net': row['net'], 'SMT lands': fill[center],
                'modeled ring after 20um loss mm': f"{float(row['ring + 32um']) - .020:.6f}",
                'panel and specimen ID': '', 'measured minimum ring mm': '', 'measured bore mm': '',
                'measured barrel copper um': '', 'measured cap copper um': '', 'report ID': '',
            })
    files['Checks/A3-NTC-C2-section-samples.csv'] = csv_bytes(list(samples[0]), samples)
    case = next(case for case in drill['scenarios'] if case['tool_diameter_mm'] == .182)
    web = case['whole_board_both_via_classes']
    files['Checks/A3-NTC-C2-drill-web.csv'] = csv_bytes(
        ['first CAM x mm', 'first CAM y mm', 'second CAM x mm', 'second CAM y mm',
         'modeled tool-edge web mm', 'measured minimum web mm', 'panel and specimen ID', 'report ID'],
        [dict(zip(['first CAM x mm', 'first CAM y mm', 'second CAM x mm', 'second CAM y mm',
                   'modeled tool-edge web mm'],
                  [*web['limiting_excellon_pair_mm'][0], *web['limiting_excellon_pair_mm'][1],
                   web['minimum_hole_gap_mm']]))])


def apply_local_dfm(files, package):
    """Adopt the verified inner artwork with its native layout and checks."""
    from check_a3_ftdi_bypass_cam import drill_positions
    from package_a3_ntc_via_lands import identical_plot, verify_copper

    with ZipFile(package) as revised:
        evidence_name = 'Checks/A3-NTC-local-dfm.json'
        evidence = json.loads(revised.read(evidence_name))
        old_copper, new_copper = {}, {}
        for name in (n for n in files if n.startswith('CAM/')):
            if name.endswith('.drl'):
                assert drill_positions(files[name]) == drill_positions(revised.read(name)), name
            elif name.endswith('_Cu.gbr'):
                old_copper[name], new_copper[name] = files[name], revised.read(name)
            elif name.endswith('.gbr'):
                assert identical_plot(files[name], revised.read(name)), name
        for name in (n for n in revised.namelist()
                     if n.startswith(('Hardware/Card/', 'Assembly/', 'Schematic/')) and n != PCB):
            assert files[name] == revised.read(name), name
        for name in ('CAM/A3-NTC.ipc', 'CAM/A3-via-in-pad.csv', 'Checks/A3-NTC-process-review.json'):
            assert files[name] == revised.read(name), name
        assert read_netlist(BytesIO(files['Checks/net.xml'])) == read_netlist(BytesIO(revised.read('Checks/net.xml')))
        files.update(new_copper)
        for name in (PCB, 'Checks/net.xml', 'Checks/drc.json', 'Checks/erc.json', evidence_name,
                     'Drawings/A3-NTC-local-dfm.svg', 'Drawings/A3-NTC-drill-to-sense.svg'):
            files[name] = revised.read(name)
        files['Checks/A3-NTC-KiCad-logical.ipc'] = revised.read('Checks/Original-KiCad.ipc')
    with TemporaryDirectory(dir=ROOT / 'build', prefix='a3-rfq-artwork-') as directory:
        path = Path(directory) / 'x61_accel.kicad_pcb'
        path.write_bytes(files[PCB])
        actual = verify_copper(pcb.LoadBoard(str(path)), new_copper, old_copper,
                               evidence, changed_inner_layers=('In1.Cu',))
    assert actual == evidence['cam']['copper']
    # The base layout trial retains the older CAM and routing evidence.
    # The quote carries the adopted PCB and its native, CAM and section checks.
    for name in ('Checks/cam-evidence.json', 'Checks/routing-evidence.json', 'Checks/A3-NTC-via-land-edits.json'):
        files.pop(name)
    return evidence


def build(output, budget_output, cli, *, layout_source=SOURCE, dfm_source=LOCAL_DFM):
    from build_a3_ntc_via_coupon import NAME as COUPON, build_coupon

    (ROOT / 'build').mkdir(exist_ok=True)
    with ZipFile(layout_source) as source, ZipFile(SPI) as prior:
        assert source.testzip() is None
        raw = {key: source.read(key) for key in source.namelist()}
        files = {key: value for key, value in raw.items() if not key.startswith('CAM-Review/REVIEW_ONLY')
                 and key != 'Schematic/Changed-sheets-16-18.pdf'}
        files.update(cad_and_cam(raw))
        dfm = apply_local_dfm(files, dfm_source) if dfm_source is not None else None
        models = bundled_step_models(files[PCB], prior)
        files.update(models)
        for side in ('top', 'bottom'):
            files[f'Drawings/A3-NTC-{side}-CAD-CAM.png'] = source.read(
                f'CAM-Review/REVIEW_ONLY_{side}-comparison.png')
        process = json.loads(files['Checks/A3-NTC-process-review.json'])
        assert (process['type_vii_sites'], process['SMT_placements'], process['physical_groups'],
                process['IPC_records']) == (172, 286, 422, 1987)
        erc = json.loads(files['Checks/erc.json'])
        drc = json.loads(files['Checks/drc.json'])
        assert not any(sheet['violations'] for sheet in erc['sheets'])
        assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
        for layer, attribute in (('F_Cu', '.P'), ('F_Mask', '.C'), ('F_Paste', '.C')):
            name = f'CAM/x61_accel-{layer}.gbr'
            u1 = bga_flashes(files[name], attribute)
            assert u1 == bga_flashes(prior.read(name), attribute) and u1.total() == 381
        for name in ('Drawings/A3-requested-stack-and-contact-profile.svg',
                     'Drawings/A3-contact-bevel.svg', 'Drawings/A3-C3-bevel-nominal.step',
                     'Drawings/A3-J3-slot-process.svg', 'Checks/A3-C3-bevel-measurement.csv',
                     'Checks/A3-J3-first-article-measurements.csv', 'Checks/C4-TDR-results.csv'):
            files[name] = prior.read(name)

        with TemporaryDirectory(dir=ROOT / 'build', prefix='a3-ntc-rfq-') as directory:
            work = Path(directory)
            native_path, spi_path = work / 'x61_accel.kicad_pcb', work / 'spi.kicad_pcb'
            native_path.write_bytes(files[PCB])
            spi_path.write_bytes(prior.read(PCB))
            native = pcb.LoadBoard(str(native_path))
            add_thermal_checks(files, native, ROOT, json_bytes)
            all_routes = high_speed(native)
            assert all_routes == high_speed(pcb.LoadBoard(str(spi_path)))
            stack = read_stack(native_path)
            spi_stack = read_stack(spi_path)
            assert stack['rows'] == spi_stack['rows']
            stack['source'] = PCB
            files['Checks/Stack.json'] = json_bytes(stack)

            staging = work / 'cam.zip'
            staging.write_bytes(zip_bytes(files))
            edge = audit(staging, native_path)
            old_edge = json.loads(prior.read('Checks/A3-contact-edge-audit.json'))
            for field in ('outline_mm', 'bevel_spans_cam_X_mm', 'key_profile_cam', 'faces', 'plated_USB_slots_CAD_mm'):
                assert edge[field] == old_edge[field]
            files['Checks/A3-NTC-contact-edge.json'] = json_bytes(edge)
            padstacks = work / 'A3-NTC-all-via-process.csv'
            rows, inputs, residual, pairs, whole_board, copper, hole_count = measure(
                native, stack['source_sha256'], staging, all_via_output=padstacks)
            files['CAM/' + padstacks.name] = padstacks.read_bytes()
            small_via_csv = csv_bytes(list(rows[0]), rows)
            files['CAM/A3-NTC-small-via-review.csv'] = small_via_csv
            drill = summary(rows, inputs, sha256(small_via_csv).hexdigest(), residual, pairs, whole_board, copper, hole_count)
            files['Drawings/A3-NTC-compensated-hole-spacing.svg'] = render_map(native, rows, drill)
            drill['tool_size_counts'] = dict(Counter(pcb.ToMM(item.GetDrillValue())
                                                    for item in native.GetTracks() if isinstance(item, pcb.PCB_VIA)))
            drill['all_via_process_screen'] = 'CAM/' + padstacks.name
            drill['small_via_type_vii_count'] = drill.pop('type_vii_count')
            drill['type_vii_count'] = process['type_vii_sites']
            assert drill['excellon_holes_and_slots'] == 663
            if dfm is not None:
                assert next(row for row in drill['board_copper_scenarios']
                            if row['additional_tool_diameter_um'] == 32) == dfm['tool_plus_32um']['new']
            files['Checks/A3-NTC-drill-envelope.json'] = json_bytes(drill)
            section_samples(files, drill)
            coupon, section_map = build_coupon(work / 'c2', cli, native_path, native, files, drill)
            files[f'Coupon/{COUPON}.zip'] = coupon
            files['Drawings/A3-NTC-C2-section-map.png'] = section_map
            assembly = scan('A3 NTC', native_path)
            parts, feeders = current_parts('A3', layout_source, (BOM, (CPL,)))
            assert {row['ref'] for row in assembly['smts']} == {ref for refs in parts.values() for ref in refs}
            footprints = {row['ref']: row['fp'] for row in assembly['smts']}
            assert footprints['U45'] == 'TI_DSG0008A_TLV1812'
            assert len(list(native.FindFootprintByReference('U1').Pads())) == 381
            assembly['leadless_refs_assumed'] = sorted(set(assembly['leadless_refs_assumed']) | {'U1', 'U45'})
            assembly['leadless_components_assumed'] = len(assembly['leadless_refs_assumed'])
            assembly['source'] = PCB
            files['Checks/A3-NTC-assembly-counts.json'] = json_bytes(assembly)
            spi_cost = json.loads(prior.read('Checks/A3-planning-budget.json'))
            flash = next(row for row in spi_cost['additional_price_observations'] if row['mpn'] == 'W25Q32JWUUIQ')
            assembly_basis = {
                'sides': assembly['smd_sides'], 'smt_joints': assembly['smt_joints'],
                'manual_joints': assembly['manual_joints'], 'xray_per_board': assembly['leadless_components_assumed'],
            }
            cost = budget(a3_source=layout_source, a3_assembly_files=(BOM, (CPL,)), a3_assembly=assembly_basis,
                          new_offers=(*PRICE_OBSERVATIONS, flash), new_allowances=ALLOWANCES)
            assert cost['boards']['A3']['assumed_feeders'] == feeders == 98
            mpn_by_ref = {ref: mpn for mpn, refs in parts.items() for ref in refs}
            side_feeders = len({(row['Side'], mpn_by_ref[row['Ref']]) for row in csv_rows(source, CPL)})
            rates = read('assembly-cost-model.json')['fee_assumptions']
            cost['boards']['A3']['assumed_feeders_by_side'] = side_feeders
            for lot in cost['boards']['A3']['lots']:
                separate = estimate_assembly('A3', lot['quantity'], side_feeders, rates, assembly_basis)
                shared = usd(lot['assembly_model_usd'])
                low, high = map(usd, lot['planning_usd_range'])
                lot['assembly_model_usd_range'] = [float(shared), float(separate)]
                lot['planning_usd_range'] = [float(low), float(cents(high + separate - shared))]
            cost.update(ntc_price_observed_on='2026-12-11', pcb_benchmark_observed_on='2026-12-05',
                        price_scope='PCBWay historical board and freight allowance for previous A3. '
                                    'JLCPCB Standard fee model for comparison and catalog/allowance parts. '
                                    'Factory premium, handling, coupons, customs and full-reel obligations excluded.')
            add_small_lot_option(files, source, work, cli, cost, native_source=staging)
            small_lot_board = files['Small-Lot/' + PCB]
            files.update({'Small-Lot/' + path: contents
                          for path, contents in bundled_step_models(small_lot_board, prior).items()})
        files['Checks/A3-NTC-configuration.json'] = json_bytes({
            'status': ('QUOTE_ONLY_SUPPLIER_CAM_AND_PHYSICAL_VALIDATION_PENDING' if dfm is not None
                       else 'HISTORICAL_ARTWORK_COMPARISON'),
            'copper_layers': 8, 'high_speed_route_objects_matched_to_spi': sum(all_routes.values()),
            'part_number_U45': 'TLV1812DSGR', 'nominal_R172_ohms': 464000, 'nominal_R173_ohms': 57600,
            'x61_cavity_measured': False,
            'local_inner_artwork_revision': dfm is not None,
        })
        files['Checks/A3-NTC-planning-budget.json'] = json_bytes(cost)
        if dfm is not None:
            files['START-HERE-A3-NTC-RFQ.md'] = (ROOT / 'docs/manufacturing/a3-ntc-factory-rfq.md').read_bytes()
        else:
            files['START-HERE.md'] = b'Original A3 NTC artwork for engineering comparison. Use the current RFQ for quotation.\n'
        files.pop('README.txt')
        output.write_bytes(zip_bytes(files))
        with ZipFile(output) as shipped:
            assert shipped.testzip() is None and set(shipped.namelist()) == files.keys()
        if output.resolve() == OUTPUT:
            (REVIEW / f'{COUPON}.zip').write_bytes(coupon)
            (REVIEW / 'A3-NTC-C2-section-map.png').write_bytes(section_map)
            (REVIEW / THERMAL_MAP).write_bytes(files['Drawings/' + THERMAL_MAP])
        budget_output.write_bytes(json_bytes(cost))
    return drill, cost


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kicad-cli', type=Path, default=Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe'))
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--source', type=Path, default=SOURCE)
    artwork = parser.add_mutually_exclusive_group()
    artwork.add_argument('--dfm-source', type=Path, default=LOCAL_DFM)
    artwork.add_argument('--baseline-artwork', action='store_true', help='Build a comparison of the archived inner artwork')
    parser.add_argument('--budget', type=Path)
    args = parser.parse_args()
    if args.baseline_artwork and args.output.resolve() == OUTPUT:
        parser.error('Use a separate --output for historical artwork')
    budget_path = args.budget or (args.output.with_suffix('.budget.json') if args.baseline_artwork
                                  else ROOT / 'docs/data/a3-ntc-first-article-budget.json')
    drill, cost = build(args.output, budget_path, args.kicad_cli, layout_source=args.source,
                       dfm_source=None if args.baseline_artwork else args.dfm_source)
    print(json.dumps({k: drill[k] for k in ('tool_size_counts', 'excellon_holes_and_slots', 'board_copper_scenarios')},
                     indent=2))
    case = next(case for case in drill['scenarios'] if case['tool_diameter_mm'] == .182)
    print(case['whole_board_both_via_classes'])
    print(cost['assembly_basis'])
    for lot in cost['boards']['A3']['lots']:
        print(lot['quantity'], lot['historical_pcb_usd'], lot['historical_shipping_usd'],
              lot['assembly_model_usd_range'], lot['parts_usd_range'], lot['planning_usd_range'])
