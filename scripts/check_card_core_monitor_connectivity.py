"""Compare the KiCad ERC and XML netlist of the staged A3 monitor with Rev A3."""

import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

from stage_card_core_monitor_candidate import REUSE, ROOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_netlist(path):
    tree = ElementTree.parse(path)
    nets = {net.get('name'): {(node.get('ref'), node.get('pin')) for node in net.findall('node')}
            for net in tree.findall('./nets/net')}
    parts = {p.get('ref'): (p.findtext('value'), p.findtext('footprint'),
                           {f.get('name'): f.text for f in p.findall('./fields/field')}.get('MPN'))
             for p in tree.findall('./components/comp')}
    return nets, parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--netlist', required=True, type=Path)
    parser.add_argument('--erc', required=True, type=Path)
    parser.add_argument('--polymer-120ohm', action='store_true')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()

    released_netlist = ROOT / 'review/fabrication/card-review-netlist.xml'
    old, old_parts = read_netlist(released_netlist)
    new, new_parts = read_netlist(args.netlist)
    erc = json.loads(args.erc.read_text(encoding='utf-8'))
    assert len(erc['sheets']) == 17 and not any(sheet['violations'] for sheet in erc['sheets'])
    changed = {name for name in old if old[name] != new.get(name)}
    new_nets = set(new) - set(old)
    rails = [rail for row in REUSE.values() for rail, _, _ in row]
    dampers = dict(zip(('SERDES_1V1', 'RX_1V1', 'TX_1V1'), ('C158', 'C159', 'C160'))) if args.polymer_120ohm else {}
    assert changed == {'GND', 'INPUT_OK', 'VIN_PROTECTED'} | {
        prefix + rail for prefix in ('SENSE_', 'KELVIN_') for rail in rails} | set(dampers)
    assert new_nets == {'CORE_REF_1V2', 'CT_REF_OK', 'REF_OK_SENSE', 'unconnected-(U45-NR-Pad5)'} | {
        'AMP_FB_' + rail for rail in rails}
    for index, (rail, upper, lower) in enumerate(rail for row in REUSE.values() for rail in row):
        amp = ('U43', 'U44')[index // 2]
        plus, minus, out = [('3', '2', '1'), ('5', '6', '7')][index % 2]
        assert new['KELVIN_' + rail] == (old['KELVIN_' + rail] - {(upper, '1')}) | {(amp, plus)}
        assert new['AMP_FB_' + rail] == {(amp, minus), (upper, '2'), (lower, '1')}
        assert new['SENSE_' + rail] == (old['SENSE_' + rail] - {(upper, '2'), (lower, '1')}) | {
            (amp, out), (upper, '1')}
        assert (lower, '2') in new['CORE_REF_1V2']
    assert new['INPUT_OK'] == old['INPUT_OK'] | {('U46', '1')}
    assert {('U45', '6'), ('C156', '1'), ('R153', '1')} <= new['CORE_REF_1V2']
    assert new['REF_OK_SENSE'] == {('U46', '5'), ('R153', '2'), ('R154', '1')}
    assert new['CT_REF_OK'] == {('U46', '4'), ('C157', '1')}
    assert set(old_parts) <= set(new_parts)
    if dampers:
        for rail, ref in dampers.items():
            assert new[rail] == old[rail] | {(ref, '1')}
            assert (ref, '2') in new['GND']
            assert new_parts[ref][2] == 'T58A0107M6R3C0200'
        assert all(new_parts[ref] == old_parts[ref] for ref in ('FB3', 'FB4', 'FB5'))
        assert new_parts['R139'][2] == 'RC0201FR-0724R9L'

    files = sorted(list(args.candidate.glob('*.kicad_sch')) + list(args.candidate.glob('*.kicad_sym')))
    report = {'kicad_version': erc['kicad_version'], 'erc_sheet_count': len(erc['sheets']),
              'erc_violations': 0, 'a3_xml_sha256': digest(released_netlist),
              'candidate_source_sha256': {f.name: digest(f) for f in files},
              'previous_net_count': len(old), 'candidate_net_count': len(new),
              'unchanged_net_count': len(old) - len(changed),
              'changed_nets': {n: {'added_pins': sorted(new[n] - old[n]), 'removed_pins': sorted(old[n] - new[n])}
                               for n in sorted(changed)},
              'new_nets': {n: sorted(new[n]) for n in sorted(new_nets)},
              'changed_parts': sorted(k for k in old_parts if old_parts[k] != new_parts[k]),
              'added_parts': sorted(set(new_parts) - set(old_parts))}
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
