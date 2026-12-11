"""Apply the reviewed silkscreen positions to a copy of either first article."""

import argparse
from pathlib import Path

import pcbnew as pcb


A3_LEGENDS = {
    'PRG': (104.35, 108.30), 'UEN': (128.01, 99.95), 'FLT': (119.47, 114.325),
    'CC1': (105.70, 103.70), 'CC2': (125.93, 86.90),
}
A3_REFERENCES = {'R32': (111.55, 85.35), 'U14': (116.58, 90.70), 'U6': (109.85, 109.14)}
B1_REFERENCES = {
    'JH1': (82.0, 149.8), 'JH2': (174.0, 149.8), 'JC1': (200.8, 136.8),
    'C8': (94.2, 145.1), 'R33': (206.7, 145.62), 'R21': (206.5, 155.2),
}
B1_DET_WAKE = {
    'TP3 M_WAKE_N': ('TP3', 'M_DET_WAKE'), 'TP6 C_WAKE_N': ('TP6', 'C_DET_WAKE'),
}


def move(item, position):
    item.SetPosition(pcb.VECTOR2I(*(pcb.FromMM(value) for value in position)))


def revise(board, kind):
    legends = {item.GetText(): item for item in board.GetDrawings() if isinstance(item, pcb.PCB_TEXT)
               and item.GetLayer() in (pcb.F_SilkS, pcb.B_SilkS) and item.IsVisible()}
    refs = A3_REFERENCES if kind == 'a3' else B1_REFERENCES
    for ref, position in refs.items():
        text = board.FindFootprintByReference(ref).Reference()
        assert text.IsVisible()
        move(text, position)
        if kind == 'a3':
            text.SetTextThickness(pcb.FromMM(.15))
    if kind == 'a3':
        assert board.FindFootprintByReference('TH1')
        for label, position in A3_LEGENDS.items():
            move(legends[label], position)
        for pin, ref, net in ((1, 'TP14', 'USB_CC_HIGH_N'), (2, 'TP15', 'USB_CC_OUT2')):
            assert {pad.GetNetname() for pad in board.FindFootprintByReference(ref).Pads()} == {net}
            legends[f'CC{pin}'].SetText(f'OUT{pin}')
        for text in legends.values():
            text.SetTextThickness(pcb.FromMM(.15))
    else:
        for old, (ref, signal) in B1_DET_WAKE.items():
            probe = board.FindFootprintByReference(ref)
            assert {pad.GetNetname().rsplit('/', 1)[-1] for pad in probe.Pads()} == {signal}
            legends[old].SetText(f'{ref} {signal}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('kind', choices=('a3', 'b1'))
    cli.add_argument('source', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    if args.source.resolve() == args.output.resolve():
        cli.error('use a distinct output so the previous board remains available for comparison')
    board = pcb.LoadBoard(str(args.source))
    revise(board, args.kind)
    assert pcb.SaveBoard(str(args.output), board)
