"""Calculate planning costs for the two current quote BOMs."""

from collections import defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
import json
from pathlib import Path
from zipfile import ZipFile

from check_a3_first_article_sourcing import REPLACEMENTS


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs/manufacturing'
QUANTITIES = (5, 10, 20)
PACKAGES = {
    'A3': ('a3-60r-first-article-rfq.zip', ('A3-CPL-QUOTATION.csv',)),
    'B1': ('b1-source-power-good/B1.9-CEM-ENGINEERING.zip', ('B1.9-SMT-CPL.csv', 'B1.9-TH-reference.csv')),
}
BOM_FILES = {'A3': 'A3-BOM-QUOTATION.csv', 'B1': 'B1.9-BOM-FITTED.csv'}
ASSEMBLY = {
    'A3': {'sides': 2, 'smt_joints': 1184, 'manual_joints': 4, 'xray_per_board': 21},
    'B1': {'sides': 1, 'smt_joints': 387, 'manual_joints': 177, 'xray_per_board': 2},
}


def read(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def cents(value):
    return value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


def usd(value):
    return Decimal(str(value))


def csv_rows(package, filename):
    return list(csv.DictReader(StringIO(package.read('Assembly/' + filename).decode('utf-8-sig'))))


def current_parts(board, a3_source=None, a3_assembly_files=None):
    archive, cpls = PACKAGES[board]
    source = a3_source if board == 'A3' and a3_source else ROOT / 'review' / archive
    bom_file = BOM_FILES[board]
    if board == 'A3' and a3_assembly_files:
        bom_file, cpls = a3_assembly_files
    with ZipFile(source) as package:
        bom = csv_rows(package, bom_file)
        placement_lists = [csv_rows(package, cpl) for cpl in cpls]
    placements = [row for rows in placement_lists for row in rows]
    refs = [row['Reference'] for row in bom]
    assert len(set(refs)) == len(refs) == len(placements)
    assert {(r['Reference'], r['Value']) for r in bom} == {(r['Ref'], r['Val']) for r in placements}
    groups = defaultdict(list)
    mpn_by_ref = {}
    for row in bom:
        mpn = row.get('Quote MPN', row['MPN'])
        assert row.get('Qty', '1') == '1' and not row['DNP'] and mpn
        assert not row['MPN'] or row['MPN'] == mpn
        ref = row['Reference']
        groups[mpn].append(ref)
        mpn_by_ref[ref] = mpn
    return groups, len({mpn_by_ref[row['Ref']] for row in placement_lists[0]})


def price_records(snapshots):
    older = read('card-price-observations-20260906.json')
    offers = {}

    def put(mpn, tiers, source, status, minimum=1, multiple=1):
        if tiers:
            offers[mpn] = (tiers, source, status, minimum, multiple)

    for row in older['offers']:
        put(row['mpn'], row['usd_tiers'], row['source_url'], 'historical_sep', row['minimum_order'], row['order_multiple'])
    for row in read('card-price-updates-20261205.json')['priceUpdates'].values():
        put(row['MPN'], row['priceTiersUsd'], row['source'], 'historical_dec')
    for row in read('a3-routed-procurement-observations.json')['offers']:
        if row['state'] != 'reel_only':
            put(row['mpn'], row['usd'], row['source'], 'historical_dec_' + row['state'], row['minimum'], row['step'])
    for row in snapshots['offers']:
        put(row['mpn'], row['tiers_usd'], row['source'], row['availability'], row['minimum'], row['multiple'])
    cx = next(row for row in older['allowance_anchors'] if row['id'] == 'c0402_c0g')
    rx = next(row for row in older['allowance_anchors'] if row['id'] == 'r0402_1pct')
    return offers, (
        (('RC0402', 'RC0201'), rx['usd_tiers'], '.10', rx['source_url']),
        (('RC0603',), offers['RC0603FR-0710KL'][0], '.10', offers['RC0603FR-0710KL'][1]),
        (('CL05B', 'GRM1555', 'GJM1555'), cx['usd_tiers'], '.22', cx['source_url']),
        (('C0603X6S', 'CL21A475'), offers['885012206095'][0], '.72', offers['885012206095'][1]),
        (('CRCW0402100RFKEDHP',), [[1, '.10']], '.52', rx['source_url']),
    )


def line_price(tiers, units, minimum=1, multiple=1):
    purchased = (max(units, minimum) + multiple - 1) // multiple * multiple
    price = next(usd(rate) for start, rate in sorted(tiers, reverse=True) if start <= purchased)
    return purchased, price, cents(price * purchased)


def estimate_assembly(board, quantity, groups, fees, assembly_basis=None):
    cfg = assembly_basis or ASSEMBLY[board]
    k = lambda name: usd(fees[name])
    inspections = cfg['xray_per_board'] * quantity
    xray = Decimal(0)
    if inspections:
        xray = usd(next(price for cap, price in fees['xray_component_tiers'] if inspections <= cap)) * inspections
    return cents(
        (k('setup_per_smt_side_usd') + k('stencil_per_smt_side_usd')) * cfg['sides']
        + groups * k('feeder_per_group_usd') + fees['rigid_fixtures_assumed'] * k('rigid_fixture_each_usd')
        + k('placement_confirmation_usd') + k('hand_soldering_labor_per_order_usd')
        + max(cfg['smt_joints'] * k('smt_per_joint_usd_up_to50000'), k('minimum_smt_per_board_assumed_usd')) * quantity
        + cfg['manual_joints'] * k('manual_per_joint_usd_up_to10000') * quantity + xray
    )


def small_lot_option(snapshots, a3_lots):
    options = {option['mpn']: option for option in snapshots['prototype_options']}
    with ZipFile(ROOT / 'review' / PACKAGES['A3'][0]) as archive:
        member = 'Quote-Option-Small-Lot/A3-small-lot-BOM-QUOTE-ONLY.csv'
        bom = csv.DictReader(StringIO(archive.read(member).decode('utf-8-sig')))
        selected = {row['Reference']: row['Quote MPN'] for row in bom if row['Reference'] in REPLACEMENTS}
    assert selected == {ref: part[1] for ref, part in REPLACEMENTS.items()}
    groups = defaultdict(list)
    for ref, mpn in selected.items():
        groups[mpn].append(ref)
    expected_reels = {part[0] for ref, part in REPLACEMENTS.items() if ref != 'U1'}
    rows = []
    for lot in a3_lots:
        quantity = lot['quantity']
        assert {row['mpn'] for row in lot['lines'] if row['basis'] == 'reel_only'} == expected_reels
        reference_u1 = next(row for row in lot['lines'] if row['references'] == ['U1'])
        assert reference_u1['low_usd'] == reference_u1['high_usd']
        costs = {}
        for mpn, refs in groups.items():
            offer = next(offer for offer in options[mpn]['offers'] if offer['currency'] == 'USD')
            _, _, costs[mpn] = line_price(offer['tiers'], quantity * len(refs))
        resistor_cost = sum(cost for mpn, cost in costs.items() if mpn != selected['U1'])
        delta = sum(costs.values()) - usd(reference_u1['low_usd'])
        rows.append({'quantity': quantity, 'resistor_basket_usd': float(resistor_cost),
                     'increment_vs_planning_usd': float(delta),
                     'planning_usd_range': [float(cents(usd(value) + delta)) for value in lot['planning_usd_range']]})
    return rows


def build(*, a3_source=None, a3_assembly=None, a3_assembly_files=None, new_offers=(), new_allowances=()):
    snapshots = read('current-bom-price-observations.json')
    bench = read('b1-9-price-observations.json')
    offers, anchors = price_records(snapshots)
    for row in new_offers:
        offers[row['mpn']] = (row['tiers_usd'], row['source'], row['availability'],
                              row['minimum'], row['multiple'])
    bench_offers = {
        row['mpn']: (row['tiers_usd'], row['source'], row['availability'], row.get('minimum', 1), 1)
        for row in bench['offers']
    }
    bench_allowances = {mpn: row for row in bench['allowances'] for mpn in row['mpns']}
    a3_allowances = {mpn: row for row in new_allowances for mpn in row['mpns']}
    reel = {r['mpn']: dict(r, basket_usd=float(cents(usd(r['unit_usd']) * r['minimum'])))
            for r in snapshots['reel_exposure']}
    rates = read('assembly-cost-model.json')
    quotes = read('quote-observations.json')['quotes']
    result = {'observed_on': snapshots['observed_on'], 'boards': {},
              'assembly_basis': ASSEMBLY, 'assembly_fee_source': rates['fee_source'],
              'host_reference': snapshots['host_reference'], 'reel_only_offers': list(reel.values()),
              'b1_price_observed_on': bench['observed_on']}
    boards = ('A3',) if a3_source else PACKAGES
    for board in boards:
        groups, feeders = current_parts(board, a3_source, a3_assembly_files)
        board_offers = offers | bench_offers if board == 'B1' else offers
        allowances = bench_allowances if board == 'B1' else a3_allowances
        quote_board, vendor = ('card', 'PCBWay') if board == 'A3' else ('bench', 'JLCPCB')
        prior = next(p for p in quotes if (p['board'], p['vendor']) == (quote_board, vendor))
        data = {'placements': sum(map(len, groups.values())), 'unique_mpns': len(groups),
                'assumed_feeders': feeders, 'lots': []}
        for count in QUANTITIES:
            lines = []
            for mpn, refs in sorted(groups.items()):
                needed = len(refs) * count
                row = dict(mpn=mpn, references=refs, required=needed)
                if mpn in reel:
                    row.update(basis='reel_only', source=reel[mpn]['source'])
                elif mpn in board_offers:
                    tiers, source, status, minimum, multiple = board_offers[mpn]
                    purchased, price, cost = line_price(tiers, needed, minimum, multiple)
                    row.update(basis='exact_mpn', availability=status, source=source, purchased=purchased,
                               unit_usd=float(price), low_usd=float(cost), high_usd=float(cost))
                elif mpn in allowances:
                    allowance = allowances[mpn]
                    low, high = (cents(usd(rate) * needed) for rate in allowance['unit_usd_range'])
                    row.update(basis=allowance.get('basis', 'representative_passive'),
                               availability=allowance['availability'],
                               source=allowance['source'], low_usd=float(low), high_usd=float(high))
                else:
                    anchor = next((a for a in anchors if mpn.startswith(a[0])), None)
                    if anchor is None:
                        raise ValueError(f'Price basis missing for {board} {mpn} at {refs}')
                    _, tiers, upper, source = anchor
                    _, _, cost = line_price(tiers, needed)
                    row.update(basis='representative_passive', source=source, low_usd=float(cost),
                               high_usd=float(cents(usd(upper) * needed)))
                lines.append(row)
            price_basis = [x for x in lines if x['basis'] != 'reel_only']
            part_range = [sum(usd(r[key]) for r in price_basis) for key in ('low_usd', 'high_usd')]
            prior_option = next(r for r in prior['quantities'] if r['quantity'] == count)
            pcb, ship = usd(prior_option['pcbUsd']), sum((usd(s['usd']) for s in prior_option['shipments']), Decimal(0))
            assembly = estimate_assembly(board, count, feeders, rates['fee_assumptions'], a3_assembly)
            data['lots'].append(dict(quantity=count, parts_usd_range=list(map(float, part_range)),
                                     historical_pcb_usd=float(pcb), historical_shipping_usd=float(ship) if ship else None,
                                     assembly_model_usd=float(assembly),
                                     planning_usd_range=[float(p + assembly + pcb + ship) for p in part_range],
                                     lines=lines))
        result['boards'][board] = data
    if a3_source:
        result['assembly_basis'] = {'A3': a3_assembly}
        result['additional_price_observations'] = list(new_offers)
        if new_allowances:
            result['additional_price_allowances'] = list(new_allowances)
    else:
        result['a3_small_lot_option'] = small_lot_option(snapshots, result['boards']['A3']['lots'])
    return result


if __name__ == '__main__':
    print(json.dumps(build(), indent=2, ensure_ascii=True))
