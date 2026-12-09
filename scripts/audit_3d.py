"""Audit KiCad model coverage; optionally apply reviewed model-only changes and render.

Run with KiCad's Python.  This never rewrites a board using pcbnew: model S-expressions
alone are replaced, and the hash of all non-model tokens must remain identical.
Approximate envelopes are deliberately orange and named APPROX in their STEP products.
"""
from pathlib import Path
import argparse, collections, hashlib, json, math, os, re, subprocess
import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = Path(os.environ.get('KICAD9_3DMODEL_DIR', 'C:/Program Files/KiCad/9.0/share/kicad/3dmodels'))
CLI = Path(pcb.__file__).parent / 'kicad-cli.exe'
if not CLI.exists(): CLI = Path('C:/Program Files/KiCad/9.0/bin/kicad-cli.exe')
PROJECTS = [('card', 'X61 accelerator A3', 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'),
            ('bench', 'PCIe interface bench B1.2', 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb')]
SOURCES = {
 'J3': 'https://www.hirose.com/en/product/p/CL0480-0513-0-00',
 'U1': 'https://www.latticesemi.com/view_document?document_id=213',
 'U1_availability': 'https://www.latticesemi.com/support/answerdatabase/7/3/3/7335',
 'U1_package_model': 'https://www.digikey.co.il/en/models/5358091',
 'U1_library': 'https://app.ultralibrarian.com/details/77e631a2-37c5-11ed-b159-0a34d6323d74/Lattice/LFE5U-25F-8BG381C?ref=digikey',
 'JC1': 'https://suddendocs.samtec.com/prints/pcie-xxx-02-x-d-th-mkt.pdf',
 'JC1_availability': 'https://www.samtec.com/products/pcie-164-02-f-d-th',
 'JC1_step': 'https://samtec-embedded.customer-domain.samtec.com/3d-cad-models/sso/?PORTAL=pcomm&catalog=samtec&page=CADmodels&part=PCIE-164-02-F-D-TH&partFixed=false',
 'JM1': 'https://www.te.com/en/product-2041262-1.html',
 'JM1_step': 'https://www.te.com/commerce/DocumentDelivery/DDEController?Action=srchrtrv&DocFormat=3d_stp.zip&DocLang=English&DocNm=CVM_2041262-1&DocType=Customer+View+Model&PartCntxt=2041262-1',
}
MODEL_BINDINGS = {
 'card': {'U1': ('${KIPRJMOD}/../../review/3d/vendor/CABGA381_LAT.step',(0,0,0),(0,0,0))},
 'bench': {
   'JC1': ('${KIPRJMOD}/../../review/3d/vendor/PCIE-164-02-F-D-TH.stp',(-9.51738,0,0),(-90,0,0)),
   'JM1': ('${KIPRJMOD}/../../review/3d/vendor/c-2041262-1-d-3d.stp',(0,4.5,4.8),(-90,0,180)),
 },
}

def attach_models(board,project):
    """Shared generator hook: attach models without changing footprint/PCB geometry."""
    for ref,(filename,offset,rotation) in MODEL_BINDINGS[project].items():
        f=board.FindFootprintByReference(ref)
        if not f: raise ValueError(f'Missing {project} footprint {ref}')
        m=pcb.FP_3DMODEL(); m.m_Filename=filename; m.m_Show=True; m.m_Opacity=1
        m.m_Offset.x,m.m_Offset.y,m.m_Offset.z=offset
        m.m_Rotation.x,m.m_Rotation.y,m.m_Rotation.z=rotation
        m.m_Scale.x=m.m_Scale.y=m.m_Scale.z=1
        f.Models().clear(); f.Models().push_back(m)

def end_expr(s, start):
    depth=0; quoted=False; escaped=False
    for i in range(start,len(s)):
        c=s[i]
        if escaped: escaped=False; continue
        if quoted and c=='\\': escaped=True; continue
        if c=='"': quoted=not quoted
        if not quoted:
            if c=='(': depth+=1
            elif c==')':
                depth-=1
                if depth==0: return i+1
    raise ValueError('Unclosed S-expression')

def without_models(s):
    while m:=re.search(r'\(model\s+"',s):
        s=s[:m.start()]+s[end_expr(s,m.start()):]
    return s

def geometry_hash(s):
    return hashlib.sha256(' '.join(without_models(s).split()).encode()).hexdigest()

def model_expr(path,offset=(0,0,0),rotation=(0,0,0)):
    return ('\n\t\t(model "'+path+'"\n\t\t\t(offset (xyz '+' '.join(map(str,offset))+'))'
            '\n\t\t\t(scale (xyz 1 1 1))\n\t\t\t(rotate (xyz '+' '.join(map(str,rotation))+'))\n\t\t)\n\t')

def replace_models(path,updates):
    raw=path.read_bytes(); s=raw.decode('utf-8'); before=geometry_hash(s)
    matches=list(re.finditer(r'\(footprint\s+"',s))
    found=set()
    for m in reversed(matches):
        start=m.start(); end=end_expr(s,start); block=s[start:end]
        ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1]
        if ref not in updates: continue
        clean=without_models(block).rstrip(); replacement=clean[:-1].rstrip()+updates[ref]+')'
        s=s[:start]+replacement+s[end:]; found.add(ref)
    assert found==set(updates), (found,updates)
    assert geometry_hash(s)==before, 'Non-model board content changed'
    if s.encode()!=raw: path.write_bytes(s.encode())
    return {'board':str(path.relative_to(ROOT)).replace('\\','/'),'non_model_sha256':before,
            'before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'non_model_tokens_unchanged':True,'changed_references':sorted(found)}

def envelope_step(path,name,boxes):
    """Closed polyhedral solids, AP214, millimetres; no claimed contact geometry."""
    entities=[]
    def add(x): entities.append(x); return '#'+str(len(entities))
    app=add("APPLICATION_CONTEXT('automotive design')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pc=add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    pr=add(f"PRODUCT('{name}','{name}','Dimension-based approximate envelope',({pc}))")
    pf=add(f"PRODUCT_DEFINITION_FORMATION('1','',{pr})")
    pdc=add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    pd=add(f"PRODUCT_DEFINITION('design','',{pf},{pdc})")
    pds=add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    mm=add('(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))')
    rad=add('(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))')
    ster=add('(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())')
    unc=add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-6),{mm},'distance_accuracy_value','')")
    ctx=add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc})) GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{ster})) REPRESENTATION_CONTEXT('',''))")
    breps=[]
    for bounds in boxes:
        x0,y0,z0,x1,y1,z1=bounds
        pts=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        pp=[add("CARTESIAN_POINT('',("+','.join(f'{v:.6f}' for v in p)+'))') for p in pts]
        faces=[]
        for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            loop=add("POLY_LOOP('',("+','.join(pp[i] for i in f)+'))')
            bound=add(f"FACE_OUTER_BOUND('',{loop},.T.)")
            a,b,c=[pts[i] for i in f[:3]]
            u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
            n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
            def direction(q):
                norm=math.sqrt(sum(t*t for t in q))
                return add("DIRECTION('',("+','.join(f'{t/norm:.6f}' for t in q)+'))')
            nd,ud=direction(n),direction(u)
            ax=add(f"AXIS2_PLACEMENT_3D('',{pp[f[0]]},{nd},{ud})")
            plane=add(f"PLANE('',{ax})")
            faces.append(add(f"FACE_SURFACE('',({bound}),{plane},.T.)"))
        shell=add("CLOSED_SHELL('',("+','.join(faces)+'))')
        breps.append(add(f"FACETED_BREP('{name}',{shell})"))
    shape=add("FACETED_BREP_SHAPE_REPRESENTATION('',("+','.join(breps)+f'),{ctx})')
    add(f'SHAPE_DEFINITION_REPRESENTATION({pds},{shape})')
    colour=add("COLOUR_RGB('Approximate envelope orange',0.92,0.40,0.08)")
    fac=add(f"FILL_AREA_STYLE_COLOUR('',{colour})")
    fas=add(f"FILL_AREA_STYLE('',({fac}))")
    ssf=add(f'SURFACE_STYLE_FILL_AREA({fas})')
    sss=add(f"SURFACE_SIDE_STYLE('',({ssf}))")
    ssu=add(f'SURFACE_STYLE_USAGE(.BOTH.,{sss})')
    psa=add(f'PRESENTATION_STYLE_ASSIGNMENT(({ssu}))')
    styles=[add(f"STYLED_ITEM('',({psa}),{b})") for b in breps]
    add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',("+','.join(styles)+f'),{ctx})')
    path.write_text("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('APPROXIMATE ENVELOPE; NOT VENDOR CAD'),'2;1');\nFILE_NAME('"+name+"','2026-09-05T00:00:00',('Project'),(''),'audit_3d.py','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN'));\nENDSEC;\nDATA;\n"+'\n'.join(f'#{i}={e};' for i,e in enumerate(entities,1))+"\nENDSEC;\nEND-ISO-10303-21;\n",encoding='ascii')

def apply(project=None):
    models=ROOT/'review/3d/models'; models.mkdir(parents=True,exist_ok=True)
    # 17 mm BSC x 17 mm BSC, 1.76 mm maximum overall height: Lattice package drawing p121.
    if project in [None,'card']:
        envelope_step(models/'APPROX_Lattice_caBGA381_envelope.step','APPROX_Lattice_caBGA381_17x17_H1_76',[(-8.5,-8.5,0,8.5,8.5,1.76)])
    reports=[]
    for id,_,file in PROJECTS:
        if project is not None and project!=id: continue
        updates={ref:model_expr(*spec) for ref,spec in MODEL_BINDINGS[id].items()}
        if id=='card':
            from card_vendor_models import MODEL_BINDINGS as reviewed_bindings, attach_models as validate_reviewed_models
            validate_reviewed_models(pcb.LoadBoard(str(ROOT/file)))
            updates.update({ref:model_expr('${KIPRJMOD}/../../review/3d/vendor/'+spec['file'],spec['offset_mm'],spec['rotation_deg'])
                            for ref,spec in reviewed_bindings.items()})
        reports.append(replace_models(ROOT/file,updates))
    check=ROOT/'review/3d/model-only-change-check.json'
    if check.exists():
        previous={r['board']:r for r in json.loads(check.read_text())}
        for r in reports:
            old=previous.get(r['board'],{})
            if old.get('non_model_sha256_after',old.get('non_model_sha256'))==r['non_model_sha256']:
                for key in ['before_sha256','baseline_git_commit','non_model_sha256_before']:
                    if key in old: r[key]=old[key]
                r['non_model_sha256_after']=r['non_model_sha256']
        reports.extend(r for k,r in previous.items() if k not in {n['board'] for n in reports})
    check.write_text(json.dumps(reports,indent=2)+'\n')
    print(json.dumps(reports,indent=2))

def step_vertex_extent(path):
    """Source-frame vertices, useful evidence only; curved extrema/transforms excluded."""
    s=path.read_text(encoding='utf-8',errors='replace')
    d=dict(re.findall(r'#(\d+)\s*=\s*(.*?);',s,re.S)); refs=[]
    for v in d.values():
        if v.startswith('VERTEX_POINT') or v.startswith('POLY_LOOP'):
            refs.extend(re.findall(r'#(\d+)',v))
    pts=[]
    for ref in refs:
        v=d.get(ref,'')
        if not v.startswith('CARTESIAN_POINT'): continue
        m=re.search(r'\(([^()]*)\)\s*\)$',v)
        if m:
            try:
                q=list(map(float,m[1].split(',')))
                if len(q)==3: pts.append(q)
            except ValueError: pass
    return {'method':'topological vertices in source coordinates; excludes curve extrema and placement transforms; not a certified bounding box',
            'declares_mm':bool(re.search(r'SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)',s)),
            'xyz_ranges':[[round(min(p[i] for p in pts),6),round(max(p[i] for p in pts),6)] for i in range(3)] if pts else None}

def check_package_balls(board, output_root=None):
    model=ROOT/'review/3d/vendor/CABGA381_LAT.step'
    d=dict(re.findall(r'#(\d+)\s*=\s*(.*?);',model.read_text(),re.S))
    def coords(v): return list(map(float,re.search(r'\(([^()]*)\)\s*\)$',v)[1].split(',')))
    balls=[]
    for v in d.values():
        if v.startswith('SPHERICAL_SURFACE'):
            axis=d[re.search(r'#(\d+)',v)[1]]
            balls.append({'center':coords(d[re.search(r'#(\d+)',axis)[1]]),'radius':float(v.split(',')[-1].split(')')[0])})
    f=board.FindFootprintByReference('U1');assert f.GetOrientationDegrees()==0 and not f.IsFlipped()
    pads={p.GetNumber():(round(pcb.ToMM((p.GetPosition()-f.GetPosition()).x),6),round(pcb.ToMM((p.GetPosition()-f.GetPosition()).y),6)) for p in f.Pads()}
    centers={(round(b['center'][0],6),round(-b['center'][1],6)):b for b in balls}
    assert len(balls)==381 and len(centers)==381 and set(centers)==set(pads.values())
    marker=[]
    for v in d.values():
        if v.startswith('CYLINDRICAL_SURFACE'):
            axis=d[re.search(r'#(\d+)',v)[1]];q=coords(d[re.search(r'#(\d+)',axis)[1]])
            marker.append(q)
    assert any(p[0]<0 and p[1]>0 for p in marker), 'Pin-1 index corner differs'
    report={'model':str(model.relative_to(ROOT)).replace('\\','/'),'source':SOURCES['U1_package_model'],
        'classification':'package_match','source_part':'LFE5U-25F-8BG381C','electrical_part':'LFE5UM-25F-8BG381C',
        'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'ball_count':381,'pad_count':381,'exact_xy_matches':381,
        'grid':{'rows':20,'columns':20,'pitch_mm':0.8,'omitted_positions':19},'orientation':'zero; index at source(-6.797,+6.797) maps to PCB upper-left',
        'body_vertex_extent':step_vertex_extent(model),'model_ball_diameter_mm':0.4572,
        'model_lowest_ball_mm':round(min(b['center'][2]-b['radius'] for b in balls),6),
        'limitation':'Ideal full spheres: diameter0.4572 and body underside0.456 differ from package drawing b max0.45 and A1 max0.35. Overall top1.755 is below1.76 max. Do not use to approve ball shape, solder joint or standoff tolerances.',
        'matches':[{'pad':ref,'pcb_xy_mm':list(xy),'model_source_xyz_mm':centers[xy]['center']} for ref,xy in sorted(pads.items())]}
    (Path(output_root or ROOT/'review')/'3d/cabga381-package-check.json').write_text(json.dumps(report,indent=2)+'\n')
    return {k:v for k,v in report.items() if k!='matches'}

def check_samtec_tails(board, output_root=None):
    model=ROOT/'review/3d/vendor/PCIE-164-02-F-D-TH.stp'
    d=dict(re.findall(r'#(\d+)\s*=\s*(.*?);',model.read_text(),re.S));points=[]
    for v in d.values():
        if v.startswith('VERTEX_POINT'):
            q=d[re.search(r'#(\d+)',v)[1]];m=re.search(r'\(([^()]*)\)\s*\)$',q)
            if m:
                p=list(map(float,m[1].split(',')))
                if abs(p[1]+3.302)<1e-6:points.append(p)
    xs=sorted(set(round(p[0],6) for p in points));clusters=[]
    for x in xs:
        if not clusters or x-clusters[-1][-1]>.36:clusters.append([x])
        else:clusters[-1].append(x)
    centers=[]
    for cl in clusters:
        assert len(cl)==2
        zs=sorted(set(round(p[2],6) for p in points if round(p[0],6) in cl));assert len(zs)==4
        for i in [0,2]:centers.append((round(sum(cl)/2-9.51738,6),round((zs[i]+zs[i+1])/2,6)))
    f=board.FindFootprintByReference('JC1');assert f.GetOrientationDegrees()==0
    pads={p.GetNumber():(round(pcb.ToMM((p.GetPosition()-f.GetPosition()).x),6),round(pcb.ToMM((p.GetPosition()-f.GetPosition()).y),6)) for p in f.Pads() if p.GetNumber()}
    assert len(centers)==164 and len(pads)==164
    matches=[];used=set()
    for ref,xy in sorted(pads.items()):
        i=min(range(len(centers)),key=lambda i:math.dist(xy,centers[i]));err=math.dist(xy,centers[i])
        assert i not in used and err<0.006;used.add(i)
        matches.append({'pad':ref,'pcb_xy_mm':list(xy),'model_tail_center_xy_mm':list(centers[i]),'distance_mm':round(err,7)})
    report={'model':str(model.relative_to(ROOT)).replace('\\','/'),'model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),
        'tail_count':164,'pad_count':164,'one_to_one_matches':164,'maximum_center_error_mm':max(m['distance_mm'] for m in matches),
        'offset_mm':[-9.51738,0,0],'rotation_deg':[-90,0,0],
        'model_peg_centers_x_mm':[-84.795,-11.6586],'pcb_peg_centers_x_mm':[-84.8,-11.65],
        'maximum_peg_center_error_mm':0.0086,'drawing_model_height_difference_open':True,'matches':matches}
    (Path(output_root or ROOT/'review')/'3d/samtec164-placement-check.json').write_text(json.dumps(report,indent=2)+'\n')
    return {k:v for k,v in report.items() if k!='matches'}

def selected_projects(project=None, pcb_path=None):
    return [(id,title,str(Path(pcb_path).resolve().relative_to(ROOT)).replace('\\','/') if pcb_path else file)
            for id,title,file in PROJECTS if project is None or project==id]

def footprint_library(board_path, nickname):
    """Resolve the saved local library table for isolated PCB snapshots, too."""
    table=board_path.parent/'fp-lib-table'
    if table.is_file():
        text=table.read_text(encoding='utf-8')
        for match in re.finditer(r'\(lib\s',text):
            block=text[match.start():end_expr(text,match.start())]
            fields={name:json.loads(value) for name,value in re.findall(r'\((name|uri)\s+("(?:[^"\\]|\\.)*")\)',block)}
            if fields.get('name')==nickname:
                uri=fields.get('uri','').replace('${KIPRJMOD}',str(board_path.parent))
                uri=uri.replace('${KICAD9_FOOTPRINT_DIR}',os.environ.get('KICAD9_FOOTPRINT_DIR',str(MODEL_DIR.parent/'footprints')))
                return Path(uri).resolve()
    local=board_path.parent/(nickname+'.pretty')
    return local if local.is_dir() else MODEL_DIR.parent/'footprints'/(nickname+'.pretty')

def audit(project=None, pcb_path=None, output_root=None):
    from card_vendor_models import MODEL_BINDINGS as reviewed_package_bindings
    output=Path(output_root or ROOT/'review');(output/'3d').mkdir(parents=True,exist_ok=True)
    projects=[]; stock_cache={}; extents_cache={}
    def binding(m):
        return (m.m_Filename,tuple(getattr(m.m_Offset,k) for k in 'xyz'),tuple(getattr(m.m_Rotation,k) for k in 'xyz'),tuple(getattr(m.m_Scale,k) for k in 'xyz'))
    for id,title,file in selected_projects(project,pcb_path):
        path=ROOT/file; board=pcb.LoadBoard(str(path)); footprints=[]
        for f in sorted(board.GetFootprints(),key=lambda f:(re.sub(r'\d','',f.GetReference()),int(re.sub(r'\D','',f.GetReference()) or 0))):
            ref=f.GetReference(); models=[]
            for m in f.Models():
                resolved=m.m_Filename.replace('${KICAD9_3DMODEL_DIR}',str(MODEL_DIR)).replace('${KIPRJMOD}',str(path.parent))
                p=Path(resolved).resolve()
                if p not in extents_cache:
                    extents_cache[p]=step_vertex_extent(p) if p.is_file() and p.suffix.lower() in ['.step','.stp'] else None
                models.append({'path':m.m_Filename,'exists':p.is_file(),'show':m.m_Show,'opacity':m.m_Opacity,
                    'offset_mm':[m.m_Offset.x,m.m_Offset.y,m.m_Offset.z],
                    'rotation_deg':[m.m_Rotation.x,m.m_Rotation.y,m.m_Rotation.z],
                    'scale':[m.m_Scale.x,m.m_Scale.y,m.m_Scale.z],
                    'sha256':hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None,
                    'source_vertex_extent':extents_cache[p]})
            na=ref.startswith(('TP','NT')) or (id=='card' and ref in ['J1','J2']) or (id=='bench' and ref.startswith('H'))
            status='not_applicable' if na else 'missing' if not models or not all(m['exists'] for m in models) else 'approximate' if any('APPROX_' in m['path'] for m in models) else 'package_match' if id=='card' and ref=='U1' else 'vendor' if (id=='bench' and ref in ['JM1','JC1']) or (id=='card' and ref=='J3') else 'stock'
            reviewed_spec=reviewed_package_bindings.get(ref) if id=='card' else None
            if reviewed_spec and models and all(m['exists'] for m in models):
                assert len(models)==1 and models[0]['sha256']==reviewed_spec['sha256'], ('Reviewed model binding mismatch',ref)
                status=reviewed_spec['status']
            stock_match=None
            if status=='stock':
                key=(str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()))
                if key not in stock_cache:
                    library=footprint_library(path,key[0])
                    stock=pcb.FootprintLoad(str(library),key[1]) if library.is_dir() else None
                    stock_cache[key]=[binding(m) for m in stock.Models()] if stock else None
                stock_match=None if stock_cache[key] is None else stock_cache[key]==[binding(m) for m in f.Models()]
            note={'not_applicable':'Bare board feature: native PCB/pad/hole geometry; no installed component body.',
                  'stock':'Model supplied with this KiCad footprint/package; not verified exact manufacturer part CAD.',
                  'vendor':('Official Hirose CX90M-16P STEP; 18 SMT contacts and four shell tabs aligned; notch R0.25 nominal model clearance verified separately.' if ref=='J3' else 'Official TE customer view model Rev D; footprint alignment inspected using asymmetric pegs and contact rows.' if ref=='JM1' else 'Official Samtec/CADENAS exact-part AP214 STEP; all 164 tail centers and locating pegs compared with footprint. Nominal housing/tail drawing differences remain open.'),
                  'package_match':'Ultra Librarian via DigiKey LFE5U-25F-8BG381C, same caBGA381 package as selected UM part; 381 ball centers exactly match. Not exact UM manufacturer CAD. Ideal ball diameter/standoff differ from package drawing.',
                  'approximate':'Orange external envelope only. Source dimensions; not vendor CAD; no contacts, pegs, slot or tolerance stack.'}.get(status,'Required installed body unavailable.')
            if reviewed_spec and status==reviewed_spec['status']:
                note=reviewed_spec.get('note','DigiKey / Ultra Librarian exact-MPN entry package model. Manufacturer drawing dimensions, asymmetric pin-one geometry and every contact overlap checked; not manufacturer-certified tolerance CAD.')
            footprints.append({'ref':ref,'value':f.GetValue(),'footprint':str(f.GetFPID().GetLibItemName()),'status':status,
                'dnp':f.IsDNP(),'rendered':not f.IsDNP() and bool(models) and all(m['exists'] and m['show'] for m in models),
                'stock_model_binding_matches_library':stock_match,
                'board_side': 'bottom' if f.IsFlipped() else 'top','board_rotation_deg':f.GetOrientationDegrees(),
                'models':models,'note':note,'source':reviewed_spec['source'] if reviewed_spec else SOURCES['U1_package_model'] if status=='package_match' else SOURCES.get(ref) if status in ['approximate','vendor'] else None,
                'geometry_proof':reviewed_spec['proof'] if reviewed_spec else None})
        issues=[{'severity':'warning','title':'Engineering model review','detail':'3D appearance does not prove electrical completion, fit, assembly clearances or manufacturing readiness.'},
                {'severity':'warning','title':'Stock package models have no exact-MPN fit certification','detail':'All model paths, visibility and transforms are audited; nominal package models cannot certify exact purchased-part height or tolerances.'}]
        if id=='card':
            issues += [{'severity':'warning','title':'U1 is a matching-package library model','detail':'Ultra Librarian model for LFE5U-25F-8BG381C:381 ball centers match exactly; body16.992 x16.992 mm, top1.755 mm. Selected electrical MPN remains LFE5UM-25F-8BG381C. Ideal ball diameter0.4572/standoff0.456 differ from drawing limits; not vendor-certified exact-UM CAD.'},
                       {'severity':'warning','title':'Mini Card envelope is not a laptop clearance approval','detail':'Nominal top limit 2.4 mm and bottom limit 1.35 mm. FPGA envelope leaves 0.64 mm nominal top margin. Solder, manufacturing tolerance, thermal materials and X61 chassis/WWAN bay are not modeled.'}]
        else:
            issues += [{'severity':'warning','title':'JC1 vendor CAD does not replace the mechanical drawing','detail':'Official exact-part STEP obtained without email/login. Model top10.0244 mm / tail3.302 mm differ from drawing11 mm / 2.31 mm; pin centers match within0.0054 mm and pegs within0.0086 mm. Source drawing and physical part verification remain required.'},
                       {'severity':'warning','title':'Bench fixture has a separate assembly model','detail':'See review/3d/bench-mechanics for the Pi 5, baseplate, supports and cable envelope. Source board hashes and nominal clearances are recorded there; actual fastening and cable tolerances remain to be measured.'}]
        projects.append({'id':id,'title':title,'board':file,'board_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'copper_layers':[board.GetLayerName(l) for l in board.GetEnabledLayers().CuStack()],
                         'board_thickness_mm':pcb.ToMM(board.GetDesignSettings().GetBoardThickness()),
                         'counts':dict(collections.Counter(f['status'] for f in footprints)),
                         'dnp_refs':[f['ref'] for f in footprints if f['dnp']],
                         'stock_binding_mismatches':[f['ref'] for f in footprints if f['stock_model_binding_matches_library'] is False],
                         'views':[{'label':label+(' — DNP omitted; U1 uses matching-package library CAD' if id=='card' else ' — official Samtec/TE connector models; DNP omitted'),'path':f'assets/3d/{id}-{view}.png'} for view,label in [('top','Top'),('bottom','Bottom'),('oblique','Oblique')]],
                         'exports':[{'label':'Assembly STEP — DNP omitted; '+('U1 matching-package library CAD' if id=='card' else 'official Samtec/TE connector models'),'path':f'3d/{id}-assembly.step'}],
                         'footprints':footprints,'issues':issues})
        projects[-1]['geometry_correspondence']=check_package_balls(board,output) if id=='card' else check_samtec_tails(board,output)
        projects[-1]['height_review'] = ({
            'top_limit_mm':2.4,'bottom_limit_mm':1.35,
            'U1_max_package_height_mm':1.76,'U1_nominal_top_margin_mm':0.64,
            'U6_max_package_height_mm':0.8,'U6_nominal_bottom_margin_mm':0.55,
            'status':'open','note':'Margins are simple package-height subtraction. Other purchased components, solder, tolerances, heat spreader and X61 chassis remain unverified.'
        } if id=='card' else {
            'JC1_drawing_body_height_mm':11,'JC1_vendor_model_top_mm':10.0244,'JC1_vendor_peg_below_board_bottom_mm':3.7848,'JM1_vendor_model_top_mm':6.75,
            'JP1_JP2_stock_model_top_mm':13.8,'JP1_JP2_stock_tail_below_board_bottom_mm':1.9,
            'status':'open','note':'Carrier extents here; full nominal fixture geometry is in review/3d/bench-mechanics. Actual insertion, cable and mechanical tolerances still require specimen checks.'
        })
    report={'schema_version':1,'tool':'KiCad 9.0.7 pcbnew / kicad-cli','sources':SOURCES,'projects':projects}
    (output/'data').mkdir(parents=True,exist_ok=True)
    (output/'data/models.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({p['id']:p['counts'] for p in projects}))
    return report

def render(project=None, pcb_path=None, output_root=None):
    output=Path(output_root or ROOT/'review');out=output/'assets/3d';out.mkdir(parents=True,exist_ok=True)
    (output/'3d').mkdir(parents=True,exist_ok=True)
    for id,title,file in selected_projects(project,pcb_path):
        source = ROOT / file
        # KiCad CLI does not consistently resolve KIPRJMOD inside model paths.
        # Resolve it against the original PCB in an isolated, read-only snapshot.
        snapshot = ROOT / 'build/3d-render-snapshot' / id / source.name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        board_text = source.read_text(encoding='utf-8')
        def resolve_model(match):
            model = (source.parent / match[1]).resolve(strict=True)
            return '(model ' + json.dumps(model.as_posix(), ensure_ascii=False)
        board_text = re.sub(r'\(model "\$\{KIPRJMOD\}/([^"]+)"', resolve_model, board_text)
        snapshot.write_text(board_text, encoding='utf-8', newline='\n')
        project_file = source.with_suffix('.kicad_pro')
        if project_file.exists():
            snapshot.with_suffix('.kicad_pro').write_bytes(project_file.read_bytes())
        for view in ['top','bottom','oblique']:
            args=[str(CLI),'pcb','render','-o',str(out/f'{id}-{view}.png'),'--width','1800','--height','1400',
                  '--quality','high','--background','opaque','--zoom','0.70' if view=='oblique' else '0.90','--side','bottom' if view=='bottom' else 'top']
            if view=='oblique': args += ['--rotate','35,0,25','--perspective','--floor']
            result=subprocess.run(args+[str(snapshot)],capture_output=True)
            (output/f'3d/{id}-{view}-render.log').write_bytes(result.stdout+result.stderr)
            if result.returncode: raise RuntimeError(f'Render failed: {id}/{view}')
        args=[str(CLI),'pcb','export','step','-f','--no-dnp','--subst-models','--include-pads','--include-tracks','-o',str(output/f'3d/{id}-assembly.step'),str(snapshot)]
        result=subprocess.run(args,capture_output=True)
        (output/f'3d/{id}-step-export.log').write_bytes(result.stdout+result.stderr)
        if result.returncode or b'Could not add 3D model' in result.stdout + result.stderr:
            raise RuntimeError(f'STEP export failed or omitted a component: {id}')
        print(f'{id}: rendered 3 views and assembly STEP',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply-models',action='store_true');parser.add_argument('--render',action='store_true');parser.add_argument('--project',choices=['card','bench'])
    parser.add_argument('--pcb',type=Path,help='Read-only source override; requires --project and isolated --output-root')
    parser.add_argument('--output-root',type=Path,help='Alternative artifact root under build/; defaults to review/')
    args=parser.parse_args()
    if args.pcb and (not args.project or not args.output_root or args.apply_models):
        parser.error('--pcb requires --project and --output-root, and cannot apply models')
    if args.output_root:
        args.output_root=args.output_root.resolve()
        if not args.output_root.is_relative_to(ROOT/'build') or args.apply_models:
            parser.error('Isolated output must stay under build/; model mutation is not allowed in this mode')
    if args.pcb:
        args.pcb=args.pcb.resolve()
        if not args.pcb.is_file() or not args.pcb.is_relative_to(ROOT):parser.error('--pcb must be an existing repository PCB')
    if args.apply_models: apply(args.project)
    before={file:hashlib.sha256((ROOT/file).read_bytes()).hexdigest() for _,_,file in selected_projects(args.project,args.pcb)}
    # Historical default review keeps both projects in models.json even when
    # --project selects only one model-application/render operation.
    audit(args.project if args.output_root or args.pcb else None,args.pcb,args.output_root)
    if args.render: render(args.project,args.pcb,args.output_root)
    assert before=={file:hashlib.sha256((ROOT/file).read_bytes()).hexdigest() for file in before},'Read-only 3D export changed source PCB'
