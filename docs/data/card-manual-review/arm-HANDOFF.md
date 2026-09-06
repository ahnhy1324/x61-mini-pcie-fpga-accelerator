# Manual USB_JTAG_ARM closure

Candidate: `candidate.kicad_pcb`, SHA256 `3d4e65e286e8a2c0776fdade92c510df5fffc06610db9c1d8fd2cfb667110a30`.

Source: `build/card-completion-eight-manual-tck14/candidate.kicad_pcb`, SHA256 `03fc1b1b17204d0c600b0d2535325d9b7ab6d0a7a2a05cdca64f28071d24ad76`.

U17.3 was the sole disconnected ARM pad; its new route joins the existing U11.20/R54.1/TP17 group. Remaining board joins fall from 14 to 13. This is a reviewed candidate, not a claim that the complete board is ready for manufacture.

## Validation

- Saved native KiCad DRC: zero errors; 8 copper layers; 5785 tracks and 662 vias.
- Original-source audit: all 421 nets / 1273 numbered pad objects preserve prior connectivity. USB_JTAG_ARM joins its two groups.
- All 21 DC source audits pass. GND 340/340 pad objects remain source-connected with positive conductor/filled-plane contact.
- Protected high-speed, USB, references and quiet circuitry pass the existing guards.
- All footprint, pad, model, field, drawing and zone-definition tokens are exact. GND, IO_1V8, CORE_1V1, VIN_PROTECTED and USB_VBUS_5V copper objects are exact. Ground pad-to-via return geometry and explicit lengths are consequently unchanged.
- `audit.json`, `delta.json` and `local-contact-proof.json` contain the saved checks and exact scoped import data. No canonical file was changed.

## Chosen geometry

All new paths were selected by coordinates and applied as straight or 45-degree segments. No autorouter, path search, placement search, layer addition or broad width reduction was used.

ARM uses a 0.125 mm In3 trunk, chiefly the straight x125.85 corridor between y96.6 and y106.7. Its lower approach passes below the retained U17 ground via, then continues between the existing USB_FT3V3 and rearranged J2_TMS paths. The upper In5 section uses 0.1 mm through the existing via field to join ARM at (125.525,90.125).

Two 0.35/0.15 mm through vias are added: (122.35,110.2) inside U17.3, and the padless transfer at (126.125,94.8). The U17 via overlaps the solder pad by 0.0960568 mm² and requires the existing filled/capped via-in-pad fabrication process.

J2_TMS In3 replaces the former long triangular return to (123.85,108.65) with four deliberate segments from (126.35,106.15) through (126.35,106.6), (125.3,107.65), (125.3,108.65) to its existing via (125.75,109.1). Width stays 0.1 mm.

J2_TCK In5 shifts its upper vertical from x127.05 to x127.295 between the 45-degree entry at y92.745 and return at y94.85; its 0.1 mm width and all existing vias remain. This gives the new ARM line a controlled passage between the existing J2_TMS vias and J2_TCK.

USB_TDI_1V8_SRC In2 shifts x126.45 to x126.5, preserving 0.1 mm width. The line terminates 0.05 mm off the existing via center but overlaps its annular copper positively; the full numbered-pad audit confirms connectivity.

USB_AUX3V3 F.Cu keeps 0.18 mm width. Its original (126,94) to (126,105.9) segment receives the local bypass (126,94.35), (125.65,94.7), (125.65,95.2), (126,95.55). This adds 0.28995 mm of explicit centerline length, keeps every AUX via and source connection, and clears the new ARM transfer without changing nearby GND or supply returns.

## Native visual review

`visual-manifest.json` records 36 native rendered images, with source/candidate and image hashes. Lower and upper regions have before/after views on all eight copper layers; the middle section includes In2 and In3 before/after views. Grey shapes are actual saved native copper, including filled zones, with colored overlays taken from the saved track/via objects.

The producing agent directly checked the lower In3 pair and upper In5, F and In2 pairs. Parent review should inspect all views before exact-delta integration and repeat the full audit on its current source. The positive-contact checks are topological; they do not claim measured EMI, thermal performance or extracted impedance.
