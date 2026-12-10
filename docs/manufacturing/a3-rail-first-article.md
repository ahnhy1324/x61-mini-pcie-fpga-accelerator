# A3 first-article rail sensing and power sequencing

This procedure applies to the 60 Ω ferrite first article. Record the BOM option, board serial, input source, measured connector voltage, temperature, FPGA load state, probe and current fixture calibration, and waveform IDs. The card is removed from both PCIe sockets for USB-C power testing.

## Probe positions and acceptance

Use the two pads of each listed capacitor for the local differential measurement. The B-side probe diagram is mirrored as viewed from below. Probe the board unpowered when attaching or adjusting leads. Select the probe capacitance, connection length, bandwidth and DC accuracy to match the millivolt and transient measurements. The rail-voltage ranges below apply after startup and during normal load transitions.

| Rail | Local supply / return | Operating or project screen | Record concurrently |
| --- | --- | --- | --- |
| I/O | C74.1 / C74.2 | 1.710–1.890 V | C8, TP36 and TP1 |
| Core | C71.1 / C71.2 | 1.045–1.155 V | C12, TP37 and TP1 |
| SERDES analog | C81.1 / C81.2 | 1.045–1.155 V | C12, TP37 and TP1 |
| RX termination | C79.1 / C79.2 | Project target 1.045–1.155 V | C12, TP37 and TP1 |
| TX output | C80.1 / C80.2 and C161.1 / C161.2 | 1.045–1.155 V at both locations | C12, TP37 and TP1 |
| AUX | C73.1 / C73.2 | 2.375–2.625 V | C17, TP38 and TP1 |
| SERDES AUX | C83.1 / C83.2 | Project target 2.375–2.625 V | C17, TP38 and TP1 |
| U42 sensor supply | C151.1 / C151.2 | 1.400–3.600 V after supply is established | TP33, TP7, TP35 and R167.2 |

For each buck, observe startup, load application and release. Use C8, C12 or C17 to distinguish regulator behavior from the local load-path response. Record the minimum and maximum voltages and the uncertainty, any ringing, restart and false power-good transition. The adjustable TPS62825A stages use C6/C10 1.2 nF and C15 3.3 nF, selected with the installed feedback networks. Capture the AUX step separately. A reduced Cff or DNP changes the feedback path and requires a separate engineering trial and loop-response evaluation. [TI regulator feedback and output filter](https://www.ti.com/lit/ds/symlink/tps62825.pdf#page=12) · [Lattice rail limits](https://www.latticesemi.com/api/document/download?id=50461#page=51)

## Slow undervoltage and full operating sequence

- Use the current-limited bench. For a slow-fault test of a specific FPGA rail, use a dedicated first-article debug unit with the intended rail isolated and a controlled voltage source at the existing positive pickup. Keep the monitor at valid supply, observe the other powered rails, and avoid forcing an active buck output. On the complete board, sweep only the slot input and observe the VIN monitor with TP7 and TP35. Record the downward and upward ramps separately. Rising and falling behavior can differ.
- For TX, record the T10-side and T7-side capacitor voltages at the same time with TP37. Use the local return of each capacitor. The DC model has about **0.74 mV** between the latest theoretical trip and the project operating floor when applying its independent worst spatial losses. Compare the measured trip and uncertainty against both voltage traces. If the uncertainty overlaps the operating floor, retain the result for engineering review.
- A comparator pin can be loaded by instrumentation. A 10 MΩ probe on U20.9 alone is estimated to shift the input-equivalent threshold by approximately **2.33 mV** if its reference is the monitor ground. Record the probe impedance when capturing SENSE, or capture the divider supply and its associated comparator output instead. Use the fitted CT capacitors and time the transition from TP5 to TP1 rather than probing U8.3.
- Repeat with a controlled current-limited source near the slot input range boundaries. Increase the input from nominal toward 3.597 V, using the waveform measured at the connector and C151. Stop this operating check if the C151 peak including uncertainty would exceed 3.600 V. The normal rail upper limits are acceptance criteria for regulation and transients. The standard RFQ build uses undervoltage detection on eight channels. Dedicated regulator fault injection or an overvoltage shutdown test requires a separate setup and part-specific limits.
- Capture the monotonic rise of the FPGA power supplies. Confirm IO before the SPI access sequence and VCCA before VCCAUXA. Log TP35, TP36/37/38, TP5, PROGRAM_N, INIT_N and DONE. Use the existing PCIe bring-up procedure for REFCLK, endpoint PERST# and Detect. For slot tests use only slot power. [Lattice sequencing and ramp rates](https://www.latticesemi.com/api/document/download?id=50461#page=52) · [Sensor operating range](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=4)

The RFQ archive includes the [probe drawing](Drawings/A3-rail-sense-probes.svg), threshold calculations, DC copper screening and native KiCad checks. Return the measurements by unit if included in the quote. Test results from the populated unit establish the rail margin and boot behavior.
