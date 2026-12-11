"""Screen overlap between the A3 USB current switch and buck soft starts.

Averaged capacitor and load model, with voltages in V, time in us, capacitance
in uF and currents in A. The result sizes instrumentation and compares rework.
"""
from dataclasses import asdict, dataclass, replace
from math import sqrt


PWM_TARGET = 3.3
COMPARE_RESISTOR_KOHM = 27.4
R131_TRIAL = (None, 'RC0402FR-0727K4L', f'{COMPARE_RESISTOR_KOHM:g}k 1%', 'YAGEO',
              'https://www.digikey.com/en/products/detail/yageo/RC0402FR-0727K4L/2827587')
RETURN_ALLOWANCE = .040
# Prior 85 C copper result: 33.8 mOhm on VBUS + 26.4 mOhm after U31.
# Use 70 mOhm for the total PCB forward path, plus 150 mOhm maximum switch RON.
BRANCH_R = .220
# TI typical high-side RDS(on) at VIN = 3 V plus Murata maximum L4 DCR.
BUCK_DROPOUT_R = .430 + .168
SIMULATION_US = 5000


@dataclass(frozen=True)
class Case:
    vbus: float
    switch_slew: float
    efficiency: float = .75
    cap_scale: float = 1.0
    uvlo_fall: float = 2.7
    buck_delay: float = 50
    buck_slew: float = .025
    mux_delay: float = 1200
    startup_load: float = .285
    run_load: float = .70
    startup_charge_us: float = 1100


def simulate(case, ilim, cin_uf, cout_uf, step_us=.25):
    # The drive ramp begins after U31's unspecified EN-to-ramp interval.
    # The ramps are average rates in V/us.
    vin, vout = 0.0, 0.0
    uvlo_rise = case.uvlo_fall + .180
    first_switching = None
    switch_at = mux_at = None
    lowest_vin = None
    turnoffs = 0
    first_settle = None
    limiting_us = 0.0
    min_charge_current_margin = float('inf')
    sample, trace = [], []
    for tick in range(round(SIMULATION_US / step_us) + 1):
        t = tick * step_us
        if switch_at is not None and vin < case.uvlo_fall:
            if t >= switch_at:
                turnoffs += 1
            switch_at = None
        if switch_at is None and vin >= uvlo_rise:
            switch_at = t + case.buck_delay
        switching = switch_at is not None and t >= switch_at
        if switching and first_switching is None:
            first_switching = t
            lowest_vin = vin
        if switching:
            lowest_vin = min(lowest_vin, vin)
        if mux_at is None and vout >= 1.6:
            mux_at = t + case.mux_delay
        load = vout / 10000  # R137 remains connected while the other rails are off.
        if mux_at is not None and t >= mux_at:
            load += case.run_load if t >= mux_at + case.startup_charge_us else case.startup_load
        # Smooth constant-current equivalent near a fully collapsing rail.
        load *= min(1, vout / .2)

        source = min(case.vbus - RETURN_ALLOWANCE, t * case.switch_slew)
        available = max(0, (source - vin) / BRANCH_R)
        switch_current = min(ilim, available)
        applied_slope = max(0, min(case.buck_slew, (PWM_TARGET - vout) / step_us))
        demand = cout_uf(vout) * case.cap_scale * applied_slope + load
        conversion_ratio = 0.0
        output_current = 0.0
        if switching:
            dropout_limit = max(0, (vin - vout) / BUCK_DROPOUT_R)
            output_current = min(demand, dropout_limit, 1.0)
            conversion_ratio = max((vout + output_current * BUCK_DROPOUT_R) / vin,
                                   vout / (case.efficiency * vin))
        buck_current = output_current * conversion_ratio
        if available >= ilim:
            limiting_us += step_us
        if switching and vout < 3.267:
            min_charge_current_margin = min(min_charge_current_margin, ilim - buck_current)
        if first_settle is None and vout >= 3.267:
            first_settle = t
        if tick % round(5 / step_us) == 0:
            trace.append((t, vin, vout, switch_current, buck_current))
        if t >= SIMULATION_US - 300:
            sample.append((vin, vout, switch_current))
        vin = max(0, vin + step_us * (switch_current - buck_current) / (cin_uf(vin) * case.cap_scale))
        vout = max(0, vout + step_us * (output_current - load) / (cout_uf(vout) * case.cap_scale))

    return ({
        'first_switching_us': first_switching,
        'modeled_mux_load_on_us': mux_at,
        'time_to_99pct_of_3V3_us': first_settle,
        'lowest_VIN_while_switching_V': lowest_vin,
        'UVLO_turnoffs_after_switching': turnoffs,
        'total_ideal_U31_limit_us': limiting_us,
        'min_U31_limit_minus_buck_current_during_ramp_A': (
            min_charge_current_margin if min_charge_current_margin != float('inf') else None),
        'last_300us_average_VIN_V': sum(row[0] for row in sample) / len(sample),
        'last_300us_average_VOUT_V': sum(row[1] for row in sample) / len(sample),
        'last_300us_average_U31_A': sum(row[2] for row in sample) / len(sample),
    }, trace)


def resistor_limits(kohm):
    return {
        'nominal_kohm': kohm,
        'minimum_A': 25.230 / (kohm * 1.01)**1.016,
        'maximum_A': 22.980 / (kohm * .99)**.94,
    }


def dc_load_limit(vbus, ilim, efficiency):
    vin_at_limit = vbus - RETURN_ALLOWANCE - ilim * BRANCH_R
    return ilim * vin_at_limit * efficiency / (PWM_TARGET * 1.03)


def needed_vbus(load, ilim, efficiency):
    # Minimum J3 voltage for the DC model to fit the U31 current limit.
    return PWM_TARGET * 1.03 * load / (efficiency * ilim) + RETURN_ALLOWANCE + ilim * BRANCH_R


def charging_screen(cin_uf, cout_uf, existing_kohm):
    base = Case(4.75, .004)
    cold_low = replace(base, vbus=4.40, switch_slew=.0025, cap_scale=1.20,
                       uvlo_fall=2.82, buck_slew=.030)
    cases = {
        '4V75_cold': base,
        '4V40_cold': replace(base, vbus=4.40),
        '4V40_slow_input_hi_C': cold_low,
        '4V40_early_load_sensitivity': replace(cold_low, mux_delay=0, startup_load=.285),
        '4V40_early_0p70A_70pct_stress': replace(cold_low, mux_delay=0, startup_load=.70, efficiency=.70),
        '4V40_70pct_DC_sensitivity': replace(cold_low, efficiency=.70),
    }
    rows, paths = {}, {}
    for name, kohm in [('fitted', existing_kohm), ('comparison', COMPARE_RESISTOR_KOHM)]:
        resistor = resistor_limits(kohm)
        ilim = resistor['minimum_A']
        rows[name] = {
            'R131': resistor,
            'fault_limit_plus_100mA_aux_A': resistor['maximum_A'] + .100,
            'model': {},
            'static': [],
        }
        for case_name, case in cases.items():
            result, trace = simulate(case, ilim, cin_uf, cout_uf)
            refined, _ = simulate(case, ilim, cin_uf, cout_uf, .125)
            assert result['UVLO_turnoffs_after_switching'] == refined['UVLO_turnoffs_after_switching']
            for key in ('last_300us_average_VIN_V', 'last_300us_average_VOUT_V'):
                tolerance = .025 if refined['UVLO_turnoffs_after_switching'] else .004
                assert abs(result[key] - refined[key]) < tolerance, (case_name, key, result, refined)
            t0, t1 = (item['time_to_99pct_of_3V3_us'] for item in (result, refined))
            assert t0 == t1 or (t0 is not None and t1 is not None and abs(t0-t1) < 2)
            rows[name]['model'][case_name] = {
                key: round(value, 6) if isinstance(value, float) else value for key, value in refined.items()
            }
            paths[name, case_name] = trace
        for vbus in (4.40, 4.50, 4.75):
            for eta in (.70, .75, .85):
                output_power_in = PWM_TARGET * 1.03 * .70 / eta
                open_voltage = vbus - RETURN_ALLOWANCE
                current = 2 * output_power_in / (open_voltage + sqrt(open_voltage**2 - 4*BRANCH_R*output_power_in))
                rows[name]['static'].append({
                    'J3_VBUS_V': vbus, 'assumed_efficiency': eta,
                    'U31_current_margin_at_700mA_A': round(ilim - current, 6),
                    'U32_VIN_V_at_700mA_if_in_regulation': round(open_voltage - current * BRANCH_R, 6),
                    'output_load_at_U31_min_limit_A': round(dc_load_limit(vbus, ilim, eta), 6),
                    'J3_min_V_for_700mA_at_U31_min_limit': round(needed_vbus(.70, ilim, eta), 6),
                })
    return ({
        'purpose': 'Averaged sensitivity at fixed J3 voltage with measured traces still required.',
        'limitations': [
            'U31 is a bounded rising Thevenin source with static current limiting; no gate-loop, thermal or fault model.',
            'TPS62162 is a current-limited averaged voltage follower with a VIN-EN connection and UVLO state. '
            'A 1 A average output cap represents the rated load, not internal cycle-by-cycle current limiting.',
            'Cold U33 timing and 0.285 A U2 charging demand are illustrative; both vary with ramp and prior state.',
            'Fast applied-load cases are sensitivity tests, not a model of rapid reconnect or of the FPGA.',
            'Capacitance uses manufacturer typical DC-bias data, and the 20% corner scales the entire bank.',
            'No ringing, parasitics, dynamic source foldback or PCB loop behavior is predicted.',
            'The dynamic model uses nominal 3.3 V; the separate DC table uses the +3% output corner.',
        ],
        'sources': {
            'U31': 'https://www.ti.com/lit/ds/slvs841g/slvs841g.pdf',
            'U32': 'https://www.ti.com/lit/ds/symlink/tps62162.pdf',
            'U33': 'https://www.ti.com/lit/ds/symlink/tps2117.pdf',
            'L4': 'https://www.murata.com/-/media/webrenewal/tool/library/orcad/component-list-powerind-orcad-d-2602.ashx?la=en',
        },
        'model_parameters': {'forward_resistance_ohm': BRANCH_R, 'return_allowance_V': RETURN_ALLOWANCE,
                             'buck_dropout_resistance_ohm': BUCK_DROPOUT_R,
                             'duration_us': SIMULATION_US, 'step_us': .125, 'convergence_check_step_us': .25},
        'cases': {name: asdict(case) for name, case in cases.items()},
        'results': rows,
    }, paths)
