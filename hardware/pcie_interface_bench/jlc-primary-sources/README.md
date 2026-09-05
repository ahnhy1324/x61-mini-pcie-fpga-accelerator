# JLCPCB public manufacturer calculations

Retrieved2026-09-05 from https://jlcpcb.com/pcb-impedance-calculator . Its delivered JavaScript defines the public HTTP endpoints and the result WebSocket; no login, account identifiers or private design files were sent. Correlation UUIDs in the records are temporary random request IDs.

`4layer.json` is the full `/api/jlcTools/impedance/selectPageImpedanceDefaultTemplate` response for4layers,1.6mm,outer1oz,inner0.5oz,rigid,usePurpose1. The chosen template is JLC04161H-3313 id6381a6960c0a46dba4daf70c97bd5dce. `coverlay.json` and `copper-width.json` record current manufacturer cross-section settings; use the outer1oz/base0.5oz rows.

The selected forward calculations are `data100_125_200.json` (99.570Ω) and `data90_143_150.json` (89.584Ω). Both have status0/resultValid1. Other successful candidate calculations remain comparison evidence. Failed inverse calculations are not selected inputs. All API linear dimensions are in mil; wrapper records state PCB dimensions in mm. `route_interface_bench.py --verify-impedance` reproduces the selected forward requests.

These numbers are manufacturer calculator estimates, not measured coupons or an accepted fabrication order. Final laminate, mask, etch, finished copper and impedance tolerances must match the approved manufacturing process.
