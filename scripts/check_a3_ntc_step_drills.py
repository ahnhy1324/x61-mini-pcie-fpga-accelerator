"""Check nominal A3 drill-only edits against the complete STEP assembly."""
import json
import math
from pathlib import Path
import sys

from check_a3_x61_fit import bounds, read_step_instances
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps


def measure(path):
    board, models = read_step_instances(path)
    properties = GProp_GProps()
    BRepGProp.VolumeProperties_s(board, properties)
    return bounds(board), {ref: (name, bounds(s)) for ref, (name, s) in models.items()}, properties.Mass()


if __name__ == '__main__':
    old, new = [measure(Path(path)) for path in sys.argv[1:3]]
    assert old[:2] == new[:2] and len(new[1]) == 286, (old[0], new[0], len(new[1]))
    changed = int(sys.argv[3]) if len(sys.argv) > 3 else 92
    assert changed in (0, 92, 102)
    expected = math.pi/4 * (.2**2 - .15**2) * changed * (new[0][5] - new[0][2])
    delta = new[2] - old[2]
    assert abs(delta - expected) < .00001, (delta, expected)
    print(json.dumps({'matched_SMT_refs': len(new[1]), 'PCB_model_bounds_mm': new[0],
                      'extra_laminate_mm3': round(delta, 6), 'expected_mm3': round(expected, 6)}))
