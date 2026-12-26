"""Synthetic regression cases only. Never include these rows with measured captures."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from b1_mini_startup import EXTRA, gate_capture, timer
from check_a3_pcie_startup import CSV_FIELDS, assess, evaluate


def capture(**changes):
    row = dict.fromkeys(CSV_FIELDS+EXTRA, '')
    row.update(run_id='synthetic', profile='b1_mini_reference', cycle='cold', capture='test-only',
               interval_error_ms='0.001', detect_method='ltssm', enumerated='yes',
               connector_power_valid_ms='0', clkreq_assert_ms='0.01', refclk_valid_ms='115',
               host_perst_release_ms='120.002', detect_ms='129',
               b1_c12_pf='10000', pi_rst_b_ms='103', pi_pwr_en_ms='99', u6_ok_ms='120')
    row.update(changes)
    return row


class MiniStartup(unittest.TestCase):
    def test_control_and_estimates(self):
        self.assertEqual(timer(1500,.05), [11.4,25.2])
        self.assertEqual(timer(10000,.01), [79.2,161.6])
        self.assertEqual(timer(12000,.01), [95.04,193.92])

    def test_three_possible_last_inputs(self):
        for field in EXTRA[1:]:
            times = dict.fromkeys(EXTRA[1:], '90')
            times[field] = '120'
            result = evaluate(capture(**times))
            self.assertEqual(result['state'], 'pass')
            gate = result['checks']['B1_U3_release_order']
            self.assertEqual(gate['last_input_candidates'], [field])

    def test_prepowered(self):
        row = capture(u6_ok_ms='-120', pi_rst_b_ms='120', b1_c12_pf='1500')
        gate = gate_capture(row, .001)
        self.assertEqual(gate['last_input_candidates'], ['pi_rst_b_ms'])
        self.assertEqual(gate['nominal_Pi_remaining_ms'], [199.997,199.999])

    def test_missing_and_uncertain(self):
        for field in EXTRA[1:]+('host_perst_release_ms',):
            self.assertEqual(evaluate(capture(**{field:''}))['state'], 'not_verified')
        row = capture(pi_rst_b_ms='119.9999', host_perst_release_ms='120.0001')
        gate = evaluate(row)['checks']['B1_U3_release_order']
        self.assertEqual(gate['state'], 'not_verified')
        self.assertEqual(set(gate['last_input_candidates']), {'u6_ok_ms','pi_rst_b_ms'})

    def test_bad_data(self):
        for bad in (dict(u6_ok_ms='nan'), dict(pi_rst_b_ms='inf'), dict(b1_c12_pf='12'),
                    dict(profile='x61_mini_a3')):
            with self.assertRaises(ValueError):
                evaluate(capture(**bad))

    def test_release_before_any_input(self):
        for field in EXTRA[1:]:
            self.assertEqual(evaluate(capture(**{field:'121'}))['state'], 'fail')
        self.assertEqual(evaluate(capture(pi_pwr_en_ms='', u6_ok_ms='121'))['state'], 'fail')

    def test_late_clock_or_detect(self):
        for changes in (dict(refclk_valid_ms='119.96'), dict(detect_ms='141'), dict(enumerated='no')):
            self.assertEqual(evaluate(capture(**changes))['state'], 'fail')
        self.assertEqual(evaluate(capture(detect_method='endpoint_activity', detect_ms='141'))['state'],
                         'not_verified')

    def test_done_is_not_detect(self):
        row = capture(profile='b1_mini_a3', done_release_ms='122', detect_method='', detect_ms='',
                      endpoint_perst_release_ms='120.01')
        checks = evaluate(row)['checks']
        self.assertEqual(checks['B1_U3_release_order']['DONE_to_socket_ms'], -1.998)
        self.assertEqual(checks['detect_after_fundamental_reset']['state'], 'not_verified')

    def test_assess_either_schema(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'sample.csv'
            for fields in (CSV_FIELDS, CSV_FIELDS+EXTRA):
                with path.open('w', newline='') as file:
                    writer = csv.DictWriter(file, fieldnames=fields, extrasaction='ignore')
                    writer.writeheader()
                    writer.writerow(capture())
                result, = assess(path)['runs']
                self.assertEqual(result['state'], 'pass')
                self.assertEqual('B1_U3_release_order' in result['checks'], fields != CSV_FIELDS)


if __name__ == '__main__':
    unittest.main()
