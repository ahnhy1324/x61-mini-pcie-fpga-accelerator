"""Create the B1.10 12 V comparator schematic from the routed B1.9 baseline."""

import argparse
import csv
from io import StringIO
import json
import re
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZipFile

from sync_card_metadata import _expression


ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'hardware/b1-source-power-good'
ROUTING_BASELINE = ROOT / 'hardware/pcie_interface_bench'
BASELINE_PACKAGE = ROOT / 'review/b1-source-power-good/B1.9-CEM-ENGINEERING.zip'
REVISION = 'B1.10'
PROJECT = 'pcie_interface_bench'
SHEET = 'cem_12v_monitor.kicad_sch'
ROOT_ID = '2d3308a6-cba8-5751-97c5-c1bcfc252fa9'
REF_URL = 'https://www.analog.com/media/en/technical-documentation/data-sheets/ADR4520_4525_4530_4533_4540_4550.pdf'
CMP_URL = 'https://www.ti.com/lit/ds/symlink/tlv3232.pdf'
C27_MPN = 'GRM155R71C104JA88D'
C27_FP = 'Capacitor_SMD:C_0402_1005Metric'
C27_URL = 'https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM155R71C104JA88-01A-EN_PDF_CERAMICCAPACITORSMD'
RES_URL = 'https://www.seielect.com/catalog/SEI-RNCF.pdf'
YAGEO_URL = 'https://www.yageogroup.com/en/Product/Index/rchip'
R_FP = 'Resistor_SMD:R_0603_1608Metric'
C_FP = 'Capacitor_SMD:C_0603_1608Metric'
CMP_FP = 'bench:TI_DGK0008A_3x3mm_P0.65mm'
REF_FP = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
AND_FP = 'Package_TO_SOT_SMD:SOT-23-5'
U13_VALUE = U13_MPN = 'SN74LVC1G57DBVR'
U13_FP = 'Package_TO_SOT_SMD:SOT-23-6'
U13_URL = 'https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf'
RESET_PULLDOWN = ('22k 1%', 'RC0603FR-0722KL',
                  'https://www.digikey.com/en/products/detail/yageo/RC0603FR-0722KL/727056')
HOST_SUPERVISOR = 'TPS3840PL43DBVR'
HOST_SUPERVISOR_URL = 'https://www.ti.com/lit/ds/symlink/tps3840.pdf'
HOST_BYPASS = ('1uF 16V X7R', 'C1608X7R1C105K080AC',
               'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1C105K080AC')
HOST_SENSE_ENABLE = 'C_SENSE_ENABLE'
MINI_RAIL_RESISTORS = {
    'R28': ('4.87k 0.1% 25ppm', 'RT0603BRD074K87L',
            'https://yageogroup.com/component-documentation/download/specsheet/RT0603BRD074K87L'),
    'R30': ('18k 0.1% 25ppm', 'RT0603BRD0718KL',
            'https://yageogroup.com/component-documentation/download/specsheet/RT0603BRD0718KL'),
}
SENSE_RESISTORS = {
    'R37': ('499R 0.1%', 'ERA-3AEB4990V',
            'https://www.digikey.com/en/products/detail/panasonic-industry/ERA-3AEB4990V/2026721'),
    'R38': ('2.87k 0.1%', 'RNCF0603BTE2K87', RES_URL),
    'R41': ('499R 0.1%', 'ERA-3AEB4990V',
            'https://www.digikey.com/en/products/detail/panasonic-industry/ERA-3AEB4990V/2026721'),
    'R42': ('2.87k 0.1%', 'RNCF0603BTE2K87', RES_URL),
}


def configure_project(data):
    project = json.loads(data)
    routing = json.loads((ROUTING_BASELINE/f'{PROJECT}.kicad_pro').read_bytes())
    settings = project['net_settings']
    for priority, entry in enumerate(routing['net_settings']['classes']):
        if entry['name'] == 'Default':
            continue
        # The routed B1.10 power nets use the project's 0.20 mm clearance.
        settings['classes'].append({**entry, 'priority': priority, 'clearance': .20})
    settings['netclass_patterns'] = [
        {'netclass': 'PCIE100', 'pattern': '*M_HOST_*'},
        {'netclass': 'PCIE90', 'pattern': '*C_HOST_*'},
        {'netclass': 'PCIE90', 'pattern': '*USB_*'},
        *({'netclass': 'REFCLK100', 'pattern': '*_CLK_'+polarity} for polarity in 'PN'),
        *({'netclass': 'POWER', 'pattern': '*_'+rail} for rail in
          ('3V3','3V3_IN','1V5','1V5_IN','12V','12V_IN','AUX','AUX_IN')),
    ]
    project['text_variables']['DESIGN_STATUS'] = 'B1.10_ROUTED_ENGINEERING_REVIEW_SI_UNQUALIFIED'
    return (json.dumps(project, indent=2) + '\n').encode()


def uid(key):
    return str(uuid5(NAMESPACE_URL, f'x61-accelerator/{REVISION}/{key}'))


def pin(number, name, kind, position, angle):
    return (f'(pin {kind} line (at {position[0]} {position[1]} {angle}) (length 2.54)'
            f' (name "{name}" (effects (font (size 1 1))))'
            f' (number "{number}" (effects (font (size 1 1)))))')


def chip(name, footprint, url, pins, half_width, top, bottom):
    body = (f'(rectangle (start {-half_width} {top}) (end {half_width} {bottom})'
            ' (stroke (width .254) (type default)) (fill (type background)))')
    return (
        f'(symbol "{name}" (pin_names (offset .65)) (in_bom yes) (on_board yes)\n'
        f' (property "Reference" "U" (at 0 {top+5.08} 0) (effects (font (size 1.1 1.1))))\n'
        f' (property "Value" "{name}" (at 0 {top+2.54} 0) (effects (font (size 1 1))))\n'
        f' (property "Footprint" "{footprint}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))\n'
        f' (property "Datasheet" "{url}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))\n'
        f' (symbol "{name}_1_1" {body}\n' + '\n'.join(pin(*row) for row in pins) + '))'
    )


def stock_symbol(libraries, library, name):
    source = (libraries / f'{library}.kicad_sym').read_text(encoding='utf-8')
    prefix = f'(symbol "{name}"'
    return _expression(source, source.index(prefix)).replace(prefix, f'(symbol "{library}:{name}"', 1)


def instance(library, ref, value, footprint, mpn, url, at, pins, sheet, ref_at, value_at):
    x, y = at
    properties = [
        ('Reference', ref, ref_at, ''), ('Value', value, value_at, ''),
        ('Footprint', footprint, at, '(hide yes)'), ('MPN', mpn, at, '(hide yes)'),
        ('Datasheet', url, at, '(hide yes)'),
    ]
    fields = '\n'.join(
        f' (property "{key}" "{value}" (at {a} {b} 0) (effects (font (size 1 1)) {hidden}))'
        for key, value, (a, b), hidden in properties
    )
    pin_ids = ''.join(f'(pin "{number}" (uuid "{uid(f"{ref}/{number}")}"))' for number in pins)
    return (f'(symbol (lib_id "{library}") (at {x} {y} 0) (unit 1) (in_bom yes)'
            f' (on_board yes) (dnp no) (uuid "{uid(ref)}")\n{fields}\n {pin_ids}\n'
            f' (instances (project "{PROJECT}" (path "/{ROOT_ID}/{sheet}" (reference "{ref}") (unit 1)))))')


def wire(start, end):
    assert start != end and (start[0] == end[0] or start[1] == end[1]), (start, end)
    return (f'(wire (pts (xy {start[0]:.2f} {start[1]:.2f}) (xy {end[0]:.2f} {end[1]:.2f}))'
            f' (stroke (width 0) (type default)) (uuid "{uid((start, end))}"))')


def label(net, xy, angle=0):
    justify = 'right' if angle == 180 or angle == 270 else 'left'
    return (f'(global_label "{net}" (shape passive) (at {xy[0]:.2f} {xy[1]:.2f} {angle})'
            f' (effects (font (size 1 1)) (justify {justify})) (uuid "{uid((net, xy))}"))')


def nc(xy):
    return f'(no_connect (at {xy[0]:.2f} {xy[1]:.2f}) (uuid "{uid(("NC", xy))}"))'


def note(value, x, y, size=1.15):
    return (f'(text "{value}" (at {x} {y} 0) (effects (font (size {size} {size}))'
            f' (justify left)) (uuid "{uid(value)}"))')


def reference_schematic(libraries):
    ref_pins = [
        ('2', 'VIN', 'power_in', (-15.24, 3.81), 0),
        ('4', 'GND', 'power_in', (-15.24, -3.81), 0),
        ('6', 'VOUT', 'power_out', (15.24, 3.81), 180),
        ('1', 'NIC', 'no_connect', (15.24, -1.27), 180),
        ('3', 'NIC', 'no_connect', (15.24, -5.08), 180),
        ('5', 'NIC', 'no_connect', (15.24, -8.89), 180),
        ('7', 'NIC', 'no_connect', (15.24, -12.7), 180),
        ('8', 'DNC', 'no_connect', (15.24, -16.51), 180),
    ]
    cmp_pins = [
        ('3', 'IN1+', 'input', (-19.05, 7.62), 0),
        ('2', 'IN1-', 'input', (-19.05, 3.81), 0),
        ('5', 'IN2+', 'input', (-19.05, -3.81), 0),
        ('6', 'IN2-', 'input', (-19.05, -7.62), 0),
        ('8', 'V+', 'power_in', (-19.05, -12.7), 0),
        ('4', 'GND', 'power_in', (-19.05, -16.51), 0),
        ('1', 'OUT1', 'output', (19.05, 7.62), 180),
        ('7', 'OUT2', 'output', (19.05, -3.81), 180),
    ]
    local = {
        'ADR4530BRZ': chip('ADR4530BRZ', REF_FP, REF_URL, ref_pins, 12.7, 8.89, -19.05),
        'TLV3232DGKR': chip('TLV3232DGKR', CMP_FP, CMP_URL, cmp_pins, 16.51, 11.43, -19.05),
    }
    gate = stock_symbol(libraries, '74xGxx', '74LVC1G08')
    devices = [
        stock_symbol(libraries, 'Device', 'R'), stock_symbol(libraries, 'Device', 'C'), gate,
        *(source.replace(f'(symbol "{name}"', f'(symbol "x61_hw:{name}"', 1)
          for name, source in local.items()),
    ]
    sheet_id = uid('sheet')
    items = [
        note('CEM 12 V undervoltage comparator', 20.32, 21.59, 2.3),
        note('JC1 rail sensing continues through the power-off isolation switch on sheet 8.', 20.32, 30.48),
        note('3.0 V reference', 20.32, 48.26, 1.5),
        note('Voltage comparison and reference presence', 20.32, 144.78, 1.5),
        note('Output to the fast reset chain', 205.74, 144.78, 1.5),
    ]

    def part(key, ref, value, footprint, mpn, url, at, pins, ref_at, value_at):
        items.append(instance(key, ref, value, footprint, mpn, url, at, pins, sheet_id, ref_at, value_at))

    def link(net, a, b, angle=0):
        items.extend((wire(a, b), label(net, b, angle)))

    def vertical_passive(key, ref, value, footprint, mpn, url, loc, upper, lower):
        x, y = loc
        part(key, ref, value, footprint, mpn, url, loc, ('1','2'), (x+7.62,y-1.27), (x+10.16,y+2.54))
        link(upper, (x,y-3.81), (x,y-10.16), 90)
        link(lower, (x,y+3.81), (x,y+10.16), 270)

    part('x61_hw:ADR4530BRZ','U20','ADR4530BRZ', REF_FP,'ADR4530BRZ',REF_URL,
         (93.98,77.47), '12345678', (93.98,63.5), (93.98,67.31))
    link('PI5V_C', (78.74,73.66), (58.42,73.66), 180)
    link('GND', (78.74,81.28), (58.42,81.28), 180)
    link('C_12V_REF_RAW', (109.22,73.66), (128.27,73.66))
    items.extend(nc((109.22, y)) for y in (78.74,82.55,86.36,90.17,93.98))
    vertical_passive('Device:C','C25','100nF 100V X7R',C_FP,'GRM188R72A104KA35D',
                     'https://www.murata.com/en-us/products/productdetail?partno=GRM188R72A104KA35%23',
                     (33.02,78.74),'PI5V_C','GND')
    vertical_passive('Device:C','C26','1uF 16V X7R',C_FP,'C1608X7R1C105K080AC',
                     'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1608X7R1C105K080AC',
                     (166.37,78.74),'C_12V_REF_RAW','GND')
    vertical_passive('Device:R','R61','390R 1%',R_FP,'RC0603FR-07390RL',YAGEO_URL,(218.44,78.74),
                     'C_12V_REF_RAW','C_12V_REF')
    vertical_passive('Device:R','R62','150k 1%',R_FP,'RC0603FR-07150KL',YAGEO_URL,(261.62,78.74),
                     'C_12V_REF','GND')
    items.append(note('R61 limits capacitor discharge into U18 during Pi power loss.', 166.37, 106.68))

    part('x61_hw:TLV3232DGKR','U18','TLV3232DGKR',CMP_FP,'TLV3232DGKR',CMP_URL,
         (96.52,182.88),'12345678',(96.52,166.37),(96.52,170.18))
    link('C_FAST_SENSE_12V', (77.47,175.26), (58.42,175.26), 180)
    link('C_12V_REF', (77.47,179.07), (58.42,179.07), 180)
    link('C_12V_REF', (77.47,186.69), (58.42,186.69), 180)
    link('C_12V_REF_CHECK', (77.47,190.5), (58.42,190.5), 180)
    link('PI5V_C', (77.47,195.58), (58.42,195.58), 180)
    link('GND', (77.47,199.39), (58.42,199.39), 180)
    link('C_12V_CMP_OK', (115.57,175.26), (130.81,175.26))
    link('C_12V_REF_PRESENT', (115.57,186.69), (130.81,186.69))
    vertical_passive('Device:C','C27','100nF 16V X7R',C27_FP,C27_MPN,C27_URL,
                     (33.02,226.06),'PI5V_C','GND')
    for ref, y in (('R63', 219.71), ('R64', 241.30)):
        part('Device:R',ref,'10k 1%',R_FP,'RC0603FR-0710KL',YAGEO_URL,
             (161.29,y),('1','2'),(168.91,y-1.27),(172.72,y+2.54))
    link('PI5V_C',(161.29,215.90),(161.29,212.09),90)
    link('GND',(161.29,245.11),(161.29,248.92),270)
    junction=(161.29,229.87)
    items.extend((wire((161.29,223.52),junction),wire(junction,(161.29,237.49)),
                  f'(junction (at {junction[0]} {junction[1]}) (diameter 0) (color 0 0 0 0)'
                  f' (uuid "{uid("reference-divider-junction")}"))'))
    link('C_12V_REF_CHECK',junction,(143.51,junction[1]),180)
    part('74xGxx:74LVC1G08','U19','SN74LVC1G08DBVR',AND_FP,'SN74LVC1G08DBVR',
         'https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf',
         (255.27,181.61),'12345',(264.16,165.1),(264.16,168.91))
    link('C_12V_CMP_OK', (240.03,179.07), (218.44,179.07), 180)
    link('C_12V_REF_PRESENT', (240.03,184.15), (218.44,184.15), 180)
    link('PI5V_C', (255.27,171.45), (255.27,161.29), 90)
    link('GND', (255.27,191.77), (255.27,199.39), 270)
    link('C_FAST_OK_12V', (267.97,181.61), (290.83,181.61))
    vertical_passive('Device:C','C28','100nF 100V X7R',C_FP,'GRM188R72A104KA35D',
                     'https://www.murata.com/en-us/products/productdetail?partno=GRM188R72A104KA35%23',
                     (283.21,226.06),'PI5V_C','GND')
    items.append(note('OUT2 checks that the 3.0 V reference exceeds half of the local 5 V supply.', 20.32, 260.35))
    items.append(note('U11 and U17 combine the qualified 12 V result with the other rails and JG1.', 20.32, 266.7))
    return (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{uid(SHEET)}")\n'
            f'(paper "A3") (title_block (title "CEM 12 V undervoltage comparator") (rev "{REVISION}"))\n'
            '(lib_symbols\n' + '\n'.join(devices) + ')\n' + '\n'.join(items) + '\n(embedded_fonts no))\n'), local


def replace_symbol_fields(text, ref, *, footprint=False, **values):
    start_pattern = r'\(footprint "' if footprint else r'\(symbol \(lib_id '
    for match in re.finditer(start_pattern, text):
        original = block = _expression(text, match.start())
        if f'(property "Reference" "{ref}"' in block:
            for name, value in values.items():
                pattern = rf'(\(property "{name}" ")[^"]*'
                block, count = re.subn(pattern, lambda m: m[1]+value, block)
                assert count == 1, (ref, name)
            return text[:match.start()] + block + text[match.start()+len(original):]
    raise ValueError(ref)


def configure_supervisor_drive(output):
    for sheet, rail, resistor, pull_at in (
        ('cem_power_monitor.kicad_sch', 'C_3V3', 'R22', '177.8 78.74 0'),
        ('mini_power_monitor.kicad_sch', 'M_3V3', 'R27', '172.72 81.28 270'),
    ):
        path = output / sheet
        text = path.read_text(encoding='utf-8')
        for old, new, at in (('GND', rail, '77.47 90.17 0'), (rail, 'GND', pull_at)):
            pattern = f'(global_label "{old}" (shape passive) (at {at})'
            assert text.count(pattern) == 1, pattern
            orientation = '90' if at == pull_at else at.split()[-1]
            x, y, _ = at.split()
            text = text.replace(pattern, f'(global_label "{new}" (shape passive) (at {x} {y} {orientation})')
        value, mpn, datasheet = RESET_PULLDOWN
        text = replace_symbol_fields(text, resistor, Value=value, MPN=mpn, Datasheet=datasheet)
        text = text.replace('Pull-up, bypass and timing', 'Pull-down, bypass and timing')
        if resistor == 'R27':
            for ref, (value, mpn, datasheet) in MINI_RAIL_RESISTORS.items():
                text = replace_symbol_fields(text, ref, Value=value, MPN=mpn, Datasheet=datasheet)
            text = text.replace('3.3 V-only DUT: move to R32 and remove R30 before using the slot without 1.5 V.',
                                '3.3 V-only DUT: remove R30 and fit 10k at R32 before omitting 1.5 V.')
        text = text.replace('(pin open_collector line (at 16.51 -2.54 180)',
                            '(pin output line (at 16.51 -2.54 180)', 1)
        annotation = note('DVCC uses local 3.3 V for push-pull RST. The 22k pull-down holds RST low when undriven.',
                          27.94, 181.61, 1.05)
        end = text.rindex('(embedded_fonts no)')
        text = text[:end] + annotation + '\n' + text[end:]
        path.write_text(text, encoding='utf-8', newline='\n')
    library = output / 'bench_hw.kicad_sym'
    text = library.read_text(encoding='utf-8')
    signature = '(pin open_collector line (at 16.51 -2.54 180) (length 2.54) (name "RST_N"'
    assert text.count(signature) == 1
    library.write_text(text.replace(signature, signature.replace('open_collector', 'output')),
                       encoding='utf-8', newline='\n')


def configure_release_gate(schematic):
    local = chip(U13_VALUE, U13_FP, U13_URL, [
        ('1', 'IN1', 'input', (-15.24, 2.54), 0),
        ('6', 'IN2', 'input', (-15.24, -2.54), 0),
        ('3', 'IN0', 'input', (-5.08, -10.16), 90),
        ('2', 'GND', 'power_in', (0, -10.16), 90),
        ('5', 'VCC', 'power_in', (0, 10.16), 270),
        ('4', 'Y', 'output', (12.70, 0), 180),
    ], 10.16, 7.62, -7.62)
    embedded = local.replace(f'(symbol "{U13_VALUE}"', f'(symbol "x61_hw:{U13_VALUE}"', 1)
    schematic = schematic.replace('(lib_symbols', '(lib_symbols\n' + embedded, 1)
    schematic = replace_symbol_fields(schematic, 'U13', Value=U13_VALUE, MPN=U13_MPN,
                                      Datasheet=U13_URL, Footprint=U13_FP)
    start = schematic.index('(symbol (lib_id "74xGxx:74LVC1G08") (at 298.45 229.87')
    old = _expression(schematic, start)
    updated = old.replace('74xGxx:74LVC1G08', f'x61_hw:{U13_VALUE}').replace('(pin "2"', '(pin "6"')
    updated = updated.replace('(pin "3"', f'(pin "2" (uuid "{uid("U13/2")}"))(pin "3"')
    schematic = schematic[:start] + updated + schematic[start+len(old):]
    new_wires = (wire((293.37,240.03),(293.37,248.92)), label('PI5V_C',(293.37,248.92),270),
                 note('IN0 HIGH selects AND.', 273.05, 254, .95))
    end = schematic.rindex('(embedded_fonts no)')
    return schematic[:end] + '\n'.join(new_wires) + '\n' + schematic[end:], local


def configure_host_supervisor(schematic, monitor):
    local = chip(HOST_SUPERVISOR, AND_FP, HOST_SUPERVISOR_URL, [
        ('2', 'VDD', 'power_in', (-17.78, 2.54), 0),
        ('4', 'MR_N', 'input', (-17.78, -2.54), 0),
        ('1', 'RESET_N', 'output', (17.78, 2.54), 180),
        ('3', 'GND', 'power_in', (-17.78, -7.62), 0),
        ('5', 'CT', 'passive', (17.78, -7.62), 180),
    ], 15.24, 7.62, -10.16)
    embedded = local.replace(f'(symbol "{HOST_SUPERVISOR}"', f'(symbol "x61_hw:{HOST_SUPERVISOR}"', 1)
    monitor = monitor.replace('(lib_symbols', '(lib_symbols\n' + embedded, 1)
    for y in ('71.12', '74.93', '78.74'):
        old = f'(global_label "PI5V_C" (shape passive) (at 262.89 {y} 180)'
        assert schematic.count(old) == 1
        schematic = schematic.replace(old, old.replace('PI5V_C', HOST_SENSE_ENABLE))

    sheet = uid('sheet')
    bypass_value, bypass_mpn, bypass_url = HOST_BYPASS
    pull_value, pull_mpn, pull_url = RESET_PULLDOWN
    new_symbols = [
        note('Host 5 V supervision for U7 (sheet 8)', 241.3, 48.26, 1.5),
        instance(f'x61_hw:{HOST_SUPERVISOR}', 'U21', HOST_SUPERVISOR, AND_FP, HOST_SUPERVISOR,
                 HOST_SUPERVISOR_URL, (303.53, 83.82), '12345', sheet, (303.53, 71.12), (303.53, 73.66)),
        instance('Device:C', 'C29', bypass_value, C_FP, bypass_mpn, bypass_url,
                 (243.84, 86.36), '12', sheet, (250.19, 85.09), (254, 87.63)),
        instance('Device:R', 'R65', pull_value, R_FP, pull_mpn, pull_url,
                 (350.52, 86.36), '12', sheet, (358.14, 85.09), (358.14, 87.63)),
        wire((243.84, 82.55), (243.84, 78.74)), label('PI5V_C', (243.84, 78.74), 90),
        wire((243.84, 90.17), (243.84, 93.98)), label('GND', (243.84, 93.98), 270),
        wire((285.75, 81.28), (276.86, 81.28)), label('PI5V_C', (276.86, 81.28)),
        wire((285.75, 91.44), (276.86, 91.44)), label('GND', (276.86, 91.44)),
        nc((285.75, 86.36)), nc((321.31, 91.44)),
        wire((321.31, 81.28), (350.52, 81.28)), label(HOST_SENSE_ENABLE, (350.52, 81.28), 180),
        wire((350.52, 81.28), (350.52, 82.55)),
        wire((350.52, 90.17), (350.52, 93.98)), label('GND', (350.52, 93.98), 270),
        note('U7 opens below the nominal 4.3 V falling threshold.', 241.3, 114.3, 1.1),
        note('R65 holds SEL low when undriven. MR_N and CT are intentionally open.', 241.3, 119.38, 1.1),
    ]
    # Keep the reference divider in the left section, below the ADR4530.
    for ref, old_x, new_x in (('R61', '218.44', '142.24'), ('R62', '261.62', '185.42')):
        start = monitor.index(f'(symbol (lib_id "Device:R") (at {old_x} 78.74')
        end = monitor.index('\n(', start + len(_expression(monitor, start)))
        for _ in range(4):
            item_start = end + 1
            end = item_start + len(_expression(monitor, item_start))
        section = monitor[start:end]
        assert f'(property "Reference" "{ref}"' in section
        dx = float(new_x) - float(old_x)
        translated = re.sub(r'(\((?:at|xy) )([\d.]+) ([\d.]+)',
                            lambda m: f'{m[1]}{float(m[2]) + dx:.2f} {float(m[3]) + 38.10:.2f}', section)
        monitor = monitor[:start] + translated + monitor[end:]
    monitor = monitor.replace('during Pi power loss." (at 166.37 106.68',
                              'during Pi power loss." (at 20.32 135.89')
    end = monitor.rindex('(embedded_fonts no)')
    return schematic, monitor[:end] + '\n'.join(new_symbols) + '\n' + monitor[end:], local


def bind_purchase_mpns(output):
    """Copy missing MPNs from the validated B1.9 fitted purchase BOM."""
    with ZipFile(BASELINE_PACKAGE) as archive:
        data = archive.read('Assembly/B1.9-BOM-FITTED.csv').decode('utf-8-sig')
    orderable = {row['Reference']: row['MPN'] for row in csv.DictReader(StringIO(data))}
    for sheet in output.glob('*.kicad_sch'):
        source = sheet.read_bytes().decode('utf-8')
        original = source
        for match in reversed(list(re.finditer(r'\(symbol \(lib_id ', source))):
            symbol = _expression(source, match.start())
            match_ref = re.search(r'\(property "Reference" "([^"]+)"', symbol)
            mpn = orderable.get(match_ref[1]) if match_ref is not None else None
            if not mpn:
                continue
            if '(property "MPN" ""' in symbol:
                updated = symbol.replace('(property "MPN" ""', f'(property "MPN" "{mpn}"', 1)
            elif '(property "MPN"' not in symbol:
                field = f' (property "MPN" "{mpn}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))'
                updated = symbol[:-1] + field + symbol[-1]
            else:
                continue
            source = source[:match.start()] + updated + source[match.start()+len(symbol):]
        if source != original:
            sheet.write_bytes(source.encode('utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--symbols', type=Path, required=True, help='KiCad system symbols directory')
    args = parser.parse_args()
    output = args.output
    assert output.resolve() != BASELINE.resolve()
    for source in BASELINE.rglob('*'):
        if source.suffix not in ('.kicad_sch','.kicad_pro','.kicad_dru','.kicad_mod','.kicad_sym') and not source.name.endswith('lib-table'):
            continue
        target = output / source.relative_to(BASELINE)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = source.read_bytes()
        if source.suffix == '.kicad_sch':
            data = data.replace(b'B1.9', REVISION.encode())
        elif source.suffix == '.kicad_pro':
            data = configure_project(data)
        target.write_bytes(data)

    library_folder = args.symbols.parent / 'footprints' / 'Package_SO.pretty'
    stock_name = 'VSSOP-8_3x3mm_P0.65mm'
    stock = (library_folder / f'{stock_name}.kicad_mod').read_text(encoding='utf-8')
    name = CMP_FP.split(':')[1]
    narrow_lands = stock.replace(f'(footprint "{stock_name}"', f'(footprint "{name}"', 1)
    narrow_lands, count = re.subn(r'\(size 1\.625 0\.5\)', '(size 1.625 0.44)', narrow_lands)
    assert count == 8
    (output / 'bench.pretty' / f'{name}.kicad_mod').write_text(narrow_lands, encoding='utf-8', newline='\n')

    sheet, new_symbols = reference_schematic(args.symbols)
    fast = output/'cem_fast_reset.kicad_sch'
    schematic = fast.read_text(encoding='utf-8')
    for ref, (value, mpn, datasheet) in SENSE_RESISTORS.items():
        schematic = replace_symbol_fields(schematic, ref, Value=value, MPN=mpn, Datasheet=datasheet)
    schematic = replace_symbol_fields(schematic, 'R39', Value='1.50k 0.01%', MPN='RNCF0603TKY1K50', Datasheet=RES_URL)
    schematic = replace_symbol_fields(schematic, 'R40', Value='499R 0.01%', MPN='RNCF0603TKY499R', Datasheet=RES_URL)
    schematic, gate = configure_release_gate(schematic)
    new_symbols[U13_VALUE] = gate
    schematic, sheet, host_supervisor = configure_host_supervisor(schematic, sheet)
    (output/SHEET).write_text(sheet, encoding='utf-8', newline='\n')
    new_symbols[HOST_SUPERVISOR] = host_supervisor
    library = output/'bench_hw.kicad_sym'
    lib_text = library.read_text(encoding='utf-8').rstrip()
    assert lib_text.endswith(')')
    library.write_text(lib_text[:-1]+'\n'.join(new_symbols.values())+'\n)\n', encoding='utf-8', newline='\n')
    schematic = schematic.replace('(global_label "C_FAST_SENSE_12V" (shape passive) (at 58.42 147.32 180)',
                                  '(global_label "GND" (shape passive) (at 58.42 147.32 180)',1)
    schematic, count = re.subn(
        r'^\(wire \(pts \(xy 109\.22 143\.51\) [^\n]+\n\(global_label "C_FAST_OK_12V" [^\n]+\n',
        nc((109.22,143.51))+'\n', schematic, count=1, flags=re.MULTILINE)
    assert count == 1
    old_ground = ('(global_label "GND" (shape passive) (at 101.6 96.52 270)'
                  ' (effects (font (size 1 1)) (justify right)) (uuid "986cec17-74e6-5bb5-8542-0635180fa3b9"))')
    trim = instance('Device:R','R60','68R 0.1%',R_FP,'RT0603BRD0768RL',
                    'https://www.digikey.com/en/products/detail/yageo/RT0603BRD0768RL/1072623',
                    (101.6,100.33),'12','3babe2f8-987d-5590-a41b-655445ed927a',(108.585,99.06),(109.855,101.6))
    assert schematic.count(old_ground) == 1
    schematic = schematic.replace(old_ground, '\n'.join((trim, wire((101.6,104.14),(101.6,107.95)),
                                   label('GND',(101.6,107.95),270))),1)
    schematic = schematic.replace('2. Fast comparators and AUX option','2. 3.3 V and AUX comparators')
    fast.write_text(schematic, encoding='utf-8', newline='\n')

    root = output/f'{PROJECT}.kicad_sch'
    schematic = root.read_text(encoding='utf-8')
    schematic = schematic.replace(f'{REVISION} / CEM SUPPLY POWER-GOOD INTERLOCK / RESET RESISTOR UPDATE',
                                  f'{REVISION} / CEM 12 V MONITOR')
    schematic = schematic.replace('CEM EXTERNAL SUPPLY INTERLOCK / ENGINEERING REVIEW',
                                  'CEM 12 V MONITOR / ENGINEERING REVIEW')
    sheet_index = f'''(sheet (at 215.9 62.23) (size 165.1 16.0)
(stroke (width .254) (type default)) (fill (color 0 0 0 0)) (uuid "{uid('sheet')}")
(property "Sheetname" "CEM 12 V undervoltage comparator" (at 215.9 60.96 0) (effects (font (size 1 1)) (justify left bottom)))
(property "Sheetfile" "{SHEET}" (at 215.9 79.5 0) (effects (font (size 1 1)) (justify left top)))
(instances (project "{PROJECT}" (path "/{ROOT_ID}" (page "10")))))
{note('Local reference and comparator for JC1', 224.79, 71.12)}
'''
    root.write_text(schematic.replace('(sheet_instances ',sheet_index+'(sheet_instances ',1),
                    encoding='utf-8', newline='\n')

    bind_purchase_mpns(output)
    configure_supervisor_drive(output)


if __name__ == '__main__':
    main()
