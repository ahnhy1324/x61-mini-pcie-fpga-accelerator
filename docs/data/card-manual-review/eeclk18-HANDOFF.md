# EECLK closure and manual shape review — integrated 18-join checkpoint

Candidate: `candidate.kicad_pcb`  
SHA-256: `c7a7435db57012c31085aff5ddb3a3d47e3ea23fcaa7c389c8b09885bbf77c8b`  
Source: `build/card-completion-eight-manual-led-pg-shape19/candidate.kicad_pcb`  
Source SHA-256: `4cf2c4470935d621a04ca8fc475d054bfa7d40ef5706d7f96d0e88a613a52dd5`

The candidate retains the latest TP1/R20 metadata, placement and LED_PG In2 cleanup. The frozen source is unchanged. Only explicitly reviewed copper was replaced; no router, path search, additional layer or automatic placement was used.

## Verification

`audit.json` binds all results to the candidate above: 8 copper layers; native DRC 0 errors; 18 unconnected joins; 5737 tracks; 658 vias. All 421 numbered-pad net partitions and retained source pads have no regression. All 21 DC source graphs, switching branches and protected controls pass; CORE 51/51, IO 88/88 and GND 340/340 pads remain connected. HS graphs and reference returns, USB graph, regulator Kelvin attachments, local sense, monitor pickups and reset CT checks pass. Complete non-copper tokens are unchanged against source4cf, including footprint, pad, model, field, drawing and zone-definition tokens.

`exact-delta.json` contains 54 exact removed UUID/keys and 151 exact added UUID/keys; no existing UUID changes in place, footprint/pad changes or zone-definition changes. Use this delta only after preflighting all retired UUID/keys on the desired source. The root merge helper has already rebased and fully audited this candidate against4cf.

## Reviewed changes

- EECLK connects U14.4 to the existing U11/R50 group through a manually drawn .125 mm corridor, completing 3/3 pads. The V9 ALL bridge and GND via move free its crossing while retaining all earlier pad partitions.
- PG_BUF now uses four straight/45° .125 mm segments. The former seven-segment non-45° bend and microjog beside the EECLK via are gone. ALL's two lower right-angle corners have .15 mm chamfers.
- Three explicitly inspected select/AUX terminal tails were removed or trimmed: 1.577023 mm of redundant centerline. Their complete pad partitions remain identical.
- During integration, a functional SPI_IO0/SPI_CS_N crossing was found. A separately verified five-segment EEDO In2 terminal tail, 7.367807 mm long, was retired. SPI_IO0 now follows the freed corridor at .125 mm in eleven straight/45° segments, 12.464823 mm, to its existing via at (116,110.55). The affected CS section was redrafted in three straight/45° .125 mm segments, 4.273354 mm. No integration-stage via was added or moved.
- ALL's In3 corridor moves .20 mm right around the later EEDO via at (104.7,103.575), retaining .125 mm width and the same 3.384619 mm total length for the local replacement.

## C53 and GND evidence

`handoff-verification.json` independently compares actual saved polygons and actual source/candidate copper. C53 retains its complete original connected CORE polygon except a 0.000000228 mm² fill-rounding difference. Connected area changes from 18.487507 to 40.698567 mm²; its via's positive contact remains 0.094238 mm². It does not depend on the previously rejected narrow isolated-plane neck.

The GND via at (107.8,98.399999) is replaced by a .4/.2 mm GND via at U1.J2 (108.2,98.8), requiring the existing filled/capped via-in-pad process. C140's ground lead changes from 1.704229 mm at .125 mm minimum width to 2.008381 mm at .15 mm; its simple conductor L/W resistance screen improves from 11.093615 to 10.894565 mΩ. C58's .15 mm lead shortens from .773693 to .436985 mm. These exact source/candidate objects were checked independently against the ground metrics; plane/barrel impedance and final PDN remain separate work.

## Native visual review

`images/legend.json` binds native conductor/fill renders to source4cf and the candidate. Before/after files use these prefixes:

- `integration-spi-left`, `integration-spi-right`: IO0 blue, CS gold, EEDO cyan; local crossing repair and removed tail.
- `integration-all`: .125 mm ALL detour around the EEDO via.
- `pg-corridor`, `all-inner`, `select-aux`: the specific V7/V9 review corrections.
- `clock-north`, `clock-south`, `all-corridor`, `done-inner`, `ground-front`, `ground-back`, `c53-core`: remaining modified corridors and actual power/ground fills.

The standalone V9 source65bf proof remains historical; this integrated18 candidate supersedes it for adoption. The old source77a held merge with three errors and the topology/clearance diagnosis builds must not be adopted. Eighteen joins, whole-board legacy shape/stub cleanup and same-final-SHA PDN/thermal/manufacturing verification remain; this is not a fabrication release.
