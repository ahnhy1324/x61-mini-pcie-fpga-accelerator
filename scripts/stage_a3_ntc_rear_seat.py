"""Verify a rear comparator placement using a hand-routed JTAG control branch."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

from route_card_a3 import fill_zones_guarded
from stage_a3_ntc_push_pull import BASE, CMP, CMP_LAND, ROOT, run, stage_land
from stage_card_direct_monitor import draw, mm


def prepare(output, cli):
    # Keep a board-only trial with the U45 signal pads unassigned while
    # verifying the local placement, grounding and existing JTAG branch.
    with ZipFile(BASE) as package:
        for name in package.namelist():
            if not name.startswith('Hardware/Card/') or name.endswith(('.kicad_sch', '.kicad_sym')):
                continue
            target = output / Path(name).relative_to('Hardware/Card')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(name))
    land = stage_land(output, cli.parent.parent / 'share/kicad')
    target = output / 'x61_accel.kicad_pcb'
    project = target.with_suffix('.kicad_pro')
    original_settings = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(target))
    assert board.GetCopperLayerCount() == 8
    assert board.GetDesignSettings().m_TrackMinWidth == pcb.FromMM(.10)

    tracks = {item.m_Uuid.AsString()[:8]: item for item in board.GetTracks()}
    jtag = 'JTAG_ISOLATE_N'
    for uid in ('a881ecc0', 'bf53015d'):
        assert tracks[uid].GetNetname() == jtag
        board.Delete(tracks[uid])
    draw(board, jtag, pcb.B_Cu, .10, (129.4, 95.55), (129.4, 97.25),
         (128.9, 97.75), (127.52, 97.75), (127.2, 98.07), (127.2, 99.4))
    via = tracks['d89d7e4e']
    assert via.GetNetname() == 'GND' and via.GetPosition() == mm((127.68, 95.85))
    via.SetPosition(mm((125.50, 95.80)))

    comparator = pcb.FootprintLoad(str(land.parent), land.stem)
    comparator.SetFPID(pcb.LIB_ID(*CMP_LAND.split(':')))
    board.Add(comparator)
    comparator.Flip(comparator.GetPosition(), False)
    comparator.SetPosition(mm((127.10, 96.30)))
    comparator.SetOrientationDegrees(90)
    comparator.SetReference('U45')
    comparator.SetValue(CMP)
    comparator.Reference().SetVisible(False)
    comparator.Value().SetVisible(False)
    for pin in ('4', '9'):
        comparator.FindPadByNumber(pin).SetNet(board.FindNet('GND'))
    draw(board, 'GND', pcb.B_Cu, .125, (126.35, 97.25), (126.35, 96.56))
    draw(board, 'GND', pcb.B_Cu, .125, (127.10, 96.30), (126.00, 96.30), (125.50, 95.80))
    board.GetTitleBlock().SetTitle('A3 U45 rear placement geometry only')
    board.GetTitleBlock().SetRevision('A3 NTC placement')
    board.BuildConnectivity()
    fill_zones_guarded(board)
    try:
        pcb.SaveBoard(str(target), board)
    finally:
        project.write_bytes(original_settings)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cli', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'build'):
        parser.error('Use a trial output directory beneath build/')
    output.mkdir(parents=True, exist_ok=True)
    board = prepare(output, args.cli)
    run(args.cli, 'pcb', 'drc', '--exit-code-violations', '--format', 'json', '-o', output / 'drc.json', board)
    run(args.cli, 'pcb', 'render', '--side', 'bottom', '--width', '1900', '--height', '1500',
        '-o', output / 'rear-placement.png', board)
    step = output / 'u45-placement.step'
    run(args.cli, 'pcb', 'export', 'step', '--force', '--no-dnp', '--component-filter', 'U45', '-o', step, board)
    if "'U45'" not in step.read_text(encoding='utf-8'):
        raise ValueError('The STEP file does not contain the U45 assembly instance')


if __name__ == '__main__':
    main()
