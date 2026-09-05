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
    drc=audit['native_DRC_counts'];assert isinstance(drc,dict),'Native DRC report required'
    assert sum(n for k,n in drc.items() if k.startswith('error:'))==data['drc_errors']
    assert sum(n for k,n in drc.items() if k.startswith('warning:'))==data['drc_warnings']
    assert data['status']=='PARTIAL_ROUTING_NOT_FOR_FABRICATION'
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
    for case in data['cases']:
        paths.extend(case['images'].values())
        paths.extend(case.get('evidence',[]))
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
