# A3 thermal inhibit and sensor supply waveform test

Use the 60 Ω first-article build with TMP303CDRLR (U42) and TPS3898ADRYR (U44). Record the serial number, input source and ramp, ambient and U42 package temperatures, operating state, and IDs for the unprocessed oscilloscope and temperature records. Use a current-limited supply in the B1 Mini socket for bench trials. Leave the card's USB-C disconnected during slot tests. Evaluate USB-C power on the card outside both sockets. [A3 thermal qualification](../thermal-environment-design.md#조립품-시험과-합격-조건)

## Probe connections

Orient the card using the [two-sided drawing](../../review/a3-direct-monitor/a3-tps3898-thermal-probe-map.svg). Attach fine, strain-relieved probe connections with power off. Verify that the U4 pin 1 land extension and its solder fillet are accessible under magnification. Use local differential probes or an equivalent acquisition setup that preserves the local return and accounts for probe loading. TP35 is a convenient trigger and diagnostic for INPUT_OK. Use U4.1 for the enable acceptance measurement.

| CSV channel | Positive | Local return | Signal |
| --- | --- | --- | --- |
| `u42_vs_v` | C151.1 | C151.2 | U42 supply at the bypass capacitor |
| `thermal_fault_v` | R167.2 | C169.2 | U42 output and U44 SENSE |
| `u4_en_v` | U4.1 | C8.2 | Local I/O buck enable |
| `io_1v8_v` | C74.1 | C74.2 | FPGA-side I/O supply |

Acquire the four voltage channels simultaneously on one timebase. Use DC coupling and continuous acquisition through the event. Record per-channel voltage uncertainty including probe and scope accuracy, loading, noise and any offset. Choose analogue bandwidth and sample spacing to resolve the fastest transients the test is meant to catch. Export the raw simultaneous samples without averaging or decimation. Record any separate higher-bandwidth peak or glitch capture with its setup. The CSV result covers the recorded samples at their acquisition resolution.

## Test conditions

| Trial | Setup and evidence |
| --- | --- |
| Normal-temperature start | Establish a de-energized baseline including IO_1V8 noise. After power application verify U42 changes state, U4 starts and IO_1V8 rises. Check the sensor upper voltage during startup and bidirectional load transitions. |
| Hot power-on after discharge | Preheat and stabilize U42 so its temperature lower bound is above 62°C. Begin acquisition with the sensor supply discharged and maintain the hot condition through startup and the end of capture. Record the entire startup including at least 35 ms after U42 supply is above 1.40 V with uncertainty applied. Use `hot_inhibit` for this interval. |
| Hot rapid interruption | Trip the card while it is powered. Keep the sensor hot. Capture from before the interruption through reapplication while varying the minimum sensor voltage and off-time. Use `hot_inhibit` on the reapply interval only when its initial sample establishes U42 below 1.40 V. Keep the full original record. If U42 remains powered or the crossing is uncertain, examine the full inhibit waveform against the same EN and IO voltage criteria and record the retained sensor voltage. |
| Hysteresis and recovery | With input steady, record trip and recovery at the nominal 60°C and 50°C U42 settings. Repeat after a complete discharge at a stabilized temperature between the two points, then compare with a partial interruption. Record R167.2, U4 EN and IO_1V8 through recovery. Separately record TP5, TP1 and PCIe reset or link recovery as applicable. |
| High slot input | Increase a controlled slot source from nominal toward the 3.597 V upper input condition while watching C151 and connector voltage. Include startup, rapid reapplication and both load edges. Stop increasing the source when C151's peak plus uncertainty reaches 3.600 V. Repeat on the X61 under operating conditions with the service cover fitted when the probes permit it. |

The U42 supply connects directly to the protected 3.3 V input. The difference between the 3.597 V slot input endpoint and the 3.600 V sensor recommended ceiling is 3 mV before transients and measurement uncertainty. For example, a C151 reading of 3.585 V with 25 mV of uncertainty does not establish compliance. At device startup, U42 OUT initially goes HIGH. Its first conversion completes within 20–35 ms after the supply reaches 1.40 V under the specified conditions. Compare U4 EN and IO_1V8 for the entire hot-start waveform, including the time before conversion. [TI TMP303 supply and startup limits](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=5) · [TI TMP303 startup sequence](https://www.ti.com/lit/ds/symlink/tmp303.pdf#page=10) · [A3 local rail test](a3-rail-first-article.md)

## CSV evaluation

Use the capture header `Checks/A3-thermal-waveform-empty.csv` in the RFQ. The first column is sample time in microseconds, followed by the four voltages in the order above. The following example uses an illustrative 0.5 µs maximum sample spacing, voltage uncertainties and an IO_1V8 idle ceiling. Replace the values with those established for the actual measurement. Set the idle ceiling from the discharged baseline and the allowed off-state excursion for the test. The fitted buck's normal 1.8 V regulation band is for operation after enable.

```sh
python3 scripts/check_a3_thermal_captures.py waveform hot-start.csv hot-start.json \
  --mode hot_inhibit --max-gap-us 0.5 --sensor-error-v 0.015 \
  --fault-error-v 0.015 --en-error-v 0.015 --io-error-v 0.010 --io-idle-limit-v 0.050
```

For captures that include an intentional start and operation, use `--mode sensor_ceiling` and omit the idle ceiling. This mode evaluates the sampled C151 voltage upper limit and requires that the sensor reach its operating range. The RFQ's `Checks/A3-thermal-waveform-probes.json` records the checked part numbers, connections and copper and mask locations. Return the result JSON and underlying waveform with each test ID.

| Check | Qualified result |
| --- | --- |
| Sensor supply | The largest C151 sample plus uncertainty is at most **3.600 V**. A peak whose lower bound exceeds 3.600 V fails. |
| Hot startup observation | Begin below 1.40 V with uncertainty applied. Observe at least 35 ms of continuous valid sensor supply after the last unqualified sample. Starting 35 ms into that interval, R167.2 must stay at or above **0.505 V** after subtracting uncertainty. A sample in that window whose upper bound is below **0.495 V** fails the rising-threshold criterion. |
| EN and I/O inhibition | U4 EN stays at or below **0.400 V** with uncertainty applied. A sample at or above **1.000 V** after subtracting uncertainty fails. IO_1V8 peak plus its uncertainty stays below or at the verified idle ceiling. A peak whose lower bound exceeds the idle ceiling fails. |

Exit code 0 means the capture qualifies for the selected checks. Code 1 identifies at least one measured violation. Code 2 identifies an inconclusive result or malformed input. An uncertainty interval crossing a limit, insufficient coverage, or U4 EN in the region between guaranteed LOW and HIGH requires further evidence. Use the temperature qualification separately for continuous operation and U1 junction temperature. [TI U44 SENSE threshold and timing](https://www.ti.com/lit/ds/symlink/tps3898.pdf#page=6) · [TI U4 enable levels](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5)
