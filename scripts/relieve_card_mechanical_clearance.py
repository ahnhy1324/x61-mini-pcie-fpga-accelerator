"""Relieve the A3 insertion-edge and fastener clearances with local 0402 moves."""

import argparse
from pathlib import Path
import shutil

import pcbnew as pcb

from stage_card_direct_monitor import coords, draw


MOVES = {
    'R22': (
        (101.4, 114.6), (101.4, 114.54), (
            ('1', 'IO_1V8', .125, (101.935673, 113.554327), ((101.875673, 113.554327),)),
            ('2', 'DONE', .125, (101.4, 116.11), ()),
        ),
    ),
    'R133': (
        (101.7, 76.715), (101.7, 76.815), (
            ('1', 'USB_AUX3V3', .1, (102.175, 76.7), ((102.095, 76.7),)),
            ('2', 'USB_BUCK_PG', .1, (101.9, 78.225), ((101.9, 77.525),)),
        ),
    ),
}


def move_passives(board):
    for reference, (old_position, new_position, routes) in MOVES.items():
        part = board.FindFootprintByReference(reference)
        assert part.IsFlipped() and coords(part.GetPosition()) == old_position
        old_lands = {str(pad.GetNumber()): (coords(pad.GetPosition()), pad.GetNetname()) for pad in part.Pads()}
        part.SetPosition(pcb.VECTOR2I(*(pcb.FromMM(value) for value in new_position)))
        new_lands = {str(pad.GetNumber()): coords(pad.GetPosition()) for pad in part.Pads()}
        for number, net, width, connection, _ in routes:
            old_land, old_net = old_lands[number]
            assert old_net == net
            old_segment = {old_land, connection}
            matching = [
                track for track in board.GetTracks()
                if track.Type() == pcb.PCB_TRACE_T and track.GetLayer() == pcb.B_Cu
                and track.GetNetname() == net and pcb.ToMM(track.GetWidth()) == width
                and {coords(track.GetStart()), coords(track.GetEnd())} == old_segment
            ]
            assert len(matching) == 1, (reference, number, old_segment)
            board.Delete(matching[0])
        for number, net, width, connection, corners in routes:
            draw(board, net, pcb.B_Cu, width, new_lands[number], *corners, connection)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='A3 review project directory')
    parser.add_argument('target', type=Path, help='New project directory')
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error('Select a different directory for the new project.')
    args.target.mkdir(parents=True, exist_ok=True)
    for item in args.source.iterdir():
        if item.suffix in ('.kicad_sch', '.kicad_sym', '.kicad_pro', '.kicad_dru') or item.name in (
            'sym-lib-table', 'fp-lib-table'
        ):
            shutil.copy2(item, args.target / item.name)
    shutil.copytree(args.source / 'x61.pretty', args.target / 'x61.pretty', dirs_exist_ok=True)
    name = 'x61_accel.kicad_pcb'
    board = pcb.LoadBoard(str(args.source / name))
    move_passives(board)
    target = str(args.target / name)
    pcb.SaveBoard(target, board)
    board = pcb.LoadBoard(target)
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(target, board)


if __name__ == '__main__':
    main()
