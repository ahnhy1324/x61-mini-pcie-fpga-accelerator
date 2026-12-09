"""Recover the IPC-D-356 via mask field from KiCad's board settings.

Run with the Python interpreter that provides pcbnew. KiCad 9.0.7 writes
the via mask bits into an uninitialized integer. Preserve every other field.
"""

import argparse
from pathlib import Path
import re
import subprocess


VIA_RECORD = re.compile(rb'A\d{2}X([+-]\d{6})Y([+-]\d{6})X\d{4}Y\d{4}R\d{3}S-?\d+ *')


def repair(board_path, data):
    import pcbnew

    board = pcbnew.LoadBoard(str(board_path))
    origin = board.GetDesignSettings().GetAuxOrigin()
    decimil = pcbnew.FromMM(0.00254)

    def position(value):
        return (abs(value) + decimil // 2) // decimil * (-1 if value < 0 else 1)

    via_masks = {}
    for via in board.GetTracks():
        if via.Type() != pcbnew.PCB_VIA_T:
            continue
        loc = via.GetPosition()
        key = position(loc.x - origin.x), position(origin.y - loc.y)
        if key in via_masks:
            raise ValueError(f'IPC-D-356 via coordinates are ambiguous at {key}')
        via_masks[key] = int(via.IsTented(pcbnew.F_Mask)) + 2 * int(via.IsTented(pcbnew.B_Mask))

    records = data.splitlines(keepends=True)
    if not data.startswith(b'P  CODE ') or not data.rstrip().endswith(b'999'):
        raise ValueError('Expected a complete KiCad IPC-D-356 file')

    for index, source in enumerate(records):
        if source[:3] not in (b'307', b'317') or source[20:32] != b'VIA        M':
            continue
        record = source.rstrip(b'\r\n')
        match = VIA_RECORD.fullmatch(record[38:])
        if match is None:
            raise ValueError(f'Unrecognized IPC-D-356 via record on line {index + 1}')
        key = tuple(map(int, match.groups()))
        if key not in via_masks:
            raise ValueError(f'Unmatched IPC-D-356 via at {key}')
        mask = via_masks.pop(key)
        records[index] = record[:71] + f'S{mask}'.encode('ascii') + source[len(record):]

    if via_masks:
        raise ValueError(f'{len(via_masks)} PCB vias are missing from the IPC-D-356 file')
    return b''.join(records)


def repair_with_kicad(kicad_cli, board, ipc, interpreter=None):
    default_python = 'python.exe' if Path(kicad_cli).suffix.lower() == '.exe' else 'python3'
    python = interpreter or Path(kicad_cli).with_name(default_python)
    if interpreter is None and not Path(python).is_file():
        python = default_python
    subprocess.run([str(python), str(Path(__file__).resolve()), str(board), str(ipc)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('ipc', type=Path)
    args = parser.parse_args()
    args.ipc.write_bytes(repair(args.board, args.ipc.read_bytes()))
