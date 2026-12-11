# A3 60 Ω USB-C startup comparison at R131

Use one engineering unit outside the X61 and B1 slots. Start with the standard 30.1 kΩ assembly, capture its USB behavior, then fit **R131 = 27.4 kΩ ±1%** (YAGEO RC0402FR-0727K4L, 0402) and repeat with the same host, cable, load and board temperature. This is an external USB test option. Use the main RFQ BOM for regular first-article assemblies. Inspect the two R131 joints and check resistance with power off before connecting J3. The replacement uses the original footprint and assembly coordinates. [Orderable part](https://www.digikey.com/en/products/detail/yageo/RC0402FR-0727K4L/2827587)

| Model at 4.40 V measured at J3 | Standard 30.1 kΩ | Comparison 27.4 kΩ |
| --- | ---: | ---: |
| U31 current limit, calculated min–max | 0.786–0.945 A | 0.865–1.033 A |
| Maximum static U31 limit plus 0.100 A auxiliary allocation | 1.045 A | 1.133 A |
| U31 current margin at 0.70 A buck output and 70% assumed efficiency | −27 mA | +52 mA |
| U31 current margin at 0.70 A buck output and 75% assumed efficiency | +29 mA | +108 mA |
| U32 lowest VIN in delayed-load cold-start sensitivity | 3.106 V | 3.120 V |
| Ideal U31 current-limited time in that sensitivity | 85 µs | 60 µs |

The static calculation uses 3.399 V as the high PWM tolerance case for demand, 0.220 Ω forward resistance, and 40 mV return allowance. For 0.70 A at 70% estimated efficiency, the modeled current-limit boundary at J3 moves from 4.538 V to 4.162 V. At J3 = 4.40 V, the modeled VIN at the required current is about 4.181 V. U32 still operates outside the datasheet condition for the specified ±3% PWM output accuracy in this case. Measure the U33.6 voltage under load, including the target of 3.003 V after settling. The current sum above is for steady state and does not bound port inrush, overshoot or retry current. [TPS2553 current limit and timing](https://www.ti.com/lit/ds/slvs841g/slvs841g.pdf#page=16) · [TPS62162 operating characteristics](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=6)

## Cold start and early load

The model integrates the fitted C132/C137/C139 and C133/C135/C138 bias-dependent capacitances. The input switch is a rising source behind branch resistance and a current clamp. The buck follows its soft-start rate where possible, subject to input-referred current, maximum duty-cycle headroom and its assumed average 1 A output ceiling. The cold case includes an illustrative 1.2 ms U33 delay and 0.285 A charging interval for the U2 protected rail. TI measures the typical delay with a 3.3 V test source and a specified load. The value cannot bound a cold start on this PCB. The 0.285 A U2 estimate uses pre-start charging assumptions for C167 and the protected rail load capacitance. At the slow input ramp of 2.5 V/ms with +20% bank capacitance and a fast 30 mV/µs buck ramp, both modeled cold starts avoid UVLO and reach 99% of 3.3 V. [TPS62162 soft-start and UVLO](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=11) · [TPS2117 delay/soft-start test conditions](https://www.ti.com/lit/ds/symlink/tps2117.pdf#page=7) · [TPS25947 charging-rate equation](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=30)

An intentionally early 0.70 A load at 70% efficiency and zero mux delay fails to reach 99% regulation within 5 ms with either resistor. The modeled 30.1 kΩ case crosses falling UVLO four times, while the 27.4 kΩ runs below regulation without a UVLO crossing. This is a stress comparison with an artificial load timing. Measure the real delay, rail residual voltages and load during hot resume and rapid reconnect to determine the applicable case. Models with 0.25 and 0.125 µs steps give the same UVLO counts. The model omits port current foldback, U31 switch control and thermal retry, regulator loop dynamics and ringing. [Model inputs and per-case results](../data/a3-usb-charge-overlap.json) · [Cold and early-load traces](../../review/assets/manufacturing/a3-usb-charge-overlap.svg)

## Capture and compare

1. With a data-capable source advertising 1.5 A, run cold attach and repeated resume/reconnect at J3 = 4.75 V, 4.50 V and 4.40 V. Use a scope to verify the connector voltage during the event. Start unloaded and repeat at the intended load up to 0.70 A at the buck output. Record the actual load connection and timing.
2. Trigger on TP30. Capture C132 and C133, port current and either TP33 or C151 with the same trigger. Use the second acquisition to capture C131 and C139 around U31, C135, TP31 and TP35. When the voltage at the IC determines the result, use the pin-level method and the local GND from the first-article procedure. The interval from TP30 to the U31 output ramp must also be recorded because the simulation starts at the ramp.
3. Check that the measured current remains within the active source advertisement, the bridge enumerates once, and U32 does not restart. Compare the time to U2 output and TP35 assertion, U33.6 settling level, port current, U31 limiting interval and heating. Repeat the default-current transition and suspend checks with the comparison resistor before selecting an assembly for wider tests. [USB first-article procedure](a3-usb-first-article.md) · [Probe locations](../../review/assets/manufacturing/a3-usb-probe-map.svg)

The RFQ comparison folder supplies the Sheet 10 PDF, the R131 BOM/CPL delta, the XML netlist, ERC/DRC, and the model. KiCad checks the 17-sheet project. The packaging check compares 425 nets, all 273 XY placements, 15 Gerbers, both drill files, and the IPC-D-356 test records against the standard assembly.
