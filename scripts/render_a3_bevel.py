"""Render the CAM review drawing from the A3 Gerber and PCB edge audit."""
import argparse
from html import escape
import json
from pathlib import Path
from xml.etree import ElementTree


def render(audit):
    y_edge = audit['leading_edge_cam_Y_mm']
    spans = audit['bevel_spans_cam_X_mm']
    key = audit['key_profile_cam']
    process = audit['bevel_process_screen']
    angle_lo, angle_hi = process['angle_from_board_face_deg']
    run_lo, run_hi = process['project_bevel_run_screen_mm_each_face']
    thick_lo, thick_hi = audit['contact_finished_acceptance_mm']
    planned_run = process['project_bevel_run_target_mm_each_face']
    setback = process['finished_setback_max_mm']
    edge_clearance = process['minimum_inner_copper_clearance_to_leading_edge_mm']
    allowance = process['remaining_recession_budget_after_0p20_mm_cut_mm']

    sequence = audit.get('continuous_bevel_before_key_routing')
    height = 1550 if sequence else 1220
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="@HEIGHT@"
 viewBox="0 0 1260 @HEIGHT@" role="img" aria-labelledby="title description">
<title id="title">X61 A3 Mini Card contact edge and beveled profile</title>
<desc id="description">Both contact banks and the key in native CAM coordinates. The lower panels show
the per-face bevel run, finished setback, and dimensions required for a fabrication review.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto-start-reverse">
<path d="M0 0 L8 4 L0 8 Z" fill="#19374d"/></marker></defs>
<style>
text{font-family:Arial, sans-serif;fill:#19374d}.title{font-weight:700;font-size:34px}
.head{font-weight:700;font-size:24px}.note{font-size:19px}.small{font-size:16px}
.axis{stroke:#71899b;stroke-width:1.45;fill:none}.dim{stroke:#19374d;stroke-width:1.6;fill:none;marker-start:url(#arrow);marker-end:url(#arrow)}
.datum{stroke:#71899b;stroke-width:1.4;stroke-dasharray:5 4;fill:none}.copper{fill:#e3a735;stroke:#854c03;stroke-width:.7}
</style><rect width="1260" height="@HEIGHT@" fill="#f0f4f7"/>
<rect x="28" y="106" width="1204" height="548" rx="10" fill="#fff" stroke="#c5d3de"/>
<rect x="28" y="680" width="710" height="446" rx="10" fill="#fff" stroke="#c5d3de"/>
<rect x="758" y="680" width="474" height="446" rx="10" fill="#fff" stroke="#c5d3de"/>
'''.replace('@HEIGHT@', str(height))]

    def label(x, y, value, style='note'):
        parts.append(f'<text x="{x}" y="{y}" class="{style}">{escape(value)}</text>')

    def line(x1, y1, x2, y2, style='axis'):
        parts.append(f'<path d="M{x1:.3f},{y1:.3f} L{x2:.3f},{y2:.3f}" class="{style}"/>')

    label(38, 49, 'A3 contact edge and key', 'title')
    if sequence:
        label(40, 81, 'Low-profile A3 · TPS259470A / TMP303C / TPS3898A · dimensions in mm')
    else:
        label(40, 81, f'CAM quote and first-article review    ·    PCB {audit["source_PCB_sha256"][:12]}    ·    mm')

    def px(v):
        return 145 + (v - spans[0][0]) * 31

    for index, (face, data) in enumerate(audit['faces'].items()):
        line_y = 316 + index * 212

        def py(v):
            return line_y - (v - y_edge) * 31

        label(56, line_y - 137, face + ' · shared CAM axes, X right and Y up', 'head')
        for left, right in spans:
            parts.append(f'<rect x="{px(left)}" y="{line_y - 8}" width="{(right-left)*31:.3f}" height="8" fill="#c5e6e0"/>')
        for finger in data['fingers']:
            left = finger['cam_x_mm'] - finger['width_mm'] / 2
            y = finger['cam_y_mm'] + finger['length_mm'] / 2
            parts.append(f'<rect x="{px(left):.3f}" y="{py(y):.3f}" width="{finger["width_mm"]*31:.3f}" height="{finger["length_mm"]*31:.3f}" class="copper"/>')
        x0, x1 = (px(spans[0][1]), px(spans[1][0]))
        ky = py(key['arc_center_cam_y_mm'])
        radius = key['root_radius_mm'] * 31
        parts.append(f'<path d="M{px(spans[0][0]):.3f},{line_y} H{x0:.3f} V{ky:.3f} '
                     f'A{radius:.3f},{radius:.3f} 0 0 1 {x1:.3f},{ky:.3f} V{line_y} H{px(spans[1][1]):.3f}" '
                     'stroke="#19374d" stroke-width="2.3" fill="none"/>')
        for x in (x0, x1):
            line(x, line_y + 4, x, line_y + 28)
        line(x0, line_y + 22, x1, line_y + 22, 'dim')
        label(x1 + 12, line_y + 28, '1.50 ±0.10 key width', 'small')
        label(952, line_y - 78, f'26 fingers · 0.80 pitch', 'small')
        label(952, line_y - 54, 'Contact width 0.60 ±0.05', 'small')
        label(952, line_y - 30, 'Heel from edge 2.55 ±0.05', 'small')
        label(952, line_y - 6, 'Key depth 4.00 ±0.10, full R', 'small')
    label(55, 587, f'Bevel both faces at CAM Y = {y_edge:.2f} only in the two marked spans.', 'small')
    label(55, 614, f'CAM X {spans[0][0]:.2f}–{spans[0][1]:.2f} and {spans[1][0]:.2f}–{spans[1][1]:.2f}   ·   Key center X {key["center_cam_x_mm"]:.2f}', 'small')
    label(55, 639, 'Preserve both key walls and shoulders. Confirm cutter runout on the panel drawing.', 'small')

    label(55, 721, 'Section through a plated finger', 'head')
    label(55, 750, 'Exaggerated along insertion axis', 'small')
    top, bottom, tip, heel = 798, 984, 158, 627
    joint_top, joint_bottom = 840, 942
    join = 272
    parts.append(f'<path d="M{tip},{joint_top} L{join},{top} H{heel} V{bottom} H{join} '
                 f'L{tip},{joint_bottom} Z" fill="#dfebf2" stroke="#19374d" stroke-width="2"/>')
    parts.append(f'<path d="M{join+21},{top} H{heel-12} M{join+21},{bottom} H{heel-12}" '
                 'stroke="#bc7a12" stroke-width="7"/>')
    line(tip, joint_bottom, tip, 1083, 'datum')
    line(join, bottom, join, 1045, 'datum')
    line(join + 21, bottom, join + 21, 1083, 'datum')
    line(tip, 1022, join, 1022, 'dim')
    line(tip, 1065, join + 21, 1065, 'dim')
    label(326, 1028, f'Bevel run {planned_run:.2f} ±{process["project_bevel_run_tolerance_mm_each_face"]:.2f} per face', 'small')
    label(326, 1071, f'Finished setback ≤{setback:.2f}, measured on both faces', 'small')
    line(heel, top, 663, top)
    line(heel, bottom, 663, bottom)
    line(650, top, 650, bottom, 'dim')
    label(425, 774, f'{thick_lo:.2f}–{thick_hi:.2f} across plating', 'small')
    label(343, 860, f'{(angle_lo + angle_hi) / 2:.0f}° ±{(angle_hi - angle_lo) / 2:.0f}° from board face', 'small')
    label(343, 890, 'Hard Au ≥30 µin over Ni ≥120 µin', 'small')
    label(55, 1105, 'Measure both faces after finishing. Remove burrs from PCB and contact metal.', 'small')

    label(785, 721, 'CAM review and first article', 'head')
    label(785, 766, f'{run_lo:.2f}–{run_hi:.2f} bevel run per face', 'note')
    label(785, 792, f'At {run_hi:.2f} run, {allowance:.2f} remains for contact recession.', 'small')
    label(785, 836, f'{edge_clearance:.2f} minimum inner copper distance from edge', 'note')
    label(785, 862, f'≥{edge_clearance - run_hi:.2f} beyond the projected cut.', 'small')
    label(785, 906, '1.50 key gap between the two bevel spans', 'note')
    label(785, 932, 'Confirm the process for this gap and both shoulders.', 'small')
    label(785, 976, 'Return sections through both finger banks.', 'note')
    label(785, 1002, 'Record thickness, angle, setback and burr condition.', 'small')
    label(785, 1028, 'Measure the two bevels and key on the panel.', 'small')
    label(785, 1072, 'Keep the native Gerber profile and key arc.', 'note')
    label(785, 1098, 'Show the cutters and their approach in CAM.', 'small')
    label(38, 1171, 'PCI Express Mini Card Electromechanical Specification, Rev. 1.2, Figures 2-5 and 2-6.', 'small')
    label(38, 1197, 'Project bevel run is a quotation target. Manufacturing process confirmation remains open.', 'small')
    if sequence:
        parts.append('<rect x="28" y="1223" width="1204" height="294" rx="10" fill="#fff" stroke="#c5d3de"/>')
        label(55, 1260, 'CAM option: bevel first, then route the key', 'head')
        first, last = map(px, sequence['cam_x_mm'])
        notch_left, notch_right = px(spans[0][1]), px(spans[1][0])
        line(first, 1298, last, 1298, 'dim')
        parts.append(f'<rect x="{notch_left:.3f}" y="1285" width="{notch_right-notch_left:.3f}" height="25" '
                     'fill="#efb65b" fill-opacity=".7" stroke="#854c03"/>')
        label(952, 1305, f'{sequence["continuous_span_mm"]:.2f} mm span', 'small')
        label(55, 1342, 'One straight bevel per face while key stock is present. Route the key and shoulders to final profile.', 'small')
        label(55, 1372, 'Return tool approach, panel supports and proof of plating-lead removal. Do not leave conductive stubs.', 'small')
        label(55, 1414, 'Mask CAM: retain 26 separate apertures per face and zero paste on J1.', 'note')
        front_depth = audit['contact_mask_cam']['F.Cu']['optional_cam_windows'][0]['cases'][-1]['depth_from_leading_edge_mm']
        label(55, 1446, f'Full-depth ganged windows expose traces. A {front_depth:.2f} mm front-only rebate is a review option.', 'small')
        label(55, 1479, 'Keep the original heel openings. Use the audit coordinates and verify mask registration and contact wipe.', 'small')
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit', type=Path)
    parser.add_argument('drawing', type=Path)
    args = parser.parse_args()
    audit = json.loads(args.audit.read_bytes())
    svg = render(audit)
    ElementTree.fromstring(svg)
    args.drawing.write_text(svg, encoding='utf-8', newline='\n')
