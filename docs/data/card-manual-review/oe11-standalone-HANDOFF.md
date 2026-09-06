# USB JTAG output-enable closure and upper artwork cleanup

Candidate `candidate.kicad_pcb` SHA256 **632b573cda586175adbe92c9f7b11ea4962174683e18449f2e08ac9f775019a9**.
Source `build/card-completion-eight-manual-tdi12/candidate.kicad_pcb` SHA256 **bcfb87ab3a649c77472010c0dfc62fc559d5941279c20cb59520a94045efc8d8**.

USB_JTAG_OE_N now joins U18.4 with the existing U15.7/R60.2/TP19 group. All four numbered pads are in one connected component; source had two groups. Native DRC is zero. Whole board remains eight layers, **11 pending joins, 5765 tracks, 664 vias** (source12 joins/5751 tracks/664 vias).

The new source approach uses five explicit In5 straight/45-degree tracks, 0.1 mm, from existing source via (103.25,114.225) to one new padless 0.35/0.15 mm through via at **(111.95,114.5)**. The long In2 section is consistently **0.125 mm**, using the available lower connector-body area at y=118.5 and the freed right corridor. Its single local offset near y=98–103 clears fixed supply and GND vias. The actual outline is drawn in the native views, including the connector shoulders and key notch. No routing or placement search was used.

The upper connection is shortened at the same time: eight F tracks and one padless B stub, totaling **7.3131 mm**, are retired. Three 0.125 mm F segments (**1.63995 mm**) connect TP19 directly to retained via (127.65,93.75). The redundant upper via (127.7,94.375) is retired, so the whole board's via count is unchanged. The existing short B connection to R60.2 remains exact.

The total net track length is **68.6253 mm** after joining the previously disconnected groups (before:21.8800 mm of disconnected copper). This includes all existing branches; it is not a before/after path-length optimization comparison. The long lower/right route was chosen to preserve the dense active power and high-speed layout. The OE connection is an enable control, not a matched PCIe data lane. No frequency-domain or transient signal simulation is claimed.

## Integration and proof

- `delta.json`: exact source-based OE-only delta, **9 tracks + 1 via removed; 23 tracks + 1 via added**. Every other Cu UUID/key is exact, as are all non-copper tokens.
- `audit.json`: original-source full native/saved-fill audit. 421 nets and 1273 numbered pads preserve all previous pad partitions, while OE joins its two groups. All21 DC source components, GND/switch/protected controls, PCIe/USB/reference checks and quiet-zone guards pass.
- `local-contact-proof.json`: positive DC/GND contact summaries, exact preserved power object counts, new-via pad non-overlap, per-layer lengths, and old/new OE groups. No GND, power, footprint, pad, model, field, drawing or zone definition changed.
- `visual-manifest.json`: **44 native saved-board before/after images**, each tied to source and candidate hashes. `new-via-*` and `upper-*` show all8 layers. `lower-*` shows In2/In5; `bottom-*` shows In2 and actual outline; `right-upper-*`, `right-middle-*`, `right-lower-*` divide the long In2 trunk into readable panels. The older `right-*` images are supplementary full-height context and are excluded from the final manifest.

Root reviews and integrates this build. No canonical files or commits were changed. Former TMS via cell (120.85,107.6) remains free for the root CORE_GROUP_OK work. AUX north, TMS/TCK compact, TDI closure and all other earlier changes remain exact.
