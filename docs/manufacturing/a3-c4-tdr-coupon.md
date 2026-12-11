# A3 C4 same-panel differential TDR coupon

Place the 164 × 28 mm C4 coupon on the same production panel as the A3 boards. Match the accepted A3 press stack, outer copper plating and etch, dielectric materials and mask process. Use the A3 body finish at the probe lands. Keep the gold-finger finish on the A3 product contacts as specified in the main RFQ.

| Structure | Copper and reference | Width / edge gap | Acceptance |
| --- | --- | --- | --- |
| F100 | F.Cu / In1.Cu | 0.125 / 0.200 mm | 90–110 Ω |
| F90 | F.Cu / In1.Cu | 0.143 / 0.150 mm | 81–99 Ω |
| B100 | B.Cu / In6.Cu | 0.125 / 0.200 mm | 90–110 Ω |
| B90 | B.Cu / In6.Cu | 0.143 / 0.150 mm | 81–99 Ω |

All four pairs have an identical 150 mm straight, mask-covered measurement length and remain electrically open at the far end. Probe contacts use a 2.54 × 2.54 mm square for a four-pin differential probe such as the Polar CPB274 or ACC274. The signal row is nearest the lines, with two Ø1.10 mm exposed lands. The other row has two Ø1.15 mm exposed ground lands tied to both reference planes by Ø0.45 mm plated holes. The distances describe the copper artwork. Confirm probe tip and fixture compatibility and propose launch changes if needed. [Polar square probe](https://www.polarinstruments.com/products/probes/ACC274.html) · [Polar coupon design guidance](https://www.polarinstruments.com/support/cits/AP132.html)

The eight Gerber copper layers retain the product layer order. In1 and In6 have solid reference copper along the measurement corridors. Balanced GND bands retain copper on In2–In5. Nominal coupon area coverage is about 15% on In2/In5 and 46% on In3/In4. The product has 16–17% on In2/In5 and 35% and 57% on In3/In4. The coupon has about 94% on In1/In6 and 2% on the outer faces, compared with 72% on the product reference planes and 27–32% on the product faces. These are CAD plan-view figures. Account for those differences in the stack prediction, panel balancing and etch compensation. Return the panel drawing, proposed geometry and cross sections, including finished separation from the reference plane in both the coupon and product if equivalence cannot be shown from the coupon alone. Submit any changes to the coupon or product differential geometry for approval before machining.

Take a differential TDR measurement of each structure. Select a stable interval after the launch has settled and before the open-end reflection. Use a 200 ps or faster effective step at the probe as the proposal for these 150 mm lines. If the proposed setup has a different resolution, show that the waveform provides a usable measurement zone and identify the rise time at the reference plane. Include calibration, configured reference impedance, effective step rise time, deskew, sample interval, gate bounds, uncertainty and min/mean/max of the plateau. Use `Checks/C4-TDR-results.csv` to record the measurements and supply the raw differential traces and plots. Quote the coupon and TDR on a separate line. [IPC-TM-650 2.5.5.7A, measurement resolution and zone](https://www.ipc.org/sites/default/files/test_methods_docs/2-5-5-7a.pdf#page=4)

The included KiCad, CAM, drilling, 3D model and DRC report describe nominal coupon geometry. The board-only STEP shows the outline and drilled laminate. Finished conductor, mask and plating thicknesses come from the process stack and inspection. The first-article report is filled from measurements. The complete PCIe and USB channels are verified separately on assembled product.
