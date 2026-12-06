"""Read-only actual eight-layer input DC network and adopted resistor corners.

KiCad Python. Outputs are an input-only snapshot, never full PDN/thermal approval.
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import pcbnew as p
from pcb_pdn_trace_network import solve,stack
import shapely
from card_power_design import design_limits,threshold_limits,INPUT_COMPONENTS
from route_card_bga_power_rework import _key

ROOT=Path(__file__).resolve().parents[1]
TARGETS=[('U3','6'),('U4','6'),('U5','6'),('C11','1')]
LOADS={'CORE':.30,'IO':.10,'AUX':.12}
CONDITIONS={'temperature_C':85,'inner_Cu_um':24.9,'outer_Cu_um':28,'via_wall_um':16,
 'width_factor':.95,'source_V':3.003,'separate_GND_ripple_other_V':.040,
 'contact_per_pin_ohm':.05,'TPS2117_Ron_engineering_ceiling_ohm':.050,
 'TPS2553_DBV_maximum_Ron_ohm':.135,'efficiency_floor':.75,'overhead_W':.150,
 'relative_C11_U5_GND_other_V':.005,'sense_wire_allocation_V':.000010}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,data):path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
def intent(board):
 return {'Cu':{q.m_Uuid.AsString():_key(q) for q in board.GetTracks()},
  'pads':{q.m_Uuid.AsString():(q.GetNetname(),q.GetNumber(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetOrientationDegrees()) for q in board.GetPads()},
  'zones':{q.m_Uuid.AsString():(q.GetNetname(),tuple(q.GetLayerSet().Seq()),q.GetIsRuleArea()) for q in board.Zones()}}

def loaded(matrix,powers,threshold,required_aux,*,available_V=2.963):
 voltage=np.full(4,available_V)
 for it in range(200):
  current=powers/voltage;new=available_V-matrix@current
  assert min(new)>2,'Input constant-power branch collapses'
  if max(abs(new-voltage))<1e-12:voltage=new;break
  voltage=new
 else:raise AssertionError('Input did not converge')
 current=powers/voltage;res=float(max(abs(voltage-(available_V-matrix@current))));assert res<1e-10
 return {'currents_A':current.tolist(),'total_A':float(sum(current)),
  'VIN_V':dict(zip(['.'.join(q) for q in TARGETS],voltage.tolist())),
  'hold_margin_mV':float((voltage[3]-threshold['maximum_fall'])*1000),
  'loaded_recovery_margin_mV':float((voltage[3]-threshold['maximum_release']-.000010)*1000),
  'U5_steady_dropout_headroom_mV':float((voltage[2]-required_aux)*1000),
  'input_allocation_remaining_A':float(.7-sum(current)),'solver_residual_V':res,'iterations':it+1}

def calculate(source,allow_metadata_mismatch=False):
 source=Path(source).resolve();original=sha(source);b=p.LoadBoard(str(source));start=intent(b);z=stack(source,b)
 limits=design_limits();threshold=limits['rails']['VIN_PROTECTED'];regs=limits['regulators']
 assert INPUT_COMPONENTS['R115']['mpn']=='RNCF0402TKY10K0','R115 selection not yet canonical'
 expected=threshold_limits(57600,top_error=.001+65*25e-6+.005+.05/57600,bottom_error=.0001+65*5e-6+.0005)
 assert all(abs(threshold[k]-v)<1e-12 for k,v in expected.items()),'Canonical input error convention differs'
 components={}
 for ref in ('R114','R115'):
  f=b.FindFootprintByReference(ref);fields={q.GetName():q.GetText() for q in f.GetFields()};selected=INPUT_COMPONENTS[ref]
  components[ref]={'actual_value':f.GetValue(),'actual_MPN':fields.get('MPN'),'selected_value':selected['value'],
    'selected_MPN':selected['mpn'],'metadata_match':f.GetValue()==selected['value'] and fields.get('MPN')==selected['mpn']}
 mismatch=any(not q['metadata_match'] for q in components.values())
 assert not mismatch or allow_metadata_mismatch,'PCB metadata differs from selected R114/R115; no silent assembly qualification'
 native={};reduced={}
 for n,src,targets,ports in [('SLOT_3V3',('J1','2'),[('U33','3')],[('J1',x) for x in ('2','24','39','41','52')]),
    ('SELECTED_3V3',('U33','2'),[('U2','1')],None),('VIN_PROTECTED',('U2','6'),TARGETS,None)]:
  native[n]=solve(b,n,src,targets,z,source_ports=ports,contact_ohm=.05 if ports else 0)
  assert native[n]['native_source_connected']==native[n]['native_total'],n
  try:reduced[n]=solve(b,n,src,targets,z,source_ports=ports,contact_ohm=.05 if ports else 0,spreading=False)
  except AssertionError as e:reduced[n]={'incomplete_explicit_centerline_model':str(e),'not_native_disconnection':True}
 for n in ('SLOT_3V3','SELECTED_3V3'):assert 'transfer_mOhm' in reduced[n],'Reduced source model requires reviewed path connectivity'
 wires={}
 for n,src,targets in [('KELVIN_VIN_PROTECTED',('NT8','2'),[('R114','1')]),('SENSE_VIN_PROTECTED',('R114','2'),[('R115','1'),('U21','7')])]:
  wires[n]=solve(b,n,src,targets,z)
 wire_bound=(wires['KELVIN_VIN_PROTECTED']['transfer_mOhm'][0][0]*.001*.00005
  +wires['SENSE_VIN_PROTECTED']['transfer_mOhm'][0][0]*.001*.00005*5.9
  +wires['SENSE_VIN_PROTECTED']['transfer_mOhm'][1][1]*.001*25e-9*6.9)
 assert wire_bound<CONDITIONS['sense_wire_allocation_V'],'Input sense routing changed beyond10uV allocation'
 vin=np.array(native['VIN_PROTECTED']['transfer_mOhm'])*.001
 common_ideal=sum(native[n]['transfer_mOhm'][0][0]*.001 for n in ('SLOT_3V3','SELECTED_3V3'))
 common_reduced=sum(reduced[n]['transfer_mOhm'][0][0]*.001 for n in ('SLOT_3V3','SELECTED_3V3'))
 l3=.04*(1+.00393*65);required_aux=regs['AUX']['maximum_dc']+.008+.12066*(.100+l3)
 max_distribution=float(max(vin[2]-vin[3])*.7)
 scenarios={}
 for name,maximum in [('canonical_output_DC_max',{k:v['maximum_dc'] for k,v in regs.items()}),
                     ('recommended_operating_ceiling_sensitivity',{'CORE':1.155,'IO':1.890,'AUX':2.625})]:
  powers=np.array([maximum[n]*LOADS[n]/.75+.150/4 for n in ('CORE','IO','AUX')]+[.150/4])
  scenarios[name]={'rail_voltage_V':maximum,'powers_W':powers.tolist(),'models':{}}
  for model,common in [('ideal_pad_annulus_source_and_VIN',common_ideal),('reduced_SOURCE_plus_width_contact_VIN',common_reduced)]:
   matrix=vin+common+.050+.135
   scenarios[name]['models'][model]={'combined_transfer_ohm':matrix.tolist(),**loaded(matrix,powers,threshold,required_aux)}
 result={'status':'INPUT_ONLY_SNAPSHOT_NOT_FULL_PDN_ACCEPTANCE','source':str(source),'source_sha256':original,'copper_layer_count':len(z),
  'runtime':{'KiCad':p.GetBuildVersion(),'numpy':np.__version__,'shapely':shapely.__version__},
  'metadata_mismatch_explicitly_allowed':bool(mismatch and allow_metadata_mismatch),'components':components,
  'conditions':CONDITIONS,'load_A':LOADS,'actual_stack_z_mm':{b.GetLayerName(k):v for k,v in z.items()},
  'thresholds':threshold,'source_models_ohm':{'ideal':common_ideal,'explicit_centerline_reduced':common_reduced},
  'VIN_transfer_ohm':vin.tolist(),'scenarios':scenarios,
  'input_sense_wire_bound_V':wire_bound,
  'AUX_dropout':{'required_U5_VIN_V':required_aux,'high_side_Ron_assumption_ohm':.100,'L3_DCR85C_ohm':l3,
    'output_current_A':.12066,'C11_to_U5_bound_0p7A_V':max_distribution,
    'minimum_fall_remaining_mV':1000*(threshold['minimum_fall']-max_distribution-.005-required_aux-.000010)},
  'RAW_current_bookkeeping':{'long_feed_C17_to_FB1_A':.080275,'long_feed_C17_to_FB2_A':.040225,
   'long_feed_total_A':.1205,'local_R11_R12_feedback_bound_A':.000160,'source_total_including_local_feedback_A':.12066,
   'all_monitor_and_feedback_power_in_overhead_W':.150,
   'ground_reallocation_A':{'R10.2':.000065,'U3.4':-.000065,'R7.2':.000065,'U4.4':-.000065,'R12.2':.000160,'U5.4':-.000160},
   'scope':'The old500uA reserve is two225uA monitors plus50uA residual. R11/R12 feedback is local, separately160uA from C17. Its power is already in150mW overhead, not added again. Move its GND injection from U5 to actual R12; never send160uA through both long post-source branches.'},
  'source_topology':{n:{k:q[k] for k in ('native_source_connected','native_total','KCL_residual_A','all_net_pad_nodes_in_resistor_model')} for n,q in native.items()},
  'models':{'width_contact':native,'reduced':reduced,'sense':wires},
  'limits':['No full GND/CORE/IO field solve or dynamic startup here. Do not equate loaded recovery with mandatory coldboot timing.',
   'SOURCE reduced omits pad/annulus shortcuts; VIN retains real positive-width contacts with ideal spreading. This is not a rigorous full-conductor resistance upper bound.',
   'CORE/IO voltage maxima still use canonical initial/TCR conventions; AUX and INPUT use their actual manufacturer solder bounds. The recommended output-ceiling sensitivity assumes outputs meet those ceilings; it does not certify regulator tolerance.',
   '50mOhm contacts/mux,75%efficiency,40mV common drop,5mV local,150mW overhead and high-side100mOhm are declared engineering acceptance bounds.',
   'Reuse after final routing requires exact source-connected positive Cu/pad/barrel/stack/process identity. Different layers or nanometre geometry changes are not silently equivalent.'],
  'dependency_sha256':{str(q.relative_to(ROOT)):sha(q) for q in [Path(__file__).resolve(),ROOT/'scripts/pcb_pdn_trace_network.py',ROOT/'scripts/card_power_design.py',ROOT/'scripts/pcb_supply_connectivity.py',ROOT/'scripts/route_card_support.py',ROOT/'scripts/route_card_bga_power_rework.py',ROOT/'scripts/pcb_drill_geometry.py']}}
 assert start==intent(b) and sha(source)==original,'Read-only input analysis changed native intent/source'
 return result

if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
 ap.add_argument('--allow-metadata-mismatch',action='store_true',help='Explicit earlier-PCB geometry evaluated with newly selected parts; not final assembly approval')
 a=ap.parse_args();r=calculate(a.source,a.allow_metadata_mismatch);a.output.parent.mkdir(parents=True,exist_ok=True);write(a.output,r)
 print(r['status'],r['source_sha256'],r['scenarios']['canonical_output_DC_max']['models']['reduced_SOURCE_plus_width_contact_VIN']['loaded_recovery_margin_mV'])
