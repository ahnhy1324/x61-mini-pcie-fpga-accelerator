"""Verify L1 manufacturing data and map its load and probe sites on A3."""

import argparse
from collections import Counter
import csv
import json
from math import isclose
from pathlib import Path
from shutil import copyfile
import subprocess
import tempfile
import warnings
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

import pcbnew as pcb

from build_a3_pulse_load import NAME, PARTS
from package_cn10_probe_card import (
    ExcellonFile, Flash, GerberFile, LayerStack, Line, MM, Region, ROOT,
    cam_point, ends, svg_to_bytes, xy,
)


LAYER_FUNCTIONS = {
    'F_Cu': ('Copper','L1','Top'), 'B_Cu': ('Copper','L2','Bot'),
    'F_Mask': ('Soldermask','Top'), 'B_Mask': ('Soldermask','Bot'),
    'F_Paste': ('Paste','Top'), 'F_Silkscreen': ('Legend','Top'), 'Edge_Cuts': ('Profile','NP'),
}
TAPS = {
    'U3 output and CORE load': ('C12', 'CORE_1V1', 'F.Cu'),
    'CORE local voltage': ('C71', 'CORE_1V1', 'B.Cu'),
    'SERDES load': ('C25', 'SERDES_1V1', 'B.Cu'),
    'SERDES local voltage': ('C81', 'SERDES_1V1', 'B.Cu'),
    'RX load': ('C26', 'RX_1V1', 'B.Cu'),
    'RX local voltage': ('C79', 'RX_1V1', 'B.Cu'),
    'TX load': ('C27', 'TX_1V1', 'B.Cu'),
    'TX T10 local voltage': ('C80', 'TX_1V1', 'B.Cu'),
    'TX T7 local voltage': ('C161', 'TX_1V1', 'B.Cu'),
}


def dims(aperture):
    (x0,y0),(x1,y1) = aperture.bounding_box(unit=MM)
    return round(x1-x0,6), round(y1-y0,6)


def pad_geometry(pad):
    width, height = xy(pad.GetSize())
    rotation = round(pad.GetOrientationDegrees()) % 180
    assert rotation in (0,90)
    return xy(pad.GetPosition()), (height,width) if rotation else (width,height)


def pad_ref(pad):
    return pad.GetParentFootprint().GetReference(), pad.GetNumber()


def plot_geometry(obj):
    return cam_point(obj.x,obj.y), dims(obj.aperture)


def verify_cam(board, gerber_paths, drill_paths):
    plots = {suffix: GerberFile.open(file) for suffix,file in gerber_paths.items()}
    assert all(plots[key].file_attrs['.FileFunction'] == signature
               for key,signature in LAYER_FUNCTIONS.items())
    assert not plots['B_Mask'].objects and plots['F_Silkscreen'].objects
    assert all(plots[key].file_attrs['.FilePolarity'] == ('Negative',)
               for key in ('F_Mask', 'B_Mask'))
    pads = list(board.GetPads())
    through = [t for t in board.GetTracks() if isinstance(t,pcb.PCB_VIA)]
    artwork = [o.converted(MM) for o in plots['F_Cu'].objects if isinstance(o,Flash) and '.P' in o.attrs]
    assert len(artwork) == len(pads) == 17
    assert {o.attrs['.P']: (plot_geometry(o), o.attrs['.N'][0]) for o in artwork} == {
        pad_ref(pad): (pad_geometry(pad),pad.GetNetname()) for pad in pads}
    for suffix, layer in (('F_Mask',pcb.F_Mask),('F_Paste',pcb.F_Paste)):
        assert all(isinstance(o,Flash) for o in plots[suffix].objects)
        assert Counter((o.attrs['.C'][0],plot_geometry(o)) for o in (
            raw.converted(MM) for raw in plots[suffix].objects)) == Counter(
                (pad_ref(pad)[0],pad_geometry(pad)) for pad in pads if pad.IsOnLayer(layer))

    back = [o for o in plots['B_Cu'].objects if isinstance(o,Region)]
    zone, = board.Zones()
    assert len(back) == 1 and back[0].polarity_dark and zone.GetNetname() == '/GND'
    filled = zone.GetFilledPolysList(pcb.B_Cu)
    assert filled.OutlineCount() == 1
    ring = filled.COutline(0)
    assert {cam_point(*point) for point in back[0].outline} == {
        xy(ring.CPoint(i)) for i in range(ring.PointCount())}
    for key, layer in (('F_Cu',pcb.F_Cu),('B_Cu',pcb.B_Cu)):
        expected_vias = Counter((xy(t.GetPosition()), pcb.ToMM(t.GetWidth(layer)), t.GetNetname()) for t in through)
        assert Counter((cam_point(o.x,o.y), round(o.aperture.diameter,6),o.attrs['.N'][0])
                       for o in (a.converted(MM) for a in plots[key].objects if isinstance(a,Flash)
                                 and '.P' not in a.attrs)) == expected_vias
        routes = Counter((ends(xy(t.GetStart()),xy(t.GetEnd())),pcb.ToMM(t.GetWidth()), t.GetNetname())
                         for t in board.GetTracks() if not isinstance(t,pcb.PCB_VIA) and t.GetLayer() == layer)
        assert Counter((ends(cam_point(o.x1,o.y1),cam_point(o.x2,o.y2)),round(o.aperture.diameter,6),o.attrs['.N'][0])
                       for o in (a.converted(MM) for a in plots[key].objects if isinstance(a,Line))) == routes
        assert all(isclose(abs(x-x2),abs(y-y2),abs_tol=2e-6) or x == x2 or y == y2
                   for ((x,y),(x2,y2)),_,_ in routes)

    design_edges = Counter(ends(xy(s.GetStart()),xy(s.GetEnd()))
                           for s in board.GetDrawings() if s.GetLayer() == pcb.Edge_Cuts)
    cam_edges = [o.converted(MM) for o in plots['Edge_Cuts'].objects]
    assert all(isinstance(o,Line) for o in cam_edges)
    assert Counter(ends(cam_point(o.x1,o.y1),cam_point(o.x2,o.y2)) for o in cam_edges) == design_edges
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','.*G90 header statement found after end of header',SyntaxWarning)
        plated, nonplated = (ExcellonFile.open(drill_paths[k]).objects for k in ('PTH','NPTH'))
    assert not nonplated and len(plated) == len(through) == 5
    assert Counter((cam_point(o.x,o.y),round(o.tool.diameter,6))
                   for o in (a.converted(MM) for a in plated)) == Counter(
                       (xy(t.GetPosition()),pcb.ToMM(t.GetDrillValue())) for t in through)
    return dict(gerber_layers=len(plots), smd_copper_and_mask_lands=len(pads),
                stencil_openings=len(plots['F_Paste'].objects), plated_drills=len(plated),
                outline_segments=len(cam_edges), ground_planes=1)


def verify_netlist_and_parts(board, checks):
    xml = ElementTree.parse(checks/'Netlist.xml')
    expected = {('/'+net,ref,str(n)) for ref, part in PARTS.items() for n,net in enumerate(part[-1],1)}
    assert expected == {(pad.GetNetname(),*pad_ref(pad)) for pad in board.GetPads()}
    assert expected == {(net.get('name'),p.get('ref'),p.get('pin')) for net in xml.findall('./nets/net')
                        for p in net.findall('node')}
    for name, heading in (('BOM.csv','Reference'),('CPL.csv','Ref')):
        with (checks/name).open(encoding='utf-8-sig',newline='') as f:
            rows = {row[heading]:row for row in csv.DictReader(f)}
        assert rows.keys() == {ref for ref,part in PARTS.items() if part[3]}
        for ref, row in rows.items():
            value, _, footprint, mpn, (x,y), angle, _ = PARTS[ref]
            if name == 'BOM.csv':
                assert row['MPN'] == mpn and row['Value'] == value and row['Footprint'] == footprint
            else:
                assert row['Val'] == value and row['Package'] == footprint.split(':')[1] and row['Side'] == 'top'
                assert (float(row['PosX']),float(row['PosY']),float(row['Rot'])) == (x,-y,angle)


def a3_taps():
    a3 = ROOT/'hardware/x61_accel_a3/x61_accel.kicad_pcb'
    board = pcb.LoadBoard(str(a3))
    rows = []
    with (ZipFile(ROOT/'review/a3-direct-monitor/A3-FB3-FB5-60R-REVIEW-ONLY.zip') as kit,
          tempfile.TemporaryDirectory() as scratch):
        copy = Path(scratch)/a3.name
        copy.write_bytes(kit.read('Hardware/Card/x61_accel.kicad_pcb'))
        comparison = pcb.LoadBoard(str(copy))
        for use,(ref,net,face) in TAPS.items():
            record = {'use':use,'ref':ref,'positive_net':net,'side':face}
            for index, role, expected_net in (('1','plus',net),('2','return','GND')):
                pad = board.FindFootprintByReference(ref).FindPadByNumber(index)
                other = comparison.FindFootprintByReference(ref).FindPadByNumber(index)
                assert pad.GetNetname() == other.GetNetname() == expected_net
                assert pad_geometry(pad) == pad_geometry(other)
                assert board.GetLayerName(pad.GetParentFootprint().GetLayer()) == face
                assert pad.IsOnLayer(pcb.F_Mask if face == 'F.Cu' else pcb.B_Mask)
                record[role+'_xy_mm'],record[role+'_size_mm'] = pad_geometry(pad)
            x1,y1 = record['plus_xy_mm']
            x2,y2 = record['return_xy_mm']
            record['land_pitch_mm'] = round(((x1-x2)**2+(y1-y2)**2)**.5,6)
            rows.append(record)
    return rows


def tap_map(rows):
    """Draw both A3 faces from the checked coordinates, with paired-pad callouts."""
    board = pcb.LoadBoard(str(ROOT/'hardware/x61_accel_a3/x61_accel.kicad_pcb'))
    polygon = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(polygon) and polygon.OutlineCount() == 1
    outline = polygon.COutline(0)
    boundary = [xy(outline.CPoint(i)) for i in range(outline.PointCount())]
    svg = ElementTree.Element('svg', xmlns='http://www.w3.org/2000/svg',
                              viewBox='0 0 1120 730', role='img')
    ElementTree.SubElement(svg,'title').text = 'A3 L1 load locations and voltage probe pads'

    def draw(tag, **attrs):
        return ElementTree.SubElement(svg,tag,{key.replace('_','-'):str(val) for key,val in attrs.items()})

    def title(x,y,label,size=16,color='#102836',weight=600):
        draw('text',x=x,y=y,fill=color,font_family='Segoe UI,Arial,sans-serif',
             font_size=size,font_weight=weight).text=label

    draw('rect',width=1120,height=730,fill='#f4f7fa')
    title(28,42,'A3 · Load injection and local voltage probes',28)
    title(29,73,'Red = positive pad  ·  blue = paired local ground  ·  mirrored bottom view',15,'#405466',400)
    for side, left in (('F.Cu',62),('B.Cu',442)):
        title(left,112,'Top face' if side == 'F.Cu' else 'Bottom face',19)

        def transform(at):
            x,y = at
            return left + (x-100 if side == 'F.Cu' else 130-x)*9.8, 130+(y-70)*9.8

        draw('polygon',points=' '.join(f'{x:.3f},{y:.3f}' for x,y in map(transform,boundary)),
             fill='#e4eeea',stroke='#588378',stroke_width=1.4)
        for fp in board.GetFootprints():
            if board.GetLayerName(fp.GetLayer()) == side and fp.GetReference() != 'J1':
                cx,cy = transform(xy(fp.GetPosition()))
                draw('circle',cx=cx,cy=cy,r=1.5,fill='#819e96',opacity=.5)
        own = [row for row in rows if row['side'] == side]
        own.sort(key=lambda row: (row['plus_xy_mm'][1],row['plus_xy_mm'][0]))
        for i,row in enumerate(own):
            x1,y1=transform(row['plus_xy_mm'])
            x2,y2=transform(row['return_xy_mm'])
            x = left+303
            y = 208+i*54 if side == 'B.Cu' else 268
            start_x, start_y = (x1+x2)/2, (y1+y2)/2
            # Fan callouts sequentially to the right of the bottom silhouette.
            mid = x+8+i*10
            draw('polyline',points=f'{start_x},{start_y} {mid},{start_y} {mid},{y-5} {x+107},{y-5}'
                 if side == 'B.Cu' else f'{start_x},{start_y} {x-8},{start_y} {x-8},{y-5} {x},{y-5}',
                 fill='none',stroke='#70828b',stroke_width=.9)
            draw('circle',cx=x1,cy=y1,r=3.2,fill='#be472e',stroke='#fff',stroke_width=.75)
            draw('circle',cx=x2,cy=y2,r=3.2,fill='#2d66a5',stroke='#fff',stroke_width=.75)
            tx=x+115 if side == 'B.Cu' else x-128
            ty=y if side == 'B.Cu' else y+19
            title(tx,ty,row['ref'],16)
            title(tx,ty+18,row['use'],12,'#405466',400)
    title(30,684,'C26/C27/C25 carry the applied load. C79/C80/C161/C81 measure the local rail.',15,'#405466',400)
    title(30,706,'PAD 1 = rail  ·  PAD 2 = adjacent GND  ·  Use the numeric coordinates for pad access.',14,'#405466',400)
    return ElementTree.tostring(svg,encoding='utf-8',xml_declaration=True)


def current_options():
    # Upper bounds ignore the unknown positive resistance of MOSFET and leads.
    result = {}
    for label,resistance,limit in (('RX default',42.2,30),('TX',20.,60),
                                   ('SERDES',11.3,100),('CORE only',4.02,300)):
        current = 1.155/(.99*(resistance+1.0))
        assert current*1000 < limit
        result[label] = dict(R1_ohm=resistance, fixture_only_max_mA=round(current*1000,3),
                             rail_budget_mA=limit, load_resistor_max_W=round(current**2*resistance*.99,4))
    return result


def package(build, review, step_python):
    source = ROOT/'hardware/a3_pulse_load'
    cam, checks, preview = (build/group for group in ('CAM','Checks','Preview'))
    board = pcb.LoadBoard(str(source/f'{NAME}.kicad_pcb'))
    erc, drc = (json.loads((checks/f'{key}.json').read_bytes()) for key in ('ERC','DRC'))
    assert not any(sheet['violations'] for sheet in erc['sheets'])
    assert all(not drc[key] for key in ('violations','unconnected_items','schematic_parity'))
    assert board.GetCopperLayerCount() == 2 and pcb.ToMM(board.GetDesignSettings().GetBoardThickness()) == 1
    verify_netlist_and_parts(board,checks)
    gerbers = {key:cam/f'{NAME}-{key}.gbr' for key in LAYER_FUNCTIONS}
    drills = {key:cam/f'{NAME}-{key}.drl' for key in ('PTH','NPTH')}
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore','.*G90 header statement found after end of header',SyntaxWarning)
        warnings.filterwarnings('ignore','Aperture definition using macro RoundRect has more parameters.*')
        warnings.filterwarnings('ignore','Layer "bottom (silk|paste)" not found.*')
        facts = verify_cam(board,gerbers,drills)
        stack = LayerStack.from_files([*gerbers.values(),*drills.values()])
        for side in ('top','bottom'):
            svg = str(stack.to_pretty_svg(side=side,margin=.5))
            (preview/f'L1-{side}-gerber.png').write_bytes(svg_to_bytes(svg_string=svg,height=660,dpi=96))
    step = subprocess.run([str(step_python),str(Path(__file__).with_name('check_a3_pulse_load_step.py')),
                           str(preview/'L1-assembly.step')],capture_output=True,text=True)
    if step.returncode:
        raise RuntimeError(step.stderr)
    taps = a3_taps()
    (preview/'L1-A3-pads.svg').write_bytes(tap_map(taps))
    facts.update(erc=0,drc=0,unconnected=0,schematic_parity=0,copper_layers=2,
                 smt_placements=5,outline_mm=[18,12.05],step=json.loads(step.stdout),
                 a3_probe_and_load_sites=taps,external_load_options=current_options(),
                 real_hardware_measured=False)
    (checks/'Validation.json').write_text(json.dumps(facts,indent=2)+'\n',encoding='utf-8')
    review.mkdir(parents=True,exist_ok=True)
    media = ('L1-schematic.pdf','L1-top.png','L1-top-gerber.png','L1-bottom-gerber.png','L1-A3-pads.svg')
    out = review/'A3-L1-PULSE-LOAD-ENGINEERING.zip'
    with ZipFile(out,'w',ZIP_DEFLATED) as archive:
        for path in (*gerbers.values(),*drills.values(),cam/f'{NAME}-job.gbrjob'):
            archive.write(path,'CAM/'+path.name)
        for path in sorted(checks.iterdir()):
            archive.write(path,'Checks/'+path.name)
        for name in (*media,'L1-assembly.step'):
            archive.write(preview/name,'Preview/'+name)
        for suffix in ('.kicad_sch','.kicad_pcb','.kicad_pro'):
            archive.write(source/f'{NAME}{suffix}',f'KiCad/{NAME}{suffix}')
        archive.write(source/'README.md','START-HERE.md')
        archive.write(ROOT/'THIRD_PARTY.md','THIRD_PARTY.md')
    with ZipFile(out) as archive:
        assert archive.testzip() is None
    for name in media:
        copyfile(preview/name,review/name)
    copyfile(checks/'Validation.json',review/'validation.json')
    print(json.dumps(facts,indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--review',type=Path,required=True)
    p.add_argument('--step-python',type=Path,required=True)
    a=p.parse_args()
    package(a.build.resolve(),a.review.resolve(),a.step_python)
