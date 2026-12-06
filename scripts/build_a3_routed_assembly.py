"""Build the routed A3 purchase BOM and placement file from checked KiCad exports."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MANUFACTURING = ROOT / 'docs/manufacturing'
REVIEW = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'
BOARD = ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'


def digest(data):
    return sha256(data).hexdigest()


def rows(data):
    return list(csv.DictReader(StringIO(data.decode('utf-8-sig'))))


def csv_content(rows):
    buff = StringIO(newline='')
    writer = csv.DictWriter(buff, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buff.getvalue().encode('utf-8')


def build():
    assembly = json.loads((MANUFACTURING/'assembly-cost-model.json').read_bytes())
    board = next(row for row in assembly['boards'] if row['board'] == 'card')
    fitted = {row['ref'] for row in board['smts'] + board['through_hole']}
    assert len(fitted) == board['fitted_component_count']
    with ZipFile(REVIEW) as archive:
        reviewed = json.loads(archive.read('Evidence/a3-routed-review.json'))
        assert digest(BOARD.read_bytes()) == board['sha256'] == reviewed['board_sha256']
        original_bom = archive.read('Evidence/BOM-REVIEW.csv')
        original_cpl = archive.read('Evidence/CPL-REVIEW.csv')
    for name, data in [('BOM-REVIEW.csv', original_bom), ('CPL-REVIEW.csv', original_cpl)]:
        assert digest(data) == reviewed['output_sha256'][name]

    bom_rows = rows(original_bom)
    cpl_rows = rows(original_cpl)
    bom = {row['Reference']: row for row in bom_rows}
    cpl = {row['Ref']: row for row in cpl_rows}
    assert len(bom) == len(bom_rows) and len(cpl) == len(cpl_rows)
    assert fitted <= (bom.keys() & cpl.keys())
    assert set(cpl) - fitted == {'J1', 'J2'}
    assert all(int(bom[ref]['Qty']) == 1 and not bom[ref]['DNP'] for ref in fitted)
    assert all(bom[ref]['Value'] == cpl[ref]['Val']
               and bom[ref]['Footprint'].rsplit(':', 1)[-1] == cpl[ref]['Package']
               for ref in fitted)
    copper = [row['ref'] for row in board['excluded_items'] if row['reason'] == 'copper_net_tie']
    assert not (set(copper) & (bom.keys() | cpl.keys()))
    assert {ref for ref,row in bom.items() if row['DNP']} == {'R1', 'R2'}
    to_buy = [row for row in bom_rows if row['Reference'] in fitted]
    to_place = [row for row in cpl_rows if row['Ref'] in fitted]
    assert len(to_buy) == len(to_place) == len(fitted)

    baseline = {row['Reference']: row for row in rows(
        (MANUFACTURING/'a3-component-budget-bom-20261205.csv').read_bytes())}
    key_fields = ('Value', 'Footprint', 'MPN')
    changed = {ref for ref in fitted if ref not in baseline
               or any(bom[ref][key] != baseline[ref][key] for key in key_fields)}
    identity_path = MANUFACTURING / 'card-price-observations-20260906.json'
    identity_data = identity_path.read_bytes()
    matched_identities = {}
    for offer in json.loads(identity_data)['offers']:
        if offer['basket'] != 'selected':
            continue
        for ref in offer['references']:
            if (ref in fitted and not bom[ref]['MPN'] and ref in baseline
                    and bom[ref]['Value'] == baseline[ref]['Value'] == offer['expected_values'].get(ref)
                    and bom[ref]['Footprint'] == baseline[ref]['Footprint']):
                entry = {'mpn': offer['mpn'], 'source': offer['source_url']}
                assert matched_identities.setdefault(ref, entry) == entry
    selections_path = MANUFACTURING / 'a3-routed-passive-selections.json'
    selections_data = selections_path.read_bytes()
    selections = json.loads(selections_data)
    assert selections['board_sha256'] == board['sha256']
    unassigned = fitted - matched_identities.keys() - {ref for ref in fitted if bom[ref]['MPN']}
    selected_passives = {}
    for part in selections['parts']:
        for ref in part['refs']:
            assert ref in unassigned and ref not in selected_passives
            assert bom[ref]['Value'] in part['values'] and bom[ref]['Footprint'] == part['footprint']
            selected_passives[ref] = {'mpn': part['mpn'], 'source': part['source']}
    assert selected_passives.keys() == unassigned
    # Preserve schematic MPNs and identify the approved row used for each quote-only ordering field.
    for row in to_buy:
        recorded = matched_identities.get(row['Reference']) or selected_passives.get(row['Reference'])
        row['Quote MPN'] = row['MPN'] or (recorded['mpn'] if recorded else '')
        row['Quote MPN Source'] = 'KiCad' if row['MPN'] else (recorded['source'] if recorded else '')
    refs_by_mpn = defaultdict(list)
    for ref in sorted(fitted):
        if bom[ref]['MPN']:
            refs_by_mpn[bom[ref]['MPN']].append(ref)
    observations = json.loads((MANUFACTURING/'a3-routed-procurement-observations.json').read_bytes())
    offers = {offer['mpn']: offer for offer in observations['offers']}
    assert len(offers) == len(observations['offers'])
    assert {bom[ref]['MPN'] for ref in changed} <= offers.keys() <= refs_by_mpn.keys()
    counts = []
    for quantity in (5, 10, 20):
        lines = []
        for mpn, offer in offers.items():
            refs = refs_by_mpn[mpn]
            demand = quantity * len(refs)
            step = offer['step']
            order = ((max(demand, offer['minimum']) + step - 1) // step) * step
            price = (max((tier for tier in offer['usd'] if tier[0] <= order), key=lambda pair: pair[0])[1]
                     if offer['usd'] else None)
            lines.append({'mpn':mpn, 'refs':refs, 'units_required':demand,
                          'order_units_at_listed_minimum':order if price is not None else None,
                          'conditional_price_usd':float(Decimal(str(price)) * order) if price is not None else None,
                          'state':offer['state'], 'source':offer['source']})
        subtotal = sum(Decimal(str(line['conditional_price_usd'])) for line in lines
                       if line['conditional_price_usd'] is not None and line['state'] != 'reel_only')
        counts.append({'boards':quantity,'observed_refs_per_board':sum(len(line['refs']) for line in lines),
                       'priced_refs_in_subtotal_per_board':sum(
                           len(line['refs']) for line in lines
                           if line['conditional_price_usd'] is not None and line['state'] != 'reel_only'),
                       'conditional_subtotal_usd_excluding_full_reel':float(round(subtotal, 2)), 'lines':lines})

    report = {
        'board_sha256': board['sha256'],
        'source_bom_sha256': digest(original_bom), 'source_cpl_sha256': digest(original_cpl),
        'purchase_and_placement_count': len(fitted),
        'mechanical_and_copper_not_for_placement': sorted(set(cpl) - fitted),
        'references_with_kicad_mpn': sum(bool(row['MPN']) for row in to_buy),
        'references_with_matched_ordering_identity': len(matched_identities),
        'references_with_selected_passive_identity': len(selected_passives),
        'references_requiring_ordering_selection': sorted(row['Reference'] for row in to_buy if not row['Quote MPN']),
        'do_not_populate': ['R1', 'R2'],
        'added_or_changed_fitted_refs': sorted(changed),
        'removed_from_reference_bom': sorted(set(baseline) - set(bom)),
        'distinct_observed_mpns': len(offers),
        'quantities': counts,
        'scope':'Observed subset prices only. Full-reel cost is listed separately. Unpriced items are omitted from subtotals.',
    }
    files = {
        'A3-BOM-QUOTATION.csv':csv_content(to_buy),
        'A3-CPL-QUOTATION.csv':csv_content(to_place),
        'A3-PROCUREMENT-SUMMARY.json':(json.dumps(report, indent=2)+'\n').encode('utf-8'),
        'A3-PROCUREMENT-OBSERVATIONS.json':(MANUFACTURING/'a3-routed-procurement-observations.json').read_bytes(),
        'A3-PASSIVE-SELECTIONS.json': selections_data,
    }
    receipt = {
        'purpose':'Assembly quotation for routed A3. Use origin and rotations from the KiCad CPL; verify the placement preview.',
        'PCB_sha256':board['sha256'],
        'previous_ordering_identity_source_sha256': digest(identity_data),
        'files':{name:digest(data) for name,data in files.items()},
    }
    files['SOURCE.json'] = (json.dumps(receipt, indent=2)+'\n').encode('utf-8')
    return files, report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    files, report = build()
    with ZipFile(args.output, 'w') as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=8)
    print([row['conditional_subtotal_usd_excluding_full_reel'] for row in report['quantities']])
