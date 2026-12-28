"""Build the offline manufacturing comparison from observed quote data.

Run with Python 3: python scripts/build_manufacturing_review.py
This reads local JSON only; it neither requests a quote nor uploads design data.
"""
from pathlib import Path
from decimal import Decimal
from zipfile import ZipFile
import csv
import hashlib
import json
import re

from current_manufacturing_budget import PACKAGES, build as current_budget
from p2e_me_budget import summary as active_budget

ROOT = Path(__file__).resolve().parents[1]


def refresh_parts_budget(parts, update, bom_path):
    """Apply explicitly priced changes to the dated USD planning budget."""
    with bom_path.open(encoding='utf-8-sig', newline='') as file:
        bom = {row['Reference']: row for row in csv.DictReader(file)}
    coverage = {row['reference']:row for row in parts['bom_coverage']}
    prices = update['priceUpdates']
    metadata_only = update.get('samePricedPartWithExplicitMpn', {})
    for ref, old in coverage.items():
        if old['fitted_per_board'] and ref not in prices:
            received = bom[ref]
            expected_mpn = metadata_only.get(ref, old['explicit_mpn'])
            if ref in metadata_only:
                assert old['offer_id'] and old['value'] == expected_mpn
            assert (received['Value'], received['Footprint'], received['MPN'] or None) == (
                old['value'], old['footprint'], expected_mpn), f'{ref}: update price for changed fitted part'
    assert set(coverage) <= set(bom) <= set(coverage) | set(prices)
    for ref, new in prices.items():
        assert all(bom[ref][field] == new[field] for field in ('Value', 'Footprint', 'MPN'))
    price_groups = {}
    for new in prices.values():
        tiers = tuple((int(count), Decimal(str(value))) for count, value in new['priceTiersUsd'])
        price_groups.setdefault((new['MPN'], tiers), []).append(new)
    result = []
    explicit_mpns = [row['MPN'] for row in bom.values() if row['MPN']]
    counts = parts['counts'] | {
        'bom_rows': len(bom),
        'explicit_mpn_rows': len(explicit_mpns),
        'unique_explicit_mpns': len(set(explicit_mpns)),
        'fitted_per_board': parts['counts']['fitted_per_board'] + len(set(bom) - set(coverage)),
    }
    for source in parts['scenarios']:
        quantity = source['board_quantity']
        low, high = map(lambda value:Decimal(str(value)), source['full_component_budget_usd_range'])
        for line in source['allowance_lines']:
            references = set(line['references'])
            repriced = references.intersection(prices)
            if repriced:
                # Pooled allowance lines quote one unit per reference per board.
                assert line['required_units'] == len(references) * quantity
                share = Decimal(len(repriced)) / len(references)
                low -= Decimal(str(line['line_usd_lower'])) * share
                high -= Decimal(str(line['line_usd_upper'])) * share
        for (_, tiers), group in price_groups.items():
            buy_quantity = len(group) * quantity
            tiers = sorted(tiers)
            low += max(tier for tier in tiers if tier[0] <= buy_quantity)[1] * buy_quantity
            high += tiers[0][1] * buy_quantity
        result.append({'board_quantity':quantity,
                       'full_component_budget_display_usd_range':[round(float(low),2),round(float(high),2)],
                       'per_board_budget_usd_range':[round(float(low/quantity),2),round(float(high/quantity),2)],
                       'budget_covered_references_per_board':counts['fitted_per_board'],
                       'priced_fitted_references_per_board':source['priced_fitted_references_per_board'] + len(prices),
                       'allowance_references_per_board':source['allowance_references_per_board'] - len(set(prices) & set(coverage))})
    return {'counts':counts,'scenarios':result}


def main():
    quote_path = ROOT / 'docs/manufacturing/quote-observations.json'
    fee_path = ROOT / 'docs/manufacturing/assembly-cost-model.json'
    parts_path = ROOT / 'docs/manufacturing/card-component-cost-20260906.json'
    updates_path = ROOT / 'docs/manufacturing/card-price-updates-20261205.json'
    bom_path = ROOT / 'docs/manufacturing/a3-component-budget-bom-20261205.csv'
    drawing_path = ROOT / 'docs/data/a3-routed-fabrication-stack.json'
    drawing = json.loads(drawing_path.read_text(encoding='utf8'))
    assert len(drawing['copper_order']) == 8, 'Current manufacturing screen requires the saved eight-layer drawing'
    assert drawing['drawing_sha256'] == hashlib.sha256((ROOT/drawing['drawing_path']).read_bytes()).hexdigest(), 'Stack drawing differs from its source record'
    # This branch displays the TPS2553 quotation alongside the low-profile engineering package.
    reference_package = ROOT / 'review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip'
    with ZipFile(reference_package) as archive:
        reference_board = archive.read('Hardware/Card/x61_accel.kicad_pcb')
    assert drawing['stack_source_sha256'] == hashlib.sha256(reference_board).hexdigest(), 'TPS2553 quotation PCB differs from its stack drawing'
    quotes = json.loads(quote_path.read_text(encoding='utf8'))
    fees = json.loads(fee_path.read_text(encoding='utf8'))
    parts = json.loads(parts_path.read_text(encoding='utf8'))
    updates = json.loads(updates_path.read_text(encoding='utf8'))
    assert updates['bomSha256'] == hashlib.sha256(bom_path.read_bytes()).hexdigest(), 'Update component prices after BOM changes'
    assert updates['baseBudgetSha256'] == hashlib.sha256(parts_path.read_bytes()).hexdigest()
    for row in parts['scenarios']:
        assert row['budget_covered_references_per_board'] == parts['counts']['fitted_per_board']
        assert row['unbudgeted_references_per_board'] == 0
    summary_parts = refresh_parts_budget(parts, updates, bom_path)
    routed_assembly_path = ROOT / 'review/a3-routed-assembly-quote.zip'
    with ZipFile(routed_assembly_path) as archive:
        routed_parts = json.loads(archive.read('A3-PROCUREMENT-SUMMARY.json'))
    actual_fee_board = next(board for board in fees['boards'] if board['board'] == 'card')
    assert routed_parts['board_sha256'] == drawing['stack_source_sha256'] == actual_fee_board['sha256']
    assert routed_parts['purchase_and_placement_count'] == actual_fee_board['smd_components']
    assert not routed_parts['references_requiring_ordering_selection']
    current_quantities = routed_parts['quantities']
    summary_parts['routed'] = {key:routed_parts[key] for key in ('purchase_and_placement_count','distinct_observed_mpns')}
    summary_parts['routed']['quantities'] = [{k:v for k,v in row.items() if k != 'lines'} for row in current_quantities]
    assert quotes['schemaVersion'] == 1
    assert all(not value for value in quotes['activity'].values())
    board_ids = {b['id'] for b in quotes['boards']}
    for quote in quotes['quotes']:
        assert quote['board'] in board_ids
        quantities = [row['quantity'] for row in quote['quantities']]
        assert len(quantities) == len(set(quantities))
        for row in quote['quantities']:
            assert row['quantity'] in (5, 10, 20)
            assert row['pcbUsd'] >= 0
            if row.get('breakdownUsd'):
                assert abs(sum(row['breakdownUsd'].values()) - row['pcbUsd']) <= .011
            assert all(shipment['usd'] >= 0 for shipment in row['shipments'])
    summary_fees = {k: v for k, v in fees.items() if k != 'boards'}
    summary_fees['boards'] = [{k: v for k, v in b.items() if k not in ('smts', 'through_hole')}
                             for b in fees['boards']]
    budget = current_budget()
    spi_budget_path = ROOT/'docs/data/a3-spi-first-article-budget.json'
    spi_budget = json.loads(spi_budget_path.read_text(encoding='utf-8'))
    assert spi_budget['boards']['A3']['placements'] == 275
    budget['boards']['A3'] = spi_budget['boards']['A3']
    budget['assembly_basis']['A3'] = spi_budget['assembly_basis']['A3']
    for board in budget['boards'].values():
        board['price_coverage'] = {
            basis: sum(len(row['references']) for row in board['lots'][0]['lines'] if row['basis'] == basis)
            for basis in ('exact_mpn', 'representative_passive', 'reel_only')
        }
        for lot in board['lots']:
            del lot['lines']
    b110_path = ROOT/'docs/data/b1-12v-monitor-budget.json'
    b110 = json.loads(b110_path.read_text(encoding='utf-8'))
    assert [lot['boards'] for lot in b110['lots']] == [5, 10, 20]
    b111_quote = ROOT/'docs/manufacturing/b1-11-quote.md'
    b111 = []
    for lot in b110['lots']:
        quantity = lot['boards']
        pcb = Decimal(str(lot['historical_same_size_four_layer_pcb_usd']))
        timer = Decimal('6.28') if quantity < 10 else Decimal('4.818')
        assembly_delta = 5 * Decimal('1.53') + quantity * 12 * Decimal('0.0016')
        assembly = [Decimal(str(base)) + assembly_delta for base in lot['assembly_usd']]
        parts = [Decimal(str(base)) + quantity * (timer + extra)
                 for base, extra in zip(lot['parts_usd'], (Decimal('0.10'), Decimal('0.70')))]
        b111.append({'boards': quantity, 'pcb_usd': float(pcb), 'assembly_usd': list(map(float, assembly)),
                     'parts_usd': list(map(float, parts)),
                     'total_usd': [float(pcb + a + p) for a, p in zip(assembly, parts)]})
    ntc_path = ROOT/'docs/data/a3-ntc-first-article-budget.json'
    ntc_data = json.loads(ntc_path.read_text(encoding='utf-8'))
    ntc = ntc_data['boards']['A3']
    assert ntc['placements'] == 286 and [lot['quantity'] for lot in ntc['lots']] == [5, 10, 20]
    for lot in ntc['lots']:
        del lot['lines']
    ntc['smallLot'] = ntc_data['small_lot']['lots']
    budget_sources = [b110_path, b111_quote, spi_budget_path, ntc_path, ROOT/'docs/manufacturing/current-bom-price-observations.json',
                      ROOT/'docs/manufacturing/b1-9-price-observations.json',
                      *(ROOT/'review'/path for path, _ in PACKAGES.values())]
    payload = {'activeCosts': active_budget(), 'quotes': quotes, 'fees': summary_fees, 'parts':summary_parts, 'currentBudget': budget,
               'b110Budget': b110['lots'], 'b111Budget': b111, 'ntcBudget': ntc,
               'sourceHashes': {str(p.relative_to(ROOT)).replace('\\', '/'):
                                hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in (quote_path, fee_path, parts_path, updates_path, bom_path, drawing_path,
                                          routed_assembly_path, *budget_sources)}}
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template = (ROOT / 'scripts/manufacturing_template.html').read_text(encoding='utf8')
    assert template.count('@@DATA@@') == 1
    result = template.replace('@@DATA@@', encoded)
    target = ROOT / 'review/manufacturing.html'
    # Check literal navigation links, not JavaScript template expressions.
    static_html = template.split('<script id="manufacturing-data"', 1)[0]
    for link in re.findall(r'href="([^"#]+)"', static_html):
        if link.startswith(('https://', 'http://')):
            continue
        assert (target.parent / link).is_file(), link
    target.write_text(result, encoding='utf8', newline='\n')
    print(json.dumps({'output': str(target), 'quoteScenarios': sum(len(q['quantities']) for q in quotes['quotes']),
                      'sourceHashes': payload['sourceHashes']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
