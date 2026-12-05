# AUX_EN closure and TP12 VBUS probe relocation

Frozen candidate `e9c56ad750f1f8d2b1093accf2e4b70d522168c496a32efc2b5148c75c9490ab`; actual source `d3ed71e7838d91ba6c0a4cfe4b85ac260fc7b458410fc02fa7e56506c797d6a1` at `build/card-completion-eight-manual-u22-shape10-v2/candidate.kicad_pcb`.

AUX_EN is now connected from U5.1 to U22.6, U22.9 and R121.1. Native DRC is zero, remaining board joins fall 10→9, and the final saved board has 5686 tracks / 662 vias on the same eight layers. `candidate.audit.json` compares the actual source: all 421 original net partitions, 1273 pads, 21 DC rails, GND, high-speed and quiet geometry pass. Its non-copper guard allows only TP12 footprint XY; all other original footprint tokens, fields, local pad geometry/nets, models, drawings, stack and zone definitions remain exact.

Apply `exact-delta.json` by UUID/key, then the one TP12 pose. Do not replace the whole board: root has since modified ISOLATE and silk. Delta is 126 removed / 20 added Cu: VBUS 118 tracks + four vias retired, one .3 mm F track added; AUX four old In3 terminal tracks retired, 19 .125 mm In4 tracks added. No new vias, no signal tracks on In1/In6, no foreign-net copper modifications.

## Electrical reason and positive contact proof

The previous VBUS right/bottom detour had exactly one load, TP12. Cutting the explicit top In4 diagonal isolated TP12 plus 117 copper objects while every other VBUS pad remained connected. The complete 122-object retirement is bounded at the original source via124.0625,78.9. Actual positive same-layer conductor checks over every removed object on every layer find exactly three boundary contacts: two with the old TP12 pad and one with that retained source via. There are no BGA, capacitor, regulator or other load contacts. Full saved-fill source-to-pad audit keeps all 14 VBUS pad objects together. This is a replaced functional probe feed, not a claim that its entire old route was originally padless.

TP12 (UUID50e8223a-7dc0-4228-b543-76b10401803d) moves F side, 0°, (101.65,110.15)→(123.7,77.4). Its 1 mm test pad, local silk ring, courtyard, fields, value and models are unchanged. A straight 1.15 mm, .3 mm F lead connects to the existing .5 mm VBUS trunk at123.7,78.55. Closest same-side courtyard gaps are U30 .608727 mm, D5 .860002 mm and R14 .906188 mm; native mask/copper/drill/courtyard rules all pass. It is physically accessible near USB input. The hidden TP12 reference remains hidden; root owns adding readable VBUS text in the final silk pass. White TP12 labels in these PNGs are review annotations, not new board silk. Existing AOK board text is root-owned and unchanged here.

Total VBUS track geometry falls 228.709868→73.618192 mm. The replaced detour itself is 156.241676 mm plus four through vias, replaced by the 1.15 mm lead. `VBUS-PDN-before.json` and `VBUS-PDN-after.json` recompute the complete VBUS track/shared-barrel resistor network from all four USB source pins to all ten non-source pad targets. At the model's 85 C/minimum copper conditions, all nine non-probe target transfer coefficients change by less than 9.31e-10 mΩ; probe source resistance falls 273.384377→9.387774 mΩ. All 14 VBUS pad ports are present. This model idealizes spreading and excludes connector contact resistance, AC noise and return-GND impedance. Other rail copper is exact, but final release still requires the root's full board PDN/thermal audit after all integrations.

## AUX route and shape review

The new 32.693534 mm In4 trunk connects existing AUX via125.5,85.7 to the previously reviewed U22.9 VIP120.2125,111.13. Its explicit horizontal/vertical/45° coordinates are in `../aux-in4-trunk-v3/manual-plan.json`; every new track is .125 mm. No maze search or autorouter was used. The .125 mm lateral offset around y88.15 separates two staggered existing signal vias; the outer bend at y101..102 goes around retained SELECTED supply copper and through vias. Long portions are straight. The four retired In3 AUX tracks formed a 7.302082 mm terminal from via125.5,85.7 to the open point124.65,92.65; all AUX pads remain joined through the new trunk.

The lower AUX In2 loop to R121 remains electrically necessary and unchanged. In particular preserve 8afc2416 (107.55,113.475→113.8,113.475), a387f309 and 19cec7f4 toward via115.95,112.05; Fermat/r20 has been notified. This checkpoint does not retire R121 or move it.

`handoff-metrics.json` includes per-net lengths, all positive pad groups, every retired-boundary contact, the complete VBUS transfer matrices, TP12 mechanical gaps and saved plane comparisons. Both dedicated GND references gain 1.729667 mm² from removed via cutouts; numerical removed slivers are 1.31e-7 mm² each. Their original global GND pad component is preserved. Quiet timing/sense geometry and all high-speed copper are exact.

## Visual evidence

All 28 before/after PNGs were directly viewed by the implementing agent. `visual-manifest.json` binds every PNG/SVG/legend to the actual d3ed source and frozen e9c56 candidate. Views cover upper/middle/lower In4, the entire retired VBUS bottom network, retired In3/In5 branches, both dedicated GND references, TP12 old/new F copper, and actual F mask/courtyard/fab/silk context. Root performs independent visual approval and its own integrated native/full audit.

No canonical PCB edits or commits were made by this agent.

Rendering correction: the four assembly views use native TransformTextToPolySet glyph polygons. Large F.Fab reference text is an assembly annotation and never a package body; the earlier opaque text bounding rectangles are removed. The corrected four images were directly re-inspected, and their replacement hashes are in visual-manifest.json. No board change occurred.
