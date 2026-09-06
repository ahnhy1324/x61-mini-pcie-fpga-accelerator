# JTAG_TDI closed on compact USB control source

Candidate SHA-256: `83637c3072b9880f0dbe3e90ca319af9eee13f7e54e389d0d2757c5de9b65354`.
Source compact-pair-v4 SHA-256: `a53e057fae55601df847c33af65356b9b87ae2cc92f5431f857a3732aae66033`.

`delta.json` combines only the separately reviewed central TDI v4 escape and local host JTAG_TMS shape with nine additional 0.125 mm In5 TDI segments. It includes no USB_TMS/TCK/AUX/FT edits from the source; all source copper outside this exact delta remains unchanged. No footprint or pad changes, no additional layers, autorouting or route search.

JTAG_TDI's two numbered-pad components now form one. Native DRC has zero errors, and the board's missing joins decrease from 13 to 12. Full 421-net source/partition checks preserve all existing pad groups and source contacts. DC power, ground/switching, high-speed references, Kelvin and CT checks pass. The board is still under completion and is not a fabrication release.

New TDI length is 22.858027 mm: 6.316522 mm on In3, including only 1.302670 mm at 0.1 mm in the narrow throat; the rest of In3 and all 16.541505 mm of the In5 continuation use 0.125 mm. Minimum new In5 conductor gap is 0.140551 mm. The host TMS shape retains its 0.1 mm width and minimum 0.132641 mm gap between existing vias. Its smallest inside angle is 116.955°, with no acute reversal. See `closure-metrics.json` and the full `audit.json`.

The central local power/ground tradeoffs remain explicit: the TX 0.4 mm neck is 0.531507 mm, C78's supply/return copper remains exact, and C69/C56's ground paths to the existing upper ground via are 1.618505/1.632435 mm. See the recomputed `local-pdn-metrics.json` bound to this final candidate. Broader final PDN/thermal analysis is still required by the project.

All six saved-copper before/after views were directly inspected: `../card-eight-manual-jtag/tdi-final-before-full.png`, `tdi-final-after-full.png`, `tdi-final-before-mid.png`, `tdi-final-after-mid.png`, `tdi-final-before-host.png`, and `tdi-final-after-host.png`. The middle pair shows the deliberate IO-via detour; the host pair shows the retained TDI and neighboring control via clearance. SVG and hash sidecars accompany each image.
