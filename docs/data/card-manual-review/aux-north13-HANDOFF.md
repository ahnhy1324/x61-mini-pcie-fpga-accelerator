# AUX north corridor — partial routing checkpoint

This is not a completed AUX_EN net. It preserves both original AUX pad groups and brings the U5 branch to In3 (124.65,92.65); the onward U22 connection remains to be routed with the coordinated TMS/TCK compact plan. No canonical files changed.

Source `build\card-completion-eight-manual-all14\candidate.kicad_pcb` SHA256 `29610c8e8105de7c525b5a9bd15d4a0caf8f743b0be9f7541b461830890e013c`. Actual reviewed candidate `build\card-eight-enable-manual\aux-upper-shape-v3\candidate.kicad_pcb` SHA256 `5f56053ef8140a6228895565edbd4de31c4c7e254ddac22eeebbd73700a577f2`. The candidate also includes the separately accepted ARMv4 copper as static integration support. `exact-aux-ft-delta.json` deliberately contains only AUX_EN / USB_FT3V3 changes and can be rebased by exact UUID/key matching onto the parent's newer integrated board.

## Explicit routing

- AUX In5, 0.125 mm: (122.85,79.725) → (123.35,80.225) → (123.35,82.7) → (125.5,84.85) → (125.5,85.7).
- New AUX through-via at (125.5,85.7), 0.35 mm land / 0.15 mm drill.
- AUX In3, 0.125 mm: (125.5,85.7) → (125,86.2) → (125,90.975) → (124.65,91.325) → (124.65,92.65).
- FT supply through-via moves from (125.670596,85.632534) to (126.05,85.35), retaining 0.4/0.2 mm land/drill. Two B supply tracks at 0.18 mm run from the moved via to (126.05,84.0625), then (126.5125,83.6); their positive copper overlap also contacts U41.5 at (125.9125,84.95).
- Retained FT In4 0.3 mm trunk endpoint (126.1371,85.166) overlaps the moved via annulus by 0.146426 mm radially. The original non45 extra In4 lead is retired. No tiny endpoint correction was added.

The top In5 route was manually simplified from six to four segments after native visual inspection. All new signal segments are straight or 45 degrees; no autorouting, path search, added layers, narrowed supply tracks, footprint moves, or quiet/HS edits were used. FT affected copper length changes 3.583864 → 1.941574 mm, maintaining all 20 supply pads in one group.

## Verification and limits

Native DRC0 on the actual candidate, with CORE51, IO88, GND340, ALL7, EECLK3 pads preserved. The candidate has 13 unconnected joins because ARMv4 independently closes one join; this AUX change closes none yet. `candidate.audit.json` compares the actual original296 source, checking all421 nets, all original pad partitions, 21 DC supply graphs, copper layer count, non-copper tokens and all quiet/HS copper guards. Check its recorded hashes before adoption.

Five native-polygon image pairs under `images/` cover the source In5 route, FT F/B/In4 land/lead geometry, and In3 north corridor. These are saved copper/fill polygons, not proposed overlays. R15 owns TMS/TCK compact; CORE_EN remains unchanged. U21/R57 and proposed mid-board transition locations are investigation only and are not included in this candidate.
