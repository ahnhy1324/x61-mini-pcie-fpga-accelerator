# Compact USB TMS/TCK manual rework

Candidate `candidate.kicad_pcb`, SHA256 `a53e057fae55601df847c33af65356b9b87ae2cc92f5431f857a3732aae66033`.

The USB TMS source connection previously traversed almost the full board height despite connecting U15.2 and R57.1 in the upper right. Its connected 23-track In2/In5 loop and the middle via at (120.85,107.6) are replaced with 13 deliberate straight/45-degree In3 segments. Total copper length, including unchanged B pad leads, falls from **67.4779 to 13.4267 mm**; 31 to 21 tracks; 3 to 2 vias. Width remains 0.1 mm.

The USB TCK source connection's 11-track In3 wrap is replaced by 11 straight/45-degree tracks on In5/In3 and one deliberate 0.35/0.15 mm transition at (125.8,86.925). Total copper length including unchanged pad leads falls from **18.8763 to 9.6188 mm**. TCK has 17 tracks before and after; vias change 2 to 3. New inner tracks are 0.125 mm; original 0.1 mm B leads remain exact. The pair therefore removes 10 tracks and keeps the same total via count. No other nets are changed by the scoped compact delta.

This source incorporates the separately reviewed AUX/FT north work. AUX north remains exactly (125.5,85.7)->(125,86.2)->(125,90.975)->(124.65,91.325)->(124.65,92.65), width 0.125 mm. The FT supply via/width proof is `build/card-eight-enable-manual/aux-upper-shape-v3/handoff-metrics.json`. The candidate preserves every GND object and all footprint, pad, model, field, drawing, zone definition, and stack tokens. Only filled zone cache is recomputed.

## Integration files

- `delta.json`: compact pair only, relative to `compact-aux-base` SHA256 `2a1fa55f90765ffd36458a1faac96af1568f6d92ed9ad62ce60ed75d0292a159`. **35 removed objects = 34 tracks + 1 via; 25 added = 24 tracks + 1 via.**
- `combined-delta.json`: AUX/FT plus compact pair relative to original root `card-completion-eight-manual-main-fault13` SHA256 `65ae075ed41c1de8966eae9c7d13912eeaab0c56e9122bdf24f0ae2ea7bcf416`.
- `audit.json`: full post-AUX source audit; `original-source-audit.json`: independent full original root source audit. Both pass: 8 layers, zero native DRC errors, 13 pending joins, 5761 tracks, 663 vias; 421 nets/1273 numbered pads preserve partitions; 21 DC source components plus GND/switch/protected controls, HS/USB/reference and quiet-zone guards pass.
- `geometry-metrics.json`: exact total per-net length/count/width/pad metrics.
- `local-contact-proof.json`: concise saved-fill positive connectivity and guard evidence.
- `visual-manifest.json`: 36 native saved-board before/after images with file and board hashes. `compact-*` shows all 8 layers in the affected top area; `aux-top-*` shows all 8 AUX top layers; `loop-In2.Cu-*` and `loop-In5.Cu-*` show the full removed loop. Additional `via-B-detail.png` enlarges the new TCK transfer and nearby B copper.

These are saved-board geometry and connectivity checks. They are not signal integrity simulation or thermal qualification. AUX_EN remains a partial north approach, so pending joins stay at 13. R57 pose, TDI host area, JTAG_TMS, JTAG_TCK, AUX supply, and all high-speed routing are unchanged by the compact-pair delta. Root reviews and integrates; this build is not canonical and is not committed.
