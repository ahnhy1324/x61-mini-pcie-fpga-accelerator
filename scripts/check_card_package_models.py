"""Read-only audit of drawing-derived models against current real PCB lands.

Run with normal Python 3.12; a KiCad Python child exports normalized pad copper
and actual solder-mask apertures. Only build/ and the model proof JSON are saved.
The live PCB, its footprint geometry and all electrical connectivity stay intact.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'review/3d/vendor'
BOARD=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb'
PADS=ROOT/'build/a3-usb-footprint-polygons.json'
REFS=['U11','U12','U13','U15','U16']

def export_pads():
    import pcbnew as p
    source_hash=hashlib.sha256(BOARD.read_bytes()).hexdigest();board=p.LoadBoard(str(BOARD));out={}
    for ref in REFS:
        f=board.FindFootprintByReference(ref).Duplicate()
        if f.IsFlipped():f.Flip(f.GetPosition(),False)
        f.SetOrientationDegrees(0);f.SetPosition(p.VECTOR2I(0,0));pads=[]
        for pad in f.Pads():
            if not pad.GetNumber():continue
            data={'number':pad.GetNumber(),'net':pad.GetNetname(),
                  'position_mm':[p.ToMM(pad.GetPosition().x),p.ToMM(pad.GetPosition().y)],
                  'mask_margin_mm':p.ToMM(pad.GetSolderMaskExpansion(p.F_Mask))}
            for name,layer,margin in [('copper',p.F_Cu,0),('mask',p.F_Mask,pad.GetSolderMaskExpansion(p.F_Mask))]:
                poly=p.SHAPE_POLY_SET();pad.TransformShapeToPolygon(poly,layer,margin,p.FromMM(.0001),p.ERROR_INSIDE)
                data[name]=[[[round(p.ToMM(poly.COutline(i).CPoint(j).x),7),round(p.ToMM(poly.COutline(i).CPoint(j).y),7)]
                             for j in range(poly.COutline(i).PointCount())] for i in range(poly.OutlineCount())]
            pads.append(data)
        out[ref]={'value':f.GetValue(),'footprint':str(f.GetFPID().GetLibItemName()),'pads':pads,
                  'source_pcb_sha256':source_hash,'normalization':'Private clone only; F.Cu, rotation0, XY0. Actual resolved solder-mask margin applied.'}
    PADS.parent.mkdir(exist_ok=True);PADS.write_text(json.dumps(out,indent=2),encoding='utf-8')
    assert hashlib.sha256(BOARD.read_bytes()).hexdigest()==source_hash

def check():
    subprocess.run(['C:/Program Files/KiCad/9.0/bin/python.exe',str(Path(__file__).resolve()),'--export-pads'],check=True)
    from card_vendor_models import contact_surfaces,compare_contacts,inspect_step
    specs=json.loads((OUT/'A3-USB-drawing-model-dimensions.json').read_text());pads=json.loads(PADS.read_text());models={}
    for name,spec in specs.items():
        path=OUT/spec['file'];surfaces=contact_surfaces(path);inspection=inspect_step(path)
        assert inspection['sha256']==spec['sha256'],name
        expected=spec['body_xy_mm']+[spec['height_mm']]
        assert all(abs(a-b)<1e-6 for a,b in zip(inspection['extent_mm'],expected)),(name,inspection['extent_mm'])
        checks={ref:compare_contacts(surfaces,pads[ref]) for ref in spec['refs']}
        for ref,result in checks.items():
            assert result['all_pads_matched_once'],(name,ref,'missing or duplicated pad')
            # This is an alignment check, not a solder-joint certification. RWB
            # rectangular nominal lead corners extend beyond rounded Cu land ends.
            assert result['minimum_copper_coverage_fraction']>.97,(name,ref)
        models[name]={'dimensions':spec,'inspection':inspection,'contact_surfaces':surfaces,
                      'footprints':{ref:pads[ref] for ref in spec['refs']},'comparisons':checks}
        print(name,inspection['extent_mm'],[(r,x['contact_count'],x['minimum_copper_coverage_fraction'],x['minimum_mask_coverage_fraction']) for r,x in checks.items()])
    report={'date':'2026-09-05','classification':'drawing_derived','not_manufacturer_cad':True,
            'scope':'Nominal body, exposed contacts, documented EP and pin-one orientation. Independent of PCB land sizing; no physical sample measurement.',
            'models':models,
            'limitations':['FTDI rounded inner lead tips and TI top index dots contain explicitly documented illustrative detail.',
                           'DQN uses solder-mask-defined lands; contact outside a mask aperture is not automatically an error.',
                           'RWB nominal lead inner corners extend slightly beyond the rounded copper land ends; minimum overlap is reported, not forced to 100%.',
                           'No solder height, mold/die detail, manufacturing tolerance stack, exact marking or vendor fit certification.']}
    report['generator']={'path':'scripts/build_card_package_models.py','sha256':hashlib.sha256((ROOT/'scripts/build_card_package_models.py').read_bytes()).hexdigest()}
    report['research_inputs']={name:{'path':f'build/sources/usb/{name}.pdf','sha256':hashlib.sha256((ROOT/f'build/sources/usb/{name}.pdf').read_bytes()).hexdigest()}
                               for name in ['ft232h','tusb320','tps7a20','axc','tmux'] if (ROOT/f'build/sources/usb/{name}.pdf').is_file()}
    fixture=ROOT/'build/a3-usb-model-fixture/binding-check.json'
    if fixture.is_file():report['historical_fixture_validation']=json.loads(fixture.read_text())
    report['fixture_renders']=[{'path':'review/3d/vendor/'+name,'sha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest()}
                              for name in ['A3-USB-package-check-front.png','A3-USB-package-check-back.png'] if (OUT/name).is_file()]
    (OUT/'A3-USB-drawing-model-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--export-pads',action='store_true');args=parser.parse_args()
    export_pads() if args.export_pads else check()
