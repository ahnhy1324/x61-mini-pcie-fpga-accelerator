# EECS local escape integrated with EEPROM clock

Candidate: `candidate.kicad_pcb`, SHA-256 `22431893b3a615e08bd84b0da9bfeeebdec584621a78df1980b9131a1363d2d8`.
Valid baseline: `build/card-completion-eight-manual-led-in3-shape18/candidate.kicad_pcb`, SHA-256 `a3d70d52ce55889fd33919ceeadf6c3d646cb5221e7c0437e21be8ce91cbb5e3`.

This is a manually chosen local escape, not completion of the USB_EECS trunk. USB_EECS still has two disconnected pad groups. Native DRC reports zero errors and 18 total remaining unconnected items. Eight layers, 5702 tracks and 658 vias. No layer increase, placement search or routing search was used.

## Explicit changes

- USB_EECS source via moves from (102.9125,106.65) to (103.295,104.18), retaining diameter/drill 0.35/0.15 mm. Its 0.125 mm B.Cu lead is (102.8625,104.5) -> (102.975,104.5) -> (103.295,104.18).
- USB_FT3V3 via moves from (103.2,103.8) to (103,103.55), retaining 0.4/0.2 mm diameter/drill. Its B.Cu lead remains 0.18 mm. The In3.Cu local supply bypass uses 0.18 mm throughout; one previous 0.125 mm branch is widened to 0.18 mm. IO_1V8 copper is unchanged.
- DONE In5.Cu has a 0.08 mm local lateral offset around the new EECS via, retaining 0.1 mm width.
- USB_EECLK In5.Cu replaces five local segments with a deliberate seven-segment 0.125 mm passage: (102.9,102.325) -> (102.9,102.875) -> (102.55,103.225) -> (102.55,103.9) -> (102.75,104.1) -> (102.85,104.1) -> (102.925,104.175) -> (102.925,105.2). This clears the relocated FT supply via while retaining the clock's remaining copper and connectivity.
- The two relocated vias overlap EEPROM pads and require filled/capped via-in-pad fabrication. No additional vias, footprint moves, pad edits or zone-definition edits.

## Verification and visual review

`audit.json` reports adoptable true, native zero errors, all 421 net/1273 numbered-pad partitions nonregressing, 21 DC power audits, GND connectivity and protected high-speed/reference/quiet checks passing. Exact scoped copper edits are recorded in `delta.json`; all remaining copper and all non-copper board-definition tokens are unchanged from the valid baseline.

`visual-manifest.json` binds the native source SVG and final PNG images to both board hashes. Review `F.Cu-before.png`, `F.Cu-after.png`, `In3.Cu-before.png`, `In3.Cu-after.png`, `In5.Cu-before.png`, `In5.Cu-after.png`, `B.Cu-before.png`, and `B.Cu-after.png`. These show actual saved KiCad copper, with selected real nets colored for visibility. The In5 before/after pair was directly inspected: the clock now passes west of the FT via and its former 90-degree corner is chamfered, and the EECS and DONE clearances remain visible without acute bends.

No fabrication release is implied: EECS trunk and other remaining joins are unfinished. This candidate supersedes the invalid attempted root escape integration; it was built directly from the valid baseline instead.

