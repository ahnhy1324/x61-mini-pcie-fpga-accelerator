"""B1.11 Mini timing model and synchronized U3 release diagnostics. All times in ms."""
from itertools import product
from math import isfinite

from check_b1_perst_release import PI_LINK_WAIT_NS, RAILS

PI_WAIT = PI_LINK_WAIT_NS/1e6
MIN_V = RAILS['mini']['v33_V'][0]
DETECT = 20
CONTROL = '1500pF 50V C0G 5%', 'C0603C152J5GACTU'
TRIAL = '10nF 25V C0G 1%', 'C0603C103F3GACTU'
INTERLOCKS = ('pi_rst_b_ms', 'pi_pwr_en_ms', 'u6_ok_ms')
EXTRA = ('b1_c12_pf', *INTERLOCKS)


def thresholds(parts):
    def resistor(ref):
        nominal, tolerance, tcr = parts[ref][0].split()
        if (tolerance, tcr) != ('0.1%', '25ppm') or not nominal.endswith('k'):
            raise ValueError(f'Check divider {ref}')
        return 1000*float(nominal[:-1])

    error = .001 + 25e-6*65
    def limits(top, bottom):
        high, low = resistor(top), resistor(bottom)
        corners = [v*(1+rt/rb) + current*rt for v, rt, rb, current in product(
            (.4975, .5025), (high*(1-error), high*(1+error)),
            (low*(1-error), low*(1+error)), (-15e-9, 15e-9))]
        return [round(min(corners), 6), round(max(corners), 6)]

    main, strap = limits('R28', 'R29'), limits('R32', 'R31')
    if not strap[1] < main[0] < main[1] < MIN_V:
        raise ValueError('Mini comparator order or recovery margin changed')
    return {'3V3_R28_R29_V': main, '3V3_R32_R31_V': strap, 'valid_min_V': MIN_V,
            'early_start_mV': round(1000*(MIN_V-main[0]), 3), 'divider_error_fraction': error}


def timer(pf, tolerance):
    # ADI specifies tRST corners at 1500 pF. Linear scaling is a sensitivity test only.
    return [round(limit*pf/1500*(1+sign*tolerance), 6) for limit, sign in ((12,-1),(24,1))]


def scenarios(parts, cards):
    limits = thresholds(parts)
    slow = limits['early_start_mV']/10  # 10 mV per ms near threshold
    rows = {}
    for pf, tolerance in ((1500,.05), (10000,.01), (12000,.01)):
        early, late = timer(pf, tolerance)
        rows[str(pf)] = {
            'extrapolated_ms': [early, late], 'nominal_83pF_per_ms': round(pf/83, 4),
            'initial_tolerance': tolerance, 'Pi_remaining_at_aligned_late_ms': round(PI_WAIT-late, 5),
            'assembled_option': pf != 12000}
    cases = {}
    for label, pf, pi, enable, offset, clock in (
        ('aligned_control', 1500, 0, 0, 0, 0), ('aligned_trial', 10000, 0, 0, 0, 0),
        ('slow_ramp_trial', 10000, 0, 0, -slow, 0), ('late_refclk_trial', 10000, 0, 0, 0, 80),
        ('prepowered_control', 1500, 300, 298, 0, 299), ('prepowered_trial', 10000, 300, 298, 0, 299),
        ('late_enable_trial', 10000, 30, 170, 0, 29), ('missing_pi_request', 10000, None, 0, 0, 0),
        ('missing_enable', 10000, 0, None, 0, 0), ('missing_rail_ok', 10000, 0, 0, None, 0),
        ('cap_only_12nF', 12000, 0, 0, 0, 0), ('mini_spec_example', None, None, None, None, 0),
    ):
        case = {'B1_C12_pF': pf, 'Pi_RST_B_ms': pi, 'PWR_EN_ms': enable,
                'U6_start_ms': offset, 'REFCLK_valid_ms': clock, 'socket_release_ms': None}
        cases[label] = case
        if pf is None:
            earliest = latest = 1
        elif None in (pi, enable, offset):
            continue
        else:
            earliest, latest = [max(pi, enable, offset+t) for t in rows[str(pf)]['extrapolated_ms']]
            case['Pi_remaining_after_latest_release_ms'] = round(PI_WAIT+pi-latest, 6)
        case.update(socket_release_ms=[earliest, latest],
                    earliest_clock_setup_margin_ms=round(earliest-clock-.1, 6),
                    earliest_power_setup_margin_ms=round(earliest-1, 6))
        for key, item in cards.items():
            model = item['timer_model_ms']
            payload = model['power_to_payload_aligned_start_example_ms'][1]
            serial = model['lattice_tICFG_full_addition_sensitivity_ms'][1]
            case[key] = {'to_PERST_with_full_init_ms': round(earliest-serial, 6),
                         'to_PERST_plus_20_payload_only_ms': round(earliest+DETECT-payload, 6),
                         'to_PERST_plus_20_with_full_init_ms': round(earliest+DETECT-serial, 6)}
    return {'thresholds': limits, 'timer_by_pF': rows, 'cases': cases,
            'measured': False, 'X61_CN10_release_ms': None,
            'scope': 'Illustrative stable inputs and common TP9 time zero. C12 extrapolation excludes '
                     'leakage, temperature and propagation. No measured FPGA DONE, Detect or training. '
                     'The ramp example shifts U6 only. Pi wait is a driver comparison, not a PCIe limit.'}


def gate_capture(row, error):
    if row['profile'] not in ('b1_mini_reference', 'b1_mini_a3') or row['b1_c12_pf'] not in ('1500','10000'):
        raise ValueError('Use a B1 Mini profile and record carrier C12 as 1500 or 10000 pF')
    inputs = {k: float(row[k]) for k in INTERLOCKS if row[k]}
    if any(not isfinite(time) for time in inputs.values()):
        raise ValueError('U3 input times must be finite')
    info = {'C12_pF': int(row['b1_c12_pf']), 'input_ms': inputs, 'state': 'not_verified'}
    if not row['host_perst_release_ms']:
        return dict(info, missing=['host_perst_release_ms'])
    socket = float(row['host_perst_release_ms'])
    if 'pi_rst_b_ms' in inputs:
        remaining = PI_WAIT+inputs['pi_rst_b_ms']-socket
        info['nominal_Pi_remaining_ms'] = [round(remaining-error, 9), round(remaining+error, 9)]
    if row['done_release_ms']:
        info['DONE_to_socket_ms'] = round(socket-float(row['done_release_ms']), 9)
    if any(value > socket+error for value in inputs.values()):
        return dict(info, state='fail', reason='socket released before a required input')
    if len(inputs) < 3:
        return dict(info, missing=sorted(set(INTERLOCKS)-inputs.keys()))
    last = max(inputs.values())
    candidates = [key for key, value in inputs.items() if last-value <= error]
    info.update(last_input_candidates=candidates, last_input_to_socket_ms=round(socket-last, 9))
    # A sub-resolution propagation delay is consistent with the AND gate but cannot prove ordering.
    if socket-last >= error:
        info['state'] = 'pass'
    return info
