"""Select B1 C1..C5 without editing copper, placement, models or connectivity.

Default CLI stages a native KiCad project under build/bench-capacitor-metadata.
--apply requires the caller's current PCB SHA. It never refreshes hash stamps or
routing/CAM reports; their owner must regenerate those after a metadata change.

Generator hooks: annotate_parts(parts), annotate_schematic(text), and
annotate_pcb_text(text). They are idempotent and require no pcbnew import.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import uuid

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware/pcie_interface_bench'
MPN = 'C2012X7R1H105K125AB'
PRODUCT_URL = 'https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=' + MPN
FOOTPRINT = 'Capacitor_SMD:C_0805_2012Metric'
SELECTIONS = {f'C{i}': {'manufacturer': 'TDK', 'mpn': MPN,
    'value': '1u 50V X7R', 'datasheet': PRODUCT_URL, 'height_max_mm': 1.45,
    'voltage_rating_V': 50, 'tolerance_percent': 10,
    'temperature_min_C': -55, 'temperature_max_C': 125}
    for i in range(1, 6)}
CUSTOM = ('Manufacturer', 'MPN', 'HeightMax_mm', 'VoltageRating_V',
          'Tolerance_percent', 'TemperatureMin_C', 'TemperatureMax_C')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expr(text, start):
    depth = 0
    quoted = escaped = False
    for i in range(start, len(text)):
        c = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif c == '\\':
                escaped = True
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise ValueError('Unbalanced KiCad expression')


def fields(ref):
    p = SELECTIONS[ref]
    return {'Value': p['value'], 'Datasheet': p['datasheet'],
            'Manufacturer': p['manufacturer'], 'MPN': p['mpn'],
            'HeightMax_mm': str(p['height_max_mm']),
            'VoltageRating_V': str(p['voltage_rating_V']),
            'Tolerance_percent': str(p['tolerance_percent']),
            'TemperatureMin_C': str(p['temperature_min_C']),
            'TemperatureMax_C': str(p['temperature_max_C'])}


def annotate_parts(parts):
    values = parts.values() if isinstance(parts, dict) else parts
    found = set()
    for p in values:
        if p['ref'] in SELECTIONS:
            assert p['footprint'] == FOOTPRINT, (p['ref'], p['footprint'])
            p.update(SELECTIONS[p['ref']])
            found.add(p['ref'])
    assert found == set(SELECTIONS), found
    return parts


def blocks(text, kind):
    pattern = r'\(footprint\s+"' if kind == 'pcb' else r'\(symbol\s+\(lib_id\s+"'
    for match in re.finditer(pattern, text):
        block = expr(text, match.start())
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        if ref and ref[1] in SELECTIONS:
            yield match.start(), block, ref[1]


def metadata_neutral_text(text, kind):
    """Retain every nonmetadata CAD token, including every pad/net/track/via."""
    for start, block, _ in reversed(list(blocks(text, kind))):
        neutral = block
        for m in reversed(list(re.finditer(r'\(property\s+"([^"]+)"\s+"(?:\\.|[^"\\])*"', block))):
            prop = expr(block, m.start())
            if m[1] in CUSTOM:
                neutral = neutral[:m.start()] + neutral[m.start() + len(prop):]
            elif m[1] in ('Value', 'Datasheet'):
                prefix = re.sub(r'("(?:\\.|[^"\\])*")$', '"METADATA"', m[0])
                neutral = neutral[:m.start()] + prefix + neutral[m.end():]
        text = text[:start] + neutral + text[start + len(block):]
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    return '\n'.join(tokens).encode()


def annotate_text(text, kind):
    before = sha(metadata_neutral_text(text, kind))
    for start, original, ref in reversed(list(blocks(text, kind))):
        block = original
        if kind == 'pcb':
            assert block.startswith('(footprint "' + FOOTPRINT + '"'), ref
        else:
            assert f'(property "Footprint" "{FOOTPRINT}"' in block, ref
        for name, value in fields(ref).items():
            q = json.dumps(value, ensure_ascii=False)
            pattern = r'(\(property\s+"' + re.escape(name) + r'"\s+)"(?:\\.|[^"\\])*"'
            if re.search(pattern, block):
                block = re.sub(pattern, lambda m: m[1] + q, block, count=1)
            else:
                if kind == 'pcb':
                    field_uuid = uuid.uuid5(uuid.NAMESPACE_URL, f'bench-b1-cap-metadata/{ref}/{name}')
                    added = f'\n\t\t(property "{name}" {q} (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{field_uuid}") (effects (font (size 1 1) (thickness 0.15))))'
                else:
                    at = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)', block)
                    added = f'\n     (property "{name}" {q} (at {at[1]} {at[2]} 0) (effects (font (size 1 1)) (hide yes)))'
                block = block[:-1] + added + '\n)'
        text = text[:start] + block + text[start + len(original):]
    after = sha(metadata_neutral_text(text, kind))
    assert before == after, 'Nonmetadata CAD tokens changed'
    return text


def annotate_schematic(text):
    return annotate_text(text, 'sch')


def annotate_pcb_text(text):
    return annotate_text(text, 'pcb')


def annotate_bom(text):
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    names = list(reader.fieldnames)
    for name in CUSTOM:
        if name not in names:
            names.append(name)
    for row in rows:
        if row['Reference'] in SELECTIONS:
            assert row['Footprint'] == FOOTPRINT
            row.update(fields(row['Reference']))
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=names, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def annotate_output(name, data):
    """Save-hook adapter for both bootstrap and maintained B1 generators."""
    binary = isinstance(data, bytes)
    text = data.decode('utf-8') if binary else data
    if name.endswith('.kicad_pcb'):
        text = annotate_pcb_text(text)
    elif name.endswith('.kicad_sch'):
        text = annotate_schematic(text)
    elif name == 'bom.csv':
        text = annotate_bom(text)
    elif name == 'connectivity.json':
        content = json.loads(text)
        annotate_parts(content['parts'])
        text = json.dumps(content, indent=2) + '\n'
    return text.encode('utf-8') if binary else text


def stage_or_apply(source, destination):
    originals = {p.name: p.read_bytes() for p in source.iterdir()
                 if p.is_file() and (p.suffix in ('.kicad_pcb', '.kicad_sch')
                                     or p.name in ('bom.csv', 'connectivity.json'))}
    assert 'pcie_interface_bench.kicad_pcb' in originals
    outputs = {}
    manifest = {'scope': 'C1-C5 Value/Manufacturer/MPN/Datasheet/rating/height metadata only',
                'stamps_updated': False, 'reports_refreshed': False, 'files': []}
    for name, raw in originals.items():
        text = raw.decode('utf-8').replace('\r\n', '\n')
        neutral_hash = None
        if name.endswith('.kicad_pcb'):
            updated = annotate_pcb_text(text)
            neutral_hash = sha(metadata_neutral_text(text, 'pcb'))
        elif name.endswith('.kicad_sch'):
            updated = annotate_schematic(text)
            neutral_hash = sha(metadata_neutral_text(text, 'sch'))
        elif name == 'bom.csv':
            updated = annotate_bom(text)
        else:
            data = json.loads(text)
            old = json.loads(text)
            annotate_parts(data['parts'])
            # Only selected metadata keys may differ; all pins/paths/placements remain exact.
            for a, b in zip(old['parts'], data['parts']):
                for key in set(a) | set(b):
                    if a['ref'] not in SELECTIONS or key not in SELECTIONS[a['ref']]:
                        assert a.get(key) == b.get(key), (a['ref'], key)
            updated = json.dumps(data, indent=2) + '\n'
        new = updated.encode('utf-8')
        outputs[name] = new
        manifest['files'].append({'path': name, 'before_sha256': sha(raw),
            'after_sha256': sha(new), 'changed': raw != new,
            'nonmetadata_token_sha256': neutral_hash,
            'nonmetadata_tokens_identical': True if neutral_hash else None})
    # Validate everything before the first mutation and fail if another writer changed the source.
    assert all((source / n).read_bytes() == v for n, v in originals.items()), 'Concurrent CAD change'
    destination.mkdir(parents=True, exist_ok=True)
    if source.resolve() != destination.resolve():
        for p in source.iterdir():
            if p.is_file() and p.name not in outputs and (p.suffix in ('.kicad_pro', '.kicad_dru', '.kicad_sym')
                                                         or p.name in ('sym-lib-table', 'fp-lib-table')):
                shutil.copyfile(p, destination / p.name)
            elif p.is_dir() and p.name.endswith('.pretty'):
                shutil.copytree(p, destination / p.name, dirs_exist_ok=True)
    for name, raw in outputs.items():
        (destination / name).write_bytes(raw)
    manifest['source'] = str(source)
    manifest['destination'] = str(destination)
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=CAD)
    ap.add_argument('--output', type=Path, default=ROOT / 'build/bench-capacitor-metadata')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--expected-pcb-sha256')
    args = ap.parse_args()
    if args.apply:
        current = sha((args.source / 'pcie_interface_bench.kicad_pcb').read_bytes())
        if args.expected_pcb_sha256 != current:
            raise SystemExit('--apply requires --expected-pcb-sha256 matching the current source')
    manifest = stage_or_apply(args.source, args.source if args.apply else args.output)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'metadata-change.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
