"""Inspect explicit, unrouted damper placements on a copy of the A3 board."""

import argparse
from pathlib import Path

import pcbnew as p


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb'
# Positive land is to the left at 0 degrees and below at 90 degrees.
PLACEMENTS = {
    'C158': ('SERDES_1V1', (116.8, 89.2), 0),
    'C159': ('RX_1V1', (112.0, 115.8), 0),
    'C160': ('TX_1V1', (125.8, 104.2), 90),
}


def vector(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def stage(board, ref, net, center, degrees):
    cap = p.FOOTPRINT(board)
    board.Add(cap)
    cap.SetLayer(p.F_Cu)
    cap.SetAttributes(p.FP_SMD)
    cap.SetReference(ref)
    cap.SetValue('T58A0107M6R3C0200 · REVIEW')
    cap.SetFPID(p.LIB_ID('x61', 'Vishay_T58_A0_3216'))
    cap.Value().SetVisible(False)
    cap.Reference().SetLayer(p.F_Fab)
    cap.Reference().SetTextSize(vector(.80, .80))
    cap.Reference().SetTextThickness(p.FromMM(.12))
    for layer, width, x, y in ((p.F_CrtYd, .05, 2.13, 1.15), (p.F_Fab, .10, 1.60, .80)):
        shape = p.PCB_SHAPE(cap)
        shape.SetShape(p.SHAPE_T_RECT)
        shape.SetStart(vector(-x, -y))
        shape.SetEnd(vector(x, y))
        shape.SetWidth(p.FromMM(width))
        shape.SetLayer(layer)
        cap.Add(shape)
    for start, end in [((-2.02, -.80), (-2.02, .80)), ((-2.02, -.80), (-1.77, -.80))]:
        mark = p.PCB_SHAPE(cap)
        mark.SetShape(p.SHAPE_T_SEGMENT)
        mark.SetStart(vector(*start))
        mark.SetEnd(vector(*end))
        mark.SetWidth(p.FromMM(.12))
        mark.SetLayer(p.F_Fab)
        cap.Add(mark)
    for number, offset, name in [('1', -1.355, net), ('2', 1.355, 'GND')]:
        pad = p.PAD(cap)
        pad.SetAttribute(p.PAD_ATTRIB_SMD)
        pad.SetShape(p.PAD_SHAPE_RECT)
        pad.SetLayerSet(p.PAD.SMDMask())
        pad.SetNumber(number)
        pad.SetSize(vector(1.06, 1.19))
        pad.SetPosition(vector(offset, 0))
        pad.SetNet(board.FindNet(name))
        cap.Add(pad)
    cap.SetOrientationDegrees(degrees)
    cap.SetPosition(vector(*center))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    target = args.output.resolve()
    if not target.is_relative_to(ROOT / 'build'):
        parser.error('output must stay in build/')
    target.parent.mkdir(parents=True, exist_ok=True)
    board = p.LoadBoard(str(SOURCE))
    for ref, (net, center, angle) in PLACEMENTS.items():
        stage(board, ref, net, center, angle)
    annotation = p.PCB_TEXT(board)
    annotation.SetText('A3 damper placement study - unrouted')
    annotation.SetLayer(p.Dwgs_User)
    annotation.SetPosition(vector(115, 68))
    annotation.SetTextSize(vector(.90, .90))
    board.Add(annotation)
    p.SaveBoard(str(target), board)


if __name__ == '__main__':
    main()
