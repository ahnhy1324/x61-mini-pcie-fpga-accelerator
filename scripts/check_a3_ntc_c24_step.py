"""Compare the C24 trial STEP with the original populated board with drilled substrate."""

import json
import math
from pathlib import Path
from sys import argv

from check_a3_ntc_step_drills import measure

d = Path(argv[1])
a, b = [measure(d / n) for n in ("old.step", "trial.step")]
added = {"R180", "R181", "R182"} if "--trim" in argv else set()
assert a[0] == b[0] and len(a[1]) == 286 and a[1].keys() | added == b[1].keys()
moved = {k for k in a[1] if b[1][k][1] != a[1][k][1]}
assert moved == {"C24", "C82", "C83"} | ({"FB1", "FB2"} if added else set()), sorted(moved)
diff = b[2] - a[2]
assert abs(diff - math.pi / 4 * 0.20**2 * (b[0][5] - b[0][2])) < 1e-5, diff
output = {
    "matches": len(a[1]),
    "total": len(b[1]),
    "volume_added_mm3": diff,
    "board_bounds_mm": b[0],
    "parts": {},
}
for k in sorted(moved | added):
    bb = b[1][k][1]

    def gap(another, bb=bb):
        return math.hypot(*(max(bb[j] - another[j + 3], another[j] - bb[j + 3], 0) for j in range(2)))

    nearest = min(
        (gap(box), ref) for ref, (name, box) in b[1].items() if ref != k and (box[2] < 0) == (bb[2] < 0)
    )
    assert nearest[0] > 0.05, nearest
    output["parts"][k] = {"bounds_mm": bb, "neighbor": nearest[1], "box_clearance_mm": nearest[0]}
print(output)
(d / "step-check.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf8", newline="\n")
