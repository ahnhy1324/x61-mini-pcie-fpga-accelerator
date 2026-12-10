# B1.2 PCIe Interface Bench carrier RFQ and assembly review

The B1 carrier is a 150 × 108 mm, nominal 1.60 mm, four-layer FR-4 board. The CAD uses a JLC04161H-3313 impedance profile with outer signal layers and two solid inner ground layers. Quote four same-panel coupon structures, the actual laminate and finished copper stack, and differential TDR data per [Outer-pair TDR plan](outer-pair-tdr.md). [JLCPCB stackup and impedance guidance](https://jlcpcb.com/impedance) · [B1 stackup and routing evidence](../bench-routing.md)

| Signal group | Artwork width / edge gap | Controlled impedance target |
|---|---:|---:|
| Mini PCIe data and both REFCLK pairs | 0.125 / 0.200 mm | 100 Ω differential, acceptance 90–110 Ω |
| CEM data and optional USB data | 0.143 / 0.150 mm | 90 Ω differential, acceptance 81–99 Ω |

The package contains 11 Gerbers, separate PTH and NPTH Excellon files, and an IPC-D-356 test netlist. Use the native artwork coordinate origin. Keep the mounting and connector locating holes non-plated. No via fill and cap is requested for B1. Report any finish, stackup or registration changes affecting the drawing, the Samtec locating pegs, the TE Mini connector, or the differential pairs.

The IPC-D-356 file includes 135 via records. Their soldermask fields follow the KiCad PCB tenting settings. Use the Gerber masks and fabrication notes for the actual openings and via process.

Preserve the two intentional 0.20 × 0.80 mm rectangular probe openings on each outer solder mask. Center pitch is 0.325 mm with a 0.125 mm nominal mask web. Use green solder mask and the specified exposed-copper finish. Review the four locations at a relative artwork-to-mask registration of ±0.05 mm per axis and report the shop's achievable registration and finished web before confirmation. Keep the windows free of stencil paste and inspect their actual width and the mask web on the first article. [Probe locations and checks](../interface-bench.md#refclk-계측)

## Assembly files

- The quotation BOM covers **43 fitted references**. The top-side SMT file contains **39 placements**, including the two Hirose FFC connectors and the TE Mini PCIe socket.
- The through-hole reference file gives the coordinates and rotations of **JC1, JP1, JP2 and JU1**. JC1 is the vertical 164-contact Samtec socket. The assembly process should account for 175 through-hole solder joints and connector locating pegs.
- The JC1 ground pins **A12, A18 and B16** connect directly to both inner ground planes to support the lane 0 and reference-clock return paths. Include these three joints when validating the through-hole soldering profile, barrel fill and wetting. [Ground return comparison and CAM evidence](../data/b1-launch-review.json)
- Eighteen bare-copper test points and six mounting holes have no purchased placement. Jumper R5 is fitted. JU1 is populated for optional USB tests, with pin 1 electrically unconnected. Check D1 and D2 polarity against the schematic and top artwork.
- The placement file uses the KiCad design origin in mm, with Y up and angles as exported by KiCad. Verify connector pin 1, LED polarity and machine rotation during the assembly review.
- U1/U2 are Nexperia 74LVC1G07GV,125. R16/R17 are Yageo RC0603FR-0710KL, and C6/C7 are Würth Elektronik 885012206095. [Resistor](https://www.digikey.com/en/products/detail/yageo/RC0603FR-0710KL/726880) · [Bypass capacitor](https://www.digikey.com/en/products/detail/w%C3%BCrth-elektronik/885012206095/5454640) Keep 3.3 Vaux present when testing CEM WAKE#. [WAKE# test points](../interface-bench.md#wake-격리와-측정)
- U3/U4 are Texas Instruments SN74LVC1G57DBVR. R18–R21 use RC0603FR-0710KL and C8/C9 use 885012206095. [TI package and pinout](https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf)
- Quote part numbers for blank KiCad fields are identified separately in the BOM and linked to their sources. JP1 and JP2 use the 5.00 mm Phoenix Contact parts 1715035 and 1715048. [Phoenix Contact terminal-block catalog](https://www.phoenixcontact.com/assets/7ced38fe-f95b-46d3-bea1-41e93f109b03/index.html)
- Quote the original TDK C2012X7R1H105K125AB for C1–C5. Newark and element14 Korea list this exact part as cut tape. State the lead time and packaging separately from PCB assembly. [Newark](https://www.newark.com/tdk/c2012x7r1h105k125ab/multilayer-ceramic-capacitor-c/dp/05X9890) · [element14 Korea](https://kr.element14.com/tdk/c2012x7r1h105k125ab/cap-1-f-50v-10-x7r-0805/dp/2346944)

The carrier BOM covers the PCB assembly. The host configuration uses a Pi 5, a separate Pi power supply, independent current-limited DUT supplies and a 16-contact PCIe cable. The ribbon supplied with the standard Raspberry Pi M.2 HAT+ SC1166 is the first cable to evaluate on JH1 and JH2. Check the actual cable length, insertion and pin continuity with the carrier unpowered before use. The baseplate, supports and fasteners are in the fixture documentation. [Official SC1166 cable contents](https://www.raspberrypi.com/products/m2-hat-plus/) · [Mechanical assembly and external parts](../bench-mechanical-design.md) · [A3 and B1 bring-up](../a3-b1-bring-up.md)

The independent CAM readback matched all 24 new land centers on each of top copper, mask and paste, plus all 320 drill objects. [CAM readback](../data/b1-reset-cam.json)

For the project and the downloadable archive, see the [B1 KiCad README](../../hardware/pcie_interface_bench/README.md) and [review ZIP](../../review/b1-cam-assembly-rfq.zip).
