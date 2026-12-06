"""Build the isolated A3 TH1 placement check with a hand-drawn ground branch."""

import argparse
import shutil
from pathlib import Path

import pcbnew as pcb

from stage_a3_fast_thermal import ROOT, SOURCE
from stage_card_direct_monitor import draw, mm, set_board_field


DELETED_COPPER = {
    '1080b02e', '14c75744', '216f69ac', '4cf1b451', 'e274279b',
    'e2e87919', 'f78e20f7', 'b0c129f3', '0578f5ef', '21b3936d',
    '60160c7d', '7812165b', '80f73084',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kicad-footprints', type=Path,
                        default=Path('C:/Program Files/KiCad/9.0/share/kicad/footprints'))
    args = parser.parse_args()
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / 'build')
    output.mkdir(parents=True, exist_ok=True)

    board = pcb.LoadBoard(str(SOURCE / 'x61_accel.kicad_pcb'))
    removed = set()
    for item in list(board.GetTracks()):
        uid = item.m_Uuid.AsString().split('-')[0]
        if uid in DELETED_COPPER:
            board.Delete(item)
            removed.add(uid)
    assert removed == DELETED_COPPER
    for ref in ('U42', 'C151'):
        board.Delete(board.FindFootprintByReference(ref))

    library, name = 'Resistor_SMD', 'R_0402_1005Metric'
    sensor = pcb.FootprintLoad(str(args.kicad_footprints / (library + '.pretty')), name)
    assert sensor is not None
    board.Add(sensor)
    sensor.SetFPID(pcb.LIB_ID(library, name))
    sensor.Flip(sensor.GetPosition(), False)
    sensor.SetOrientationDegrees(0)
    sensor.SetPosition(mm((114.75, 100.50)))
    sensor.SetReference('TH1')
    sensor.SetValue('100k NTC 4250K')
    sensor.Reference().SetVisible(False)
    sensor.Value().SetVisible(False)
    set_board_field(sensor, 'Manufacturer', 'Murata')
    set_board_field(sensor, 'MPN', 'NCU15WF104F6SRC')
    sense = pcb.NETINFO_ITEM(board, 'THERM_NTC')
    board.Add(sense)
    for pad in sensor.Pads():
        pad.SetNet(sense if pad.GetNumber() == '1' else board.FindNet('GND'))

    # Restore C59 ground after taking out its former connection through the U42 land.
    draw(board, 'GND', pcb.B_Cu, .125, (113.16, 99.25), (113.52, 99.25),
         (113.87, 99.60), (113.87, 99.84), (113.91, 99.88), (114.86, 99.88))
    draw(board, 'GND', pcb.B_Cu, .15, (115.26, 100.50), (115.26, 100.28), (114.86, 99.88))
    pcb.SaveBoard(str(output / 'local-placement.kicad_pcb'), board)
    for extension in ('.kicad_pro', '.kicad_dru'):
        shutil.copyfile(SOURCE / ('x61_accel' + extension), output / ('local-placement' + extension))
    shutil.copyfile(SOURCE / 'fp-lib-table', output / 'fp-lib-table')
    shutil.copytree(SOURCE / 'x61.pretty', output / 'x61.pretty', dirs_exist_ok=True)


if __name__ == '__main__':
    main()
