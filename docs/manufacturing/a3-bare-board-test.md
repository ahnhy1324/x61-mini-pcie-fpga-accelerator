# A3 bare-board electrical test

Program the bare-board test from `CAM/A3-60R.ipc` in the 60 Ω first-article RFQ. The file retains all **1,950** location records. The board has **418 physical test nets** because seven Kelvin net ties intentionally join separate schematic nets. Each of the seven bridges was verified in the F.Cu Gerber. The archived KiCad-format file `Checks/A3-60R-KiCad-logical.ipc` retains **425** logical groups and is included for engineering traceability.

## Continuity through the Kelvin connections

Include each of these two-contact measurements in the test plan. These pairs check the sense path to its rail through the copper bridge. The bare PCB contains neither the divider resistors nor the ferrite beads. The physical test file combines only the two nets of each listed bridge. The schematic's rail and sense names remain separate for layout and review.

| Net tie | Rail contact | Sense contact | Sense net on the schematic |
| --- | --- | --- | --- |
| NT1 | F TP9.1 | B R100.1 | KELVIN_IO_1V8 |
| NT3 | B C25.1 | B R104.1 | KELVIN_SERDES_1V1 |
| NT4 | B C23.1 | B R106.1 | KELVIN_AUX_2V5 |
| NT5 | B C26.1 | B R108.1 | KELVIN_RX_1V1 |
| NT6 | B FB5.2 | B R110.1 | KELVIN_TX_1V1 |
| NT7 | B C24.1 | B R112.1 | KELVIN_SERDES_2V5 |
| NT8 | F TP7.1 | B R114.1 | KELVIN_VIN_PROTECTED |

Coordinates, face, nominal contact envelopes and IPC aliases are in `Checks/A3-bare-board-test.json` and `Checks/A3-bare-board-probe-lands.csv`. Use CAM absolute millimetres (X right, Y up) in the CSV. IPC-D-356 coordinates use 0.0001 inch. Return the rail-to-sense continuity results and the actual isolation/continuity limits, test method and excluded locations by lot.

## Probe setup and coverage

- The copper and mask Gerbers provide **1,280 nominal surface land candidates** and eight accessible faces of the four J3 plated slot annuli. Use the solid portion of a slot annulus. The slot center is for registration.
- The four chamfered lands at U13.1–4 have front mask openings. These have `S2` in the manufacturer test file. The nominal contact diameter at the IPC land center is **0.1485 mm**. The CSV gives contact points shifted 0.065 mm toward the wider portion of each land, where the nominal diameter is **0.210 mm**. Use the references and CAM coordinates to agree on probe placement and state how these four terminals are covered.
- At least one nominal land per physical net has a centered diameter of **0.20 mm** or larger. The **273** physical groups with one exposed surface land require single-terminal isolation coverage. Larger probe requirements, the fixture's edge or panel clamp, registration and approved on-land witness marks can affect access. Return the actual list of locations reached and any continuity or isolation not covered.
- The 650 IPC via records use `S3` and are intermediate copper locations. Fifty-three centers coincide with separate pad openings. Use the exposed pad geometry and the Type VII schedule when choosing contacts. The CSV flags **182 exposed land faces** that overlap filled and capped positions. Check that the selected locations and probe marks suit subsequent assembly, including the U1 BGA. [IPC bare-board test methods](https://www.ipc.org/system/files/technical_resource/E2%26S26_01.pdf#page=20) · [IPC-D-356A access and mask fields](https://web.pa.msu.edu/hep/atlas/l1calo/hub/hardware/components/circuit_board/ipc_356a_net_list.pdf#page=5)
