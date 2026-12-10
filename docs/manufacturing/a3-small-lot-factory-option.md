
# A3 small-lot assembly option D

Quote this prototype option separately at 5, 10 and 20 boards. The parent RFQ contains the shared eight-layer CAM, IPC-D-356, drawing and inspection requirements. Use the BOM and placement CSV in this folder together for the option. The placement coordinates and 425 electrical nets were verified against the standard 60 Ω first-article files. The included 17-sheet schematic shows the exact fitted values for this option.

| References | Quote MPN | Requirement |
| --- | --- | --- |
| U1 | LFE5UM-25F-7BG381I | Same 381-ball, 17 mm, 0.8 mm-pitch LFE5UM-25 package. Record speed and temperature grades, lot code and dry-pack condition. |
| R9 | ERA-2ARB8661X | 8.66 kΩ, ±0.10%, ±10 ppm/°C, 0402. |
| R104, R110 | TNPW04022K70BYEP | 2.70 kΩ, ±0.10%, ±10 ppm/°C, 0402. |
| R105, R111 | TNPW04022K40BYEP | 2.40 kΩ, ±0.10%, ±10 ppm/°C, 0402. |
| FB3, FB4, FB5 | MPZ1608Y600BTD25 | 60 Ω bead specification per the parent RFQ. |

Use the two divider values as complete pairs for SERDES and TX. Record traceability, minimum quantity, cut-tape handling and attrition separately. Preserve the fitted C25. Inspect both divider pairs for solder fillets and alignment after both reflows. Obtain written approval before assembly.

Engineering acceptance requires a slow undervoltage sweep at NT3 and NT6 with local ground, the 1.1 V load-application and release captures at C12, C80/C161 and C81, and TP37/TP5/TP1 for resets. Record the voltage at which CORE_GROUP_OK asserts and the subsequent release timing during power-up, fault recovery and X61 restart. Use the 60 Ω [trip and restart procedure](../a3-rail-first-article.md#tx-trip-and-restart-with-input-power-held-on) and [steady recovery calculation](../Checks/A3-TX-recovery.json) in the parent package. Treat the aged component calculations as sensitivities. Approve the −7 FPGA speed grade for the intended timing and verify PCIe Gen1 x1 on the bench and X61 before authorizing additional boards.

[U1 package and speed grade](https://www.latticesemi.com/api/document/download?id=50461) · [Panasonic ERA-A](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/AOA0000C307.pdf) · [Vishay TNPW e3](https://www.vishay.com/docs/28758/tnpw_e3.pdf)
