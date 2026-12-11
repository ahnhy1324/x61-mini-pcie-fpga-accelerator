"""Recalculate B1.10 planning costs using the fitted purchase BOM and public fees."""

import csv
import json

from current_manufacturing_budget import ROOT, build, cents, line_price, usd
from check_card_core_monitor_connectivity import read_netlist


PARTS = {
    'ERA-3AEB4990V': ([(1,.11),(10,.068),(100,.064)], 'https://www.mouser.com/en/c/passive-components/?case+code+-+in=0603&resistance=499+Ohms&temperature+coefficient=25+PPM+%2F+C&tolerance=0.1+%25'),
    'RNCF0603BTE2K87': ([(1,.11),(10,.085),(50,.0746)], 'https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0603BTE2K87/3479102'),
    'RNCF0603TKY1K50': ([(1,1.71),(10,1.414)], 'https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0603TKY1K50/9919714'),
    'RNCF0603TKY499R': ([(1,1.71),(10,1.414)], 'https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0603TKY499R/4072346'),
    'RT0603BRD0768RL': ([(1,.11),(10,.088)], 'https://www.digikey.com/en/products/detail/yageo/RT0603BRD0768RL/1072623'),
    'RT0603BRD074K87L': ([(1,.10),(10,.073),(100,.069)], 'https://www.mouser.com/en/ProductDetail/YAGEO/RT0603BRD074K87L?qs=u8huD7HxK6Z%2FAdcFXmewyA%3D%3D'),
    'RT0603BRD0718KL': ([(1,.12),(10,.088),(100,.083)], 'https://www.mouser.com/en/ProductDetail/YAGEO/RT0603BRD0718KL?qs=%2Ff7pOCXLR5fc6pOFQchu2g%3D%3D'),
    'ADR4530BRZ': ([(1,11.86),(10,9.294)], 'https://www.digikey.com/en/products/detail/analog-devices-inc/ADR4530BRZ/3340518'),
    'TLV3232DGKR': ([(1,1.532)], 'https://www.ti.com/product/TLV3232/part-details/TLV3232DGKR'),
    'GRM155R71C104JA88D': ([(1,.10)], 'https://www.digikey.com/en/products/detail/murata-electronics/GRM155R71C104JA88D/2610891'),
    'SN74LVC1G08DBVR': ([(1,.12)], 'https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC1G08DBVR/385718'),
    'SN74LVC1G57DBVR': ([(1,.34),(10,.236),(25,.21)], 'https://www.mouser.com/en/ProductDetail/Texas-Instruments/SN74LVC1G57DBVR?qs=nqigI8dpoHKYyy2rD03TwQ%3D%3D'),
    'TPS3840PL43DBVR': ([(1,.90),(10,.646),(25,.582)], 'https://www.digikey.com/en/products/detail/texas-instruments/TPS3840PL43DBVR/10445030'),
}
ALLOWANCES = {
    'C1608X7R1C105K080AC': (.12,.45),
    'GRM188R72A104KA35D': (.08,.30),
    'RC0603FR-07390RL': (.02,.10),
    'RC0603FR-07150KL': (.02,.10),
    'RC0603FR-0710KL': (.02,.10),
    'RC0603FR-0722KL': (.02,.10),
    'RC0603FR-0747KL': (.02,.10),
}


def calculate():
    checks = json.loads((ROOT / 'docs/data/b1-12v-monitor-checks.json').read_text())
    counts = checks['assembly_pad_counts']
    side_feeders = checks['feeder_part_numbers_by_side']
    fees = 'https://jlcpcb.com/help/article/pcb-assembly-price#fee-details-and-explanations'
    review = ROOT / 'review/b1-12v-monitor'
    _, components = read_netlist(review / 'net.xml')
    with (review / 'CPL.csv').open(encoding='utf-8-sig', newline='') as file:
        installed = [row['Ref'] for row in csv.DictReader(file)]
    quantities = {}
    for ref in installed:
        mpn = components[ref][2]
        assert mpn, ref
        quantities[mpn] = quantities.get(mpn, 0) + 1
    assert len(quantities) == checks['unique_orderable_mpns']
    lots = []
    for base in build()['boards']['B1']['lots']:
        count = base['quantity']
        remaining = quantities.copy()
        part_low = part_high = usd(0)
        for line in base['lines']:
            mpn = line['mpn']
            per_board = len(line['references'])
            if mpn not in remaining:
                continue
            if remaining[mpn] < per_board:
                # Reprice the fitted quantity when a former shared value is
                # still used elsewhere on the revised board.
                assert mpn in PARTS or mpn in ALLOWANCES, mpn
                continue
            # Retain the recorded tier or allowance for unchanged quantities.
            remaining[mpn] -= per_board
            part_low += usd(line['low_usd'])
            part_high += usd(line['high_usd'])
        for mpn, multiplier in remaining.items():
            if multiplier == 0:
                continue
            if mpn in PARTS:
                _, _, cost = line_price(PARTS[mpn][0], count * multiplier)
                part_low += cost
                part_high += cost
            else:
                low, high = ALLOWANCES[mpn]
                part_low += cents(usd(low) * count * multiplier)
                part_high += cents(usd(high) * count * multiplier)
        xray = 2 * count * usd(1.64 if 2 * count <= 10 else .82)
        common = (usd(51.12 + 16.42 + 16.42 + .45 + 3.58)
                  + count * (usd(.0016) * (counts['top'] + counts['bottom'])
                             + usd(.0164) * counts['through_hole']) + xray)
        assembly = [cents(common + usd(1.53) * n) for n in
                    (checks['unique_smt_feeder_part_numbers'], sum(side_feeders.values()))]
        pcb = usd(base['historical_pcb_usd'])
        lots.append({'boards':count, 'historical_same_size_four_layer_pcb_usd':float(pcb),
                     'parts_usd':[float(part_low),float(part_high)],'assembly_usd':list(map(float,assembly)),
                     'total_before_freight_and_tax_usd':[float(pcb+assembly[0]+part_low),float(pcb+assembly[1]+part_high)]})
    return {'observation_date':'2026-12-11', 'jlcpcb_public_fees':fees, 'exact_part_price_sources':PARTS,
            'passive_unit_price_allowances_usd':ALLOWANCES, 'assembly_joints':counts,
            'smt_part_numbers_by_side':side_feeders, 'lots':lots,
            'scope':'Planning model. Historical B1.2 bare-board observations, public Standard PCBA rates and B1.9 common-part prices. ADR4530BRZ pricing is a conditional catalog value. No freight, tax, external host, test fixtures, consigned-part acceptance, or physical coupons.'}


if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2))
