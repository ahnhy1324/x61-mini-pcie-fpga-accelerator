# Corrected U22 landing entries

Candidate SHA256 `116772ffc2f165b225a59c35229c7af4f84ae8e5bcc6cb8066fdbe818ff0ba60`. The frozen landing7a source remains unchanged. `exact-shape-delta.json` contains only 8 removed / 4 added copper segments and no footprint or via edits. Apply after the7a landing delta, or combine by exact UUID/key cancellation before rebasing. AUX remains incomplete.

AUX_GROUP_OK F now intercepts the original northeast diagonal at (120.8,110.1) and continues straight south to (120.8,111.1925), then uses the retained45-degree segment into via120.2125,111.78. The former reverse corner and intermediate horizontal/diagonal are removed. Affected length 4.081067→3.425952 mm; four segments→two, width0.125 mm throughout.

INPUT_FAULT_N In3 now exits the original via120.2,109.85 directly southeast to120.695,110.345, then south to120.695,110.72 and into the retained southeast trunk. The original long southwest diagonal, short return, and two overlapping new approach segments are removed as one local path replacement. No pad or via was on the retired southwest spur. Affected length 5.197496→1.075036 mm; four segments→two. New copper retains0.125 mm; the removed diagonal had0.1 mm.

Full `candidate.audit.json` compares the actual original compact-pair a53 source, with only the previously documented TP38 position allowed. All421/1273 pad partitions,21 DC, GND, HS and quiet guards pass. NativeDRC0, fixed8layers,13pendingjoins,5770tracks/664vias. No normalized source, autorouting, layer additions or quiet edits.

Four directly reviewed native PNGs inimages are u22-AUX-F-before/after andu22-In3-before/after; legend records source7a and actual candidate hashes. Other rendered pairs are unchanged support views. VBUS width, TP38 pose, and the new U22 AUX via are untouched by this correction. The separate old board-silk TP38 text still requires the parent's final silk relocation.
