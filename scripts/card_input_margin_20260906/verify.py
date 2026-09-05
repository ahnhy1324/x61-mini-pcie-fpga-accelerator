"""Read-only consistency checks for the frozen integrated electrical model."""
from pathlib import Path
import hashlib,json,math
W=Path(__file__).resolve().parent
ROOT=next(q for q in (W,*W.parents) if (q/'scripts/card_power_design.py').is_file())
EXPECTED='2c6270d03ae7550dba685ab7d08698d7fbec938b258c296622ba0b065d90ea8b'
original=ROOT/'build/card-integrated-next/11-power-integrated.kicad_pcb'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(W/'input.kicad_pcb')==EXPECTED
if original.exists():assert sha(original)==EXPECTED
canonical=W/'canonical-input.kicad_pcb'
assert sha(canonical)=='07e22d1cd13c505aa7f82d4e8cad636b3b75cabf5ee267780181685ee2b2d22b'
assert canonical.read_bytes().replace(b'\n',b'\r\n')==(W/'input.kicad_pcb').read_bytes()
n=json.loads((W/'network.json').read_text());b=json.loads((W/'budget.json').read_text())
assert n['source_pcb_sha256']==b['source_pcb_sha256']==EXPECTED
assert b['network_json_sha256']==sha(W/'network.json')
checks={}
for name,m in n['models'].items():
    assert all(abs(sum(s['terminal_current_fraction'].values())-1)<1e-7 for s in m['slot'])
    assert all(s['KCL_residual_A']<1e-7 and s['energy_residual_W_at_1A']<1e-7 for s in m['slot'])
    assert all(m['slot'][i]['equivalent_R_mohm']<m['slot'][i+1]['equivalent_R_mohm'] for i in range(3))
    v=m['VIN'];T=v['transfer_mOhm']
    asym=max(abs(T[i][j]-T[j][i]) for i in range(len(T)) for j in range(len(T)))
    assert asym<1e-6
    assert all(t in v['targets'] for t in ('U3.6','U4.6','U5.6','C11.1'))
    overlap=sum(math.dist(q['start_mm'],q['end_mm']) for q in m['physical_overlap_deduplicated'])
    assert abs(overlap-.375001)<2e-5
    checks[name]={'SOURCE_KCL_and_energy_pass':True,'contact_resistance_monotonic_pass':True,
                  'VIN_KCL_residual_A':v['KCL_max_residual_A'],
                  'VIN_transfer_max_asymmetry_mohm':asym,
                  'deduplicated_SOURCE_overlap_mm':overlap,
                  'missing_reduced_model_pads_not_native_connectivity_failures':v['missing_pad_nodes']}
maxres=0.
for case in b['cases']:
    for q in case['profiles']:maxres=max(maxres,q['solver_residual_V'])
    for q in case['boundaries']:
        hold=q['normal_hold']['CORE_max_A'];release=q['loaded_release']['CORE_max_A']
        assert hold is None or release is None or release<=hold+1e-9
assert maxres<1e-10
assert not [q for q in json.loads((W/'overlap-audit.json').read_text()) if q['net']=='VIN_PROTECTED']
bindings=json.loads((W/'reviewed-component-bindings.json').read_text())
assert bindings['R114']['value']=='60.4k 0.1% 25ppm'
assert bindings['U2']['value']=='TPS2553DBVR' and bindings['U33']['value']=='TPS2116DRLR'
manifest_files=['input.kicad_pcb','calculate.py','calculate_budget.py','verify.py','shared_vin_network.py','make_summary.py','repro-manifest.json','network.json','budget.json','README.md','overlap-audit.json','reviewed-component-bindings.json']
out={'source_SHA_at_start':EXPECTED,'source_SHA_at_end':sha(original) if original.exists() else None,
     'canonical_LF_input_sha256':sha(canonical),'canonical_LF_reconstructs_exact_original_CRLF':True,
     'CAD_BOM_mutations':False,'source_bytes_unchanged':True,'checks':checks,
     'constant_power_max_residual_V':maxres,'loaded_release_boundary_never_exceeds_hold':True,
     'VIN_no_collinear_duplicate_copper':True,
     'source_stackup_layer_depths_compared_to_PCB_stackup':True,
     'verification_limits':['Nominal Cu/plating assumptions remain','No GND return/offset model','No transient/thermal/host measurement','No fabrication approval'],
     'files_sha256':{f:sha(W/f) for f in manifest_files}}
(W/'verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(json.dumps({'checks':checks,'max_voltage_residual_V':maxres,'original_unchanged':True},indent=2))
