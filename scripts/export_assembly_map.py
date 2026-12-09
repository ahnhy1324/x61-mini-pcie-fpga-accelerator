"""Read-only component maps from actual KiCad pad and footprint coordinates.

All references are shown on the assembly map, independent of crowded PCB silk.
This is a location/inspection aid; the native Gerbers remain manufacturing data.
"""
from pathlib import Path
import argparse, hashlib, html, json, re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree
import pcbnew as p
from pcb_drill_geometry import has_drilled_hole

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'review'
BOARDS = {
    'card-a3': ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb',
    'bench': ROOT / 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb',
    'card': ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb',
}
BOARD_TITLES = {'card-a3': 'A3 가속카드', 'bench': 'B1.1 벤치', 'card': '이전 A3 기준판'}
mm=p.ToMM
esc=lambda x:html.escape(str(x),quote=True)


def assembly_metadata(footprint, schematic_fields):
    """Use explicit part fields from the schematic and PCB."""
    def field(name):
        value=footprint.GetFieldByName(name)
        return schematic_fields.get(name) or (value.GetText() if value is not None else '')
    height_name=next((name for name in ('HeightMax_mm','HeightMax') if field(name).strip()),'')
    return {'manufacturer':field('Manufacturer'),'mpn':field('MPN'),
            'height_max':field(height_name) if height_name else '',
            'height_max_field':height_name}


def schematic_metadata(path):
    cli = shutil.which('kicad-cli')
    if cli is None:
        cli = Path(p.__file__).resolve().parents[2] / 'kicad-cli.exe'
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / 'schematic.xml'
        subprocess.run([str(cli), 'sch', 'export', 'netlist', '--format', 'kicadxml',
                        '--output', str(output), str(path)], check=True, capture_output=True)
        components = ElementTree.parse(output).findall('./components/comp')
    return {
        component.get('ref'): {field.get('name'): field.text for field in component.findall('./fields/field')}
        for component in components
    }


def probe_legends(key,board):
    """Read scoped probe aliases from saved drawing text, never part refs.

    Historical boards still show their actual U33 legend until the approved
    3V3 drawing delta is merged. The U33 power-mux component is not a probe.
    """
    if key not in ('card', 'card-a3'):return {}
    specs=json.loads((ROOT/'docs/data/card-probe-legends.json').read_text(encoding='utf-8'))['probes']
    drawings={q.m_Uuid.AsString():q for q in board.GetDrawings() if isinstance(q,p.PCB_TEXT)}
    footprints={f.GetReference():f for f in board.GetFootprints()}
    result={}
    for spec in specs:
        f=footprints.get(spec['ref']);drawing=drawings.get(spec['drawing_uuid'])
        if drawing is None:
            # A full generator run assigns new drawing UUIDs. Only a unique,
            # explicitly mapped actual alias can replace the historical ID.
            matches=[q for q in drawings.values() if q.GetLayer()==p.F_SilkS
                     and q.GetText() in {spec['legend'],spec['legacy_legend']}]
            if len(matches)==1:drawing=matches[0]
        if f is None or drawing is None:continue
        if {a.GetNetname() for a in f.Pads() if a.GetNumber()}!={spec['net']}:continue
        result[spec['ref']]={'silkscreen_legend':drawing.GetText(),
                            'silkscreen_legend_drawing_uuid':drawing.m_Uuid.AsString()}
    return result


def export(key,path,output_root=None):
    review=Path(output_root or REVIEW)
    source_hash=hashlib.sha256(path.read_bytes()).hexdigest()
    board=p.LoadBoard(str(path));poly=p.SHAPE_POLY_SET();assert board.GetBoardPolygonOutlines(poly)
    bbox=poly.BBox();x0,y0,x1,y1=map(mm,(bbox.GetLeft(),bbox.GetTop(),bbox.GetRight(),bbox.GetBottom()))
    parts=[];legends=probe_legends(key,board)
    fields = schematic_metadata(path.with_suffix('.kicad_sch')) if path in (BOARDS['card-a3'], BOARDS['bench']) else {}
    for f in board.GetFootprints():
        parts.append({'ref':f.GetReference(),'value':f.GetValue(),'footprint':str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),'side':'bottom' if f.IsFlipped() else 'top','x':mm(f.GetPosition().x),'y':mm(f.GetPosition().y),'angle':f.GetOrientationDegrees(),'dnp':f.IsDNP(),**assembly_metadata(f, fields.get(f.GetReference(), {})),'pads':[{'pin':a.GetNumber(),'net':a.GetNetname()} for a in f.Pads() if a.GetNumber()]})
        parts[-1].update(legends.get(f.GetReference(),{}))
    parts.sort(key=lambda q:(re.sub(r'\d','',q['ref']),int(re.sub(r'\D','',q['ref']) or 0)))
    output=review/'assets/assembly'/key;output.mkdir(parents=True,exist_ok=True)
    views=[]
    for side,layer in [('top',p.F_Cu),('bottom',p.B_Cu)]:
        def sx(x):return x0+x1-x if side=='bottom' else x
        def path_chain(chain):
            q=[chain.CPoint(i) for i in range(chain.PointCount())]
            return 'M'+' L'.join(f'{sx(mm(v.x)):.6f},{mm(v.y):.6f}' for v in q)+' Z'
        def shape_path(shape):
            chunks=[]
            for i in range(shape.OutlineCount()):
                chunks.append(path_chain(shape.COutline(i)))
                for j in range(shape.HoleCount(i)):chunks.append(path_chain(shape.CHole(i,j)))
            return ' '.join(chunks)
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0-2} {y0-5} {x1-x0+4} {y1-y0+8}" width="1600" role="img" aria-label="{key} {side} component map">',
             '<style>.body{fill:#e4ecf2;stroke:#627c90;stroke-width:.04}.pad{fill:#c9a447;stroke:none}.ref{font-family:Arial,sans-serif;font-size:.55px;fill:#07354d;paint-order:stroke;stroke:#fff;stroke-width:.13;stroke-linejoin:round;text-anchor:middle;dominant-baseline:middle}.component{cursor:pointer}.component:hover .body,.component.selected .body{fill:#74dadd;stroke:#007980;stroke-width:.12}.component.selected .ref{fill:#9e1d14;stroke-width:.23}</style>',
             f'<text x="{x0}" y="{y0-2}" font-family="Arial" font-size="1.1" fill="#133248">{key.upper()} / {side.upper()} / ASSEMBLY MAP / mm</text>',
             f'<path d="{shape_path(poly)}" fill="#fafcfb" stroke="#183d50" stroke-width=".1" fill-rule="evenodd"/>']
        for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
            pads=[a for a in f.Pads() if a.IsOnLayer(layer)]
            on_side=f.IsFlipped()==(side=='bottom')
            if not pads and not on_side:continue
            ref=f.GetReference();x,y=mm(f.GetPosition().x),mm(f.GetPosition().y)
            svg.append(f'<g class="component" data-ref="{esc(ref)}"><title>{esc(ref+" / "+f.GetValue())}</title>')
            if on_side:
                court=p.B_CrtYd if side=='bottom' else p.F_CrtYd
                boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==court]
                if boxes:
                    a,b,c,d=min(mm(z.GetLeft()) for z in boxes),min(mm(z.GetTop()) for z in boxes),max(mm(z.GetRight()) for z in boxes),max(mm(z.GetBottom()) for z in boxes)
                    svg.append(f'<rect class="body" x="{min(sx(a),sx(c)):.5f}" y="{b:.5f}" width="{c-a:.5f}" height="{d-b:.5f}" '+('stroke-dasharray=".2 .15" ' if f.IsDNP() else '')+'/>')
            for a in pads:
                outline=p.SHAPE_POLY_SET();a.TransformShapeToPolygon(outline,layer,0,p.FromMM(.002),p.ERROR_INSIDE)
                svg.append(f'<path class="pad" d="{shape_path(outline)}" fill-rule="evenodd"/>')
                if has_drilled_hole(a):
                    h=p.SHAPE_POLY_SET();a.TransformHoleToPolygon(h,0,p.FromMM(.002),p.ERROR_INSIDE)
                    svg.append(f'<path d="{shape_path(h)}" fill="#fff" fill-rule="evenodd"/>')
            if on_side:svg.append(f'<text class="ref" x="{sx(x):.5f}" y="{y:.5f}">{esc(ref)}</text>')
            svg.append('</g>')
        svg.append('</svg>');text='\n'.join(svg)
        if key=='bench':text=text.replace('font-size:.55px','font-size:1.1px')
        file=output/f'{key}-{side}-assembly.svg';file.write_text(text,encoding='utf-8')
        views.append({'side':side,'path':file.relative_to(review).as_posix(),'svg':text})
    assert hashlib.sha256(path.read_bytes()).hexdigest()==source_hash,'Assembly export changed source PCB'
    return {'id':key,'title':BOARD_TITLES[key],'source':path.relative_to(ROOT).as_posix(),'source_sha256':source_hash,'copper_layers':[board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack()],'parts':parts,'views':views}

def render_html(projects):
    """Render supplied assembly data, also allowing a small isolated fixture."""
    data=json.dumps(projects,ensure_ascii=False).replace('</','<\\/')
    template=r'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PCB 부품 위치·조립 검토</title><style>
    body{margin:0;font:15px/1.5 system-ui;background:#eff3f6;color:#15384c}header{padding:18px 25px;background:#123247;color:white;display:flex;gap:14px;align-items:center;flex-wrap:wrap}header a{color:#9de3ec}button,input,select{font:inherit;padding:6px 10px}main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:18px;padding:18px}.map{background:white;overflow:hidden;height:76vh;touch-action:none}.map svg{display:block;width:100%;height:100%;user-select:none}.map svg:active{cursor:grabbing}.controls{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:9px;background:#dce8ee}.controls small{margin-left:auto}.detail{background:white;padding:18px;overflow:auto;max-height:80vh}table{width:100%;border-collapse:collapse;font-size:12px}td,th{text-align:left;border-bottom:1px solid #dbe4e9;padding:6px;overflow-wrap:anywhere}h2{font-size:20px}small{display:block;color:#536e7e}#parts button{width:100%;text-align:left;background:white;border:0;border-bottom:1px solid #dbe4e9;font-size:12px;cursor:pointer}#parts button:hover{background:#d1f1f1}@media(max-width:850px){main{grid-template-columns:1fr}.map{height:65vh}.detail{max-height:50vh}}
    </style><header><strong>PCB 부품 위치·조립 검토</strong><select id="board" aria-label="보드"></select><select id="side" aria-label="보드 면"><option value="top">앞면</option><option value="bottom">뒷면 · 뒤집어서 보기</option></select><input id="search" placeholder="부품 번호·제조사·품번·높이 검색" aria-label="부품 번호·제조사·품번·높이 검색"><a href="index.html">통합 검토로 돌아가기</a></header><main><section><div class="controls"><button id="zoom-in">확대 +</button><button id="zoom-out">축소 −</button><button id="fit">전체 보기</button><button id="focus">선택 부품 확대</button><small>드래그로 이동 · 휠로 확대</small></div><div class="map" id="map"></div></section><aside class="detail"><p>실제 KiCad 좌표와 패드를 표시합니다. 실크에 생략된 부품 번호도 모두 볼 수 있습니다. 제조사·품번·높이는 PCB 또는 현행 A3 회로도의 지정값입니다. 프로브 실크 표기는 해당 PCB에 저장된 실제 텍스트를 읽습니다.</p><div id="selection"></div><div id="parts"></div></aside></main><script id="data" type="application/json">__DATA__</script><script>
    const data=JSON.parse(document.getElementById('data').textContent),$=id=>document.getElementById(id),escapeHTML=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const params=new URLSearchParams(window.location.search);
    let key=data.find(p=>p.id===params.get('board'))?.id??data[0].id,selected='';
    $('board').innerHTML=data.map(p=>`<option value="${escapeHTML(p.id)}">${escapeHTML(p.title??p.id)}</option>`).join('');
    $('board').value=key;
    const project=()=>data.find(p=>p.id===key);
    let fullView=[],drag=null,moved=false;const svg=()=>$('map').querySelector('svg'),view=()=>svg().getAttribute('viewBox').split(/\s+/).map(Number),setView=v=>svg().setAttribute('viewBox',v.join(' '));
    function draw(){let p=project();$('map').innerHTML=p.views.find(v=>v.side===$('side').value).svg;fullView=view();list();select(selected,false)}
    function zoom(factor,center){let v=view(),c=center||[v[0]+v[2]/2,v[1]+v[3]/2],w=Math.max(fullView[2]/12,Math.min(fullView[2]*1.1,v[2]*factor)),h=w*fullView[3]/fullView[2];setView([c[0]-(c[0]-v[0])*w/v[2],c[1]-(c[1]-v[1])*h/v[3],w,h])}
    function point(e){let q=svg().createSVGPoint();q.x=e.clientX;q.y=e.clientY;let t=q.matrixTransform(svg().getScreenCTM().inverse());return[t.x,t.y]}
    function focus(){if(!selected)return;let el=svg().querySelector('.component.selected');if(!el)return;let b=el.getBBox(),w=Math.min(fullView[2],Math.max(b.width*2.2,b.height*2.2*fullView[2]/fullView[3],8)),h=w*fullView[3]/fullView[2];setView([b.x+b.width/2-w/2,b.y+b.height/2-h/2,w,h])}
    function metadataText(value){return String(value??'').trim()?escapeHTML(value):'미입력'}
    function heightText(part){let raw=String(part.height_max??'');return raw.trim()?escapeHTML(raw)+(part.height_max_field==='HeightMax_mm'&&!/mm\s*$/i.test(raw)?' mm':''):'미입력'}
    function list(){let query=$('search').value.toLowerCase();$('parts').innerHTML=project().parts.filter(p=>[p.ref,p.value,p.footprint,p.manufacturer,p.mpn,p.height_max,p.silkscreen_legend].join(' ').toLowerCase().includes(query)).map(p=>`<button data-part="${escapeHTML(p.ref)}"><b>${escapeHTML(p.ref)}</b> · ${escapeHTML(p.value)} · ${p.side}${p.dnp?' · DNP':''}${p.mpn?`<small>${escapeHTML(p.manufacturer)} · ${escapeHTML(p.mpn)}</small>`:''}</button>`).join('')}
    function select(ref,changeSide=true){let part=project().parts.find(p=>p.ref===ref);selected=part?.ref||'';$('focus').disabled=!part;if(part&&changeSide&&$('side').value!==part.side){$('side').value=part.side;draw();return}document.querySelectorAll('.component').forEach(el=>el.classList.toggle('selected',el.dataset.ref===selected));$('selection').innerHTML=part?`<h2>${escapeHTML(part.ref)}${part.dnp?' · DNP':''}</h2><p>${escapeHTML(part.value)}</p>${part.silkscreen_legend?`<p><b>실크 표기:</b> ${escapeHTML(part.silkscreen_legend)}</p>`:''}<table aria-label="부품 제조 정보"><tbody><tr><th scope="row">제조사</th><td>${metadataText(part.manufacturer)}</td></tr><tr><th scope="row">제조사 품번</th><td>${metadataText(part.mpn)}</td></tr><tr><th scope="row">최대 높이</th><td>${heightText(part)}</td></tr></tbody></table><small>${escapeHTML(part.footprint)}<br>X ${part.x} · Y ${part.y} mm · ${part.angle}° · ${part.side}</small><table><thead><tr><th>핀</th><th>네트</th></tr></thead><tbody>${part.pads.map(a=>`<tr><td>${escapeHTML(a.pin)}</td><td title="${escapeHTML(a.net)}">${a.net.startsWith('unconnected-')?'NC · 회로도에 명시':escapeHTML(a.net)}</td></tr>`).join('')}</tbody></table>`:''}
    $('board').onchange=()=>{key=$('board').value;selected='';draw()};$('side').onchange=draw;$('search').oninput=list;$('parts').onclick=e=>{let p=e.target.closest('[data-part]');if(p)select(p.dataset.part)};
    $('zoom-in').onclick=()=>zoom(.65);$('zoom-out').onclick=()=>zoom(1/.65);$('fit').onclick=()=>setView(fullView);$('focus').onclick=focus;
    $('map').onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?.8:1.25,point(e))};$('map').onpointerdown=e=>{if(e.button!==0)return;moved=false;drag={x:e.clientX,y:e.clientY,view:view(),scale:svg().getScreenCTM().a,ref:e.target.closest('[data-ref]')?.dataset.ref};$('map').setPointerCapture(e.pointerId)};$('map').onpointermove=e=>{if(!drag)return;let dx=(e.clientX-drag.x)/drag.scale,dy=(e.clientY-drag.y)/drag.scale;if(Math.hypot(e.clientX-drag.x,e.clientY-drag.y)>3)moved=true;if(moved)setView([drag.view[0]-dx,drag.view[1]-dy,drag.view[2],drag.view[3]])};$('map').onpointerup=e=>{let ref=drag?.ref;drag=null;$('map').releasePointerCapture(e.pointerId);if(!moved&&ref)select(ref)};$('map').onpointercancel=()=>{drag=null};draw();
    select(params.get('ref'));
    </script></html>'''
    return template.replace('__DATA__',data)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--board',choices=['all', *BOARDS],default='all')
    parser.add_argument('--pcb',type=Path,help='Read-only source override; requires one --board and isolated --output-root')
    parser.add_argument('--output-root',type=Path,help='Alternative artifact root under build/; defaults to review/')
    args=parser.parse_args()
    if args.pcb and (args.board=='all' or args.output_root is None):parser.error('--pcb requires --board card|bench and --output-root')
    if args.output_root:
        args.output_root=args.output_root.resolve()
        if not args.output_root.is_relative_to(ROOT/'build'):parser.error('Isolated output must stay under build/')
    if args.pcb:
        args.pcb=args.pcb.resolve()
        if not args.pcb.is_file() or not args.pcb.is_relative_to(ROOT):parser.error('--pcb must be an existing repository PCB')
    review=args.output_root or REVIEW
    projects=[export(k,args.pcb or path,review) for k,path in BOARDS.items() if args.board in ('all',k)]
    (review/'assembly.html').write_text(render_html(projects),encoding='utf-8')
    for project in projects:
        for view in project['views']:view.pop('svg')
    (review/'data').mkdir(parents=True,exist_ok=True)
    (review/'data/assembly.json').write_text(json.dumps({'projects':projects},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({p['id']:len(p['parts']) for p in projects}))
