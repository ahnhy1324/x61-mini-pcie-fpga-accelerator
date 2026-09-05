# A3 source selection and local control placement

`scripts/place_card_sources.py` owns the 15-part U2/U30/U31/U33 groups. Each IC
is placed atomically with its bypass, ILIM resistor or PR1 divider using actual
package courtyards, pin-1 silkscreen and mask clearances. Sensitive local lead
regions are reserved before unrelated passives. The helper does not modify
the source-selection truth table or route unreviewed copper.

[TPS2553 §12.1](https://www.ti.com/lit/ds/symlink/tps2553.pdf) requires a nearby
input bypass with low-inductance connections and short RILIM traces. U2 keeps
C19/C20/R13 together; U31 keeps C131/R131 together.
[TPS2116 §§9–10](https://www.ti.com/lit/ds/symlink/tps2116.pdf) recommends close
input/output capacitors and short, wide power/ground paths. U33 keeps its two
inputs, output capacitor and PR1 divider together. R134's PR1-side pad is
1.2 mm from the IC pin; the R134/R135 sense terminal gap is 1.05 mm. These are
pad-centre distances, not routed lengths or vendor millimetre limits.

C134/C135 were changed to 2.2 µF 10 V X7R 0603 TDK
C1608X7R1A225K080AC, maximum height 0.9 mm. The capacitor report screens about
1.039 µF at 3.6 V after its stated derating assumptions. TI's typical 1 µF
input recommendation is nominal; maintaining roughly 1 µF **effective** is
the project's additional screening target, not a vendor-guaranteed minimum.
C136/C19 retain their existing values and footprints.

The complete placement trial retains all 296 parts and all 49 assigned FPGA
decouplers within 4.590 mm of their corresponding ball in XY. U22 and C150
occupy the gap between flash and JTAG pads; U6 moves 0.2 mm left to preserve
its pin-1 mark, and the actual `JTAG 1V8` silkscreen moves right by 2.5 mm.
U30/C130 and U9/C85 use available front-side corner space. These changes keep
the power, PCIe and USB anchors fixed. The source input/ground traces, ILIM
ground reference and PR1 copper still require routing and physical return-path
checks. Whole-card generation, DRC, net parity and final routing reports are
the release evidence, rather than this placement-only trial.
