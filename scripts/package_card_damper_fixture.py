"""Check the A3 damper fixture CAM against KiCad and write a bench-only package."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import warnings
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as p
from gerbonara import ExcellonFile, GerberFile, LayerStack
from gerbonara.graphic_objects import Flash, Line
from gerbonara.utils import MM
import resvg_py


NAME = 'a3_damper_fixture'


def xy(position):
    return tuple(round(p.ToMM(v), 6) for v in position)


def point(x,y):
    return (round(x,6),round(-y,6))


def edge(a,b):
    return tuple(sorted((a,b)))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pcb',type=Path,required=True)
    parser.add_argument('--exports',type=Path,required=True,help='Folder with erc.json, drc.json, net.xml, assembly PNG/STEP, cam/')
    parser.add_argument('--review',type=Path,required=True)
    args = parser.parse_args()
    source, extracts, review = args.pcb,args.exports,args.review
    review.mkdir(parents=True,exist_ok=True)
    board = p.LoadBoard(str(source))
    erc = json.loads((extracts/'erc.json').read_bytes())
    drc = json.loads((extracts/'drc.json').read_bytes())
    assert not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[k] for k in ('violations','unconnected_items','schematic_parity'))

    native_pads = {(pad.GetParentFootprint().GetReference(),pad.GetNumber()):
                   (xy(pad.GetPosition()),pad.GetNetname()) for pad in board.GetPads()}
    native_vias = {(xy(v.GetPosition()),round(p.ToMM(v.GetDrillValue()),6))
                   for v in board.GetTracks() if isinstance(v,p.PCB_VIA)}
    tree = ElementTree.parse(extracts/'net.xml')
    nets = {(n.get('name'),node.get('ref'),node.get('pin')) for n in tree.findall('./nets/net') for node in n.findall('node')}
    assert nets == {(net,ref,pin) for (ref,pin),(_,net) in native_pads.items()}
    tree_part = tree.find('./components/comp[@ref="C1"]')
    mpn = next(f.text for f in tree_part.findall('./fields/field') if f.get('name')=='MPN')
    assert mpn == 'T58A0107M6R3C0200'
    cap = next(f for f in board.GetFootprints() if f.GetReference()=='C1')
    angle = cap.GetOrientationDegrees()
    cx,cy = xy(cap.GetPosition())
    assert natively_polarized(native_pads) and angle == 0

    files = sorted((extracts/'cam').glob(NAME+'-*'))
    drills = [f for f in files if f.suffix=='.drl']
    gerbers = [f for f in files if f.suffix not in ('.drl','.gbrjob')]
    assert len(gerbers)==7 and len(drills)==2
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        layers = {f.stem.removeprefix(NAME+'-'): GerberFile.open(f) for f in gerbers}
        drill = {f.stem.removeprefix(NAME+'-'): ExcellonFile.open(f) for f in drills}
        stack = LayerStack.from_files(gerbers+drills)
        for side in ('top','bottom'):
            svg = str(stack.to_pretty_svg(side=side,margin=.5))
            (review/f'{side}-gerber.png').write_bytes(resvg_py.svg_to_bytes(svg_string=svg,width=960,dpi=96,background='white'))
        messages = sorted({str(w.message).split('": ',1)[-1] for w in caught})

    top = layers['F_Cu']
    assert top.file_attrs['.FileFunction']==('Copper','L1','Top')
    assert layers['B_Cu'].file_attrs['.FileFunction']==('Copper','L2','Bot')
    gerber_pads = {o.attrs['.P']: (point(o.x,o.y),o.attrs['.N'][0])
                   for o in top.objects if isinstance(o,Flash) and '.P' in o.attrs}
    assert gerber_pads==native_pads
    pad_centers = {center for center, _ in native_pads.values()}
    mask = layers['F_Mask'].objects
    assert all(isinstance(obj, Flash) for obj in mask)
    assert len(mask) == len(pad_centers)
    assert {point(obj.x, obj.y) for obj in mask} == pad_centers
    assert not layers['B_Mask'].objects
    for name, layer in (('F_Cu', p.F_Cu), ('B_Cu', p.B_Cu)):
        native_lines = Counter(
            (edge(xy(track.GetStart()), xy(track.GetEnd())), round(p.ToMM(track.GetWidth()), 6), track.GetNetname())
            for track in board.GetTracks() if not isinstance(track, p.PCB_VIA) and track.GetLayer() == layer
        )
        gerber_lines = Counter(
            (edge(point(obj.x1, obj.y1), point(obj.x2, obj.y2)),
             round(obj.aperture.equivalent_width(MM), 6), obj.attrs['.N'][0])
            for obj in layers[name].objects if isinstance(obj, Line)
        )
        assert native_lines == gerber_lines, name
    pth={(point(v.x,v.y),round(v.aperture.equivalent_width(MM),6)) for v in drill['PTH'].objects}
    assert len(native_vias)==len(pth)==4 and pth==native_vias and not drill['NPTH'].objects
    native_outline={edge(xy(t.GetStart()),xy(t.GetEnd())) for t in board.GetDrawings() if t.GetLayer()==p.Edge_Cuts}
    cam_outline=layers['Edge_Cuts'].objects
    assert all(isinstance(o,Line) for o in cam_outline)
    assert len(cam_outline)==8 and {edge(point(o.x1,o.y1),point(o.x2,o.y2)) for o in cam_outline}==native_outline
    assert Counter(type(o).__name__ for o in layers['F_Paste'].objects)=={'Flash':2}

    for name in ('assembly.step','assembly.png'):
        shutil.copyfile(extracts/name, review/name)
    bom = 'Reference,Quantity,Manufacturer,MPN,Value,Assembly\n'+f'C1,1,Vishay,{mpn},100uF 6.3V Polymer,Fit\n'
    position = f'Ref,Val,Package,PosX,PosY,Rot,Side\nC1,100u 6.3V Polymer,Vishay_T58_A0_3216,{cx},{-cy},{angle},top\n'
    package = review/'a3-damper-fixture-cam.zip'
    with ZipFile(package,'w',ZIP_DEFLATED) as archive:
        for f in files:
            archive.write(f, f.name)
        archive.writestr('bom.csv',bom)
        archive.writestr('cpl.csv',position)
        archive.writestr('FAB-NOTES.txt','A3 single-rail damper fixture E1. Standalone bench coupon.\n'
                         '2 copper layers, 0.60 mm nominal FR-4, 1 oz outer copper.\n'
                         'Four plated 0.30 mm vias. Absolute coordinates in mm.\n'
                         'Populate C1 only. TP1/TP2 accept hand-soldered bench leads.\n')
    with ZipFile(package) as archive:
        assert archive.testzip() is None
    evidence={'kicad':drc['kicad_version'],'erc':0,'drc':0,'unconnected':0,'schematic_parity':0,
              'pcb_sha256':sha(source),'schematic_sha256':sha(source.with_suffix('.kicad_sch')),
              'package_sha256':sha(package),'gerber_layers':len(gerbers),
              'matched_front_pads':len(native_pads),'matched_front_mask_openings':len(mask),
              'matched_copper_track_widths_and_endpoints':True,'matched_outline_segments':len(native_outline),
              'matched_pth':len(pth),'npth':0,'paste_flashes':2,'independent_parser':'Gerbonara',
              'parser_messages':messages,
              'pad_nets':sorted(nets),'layers':list(layers),'3d':'C1 uses the KiCad 3216 package envelope proxy.'}
    (review/'validation.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8',newline='\n')


def natively_polarized(pads):
    return {key:net for key,(_,net) in pads.items()} == {
        ('C1','1'):'/DUT_1V1',('C1','2'):'/GND',('TP1','1'):'/DUT_1V1',('TP2','1'):'/GND'}


if __name__ == '__main__':
    main()
