# A3 C3 keyed contact edge process coupon

Quote an optional 30.00 × 15.00 mm coupon on the same panel as the eight-layer A3. The insertion edge reproduces both contact banks, the key, both shoulders and all 52 individual mask apertures. The rear body is shortened. Use the product lay-up, copper thickness, plating and masking sequence, tooling, tool approach and registration. Price the coupon, metrology, bare electrical test and sectioning separately. Retain one finished specimen and provide another for destructive sections. Show coupon and product positions on the panel drawing.

| Dimension | Finished target |
| --- | --- |
| Plated contact thickness | 0.90–1.10 mm through both plated faces |
| Contact finish | Selective hard Au ≥30 µin (0.762 µm) over Ni ≥120 µin (3.048 µm) |
| Bevel | Both faces at 45° ±7° from the board face. Target run 0.15 ±0.05 mm per face along insertion |
| Contact setback | ≤0.25 mm from the finished leading datum to the tip of the finished metal on each face |
| Key | 1.50 ±0.10 mm wide, 4.00 ±0.10 mm deep, full radius at root |
| Contact banks | 8 + 18 on each face. Individual contact width 0.60 ±0.05 mm, contact heel 2.55 ±0.05 mm from leading datum, pitch 0.80 mm |

The coupon origin is the left rear corner. CAM axes are X right and Y up in mm. At CAM Y = −15.00, the bevel spans X = 2.15–10.40 and 11.90–27.85 mm. Retain the keyed profile in the finished outline. One option is to machine a continuous 25.70 mm bevel per face on temporary stock before routing the key and shoulders. If used, show where the temporary plating connections are removed and how the key and taper are protected during final routing.

## Inspection before assembly

1. Record the process, panel location, lot and coupon identity. Use a calibrated optical or profile measurement to record the key width and depth, and the run, angle and setback on both faces at both ends of each bank. Use F.Cu pins 1, 15, 17 and 51 and B.Cu pins 2, 16, 18 and 52. Report the measurement uncertainty. Measure plated thickness in both banks. Preserve the product datum and verify burr removal at the nose, key and both shoulders.
2. Measure Au and Ni at representative contacts on both faces by calibrated XRF or an equivalent method. Report the results for both banks. Provide longitudinal sections through representative contacts in both banks showing the intersection of the flat plated land and bevel. Record any exposed base metal on the flat mating surface, detached finish or residual conductive links. At least one section per bank should show both faces.
3. Bare-board test all 52 coupon contacts for isolation to each other. Each contact is intentionally a single independent net in the enclosed IPC-D-356 file. Use the 52 locations to detect a retained temporary plating connection or metallic burr. The product uses its own IPC-D-356 test file. Record the coupon tool/program result alongside the product bare-board test.
4. Use the surviving coupon to compare insertion with a representative socket, then inspect the contact wipe and the resulting surface. Check key registration and insertion of an A3 bare board using its actual rear outline and mounting holes. The coupon reproduces the insertion edge. C1 covers BGA mask registration and C2 covers drilled/filled via sections.

## Machining model and measurement record

The nominal modeled STEP removes 0.15 mm along the insertion axis on each face at 45°. The model uses the C3 dielectric solid with the checked Gerber outline. In OpenCascade, a 25.70 mm straight pass with temporary material in the key, followed by removal of that material, produced the same final geometry as separate bank passes for the three run/angle cases. All eight contact sections retained the expected nose thickness. At the 0.20 mm / 52° corner, the modeled dielectric nose is 0.437 mm and the nearest inner copper on the product is 1.35 mm beyond the modeled cut. Use the plated thickness requirement in the table for real specimens.

Figures 2-5 and 2-6 each contain a 0.25 mm limit. Measure the metal tip setback and the laminate bevel run independently. A 0.20 mm run plus 0.05 mm of metal recession reaches the setback limit. In the worksheet enter the actual values and expanded measurement uncertainty for each point. For example, a 0.235 mm setback with 0.010 mm uncertainty clears the 0.25 mm limit, while 0.245 mm with the same uncertainty overlaps the limit. Resolve overlapping readings by improving the measurement or producing a replacement specimen. Apply the same principle to both ends of the ranges and the plating minima. Record the instrument or calibration reference, units, coverage factor and image references in the inspection report. The blank CSV is in the product RFQ. Duplicate the eight rows for each inspected product or C3 specimen and label the article type. Product X coordinates equal the C3 values plus 100.00 mm.

[Mini Card Figure 2-5](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=17) · [Mini Card Figure 2-6](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=18) · [ILAC-G8 §5.2](https://www.iasonline.org/wp-content/uploads/2025/09/ILAC_G8_09_2019.pdf#page=10)

## Files

- `KiCad/` holds the editable coupon with the A3 stack definition.
- `CAM/` contains 15 Gerbers, empty PTH and NPTH files, and the coupon IPC-D-356 file. The coupon has zero drill features, placements and paste apertures. Keep these files separate from the product.
- `Checks/C3-contact-datums.csv` lists each contact and the eight bank endpoint samples. `C3-geometry.json` records the Gerber and net checks. `Preview/` includes a two-face Gerber view and the nominal bare board STEP. The finished bevel, temporary tooling and plating process are defined in the drawing and supplier panel plan.

KiCad reports zero DRC findings and zero unconnected items. Independent Gerber readback compares both copper and mask sets to the 60 Ω A3 product geometry at the translated origin. The manufacturing process still requires the supplier's CAM review and physical measurements. To regenerate the review ZIP, run `scripts/build_a3_edge_coupon.py --output build/a3-c3/verified --kicad-cli <path>` using KiCad Python with the repository's Gerber and SVG dependencies.
