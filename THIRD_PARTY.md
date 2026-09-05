# Third-party material

The schematic embeds KiCad 9.0.7 library assets. A2 derives `Mini_PCIe_Card_A2` from `Connector:Bus_PCI_Express_Mini`, correcting host-facing pin directions and removing the socket-specific MP pin. Device R/C/L/FerriteBead, Connector TestPoint and power PWR_FLAG symbols are also embedded. Standard KiCad footprints are embedded in the PCB.

Source: https://gitlab.com/kicad/libraries/kicad-symbols

KiCad library assets are distributed under CC-BY-SA 4.0 with the KiCad libraries exception. See the upstream license and exception:
https://www.kicad.org/libraries/license/

Attribution: KiCad Library Team / contributors. No vendor datasheets or proprietary FPGA IP are included in this repository. The original project files do not yet have a separately selected distribution license.

The card-edge footprint is drawn from factual dimensions in PCI-SIG Mini Card CEM Rev 1.2. FPGA symbols are generated from factual ball mappings in Lattice document 50490, not copied KiCad FPGA symbols. A2 adds a configuration-specific variant in x61_hw.kicad_sym; the A1 review library remains available. TI/Winbond review symbols and the six-pad pogo pattern are project-created drawings from factual interface information. Vendor datasheets are not redistributed. Source links are in docs/sources.md and docs/a2-pcb-design.md.
