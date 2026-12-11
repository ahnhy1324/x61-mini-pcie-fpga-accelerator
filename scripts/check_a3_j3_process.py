"""Read the A3 USB-C mounting geometry from fabrication CAM and fitted STEP."""

import csv
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import warnings
from zipfile import ZipFile

from check_a3_stencil import flash_objects, flash_polygon
from check_a3_x61_fit import bounds, read_step_instances
from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Arc, Flash, Line
from gerbonara.utils import MM
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Pnt
from shapely.geometry import LineString, box


ROOT = Path(__file__).resolve().parents[1]
BOARD_PACKAGE = ROOT / 'review/a3-60r-first-article-rfq.zip'
DRAWING = 'Drawings/A3-J3-slot-process.svg'
REPORT = 'Checks/A3-J3-slot-process.json'
INSPECTION_CSV = 'Checks/A3-J3-first-article-measurements.csv'
GUIDE_URL = ('https://www.hirose.com/en/product/p/CL0480-0513-0-00/documents?path='
             '/api/v1/products/CL0480-0513-0-00/documents/items/'
             'f514fd1d-ef00-4cf4-8bea-9bc7a4ec3a87/content?lang%3DEN#page=11')


def cam_objects(read, layer):
    return [item.converted(MM) for item in GerberFile.from_string(
        read(f'CAM/x61_accel-{layer}.gbr').decode('ascii')).objects
        if isinstance(item, (Flash, Line, Arc))]


def step_results(read, slots, fit):
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'assembly.step'
        path.write_bytes(read('Assembly/A3-60R-assembly.step'))
        laminate, components = read_step_instances(path)
    model, connector = components['J3']
    assert model == 'CX90M-16P-official'
    assert bounds(laminate) == fit['laminate_STEP_bounds_mm']
    face_z = fit['model_seating_Z_mm']['top']
    bottom_z, top_z = bounds(laminate)[2::3]
    anchors = {}
    for name, ((x, y), width, length) in slots.items():
        # Restrict the measured post to the Z interval inside the dielectric.
        # The lower shell projects below the PCB in the open receptacle notch.
        probe = BRepPrimAPI_MakeBox(gp_Pnt(x-width/2, y-length/2, bottom_z),
                                   width, length, top_z-bottom_z).Shape()
        cut = BRepAlgoAPI_Common(connector, probe)
        assert cut.IsDone() and TopExp_Explorer(cut.Shape(), TopAbs_SOLID).More(), name
        x0, y0, z0, x1, y1, _ = bounds(cut.Shape())
        assert x0 > x-width/2 and x1 < x+width/2
        assert y0 > y-length/2 and y1 < y+length/2 and z0 > bottom_z
        anchors[name] = {
            'STEP_post_projection_inside_dielectric_mm': [x0, y0, x1, y1],
            'STEP_post_tip_Z_mm': z0,
            'STEP_post_depth_from_top_seating_plane_mm': round(face_z-z0, 6),
            'STEP_post_tip_recess_from_dielectric_bottom_mm': round(z0-bottom_z, 6),
            'STEP_post_tip_recess_from_bottom_seating_plane_mm':
                round(z0-fit['model_seating_Z_mm']['bottom'], 6),
        }
    return anchors


def report(read):
    fit = json.loads(read('Checks/A3-first-article-fit.json'))
    drill_text = read('CAM/x61_accel-PTH.drl').decode('ascii')
    assert 'TF.FileFunction,Plated,1,8,PTH' in drill_text
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', '.*G90 header statement found after end of header', SyntaxWarning)
        drills = ExcellonFile.from_string(drill_text)
    routed = [obj.converted(MM) for obj in drills.objects if isinstance(obj, Line)]
    assert len(routed) == 4
    slots = {}
    for obj in routed:
        assert obj.x1 == obj.x2 and obj.tool.diameter == .5
        center = obj.x1, round((obj.y1+obj.y2)/2, 6)
        width = obj.tool.diameter
        length = round(abs(obj.y2-obj.y1)+width, 6)
        label = ('L' if center[0] < 115 else 'R') + ('F' if center[1] > -74 else 'R')
        slots[label] = (center, width, length)
    assert len(slots) == 4 and sorted(length for _, _, length in slots.values()) == [1.8, 1.8, 2.05, 2.05]
    assert sorted([[x, -y], [width, length]] for (x, y), width, length in slots.values()) == fit['J3_PTH_slots']
    anchors = step_results(read, slots, fit)
    paste = [flash_polygon(item, *key[3:]) for item, _, key, _, _ in flash_objects(
        read('CAM/x61_accel-F_Paste.gbr'))]
    outline = cam_objects(read, 'Edge_Cuts')
    front_lines = [item for item in outline if isinstance(item, Line) and
                   max(item.y1, item.y2) >= -76 and min(item.y1, item.y2) >= -76]
    notch_walls = [item for item in front_lines if item.x1 == item.x2 and
                   sorted((item.y1, item.y2)) == [-75.47, -70]]
    assert sorted(item.x1 for item in notch_walls) == [110.325, 119.675]
    back, = [item for item in front_lines if item.y1 == item.y2 == -75.72]
    assert sorted((back.x1, back.x2)) == [110.575, 119.425]
    root_ends = [
        {(110.325,-75.47),(110.575,-75.72)},
        {(119.675,-75.47),(119.425,-75.72)},
    ]
    for ends in root_ends:
        root, = [item for item in outline if isinstance(item, Arc) and
                 {(round(item.x1,6),round(item.y1,6)),(round(item.x2,6),round(item.y2,6))} == ends]
        assert round(abs(root.cx) + abs(root.cy),6) == .25

    outer = {layer: {(item.x, item.y): item for item in cam_objects(read, layer)
                     if isinstance(item, Flash) and item.attrs.get('.P', ()) == ('J3','SH')}
             for layer in ('F_Cu', 'B_Cu')}
    assert all(set(flashes) == {center for center, _, _ in slots.values()} for flashes in outer.values())
    smt_lands = [(item.x,item.y,*item.aperture.bounding_box(MM)[1]) for item in cam_objects(read, 'F_Cu')
                 if isinstance(item, Flash) and item.attrs.get('.P', ('', ''))[0] == 'J3'
                 and item.attrs['.P'][1] != 'SH']
    assert len(smt_lands) == 18
    results = []
    for name in ('LF', 'RF', 'LR', 'RR'):
        (x, y), width, length = slots[name]
        half_axis = (length-width)/2
        bore = LineString(((x,y-half_axis),(x,y+half_axis))).buffer(width/2, quad_segs=128)
        marker = box(*anchors[name]['STEP_post_projection_inside_dielectric_mm'])
        assert bore.covers(marker)
        paste_gap = min(profile.distance(bore) for profile in paste)
        edge_gap = min(bore.distance(LineString(((item.x1, item.y1),(item.x2, item.y2))))
                       for item in notch_walls)
        lands = {layer: [round(max_x-min_x,6),round(max_y-min_y,6)]
                 for layer, flashes in outer.items()
                 for (min_x,min_y),(max_x,max_y) in (flashes[x,y].bounding_box(MM),)}
        assert lands['F_Cu'] == lands['B_Cu']
        results.append({'ID': name, 'center_CAM_mm': [x,y], 'plated_slot_width_mm': width,
                        'plated_slot_length_mm': length, 'copper_land_mm': lands['F_Cu'],
                        'nearest_F_Paste_mm': round(paste_gap, 6),
                        'nearest_notch_wall_to_bore_mm': round(edge_gap, 6),
                        'nominal_slot_to_STEP_post_projection_mm': round(bore.boundary.distance(marker), 6),
                        **anchors[name]})
    return {'part': 'Hirose CX90M-16P', 'geometry_scope': 'Nominal CAM and fitted vendor STEP',
            'coordinates': 'Absolute CAM millimetres. Viewed from component side, +X right, +Y up.',
            'nominal_notch_CAM_limits_mm': [110.325,119.675,-75.72,-70],
            'notch_width_mm': 9.35, 'notch_depth_mm': 5.72, 'notch_root_radius_mm': .25,
            'supplier_recommended_PCB_thickness_mm': .8,
            'A3_thickness_requirement_at_plated_Mini_Card_contacts_mm': [.9,1.1],
            'slots': results, 'SMT_land_centers_and_half_extents_mm': sorted(smt_lands),
            'supplier_guide': GUIDE_URL}


def preview(data):
    def point(x, y):
        return (45 + (x-108)*55, 117 + (-y-70)*55)

    def coords(x,y):
        return ' '.join(f'{value:.3f}' for value in point(x,y))

    def rect(x, y, w, h, fill, stroke, radius=0):
        return (f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{radius:.2f}"'
                f' fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')

    def text(x, y, value, style='label'):
        return f'<text x="{x}" y="{y}" class="{style}">{value}</text>'

    artwork = [text(42,48,'A3 60 Ω · J3 USB-C mounting','title'),
               text(42,77,'Front Gerber, plated Excellon slots and fitted Hirose STEP · mm','sub')]
    edge = [(108,-77.4),(122,-77.4),(122,-70),(119.675,-70),(119.675,-75.47)]
    pairs = ' L'.join(coords(*xy) for xy in edge)
    artwork.append(f'<path d="M{pairs} Q{coords(119.675,-75.72)} {coords(119.425,-75.72)}'
                   f' L{coords(110.575,-75.72)} Q{coords(110.325,-75.72)} {coords(110.325,-75.47)}'
                   f' L{coords(110.325,-70)} L{coords(108,-70)} Z" fill="#e4ecee"'
                   ' stroke="#617e88" stroke-width="1.5"/>')
    for x,y,half_w,half_h in data['SMT_land_centers_and_half_extents_mm']:
        left,top = point(x-half_w,y+half_h)
        artwork.append(rect(left,top,half_w*110,half_h*110,'#d9aa5e','#9d712b'))
    for row in data['slots']:
        name = row['ID']
        x,y = point(*row['center_CAM_mm'])
        for w,h,fill,stroke in (
            (*row['copper_land_mm'],'#d9aa5e','#9d712b'),
            (row['plated_slot_width_mm'],row['plated_slot_length_mm'],'#192d3b','#192d3b'),
        ):
            artwork.append(rect(x-w*27.5,y-h*27.5,w*55,h*55,fill,stroke,w*27.5))
        x0,y0,x1,y1 = row['STEP_post_projection_inside_dielectric_mm']
        px,py = point(x0,y1)
        artwork.append(rect(px,py,(x1-x0)*55,(y1-y0)*55,'#5dc6c2','#247c80'))
        artwork.append(text(x + (32 if name.startswith('R') else -54),y+5,name,'ref'))
    artwork.extend((text(242,326,'9.35 mm notch · 5.72 mm deep · R0.25 roots','sub'),
                    text(45,555,'Copper lands (gold) · Plated opening (dark) · Tab projection (teal)'),
                    text(45,583,'Inspection drawing. Use the supplied Gerber and drill files for fabrication.')))
    summary = [text(858,130,'Plated anchors','head'), text(858,168,'LF / RF · 0.50 × 1.80 mm'),
               text(858,198,'LR / RR · 0.50 × 2.05 mm'),
               text(858,252,'Separate solder operation','head'),
               text(858,290,'No stencil opening at the four slots.'),
               text(858,320,'Closest top paste is 0.750 mm away.'),
               text(858,350,'Verify wetting to the recessed tabs.'),
               text(858,405,'Minimum nominal tab clearance','head'),
               text(858,441,f'{min(s["nominal_slot_to_STEP_post_projection_mm"] for s in data["slots"]):.3f} mm inside plated slot'),
               text(858,471,'Tool and plating tolerances remain to verify.')]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="616" viewBox="0 0 1240 616">'
            '<title>A3 USB-C plated slot and solder inspection</title><style>'
            'text{font:17px Segoe UI,sans-serif;fill:#263e4a}.title{font-size:32px;font-weight:700}'
            '.head{font-size:20px;font-weight:700}.sub{font-size:19px}.ref{font-weight:700}</style>'
            '<rect width="1240" height="616" fill="#f6f8f9"/>' + ''.join(artwork+summary) + '</svg>\n').encode()


def j3_process(read):
    data = report(read)
    buffer = StringIO(newline='')
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(('Board_Serial','Panel_Position','Anchor_ID','CAM_X_mm','CAM_Y_mm',
                     'Nominal_Width_mm','Nominal_Length_mm','Measured_Finished_Width_mm',
                     'Measured_Finished_Length_mm','Measured_X_mm','Measured_Y_mm','Tab_Seating',
                     'Tab_To_Barrel_Wetting','Continuity_To_GND','Image_Reference','Inspector','Notes'))
    for row in data['slots']:
        writer.writerow(('', '', row['ID'], *row['center_CAM_mm'], row['plated_slot_width_mm'],
                         row['plated_slot_length_mm'], *([''] * 10)))
    return {REPORT: (json.dumps(data, indent=2)+'\n').encode(), DRAWING: preview(data),
            INSPECTION_CSV: buffer.getvalue().encode()}


if __name__ == '__main__':
    with ZipFile(BOARD_PACKAGE) as archive:
        generated = j3_process(archive.read)
    print(generated[REPORT].decode())
