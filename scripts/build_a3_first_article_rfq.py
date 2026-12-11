"""Build the A3 60-ohm first-article RFQ from verified CAD and process evidence."""

import csv
from collections import Counter
from io import BytesIO, StringIO
import json
from pathlib import Path
import tempfile
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from a3_usb_charge_overlap import R131_TRIAL
from check_a3_bare_board_test import bare_board_test
from check_a3_first_article_sourcing import OUTPUT as SOURCING_RESULT, REPLACEMENTS, analyze
from check_a3_j3_process import DRAWING as J3_DRAWING, REPORT as J3_REPORT, j3_process
from check_a3_pcie_startup import CFG_LOW_REFS, CFG_LOW_RESISTOR_MPN, CSV_FIELDS as STARTUP_COLUMNS, dnp_refs, inspect_a3
from check_a3_stencil import CAM as PASTE_CAM, preview as stencil_preview, screen as check_stencil
from check_a3_thermal_captures import WAVEFORM_COLUMNS, audit_first_article as thermal_probe_audit
from check_a3_usb_startup import run as check_usb_startup
from check_card_core_monitor_connectivity import read_netlist
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM


ROOT = Path(__file__).resolve().parents[1]
FAB_SOURCE = ROOT / 'review/a3-tps3898-cam-assembly-rfq.zip'
ASSEMBLY_SOURCE = ROOT / 'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip'
OUTPUT = ROOT / 'review/a3-60r-first-article-rfq.zip'
FACTORY_DOC = ROOT / 'docs/manufacturing/a3-tps3898-factory-rfq.md'
EDGE_COUPON = ROOT / 'review/A3-C3-edge-coupon.zip'
VIA_COUPON = ROOT / 'review/a3-c2-via-coupon.zip'
VIA_MEMBER = 'Coupon/A3-C2-via-coupon.zip'
TDR_COUPON = ROOT / 'review/A3-C4-tdr-coupon.zip'
TDR_MEMBER = 'Coupon/' + TDR_COUPON.name
BEADS = {'FB3', 'FB4', 'FB5'}
FIRST_ARTICLE = 'MPZ1608Y600BTD25'
REFERENCE = 'MPZ1608S121ATDH5'
BOM = 'Assembly/A3-BOM-QUOTATION.csv'
CPL = 'Assembly/A3-CPL-QUOTATION.csv'
PAD_COUNT = 168
SOURCING_DIR = ROOT / 'build/a3-first-article-sourcing'
SOURCING_NOTE = ROOT / 'docs/manufacturing/a3-small-lot-factory-option.md'
TX_REWORK_DIR = ROOT / 'build/a3-tx-rework'
USB_REWORK_DIR = ROOT / 'build/a3-usb-rework'
STENCIL_GUIDE = FACTORY_DOC.parent / 'a3-stencil-first-article.md'


def parse_csv(blob, field):
    rows = list(csv.DictReader(StringIO(blob.decode('utf-8-sig'))))
    index = {row[field]: row for row in rows}
    assert len(index) == len(rows), field
    return index


def thermal_cam_probes(files, channels):
    """Locate every differential probe on outer copper and solder mask."""
    pads = {tuple(node.split('.')) for pair in channels.values() for node in pair}
    result = {}
    for face in ('F', 'B'):
        copper, mask = [
            [item.converted(MM) for item in GerberFile.from_string(
                files[f'CAM/x61_accel-{face}_{layer}.gbr'].decode('ascii')).objects
             if isinstance(item, Flash) and item.polarity_dark]
            for layer in ('Cu', 'Mask')
        ]
        mask_positions = {(tuple(item.attrs.get('.C', ())), item.x, item.y) for item in mask}
        for item in copper:
            pad = tuple(item.attrs.get('.P', ()))
            if pad not in pads:
                continue
            ref, pin = pad
            key = f'{ref}.{pin}'
            if key in result or ((ref,), item.x, item.y) not in mask_positions:
                raise ValueError(f'{key}: thermal probe copper and mask flashes do not agree')
            result[key] = {'face': face, 'xy_mm_cam': [item.x, item.y]}
    if len(result) != len(pads):
        raise ValueError('Thermal probe locations are missing from the RFQ Gerbers')
    return dict(sorted(result.items()))


def verify_parts(fab, assembly):
    before = parse_csv(fab.read(BOM), 'Reference')
    after = parse_csv(assembly.read('Assembly/A3-60R-BOM.csv'), 'Reference')
    old_places = parse_csv(fab.read(CPL), 'Ref')
    places = parse_csv(assembly.read('Assembly/A3-60R-CPL.csv'), 'Ref')
    assert len(before) == 273 and before.keys() == after.keys() == old_places.keys() == places.keys()
    assert {ref for ref in before if before[ref] != after[ref]} == BEADS | set(CFG_LOW_REFS)
    for ref, row in after.items():
        point = places[ref]
        assert row['Value'] == point['Val'] and row['Footprint'].endswith(':' + point['Package'])
        assert row['Qty'] == '1' and not row['DNP'] and row['Quote MPN']
        assert {k:v for k,v in point.items() if k != 'Val'} == {
            k:v for k,v in old_places[ref].items() if k != 'Val'}
        if ref in BEADS:
            assert before[ref]['Quote MPN'] == REFERENCE
            assert row['Value'] == row['MPN'] == row['Quote MPN'] == FIRST_ARTICLE
        if ref in CFG_LOW_REFS:
            assert row['Value'] == '470R' and row['MPN'] == row['Quote MPN'] == CFG_LOW_RESISTOR_MPN
    native = ElementTree.fromstring(assembly.read('Review/net.xml'))
    netlist_mpn = {node.get('ref'):node.findtext("./fields/field[@name='MPN']")
                   for node in native.findall('./components/comp')}
    assert all(after[ref]['MPN'] == netlist_mpn.get(ref) for ref in after if after[ref]['MPN'])
    return len(after)


def manufacturing_commands(data):
    header_prefixes = (b'G04 Created by', b'G04 REVIEW_ONLY', b'%TF.CreationDate,', b'%TF.ProjectId,',
                       b'; REVIEW_ONLY', b'; DRILL file ', b'; #@! TF.CreationDate,')
    return [line for line in data.splitlines() if not line.startswith(header_prefixes)]


def fabrication_files(fab, assembly):
    proof = json.loads(assembly.read('Evidence/verification.json'))
    source_cam = {key:assembly.read(key) for key in assembly.namelist()
                  if key.startswith('CAM/') and Path(key).suffix in ('.gbr','.gbrjob','.drl')}
    assert Counter(Path(k).suffix for k in source_cam) == {'.gbr':15, '.gbrjob':1, '.drl':2}
    plot_names = {Path(key).name for key in source_cam if key.endswith('.gbr')}
    job = json.loads(source_cam['CAM/x61_accel-job.gbrjob'])
    assert job['GeneralSpecs']['LayerNumber'] == 8
    assert {row['Path'] for row in job['FilesAttributes']} == plot_names
    audited = {name for name in proof['cam_primitive_count']}
    assert audited == {Path(key).name for key in source_cam if not key.endswith('.gbrjob')}
    assert all(proof[k] == 0 for k in ('erc','drc','schematic_parity','unconnected'))
    assert proof['nets_matched'] == 425 and proof['placements_matched'] == 273
    assert proof['replacements'] == dict.fromkeys(BEADS, FIRST_ARTICLE)
    assert proof['configuration_straps'] == dict.fromkeys(CFG_LOW_REFS, CFG_LOW_RESISTOR_MPN)
    assert proof['drill_and_slot_count'] == 656 and proof['type_vii_count'] == PAD_COUNT
    x2_reference = {
        Path(key).name.removeprefix('REVIEW_ONLY_'):fab.read(key)
        for key in fab.namelist() if key.startswith('CAM/') and Path(key).suffix in ('.gbr','.drl')}
    assert set(x2_reference) == audited
    # The independent Gerber/Excellon comparison is in the assembly evidence.
    # Confirm every current output carries the same actual plotting commands.
    for name in audited:
        assert manufacturing_commands(source_cam['CAM/'+name]) == manufacturing_commands(x2_reference[name]), name
    source_cam['CAM/A3-60R.ipc'] = assembly.read('CAM/A3-60R.ipc')
    assert source_cam['CAM/A3-60R.ipc'].splitlines() == fab.read('CAM/A3-TPS3898.ipc').splitlines()
    source_cam['CAM/A3-via-in-pad.csv'] = fab.read('CAM/A3-via-in-pad.csv')
    assert source_cam['CAM/A3-via-in-pad.csv'] == assembly.read('CAM/A3-via-in-pad.csv')
    assert len(list(csv.DictReader(StringIO(source_cam['CAM/A3-via-in-pad.csv'].decode('utf-8-sig'))))) == PAD_COUNT
    return source_cam, proof


def csv_bytes(rows):
    target = StringIO(newline='')
    writer = csv.DictWriter(target, fieldnames=next(iter(rows.values())).keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows.values())
    return target.getvalue().encode('utf-8-sig')


def verify_variant(directory, baseline, replacements, mpn_source, *, sheets=17, net_count=425):
    erc, drc = (json.loads((directory / name).read_bytes()) for name in ('erc.json', 'drc.json'))
    assert len(erc['sheets']) == sheets and not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[name] for name in ('violations', 'unconnected_items', 'schematic_parity'))
    nets, parts = read_netlist(directory / 'net.xml')
    prior_xml = BytesIO(baseline['Checks/net.xml'])
    prior_nets, prior_parts = read_netlist(prior_xml)
    assert nets == prior_nets and len(nets) == net_count and parts.keys() == prior_parts.keys()
    assert {ref for ref in parts if parts[ref] != prior_parts[ref]} == replacements.keys()

    bom = parse_csv(baseline[BOM], 'Reference')
    baseline_places = parse_csv(baseline[CPL], 'Ref')
    placements = parse_csv((directory / 'pos.csv').read_bytes(), 'Ref')
    assert placements.keys() - {'J1', 'J2'} == bom.keys() == baseline_places.keys()
    placements = {ref: placements[ref] for ref in baseline_places}
    for ref, point in placements.items():
        assert {key: value for key, value in point.items() if key != 'Val'} == {
            key: value for key, value in baseline_places[ref].items() if key != 'Val'}
        if ref in replacements:
            old, mpn, value, manufacturer, _ = replacements[ref]
            assert prior_parts[ref][2] == old
            if old is not None:
                assert bom[ref]['Quote MPN'] == old
            assert (value, prior_parts[ref][1], mpn) == parts[ref]
            bom[ref].update(Value=value, Manufacturer=manufacturer, MPN=mpn,
                            **{'Quote MPN': mpn, 'Quote MPN Source': mpn_source})
        assert bom[ref]['Value'] == point['Val']

    cam = {Path(name).name: data for name, data in baseline.items()
           if name.startswith('CAM/') and Path(name).suffix in ('.gbr', '.drl')}
    assert len(cam) == 17
    assert all(manufacturing_commands(data) == manufacturing_commands((directory / 'cam' / name).read_bytes())
               for name, data in cam.items())
    proof = {
        'erc': 0, 'drc': 0, 'schematic_parity': 0, 'unconnected': 0, 'schematic_sheets': sheets,
        'matching_nets': len(nets), 'matching_placement_positions': len(placements),
        'matching_gerber_plot_commands': 15, 'matching_drill_commands': 2,
        'changed_references': {ref: data[1] for ref, data in replacements.items()},
    }
    return bom, placements, proof


def sourcing_files(directory, baseline):
    evidence = json.loads(SOURCING_RESULT.read_bytes())
    assert evidence == analyze(), 'Regenerate the small-lot voltage screen'
    assert evidence['variants']['quote_as_built']['limiting_load_margin']['mV'] > 0
    assert all(value > 0 for value in evidence['variants']['quote_as_built']['slow_fault_margin_mV'].values())
    bom, placements, proof = verify_variant(directory, baseline, REPLACEMENTS, 'KiCad small-lot quote')
    proof['status'] = 'SEPARATE_PROTOTYPE_QUOTE_PENDING_MEASUREMENT_AND_TIMING_APPROVAL'
    files = {
        'READ-ME-FIRST.md': SOURCING_NOTE.read_bytes(),
        'A3-small-lot-BOM-QUOTE-ONLY.csv': csv_bytes(bom),
        'A3-small-lot-CPL-QUOTE-ONLY.csv': csv_bytes(placements),
        'voltage-screen.json': SOURCING_RESULT.read_bytes(),
        'verification.json': (json.dumps(proof, indent=2) + '\n').encode('utf-8'),
    }
    for name in ('A3-small-lot-schematic.pdf', 'net.xml', 'erc.json', 'drc.json'):
        files[name] = (directory / name).read_bytes()
    return {'Quote-Option-Small-Lot/' + name: data for name, data in files.items()}


def tx_rework_files(directory, baseline):
    replacements = {ref: REPLACEMENTS[ref] for ref in ('R110', 'R111')}
    bom, _, proof = verify_variant(directory, baseline, replacements, 'KiCad TX bench rework')
    records = Counter(line for line in baseline['CAM/A3-60R.ipc'].splitlines()
                      if line.startswith((b'317', b'327', b'367')))
    comparison = Counter(line for line in (directory / 'tx.ipc').read_bytes().splitlines()
                         if line.startswith((b'317', b'327', b'367')))
    assert records == comparison
    proof['status'] = 'ENGINEERING_BENCH_REWORK_ONLY'
    proof['matching_ipc_d356_records'] = sum(records.values())
    files = {
        'A3-TX-rework-BOM-delta.csv': csv_bytes({ref: bom[ref] for ref in replacements}),
        'verification.json': (json.dumps(proof, indent=2) + '\n').encode('utf-8'),
    }
    for name in ('A3-TX-rework-sheet15.pdf', 'net.xml', 'erc.json', 'drc.json'):
        files[name] = (directory / name).read_bytes()
    return {'Engineering-TX-Rework/' + name: data for name, data in files.items()}


def usb_rework_files(directory, baseline, overlap):
    bom, places, proof = verify_variant(directory, baseline, {'R131': R131_TRIAL}, R131_TRIAL[-1])
    assert bom['R131']['Footprint'] == 'Resistor_SMD:R_0402_1005Metric'
    records = Counter(line for line in baseline['CAM/A3-60R.ipc'].splitlines()
                      if line.startswith((b'317', b'327', b'367')))
    reworked = Counter(line for line in (directory / 'usb.ipc').read_bytes().splitlines()
                       if line.startswith((b'317', b'327', b'367')))
    assert reworked == records
    proof.update(status='ENGINEERING_EXTERNAL_USB_TEST_UNIT_ONLY', matching_ipc_d356_records=sum(records.values()))
    guide = (FACTORY_DOC.parent / 'a3-usb-r131-rework.md').read_bytes()
    guide = guide.replace(b'../data/a3-usb-charge-overlap.json', b'charging-screen.json').replace(
        b'../../review/assets/manufacturing/a3-usb-charge-overlap.svg', b'charging-plot.svg').replace(
        b'../../review/assets/manufacturing/a3-usb-probe-map.svg', b'../Drawings/A3-USB-probe-map.svg').replace(
        b'](a3-usb-first-article.md)', b'](../a3-usb-first-article.md)')
    files = {
        'READ-ME-FIRST.md': guide,
        'A3-USB-R131-BOM-delta.csv': csv_bytes({'R131': bom['R131']}),
        'A3-USB-R131-CPL-delta.csv': csv_bytes({'R131': places['R131']}),
        'charging-screen.json': overlap,
        'charging-plot.svg': (ROOT / 'review/assets/manufacturing/a3-usb-charge-overlap.svg').read_bytes(),
        'verification.json': (json.dumps(proof, indent=2) + '\n').encode('utf-8'),
    }
    for name in ('A3-USB-R131-sheet10.pdf', 'net.xml', 'erc.json', 'drc.json'):
        files[name] = (directory / name).read_bytes()
    return {'Engineering-USB-R131/' + name: data for name, data in files.items()}


def build(output=OUTPUT, sourcing_directory=SOURCING_DIR, tx_rework_directory=TX_REWORK_DIR,
          usb_rework_directory=USB_REWORK_DIR):
    with ZipFile(FAB_SOURCE) as fab, ZipFile(ASSEMBLY_SOURCE) as assembly:
        components = verify_parts(fab, assembly)
        files, proof = fabrication_files(fab, assembly)
        files.update({name:fab.read(name) for name in (
            'CAM/A3-small-via-review.csv', 'CAM/A3-all-via-process-screen.csv', 'CAM/A3-Type-VII-layer-study.csv',
            'Coupon/A3-C1-mask-coupon.zip',
            'Checks/A3-TPS3898-contact-edge-audit.json', 'Checks/A3-TPS3898-drill-envelope.json',
            'Checks/A3-REFCLK-routing-audit.json', 'Checks/A3-Type-VII-inner-layer-rings.json',
            'Checks/A3-Type-VII-final-inner-lands.json', 'Checks/A3-Type-VII-done-via-lands.json',
            'Drawings/A3-Type-VII-done-via-lands.png',
            'Checks/A3-BG381-and-Type-VII.json',
        )})
        files.update({name:fab.read(name) for name in fab.namelist()
                      if name.startswith('Drawings/')})
        for name in ('A3-IO-In5-verification.json', 'A3-SERDES-In2-verification.json',
                     'A3-AUX-In5-verification.json', 'A3-U32-input-loop.json'):
            files['Checks/' + name] = fab.read('Checks/' + name)
        fit = {'Drawings/A3-first-article-fit.svg': ROOT / 'review/assets/manufacturing/a3-first-article-fit.svg',
               'Checks/A3-first-article-fit.json': ROOT / 'docs/data/a3-first-article-fit.json'}
        files.update({name: path.read_bytes() for name, path in fit.items()})
        inspection = {
            'Engineering-WWAN/a3-60r-mechanical-assembly.step': ROOT / 'review/assets/manufacturing/a3-60r-mechanical-assembly.step',
            'Engineering-WWAN/a3-60r-mechanical-bottom.png': ROOT / 'review/assets/manufacturing/a3-60r-mechanical-bottom.png',
            'Engineering-WWAN/a3-mechanical-assembly.json': ROOT / 'docs/data/a3-mechanical-assembly.json',
            'Engineering-WWAN/a3-x61-inspection.svg': ROOT / 'review/assets/manufacturing/a3-x61-inspection.svg',
            'Engineering-WWAN/a3-x61-inspection.step': ROOT / 'review/assets/manufacturing/a3-x61-inspection.step',
            'Engineering-WWAN/a3-x61-inspection.csv': ROOT / 'docs/manufacturing/a3-x61-inspection.csv',
            'Engineering-WWAN/a3-x61-inspection.json': ROOT / 'docs/data/a3-x61-inspection.json',
        }
        files.update({name: path.read_bytes() for name, path in inspection.items()})
        fit_stations = json.loads(files['Engineering-WWAN/a3-x61-inspection.json'])
        assert fit_stations['step_models_compared'] == components
        assert fit_stations['shared_gold_finger_flashes'] == 52
        assert fit_stations['inspection_STEP_solids_reimported'] == len(fit_stations['stations'])
        dimensioned_assembly = json.loads(files['Engineering-WWAN/a3-mechanical-assembly.json'])
        fitted_bom = parse_csv(assembly.read('Assembly/A3-60R-BOM.csv'), 'Reference')
        assert dimensioned_assembly['model_count'] == components
        assert dimensioned_assembly['unchanged_model_bounds'] == components - 7
        assert dimensioned_assembly['laminate_bounds_mm'] == fit_stations['datum_STEP_laminate_mm']
        for ref, model in dimensioned_assembly['updated_parts'].items():
            assert model['mpn'] == fitted_bom[ref]['Quote MPN']
            station, = [row for row in fit_stations['stations'] if row['ref'] == ref]
            assert model['below_laminate_mm'] == station['projection_from_laminate_mm']
        transfers = {
            BOM: 'Assembly/A3-60R-BOM.csv',
            CPL: 'Assembly/A3-60R-CPL.csv',
            'Assembly/A3-60R-assembly.step': 'Review/A3-60R-assembly.step',
            'Assembly/A3-60R-bottom-3D.png': 'Review/A3-60R-bottom.png',
            'Assembly/A3-60R-schematic-17-sheets.pdf': 'Review/A3-60R-schematic.pdf',
            'Checks/net.xml': 'Review/net.xml',
            'Checks/erc.json': 'Evidence/erc.json',
            'Checks/drc.json': 'Evidence/drc.json',
            'Checks/A3-60R-assembly-verification.json': 'Evidence/verification.json',
            'Checks/A3-C25-load-margins.json': 'Evidence/C25-load-margins.json',
        }
        files.update({dest:assembly.read(src) for dest,src in transfers.items()})
        erc = json.loads(files['Checks/erc.json'])
        drc = json.loads(files['Checks/drc.json'])
        assert len(erc['sheets']) == 17 and not any(sheet['violations'] for sheet in erc['sheets'])
        assert all(not drc[name] for name in ('violations','unconnected_items','schematic_parity'))
        files['Coupon/' + EDGE_COUPON.name] = EDGE_COUPON.read_bytes()
        files[VIA_MEMBER] = VIA_COUPON.read_bytes()
        files[TDR_MEMBER] = TDR_COUPON.read_bytes()
        for member in ('Coupon/A3-C1-mask-coupon.zip', VIA_MEMBER,
                       'Coupon/' + EDGE_COUPON.name):
            with ZipFile(BytesIO(files[member])) as coupon:
                assert coupon.testzip() is None
                if member.endswith(EDGE_COUPON.name):
                    edge = json.loads(coupon.read('Checks/C3-geometry.json'))
                    assert edge['drc'] == 0 and edge['matched_product_contacts'] == 52
                    assert edge['individual_mask_apertures'] == edge['isolated_ipcd356_contact_nets'] == 52
                    assert edge['key_width_mm'] == 1.50 and edge['key_depth_mm'] == 4.00
                if member == VIA_MEMBER:
                    via = json.loads(coupon.read('Checks/C2-geometry.json'))
                    assert via['drc'] == via['unconnected_items'] == 0
                    assert via['outline_mm'] == [25, 15] and via['pth'] == 32 and via['type_vii'] == 16
                    data = coupon.read('Checks/C2-paired-web-measurement.csv')
                    measured = parse_csv(data, 'Sample')
                    assert all(None not in row and None not in row.values() for row in measured.values())
                    assert measured.keys() == {sample for row in via['paired_samples'].values()
                                               for sample in row['coupon_CAM_mm']}
                    files['Checks/C2-paired-web-measurement.csv'] = data
        with ZipFile(BytesIO(files[TDR_MEMBER])) as coupon:
            assert coupon.testzip() is None
            facts = json.loads(coupon.read('Checks/C4-geometry.json'))
            assert facts['drc'] == facts['unconnected'] == 0
            assert facts['same_product_nominal_stack'] and facts['gerbers'] == 15 and facts['pth'] == 8
            assert set(facts['structures']) == {'F100','F90','B100','B90'}
            assert all(row['coated_straight_length_mm'] == 150 for row in facts['structures'].values())
            readings = coupon.read('Checks/C4-TDR-results.csv')
            rows = parse_csv(readings, 'Structure')
            assert rows.keys() == facts['structures'].keys()
            assert all(None not in row and None not in row.values() for row in rows.values())
            files['Checks/C4-TDR-results.csv'] = readings
            files['Checks/C4-geometry.json'] = coupon.read('Checks/C4-geometry.json')
            files['Drawings/A3-C4-TDR-CAM.png'] = coupon.read('Preview/C4-CAM.png')
        margins = json.loads(files['Checks/A3-C25-load-margins.json'])
        selected = [row for row in margins['curve_based_comparison'] if row['assembly'] == 'base_all_60R']
        assert len(selected) == 2
        assert all(row['margins'][key]['margin_mV'] > 0 for row in selected
                   for key in ('monitor_margin_mV','operating_upper_margin_mV'))
        bevel = {
            'Drawings/A3-C3-bevel-nominal.step': ROOT/'review/assets/manufacturing/A3-C3-bevel-nominal.step',
            'Drawings/A3-C3-bevel-3D.png': ROOT/'review/assets/manufacturing/a3-c3-bevel-3d.png',
            'Checks/A3-C3-bevel-geometry.json': ROOT/'docs/data/a3-c3-bevel-geometry.json',
            'Checks/A3-C3-bevel-measurement.csv': FACTORY_DOC.parent/'a3-c3-bevel-measurement.csv',
        }
        files.update({member:path.read_bytes() for member,path in bevel.items()})
        model = json.loads(files['Checks/A3-C3-bevel-geometry.json'])
        samples = parse_csv(files['Checks/A3-C3-bevel-measurement.csv'], 'Pin')
        assert sorted(map(int,samples)) == edge['inspection_contact_numbers']
        assert model['sampled_contact_sections'] == len(samples)
        assert model['straight_bevel_before_key_machining_matches_finished_geometry']
        assert files['Drawings/A3-C3-bevel-nominal.step'].startswith(b'ISO-10303-21;')
        request = FACTORY_DOC.read_bytes()
        assert FIRST_ARTICLE.encode() in request and b'CAM/A3-60R.ipc' in request
        assert ('Coupon/' + EDGE_COUPON.name).encode() in request and VIA_MEMBER.encode() in request
        assert TDR_MEMBER.encode() in request
        files['START-HERE-A3-60R-RFQ.md'] = request
        files['outer-pair-tdr.md'] = (FACTORY_DOC.parent / 'outer-pair-tdr.md').read_bytes()
        usb_procedure = (FACTORY_DOC.parent / 'a3-usb-first-article.md').read_bytes()
        files['a3-usb-first-article.md'] = usb_procedure.replace(
            b'../../review/assets/manufacturing/a3-usb-probe-map.svg',
            b'Drawings/A3-USB-probe-map.svg').replace(
            b'../data/a3-usb-probe-map.json', b'Checks/A3-USB-probe-map.json').replace(
            b'](a3-usb-r131-rework.md)', b'](Engineering-USB-R131/READ-ME-FIRST.md)')
        usb_startup = (ROOT / 'docs/data/a3-usb-startup.json').read_bytes()
        capacitor_data = (ROOT / 'docs/data/card-capacitor-characteristics.json').read_bytes()
        calculated, overlap, _ = check_usb_startup(BytesIO(files['Checks/net.xml']),
                                                   json.loads(capacitor_data)['parts'], include_overlap=True)
        assert calculated == json.loads(usb_startup)
        overlap_evidence = (ROOT / 'docs/data/a3-usb-charge-overlap.json').read_bytes()
        assert json.loads(overlap_evidence) == overlap
        files['Checks/A3-USB-startup.json'] = usb_startup
        from check_a3_usb_probes import build as build_usb_probes
        usb_probes, usb_preview = build_usb_probes(ASSEMBLY_SOURCE)
        files['Checks/A3-USB-probe-map.json'] = (json.dumps(usb_probes, indent=2) + '\n').encode('utf-8')
        files['Drawings/A3-USB-probe-map.svg'] = usb_preview.encode('utf-8')
        assert usb_probes['STEP_components_matched_to_CPL'] == components
        assert all(contact['pad'].split('.')[0] in fitted_bom
                   for pair in usb_probes['capacitor_pairs'] for contact in pair['contacts'])
        slot_input = (ROOT / 'docs/data/a3-60r-slot-input.json').read_bytes()
        slot_check = json.loads(slot_input)
        quote_parts = parse_csv(files[BOM], 'Reference')
        assert all(quote_parts[ref]['Quote MPN'] == part for ref, part in slot_check['components'].items())
        assert slot_check['checks']['archived_nets_and_fitted_part_metadata_matched'] == proof['nets_matched']
        assert slot_check['cases']['X61_3_pins']['baseline']['margins_mV']['NT8_loaded_recovery'] > 0
        files['Checks/A3-60R-slot-input.json'] = slot_input
        rail_evidence = {
            'a3-rail-first-article.md': FACTORY_DOC.parent / 'a3-rail-first-article.md',
            'Drawings/A3-rail-sense-probes.svg': ROOT / 'review/assets/manufacturing/a3-rail-sense-probes.svg',
            'Checks/A3-rail-spatial.json': ROOT / 'docs/data/a3-voltage-sense-spatial.json',
            'Checks/A3-power-probes.json': ROOT / 'docs/data/a3-low-profile-power-probes.json',
            'Checks/A3-power-thresholds-and-timing.json': ROOT / 'docs/data/a3-low-profile-pcie-startup-audit.json',
            'Checks/A3-TX-recovery.json': ROOT / 'docs/data/a3-tx-recovery.json',
        }
        files.update({name: path.read_bytes() for name, path in rail_evidence.items()})
        startup_xml = files['Checks/net.xml']
        startup_nets, startup_parts = read_netlist(BytesIO(startup_xml))
        timing = json.loads(files['Checks/A3-power-thresholds-and-timing.json'])
        startup = inspect_a3(startup_nets, startup_parts, dnp_refs(startup_xml))
        timing['A3'].update(json.loads(json.dumps(startup)))
        timing['A3']['netlist_source'] = 'A3 product RFQ:Checks/net.xml'
        files['Checks/A3-power-thresholds-and-timing.json'] = (json.dumps(timing, indent=2)+'\n').encode()
        files['Checks/A3-PCIe-startup-capture-empty.csv'] = (','.join(STARTUP_COLUMNS)+'\n').encode()
        thermal_guide = FACTORY_DOC.parent / 'a3-thermal-first-article.md'
        thermal_drawing = ROOT / 'review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg'
        thermal_data = thermal_probe_audit(BytesIO(files['Checks/net.xml']), quote_parts)
        thermal_data['copper_and_mask_flash_locations'] = thermal_cam_probes(files, thermal_data['probe_nodes'])
        files['Checks/A3-thermal-waveform-probes.json'] = (json.dumps(thermal_data, indent=2) + '\n').encode()
        files['Checks/A3-thermal-waveform-empty.csv'] = (','.join(WAVEFORM_COLUMNS) + '\n').encode()
        files['Drawings/A3-thermal-probe-map.svg'] = thermal_drawing.read_bytes()
        files['scripts/check_a3_thermal_captures.py'] = (ROOT / 'scripts/check_a3_thermal_captures.py').read_bytes()
        files['a3-thermal-first-article.md'] = thermal_guide.read_bytes().replace(
            b'../../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg',
            b'Drawings/A3-thermal-probe-map.svg').replace(
            '[A3 thermal qualification](../thermal-environment-design.md#조립품-시험과-합격-조건)'.encode(),
            b'[A3 thermal qualification](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/thermal-environment-design.md)')
        rail_pads = json.loads(files['Checks/A3-rail-spatial.json'])['probe_Gerber_readback']
        assert set(rail_pads) == {'B_Cu', 'B_Mask', 'B_Paste'}
        assert all(len(pads) == 18 for pads in rail_pads.values())
        files.update(sourcing_files(sourcing_directory, files))
        files.update(tx_rework_files(tx_rework_directory, files))
        files.update(usb_rework_files(usb_rework_directory, files, overlap_evidence))
        files.update(bare_board_test(files))
        files['a3-bare-board-test.md'] = (FACTORY_DOC.parent / 'a3-bare-board-test.md').read_bytes()
        # The option projects are compared with the native CAD plots above.
        # Publish a single set of assembled-board paste layers in the RFQ.
        stencil = check_stencil(files.__getitem__)
        stencil_drawing = stencil_preview(stencil, files['CAM/x61_accel-Edge_Cuts.gbr'])
        for side in ('F', 'B'):
            assert stencil[PASTE_CAM.format(side)] == files[PASTE_CAM.format(side)] or side == 'F'
        files.update(stencil)
        files['Drawings/A3-stencil-screen.svg'] = stencil_drawing
        j3 = j3_process(files.__getitem__)
        files.update(j3)
        files['a3-j3-assembly.md'] = (FACTORY_DOC.parent/'a3-j3-assembly.md').read_bytes().replace(
            b'../../review/assets/manufacturing/a3-j3-slot-process.svg', J3_DRAWING.encode()).replace(
            b'../data/a3-j3-slot-process.json', J3_REPORT.encode())
        files['a3-stencil-first-article.md'] = STENCIL_GUIDE.read_bytes().replace(
            b'../../review/assets/manufacturing/a3-stencil-screen.svg', b'Drawings/A3-stencil-screen.svg').replace(
            b'../data/a3-stencil-audit.json', b'Checks/A3-stencil-audit.json')
        files['Checks/first-article-configuration.json'] = (
            json.dumps({
                'status': 'RFQ_ONLY_SUPPLIER_CAM_AND_FIRST_ARTICLE_PENDING',
                'fitted_beads': proof['replacements'], 'smt_positions': components,
                'configuration_straps': proof['configuration_straps'],
                'schematic_pages': 17, 'verified_nets': proof['nets_matched'],
                'gerbers': 15, 'drill_features': 656, 'type_vii': PAD_COUNT,
                'ipc_test_records': proof['ipc_d356_records_matched'],
                'stencil_foil_candidate_mm': .08, 'stencil_paste_excluded_refs': ['R1', 'R2', 'C166'],
                'bare_board_process_source': FAB_SOURCE.name, 'assembly_source': ASSEMBLY_SOURCE.name,
            }, indent=2) + '\n').encode('utf-8')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp)/output.name
        with ZipFile(candidate,'w',ZIP_DEFLATED) as archive:
            for member, content in sorted(files.items()):
                entry = ZipInfo(member)
                archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
        with ZipFile(candidate) as archive:
            assert archive.testzip() is None and set(archive.namelist()) == files.keys()
        candidate.replace(output)
    (ROOT / 'docs/data/a3-stencil-audit.json').write_bytes(stencil['Checks/A3-stencil-audit.json'])
    (ROOT / 'review/assets/manufacturing/a3-stencil-screen.svg').write_bytes(stencil_drawing)
    (ROOT / 'review/assets/manufacturing/a3-bare-board-access.svg').write_bytes(
        files['Drawings/A3-bare-board-access.svg'])
    (ROOT / 'docs/data/a3-j3-slot-process.json').write_bytes(j3[J3_REPORT])
    (ROOT / 'review/assets/manufacturing/a3-j3-slot-process.svg').write_bytes(j3[J3_DRAWING])
    print(f'{components} SMT positions, 425 nets, 15 Gerbers, 656 drills/slots and {PAD_COUNT} Type VII vias')


if __name__ == '__main__':
    build()
