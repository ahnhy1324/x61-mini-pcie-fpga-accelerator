"""Package the verified compact-flash A3 design for supplier quotation."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_a3_first_article_rfq import BOM, CPL, parse_csv, thermal_cam_probes
from check_a3_j3_process import j3_process
from check_a3_pcie_startup import CSV_FIELDS, dnp_refs, inspect_a3
from check_a3_stencil import preview as stencil_preview, screen
from check_a3_thermal_captures import WAVEFORM_COLUMNS, audit_first_article
from check_a3_usb_probes import build as usb_probes
from check_a3_usb_startup import run as check_usb_startup
from check_card_core_monitor_connectivity import read_netlist
from check_card_direct_monitor import check_review_nets
from current_manufacturing_budget import build as budget
from gerbonara import GerberFile
from gerbonara.graphic_objects import Flash
from gerbonara.utils import MM


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'review/a3-spi-bias/A3-SPI-BIAS-ENGINEERING.zip'
PRIOR = ROOT / 'review/a3-60r-first-article-rfq.zip'
OUTPUT = ROOT / 'review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip'
REPORT = ROOT / 'docs/data/a3-spi-first-article-budget.json'
MANUFACTURING = ROOT / 'docs/manufacturing'
FLASH_SOURCE = 'https://www.lcsc.com/product-detail/FLASH_Winbond-Elec-W25Q32JWUUIQ_C2760370.html'
FLASH_OFFER = {'mpn': 'W25Q32JWUUIQ', 'tiers_usd': [[1, '3.2908'], [10, '2.8832'], [30, '2.6288']],
               'source': FLASH_SOURCE, 'availability': 'indexed_catalog_price_no_lot_reserved',
               'minimum': 1, 'multiple': 1}
EDGE = 'CAM/x61_accel-Edge_Cuts.gbr'


def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode('utf-8')


def zip_bytes(files):
    data = BytesIO()
    with ZipFile(data, 'w', ZIP_DEFLATED, compresslevel=7) as archive:
        for name, contents in sorted(files.items()):
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED, compresslevel=7)
    return data.getvalue()


def landmarks(data, *, ref, attribute):
    art = GerberFile.from_string(data.decode('ascii'))
    return Counter(repr(item.converted(MM)) for item in art.objects
                   if isinstance(item, Flash) and item.attrs.get(attribute, ('',))[0] == ref)


def checked_coupons(files, prior, native, edge):
    for filename in ('A3-C1-mask-coupon.zip', 'A3-C2-via-coupon.zip',
                     'A3-C3-edge-coupon.zip', 'A3-C4-tdr-coupon.zip'):
        member = f'Coupon/{filename}'
        with ZipFile(BytesIO(prior.read(member))) as coupon:
            assert coupon.testzip() is None
            files[member] = prior.read(member)
            if filename.startswith('A3-C1'):
                c1 = json.loads(coupon.read('Checks/C1-geometry.json'))
                assert c1['top_copper_diameter_mm'] == .4 and c1['top_test_opening_mm'] == .3
            if filename.startswith('A3-C2'):
                members = {name: coupon.read(name) for name in coupon.namelist()}
                name = 'Checks/C2-geometry.json'
                c2 = json.loads(members[name])
                assert c2['paired_samples'] == native['C2_pairs']
                c2['sample_rows'] = native['C2_samples']
                members[name] = json_bytes(c2)
                files[member] = zip_bytes(members)
                files['Checks/C2-paired-web-measurement.csv'] = members['Checks/C2-paired-web-measurement.csv']
            if filename.startswith('A3-C3'):
                c3 = json.loads(coupon.read('Checks/C3-geometry.json'))
                assert c3['matched_product_contacts'] == sum(len(f['fingers']) for f in edge['faces'].values()) == 52
                assert c3['key_width_mm'] == edge['key_opening_mm'] == 1.5
                assert c3['key_depth_mm'] == edge['key_profile_cam']['depth_from_leading_edge_mm']
            if filename.startswith('A3-C4'):
                c4 = json.loads(coupon.read('Checks/C4-geometry.json'))
                stack = json.loads(files['Checks/Stack.json'])
                assert c4['copper_layers'] == list(stack['copper_order'])
                expected = {100: (.125, .200), 90: (.143, .150)}
                for row in c4['structures'].values():
                    width, gap = expected[row['target_ohms']]
                    assert (row['gerber_width_mm'], row['gerber_gap_mm']) == (width, gap)
                for name in ('Checks/C4-TDR-results.csv', 'Checks/C4-geometry.json'):
                    files[name] = coupon.read(name)


def build(work, output, budget_output, *, source_path=SOURCE):
    with ZipFile(source_path) as source, ZipFile(PRIOR) as prior:
        assert source.testzip() is None
        files = {name: source.read(name) for name in source.namelist()}
        proof = json.loads(files['Checks/A3-SPI-bias-verification.json'])
        assert (proof['placements'], proof['nets'], proof['filled_vias']) == (275, 425, 166)
        for name in ('erc', 'drc', 'unconnected', 'schematic_parity'):
            assert proof[name] == 0
        bom = parse_csv(files[BOM], 'Reference')
        places = parse_csv(files[CPL], 'Ref')
        assert bom.keys() == places.keys() and len(bom) == 275
        assert all(row['Value'] == places[ref]['Val'] and
                   row['Footprint'].endswith(':' + places[ref]['Package']) for ref, row in bom.items())
        assert {bom[ref]['Quote MPN'] for ref in ('FB3', 'FB4', 'FB5')} == {'MPZ1608Y600BTD25'}
        assert not {'R1', 'R2', 'C166'} & bom.keys()
        assert proof['drills_and_slots'] == 656
        for layer, attr in (('F_Cu', '.P'), ('F_Mask', '.C'), ('F_Paste', '.C')):
            name = 'CAM/x61_accel-' + layer + '.gbr'
            sights = landmarks(files[name], ref='U1', attribute=attr)
            assert sights == landmarks(prior.read(name), ref='U1', attribute=attr) and sights.total() == 381
        assert proof['CAM_delta']['x61_accel-Edge_Cuts.gbr']['added'] == 0
        assert proof['CAM_delta']['x61_accel-Edge_Cuts.gbr']['removed'] == 0

        independent = ('A3-contact-edge-audit.json', 'A3-drill-envelope.json', 'A3-first-article-fit.json',
                       'A3-native-rfq-checks.json')
        for name in independent:
            files['Checks/' + name] = (work / 'Checks' / name).read_bytes()
        for name in ('A3-first-article-fit.svg', 'A3-compensated-hole-spacing.svg'):
            files['Drawings/' + name] = (work / 'Drawings' / name).read_bytes()
        files['CAM/A3-small-via-review.csv'] = (work / 'CAM/A3-small-via-review.csv').read_bytes()
        native = json.loads(files['Checks/A3-native-rfq-checks.json'])
        fit = json.loads(files['Checks/A3-first-article-fit.json'])
        edge = json.loads(files['Checks/A3-contact-edge-audit.json'])
        drills = json.loads(files['Checks/A3-drill-envelope.json'])
        pcb = files['Hardware/Card/x61_accel.kicad_pcb']
        assert edge['source_PCB_sha256'] == drills['source_PCB_sha256'] == native['assembly']['sha256'] == sha256(pcb).hexdigest()
        assert fit['fitted'] == 275 and not fit['X61_cavity_measured']
        assert drills['excellon_holes_and_slots'] == 656 and drills['cam_copper_layers_cross_checked'] == 8
        assert edge['filled_vias_CAD_drill_mm'] == {'0.15': 38, '0.2': 128}
        stack = json.loads(files['Checks/Copper-reference.json'])['stack_profile']
        prior_stack = json.loads(prior.read('Checks/A3-TPS3898-contact-edge-audit.json'))
        for key in ('Cu_and_dielectric_mm', 'body_with_mask_mm', 'nominal_contact_with_minimum_Au_Ni_mm'):
            assert edge[key] == prior_stack[key]
        files['Checks/Stack.json'] = json_bytes(stack)
        checked_coupons(files, prior, native, edge)
        for member in ('Drawings/A3-requested-stack-and-contact-profile.svg', 'Drawings/A3-contact-bevel.svg',
                       'Drawings/A3-C3-bevel-nominal.step', 'Checks/A3-C3-bevel-measurement.csv',
                       'Checks/A3-C3-bevel-geometry.json', 'outer-pair-tdr.md'):
            files[member] = prior.read(member)

        # Verify the existing USB startup model against the exact fitted netlist.
        xml = files['Checks/net.xml']
        caps = json.loads((ROOT / 'docs/data/card-capacitor-characteristics.json').read_bytes())['parts']
        usb_startup, _, _ = check_usb_startup(BytesIO(xml), caps, include_overlap=True)
        assert usb_startup == json.loads(prior.read('Checks/A3-USB-startup.json'))
        files['Checks/A3-USB-startup.json'] = json_bytes(usb_startup)
        files['Assembly/A3-60R-assembly.step'] = files.pop('Assembly/A3-SPI-bias-assembly.step')
        files.update(j3_process(files.__getitem__))
        usb_map, usb_art = usb_probes(source_path)
        assert usb_map['STEP_components_matched_to_CPL'] == 275
        files['Checks/A3-USB-probe-map.json'] = json_bytes(usb_map)
        files['Drawings/A3-USB-probe-map.svg'] = usb_art.encode('utf-8')

        nets, parts = read_netlist(BytesIO(xml))
        files['Checks/A3-JTAG-USB-isolation.json'] = json_bytes(check_review_nets(nets))
        startup = inspect_a3(nets, parts, dnp_refs(xml))
        startup['netlist_source'] = 'Checks/net.xml'
        files['Checks/A3-power-thresholds-and-timing.json'] = json_bytes(startup)
        files['Checks/A3-PCIe-startup-capture-empty.csv'] = (','.join(CSV_FIELDS) + '\n').encode()
        thermal = audit_first_article(BytesIO(xml), bom)
        thermal['copper_and_mask_flash_locations'] = thermal_cam_probes(files, thermal['probe_nodes'])
        files['Checks/A3-thermal-waveform-probes.json'] = json_bytes(thermal)
        files['Checks/A3-thermal-waveform-empty.csv'] = (','.join(WAVEFORM_COLUMNS) + '\n').encode()

        def raw_paste(member):
            return files['Checks/Raw-' + Path(member).name.removeprefix('x61_accel-')]

        stencil = screen(files.__getitem__, raw_paste, expected_filled_vias=166)
        assert all(stencil[name] == files[name] for name in stencil if name.startswith('CAM/'))
        files['Drawings/A3-stencil-screen.svg'] = stencil_preview(stencil, files[EDGE])
        assembly = native['assembly']
        assert {row['ref'] for row in assembly['smts']} == bom.keys()
        assert assembly['smt_joints'] == 1189 and assembly['manual_joints'] == 4
        budget_data = budget(a3_source=source_path, a3_assembly={
            'sides': assembly['smd_sides'], 'smt_joints': assembly['smt_joints'],
            'manual_joints': assembly['manual_joints'], 'xray_per_board': 21,
        }, new_offers=(FLASH_OFFER,))
        budget_data['price_scope'] = ('Historical PCBWay board and freight allowance, separately modeled assembly, '
                                      'and public/reference part prices. Full reels and factory exceptions excluded.')
        files['Checks/A3-planning-budget.json'] = json_bytes(budget_data)
        files['Checks/first-article-configuration.json'] = json_bytes({
            'status': 'RFQ_ONLY_SUPPLIER_CAM_AND_PHYSICAL_QUALIFICATION_PENDING',
            'source': source_path.name, 'placements': len(places), 'nets': len(nets),
            'copper_layers': 8, 'hole_and_slot_count': 656, 'type_vii': 166,
            'flash': bom['U6']['Quote MPN'], 'ipc_test_records': proof['electrical_test_records'],
            'assembly_foil_mm': .08,
        })
        files['START-HERE-A3-SPI-FIRST-ARTICLE.md'] = (MANUFACTURING / 'a3-spi-factory-rfq.md').read_bytes()
        files.pop('START-HERE.md')
        files['a3-j3-assembly.md'] = prior.read('a3-j3-assembly.md')
        for name in ('a3-usb-first-article.md', 'a3-rail-first-article.md', 'a3-thermal-first-article.md'):
            if name == 'a3-usb-first-article.md':
                docs_url = 'https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/'
                guide = (MANUFACTURING / name).read_text(encoding='utf-8')
                for source, target in {
                    '../../review/assets/manufacturing/a3-usb-probe-map.svg': 'Drawings/A3-USB-probe-map.svg',
                    '../data/a3-usb-probe-map.json': 'Checks/A3-USB-probe-map.json',
                    '../emi-noise-layout.md': docs_url + 'emi-noise-layout.md',
                    'a3-usb-r131-rework.md': docs_url + 'manufacturing/a3-usb-r131-rework.md',
                }.items():
                    guide = guide.replace(f']({source})', f']({target})')
                guide = guide.encode('utf-8')
            else:
                guide = prior.read(name)
            files[name] = guide
        for name in ('Drawings/A3-rail-sense-probes.svg', 'Drawings/A3-thermal-probe-map.svg',
                     'Checks/A3-power-probes.json', 'scripts/check_a3_thermal_captures.py'):
            files[name] = prior.read(name)

    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / output.name
        staging.write_bytes(zip_bytes(files))
        with ZipFile(staging) as archive:
            assert archive.testzip() is None and set(archive.namelist()) == files.keys()
        staging.replace(output)
    budget_output.write_bytes(json_bytes(budget_data))
    return budget_data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path, help='Folder with the independent KiCad and assembly verification output')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--budget', type=Path, default=REPORT)
    args = parser.parse_args()
    data = build(args.work, args.output, args.budget)
    for lot in data['boards']['A3']['lots']:
        print(lot['quantity'], lot['assembly_model_usd'], lot['planning_usd_range'])
