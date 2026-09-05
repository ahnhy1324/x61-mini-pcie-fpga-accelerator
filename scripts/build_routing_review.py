"""Build the separately labelled partial-routing review from a frozen PCB.

The manifest must point to the exact native PCB and saved audit. This does not
replace the placement board, export fabrication Gerbers, or certify routing.
"""
from pathlib import Path
import argparse,hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'review'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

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
    layers=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
    assets=REVIEW/'assets/routing/current';assets.mkdir(parents=True,exist_ok=True)
    receipt_path=assets/'source.json'
    if not export:
        receipt=json.loads(receipt_path.read_text(encoding='utf8'))
        assert receipt['pcb_sha256']==data['pcb_sha256'],'Native layer plots belong to another PCB; use --export'
    data['layers']=[]
    bounds=data['board_bounds_mm'];x,y,x2,y2=bounds
    for layer in layers:
        out=assets/(layer.replace('.','_')+'.svg')
        if export:
            subprocess.run([data['kicad_cli'],'pcb','export','svg','--layers',layer+',Edge.Cuts',
                            '--mode-single','--exclude-drawing-sheet','--output',str(out),str(board)],check=True)
            text=out.read_text(encoding='utf8')
            text=re.sub(r'width="[^"]+" height="[^"]+" viewBox="[^"]+"',
                        f'width="{x2-x+2}mm" height="{y2-y+2}mm" viewBox="{x-1} {y-1} {x2-x+2} {y2-y+2}"',text,count=1)
            out.write_text(text,encoding='utf8')
        assert out.is_file(),str(out)
        if not export:assert sha(out)==receipt['files'][out.name],'Native SVG changed after export'
        data['layers'].append({'label':layer,'path':out.relative_to(REVIEW).as_posix(),'sha256':sha(out)})
    if export:
        receipt={'pcb':data['pcb'],'pcb_sha256':data['pcb_sha256'],'files':{Path(row['path']).name:row['sha256'] for row in data['layers']},'export':'KiCad pcb export svg; exact copper, cropped page viewBox only; all layers viewed from top'}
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--export',action='store_true');args=ap.parse_args();build(args.export)
