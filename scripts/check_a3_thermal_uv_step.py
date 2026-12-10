"""Compare the U46 alternate divider's STEP placement with the 60-ohm reference."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build_bench_mechanics import ROOT, bbox, read_step_instances

REFERENCE = ROOT/'review/a3-direct-monitor/A3-thermal-window-loaded-60r-review.zip'


def compare(candidate):
    with ZipFile(REFERENCE) as archive, TemporaryDirectory() as tmp:
        reference = Path(tmp)/'reference.step'
        reference.write_bytes(archive.read('Evidence/A3-thermal-window-assembly.step'))
        old_board, old = read_step_instances(reference)
        board, latest = read_step_instances(candidate)
    assert bbox(old_board) == bbox(board)
    assert old.keys() == latest.keys() and len(latest) == 281
    changed = [ref for ref, (_, model) in latest.items() if bbox(old[ref][1]) != bbox(model)]
    assert not changed, changed
    assert {'R168','R169','R170'} <= latest.keys()
    return {'checked_instance_refs':sorted(latest), 'unchanged_nominal_instance_bounds':len(latest),
            'new_resistor_refs_checked':['R168','R169','R170'],'same_bare_laminate_bounds':True,
            'geometry_source':'Package-envelope STEP models'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',type=Path)
    parser.add_argument('report',type=Path)
    args = parser.parse_args()
    args.report.write_text(json.dumps(compare(args.step), indent=2)+'\n', encoding='utf-8')
