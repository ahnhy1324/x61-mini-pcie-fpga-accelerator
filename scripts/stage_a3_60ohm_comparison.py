"""Stage the existing A3 design with the lower-DCR ferrite comparison fitted."""

import argparse
from pathlib import Path
import re
from shutil import copyfile
from zipfile import ZipFile

from stage_card_serdes_compact_filter import ROOT, update_schematic
from sync_card_metadata import _expression


ORIGINAL = 'MPZ1608S121ATDH5'
COMPARISON = 'MPZ1608Y600BTD25'
PARTS = {'FB3', 'FB4', 'FB5'}
TDK = 'https://product.tdk.com/en/search/emc/emc/beads/info?part_no=' + COMPARISON
BASE_ARCHIVE = ROOT / 'review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip'
NATIVE = ROOT / 'hardware/x61_accel_a3'
STRAPS = ('R17', 'R19')
STRAP_FIELDS = {
    'Value': '470R', 'MPN': 'RC0402FR-07470RL', 'Manufacturer': 'Yageo',
    'Datasheet': 'https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-07470RL',
}


def stage(output):
    with ZipFile(BASE_ARCHIVE) as source:
        for path in source.namelist():
            if path.startswith(('Hardware/Card/', 'review/3d/vendor/')) and not path.endswith('/'):
                target = output / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read(path))
    hardware = output / 'Hardware/Card'
    pcb = hardware / 'x61_accel.kicad_pcb'
    for path in NATIVE.glob('*.kicad_sch'):
        copyfile(path, hardware / path.name)
    copyfile(NATIVE / pcb.name, pcb)
    model = Path('review/3d/vendor/TDK_MPZ1608Y600_ENVELOPE.step')
    (output / model).write_bytes((ROOT / model).read_bytes())
    model_ref = f'${{KIPRJMOD}}/../../{model.as_posix()}'
    fields = {'Value': COMPARISON, 'MPN': COMPARISON, 'Datasheet': TDK,
              'HeightMax': '0.95', 'HeightMax_mm': '0.95'}
    native = pcb.read_text(encoding='utf-8')
    found = set()
    for match in reversed(list(re.finditer(r'\n\t\(footprint "', native))):
        start = match.start() + 2
        block = _expression(native, start)
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref not in PARTS:
            continue
        assert ORIGINAL in block
        changed = block
        changes = {k: v for k, v in fields.items() if f'(property "{k}"' in changed}
        assert {'Value', 'MPN', 'Datasheet'} <= changes.keys()
        for key, value in changes.items():
            changed, count = re.subn(rf'(\(property "{key}" ")[^"]+"', rf'\g<1>{value}"', changed)
            assert count == 1
        changed, count = re.subn(r'(\(model ")[^"]+"', rf'\g<1>{model_ref}"', changed)
        assert count == 1
        native = native[:start] + changed + native[start+len(block):]
        found.add(ref)
    assert found == PARTS
    pcb.write_text(native, encoding='utf-8', newline='\n')
    update_schematic(hardware/'filters.kicad_sch', dict.fromkeys(PARTS, fields))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    stage(args.output.resolve())


if __name__ == '__main__':
    main()
