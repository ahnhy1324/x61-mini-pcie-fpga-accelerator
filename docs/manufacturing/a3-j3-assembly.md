# A3 J3 USB-C shell attachment

J3 is a Hirose CX90M-16P. Hirose recommends a 0.80 mm PCB and warns that a thicker PCB can require more solder at the four through-reflow posts. The A3 Mini Card contact edge requires 0.90–1.10 mm finished thickness through the plated contacts. Use the finished J3 section from the proposed stack when selecting the solder process. [Hirose product specification](https://www.hirose.com/product/p/CL0480-0513-0-00) · [Hirose design guide, sections 4.1–4.4](https://www.hirose.com/en/product/p/CL0480-0513-0-00/documents?path=/api/v1/products/CL0480-0513-0-00/documents/items/f514fd1d-ef00-4cf4-8bea-9bc7a4ec3a87/content?lang%3DEN#page=10)

| Anchor | CAM X, Y (mm) | Nominal finished slot (mm) | Copper land on each face (mm) |
| --- | --- | --- | --- |
| LF | 109.60, −72.62 | 0.50 × 1.80 | 1.05 × 2.40 |
| RF | 120.40, −72.62 | 0.50 × 1.80 | 1.05 × 2.40 |
| LR | 109.60, −75.85 | 0.50 × 2.05 | 1.00 × 2.55 |
| RR | 120.40, −75.85 | 0.50 × 2.05 | 1.00 × 2.55 |

The dimension table is in the top-side Gerber coordinate system. The cutout is 9.35 mm wide and 5.72 mm deep from the connector-side edge, with R0.25 roots. The bore-to-cutout-wall distance is 0.475 mm nominal. The four plated slots, both outer copper plots, the cutout and the fitted Hirose STEP were compared. The closest edge of the nominal tab projection is 0.105 mm inside the slot. Post tips sit 0.564–0.614 mm above the lower dielectric surface in the STEP section. These clearances are nominal. Ask the board shop for actual plated-slot width, length and positional tolerances, including tool compensation. Check the tight combination against a connector from the intended lot before assembly. [CAM and STEP overlay](../../review/assets/manufacturing/a3-j3-slot-process.svg) · [Dimension data](../data/a3-j3-slot-process.json)

## Quotation and first-article inspection

1. Quote the four shell joints as a separate operation. The supplied 0.080 mm stencil candidate prints the 18 SMT lands. Minimum spacing from a top paste opening to a plated slot is 0.750 mm and the slots receive zero printed paste. Propose a metered deposit or another controlled way to deliver solder into the plated openings and reach the posts. Return the proposed deposit location, amount, alloy or paste and sequence. Demonstrate seating on the board and clearance to the SMT row before changing the stencil.
2. Before soldering, measure the plated slots and notch and seat a connector without added force or rocking. Use the four anchor IDs in the measurement CSV. After soldering, check the hidden SMT row for bridges or opens, inspect seating and tilt, and verify shield-to-GND continuity. The four anchors share GND, so continuity alone cannot verify each joint.
3. On a sacrificial first article, establish the actual wetting to both the post and plated barrel. Include images of all four anchors and section a front and a rear anchor where visual access cannot establish wetting. A visible solder cap at the board underside can coexist with an unwetted recessed tab. Capture a thermal profile at the connector and check the process against Hirose's reflow limits before proceeding to the rest of the lot.
4. With the card removed from the X61, run the external USB-C functional test in both plug orientations after several insertion and removal cycles. Record fixture support and inspect the shell joints for movement or cracks. [External USB first-article test](a3-usb-first-article.md)
