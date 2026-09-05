# A3 local buck-converter layout review

The four buck converters now use fixed local placement and explicit local
copper in `scripts/route_card_power.py`. This is a routed candidate stage,
not a completed card or a load/thermal qualification.

TI's [TPS62825 datasheet](https://www.ti.com/lit/ds/symlink/tps62825.pdf),
SLVSEF9I §8.4.1 and Fig. 8-49, calls for close input/output capacitors and
inductor, wide direct power connections, a proper ground return, and feedback
taken at the output capacitor away from SW. The
[TPS62160/62162 datasheet](https://www.ti.com/lit/ds/symlink/tps62160.pdf),
§11.1 and Fig. 42, additionally requires VOS at the output capacitor and a
single local AGND/PGND/exposed-pad connection. Its exposed pad must be soldered.
These sources do not specify a universal maximum trace length in millimetres.

| Converter | Earlier Cin VIN+GND distance | Fixed Cin VIN+GND distance | Other earlier issue |
|---|---:|---:|---|
| U4, IO 1.8 V | 9.564 mm | 3.346 mm | L1-to-C8 output separation 8.751 mm |
| U3, CORE 1.1 V | 4.066 mm | 3.346 mm | FB-to-R9 separation 12.029 mm |
| U5, AUX source 2.5 V | 10.157 mm | 3.346 mm | L3-to-C17 output separation 9.921 mm |
| U32, USB 3.3 V | 19.825 mm | 3.883 mm | VOS-to-C133 separation 13.242 mm |

Table entries are Euclidean pad-centre lower bounds, not routed lengths.
The earlier values are retained in `build/card-power/power-placement-audit.json`;
current values are regenerated as `power-placement-audit-current.json`.

The TPS62825 input paths use 0.3 mm pin exits and 0.6 mm capacitor leads.
Each SW trace is 3.275 mm long and 0.3 mm wide. The output bus is 0.8 mm wide;
the separate 0.15 mm Kelvin lead terminates inside the first output-capacitor
land. The divider and feed-forward capacitor are on the quiet side of the IC.
U32 has a direct PGND-to-C132 ground lead, a 0.8 mm output bus and a separate
7.410 mm VOS lead to C138. This lead remains on B.Cu and avoids the SW route;
the additional length is an explicit compact-board compromise.

Capacitor ground returns use 0.5 mm leads and 0.4/0.2 mm through vias.
The U4/U5 input-capacitor returns have two barrels; each parallel output bank
has multiple barrels distributed across its common ground row.
U32 has two vias inside its exposed pad. Some capacitor ground lands also
need via-in-pad because of the opposite-side copper. Every such location is
listed in `filled_capped_via_in_pad`; these holes require filled and copper
capped processing, and that list must be combined with the support-stage list.
The helper records placements chosen against actual both-side pad and copper
geometry; it does not silently insert an open hole in an SMT land.

After the USB bypass groups were placed, **C11 uses one central filled/capped
ground via**. A second local barrel conflicts with USB D+ copper or the FT232H
PLL input pad. Two vias per input cap was a project layout target, not a TI
requirement. The direct 0.6 mm-wide Cin-to-U3 ground path and the output bank's
parallel return vias remain. A barrel-only upper-bound model using 1.1 mm
length, 0.2 mm drill, at least 20 µm plating and 85°C copper gives about
1.72 mΩ, or 5.2 mV and 15.5 mW at 3 A. This is a DC estimate; it does not
qualify loop inductance or ripple. Confirm the plating assumption with the
fabricator and verify startup/load-step/ripple on the assembled card. The PLL
ground land is not used as an extra power-return barrel.

The integration order is PCIe → USB → local power → support fanout.
Pass `power_report['managed_pads']` to the support stage. Every intermediate
same-net pad/track/via contact on a local power track is split into a native
segment vertex before fixed DSN export. `audit_kelvin(board, power_report)`
checks physical same-net copper contact, not just net names: another load,
track or via may contact a sense lead only inside the chosen output-capacitor
land. Repeat this audit after the general-router import.

On source SHA256 `01189a751d6478421e0d05cb3efeb9e48755dad806e3fb23419b15cf97a1042b`,
the integrated candidate had **601 tracks, 238 vias, 0 all-severity DRC
violations and 391 unconnected items**. All four Kelvin contact audits found
zero foreign load-copper overlap outside the selected capacitor land. Actual
KiCad F/B copper exports were visually inspected around the four converters.
These counts describe that candidate only; placement changes require regeneration.

The remaining card work includes global source/feed routing, rail current and
drop budgets, final filled-plane/thermal review, and physical startup, load-step,
ripple and temperature measurements. MLCC effective-capacitance assumptions
are handled by the capacitor design report; nominal capacitance alone is not
treated as proof of regulator stability.
