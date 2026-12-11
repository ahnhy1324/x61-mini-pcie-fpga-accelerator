# Differential impedance and TDR for the A3 and B1.2 first articles

Quote the four normal, solder-mask-covered structures for each design. Fabricate them on that design's panel with the same stack, copper plating, etch and mask process as the product. Include the panel drawing and coupon positions in the CAM response. Provide the four results for each panel used for the first-article boards and identify the boards or lot covered by each report.

| Design and layer | Adjacent GND | Artwork, width / edge gap | Requested differential TDR band |
| --- | --- | --- | --- |
| A3 F.Cu | In1.Cu | 0.125 / 0.200 mm and 0.143 / 0.150 mm | 90–110 Ω and 81–99 Ω, respectively |
| A3 B.Cu | In6.Cu | 0.125 / 0.200 mm and 0.143 / 0.150 mm | 90–110 Ω and 81–99 Ω, respectively |
| B1.2 F.Cu | In1.Cu | 0.125 / 0.200 mm and 0.143 / 0.150 mm | 90–110 Ω and 81–99 Ω, respectively |
| B1.2 B.Cu | In2.Cu | 0.125 / 0.200 mm and 0.143 / 0.150 mm | 90–110 Ω and 81–99 Ω, respectively |

The 100 Ω geometry carries A3 PCIe and REFCLK, and B1.2 Mini PCIe data and both REFCLK pairs. The 90 Ω geometry carries A3 USB data and B1.2 CEM PCIe data and USB. B1.2 is an x1 bench with Gen1 as the first test rate and Gen2 a separate test at 5.0 GT/s. The carrier includes an FFC, launches, vias and a socket. Coupon acceptance covers the uniform PCB cross section. Qualify each complete channel separately.

The A3 RFQ includes `Coupon/A3-C4-tdr-coupon.zip` for the four A3 structures, with square probe contacts, a nominal panel footprint and 150 mm of uniform coated line. Use the directions inside the coupon ZIP and verify compatibility with the supplier's fixture and panel. Confirm pressed cross sections in the coupon and in the product as needed to establish equivalence.

## CAM response

1. Report pressed dielectric thickness on both sides, material family, Dk and the Dk test frequency or method, finished outer copper, and top/bottom trace widths with the actual edge gap at the laminate interface. Provide the mask thickness over the trace and between traces, and the Dk used for the mask. Include coupon and product construction differences and the measured dimensions or process limits.
2. Return the supplier's predicted impedances and proposed finished cross section for each structure. Identify proposed changes to the product's routing, mask or stack on marked-up artwork for approval. In particular, preserve the B1.2 0.20 × 0.80 mm REFCLK openings and their 0.125 mm nominal web as drawn pending review. Confirm the finished web, registration and contactable area.
3. Design coupon launches to suit the shop's calibrated equipment. State the trace length, reference plane and spacing to adjacent copper. Include enough straight uniform routing to give a stable plateau after the launch and before the far-end reflection.

## First-article report

- Supply the differential TDR traces, as plots and time/impedance data, with coupon and panel identifiers. State calibration or reference impedance, differential excitation and deskew procedure, launch removal or time gate, effective incident rise time at the reference plane, time sample interval and measurement uncertainty. Mark the fitting interval on each trace and report plateau minimum, mean and maximum over that interval, compared with the band in the table. [IPC-TM-650 2.5.5.7A](https://www.ipc.org/sites/default/files/test_methods_docs/2-5-5-7a.pdf)
- Price a separate **B1.2 diagnostic comparison** of the coated reference and an otherwise identical line bearing one pair of the product's 0.20 × 0.80 mm windows. Reproduce finish and mask web. Report the usable time resolution, and supply the comparison waveform if the equipment can resolve it. A 0.80 mm section has roughly 9 ps round-trip electrical length. If it cannot be resolved, report the resolution limit and quote dimensional inspection of the product windows. Apply the table's impedance bands to the uniform coated sections.
- Quote impedance testing, any destructive section, and the optional window diagnostic separately from bare-board continuity and assembly. On assembled prototypes the engineering team measures clock with the specified low-loading probe and verifies link speed, error counters and enumeration on each complete host/cable/socket path. [Raspberry Pi 5 PCIe FFC specification](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf)

The requested targets are based on the nominal designed geometry, the saved JLC coated cross sections and an independent 2D comparison. The first-article report supplies the as-built values. [JLC impedance calculator input guide](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator) · [PCBWay controlled impedance service](https://www.pcbway.com/pcb_prototype/Impedance_Control.html)
