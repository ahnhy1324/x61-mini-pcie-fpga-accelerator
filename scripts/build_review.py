"""Build the offline hardware review from real CAD/CAM/3D audit outputs.

Does not run FPGA software. --draft permits stale source hashes only for UI work.
Normal builds reject stale exports, absent assets and mismatched model counts.
"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit
import argparse
import hashlib
import json
import re
import zipfile
from card_stack_display import read_stack,stack_note

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'review'
DRAFT=argparse.ArgumentParser()
DRAFT.add_argument('--draft',action='store_true')
DRAFT.add_argument('--stack-preview',type=Path,help='Inspect saved card/bench stack without building review assets')
DRAFT.add_argument('--bench',action='store_true',help='Use the existing four-layer bench profile for --stack-preview')
DRAFT.add_argument('--output',type=Path,help='Write --stack-preview JSON here')
DRAFT.add_argument('--refresh-index',action='store_true',help='Rebuild the page from the saved bench data and low-profile A3 package')
args=DRAFT.parse_args();draft=args.draft
if args.stack_preview:
    stack=read_stack(args.stack_preview,card=not args.bench)
    text=json.dumps({'stack':stack,'stackNote':stack_note(stack,card=not args.bench)},ensure_ascii=False,indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text,encoding='utf8',newline='\n')
    print(text);raise SystemExit(0)
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def check_package_sheets(sheet_index, key, expected_count, native, directory, pdf_folder, member=None):
    sheets = next(project for project in sheet_index['projects'] if project['id'] == key)
    package = REVIEW / sheets['schematic']
    pdf = REVIEW / sheets['pdf']
    if len(sheets['pages']) != expected_count:
        raise ValueError(f'Regenerate the {key} sheet index')
    with zipfile.ZipFile(package) as archive:
        if pdf.read_bytes() != archive.read(f'{pdf_folder}/{member or pdf.name}'):
            raise ValueError(f'{key}: published PDF differs from the package')
        for page in sheets['pages']:
            if not (REVIEW / page['path']).is_file() or page['source'] != sheets['schematic']:
                raise ValueError(f'{key}: wrong source or missing preview on page {page["page"]}')
        if native is None:
            sources = {name for name in archive.namelist() if name.startswith(directory+'/') and name.endswith('.kicad_sch')}
            if sources != {directory+'/'+page['sheet'] for page in sheets['pages']}:
                raise ValueError(f'{key}: sheet list differs from packaged KiCad sources')
            return sheets
        for original in sorted(native.glob('*.kicad_sch')):
            if key.startswith('card-a3') and original.name == 'filters.kicad_sch':
                continue
            if key == 'card-a3-spi' and original.name == 'configuration.kicad_sch':
                continue
            if (original.read_bytes().replace(b'\r\n', b'\n')
                    != archive.read(f'{directory}/{original.name}').replace(b'\r\n', b'\n')):
                raise ValueError(f'{key}: update the KiCad package after editing {original.name}')
        if key.startswith('bench-'):
            pcb = native / 'pcie_interface_bench.kicad_pcb'
            if pcb.read_bytes().replace(b'\r\n', b'\n') != archive.read(f'{directory}/{pcb.name}').replace(b'\r\n', b'\n'):
                raise ValueError(f'{key}: update the CAM and KiCad package after editing the PCB')
    return sheets


def check_socket_review():
    folder = REVIEW / 'x61-cn10-m1'
    fit = read(ROOT / 'docs/data/a3-ntc-r4-fit.json')
    edge = read(ROOT / 'docs/data/a3-ntc-r4-edge.json')
    if fit['revision'] != 'A3 NTC ' + edge['new']['revision'] or fit['step_models_compared'] != 294:
        raise ValueError('Update A3 socket and STEP checks')
    if fit['nearest_nonfinger_mm']['B_Mask'] != [edge['new']['setback_mm']['R120'], 'R120']:
        raise ValueError('Check the bottom mask on the current assembly')
    with zipfile.ZipFile(folder / fit['M1']) as probe:
        results = json.loads(probe.read('Checks/Validation.json'))
        if results != read(folder / 'validation.json') or results['revision'] != fit['probe_revision']:
            raise ValueError('Recheck M1 against the current A3')
        if results['physical']['conductors'] != 41 or results['physical']['option_order'] != [37, 39, 41, 43]:
            raise ValueError('Verify all four independent option fingers')
        current = read(ROOT / 'docs/data/a3-p2d-fit.json')
        model = read(ROOT / 'docs/data/a3-p2d-cn10.json')
        proof = results['physical']
        if (model['card'] != current['A3'] or current['A3'] != proof['card_reference']
                or model['artwork'] != 'D.2' or proof['artwork'] != model['artwork']
                or model['release'] or model['measured'] or current['measured_X61_FRU']
                or current['step_models_compared'] != 296 or current['inspection_STEP_solids_reimported'] != 297
                or proof['matching_copper_contacts'] != 52 or proof['matching_mask_contacts'] != 52
                or proof['paste_contact_flashes'] != 0 or len(model['assemblies']['X7R']['cases']) != 13):
            raise ValueError('Recheck D.2, the M1.2 contacts and the X61 clearance model')
        with zipfile.ZipFile(REVIEW / 'a3-ntc-push-pull' / model['card']) as card:
            info = json.loads(card.read('Checks/CAM.json'))
            if (info['artwork'], info['pcb_revision'], info['installed']) != (
                    proof['artwork'], model['revision'], current['step_models_compared']):
                raise ValueError('Check D.2 artwork revision')
        from measure_p2e_start import FIELDS as START, DETAIL as STAGES
        from cn10_waveform import TRACE
        e1_fit = read(ROOT / 'docs/data/a3-p2e-fit.json')
        e1 = proof['P2E']
        if (e1_fit['A3'] != e1['card_reference'] or e1['artwork'] != 'E.1' or e1_fit['measured_X61_FRU']
                or not e1_fit['revision'].endswith('E.1h')
                or e1_fit['probe_revision'] != results['revision'] or current['probe_revision'] != results['revision']
                or e1_fit['step_models_compared'] != 300 or e1_fit['inspection_STEP_solids_reimported'] != 301
                or e1['matching_copper_contacts'] != 52 or e1['matching_mask_contacts'] != 52
                or e1['paste_contact_flashes'] or proof['terminal_sites'] != 68 or results['top_probe_pads'] != 16
                or results['isolated_nc_contacts'] != 28 or results['pth'] != 17 or results['trace_segments'] != 50
                or set(results['independent_probe_contacts']) != {2, 6, 7, 22, 24, 28, 37, 39, 41, 43, 48, 52}):
            raise ValueError('Recheck E.1 clearance and the passive probe')
        with zipfile.ZipFile(REVIEW / 'a3-ntc-push-pull' / e1_fit['A3']) as card:
            for name, header in [('start', START), ('stages', STAGES), ('3V3', TRACE), ('1V5', TRACE)]:
                key = f'Checks/P2E-{name}.csv'
                for package in (probe, card):
                    if package.read(key).decode().splitlines() != [','.join(header)]:
                        raise ValueError('Update E.1 template ' + name)
        from measure_p2d_cn10 import SLEEP_FIELDS
        if probe.read('Checks/P2D-sleep.csv').decode().strip().split(',') != SLEEP_FIELDS:
            raise ValueError('Refresh P2D sleep template')
        for src, entry in [('docs/data/a3-p2d-cn10.json','Checks/P2D-CN10.json'),
                           ('docs/manufacturing/a3-p2d-cn10.md','P2D-CN10.md'),
                           ('docs/manufacturing/x61-cn10-probe.md','MEASUREMENT-AND-FABRICATION.md'),
                           ('docs/manufacturing/a3-p2e-start.md','P2E-start.md'),
                           ('docs/manufacturing/x61-cn10-probe-fab.txt','FABRICATION.txt'),
                           ('scripts/measure_p2e_start.py','Checks/measure_p2e_start.py'),
                           ('scripts/measure_p2d_cn10.py','Checks/measure_p2d_cn10.py'),
                           ('scripts/cn10_waveform.py','Checks/cn10_waveform.py')]:
            if probe.read(entry) != (ROOT / src).read_bytes():
                raise ValueError('Refresh M1.2 package ' + entry)
        for member in probe.namelist():
            if member.startswith('KiCad/'):
                path = ROOT / 'hardware/x61_cn10_probe' / member[6:]
            elif member == 'Checks/Contacts.csv' or member.startswith('Preview/') and not member.endswith('.step'):
                path = folder / Path(member).name
            else:
                continue
            if path.read_bytes() != probe.read(member):
                raise ValueError('Refresh M1 source and previews for ' + member)


    return model


def write_index(data):
    data['p2dCn10'] = check_socket_review()
    bench = REVIEW / 'b1-cem-release-timer'
    from check_b1_14_package import audit as check_latest_fixture
    data['b114'] = check_latest_fixture()
    from check_b1_14_monitor import audit_monitor
    data['b114']['monitor'] = audit_monitor()
    proof = read(ROOT / 'docs/data/b1-12-mini-delay.json')
    with zipfile.ZipFile(bench / 'B1.12-MINI-DELAY.zip') as delay:
        if json.loads(delay.read('Verification/B1.12.json')) != proof:
            raise ValueError('B1.12 review and package calculations differ')
        if any(proof[k] for k in ('erc','drc','unconnected','parity')) or proof['fitted'] != proof['step']['count']:
            raise ValueError('Check B1.12 routing and assembly')
        for image in ('B1.12-top.png','B1.12-Mini-delay.png'):
            if delay.read('Review/'+image) != (bench/image).read_bytes():
                raise ValueError('Rebuild B1.12 artwork')
    data['bench12'] = proof['comparison']
    sheet_index = read(REVIEW / 'data/schematics.json')
    ntc_dir = REVIEW / 'a3-ntc-push-pull'
    with zipfile.ZipFile(ntc_dir / 'A3-NTC-RAMP-R4-P2.zip') as p2:
        report = json.loads(p2.read('Checks/CAM.json'))
        if (report['pcb_revision'],report['net_count'],report['installed'],report['opens'],report['shorts']) != ('R4.10-P2C',435,295,0,0):
            raise ValueError('Check the P2 assembly and CAM')
        if p2.read('README.md') != (ROOT/'docs/manufacturing/a3-reset-p2.md').read_bytes():
            raise ValueError('Refresh P2 engineering notes')
        for member,suffix in [('P2.svg','.svg'),('top.png','-top.png'),('bottom.png','-bottom.png')]:
            if p2.read('Drawings/'+member) != (ntc_dir/('A3-NTC-RAMP-R4-P2'+suffix)).read_bytes():
                raise ValueError('Refresh P2 '+member)
        local = json.loads(p2.read('Checks/local.json'))['fine']['cases']
        data['resetP2'] = dict(dc=json.loads(p2.read('Checks/reset.json')),
                               minimum={str(n): min(r['u7_min_V'] for r in local if r['io_mA']==n) for n in (100,200)})
        from package_b1_p2c import additions
        with zipfile.ZipFile(bench / 'B1.12-MINI-DELAY.zip') as delay:
            for path,content in additions(p2,delay).items():
                if delay.read(path)!=content:
                    raise ValueError('Refresh B1.12 / P2C '+path)
            if delay.read('START-HERE.md')!=(ROOT/'docs/manufacturing/b1-12-mini-delay.md').read_bytes().split(b'<!-- online -->')[0]:
                raise ValueError('Refresh the B1.12 startup instructions')
            data['p2bench']=json.loads(delay.read('Verification/P2C-window.json'))
        assembly=bench/'b1-12-assembly'
        fit=read(assembly/'fit-check.json')
        model=read(assembly/'mechanics.json')
        m=model['geometry_checks']['mini_mated_interface']
        if (model['carrier_revision']!='B1.12' or model['input_pcbs']['card']['revision']!='A3 R4.10-P2C'
                or (m['fitted_card_models'],m['fitted_carrier_models'])!=(295,133)
                or not fit['step']['all_52'] or len(fit['step_contacts'])!=52
                or fit['step']['seat_mm']!=model['mini_support_height'] or len(fit['cases'])!=15):
            raise ValueError('Rebuild the B1.12 / P2C assembly')
        for mode in ('mini','cem'):
            result=read(assembly/(mode+'-check.json'))
            if not result['valid'] or result['mode']!=mode:
                raise ValueError('Reopen '+mode+' STEP')
        previous = data.pop('p2bench')
        from package_b1_p2c import verify
        import check_b1_13
        with zipfile.ZipFile(bench / 'B1.13-MINI-POR.zip') as por:
            current = read(ROOT / 'docs/data/b1-13-mini-por.json')
            if current != json.loads(por.read('Verification/B1.13.json')):
                raise ValueError('B1.13 report mismatch')
            if any(current[k] for k in ('erc','drc','unconnected','parity')) or any(
                    current['recovered'][k] for k in ('opens','shorts','unprobed_islands')):
                raise ValueError('Check B1.13 and reconstructed copper')
            if current['probes'] != {'B1.13': verify(por, 'B1.13'), 'P2C': verify(p2, 'P2C')}:
                raise ValueError('Check B1.13 probe coordinates')
            if por.read('START-HERE.md') != (ROOT/'docs/manufacturing/b1-13-mini-por.md').read_bytes().split(b'<!-- online -->')[0]:
                raise ValueError('Refresh the B1.13 startup instructions')
            if por.read('Verification/B1.13-events.csv').decode().strip().split(',') != check_b1_13.FIELDS:
                raise ValueError('Check B1.13 measurement columns')
            for image in ('B1.13-top.png','B1.13-Mini-por.png'):
                if por.read('Review/'+image) != (bench/image).read_bytes():
                    raise ValueError('Refresh B1.13 artwork')
        por_assembly=bench/'b1-13-assembly'
        por_fit=read(por_assembly/'fit-check.json')
        por_model=read(por_assembly/'mechanics.json')
        if (por_model['carrier_revision']!='B1.13' or not current['comparison']['identical_STEP_geometry']
                or por_model['geometry_checks']!=model['geometry_checks']
                or por_model['assemblies']!=model['assemblies'] or not por_fit['step']['all_52']
                or len(por_fit['cases'])!=30 or len(por_fit['step_contacts'])!=52):
            raise ValueError('Rebuild B1.13 / P2C mechanical checks')
        data['p2bench'] = {**current['comparison'], 'fit':por_fit['cases'], 'probes':current['probes'],
                           'previous':previous['ramps']}
        startup = json.loads(p2.read('Checks/P2-startup.json'))
        if (startup['revision']!='R4.10-P2C' or startup['measured'] or startup['release']
                or p2.read('Rework/C144-location.svg') != (ntc_dir/'A3-NTC-RAMP-R4-P2-C144.svg').read_bytes()
                or len(startup['trial']['matching_CAM'])!=17):
            raise ValueError('Check P2 startup and C144 rework')
        gate = json.loads(p2.read('Checks/P2-gate.json'))
        if (gate['revision']!=startup['revision'] or gate['measured'] or gate['drills_unchanged']!=652
                or p2.read('Drawings/P2-gate.svg')!=(ntc_dir/'A3-NTC-RAMP-R4-P2-gate.svg').read_bytes()
                or startup['schedule']['gate']['C172_pF']!=220 or gate['added_pad']!='TP39'
                or p2.read('Checks/Channels/handoff.csv').strip()!=b'time_us,R7_mV,C18_V,PG_AUX_V,ON_V,TP10_V'):
            raise ValueError('Check P2C ON access and U47 timing')
        data['resetP2']['gate'] = gate
        x6s = read(ROOT/'docs/data/a3-p2c-x6s.json')
        if (x6s['population']!='P2C-X6S' or x6s['measured'] or x6s['release']
                or len(x6s['checks']['unchanged_CAM'])!=17 or x6s['checks']['pads']['flashes_per_layer']!=8
                or x6s['checks']['placements']!=295 or x6s['checks']['nets']!=435
                or any(x6s['checks'][k] for k in ('erc','drc','unconnected','parity'))):
            raise ValueError('Check P2C X6S power and pad review')
        for name, path in (
                ('Checks/results.json', ROOT/'docs/data/a3-p2c-x6s.json'),
                ('Checks/curves.json', ROOT/'docs/data/a3-p2c-x6s-curves.json'),
                ('README.md', ROOT/'docs/manufacturing/a3-p2c-x6s.md'),
                ('p2c_x6s.py', ROOT/'scripts/p2c_x6s.py'),
                ('locations.svg', ntc_dir/'A3-NTC-RAMP-R4-P2-x6s.svg')):
            if p2.read('Assembly/X6S/'+name)!=path.read_bytes():
                raise ValueError('Refresh P2C X6S '+name)
        if p2.read('Checks/check_a3_reset_ramps.py')!=(ROOT/'scripts/check_a3_reset_ramps.py').read_bytes():
            raise ValueError('Refresh waveform checker')
        data['resetP2']['x6s'] = x6s
        e1=read(ROOT/'docs/data/a3-p2e.json')
        me_path = ROOT/'review/b1-cem-release-timer/B1.14-ME.zip'
        with zipfile.ZipFile(me_path) as fixture:
            for name,path in (('START-HERE.md', ROOT/'docs/manufacturing/b1-14-me.md'),
                              ('Review/B1.14-ME.svg',me_path.with_suffix('.svg')),
                              ('Verification/B1.14-ME.json',ROOT/'docs/data/b1-14-me.json')):
                if fixture.read(name)!=path.read_bytes():
                    raise ValueError('Update B1.14-ME ' + name)
            me = json.loads(fixture.read('Verification/B1.14-ME.json'))
            if me['fit']['Ref']!='R30' or me['remove']['Ref']!='R32' or len(me['unchanged'])!=12:
                raise ValueError('Check 1.5 V assembly')
        with zipfile.ZipFile(ntc_dir/'A3-NTC-RAMP-R4-P2E.zip') as p2e:
            for key,path in [('Checks/E1.json',ROOT/'docs/data/a3-p2e.json'),
                             ('README.md', ROOT/'docs/manufacturing/a3-p2e.md'),
                             ('Checks/Reference.json', ROOT/'docs/data/a3-p2e-planes.json'),
                             ('Checks/Etch.json', ROOT/'docs/data/a3-p2e-etch.json'),
                             ('Drawings/P2E-spacing.svg',ntc_dir/'A3-P2E-spacing.svg'),
                             ('Drawings/P2E-planes.svg',ntc_dir/'A3-P2E-planes.svg'),
                             ('Drawings/P2E-probes.svg',ntc_dir/'A3-P2E-probes.svg'),
                             ('P2E-start.md', ROOT/'docs/manufacturing/a3-p2e-start.md'),
                             ('P2E-limits.md', ROOT/'docs/manufacturing/a3-p2e-limits.md'),
                             ('Checks/measure_p2e_thermal.py', ROOT/'scripts/measure_p2e_thermal.py'),
                             ('P2E-timers.md', ROOT/'docs/manufacturing/a3-p2e-timers.md'),
                             ('Checks/P2E-timers.json', ROOT/'docs/data/a3-p2e-timers.json'),
                             ('Rework/P2E-timers.csv', ROOT/'docs/manufacturing/a3-p2e-timers.csv'),
                             ('Rework/P2E-timers.svg', ntc_dir/'A3-P2E-timers.svg'),
                             ('P2E-cycle.md', ROOT/'docs/manufacturing/a3-p2e-cycle.md'),
                             ('Checks/measure_p2e_cycle.py', ROOT/'scripts/measure_p2e_cycle.py'),
                             ('Checks/test_p2e_cycle.py', ROOT/'scripts/test_p2e_cycle.py'),
                             ('Rework/PAIR-ONLY.svg',ntc_dir/'A3-P2E-pair.svg'),
                             ('Checks/Cycle.json', ROOT/'docs/data/a3-p2e-cycle.json'),
                             ('Checks/CN10.json', ROOT/'docs/data/a3-p2e-cn10.json'),
                             ('Drawings/P2E.svg',ntc_dir/'A3-P2E.svg'),
                             ('Drawings/Layers/U1.png',ntc_dir/'A3-P2E-registration.png'),
                             *((f'Drawings/{side}.png',ntc_dir/f'A3-P2E-{side}.png') for side in ('top','bottom')),
                             *((f'Checks/{name}.py',ROOT/f'scripts/{name}.py') for name in ('measure_p2e','test_p2e','cn10_waveform','measure_p2e_start','test_p2e_start','test_p2e_card'))]:
                if p2e.read(key)!=path.read_bytes():
                    raise ValueError('Update E.1 '+key)
            from check_a3_thermal_captures import NTC_COLUMNS, NTC_WAVEFORM_COLUMNS
            for name, cols in [('thermal', NTC_COLUMNS), ('inhibit', NTC_WAVEFORM_COLUMNS)]:
                if p2e.read(f'Checks/P2E-{name}.csv').decode().splitlines() != [','.join(cols)]:
                    raise ValueError('Update E.1 thermal template ' + name)
            if p2e.read('Checks/check_a3_thermal_captures.py') != (ROOT/'scripts/check_a3_thermal_captures.py').read_bytes():
                raise ValueError('Update E.1 thermal evaluator')
            cam=json.loads(p2e.read('Checks/CAM.json'))
            if (e1['release'] or e1['measured'] or cam['artwork']!='E.1' or cam['installed']!=300
                    or cam['net_count']!=438 or cam['gates']['CARD_RUN']!=[['U2','1'],['U48','4']]
                    or cam['gates']['SLOT_1V5']!=[['D6','2'],['J1','48']]
                    or any(cam[k] for k in ('opens','shorts','erc','drc','unconnected','parity'))
                    or len(e1['thermal']['matching_CAM'])!=17 or e1['planes']['ground_missing_outside_launch_mm']):
                raise ValueError('Check E.1 slot gate and R173 comparison')
            from measure_p2e_thermal import PROFILES
            for name, ref in [('R173-49k9','R173'), ('U1-8I','U1')]:
                option = json.loads(p2e.read(f'Checks/{name}.json'))
                if (option['changed'] != [ref] or option['identical_nets'] != 438 or
                        len(option['same_artwork']) != 17 or option['installed'] != 300 or
                        any(option[k] for k in ('release','hardware_tested','erc','drc','extended_drc','unconnected','parity'))):
                    raise ValueError('Check E.1 assembly option ' + name)
            temp49 = json.loads(p2e.read('Checks/R173-49k9.json'))['model']['temperatures']
            early49, late49 = map(float, PROFILES['p2e_49k9'])
            if not early49 <= temp49['hot_off']['min_C'] < temp49['hot_off']['max_C'] <= late49:
                raise ValueError('Review earlier trip threshold')
            from measure_p2e_cycle import HEADER as cycle_cols
            if p2e.read("Checks/P2E-cycle.csv").decode().splitlines() != [",".join(cycle_cols)]:
                raise ValueError("Check the cycle capture header")
            cycle=json.loads(p2e.read("Checks/Cycle.json"))
            reference=json.loads(p2e.read("Checks/Reference.json"))
            if (any(d["layout_revision"] != "E.1h" for d in (cycle,cam,e1,json.loads(p2e.read("Checks/CN10.json"))))
                    or reference["layout"]!="E.1h" or len(reference["windows"])!=77 or
                    len(reference["changes"])!=7 or any(r["CAM_mm"] or r["KiCad_mm"] for r in reference["windows"]) or
                    reference["edge_windows"]!=0 or reference["edge_windows"]!=sum(bool(r["outside_geometry"]) for r in reference["windows"]) or
                    any(b["projected_trace_gap_mm2"]>=a["projected_trace_gap_mm2"] or b["centerline_gap_mm"]
                        for a,b in reference["changes"].values()) or
                    any(b["projected_trace_gap_mm2"] or not b["edge_margin_mm"]
                        for a,b in [reference["tx_escape"]]+[reference["changes"][k]
                        for k in ("AUX_CT","THERM_COLD_REF","THERM_HOT_REF","KELVIN_TX_1V1")])):
                raise ValueError("Review the E.1h layout and drilled planes")
            pair=json.loads(p2e.read("Checks/R173-R174.json"))
            if (cycle["measured"] or cycle["release"] or cycle["fixture"]!="B1.14-ME" or
                 set(pair["changed"])!={"R173","R174"} or len(pair["same_artwork"])!=17 or
                 pair["identical_nets"]!=438 or pair["fitted"]!=300 or
                 any(pair[k] for k in ("erc","drc","extended_drc","parity","unconnected","release","measured"))):
                raise ValueError("Check the E.1 paired divider trial")
            e_profiles={"ntc_57k6":"default","ntc_71k5":"late","p2e_49k9":"early","pair_2870_499":"pair"}
            options=cycle["options"]
            from measure_p2e_start import PROFILES as TIMER_PROFILES
            extra = json.loads(p2e.read("Checks/S2-load.json"))
            cases = json.loads(p2e.read("Checks/S2.json"))["results"]
            if extra["assembly"] != "S2" or extra["pdn"]["count"] != 1024:
                raise ValueError("Missing E.1h S2 transient analysis")
            timers=json.loads(p2e.read("Checks/P2E-timers.json"))
            if (timers["release"] or timers["measured"] or timers["profiles"]["default"]["timing"]!=options["default"]["timing"]
                    or set(timers["qualification"])!=set(TIMER_PROFILES)-{"default"}):
                raise ValueError("Recheck E.1 timer assumptions")
            for code, expected in TIMER_PROFILES.items():
                t=timers["profiles"][code]
                if (t["C144_pF"],t["C147_pF"]) != expected:
                    raise ValueError("Timer values differ from the measurement tool")
                if code == "default":
                    continue
                check=timers["qualification"][code]
                if (check["identical_nets"]!=438 or check["balls"]!=381 or check["fitted"]!=300
                        or len(check["same_artwork"])!=17 or any(check[k] for k in
                        ("erc","drc","extended_drc","unconnected","parity"))):
                    raise ValueError("Recheck E.1 timer assembly "+code)
            for profile,name in e_profiles.items():
                low,high=map(float, PROFILES[profile])
                t=options[name]["stress"]["temperatures"]["hot_off"]
                if not low<=t["min_C"]<t["max_C"]<=high or options[name]["mesh"]["fine"]["n"]!=104:
                    raise ValueError("Update E.1 hot limits for "+name)
            dc = json.loads(p2e.read('Checks/CN10.json'))
            if dc['release'] or dc['measured'] or dc['fixture'] != 'B1.14-ME' or len(dc['results']) != 104:
                raise ValueError('E.1 contact and gate analysis')
        data['p2e']={k:e1[k] for k in ('assumed_return_V','sense_max_V')}
        data['p2e']['cycle'] = dict(
            default=dict(rail=options["default"]["rail"]), pair=dict(rail=options["pair"]["rail"]),
            ct=dict(tau_ms=cycle["C173"]["tau_ms"],floor_V=cycle["C173"]["cases_nA"]["5"]["floor_V"]),
            cold=options["default"]["timing"]["cold"])
        data['p2e']['s2'] = dict(timing=extra["timing"], margin={
            k:{rail:cases[k]["margin_mV"][rail] for rail in ("AUX_2V5","SERDES_2V5")} for k in ("S1","S2")})
        data['p2e']['timers'] = timers['profiles']
        data['p2e']['bench'] = options['default']['mesh']['fine']['bench']
        data['p2e']['slot_mA'] = options['default']['mesh']['fine']['three_50_mA']
        restart = read(ROOT/'docs/data/a3-reset-p2d.json')
        with zipfile.ZipFile(ntc_dir/'A3-NTC-RAMP-R4-P2D.zip') as p2d:
            for name, path in (
                    ('README.md', ROOT/'docs/manufacturing/a3-reset-p2d.md'),
                    ('Checks/restart.json', ROOT/'docs/data/a3-reset-p2d.json'),
                    ('Checks/check_a3_p2d_restart.py', ROOT/'scripts/check_a3_p2d_restart.py'),
                    ('Drawings/P2D.svg', ntc_dir/'A3-NTC-RAMP-R4-P2D.svg')):
                if p2d.read(name)!=path.read_bytes():
                    raise ValueError('Refresh P2D '+name)
            for name, path in (
                    ('Checks/Charge/P2D-charge.svg', ntc_dir/'A3-P2D-charge.svg'),
                    ('Checks/Charge/charge.json', ROOT/'docs/data/a3-p2d-charge.json'),
                    ('Checks/Charge/README.md', ROOT/'docs/manufacturing/a3-p2d-charge.md'),
                    ('Checks/Charge/measure_p2d_charge.py', ROOT/'scripts/measure_p2d_charge.py'),
                    ('Drawings/P2D-routing.svg', ntc_dir/'A3-P2D-routing.svg'),
                    ('Checks/Routing/summary.json', ROOT/'docs/data/a3-p2d-routing.json'),
                    ('Checks/SPI/README.md', ROOT/'docs/manufacturing/a3-p2d-spi.md'),
                    ('Checks/SPI/review.json', ROOT/'docs/data/a3-p2d-spi.json'),
                    ('Drawings/P2D-IO0.svg', ntc_dir/'A3-P2D-IO0.svg')):
                if p2d.read(name)!=path.read_bytes():
                    raise ValueError('Refresh P2D artwork '+name)
            spi=json.loads(p2d.read('Checks/SPI/review.json'))
            if (spi['measured'] or spi['release'] or spi['artwork']!='D.2'
                    or spi['artwork']!=restart['checks']['artwork']
                    or spi['geometry']['D.2']['count']!=2 or spi['geometry']['D.2']['layer']!='In5'):
                raise ValueError('Check IO0 against P2D CAM')
            data['b114']['spi']=spi['timing']
            charge=json.loads(p2d.read('Checks/Charge/charge.json'))
            if (charge['measured'] or charge['release'] or charge['artwork']!=spi['artwork']
                    or charge['fixture']!='B1.14-M' or charge['locator']['card_models']!=296):
                raise ValueError('Check P2D current and measurement fixture')
            data['b114']['charge']=charge
            for name, path in (
                    ('README.md', ROOT/'docs/manufacturing/a3-p2d-core.md'),
                    ('core.json', ROOT/'docs/data/a3-p2d-core.json'),
                    ('P2D-core.svg', ntc_dir/'A3-P2D-core.svg'),
                    ('measure_p2d_core.py', ROOT/'scripts/measure_p2d_core.py'),
                    ('p2d_core_trial.py', ROOT/'scripts/p2d_core_trial.py'),
                    *((f'Checks/{k}.json', ROOT/f'docs/data/a3-p2d-core-{k}.json')
                      for k in ('step','ports','curves'))):
                if p2d.read('Assembly/CORE/'+name)!=path.read_bytes():
                    raise ValueError('Refresh P2D CORE '+name)
            trial=read(ROOT/'docs/data/a3-p2d-core.json')
            volt=read(ROOT/'docs/data/a3-p2d-core-step.json')
            if (any(v['release'] or v['measured'] or v['artwork']!='D.2' for v in (trial,volt))
                    or trial['CAD']['nets']!=435 or trial['CAD']['installed']!=296
                    or len(trial['CAD']['CAM'])!=17
                    or {r['Reference'] for r in trial['CAD']['changes']}!={'C25','R139'}):
                raise ValueError('Check CORE KiCad export')
            data['p2dCore']=dict(current_mA=trial['current_mA'],C173_nF=trial['C173_nF'],
                                 pwm=volt['pwm'],margins={k:v['margins'] for k,v in volt['sets'].items()})
            x5r = read(ROOT/'docs/data/a3-p2d-x5r.json')
            for name, path in (
                    ('Checks/results.json', ROOT/'docs/data/a3-p2d-x5r.json'),
                    ('Checks/curves.json', ROOT/'docs/data/a3-p2d-x5r-curves.json'),
                    ('README.md', ROOT/'docs/manufacturing/a3-p2d-x5r.md'),
                    ('Checks/measure_p2d_x5r.py', ROOT/'scripts/measure_p2d_x5r.py'),
                    ('p2d_x5r.py', ROOT/'scripts/p2d_x5r.py'),
                    ('locations.svg', ntc_dir/'A3-P2D-X5R.svg')):
                if p2d.read('Assembly/X5R/'+name)!=path.read_bytes():
                    raise ValueError('Refresh P2D X5R '+name)
            cad=x5r['CAD']
            if (x5r['measured'] or x5r['release'] or len(cad['matching_CAM'])!=17
                    or cad['matching_nets']!=435 or cad['matching_positions']!=296 or len(cad['lands'])!=10
                    or any(cad[k] for k in ('erc','drc','extra_drc','unconnected','parity'))
                    or any(cad['readback'][k] for k in ('opens','shorts','islands'))
                    or cad['readback']['ipc_contacts']!=2004 or set(cad['readback']['U1'].values())!={381}
                    or x5r['current']['base']['overlap_mA']!=data['b114']['monitor']['overlap']):
                raise ValueError('Check X5R assembly, power and timing')
            data['b114']['x5r'] = {k:x5r[k] for k in ('timing','current','capacitance','rise_limits_us')}
            c = json.loads(p2d.read('Checks/CAM.json'))
            if (restart['revision']!='R4.10-P2D' or restart['measured'] or restart['release']
                    or c['pcb_revision']!=restart['revision'] or c['installed']!=296
                    or c['ct']!=[['C173','1'],['R184','1'],['U46','9']]
                    or any(c[k]!=v for k,v in restart['checks'].items())
                    or any(c[k] for k in ('erc','drc','parity','unconnected','opens','shorts'))):
                raise ValueError('Check P2D CT discharge design and CAM inspection')
        data['resetP2']['restart'] = restart

        width = json.loads(p2.read('Checks/P2-width.json'))
        if (p2.read('Drawings/P2-width.svg') != (ntc_dir/'A3-NTC-RAMP-R4-P2-width.svg').read_bytes()
                or width['line_matches'] != report['routing']['traces'] or len(width['straight'][1]) != 5):
            raise ValueError('Check P2 X2 and trace widths')
        if (p2.read('Drawings/P2-filter.svg') != (ntc_dir/'A3-NTC-RAMP-R4-P2-filter.svg').read_bytes()
                or width['filter_delta']['drills_unchanged']!=652
                or startup['capacitors']['C167_only_upper_mA']<=500):
            raise ValueError('Check P2B filter and startup BOM')
        mechanical = json.loads(p2.read('Checks/P2-interfaces.json'))
        if (p2.read('Drawings/P2-interfaces.svg') != (ntc_dir/'A3-NTC-RAMP-R4-P2-interfaces.svg').read_bytes()
                or mechanical['tp14_mm'] != [0.025, 0.55] or len(mechanical['collision_controls']) != 4
                or json.loads(p2.read('Checks/extra-drc.json'))['violations']):
            raise ValueError('Check P2 mating courtyards and shield anchors')
        monitors = json.loads(p2.read('Checks/P2-monitors.json'))
        if (p2.read('Drawings/P2-monitors.svg') != (ntc_dir/'A3-NTC-RAMP-R4-P2-monitors.svg').read_bytes()
                or len(monitors['windows']) != width['references']['windows']
                or any(w['after']['outside_mm'] > w['before']['outside_mm'] for w in monitors['windows'])):
            raise ValueError('Check P2 X2 ground and sense projections')
        data['resetP2']['startup'] = {k:startup[k] for k in ('schedule','power','io_filter')}
        if p2.read('Drawings/P2-thermal.svg')!=(ntc_dir/'A3-NTC-RAMP-R4-P2-thermal.svg').read_bytes():
            raise ValueError('Check P2C NTC probe map')
        from check_p2c_trip import COLS
        trip = json.loads(p2.read('Checks/P2-thermal-map.json'))['trip_fixture']
        if (trip['R172.2']['net']!='THERM_NTC' or trip['R178.2']['net']!='GND'
                or p2.read('Checks/P2-trip.csv').decode().splitlines()!=[','.join(COLS)]
                or p2.read('Checks/check_p2c_trip.py')!=(ROOT/'scripts/check_p2c_trip.py').read_bytes()):
            raise ValueError('Check P2C powered inhibit test')
        rework = json.loads(p2.read('Checks/thermal.json'))
        if len(rework['matching_CAM'])!=17 or (rework['matching_nets'],rework['matching_positions'])!=(435,295):
            raise ValueError('Check the P2 R173 option')

    layers = ['F.Cu', *(f'In{i}.Cu' for i in range(1, 7)), 'B.Cu', 'F.Mask', 'B.Mask',
              'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'Edge.Cuts']
    files = [(layer, f'x61_accel-{layer.replace(".", "_")}.png') for layer in layers]
    files += [(f'{kind} 드릴', f'x61_accel-{kind}.png') for kind in ('PTH', 'NPTH')]
    (ntc_dir / 'layers').mkdir(exist_ok=True)
    with zipfile.ZipFile(ntc_dir / 'A3-NTC-FIRST-ARTICLE-RFQ.zip') as ntc:
        for path, member in (
            ('docs/data/a3-ntc-inrush.json', 'A3-NTC-inrush.json'),
            ('docs/data/a3-ntc-inrush-capture.csv', 'A3-NTC-inrush-capture.csv'),
            ('docs/manufacturing/a3-ntc-inrush.md', 'A3-NTC-inrush.md'),
            ('scripts/check_a3_ntc_inrush_capture.py', 'check_a3_ntc_inrush_capture.py'),
        ):
            if ntc.read('Checks/' + member) != (ROOT / path).read_bytes():
                raise ValueError(f'Inrush material differs from A3 NTC package, {member}')
        data['ntcInrush'] = read(ROOT / 'docs/data/a3-ntc-inrush.json')['assemblies']
        with zipfile.ZipFile(ntc_dir / 'A3-NTC-AUX-ENGINEERING.zip') as trial:
            for file, member in (
                ('docs/data/a3-ntc-aux-trim.json', 'Checks/a3-ntc-aux-trim.json'),
                ('docs/data/a3-ntc-aux-vias.json', 'Checks/a3-ntc-aux-vias.json'),
                ('review/a3-ntc-push-pull/A3-NTC-AUX-vias.svg', 'Drawings/A3-NTC-AUX-vias.svg'),
                ('docs/data/a3-ntc-aux-pdn.json', 'Checks/a3-ntc-aux-pdn.json'),
                ('docs/manufacturing/a3-ntc-aux-pdn.md', 'docs/manufacturing/a3-ntc-aux-pdn.md'),
                ('review/a3-ntc-push-pull/A3-NTC-AUX-details.svg', 'Drawings/A3-NTC-AUX-details.svg'),
                ('review/a3-ntc-push-pull/A3-NTC-C24-bottom.png', 'Drawings/A3-NTC-C24-bottom.png'),
                ('review/a3-ntc-push-pull/A3-NTC-C24-Gerber.svg', 'Drawings/A3-NTC-C24-Gerber.svg'),
            ):
                if trial.read(member) != (ROOT / file).read_bytes():
                    raise ValueError(f'AUX layout or analysis changed, rebuild {member}')
            data['ntcTrim'] = json.loads(trial.read('Checks/a3-ntc-aux-trim.json'))
            data['ntcAuxVias'] = json.loads(trial.read('Checks/a3-ntc-aux-vias.json'))
            data['ntcAux'] = json.loads(trial.read('Checks/a3-ntc-aux-pdn.json'))
        with zipfile.ZipFile(ntc_dir / 'A3-NTC-RAMP-R4.zip') as r4:
            power = json.loads(r4.read('Checks/power-check.json'))
            cam = json.loads(r4.read('Checks/RAMP-checks.json'))
            if power['revision'] != 'NTC-RAMP-R4.10' or cam['pcb_revision'] != 'R4.10' or (cam['net_count'],cam['installed'],cam['opens'],cam['shorts']) != (434,294,0,0):
                raise ValueError('R4 package does not match the current assembly')
            if json.loads(r4.read('Checks/R4-B1.12.json')) != read(ROOT/'docs/data/b1-12-mini-delay.json')['R2_interface']:
                raise ValueError('Check R4 with current B1.12')
            for member,src in [('R4.svg','.svg'),('R4-copper.svg','-copper.svg'),('R4-lands.svg','-lands.svg'),('R4-sense.svg','-sense.svg'),('R4-spi.svg','-spi.svg'),('R4-io1.svg','-io1.svg'),('R4-clkreq.svg','-clkreq.svg'),('R4-perst.svg','-perst.svg'),('spi-top.png','-spi-top.png'),('spi-bottom.png','-spi-bottom.png'),('sense-top.png','-sense-top.png'),('sense-bottom.png','-sense-bottom.png'),('top.png','-top.png'),('bottom.png','-bottom.png')]:
                if r4.read('Drawings/'+member) != (ntc_dir/('A3-NTC-RAMP-R4'+src)).read_bytes():
                    raise ValueError('R4 drawings changed')
            for path,member in [('docs/manufacturing/a3-ntc-r4.md','docs/manufacturing/a3-ntc-r4.md'),
                                ('docs/x61-slot-margin.md','docs/x61-slot-margin.md'),
                                ('docs/data/a3-r410-slot.json','docs/data/a3-r410-slot.json'),
                                ('scripts/check_x61_slot_capture.py','Checks/check_x61_slot_capture.py'),
                                ('scripts/check_a3_ntc_r4_capture.py','Checks/check_a3_ntc_r4_capture.py')]:
                if r4.read(member) != (ROOT/path).read_bytes():
                    raise ValueError('Republish R4 for '+path)
            data['x61Slot'] = json.loads(r4.read('docs/data/a3-r410-slot.json'))
            if data['x61Slot']['revision'] != power['revision']:
                raise ValueError('Check the loaded slot model for the current board')
            if (json.loads(r4.read('Checks/R4-edge.json')) != read(ROOT/'docs/data/a3-ntc-r4-edge.json')
                    or r4.read('Drawings/R4-edge.svg') != (ntc_dir/'A3-NTC-RAMP-R4-edge.svg').read_bytes()):
                raise ValueError('Refresh connector setback from R4.10 CAM')
            thermal_r4 = json.loads(r4.read('Checks/RAMP-R173.json'))
            if (r4.read('Rework/R173-location.svg') != (ntc_dir/'A3-NTC-RAMP-R4-R173.svg').read_bytes()
                    or r4.read('Checks/check_a3_thermal_captures.py') != (ROOT/'scripts/check_a3_thermal_captures.py').read_bytes()
                    or thermal_r4['matching_positions'] != cam['installed']):
                raise ValueError('Rebuild thermal rework files for this card')
            lands = json.loads(r4.read('Checks/R4-lands.json'))
            phases = json.loads(r4.read('Checks/R4-phases.json'))
            if (lands['Cu'], lands['Mask'], lands['Paste'], cam['drills']['type_vii'], power['timing']['C173_nF']) != (226,226,224,188,10):
                raise ValueError('Verify R4.10 reflow and population')
            spi = json.loads(r4.read('Checks/R4-spi.json'))
            clk = json.loads(r4.read('Checks/R4-clkreq.json'))
            if (clk['common_bom_cpl_unchanged'], clk['unchanged_holes'], cam['drills']['count'], clk['CST3_matching_Cu_Mask_Paste_Stencil']) != (290, 651, 654, 3):
                raise ValueError('Check Q1 placement and GND barrel')
            io1 = json.loads(r4.read('Checks/R4-io1.json'))
            if io1['branch_mm'][1] != spi['IO1_branch_mm'] or len(io1['lands']) != 14:
                raise ValueError('Recheck the two-sided R171 connection')
            if r4.read('Rework/C167-location.svg') != (ntc_dir/'A3-NTC-RAMP-R4-C167.svg').read_bytes():
                raise ValueError('Update the underside C167 locator with the current assembly')
            precharge = json.loads(r4.read('Checks/R4-C167.json'))
            if ([row['pF'] for row in precharge['trials'] if row['selected']] != [820]
                    or power['startup']['timer']['dvdt_pf'] != 820):
                raise ValueError('C167 population differs from the R4.10 input timing model')
            trial = json.loads(r4.read('Checks/R4-timing-trial.json'))
            if (r4.read('Rework/C144-C173-location.svg') != (ntc_dir/'A3-NTC-RAMP-R4-timing.svg').read_bytes()
                    or set(trial['cad']['changes']) != {'C144', 'C173'}):
                raise ValueError('Update the paired R4.10 timing trial and both rework views')
            four = json.loads(r4.read('Checks/R4-four.json'))
            if (r4.read('Rework/R4-four.svg') != (ntc_dir/'A3-NTC-RAMP-R4-four.svg').read_bytes()
                    or set(four['cad']['changes']) != {'C144','C147','C173','C24'}
                    or four['pdn']['C24']['screen_uF'] >= 3 or four['pdn']['cases'] != 5760):
                raise ValueError('Recheck the four-part bench trial and C24 hold')
            from a3_config_transfer import envelope
            transfer = json.loads(r4.read('Checks/R4-transfer.json'))
            if {k:v for k,v in transfer.items() if k != 'probe_nets'} != envelope(spi['budget'],precharge,trial,four):
                raise ValueError('Rebuild the R4.10 configuration timing report')
            reset = json.loads(r4.read('Checks/R4-reset.json'))
            data['ntcR4'] = {'four':four, 'reset':reset, 'transfer':transfer, 'trial':trial,'precharge':precharge, 'spi':spi,'phases':phases,'rt':json.loads(r4.read('Checks/R4-C144.json'))['scenarios'],
                             'timing':power['timing'], 'times':power['timing']['completion'],'bench':power['B1_12']['per_mesh_mm2']['0.02'],
                             'choices':power['B1_12']['C173_trials'], 'copper':json.loads(r4.read('Checks/R4-copper.json')),
                             'previous':power['B1_12']['previous_fast_70_mA'],
                             'release':power['B1_12']['timing']['from_3p003V_by_ramp_mV_per_ms']['aligned']['ready_ms'][0]}
        with zipfile.ZipFile(ntc_dir / 'A3-NTC-RAMP-EVAL.zip') as ramp:
            power=json.loads(ramp.read('Checks/power-check.json'))
            cam=json.loads(ramp.read('Checks/RAMP-checks.json'))
            if (cam['net_count'],cam['installed'],cam['opens'],cam['shorts'])!=(431,292,0,0):
                raise ValueError('RAMP assembly does not match the review')
            if power['revision'] != 'NTC-RAMP-R2':
                raise ValueError('Expected RAMP R2')
            for path, member in (
                ('docs/manufacturing/a3-ntc-ramp.md', 'docs/manufacturing/a3-ntc-ramp.md'),
                ('docs/data/a3-ntc-ramp-caps.json', 'Checks/C24-bias.json'),
                ('review/a3-ntc-push-pull/A3-NTC-RAMP-locations.svg', 'Rework/R2-locations.svg'),
                ('scripts/check_a3_ntc_ramp_capture.py', 'Checks/check_a3_ntc_ramp_capture.py'),
            ):
                if ramp.read(member) != (ROOT / path).read_bytes():
                    raise ValueError(f'RAMP R2 material changed, rebuild package for {path}')
            if power['timing']['completion']['very_slow']['end_example_ms'] != data['bench12']['timing']['R2_ms']:
                raise ValueError('Recalculate the B1.12 cold-start window for this card')
            data['ntcRamp']={k:power[k] for k in ('startup','timing','split','sweep','capacitors')}
            for ext in ('-top.png','-bottom.png','.svg'):
                if ramp.read('Drawings/'+('RAMP.svg' if ext=='.svg' else ext[1:]))!=(ntc_dir/('A3-NTC-RAMP'+ext)).read_bytes():
                    raise ValueError('RAMP drawings changed, regenerate the review')
        from check_a3_thermal_captures import NTC_PROFILES, TARGET
        if ntc.read('Checks/check_a3_thermal_captures.py') != (ROOT / 'scripts/check_a3_thermal_captures.py').read_bytes():
            raise ValueError('Reconcile RFQ and review thermal limits')
        choices = read(ROOT / 'docs/data/a3-ntc-r173-rework.json')['profiles']
        if set(choices) != set(NTC_PROFILES):
            raise ValueError('Unexpected R173 variants')
        data['thermalTarget'] = float(TARGET)
        for profile, limits in NTC_PROFILES.items():
            row = choices[profile]
            if row['early_late_trip_limits_c'] != list(map(float, limits)):
                raise ValueError('Different trip bounds for ' + profile)
            temperatures = thermal_r4[profile.removeprefix('ntc_')]['temperatures']
            if rework[profile.removeprefix('ntc_')]['model']['temperatures'] != temperatures:
                raise ValueError('P1 thermal model changed')
            if e1['thermal'][profile.removeprefix('ntc_')]['model']['temperatures'] != temperatures:
                raise ValueError('E.1 thermal inputs must match the interactive calculator')
            if row['thresholds_c'] != temperatures:
                raise ValueError('Thermal limits have changed for ' + profile)
        data['thermalChoices'] = {
            profile: dict(R173_ohms=options[name]["rail"]["ohm"][0],
                          thresholds_c=options[name]["stress"]["temperatures"],
                          early_late_trip_limits_c=list(map(float,PROFILES[profile])))
            for profile,name in e_profiles.items() if name!="pair"}
        slot_source = read(ROOT / 'docs/data/a3-ntc-slot-input.json')
        if slot_source != json.loads(ntc.read('Checks/A3-NTC-slot-input.json')):
            raise ValueError('Slot report differs from A3 NTC package')
        data['ntcSlot'] = {
            population: {
                label: {'source': row['upstream_V'], 'floor': row['release_floor_V'],
                        'rig': row['bench'], 'rc': row['positive_contact_mOhm'],
                        'load': {k: row['at_load'][k] for k in (
                            'card_A', 'total_A', 'J1_A', 'C134_V', 'TP33_V', 'NT8_V',
                            'U5_IN_V', 'margins_mV')}}
                for label, row in slot_source[population]['cases'].items()
            } for population in ('base', 'small')
        }
        for filename, member in (
            ('A3-NTC-slot-probes.svg', 'Drawings/A3-NTC-slot-probes.svg'),
            ('A3-NTC-schematics.pdf', 'Schematic/A3-NTC-schematics.pdf'),
            ('A3-NTC-P2-sheets.pdf', 'Schematic/A3-NTC-P2-sheets.pdf'),
            ('A3-NTC-power-thermal-sheets.pdf', 'Schematic/A3-NTC-power-thermal-sheets.pdf'),
            ('A3-NTC-top.png', 'Assembly/Board-top.png'),
            ('A3-NTC-underside.png', 'Assembly/Board-underside.png'),
            ('A3-NTC-top-CAD-CAM.png', 'Drawings/A3-NTC-top-CAD-CAM.png'),
            ('A3-NTC-west.png', 'Drawings/A3-NTC-west.png'),
            ('A3-NTC-usb-feed.png', 'Drawings/A3-NTC-usb-feed.png'),
            ('A3-NTC-via-finish.png', 'Drawings/A3-NTC-via-finish.png'),
            ('A3-NTC-ring-margin.png', 'Drawings/A3-NTC-ring-margin.png'),
            ('A3-NTC-returns.png', 'Drawings/A3-NTC-returns.png'),
            ('A3-NTC-pcie-returns.png', 'Drawings/A3-NTC-pcie-returns.png'),
            ('A3-NTC-vin.png', 'Drawings/A3-NTC-vin.png'),
            ('A3-NTC-outer-width.png', 'Drawings/A3-NTC-outer-width.png'),
            ('A3-NTC-inner-width.png', 'Drawings/A3-NTC-inner-width.png'),
            ('A3-NTC-line-widths.csv', 'Checks/A3-NTC-line-widths.csv'),
            ('A3-NTC-raw-feed.png', 'Drawings/A3-NTC-raw-feed.png'),
            ('A3-NTC-jtag.png', 'Drawings/A3-NTC-jtag.png'),
            ('A3-NTC-Type-VII-ring-screen.png', 'Drawings/A3-NTC-Type-VII-ring-screen.png'),
            ('A3-NTC-Type-VII-ring-screen.csv', 'Checks/A3-NTC-Type-VII-ring-screen.csv'),
            ('A3-NTC-mask-gap.png', 'Drawings/A3-NTC-mask-gap.png'),
            ('A3-NTC-mask-gap.csv', 'Checks/A3-NTC-mask-gap.csv'),
            ('A3-NTC-compensated-hole-spacing.svg', 'Drawings/A3-NTC-compensated-hole-spacing.svg'),
            ('A3-NTC-inner-clearance.csv', 'Checks/A3-NTC-inner-clearance.csv'),
            ('A3-NTC-initial-drill-changes.csv', 'Checks/A3-NTC-initial-drill-changes.csv'),
            ('A3-NTC-drill-changes.csv', 'Checks/A3-NTC-drill-changes.csv'),
            ('A3-NTC-C2-via-coupon.zip', 'Coupon/A3-NTC-C2-via-coupon.zip'),
            ('A3-NTC-hot-divider-copper.png', 'CAM-Review/A3-NTC-hot-divider-copper.png'),
            ('A3-NTC-BG381-registration.png', 'Drawings/A3-NTC-BG381-registration.png'),
            *((f'layers/{f}', f'Drawings/Layers/{f}') for _, f in files),
            ('A3-NTC-C2-section-map.png', 'Drawings/A3-NTC-C2-section-map.png'),
            ('A3-NTC-bottom-CAD-CAM.png', 'Drawings/A3-NTC-bottom-CAD-CAM.png'),
        ):
            target = ntc_dir / filename
            shipped = ntc.read(member)
            if not target.is_file() or target.read_bytes() != shipped:
                target.write_bytes(shipped)
    from build_a3_ntc_via_review import build as build_via_review
    build_via_review(ntc_dir)
    sheets = check_package_sheets(sheet_index, 'card-a3-spi', 17, ROOT / 'hardware/x61_accel_a3',
                                  'Hardware/Card', 'Assembly')
    bench_directory = 'hardware/b1-12v-monitor'
    bench_sheets = check_package_sheets(sheet_index, 'bench-b110', 10, ROOT / bench_directory,
                                        bench_directory, 'Review')
    assemblies = [check_package_sheets(sheet_index, 'bench-b111-'+name, 10, None,
                  prefix+'hardware/b1-cem-release-timer', prefix+'Review', 'B1.11-schematic.pdf')
                  for name, prefix in [('combined','MINI-3V3-CEM-AUX/'), ('trial','')]]
    artwork_dir = 'assets/artwork/card-spi'
    for _, filename in files:
        if not (REVIEW / artwork_dir / filename).is_file():
            raise FileNotFoundError(f'A3 SPI first-article CAM preview {filename}')
    data = {**data, 'projects': [project for project in data['projects'] if project['id'] == 'bench'],
            'currentA3Schematics': sheets,
            'currentBenchSchematics': bench_sheets,
            'bench111Schematics': assemblies,
            'ntcArtwork': [{'label': label, 'path': f'a3-ntc-push-pull/layers/{filename}'}
                           for label, filename in files],
            'currentA3Artwork': [{'label': label, 'path': f'{artwork_dir}/{filename}'}
                                 for label, filename in files] + [{
                                     'label': 'SPI 하면 거버와 도금 드릴 중첩',
                                     'path': 'a3-spi-bias/A3-SPI-bias-CAM.png',
                                 }, {
                                     'label': 'SPI PTH·NPTH 공정 간격',
                                     'path': 'assets/manufacturing/a3-spi-via-rings.svg',
                                 }, {
                                     'label': 'SPI 상면 · U1 랜드·마스크·실크·드릴 정합',
                                     'path': 'assets/artwork/card-spi/A3-SPI-BG381-registration.png',
                                 }, {
                                     'label': 'In5.Cu CORE 1.1 V 전원 인입 전후',
                                     'path': 'a3-direct-monitor/a3-core-in5-comparison.png',
                                 }, {
                                     'label': 'In5.Cu IO 1.8 V 서쪽 공급부 전후',
                                     'path': 'a3-direct-monitor/a3-io-in5-comparison.png',
                                 }, {
                                     'label': 'In2.Cu SERDES 1.1 V 중앙 공급부 전후',
                                     'path': 'a3-direct-monitor/a3-serdes-in2-comparison.png',
                                 }, {
                                     'label': 'In5.Cu AUX 2.5 V 공급부 전후',
                                     'path': 'a3-direct-monitor/a3-aux-in5-comparison.png',
                                 }, {
                                     'label': '보정 드릴 간격 전후 비교',
                                     'path': 'assets/manufacturing/a3-tps3898-hole-spacing.svg',
                                 }, {
                                     'label': '접지 Type VII 보강과 DONE_BUF 이동',
                                     'path': 'assets/manufacturing/a3-tps3898-done-via-lands.png',
                                 }, {
                                     'label': 'Type VII 환형 동박 보강',
                                     'path': 'assets/manufacturing/a3-tps3898-type-vii-rings.svg',
                                 }, {
                                     'label': 'Type VII In2–In5 보강 위치',
                                     'path': 'assets/manufacturing/a3-tps3898-inner-ring-map.svg',
                                 }, {
                                     'label': 'Type VII In1·In6 기준면 보강 위치',
                                     'path': 'assets/manufacturing/a3-tps3898-reference-ring-map.svg',
                                 }, {
                                     'label': 'C1 솔더마스크 정합 검사 쿠폰',
                                     'path': 'assets/manufacturing/a3-c1-mask-coupon.svg',
                                 }, {
                                     'label': 'C2 비아 단면 검사 위치',
                                     'path': 'assets/manufacturing/a3-c2-section-map.png',
                                 }]}
    template = (ROOT / 'scripts/review_template.html').read_text(encoding='utf-8')
    # Validate literal links for the generated page, including all revision cards.
    static_html = template.split('<script id="reviewData"', 1)[0]
    links = re.findall(r'(?:href|src)="([^"]+)"', static_html)
    links.extend(re.findall(r'<option value="(current/[^"]+)"', static_html))
    for link in links:
        if link.startswith(('https://', 'http://', '#')):
            continue
        filename = urlsplit(link).path
        if filename.startswith('current/'):
            from serve_review import ASSETS
            archive, member = ASSETS['/review/' + filename]
            with zipfile.ZipFile(ROOT / archive) as package:
                if package.getinfo(member).file_size <= 0:
                    raise ValueError(link)
            continue
        if not (REVIEW / filename).is_file():
            raise FileNotFoundError(link)
    blob = json.dumps(data, ensure_ascii=False).replace('</', r'<\/')
    (REVIEW / 'index.html').write_text(template.replace('__REVIEW_DATA__', blob), encoding='utf-8', newline='\n')


if args.refresh_index:
    write_index(read(REVIEW / 'data/review.json'))
    raise SystemExit(0)


def relative(path):
    path=str(path).replace('\\','/')
    return path[7:] if path.startswith('review/') else path

def file_entry(path,kind,label=None):
    p=REVIEW/relative(path)
    if not p.is_file():
        if draft:return None
        raise FileNotFoundError(p)
    return {'path':relative(path),'kind':kind,'label':label or p.name,'sha256':sha(p),'bytes':p.stat().st_size}

fabrication=read(REVIEW/'data/fabrication.json')
schematics={p['id']:p for p in read(REVIEW/'data/schematics.json')['projects']}
model_report=read(REVIEW/'data/models.json')
model_projects={p['id']:p for p in model_report['projects']}
assembly_projects={p['id']:p for p in read(REVIEW/'data/assembly.json')['projects']}
now=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec='seconds')
projects=[]

for key,fb in fabrication['boards'].items():
    m=model_projects[key];s=schematics[key];stats=fb['stats'];checks=fb['checks']
    assembly_map=assembly_projects[key]
    if not draft:
        assert sha(ROOT/fb['source'])==fb['source_sha256'],f'{key}: regenerate fabrication report after board changes'
        assert sha(ROOT/m['board'])==m['board_sha256'],f'{key}: regenerate model report after board changes'
        assert sha(ROOT/assembly_map['source'])==assembly_map['source_sha256'],f'{key}: regenerate assembly map after board changes'
        assert len(m['footprints'])==stats['footprints'],f'{key}: incomplete model inventory'
        assert fb['cam']['outline_extent_agrees_with_cad_within_0_01mm'],f'{key}: CAM outline mismatch'
        assert fb['cam']['drill_object_total_matches_cad'],f'{key}: CAM drill mismatch'
        for output in fb['outputs']:
            assert sha(ROOT/output['path'])==output['sha256'],f"{key}: altered CAM output {output['path']}"
        assert sha(REVIEW/s['pdf'])==s['pdf_sha256'],f'{key}: schematic PDF changed'
        for page in s['pages']:
            assert sha(REVIEW/page['source'])==page['source_sha256'],f"{key}: stale schematic page {page['page']}"
            assert sha(REVIEW/page['path'])==page['preview_sha256'],f"{key}: schematic PNG changed"
    dimensions=stats['outline_nominal_bbox_mm'][2:]
    card=key=='card';short=(s['revision']+' 이전 기준판') if card else '벤치 '+s['revision']
    saved_stack=read_stack(ROOT/fb['source'],card=card,expected_layers=stats['copper_layers'])
    saved_stack['source']=fb['source']
    title=s['title']
    boardpath='../'+m['board']
    p={'id':key,'title':title,'shortTitle':short,
       'description':f"{dimensions[0]:g} × {dimensions[1]:g} mm · {stats['nominal_thickness_mm']:g} mm · "+('Mini PCIe Gen1 x1 목표' if card else 'Pi 5 외부 호스트 · 두 소켓 / 한 DUT'),
       'project':boardpath.replace('.kicad_pcb','.kicad_pro'),'pcb':boardpath,'pdf':s['pdf'],'pages':s['pages'],
       'sourceSha256':fb['source_sha256'],
       'metrics':{'parts':stats['footprints'],'layers':len(stats['copper_layers']),'unconnected':checks['unconnected_items'],
         'drc':checks['drc_violations'],'drcErrors':checks.get('drc_errors'),'drcWarnings':checks.get('drc_warnings'),'parity':checks['schematic_parity'],'tracks':stats['track_segments'],'vias':stats['vias'],
         'pads':stats['pads_numbered'],'erc':None},
       'copperLayers':stats['copper_layers'],'views':[],'models':[],'artwork':[],'issues':[],'files':[],
       'stack':saved_stack,'stackNote':stack_note(saved_stack,card=card),
       'assemblyNote':('FPGA는 동일 caBGA381 패키지 라이브러리, J3는 공식 Hirose 모델입니다. DNP R1/R2는 조립 3D에서 제외합니다. 새 IC별 모델 확보 상태와 X61 섀시 간섭 검토는 아래 목록에서 확인할 수 있습니다.' if card else '현재 캐리어와 Pi 5·베이스·지지대·브래킷의 명목 조립 모델을 함께 제공합니다. 파란 FFC는 배선 공간 형상입니다. 실제 케이블·체결부 공차와 하중 시험은 남아 있습니다.'),
       'downloadNote':'REVIEW_ONLY 출력입니다. '+('미배선이 남아 있습니다. ' if checks['unconnected_items'] else '배선 검사를 통과했으며 실물 전기·기구 검증이 남아 있습니다. ')+'제작 승인 전 검토 데이터입니다.',
       'routingStatus':'배선 진행 · 제작 보류' if checks['unconnected_items'] else '배선 검사 통과 · 실물 검증 전',
       'reportLinks':[{'label':'아트웍 점검 근거','path':'../docs/artwork-review.md'},{'label':'3D 모델 점검 근거','path':'../docs/3d-review.md'},{'label':'유통사 라이브러리 확인','path':'../docs/library-sources.md'}]}
    # Read the latest ERC result, not the DRC count or a hard-coded success value.
    erc_path=ROOT/('build/erc.rpt' if card else 'build/bench/erc.rpt')
    if erc_path.exists():
        text=erc_path.read_text(encoding='utf-8')
        match=re.search(r'ERC.*?(\d+) 오류 (\d+) 경고',text)
        if match:p['metrics']['erc']=int(match[1])+int(match[2])
    if p['metrics']['erc'] is None and not draft:raise RuntimeError('ERC report unavailable: '+str(erc_path))

    for v in sorted(m['views'],key=lambda v:'oblique' not in v['path']):
        angle='사선' if 'oblique' in v['path'] else '윗면' if 'top' in v['path'] else '아랫면'
        p['views'].append({'label':angle+' · 현재 PCB','path':relative(v['path']),
          'note':'KiCad 3D 렌더. '+('주황색은 도면 치수로 만든 근사 외형입니다.' if m['counts'].get('approximate',0) else 'U1은 디지키의 동일 패키지 라이브러리 모델입니다.' if card else '커넥터는 제조사 STEP 모델을 적용했습니다.')+(' DNP R1/R2는 제외했습니다.' if card else '')})
    if not card:
        mechanics=REVIEW/'3d/bench-mechanics/mechanics.json'
        if mechanics.exists():
            assembly=read(mechanics)
            if not draft:
                for model_input in assembly['input_pcbs'].values():
                    assert sha(ROOT/model_input['pcb'])==model_input['pcb_sha256'],'Regenerate fixture after PCB changes: '+model_input['pcb']
            for mode,label in [('mini','Mini PCIe'),('cem','일반 PCIe')]:
                for angle,angle_label in [('oblique','사선'),('top','평면')]:
                    p['views'].append({'label':label+' 시험 위치 · 전체 조립 '+angle_label,'path':f'3d/bench-mechanics/assembly-{mode}-{angle}.png',
                      'step':f'3d/bench-mechanics/assembly-{mode}.step.zip',
                      'note':('현행 저상형 A3와 B1, 공식 Pi 5 조립. H1/H2 M2 체결과 JM1 삽입은 기구 문서의 치수와 대조하십시오.'
                              if mode == 'mini' else 'B1과 공식 Pi 5 조립. 반투명 카드는 DUT 공간 확인용 외형입니다.')})
            for name,label in [('baseplate','베이스 가공 도면'),('bracket','브래킷 가공 도면'),('ffc-route','50 mm FFC 경로')]:
                p['views'].append({'label':label,'path':f'3d/bench-mechanics/{name}-drawing.svg','note':'기구 문서의 치수·공차·조립 순서와 함께 검토하십시오.'})
            p['reportLinks'] += [{'label':'배선·임피던스 검증','path':'../docs/bench-routing.md'},
                                 {'label':'JC1 접지 기준면 수정 전후','path':'assets/artwork/bench-launch-comparison.png'},
                                 {'label':'전체 기구 설계','path':'../docs/bench-mechanical-design.md'}]
        p['reportLinks'].append({'label':'REFCLK 프로브 좌표와 측정 방법',
                                 'path':'../docs/interface-bench.md#refclk-계측'})
        p['views'].append({'label':'Mini·CEM REFCLK 측정점 확대',
                           'path':'assets/artwork/bench/b1-refclk-probe-locations.png',
                           'note':'Mini는 상면, CEM은 하면입니다. 저부하 차동 프로브를 사용합니다.'})
    else:
        p['reportLinks'] += [{'label':'USB-C 회로·조립','path':'../docs/usb-c-hardware-design.md'},{'label':'정밀 전원 감시','path':'../docs/card-power-design.md'},{'label':'전원 커패시터 품번·유효 용량','path':'../docs/card-capacitor-selection.md'},{'label':'새 IC 모델 제공처','path':'../docs/card-model-sources.md'}]
        p['reportLinks'] += [
            {'label':'A3 P0–P2 수정·검증','path':'../docs/a3-review-findings.md'},
            {'label':'이전 기준판 전원·미사용 핀 5장 발췌 PDF','path':'../docs/schematics/history/x61-accelerator-A3-baseline-power-and-io.pdf'},
            {'label':'SERDES 부하 과도응답','path':'../docs/card-pdn-transient.md'},
            {'label':'SERDES 필터 후보·부하 해제 파형','path':'../docs/card-serdes-filter-qualification.md'},
        ]
        p['reportLinks'].append({'label':'이 카드의 적층·제조 요구','path':'../docs/card-eight-layer-stack.md' if saved_stack['layer_count']==8 else '../docs/card-fabrication-requirements.md'})
    p['overview3d']=p['views'][0]['path']
    p['step']=next(relative(e['path']) for e in m['exports'] if str(e['path']).lower().endswith(('.step','.stp')))
    for ref in m['footprints']:
        modelnames=[x['path'].replace('${KICAD9_3DMODEL_DIR}/','KiCad/') for x in ref.get('models',[])]
        notes={'stock':'표준 패키지 형상. 발주 MPN의 높이·공차를 인증한 모델은 아닙니다.',
          'not_applicable':'카드 접점·노출 패드·고정홀 등 별도 실장 부품 모델 비대상.',
          'missing':'현재 해석 가능한 3D 모델이 없습니다.',
          'approximate':'제조사 도면 치수를 사용한 근사 외형. 세부 형상·체결 검증에는 사용할 수 없습니다.',
          'package_match':'동일 패키지의 공급처 라이브러리 모델입니다. 부품별 치수·단자·방향 대조 근거는 3D 보고서에 있습니다.',
          'drawing_derived':'공식 기계 도면으로 만든 패키지와 단자 형상입니다. 제조사 제공 CAD가 아니며 공차·납땜 형상은 별도 검토 대상입니다.',
          'vendor':'제조사 제공 모델. PCB 좌표계에 맞춘 변환값은 모델 보고서에 기록했습니다.'}
        p['models'].append({'ref':ref['ref'],'footprint':ref['footprint'],'model':' | '.join(modelnames),
          'status':ref['status'],'side':'윗면' if ref.get('board_side')=='top' else '아랫면',
          'dnp':ref.get('dnp',False),'note':notes.get(ref['status'],ref.get('note','')),'source':ref.get('source')})

    base=REVIEW/'assets/artwork'/key
    for side,label in [('top','앞면 합성'),('bottom','뒷면 합성')]:
        cg='front' if side=='top' else 'back'
        p['artwork'].append({'label':label+' · 거버','path':f'assets/artwork/{key}/REVIEW_ONLY_{side}-GERBER.png',
          'cadPath':f'assets/artwork/{key}/REVIEW_ONLY_{cg}-CAD.svg',
          'note':'실제 거버를 다시 읽어 구리·솔더마스크·실크를 합성했습니다. 뒷면은 보기 방향을 확인하십시오.'})
    p['overviewArtwork']=p['artwork'][0]['path']
    for side,label in [('top','앞면'),('bottom','뒷면')]:
        p['artwork'].append({'label':label+' 부품 위치·전체 참조','path':f'assets/assembly/{key}/{key}-{side}-assembly.svg','note':'실제 KiCad 좌표와 패드로 만든 조립 지도. 실크에서 생략한 부품 번호도 표시합니다.'})
    p['reportLinks'].append({'label':'클릭으로 부품·핀·네트 검사','path':f'assembly.html?board={key}'})
    p['reportLinks'].append({'label':'배선 방식과 1차 배선 후 직접 검토','path':'../docs/routing-review-process.md'})
    if card:p['reportLinks'].append({'label':'진행 중인 배선 후보와 수정 전후','path':'routing.html'})
    layer_order=stats['copper_layers']+['F.Mask','B.Mask','F.Silkscreen','B.Silkscreen','F.Paste','B.Paste','Edge.Cuts']
    def layer_name(layer):return Path(layer['file']).stem.rsplit('-',1)[-1].replace('_','.')
    for layer in sorted(fb['cam']['layers'],key=lambda a:layer_order.index(layer_name(a))):
        name=layer_name(layer);stem=Path(layer['file']).stem
        p['artwork'].append({'label':name,'layer':name,'path':relative(layer.get('png') or layer['svg']),
          'cadPath':f'assets/artwork/{key}/cad-layers/{stem}.svg','file':relative(layer['file']),
          'note':f"실제 {name} 거버 · {layer['objects']}개 도형. 마스크 층은 개구부이며 구리와 의미가 다릅니다."})
    for drill in fb['cam']['drills']:
        stem=Path(drill['file']).stem
        # Drill maps are exported by KiCad; include them when available in the layer picker.
        candidates=list((REVIEW/'fabrication'/key).glob(stem+'-drl_map.svg'))
        if candidates:p['artwork'].append({'label':'드릴 맵 · '+drill['plating_from_kicad_filename'],
          'path':str(candidates[0].relative_to(REVIEW)).replace('\\','/'),'file':relative(drill['file']),
          'note':'KiCad Excellon 드릴 맵. 도금홀(PTH)과 비도금홀(NPTH)을 분리했습니다.'})
    minimum_silk=min((t['height_mm'] for t in stats['silkscreen_text']),default=None)
    default=next((c for c in stats['net_settings']['classes'] if c['name']=='Default'),{})
    p['processFacts']=[{'label':'외곽','value':f"{dimensions[0]:g} × {dimensions[1]:g} mm / 폐곡선 검사 확인"},
       {'label':'홀','value':f"PTH {stats['pth_holes']}개 · NPTH {stats['npth_holes']}개 / 드릴 개수 대조"},
       {'label':'현재 구리 간격 설정','value':f"Default netclass {default.get('clearance','미정')} mm"},
       {'label':'실크 최소 글자','value':f'{minimum_silk:g} mm (제조사 공정 승인 전)' if minimum_silk else '미확인'},
       {'label':'PCIe 배선','value':f"고속 신호 track {stats['high_speed_track_segments']}개 / 인터페이스별 임피던스·길이 편차 규칙 적용"},
       {'label':'미배선 집계','value':'전체 KiCad 연결 그래프 사용. DRC 보고서 표시 상한과 별도로 집계합니다.'}]
    for issue in fb['issues']:
        suffix=issue['id'].replace(key+'-','')
        translated={
          'incomplete-routing':('PCB 연결 배선 미완료',f"미배선 연결 {checks['unconnected_items']}건이며 PCIe 고속 배선은 {stats['high_speed_track_segments']}개입니다. 현재 거버의 생성 성공은 배선 완료를 의미하지 않습니다."),
          'stackup':('제조 적층 승인 전','화면의 단면 수치는 해당 PCB에 저장된 설계값입니다. 실제 압착 유전체·동박·재료·도금 공차와 임피던스 쿠폰의 제조사 승인 및 납품 검증은 별도입니다.'),
          'constraints':('PCIe 배선 제약 미설정','Default netclass만 있으며 인터페이스별 임피던스·길이·쌍내 편차 규칙이 없습니다. 고속 배선 전에 검증된 조건을 입력해야 합니다.'),
          'manufacturing-minima':('제조 공정 최소값 검토 필요','최소 트랙 폭·실크 간격과 마스크 최소 폭이 0입니다. Default netclass의 구리 간격 0.2 mm는 적용됩니다. 제조사 공정에 맞춘 하한 검사가 필요합니다.'),
          'impedance-qualification':('명목 임피던스와 실물 검증','제조사 적층·계산값을 저장하고 배선 규칙에 반영했습니다. 완성 PCB 공차·쿠폰과 실제 PCIe 링크 품질은 실물로 확인해야 합니다.'),
          'drc':('DRC 경고·오류와 회로도 대조',f"DRC 전체 {checks['drc_violations']}건"+(f"(오류 {checks['drc_errors']} / 경고 {checks['drc_warnings']})" if 'drc_errors' in checks else '')+f", 회로도 대조 {checks['schematic_parity'] if checks['schematic_parity'] is not None else '미실행'}. 배선 미완료 경고를 포함한 개별 검사 보고서를 확인하십시오."),
          'finger-finish':('카드 접점 도금·모서리 공정 미확정','거버에는 접점 형상이 있지만 최종 도금·베벨·보드 두께 및 외곽 공차를 승인한 제작 사양서가 없습니다.')}
        title,detail=translated.get(suffix,(issue['finding'],issue.get('follow_up','')))
        p['issues'].append({'severity':'blocker' if issue['severity'] in ('BLOCKER','HIGH') else 'review',
          'title':title,'detail':detail,'basis':issue['basis']})
    p['issues'].append({'severity':'review','title':'표준 패키지 모델의 공차는 미검증',
       'detail':'모델 경로·표시·회전·위치를 점검했습니다. 표준 패키지 외형만으로 실제 발주 MPN의 높이·세부 형상과 실장 공차를 보증하지 않습니다.',
       'basis':'모든 footprint의 3D 모델 목록과 변환값 기록'})
    if card:
        if any(x['ref']=='U1' and x['status']=='approximate' for x in p['models']):
            p['issues'].append({'severity':'review','title':'FPGA U1은 치수 기반 근사 외형','detail':'17 × 17 × 1.76 mm 외형을 Lattice 패키지 도면 기준으로 표시했습니다. X61 섀시·열전달재·실장 공차를 포함한 실제 간섭 검증은 남아 있습니다.','basis':'Lattice 패키지 도면 / 모델 보고서'})
        elif any(x['ref']=='U1' and x['status']=='package_match' for x in p['models']):
            p['issues'].append({'severity':'review','title':'FPGA U1 라이브러리 모델의 적용 범위','detail':'LFE5U-25F-8BG381C용 caBGA381 모델을 기구 패키지 대조 후 사용했습니다. 회로의 LFE5UM-25F-8BG381C 품번·전기 핀 연결은 유지했습니다. 실장 공차·최대 높이와 X61 섀시 간섭은 별도 검토 대상입니다.','basis':'디지키 / Ultra Librarian / Lattice 패키지 도면 — 3D 보고서'})
        p['issues'] += [
          {'severity':'review','title':'USB-C와 전원 감시의 검증 조건','detail':'온보드 USB-C·FT232H·1.8V JTAG 격리 및 TPS386000 감시 회로를 추가했습니다. EEPROM 설정, USB 전류 허용, 부하·리플·전압 복귀 여유와 실제 동작은 하드웨어 문서의 시험 조건으로 검증해야 합니다.','basis':'docs/usb-c-hardware-design.md / docs/card-power-design.md'}]
    else:
        if any(x['ref']=='JC1' and x['status']=='approximate' for x in p['models']):
            p['issues'].append({'severity':'review','title':'PCIe JC1은 치수 기반 근사 외형','detail':'Samtec 도면에 근거한 주황색 외형입니다. 내부 접점·카드 삽입 공간·위치결정 핀의 상세 모델은 아닙니다.','basis':'Samtec 제품 도면 / 모델 보고서'})
        p['issues'] += [
          {'severity':'review','title':'벤치 기구의 실물 검증','detail':'현행 A3를 포함한 MINI 조립과 CEM 조립을 검토했습니다. JM1 접점부는 삽입 시험이 필요합니다. FFC 굽힘, M2 체결 및 DUT 하중은 실제 조립으로 확인합니다.','basis':'docs/bench-mechanical-design.md / mechanics.json'}]
    if any(x['status']=='missing' for x in p['models']):p['issues'].append({'severity':'review','title':'누락된 부품 3D 모델','detail':'부품별 모델 목록의 누락 분류를 확인하십시오.','basis':'모델 파일 경로 검사'})
    files=[file_entry(s['pdf'],'회로도 PDF'),file_entry(p['step'],'3D STEP')]
    for f in fb['outputs']:files.append(file_entry(f['path'],'CAM / 검사 보고'))
    for f in m['exports']:files.append(file_entry(f['path'],'3D STEP'))
    if not card:
        for file in sorted((REVIEW/'3d/bench-mechanics').iterdir()):
            if file.is_file() and file.suffix.lower() in ('.zip','.step','.dxf','.svg','.csv','.json'):
                files.append(file_entry(file.relative_to(REVIEW),'벤치 기구'))
    unique={f['path']:f for f in files if f}
    p['files']=list(unique.values())
    p['archive'] = '../docs/archive/a3-baseline/card-REVIEW_ONLY-gerber-drill.zip' if card else 'b1-cam-assembly-rfq.zip'
    p['files'].append(file_entry(p['archive'],'검토용 CAM ZIP'))
    projects.append(p)

data={'version':1,'generatedAt':now,'status':'REVIEW_ONLY_NOT_FOR_FABRICATION','draft':draft,'kicadVersion':'9.0.7','projects':projects,
      'auditSources':{'fabricationSha256':sha(REVIEW/'data/fabrication.json'),'modelsSha256':sha(REVIEW/'data/models.json'),'schematicsSha256':sha(REVIEW/'data/schematics.json')}}
paths=[]
paths += ['../docs/review-guide.md','../docs/schematic-review.md']
for p in projects:
    paths += [p['project'],p['pdf'],p['step'],p['archive']]
    paths += [x['path'] for x in p['views']+p['pages']+p['reportLinks']]
    paths += [view['step'] for view in p['views'] if 'step' in view]
    for a in p['artwork']:paths.extend(a[k] for k in ('path','cadPath','file') if a.get(k))
missing=sorted({path for path in paths if not (REVIEW/urlsplit(path).path).is_file()})
if missing and not draft:raise FileNotFoundError('Review assets missing: '+str(missing))
data['assetCheck']={'pathsChecked':len(set(paths)),'missing':missing}
(REVIEW/'data/review.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
write_index(data)
print(json.dumps({'projects':len(projects),'pages':sum(len(p['pages']) for p in projects),'models':sum(len(p['models']) for p in projects),'assets_checked':len(set(paths)),'missing':missing,'draft':draft},ensure_ascii=False))
