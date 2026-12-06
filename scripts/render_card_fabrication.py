"""Draw the requested fabrication stack from an explicit saved 6/8-layer PCB.

No CAD is written and no factory approval is inferred. Use --output,
--manifest and --preview for isolated historical/candidate comparisons.
"""
from pathlib import Path
import argparse,json,hashlib,html,sys,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
W=ROOT/'build/pcbway-stackup';W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'scripts'))
from card_stack_display import read_stack
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--pcb',type=Path,default=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb')
ap.add_argument('--output',type=Path,default=ROOT/'review/assets/manufacturing/card-stackup-and-edge.svg')
ap.add_argument('--manifest',type=Path,default=ROOT/'docs/data/card-fabrication-requirements.json')
ap.add_argument('--preview',type=Path,default=W/'card-stackup-and-edge-preview.png')
ap.add_argument('--edge-audit',type=Path,help='Add checked dimensions from this same A3 PCB')
ap.add_argument('--update-document',type=Path,help='Explicitly update this document drawing SHA, after choosing the intended PCB')
args=ap.parse_args();stack=read_stack(args.pcb);OUT=args.output
OUT.parent.mkdir(parents=True,exist_ok=True)
edge = json.loads(args.edge_audit.read_bytes()) if args.edge_audit else None
if edge and edge['source_PCB_sha256'] != stack['source_sha256']:
    raise ValueError('Edge measurements and drawing use different PCB files')
rows=[]
for row in stack['rows']:
    n=row['name'];dk=row['Dk'];material=row['role']
    if n.endswith('.Mask'):material='Solder mask'
    elif n.startswith('dielectric '):material=' '.join(v for v in (row['material'],row['type']) if v)
    color='#bf7434' if n.endswith('.Cu') else '#217760' if n.endswith('.Mask') else '#c9d8e4' if row['type']=='core' else '#e7dbc2'
    display=n.replace('dielectric ','D')
    rows.append((display,material,row['thickness_mm'],f'{dk:.2f}' if dk is not None else '-',color))
assert len(rows)==2*stack['layer_count']+1
metal=stack['metal_to_metal_mm'];model=stack['mask_inclusive_model_mm']
inner=[r['thickness_mm'] for r in stack['rows'] if r['name'].startswith('In')]
minimum_inner=24.9 if all(abs(t-.035)<1e-9 for t in inner) else None
parts=['''<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1270" viewBox="0 0 1600 1270" role="img" aria-labelledby="title desc">
<title id="title">X61 A3 requested custom stack and Mini Card edge requirements</title>
<desc id="desc">Requested design layer thicknesses, finished plated contact thickness 0.90 to1.10 millimetres, bevel45 plus or minus7 degrees, and production confirmation limits.</desc>
<defs><marker id="a" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse"><path d="M0,0 L8,4 L0,8 Z" fill="#182e43"/></marker></defs>
<style>text{font-family:Arial,'Malgun Gothic',sans-serif;fill:#182e43}.title{font-size:31px;font-weight:700}.head{font-size:23px;font-weight:700}.body{font-size:18px}.small{font-size:15px}.mono{font-family:Consolas,monospace;font-size:17px}.dim{stroke:#182e43;stroke-width:1.8;fill:none}.dimarrow{stroke:#182e43;stroke-width:1.8;fill:none;marker-start:url(#a);marker-end:url(#a)}</style>
<rect width="1600" height="1270" fill="#f3f6f8"/>
<text x="44" y="52" class="title">X61 A3 stackup and contact fabrication</text>
<text x="44" y="85" class="body">Requested custom stack · units mm unless stated · PCB __SHA__</text>
<rect x="1070" y="28" width="485" height="60" rx="9" fill="#fff0ca"/>
<text x="1090" y="55" class="small" style="font-weight:700">CAM REVIEW AND QUOTATION</text>
<text x="1090" y="78" class="small">Factory approval pending</text>
<rect x="30" y="115" width="840" height="845" rx="12" fill="white" stroke="#cad6de"/>
<rect x="895" y="115" width="675" height="845" rx="12" fill="white" stroke="#cad6de"/>
<text x="55" y="151" class="head">Saved PCB stack</text>
<text x="55" y="181" class="small">__PROFILE__ · requested fabrication stack</text>
<text x="70" y="223" class="small">Layer stack</text><text x="235" y="223" class="small">Layer</text>
<text x="353" y="223" class="small">Material / function</text><text x="615" y="223" class="small">Thickness</text>
<text x="766" y="223" class="small">Dk</text>''']
z=246.;scale=510.
for i,(name,material,thick,dk,color) in enumerate(rows):
    h=thick*scale
    parts.append(f'<rect x="72" y="{z:.4f}" width="125" height="{h:.4f}" fill="{color}" stroke="#fff" stroke-width=".35"/>')
    spacing=36 if len(rows)<=13 else 28
    y=255+i*spacing
    if i%2==0:parts.append(f'<rect x="222" y="{y-23}" width="615" height="{spacing-1}" fill="#f3f6f8"/>')
    for x,text,cls in [(235,name,'mono'),(353,material,'small'),(615,f'{thick:.4f}','mono'),(766,dk,'mono')]:
        parts.append(f'<text x="{x}" y="{y}" class="{cls}">{html.escape(text)}</text>')
    z+=h
parts+=['''<text x="235" y="754" class="body" style="font-weight:700">Cu + dielectric = __METAL__</text>
<text x="235" y="783" class="body">Model incl. both masks = __MASK__</text>
<text x="55" y="826" class="small">__CU_NOTE__</text>
<text x="55" y="852" class="small">Dielectric rows exclude Cu. Pressed thickness / Dk need factory confirmation.</text>
<text x="55" y="883" class="small">Contact area has no solder mask. Measure after lamination and plating.</text>
<text x="55" y="910" class="small">__CONTACT_NOTE__</text>
<text x="920" y="151" class="head">Mini Card contact edge</text>
<text x="920" y="181" class="small">PCI-SIG Mini Card Rev1.2 Fig2-6, p18 · schematic, not to scale</text>
<path d="M1090 304 L1090 649 L1135 694 L1245 694 L1290 649 L1290 304 Z" fill="#e7dbc2" stroke="#182e43" stroke-width="2.5"/>
<path d="M1085 330 L1085 649 M1295 330 L1295 649" stroke="#be7b00" stroke-width="8"/>
<path d="M1081 310 L1081 256 M1299 310 L1299 256" class="dim"/>
<path d="M1081 273 L1299 273" class="dimarrow"/>
<text x="1004" y="239" class="body" style="font-weight:700">1.00 ±0.10 across finished tabs</text>
<text x="944" y="373" class="small">Hard gold</text><path d="M1012 380 L1078 407" class="dim"/>
<text x="1330" y="412" class="small">Bare body /</text><text x="1330" y="435" class="small">no finger mask</text>
<path d="M1325 414 L1260 430" class="dim"/>
<path d="M1290 649 L1405 649 M1245 694 L1405 694" class="dim"/>
<path d="M1385 649 L1385 694" class="dimarrow"/>
<text x="1410" y="673" class="small">0.25 MAX</text>
<text x="1320" y="725" class="small">Along insertion axis</text>
<path d="M1248 727 L1375 798" class="dim"/>
<text x="1225" y="826" class="body" style="font-weight:700">45° ±7° bevel</text>
<text x="980" y="780" class="small">0.25 is a longitudinal end setback;</text>
<text x="980" y="804" class="small">it is not the flat-tip width.</text>
<text x="920" y="865" class="small">Finished thickness includes Au, Ni and all other metallization.</text>
<text x="920" y="891" class="small">Project finish: hard Au ≥30 µin over Ni ≥120 µin.</text>
<text x="920" y="917" class="small">__EDGE_NOTE__</text>
<rect x="30" y="983" width="1540" height="249" rx="12" fill="#e8eff4"/>
<text x="55" y="1020" class="head">CAM response and acceptance</text>
<text x="55" y="1055" class="body">PCIe / REFCLK: 100 Ω ±10% · w/g 0.125/0.200 · USB 2.0: 90 Ω ±10% · w/g 0.143/0.150.</text>
<text x="55" y="1090" class="body">Actual etch / plated Cu / mask profile + material Dk + pressed gaps + coupon result must match the design.</text>
<text x="55" y="1125" class="body">Through vias: use this PCB / drill inventory. Under-pad vias require resin fill, planarization and Cu cap.</text>
<text x="55" y="1160" class="body">__QUOTE_NOTE__</text>
<text x="55" y="1200" class="small">__CAM_NOTE__</text>
</svg>''']
svg='\n'.join(parts)+'\n'
cu_note=('All Cu nominal 35 µm; inner minimum 24.9 µm is a requested PI screening condition.' if minimum_inner else
         'Recorded inner Cu: '+', '.join(f'{t*1000:g}' for t in sorted(set(inner)))+' µm. Process minimum is not implied by nominal thickness.')
process = edge.get('bevel_process_screen') if edge else None
if process:
    quote_note = (f"Per-face bevel run target {process['project_bevel_run_target_mm_each_face']:.2f} "
                  f"±{process['project_bevel_run_tolerance_mm_each_face']:.2f} along insertion axis. "
                  'Measure finished setback independently.')
    cam_note = ('Key: 1.50 ±0.10 wide, 4.00 ±0.10 deep, full radius. '
                'Return cutter path, finished edge sections, filled-via sections and impedance coupons.')
else:
    quote_note = 'Review the custom stack, registration and edge section with CAM before release.'
    cam_note = 'Return the plated edge section, key and tool path, drill process, and coupon results before release.'
contact_note = (f"Nominal stack + minimum Ni/Au on both faces: {edge['nominal_contact_with_minimum_Au_Ni_mm']:.5f} mm."
                if edge else 'Finished contact thickness requirement: 0.90–1.10 mm.')
edge_note = (f"CAD finger tip setback {edge['faces']['F.Cu']['fingers'][0]['tip_setback_mm']:.2f} mm. Preserve ≤0.25 mm after finishing."
             if edge else 'Confirm the finished plated edge section with CAM.')
for key,value in {'__PROFILE__':f"{stack['layer_count']}L / {stack['profile']}",'__METAL__':f'{metal:.4f}','__MASK__':f'{model:.4f}','__CU_NOTE__':cu_note,'__QUOTE_NOTE__':quote_note,'__CAM_NOTE__':cam_note, '__SHA__':stack['source_sha256'][:12], '__CONTACT_NOTE__':contact_note, '__EDGE_NOTE__':edge_note}.items():svg=svg.replace(key,html.escape(value))
ET.fromstring(svg);OUT.write_text(svg,encoding='utf-8',newline='\n')
evidence=ROOT/('docs/card-eight-layer-stack.md' if stack['layer_count']==8 else 'docs/data/card-stackup-selection.json')
def report_path(path):
    path=Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
manifest={'drawing_path':report_path(OUT),
 'drawing_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
 'evidence_file':report_path(evidence) if evidence.is_file() else None,
 'evidence_sha256':hashlib.sha256(evidence.read_bytes()).hexdigest() if evidence.is_file() else None,
 'stack_source':report_path(args.pcb),
 'stack_source_sha256':stack['source_sha256'],
 'stack_profile':stack['profile'],'copper_order':stack['copper_order'],
 'ground_layers':stack['ground_layers'],'adjacent_reference':stack['adjacent_reference'],
 'nonadjacent_projection':stack['nonadjacent_projection'],
 'layer_rows':[{'name':a,'material':b,'thickness_mm':c,'Dk':None if d=='-'else float(d)}for a,b,c,d,e in rows],
 'metal_to_metal_mm':round(metal,7),'mask_inclusive_model_mm':round(model,7),
 'finished_plated_contact_thickness_mm':[0.9,1.1],
 'minimum_inner_copper_screen_um':minimum_inner,
 'manufacturer_approved':False,
 'status':'Saved design stack and requested fabrication conditions; not factory approval or production release.',
 'renderer_writes_CAD':False}
if edge:
    manifest['edge_audit_sha256'] = hashlib.sha256(args.edge_audit.read_bytes()).hexdigest()
p=args.manifest;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
sys.path.insert(0,str(ROOT/'build/fabrication-deps'))
import resvg_py
args.preview.parent.mkdir(parents=True,exist_ok=True)
args.preview.write_bytes(resvg_py.svg_to_bytes(svg_string=svg,width=1600,dpi=96))
doc=args.update_document
if doc is not None:
    assert doc.is_file(),doc
    s=doc.read_text(encoding='utf8')
    s,n=re.subn(r'(도면 SHA-256은 `)[0-9a-f]{64}(`)',lambda m:m[1]+manifest['drawing_sha256']+m[2],s)
    assert n==1,n
    doc.write_text(s,encoding='utf8',newline='\n')
print(json.dumps(manifest,ensure_ascii=True,indent=2))
