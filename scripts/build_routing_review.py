"""Build the separately labelled partial-routing review from a frozen PCB.

The manifest must point to the exact native PCB and saved audit. This does not
replace the placement board, export fabrication Gerbers, or certify routing.
"""
from pathlib import Path
import argparse,hashlib,json,re,subprocess
from card_stack_display import read_stack,stack_note

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'review'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def layer_plots(board,assets,cli,*,export,bounds=None,receipt=None):
    stack=read_stack(board);assets.mkdir(parents=True,exist_ok=True);rows=[]
    if not export:
        assert receipt['pcb_sha256']==sha(board),'Native layer plots belong to another PCB; use --export'
        assert set(receipt['files'])=={n.replace('.','_')+'.svg' for n in stack['copper_order']},'Layer receipt does not match the saved copper stack'
    for layer in stack['copper_order']:
        out=assets/(layer.replace('.','_')+'.svg')
        if export:
            subprocess.run([cli,'pcb','export','svg','--layers',layer+',Edge.Cuts',
                            '--mode-single','--exclude-drawing-sheet','--output',str(out),str(board)],check=True)
            if bounds is not None:
                x,y,x2,y2=bounds;text=out.read_text(encoding='utf8')
                text,n=re.subn(r'width="[^"]+" height="[^"]+" viewBox="[^"]+"',
                              f'width="{x2-x+2}mm" height="{y2-y+2}mm" viewBox="{x-1} {y-1} {x2-x+2} {y2-y+2}"',text,count=1)
                assert n==1,'KiCad SVG page attributes missing'
                out.write_text(text,encoding='utf8',newline='\n')
        assert out.is_file(),str(out)
        if not export:assert sha(out)==receipt['files'][out.name],'Native SVG changed after export'
        rows.append({'label':layer,'path':out,'sha256':sha(out)})
    return stack,rows


def build(export=False):
    data=json.loads((ROOT/'docs/data/card-routing-current.json').read_text(encoding='utf8'))
    board=ROOT/data['pcb']
    assert sha(board)==data['pcb_sha256'],'Routing review PCB changed; audit the new snapshot first'
    audit=json.loads((ROOT/data['audit']).read_text(encoding='utf8'))
    assert audit['source_sha256']==data['pcb_sha256'],'Audit belongs to another PCB'
    assert audit['counts']==data['counts'],'Routing counts differ from audit'
    assert audit['pad_net_parity']['errors']==0
    assert audit['GND']['main_both_planes']==audit['GND']['total']==340,'Ground pads lost their reference planes'
    environment=json.loads((ROOT/data['environment_audit']).read_text(encoding='utf8'))
    assert environment['candidate_sha256']==data['pcb_sha256'],'Environment audit belongs to another PCB'
    assert environment['counts']['tracks']==data['counts']['tracks']
    assert environment['counts']['vias']==data['counts']['vias']
    drc=audit['native_DRC_counts'];assert isinstance(drc,dict),'Native DRC report required'
    assert sum(n for k,n in drc.items() if k.startswith('error:'))==data['drc_errors']
    assert sum(n for k,n in drc.items() if k.startswith('warning:'))==data['drc_warnings']
    assert data['status']=='PARTIAL_ROUTING_NOT_FOR_FABRICATION'
    supplies=audit['regulator_source_connectivity']
    assert all(row['pass'] for row in supplies.values()),'Regulator source is disconnected from power pads; do not adopt the candidate'
    data['checks']=[row for row in data['checks'] if row[0]!='실제 regulator 공급원 연결']
    data['checks'].append(['실제 regulator 공급원 연결',', '.join(f"{net} {row['source_connected_pad_count']}/{row['total_pads']}패드" for net,row in supplies.items())+' · pad/track/via와 실제 filled island를 합쳐 공급원부터 검사'])
    if 'local_rail_source_connectivity' in audit:
        rails=audit['local_rail_source_connectivity'];failed=[net for net,row in rails.items() if not row['pass']]
        data['checks']=[row for row in data['checks'] if row[0]!='로컬 전원 가지의 공급원 연결']
        data['checks'].append(['로컬 전원 가지의 공급원 연결',f"{len(rails)-len(failed)}/{len(rails)}개 net의 전체 패드 연결. 미완료: "+(', '.join(failed) if failed else '없음')+' · 비아 인출 확인과 공급원까지의 연결은 별도 검사'])
    assets=REVIEW/'assets/routing/current';assets.mkdir(parents=True,exist_ok=True)
    receipt_path=assets/'source.json'
    receipt=None if export else json.loads(receipt_path.read_text(encoding='utf8'))
    stack,plots=layer_plots(board,assets,data['kicad_cli'],export=export,bounds=data['board_bounds_mm'],receipt=receipt)
    layers=stack['copper_order'];data['stack']=stack;data['stackNote']=stack_note(stack)
    stack['source']=data['pcb']
    data['checks']=[row for row in data['checks'] if row[0] not in ('이 후보의 실제 저장 적층','접지 연결')]
    data['checks'].append(['접지 연결',f"GND {audit['GND']['main_both_planes']}/{audit['GND']['total']}개 · 이 후보의 "+' / '.join(stack['ground_layers'])+' 접지면 기준 검사'])
    data['checks'].append(['이 후보의 실제 저장 적층',data['stackNote']])
    data['layers']=[{'label':row['label'],'path':row['path'].relative_to(REVIEW).as_posix(),'sha256':row['sha256']} for row in plots]
    if export:
        receipt={'pcb':data['pcb'],'pcb_sha256':data['pcb_sha256'],'profile':stack['profile'],'copper_order':layers,'files':{Path(row['path']).name:row['sha256'] for row in data['layers']},'export':'KiCad pcb export svg; exact copper, cropped page viewBox only; all layers viewed from top'}
        receipt_path.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    paths=[data['pcb'],data['audit'],data['environment_audit']]
    if data.get('latest_general_routing_trial'):paths.append(data['latest_general_routing_trial']['report'])
    if data.get('latest_local_supply_trial'):paths.append(data['latest_local_supply_trial']['report'])
    if data.get('input_margin_review'):
        paths.extend([data['input_margin_review']['document'],data['input_margin_review']['data']])
    for case in data['cases']:
        paths.extend(case['images'].values())
        paths.extend(case.get('evidence',[]))
        if case.get('image_receipt'):
            paths.append(case['image_receipt'])
            image_receipt=json.loads((ROOT/case['image_receipt']).read_text(encoding='utf8'))
            for state,path in case['images'].items():
                matches=[row for row in image_receipt['views'] if row['png']==Path(path).name]
                assert len(matches)==1
                assert matches[0]['pcb_sha256']==case[state+'_sha256'],'Comparison image belongs to another snapshot'
                assert matches[0]['png_sha256']==sha(ROOT/path),'Comparison image changed after native export'
    missing=[path for path in paths if not (ROOT/path).is_file()]
    assert not missing,missing
    data['asset_check']={'checked':len(paths)+len(layers),'missing':[]}
    template=(ROOT/'scripts/routing_review_template.html').read_text(encoding='utf8')
    blob=json.dumps(data,ensure_ascii=False).replace('</',r'<\/')
    (REVIEW/'routing.html').write_text(template.replace('__ROUTING_DATA__',blob),encoding='utf8')
    (REVIEW/'data/routing.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'source_sha256':data['pcb_sha256'],'counts':data['counts'],'assets':data['asset_check']},ensure_ascii=False))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--export',action='store_true')
    ap.add_argument('--stack-preview',type=Path,help='Export raw native copper-layer previews only; no routing adoption claim')
    ap.add_argument('--output-dir',type=Path);ap.add_argument('--kicad-cli',default='C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
    ap.add_argument('--bounds',type=float,nargs=4,metavar=('X1','Y1','X2','Y2'));args=ap.parse_args()
    if args.stack_preview:
        if not args.output_dir:ap.error('--stack-preview requires --output-dir')
        stack,plots=layer_plots(args.stack_preview,args.output_dir,args.kicad_cli,export=True,bounds=args.bounds)
        preview={'status':'STACK_LAYER_PREVIEW_ONLY_NOT_ROUTING_APPROVAL','stack':stack,'files':[{**row,'path':str(row['path'])} for row in plots]}
        (args.output_dir/'source.json').write_text(json.dumps(preview,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
        print(json.dumps({'layers':stack['layer_count'],'source_sha256':stack['source_sha256'],'profile':stack['profile']}))
    else:build(args.export)
