"""PERST bias and step response bounds for P2. No field qualification inferred."""

import itertools
import math


def evaluate(parts, nodes, *, s2=False):
    expected = {"R5": "301k", "R4": "100k", "R183": "750k", "R6": "20.5k", "R7": "10k", "R138": "523k"}
    if s2:
        expected.update(R6="20k", R138="226k")
    for r, want in expected.items():
        assert parts[r][0].split()[0] == want
    assert {("R6", "1"), ("R183", "1"), ("U7", "1")} <= nodes["IO_1V8"]
    assert nodes["/power/FB_U4"] == {("R6", "2"), ("R7", "1"), ("R138", "1"), ("U4", "3"), ("C6", "2")}
    assert {("R7", "2"), ("R138", "2")} <= nodes["GND"]
    # R6 10 ppm and R7 5 ppm with a 100 K excursion, U4 PWM incl 50 nA FB.
    # R138 is the 0201 RC series. Use 1% initial + 200 ppm/K over 100 K,
    # rounded outwards to include their product. R4/R5/R183 are 0402.
    assert parts["R138"][2] == ("RC0201FR-07226KL" if s2 else "RC0201FR-07523KL")
    trim = 226 if s2 else 523
    trim_low, trim_high = trim * 0.969, trim * 1.031
    a0, b_tol = (20, 0.002) if s2 else (20.5, 0.0006)
    tune = [
        v * (1 + a / b + a / trim) + a * i
        for v, a, b, trim, i in itertools.product(
            [0.594, 0.606],
            [a0 * 0.998, a0 * 1.002],
            [10 * (1 - b_tol), 10 * (1 + b_tol)],
            [trim_low, trim_high],
            [-0.00005, 0.00005],
        )
    ]
    res = [[r * 0.979, r * 1.021] for r in (301, 100, 750)]
    rows = []
    steps = []
    off = []
    for a, b, c, g, h, leak in itertools.product(*res, [-0.005, 0.005], [-0.0001, 0.0001], [-0.025, 0.025]):
        # kOhm, V and microamps. h = R4 GND minus U7 GND, g = connector GND minus U7 GND.
        z = 1 / (1 / a + 1 / b + 1 / c)
        for v in (1.80, 1.89):

            def sense(pin, g=g, a=a, v=v, c=c, h=h, b=b, leak=leak, z=z):
                return ((pin + g) / a + v / c + h / b + leak / 1000) * z

            def cross(th, g=g, a=a, v=v, c=c, h=h, b=b, leak=leak, z=z):
                return (th / z - v / c - h / b - leak / 1000) * a - g

            row = {
                "minus_V": sense(-0.5),
                "low_V": sense(0.8),
                "high_V": sense(2),
                "max_V": sense(3.6),
                "float_V": (v / c + h / b + leak / 1000) / (1 / b + 1 / c),
                "impedance_kohm": z,
                "rising_min_V": cross(0.49),
                "rising_max_V": cross(0.51),
                "falling_min_V": cross(0.4704),
                "falling_max_V": cross(0.4896),
                "live_uA": max(abs(pin + g - sense(pin)) * 1000 / a for pin in (0, 3.3)),
            }
            rows.append(row)
            # Upper screen of RC threshold crossing only, ideal voltage steps.
            for cap in (2, 4, 6, 8):
                for start, end, th in ((3.6, 0.8, 0.4704), (-0.5, 2.0, 0.510)):
                    ns = z * cap * math.log((sense(start) - sense(end)) / (th - sense(end)))
                    steps.append((cap, "assert" if start > end else "release", ns))
        bleed = a0 * 1.002 + 1 / (1 / (10 * (1 + b_tol)) + 1 / trim_high)
        for sink in (0, bleed):
            for pin in (-0.5, 0.0, 3.3, 3.6):
                node = ((pin + g) / a + leak / 1000) / (1 / a + 1 / b + 1 / (c + sink))
                off.append(
                    {
                        "sense_V": node,
                        "host_uA": abs(pin + g - node) * 1000 / a if pin in (0, 3.3) else 0,
                        "io_injection_uA": 1000 * node / (c + sink),
                        "io_V": sink * node / (c + sink),
                    }
                )

    def ranges(data):
        return {k: [round(f(r[k] for r in data), 7) for f in (min, max)] for k in data[0]}

    powered, down = ranges(rows), ranges(off)
    assert powered["minus_V"][0] > 0 and powered["max_V"][1] < 5.5
    assert powered["low_V"][1] < 0.4704 and powered["high_V"][0] > 0.51 and powered["float_V"][1] < 0.4704
    assert max(powered["live_uA"][1], down["host_uA"][1]) < 10
    assert down["sense_V"][0] > -0.3 and down["sense_V"][0] < 0
    return {
        "experimental": True,
        "measured": False,
        "corners": len(rows),
        "input_bias_assumed_nA": 25,
        "resistors_percent": 2.1,
        "R138_percent": 3.1,
        "R4_GND_mV": 0.1,
        "contact_GND_mV": 5,
        "U7_supply_V": [1.8, 1.89],
        "U4_PWM_V": [min(tune), max(tune)],
        "overshoot_budget_mV": (1.89 - max(tune)) * 1000,
        "ground_and_droop_budget_mV": (min(tune) - 1.8) * 1000,
        "powered": powered,
        "unpowered_resistor_model": down,
        "low_margin_mV": round(1000 * (0.4704 - powered["low_V"][1]), 3),
        "high_margin_mV": round(1000 * (powered["high_V"][0] - 0.51), 3),
        "step_to_threshold_ns": {
            str(c): {
                kind: round(max(t for p, k, t in steps if p == c and kind == k), 2)
                for kind in ("assert", "release")
            }
            for c in (2, 4, 6, 8)
        },
    }
