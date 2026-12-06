# A3 eight-layer Mini PCI Express accelerator CAM review and quotation

Please quote 5, 10 and 20 bare boards with lead time, setup charges and shipping to the Republic of Korea. The source manifest identifies the exact routed board and verifies the files by SHA-256. This request is for engineering review and pricing.

| Item | Requested fabrication |
| --- | --- |
| Outline | 30.00 × 50.95 mm. Use Edge.Cuts with the key slot, mounting holes and USB-C cutout. Provide a panel drawing before routing or beveling. |
| Stack | Use the enclosed eight-layer schedule. L2 and L7 carry the main ground pours. L2 also carries one 0.125 mm low-speed monitor trace. Use symmetric FR-4, nominal 35 µm finished copper per layer, and an inner copper minimum of 24.9 µm. Return the pressed dielectric thickness and Dk, copper and hole-wall plating minima, and tolerances. |
| Contacts | Finished contact thickness 0.90–1.10 mm including plating. Selective electroplated hard gold ≥30 µin over nickel ≥120 µin, 26 contacts per side. ENIG elsewhere, green solder mask and white legend. |
| Bevel | 45° ±7° on both sides of the two mating spans only. Absolute CAM coordinates are Y=−120.95 mm and X=102.15–110.40 / 111.90–127.85 mm. Preserve the key slot and the 0.25 mm maximum setback shown in the Mini Card drawing. Return a plated section and dimensional report. |
| Drills | 513 through vias of 0.40/0.20 mm and 138 of 0.35/0.15 mm, four plated USB-C shield slots and two NPTH mounting holes. Return drill tool sizes, hole and registration tolerances and minimum residual annular ring. |
| Filled and capped vias | The CSV lists 166 through vias whose drills intersect an SMD land, 40 of them Ø0.15 mm. Use nonconductive resin, planarization and copper caps (IPC-4761 Type VII). Include the U43.15 site at CAM X=123.101 mm, Y=−99.232 mm. Review mask and registration around nearby lands and return the approved list with representative microsections. |
| Impedance | PCIe and REFCLK 100 Ω ±10% differential, CAD trace width/gap 0.125/0.200 mm. USB 2.0 90 Ω ±10%, width/gap 0.143/0.150 mm. F.Cu references In1.Cu and B.Cu references In6.Cu. Provide the geometry, tolerance and coupon results. Confirm changes to artwork widths, spacing or reference-plane geometry before proceeding. |
| Bare-board test | Compare artwork to the enclosed IPC-D-356 file and electrically test for continuity and shorts. Provide reports for impedance, finger thickness, bevel and representative via sections. |

Gerber, Excellon and the drill CSV use the KiCad absolute origin. CAM coordinates are X right and Y up. The CSV also lists KiCad coordinates with Y down. Please quote any assembly, stencil and test-fixture charges separately and report all geometry or process departures before fabrication.

[Mini Card electromechanical drawing, Figure 2-6](https://heap.ovh/files/mPCIe-electromechanical.pdf#page=18) · [PCBWay via filling and capping process](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)
