# Reviewed perpendicular B.Cu junction

Frozen candidate `d7f992879408f0b262f38a2db1ea7416b552a41f6921cbcbceb1d176b0e0afdf` replaces the acute V merge seen in candidate `520347e2409cabbcde0a13ce6e482a45af507e15e4022f62aecaf2537f3a8381` with a perpendicular T at (124.61,90.3).

`delta.json` is the narrow 520-to-d7 change: three B.Cu JTAG_ISOLATE_N tracks removed and four added. Existing upper copper joins vertically at its original 0.10 mm width. The new via enters horizontally at 0.125 mm, and the lower lead remains 0.125 mm with a 45-degree landing to the unchanged U16.13 endpoint (124.7,90.95). No via, other net, or other layer changed.

Native DRC is zero. Both scoped `audit.json` and the full original c773-to-d7 `original-source-audit.json` pass 421-net / 1273-pad, 21 DC source, GND, high-speed, USB, reference, quiet, and protected-control checks. Counts remain 8 layers and 9 joins; tracks 5805, vias 667. `combined-delta.json` permits a single original c773-to-final integration. `local-contact-proof.json` is recalculated from original c773 to final d7, including the unchanged positive C149 ground contacts and updated U16.13/new-via contacts.

The two frozen native B.Cu images and board/image hashes are in `visual-manifest.json`: `host-junction-B.Cu-before.png` and `host-junction-B.Cu-after.png`. The final T geometry was directly viewed. The prior v3 manifest supplies the 36 views for unchanged layers and prior source context. This candidate is not a fabrication release.
