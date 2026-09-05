"""Read-only B1 selected-MLCC geometry and reference DC-bias screening report.

Run with KiCad's Python. Curve coordinates were extracted from the vector path
of the cited, visually checked TDK PDF; they are typical reference data, never a
guaranteed minimum. This script does not run a field or thermal simulation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import pcbnew as pcb
from bench_capacitor_metadata import SELECTIONS, PRODUCT_URL, MPN, FOOTPRINT

ROOT = Path(__file__).resolve().parents[1]
CURVE_XY = [(578.75,80.64),(582.47,80.88),(586.19,81.24),
    (590.39,82.08),(593.51,83.28),(597.23,84.60),(602.03,86.88),
    (608.27,90.36),(615.71,95.16),(624.83,101.88),(637.79,111.72),
    (671.03,134.52),(689.51,145.56),(726.35,158.88),(763.31,167.76)]
CURVE = [((x-578.75)/221.4*60, 1-(y-80.64)/101.4*.9) for x,y in CURVE_XY]
RAILS = {'C1': ('M_3V3',3.35*1.01,4,.97), 'C2': ('M_1V5',1.5*1.01,2,.99),
         'C3': ('C_3V3',3.35*1.01,4,.97), 'C4': ('C_12V',12*1.01,15,.70),
         'C5': ('C_AUX',3.35*1.01,4,.97)}


def interpolate(v):
    for (v0,c0),(v1,c1) in zip(CURVE,CURVE[1:]):
        if v0 <= v <= v1:
            return c0+(c1-c0)*(v-v0)/(v1-v0)
    raise ValueError(v)


def mm(v):
    return pcb.ToMM(v)


def report(path):
    original = path.read_bytes()
    board = pcb.LoadBoard(str(path))
    parts = []
    for ref in SELECTIONS:
        f = board.FindFootprintByReference(ref)
        assert f and str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()) == FOOTPRINT, ref
        assert f.GetLayer() == pcb.F_Cu, ref
        x,y = mm(f.GetPosition().x),mm(f.GetPosition().y)
        a = math.radians(f.GetOrientationDegrees())
        dx = abs(math.cos(a))*1.1+abs(math.sin(a))*.725
        dy = abs(math.sin(a))*1.1+abs(math.cos(a))*.725
        pads = list(f.Pads())
        sizes = [[round(mm(p.GetSize().x),6), round(mm(p.GetSize().y),6)] for p in pads]
        assert sizes == [[1,1.45],[1,1.45]], (ref,sizes)
        pitch = mm((pads[0].GetPosition()-pads[1].GetPosition()).EuclideanNorm())
        assert abs(pitch-1.9)<.000001
        net,max_v,screen_v,factor = RAILS[ref]
        assert {p.GetNetname() for p in pads} == {'GND',net}, ref
        assert factor <= interpolate(screen_v), 'Screen factor is not conservative relative to reference curve'
        native = {name: f.GetFieldByName(name).GetText() if f.GetFieldByName(name) else ''
                  for name in ('Manufacturer','MPN','HeightMax_mm','VoltageRating_V')}
        parts.append({'ref':ref, 'net':net, 'xy_mm':[x,y], 'rotation_deg':f.GetOrientationDegrees(),
            'side':'F', 'footprint':FOOTPRINT, 'nominal_capacitance_uF':1,
            'selected_mpn':MPN, 'selected_height_max_mm':1.45,
            'native_value':f.GetValue(), 'native_fields':native,
            'native_selection_matches':f.GetValue()=='1u 50V X7R' and native['Manufacturer']=='TDK'
                and native['MPN']==MPN and native['HeightMax_mm']=='1.45' and native['VoltageRating_V']=='50',
            'maximum_body_xy_bounds_mm':[round(x-dx,6),round(y-dy,6),round(x+dx,6),round(y+dy,6)],
            'mini_card_x_envelope_mm':[67,97], 'minimum_horizontal_separation_from_mini_card_mm':round(x-dx-97,6),
            'external_supply_assumption_max_V':round(max_v,6),
            'at_that_bias_reference_fraction':round(interpolate(max_v),6),
            'screening_bias_V':screen_v, 'screening_bias_reference_fraction':round(interpolate(screen_v),6),
            'selected_conservative_bias_factor':factor,
            'tolerance_factor':.9, 'X7R_temperature_factor':.85,
            'screening_capacitance_uF':round(factor*.9*.85,6),
            'guaranteed_minimum_capacitance_uF':None,
            'minimum_required_effective_capacitance_uF':None,
            'screening_note':'Engineering product of independent reference factors; combined DC/temperature/aging/AC/manufacturing minimum is not guaranteed.'})
    data = {'generated_date':'2026-09-05', 'source_pcb':str(path.relative_to(ROOT)),
        'source_sha256':hashlib.sha256(original).hexdigest(),
        'counts':{'parts':len(list(board.GetFootprints())),
            'tracks':sum(not isinstance(t,pcb.PCB_VIA) for t in board.GetTracks()),
            'vias':sum(isinstance(t,pcb.PCB_VIA) for t in board.GetTracks())},
        'selected_part': {'manufacturer':'TDK', 'mpn':MPN, 'status_checked':'Production',
            'capacitance_uF':1, 'voltage_rating_V':50, 'tolerance_percent':10,
            'temperature_characteristic':'X7R', 'temperature_change_percent':15,
            'temperature_range_C':[-55,125], 'body_nominal_mm':[2,1.25,1.25],
            'body_dimension_tolerance_mm':[.2,.2,.2], 'body_max_mm':[2.2,1.45,1.45]},
        'sources':[{'id':'product','url':PRODUCT_URL,'accessed':'2026-09-05'},
            {'id':'characteristics','url':'https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c2012x7r1h105k125ab.pdf',
             'alternate_official_url':'https://product.tdk.com/info/en/documents/chara_sheet/C2012X7R1H105K125AB.pdf',
             'document_date':'2016-01-03','sha256':'a78cd3f89d451e7ce0e481a75b0ac161fb1c565353ef774053cd545944320af6',
             'scope':'Reference characteristic chart, visually checked; not lot-qualified or a guaranteed minimum.'},
            {'id':'delivery_specification','url':'https://product.tdk.cn/system/files/dam/doc/product/capacitor/ceramic/mlcc/specification/mlccspec_commercial_general_midvoltage_en.pdf',
             'document':'GC11010029','document_date':'2026-08',
             'sha256':'310b3254700f1f1981811451b2124aacac36162977f180062c595a4fd60811f3',
             'pages':'17-19 (PDF pages): thermal, voltage, PCB land/solder cautions'}],
        'reference_curve':{'page':1, 'method':'PDF vector polyline coordinates, top-down, then piecewise linear interpolation',
            'visual_check_completed':True,'axis_rectangle_pdf_points':[578.75,80.64,800.15,182.04],
            'axis_ranges':{'x_V':[0,60],'y_capacitance_change_percent':[0,-90]},
            'extracted_curve_pdf_points':CURVE_XY,
            'bias_V_residual_fraction':[[round(v,6),round(c,6)] for v,c in CURVE],
            'precision_note':'Approximate chart digitization; values are not SPICE-model or measured-unit accuracy.'},
        'existing_land':{'pad_center_pitch_mm':1.9,'pad_size_mm':[1,1.45],
            'pad_corner_radius_mm':.25,'inner_gap_mm':.9,
            'stock_courtyard_local_bounds_mm':[-1.7,-.98,1.7,.98],
            'body_max_local_bounds_mm':[-1.1,-.725,1.1,.725],
            'manufacturer_reflow_recommendation_mm':{'inner_gap':[.9,1.2],'pad_length':[.7,.9],'pad_width':[.9,1.2]},
            'exceeds_recommended_max_pad_length_mm':.1,'exceeds_recommended_max_pad_width_mm':.25,
            'exact_recommended_land_match':False,
            'decision':'Retain existing IPC land and paste unchanged. Actual terminals fit; assembly stencil/fillet/stress qualification remains required.',
            'stock_3d_model_is_maximum_height_envelope':False},
        'parts':parts, 'limitations':['This is a bench-carrier part, not a Mini Card bottom-side 1.35mm-envelope part.',
            '50V MLCC rating does not authorize increasing the DUT rail voltage or removing PSU transient protection.',
            'The 1uF bypass is not a regulator stability network or a qualified substitute for DUT bulk/cable-transient measurements.',
            'No upper/lower simultaneous DC+temperature+aging production bound is available; no guaranteed effective minimum is claimed.',
            'Native metadata match is evaluated from the actual input board. Geometry/copper is read-only; root must refresh SHA-bound reports after applying metadata.']}
    assert path.read_bytes()==original
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,default=ROOT/'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb')
    p.add_argument('--output',type=Path,default=ROOT/'docs/bench-capacitor-selection.json')
    a=p.parse_args();data=report(a.candidate.resolve());a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'sha256':data['source_sha256'],'counts':data['counts'],
        'native_selection_matches':all(p['native_selection_matches'] for p in data['parts']),
        'C4_screen_uF':next(p['screening_capacitance_uF'] for p in data['parts'] if p['ref']=='C4')},indent=2))


if __name__=='__main__':main()
