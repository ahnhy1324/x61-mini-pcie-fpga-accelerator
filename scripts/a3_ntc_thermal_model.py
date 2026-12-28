"""Calculate A3 NTC hardware window and startup bounds without KiCad."""

from itertools import product
from math import exp, log


VIN = 'VIN_PROTECTED'
GND = 'GND'
SENSE = 'THERM_NTC'
HOT_REF = 'THERM_HOT_REF'
HOT_OK = 'THERM_COOL'
CMP = 'TLV1812DSGR'
MON = 'TPS3897ADRYR'
COLD_REF = 'THERM_COLD_REF'
COLD_OK = 'THERM_WARM'
THERMISTOR = 'NCU15WF104F6SRC'
FILTER_MPN = 'GRM1555C1H331FA01D'
C_U44 = 'CT_THERMAL_OK'
RESISTORS = {
    'R167': ('180k', 'RT0402BRD07180KL', 180e3, VIN, SENSE),
    'R172': ('464k', 'ERJ-2RKF4643X', 464e3, HOT_OK, SENSE),
    'R173': ('57.6k', 'RT0402BRD0757K6L', 57.6e3, VIN, HOT_REF),
    'R174': ('10k', 'RT0402BRD0710KL', 10e3, HOT_REF, GND),
    'R175': ('20k', 'RT0402BRD0720KL', 20e3, VIN, COLD_REF),
    'R176': ('174k', 'RT0402BRD07174KL', 174e3, COLD_REF, GND),
    'R177': ('237k', 'RT0402BRD07237KL', 237e3, COLD_OK, COLD_REF),
    'R178': ('10k', 'RC0402FR-0710KL', 10e3, HOT_OK, GND),
    'R179': ('10k', 'RC0402FR-0710KL', 10e3, COLD_OK, GND),
}


def resistance_at(t, beta, r25):
    return r25 * exp(beta * (1 / (273.15 + t) - 1 / 298.15))


def temperature_at(r, beta, r25):
    return 1 / (1 / 298.15 + log(r / r25) / beta) - 273.15


def solve_corner(vin, resistors, low_drop, high_drop, errors, beta, r25):
    bias, hot_fb, hot_top, hot_bottom, cold_top, cold_bottom, cold_fb = resistors
    hot_offset, cold_offset, sensor_leak, hot_leak, cold_leak = errors
    high, low = vin - high_drop, low_drop
    conductance = 1 / bias + 1 / hot_fb
    hot_ref = (vin / hot_top + hot_leak) / (1 / hot_top + 1 / hot_bottom) + hot_offset

    def cold_ref(out):
        return ((vin / cold_top + out / cold_fb + cold_leak) /
                (1 / cold_top + 1 / cold_bottom + 1 / cold_fb)) + cold_offset

    def current(hot_out):
        return vin / bias + hot_out / hot_fb + sensor_leak

    def at_temp(t, hot_out):
        return current(hot_out) / (conductance + 1 / resistance_at(t, beta, r25))

    def trip(threshold, hot_out):
        return temperature_at(1 / (current(hot_out) / threshold - conductance), beta, r25)

    # A stays high at the two cold thresholds and is independent of output B.
    thresholds = (trip(hot_ref, high), trip(hot_ref, low),
                  trip(cold_ref(high), high), trip(cold_ref(low), high))
    open_voltage = current(high) / conductance
    margin = (at_temp(25, low) - hot_ref, cold_ref(low) - at_temp(25, high),
              open_voltage - cold_ref(high), hot_ref)
    # For a rail step with TH1 open, A may first switch high before B goes low.
    # Sum two zero-to-threshold RC intervals after and before that transition.
    c = 330e-12 * 1.013 + 30e-12
    settling = [-c / conductance * log(1 - threshold * conductance / current(out))
                for threshold, out in ((hot_ref, low), (cold_ref(high), high))]
    return thresholds, margin, sum(settling) * 1000


def analyze(*, hot_feedback_ohms=RESISTORS['R172'][2], hot_divider_top_ohms=RESISTORS['R173'][2],
            hot_divider_bottom_ohms=RESISTORS['R174'][2], cold_top_ohms=RESISTORS['R175'][2],
            cold_bottom_ohms=RESISTORS['R176'][2],
            ntc_beta=(4207.5, 4354.11), rt_heat=False, hot_extra_v=0.):
    voltages = (2.667, 3.597)
    nominal_resistors = {ref: RESISTORS[ref][2] for ref in tuple(RESISTORS)[:7]}
    nominal_resistors.update(R172=hot_feedback_ohms, R173=hot_divider_top_ohms, R174=hot_divider_bottom_ohms,
                             R175=cold_top_ohms, R176=cold_bottom_ohms)
    tolerances = {ref: .017 if ref == 'R172' else .0035 for ref in nominal_resistors}
    if rt_heat:
        for ref in ('R167', 'R173', 'R174', 'R175', 'R176', 'R177'):
            tolerances[ref] = .001 + 65 * 25e-6 + .005 + .05 / nominal_resistors[ref]
    limits = [(value * (1-tolerances[ref]), value * (1+tolerances[ref]))
              for ref, value in nominal_resistors.items()]
    ntc_r = (99e3, 101e3)
    hot_error = .006 + hot_extra_v
    input_errors = tuple(product((-hot_error, hot_error), (-.006, .006),
                                 (-2.4e-9, 2.4e-9), (-1.2e-9, 1.2e-9), (-1.2e-9, 1.2e-9)))
    corners = [solve_corner(vin, r, vlow, vdrop, error, beta, r25)
               for vin, r, vlow, vdrop, error, beta, r25 in product(
                   voltages, product(*limits), (0, .25), (0, .25), input_errors, ntc_beta, ntc_r)]
    nominal = solve_corner(3.3, list(nominal_resistors.values()),
                           0, 0, (0, 0, 0, 0, 0), 4250, 100e3)[0]
    temperatures = dict(zip(('hot_off', 'hot_rearm', 'cold_off', 'cold_rearm'), [
        {'nominal_C': center, 'min_C': min(column), 'max_C': max(column)}
        for center, column in zip(nominal, zip(*(row[0] for row in corners)))]))
    assert all(s[0] > s[1] and s[2] < s[3] for s, _, _ in corners)
    margins = [min(column) for column in zip(*(row[1] for row in corners))]
    assert min(margins) > 0
    # Either comparator output left open, with its feedback resistor still
    # driven by the rest of the divider. An open V+ land is screened by
    # pessimistically adding both feedback currents to one input pulldown.
    feedback_current = voltages[1] / limits[1][0] + voltages[1] / limits[6][0]
    pd_max = 10e3 * 1.0165
    logic_open_v = (feedback_current + 100e-9 + 15e-9) * pd_max
    assert logic_open_v < .4 and voltages[0] - .25 > 1.4
    # NTC current is greatest for a very hot sensor / sensor short.
    bias_short_ua = (voltages[1] / limits[0][0] + voltages[1] / limits[1][0]) * 1e6
    assert bias_short_ua < 31
    open_rc = max(row[2] for row in corners)
    ct_min_ms = 330e-12 * .987 * 1.18 / 360e-9 * 1000
    ct_max_ms = (330e-12 * 1.013 + 30e-12) * 1.299 / 260e-9 * 1000
    assert open_rc + .2 < ct_min_ms
    return {'input_range_V': voltages, 'corners': len(corners), 'temperatures': temperatures,
            'residual_differential_margin_mV': dict(zip(
                ('room_hot_gate', 'room_cold_gate', 'sensor_open', 'sensor_short'),
                [margin * 1e3 for margin in margins])),
            'bias_short_max_uA': bias_short_ua, 'one_pulldown_both_feedback_currents_V': logic_open_v,
            'open_sensor_fixed_rail_rc_screen_ms': open_rc,
            'u44_ct_charge_screen_ms': [ct_min_ms, ct_max_ms],
            'comparator_por_after_2p4_V_ms': .2,
            'supervisor_enable_high_min_V': 1.4, 'supervisor_enable_low_max_V': .4,
            'screen_assumptions': {'comparator_offset_and_low_v_uncertainty_V': .006,
                                   'comparator_output_loss_each_rail_at_12V_datasheet_test_V': .25,
                                   'parasitic_capacitance_F': 30e-12, 'relative_resistor_variations': tolerances,
                                   'ntc_beta_extrapolation_K': ntc_beta}}
