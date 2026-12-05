"""Stage the unfinished, compact A3 voltage monitor placement for KiCad review."""

import argparse
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

import pcbnew as pcb

from check_card_core_monitor_connectivity import digest
from stage_card_core_monitor_candidate import ROOT, TRIAL_VALUES, write_monitor_sheets
from stage_card_serdes_compact_filter import PART_METADATA, mm, part_fields, set_board_fields, update_schematic


FILES = ROOT/'review/a3-monitor-placement'
ANCESTOR = ROOT/'review/a3-compact-filter/A3-compact-filter-TX-bypass-review.zip'
PART_METADATA.update({
    'OPA2387DSGR': ('Texas Instruments', '0.80', 'https://www.ti.com/lit/ds/symlink/opa2387.pdf'),
    'REF35120YBHR': ('Texas Instruments', '0.40', 'https://www.ti.com/lit/ds/symlink/ref35.pdf'),
    'TPS3808G01DRVR': ('Texas Instruments', '0.80', 'https://www.ti.com/lit/ds/symlink/tps3808.pdf'),
    'ERA-2VRW8661X': ('Panasonic Industry', '0.40',
                      'https://industrial.panasonic.com/ww/products/pt/high-precision-chip-resistors/models/ERA2VRW8661X'),
    'GRM155R71C104KA88D': ('Murata', '0.55',
                         'https://static6.arrow.com/aropdfconversion/2e06c3e1498fb8a373815a0b3bfc6437827218e1/7285grm155r71c104ka8823.pdf'),
    'GRM155R71C474KE01D': ('Murata', '0.55',
                         'https://jlcpcb.com/partdetail/477550-GRM155R71C474KE01D/C471404'),
    'GRT1555C1H131FA02D': ('Murata', '0.55',
                         'https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRT1555C1H131FA02-01A-EN_PDF_CERAMICCAPACITORSMD'),
})
PLACEMENTS = {
    'U43': ('B.Cu', 106.15, 100.55, 90),
    'U44': ('B.Cu', 122.70, 101.55, 0),
    'U45': ('F.Cu', 125.40, 98.20, 0),
    'U46': ('F.Cu', 118.00, 88.50, 180),
    'C153': ('B.Cu', 104.35, 100.40, 270),
    'C154': ('B.Cu', 122.50, 103.80, 90),
    'C156': ('F.Cu', 126.60, 99.60, 90),
    'C157': ('F.Cu', 118.50, 86.70, 0),
}
DIVIDER_REFS = tuple(f'R{n}' for n in range(102, 114))
SENSE = {'SENSE_'+rail for rail in
         ('CORE_1V1', 'SERDES_1V1', 'RX_1V1', 'TX_1V1', 'AUX_2V5', 'SERDES_2V5')}
KELVIN = {'KELVIN_'+rail for rail in ('CORE_1V1', 'SERDES_1V1', 'RX_1V1', 'TX_1V1')}
PATHS = (
    ('KELVIN_SERDES_1V1', 'B.Cu', ((105.4,99.6), (105.4,99.19), (105.55,99.04))),
    ('KELVIN_TX_1V1', 'B.Cu', ((123.65,100.8), (123.05,100.2), (123.05,100.04))),
    ('KELVIN_RX_1V1', 'B.Cu', ((121.75,101.3), (121.585,101.3), (121.225,100.94),
                               (121.225,99.365), (121.4,99.19))),
    ('CT_REF_OK', 'F.Cu', ((118.975,87.85), (118.975,87.655), (118.02,86.7))),
    ('GND', 'F.Cu', ((118,88.5), (117.025,88.5))),
    ('GND', 'B.Cu', ((105.40,101.50), (105.40,102.51), (105.55,102.66))),
    ('GND', 'B.Cu', ((106.15,100.55), (105.55,101.15), (105.55,102.66))),
    ('GND', 'B.Cu', ((104.35,100.88), (104.35,101.843937), (103.57961,102.614327))),
    ('GND', 'B.Cu', ((122.50,103.32), (122.06,103.32), (121.80,103.58))),
    ('GND', 'F.Cu', ((118.98,86.70), (118.98,86.575559), (119.747204,85.808355))),
    ('GND', 'B.Cu', ((121.75,100.80), (121.95,100.80), (122.70,101.55))),
    ('GND', 'B.Cu', ((121.75,100.80), (121.84,100.71), (121.84,98.24), (121.60,98.00))),
    ('GND', 'F.Cu', ((117.025,88.50), (116.59,88.065), (116.59,85.035), (116.65,84.975))),
    ('GND', 'F.Cu', ((126.60,99.12), (126.60,96.93), (127.68,95.85))),
    ('GND', 'F.Cu', ((125.20,98.40), (125.20,98.70), (125.338477,98.838477))),
    ('VIN_PROTECTED', 'F.Cu', ((125.60,98.00), (125.60,95.80), (125.40,95.60))),
    ('VIN_PROTECTED', 'F.Cu', ((125.60,98.00), (125.60,98.40))),
)


def place_monitor(board, output, footprints, attrs):
    ref = attrs['ref']
    nickname, name = attrs['footprint'].split(':')
    library = output/'x61.pretty' if nickname == 'x61' else footprints/(nickname+'.pretty')
    component = pcb.FootprintLoad(str(library), name)
    if not component:
        raise FileNotFoundError(library/(name+'.kicad_mod'))
    board.Add(component)
    component.SetFPID(pcb.LIB_ID(nickname, name))
    if ref in ('U43', 'U44'):
        models = component.Models()
        model = pcb.FP_3DMODEL()
        model.m_Filename = models[0].m_Filename.replace('Texas_DSG0008A_', '')
        models.clear()
        component.Add3DModel(model)
    component.SetReference(ref)
    component.SetValue(attrs['value'])
    component.SetPath(pcb.KIID_PATH(attrs['path']))
    side, x, y, angle = PLACEMENTS[ref]
    component.SetPosition(mm((x, y)))
    if side == 'B.Cu':
        component.Flip(component.GetPosition(), False)
    component.SetOrientationDegrees(angle)
    component.Reference().SetVisible(False)
    component.Value().SetVisible(False)
    set_board_fields(component, attrs['mpn'])
    for pad in component.Pads():
        pin = pad.GetNumber()
        if pin:
            pad.SetNet(board.FindNet(attrs['pins'][pin]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--footprints', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT/'build'):
        parser.error('output must stay in build/')
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(ANCESTOR) as archive:
        for entry in archive.namelist():
            if entry.startswith('KiCad/'):
                path = (output/entry.removeprefix('KiCad/')).resolve()
                assert path.is_relative_to(output)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(entry))
    path = output/'x61_accel.kicad_pcb'
    ancestor = json.loads((ROOT/'docs/data/card-serdes-compact-artwork.json').read_bytes())
    assert digest(path) == ancestor['local_tx_bypass']['pcb_sha256']
    for footprint in FILES.glob('*.kicad_mod'):
        shutil.copyfile(footprint, output/'x61.pretty'/footprint.name)
    write_monitor_sheets(output, small_packages=True)
    parts = {row['ref']: row for row in json.loads((output/'monitor-parts.json').read_bytes())}
    for page, refs in (
        ('power_sense_main', ('U43', 'U45', 'U46', 'C153', 'C156', 'C157')),
        ('power_sense_analog', ('U44', 'C154')),
    ):
        update_schematic(output/f'{page}.kicad_sch',
                         {ref: part_fields(parts[ref]['mpn']) for ref in refs})
    value, mpn = TRIAL_VALUES['power']['R9']
    update_schematic(output/'power.kicad_sch',
                     {'R9': {'Value': value, **part_fields(mpn)}})

    board = pcb.LoadBoard(str(path))
    for net in sorted({net for row in parts.values() for net in row['pins'].values()}):
        if not board.FindNet(net):
            board.Add(pcb.NETINFO_ITEM(board, net))
    previous_tracks = len(list(board.GetTracks()))
    for track in list(board.GetTracks()):
        net = track.GetNetname()
        if net in SENSE or (net in KELVIN and track.GetLayer() == pcb.B_Cu and not isinstance(track, pcb.PCB_VIA)):
            board.Delete(track)
    deleted = previous_tracks-len(list(board.GetTracks()))
    assert deleted == 36
    for ref in DIVIDER_REFS:
        board.Delete(board.FindFootprintByReference(ref))
    for ref in PLACEMENTS:
        place_monitor(board, output, args.footprints.resolve(), parts[ref])
    r9 = board.FindFootprintByReference('R9')
    r9.SetValue(value)
    set_board_fields(r9, mpn)
    for net, layer, points in PATHS:
        for start, end in zip(points, points[1:]):
            trace = pcb.PCB_TRACK(board)
            trace.SetNet(board.FindNet(net))
            trace.SetLayer(board.GetLayerID(layer))
            trace.SetStart(mm(start))
            trace.SetEnd(mm(end))
            trace.SetWidth(pcb.FromMM(.125))
            board.Add(trace)
    if board.GetCopperLayerCount() != 8:
        raise ValueError('Expected eight copper layers for the A3 placement trial')
    title = board.GetTitleBlock()
    title.SetTitle('A3 CORE monitor placement and routing trial')
    title.SetComment(0, 'REVIEW ONLY - unrouted sense, power and feedback nets')
    board.SetTitleBlock(title)
    pcb.SaveBoard(str(path), board)
    report = {'placements': PLACEMENTS, 'unplaced': sorted(set(DIVIDER_REFS) | (set(parts)-set(PLACEMENTS))),
              'removed_tracks': deleted, 'paths': PATHS}
    (output/'placement.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
