# A3 Mini PCI Express accelerator — bare-board CAM review and RFQ

Please quote 5, 10 and 20 finished bare PCBs and provide lead time and any one-time charges. This package identifies the exact A3 PCB used for the request. Manufacturing release requires agreement on the stack, finger machining and via process.

| Item | Requested build |
| --- | --- |
| Outline | 30.00 × 50.95 mm. Use the supplied Edge.Cuts Gerber. Preserve the key slot, mounting holes and USB-C cutout. Return a panel drawing before routing or beveling. |
| Layer order | L1 F.Cu, L2 In1.Cu GND, L3 In2.Cu, L4 In3.Cu CORE, L5 In4.Cu IO, L6 In5.Cu, L7 In6.Cu GND, L8 B.Cu. Refer to the section drawing and stackup schedule. |
| Stack | Symmetric 8-layer FR-4. Nominal finished copper 35 µm per layer, inner copper minimum 24.9 µm. Return material and resin content, pressed dielectrics, design Dk, minimum finished copper and hole wall plating, plating buildup, and tolerances. |
| Contact thickness | 0.90–1.10 mm across the exposed tabs, including all copper, nickel and gold on both faces. Record measurements at the contact edge. |
| Contact finish | Selective electroplated hard Au ≥30 µin over Ni ≥120 µin, 26 contacts per face. ENIG on other solderable pads. Green mask, white legend. Keep mask and legend clear of the contact bands. |
| Bevel | 45° ±7°, both faces, on the two mating spans only. In Gerber coordinates these are Y=−120.95 mm, X=102.15–110.40 mm and X=111.90–127.85 mm. Keep the key slot intact. Return an edge section showing plating, bevel depth and flat land. Figure 2-6 limits setback to 0.25 mm. Remove cutting burrs and plating tie bar remnants from finished cards. |
| Holes | 515 vias with 0.40 mm pad / 0.20 mm CAD hole and 130 with 0.35 / 0.15 mm. Return drill tool sizes, finished hole and registration tolerances, and minimum residual annular ring. The PTH data includes four USB-C shield slots. Two mounting holes are NPTH. |
| Via-in-pad | The CSV identifies 167 distinct through vias whose holes intersect outer SMT lands, including 41 with 0.15 mm CAD holes. Quote nonconductive resin fill, planarization and copper caps, IPC-4761 Type VII. Verify any additionally exposed vias against the soldermask and stencil. Return the approved list and representative microsections. |
| Impedance | PCIe data and REFCLK 100 Ω ±10% differential, CAD 0.125 mm trace / 0.200 mm edge gap. USB 2.0 90 Ω ±10% differential, CAD 0.143 / 0.150 mm. F.Cu references In1.Cu and B.Cu references In6.Cu. Return front and back field-solver geometry and impedance coupon results. Ask before changing artwork widths or gaps. |
| Inspection | Compare netlist with artwork, electrically test the bare boards and report continuity and shorts. Supply measurements for finger thickness, bevel and controlled impedance and the two via sizes in microsection. |

Please list any departures from the requested geometry, copper minima, contact specification or via process in the quote and provide a proposed CAM revision for review. Quote shipping to the Republic of Korea separately.

The Gerber and Excellon files use KiCad absolute origin. Gerber/Excellon use X right, Y up. The via CSV includes these CAM coordinates as well as KiCad coordinates (X right, Y down). Assembly and stencil pricing may be quoted separately.

[PCI Express Mini Card Electromechanical Specification Revision 1.2, Figure 2-6](https://heap.ovh/files/mPCIe-electromechanical.pdf#page=18)

[PCBWay via filling and copper caps](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)
