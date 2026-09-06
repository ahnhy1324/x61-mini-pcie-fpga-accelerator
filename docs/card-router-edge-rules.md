# Freerouting 2.4.1: explicit board-edge rule experiment

The boundary shape is unchanged. `edge_rules.py` supplements a KiCad micrometre DSN **after** the existing typed via-clearance helper. No live PCB or project script was changed.

## Verified syntax

```scheme
(structure
  (boundary (path pcb 0 ...original coordinates...)
    (clearance_class EDGE))
  ...original rules...
  (rule (clearance 125 (type wire_EDGE))))
(network
  ...original net classes and class_class pairs...
  (class EDGE (rule (width 150) (clearance 125)))
  (class_class (classes POWER EDGE)
    (rule (clearance 501 (type wire_wire))
          (clearance 551 (type via_wire)))))
```

Repeat the final class_class scope for each actual net class. Use 501um for all trace-to-edge entries; via-to-edge is 501um plus `max(0, class_max_trace_width/2 - 200um)`. POWER needs 551um because its 500um trace end cap extends 50um beyond the reviewed 400um via. Other current card classes use 501um. The 1um increment is a rounding margin, not an outline inset.

`EDGE` is a reserved, net-free net class whose trace-clearance class shares the actual boundary's named matrix entry. The structure-level rule creates the EDGE clearance class before board construction. The class_class rules are applied after all real per-item classes exist. Pads and areas retain their existing rules; fixed connector pads are not removed or resized. Native KiCad still checks their .5mm requirement or J3 .2mm exception. This helper does not encode all local KiCad DRU exceptions.

Do **not** put `(type wire_EDGE)` inside each ordinary net class: Network.addClearanceRule prefixes non-wire item names (e.g. POWER-EDGE), which is not the board boundary. Do not pre-create `POWER-via` globally either: getClearanceClass returns existing entries before setting item-class defaults. The dummy class and class_class approach avoids both hazards.

## Executed proof

- `fixed-baseline.dsn` and `fixed-edge.dsn` contain exactly the same three fixed 400um vias at x=.5mm and three fixed 150um traces at x=.5mm. Each belongs respectively to kicad_default, POWER, or USB2_90R. Two copper layers, no pins, no unrouted connection.
- Baseline: 0 unrouted, 0 Freerouting violations. EDGE: 0 unrouted, **9 violations**: three traces plus the three through-vias on both copper layers. This is the expected detection of .3/.425mm copper-to-boundary gaps below .501mm. `results.json` stores fixture hashes; logs and SES are retained.
- The obstacle autorouting examples (`route-*` and `rect-*`) did not complete their one connection due to FoundConnectionInserter failures. They do not establish successful route creation and must not be presented as such.
- The actual `build/card-probe-387/prerouted.dsn` was transformed into `card-edge.dsn`. `card-edge-proof.json` verifies placement, library, and wiring byte-equivalent text and all boundary geometry tokens unchanged. Only clearance metadata was added. Source DSN SHA256 e890907e00ee84ed474d1115e2d52d2c15386a546ef41bc34f5e978502ac7a34; output 744a32cde29682907a0ce1f9078ab745f0cb86be38049fcf8e4880b511fec158.
- A real-card parser smoke attempt used `--ignore-classes` for all exported classes, but this did not suppress routing in the observed 2.4.1 run. It was stopped after roughly two minutes to keep this task bounded; `card-edge-parse.log` is diagnostic only, no completed output or native DRC claim. A normal root-controlled routing pass and SES/native DRC remain required to establish elimination of the six observed edge errors.

## Actual card check, 2026-09-06

The normal four-pass job completed with a verified DSN/start-PCB/JAR/invocation/SES receipt. The saved, refilled and reloaded candidate is SHA-256 `5160a9d390733115536793cdc4d728605bc59b2195d1fd50a9dc31cdb4446ff5`: 1,280 tracks, 308 vias and **216 unconnected items**. Native KiCad DRC found **zero copper-edge errors and zero other geometry errors**, with eight dangling-via warnings. All 1,104 original copper objects and original pads were retained exactly. The current job uses the newer 98f preroute, so comparison with the older six-error candidate is not a one-variable A/B experiment. This remains a partial routing candidate, not fabrication approval. [Recorded result](data/card-routing-20260906.json).

## Why it reaches routing geometry

Official v2.4.1 source:
- [Structure.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Structure.java): readBoundaryScope reads clearance_class; createBoard passes that name; setClearanceRule assigns named matrix rows.
- [ReadScopeParameter.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/ReadScopeParameter.java): MinimalBoardManager resolves the named matrix number before constructing RoutingBoard.
- [Network.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/io/specctra/parser/Network.java): insertClassPairs/getClearanceClass maps wire to the net class's trace entry and via to its per-item entry; writes both symmetric matrix directions.
- [BoardOutline.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/board/model/structure/BoardOutline.java): SYSTEM_FIXED item on all layers, obstacle to routed wires/vias, clearanceClassIndex retained. Its internal line half-width is 100 board units (10um with these DSN units/resolution). The experiment does not subtract that conservative allowance.
- [BasicBoard.java](https://github.com/freerouting/freerouting/blob/v2.4.1/src/main/java/app/freerouting/board/facade/BasicBoard.java): insertion/shape checks call the clearance-aware search tree; boundary is an actual board item, not merely renderer decoration.

Source downloads and SHA256 are in `sources.json`. The installed release JAR hash remains 251101c3eeac22d7e7dfcf6796603279e5d1000283eb82d8f093780f7afc6aa9. All runs used the existing local loopback rejector wrapper, disabled telemetry, no fanout/optimizer, one pass. The DEBUG log's hard-coded `/40000.0` millimetre display is not correct for this fixture's coordinate scale; DSN um values and measured geometry are the basis of the result.
