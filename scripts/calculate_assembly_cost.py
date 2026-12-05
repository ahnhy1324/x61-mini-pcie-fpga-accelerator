"""Recount actual CAD joints and reproduce the existing partial assembly model.

Run with KiCad's Python. --verify-model-only needs only ordinary Python.
No CAD, quote-observations, carts or vendor services are changed. The published
2026-08-20 fee assumptions and stored USD/KRW conversion remain fixed; this is
not a component, bare-PCB, freight, tax or complete-PCBA quote.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'docs/manufacturing/assembly-cost-model.json'
BOARDS = {
    'card': ROOT / 'hardware/x61_accel/x61_accel-manual-review.kicad_pcb',
    'bench': ROOT / 'hardware/pcie_interface_bench/pcie_interface_bench.kicad_pcb',
}
FEES = {
    'setup_per_smt_side_usd': 25.56, 'stencil_per_smt_side_usd': 8.21,
    'feeder_per_group_usd': 1.53, 'rigid_fixtures_assumed': 2,
    'rigid_fixture_each_usd': 8.21, 'placement_confirmation_usd': .45,
    'hand_soldering_labor_per_order_usd': 3.58,
    'smt_per_joint_usd_up_to50000': .0016,
    'manual_per_joint_usd_up_to10000': .0164,
    'minimum_smt_per_board_assumed_usd': .48,
    'xray_component_tiers': [[10,1.64],[50,.82],[200,.49],[500,.33],
                             [1000,.25],[3000,.16],[99999,.082]],
}


def natural(ref):
    return (re.sub(r'\d+', '', ref), int(re.sub(r'\D', '', ref) or 0))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(board, usd_krw):
    """Apply the old model unchanged for its supported 5/10/20-board range."""
    result = []
    for quantity in (5,10,20):
        smt_total = board['smt_joints'] * quantity
        manual_total = board['manual_joints'] * quantity
        assert smt_total <= 50000 and manual_total <= 10000
        count = board['leadless_components_assumed'] * quantity
        xray_rate = next(rate for upper,rate in FEES['xray_component_tiers'] if count <= upper)
        smt = smt_total * FEES['smt_per_joint_usd_up_to50000']
        fields = {
            'setup': board['smd_sides'] * FEES['setup_per_smt_side_usd'],
            'stencil': board['smd_sides'] * FEES['stencil_per_smt_side_usd'],
            'feeder': board['feeder_groups_provisional'] * FEES['feeder_per_group_usd'],
            'fixtures_assumed': FEES['rigid_fixtures_assumed'] * FEES['rigid_fixture_each_usd'],
            'placement_confirmation': FEES['placement_confirmation_usd'],
            'hand_soldering_labor': FEES['hand_soldering_labor_per_order_usd'] if manual_total else 0,
            'smt': smt, 'manual': manual_total * FEES['manual_per_joint_usd_up_to10000'],
            'xray': count * xray_rate,
            'minimum_smt_surcharge_assumed': max(0, quantity * FEES['minimum_smt_per_board_assumed_usd'] - smt),
        }
        # Existing report rounds USD to cents before converting to whole KRW.
        total = round(sum(fields.values()),2)
        result.append({'quantity': quantity, **{k:round(v,6) for k,v in fields.items()},
                       'partial_cost_usd':round(total,2), 'partial_cost_krw':round(total * usd_krw)})
    return result


def verify_existing(model):
    failures = []
    for board in model['boards']:
        old = {s['quantity']:s for s in board['scenarios']}
        for calculated in scenarios(board, model['usd_krw']):
            for key,value in calculated.items():
                expected = old[calculated['quantity']][key]
                if abs(value-expected) > 1e-6:
                    failures.append([board['board'],calculated['quantity'],key,expected,value])
    assert not failures, failures
    return {'boards':len(model['boards']),'scenarios':sum(len(b['scenarios']) for b in model['boards']),
            'result':'all saved fee rows reproduced without changing fee assumptions'}


def field(footprint, name):
    value = footprint.GetFieldByName(name)
    return value.GetText().strip() if value else ''


def smt_land_groups(footprint, pcb):
    """Count paste-served physical copper lands, not stencil window count.

    Repeated same-number overlapping copper primitives form one physical land.
    Separate same-number connector anchors remain separate joints. Match the
    actual paste geometry to copper geometry, so split QFN EP stencil windows
    and unnumbered X2SON paste apertures neither disappear nor multiply joints.
    This is a CAD-derived provisional fee count, not a vendor billing rule.
    """
    pads = list(footprint.Pads())
    counts, apertures, details = [], 0, []
    for side,cu,paste_layer in [('F',pcb.F_Cu,pcb.F_Paste),('B',pcb.B_Cu,pcb.B_Paste)]:
        copper = [p for p in pads if p.GetAttribute() == pcb.PAD_ATTRIB_SMD and p.IsOnLayer(cu)]
        paste = [p for p in pads if p.IsOnLayer(paste_layer)]
        apertures += len(paste)
        if not paste:
            continue
        shapes = [p.GetEffectiveShape(cu) for p in copper]
        parent = list(range(len(copper)))
        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]; i = parent[i]
            return i
        for i,a in enumerate(copper):
            for j in range(i):
                if a.GetNumber() == copper[j].GetNumber() and shapes[i].Collide(shapes[j]):
                    parent[find(i)] = find(j)
        covered = set()
        for aperture in paste:
            shape = aperture.GetEffectiveShape(paste_layer)
            hits = {find(i) for i,s in enumerate(shapes) if shape.Collide(s)}
            assert len(hits) == 1, (footprint.GetReference(),side,'paste aperture must match one copper land',len(hits))
            covered.update(hits)
        counts.append((side,len(covered)))
        groups = defaultdict(list)
        for i,pad in enumerate(copper):
            if find(i) in covered: groups[find(i)].append(pad.GetNumber())
        details += [{'side':side,'pin_numbers':sorted(set(numbers))} for numbers in groups.values()]
    return sum(n for _,n in counts), apertures, counts, details


def scan(board_id, path, expected_sha=None):
    import pcbnew as pcb
    source_hash = sha(path)
    if expected_sha: assert source_hash == expected_sha.lower(), (path,source_hash,expected_sha)
    board = pcb.LoadBoard(str(path))
    smts, through_hole, excluded, leadless, feeder_map = [], [], [], [], defaultdict(list)
    footprints = list(board.GetFootprints())
    sides = set()
    for footprint in sorted(footprints,key=lambda f:natural(f.GetReference())):
        ref = footprint.GetReference(); pads = list(footprint.Pads())
        fp = str(footprint.GetFPID().GetLibItemName())
        is_copper_tie = footprint.IsNetTie()
        reason = ('copper_net_tie' if is_copper_tie else 'DNP' if footprint.IsDNP()
                  else 'exclude_from_BOM' if footprint.IsExcludedFromBOM()
                  else 'testpoint_or_mounting_hole' if ref.startswith(('TP','H')) else '')
        if is_copper_tie:
            assert footprint.IsExcludedFromBOM() and footprint.IsExcludedFromPosFiles(), ref
            assert not any(p.IsOnLayer(pcb.F_Paste) or p.IsOnLayer(pcb.B_Paste) or
                           p.GetAttribute() == pcb.PAD_ATTRIB_PTH for p in pads), ref
        if reason:
            excluded.append({'ref':ref,'reason':reason,'pads':len(pads),
                             'exclude_from_bom':footprint.IsExcludedFromBOM(),
                             'exclude_from_pos':footprint.IsExcludedFromPosFiles()})
            continue
        joints, apertures, side_counts, lands = smt_land_groups(footprint,pcb)
        pth = [p for p in pads if p.GetAttribute() == pcb.PAD_ATTRIB_PTH]
        if pth:
            through_hole.append({'ref':ref,'joints':len(pth),
                                 'pin_numbers':[p.GetNumber() for p in pth]})
        if joints:
            mpn = field(footprint,'MPN'); value = footprint.GetValue()
            identity = mpn or value
            # Match the old provisional identity rule. No side split is added
            # to the fee model; actual feeder loading can differ by machine.
            feeder_map[(identity,fp)].append(ref)
            sides.update(side for side,n in side_counts if n)
            smts.append({'ref':ref,'mpn':identity,'identity_source':'PCB_MPN' if mpn else 'PCB_value_fallback',
                         'mpn_verified_field':mpn,'value':value,'fp':fp,
                         'shape_joints':joints,'paste_apertures':apertures,
                         'side':'B' if footprint.IsFlipped() else 'F',
                         **({'windowed_paste_land_mapping':lands} if apertures != joints else {})})
            if re.search(r'BGA|QFN|SON|DFN|LGA|RGP20',fp,re.I):leadless.append(ref)
        elif not pth:
            excluded.append({'ref':ref,'reason':'no_SMT_paste_or_PTH_joint','pads':len(pads),
                             'exclude_from_bom':footprint.IsExcludedFromBOM(),
                             'exclude_from_pos':footprint.IsExcludedFromPosFiles()})
    assert sha(path) == source_hash, 'PCB changed while counting; rerun after generator finishes'
    fitted = {p['ref'] for p in smts+through_hole}
    assert len(fitted)+len(excluded)==len(footprints)
    return {'board':board_id,'source':path.relative_to(ROOT).as_posix(),'sha256':source_hash,
            'footprints_total':len(footprints),'pad_objects_total':sum(len(list(f.Pads())) for f in footprints),
            'fitted_component_count':len(fitted),'smd_components':len(smts),'smd_sides':len(sides),
            'smt_joints':sum(s['shape_joints'] for s in smts),
            'paste_apertures':sum(s['paste_apertures'] for s in smts),
            'th_components':len(through_hole),'manual_joints':sum(t['joints'] for t in through_hole),
            'feeder_groups_provisional':len(feeder_map),'leadless_components_assumed':len(leadless),
            'leadless_refs_assumed':leadless,'excluded_items':excluded,
            'excluded_counts':dict(Counter(e['reason'] for e in excluded)),
            'feeder_groups':[{'identity':identity,'fp':fp,'refs':refs} for (identity,fp),refs in sorted(feeder_map.items())],
            'smts':smts,'through_hole':through_hole}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline',type=Path,default=MODEL)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--verify-model-only',action='store_true')
    ap.add_argument('--expect-card-sha')
    args = ap.parse_args()
    model = json.loads(args.baseline.read_text(encoding='utf-8'))
    validation = verify_existing(model)
    if args.verify_model_only:
        print(json.dumps(validation,indent=2)); return
    if not args.output:ap.error('--output is required to write a refreshed model')
    model['fee_assumptions'] = FEES
    model['recalculated_at_utc'] = datetime.now(timezone.utc).isoformat()
    model['counter_version'] = 1
    model['counting_basis'] = {
        'SMT':'Physical copper lands served by actual saved F/B.Paste geometry. Overlapping same-number copper primitives merge; separate connector anchors do not. Multiple EP paste windows count as one joint.',
        'PTH':'Each plated through-hole pad shape of a fitted component is one provisional manual joint; NPTH and board vias excluded.',
        'exclusions':'DNP, excluded-from-BOM, copper-only NetTie with BOM/POS exclusions, testpoints/mounting holes and no-paste/no-PTH board features.',
        'feeder':'Provisional PCB MPN (otherwise value) + footprint identity, independent of side; final procurement/reels and vendor process can change feeder count.',
        'Xray':'Provisional BGA/QFN/SON/DFN/LGA/RGP20 footprint classification; sensor SOT-563 is not added as a leadless part.',
        'fees':'Preserved 2026-08-20 source rates, 5/10/20 quantities, two assumed rigid fixtures and minimum SMT surcharge; no vendor acceptance or complete PCBA cost is asserted.'}
    model['previous_fee_model_verification'] = validation
    model['boards'] = [scan(key,path,args.expect_card_sha if key=='card' else None) for key,path in BOARDS.items()]
    for board in model['boards']:board['scenarios'] = scenarios(board,model['usd_krw'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(model,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps([{k:v for k,v in b.items() if k in ('board','sha256','footprints_total','smd_components','smt_joints','paste_apertures','manual_joints','feeder_groups_provisional','leadless_components_assumed','excluded_counts','scenarios')} for b in model['boards']],indent=2))


if __name__ == '__main__':main()
