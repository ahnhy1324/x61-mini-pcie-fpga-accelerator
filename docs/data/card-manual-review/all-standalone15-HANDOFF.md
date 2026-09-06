# ALL_RAILS_OK lower-group manual closure

Candidate: `candidate.kicad_pcb`, SHA256 `60b54d71d749a54b97a71f8ba23ca77ec6e0c4ba523572f7503d923cbcecb83b`.
Actual original source: `build/card-completion-eight-manual-eedata16/candidate.kicad_pcb`, SHA256 `65e333ce53c0b1c0c14dc5079586ecd647b0b752048241beb31a645d2050acba`.

This closes the ALL_RAILS_OK group containing U10.3, U8.3, U19.6 and TP5 to the group containing U18.6, R122.1 and U22.8. All seven pads are now connected. The native remaining-join count decreases 16 to 15. No autorouter, path search or added layer was used.

## Exact change and integration

`exact-delta.json` contains three removed and eleven added copper objects (ten tracks and one via), plus the required C114 footprint move. Apply its Cu UUID delta onto the latest validated board and separately move only C114 from (106.27,114.1875) to (106.27,114.3375), retaining F.Cu/180 degrees. A Cu-only merge without this move is invalid. Never replace the whole current board with this older-source candidate.

- ALL_RAILS_OK: one through via, 0.35 mm land/0.15 mm drill, at (105.85,113.68), inside B.Cu U10.3. Two 0.125 mm In3 tracks run through (106.43,113.1) to existing via (107.7,113.1), total 2.090244 mm, with one 45-degree bend.
- C114: exactly +0.15 mm Y, unchanged footprint orientation, side, value, pad geometry, pin/net identities, fields and models. The existing U18 IO_1V8 0.18 mm supply trunk and ground/supply transition vias remain. Its 0.18 mm IO-via lead shortens 0.600 to 0.450 mm. Its 0.15 mm ground lead changes 0.800000 to 0.803782 mm and uses one explicit 45-degree bend.
- PERST_1V8_N: the In4 segment from (104.65,113.5) to (110.8,113.5) becomes a deliberate clearance bypass through (105.05,113.5), (105.65,114.1), (106.05,114.1), (106.65,113.5). Length 6.150 to 6.647056 mm; width increases 0.100 to 0.125 mm. This connected digital reset control is preserved. All CT timing-capacitor copper/components, sense pickups, Kelvin geometry and HS copper remain unchanged.

The apparent direct 1.45 mm B.Cu join is blocked by the functional SPI_IO3 path to U6.7 and the U6 exposed GND pad. Neither was pruned. The new signal transition avoids disturbing that bus and avoids removing any parallel power path. The symmetric PERST bend is necessary to clear the new via; it contains no tiny or arbitrary-angle segments.

## Electrical, mechanical and visual verification

`candidate.audit.json` compares the actual original source against this actual candidate: all 421 numbered-net partitions, 1273 numbered pads, 21 DC source groups, all protected controls, CORE 51/51, IO_1V8 88/88, GND 340/340, HS/USB/reference-plane checks and quiet-sense/reset-CT checks pass. The scoped non-copper guard proves every saved non-copper token exact except C114's first footprint `(at ...)` position. It does not falsely claim all non-copper tokens are identical and does not normalize the electrical source for the full audit. `audit_c114_move.py` contains the explicit guard.

Native filled-board DRC: zero errors; 15 remaining joins, 5726 tracks, 660 vias, fixed eight copper layers. `candidate-drc.json` retains the complete native result.

C114-to-U18 supply-pad center separation changes 1.507481 to 1.656804 mm. This small decoupler move lengthens that local physical separation by about 0.149 mm while shortening the capacitor's supply-via branch by 0.150 mm; it does not narrow a supply conductor or add a powered component. No quantitative thermal or EMI simulation claim follows from this geometry check.

The actual C114 F courtyard stroke bounding boxes remain disjoint from all adjacent footprints. U18 gap improves 0.0775 to 0.2275 mm; C5 gap improves 0.0500 to 0.094340 mm; R3 gap remains 0.4325 mm. The face, package/model and overall component height geometry are unchanged. C114 had no explicit Height field in either source or candidate, so this handoff makes no new numerical height assertion.

The new via hole-edge clearance to opposite U18.4 copper is 0.255 mm and to C114.2 is 0.2725 mm, against the current 0.25 mm rule; annulus clearances are 0.155 and 0.1725 mm. The via-in-pad uses the existing project's filled/capped via manufacturing requirement. The final manufacturing capability/tolerance review must bind the final merged source SHA.

All ten actual native before/after PNGs were directly viewed by the author: `images/join-F-*`, `join-B-*`, `join-In3-*`, `perst-In4-*`, and `c114-F-assembly-mask-silk-*`. They show actual saved native conductor/filled-plane polygons; the assembly view adds actual F.Mask openings, F.Fab, F.CrtYd and F.SilkS geometry. C114/U18/R3 text on the assembly view is an assembly annotation, not a claim of newly added silkscreen. The accompanying legends bind both PCB hashes. Parent independent review is separate.

`handoff-metrics.json` contains exact track widths/lengths, pose, courtyard and via-clearance measurements, and complete ALL connectivity before/after. `artifact-manifest.json` binds the authoritative files and native images.

This is a validated manual routing checkpoint, not a final fabrication release. All broader completion, final merged DRC/PDN/thermal/manufacturing gates, Gerbers/3D outputs and cost estimates remain the parent task's responsibility. The EECS agent's upper ALL transfer swap is separate and can be merged by exact delta; this candidate does not alter that region.
