# Manual JTAG_ISOLATE_N closure

Frozen candidate `520347e2409cabbcde0a13ce6e482a45af507e15e4022f62aecaf2537f3a8381` is based on root checkpoint `c773243c8796e9f47d1bcaf7b4e2c9f2d8e0b16a7d65e80f2d7d11737ff1c8c7` (`build/card-completion-eight-manual-tdo-stub10/candidate.kicad_pcb`). The saved board passes native DRC with zero errors and the full 421-net / 1273-numbered-pad, 21 DC source, ground, protected control, high-speed, USB, reference, and quiet-net audits. Counts: 8 copper layers, 9 remaining joins, 5804 tracks, 667 vias. `audit.json` is the full original-source audit. This is not a fabrication release.

The exact delta removes 7 tracks and adds 32 tracks plus 2 through vias. All other copper, footprints, pads, drawings, models, and zone definitions are exact. No power copper or existing via was moved or narrowed. All new signal copper is 0.125 mm; the local C149 ground return is 0.18 mm. The geometry was entered as literal selected straight and 45-degree segments, without autorouting, path search, grid search, or additional copper layers.

The isolated U19.4 group connects through its existing via (114.1875,95.2), a straight F.Cu escape to the new interstitial via (120.6,95.2), the In2.Cu path in `delta.json`, and a new host via (124.4,90.3). Two short B.Cu segments reach U16.13 at (124.7,90.95), joining the pre-existing U16/R61 host group. The added ISO route totals 14.851587 mm and uses two 0.35/0.15 mm vias. The former TMS cell (120.85,107.6), root's CORE_GROUP copper, AUX north, TDI, and TDO closures are unchanged.

To open the two deliberately selected transitions, four local passages were refined:

- C149.2 B.Cu GND return retains the same 0.4/0.2 mm via at (121.399999,94.4). One 0.125 mm sloped track becomes four 0.18 mm straight/45 segments. Length changes from 2.077113 to 2.463087 mm. Its constant-thickness length/width metric is 0.823488 times the original; this is a DC conductor comparison, not an inductance or EMI result. C149's VIN_PROTECTED pad and all supply copper remain exact.
- USB_EEDO In2.Cu replaces its sloped 0.10 mm lead with two 0.125 mm segments from (120.6,94.4) through (120.2,94.8) to (120.2,96.15). It joins the exact existing vertical tail without an extra jog. Local length changes from 1.795132 to 1.915685 mm.
- LED_DONE_A In3.Cu replaces two 0.10 mm oblique tracks with seven 0.125 mm straight/45 segments around the chosen host via. Local length changes from 1.973990 to 2.427817 mm.
- USB_TDO_1V8 B.Cu replaces three 0.10 mm tracks between its existing vias (124.25,89.36) and (123.71,90.77) with five 0.125 mm straight/45 segments. The local length decreases from 1.779879 to 1.633675 mm.

`local-contact-proof.json` records actual positive-area C149 pad-to-track and track-to-annulus contact, unchanged U1.C19 F.Cu return contact through the same via, positive saved In1/In6 ground-plane contact, both new ISO vias' actual two-layer annulus contacts, and the positive U16.13 pad overlap. `delta.json` contains exact UUID/key changes and literal coordinates.

`visual-manifest.json` lists 36 native KiCad before/after images with exact board and image hashes: all eight layers at each new via (32 images), full F.Cu escape (2), and full In2.Cu trunk (2). Native copper and Edge.Cuts are used, and physical drill interiors are restored above color overlays. The original and candidate versions are explicitly identified in every caption. Review all affected layers and both ground-return poses before integration.
