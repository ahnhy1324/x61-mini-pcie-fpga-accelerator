"""Build the compact 120-ohm filter artwork trial from the current routed A3."""

import argparse
from pathlib import Path
import re

import pcbnew as pcb

from stage_card_core_monitor_candidate import ROOT, stage_project, uid
from sync_card_metadata import _expression


CAP_0603 = ('C_Murata_0603_0p80x0p95', (.80, .95), .775)
CAP_0402 = ('C_Murata_0402_0p50x0p62', (.50, .62), .48)
TDK_0603 = ('L_TDK_MPZ1608_DH5', (.60, .80), .70)
TDK_MPN = 'MPZ1608S121ATDH5'
BYPASS_MPN = 'C0603X7S1A104K030BC'
BYPASS_FOOTPRINT = 'C_0201_TDK_C0603_dense'
PARTS = {
    'C25': ('filters', CAP_0603, '47u 6.3V X5R', 'GRM188R60J476ME15D'),
    **{ref: (sheet, CAP_0402, '22u 6.3V X5R', 'GRM155R60J226ME11D')
       for ref, sheet in (('C26', 'filters'), ('C27', 'filters'),
                          ('C77', 'decoupling'), ('C78', 'decoupling'))},
    **{ref: ('filters', TDK_0603, TDK_MPN, TDK_MPN) for ref in ('FB3', 'FB4', 'FB5')},
}
PART_METADATA = {
    TDK_MPN: ('TDK', '0.75', 'https://product.tdk.com/en/search/emc/emc/beads/info?part_no=' + TDK_MPN),
    'GRM188R60J476ME15D': ('Murata', '1.00',
                          'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R60J476ME15-01A.pdf'),
    'GRM155R60J226ME11D': ('Murata', '0.70',
                          'https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7201/GRM155R60J226ME11D.pdf'),
    BYPASS_MPN: ('TDK', '0.33',
                 'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=' + BYPASS_MPN),
}


def part_fields(mpn):
    manufacturer, height, datasheet = PART_METADATA[mpn]
    return {'Manufacturer': manufacturer, 'MPN': mpn, 'HeightMax': height,
            'HeightMax_mm': height, 'Datasheet': datasheet}


def local_footprint(source, output, package):
    name, (length, width), half_pitch = package
    text = source.read_text(encoding='utf-8')
    text = text.replace(f'(footprint "{source.stem}"', f'(footprint "{name}"', 1)

    def resize(match):
        x = -half_pitch if match[2] == '1' else half_pitch
        return f'{match[1]}{x:g} 0){match[3]}(size {length:g} {width:g})'

    text, count = re.subn(r'(\(pad "([12])" smd roundrect\s*\(at )[-\d.]+ 0\)(\s*)\(size [\d. ]+\)',
                          resize, text)
    assert count == 2, source
    output.write_text(text, encoding='utf-8', newline='\n')


def update_schematic(path, parts):
    text = path.read_text(encoding='utf-8')
    updated = set()
    for match in reversed(list(re.finditer(r'\(symbol\s+\(lib_id\s+"', text))):
        block = _expression(text, match.start())
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref not in parts:
            continue
        _, package, value, mpn = parts[ref]
        fields = {'Value': value, 'Footprint': 'x61:' + package[0], **part_fields(mpn)}
        revised = block
        for key, value in fields.items():
            revised, count = re.subn(rf'(\(property "{key}" ")[^"]*"', rf'\g<1>{value}"', revised)
            assert count <= 1, (ref, key)
            if count == 0:
                revised = revised.replace('(instances', f'(property "{key}" "{value}" (at 0 0 0) '
                                          '(effects (font (size 1 1)) (hide yes))) (instances', 1)
        text = text[:match.start()] + revised + text[match.start()+len(block):]
        updated.add(ref)
    assert updated == set(parts)
    path.write_text(text, encoding='utf-8', newline='\n')


def set_board_fields(component, mpn):
    for key, text in part_fields(mpn).items():
        field = component.GetFieldByName(key)
        if not field:
            field = component.AddField(pcb.PCB_FIELD(component, component.GetNextFieldId(), key))
            field.SetLayer(pcb.B_Fab if component.IsFlipped() else pcb.F_Fab)
            field.SetPosition(component.GetPosition())
            field.SetVisible(False)
            field.SetMirrored(component.IsFlipped())
        field.SetText(text)


def mm(xy):
    return pcb.VECTOR2I(*(pcb.FromMM(axis) for axis in xy))


def add_tx_bypass(board, output):
    ref = 'C161'
    value = '100n 10V X7S'
    sheet = output/'decoupling.kicad_sch'
    text = sheet.read_text(encoding='utf-8')
    sheet_path = re.search(r'\(instances \(project "x61_accel" \(path "([^"]+)"', text)[1]
    addition = [f"""(symbol (lib_id "Device:C") (at 151.13 241.30 0) (unit 1)
        (in_bom yes) (on_board yes) (dnp no) (uuid "{uid(ref)}")
        (property "Reference" "{ref}" (at 154.94 240.03 0) (effects (font (size 1 1)) (justify left)))
        (property "Value" "{value}" (at 154.94 242.57 0) (effects (font (size 1 1)) (justify left)))
        (property "Footprint" "x61:{BYPASS_FOOTPRINT}" (at 151.13 241.3 0) (effects (font (size 1 1)) (hide yes)))
        {''.join(f'(property "{key}" "{val}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))'
                 for key, val in part_fields(BYPASS_MPN).items())}
        (pin "1" (uuid "{uid(ref+'1')}")) (pin "2" (uuid "{uid(ref+'2')}"))
        (instances (project "x61_accel" (path "{sheet_path}" (reference "{ref}") (unit 1)))))
        (text "TX local high-frequency bypass trial" (at 135 256.54 0)
            (effects (font (size .95 .95)) (justify left)) (uuid "{uid(ref+'note')}"))"""]
    for pin, net, y, end, angle, side in (('1', 'TX_1V1', 237.49, 232.41, 90, 'left'),
                                          ('2', 'GND', 245.11, 250.19, 270, 'right')):
        addition.append(f"""(wire (pts (xy 151.13 {y}) (xy 151.13 {end}))
            (stroke (width 0) (type default)) (uuid "{uid(ref+pin+'wire')}"))
            (global_label "{net}" (shape passive) (at 151.13 {end} {angle})
              (effects (font (size .85 .85)) (justify {side})) (uuid "{uid(ref+pin+'label')}"))""")
    tail = '(embedded_fonts no))'
    assert text.count(tail) == 1
    sheet.write_text(text.replace(tail, '\n'.join([*addition, tail])), encoding='utf-8', newline='\n')

    library = output/'x61.pretty'
    source = (library/'C_0201_TDK_C0603.kicad_mod').read_text(encoding='utf-8')
    # 0.10 mm courtyard allowance around the manufacturer land, with separate paste unchanged.
    outline = {'footprint "C_0201_TDK_C0603"': f'footprint "{BYPASS_FOOTPRINT}"',
               'start -0.7 -0.35': 'start -0.525 -0.275', 'end 0.7 0.35': 'end 0.525 0.275'}
    for old, new in outline.items():
        assert source.count(old) == 1
        source = source.replace(old, new)
    (library/(BYPASS_FOOTPRINT+'.kicad_mod')).write_text(source, encoding='utf-8', newline='\n')
    cap = pcb.FootprintLoad(str(library), BYPASS_FOOTPRINT)
    board.Add(cap)
    cap.SetFPID(pcb.LIB_ID('x61', BYPASS_FOOTPRINT))
    cap.SetReference(ref)
    cap.SetValue(value)
    cap.SetPosition(mm((114.35, 107.13)))
    cap.Flip(cap.GetPosition(), False)
    cap.SetOrientationDegrees(90)
    cap.SetPath(pcb.KIID_PATH(sheet_path+'/'+uid(ref)))
    cap.Reference().SetVisible(False)
    cap.Value().SetVisible(False)
    set_board_fields(cap, BYPASS_MPN)

    branches = {'1': ('TX_1V1', ((114.35, 107.405), (114.35, 107.75))),
                '2': ('GND', ((114.35, 106.855), (113.715, 106.855), (113.3, 107.27)))}
    for pad in cap.Pads():
        if not pad.GetNumber():
            continue
        net_name, path = branches[pad.GetNumber()]
        net = board.FindNet(net_name)
        assert pad.GetPosition() == mm(path[0])
        pad.SetNet(net)
        for start, end in zip(path, path[1:]):
            trace = pcb.PCB_TRACK(board)
            trace.SetLayer(pcb.B_Cu)
            trace.SetWidth(pcb.FromMM(.15))
            trace.SetNet(net)
            trace.SetStart(mm(start))
            trace.SetEnd(mm(end))
            board.Add(trace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--footprints', type=Path, required=True, help='KiCad stock footprint directory')
    parser.add_argument('--tx-bypass', action='store_true', help='Also stage the separate C161 layout trial')
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('output must stay in build/')
    card = ROOT / 'hardware/x61_accel'
    stage_project(output)
    board = pcb.LoadBoard(str(card / 'x61_accel-manual-review.kicad_pcb'))
    prepared = set()
    for ref, (_, package, value, mpn) in PARTS.items():
        name, size, half_pitch = package
        component = board.FindFootprintByReference(ref)
        original = component.GetFPID()
        if name not in prepared:
            source = args.footprints / (str(original.GetLibNickname()) + '.pretty')
            local_footprint(source / (str(original.GetLibItemName()) + '.kicad_mod'),
                            output/'x61.pretty'/(name+'.kicad_mod'), package)
            prepared.add(name)
        origin = component.GetPosition()
        component.SetFPID(pcb.LIB_ID('x61', name))
        component.SetValue(value)
        set_board_fields(component, mpn)
        for pad in component.Pads():
            pad.SetSize(pcb.VECTOR2I(*(pcb.FromMM(v) for v in size)))
            if package == TDK_0603:
                offset = pad.GetPosition() - origin
                new_offset = pcb.VECTOR2I(round(offset.x*half_pitch/.7875), round(offset.y*half_pitch/.7875))
                pad.SetPosition(origin + new_offset)
    for sheet in ('filters', 'decoupling'):
        update_schematic(output/(sheet+'.kicad_sch'),
                         {ref: part for ref, part in PARTS.items() if part[0] == sheet})
    if args.tx_bypass:
        add_tx_bypass(board, output)
    pcb.SaveBoard(str(output/'x61_accel.kicad_pcb'), board)


if __name__ == '__main__':
    main()
