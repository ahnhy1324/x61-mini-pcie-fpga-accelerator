"""Bound B1.9 PERST# when the active drivers release, using fitted resistance."""

from math import log


def reset_contact(pulldown, series):
    # Assembly allowance includes 1% initial, 100 ppm/C over 65 C and 0.35% reserve.
    r21_min, r21_max = .98 * pulldown, 1.02 * pulldown
    r36_min, r36_max = .98 * series, 1.02 * series
    low, high = .8, 2.0
    max_supply = 3.597
    # CEM receiver leakage + U14 Ioff. During passive discharge, include
    # both inactive driver outputs. Confirm the power-off trajectories on hardware.
    high_current_a = 20e-6
    passive_current_a = 30e-6
    passive_floor = r21_max * passive_current_a
    # U15 VOH at 3 V, 16 mA. Demand never reaches that data-sheet test current
    # during ordinary HIGH. Nominal overlap is bounded separately by R36 alone.
    voh = 2.4
    high_available = (voh - high_current_a * r36_max) / (1 + r36_max / r21_min)
    overlap_a = max_supply / r36_min
    assert max_supply / (r21_min + r36_min) + high_current_a < .016
    assert overlap_a + 10e-6 < .024  # U15 source and U14 5 V sink capacities
    # Capacitive load is the whole node, including test probe and DUT. Use
    # the highest allowed rail as initial V because U15 generates the HIGH.
    decay = log((max_supply - passive_floor) / (low - passive_floor))
    return {
        'pulldown_R21_ohm': pulldown, 'series_R36_ohm': series,
        'calculated_high_min_V': round(high_available, 4),
        'high_margin_mV': round(1000 * (high_available - high), 2),
        'overlap_current_limit_mA': round(1000 * overlap_a, 3),
        'R36_zero_volt_overlap_dissipation_mW': round(1000 * max_supply**2 / r36_min, 3),
        'passive_leakage_floor_V': round(passive_floor, 4),
        'both_outputs_high_impedance_to_LOW_ns': {
            str(pf): round(r21_max * pf / 1000 * decay, 2) for pf in (15, 30, 50, 75)
        },
    }


def calculate():
    old = reset_contact(3300, 470)
    fitted = reset_contact(1500, 200)
    assert fitted['high_margin_mV'] > old['high_margin_mV']
    assert fitted['R36_zero_volt_overlap_dissipation_mW'] < 70
    assert fitted['both_outputs_high_impedance_to_LOW_ns']['50'] < 125
    return {
        'scope': 'Engineering limits for the contact after the drivers release',
        'initial_contact_voltage_V': 3.597, 'contact_LOW_max_V': .8,
        'contact_HIGH_min_V': 2.0, 'resistor_total_corner_percent': 2.0,
        'B1.9_initial_BOM': old, 'B1.9_updated_BOM': fitted,
        'sources': {
            'CEM_input_DC_limits': 'https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=35',
            'U14': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf#page=6',
            'U15': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf#page=6',
            'R21': 'https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-071K5L',
            'R36': 'https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-07200RL',
        },
    }
