# USB_SLEEP_N manual closure, rebased onto a3d18

Accepted candidate: `candidate.kicad_pcb`, SHA-256 `45cd6f8b245ef94eaf8aad208062329fe5b1c02dd16d129ed3a8b6e41347f3fb`.
Source SHA-256: `a3d70d52ce55889fd33919ceeadf6c3d646cb5221e7c0437e21be8ce91cbb5e3`.
Exact original copper-only delta: `../card-eight-manual-u17/sleep-delta.json`, SHA-256 `c8aa277729b6555be82d88dc8507260ea7f6b646c46bf5514d717a3b0990744d`.

This candidate connects the existing upper FT232H/R53 group to the unchanged U17.6 front-side branch through an explicitly drawn right-edge In2 spine, two new 0.35/0.15 mm through vias, and a short In5 crossing. Native DRC reports zero errors; full saved-board audit passes, with 18 to 17 unconnected, 5,718 tracks and 660 vias. All 421 nets / 1,273 numbered pads / 307 footprints retain their previous pad partitions except the intended USB_SLEEP_N join. See `audit.json` for the full supply, ground, reference, switching, Kelvin and local-return checks.

All footprint poses, schematic logic, stack, zones, text, pads, models, power and ground copper remain exact. U17/C113 and their USB_AUX3V3/GND loop remain in their original positions. SPI_IO2's existing via moves only +0.05 / -0.09 mm, with two short 0.125 mm leads replacing older 0.1 mm/overlapping leads. One IO_OK In5 segment is widened from 0.1 to 0.125 mm and given a shallow 0.25 mm step to clear the new crossing via. No layer is added, and no autorouting or placement search is used.

## Actual saved lengths and clearances

`sleep-metrics.json` is a read-only measurement of this exact saved candidate. Trace totals include branches and exclude via barrels and pad traversal; they are not simulated electrical delays.

| Copper | Segments | Length |
| --- | ---: | ---: |
| Existing USB_SLEEP_N copper, retained | 27 | 34.811665 mm |
| Added In2, 0.125 mm wide | 13 | 31.271646 mm |
| Added In2 local throat, 0.100 mm wide | 4 | 1.873088 mm |
| Added In5, 0.125 mm wide | 2 | 3.693198 mm |
| All new USB_SLEEP_N traces | 19 | 36.837932 mm |
| Final USB_SLEEP_N copper inventory | 46 | 71.649597 mm |

Existing SLEEP vias: 3; added SLEEP vias: 2. The final net includes an existing 25.288494 mm In5 route, existing 8.822724 mm front route, and existing 0.700446 mm back branch. The 71.649597 mm total is explicitly a copper inventory including the resistor branch, not a claimed point-to-point trace length.

The minimum new SLEEP conductor-to-other discrete copper gap is 0.134999 mm, between the 0.1 mm throat at x=128.884999 and USB_TMS_1V8_SRC at x=128.65 on In2. Minimum new SLEEP via-to-other discrete copper gap is 0.136262 mm, between the (127.6,117.05) via and SLOT_3V3 on In3. Minimum new SLEEP copper-to-other drill gap is 0.237500 mm. Minimum to actual saved zone fill is 0.200500 mm. These are native polygon geometry measurements (0.0005 mm polygon tolerance), with UUIDs and layers recorded in the JSON. Native design-rule checking remains the authoritative rule check. This validates geometry and connectivity, not EMC or signal-integrity compliance.

## Direct visual review

Both the subagent and root viewed all 12 before/after PNGs under `../card-eight-manual-u17/sleep-images/`, generated from actual native conductor and saved fill polygons. Pairs are `upper-front`, `upper-back`, `upper-throat`, `middle-detour`, `lower-In2`, and `lower-In5`, each with `-before.png` / `-after.png` and matching SVG. `legend.json` records original source 4cf2c447 and original candidate 191260b9. The rebase imports the identical copper delta and preserves all local neighboring geometry; those images show the accepted geometry. The parent accepted placement and copper on direct inspection.

## Rejected investigation, never applied

U17 B-side (127.6,87.6), 0 degrees and C113 B-side (125.7,85.2), 90 degrees conflicted with U41/R56 courtyards and existing copper. That placement is rejected; its unqualified backside height must not be treated as accepted. Larger SPI_IO2 via moves and new gate-side SLEEP via proposals also conflicted with retained power/pads. Final topology above avoids those changes entirely. Failed scratch trials are not release candidates.

No canonical PCB, schematic, BOM or other repository source was edited for this closure; the parent integrates the reviewed candidate.
