"""Apply the individually inspected ALL Cu delta and only C114's 0.15 mm move."""
from eight_finish_helpers import *
from route_card_bga_power_rework import _key, _new_item
import import_eight_general_rework as audit
import collections,re

src=ROOT/'build/card-completion-eight-manual-eecs15/candidate.kicad_pcb'
assert sha(src)=='8d12a2712acde191ddd8c85f3158c11ae04a7d5b49831d55afb0bee99f3481df'
delta_path=ROOT/'build/card-eight-all-manual/c114-vip-v2/exact-delta.json'
delta=json.loads(delta_path.read_text())
W=ROOT/'build/card-completion-eight-manual-all14';W.mkdir(exist_ok=False)
b=p.LoadBoard(str(src));byid={t.m_Uuid.AsString():t for t in b.GetTracks()}
for row in delta['removed']:
    t=byid[row['uuid']];assert json.dumps(_key(t))==json.dumps(row['key']);b.Remove(t)
for row in delta['added']:
    assert row['uuid'] not in byid
    t=_new_item(b,row['key']);t.m_Uuid.Clone(p.KIID(row['uuid']))
assert len(delta['footprint_moves'])==1
move=delta['footprint_moves'][0];assert move['reference']=='C114'
fp=b.FindFootprintByReference('C114');assert fp.m_Uuid.AsString()==move['uuid']
assert fp.GetPosition()==p.VECTOR2I(p.FromMM(106.27),p.FromMM(114.1875))
assert fp.GetOrientationDegrees()==180 and fp.GetLayer()==p.F_Cu
fp.SetPosition(p.VECTOR2I(p.FromMM(106.27),p.FromMM(114.3375)))
dst=W/'candidate.kicad_pcb';save8(b,dst,src)

def c114_only_guard(source,candidate):
    def rows(path):
        out=[];poses=[]
        for block in audit.token_guard.top(Path(path).read_text(encoding='utf8')):
            kind=audit.token_guard.tokens(block)[1]
            if kind in ('segment','arc','via'):continue
            if kind=='zone':block=audit.token_guard.without_fill(block)
            if kind=='footprint' and re.search(r'\(property\s+"Reference"\s+"C114"',block):
                m=re.search(r'\(at\s+[^)]+\)',block);poses.append(m.group(0))
                block=block[:m.start()]+'(at C114_SCOPED_POSITION 180)'+block[m.end():]
            out.append(audit.token_guard.tokens(block))
        return collections.Counter(out),poses
    aa,old=rows(source);zz,new=rows(candidate)
    assert old==['(at 106.27 114.1875 180)'] and new==['(at 106.27 114.3375 180)']
    assert aa==zz,'Unreviewed non-copper change outside C114 position'
    return {'pass':True,'all_non_copper_tokens_exact_except_C114_footprint_at':True,
            'C114_original_at':old[0],'C114_candidate_at':new[0],
            'all_other_footprints_pads_models_fields_drawings_zones_and_stack_exact':True,
            'electrical_comparison_uses_actual_source_without_normalization':True}

audit.non_copper_token_guard=c114_only_guard
report={'source':str(src),'source_sha256':sha(src),'candidate':str(dst),'candidate_sha256':sha(dst),
        'method':'Exact manually reviewed ALL Cu delta plus sole explicit C114 position move; no routing search',
        'integrated_delta_path':str(delta_path),'integrated_delta_sha256':sha(delta_path),'delta':delta,
        'root_direct_native_review':'All ten saved Cu and assembly/mask/silk before/after images inspected; capacitor supply width preserved, GND lead effectively equal, supply-via lead shorter. Decoupling separation increase 0.149 mm recorded.'}
write(W/'delta.json',report);audit.full_audit(src,dst,report);write(W/'audit.json',report)
print('REVIEWED_ALL_C114_MERGE_PASS',sha(dst),count(b),flush=True)
