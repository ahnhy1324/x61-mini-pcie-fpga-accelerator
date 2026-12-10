"""Draw checked voltage probe pairs on the current A3 underside."""

import argparse
import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

import pcbnew as pcb


RAILS = (
    ('C74', 'IO', '#106c61'), ('C71', 'CORE', '#214f84'),
    ('C81', 'SERDES', '#744693'), ('C79', 'RX', '#a04a24'),
    ('C80', 'TX near T10', '#285b92'), ('C161', 'TX near T7', '#983857'),
    ('C73', 'AUX', '#647124'), ('C83', 'SERDES AUX', '#8d5212'),
    ('C151', 'U42 supply', '#535864'),
)


def render(board_path, probe_audit):
    probes = probe_audit['probes']['A3']
    board = pcb.LoadBoard(str(board_path))
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline) and outline.OutlineCount() == 1
    boundary = outline.COutline(0)
    svg = Element('svg', {'xmlns':'http://www.w3.org/2000/svg','width':'1040','height':'740',
                          'viewBox':'0 0 1040 740','role':'img','aria-labelledby':'title desc'})
    SubElement(svg, 'title', {'id':'title'}).text = 'A3 underside voltage probe pairs'
    SubElement(svg, 'desc', {'id':'desc'}).text = (
        'The marked capacitor pads are drawn at actual KiCad coordinates in the mirrored bottom view. '
        'Each colored positive pad is paired with its own grey ground pad.')
    SubElement(svg,'style').text = '''
    text{font-family:Segoe UI,Arial,sans-serif;fill:#142b3c}
    .heading{font-size:30px;font-weight:650}
    .note{font-size:14px;fill:#435b70}
    .key{font-size:18px;font-weight:650}
    .coord{font-size:13px;fill:#435b70}
    '''

    def draw(tag, **attrs):
        return SubElement(svg,tag,{key.replace('_','-'):str(value) for key,value in attrs.items()})

    def label(x,y,value,cls,**attrs):
        draw('text',x=x,y=y,**{'class':cls},**attrs).text=value

    def project(point):
        return 115+(130-point[0])*11, 105+(point[1]-70)*11

    def point(raw):
        return pcb.ToMM(raw.x),pcb.ToMM(raw.y)

    draw('rect',width=1040,height=740,rx=12,fill='#f6f9fa')
    label(32,49,'A3 power measurements · underside','heading')
    label(32,76,'Viewed from below. Each colored pad is measured against its paired grey pad.','note')
    coords = (project(point(boundary.CPoint(i))) for i in range(boundary.PointCount()))
    draw('polygon',points=' '.join(f'{x:.2f},{y:.2f}' for x,y in coords),
         fill='#e5eeeb',stroke='#57776a',stroke_width=1.5)
    for footprint in board.GetFootprints():
        if footprint.GetLayer() == pcb.B_Cu:
            x,y=project(point(footprint.GetPosition()))
            draw('circle',cx=f'{x:.2f}',cy=f'{y:.2f}',r=1.7,fill='#a6b9b1')

    label(518,114,'Differential pairs','key')
    label(518,137,'KiCad coordinates in mm, positive pad followed by local GND','note')
    for row,(reference,name,color) in enumerate(RAILS):
        footprint = board.FindFootprintByReference(reference)
        assert footprint.GetLayer()==pcb.B_Cu,reference
        actual = [point(footprint.FindPadByNumber(n).GetPosition()) for n in ('1','2')]
        audit = [probes[f'{reference}.{n}'] for n in (1,2)]
        assert all(max(abs(x-y) for x,y in zip(a,b['xy_mm']))<1e-6 for a,b in zip(actual,audit))
        assert audit[1]['net']=='GND'
        (x1,y1),(x2,y2) = (project(a) for a in actual)
        draw('line',x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=1.8,stroke_opacity=.72)
        draw('circle',cx=x1,cy=y1,r=3.8,fill=color,stroke='#fff',stroke_width=1)
        draw('circle',cx=x2,cy=y2,r=3.5,fill='#596c74',stroke='#fff',stroke_width=1)
        number=row+1
        offsets=((9,-10),(-6,-12),(0,-14),(8,13),(-16,13),(10,10),(-2,-13),(-15,18),(8,-13))
        dx,dy=offsets[row]
        draw('circle',cx=(x1+x2)/2+dx,cy=(y1+y2)/2+dy,r=7.5,fill=color,stroke='#fff',stroke_width=1)
        draw('text',x=(x1+x2)/2+dx,y=(y1+y2)/2+dy+3,text_anchor='middle',
             font_size=9,style='fill:white;font-weight:700').text=str(number)
        ty=169+row*54
        draw('rect',x=518,y=ty-15,width=25,height=23,rx=5,fill=color)
        draw('text',x=530,y=ty+2,text_anchor='middle',font_size=13,
             style='fill:white;font-weight:700').text=str(number)
        label(555,ty+2,f'{reference} · {name}','key')
        positive,ground=', '.join(f'{v:.2f}' for v in actual[0]),', '.join(f'{v:.2f}' for v in actual[1])
        label(555,ty+21,f'.1  ({positive})           .2  ({ground})','coord')
    label(203,694,'Mini PCIe edge','note')
    label(32,721,'Pair each TX reading with TP37. Use C80 and C161 at the same time during load steps.','note')
    return tostring(svg,encoding='unicode')+'\n'


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board',type=Path)
    parser.add_argument('audit',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.write_text(render(args.board,json.loads(args.audit.read_bytes())),encoding='utf-8',newline='\n')
