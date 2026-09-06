"""Stage A3 routing locally without silently replacing the live KiCad board.

prepare: reviewed PCIe, USB and local power routes, support fanout, protected DSN.
import: read a local router SES into a candidate and verify pre-route retention.
Every saved stage is a candidate until its electrical and geometry checks pass.
"""
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, math, re, shutil, sys
import pcbnew as p
from card_stack_profiles import card_profile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hardware/x61_accel/x61_accel.kicad_pcb'
WORK=ROOT/'build/card-routing'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def relative(path):return path.relative_to(ROOT).as_posix()
def write(path,obj):path.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
def track_key(t):
    if isinstance(t,p.PCB_VIA):
        return ('via',t.GetNetname(),t.GetPosition().x,t.GetPosition().y,t.GetWidth(p.F_Cu),t.GetDrillValue(),t.TopLayer(),t.BottomLayer())
    ends=sorted([(t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y)])
    return ('track',t.GetNetname(),t.GetLayer(),t.GetWidth(),*ends[0],*ends[1])

def retained_routes(protected,actual,tolerance_nm=200):
    """Match copper after the DSN/SES 0.1um grid roundtrip.

    Only coordinates have tolerance. Net, layer, widths, via drill and count
    remain exact. Two roundings bound positional error below 0.142um.
    """
    candidates=list(actual.elements());lost=[];maximum=0
    for key in protected.elements():
        def same_kind(other):
            return (key[:2]+key[4:]==other[:2]+other[4:]) if key[0]=='via' else key[:4]==other[:4]
        def distance(other):
            if key[0]=='via':return math.dist(key[2:4],other[2:4])
            a,z=key[4:6],key[6:8];b,w=other[4:6],other[6:8]
            return min(max(math.dist(a,b),math.dist(z,w)),max(math.dist(a,w),math.dist(z,b)))
        options=[(distance(q),i) for i,q in enumerate(candidates) if same_kind(q)]
        if not options or min(options)[0]>tolerance_nm:lost.append(key);continue
        d,i=min(options);maximum=max(maximum,d);candidates.pop(i)
    return lost,maximum
def pad_keys(board):
    return sorted((f.GetReference(),pad.GetNumber(),pad.GetNetname(),pad.GetPosition().x,pad.GetPosition().y,pad.GetSize().x,pad.GetSize().y,pad.GetLayerSet().FmtHex()) for f in board.GetFootprints() for pad in f.Pads())
def count(board):
    from pcb_supply_connectivity import _native_read_only
    with _native_read_only(board) as c:
        c.RecalculateRatsnest()
        return {'unconnected':c.GetUnconnectedCount(False),'tracks':sum(not isinstance(t,p.PCB_VIA) for t in board.GetTracks()),'vias':sum(isinstance(t,p.PCB_VIA) for t in board.GetTracks())}
def fill_zones_guarded(board):
    """Fill without accepting a native change to the intended circuit.

    Fill can propagate a net across an accidental short. Restore original
    assignments and reject that in-memory candidate before it can be saved.
    Filled polygon caches may change; source copper, pads and zone roles may
    not. A rejected candidate must be discarded or repaired before retrying.
    """
    objects=list(board.GetTracks())+list(board.GetPads())+list(board.Zones())
    intended=[(t,t.GetNetCode(),t.GetNetname()) for t in objects]
    copper={t.m_Uuid.AsString():track_key(t) for t in board.GetTracks()}
    pads=pad_keys(board)
    zones={z.m_Uuid.AsString():(tuple(z.GetLayerSet().Seq()),z.GetIsRuleArea()) for z in board.Zones()}
    try:
        p.ZONE_FILLER(board).Fill(board.Zones())
    except BaseException:
        for t,code,name in intended:t.SetNetCode(code)
        raise
    changed=[t.m_Uuid.AsString() for t,code,name in intended if (t.GetNetCode(),t.GetNetname())!=(code,name)]
    if changed:
        for t,code,name in intended:t.SetNetCode(code)
        raise ValueError('Zone fill propagated a foreign net; restored intended nets and rejected candidate: '+', '.join(changed))
    if (copper!={t.m_Uuid.AsString():track_key(t) for t in board.GetTracks()}
            or pads!=pad_keys(board)
            or zones!={z.m_Uuid.AsString():(tuple(z.GetLayerSet().Seq()),z.GetIsRuleArea()) for z in board.Zones()}):
        raise ValueError('Zone fill changed intended copper/pad geometry or zone metadata; rejected candidate')

def save(board,path,project_source):
    fill_zones_guarded(board)
    p.SaveBoard(str(path),board)
    for suffix in ('.kicad_pro','.kicad_dru'):
        src=project_source.with_suffix(suffix)
        if src.exists():shutil.copyfile(src,path.with_suffix(suffix))
    # KiCad resolves custom footprint libraries relative to the candidate.
    table=project_source.parent/'fp-lib-table'
    if table.exists():
        text=table.read_text(encoding='utf-8').replace('${KIPRJMOD}',project_source.parent.as_posix())
        (path.parent/'fp-lib-table').write_text(text,encoding='utf-8')

def _dsn_expression_end(text,start):
    """End offset of a DSN scope outside the parser's string_quote scope."""
    depth=0;quoted=False;escaped=False
    for pos in range(start,len(text)):
        char=text[pos]
        if quoted:
            if escaped:escaped=False
            elif char=='\\':escaped=True
            elif char=='"':quoted=False
        elif char=='"':quoted=True
        elif char=='(':depth+=1
        elif char==')':
            depth-=1
            if depth==0:return pos+1
    raise ValueError('Unclosed DSN scope')

def dsn_via_clearance_rules(text):
    """Map A3 .25mm hole-to-copper to Freerouting 2.4.1 item rules.

    A .4/.2mm via needs 150um copper-edge clearance; use 151um to
    retain a margin on the router's 0.1um grid. Explicit net classes need
    their own item classes and every two-class combination, not just a
    global rule. POWER .5mm traces also extend 50um beyond a .4mm via:
    reserve that end-cap envelope when locating the via.

    This supplements KiCad's exported rules. It does not encode custom
    local DRU exceptions or substitute for the final KiCad DRC.
    """
    assert '(unit um)' in text,'Via rules require KiCad micrometre DSN units'
    assert not re.search(r'\(type\s+(?:wire|smd|pin|via|area)_via\)',text), 'Via rules already supplied; regenerate from KiCad before applying'
    begin=text.index('  (structure\n');structure_end=_dsn_expression_end(text,begin+2)
    global_clearances=[float(n) for n in re.findall(r'\(clearance\s+([\d.]+)\)',text[begin:structure_end])]
    assert global_clearances,'Explicit global DSN clearance required'
    begin=text.index('  (network\n');network_end=_dsn_expression_end(text,begin+2)
    network=text[begin:network_end]
    classes=[]
    for match in re.finditer(r'\(class\s+("(?:[^"\\]|\\.)*"|[^\s()]+)',network):
        start=begin+match.start();end=_dsn_expression_end(text,start)
        body=text[start:end]
        name=match.group(1)
        widths=[float(n) for n in re.findall(r'\(width\s+([\d.]+)\)',body)]
        clearances=[float(n) for n in re.findall(r'\(clearance\s+([\d.]+)\)',body)]
        assert widths and clearances, f'Explicit width/clearance required for DSN class {name}'
        classes.append({'name':name,'end':end,'clearance':max(clearances),
                        'overhang':max(0.,max(widths)/2-200.)})
    assert classes,'No explicit KiCad net classes found'
    def rules(first,second,indent):
        base=max(first['clearance'],second['clearance'])
        overhang=max(first['overhang'],second['overhang'])
        ordinary=max(150.,base+overhang)+1.
        both=max(150.+overhang,base+first['overhang']+second['overhang'])+1.
        return '\n'.join(f'{indent}(clearance {amount:g} (type {kind}_via))'
                         for kind,amount in [('wire',ordinary),('smd',ordinary),('pin',ordinary),('via',both),('area',ordinary)])
    # Keep the existing global rule and class rules byte-for-byte. Appended
    # typed clearances override only pairs involving a via.
    global_class={'clearance':max(global_clearances),'overhang':0.}
    edits=[(structure_end-1,'    (rule\n'+rules(global_class,global_class,'      ')+'\n    )\n  ')]
    for item in classes:
        edits.append((item['end']-1,'  (rule\n'+rules(item,item,'        ')+'\n      )\n    '))
    pairs=[]
    for i,first in enumerate(classes):
        for second in classes[i+1:]:
            # Exactly two names: the 2.4.1 parser consumes a shared iterator
            # and a longer list does not enumerate every class pair.
            pairs.append(f'    (class_class (classes {first["name"]} {second["name"]})\n      (rule\n'+rules(first,second,'        ')+'\n      )\n    )')
    edits.append((network_end-1,'\n'.join(pairs)+'\n  '))
    for offset,addition in sorted(edits,reverse=True):text=text[:offset]+addition+text[offset:]
    return text

def precise_dsn_wiring(board,text):
    """Keep KiCad's component/library DSN, rewrite fixed copper without its
    six-significant-digit formatting loss at board coordinates near 100mm.
    Coordinates are emitted in micrometres to three decimal places (1nm).
    """
    text=dsn_via_clearance_rules(text)
    from card_dsn_edge_rules import add_edge_rules
    text,_=add_edge_rules(text)
    start=text.index('  (wiring\n')
    old=text[start:]
    assert old.rstrip().endswith(')\n)'), 'Unexpected DSN wiring trailer'
    padstacks=set(re.findall(r'\(via "([^\"]+)"',old))
    by_size={}
    for padstack in padstacks:
        match=re.fullmatch(r'Via\[0-(\d+)\]_(\d+):(\d+)_um',padstack)
        assert match and int(match[1])==board.GetCopperLayerCount()-1,('Unreviewed native via padstack',padstack)
        dimensions=(int(match[2])*1000,int(match[3])*1000)
        assert dimensions in {(400000,200000),(350000,150000)},('Unreviewed via dimensions',dimensions)
        assert dimensions not in by_size
        by_size[dimensions]=padstack
    def um(value):return f'{value/1000:.3f}'
    lines=['  (wiring']
    for t in board.GetTracks():
        net=json.dumps(t.GetNetname())
        if isinstance(t,p.PCB_VIA):
            dimensions=(t.GetWidth(p.F_Cu),t.GetDrillValue())
            assert dimensions in by_size
            padstack=by_size[dimensions]
            q=t.GetPosition()
            lines.append(f'    (via "{padstack}" {um(q.x)} {um(-q.y)} (net {net})(type fix))')
        else:
            a,z=t.GetStart(),t.GetEnd()
            lines.append(f'    (wire (path {board.GetLayerName(t.GetLayer())} {um(t.GetWidth())} {um(a.x)} {um(-a.y)} {um(z.x)} {um(-z.y)})(net {net})(type fix))')
    return text[:start]+'\n'.join(lines)+'\n  )\n)\n'

def prepare():
    from route_card_highspeed import apply as apply_highspeed
    from route_card_usb import prepare as apply_usb
    from route_card_power import prepare as apply_power, audit_kelvin
    from route_card_support import prepare as apply_support
    from split_card_junctions import split_junctions
    from route_card_monitor_sense import audit as audit_load_pickups
    from route_card_local_sense import prepare as apply_local_sense, audit as audit_local_sense
    from repair_card_ground_junctions import apply as repair_ground_junctions
    from route_card_u1_escape import prepare as apply_u1_escape
    from route_card_reset_ct import prepare as apply_reset_ct, audit as audit_reset_ct
    from route_card_thermal_supply import prepare as apply_thermal_supply, audit as audit_thermal_supply
    WORK.mkdir(parents=True,exist_ok=True)
    b=p.LoadBoard(str(SOURCE));before=pad_keys(b)
    assert not list(b.GetTracks()),'Start from the reviewed placement stage; do not duplicate existing routes'
    report={'source':relative(SOURCE),'source_sha256':sha(SOURCE),'stages':{}}
    report['stages']['highspeed']=apply_highspeed(b)
    report['stages']['usb']=apply_usb(b)
    report['stages']['power']=apply_power(b)
    report['stages']['local_sense']=apply_local_sense(b)
    assert not report['stages']['local_sense']['failed'],'Local SENSE/CT route blocked'
    report['stages']['reset_ct']=apply_reset_ct(b)
    report['stages']['support']=apply_support(b,skip_pads=report['stages']['power']['managed_pads']+report['stages']['local_sense']['managed_pads'],
        before_ground=lambda board:apply_u1_escape(board,targets=('T8','P6'),max_new_via_radius_mm=4.0))
    report['stages']['u1_pre_ground']=report['stages']['support'].pop('before_ground')
    report['stages']['u1_escape']=apply_u1_escape(b,targets=('L7','M6','P6','T8','K6','K7'))
    for field in ('connections','filled_capped_via_in_pad'):
        report['stages']['support'][field]+=report['stages']['u1_escape'][field]
    report['stages']['ground_junctions']=repair_ground_junctions(b,variant='power-first')
    report['stages']['thermal_supply']=apply_thermal_supply(b)
    report['stages']['native_junctions']=split_junctions(b)
    report['stages']['kelvin_after_support']=audit_kelvin(b,report['stages']['power'])
    report['stages']['load_pickups']=audit_load_pickups(b)
    assert report['stages']['load_pickups']['pass']
    report['stages']['local_sense_after_support']=audit_local_sense(b,report['stages']['local_sense'])
    assert report['stages']['local_sense_after_support']['pass']
    report['stages']['reset_ct_after_support']=audit_reset_ct(b)
    assert report['stages']['reset_ct_after_support']['pass']
    # The thermal audit needs freshly filled ground copper for its return vias.
    fill_zones_guarded(b)
    report['stages']['thermal_supply_after_support']=audit_thermal_supply(b,report['stages']['thermal_supply'])
    assert report['stages']['thermal_supply_after_support']['pass']
    assert pad_keys(b)==before,'Routing helper changed component copper placement or connectivity'
    for track in b.GetTracks():track.SetLocked(True)
    candidate=WORK/'prerouted.kicad_pcb';save(b,candidate,SOURCE)
    report['candidate']=relative(candidate);report['candidate_sha256']=sha(candidate);report['counts']=count(b)
    write(WORK/'prerouted-report.json',report)
    dsn=WORK/'prerouted.dsn'
    assert p.ExportSpecctraDSN(b,str(dsn))
    text=dsn.read_text(encoding='utf-8')
    text=precise_dsn_wiring(b,text)
    dsn.write_text(text,encoding='utf-8')
    # KiCad locked copper exports as type fix = Freerouting SYSTEM_FIXED.
    # Retention is also independently checked after importing the SES.
    assert '(type fix)' in text,'DSN exporter did not fix pre-routes'
    profile=card_profile(b)
    write(WORK/'router-input.json',{'dsn':relative(dsn),'sha256':sha(dsn),
                                  'dsn_layer_order':profile.copper_order,
                                  'routing_layers':profile.routing,
                                  'router_layers_routable':[layer in profile.routing for layer in profile.copper_order],
                                  'via_rules':{'hole_to_copper_mm':.25,'via_copper_mm':.4,'via_drill_mm':.2,'minimum_copper_clearance_um':151,
                                               'wide_trace_endcaps_included':True,'scope':'global, each net class, and every two-class pair'},
                                  'edge_rules':{'board_geometry_unchanged':True,'wire_edge_um':501,'via_edge_um':501,'POWER_via_edge_um':551,
                                                'native_post_import_verification_required':True},
                                  'protected_track_objects':len(b.GetTracks()),'status':'LOCAL_ROUTER_INPUT_ONLY'})
    print(json.dumps(report['counts']),flush=True)

def import_session(ses):
    pre=WORK/'prerouted.kicad_pcb';record=json.loads((WORK/'prerouted-report.json').read_text())
    assert sha(pre)==record['candidate_sha256'],'Pre-route source changed after export'
    assert sha(SOURCE)==record['source_sha256'],'Live placement changed after pre-routing; regenerate the candidate'
    from import_card_session import merge_session, validate_receipt
    original=p.LoadBoard(str(pre));oldpads=pad_keys(original)
    protected=Counter(track_key(t) for t in original.GetTracks())
    protected_ids={t.m_Uuid.AsString():track_key(t) for t in original.GetTracks()}
    b,merge=merge_session(pre,ses,WORK/'router-input.json')
    # Audit the exact saved/refilled result, not import-time connectivity with
    # the old plane fill. Original footprint objects are never imported.
    out=WORK/'routed-candidate.kicad_pcb';save(b,out,pre)
    b=p.LoadBoard(str(out))
    assert pad_keys(b)==oldpads,'Saved router candidate changed original pad geometry or connectivity'
    actual=Counter(track_key(t) for t in b.GetTracks());lost=list((protected-actual).elements())
    if lost:
        write(WORK/'lost-preroutes.json',[{'geometry':list(k)} for k in lost])
        raise RuntimeError(f'Router altered {len(lost)} exact protected objects; candidate rejected')
    actual_ids={t.m_Uuid.AsString():track_key(t) for t in b.GetTracks()}
    assert all(actual_ids.get(uid)==geometry for uid,geometry in protected_ids.items()),'Protected copper identity or geometry changed'
    from route_card_power import audit_kelvin
    from route_card_monitor_sense import audit as audit_load_pickups
    from route_card_local_sense import audit as audit_local_sense
    from route_card_reset_ct import audit as audit_reset_ct
    from route_card_thermal_supply import audit as audit_thermal_supply
    kelvin=audit_kelvin(b,record['stages']['power'])
    load_pickups=audit_load_pickups(b);assert load_pickups['pass']
    local_sense=audit_local_sense(b,record['stages']['local_sense']);assert local_sense['pass']
    reset_ct=audit_reset_ct(b) if 'reset_ct' in record['stages'] else None
    assert reset_ct is None or reset_ct['pass']
    thermal_supply=audit_thermal_supply(b,record['stages']['thermal_supply']) if 'thermal_supply' in record['stages'] else None
    assert thermal_supply is None or thermal_supply['pass']
    assert sha(pre)==record['candidate_sha256'] and sha(SOURCE)==record['source_sha256'],'Source changed during SES import'
    assert merge['run_receipt']==validate_receipt(pre,ses,WORK/'router-input.json'),'Router provenance changed during saved-candidate validation'
    report={'source_sha256':record['source_sha256'],'candidate':relative(out),'candidate_sha256':sha(out),'ses':relative(ses),'ses_sha256':sha(ses),
            'protected_objects_retained':sum(protected.values()),'maximum_preroute_roundtrip_error_nm':0,
            'pads_unchanged':True,'merge':merge,'run_receipt':merge['run_receipt'],
            'kelvin_after_router':kelvin,'load_pickups_after_router':load_pickups,'local_sense_after_router':local_sense,
            'reset_ct_after_router':reset_ct,'thermal_supply_after_router':thermal_supply,
            'counts':count(b),'count_basis':'Saved/refilled/reloaded candidate native connectivity',
            'status':'DRC_AND_ROUTING_REVIEW_REQUIRED'}
    write(WORK/'routed-report.json',report)
    print(json.dumps({'candidate':report['candidate'],'counts':report['counts'],'protected_objects_retained':report['protected_objects_retained'],'status':report['status']}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('stage',choices=['prepare','import']);parser.add_argument('--ses',type=Path);args=parser.parse_args()
    if args.stage=='prepare':prepare()
    else:
        assert args.ses and args.ses.is_file(),'--ses must identify an existing local session file'
        import_session(args.ses.resolve())
