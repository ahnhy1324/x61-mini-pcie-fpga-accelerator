# A3 NTC C2 via microsection coupon

Quote the 25.00 × 15.00 mm removable coupon with the 8-layer A3 NTC card. Use the same production panel, copper and dielectric stack, drill compensation, registration targets, plating, etch and body finish. At the 16 sites in `CAM/C2-Type-VII.csv`, use the product's nonconductive resin fill, planarization and copper caps on both sides. The remaining 16 bores are open plated through holes. Return the proposed panel positions, manufacturing axes, coupon count and inspection pricing.

## Isolated via sections

Four replicas in each row use the same design bore and all eight land diameters as the corresponding location on the card. The O rows use the same land geometry as the L rows and keep the holes open for plating measurements. All dimensions in the table are in millimeters. Product CAM Y increases upward.

| Row | Product CAM centers | Product net and land | Bore | F / In1 / In2 / In3 / In4 / In5 / In6 / B |
| --- | --- | --- | ---: | --- |
| L15 | (110.625, −85.800) | USB_EECLK, U11.44 | 0.150 | 0.390 / 0.386 / 0.386 / 0.386 / 0.386 / 0.378 / 0.386 / 0.390 |
| R15 | (114.188, −95.200) | JTAG_ISOLATE_N, U19.4 | 0.150 | 0.390 on all eight layers |
| L20 | (117.000, −101.200) | CORE_1V1, U1.M13 | 0.200 | 0.440 / 0.440 / 0.440 / 0.440 / 0.425 / 0.436 / 0.436 / 0.440 |
| R20 | (128.980, −94.064) | GND, C151.2 | 0.200 | 0.440 on all eight layers |
| O15 / O20 | See L15 / L20 | Open controls | 0.150 / 0.200 | See L15 / L20 |

The limiting rings occur at In5 for L15 and at In4 for L20. The Ø0.182 and Ø0.232 mm tools leave centered rings of 98.0 and 96.5 µm respectively. The product screen gives 78.0 µm at L15 and 76.5 µm at L20 after the 20 µm loss budget and CAM coordinate rounding. Return the actual annular ring, measurement reference and tolerances for the product. The isolated coupon covers section geometry, with diagonal escapes to optical and electrical probes and a Ø0.30 mm top mask opening on the capped sites. Check the actual SMT land overlap and neighboring copper in the product CAM.

## Drill-web sections

The H specimens preserve the product Excellon alignment and the V specimens rotate that axis 90°. The four copies have independent probe connections. Record the orientation relative to the product and panel axes.

| Pair | Product CAM centers in mm | Bores in mm | Lands in mm | Modeled tool-edge gap |
| --- | --- | --- | --- | ---: |
| W20 | (118.671, −82.153) and (118.953, −82.598) | 0.200 / 0.200 | 0.440 / 0.440 except In2 at 0.430 / 0.430 and In5 at 0.428 / 0.440 | 0.294829 mm |
| W15 | (121.395, −84.155) and (121.910, −84.190) | 0.150 / 0.200 | 0.390 / 0.430 | 0.309188 mm |

## Requested results

1. Section the isolated rows through the marked centerlines. Use a separate specimen for the perpendicular column cut. Section each W pair along the straight line through its two centers. Record cut offsets, specimen and panel IDs, calibrated image IDs and measurement uncertainty. Use IPC-TM-650 2.1.1 or an agreed equivalent. [Example microsection procedure](https://www.eurocircuits.com/technical-guidelines/quality/microsections/)
2. Report the actual tools, open-bore diameters, filled sites' as-plated bore or its verification method, minimum barrel copper and the near and far annular rings for all eight layers. Identify the bore edge used as the ring reference and state the acceptance limits. Include both cap interfaces, minimum cap copper and height, resin voids, cracks and separation. [PCBWay via treatment guide](https://www.pcbway.com/pcb_prototype/PCB_Via_Covering.html)
3. Report the minimum dielectric web between the drill-wall interfaces, the copper-wall minimum on each hole, and visible cracks or separation. Record the limit used and identify any proposed product CAM changes by layer and coordinate. [PCBWay process capability tables](https://www.pcbway.com/capabilities.html)

`KiCad/` is the editable coupon. `CAM/` contains 15 Gerbers, separate PTH/NPTH files and the coupon-only Type VII schedule. `Checks/` contains the independent geometric checks and measurement sheets. Duplicate a section worksheet row for each measured layer or face. `Preview/` contains the top Gerber overlay and the nominal board STEP with design bores. Use `Coupon/` and the product `CAM/` as separate panel inputs. The product has 190 filled sites (172 direct and 18 preventive), and the coupon adds 16 capped witnesses per copy. KiCad DRC and unconnected items are zero. Independent readback matches 32 plated holes and 256 copper-layer via flashes. Actual tool size, copper, registration, ring and web are shop measurements.
