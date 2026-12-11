"""Build the A3 NTC quotation package from the verified KiCad review archive."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import json

import pcbnew as pcb

from check_a3_fabrication_edge import audit
from check_a3_drill_envelope import measure, render_map, summary
from build_card_rfq import csv_bytes
from check_a3_ntc_routes import high_speed
from calculate_assembly_cost import scan
from card_stack_display import read_stack
from current_manufacturing_budget import build as budget, cents, csv_rows, current_parts, estimate_assembly, read, usd
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / 'review/a3-ntc-push-pull'
SOURCE = REVIEW / 'A3-NTC-CIRCUIT-LAYOUT-TRIAL.zip'
OUTPUT = REVIEW / 'A3-NTC-FIRST-ARTICLE-RFQ.zip'
SPI = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
PCB = 'Hardware/Card/x61_accel.kicad_pcb'
BOM = 'A3-NTC-BOM-QUOTATION.csv'
CPL = 'A3-NTC-CPL-QUOTATION.csv'


def catalog_price(mpn, product, tiers):
    return {'mpn': mpn, 'source': 'https://www.digikey.com/en/products/detail/' + product,
            'tiers_usd': tiers, 'minimum': 1, 'multiple': 1,
            'availability': 'public_cut_tape_observation_stock_not_reserved'}


PRICE_OBSERVATIONS = (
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
    {'mpns': ['TLV1812DSGR'], 'unit_usd_range': ['1.05', '3.00'],
     'basis': 'comparator_unconfirmed_supply_allowance',
     'availability': 'exact_wson_cut_tape_inventory_and_price_unconfirmed',
     'source': 'https://www.ti.com/product/TLV1812/part-details/TLV1812DSGR',
     'price_reference_only': 'https://www.digikey.com/en/products/detail/texas-instruments/TLV1812DGKR/22106797'},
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


def bga_flashes(data, attribute):
    art = GerberFile.from_string(data.decode('ascii'))
    return Counter(repr(item.converted(MM)) for item in art.objects
                   if isinstance(item, Flash) and item.attrs.get(attribute, ('',))[0] == 'U1')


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


def build(output, budget_output):
    with ZipFile(SOURCE) as source, ZipFile(SPI) as prior:
        assert source.testzip() is None
        raw = {key: source.read(key) for key in source.namelist()}
        files = {key: value for key, value in raw.items() if not key.startswith('CAM-Review/REVIEW_ONLY')
                 and key != 'Schematic/Changed-sheets-16-18.pdf'}
        files.update(cad_and_cam(raw))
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

        (ROOT / 'build').mkdir(exist_ok=True)
        with TemporaryDirectory(dir=ROOT / 'build', prefix='a3-ntc-rfq-') as directory:
            work = Path(directory)
            native_path, spi_path = work / 'x61_accel.kicad_pcb', work / 'spi.kicad_pcb'
            native_path.write_bytes(files[PCB])
            spi_path.write_bytes(prior.read(PCB))
            native = pcb.LoadBoard(str(native_path))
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
            files['Checks/A3-NTC-drill-envelope.json'] = json_bytes(drill)
            assembly = scan('A3 NTC', native_path)
            parts, feeders = current_parts('A3', SOURCE, (BOM, (CPL,)))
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
            cost = budget(a3_source=SOURCE, a3_assembly_files=(BOM, (CPL,)), a3_assembly=assembly_basis,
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
        files['Checks/A3-NTC-configuration.json'] = json_bytes({
            'status': 'QUOTE_ONLY_SUPPLIER_CAM_AND_PHYSICAL_VALIDATION_PENDING',
            'copper_layers': 8, 'high_speed_route_objects_matched_to_spi': sum(all_routes.values()),
            'part_number_U45': 'TLV1812DSGR', 'nominal_R172_ohms': 464000, 'nominal_R173_ohms': 57600,
            'x61_cavity_measured': False,
        })
        files['Checks/A3-NTC-planning-budget.json'] = json_bytes(cost)
        files['START-HERE-A3-NTC-RFQ.md'] = (ROOT / 'docs/manufacturing/a3-ntc-factory-rfq.md').read_bytes()
        files.pop('README.txt')
        output.write_bytes(zip_bytes(files))
        with ZipFile(output) as shipped:
            assert shipped.testzip() is None and set(shipped.namelist()) == files.keys()
        budget_output.write_bytes(json_bytes(cost))
    return drill, cost


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--budget', type=Path, default=ROOT / 'docs/data/a3-ntc-first-article-budget.json')
    args = parser.parse_args()
    drill, cost = build(args.output, args.budget)
    print(json.dumps({k: drill[k] for k in ('tool_size_counts', 'excellon_holes_and_slots', 'board_copper_scenarios')},
                     indent=2))
    case = next(case for case in drill['scenarios'] if case['tool_diameter_mm'] == .182)
    print(case['whole_board_both_via_classes'])
    print(cost['assembly_basis'])
    for lot in cost['boards']['A3']['lots']:
        print(lot['quantity'], lot['historical_pcb_usd'], lot['historical_shipping_usd'],
              lot['assembly_model_usd_range'], lot['parts_usd_range'], lot['planning_usd_range'])
