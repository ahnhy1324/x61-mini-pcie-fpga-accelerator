# X61 Mini PCIe accelerator · P2E E.1h · engineering quotation only

Please review this single 8-layer card for PCB fabrication and two-sided assembly. Quote 5, 10 and 20 boards separately, with tooling, inspection, component overage and delivery to the Republic of Korea itemized. No production, material purchase or panel changes are authorized. Return the proposed stack, panel, CAM exceptions and assembly drawing for review.

## Files and population

- Use the E.1h project and its matching CAM directory. There are 15 Gerber layers, one plated drill file and one nonplated drill file. Use absolute metric coordinates. XY below follows CAM with negative Y. The drill comparison in `Checks/Drill-screen.json` uses positive Y down, as in KiCad.
- Quote S2 as one set. FB1 is MPZ1608Y600BTD25, FB2 stays MPZ1608S121ATDH5. C173 requires 8.2 nF ±2% 50 V C0G. R6 is 20 kΩ, R7, R106 and R112 are 10 kΩ, all four at 0.1% 10 ppm/K. R138 is 226 kΩ, R180 is 309 kΩ and R181/R182 are 332 kΩ. R104/R110 remain 10 ppm/K. R10/R11/R107/R113 require 0.01% 5 ppm/K. The resistor order list is a subset of the BOM.
- Use `Assembly/P2E-BOM.csv` and `Assembly/P2E-CPL.csv` only. There are 300 placements, 88 top and 212 bottom, with 114 distinct ordering codes. U1 is LFE5UM-25F-8BG381C. Fit R173 at 57.6 kΩ and R174 at 10 kΩ. Exclude R1, R2 and C166. Leave their copper and mask openings for bench rework. J1, J2, the test pads and seven Kelvin bridges are PCB features. The industrial U1 and rework alternatives are separate studies.
- The assembly stencil pair in `Assembly/Stencil-Review/` matches the two CAM paste layers. Use a single pair. Review 80 µm foil and quote a process for U2 TPS259470ARPWR. See `Checks/stencil.json`. The 12 U2 openings are 0.782 mm from the nearest other opening. Return the proposed step clearance or alternative process, paste volume, joint acceptance criteria and SPI report. Include X-ray of U1 and the bottom-terminated devices.

## Profile, copper and plating

| Item | Request |
|---|---|
| Profile | Route on the centerline of `CAM/x61_accel-Edge_Cuts.gbr`. Nominal size is 30.00 × 50.95 mm. The job file reports 30.05 × 51.00 mm including the 0.05 mm stroke. Preserve the USB-C recess and connector key. Two unplated Ø2.60 mm mounting holes are at (102.90, −72.90) and (127.10, −72.90). |
| Stack | Eight 35 µm copper layers in the design model. Dielectrics from top in µm are 99.4, 100, 120, 100, 120, 100 and 99.4. Copper and dielectric total 1.0188 mm before mask and contact finishes. Modeled mask is 15.2 µm per face outside openings. Provide actual base and finished copper, Dk, pressed thicknesses, hole-wall copper and measured contact thickness. Confirm the finished 0.90–1.10 mm card-edge target. |
| Edge | Quote selective hard gold ≥30 µin over nickel ≥120 µin on 26 contacts per face, ENIG elsewhere, green mask and white legend. Show plating leads and removal on the panel drawing. Price a 45° ±7° bevel with 0.15 ±0.05 mm run per face. At Y −120.95 mm the contact banks span X 102.15–110.40 and 111.90–127.85 mm. Preserve the 1.50 mm key and its R0.75 root. |
| Lines | Minimum routed width is 0.1016 mm on both outer and all six inner layers. Review the exact gaps and propose etch allowances. Confirm whether thinner base foil and controlled plating are needed for outer 4 mil features. Report resulting copper thickness for electrical review. |
| Impedance | Quote TDR coupons on the same panel. PCIe data and REFCLK target 100 Ω differential ±10%, USB 2.0 target 90 Ω differential ±10%. Outer signals reference In1 and In6. The 19 high-speed via centers are fixed. The via land diameter has increased from 0.400 to 0.406 mm. Include these transitions in the review. Return proposed width, spacing and impedance profiles, including the BGA and connector transitions, before changing copper. |
| J3 | Four plated shield slots, two 0.50 × 1.80 mm and two 0.50 × 2.05 mm. Confirm finished dimensions, anchor soldering outside the stencil process, inspection and shield continuity. |

## Drill review

| Check | Site or result |
|---|---|
| Through vias | 344 nominal Ø0.150 mm and 300 nominal Ø0.200 mm. Report CNC tool sizes and finished bores separately. Do not change any bore, padstack or fill selection without a marked-up exception list. |
| Capped vias | Follow `CAM/A3-via-in-pad.csv` for 186 IPC-4761 Type VII sites. Of these, 75 are Ø0.150 and 111 are Ø0.200 mm. The schedule includes 164 overlaps and 22 sites near mask openings. Quote nonconductive resin fill, planarization and copper cap on both faces. Verify recess, protrusion, voids and cap thickness. |
| Isolation | `Checks/P2E-inner.csv` covers all 644 plated vias against foreign copper on six inner layers. Minimum nominal opening to foreign copper is 252.98 µm from USB_CC2 to USB_AUX3V3 on In1. Confirm the reference for the 8-layer pre-compensation clearance. |
| Retained ring | See `Checks/RAMP-vias.csv` for per-layer diameters. The minimum nominal ring is 128 µm. At GND (112.2015, −105.20248), a 50 µm tool diameter increase and 25 µm additional radial loss leave 77.31 µm after drill coordinate rounding. At 30 µm radial loss all 644 fall below 3 mil in this model. Provide the guaranteed retained ring and section measurements for both bore sizes, including capped samples. |
| Drill web | Minimum via pair at GND (107.659, −76.159) and GND (108.235, −76.089). Nominal web is 380.24 µm. Adding 50 µm to both tool diameters leaves 330.24 µm. Reducing their relative center distance another 50 µm leaves 280.24 µm. Confirm where the 11 mil criterion applies and the guaranteed web after drilling. Nominal via-to-slot and via-to-NPTH edge distances are at least 0.51359 and 1.77514 mm respectively. See `Drawings/P2E-spacing.svg` and `Checks/Drill-screen.json`. |

The allowances above are sensitivity examples. Please identify the actual compensation, registration and etch limits of the quoted process. Include any required inspection coupons and cross-section charges.

## Assembly and electrical inspection

Review same-net etch gaps and open tips at the power returns and sense dividers. The geometric checks in `Checks/Etch.json` precede etch compensation. See `Drawings/P2E-spacing.svg` for the actual artwork.

Inspect all 381 U1 sites with 0.400 mm copper lands and 0.300 mm mask and paste openings. Report finished mask registration and paste transfer. Use `CAM/P2E.ipc` for continuity and isolation. Seven deliberate Kelvin bridges reduce 438 logical nets to 431 physical groups. The data include 1,371 surface contacts, 648 plated features and two nonplated holes. Report accessible coverage and any CAM import warnings, including the G90 header position and rounded rectangle macros. Return front and back plots showing drill alignment, mask, paste and profile before release.
