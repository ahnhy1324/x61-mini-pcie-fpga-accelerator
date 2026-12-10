"""Screen B1.9's JG1 power-good input with resistor corners and a first-order fall.

All timing allocations are initial test targets. Measure PSU warning lead,
cable release, the logic transition and the actual socket before releasing B1.9.
"""

from itertools import product
import json
from math import log

from b1_cem_low_overdrive_timing import RAIL_OUTPUT_PATH_NS, calculate as slot_model
from b1_perst_output_margin import calculate as perst_output_margin


# R55 series, R56 pull-down, R57/R58 reference divider, R59 feedback.
RESISTORS_OHM = (4700, 47000, 33000, 10000, 680000)
RESISTOR_ERROR = .025  # 1% initial + temperature, aging and assembly allowance
PI5V_V = (4.75, 5.25)
SOURCE_LO_V = .6  # 0.4 V TTL LOW plus 0.2 V ripple/ground allowance
SOURCE_HI_V = 2.2  # 2.4 V TTL HIGH minus 0.2 V ripple/ground allowance
SOURCE_MAX_V = 5.2
INPUT_ERROR_V = .015  # Comparator offset, local ground/noise and input leakage allowance
OUTPUT_HEADROOM_V = .175
INPUT_CAP_PF = 200  # Input, TVS, wiring and probe combined; verify on the fixture
SOURCE_SINK_OHM = 1000  # Test envelope for the driving cable and output
RECEIVER_BUDGET_NS = 250  # Large-overdrive U16 + U17/U13/U14 and socket
MINIMUM_WARNING_LEAD_US = 50  # Bench operating profile, at JG1 relative to P1
U17_SLOT_PATH_BUDGET_NS = 10


def extrema(samples, digits=6):
    return [round(min(samples), digits), round(max(samples), digits)]


def calculate():
    rising, falling, opened, dc_high_current = [], [], [], []
    driven_us, open_us = [], []
    for multipliers in product((1 - RESISTOR_ERROR, 1 + RESISTOR_ERROR), repeat=len(RESISTORS_OHM)):
        series, down, upper, lower, feedback = (nominal * f for nominal, f in zip(RESISTORS_OHM, multipliers))
        for supply, error, out_low, out_drop in product(
                PI5V_V, (-INPUT_ERROR_V, INPUT_ERROR_V), (0, OUTPUT_HEADROOM_V), (0, OUTPUT_HEADROOM_V)):
            reference = supply * lower / (upper + lower) + error
            out_high = supply - out_drop
            rise = reference * (1 + series / down + series / feedback) - out_low * series / feedback
            fall = reference * (1 + series / down + series / feedback) - out_high * series / feedback
            open_input = out_high * down / (down + feedback)
            rising.append(rise)
            falling.append(fall)
            opened.append(open_input)
            dc_high_current.append(SOURCE_MAX_V / (series + 1 / (1 / down + 1 / feedback)) * 1e6)
            # Evaluate delay to 100 mV input overdrive, with the previous HIGH
            # output still providing positive feedback. Resistances bound the
            # equivalent RC in the cable; full fixture waveforms are required.
            target = reference - .100
            assert target > open_input
            r_total = series + SOURCE_SINK_OHM
            initial = (SOURCE_MAX_V / r_total + out_high / feedback) / (1 / r_total + 1 / down + 1 / feedback)
            final = (SOURCE_LO_V / r_total + out_high / feedback) / (1 / r_total + 1 / down + 1 / feedback)
            assert initial > target > final
            driven_us.append(r_total * INPUT_CAP_PF * 1e-6 * log((initial - final) / (target - final)))
            open_us.append((series + down) * INPUT_CAP_PF * 1e-6
                           * log((SOURCE_MAX_V - open_input) / (target - open_input)))
    assert SOURCE_LO_V < min(falling) < max(rising) < SOURCE_HI_V
    active_budget_us = max(driven_us) + RECEIVER_BUDGET_NS / 1000
    unplug_budget_us = max(open_us) + RECEIVER_BUDGET_NS / 1000
    assert max(active_budget_us, unplug_budget_us) < MINIMUM_WARNING_LEAD_US
    return {
        'status': 'ENGINEERING_CALCULATION_REQUIRES_JG1_AND_SOCKET_MEASUREMENTS',
        'pi_supply_V': PI5V_V, 'accepted_low_max_V_at_receiver': SOURCE_LO_V,
        'accepted_high_min_V_at_receiver': SOURCE_HI_V, 'accepted_high_max_V_at_receiver': SOURCE_MAX_V,
        'resistor_tolerance_with_allowances_pct': 100 * RESISTOR_ERROR,
        'comparator_threshold_input_allowance_mV': INPUT_ERROR_V * 1000,
        'external_rising_threshold_V': extrema(rising, 4), 'external_falling_threshold_V': extrema(falling, 4),
        'external_low_margin_V': round(min(falling) - SOURCE_LO_V, 4),
        'external_high_margin_V': round(SOURCE_HI_V - max(rising), 4),
        'open_input_max_V_at_comparator_with_output_high': round(max(opened), 4),
        'external_high_current_max_uA': round(max(dc_high_current), 2),
        'input_and_cable_capacitance_pF': INPUT_CAP_PF, 'source_sink_resistance_ohm': SOURCE_SINK_OHM,
        'electronics_budget_ns': RECEIVER_BUDGET_NS,
        'driven_deassertion_us': round(active_budget_us, 3),
        'open_signal_deassertion_us': round(unplug_budget_us, 3),
        'minimum_measured_warning_lead_for_bench_use_us': MINIMUM_WARNING_LEAD_US,
        'PERST_output': perst_output_margin(),
        'socket_local_path_U17': {
            'nets': ['C_SLOT_RAILS_OK', 'C_FAST_RAILS_OK'],
            'datasheet_max_ns': 5.5, 'datasheet_supply_V': [4.5, 5.5],
            'datasheet_capacitance_pF': 50, 'datasheet_input_edge_max_ns': 2.5,
            'engineering_allowance_ns': U17_SLOT_PATH_BUDGET_NS,
            'source': 'https://assets.nexperia.com/documents/data-sheet/74LVC1G08.pdf#page=6',
        },
        'socket_local_fault_without_source_warning': slot_model(RAIL_OUTPUT_PATH_NS + U17_SLOT_PATH_BUDGET_NS),
    }


if __name__ == '__main__':
    print(json.dumps(calculate(), indent=2))
