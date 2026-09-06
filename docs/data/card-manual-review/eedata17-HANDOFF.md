# USB_EEDATA manual closure — final V3

Candidate: `eae787f6b6bdc8b0e5dd7c648586ac57a4e00711214740155745e8f1d0f4f1fc`. Source: `c7a7435db57012c31085aff5ddb3a3d47e3ea23fcaa7c389c8b09885bbf77c8b` (`build/card-manual-u14-gates/integration-rebased18/candidate.kicad_pcb`).

The source's isolated U14.3 EEPROM data pad now joins U11.43 and R48.2. Native DRC has zero errors and 17 unfinished joins (source 18). Board remains 8 layers, 5747 tracks, 658 vias. This is an audited design checkpoint, not fabrication release.

## Exact manual changes

- USB_EEDATA: 15 tracks, all 0.125 mm, all straight or 45 degrees, 25.129673 mm added. Lower passage on In4.Cu and upper passage on In2.Cu. Original U14.3 and FT endpoint vias preserved.
- Reclaimed old padless USB_AUX3V3 via at (107.8,100.015) for EEDATA with identical 0.4/0.2 mm diameter/drill and F–B span. Nine exact AUX terminal tracks (14.440483 mm) retired back to the active TP13 branch at (101.65,111.5). All 17 AUX pads remain source-connected. Thus total via count does not increase and active power widths are unchanged.
- JTAG_TCK: two upper In2.Cu tracks replaced by six straight/45 tracks, width increased from 0.1 to 0.125 mm; length 4.600610 to 4.717767 mm (+0.117157 mm). All three TCK pads remain connected. A 0.15 mm chamfer removes the 90-degree corner.
- Lower EEDATA In4.Cu 0.2 mm chamfer between (105.75,104.5) and (105.95,104.3) is intentional: PG via (106.3,104.65) constrains the southern vertical while GND via (105.55,102.66) constrains the northern vertical. A single straight vertical failed clearance. The upper EEDATA lateral step was removed during direct shape review.

## Verification

`candidate.audit.json` independently passes all 421 numbered-pad net partitions (1273 pad objects), 21 DC sources, CORE 51/51, IO 88/88, GND 340/340, protected controls, HS/USB, references and quiet-node constraints. No existing component splits or source-pad losses. All non-copper tokens, including every footprint/pad/model/field/drawing and zone definition, remain exact. Native warnings: {'via_dangling': 36, 'track_dangling': 56, 'copper_sliver': 1}.

`exact-delta.json` contains 12 removed and 22 added UUID/key objects. Existing retained UUID geometries are exact. `handoff-metrics.json` records the complete before/after EEDATA, AUX and TCK graphs and exact lengths. `manual-plan.json` records the explicit coordinates and zero static hits. No autorouter, route search, new layers or footprint moves were used.

`images/` has five native copper/fill before/after pairs. The author directly viewed lower, middle, upper, TCK entry and reclaimed AUX corridor; all final additions have deliberate straight/45 geometry. The drawings use actual saved KiCad copper and filled polygons, not route proposal overlays.

## Integration

Apply only `exact-delta.json` to the current valid root source and rerun full audit; root's later completed routes and metadata must be retained. Parent's latest supplied root source is `build/card-completion-eight-manual-power-shape17/candidate.kicad_pcb` (f125b544...). Its later AUX south-tail retirement does not overlap this exact northern terminal branch retirement.

EECS agent is informed of EEDATA In2 vertical x105.4, y89.6–95.25 and diagonal (105.4,95.25)–(107.3,97.15). This corridor cannot shift to x105.6 without colliding with the existing VBUS via (105.85,90.525). Coordinated EECS integration owns any further shared-corridor changes and must retain this closure.
