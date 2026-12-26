"""Verify a single post-assembly R173 substitution on an existing A3 NTC card."""
import argparse
from io import BytesIO
import json
from math import isclose
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from a3_ntc_thermal_model import analyze
from build_a3_fast_ct_trial import A3_NTC_QUOTE, NATIVE_PREFIXES, cam_evidence, export_checks
from build_a3_first_article_rfq import BOM, CPL, csv_bytes, parse_csv, verify_variant
from build_a3_spi_first_article_rfq import json_bytes, zip_bytes
from check_a3_bare_board_test import aperture_shape, read_gerber
from check_a3_pcie_startup import dnp_refs, require_pins
from check_a3_stencil import Flash, MM
from check_a3_x61_fit import read_step
from check_card_core_monitor_connectivity import read_netlist


ROOT = Path(__file__).resolve().parents[1]
OUT = A3_NTC_QUOTE.parent
STEM = 'A3-NTC-R173-rework'
GUIDE = ROOT / 'docs/manufacturing/a3-ntc-r173-rework.md'
REFERENCE = 'RT0402BRD0757K6L'
OPTION = 'RT0402BRD0771K5L'
VALUE = '71.5k 0.1%'
URL = 'https://www.digikey.com/en/products/detail/yageo/RT0402BRD0771K5L/1069384'
REWORK = {'R173': (REFERENCE, OPTION, VALUE, 'YAGEO', URL)}
SCHEMATIC = 'Hardware/Card/thermal_window.kicad_sch'
PCB = 'Hardware/Card/x61_accel.kicad_pcb'
BOM_NAME = 'Assembly/A3-NTC-BOM-QUOTATION.csv'
CPL_NAME = 'Assembly/A3-NTC-CPL-QUOTATION.csv'


def stage(work, baseline):
    native = {k: v for k, v in baseline.items() if k.startswith(NATIVE_PREFIXES) and not k.endswith('/')}
    for name in (SCHEMATIC, PCB):
        data = native[name]
        assert data.count(REFERENCE.encode()) == 2 and data.count(b'57.6k 0.1%') == 1
        data = data.replace(REFERENCE.encode(), OPTION.encode()).replace(b'57.6k 0.1%', VALUE.encode())
        if name == SCHEMATIC:
            old = b'Default R173: 59.8 C trip / 49.8 C restart (TH1).'
            assert data.count(old) == 1
            data = data.replace(old, b'R173 trial only. TH1 trip 65.6 C / restart 55.5 C.')
        native[name] = data
    for name, data in native.items():
        path = work/name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
    return native


def export(cli, work):
    with ZipFile(A3_NTC_QUOTE) as package:
        baseline = {k: package.read(k) for k in package.namelist()}
    native = stage(work, baseline)
    stem = (work/PCB).with_suffix('')
    export_checks(cli, stem, work)
    subprocess.run([cli,'sch','export','pdf','--pages','18','-o',work/'thermal.pdf',
                    stem.with_suffix('.kicad_sch')],check=True)
    subprocess.run([cli,'pcb','export','step','--force','--no-dnp','--subst-models','--cut-vias-in-body',
                    '-o',work/'reworked.step',stem.with_suffix('.kicad_pcb')],check=True)
    return native, baseline


def measurement(files, work):
    reference = work/'original.step'
    reference.write_bytes(files['Assembly/A3-NTC-assembly.step'])
    laminate, parts = read_step(reference)
    board, revised = read_step(work/'reworked.step')
    assert board == laminate and revised.keys() == parts.keys()
    assert all(revised[ref][1] == part[1] for ref,part in parts.items())
    assert set(parts) == set(parse_csv(files[CPL_NAME], 'Ref'))
    bodies = {ref: (x0,-y1,x1,-y0) for ref,(_, (x0,y0,z0,x1,y1,z1)) in parts.items()
              if z0 < 0 and x1 > 124.5 and -y1 < 101 and -y0 > 92}
    from shapely.geometry import box
    target = box(*bodies['R173'])
    assert isclose(target.centroid.x,128.94) and isclose(target.centroid.y,95.74)
    gaps = {ref: round(target.distance(box(*body)),5) for ref,body in bodies.items() if ref != 'R173'}
    openings, pads = {}, {}
    for layer in ('B_Cu','B_Mask','B_Paste'):
        flashset = {}
        for item in read_gerber(files, layer):
            if not isinstance(item,Flash) or not item.polarity_dark:
                continue
            item = item.converted(MM)
            ref = item.attrs.get('.P' if layer == 'B_Cu' else '.C',('',))[0]
            if ref in bodies:
                flashset.setdefault(ref,[]).append(aperture_shape(item))
                if layer == 'B_Cu' and ref == 'R173':
                    pads[item.attrs['.P'][1]] = [item.x, -item.y, item.attrs['.N'][0]]
        assert len(flashset['R173']) == 2
        openings[layer] = flashset
    assert pads == {'1':[128.94,95.23,'VIN_PROTECTED'], '2':[128.94,96.25,'THERM_HOT_REF']}
    for a in openings['B_Cu']['R173']:
        for layer in ('B_Mask','B_Paste'):
            assert min(a.symmetric_difference(b).area for b in openings[layer]['R173']) < 1e-7
    masks = openings['B_Mask']
    mask_gaps = {ref: round(min(a.distance(b) for a in masks['R173'] for b in masks[ref]),5)
                 for ref in ('C151','U45')}
    result = {'STEP_unchanged_bounds':len(parts), 'nominal_body_gaps_mm':gaps,
              'R173_to_board_edge_mm': round(board[3]-target.bounds[2],5),
              'R173_to_edge_center_mm': round(board[3]-target.centroid.x,5),
              'B_Mask_aperture_gap_mm':mask_gaps, 'R173_pad_xy_mm_net':pads,
              'apertures_matching_copper_mask_paste':2, 'underside_STEP_boxes_mm':bodies}
    return result, masks


def diagram(geometry, masks):
    # Plot the actual solder mask and STEP body envelopes in the operator's view.
    from html import escape
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="670" viewBox="0 0 1100 670">',
           '<title>A3 NTC underside R173 rework</title>',
           '<rect width="1100" height="670" fill="#f1f5f7"/>']
    ink, muted, accent = '#132c40', '#465e70', '#ac410a'
    def text(x,y,line,size=17,color=ink,weight=400,anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-family="Segoe UI,Arial,sans-serif" font-size="{size}" '
                   f'fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(line)}</text>')
    text(24,38,'A3 NTC   /   R173 thermal trip setting',26,ink,700)
    text(24,68,'UNDERSIDE   •   USB-C at top, gold fingers at bottom   •   View from outside the card',16,muted,600)
    svg.append('<rect x="24" y="94" width="480" height="544" fill="#122737" rx="9"/>'
               '<rect x="85" y="94" width="419" height="544" fill="#16565b"/>')
    def point(x,y):
        return 85+(130-x)*85, 94+(y-93.88)*85
    svg.append('<clipPath id="view"><rect x="85" y="94" width="419" height="544"/></clipPath>'
               '<g clip-path="url(#view)">')
    for ref, shapes in masks.items():
        for shape in shapes:
            pairs = (point(x,-y) for x,y in shape.exterior.coords)
            poly = ' '.join(f'{x:.2f},{y:.2f}' for x,y in pairs)
            svg.append(f'<polygon points="{poly}" fill="#d3bc86"/>')
    for ref, (x0,y0,x1,y1) in geometry['underside_STEP_boxes_mm'].items():
        x,y = point(x1,y0)
        w,h = (x1-x0)*85,(y1-y0)*85
        color = '#ffb469' if ref == 'R173' else '#102e41'
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{color}" stroke="white" stroke-width="1.3"/>')
        if ref in ('U45','C144','R174','C151','R61','R173'):
            tx,ty = x+w/2,y+h/2
            if h>w:
                svg.append(f'<g transform="rotate(-90 {tx} {ty})">')
            text(tx,ty+5,ref,14 if ref!='U45' else 22,ink if ref=='R173' else 'white',700,'middle')
            if h>w:
                svg.append('</g>')
    svg.append('</g><path d="M85 94V638" stroke="#8ed7dd" stroke-width="2"/>'
               '<path d="M87 252H143l-10 -7m10 7l-10 7" fill="none" stroke="#ffb469" stroke-width="3"/>'
               '<g transform="rotate(-90 61 475)">')
    text(61,475,'LEFT BOARD EDGE',15,'white',600)
    svg.append('</g>')
    text(114,345,'R173',20,'#ffcb91',700)
    text(114,368,'0402',15,'white')
    text(532,115,'Only replace R173',23,ink,700)
    text(532,150,'Control     57.6 kΩ     59.8 °C off     49.8 °C restart',18,ink,600)
    text(532,182,'Trial          71.5 kΩ     65.6 °C off     55.5 °C restart',18,accent,700)
    text(532,215,'Yageo RT0402BRD0771K5L    /    0.1%    /    1.00 × 0.50 mm',16,muted)
    text(532,243,'Keep R172 at 464 kΩ and R174 at 10 kΩ.',17)
    text(532,296,'Check the neighboring parts',21,ink,700)
    text(532,329,'R173 center    1.06 mm from the edge',17)
    text(532,358,'KiCad XY         128.940, 95.740 mm    /    B.Cu',17)
    for y,ref in [(394,'C151'),(423,'U45')]:
        body = geometry['nominal_body_gaps_mm'][ref]
        pad = geometry['B_Mask_aperture_gap_mm'][ref]
        text(532,y,f'{ref:5}     {body:.2f} mm body gap     /     {pad:.3f} mm mask gap',17)
    text(532,455,'Gold shows mask openings. Outlines are nominal STEP bodies.',15,muted)
    text(532,482,'Allow for placement error and solder fillets. Inspect under magnification.',15,muted)
    text(532,535,'Check thermal margin before substitution',21,accent,700)
    text(532,569,'The 71.5 kΩ trial leaves 7.70 °C for the junction-to-sensor',17)
    text(532,596,'difference, additional heating after trip and measurement error.',17)
    text(532,626,'Sensor setpoints are nominal. Junction design target ≤ 75 °C.',16,muted)
    return ('\n'.join(svg)+'</svg>\n').encode()


def finish(work, native, baseline):
    baseline[BOM], baseline[CPL] = baseline[BOM_NAME], baseline[CPL_NAME]
    comparison, counts = cam_evidence(work, baseline)
    bom, cpl, proof = verify_variant(work, comparison, REWORK, URL, sheets=18, net_count=429)
    xml = (work/'net.xml').read_bytes()
    nets, parts = read_netlist(BytesIO(xml))
    assert dnp_refs(xml) == dnp_refs(baseline['Checks/net.xml'])
    assert len(bom) == len(cpl) == 286
    require_pins(nets, 'THERM_HOT_REF', 'R173.2 R174.1 U45.2', exact=True)
    require_pins(nets, 'VIN_PROTECTED', 'R173.1 U45.8')
    require_pins(nets, 'GND', 'R174.2')
    for ref, mpn in (('R172','ERJ-2RKF4643X'),('R174','RT0402BRD0710KL'),
                     ('R173',OPTION),('TH1','NCU15WF104F6SRC'),('U45','TLV1812DSGR')):
        assert bom[ref]['Quote MPN'] == mpn == parts[ref][2]
    assert cpl['R173']['Side'] == 'bottom' and cpl['R173']['Val'] == VALUE
    original = parse_csv(baseline[CPL_NAME], 'Ref')['R173']
    assert cpl['R173'] == dict(original, Val=VALUE)
    probe_file = 'Checks/A3-NTC-thermal-probes.json'
    probes = json.loads(baseline[probe_file])
    assert probes['verified_fitted_parts']['R173'] == REFERENCE
    assert probes['R173']['alternate_MPN'] == OPTION
    probes['verified_fitted_parts']['R173'] = probes['R173'].pop('alternate_MPN')
    probes['R173']['original_MPN'] = REFERENCE
    assert all(bom[ref]['Quote MPN'] == mpn for ref,mpn in probes['verified_fitted_parts'].items())
    profiles = probes['profiles']
    for profile in profiles.values():
        model = analyze(hot_divider_top_ohms=profile['R173_ohms'])
        assert model['temperatures'] == profile['thresholds_c']
        profile['fault_margins_mV'] = model['residual_differential_margin_mV']
    proof['profiles'] = profiles
    proof['CAM_object_counts'] = counts
    proof['nominal_divider_fraction'] = {k: 10000/(10000+p['R173_ohms']) for k,p in profiles.items()}
    proof['physical'], masks = measurement(baseline, work)
    assert proof['physical']['R173_to_edge_center_mm'] == 1.06
    assert proof['physical']['B_Mask_aperture_gap_mm'] == {'C151': .48, 'U45': .645}
    proof['scope'] = 'Post-assembly trial on the main A3 NTC card. No manufacturing change or measured thermal qualification.'
    art = diagram(proof['physical'], masks)
    from pypdf import PdfReader
    pages = PdfReader(work/'A3-small-lot-schematic.pdf').pages
    assert len(pages) == 18
    selected, = PdfReader(work/'thermal.pdf').pages
    for page in (pages[-1], selected):
        text = ''.join(page.extract_text().split())
        assert all(k in text for k in ('thermal_window.kicad_sch','71.5k','65.6C','55.5C','464k'))
        assert '57.6k' not in text
    files = {**native,'START-HERE.md':GUIDE.read_bytes().split(b'<!-- online -->')[0],
             'Rework/R173-only.csv':csv_bytes({'R173':bom['R173']}),
             'Rework/BOM-after.csv':csv_bytes(bom),'Rework/CPL-after.csv':csv_bytes(cpl),
             'Rework/R173-location.svg':art, 'Checks/net.xml':xml,
             probe_file:json_bytes(probes), 'Checks/R173.json':json_bytes(proof),
             'Checks/ERC.json':(work/'erc.json').read_bytes(),
             'Checks/DRC.json':(work/'drc.json').read_bytes(),
             'Review/R173-thermal-sheet18.pdf':(work/'thermal.pdf').read_bytes(),
             'Review/A3-NTC-71k5.pdf':(work/'A3-small-lot-schematic.pdf').read_bytes()}
    for member in ('Checks/A3-NTC-thermal-first-article.md','Checks/A3-NTC-thermal-temperatures.csv',
                   'Checks/A3-NTC-thermal-inhibit-waveform.csv','Checks/check_a3_thermal_captures.py',
                   'Drawings/A3-NTC-thermal-probe-map.svg'):
        files[member] = baseline[member]
    bundle = zip_bytes(files)
    with ZipFile(BytesIO(bundle)) as package:
        assert package.testzip() is None
    (OUT/'A3-NTC-R173-71K5-REWORK.zip').write_bytes(bundle)
    (ROOT/'docs/data/a3-ntc-r173-rework.json').write_bytes(json_bytes(proof))
    (OUT/(STEM+'.svg')).write_bytes(art)
    print('R173 rework checked',len(bom),'components',len(nets),'nets',len(counts),'CAM layers')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli',type=Path,default=Path('kicad-cli'))
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Validation requires assertions')
    with TemporaryDirectory(dir=ROOT/'build') as tmp:
        finish(Path(tmp), *export(args.cli,Path(tmp)))
