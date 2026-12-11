import argparse
import json
from pathlib import Path

from build_a3_via_coupon import source_population
from calculate_assembly_cost import scan


def main():
    cli = argparse.ArgumentParser(description='Read the A3 SPI board for the first-article RFQ.')
    cli.add_argument('board', type=Path)
    cli.add_argument('package', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    rows, pairs = source_population(args.board, args.package, args.output / 'A3-drill-envelope.json')
    result = {'assembly': scan('A3', args.board.resolve()), 'C2_samples': rows, 'C2_pairs': pairs}
    (args.output / 'A3-native-rfq-checks.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
