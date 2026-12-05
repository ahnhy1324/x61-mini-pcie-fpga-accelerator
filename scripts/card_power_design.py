"""Precision FPGA rail supervision, sequenced enables, and auditable DC limits.

Call add_to_design(globals()) after schematic_layout_a2.rework() and source edits.
No pcbnew dependency: custom footprints use the caller's guarded save function.
Only U20-U22, R100-R122, C140-C150, TP35-TP38 are allocated here.
Run this file with ordinary Python for the independent tolerance calculation.
"""
import json
import re

SOURCES = {
    'supervisor': 'https://www.ti.com/lit/ds/symlink/tps386000.pdf',
    'reset': 'https://www.ti.com/lit/ds/symlink/tps3808.pdf',
    'gate': 'https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf',
    'buck': 'https://www.ti.com/lit/ds/symlink/tps62825a.pdf',
    'fpga': 'https://www.latticesemi.com/view_document?document_id=50461',
    'bead': 'https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf',
}

# 0.1% resistors, <=25 ppm/K, evaluated local resistor temperature 0..85 C.
# This is not an allowed board ambient: the selected commercial FPGA's
# recommended junction ceiling is 85 C, and self-heating needs separate margin.
# worst independent resistor error = 0.1% + 60 K * 25 ppm/K = 0.25%.
RESISTOR_TOTAL_ERROR = 0.0025
# CORE/IO use per-position initial/TCR errors below. AUX uses its separately
# adopted 65K plus manufacturer solder-heat bounds; INPUT does likewise below.
CORE_IO_TEMPERATURE_DELTA_K = 65
CORE_IO_REGULATOR_REFS = {'CORE': ('R9', 'R10'), 'IO': ('R6', 'R7')}
CORE_IO_MONITOR_REFS = {
    'IO_1V8': ('R100', 'R101'), 'CORE_1V1': ('R102', 'R103'),
    'SERDES_1V1': ('R104', 'R105'), 'RX_1V1': ('R108', 'R109'),
    'TX_1V1': ('R110', 'R111'),
}
CORE_IO_BOTTOM_REFS = ('R7', 'R10', 'R101', 'R103', 'R105', 'R109', 'R111')
CORE_IO_MONITOR_TOP_OHMS = {'R100': 33600, **dict.fromkeys(('R102', 'R104', 'R108', 'R110'), 16700)}
# RN73R post-solder heat qualification limit, applied independently to each part.
CORE_IO_MONITOR_TOP_SOLDER_ERRORS = {ref: .0005 + .05/ohms
                                    for ref, ohms in CORE_IO_MONITOR_TOP_OHMS.items()}
CORE_IO_RESISTOR_ERRORS = {
    **{ref: .001 + 65*25e-6 for pair in
       (*CORE_IO_REGULATOR_REFS.values(), *CORE_IO_MONITOR_REFS.values()) for ref in pair},
    'R9': .001 + 65*10e-6,
    **{ref: .0001 + 65*5e-6 for ref in CORE_IO_BOTTOM_REFS},
}
AUX_REGULATOR_REFS = {'AUX': ('R11', 'R12')}
AUX_MONITOR_REFS = {'AUX_2V5': ('R106', 'R107'), 'SERDES_2V5': ('R112', 'R113')}
AUX_RESISTOR_INITIAL_TCR_ERRORS = {
    'R11': .001 + 65*25e-6,
    'R12': .0005 + 65*10e-6,
    **{ref: .0001 + 65*5e-6 for ref in ('R106', 'R112')},
    **{ref: .001 + 65*25e-6 for ref in ('R107', 'R113')},
}
# Independent qualification-test drift bounds, not a lifetime certification.
# KOA RN73R table header includes +0.05ohm; Panasonic ERA2V is percent only.
# Old YAGEO R12's ±(0.5%+0.05ohm) is NOT the adopted Panasonic ±0.1%.
AUX_RESISTOR_SOLDER_ERRORS = {
    'R11': .0005 + .05/12900,
    'R12': .001,
    **{ref: .0005 for ref in ('R106', 'R112')},
    **{ref: .0005 + .05/1980 for ref in ('R107', 'R113')},
}
AUX_RESISTOR_ERRORS = {ref: error + AUX_RESISTOR_SOLDER_ERRORS[ref]
                       for ref,error in AUX_RESISTOR_INITIAL_TCR_ERRORS.items()}
INPUT_MONITOR_REFS = {'VIN_PROTECTED': ('R114', 'R115')}
INPUT_RESISTOR_INITIAL_TCR_ERRORS = {
    'R114': .001 + 65*25e-6,
    'R115': .0001 + 65*5e-6,
}
# Actual selected YAGEO RT and Stackpole RNCF solder-heat limits differ.
# Qualification-test drift is an additive design screen, not lifetime proof.
INPUT_RESISTOR_SOLDER_ERRORS = {'R114': .005 + .05/57600, 'R115': .0005}
INPUT_RESISTOR_ERRORS = {ref: error + INPUT_RESISTOR_SOLDER_ERRORS[ref]
                         for ref,error in INPUT_RESISTOR_INITIAL_TCR_ERRORS.items()}
RAILS = {
    'IO_1V8': dict(top=33600, minimum=1.710, maximum=1.890, regulator='IO'),
    'CORE_1V1': dict(top=16700, minimum=1.045, maximum=1.155, regulator='CORE'),
    'SERDES_1V1': dict(top=16700, minimum=1.045, maximum=1.155, regulator='CORE', bead_current=0.100),
    'AUX_2V5': dict(top=10000, bottom=1980, minimum=2.375, maximum=2.625, regulator='AUX', bead_current=0.080),
    'RX_1V1': dict(top=16700, minimum=1.045, maximum=1.155, regulator='CORE', bead_current=0.030),
    'TX_1V1': dict(top=16700, minimum=1.045, maximum=1.155, regulator='CORE', bead_current=0.060),
    'SERDES_2V5': dict(top=10000, bottom=1980, minimum=2.375, maximum=2.625, regulator='AUX', bead_current=0.040),
    'VIN_PROTECTED': dict(top=57600, minimum=2.400, maximum=3.600),
}
REGULATORS = {
    'CORE': dict(top=8870, bottom=10000, ripple_peak=0.004),
    'IO': dict(top=20800, bottom=10000, ripple_peak=0.008),
    'AUX': dict(top=12900, bottom=3920, ripple_peak=0.008),
}

# Exact catalog parts, checked against the manufacturer PDFs listed here.
# Package models remain nominal 0402; these are actual procurement height limits.
AUX_COMPONENTS = {
    'R11': dict(value='12.9k 0.1% 25ppm', manufacturer='KOA Speer', mpn='RN73R1ETTP1292B25',
        component_height_max_mm=.40, datasheet='https://www.koaspeer.com/pdfs/RN73R.pdf'),
    'R12': dict(value='3.92k 0.05% 10ppm', manufacturer='Panasonic Industry', mpn='ERA2VRW3921X',
        component_height_max_mm=.40, datasheet='https://industry.panasonic.eu/storage/imported/industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/RDM0000C331.pdf'),
    **{ref: dict(value='10k 0.01% 5ppm', manufacturer='Stackpole Electronics', mpn='RNCF0402TKY10K0',
        component_height_max_mm=.35, datasheet='https://stackpole-europe.com/specs/SEI-RNCF.pdf')
        for ref in ('R106', 'R112')},
    **{ref: dict(value='1.98k 0.1% 25ppm', manufacturer='KOA Speer', mpn='RN73R1ETTP1981B25',
        component_height_max_mm=.40, datasheet='https://www.koaspeer.com/pdfs/RN73R.pdf')
        for ref in ('R107', 'R113')},
    'C15': dict(value='3.3n 50V C0G 2%', manufacturer='Murata', mpn='GRM1555C1H332GE01D',
        component_height_max_mm=.55, datasheet='https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM1555C1H332GE01-01A-EN_PDF_CERAMICCAPACITORSMD'),
}
INPUT_COMPONENTS = {
    'R114': dict(value='57.6k 0.1% 25ppm', manufacturer='YAGEO', mpn='RT0402BRD0757K6L',
        component_height_max_mm=.35, datasheet='https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L'),
    'R115': dict(value='10k 0.01% 5ppm', manufacturer='Stackpole Electronics', mpn='RNCF0402TKY10K0',
        component_height_max_mm=.35, datasheet='https://stackpole-europe.com/specs/SEI-RNCF.pdf'),
}
CORE_IO_COMPONENTS = {
    'R9': dict(value='8.87k 0.1% 10ppm', manufacturer='TE Connectivity / Holsworthy',
        mpn='RN73C1E8K87BTDF', component_height_max_mm=.35,
        datasheet='https://www.mouser.com/datasheet/3/2640/1/ENG_DS_1773270_P1.pdf'),
    **{ref: dict(value='10k 0.01% 5ppm', manufacturer='Stackpole Electronics',
        mpn='RNCF0402TKY10K0', component_height_max_mm=.35,
        datasheet='https://stackpole-europe.com/specs/SEI-RNCF.pdf')
        for ref in CORE_IO_BOTTOM_REFS},
    **{ref: dict(value='33.6k 0.1% 25ppm' if ohms == 33600 else '16.7k 0.1% 25ppm',
                 manufacturer='KOA Speer', mpn=f'RN73R1ETTP{ohms // 100:03d}2B25',
                 component_height_max_mm=.40, datasheet='https://www.koaspeer.com/pdfs/RN73R.pdf')
       for ref, ohms in CORE_IO_MONITOR_TOP_OHMS.items()},
}
POWER_BEAD = dict(value='BLM18SG121TN1D', manufacturer='Murata', mpn='BLM18SG121TN1D',
                  component_height_max_mm=.65, datasheet=SOURCES['bead'],
                  purpose='120 ohm at 100 MHz; DCR max 25 mOhm initial, 35 mOhm after qualification at room temperature')

def threshold_limits(top, bottom=10000, top_error=RESISTOR_TOTAL_ERROR, bottom_error=RESISTOR_TOTAL_ERROR):
    """Include VIT 396..404mV, max 10mV hysteresis, +/-25nA bias."""
    ratio_lo = top*(1-top_error)/(bottom*(1+bottom_error))
    ratio_hi = top*(1+top_error)/(bottom*(1-bottom_error))
    bias = 25e-9*top*(1+top_error)
    return dict(nominal_fall=.400*(1+top/bottom),
                minimum_fall=.396*(1+ratio_lo)-bias,
                maximum_fall=.404*(1+ratio_hi)+bias,
                maximum_release=.414*(1+ratio_hi)+bias)

def regulator_limits(top, bottom, ripple_peak, top_error=RESISTOR_TOTAL_ERROR, bottom_error=RESISTOR_TOTAL_ERROR):
    """PWM DC accuracy 594..606mV plus conservative +/-50nA FB bias."""
    bias = 50e-9*top*(1+top_error)
    return dict(nominal=.600*(1+top/bottom),
                minimum_dc=.594*(1+top*(1-top_error)/(bottom*(1+bottom_error)))-bias,
                maximum_dc=.606*(1+top*(1+top_error)/(bottom*(1-bottom_error)))+bias,
                allowed_ripple_peak=ripple_peak)

def design_limits():
    def errors(pair, table=CORE_IO_RESISTOR_ERRORS):
        return dict(top_error=table[pair[0]], bottom_error=table[pair[1]])
    regs={name:regulator_limits(**value, **(errors(CORE_IO_REGULATOR_REFS[name])
            if name in CORE_IO_REGULATOR_REFS else errors(AUX_REGULATOR_REFS[name], AUX_RESISTOR_ERRORS)))
          for name,value in REGULATORS.items()}
    rows={}
    for net,v in RAILS.items():
        row=threshold_limits(v['top'], v.get('bottom', 10000),
            **(errors(CORE_IO_MONITOR_REFS[net]) if net in CORE_IO_MONITOR_REFS else
               errors(AUX_MONITOR_REFS[net], AUX_RESISTOR_ERRORS) if net in AUX_MONITOR_REFS else
               errors(INPUT_MONITOR_REFS[net], INPUT_RESISTOR_ERRORS) if net in INPUT_MONITOR_REFS else {}))
        row['recommended_minimum']=v['minimum']
        row['trip_margin_above_minimum']=row['minimum_fall']-v['minimum']
        if 'regulator' in v:
            r=regs[v['regulator']]
            # DCR 25mOhm max at catalog condition; 25% extra design allowance
            # for temperature + PCB route DC drop (not a manufacturer guarantee).
            drop=v.get('bead_current',0)*.025*1.25
            row['allocated_post_bead_drop']=drop
            row['minimum_operating_valley']=r['minimum_dc']-r['allowed_ripple_peak']-drop
            row['maximum_operating_peak']=r['maximum_dc']+r['allowed_ripple_peak']
            row['release_headroom']=row['minimum_operating_valley']-row['maximum_release']
            row['release_headroom_scope']='Remaining allowance for common/source copper and ground offset; not a completed routed-rail measurement.'
            row['overvoltage_headroom']=v['maximum']-row['maximum_operating_peak']
        rows[net]=row
    # These are explicit design envelope checks, not a simulator of PSM ripple.
    assert all(r['trip_margin_above_minimum']>0 for r in rows.values())
    assert all(r.get('release_headroom',1)>0 for r in rows.values())
    assert all(r.get('overvoltage_headroom',1)>0 for r in rows.values())
    return dict(resistor_total_error=RESISTOR_TOTAL_ERROR, regulators=regs, rails=rows,
                core_io_resistor_errors=CORE_IO_RESISTOR_ERRORS,
                core_io_temperature_delta_K=CORE_IO_TEMPERATURE_DELTA_K,
                aux_resistor_errors=AUX_RESISTOR_ERRORS,
                aux_initial_TCR65K_errors=AUX_RESISTOR_INITIAL_TCR_ERRORS,
                aux_manufacturer_solder_heat_errors=AUX_RESISTOR_SOLDER_ERRORS,
                aux_error_scope='Adopted 65K initial/TCR plus separate manufacturer solder-heat bounds; lifetime, board strain, package return and routed copper remain separate.',
                input_resistor_errors=INPUT_RESISTOR_ERRORS,
                input_initial_TCR65K_errors=INPUT_RESISTOR_INITIAL_TCR_ERRORS,
                input_manufacturer_solder_heat_errors=INPUT_RESISTOR_SOLDER_ERRORS,
                input_error_scope='Selected R114 YAGEO RT and R115 Stackpole RNCF initial/65K/solder-heat bounds; no nominal divider change and no lifetime or transient guarantee.',
                dynamic_limit='Supervisor delay and abrupt shorts are not bounded by these DC calculations; ripple allocations must be met by layout/load profile.')

def _retarget_terminal(c, ref, pin, net):
    """Detach one readable-sheet leaf branch, then add a short labeled stub.

    Stop at the first junction, existing label, or other component pin. Never
    rename an entire shared PG net (which would tie old PG into precision OK).
    """
    pin=str(pin); ins=c['instances'][ref,1]; pg=ins['page']; body=c['pages'][pg]['body']
    # The readable renderer may join several wire S-expressions in one item.
    # Normalize with the generator's quote-aware parser before graph inspection.
    split=[]
    for s in body:
        pos=0
        while pos<len(s):
            while pos<len(s) and s[pos].isspace(): pos+=1
            if pos==len(s): break
            if s[pos]!='(': raise ValueError(f'Unexpected schematic body text: {s[pos:pos+40]}')
            item=c['expr'](s,pos); split.append(item); pos+=len(item)
    body[:]=split
    start=tuple(ins['endpoints'][pin]); graph={}; segments={}; labels={}
    for i,s in enumerate(body):
        if s.lstrip().startswith('(wire '):
            xy=[tuple(map(float,p)) for p in re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',s)]
            if len(xy)!=2: raise ValueError('Unexpected non-simple schematic wire')
            segments[i]=xy
            for a,b in (xy,xy[::-1]): graph.setdefault(a,[]).append((b,i))
        elif s.lstrip().startswith(('(global_label ','(label ')):
            m=re.search(r'\(at ([\d.-]+) ([\d.-]+)',s)
            if m: labels.setdefault(tuple(map(float,m.groups())),[]).append(i)
    others={tuple(p) for (r,u),v in c['instances'].items() if v['page']==pg
            for n,p in v['endpoints'].items() if (r,u,n)!=(ref,1,pin)}
    current=start; remove=set(); first=None
    for _ in range(12):
        options=[(point,i) for point,i in graph.get(current,[]) if i not in remove]
        if current!=start and (current in labels or current in others or len(options)!=1):
            if current in labels and not options: remove.update(labels[current])
            break
        if len(options)!=1: raise ValueError(f'Cannot isolate {ref}.{pin} leaf at {current}: {options}')
        nxt,i=options[0]; remove.add(i)
        if first is None: first=nxt
        current=nxt
    else: raise ValueError(f'Long/cyclic branch at {ref}.{pin}')
    if first is None: raise ValueError(f'Missing wire at {ref}.{pin}')
    dx,dy=first[0]-start[0],first[1]-start[1]
    dx=7.62 if dx>0 else -7.62 if dx<0 else 0
    dy=7.62 if dy>0 else -7.62 if dy<0 else 0
    end=(round(start[0]+dx,4),round(start[1]+dy,4))
    bend=None
    if ref in ('U3','U4','U5') and pin=='1':
        # The former tied-enable branch shares a row with the input-cap value.
        # Keep the same endpoint/net, but drop the replacement label below it.
        bend=end
        end=(end[0],round(end[1]+7.62,4))
    # Remove dots made obsolete where a detached EN branch met the old rail.
    affected={p for i in remove if i in segments for p in segments[i]}
    for i,s in enumerate(body):
        if s.lstrip().startswith('(junction '):
            m=re.search(r'\(at ([\d.-]+) ([\d.-]+)',s)
            point=tuple(map(float,m.groups())) if m else None
            if point in affected and point not in others:
                remaining=sum(wi not in remove for _,wi in graph.get(point,[]))
                if remaining<3: remove.add(i)
    uid=c['uid']; body[:]=[s for i,s in enumerate(body) if i not in remove]
    first_end=bend if bend is not None else end
    body.append(f'(wire (pts (xy {start[0]} {start[1]}) (xy {first_end[0]} {first_end[1]})) (stroke (width 0) (type default)) (uuid "{uid("power-newwire-"+ref+pin)}"))')
    if bend is not None:
        body.append(f'(wire (pts (xy {bend[0]} {bend[1]}) (xy {end[0]} {end[1]})) (stroke (width 0) (type default)) (uuid "{uid("power-newwire-bend-"+ref+pin)}"))')
    angle=0 if dx>0 else 180 if dx<0 else 270 if dy>0 else 90
    align='right' if angle in (180,270) else 'left'
    body.append(f'(global_label "{net}" (shape input) (at {end[0]} {end[1]} {angle}) (effects (font (size .85 .85)) (justify {align})) (uuid "{uid("power-newlabel-"+ref+pin)}"))')
    c['parts'][ref]['pins'][pin]=net

def _value(c,ref,value,purpose=None):
    q=c['parts'][ref]; q['value']=value
    if purpose: q['purpose']=purpose
    for page in c['pages'].values():
        for i,s in enumerate(page['body']):
            if s.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in s:
                page['body'][i]=re.sub(r'(\(property "Value" )"[^"]*"',lambda m:m[1]+json.dumps(value),s,count=1)

def dmq_footprint():
    """TI DMQ0006A drawing4222645/E pp33-34: asymmetric SMD lands.

    Copper extends 0.05mm under mask on each side of the specified opening;
    mask/paste = 0.6x0.25 left, 1.0x0.20 right. Stencil example 0.125mm.
    This is not the symmetric TLV702/DRY footprint in the stock WSON library.
    """
    body=['(footprint "Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
          '(descr "TI DMQ0006A 4222645/E 09/2023; preferred solder-mask-defined asymmetric lands; 0.125mm stencil")',
          '(attr smd)',
          '(property "Reference" "REF**" (at 0 -1.5 0) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .1))))',
          '(property "Value" "TPS62825ADMQ" (at 0 1.5 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .1))))',
          '(fp_rect (start -.75 -.75) (end .75 .75) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
          '(fp_rect (start -1.25 -1) (end 1.25 1) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
          '(fp_line (start -.75 -.45) (end -.45 -.75) (stroke (width .1) (type default)) (layer "F.Fab"))',
          '(fp_line (start -.75 -.9) (end .75 -.9) (stroke (width .1) (type default)) (layer "F.SilkS"))',
          '(fp_line (start -.75 .9) (end .75 .9) (stroke (width .1) (type default)) (layer "F.SilkS"))']
    for n,x,y,w,h in [(1,-.65,-.5,.7,.35),(2,-.65,0,.7,.35),(3,-.65,.5,.7,.35),
                       (4,.45,.5,1.1,.3),(5,.45,0,1.1,.3),(6,.45,-.5,1.1,.3)]:
        body.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio {0.05/min(w,h):.8f}) (solder_mask_margin -.05) (solder_paste_margin -.05))')
    body.append(')')
    return '\n'.join(body)+'\n'

def rgp_footprint():
    """TPS386000 RGP drawing 4207608-2/L, EP2.15 (not RGP0020D EP2.7).

    Rotate TI's drawing convention to KiCad pin1 at upper-left on the left row.
    Cu leads 1.0x0.28; stencil openings 0.95x0.23 and 4x0.9 EP apertures.
    The EP is grounded; optional unfilled thermal vias are not embedded in paste.
    """
    body=['(footprint "Texas_TPS386000_RGP20_4x4mm_EP2.15mm" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
          '(descr "TPS386000 RGP 4207608-2/L 07/11; 4x4 body; EP 2.15; 70 percent paste; no substituted EP2.7")',
          '(attr smd)',
          '(property "Reference" "REF**" (at 0 -3 0) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .1))))',
          '(property "Value" "TPS386000RGPR" (at 0 3 0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .1))))',
          '(fp_poly (pts (xy -2 -1.5) (xy -1.5 -2) (xy 2 -2) (xy 2 2) (xy -2 2) (xy -2 -1.5)) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
          '(fp_rect (start -2.65 -2.65) (end 2.65 2.65) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
          '(fp_line (start -2.15 -1.45) (end -2.15 -2.15) (stroke (width .12) (type default)) (layer "F.SilkS"))',
          '(fp_line (start -2.15 -2.15) (end -1.45 -2.15) (stroke (width .12) (type default)) (layer "F.SilkS"))']
    pads=[]
    for i in range(5):
        offset=-1+i*.5
        pads += [(1+i,-1.9,offset,1,.28), (6+i,offset,1.9,.28,1),
                 (11+i,1.9,-offset,1,.28), (16+i,-offset,-1.9,.28,1)]
    for n,x,y,w,h in sorted(pads):
        body.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .25) (solder_mask_margin .07) (solder_paste_margin -.025))')
    body.append('(pad "21" smd rect (at 0 0) (size 2.15 2.15) (layers "F.Cu" "F.Mask") (solder_mask_margin .05))')
    for x in [-.6,.6]:
        for y in [-.6,.6]:
            body.append(f'(pad "" smd rect (at {x} {y}) (size .9 .9) (layers "F.Paste"))')
    body.append(')')
    return '\n'.join(body)+'\n'

def _forced_pwm_bucks(c):
    """Convert all old 8-pin TPS62822 symbols/footprints to 6-pin TPS62825A.

    Retain the schematic endpoint positions of equivalent functions. Physical
    board pad positions and numbers deliberately change to the real DMQ part.
    """
    oldkey=c['BUCK']; newkey='x61_hw:TPS62825ADMQ'; newfp='x61:Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm'
    mapping={'1':'1','2':'3','3':'4','6':'5','7':'6','8':'2'}
    s=c['symbols'][oldkey]
    for m in list(re.finditer(r'\(pin \w+ \w+',s))[::-1]:
        p=c['expr'](s,m.start()); old=re.search(r'\(number "([^"]+)"',p)[1]
        if old not in mapping: new=''
        else:
            new=p.replace(f'(number "{old}"',f'(number "{mapping[old]}"')
            if old=='3': new=new.replace('(name "AGND"','(name "GND"')
        s=s[:m.start()]+new+s[m.start()+len(p):]
    s=s.replace('TPS62822DLCR','TPS62825ADMQ').replace(c['BUCK_FP'],newfp)
    c['symbols'][newkey]=s
    for ref in ['U3','U4','U5']:
        ins=c['instances'][ref,1]; body=c['pages'][ins['page']]['body']; oldend=dict(ins['endpoints'])
        # Old PGND5 duplicates AGND3. Remove its old ground leaf completely.
        _retarget_terminal(c,ref,'5','REMOVED_BUCK_PIN')
        body.pop(); body.pop()
        x,y=oldend['4']
        body[:]=[v for v in body if not (v.lstrip().startswith('(no_connect ') and
                    re.search(r'\(at '+re.escape(str(x))+r' '+re.escape(str(y))+r'\)',v))]
        for i,v in enumerate(body):
            if v.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in v:
                v=v.replace(f'(lib_id "{oldkey}"',f'(lib_id "{newkey}"')
                v=re.sub(r'(\(property "Value" )"[^"]*"',lambda m:m[1]+'"TPS62825ADMQ"',v,count=1)
                v=re.sub(r'(\(property "Footprint" )"[^"]*"',lambda m:m[1]+json.dumps(newfp),v,count=1)
                for m in list(re.finditer(r'\(pin "([^\"]+)"',v))[::-1]:
                    p=c['expr'](v,m.start()); old=m[1]
                    new=p.replace(f'(pin "{old}"',f'(pin "{mapping[old]}"',1) if old in mapping else ''
                    v=v[:m.start()]+new+v[m.start()+len(p):]
                body[i]=v
        q=c['parts'][ref]
        q['pins']={mapping[n]:v for n,v in q['pins'].items() if n in mapping}
        q['value']='TPS62825ADMQ'; q['footprint']=newfp
        q['purpose']='2A forced-PWM buck; never substitutes a PSM-only TPS62825/TPS62822'
        ins['key']=newkey; ins['endpoints']={mapping[n]:xy for n,xy in oldend.items() if n in mapping}
        c['pages'][ins['page']]['libs'].add(newkey)
    c['pages']['power']['libs'].discard(oldkey)
    c['save']('x61.pretty/Texas_DMQ0006A_VSON-HR-6_1.5x1.5mm.kicad_mod',dmq_footprint())

def add_to_design(c):
    design_limits()
    add,box,page,note=(c[k] for k in ('add','box','page','note'))
    fp='x61:Texas_TPS386000_RGP20_4x4mm_EP2.15mm'
    c['save']('x61.pretty/Texas_TPS386000_RGP20_4x4mm_EP2.15mm.kicad_mod',rgp_footprint())
    pins=[('1','MR_N','input'),('2','CT4','passive'),('3','CT3','passive'),('4','CT2','passive'),
          ('5','CT1','passive'),('6','SENSE4H','input'),('7','SENSE4L','input'),('8','SENSE3','input'),
          ('9','SENSE2','input'),('10','SENSE1','input'),('11','NC_GND_RECOMMENDED','passive'),
          ('12','GND','power_in'),('13','VREF_UNUSED','output'),('14','VDD','power_in'),
          ('15','RESET1_N','open_collector'),('16','RESET2_N','open_collector'),
          ('17','RESET3_N','open_collector'),('18','RESET4_N','open_collector'),
          ('19','WDO_UNUSED','open_collector'),('20','WDI_UNUSED','input'),('21','EP','power_in')]
    sup=box('TPS386000RGPR',pins,fp)
    gate=box('SN74HCS08PWR',[(str(n),name,typ) for n,name,typ in [
        (1,'1A','input'),(2,'1B','input'),(3,'1Y','output'),(4,'2A','input'),(5,'2B','input'),(6,'2Y','output'),
        (7,'GND','power_in'),(8,'3Y','output'),(9,'3A','input'),(10,'3B','input'),
        (11,'4Y_UNUSED','output'),(12,'4A','input'),(13,'4B','input'),(14,'VCC','power_in')]],
        'Package_SO:TSSOP-14_4.4x5mm_P0.65mm')
    rfp='Resistor_SMD:R_0402_1005Metric'; cfp='Capacitor_SMD:C_0402_1005Metric'
    channels=[
        ('U20','power_sense_main',['IO_1V8','CORE_1V1','SERDES_1V1','AUX_2V5'],['IO_OK','CORE_GROUP_OK','CORE_GROUP_OK','AUX_GROUP_OK'],(105,100,0,'B')),
        ('U21','power_sense_analog',['RX_1V1','TX_1V1','SERDES_2V5','VIN_PROTECTED'],['CORE_GROUP_OK','CORE_GROUP_OK','AUX_GROUP_OK','INPUT_OK'],(124,103,0,'B'))]
    for gi,(ref,name,nets,outs,place) in enumerate(channels):
        pg=page(name,'Core and IO rail monitors' if gi==0 else 'Analog and input rail monitors')
        note(pg,'0.4 V comparators; AUX bottoms 1.98k, others 10k; sense at FPGA-side copper',20,17,1.6)
        note(pg,'Four CORE outputs and two AUX outputs share only their own open-drain stage net.',20,25,1)
        wires={'1':'VIN_PROTECTED','6':'GND','11':'GND','12':'GND','14':'VIN_PROTECTED','20':'GND','21':'GND'}
        for j,net in enumerate(nets):
            idx=gi*4+j; sense='SENSE_'+net; ct=f'CT_{ref}_{j+1}'
            wires[str(10-j if j<3 else 7)]=sense
            wires[str(5-j)]=ct; wires[str(15+j)]=outs[j]
            x=215.9+(j%2)*88.9; y=53.34+(j//2)*91.44
            top=RAILS[net]['top']; topval=f'{top/1000:g}k 0.1% 25ppm'
            add(pg,c['RES'],'R'+str(100+idx*2),{'1':net,'2':sense},x,y,value=topval,fp=rfp,
                place=(102+(idx%4)*2.4,105+(idx//4)*2.2,0,'B'),purpose=f'{net} precision UV divider top')
            if net=='VIN_PROTECTED':
                c['parts']['R114'].update(INPUT_COMPONENTS['R114'])
            bottomval=f"{RAILS[net].get('bottom', 10000)/1000:g}k 0.1% 25ppm"
            add(pg,c['RES'],'R'+str(101+idx*2),{'1':sense,'2':'GND'},x,y+35.56,value=bottomval,fp=rfp,
                place=(102+(idx%4)*2.4,106.1+(idx//4)*2.2,0,'B'),purpose=f'{net} precision UV divider bottom')
            note(pg,net,x-22.86,y-13.97,1.1)
            add(pg,c['CAP'],'C'+str(140+idx),{'1':ct,'2':'GND'},50.8+j*88.9,228.6,value='1n C0G 5%',fp=cfp,
                place=(115+(idx%4)*2.1,106+(idx//4)*2.1,0,'B'),purpose='Independent stage requalification delay, nominal 4.126ms')
        add(pg,sup,ref,wires,83.82,45.72,place=place,purpose='Independent precision comparators; WDI grounded and WDO unused, no FPGA firmware')
        add(pg,c['CAP'],'C'+str(148+gi),{'1':'VIN_PROTECTED','2':'GND'},50.8,172.72,value='100n 10V X7R',fp=cfp,
            place=(place[0],place[1]-3,0,'B'),purpose=f'{ref} local bypass')
        note(pg,'SENSE4H and WDI grounded. NC11 grounded per TI. VREF and WDO intentionally open.',20,271.78,1)
    pg=page('power_sequence','Power sequence and fault reset')
    note(pg,'INPUT_OK -> IO; INPUT_OK & IO_OK -> CORE; CORE_EN & CORE_GROUP_OK -> AUX',20,17,1.5)
    note(pg,'AUX_EN & AUX_GROUP_OK -> ALL_RAILS_OK -> U8 MR -> PROGRAM_N release delay',20,25,1.2)
    add(pg,gate,'U22',{'1':'INPUT_OK','2':'IO_OK','3':'CORE_EN','4':'CORE_EN','5':'CORE_GROUP_OK','6':'AUX_EN',
        '7':'GND','8':'ALL_RAILS_OK','9':'AUX_EN','10':'AUX_GROUP_OK','12':'GND','13':'GND','14':'VIN_PROTECTED'},
        83.82,45.72,place=(117,111,0,'B'),purpose='Schmitt AND chain; any upstream invalid condition disables all downstream enables')
    add(pg,c['CAP'],'C150',{'1':'VIN_PROTECTED','2':'GND'},50.8,152.4,value='100n 10V X7R',fp=cfp,
        place=(114,111,0,'B'),purpose='U22 bypass')
    for i,net in enumerate(['INPUT_OK','IO_OK','CORE_GROUP_OK','AUX_GROUP_OK']):
        add(pg,c['RES'],'R'+str(116+i),{'1':'VIN_PROTECTED','2':net},200.66+i*50.8,53.34,
            value='100k 1%',fp=rfp,place=(116+i*2.1,114,0,'B'),purpose='Precision supervisor stage pull-up')
        add(pg,c['TEST'],'TP'+str(35+i),{'1':net},200.66+i*50.8,91.44,fp='TestPoint:TestPoint_Pad_D1.0mm',
            place=(109+i*4,117,0,'B'),purpose='Hardware sequence stage diagnosis')
    for i,net in enumerate(['CORE_EN','AUX_EN','ALL_RAILS_OK']):
        add(pg,c['RES'],'R'+str(120+i),{'1':net,'2':'GND'},200.66+i*63.5,165.1,
            value='100k 1%',fp=rfp,place=(103+i*2.1,114,0,'B'),purpose='Defined disabled state when sequencer loses supply')
    note(pg,'U20/U21/U22 use VIN_PROTECTED, independent of the monitored IO rail. RAW PGs are diagnostics only.',20,215.9,1.1)
    note(pg,'No delay on fault path is intentionally added. CT delays apply only to recovery / turn-on qualification.',20,226.06,1.1)
    note(pg,'U8 retains separate IO sense; VDD moved to VIN_PROTECTED; output remains open-drain at 1.8V domain.',20,236.22,1.1)
    # Actual edits to the existing readable CAD, not just the parts dictionary.
    for ref,pin,new in [('U4',1,'INPUT_OK'),('U3',1,'CORE_EN'),('U5',1,'AUX_EN'),
                        ('U8',3,'ALL_RAILS_OK'),('U8',6,'VIN_PROTECTED'),('C21',1,'VIN_PROTECTED'),
                        ('U10',3,'ALL_RAILS_OK'),('TP5',1,'ALL_RAILS_OK')]:
        _retarget_terminal(c,ref,pin,new)
    for ref,value in [('R6','20.8k 0.1% 25ppm'),('R7','10k 0.1% 25ppm'),
                      ('R9','8.87k 0.1% 25ppm'),('R10','10k 0.1% 25ppm'),
                      ('R11','12.9k 0.1% 25ppm'),('R12','3.92k 0.05% 10ppm')]: _value(c,ref,value)
    # TPS62825A Rev I section 8.2.2.2: Cff = 12us / Rbottom.
    for ref in ['C6','C10']:
        _value(c,ref,'1.2n C0G 5%','Feed-forward: 12us / 10kohm = 1.2nF, TPS62825A feed-forward equation')
    for ref,spec in {**AUX_COMPONENTS, **CORE_IO_COMPONENTS, **INPUT_COMPONENTS}.items():
        _value(c,ref,spec['value'])
        c['parts'][ref].update(spec)
    c['parts']['C15']['purpose']='AUX feed-forward: 3.0612nF ideal; selected 3.3nF C0G2%, RC12.936us (+7.8%); transient validation required'
    for ref in ['FB1','FB2','FB3','FB4','FB5']:
        _value(c,ref,POWER_BEAD['value'])
        c['parts'][ref].update(POWER_BEAD)
    c['parts']['U8']['purpose']='Independent IO backup sense; all-rail valid MR gating; protected3.3 supply and IO-domain OD reset'
    c['parts']['TP5']['purpose']='All seven FPGA rails and input qualified; not raw regulator PG'
    _forced_pwm_bucks(c)
    for p in c['pages'].values():
        p['body']=[s.replace('1.800 V / first rail','1.848 V / precision IO qualification')
                    .replace('1.101 V / core + SERDES analog source','1.1322 V / four precision core sense points')
                    .replace('2.496 V / auxiliary source','2.57449 V / two post-bead auxiliary sense points')
                    .replace('U8 CT open: nominal 20ms release delay; PG does not prove rail tolerance.',
                             'U8 CT open: nominal 20ms after ALL_RAILS_OK; precision monitors on separate sheets.')
                    for s in p['body']]
    return {'added_parts':41,'pages':['power_sense_main','power_sense_analog','power_sequence'],
            'limits':design_limits()}

if __name__=='__main__':
    print(json.dumps(design_limits(),indent=2))
