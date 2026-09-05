"""Kingbright APT1608LSECK/J3-PRV recommended lands for the A3 status LEDs.

Preserve stock KiCad silk, cathode mark, courtyard and package 3D binding;
only the two copper/paste/mask pads are adapted to Kingbright V6A page 1.
No live board is loaded or saved by this helper.
"""
import json
import re
from pathlib import Path

NAME='LED_Kingbright_APT1608LSECK_J3-PRV'
MPN='APT1608LSECK/J3-PRV'
SOURCE='https://www.kingbrightusa.com/images/catalog/SPEC/APT1608LSECK-J3-PRV.pdf'


def footprint(library_root):
    text=(Path(library_root)/'footprints/LED_SMD.pretty/LED_0603_1608Metric.kicad_mod').read_text(encoding='utf-8')
    text=text.replace('(footprint "LED_0603_1608Metric"',f'(footprint "{NAME}"',1)
    text=re.sub(r'\(descr "[^"\n]*"\)',
                '(descr "Kingbright APT1608LSECK/J3-PRV V6A p1 recommended lands: 0.8x0.8, gap0.85; 1=K/2=A; body max0.85mm. Stock KiCad package model, not vendor CAD.")',text,count=1)
    text=text.replace('(property "Value" "LED_0603_1608Metric"',f'(property "Value" "{MPN}"',1)
    assert text.count('(size 0.875 0.95)')==2
    text=text.replace('(at -0.7875 0)','(at -0.825 0)').replace('(at 0.7875 0)','(at 0.825 0)')
    text=text.replace('(size 0.875 0.95)','(size 0.8 0.8)')
    text=text.replace('smd roundrect','smd rect')
    text=re.sub(r'\n\s*\(roundrect_rratio [^)]*\)','',text)
    return text


def add_to_design(c):
    fp='x61:'+NAME
    c['save']('x61.pretty/'+NAME+'.kicad_mod',footprint(c['LIB']))
    for ref in ('D1','D2','D3'):
        q=c['parts'][ref]
        q.update(footprint=fp,manufacturer='Kingbright',mpn=MPN,
                 datasheet=SOURCE,component_height_max_mm=.85)
        for page in c['pages'].values():
            for i,text in enumerate(page['body']):
                if text.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in text:
                    page['body'][i]=re.sub(r'(\(property "Footprint" )"[^"]*"',
                        lambda m:m[1]+json.dumps(fp),text,count=1)

