# A3 60 Ω first-article stencil and print inspection

Cut the two stencil faces from `CAM/x61_accel-F_Paste.gbr` and `CAM/x61_accel-B_Paste.gbr` in the first-article RFQ. Use the fitted BOM and CPL for the assembly. R1 and R2 each had two flashes in the raw KiCad top paste plot. The RFQ stencil clears those four apertures. C166 already has no aperture. Keep the copper lands available for manual engineering rework. Both paste layers retain the production coordinates and are registered to the same outline and solder mask.

| Foil thickness | Top minimum area ratio | Bottom minimum area ratio | Apertures below 0.66, top / bottom |
| --- | ---: | ---: | ---: |
| **0.080 mm** | **0.760** | **0.792** | **0 / 0** |
| 0.090 mm | 0.676 | 0.704 | 0 / 0 |
| 0.100 mm | 0.608 | 0.634 | 4 / 9 |
| 0.120 mm | 0.507 | 0.528 | 385 / 10 |

Area ratio is opening area divided by foil thickness times opening perimeter. The audit uses the manufactured aperture shapes in the Gerber, including round corners and the four chamfered U13 terminal openings. U2 uses four intentional overlapping shape pairs, which form four connected stencil openings in addition to its eight other openings. The final artwork has 581 physical openings for 71 top-side placements and 644 openings for 202 bottom-side placements. The smallest measured foil webs are 0.130 mm at top U14 and 0.140 mm at bottom U43. Return available foil and web tolerances with the proposed stencil. [Indium stencil design guide](https://www.indium.com/wp-content/uploads/2025/03/Powder-Choice-and-Stencil-Design-Guidelines-APPNOTE-97742-R4-1.pdf#page=2) · [PCBWay standard stencils](https://www.pcbway.com/pcb_prototype/SMT_stencil_and_Laser_Stencil.html) · [PCBWay step stencils](https://www.pcbway.com/blog/13/Get_to_know_the_Multi_level__Step_Stencil.html)

Please quote **0.080 mm on each face** for the initial print trial. Include carrier-panel support, fiducial strategy, print alignment and double-sided reflow order. The published U2 reference stencil is 0.100 mm. U2's merged openings give 222.2 nL nominal on the 0.080 mm foil and 277.7 nL on 0.100 mm. The closest neighboring opening, R119, is 0.782 mm from U2. A conventional step with a 0.020 mm height difference screens at 0.72 mm clearance on the thin side plus 0.65 mm on the thick side. The local space is too small for that arrangement. If U2 needs more deposit, return an alternative print process and the proposed SPI targets for review. [TI U2 stencil](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=74) · [Step stencil keepout guidance](https://www.ipc.org/system/files/technical_resource/E5%26S27_02.pdf#page=20) · [Thick-side clearance guidance](https://iconnect007.com/index.php/article/43826/stencil-controls/43829?skin=smt)

| Site | First-article print and assembly check |
| --- | --- |
| U1 FPGA | All 381 Ø0.300 mm openings, area ratio 0.938 at 0.080 mm and nominal cavity 5.65 nL each. Record SPI for area, height, volume and offset. Inspect alignment, opens/bridges and joints above capped vias by X-ray. |
| U13 top | Four terminal cavities are 5.42 nL each and the exposed-pad cavity is 15.33 nL at 0.080 mm. Save SPI for the four terminals and center pad and inspect the hidden joints. |
| U44 bottom, C79 and C161 | Small U44 terminal cavities are 4.49 nL each. Each C79/C161 cavity is 4.83 nL. Check both deposits on each capacitor for imbalance and inspect for tilt or tombstoning after reflow. |
| U2 bottom | Inspect all 12 physical openings and confirm the corner and power-pad joints after reflow. Use the actual merged outlines when generating SPI targets. |
| USB-C J3 | The stencil prints 18 rectangular signal/mechanical SMT lands, 21.60 nL per opening at 0.080 mm. The four plated shield slots have no paste openings and the nearest top opening is 0.750 mm away. Quote the shield tab soldering operation separately and verify slot wetting and shield continuity on the first article. |

Nominal cavity volumes are geometric. Return the actual paste alloy and powder grade, SPI volumes and process limits for the printed sites, the thermal profile on both faces, and representative joint images. The TI examples for the U13 DQN and U44 DRY packages cover 0.075–0.100 mm foil. Compare the proposed stencil and paste transfer with those examples. [TI U13 DQN stencil](https://www.ti.com/lit/ds/symlink/tps7a20.pdf#page=62) · [TI U44 DRY stencil](https://www.ti.com/lit/ds/symlink/tps3898.pdf#page=34) · [Hirose CX90M-16P](https://www.hirose.com/en/product/p/CL0480-0513-0-00)

The drill audit matched all 168 resin-filled and copper-capped positions to the Excellon centers within the coordinate precision. Paste intersects 65 of those bores on the top and 113 on the bottom, counting each side separately. There is no intersection of paste plus an open solder-mask window with an unfilled plated round bore. Keep the Type VII treatment in the RFQ fill list and confirm cap planarity before printing. [PCBWay via treatment](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html) · [Stencil overview](../../review/assets/manufacturing/a3-stencil-screen.svg) · [Gerber geometry audit](../data/a3-stencil-audit.json)
