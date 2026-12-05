# U22 AUX landing and TP38 relocation

This is a verified partial AUX_EN checkpoint, not the completed enable connection. The upper AUX approach remains unchanged and still needs the middle and lower trunk.

Source: `build/card-eight-usb-jtag-manual/compact-pair-v4/candidate.kicad_pcb`, SHA256 `a53e057fae55601df847c33af65356b9b87ae2cc92f5431f857a3732aae66033`.
Candidate: `candidate.kicad_pcb`, SHA256 `7a1c040ba1ebfa21b874e168550d9fc5f87e99db30d4b5837d5e745cf8a657bd`.

`exact-delta.json` records 8 removed copper objects and 22 added objects (21 tracks, one via), plus the sole footprint-position change: TP38 moves from (120.375,110.675) to (126,113.825), staying on F.Cu at 0 degrees. Its 1 mm probe pad, full approximately 2 mm probe courtyard, net, value, fields, model, and all local footprint geometry remain exact. All other footprint/zone/drawing/stack tokens remain exact. Rebase by UUID/key plus this precise TP38 pose; do not overwrite a newer board wholesale.

## Electrical and mechanical changes

- AUX_EN gets a 0.35/0.15 mm through-via at U22.9 pad center (120.2125,111.13). Native B copper overlap is 0.078532 square mm; its existing B pad lead and the U22/R121 lower group remain unchanged.
- TP38 reconnects to its original AUX_GROUP_OK component through existing via (125.65,114.36), using two 0.125 mm F segments. Its new position preserves probe access between R15, U17, and the right-side test area. The former F AUX_GROUP_OK vertical is replaced by a 45-degree, 0.125 mm bypass around the new AUX via.
- USB_VBUS_5V In4 crosses north of the new AUX landing using five straight/45-degree segments. Width remains 0.3 mm throughout. Affected length changes 4.450000 to 4.947056 mm (+0.497056 mm, +1.656854 conductor squares). No decoupling component, supply via, or ground object moves.
- INPUT_FAULT_N In3 takes a straight/45-degree northern bypass, retaining 0.125 mm width. Affected length changes 6.849265 to 7.371174 mm. It preserves the original connected branch and pad partitions.
- SPI_IO2 F moves east around TP38, changing affected length 3.702082 to 4.254163 mm. The main approach is 0.125 mm; the last diagonal and lower horizontal retain the source 0.1 mm width between the fixed J2_TMS/J2_TCK vias. Width is not reduced below the original local value. Added segments are all straight or 45 degrees. No SPI via moves.

## Verification

`candidate.audit.json` compares the actual original source, with only the exact TP38 position excepted in the non-copper token guard. All 421 nets / 1273 numbered-pad partitions, 21 DC source checks, GND340, CORE51, IO88, ALL7, EECLK3, all HS/reference/USB and quiet guards pass. Native DRC has zero errors. The board remains eight layers, 5774 tracks, 664 vias, and 13 pending joins. No autorouting, search, extra layers, HS edits, or global thinning was used.

`handoff-metrics.json` includes per-net affected lengths/widths, exact positive saved-copper pad groups, unchanged GND copper proof, and actual local GND fill area before/after on every layer. The new via changes local plane clearance, but the global source GND component and all original supply pad components remain preserved. This is geometric/connectivity verification, not thermal or SI simulation.

Twelve PNGs in `images/` show native saved copper, pad/mask, front assembly/courtyard/silk, and filled polygons before and after; all twelve were directly inspected. Native TP38 silk moves with the footprint. Existing separate board text is unchanged and can be positioned by the parent during the final silk review. `visual-manifest.json` ties those files to the actual board hashes.

Rejected west-side TP38 and U16 middle transition trials are not part of this candidate. No changes from `aux-mid-v1` are included. Canonical files and commits are owned by the parent agent.
