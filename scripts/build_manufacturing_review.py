"""Build the offline manufacturing comparison from observed quote data.

Run with Python 3: python scripts/build_manufacturing_review.py
This reads local JSON only; it neither requests a quote nor uploads design data.
"""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    quote_path = ROOT / 'docs/manufacturing/quote-observations.json'
    fee_path = ROOT / 'docs/manufacturing/assembly-cost-model.json'
    quotes = json.loads(quote_path.read_text(encoding='utf8'))
    fees = json.loads(fee_path.read_text(encoding='utf8'))
    assert quotes['schemaVersion'] == 1
    assert abs(quotes['currency']['usdKrw'] - fees['usd_krw']) < 1e-6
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
    payload = {'quotes': quotes, 'fees': summary_fees,
               'sourceHashes': {str(p.relative_to(ROOT)).replace('\\', '/'):
                                hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in (quote_path, fee_path)}}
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
