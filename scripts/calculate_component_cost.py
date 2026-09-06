"""Reproduce the dated card component budget without network or CAD writes.

python scripts/calculate_component_cost.py --write
python scripts/calculate_component_cost.py --verify --self-test
The observation file is a human-reviewed source record, not a live price feed.
"""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OBS = ROOT / 'docs/manufacturing/card-price-observations-20260906.json'
OUT = ROOT / 'docs/manufacturing/card-component-cost-20260906.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def amount(value, places='0.000001'):
    return float(Decimal(value).quantize(Decimal(places), rounding=ROUND_HALF_UP))


def price_for(offer, required):
    """No spare/reel oversupply is silently added to a small-lot estimate."""
    minimum, multiple = offer.get('minimum_order', 1), offer.get('order_multiple', 1)
    if required < minimum or required % multiple:
        return None
    tiers = sorted(offer.get('usd_tiers', []), key=lambda t: t[0])
    choices = [Decimal(str(unit)) for qty, unit in tiers if qty <= required]
    return choices[-1] if choices else None


def eligible_stock(offer, required):
    # "eligible" is a dated page observation, never an inventory reservation.
    return (offer['evidence'] == 'opened_page_recent'
            and offer.get('public_stock_units') is not None
            and offer['public_stock_units'] >= required
            and price_for(offer, required) is not None)


def order_quantity(offer, required):
    """Explicit MOQ surplus only for a reviewed offer that opts into it."""
    if not offer.get('allow_minimum_order_round_up', False):
        return required
    minimum, multiple = offer.get('minimum_order', 1), offer.get('order_multiple', 1)
    return max(minimum, ((required + multiple - 1) // multiple) * multiple)


def allowance_price(anchor, offers_by_id, required):
    """A representative price is an allowance, never an exact MPN selection."""
    source = offers_by_id[anchor['offer_id']] if 'offer_id' in anchor else anchor
    lower = price_for(source, required)
    upper = Decimal(str(anchor['upper_unit_usd']))
    assert lower is not None and Decimal(0) < lower <= upper
    return lower, upper, source


def calculate():
    # This existing read-only checker also cross-checks every schematic field.
    from sync_card_metadata import canonical_metadata, APPROVED_CHANGES
    parts, canonical = canonical_metadata()
    bom_path = ROOT / 'hardware/x61_accel/bom-a2.csv'
    rows = list(csv.DictReader(bom_path.read_text(encoding='utf-8-sig').splitlines()))
    bom = {r['Reference']: r for r in rows}
    obs = json.loads(OBS.read_text(encoding='utf8'))
    assert len(bom) == len(rows)
    assert obs['bom_sha256'] == sha(bom_path), 'BOM changed: review the dated snapshot'
    assert set(obs['approved_selection_snapshot']) == set(APPROVED_CHANGES)
    for ref, fields in obs['approved_selection_snapshot'].items():
        assert all(bom[ref][k] == v for k, v in fields.items()), ref
    offers, by_ref = obs['offers'], {}
    offers_by_id = {x['id']: x for x in offers}
    assert len(offers_by_id) == len(offers)
    for offer in offers:
        if offer['basket'] != 'selected':
            continue
        assert offer['currency'] == 'USD'
        assert len({x[0] for x in offer.get('usd_tiers', [])}) == len(offer.get('usd_tiers', []))
        for ref in offer['references']:
            assert ref in bom and ref not in by_ref, ref
            assert bom[ref]['Value'] == offer['expected_values'][ref], ref
            if bom[ref]['MPN']:
                assert bom[ref]['MPN'] in [offer['mpn'], *offer.get('mpn_aliases', [])], ref
            by_ref[ref] = offer
    anchors = {a['id']: a for a in obs['allowance_anchors']}
    allowances = obs['engineering_allowances']
    allowance_by_ref = {}
    for group in allowances:
        assert group['anchor_id'] in anchors
        for ref in group['references']:
            assert ref in bom and ref not in by_ref and ref not in allowance_by_ref, ref
            assert bom[ref]['Value'] == group['expected_value'], ref
            assert bom[ref]['Footprint'] == group['expected_footprint'], ref
            allowance_by_ref[ref] = group
    coverage = []
    for ref, row in bom.items():
        reason = ('dnp' if row['Status'].startswith('DNP_') else
                  'testpoint_copper' if ref.startswith('TP') else
                  'connector_copper_feature' if ref in ('J1', 'J2') else None)
        assert bool(parts[ref].get('dnp')) == (reason == 'dnp'), ref
        offer = by_ref.get(ref)
        allowance = allowance_by_ref.get(ref)
        assert not (reason and (offer or allowance)), ref
        assert reason or offer or allowance, f'Fitted reference omitted: {ref}'
        coverage.append({'reference': ref, 'value': row['Value'], 'footprint': row['Footprint'],
                         'explicit_mpn': row['MPN'] or None,
                         'fitted_per_board': 0 if reason else 1, 'excluded_reason': reason,
                         'offer_id': offer['id'] if offer else None,
                         'allowance_id': allowance['id'] if allowance else None,
                         'pricing_status': 'excluded' if reason else
                         'observed_offer' if offer else 'engineering_allowance'})
    scenarios = []
    fitted = sum(r['fitted_per_board'] for r in coverage)
    for lot in (5, 10, 20):
        lines = []
        for offer in offers:
            if offer['basket'] != 'selected':
                continue
            required = lot * len(offer['references'])
            ordered = order_quantity(offer, required)
            unit = price_for(offer, ordered)
            eligible = eligible_stock(offer, ordered)
            one_piece = price_for(offer, 1)
            upper = max(unit, one_piece) if unit is not None and one_piece is not None else unit
            lines.append({'offer_id': offer['id'], 'references': offer['references'],
                          'required_units': required, 'order_units': ordered if unit is not None else None,
                          'minimum_order_surplus_units': ordered-required if unit is not None else None,
                          'unit_usd': amount(unit) if unit is not None else None,
                          'line_usd': amount(unit * ordered) if unit is not None else None,
                          'fragmented_upper_line_usd': amount(upper * ordered) if upper is not None else None,
                          'observed_native_currency': offer.get('native_currency', offer['currency']),
                          'currency_normalization_note': offer.get('currency_normalization_note'),
                          'recent_observed_stock_covers_lot': eligible,
                          'evidence': offer['evidence'], 'public_stock_units': offer.get('public_stock_units'),
                          'limitation': offer.get('note', '')})
        known = sum((Decimal(str(x['line_usd'])) for x in lines if x['line_usd'] is not None), Decimal(0))
        stocked = sum((Decimal(str(x['line_usd'])) for x in lines if x['recent_observed_stock_covers_lot']), Decimal(0))
        priced_refs = {r for x in lines if x['line_usd'] is not None for r in x['references']}
        priced_count = len(priced_refs)
        allowance_lines = []
        for group in allowances:
            required = lot * len(group['references'])
            lower, upper, anchor = allowance_price(anchors[group['anchor_id']], offers_by_id, required)
            allowance_lines.append({'allowance_id': group['id'], 'references': group['references'],
                'required_units': required, 'bom_value': group['expected_value'],
                'anchor_id': group['anchor_id'], 'anchor_mpn': anchor['mpn'],
                'anchor_source_url': anchor['source_url'],
                'unit_usd_lower': amount(lower), 'unit_usd_upper': amount(upper),
                'line_usd_lower': amount(lower * required), 'line_usd_upper': amount(upper * required),
                'not_an_exact_mpn_quote': True})
        allowance_lower = sum((Decimal(str(x['line_usd_lower'])) for x in allowance_lines), Decimal(0))
        allowance_upper = sum((Decimal(str(x['line_usd_upper'])) for x in allowance_lines), Decimal(0))
        known_upper = sum((Decimal(str(x['fragmented_upper_line_usd'])) for x in lines
                           if x['fragmented_upper_line_usd'] is not None), Decimal(0))
        allowance_refs = {r for x in allowance_lines for r in x['references']}
        assert not (priced_refs & allowance_refs)
        assert len(priced_refs | allowance_refs) == fitted, 'No complete budget if an offer lacks a valid lot price'
        lower, upper = known + allowance_lower, known_upper + allowance_upper
        fx = Decimal(str(obs['basis']['fx']['usdKrw']))
        scenarios.append({'board_quantity': lot, 'fitted_units': fitted * lot,
                          'priced_fitted_references_per_board': priced_count,
                          'unpriced_fitted_references_per_board': fitted - priced_count,
                          'unpriced_fitted_references': [x['reference'] for x in coverage
                              if x['fitted_per_board'] and x['reference'] not in priced_refs],
                          'partial_planning_subtotal_usd': amount(known),
                          'partial_planning_subtotal_display_usd': amount(known, '0.01'),
                          'recent_observed_stock_subset_usd': amount(stocked),
                          'recent_observed_stock_subset_display_usd': amount(stocked, '0.01'),
                          'allowance_references_per_board': len(allowance_refs),
                          'budget_covered_references_per_board': len(priced_refs | allowance_refs),
                          'unbudgeted_references_per_board': 0,
                          'engineering_allowance_usd_range': [amount(allowance_lower), amount(allowance_upper)],
                          'observed_offer_fragmentation_upper_usd': amount(known_upper),
                          'full_component_budget_usd_range': [amount(lower), amount(upper)],
                          'full_component_budget_display_usd_range': [amount(lower, '0.01'), amount(upper, '0.01')],
                          'full_component_budget_krw_range': [amount(lower * fx, '1'), amount(upper * fx, '1')],
                          'per_board_budget_usd_range': [amount(lower / lot, '0.01'), amount(upper / lot, '0.01')],
                          'complete_component_cost_usd': None, 'complete_procurement_available': False,
                          'lines': lines, 'allowance_lines': allowance_lines})
    return {'schema_version': 2, 'checked_date': obs['checked_date'],
            'scope': 'All fitted component design budget: dated offers plus separate engineering allowances; no supplier/PCBA quote',
            'source_hashes': {'observations': sha(OBS), 'calculator': sha(Path(__file__)),
                              'bom': sha(bom_path)},
            'canonical_verification': canonical,
            'counts': {'bom_rows': len(rows), 'explicit_mpn_rows': sum(bool(r['MPN']) for r in rows),
                       'unique_explicit_mpns': len({r['MPN'] for r in rows if r['MPN']}),
                       'fitted_per_board': fitted,
                       'dnp': [r['reference'] for r in coverage if r['excluded_reason'] == 'dnp'],
                       'copper_only_or_testpoint_rows': sum(r['excluded_reason'] in
                           ('testpoint_copper', 'connector_copper_feature') for r in coverage),
                       'approved_changes_verified': len(APPROVED_CHANGES)},
            'basis': obs['basis'], 'scenarios': scenarios, 'bom_coverage': coverage}


def self_test():
    offer = {'currency': 'USD', 'minimum_order': 1, 'order_multiple': 1,
             'usd_tiers': [[1, .58], [10, .482], [50, .4222], [100, .3993]],
             'evidence': 'opened_page_recent', 'public_stock_units': 21356}
    assert [price_for(offer, q) for q in (35, 70, 140)] == list(map(Decimal, ('.482', '.4222', '.3993')))
    assert [amount(price_for(offer, q) * q) for q in (35, 70, 140)] == [16.87, 29.554, 55.902]
    assert not eligible_stock({**offer, 'public_stock_units': 2}, 5)
    assert not eligible_stock({**offer, 'evidence': 'search_index_only'}, 5)
    assert price_for({**offer, 'minimum_order': 10000}, 5) is None
    assert price_for({**offer, 'usd_tiers': []}, 5) is None
    ct10 = {**offer, 'minimum_order': 10, 'order_multiple': 10,
            'allow_minimum_order_round_up': True}
    assert [order_quantity(ct10, q) for q in (5, 10, 20)] == [10, 10, 20]
    assert amount(price_for(ct10, order_quantity(ct10, 5))*order_quantity(ct10, 5)) == 4.82
    assert order_quantity({**ct10, 'allow_minimum_order_round_up': False}, 5) == 5
    # Quantity breaks pool one value/footprint group only, never unlike passives.
    anchor = {'usd_tiers': [[1, .10], [10, .021], [100, .0097]],
              'upper_unit_usd': .10, 'mpn': 'representative'}
    low, high, _ = allowance_price(anchor, {}, 15)
    assert (low, high) == (Decimal('.021'), Decimal('.1'))
    assert price_for(anchor, 5) != price_for(anchor, 100)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    action = ap.add_mutually_exclusive_group(required=True)
    action.add_argument('--write', action='store_true')
    action.add_argument('--verify', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args()
    if args.self_test:
        self_test()
    result = calculate()
    if args.write:
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
    else:
        assert result == json.loads(OUT.read_text(encoding='utf8')), 'Cost report differs; do not silently replace a dated record'
    print(json.dumps({'counts': result['counts'], 'scenarios': [{k: v for k, v in s.items()
                      if k not in ('lines', 'allowance_lines', 'unpriced_fitted_references')} for s in result['scenarios']], 'verified': True}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
