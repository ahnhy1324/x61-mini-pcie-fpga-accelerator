"""Receipt-checked SES import: exact original PCB plus verified new copper.

Never saves the source or changes a footprint. Native import operates on a
second board whose original copper is locked; only new routes are copied to
the untouched original board. Final native DRC is still mandatory.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse
import hashlib
import json
import math
import sys
import pcbnew as p

ROOT = next(q for q in Path(__file__).resolve().parents if (q / 'scripts/route_card_a3.py').exists())
sys.path.insert(0, str(ROOT / 'scripts'))
from route_card_a3 import track_key, pad_keys, save, count
from card_stack_profiles import card_profile

POSITION_TOLERANCE_NM = 200
ANGLE_TOLERANCE_DEG = .000001


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def angle_error(a, b):
    return abs((a-b+180) % 360-180)


def placement_guard(original, imported, tolerance_nm=POSITION_TOLERANCE_NM):
    """Check identity and electrical geometry before accepting new routes.

    200 nm bounds DSN/SES .1 um coordinate rounding, not physical placement
    tolerance. Rotation may differ by at most 1e-6 degree; side is exact.
    No accepted position or rotation is applied to the output footprint.
    """
    first = {f.m_Uuid.AsString(): f for f in original.GetFootprints()}
    second = {f.m_Uuid.AsString(): f for f in imported.GetFootprints()}
    assert first.keys() == second.keys(), 'SES changed footprint identities'
    changes, pad_changes = [], []
    for uid, before in first.items():
        after = second[uid]
        ref = before.GetReference()
        assert (ref, before.GetValue(), before.GetFPIDAsString(), before.GetLayer(), before.GetAttributes()) == (
            after.GetReference(), after.GetValue(), after.GetFPIDAsString(), after.GetLayer(), after.GetAttributes()), ('SES changed component identity/side/attributes', ref)
        delta = math.dist(tuple(before.GetPosition()), tuple(after.GetPosition()))
        rotation = angle_error(before.GetOrientationDegrees(), after.GetOrientationDegrees())
        assert delta <= tolerance_nm and rotation <= ANGLE_TOLERANCE_DEG, ('SES moved component beyond rounding allowance', ref, delta, rotation)
        if delta or rotation:
            changes.append({'ref': ref, 'position_error_nm': delta, 'angle_error_degrees': rotation})
        a = {q.m_Uuid.AsString(): q for q in before.Pads()}
        z = {q.m_Uuid.AsString(): q for q in after.Pads()}
        assert a.keys() == z.keys(), ('SES changed pad identities', ref)
        def metadata(q):
            return (q.GetNumber(), q.GetNetCode(), q.GetNetname(), tuple(q.GetSize()), tuple(q.GetDrillSize()),
                    q.GetAttribute(), q.GetShape(), q.GetDrillShape(), q.GetLayerSet().FmtHex(),
                    tuple(q.GetOffset()), q.GetRoundRectRadiusRatio(), q.GetChamferRectRatio())
        for pad_id, old in a.items():
            new = z[pad_id]
            assert metadata(old) == metadata(new), ('SES changed pad shape/net/technology', ref, old.GetNumber())
            distance = math.dist(tuple(old.GetPosition()), tuple(new.GetPosition()))
            turn = angle_error(old.GetOrientationDegrees(), new.GetOrientationDegrees())
            assert distance <= tolerance_nm and turn <= ANGLE_TOLERANCE_DEG, ('SES changed pad geometry beyond rounding allowance', ref, old.GetNumber(), distance, turn)
            if distance or turn:
                pad_changes.append({'ref': ref, 'pad': old.GetNumber(), 'position_error_nm': distance, 'angle_error_degrees': turn})
    return {'pass': True, 'position_tolerance_nm': tolerance_nm, 'angle_tolerance_degrees': ANGLE_TOLERANCE_DEG,
            'footprints': len(first), 'pads': sum(len(list(f.Pads())) for f in first.values()),
            'side_and_identity_exact': True, 'rounding_footprints': changes, 'rounding_pads': pad_changes,
            'maximum_FP_position_error_nm': max((q['position_error_nm'] for q in changes), default=0),
            'maximum_pad_position_error_nm': max((q['position_error_nm'] for q in pad_changes), default=0),
            'output_policy': 'Keep the exact original footprint objects. None of the imported placement changes are applied.'}


def geometry_kind(t):
    if t.Type() == p.PCB_VIA_T:
        v = p.Cast_to_PCB_VIA(t)
        return ('via', v.GetNetname(), v.GetWidth(p.F_Cu), v.GetDrillValue(), v.GetViaType(), v.TopLayer(), v.BottomLayer())
    assert t.Type() == p.PCB_TRACE_T, ('Unsupported imported copper type', t.Type())
    return ('track', t.GetNetname(), t.GetLayer(), t.GetWidth())


def duplicate_distance(a, b):
    if a.Type() == p.PCB_VIA_T:
        return math.dist(tuple(a.GetPosition()), tuple(b.GetPosition()))
    x, y = tuple(a.GetStart()), tuple(a.GetEnd())
    z, w = tuple(b.GetStart()), tuple(b.GetEnd())
    return min(max(math.dist(x,z), math.dist(y,w)), max(math.dist(x,w), math.dist(y,z)))


def validate_receipt(source, session, router_input):
    """Bind a successful local run to the CURRENT PCB, DSN and SES bytes.

    This is an integrity/provenance record, not a cryptographic signature or
    electrical acceptance. Old diagnostic SES files without receipts fail.
    """
    from run_local_router import JAR, JAR_SHA, JAVA, dsn_layer_order
    source, session, router_input = map(lambda x: Path(x).resolve(), (source, session, router_input))
    receipt_path = Path(str(session) + '.receipt.json')
    assert receipt_path.is_file(), 'Router receipt missing: legacy diagnostic SES cannot enter the regular import pipeline'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    metadata = json.loads(router_input.read_text(encoding='utf-8'))
    dsn = (ROOT / metadata['dsn']).resolve()
    assert receipt['schema_version'] == 1 and receipt['wrapper'] == 'scripts/run_local_router.py', 'Unsupported run receipt'
    assert receipt['status'] == 'completed' and receipt['exit_code'] == 0 and receipt['failure'] is None, 'Router did not complete successfully'
    assert sha(dsn) == metadata['sha256'], 'Current DSN differs from router-input.json'
    def unchanged(record, expected_path, expected_sha, kind):
        assert record and Path(record['path']).resolve() == expected_path, f'{kind} path does not match the current job'
        assert record['unchanged'] is True and record['sha256'] == record['sha256_after'] == expected_sha, f'{kind} changed during/after routing'
        assert sha(expected_path) == expected_sha, f'{kind} bytes no longer match the receipt'
    unchanged(receipt['input_dsn'], dsn, metadata['sha256'], 'Input DSN')
    unchanged(receipt['start_candidate'], source, sha(source), 'Start candidate')
    unchanged(receipt['router_jar'], JAR.resolve(), JAR_SHA, 'Freerouting JAR')
    assert Path(receipt['java_path']).resolve() == JAVA.resolve(), 'Unexpected Java executable'
    out = receipt['output_ses']
    assert out and Path(out['path']).resolve() == session and out['sha256'] == sha(session), 'SES output does not match its run receipt'
    invocation = receipt['invocation']
    invocation_path = Path(invocation['path']).resolve()
    assert invocation_path.is_relative_to(ROOT / 'build/routing-tools/runs'), 'Invocation record is outside the local router run directory'
    unchanged(invocation, invocation_path, invocation['sha256'], 'Invocation')
    argv = json.loads(invocation_path.read_text(encoding='utf-8'))
    assert isinstance(argv, list) and argv and Path(argv[0]).resolve() == JAVA.resolve(), 'Unexpected invocation executable'
    physical_layers=dsn_layer_order(dsn)
    assert physical_layers==metadata['dsn_layer_order'],'DSN physical layer order differs from routing manifest'
    layer_flags=[a for a in argv if a.startswith('--router.layers.routable=')]
    assert len(layer_flags)==1
    booleans=layer_flags[0].split('=',1)[1].split(',')
    assert len(booleans)==len(physical_layers) and all(q in ('true','false') for q in booleans)
    assert [q=='true' for q in booleans]==metadata['router_layers_routable'],'Router allowed layers differ from manifest'
    for flag, expected in (('-de', dsn), ('-do', session), ('-jar', JAR.resolve())):
        assert argv.count(flag) == 1, f'Invocation requires exactly one {flag}'
        assert Path(argv[argv.index(flag)+1]).resolve() == expected, f'Invocation {flag} does not match receipt'
    return {'pass': True, 'receipt': receipt_path.relative_to(ROOT).as_posix(),
            'receipt_sha256': sha(receipt_path), 'router_input_sha256': sha(router_input),
            'dsn_sha256': metadata['sha256'], 'start_candidate_sha256': sha(source),
            'ses_sha256': sha(session), 'router_jar_sha256': JAR_SHA,
            'invocation_sha256': invocation['sha256'], 'exit_code': receipt['exit_code']}


def merge_geometry_only(source, session):
    """Diagnostic geometry operation; it does not certify a router run.

    Use merge_session for regular imports. This lower-level entry point keeps
    the historical receipt-less probe usable as an explicitly marked test.
    """
    source, session = Path(source), Path(session)
    source_hash, session_hash = sha(source), sha(session)
    output = p.LoadBoard(str(source))
    native = p.LoadBoard(str(source))
    original = {t.m_Uuid.AsString(): t for t in output.GetTracks()}
    original_keys = Counter(track_key(t) for t in output.GetTracks())
    original_pad_keys = pad_keys(output)
    original_nets = {code: n.GetNetname() for code,n in output.GetNetsByNetcode().items()}
    for t in native.GetTracks():
        t.SetLocked(True)
    assert p.ImportSpecctraSES(native, str(session)), 'Native KiCad SES import failed'
    imported = {t.m_Uuid.AsString(): t for t in native.GetTracks()}
    # Locked copper must retain both identity and EXACT geometry. Never
    # reinterpret the loss of an entire protected route as numeric tolerance.
    assert original.keys() <= imported.keys(), 'Native import removed locked original copper'
    assert all(track_key(t) == track_key(imported[uid]) for uid,t in original.items()), 'Native import changed locked original copper'
    assert original_nets == {code: n.GetNetname() for code,n in native.GetNetsByNetcode().items()}, 'SES changed net names or codes'
    placement = placement_guard(output, native)
    by_kind = defaultdict(list)
    for t in output.GetTracks():
        by_kind[geometry_kind(t)].append(t)
    added, duplicates = [], []
    for uid,t in imported.items():
        if uid in original:
            continue
        kind = geometry_kind(t)
        candidates = by_kind[kind]
        same = [(duplicate_distance(t, old), old) for old in candidates]
        nearest = min(same, key=lambda q:q[0]) if same else None
        if nearest and nearest[0] <= POSITION_TOLERANCE_NM:
            duplicates.append({'imported_uuid':uid,'existing_uuid':nearest[1].m_Uuid.AsString(),
                               'kind':kind[0],'net':t.GetNetname(),'maximum_endpoint_error_nm':nearest[0]})
            continue
        net = output.FindNet(t.GetNetname())
        assert net and net.GetNetname() == t.GetNetname(), ('Unknown imported net', t.GetNetname())
        if t.Type() == p.PCB_VIA_T:
            v = p.Cast_to_PCB_VIA(t)
            assert v.GetViaType() == p.VIATYPE_THROUGH and v.TopLayer() == p.F_Cu and v.BottomLayer() == p.B_Cu, 'Unreviewed via layer span/type'
            allowed_vias={(p.FromMM(.4),p.FromMM(.2))}
            if output.GetCopperLayerCount()==8:allowed_vias.add((p.FromMM(.35),p.FromMM(.15)))
            assert (v.GetWidth(p.F_Cu),v.GetDrillValue()) in allowed_vias, 'Unreviewed router via dimensions'
            new = p.PCB_VIA(output)
            new.SetPosition(v.GetPosition());new.SetWidth(v.GetWidth(p.F_Cu));new.SetDrill(v.GetDrillValue())
            new.SetViaType(v.GetViaType());new.SetLayerPair(v.TopLayer(), v.BottomLayer())
        else:
            profile=card_profile(output)
            assert t.GetLayer() in profile.ids(output,profile.routing), 'Router put a new track on a GND reference layer'
            new = p.PCB_TRACK(output)
            new.SetStart(t.GetStart());new.SetEnd(t.GetEnd());new.SetLayer(t.GetLayer());new.SetWidth(t.GetWidth())
        new.SetNet(net);new.SetLocked(t.IsLocked());output.Add(new)
        assert track_key(new) == track_key(t), 'Imported route cloning changed geometry'
        by_kind[kind].append(new)
        added.append({'imported_uuid':uid,'output_uuid':new.m_Uuid.AsString(),'kind':kind[0],'net':new.GetNetname()})
    actual = {t.m_Uuid.AsString(): t for t in output.GetTracks()}
    assert original.keys() <= actual.keys()
    assert all(track_key(t) == track_key(actual[uid]) for uid,t in original.items())
    assert not (original_keys-Counter(track_key(t) for t in output.GetTracks()))
    assert original_pad_keys == pad_keys(output), 'Original pad geometry changed'
    assert sha(source) == source_hash and sha(session) == session_hash
    report = {'status':'DIAGNOSTIC_GEOMETRY_ONLY_UNVERIFIED_SESSION','source_sha256':source_hash,'session_sha256':session_hash,
              'native_import_original_copper_locked':True,'original_copper_count':len(original),
              'original_copper_uuids_and_geometry_preserved_exact':True,'original_pads_preserved_exact':True,
              'net_names_and_codes_preserved_exact':True,'placement_validation':placement,
              'copied_new_tracks':sum(q['kind']=='track' for q in added),'copied_new_vias':sum(q['kind']=='via' for q in added),
              'skipped_duplicate_count':len(duplicates),'skipped_duplicates':duplicates,'added_objects':added,
              'requires':'Save/refill/reload, native all-severity DRC, protected-circuit audits, and completion of remaining connectivity.'}
    return output, report


def merge_session(source, session, router_input):
    receipt = validate_receipt(source, session, router_input)
    board, report = merge_geometry_only(source, session)
    metadata=json.loads(Path(router_input).read_text(encoding='utf8'))
    if 'allowed_new_nets' in metadata:
        allowed=set(metadata['allowed_new_nets'])
        assert all(row['net'] in allowed for row in report['added_objects']), 'Router modified a protected net'
    assert report['source_sha256'] == receipt['start_candidate_sha256'] and report['session_sha256'] == receipt['ses_sha256']
    assert receipt == validate_receipt(source, session, router_input), 'Run artifacts changed during import'
    report.update({'status': 'RECEIPT_CHECKED_IMPORT_CANDIDATE_NOT_RELEASED', 'run_receipt': receipt})
    return board, report


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--ses',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--router-input',type=Path,default=ROOT/'build/card-routing/router-input.json')
    args=parser.parse_args()
    assert args.output.resolve().is_relative_to(ROOT/'build'), 'Candidate writes are restricted to repository build/'
    assert args.output.resolve()!=args.input.resolve(), 'Do not overwrite an input board'
    board,report=merge_session(args.input,args.ses,args.router_input)
    save(board,args.output,args.input)
    report['output_sha256']=sha(args.output)
    report['counts_after_refill_save_reload']=count(p.LoadBoard(str(args.output)))
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:report[key] for key in ('original_copper_count','copied_new_tracks','copied_new_vias','skipped_duplicate_count','counts_after_refill_save_reload')},indent=2))
