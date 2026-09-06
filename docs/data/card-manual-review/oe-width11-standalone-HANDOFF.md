# OE lower copper width correction

Candidate `146a0b7008830c2b5a8e854e61e7790ee91619ecc6f7439b2f7c3e22db738af3` changes only the widths of the five new OE lower In5 tracks from source `632b573cda586175adbe92c9f7b11ea4962174683e18449f2e08ac9f775019a9`. No centerline, via, footprint, power, ground, or other net changes.

The 9.165990 mm lower route now has 8.565990 mm at 0.125 mm. Two 0.3 mm straight necks remain 0.10 mm at x105.7..106.0 and x107.25..107.55, y114.04. The ALL_RAILS_OK via (105.85,113.68) and SPI_IO0 via (107.4,114.4), both diameter 0.35 mm, impose the necks: copper gap is 0.135 mm at 0.10 mm width and only 0.1225 mm at 0.125 mm, below the 0.13 mm rule. See `neck-width-proof.json`.

`delta.json` is the exact scoped 632-to-146 copper delta: 5 tracks removed and 9 added. `combined-oe-delta.json` is the original bcfb12-to-146 OE closure and width delta. Both the scoped `audit.json` and original-source `original-source-audit.json` pass native DRC, all 421 net / 1273 numbered-pad partitions, 21 DC contact checks, ground contacts, high-speed and USB protection, and quiet-net guards. Fixed 8 copper layers; 11 outstanding joins, 5769 tracks, 664 vias. This is a reviewed work candidate, not a fabrication release.

The four native before/after In5 images are listed with board and image SHA256 hashes in `visual-manifest.json`. Before captions accurately say 0.10 mm throughout; after captions identify the 0.125 mm route and the two short necks. The rendered copper is unchanged by the caption correction.
