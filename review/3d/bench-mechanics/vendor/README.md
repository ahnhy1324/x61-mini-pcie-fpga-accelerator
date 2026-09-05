# Raspberry Pi 5 official reference STEP

`pi5-official-step.zip` is the unmodified official Raspberry Pi archive downloaded from the [Raspberry Pi 5 product information portal](https://pip.raspberrypi.com/categories/892-raspberry-pi-5). It contains `rpi-5b_no_graphics.step` and `LICENSE.txt`.

The original [MIT license and accuracy disclaimer](PI5-LICENSE.txt) are retained. Exact URLs, SHA256 values and retrieval date are in [provenance.json](provenance.json). The generated assembly ZIPs each include the same license.

The mechanical generator extracts the 77.6 MB STEP to ignored `build/bench-mechanics/`. The archive is retained here without a second raw copy. The generated assemblies apply only rigid rotation and translation to the Pi model. CAD preview colors are presentation styling.

The vendor describes this model as reference geometry. Mounting datums are checked against the official drawing and STEP cylindrical surfaces; production fit still requires measurements of the actual board and selected cable.