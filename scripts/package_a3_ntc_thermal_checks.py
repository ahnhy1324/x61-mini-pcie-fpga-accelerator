"""Prepare A3 NTC prototype thermal checks from the PCB, netlist, BOM and CAM."""

import csv
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from html import escape
from io import BytesIO, StringIO
from pathlib import Path

import pcbnew as pcb

from audit_card_environment import xy
from build_card_rfq import csv_bytes
from check_a3_bare_board_test import aperture_shape, read_gerber
from check_a3_power_probes import pad_inventory, probe_geometry
from check_a3_stencil import Flash, MM
from check_a3_thermal_captures import NTC_COLUMNS, NTC_PROFILES, NTC_WAVEFORM_COLUMNS, TARGET
from check_card_core_monitor_connectivity import read_netlist
from stage_a3_ntc_push_pull import analyze


GUIDE = 'docs/manufacturing/a3-ntc-thermal-first-article.md'
MAP = 'A3-NTC-thermal-probe-map.svg'
DEVICES = {
    'TH1': 'NCU15WF104F6SRC', 'U45': 'TLV1812DSGR', 'U44': 'TPS3897ADRYR',
    'U4': 'TPS62825ADMQR', 'C171': 'GRM1555C1H331FA01D', 'R172': 'ERJ-2RKF4643X',
    'R173': 'RT0402BRD0757K6L',
}
PROBES = {
    'C151.1': 'VIN_PROTECTED', 'C151.2': 'GND',
    'R178.1': 'THERM_COOL', 'R178.2': 'GND',
    'R179.1': 'THERM_WARM', 'R179.2': 'GND',
    'U4.1': 'INPUT_OK', 'C8.2': 'GND',
    'C74.1': 'IO_1V8', 'C74.2': 'GND',
    'TP35.1': 'INPUT_OK', 'TP9.1': 'IO_1V8', 'TP7.1': 'VIN_PROTECTED', 'TP11.1': 'GND',
    'TP1.1': 'PROGRAM_N', 'TP3.1': 'DONE',
}
CHANNELS = {
    'vin_protected_v': ('C151.1', 'C151.2'),
    'therm_cool_v': ('R178.1', 'R178.2'),
    'therm_warm_v': ('R179.1', 'R179.2'),
    'u4_en_v': ('U4.1', 'C8.2'),
    'io_1v8_v': ('C74.1', 'C74.2'),
}


def checks(board, files):
    nets, _ = read_netlist(BytesIO(files['Checks/net.xml']))
    bom_rows = csv.DictReader(StringIO(files['Assembly/A3-NTC-BOM-QUOTATION.csv'].decode('utf-8-sig')))
    quote = {ref: row for row in bom_rows for ref in row['Reference'].replace(',', ' ').split()}
    for ref, mpn in DEVICES.items():
        assert quote[ref]['DNP'] == '' and quote[ref]['Quote MPN'] == mpn, ref
    for net, pins in {
        'THERM_COOL': {'U45.1', 'U44.3', 'R172.1', 'R178.1'},
        'THERM_WARM': {'U45.7', 'U44.1', 'R179.1'},
        'THERM_NTC': {'TH1.1', 'R172.2', 'U45.3', 'U45.6'},
        'THERM_HOT_REF': {'U45.2', 'R173.2'},
        'VIN_PROTECTED': {'U45.8', 'U44.6', 'R173.1'},
        'CT_THERMAL_OK': {'C171.1', 'U44.5'},
    }.items():
        assert {tuple(pin.split('.')) for pin in pins} <= nets[net], net
    probes = probe_geometry(board, pad_inventory(board), PROBES.items())
    assert tuple(CHANNELS) == NTC_WAVEFORM_COLUMNS[1:]
    for side in ('F', 'B'):
        # Convert Gerber Y up to KiCad Y down only when matching the flash center.
        layers = {layer: {(round(f.x, 6), round(-f.y, 6), tuple(f.attrs.get(tag, ())[:length])): f
                          for item in read_gerber(files, f'{side}_{layer}') if isinstance(item, Flash)
                          and (f := item.converted(MM)).polarity_dark}
                  for layer, tag, length in (('Cu', '.P', 2), ('Mask', '.C', 1))}
        for pin, row in probes.items():
            if row['face'] != side + '.Cu':
                continue
            ref, number = pin.split('.')
            assert (ref, number) in nets[row['net']], pin
            point = row['xy_mm']
            cu = aperture_shape(layers['Cu'][(*point, (ref, number))])
            mask = aperture_shape(layers['Mask'][(*point, (ref,))])
            exposed = cu.intersection(mask).area
            assert exposed > .03, pin
            row['bare_exposed_copper_mm2'] = round(exposed, 6)
    centers = {}
    for ref in ('U1', 'TH1'):
        fp = board.FindFootprintByReference(ref)
        centers[ref] = {'face': board.GetLayerName(fp.GetLayer()), 'xy_mm': xy(fp.GetPosition())}
    assert (centers['U1']['face'], centers['TH1']['face']) == ('F.Cu', 'B.Cu')
    resistor = board.FindFootprintByReference('R173')
    option = {'face': board.GetLayerName(resistor.GetLayer()), 'xy_mm': xy(resistor.GetPosition()),
              'alternate_MPN': 'RT0402BRD0771K5L'}
    profiles = {}
    for (profile, (early, late)), ohms in zip(NTC_PROFILES.items(), (57_600, 71_500), strict=True):
        model = analyze(hot_divider_top_ohms=ohms)
        trip = model['temperatures']['hot_off']
        resolution = Decimal('.01') if ohms == 57_600 else Decimal('.1')
        assert (early, late) == (Decimal(str(trip['min_C'])).quantize(resolution, rounding=ROUND_FLOOR),
                                 Decimal(str(trip['max_C'])).quantize(resolution, rounding=ROUND_CEILING))
        profiles[profile] = {'R173_ohms': ohms, 'model_corners': model['corners'],
                             'thresholds_c': model['temperatures'], 'early_late_trip_limits_c': [float(early), float(late)],
                             'protection_budget_c': float(TARGET - late)}
    return {'scope': 'CAD, netlist, fitted parts, and bare Gerber contact areas',
            'contact_channels': CHANNELS, 'probes': probes, 'thermocouple_centers': centers,
            'R173': option, 'verified_fitted_parts': DEVICES, 'profiles': profiles,
            'junction_target_c': float(TARGET)}


def render(board, report):
    outline = pcb.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline) and outline.OutlineCount() == 1
    loop = outline.COutline(0)
    border = [xy(loop.CPoint(i)) for i in range(loop.PointCount())]
    colors = {'thermal': '#a44320', 'logic': '#5b4382', 'power': '#145b77', 'rework': '#146650'}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 711" width="1520" height="711"'
           ' role="img" aria-labelledby="title desc">',
           '<title id="title">A3 NTC first-article thermal measurement map</title>',
           '<desc id="desc">The underside view is mirrored left to right. Dots show actual CAD pad locations.</desc>',
           '<rect width="1520" height="711" fill="#eef3f7"/>']

    def text(x, y, label, *, size=17, color='#263a50', weight=500, anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}"'
                   f' fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(label)}</text>')

    text(28, 43, 'A3 NTC thermal test points', size=30, weight=700)
    text(29, 71, 'Views from outside the card · underside mirrored left to right', color='#49647a')
    callouts = {
        'F': [
            ('U4.1', 'U4.1  Regulator EN', 'logic', 'left', 194),
            ('C8.2', 'C8.2  EN return', 'power', 'left', 229),
            ('TP11.1', 'TP11  Ground', 'power', 'left', 270),
            ('TP3.1', 'TP3  DONE', 'logic', 'left', 320),
            ('TP7.1', 'TP7  Protected input', 'power', 'left', 394),
            ('TP9.1', 'TP9  I/O 1.8 V check', 'power', 'left', 447),
            ('TP1.1', 'TP1  PROGRAM_N', 'logic', 'left', 510),
            ('U1', 'U1  Thermocouple', 'thermal', 'right', 367),
            ('R178.1', 'R178.1 / .2  High-temp gate', 'logic', 'right', 418),
            ('TP35.1', 'TP35  INPUT_OK', 'logic', 'right', 493),
        ],
        'B': [
            ('C151.1', 'C151.1 / .2  Protected input', 'power', 'left', 278),
            ('R173', 'R173  Trip setting', 'rework', 'left', 347),
            ('TH1', 'TH1  Thermocouple', 'thermal', 'left', 403),
            ('C74.1', 'C74.1 / .2  I/O 1.8 V', 'power', 'right', 426),
            ('R179.1', 'R179.1 / .2  Low-temp gate', 'logic', 'right', 479),
        ],
    }
    lookup = {**report['probes'], **report['thermocouple_centers'], 'R173': report['R173']}
    for side, x0, title in (('F', 24, 'TOP · COMPONENT SIDE'), ('B', 772, 'UNDERSIDE · MIRRORED')):
        svg.append(f'<rect x="{x0}" y="96" width="724" height="544" rx="9" fill="white" stroke="#cbd8e3"/>')
        text(x0 + 21, 130, title, size=16, weight=700)
        left = x0 + 213
        right = left + 30 * 9.4

        def pos(point):
            x, y = point
            return left + 9.4 * (x - 100 if side == 'F' else 130 - x), 147 + 9.4 * (y - 70)

        outline_points = ' '.join(f'{x:.2f},{y:.2f}' for x, y in map(pos, border))
        svg.append(f'<polygon points="{outline_points}" stroke="#6c9390" fill="#edf4f0" stroke-width="1.5"/>')
        edge = board.FindFootprintByReference('J1')
        face = pcb.F_Cu if side == 'F' else pcb.B_Cu
        for pad in edge.Pads():
            x, y = pos(xy(pad.GetPosition()))
            if pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{4.7 * pcb.ToMM(pad.GetDrillSize().x):.2f}"'
                           ' fill="white" stroke="#6c9390"/>')
            elif pad.IsOnLayer(face):
                svg.append(f'<path d="M{x:.2f},{y-14:.2f}v28" stroke="#b4853f" stroke-width="3"/>')
        cx, cy = pos(lookup['U1']['xy_mm'])
        dashed = ' stroke-dasharray="4 3"' if side == 'B' else ''
        svg.append(f'<rect x="{cx-79.9}" y="{cy-79.9}" width="159.8" height="159.8"'
                   f' stroke="#94aca7" fill="#e1ede8"{dashed}/>')
        for ref, label, kind, lane, ty in callouts[side]:
            color = colors[kind]
            assert lookup[ref]['face'] == side + '.Cu', ref
            point = lookup[ref]['xy_mm']
            px, py = pos(point)
            edge, tx, anchor = (left-7, left-17, 'end') if lane == 'left' else (right+7, right+17, 'start')
            dx = -4 if lane == 'left' else 4
            svg.append(f'<path d="M{px:.2f},{py:.2f} L{edge},{ty-5} H{edge+dx}"'
                       f' fill="none" stroke="{color}" stroke-width="1.15"/>')
            svg.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4.5" fill="{color}" stroke="white"/>')
            if ' / .2' in label:
                gx, gy = pos(lookup[ref.split('.')[0] + '.2']['xy_mm'])
                svg.append(f'<circle cx="{gx:.2f}" cy="{gy:.2f}" r="3" fill="white" stroke="{color}"/>')
            text(tx, ty, label, size=14, color=color, anchor=anchor, weight=600)
    text(29, 670, 'Orange · thermocouple     Purple · logic     Blue · supply / return     Green · resistor rework', size=15)
    text(29, 694, 'Filled dot · measurement point     Open dot · local return for paired measurements', size=14,
         color='#49647a')
    return ('\n'.join([*svg, '</svg>', ''])).encode('utf-8')


def add_thermal_checks(files, board, root, json_bytes):
    report = checks(board, files)
    files['Checks/A3-NTC-thermal-probes.json'] = json_bytes(report)
    files['Checks/A3-NTC-thermal-temperatures.csv'] = csv_bytes(NTC_COLUMNS, [])
    files['Checks/A3-NTC-thermal-inhibit-waveform.csv'] = csv_bytes(NTC_WAVEFORM_COLUMNS, [])
    files['Drawings/' + MAP] = render(board, report)
    files['Checks/A3-NTC-thermal-first-article.md'] = (root / GUIDE).read_bytes()
    files['Checks/check_a3_thermal_captures.py'] = (root / 'scripts/check_a3_thermal_captures.py').read_bytes()
