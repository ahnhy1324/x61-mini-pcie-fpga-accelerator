# A3 C2 panel microsection coupon

Quote this removable 25.00 × 15.00 mm coupon on the same production panel as the 8-layer low-profile A3. Use the product foil, laminate, etch and drill registration targets, drill compensation, electroless and electrolytic copper processes, and body finish. Use the same resin, planarization and both-face copper caps as the product for the 16 sites in `CAM/C2-Type-VII.csv`. Leave the eight P15/P20 bores and eight W15/W20 bores open. Provide the panel drawing, coupon orientation and panel position before processing.

## Six rows of process samples

Each row contains four holes on 2.00 mm centers with a separate continuity connection on B.Cu. Each hole also has a short diagonal escape to its own exposed top-side probe pad for continuity measurements. Every hole and land combination below occurs in the current A3. The 0.30 mm front mask aperture on the capped sites provides access for optical comparison.

| Row | Design finished bore (mm) | Outer flash (mm) | Inner flash (mm) | Treatment |
| --- | ---: | ---: | ---: | --- |
| P15 | 0.150 | 0.350 | 0.350 | Open PTH |
| P20 | 0.200 | 0.400 | 0.400 | Open PTH |
| C15 | 0.150 | 0.350 | 0.350 | Nonconductive resin, planarize, cap both faces |
| C20 | 0.200 | 0.400 | 0.400 | Nonconductive resin, planarize, cap both faces |
| M15 | 0.150 | 0.350 | 0.386 | Nonconductive resin, planarize, cap both faces |
| M20 | 0.200 | 0.400 | 0.436 | Nonconductive resin, planarize, cap both faces |

C2 represents specific hole and land geometries. Use the product CAM review and C1 mask registration coupon to check nearby copper, layer-specific enlargement and SMT land shape. The six rows have isolated inner annuli and 2 mm pitch for section access. Use product artwork and first articles to qualify electrical connectivity, plated edges and BGA assembly. [C1 mask registration](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-c1-mask-coupon.md)

## Closely spaced hole pairs

W20 reproduces the limiting A3 pair across both bore classes. W15 reproduces the limiting pair involving a Ø0.150 mm bore. H preserves the product Excellon axis and V rotates it by 90° in the coupon. Use the panel drawing to record the orientation of the coupon relative to the product and manufacturing axes. Each pair has open bores, the product's circular land diameters on all eight layers, continuity through a B.Cu branch and two F.Cu probes. The product's surrounding copper is covered by the separate A3 CAM review.

| Pairs | Product CAM hole centers in mm | Design bores in mm | Lands in mm | Illustrative compensated edge gap |
| --- | --- | --- | --- | ---: |
| W20-H and W20-V | (105.190, −78.975), (105.706, −78.835) | 0.200, 0.200 | 0.400, 0.400 | 0.294655 mm |
| W15-H and W15-V | (121.395, −84.155), (121.910, −84.190) | 0.150, 0.200 | 0.390, 0.400 | 0.301188 mm |

The values subtract the radii of illustrative Ø0.190/0.240 mm tools from the distance between centers. They describe the nominal pre-plating tool-edge geometry. W20 has 0.015255 mm of nominal margin against the PCBWay comparison value of 11 mil. The fabricator should confirm its actual tool size and positioning tolerance, applicable criterion and measurement definition. [PCBWay detailed capabilities](https://www.pcbway.com/capabilities.html)

## Sections and results to return

1. Make a set of sections through the centerlines of the six rows. On a second coupon, take a perpendicular section along one center column to compare registration in the other panel direction. Maintain row identity and use calibrated images. Use IPC-TM-650 2.1.1 or the proposed equivalent method. Target the cut plane within 10% of the tool diameter from the hole center. State the center-finding method and how image uncertainty is accounted for. [IPC test coupon guidance](https://www.ipc.org/media/6729/download) · [Example microsection procedure](https://www.eurocircuits.com/technical-guidelines/quality/microsections/)
2. Report the compensated tool diameter and the finished bore at the P rows. For the filled rows, report the specified as-plated bore before fill and how it was established. Give the minimum actual wall copper after processing and both sides of the minimum remaining ring on each copper layer. State the ring reference edge, the acceptance limits and any exceptions. The request for quotation uses 20 µm minimum wall copper as the PCBWay Advanced comparison. The board electrical model uses 16 µm as an analysis floor. [PCBWay Advanced quality comparison](https://www.pcbway.com/oem/quality-control.html)
3. For C and M, include images covering both cap-to-land interfaces, barrel wall and resin. Report cap copper thickness, planarity, visible voids, separation and any cracks. Record the cap thickness and surface height using the proposed process tolerances. The CAD hole shown in the STEP is the design bore for section identification. [PCBWay via treatment guide](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)
4. At the illustrative compensated diameters Ø0.190/0.240 mm, both narrow land classes have a centered pre-plating ring of 80 µm. A 3 mil minimum is 76.2 µm. The nominal 3.8 µm difference excludes registration error and etch loss. The reinforced inner lands have 98 µm centered ring and 21.8 µm over the same minimum. Return actual measurements and the product CAM locations covered by your proposed acceptance. [PCBWay Advanced capability table](https://www.pcbway.com/advanced-pcb-capabilities.html)
5. Section each W pair along the straight line through both listed centers. Keep each H/V sample identifiable after sectioning. Quote the coupon copies needed for all four pair cuts and the isolated row sections. Measure the smallest remaining dielectric width between the two barrel interfaces and the copper-wall minima. Identify the cut offsets for both bores, calibrated image IDs and measurement uncertainty. Report the web acceptance limit used, cracks or separation, and any exceptions. Record results in `Checks/C2-paired-web-measurement.csv` and attach images and layer measurements for traceability.

## Files

- `KiCad/` contains the editable mechanical process coupon. It contains no component placements.
- `CAM/` contains 15 Gerbers, paired Excellon files and the C2-only fill coordinate list. Keep these separate from the product CAM and its 168 filled sites. The top-left standalone origin is (0, 0), X right. CAM Y is up and KiCad Y is down.
- `Checks/C2-section-datums.csv` gives the section centerline coordinates and target geometry. `C2-paired-web-measurement.csv` gives the nominal sample coordinates and space for the shop measurements. `C2-geometry.json` records the independent Gerber/Excellon comparison and the corresponding product locations. `Preview/` contains the Gerber section map, KiCad board top and nominal STEP.

## Design verification

The editable coupon is in `hardware/a3_c2_via_coupon`. KiCad reports zero DRC findings and zero unconnected items. Gerber and Excellon readback matches all 32 drill positions and 256 copper-layer via locations. The nominal STEP body is 25.00 × 15.00 × 0.9488 mm and represents the insulating lay-up. The KiCad stack includes the specified metal and mask layers. Use the product stack-up drawing and the measured panel thickness for fabrication acceptance.

To regenerate the verified package from the repository root, run `scripts/build_a3_via_coupon.py --output build/a3-c2/verified --kicad-cli <path>` with KiCad Python, Gerbonara and resvg-py. The build verifies the six test configurations against the main PCB and via-in-pad list, and checks the closest pairs against the product Excellon and drill envelope analysis.
