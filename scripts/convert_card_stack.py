"""Explicit six-to-eight layer card conversion into a new candidate.

Preserves all pad identities and physical track geometry while moving inner
copper by role. Does not route, qualify impedance, or approve fabrication.
Historical A0/A2/A3 six-layer generators are not silently changed.
"""
from pathlib import Path
import argparse
import json
import shutil
import pcbnew as p
from card_stack_profiles import card_profile, SIX_LAYER, EIGHT_LAYER
from card_stack_design import requested_eight_layer_stack, NOMINAL_COPPER_DIELECTRIC_MM
from route_card_a3 import save, sha, track_key, pad_keys
from card_stack_display import _expression


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    src, dst = args.input.resolve(), args.output.resolve()
    assert src != dst and not dst.exists(), 'Conversion requires a new output path'
    source_hash = sha(src)
    b = p.LoadBoard(str(src))
    assert card_profile(b) == SIX_LAYER, 'Only an explicit six-layer source may be converted'
    before_pads = pad_keys(b)
    numbered = {q.m_Uuid.AsString(): (q.GetNetname(), q.GetNumber())
                for f in b.GetFootprints() for q in f.Pads()}
    before = {t.m_Uuid.AsString(): track_key(t) for t in b.GetTracks()}
    roles = dict(zip(SIX_LAYER.copper_order,
                     ('F.Cu', 'In1.Cu', 'In3.Cu', 'In4.Cu', 'In6.Cu', 'B.Cu')))
    ids = {b.GetLayerID(a): b.GetLayerID(z) for a, z in roles.items()}
    # Resolve the new layer names after enabling eight layers.
    old_names = {b.GetLayerID(a): a for a in roles}
    b.SetCopperLayerCount(8)
    ids = {old: b.GetLayerID(roles[name]) for old, name in old_names.items()}
    b.GetDesignSettings().SetBoardThickness(p.FromMM(NOMINAL_COPPER_DIELECTRIC_MM))
    for t in b.GetTracks():
        if t.Type() != p.PCB_VIA_T:
            t.SetLayer(ids[t.GetLayer()])
    for z in b.Zones():
        if z.GetIsRuleArea():
            old = set(z.GetLayerSet().Seq())
            layers = p.LSET()
            for layer in old:
                layers.AddLayer(ids.get(layer, layer))
            if set(old_names) <= old:
                layers.AddLayer(p.In2_Cu)
                layers.AddLayer(p.In5_Cu)
            z.SetLayerSet(layers)
        else:
            z.SetLayer(ids[z.GetLayer()])
    assert pad_keys(b) == before_pads
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Do not let route_card_a3.save rewrite a live project library table.
    stage = dst.parent / (dst.stem + '-conversion-source')
    stage.mkdir(exist_ok=False)
    basis = stage / src.name
    for suffix in ('.kicad_pro', '.kicad_dru'):
        if src.with_suffix(suffix).exists():
            shutil.copyfile(src.with_suffix(suffix), basis.with_suffix(suffix))
    save(b, dst, basis)
    text = dst.read_text(encoding='utf8')
    start = text.index('(stackup')
    old = _expression(text, start)
    # card_stack_display returns the complete expression, not an end offset.
    text = text[:start] + requested_eight_layer_stack() + text[start+len(old):]
    dst.write_text(text, encoding='utf8', newline='\n')
    actual = p.LoadBoard(str(dst))
    assert card_profile(actual) == EIGHT_LAYER
    assert pad_keys(actual) == before_pads
    assert numbered == {q.m_Uuid.AsString(): (q.GetNetname(), q.GetNumber())
                        for f in actual.GetFootprints() for q in f.Pads()}
    assert set(before) == {t.m_Uuid.AsString() for t in actual.GetTracks()}, 'Copper identity set changed'
    for t in actual.GetTracks():
        key = list(before[t.m_Uuid.AsString()])
        if key[0] == 'track':
            key[2] = ids[key[2]]
        assert tuple(key) == track_key(t), 'Copper changed beyond explicit layer mapping'
    assert sha(src) == source_hash
    report = {'source': str(src), 'source_sha256': source_hash,
              'candidate': str(dst), 'candidate_sha256': sha(dst),
              'layer_mapping': roles, 'pads_and_copper_identity_preserved': True,
              'stack_profile': EIGHT_LAYER.name, 'factory_approved': False,
              'required_followup': 'Refill/native DRC, all-net source graph, reference/SI/PI, CAM, 3D and visual review'}
    dst.with_suffix('.conversion.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
