"""Read-only B1 environmental geometry audit and bounded power calculations.

Run with KiCad 9 Python. Does not save/refill PCB or mutate routing reports.
The hash-bound existing DC mesh report is reused explicitly, not represented as
a new field/thermal solver. High-speed reference and connector returns are read
independently from actual saved copper.
"""
from pathlib import Path
from datetime import date
import argparse
import hashlib
import json
import math
import re
import subprocess
import pcbnew as p
from audit_card_environment import Measurements, copper, polyset, xy, mm, short, rounded
from shapely import union_all
from shapely.geometry import Point, LineString, Polygon, mapping

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'pi_pcie': 'https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf',
 'pi_thermal': 'https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#frequency-management-and-thermal-control',
 'pi_product': 'https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008348-DS-4-raspberry-pi-5-product-brief.pdf',
 'shunt': 'https://www.vishay.com/docs/30122/wslp.pdf',
 'mini_card': 'https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf',
 'esd_standard': 'https://webstore.iec.ch/en/publication/68954',
 'pcie_layout': 'https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf',
}
PAIRS=('M_HOST_TX','M_HOST_RX','M_CLK','C_HOST_TX','C_HOST_RX','C_CLK','M_USB')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(path,report_path):
    raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    report_raw=report_path.read_bytes();report=json.loads(report_raw)
    assert digest==report['source_sha256'],'Re-run the bench route checker: its DC report does not match this PCB'
    b=p.LoadBoard(str(path));m=Measurements(b);fps={f.GetReference():f for f in b.GetFootprints()}
    assert b.GetCopperLayerCount()==4
    assert len(m.tracks)==report['tracks'] and len(m.vias)==report['vias']
    assert len(fps)==report['parts']
    refmap={p.F_Cu:p.In1_Cu,p.B_Cu:p.In2_Cu}
    dielectric={int(i):float(t) for i,t in re.findall(r'\(layer "dielectric (\d+)"\s*\(type "[^"]+"\)\s*\(thickness ([0-9.]+)\)',raw.decode())}
    h={p.F_Cu:dielectric[1],p.B_Cu:dielectric[3]}
    ground_vias=[v for v in m.vias if short(v)=='GND']
    def via_contacts(v,layer):
        q=Point(*xy(v.GetPosition()));ring=q.buffer(mm(v.GetWidth(layer))/2,quad_segs=32).difference(q.buffer(mm(v.GetDrillValue())/2,quad_segs=32))
        return ring.intersection(m.planes[layer]).area>.00001
    ground_plane_contacts={layer:[xy(v.GetPosition()) for v in ground_vias if v.IsOnLayer(layer) and via_contacts(v,layer)] for layer in refmap.values()}
    paths=[];transitions=[]
    for pair in PAIRS:
        for pol in ('P','N'):
            net=pair+'_'+pol
            vias=[v for v in m.vias if short(v)==net]
            pads=[pad for f in b.GetFootprints() for pad in f.Pads() if short(pad)==net]
            # Same explicit launch comparison regions as the independent B1 checker.
            launches=union_all([Point(*xy(v.GetPosition())).buffer(.8) for v in vias]+[Point(*xy(q.GetPosition())).buffer(1.6) for q in pads])
            for layer,reference in refmap.items():
                tracks=[t for t in m.tracks if short(t)==net and t.GetLayer()==layer]
                if not tracks:continue
                centerline=union_all([LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tracks]);plane=m.planes[reference]
                rawgap=centerline.difference(plane);gap=rawgap.difference(launches)
                width=max(mm(t.GetWidth()) for t in tracks)
                window=centerline.buffer(width/2+3*h[layer]).difference(launches);void=window.difference(plane)
                paths.append({'net':net,'layer':b.GetLayerName(layer),'reference_layer':b.GetLayerName(reference),
                              'dielectric_mm':h[layer],'track_length_mm':rounded(centerline.length),'track_widths_mm':sorted({mm(t.GetWidth()) for t in tracks}),
                              'raw_centerline_gap_mm':rounded(rawgap.length),'gap_outside_explicit_launches_mm':rounded(gap.length),
                              'gap_geometry':mapping(gap),'raw_gap_geometry':mapping(rawgap),'centerline_geometry':mapping(centerline),
                              'comparison_3h_window_coverage_fraction':rounded(1-void.area/window.area) if window.area else None,
                              'comparison_3h_void_geometry':mapping(void),
                              'exclusions':'Own signal via radius0.8mm; same-net connector pad radius1.6mm. Raw gaps are retained. 3h is a project comparison window, not a pass threshold.'})
            for v in vias:
                origin=xy(v.GetPosition());returns=[]
                for g in ground_vias:
                    if all(via_contacts(g,l) for l in refmap.values()):returns.append((math.dist(origin,xy(g.GetPosition())),xy(g.GetPosition())))
                dist,end=min(returns)
                transitions.append({'net':net,'signal_via_mm':origin,'ground_via_mm':end,'distance_mm':rounded(dist),
                                    'both_reference_planes_contact':True,'meaning':'Euclidean spacing plus positive copper ring contact to both planes; not return inductance.'})
    connector_grounds=[]
    for ref in ('JH1','JH2','JM1','JC1','JU1','JP1','JP2'):
        for pad in fps[ref].Pads():
            if short(pad)!='GND':continue
            row={'ref':ref,'pin':pad.GetNumber(),'pad_mm':xy(pad.GetPosition()),'through_hole':pad.HasDrilledHole()}
            if pad.HasDrilledHole():
                hole=p.SHAPE_POLY_SET();pad.TransformHoleToPolygon(hole,0,p.FromMM(.0005),p.ERROR_INSIDE);drill=polyset(hole)
                areas={b.GetLayerName(l):rounded(copper(pad,l).difference(drill).intersection(m.planes[l]).area) for l in refmap.values()}
                row.update(reference_plane_ring_contact_mm2=areas,connected_to_adjacent_plane=all(a>.00001 for a in areas.values()),copper_path=None)
            else:
                layer=p.B_Cu if pad.IsOnLayer(p.B_Cu) else p.F_Cu;reference=refmap[layer]
                route=m.path('GND',layer,xy(pad.GetPosition()),ground_plane_contacts[reference])
                row.update(layer=b.GetLayerName(layer),reference_layer=b.GetLayerName(reference),copper_path=route,connected_to_adjacent_plane=route is not None)
            connector_grounds.append(row)
    # Independent electrical pin-partition checks for isolated host 5V and connector power domains.
    contracts=[]
    for ref,prefix,divider in [('JH1','M','R2'),('JH2','C','R4')]:
        net='PI5V_'+prefix
        actual=sorted({f.GetReference()+'.'+pad.GetNumber() for f in b.GetFootprints() for pad in f.Pads() if short(pad)==net})
        expected=sorted([ref+'.1',ref+'.2',divider+'.1'])
        assert actual==expected,(net,actual)
        assert all(short(m.pad(ref,pin))=='GND' for pin in ('3','6','9','12'))
        contracts.append({'host':ref,'net':net,'pin_membership':actual,'only_detector_divider':True,
                          'detector_current_nominal_5V_A':5/10400,'detector_total_power_nominal_W':25/10400})
    assert short(m.pad('JU1','1')).startswith('unconnected')
    # The logic is powered from the socket auxiliary rails and adds no switching regulator.
    active = {ref for ref in fps if ref.startswith('U')}
    assert active == ({wake['buffer'] for wake in report['wake_paths']} | {reset['gate'] for reset in report['reset_paths']})
    logic = []
    for wake in report['wake_paths']:
        u = wake['buffer']
        assert fps[u].GetValue() == '74LVC1G07', u
        assert short(m.pad(u, '5')) == wake['bias_rail'], u
        assert short(m.pad(u, '2')) == wake['dut_net'], u
        assert short(m.pad(u, '4')) == wake['host_net'], u
        logic.append({'ref': u, 'bias_rail': wake['bias_rail'],
                      'wake_sink_current_upper_A': 3.465 / 9900,
                      'series_detector_source_current_upper_A': 5.25 / 3564})
    assert all(f.GetReference() in ('D1','D2') for f in b.GetFootprints() if f.GetReference().startswith('D'))
    power=[]
    specs=[('M_3V3','R7','JP1','2',3.35),('M_1V5','R8','JP1','3',1.5),('C_3V3','R9','JP2','2',3.35),('C_12V','R10','JP2','3',12),('C_AUX','R11','JP2','4',3.35)]
    for net,ref,jp,pin,setpoint in specs:
        r=next(q for q in report['power'] if q['rail']==net);I=r['profile_current_A'];drop=r['pcb_drop_60C_min_copper_5pct_width_V']
        assert fps[ref].GetValue()=='0.01 1% 1W'
        max_r=.010*(1+.01)*(1+75e-6*40)
        power.append({'rail':net,'shunt':ref,'input_ref':jp,'input_pin':pin,'input_pad_mm':xy(m.pad(jp,pin).GetPosition()),
                      'profile_current_A':I,'shunt_nominal_R_ohm':.01,'shunt_max_R_at60C_ohm':max_r,
                      'shunt_nominal_drop_V':I*.01,'shunt_nominal_power_W':I*I*.01,'shunt_max_power_at60C_W':I*I*max_r,
                      'pcb_forward_and_return_drop_60C_V':drop,'pcb_loss_upper_allocation_W':I*drop,
                      'JP_setpoint_project_V':setpoint,'JP_tolerance_project_fraction':.01,
                      'DUT_pad_lower_after_PCB_drop_V':setpoint*.99-drop,'no_load_upper_at_JP_V':setpoint*1.01,
                      'meaning':'Reuses exact-hash routing-report copper/return DC model. 1% JP setpoints are proposed operating conditions, not all DUT rail tolerances. Cable/contact drop and transients excluded.'})
    kelvin=[]
    for r in report['kelvin']:
        a=m.pad(r['shunt'],r['pad']);z=m.pad(r['testpoint'],'1');route=m.path(short(a),p.F_Cu,xy(a.GetPosition()),[xy(z.GetPosition())])
        assert route is not None
        kelvin.append({**r,'actual_path':route,'geometry':mapping(LineString(route['points_mm']))})
    outline=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline)
    mech_path=ROOT/'review/3d/bench-mechanics/mechanics.json';mech=json.loads(mech_path.read_text())
    drc_path=ROOT/'build/bench-environment/drc.json';drc_path.parent.mkdir(parents=True,exist_ok=True)
    result=subprocess.run(['C:/Program Files/KiCad/9.0/bin/kicad-cli.exe','pcb','drc','--format','json','--severity-all','--all-track-errors','--schematic-parity','-o',str(drc_path),str(path)],capture_output=True,text=True,check=True)
    drc=json.loads(drc_path.read_text());native={k:len(drc[k]) for k in ('violations','unconnected_items','schematic_parity')};assert not any(native.values()),native
    data={'schema_version':1,'date':date.today().isoformat(),'status':'READ_ONLY_GEOMETRY_AND_DC_ENVELOPE_NOT_EMC_OR_THERMAL_QUALIFICATION',
          'pcb':str(path.resolve()),'source_sha256':digest,'read_only':True,'saved_fill_not_refilled':True,
          'counts':{'parts':len(fps),'tracks':len(m.tracks),'vias':len(m.vias),'layers':b.GetCopperLayerCount()},
          'sources':SOURCES,'reused_routing_report':{'path':str(report_path.relative_to(ROOT)),'file_sha256':hashlib.sha256(report_raw).hexdigest(),'pcb_sha_matches':True,'DC_model_recomputed_here':False},
          'native_drc':native,'native_drc_report_sha256':sha(drc_path),
          'planes':[{'layer':b.GetLayerName(l),'area_mm2':rounded(m.planes[l].area),'connected_regions':1 if m.planes[l].geom_type=='Polygon' else len(m.planes[l].geoms),'geometry':mapping(m.planes[l])} for l in refmap.values()],
          'outline_geometry':mapping(polyset(outline)),'high_speed_reference':paths,'signal_transitions':transitions,
          'connector_grounds':connector_grounds,'host_5V_contract':contracts,'power':power,'kelvin':kelvin,
          'carrier_circuits':{'wake_buffers':logic,'switching_regulators':0,'active_thermal_shutdown':False,'dedicated_TVS_present':False,'reset_gates':report['reset_paths'],'PWR_EN_controls_slot_supply':False,'JU1_VBUS_NC':True},
          'power_loss_allocation_W':{prefix:sum(r['pcb_loss_upper_allocation_W'] for r in power if r['rail'].startswith(prefix)) for prefix in ('M','C')},
          'measurement_error_example':{'shunt_thermal_EMF_upper_uV_per_K':3,'assumed_terminal_temperature_difference_K':5,'equivalent_current_offset_upper_A':3e-6*5/.01,'not_measured':True},
          'mechanics_reference':{'file':str(mech_path.relative_to(ROOT)),'file_sha256':sha(mech_path),'bench_pcb_hash_matches':mech['input_pcbs']['carrier']['pcb_sha256']==digest,
                                  'card_model_hash_is_independent':True,'active_cooler_not_in_assembly_model':True,'FFC_model_is_space_envelope_not_vendor_cable':True},
          'thermal_environment':{'Pi5_product_operating_range_C':[0,70],
                                 'Pi_SoC_progressive_throttling_range_C':[80,85],
                                 'Pi_SoC_thermal_control_is_not_DUT_protection':True,
                                 'airflow_requirement':'Qualify an Active Cooler or equivalent at sustained host load; keep inlet/exhaust and FFC service space unobstructed. Cooler geometry is not in M1.',
                                 'A3_sensor_trip_nominal_C':60,'A3_sensor_release_nominal_C':50,
                                 'A3_release_hysteresis_typical_only':True,'A3_sensor_to_junction_gradient_verified':False,
                                 'A3_shutdown_scope':'Its own FPGA rail sequencer. Does not remove external PSU, Pi5 or independent bridge power; not a general DUT thermal cutoff.',
                                 'proposed_ambient_test_cases':[{'ambient_C':35,'purpose':'Initial defined-load baseline, not an approved maximum'},
                                                                {'ambient_C':50,'purpose':'Determine sustainable load and cooling condition by measurement'},
                                                                {'ambient_C':60,'purpose':'A3 thermal inhibit/hot-start behavior, not continuous operation requirement'},
                                                                {'ambient_C':70,'purpose':'A3 hot-start inhibit within every assembled part rating, not continuous operation requirement'}],
                                 'actual_assembly_temperature_prediction':None,'all_cases_physically_tested':False},
          'esd_test_boundary':{'standard_reference':'IEC 61000-4-2:2025 Ed3; public scope only reviewed',
                               'assembly_test_level_kV':None,'performance_acceptance_criterion':None,'test_performed':False,
                               'defined_current_use':'Cold connection on an ESD-controlled workbench. No hot-plug/hand-contact immunity claim.',
                               'test_record_required':['MINI/CEM selection, exact DUT/FFC/PSU/USB/fan/base grounding',
                                                       'powered state, PCIe/USB load, ambient temperature and humidity',
                                                       'accessible test point, contact/air method, voltage, polarity, pulse count/interval, coupling plane and generator return',
                                                       'rail/reset/link/error logs, recovery action and permanent damage'],
                               'direct_signal_pin_discharge_is_separate_exposure_test':True},
          'esd_exposed_locations':[{'ref':ref,'center_mm':xy(fps[ref].GetPosition()),'pins':[{'pin':pad.GetNumber(),'net':short(pad),'xy_mm':xy(pad.GetPosition())} for pad in fps[ref].Pads() if pad.GetNumber()]}
                                   for ref in ('JH1','JH2','JM1','JC1','JU1','JP1','JP2')],
          'limitations':['No 3D field, eye, thermal, ESD or hot-plug simulation/test performed.',
                         '3h plane window and explicit connector/via launch exclusions are comparison geometry, not an EMI acceptance criterion.',
                         'IR estimates require regulated inputs and stipulated current profiles; shunts are neither fuses nor current limiters.',
                         'DUT thermal inhibit only protects its own controlled rails; Pi and other DUTs require their own thermal controls.',
                         'Exposed connectors have no carrier TVS; assembly ESD level and performance criterion remain to be selected and tested.']}
    assert path.read_bytes()==raw and report_path.read_bytes()==report_raw,'Input changed during read-only audit'
    return data


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate',type=Path,default=ROOT/'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb')
    ap.add_argument('--routing-report',type=Path,default=ROOT/'hardware/pcie_interface_bench/routing-report.json')
    ap.add_argument('--output',type=Path,default=ROOT/'docs/bench-environment-review.json');args=ap.parse_args()
    data=audit(args.candidate,args.routing_report);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'sha':data['source_sha256'],'counts':data['counts'],'drc':data['native_drc'],
                      'ground_pads':len(data['connector_grounds']),'ground_unresolved':[r for r in data['connector_grounds'] if not r['connected_to_adjacent_plane']],
                      'plane_gaps':[{'net':r['net'],'layer':r['layer'],'gap_mm':r['gap_outside_explicit_launches_mm'],'geometry':r['gap_geometry']} for r in data['high_speed_reference'] if r['gap_outside_explicit_launches_mm']>.0001],
                      'power_loss_allocation_W':data['power_loss_allocation_W']},indent=2))
