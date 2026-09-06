"""A3 bulk-capacitor selections; apply after source, USB and power modules.

Only capacitor values/metadata, two input-capacitor footprints and three
parallel capacitors change here.
Coordinates are placement seeds; the power-cluster placer owns final positions.
The source curves are typical data, not a guaranteed production C minimum.
See docs/card-capacitor-selection.md for the derating and validation boundary.
"""
import json
import re

SAM0603 = 'CL10A226MPCNUBE'
SAM0805 = 'CL21A226MOCLRNC'

PARTS = {
    SAM0603: dict(value='22u 10V X5R', manufacturer='Samsung Electro-Mechanics',
        height_max_mm=.95, tolerance=.20, temperature_max_c=85,
        source='https://product.samsungsem.com/mlcc/CL10A226MPCNUB.do'),
    SAM0805: dict(value='22u 16V X5R', manufacturer='Samsung Electro-Mechanics',
        height_max_mm=.95, tolerance=.20, temperature_max_c=85,
        source='https://product.samsungsem.com/mlcc/CL21A226MOCLRN.do'),
    'C1608X7R1C105K080AC': dict(value='1u 16V X7R', manufacturer='TDK',
        height_max_mm=.90, tolerance=.10, temperature_max_c=125,
        source='https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1C105K080AC'),
    'C1608X7R1A225K080AC': dict(value='2.2u 10V X7R', manufacturer='TDK',
        height_max_mm=.90, tolerance=.10, temperature_max_c=125,
        source='https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1A225K080AC'),
    'CL21A475KOCLRNC': dict(value='4.7u 16V X5R', manufacturer='Samsung Electro-Mechanics',
        height_max_mm=.95, tolerance=.10, temperature_max_c=85,
        source='https://product.samsungsem.com/mlcc/CL21A475KOCLRN.do'),
    'GRM155R60J106ME05D': dict(value='10u 6.3V X5R', manufacturer='Murata',
        height_max_mm=.70, tolerance=.20, temperature_max_c=85,
        source='https://www.murata.com/en-global/products/productdetail?partno=GRM155R60J106ME05%23'),
    'CL10A475KP8NNNC': dict(value='4.7u 10V X5R', manufacturer='Samsung Electro-Mechanics',
        height_max_mm=.90, tolerance=.10, temperature_max_c=85,
        source='https://product.samsungsem.com/mlcc/CL10A475KP8NNN.do'),
    'C0603X7S1A104K030BC': dict(value='100n 10V X7S', manufacturer='TDK',
        height_max_mm=.33, tolerance=.10, temperature_max_c=125,
        source='https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X7S1A104K030BC'),
}

SELECTIONS = {
    **{ref: SAM0603 for ref in ('C7','C8','C9','C11','C12','C13','C16','C17','C18')},
    'C14':'C1608X7R1C105K080AC',
    'C26':'GRM155R60J106ME05D', 'C27':'GRM155R60J106ME05D',
    'C79':'C0603X7S1A104K030BC',
    'C90':'C1608X7R1A225K080AC', 'C91':'C1608X7R1A225K080AC',
    'C134':'C1608X7R1A225K080AC', 'C135':'C1608X7R1A225K080AC',
    'C94':'CL21A475KOCLRNC', 'C96':'CL10A475KP8NNNC',
    **{ref: SAM0805 for ref in ('C132','C133','C137','C138','C139')},
}

FOOTPRINT_OVERRIDES = {
    **{ref: 'Capacitor_SMD:C_0603_1608Metric' for ref in ('C134', 'C135')},
    **{ref: 'Capacitor_SMD:C_0402_1005Metric' for ref in ('C26', 'C27')},
    'C79':'x61:C_0201_TDK_C0603',
}

# Ref, parallel-to, schematic X/Y, provisional PCB X/Y/rotation/side.
# Parent power-cluster layout places these beside U32 before routing.
ADDITIONS = (
    ('C137','C132',314.96,111.76,(102.5,78.5,0,'B')),
    ('C139','C132',337.82,111.76,(102.5,81,0,'B')),
    ('C138','C133',289.56,165.1,(106.5,82,90,'B')),
)


def _set_part(c, ref, mpn):
    from card_power_design import _value
    part = c['parts'][ref]
    spec = PARTS[mpn]
    old_purpose = part.get('purpose', '')
    description = (f"{spec['manufacturer']} {mpn}; body max {spec['height_max_mm']:.2f}mm; "
                   f"body <= {spec['temperature_max_c']}C; typical-curve screening, "
                   "not a guaranteed effective capacitance; docs/card-capacitor-selection.md")
    _value(c, ref, spec['value'], description + ('; ' + old_purpose if old_purpose else ''))
    part.update(manufacturer=spec['manufacturer'], mpn=mpn,
                component_height_max_mm=spec['height_max_mm'],
                datasheet=spec['source'], capacitor_characterization='typical_screening')
    if ref in FOOTPRINT_OVERRIDES:
        part['footprint'] = FOOTPRINT_OVERRIDES[ref]
    # Hidden fields are exported in the KiCad schematic and retained in netlists.
    for page in c['pages'].values():
        for i, symbol in enumerate(page['body']):
            if symbol.lstrip().startswith('(symbol ') and f'(property "Reference" "{ref}"' in symbol:
                if ref in FOOTPRINT_OVERRIDES:
                    symbol = re.sub(r'(\(property "Footprint" )"[^"]*"',
                                    lambda m: m[1]+json.dumps(FOOTPRINT_OVERRIDES[ref]),
                                    symbol, count=1)
                fields = ''.join(
                    f'(property {json.dumps(name)} {json.dumps(str(value))} (at 0 0 0) '
                    '(effects (font (size 1 1)) (hide yes)))\n'
                    for name, value in [('Manufacturer',spec['manufacturer']),('MPN',mpn),
                                        ('Datasheet',spec['source']),('HeightMax',spec['height_max_mm'])])
                page['body'][i] = symbol.replace('(instances ', fields+'(instances ', 1)


def add_to_design(c):
    """Call once, after add_power_supervision and before schematic export."""
    for ref, original, x, y, place in ADDITIONS:
        assert ref not in c['parts'], f'{ref} already allocated'
        inst = c['instances'][original, 1]
        pg = inst['page']
        c['add'](pg, c['CAP'], ref, dict(c['parts'][original]['pins']), x, y,
                 value=PARTS[SAM0805]['value'],
                 fp='Capacitor_SMD:C_0805_2012Metric', place=place,
                 purpose='Local parallel U32 capacitor; input 3x22u / output 2x22u',
                 autowire=False)
    # Each pair of wires physically joins the new capacitors to the originals.
    # Chained rather than coincident wire segments makes the bank readable.
    for chain in (('C132','C137','C139'), ('C138','C133')):
        pg = c['instances'][chain[0], 1]['page']
        body = c['pages'][pg]['body']
        for pin in ('1','2'):
            for a,b in zip(chain, chain[1:]):
                start = c['instances'][a,1]['endpoints'][pin]
                end = c['instances'][b,1]['endpoints'][pin]
                body.append(f'(wire (pts (xy {start[0]} {start[1]}) (xy {end[0]} {end[1]})) '
                            f'(stroke (width 0) (type default)) (uuid "{c["uid"]("cap-bank-"+a+b+pin)}"))')
            for ref in chain:
                xx,yy=c['instances'][ref,1]['endpoints'][pin]
                body.append(f'(junction (at {xx} {yy}) (diameter 0) (color 0 0 0 0) '
                            f'(uuid "{c["uid"]("cap-bank-junction-"+ref+pin)}"))')
    for ref,mpn in SELECTIONS.items():
        _set_part(c,ref,mpn)
