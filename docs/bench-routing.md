# Bench B1.2 routing decision and verification

B1.2 has **2,072 routed track segments, 135 through vias, 0 unrouted items, 0 DRC findings at all severities, and 0 schematic parity findings**. The independent report is [routing-report.json](../hardware/pcie_interface_bench/routing-report.json); its SHA-256 identifies the exact PCB. These are engineering layout checks. This is not a statement of fabricated channel or complete bench qualification.

The two Pi 5 FFC links remain separate. A powered-off cable move selects either Mini PCIe or the physical x16 / electrical x1 socket. There is no passive high-speed branch, switch, hot-plug controller or PWR_EN-controlled supply switch. PWR_EN is measured and gates PERST# in the selected DUT path. Host FFC 5 V feeds only its DET_WAKE divider. The two WAKE# buffers use independent slot-side 10 kΩ pull-ups and local bypass capacitors. The reset additions use uniform 0.20 mm traces on the outer layers. The CEM gate supply taps C_3V3 after R9, away from the Kelvin sense connections, and follows the north and east sides of the board. [WAKE# nets and probe points](interface-bench.md#wake-격리와-측정)

## Stackup and actual impedance model

The current [JLCPCB calculator](https://jlcpcb.com/pcb-impedance-calculator) supplies JLC04161H-3313: F35µm / 3313 99.4µm / In1 15.2µm / core1265µm / In2 15.2µm / 3313 99.4µm / B35µm. Both internal layers are continuous GND; there are no internal signal routes or power splits. Current API dielectric constants are prepreg4.1 and core4.42. The board remains nominal1.6mm,150×108mm. Actual supplier thickness and copper tolerances govern final fabrication.

| Circuit | PCB width / edge gap | Official calculator result | Layout target |
|---|---|---|---|
| Mini PCIe TX/RX, both 100MHz REFCLK pairs | 0.125 / 0.200mm | 99.570Ω | 100Ω |
| CEM TX/RX and optional USB D+/D− | 0.143 / 0.150mm | 89.584Ω | 90Ω |

These are forward calculations from JLC's public SI9000-backed service, with successful result flags preserved in [primary snapshots](../hardware/pcie_interface_bench/jlc-primary-sources). The coated edge-coupled microstrip model uses H1=99.4µm, Er1=4.1, plated trace T1=1.6mil, top-width reduction W2=W1−0.5mil, mask C1/C3=1mil, C2=0.6mil and mask Er=3.8. Nominal foil thickness in the stackup and the calculator's plated trace cross-section are distinct inputs. Final coupon and supplier process approval remain open.

The [Pi connector specification](https://datasheets.raspberrypi.com/pcie/pcie-connector-standard.pdf) requires a 90Ω±10% grounded FFC, opposite-side contacts and a maximum50mm cable for Gen2x1. Mini card data is routed toward its100Ω interface target; CEM90Ω is within the85Ω±15% motherboard recommendation in [Intel81341/81342, PCI Express layout table24](https://www.intel.com/content/dam/www/public/us/en/documents/guides/81341-81342-i-o-processors-design-guide.pdf). These intentional cable/launch transitions are not assumed invisible to a real channel.

The independent 2D check estimates 102.2 Ω and 92.1 Ω for the nominal coated cross sections. The 0.80 mm REFCLK windows maintain full reference-plane coverage and give about 4.3 ps of one-way delay, with a modeled reflection of −45.5 dB at 2.5 GHz before probe loading. The RFQ requests coated pairs on both faces and a separate window diagnostic. [Analysis and actual window geometry](outer-pair-impedance.md) · [Same-panel TDR plan](manufacturing/outer-pair-tdr.md)

## High-speed topology and return path

All seven differential pairs are explicit paired paths; the low-speed router never selects their topology. Every polarity is a single unbranched copper graph with two connector endpoints. P/N have identical via counts: MiniRX2 each, CEMTX and CEMREFCLK1 each, all other pairs0. No raw data/clock testpoint branches or extra transmitter coupling capacitors were added.

Pair lengths are31.38–73.19mm. Each pair passes the0.127mm intra-pair skew limit; actual geometric difference is below0.000002mm. Skew compensation consists of continuous45° trapezoids on open legs. It creates an uncoupled segment that remains part of channel SI review. See the [PCI-SIG layout slides,10–17](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/639/7851.PCIe_5F00_designGuides.pdf) for skew, reference-plane and stub guidance.

The CEM connector's ground pads B16, A18 and A12 now connect directly to both inner GND layers. Each pad previously had thermal relief that interrupted the adjacent reference beneath TX−, RX− or REFCLK+. The measured centerline gaps outside the existing launch windows each fell from about 1.046 mm to 0 mm. Both planes remain single connected regions. All signal tracks and transition vias retain their previous geometry.

The change adds roughly 8.12 mm² of ground copper per plane near JC1. Use a suitable through-hole soldering profile and check barrel fill and wetting at the three solid-plane connections. Check the assembled connector barrels and FFC in the channel measurement. Signal transition vias have GND returns within 2.13 mm. Signal transition vias are 0.55/0.30 mm. The B1.1 WAKE# revision added 0.60/0.30 mm sideband vias. The B1.2 reset revision adds 0.55/0.30 mm vias. The pad-to-via copper clearance check uses a 0.15 mm design margin. [Before and after](../review/assets/artwork/bench-launch-comparison.png) · [CAD and CAM evidence](data/b1-launch-review.json) · [Samtec vertical connector](https://www.samtec.com/products/pcie-164-02-f-d-th)

## Power and current measurement

Power tracks range from 0.5 mm at constrained connector escapes to 2.5 mm in open areas. The current PCB widens 24 isolated necks on 44 track segments, totaling 27.507 mm. A second width review tested seven additional necks. Native clearance rejected all seven. Fixed trace-width rules now enforce the two high-speed widths. The CEM 3.3 V estimate decreased from 95.97 to 93.39 mV. [Copper comparison](../review/routing.html#width-continuity). Low-speed control and Kelvin branches use0.2mm. R7–R11 are10mΩ1%1W **Vishay WSLP1206R0100FEA**, with the exact recommended land for the6–50mΩ range: pads1.65×1.93mm, inner gap1.80mm. [Vishay30122,pages1–2](https://www.vishay.com/docs/30122/wslp.pdf) specifies the value, package, rating and sensing geometry. All ten sense branches end separately at their shunt pad; a geometric check rejects shared load copper outside that pad. Current is differential TP voltage divided by0.01Ω, or10mV/A. These passive shunts do not limit current.

| Rail | Retained current profile | Estimated maximum PCB drop including return |
|---|---|---|
| Mini3.3V | 1.0A | 91.64mV |
| Mini1.5V | 0.375A | 39.88mV |
| CEM3.3V | 1.0A | 93.39mV |
| CEM12V | 0.5A | 29.22mV |
| CEM3.3Vaux | 0.075A | 12.71mV |

The conservative calculation assigns full rail current to the most resistive socket pin, uses60°C copper,30µm outer copper and a5% trace-width reduction,20µm via plating, shunt1%+75ppm/K, and a return-plane mesh on actual GND copper plus its contact pads. Two meshes0.25/0.20mm differ by less than20%; the larger plane resistance is multiplied by1.5. Each plane uses a conservative13µm copper thickness. Aggregate return current is1.375A for Mini and1.575A for CEM. Both3.3V profiles meet the100mV PCB allocation. This estimate excludes connector/contact resistance, PSU cable drop and transient response.

Set regulated3.3V inputs at the board's JP1/JP2 terminals to3.35V±1%, keeping zero-load voltage below3.465V. At the stated PCB drop allocation there is room for a separate contact/cable budget; verify voltage at the actual DUT connector pads under load. PSU cable compensation must be measured at JP, not inferred from the supply display. Confirm the selected PSU's current limit and load-step response before using a DUT. The physical x16 slot has no75W rating in this bench.

For initial Mini bench tests, limit measured R7 current to 0.50 A, including supply tolerance and the B1 power LED. The 1.0 A figure in the table is a PCB voltage-drop calculation. TE lists 0.50 A per JM1 contact. The coupled B1–A3 calculation gives a single-contact current of 0.634 A at a card input of 0.70 A when one positive contact is open and the others have unequal mating resistance. Measure slot voltage at A3 C134 and use TP8–TP9 for the R7 differential reading. [Coupled model and measurement points](card-input-operating-envelope.md#b1에-장착한-a3의-전원-여유) · [TE JM1 rating](https://www.te.com/en/product-2041262-1.html)

## Reproduction and remaining work

Use KiCad9's bundled Python. Install the local dependencies with `python -m pip install --target build/routing-deps -r hardware/pcie_interface_bench/routing-requirements.txt`. `scripts/route_interface_bench.py` regenerates hash-protected routing; `scripts/check_interface_bench.py` independently checks pad contracts, graphs, Kelvin geometry, return copper, power bounds and actual KiCad DRC. `route_interface_bench.py --verify-impedance` replays only the two public manufacturer calculations. The obsolete B0 bootstrap refuses B1. Edit the B1.2 KiCad source directly. The previous routing and schematic generation scripts document the earlier revision.

The current front/back copper previews, Gerber, drill and PCB assembly STEP share the original board hash in the [CAM report](../review/data/fabrication.json). Remaining physical work is final supplier stackup/impedance approval, connector/FFC launch qualification, actual power/thermal/inrush measurement, and the separately documented baseplate/host/card fit check. No FPGA software is included.
