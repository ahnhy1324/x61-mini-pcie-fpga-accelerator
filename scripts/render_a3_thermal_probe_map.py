"""Render the current A3 thermocouple and electrical probe locations from KiCad."""
import argparse
from hashlib import sha256
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

import pcbnew as pcb


def render(board_path):
    board = pcb.LoadBoard(str(board_path))
    polygon = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(polygon) and polygon.OutlineCount() == 1
    outline = polygon.COutline(0)
    digest = sha256(board_path.read_bytes()).hexdigest()

    def xy(vec):
        return pcb.ToMM(vec.x), pcb.ToMM(vec.y)

    boundary = [xy(outline.CPoint(i)) for i in range(outline.PointCount())]
    svg = Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'viewBox': '0 0 1540 755',
                          'width': '1540', 'height': '755',
                          'role': 'img', 'aria-labelledby': 'title description'})
    SubElement(svg, 'title', {'id': 'title'}).text = 'A3 thermal and power probe locations'
    SubElement(svg, 'desc', {'id': 'description'}).text = (
        'Two faces viewed from outside. The underside view is mirrored left-to-right. '
        'U1 and U42 share the same coordinates on opposite faces. KiCad PCB SHA-256 ' + digest)

    def draw(tag, **attributes):
        return SubElement(svg, tag, {key.replace('_', '-'): str(value) for key, value in attributes.items()})

    def label(x, y, value, size=16, color='#182d42', bold=False):
        draw('text', x=x, y=y, fill=color, font_family='Segoe UI,Arial,sans-serif',
             font_size=size, font_weight=600 if bold else 400).text = value

    draw('rect', x=0, y=0, width=1540, height=755, fill='#f3f6fa')
    label(28, 43, 'A3  |  Thermal and power probe locations', 31, bold=True)
    label(29, 70, 'Bare-board coordinates (mm) · underside mirrored left-to-right', 16, '#486077')
    scale = 10
    colors = {'thermal': '#b44821', 'power': '#16648a', 'logic': '#644592', 'ground': '#46596b'}
    sensor = board.FindFootprintByReference('U42')
    supervisor = board.FindFootprintByReference('U44')
    thermal_signal_probes = [
        ('R167', '2', 'THERMAL_FAULT_H', 'R167.2 · sensor output', 'logic', 1323, 452),
        ('C169', '2', 'GND', 'C169.2 · signal return', 'ground', 1323, 474),
        ('U44', '4', 'INPUT_OK', 'U44.4 · INPUT_OK', 'logic', 1323, 497),
        ('R23', '2', 'SPI_CS_N', 'R23.2 · SPI CS#', 'logic', 970, 480),
        ('C22', '1', 'IO_1V8', 'C22.1 · Flash 1.8 V', 'power', 1323, 535),
        ('C74', '1', 'IO_1V8', 'C74.1 · FPGA I/O rail', 'power', 970, 565),
        ('C74', '2', 'GND', 'C74.2 · I/O rail return', 'ground', 970, 588),
        ('C151', '2', 'GND', 'C151.2 · sensor supply return', 'ground', 970, 420),
    ] if supervisor else [
        ('C166', '1', 'CT_VIN_MONITOR', 'C166.1 · CT2', 'logic', 1323, 410),
    ]
    faces = [
        (False, 196, 'Top view · U1', [
            ('U4', '1', 'INPUT_OK', 'U4.1 · regulator enable', 'logic', 166, 211),
            ('C8', '2', 'GND', 'C8.2 · enable probe return', 'ground', 166, 241),
            ('U1', None, None, 'Package-center thermocouple', 'thermal', 529, 415),
            ('TP11', '1', 'GND', 'TP11 · signal reference', 'ground', 166, 276),
            ('TP5', '1', 'ALL_RAILS_OK', 'TP5 · ALL_RAILS_OK', 'logic', 166, 344),
            ('TP7', '1', 'VIN_PROTECTED', 'TP7 · VIN_PROTECTED', 'power', 166, 390),
            ('TP9', '1', 'IO_1V8', 'TP9 · IO_1V8', 'power', 166, 445),
            ('TP1', '1', 'PROGRAM_N', 'TP1 · PROGRAM_N', 'logic', 166, 495),
            ('TP2', '1', 'INIT_N', 'TP2 · INIT_N', 'logic', 166, 307),
            ('TP3', '1', 'DONE', 'TP3 · DONE', 'logic', 166, 327),
            ('TP33', '1', 'SELECTED_3V3', 'TP33 · SELECTED_3V3', 'power', 529, 469),
            ('TP35', '1', 'INPUT_OK', 'TP35 · INPUT_OK', 'logic', 529, 520),
            ('TP6', '1', 'INPUT_FAULT_N', 'TP6 · INPUT_FAULT_N', 'logic', 529, 571),
            ('TP36', '1', 'IO_OK', 'TP36 · IO_OK', 'logic', 529, 552),
            ('TP37', '1', 'CORE_GROUP_OK', 'TP37 · CORE_GROUP_OK', 'logic', 529, 592),
            ('TP38', '1', 'AUX_GROUP_OK', 'TP38 · AUX_GROUP_OK', 'logic', 529, 614),
            ('R4', '2', 'PERST_1V8_N', 'R4.2 · FPGA PERST#', 'logic', 166, 590),
        ]),
        (True, 1000, 'Underside view · U42', [
            ('U32', None, None, 'U32 · USB buck temperature', 'thermal', 1323, 191),
            ('U11', None, None, 'U11 · USB bridge temperature', 'thermal', 970, 269),
            ('U20', None, None, 'U20 · input monitor', 'logic', 1323, 323),
            ('C147', '1', 'CT_VIN_MONITOR', 'C147.1 · CT2', 'logic', 1323, 366),
            *thermal_signal_probes,
            ('U42', None, None, 'Sensor-center thermocouple', 'thermal', 970, 399),
            ('C151', '1', 'VIN_PROTECTED', 'C151.1 · local U42 supply', 'power', 970, 443),
            ('C134', '1', 'SLOT_3V3', 'C134.1 · slot input', 'power', 970, 522),
        ]),
    ]
    fpga = board.FindFootprintByReference('U1')
    center = xy(fpga.GetPosition())
    assert center == xy(sensor.GetPosition())
    for back, left, heading, points in faces:
        label(left, 109, heading, 19, bold=True)

        def pos(point):
            x, y = point
            return left + (130 - x if back else x - 100) * scale, 126 + (y - 70) * scale

        draw('polygon', points=' '.join(f'{x:.3f},{y:.3f}' for x, y in map(pos, boundary)),
             fill='#e8f0ee', stroke='#327361', stroke_width=1.5)
        # BG381 nominal package envelope, projected to the opposite face.
        cx, cy = pos(xy(fpga.GetPosition()))
        attrs = {'stroke-dasharray': '5 4'} if back else {}
        SubElement(svg, 'rect', {**attrs, 'x': str(cx-85), 'y': str(cy-85), 'width': '170', 'height': '170',
                                'fill': 'none' if back else '#d2e2da', 'stroke': '#527f70'})
        label(cx-73, cy-63, 'U1 17 × 17 mm' if not back else 'U1 projection', 14, '#43675e')
        for fp in board.GetFootprints():
            if (fp.GetLayer() == pcb.B_Cu) != back or fp.GetReference() in ('U1', 'J1'):
                continue
            x, y = pos(xy(fp.GetPosition()))
            draw('circle', cx=x, cy=y, r=1.5, fill='#9cadb1', opacity=.7)
        for ref, pin, net, purpose, role, lx, ly in points:
            fp = board.FindFootprintByReference(ref)
            assert fp.GetLayer() == (pcb.B_Cu if back else pcb.F_Cu), ref
            if pin:
                pad = fp.FindPadByNumber(pin)
                assert pad.GetNetname() == net, (ref, pin, net)
                coordinate = xy(pad.GetPosition())
            else:
                coordinate = xy(fp.GetPosition())
            x, y = pos(coordinate)
            color = colors[role]
            left_label = lx < left
            elbow = left-13 if left_label else left+313
            end = lx+4 if left_label else lx-6
            draw('polyline', points=f'{x},{y} {elbow},{ly-4} {end},{ly-4}', fill='none',
                 stroke=color, stroke_width=1.1)
            draw('circle', cx=x, cy=y, r=4.3, fill=color, stroke='#fff', stroke_width=1.3)
            item = draw('text', x=lx, y=ly, fill=color, font_family='Segoe UI,Arial,sans-serif', font_size=13,
                        font_weight=600, text_anchor='end' if left_label else 'start')
            item.text = purpose
        label(left+83, 660, 'Mini PCIe contacts', 15, '#486077')
    label(28, 705, 'Orange · thermocouple     Blue · supply     Purple · logic / timing     Gray · GND', 17)
    label(28, 732, f'U1 and U42 share the ({center[0]:.2f}, {center[1]:.2f}) mm center on opposite faces. Check installed probe clearance.', 15, '#486077')
    return tostring(svg, encoding='unicode') + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.board), encoding='utf-8', newline='\n')
