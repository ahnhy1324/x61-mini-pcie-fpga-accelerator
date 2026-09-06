# Manual JTAG_TDO closure

Candidate SHA256: `a0998e403ab758cdf9a59752626c6aad117a12f34edc791bdbb6f23cd3cd8151`.
Source SHA256: `e38697f53a1ad866c84d371590baecd525fed6df8df08e4c4867e9add07d99e8` (SPI_IO0 terminal via/leaf cleanup).

Sixteen explicitly specified 0.125 mm segments connect the original FPGA TDO via (109.435,106.35) to the original host group via (125.375,99.4). Two new 0.35/0.15 mm through vias reuse independently proven empty former SERDES and SPI_IO0 terminal cells at (114.6,108.6) and (116.5,108.7). Every existing track, via, pad, footprint and zone definition remains exact. No supply narrowing, placement change, automatic route search, or layer addition was used.

The route uses In2 for the FPGA escape, a 1.941421 mm In3 hop between the reclaimed cells, and In5 for a clean northeast 45 degree run above INPUT_OK. The destination bends preserve the existing Kelvin via and ground via. Minimum inside angle is 135 degrees. The two additional layers are existing layers in the fixed eight-layer stackup.

New lengths: In2 8.437361 mm; In3 1.941421 mm; In5 14.102922 mm; total 24.481705 mm. All TDO tracks, including existing fanouts, total 36.026484 mm. New-copper minimum clearance is 0.137500 mm (to existing JTAG_TMS on In2). Positive saved-copper overlap to the retained source and destination vias is recorded in `metrics.json`, as are every new-item clearance, all new-item contacts, and saved In1/In6 ground-plane centerline projections. Via antipad voids are retained as explicit final return-path review data; these measurements do not claim impedance or timing validation.

Native DRC has zero errors. Full 421-net/1273-numbered-pad partition audit, positive supply connectivity, protected high-speed copper and regulator Kelvin/CT checks pass. JTAG_TDO groups decrease from two to one; other required source groups remain connected. Candidate has 5766 tracks, 665 vias and 11 missing joins.

All eight native saved-copper before/after images were directly inspected: `build/card-eight-manual-jtag/tdo-final-{before,after}-{source,hop,escape,trunk}.png` and their source-bound SVG/JSON sidecars. The source escape avoids existing TMS and supply vias, the In3 hop clears the unchanged supply branch, and the In5 escape passes inside the existing USB_MAIN U-shaped branch without changing its width or contacts.

For root integration, apply only this folder's exact `delta.json` after the SPI_IO0 terminal three-track delta and terminal via/leaf delta. The TDO delta adds only 18 new UUIDs; it contains neither SPI cleanup nor C69 return changes. Refill and run the complete native/partition/supply/high-speed/Kelvin audit on the merged root candidate.
