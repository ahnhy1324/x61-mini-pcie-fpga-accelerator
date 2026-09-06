# Manually completed USB_EECS trunk

Candidate: `candidate.kicad_pcb`, SHA-256 `b754020e009674ebcb128aec8e4778c74d2b064aed89e0760ebfdc51a010606a`.
Valid source: `build/card-completion-eight-manual-eedata16/candidate.kicad_pcb`, SHA-256 `65e333ce53c0b1c0c14dc5079586ecd647b0b752048241beb31a645d2050acba`.

USB_EECS now connects all three numbered pads, reducing its two pad groups to one and the board's remaining joins from 16 to 15. Native KiCad DRC has zero errors. Eight layers remain fixed; saved counts are 5767 tracks and 660 vias. The exact scoped change is `delta.json`; the authoritative explicit coordinate plan is `../swap-trunk-v5-plan.json`. No autorouter, grid search, path search, automatic placement, footprint move, pad edit, or zone-definition edit was used. Only manually declared straight and 45-degree segments were added.

## Reviewed layout changes

- EECS leaves the already reviewed U14.5 escape via (103.295,104.18) on In4.Cu, runs north along x102.55, then east at y98.35. A short 0.1 mm neck passes the existing VIN and Kelvin via gap; the rest of the new signal uses 0.125 mm.
- ALL_RAILS_OK transfers at (106.85,97.26), freeing its original (107.8,98.399999) transfer position for EECS. Its In3 and In5 leads were explicitly reconnected and chamfered. This swap was coordinated with the ALL closure owner; it preserves ALL pad partitions and does not include that owner's independent lower ALL closure.
- EECS uses In2.Cu from its reclaimed transfer to the existing FT232 EECS via (111.375,85.3). Finished EEDATA copper is unchanged. The neighboring JTAG_TCK tilted segment and upper elbow were replaced by deliberate straight/45-degree paths to form the adjacent corridor. TCK uses its existing 0.1/0.125 mm widths, with no new TCK via.
- The U20 GND via moves from (106.555634,97.305634) to (105,96.78). AUX_2V5 transfer moves from (106.6439,97.9228) to (106.5,97.7); its local In4 supply remains 0.5 mm and In3 supply remains 0.3 mm. A 0.125 mm local EEPROM clock passage moves from x106.15 to x106.05 to retain clearance.
- The D1/C99/C95 shared ground via moves from (108.112016,87.921169) to (108.2,88.05). Its explicit 0.15 mm ground connections were rebuilt. The nearby VBUS In4 feed keeps 0.5 mm width, with a deliberate local chamfer to clear the ground via. IO_1V8 and CORE_1V1 copper objects are exactly unchanged.
- Total scoped Cu edit: 31 removed objects, 80 added; net change +48 tracks and +1 through via. Eight affected nets are EECS, EECLK, ALL_RAILS_OK, JTAG_TCK, DONE_BUF, GND, AUX_2V5 and USB_VBUS_5V. Every other copper object and every non-copper board-definition token is preserved.

## Saved positive-contact proof

`audit.json` is the complete saved-board verification: all 421 nets / 1273 numbered pads preserve prior connectivity, all 21 DC source audits pass, and GND / protected high-speed / USB / references / quiet checks pass. `return-review.json` extracts the positive-contact proof and binds it to both board hashes. It confirms GND 340/340 pads in one source-connected component, with 2117 positive conductor contacts and 344 positive filled-plane contacts. Both relocated ground vias and U20.6, U20.21, D1.1, C99.2, and C95.2 belong to that source-connected component. CORE and IO source-connected pad counts remain 51 and 88.

The U20 ground via has 0.08056 mm² positive overlap with the exposed GND pad 21, so this is a filled/capped via-in-pad fabrication requirement. The relocated D1/C99/C95 ground via does not overlap a component pad. These fabrication details must be carried into the fabrication manifest; this candidate is not a fabrication release.

## Return-path length comparison

The following lengths are actual saved explicit trace centerlines from pad centers to the relocated ground via. They are not extracted loop inductance or shortest current paths through the filled ground planes.

| Return | Before mm | After mm | Change mm |
|---|---:|---:|---:|
| U20.6 | 0.653695 | 1.682548 | +1.028853 |
| U20 exposed pad 21 | 2.199999 | 1.030000 | -1.169999 |
| D1.1 | 0.723914 | 0.860355 | +0.136441 |
| C99.2 | 0.618335 | 0.611985 | -0.006350 |
| C95.2 through C99 ground pad | 1.800001 | 1.980929 | +0.180928 |

The U20 exposed-pad connection becomes shorter and directly overlaps the via; its pin 6 explicit lead becomes longer. This is a documented review tradeoff. Existing broad ground fill and pad copper provide parallel positive contact, but these topological checks do not establish noise, IR-drop or EMI performance.

## Native visual inspection

`visual-manifest.json` binds 32 native image renders to their source and candidate board hashes: `{lower,upper}-{F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu}-{before,after}.png`. These cover every copper layer in both affected regions. Native source SVGs are retained in `native-before` and `native-after`.

`return-visual-manifest.json` binds eight magnified actual return images: `{u20-return,usb-return}-{F.Cu,B.Cu}-{before,after}.png`. Changed GND traces and vias are teal, with pad labels taken from the saved board.

Directly inspected after images: lower In4, lower In3, lower In5, upper In2, U20 B return and USB B return. They show visible signal clearance, explicit 45-degree bends, same-width power paths, and positive ground-pad contacts. Root should review the remaining all-layer before/after pairs before merging, with particular attention to the stated U20 return tradeoff. No invalid exploratory plan or earlier draft is part of this handoff.
