"""Prepare the B1.11 combined carrier with a reworkable Mini reset comparison."""
import argparse
from collections import Counter
from math import dist
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from io import BytesIO
from zipfile import ZipFile

import pcbnew as pcb

from build_b1_10_populations import (ROOT, TIMER_NATIVE, TIMER_REVIEW, annotate_sheet, csv_bytes, csv_rows,
    dnp_refs, drill_positions, export, fitted_bom, identical_plot, json_bytes,
    read_netlist, verify_timer_assembly, zip_bytes)
from check_a3_ntc_b1_interface import A3, checked_release, end_to_end
from check_a3_pcie_startup import (B1_RESET_NETS, B1_RESET_SUPPLIES, CSV_FIELDS, inspect_a3,
    require_pins, verify_ntc_assembly)
from audit_card_environment import Measurements
from check_b1_10_channels import electrical_test, repair_via_masks, verify_channels, via_mask_flags
from check_a3_stencil import GerberFile, Flash
from b1_mini_startup import CONTROL as OLD, TRIAL as NEW, EXTRA, scenarios


SOURCE = TIMER_REVIEW / 'B1.11-POPULATION-OPTIONS.zip'
PREFIX = 'MINI-3V3-CEM-AUX/'
DEST = TIMER_REVIEW / 'B1.11-MINI-10NF-TRIAL.zip'
GUIDE = ROOT / 'docs/manufacturing/b1-11-mini-startup.md'
EVIDENCE = ROOT / 'docs/data/b1-11-mini-startup.json'
DRAWING = TIMER_REVIEW / 'B1.11-Mini-startup.png'


def stage(folder, base):
    stem = folder / TIMER_NATIVE
    files = {k: v for k, v in base.items() if k.startswith(('hardware/', 'review/3d/vendor/'))}
    for name, data in files.items():
        path = folder / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)

    def revise(file, changes):
        path = stem.parent / file
        data = path.read_bytes()
        for before, after in changes.items():
            assert data.count(before.encode()) == 1, (path, before)
            data = data.replace(before.encode(), after.encode())
        path.write_bytes(data)
        files[path.relative_to(folder).as_posix()] = data

    revise(stem.name + '.kicad_pcb', {OLD[0]: NEW[0]})
    revise('mini_power_monitor.kicad_sch', {
        OLD[0]: NEW[0],
        'https://yageogroup.com/download/specsheet/' + OLD[1]:
            'https://www.tme.eu/Document/bdcf8f99ecb5a09abb7e4a7a08a2b891/C0603C103F3GACTU.pdf',
        OLD[1]: NEW[1],
        'MINI-3V3 population. Only the Mini 3.3 V rail is required.':
            'MINI-3V3 / 10 nF trial. Only the Mini 3.3 V rail is required.',
        'C12 sets U6 recovery. Verify 3.3 V and REFCLK before PERST# releases at TP2.':
            'C12 = 10 nF. Compare R27.2 and TP2 against TP9, Pi RST_B and REFCLK.',
    })
    revise('mini_socket.kicad_sch', {
        'See sheet 7 for the 1.5 nF timer. Compare R18.1, TP1 and R27.2 with TP2.':
            'See sheet 7 for the 10 nF trial. Compare R18.1, TP1 and R27.2 with TP2.',
    })
    revise(stem.name + '.kicad_sch', {
        'B1.11 / MINI-3V3 + CEM-AUX / C12 = 1.5 nF': 'B1.11 / MINI-3V3 + CEM-AUX / C12 = 10 nF TRIAL',
        'JM1 requires 3.3 V. C12 = 1.5 nF': 'JM1 3.3 V reset delay with C12 = 10 nF',
    })
    path = stem.parent/'mini_power_monitor.kicad_sch'
    data = annotate_sheet(path.stem, path.read_bytes(), [
        (25.4, 135, 1.6, 'Assembly and supply'),
        (163.83, 135, 1.6, 'U6 timing comparison'),
        (163.83, 147.32, 1.3, 'C12 on B1 only. Keep A3 C12 unchanged.'),
        (163.83, 154.94, 1.3, 'Control 1.5 nF / 18 ms typical. Trial 10 nF / about 120 ms.'),
        (163.83, 162.56, 1.3, 'Measure U6.5 at R27.2. Leave the RT node unprobed.'),
        (163.83, 175.26, 1.25, 'Timer starts at the divider threshold, possibly before 3.003 V.'),
        (163.83, 181.61, 1.05, 'A pre-powered DUT may already have completed this delay.'),
        (274.32, 135, 1.6, 'Sheet 2 / U3 release conditions'),
        (274.32, 147.32, 1.3, 'R18.1     Pi RST_B'),
        (274.32, 154.94, 1.3, 'TP1        Pi PWR_EN'),
        (274.32, 162.56, 1.3, 'R27.2     M_RAILS_OK'),
        (274.32, 175.26, 1.25, 'TP2 / JM1.22 rises after all three inputs are HIGH.'),
        (274.32, 181.61, 1.05, 'Verify clock setup separately. U3 does not sense REFCLK.'),
    ])
    path.write_bytes(data)
    files[path.relative_to(folder).as_posix()] = data
    return files


def make_exports(cli, folder):
    stem = folder / TIMER_NATIVE
    export(cli, folder, stem, 'B1.11')
    subprocess.run([cli, 'pcb', 'export', 'ipcd356', '-o', folder/'raw.ipc',
                    stem.with_suffix('.kicad_pcb')], check=True)


def original_files():
    with ZipFile(SOURCE) as package:
        return {k[len(PREFIX):]: package.read(k) for k in package.namelist() if k.startswith(PREFIX)}


def verify_cam(folder, board, base):
    files, plots = {}, {}
    for k, prior in base.items():
        if not k.startswith('CAM/') or k.endswith('.ipc'):
            continue
        data = (folder / k).read_bytes()
        if k.endswith('.gbr'):
            assert identical_plot(data, prior), k
            plots[Path(k).stem.split('-')[-1]] = GerberFile.from_string(data.decode())
        elif k.endswith('.drl'):
            assert drill_positions(data) == drill_positions(prior), k
        else:
            assert k.endswith('.gbrjob')
            job = json.loads(data)
            assert {entry['Path'] for entry in job['FilesAttributes']} == {
                Path(f).name for f in base if f.endswith('.gbr')}
        files[k] = data
    assert len(plots) == 11 and len(files) == 14
    flags = via_mask_flags(board, plots)
    ipc = 'CAM/B1.11.ipc'
    repair_via_masks(folder/'raw.ipc', folder/ipc, flags)
    checks = electrical_test(board, folder/ipc, flags)
    files[ipc] = (folder/ipc).read_bytes()
    assert Counter(files[ipc].splitlines()) == Counter(base[ipc].splitlines())
    channels = verify_channels(board, folder/'net.xml', plots, Measurements(board))
    return files, plots, {'identical_gerbers': len(plots), 'identical_drill_maps': 2,
                          'ipc_from_board_and_gerber_masks': checks, 'channels': channels}


def verify_assembly(folder, base, control, board):
    erc, drc = [json.loads((folder / name).read_bytes()) for name in ('ERC.json', 'DRC.json')]
    assert len(erc['sheets']) == 10 and not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations', 'unconnected_items', 'schematic_parity'))
    nets, parts = read_netlist(folder/'net.xml')
    dnp = dnp_refs((folder/'net.xml').read_bytes())
    pads = {(pad.GetParentFootprint().GetReference(), pad.GetNumber()): pad.GetNetname()
            for pad in board.GetPads() if pad.GetNumber()}
    fitted = {fp.GetReference() for fp in board.GetFootprints()
              if not fp.IsDNP() and not fp.GetAttributes() & pcb.FP_EXCLUDE_FROM_POS_FILES}
    assert control[1]['C12'] == (OLD[0], 'Capacitor_SMD:C_0603_1608Metric', OLD[1])
    assert (nets, dnp, pads, fitted) == (control[0], *control[2:])
    assert parts == dict(control[1], C12=(NEW[0], control[1]['C12'][1], NEW[1]))
    assert board.FindFootprintByReference('C12').GetValue() == NEW[0]
    assert {'R30', 'R35', 'R46'} <= dnp and {'R32', 'R33', 'R47', 'U6', 'U3', 'C12'} <= fitted
    gross = (folder/'BOM.csv').read_bytes()
    bom = fitted_bom(gross, fitted)
    raw = {row['Ref']: row for row in csv_rows((folder/'CPL.csv').read_bytes())}
    cpl = csv_bytes(list(raw['C12']), [raw[k] for k in sorted(fitted)])
    for data, filename, ref, delta in (
        (cpl, 'Assembly/CPL.csv', 'Ref', {'Val': NEW[0]}),
        (bom, 'Assembly/BOM.csv', 'References', {'Value': NEW[0], 'MPN': NEW[1]}),
        (gross, 'Verification/BOM-all.csv', 'References', {'Value': NEW[0], 'MPN': NEW[1]}),
    ):
        old = csv_rows(base[filename])
        entry, = [row for row in old if row[ref] == 'C12']
        entry.update(delta)
        assert old == csv_rows(data), filename
    shorts = {k.rsplit('/', 1)[-1]: v for k, v in nets.items()}
    assert len(shorts) == len(nets)
    for group, exact in ((B1_RESET_NETS, True), (B1_RESET_SUPPLIES, False),
                         ({'M_MON_REF': 'U6.8 U6.9 U6.10 U6.11 U6.12'}, True),
                         ({'GND': 'C12.2 U6.6 U6.17 R27.1 R29.2 R31.2 U3.2 R18.2 R19.2'}, False)):
        for net, pins in group.items():
            if net.startswith('M_') or net == 'GND':
                for pin in require_pins(shorts, net, pins, exact=exact):
                    assert pads[tuple(pin.split('.'))].rsplit('/', 1)[-1] == net
    assert parts['U6'][2] == 'LTC2962HUD#PBF' and parts['U3'][2] == 'SN74LVC1G11DBVR'
    assert parts['R27'][0] == '22k 1%'
    files = {'Verification/BOM-all.csv': gross, 'Assembly/BOM.csv': bom, 'Assembly/CPL.csv': cpl}
    files.update({'Verification/'+k: (folder/k).read_bytes() for k in ('net.xml','ERC.json','DRC.json')})
    checks = {'schematic_sheets': 10, 'erc': 0, 'drc': 0, 'unconnected': 0, 'schematic_parity': 0,
              'nets': len(nets), 'fitted': len(fitted), 'unchanged_pad_assignments': len(pads),
              'C12': {'from': list(OLD), 'to': list(NEW), 'placement': raw['C12']}}
    return files, (nets, parts, dnp, pads, fitted), checks


def crosscheck(work, cli, bench, control):
    results = {}
    for key, package in [('1nF', A3), ('330pF', A3.with_name('A3-NTC-330PF-TIMING-TRIAL.zip'))]:
        card = checked_release(work/key, cli, package, 'Hardware/Card', 'x61_accel',
                               'Checks/net.xml', 'Assembly/A3-NTC-CPL-QUOTATION.csv')
        ports = end_to_end(card, bench, mini_3v3=True, cem_aux=True)
        assert ports == end_to_end(card, control, mini_3v3=True, cem_aux=True)
        inspection = inspect_a3(*card[:3])
        fitted = verify_ntc_assembly(package, inspection, card[1])
        assert {fitted[ref]['quote_mpn'] for ref in ('C140','C143','C146')} == {
            '330pF': {'GRM0335C1E331GA01D'}, '1nF': {'GRM0335C1H102JE01D'}}[key]
        results[key] = {'package': package.name, 'nets': len(card[0]), 'fitted': len(card[-1]),
                        'C140_C143_C146': fitted['C140'], 'timer_model_ms': inspection['timer_model_ms'],
                        'A3_edge_contacts': ports['A3_edge_contacts_verified'],
                        'B1_socket_and_power_pads': ports['B1_socket_and_power_pads_verified']}
    return results


def validate(work, cli, step_python, base):
    folder = work/'trial'
    control = checked_release(work/'control', cli, SOURCE,
                              PREFIX+TIMER_NATIVE.parent.as_posix(), TIMER_NATIVE.name,
                              PREFIX+'Verification/net.xml', PREFIX+'Assembly/CPL.csv')
    stem = folder / TIMER_NATIVE
    pcb.GetSettingsManager().LoadProject(str(stem.with_suffix('.kicad_pro')))
    board = pcb.LoadBoard(str(stem.with_suffix('.kicad_pcb')))
    files, bench, checks = verify_assembly(folder, base, control, board)
    checks['cards'] = crosscheck(work, cli, bench, control)
    cam, plots, checks['fabrication'] = verify_cam(folder, board, base)
    step = 'Assembly/B1.11-assembly.step'
    (work/'B1.11-reference.step').write_bytes(base[step])
    checks['step'] = verify_timer_assembly(step_python, folder, set(), set(), files['Assembly/CPL.csv'], cam)
    files[step] = (folder/'B1.11-assembly.step').read_bytes()
    files['Review/B1.11-schematic.pdf'] = (folder/'B1.11-schematic.pdf').read_bytes()
    files.update(cam)
    return files, checks, plots, bench


def check_points(plots, bench):
    points = {}
    top = plots['F_Cu'].objects
    for name in ('R18.1', 'TP1.1', 'R27.2', 'TP2.1', 'TP9.1', 'C12.1', 'C12.2',
                 'R32.1', 'R32.2', 'R30.1', 'R30.2', 'U6.7', 'R19.1'):
        ref, pin = key = tuple(name.split('.'))
        obj, = [f for f in top if isinstance(f, Flash) and f.attrs.get('.P') == key]
        net = obj.attrs['.N'][0].split('/')[-1]
        assert net == bench[3][key].split('/')[-1]
        def aperture(layer):
            return any(isinstance(f, Flash) and f.polarity_dark and f.attrs.get('.C') == (ref,)
                       and (obj.x, obj.y) == (f.x, f.y) for f in plots[layer].objects)
        paste = aperture('F_Paste')
        assert aperture('F_Mask') and paste == (ref in bench[4]), name
        points[name] = {'xy_mm': [obj.x,-obj.y], 'net': net, 'mask_open': True, 'paste': paste}
    segments = [(o.x1, -o.y1, o.x2, -o.y2, o.aperture.diameter)
                for o in top if hasattr(o, 'x1') and o.attrs.get('.N') == ('M_RST_DELAY',)]
    fixed = [(107.25,156.9),(107.25,157.9),(108.75,159.4),(108.975,159.4)]
    assert segments == [(*a,*b,.18) for a,b in zip(fixed,fixed[1:])]
    assert list(fixed[0]) == points['U6.7']['xy_mm'] and list(fixed[-1]) == points['C12.1']['xy_mm']
    return {'F_Cu': points, 'RT_segments': segments,
            'RT_length_mm': round(sum(dist(s[:2], s[2:4]) for s in segments), 6)}


def diagram(plots, checks):
    from gerbonara.utils import Tag
    from resvg_py import svg_to_bytes
    bg, well = '#11222f', '#081822'
    light, quiet, cyan, gold, red = '#f0f6f8', '#afc5d0', '#70e1cd', '#ffce80', '#ff978d'
    colors = {'M_PI_PERST_N': gold, 'M_PWR_EN': '#aca9ff', 'M_RAILS_OK': cyan,
              'M_PERST_N': '#8acbff', 'M_RST_DELAY': red, 'M_3V3': '#f0b1e4'}
    model = checks['comparison']
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="792" viewBox="0 0 1200 792">',
             f'<rect width="1200" height="792" fill="{bg}"/>']
    def label(x, y, title, color=light, size=16, weight=400, anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" '
                     f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{title}</text>')

    label(28, 38, 'B1.11   /   Mini PCIe cold start', size=26, weight=700)
    label(1170, 36, 'C12 ON CARRIER ONLY     •     TIME MODEL     /     NO CAPTURES', gold, 15, 700, 'end')
    label(28, 68, 'Aligned starts at 0 ms. U6 controls release only when both Pi inputs are already high.', quiet)
    x0, scale = 324, 4.16
    for t in range(0,201,20):
        x = x0+t*scale
        parts.append(f'<path d="M{x} 102v196" stroke="#365061"/>')
        label(x,96,str(t),quiet,14,400,'middle')
    label(28,96,'Time from TP9 valid  /  ms',quiet,14)
    def bar(y, name, low, high, color):
        label(28, y+5, name, light, 16)
        parts.append(f'<rect x="{x0+low*scale}" y="{y-8}" width="{(high-low)*scale}" height="16" rx="4" fill="{color}"/>')
        label(x0+high*scale+9, y+5, f'{low:.2f}–{high:.2f}', color,15,700)
    for i,key in enumerate(('1500','10000')):
        bar(128+40*i, 'U6   /   C12 = '+ ('1.5 nF' if i == 0 else '10 nF'),
            *model['timer_by_pF'][key]['extrapolated_ms'], [gold,cyan][i])
    for i,key in enumerate(('1nF','330pF')):
        analog = checks['cards'][key]['timer_model_ms']
        bar(222+40*i, 'A3   /   '+('1 nF' if i == 0 else '330 pF')+'    +    33 ms init',
            *analog['lattice_tICFG_full_addition_sensitivity_ms'], ['#bcbaff','#8acbff'][i])
    label(28,324,'Time left to earliest PERST# + 20 ms after the 1 nF payload example', quiet, 16)
    for x, key, name, color in [(571,'aligned_control','1.5 nF',red),(757,'aligned_trial','10 nF',cyan),
                                (938,'slow_ramp_trial','10 nF slow ramp',red)]:
        margin = model['cases'][key]['1nF']['to_PERST_plus_20_with_full_init_ms']
        label(x,324,f'{name}    {margin:+.2f} ms',color,16,700)
    label(28,355,'Slow ramp shifts only the divider crossing by 9.54 ms. Payload excludes startup clocks, SERDES and link training.',quiet,15)
    label(28,402,'01    Pi and U3',light,20,700)
    label(429,402,'02    U6 and C12',light,20,700)
    label(845,402,'03    Probe order',light,20,700)
    top = plots['F_Cu']
    copper = str(Tag('g', list(top.svg_objects(fg='#304957', bg=well))))
    overlays = []
    for item in top.objects:
        net = item.attrs.get('.N',('',))[0].split('/')[-1]
        ref = item.attrs.get('.P',('',))[0]
        if ref in ('R30', 'R32'):
            color = '#8193a1' if ref == 'R30' else cyan
        elif ref == 'C12':
            color = red
        elif net in colors and net != 'M_3V3':
            color = colors[net]
        else:
            continue
        overlays += [str(shape.to_svg(fg=color,bg=well,tag=Tag)) for shape in item.to_primitives()]
    for x, ox, oy, width, height, marks in (
        (28,81.6,141.2,15.6,13, [('R18.1',83.9,144.7,gold),('R19.1',94.4,150.7,'#8acbff')]),
        (429,98.6,147.8,16.8,14, [('R27.2',101.3,158.6,cyan),('C12.1',106.6,160.9,red),
                                  ('R30.1',102.8,152.1,quiet),('R32.1',112.5,149,cyan)]),
    ):
        parts.append(f'<svg x="{x}" y="419" width="384" height="320" overflow="hidden" viewBox="{ox} {oy} {width} {height}">'
                     f'<rect x="{ox}" y="{oy}" width="{width}" height="{height}" fill="{well}"/>'
                     f'<g transform="scale(1,-1)">{copper}{"".join(overlays)}</g>')
        for key, tx, ty, color in marks:
            px, py = checks['probe_map']['F_Cu'][key]['xy_mm']
            parts.append(f'<line x1="{px}" y1="{py}" x2="{tx}" y2="{ty}" stroke="{color}" stroke-width=".06"/>'
                         f'<circle cx="{px}" cy="{py}" r=".17" fill="{well}" stroke="white" stroke-width=".06"/>'
                         f'<rect x="{tx-1.51}" y="{ty-.45}" width="3.02" height=".9" rx=".12" fill="{well}"/>')
            label(tx,ty+.21,{'R30.1':'R30 DNP','R32.1':'R32 FIT','C12.1':'C12'}.get(key,key),
                  color,.61,700,'middle')
        parts.append('</svg>')
    for i, (ref, role) in enumerate([('TP9.1','3.3 V valid'), ('R18.1','Pi RST_B'), ('TP1.1','Pi PWR_EN'),
                                     ('R27.2','U6 rails OK'), ('TP2.1','JM1.22 PERST#')]):
        entry = checks['probe_map']['F_Cu'][ref]
        y = 443+46*i
        label(845,y,ref,colors[entry['net']],17,700)
        label(932,y,role)
        px, py = entry['xy_mm']
        label(932,y+19,f'X {px:.3f}    Y {py:.3f} mm',quiet,14)
    label(845,683,'Use R27.2 for timing.',cyan,17,700)
    label(845,707,'Keep the RT node at C12 unprobed.',red)
    label(845,734,'Capture REFCLK separately at M CLK.',quiet,15)
    label(28,772,'Gerber X2    /    F.Cu    /    Top view, CAD origin in mm.  R19.1 shares TP2.  The REFCLK windows are outside these views.',quiet,15)
    return svg_to_bytes(svg_string=''.join(parts)+'</svg>',width=1920)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', type=Path, default=Path('kicad-cli'))
    parser.add_argument('--step-python', type=Path, required=True)
    args = parser.parse_args()
    base = original_files()
    if not __debug__:
        raise RuntimeError('Validation requires Python assertions')
    with TemporaryDirectory(dir=ROOT/'build') as tmp:
        work = Path(tmp)
        native = stage(work/'trial', base)
        make_exports(args.cli, work/'trial')
        files, checks, plots, bench = validate(work, args.cli, args.step_python, base)
        checks['probe_map'] = check_points(plots, bench)
        checks['comparison'] = scenarios(bench[1], checks['cards'])
        files.update(native)
        files['Verification/B1.11-Mini-startup.json'] = json_bytes(checks)
        files['Verification/capture-template.csv'] = (','.join(CSV_FIELDS+EXTRA)+'\n').encode()
        files['Review/'+DRAWING.name] = diagram(plots, checks)
        files['a3-ntc-inrush.md'] = (GUIDE.parent / 'a3-ntc-inrush.md').read_bytes()
        files['START-HERE.md'] = GUIDE.read_bytes().split(b'<!-- online -->')[0]
        bundle = zip_bytes(files)
        with ZipFile(BytesIO(bundle)) as package:
            assert package.testzip() is None and set(package.namelist()) == set(files)
        DEST.write_bytes(bundle)
        EVIDENCE.write_bytes(json_bytes(checks))
        DRAWING.write_bytes(files['Review/'+DRAWING.name])
        print(DEST.name, len(files), 'files', checks['nets'], 'nets', checks['fitted'], 'parts')


if __name__ == '__main__':
    main()
