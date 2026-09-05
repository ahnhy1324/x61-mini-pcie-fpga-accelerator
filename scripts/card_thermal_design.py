"""Small independent thermal inhibit for the existing precision power sequencer.

Call add_to_design(globals()) after card_power_design, before schematic export.
This module does not load/save a live board or change the parent pipeline.
U42/C151 PCB coordinates are seeds; place beside the FPGA thermal observation
area and qualify the actual junction-to-sensor gradient and transient lag.
"""
import json
import re
from pathlib import Path

SENSOR_MPN = 'TMP302ADRLR'
SENSOR_SOURCE = 'https://www.ti.com/lit/gpn/tmp302'
CAP_MPN = 'C0603C123F3GACTU'
CAP_SOURCE = 'https://search.kemet.com/download/specsheet/C0603C123F3GACTU'
RESET_CAP_MPN = 'GRT1555C1H131FA02D'
RESET_CAP_SOURCE = 'https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRT1555C1H131FA02-01A-EN_PDF_CERAMICCAPACITORSMD'
FOOTPRINT_NAME = 'Texas_TMP302_DRL0006A_SOT563'
PIN_NETS = {'1':'GND', '2':'GND', '3':'INPUT_OK',
            '4':'VIN_PROTECTED', '5':'VIN_PROTECTED', '6':'VIN_PROTECTED'}


def footprint(library_root):
    """TI DRL0006A 4223266/F p18 preferred NSMD lands, stock package drawing.

    Six .67 x .30 lands at x +/- .74, y -.5,0,.5; .05 corner radius.
    Stock generic SOT-563 STEP is retained as a package representation.
    """
    text = (Path(library_root)/'footprints/Package_TO_SOT_SMD.pretty/SOT-563.kicad_mod').read_text(encoding='utf-8')
    assert text.count('(size 0.675 0.35)') == 6
    text = text.replace('(footprint "SOT-563"', f'(footprint "{FOOTPRINT_NAME}"', 1)
    text = re.sub(r'\(descr "[^"\n]*"\)',
                  '(descr "TI TMP302 DRL0006A 4223266/F 11/2024; preferred .67x.30 lands, row centres 1.48, pitch .5; stock package STEP")', text, count=1)
    text = text.replace('(property "Value" "SOT-563"', f'(property "Value" "{SENSOR_MPN}"', 1)
    text = text.replace('(at -0.7125 ', '(at -0.74 ').replace('(at 0.7125 ', '(at 0.74 ')
    text = text.replace('(size 0.675 0.35)', '(size 0.67 0.3)')
    text = text.replace('(roundrect_rratio 0.25)', '(roundrect_rratio 0.166666667)')
    return text


def _set_footprint(c, ref, footprint_name):
    c['parts'][ref]['footprint'] = footprint_name
    for page in c['pages'].values():
        for i, symbol in enumerate(page['body']):
            if symbol.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in symbol:
                page['body'][i] = re.sub(r'(\(property "Footprint" )"[^"]*"',
                                        lambda m: m[1]+json.dumps(footprint_name), symbol, count=1)


def _connect_reset_capacitor(c):
    """Connect formerly-NC U8.4 to a local C152, remove the actual NC marker.

    Route right from CT before descending, avoiding the existing U8 GND stub
    below the IC. The extra local net is part of the real schematic and BOM.
    """
    assert c['parts']['U8']['pins'].get('4') is None
    ins = c['instances']['U8',1]; pg = ins['page']
    body = c['pages'][pg]['body']; normalized=[]
    for text in body:
        pos=0
        while pos<len(text):
            while pos<len(text) and text[pos].isspace():pos+=1
            if pos==len(text):break
            item=c['expr'](text,pos);normalized.append(item);pos+=len(item)
    a=tuple(ins['endpoints']['4']); removed=0; kept=[]
    for item in normalized:
        m=re.search(r'^\(no_connect\s+\(at ([\d.-]+) ([\d.-]+)\)',item)
        if m and tuple(map(float,m.groups()))==a:removed+=1
        else:kept.append(item)
    assert removed==1, ('U8.4 NC count',removed,a)
    body[:]=kept
    net='CT_U8_RESET';c['parts']['U8']['pins']['4']=net
    x,y,angle,side=c['parts']['U8']['place']
    c['add'](pg,c['CAP'],'C152',{'1':net,'2':'GND'},289.56,83.82,
             value='130p 50V C0G 1%',fp='Capacitor_SMD:C_0402_1005Metric',
             place=(x+1.9,y+1.9,0,side),autowire=False,
             purpose='U8 CT short release delay: 0.75/1.25/1.75ms specified at130pF; local external CT budget<=140pF, engineering allocation1.9ms')
    cap=c['instances']['C152',1]['endpoints'];b=tuple(cap['1']);g=tuple(cap['2'])
    bend=(b[0],a[1]); ge=(g[0],round(g[1]+5.08,4)); gl=(round(g[0]+5.08,4),ge[1])
    segments=[(a,bend),(bend,b),(g,ge),(ge,gl)]
    for i,(u,v) in enumerate(segments):
        assert u[0]==v[0] or u[1]==v[1]
        body.append(f'(wire (pts (xy {u[0]} {u[1]}) (xy {v[0]} {v[1]})) (stroke (width 0) (type default)) (uuid "{c["uid"]("thermal-CT-wire-"+str(i))}"))')
    for name,p,labelid in [(net,bend,'CT'),('GND',gl,'GND')]:
        body.append(f'(global_label "{name}" (shape input) (at {p[0]} {p[1]} 0) (effects (font (size .85 .85)) (justify left)) (uuid "{c["uid"]("thermal-CT-label-"+labelid)}"))')
    c['parts']['C152'].update(manufacturer='Murata',mpn=RESET_CAP_MPN,
                              datasheet=RESET_CAP_SOURCE,component_height_max_mm=.55)
    for page in c['pages'].values():
        page['body']=[s.replace('CT open: nominal 20 ms reset delay','CT 130pF: nominal 1.25ms; see timing review')
                        .replace('U8 CT open: nominal 20ms after ALL_RAILS_OK; precision monitors on separate sheets.',
                                 'U8 CT130pF: nominal1.25ms after ALL_RAILS_OK; complete PCIe startup unverified.')
                        .replace('U8 CT open: nominal 20ms release delay; PG does not prove rail tolerance.',
                                 'U8 CT130pF: nominal1.25ms after ALL_RAILS_OK; complete PCIe startup unverified.')
                        for s in page['body']]


def add_to_design(c):
    from card_power_design import _value
    for ref in ('U42', 'C151', 'C152'):
        assert ref not in c['parts'], f'{ref} already allocated'
    assert c['parts']['U21']['pins']['18'] == 'INPUT_OK'
    assert c['parts']['C147']['pins'] == {'1':'CT_U21_4', '2':'GND'}
    assert c['parts']['R116']['pins'] == {'1':'VIN_PROTECTED', '2':'INPUT_OK'}
    assert c['parts']['U4']['pins']['1'] == 'INPUT_OK'
    pg = 'power_sequence'
    assert pg in c['pages']
    fp = 'x61:'+FOOTPRINT_NAME
    c['save']('x61.pretty/'+FOOTPRINT_NAME+'.kicad_mod', footprint(c['LIB']))
    symbol = c['box']('TMP302A_THERMAL_INHIBIT', [
        ('1','TRIPSET0','input'), ('2','GND','power_in'),
        ('3','OUT_N','open_collector'), ('4','HYSTSET','input'),
        ('5','VS','power_in'), ('6','TRIPSET1','input')], fp)
    c['add'](pg, symbol, 'U42', dict(PIN_NETS), 83.82, 180.34,
             value=SENSOR_MPN, place=(115.,100.,0.,'B'),
             purpose='Local thermal inhibit: nominal 60C trip / 50C automatic release; INPUT_OK wired-AND; FPGA junction offset/lag must be qualified')
    c['add'](pg, c['CAP'], 'C151', {'1':'VIN_PROTECTED','2':'GND'}, 157.48, 187.96,
             value='100n 10V X7R', fp='Capacitor_SMD:C_0402_1005Metric',
             place=(116.8,100.,90.,'B'), purpose='U42 VS5/GND2 local bypass, shared unswitched sequencer supply')
    c['parts']['U42'].update(manufacturer='Texas Instruments', mpn=SENSOR_MPN,
                             datasheet=SENSOR_SOURCE, component_height_max_mm=.60)
    # TI permits larger pull-ups than 10k, but requires <=100k. A nominal
    # 100k/1% part exceeds that at its positive tolerance. 91k leaves TCR margin.
    _value(c, 'R116', '91k 1%', 'INPUT_OK shared UV/thermal pull-up; maximum assembled resistance 100kohm including tolerance/TCR')
    # Mask the sensor startup interval using the existing input comparator's
    # delay. This delay does not restart on a temperature-only fault release.
    _value(c, 'C147', '12n 25V C0G 1%', 'Input power qualification: calculated 38.337..67.116ms over C0G tolerance and 0..85C; TMP302 datasheet35ms startup design basis, complete PCIe coldboot unverified')
    _set_footprint(c, 'C147', 'Capacitor_SMD:C_0603_1608Metric')
    c['parts']['C147'].update(manufacturer='KEMET', mpn=CAP_MPN,
                              datasheet=CAP_SOURCE, component_height_max_mm=.87)
    _connect_reset_capacitor(c)
    c['note'](pg, 'U42: local 60C inhibit, nominal 50C auto-restart. INPUT_OK also reports input undervoltage.', 20, 251.46, 1.1)
    c['note'](pg, 'C147=12n C0G1%: input qualification >38ms; U8 CT130pF. Complete PCIe startup remains unverified.', 20, 261.62, 1.1)
    return {'added_parts':3, 'added_refs':['U42','C151','C152'], 'modified_refs':['R116','C147','U8'],
            'sensor_pin_nets':dict(PIN_NETS), 'trip_nominal_c':60, 'hysteresis_typical_c':10,
            'automatic_restart':True, 'sensor_startup_design_basis_ms':35,
            'remaining':'Local sensor is not a calibrated FPGA junction measurement; placement, overshoot, hot-start and PCIe startup timing require qualification.'}
