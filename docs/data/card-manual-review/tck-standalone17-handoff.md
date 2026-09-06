# JTAG_TCK unused In3 branch removal

Candidate: `candidate.kicad_pcb`, SHA256 `24acc0492c31220561c6ae304a3962e188cfc2c149b41ba4f667d8823bef3bc1`.

Source: `build/card-eight-manual-serdes-terminal17/candidate.kicad_pcb`, SHA256 `49d6c6e31a70d9fa4772842311345d2a63594be01c22329471049eeba3b1aae4`.

The exact delta removes four 0.1 mm In3 segments totaling 1.955486 mm. They ran from retained TCK via `(111.775,103.525)` to the open end `(112.8,102.625)`. Positive copper and saved same-net fill intersection proves that the only retained contact is the source via. The actual TCK connections to U1.T5, U16.2 and R27.2 remain through the unchanged In2 and In5 routes. No vias, parts, pads, power tracks or other copper were changed. This delta excludes the separately accepted SERDES appendage removal already present in its source.

Native DRC: zero violations. Full audit passes all 421 nets, pad inventory, PDN, high-speed and regulator Kelvin checks. Remaining unconnected count stays 17. The removal is a clock-stub cleanup; it does not close TDI or TDO.

Reviewed actual saved-copper images:

- `build/card-eight-manual-jtag/tck-stub-before-In3.png`
- `build/card-eight-manual-jtag/tck-stub-after-In3.png`

Both matching SVGs and source-hash JSON sidecars are in the same directory. The source via and nearby RX supply remain visibly intact. See `delta.json`, `audit.json`, and `terminal-positive-contact-proof.json` for machine-readable evidence.
