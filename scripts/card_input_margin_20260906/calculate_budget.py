"""Conditional load/UV budget from the frozen integrated DC transfer network."""
from pathlib import Path
import hashlib,json,math,sys
W=Path(__file__).resolve().parent
ROOT=next(q for q in (W,*W.parents) if (q/'scripts/card_power_design.py').is_file())
sys.path.insert(0,str(ROOT/'scripts'))
from card_power_design import design_limits,threshold_limits
D=json.loads((W/'network.json').read_text(encoding='utf8'))
assert hashlib.sha256((W/'input.kicad_pcb').read_bytes()).hexdigest()==D['source_pcb_sha256']
REG=design_limits()['regulators']
TARGETS=['U3.6','U4.6','U5.6','C11.1']
MUX=[('TPS2116_3p3V_200mA_85C_max',.055),('TPS2116_1p6V_200mA_85C_sensitivity',.068),
     ('TPS2117_3p3V_200mA_85C_max',.031),('TPS2117_1p6V_200mA_85C_sensitivity',.037)]

def matrix(model,mux,contact):
    slot=next(x for x in model['slot'] if x['each_contact_ohm']==contact)
    pre=(slot['equivalent_R_mohm']+model['selected']['equivalent_R_mohm'])/1000+mux+.135
    vin=model['VIN'];idx=[vin['targets'].index(t) for t in TARGETS]
    T=[[pre+vin['transfer_mOhm'][i][j]/1000 for j in idx] for i in idx]
    return T,pre,slot

def profile(T,core,extra=0.,eff=.8,corner='nominal'):
    # Keep the previous 0.1188W overhead. 3 * (3.3V * 8mA) is assigned to
    # its respective buck. Remaining 3.3V * 12mA is lumped at C11, whose
    # transfer coefficient is maximal in the C11 row (conservative for that
    # monitor in this explicit-network model). This is not measured loading.
    key='maximum_dc' if corner=='maximum_dc' else 'nominal'
    P=[REG['CORE'][key]*core/eff+.0264,
       REG['IO'][key]*.10/eff+.0264,
       REG['AUX'][key]*.12/eff+.0264,.0396]
    vs=3.003-extra;v=[vs]*4
    for it in range(200):
        curr=[w/x for w,x in zip(P,v)]
        new=[vs-sum(a*b for a,b in zip(row,curr)) for row in T]
        assert min(new)>2.0, 'Profile solver outside useful operating branch'
        if max(abs(a-b) for a,b in zip(v,new))<1e-12:
            v=new;break
        v=new
    else:raise AssertionError('Constant-power operating point did not converge')
    curr=[w/x for w,x in zip(P,v)]
    residual=max(abs(v[i]-(vs-sum(T[i][j]*curr[j] for j in range(4)))) for i in range(4))
    assert residual<1e-10
    return {'CORE_output_current_A':core,'IO_output_current_A':.10,'AUX_output_current_A':.12,
            'output_voltage_corner':corner,'assumed_efficiency':eff,
            'unallocated_loss_sensitivity_V':extra,'input_current_by_location_A':dict(zip(TARGETS,curr)),
            'input_current_total_A':sum(curr),'node_voltage_V':dict(zip(TARGETS,v)),
            'C11_minus_U5_input_V':v[3]-v[2],'input_power_W':sum(P),
            'solver_residual_V':residual,'iterations':it+1,
            'threshold_margins':[{'R114_ohm':r,
                'normal_hold_margin_mV':(v[3]-threshold_limits(r)['maximum_fall'])*1000,
                'loaded_release_margin_mV':(v[3]-threshold_limits(r)['maximum_release'])*1000}
                for r in (60400,57600,56200)]}

def boundary(T,r,extra,eff,corner,kind):
    threshold=threshold_limits(r)['maximum_fall' if kind=='normal_hold' else 'maximum_release']
    def ok(x):
        q=profile(T,x,extra,eff,corner)
        return q['input_current_total_A']<=.7 and q['node_voltage_V']['C11.1']>=threshold
    if not ok(0):return {'CORE_max_A':None,'reason':'Even CORE=0 under the other assumed loads fails'}
    lo,hi=0.,1.5
    for _ in range(45):
        mid=(lo+hi)/2
        if ok(mid):lo=mid
        else:hi=mid
    q=profile(T,lo,extra,eff,corner)
    return {'CORE_max_A':lo,'input_A_at_boundary':q['input_current_total_A'],
            'C11_V_at_boundary':q['node_voltage_V']['C11.1'],
            'limiter':('0.7A current allocation' if abs(q['input_current_total_A']-.7)<1e-7 else 'INPUT monitor threshold'),
            'remaining_margin_is_zero_at_boundary':True}

def main():
    cases=[]
    for name,model in D['models'].items():
        for muxname,ron in MUX:
            for contact in (0.,.01,.03,.05):
                T,pre,slot=matrix(model,ron,contact)
                rows=[profile(T,core,extra,.8,corner)
                    for corner in ('nominal','maximum_dc') for extra in (0.,.02,.04)
                    for core in (.40,.50,.60,.65,.70,.75,.80,.85,.90)]
                limits=[]
                for r in (60400,57600,56200):
                    for extra in (0.,.02,.04):
                        for corner in ('nominal','maximum_dc'):
                            limits.append({'R114_ohm':r,'extra_V':extra,'output_corner':corner,
                                'normal_hold':boundary(T,r,extra,.8,corner,'normal_hold'),
                                'loaded_release':boundary(T,r,extra,.8,corner,'loaded_release')})
                cases.append({'geometry_model':name,'mux_case':muxname,'mux_Ron_ohm':ron,
                    'U2_Ron_ohm':.135,'each_contact_ohm':contact,'common_source_R_ohm':pre,
                    'combined_transfer_ohm':T,'targets':TARGETS,
                    'slot_current_fractions':slot['terminal_current_fraction'],
                    'profiles':rows,'boundaries':limits})
    extra_eff=[]
    for name,ron in MUX:
        T,_,_=matrix(D['models']['reduced'],ron,0)
        for eff in (.75,.70):
            for extra in (0.,.02,.04):
                for r in (57600,56200):
                    extra_eff.append({'mux_case':name,'efficiency':eff,'extra_V':extra,'R114_ohm':r,
                        'maximum_dc_corner':True,
                        'normal_hold':boundary(T,r,extra,eff,'maximum_dc','normal_hold'),
                        'loaded_release':boundary(T,r,extra,eff,'maximum_dc','loaded_release')})
    vin=D['models']['reduced']['VIN'];i5=vin['targets'].index('U5.6');i11=vin['targets'].index('C11.1')
    difference=[x-y for x,y in zip(vin['transfer_mOhm'][i5],vin['transfer_mOhm'][i11])]
    max_delta=max(difference)*.7/1000
    # At most total 0.7A, nonnegative VIN currents. This all-current-in-one-
    # branch envelope is NOT a claim that AUX really draws 0.7A input.
    rl=.04*(1+.00393*65)
    dropout=[]
    for rhs in (.026,.050,.100):
        needed=REG['AUX']['maximum_dc']+.008+.12*(rhs+rl)
        dropout.append({'R_HS_ohm':rhs,'R_HS_max_not_guaranteed':True,
            'required_U5_VIN_screen_V':needed,'L3_R_85C_screen_ohm':rl,
            'input_threshold_screen':[{'R114_ohm':r,
                'minimum_fall_V':threshold_limits(r)['minimum_fall'],
                'remaining_extra_C11_to_U5_GND_and_other_loss_mV':
                    1000*(threshold_limits(r)['minimum_fall']-max_delta-needed)}
                for r in (57600,56200)]})
    result={'source_pcb_sha256':D['source_pcb_sha256'],'network_json_sha256':hashlib.sha256((W/'network.json').read_bytes()).hexdigest(),
        'status':'CONDITIONAL_DC_BUDGET_NOT_MANUFACTURING_OR_HARDWARE_PASS',
        'source_voltage_V':3.003,'thresholds':{str(r):threshold_limits(r) for r in (60400,57600,56200)},
        'regulator_limits':REG,'constant_overhead_W':.1188,
        'overhead_allocation_W':dict(zip(TARGETS,[.0264,.0264,.0264,.0396])),
        'assumption_notes':['All five card-edge supply contacts share one ideal host boundary. Added contact resistances are sensitivity values, not supplier ratings.',
            'Common source resistance includes exact slot network, two common mux output terminals, selected copper and series IC RON models.',
            'VIN transfer uses physical serial via barrel portions, preserving shared sections.',
            'No FPGA output current is directly injected into VIN; each buck input current is computed from power and its solved local VIN.',
            '0/20/40mV extra loss is an unallocated common voltage penalty sensitivity, not a measured or approved contact/GND/ripple/process budget.',
            'Combined contact+extra cases must not count the same contact loss twice.',
            'Assumed efficiency and IQ overhead are not device guaranteed maxima/minima.',
            'Loaded release assumes loads persist. Cold boot and actual supervisor sequencing differ.',
            'Input source is slot-only; USB alternate-supply conditions require a separate analysis.'],
        'cases':cases,'lower_efficiency_sensitivity':extra_eff,
        'AUX_dropout_screen':{'C11_minus_U5_coefficients_mohm':dict(zip(vin['targets'],difference)),
            'max_C11_minus_U5_V_at_total_0p7A_envelope':max_delta,
            'meaning':'Nonnegative VIN current envelope, not an equal split or a physical 0.7A AUX load. Actual computed profile offsets are separately recorded.',
            'scenarios':dropout}}
    (W/'budget.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    for c in cases:
        if c['geometry_model']!='reduced' or c['each_contact_ohm']!=0:continue
        print(c['mux_case'])
        for row in c['boundaries']:
            if row['output_corner']=='maximum_dc':
                print(row['R114_ohm'],row['extra_V'],row['normal_hold']['CORE_max_A'],row['loaded_release']['CORE_max_A'])

if __name__=='__main__':main()
