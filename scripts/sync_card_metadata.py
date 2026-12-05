"""Synchronize approved card metadata and four restored identities in memory.

No file access, pcbnew import, or CAD mutation occurs at module import.  Call
apply(routed_board, original_board) explicitly.  The caller owns saving, refill,
DRC, and report regeneration.  Neither board is loaded or saved by this module.
The canonical JSON/BOM/SCH are read and cross-checked during apply; no component
is selected here and no footprint, pad, model, path, or copper is reconstructed.
"""
import csv
from decimal import Decimal
import hashlib
import json
import re
from pathlib import Path

APPROVED_CHANGES = ('U33', 'R114', 'R11', 'R12', 'R106', 'R107', 'R112',
                    'R113', 'C15', 'C26', 'C27', 'R16', 'C79',
                    'R7', 'R9', 'R10', 'R101', 'R103', 'R105', 'R109', 'R111', 'R115')
RESTORE_REFS = ('C26', 'C27', 'R16', 'C79')
FIELDS = {'Manufacturer': 'manufacturer', 'MPN': 'mpn',
          'Datasheet': 'datasheet', 'HeightMax_mm': 'component_height_max_mm'}
# Original identities independently captured before the local package swaps.
# Provenance: build/card-completion-rx-tx/uuid-restoration-map.json.  Keep the
# reviewed identities here so adoption does not depend on an ignored build file.
ORIGINAL_IDS = {
    'C26': ('3f74abc4-f632-4d80-8c6f-695a418c908a', {
        '1': '0b8334b2-caae-42c5-a2b0-5dddbb34e165',
        '2': 'd1bdf2ea-b637-4bd2-bb66-2e2bcca82d17'}),
    'C27': ('ec257aeb-83f7-49ad-8841-a4ae90fd68de', {
        '1': '4dd2e429-d568-496d-a4b5-d11bda1c591e',
        '2': '15b076ca-8a51-472a-bf17-b78753970084'}),
    'R16': ('40f48f49-3cd3-47da-a7fb-b48021e240b4', {
        '1': '4a16dfae-d2a1-412f-805b-159606730d1d',
        '2': '43cd76e6-21fa-48c1-b655-8700660fd06a'}),
}


def _expression(text, start):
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
            if not depth:
                return text[start:i + 1]
    raise ValueError('Unclosed schematic expression')


def canonical_metadata():
    """Read existing selections, rejecting disagreement between JSON/BOM/SCH."""
    cad = Path(__file__).resolve().parents[1] / 'hardware/x61_accel'
    paths = [cad/'a2-connectivity.json', cad/'bom-a2.csv'] + sorted(cad.glob('*.kicad_sch'))
    content = {q: q.read_bytes() for q in paths}
    parts = {q['ref']: q for q in json.loads(content[paths[0]])['parts']
             if not q['ref'].startswith('#')}
    rows = list(csv.DictReader(content[paths[1]].decode('utf-8-sig').splitlines()))
    bom = {q['Reference']: q for q in rows}
    if len(bom) != len(rows):
        raise ValueError('Duplicate BOM references')
    symbols = {}
    string = r'"(?:\\.|[^"\\])*"'
    for path in paths[2:]:
        text = content[path].decode('utf-8-sig')
        for match in re.finditer(r'\(symbol\s+\(lib_id\s+"', text):
            block = _expression(text, match.start())
            fields = {json.loads(k): json.loads(v) for k, v in re.findall(
                rf'\(property\s+({string})\s+({string})', block)}
            symbols.setdefault(fields['Reference'], []).append(fields)
    if set(bom) != {r for r, q in parts.items() if not q.get('exclude_from_bom')}:
        raise ValueError('BOM reference membership differs from connectivity JSON')
    mappings = {'Value': 'value', 'Footprint': 'footprint', **FIELDS}
    for ref, part in parts.items():
        if ref not in symbols:
            raise ValueError(f'Missing schematic symbol: {ref}')
        for field, key in mappings.items():
            if key not in part:
                continue
            value = str(part[key])
            schfield = 'HeightMax' if field == 'HeightMax_mm' else field
            def field_matches(actual):
                if actual is None:
                    return False
                if key == 'component_height_max_mm':
                    return Decimal(actual) == Decimal(value)
                return actual == value

            if any(not field_matches(s.get(schfield)) for s in symbols[ref]):
                raise ValueError(f'JSON/schematic mismatch: {ref}.{field}')
            if ref in bom and not field_matches(bom[ref][field]):
                raise ValueError(f'JSON/BOM mismatch: {ref}.{field}')
    return parts, {'source_files_sha256': {str(q.relative_to(cad)): hashlib.sha256(v).hexdigest()
                                         for q, v in content.items()},
                   'pcb_references': len(parts), 'bom_rows': len(bom),
                   'explicit_mpn_count': sum(bool(q.get('mpn')) for q in parts.values()),
                   'bom_rows_without_explicit_mpn': [r for r in bom if not bom[r]['MPN']],
                   'json_bom_schematic_agree': True}


def _uid(item):
    return item.m_Uuid.AsString()


def _numbered(f):
    result = {}
    for pad in f.Pads():
        if not pad.GetNumber():
            continue
        if pad.GetNumber() in result:
            raise ValueError(f'Duplicate numbered pad: {f.GetReference()}.{pad.GetNumber()}')
        result[pad.GetNumber()] = pad
    return result


def _models(f):
    return [(m.m_Filename, m.m_Show, m.m_Opacity,
             tuple(getattr(m.m_Offset, k) for k in 'xyz'),
             tuple(getattr(m.m_Rotation, k) for k in 'xyz'),
             tuple(getattr(m.m_Scale, k) for k in 'xyz')) for m in f.Models()]


def geometry_snapshot(board):
    """Exact native pad/placement/net and copper guard, deliberately UUID-neutral
    for the four restored footprints and their numbered pads only.

    A saved, normalized full-token comparison is also required by the supplied
    regression runner, covering custom pad primitives, zones, and graphics.
    """
    import pcbnew as p
    footprints = {}
    for f in board.GetFootprints():
        ref = f.GetReference()
        pads = []
        for q in f.Pads():
            pads.append((q.GetNumber(), None if ref in RESTORE_REFS and q.GetNumber() else _uid(q),
                         tuple(q.GetPosition()), q.GetOrientationDegrees(), tuple(q.GetSize()),
                         tuple(q.GetDrillSize()), q.GetDrillShape(), q.GetAttribute(), q.GetShape(),
                         q.GetLayerSet().FmtHex(), tuple(q.GetOffset()), q.GetRoundRectRadiusRatio(),
                         q.GetChamferRectRatio(), q.GetNetCode(), q.GetNetname()))
        footprints[ref] = (None if ref in RESTORE_REFS else _uid(f), tuple(f.GetPosition()),
                           f.GetOrientationDegrees(), f.GetLayer(), f.GetPath().AsString(),
                           f.GetAttributes(), f.IsDNP(), sorted(pads, key=repr), _models(f))
    copper = {}
    for t in board.GetTracks():
        key = [t.Type(), t.GetNetCode(), t.GetNetname(), t.GetLayer(), t.IsLocked(),
               tuple(t.GetStart()), tuple(t.GetEnd()), t.GetWidth(p.F_Cu) if t.Type() == p.PCB_VIA_T else t.GetWidth()]
        if t.Type() == p.PCB_VIA_T:
            v = p.Cast_to_PCB_VIA(t)
            key += [v.GetDrillValue(), v.GetViaType(), v.TopLayer(), v.BottomLayer()]
        elif t.Type() == p.PCB_ARC_T:
            key += [tuple(p.Cast_to_PCB_ARC(t).GetMid())]
        copper[_uid(t)] = key
    return {'footprints': footprints, 'copper': copper,
            'copper_layer_count': board.GetCopperLayerCount()}


def _all_items(board):
    yield from board.GetTracks()
    yield from board.GetDrawings()
    yield from board.Zones()
    for f in board.GetFootprints():
        yield f
        yield from f.Pads()
        yield from f.GetFields()
        yield from f.GraphicalItems()


def apply(board, reference_original):
    """Apply approved metadata/identities to caller-owned board and return report.

    reference_original is a pcbnew BOARD, normally the original tracked card.
    It supplies identities, paths, and pin nets only; never placement or models.
    Reject outdated physical packages and unexpected value/FPID deltas.  Missing
    MPN selections stay missing.  No Fill/BuildConnectivity/Save is invoked.
    """
    import pcbnew as p
    if int(board.this) == int(reference_original.this):
        raise ValueError('The routed and original reference boards must be distinct objects')
    parts, sources = canonical_metadata()
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    if set(fps) != set(parts):
        raise ValueError('PCB reference set differs from canonical design')
    before = geometry_snapshot(board)
    original_before = geometry_snapshot(reference_original)
    identity_plan, metadata_plan = [], []
    occupied = {}
    for item in _all_items(board):
        if _uid(item) in occupied:
            raise ValueError(f'Duplicate input UUID: {_uid(item)}')
        occupied[_uid(item)] = item
    for ref in RESTORE_REFS:
        f, old = fps[ref], reference_original.FindFootprintByReference(ref)
        if not old:
            raise ValueError(f'Missing original identity: {ref}')
        pads, opads = _numbered(f), _numbered(old)
        if set(pads) != set(opads) or f.GetPath().AsString() != old.GetPath().AsString():
            raise ValueError(f'Original pin/path mismatch: {ref}')
        if ref in ORIGINAL_IDS:
            fu, pu = ORIGINAL_IDS[ref]
            if _uid(old) != fu or {n: _uid(q) for n, q in opads.items()} != pu:
                raise ValueError(f'Reference board is not the reviewed original: {ref}')
        identity_plan.append((ref, 'footprint', f, _uid(old)))
        for number, pad in pads.items():
            if (pad.GetNetCode(), pad.GetNetname()) != (opads[number].GetNetCode(), opads[number].GetNetname()):
                # Net codes may legitimately differ between projects; names may not.
                if pad.GetNetname() != opads[number].GetNetname():
                    raise ValueError(f'Original pin net mismatch: {ref}.{number}')
            identity_plan.append((ref, number, pad, _uid(opads[number])))
    for ref, pin, item, target in identity_plan:
        if target in occupied and _uid(item) != target:
            raise ValueError(f'Target UUID already occupied: {ref}.{pin}')
    for ref, part in parts.items():
        f = fps[ref]
        if f.GetPath().AsString() != part['path']:
            raise ValueError(f'Canonical schematic path differs: {ref}')
        fpid = f.GetFPID().GetUniStringLibId()
        if ref in RESTORE_REFS and fpid != part['footprint']:
            raise ValueError(f'Physical package update required before metadata sync: {ref}')
        if (f.GetValue(), fpid) != (part['value'], part['footprint']) and ref not in APPROVED_CHANGES:
            raise ValueError(f'Unapproved Value/FPID difference: {ref}')
        for field, value in [('Value', part['value']), ('Footprint', part['footprint'])] + [
                (name, str(part[key])) for name, key in FIELDS.items() if key in part]:
            existing = (f.GetValue() if field == 'Value' else fpid if field == 'Footprint'
                        else f.GetFieldByName(field).GetText() if f.GetFieldByName(field) else None)
            if existing != value:
                metadata_plan.append((ref, field, existing, value))
    # All expected failures above are preflight checks before any board mutation.
    rollback = []
    try:
        for ref, name, old, new in metadata_plan:
            f = fps[ref]
            rollback.append(('field', f, name, old))
            if name == 'Value':
                f.SetValue(new)
            elif name == 'Footprint':
                f.SetFPID(p.LIB_ID(*new.split(':', 1)))
            else:
                field = f.GetFieldByName(name)
                if not field:
                    field = f.AddField(p.PCB_FIELD(f, f.GetNextFieldId(), name))
                    field.SetLayer(p.B_Fab if f.IsFlipped() else p.F_Fab)
                    field.SetPosition(f.GetPosition())
                    field.SetVisible(False)
                    field.SetMirrored(f.IsFlipped())
                field.SetText(new)
        identities = []
        for ref, pin, item, target in identity_plan:
            if _uid(item) != target:
                old = _uid(item)
                rollback.append(('uuid', item, old))
                item.m_Uuid.Clone(p.KIID(target))
                identities.append({'ref': ref, 'pad': pin, 'old_uuid': old, 'new_uuid': target})
        if geometry_snapshot(board) != before:
            raise AssertionError('Metadata synchronization changed physical/electrical geometry')
        if geometry_snapshot(reference_original) != original_before:
            raise AssertionError('Original reference board changed')
    except Exception:
        for row in reversed(rollback):
            if row[0] == 'uuid':
                row[1].m_Uuid.Clone(p.KIID(row[2]))
            else:
                _, f, name, old = row
                if name == 'Value':
                    f.SetValue(old)
                elif name == 'Footprint':
                    f.SetFPID(p.LIB_ID(*old.split(':', 1)))
                elif old is None:
                    f.RemoveField(name)
                else:
                    f.GetFieldByName(name).SetText(old)
        raise
    return {'schema_version': 1, **sources, 'approved_change_refs': list(APPROVED_CHANGES),
            'metadata_changes': [dict(ref=r, field=n, before=o, after=v) for r, n, o, v in metadata_plan],
            'identity_changes': identities, 'physical_geometry_unchanged': True,
            'copper_objects_preserved': len(before['copper']),
            'pad_objects_preserved': sum(len(list(f.Pads())) for f in fps.values()),
            'all_paths_and_nets_preserved': True, 'models_unchanged': True,
            'paste_only_pad_uuids_preserved': True, 'reference_original_unchanged': True,
            'r22_placement_preserved': True,
            'idempotent_no_changes': not metadata_plan and not identities,
            'scope': 'metadata/UUID synchronization only; no routing/manufacturing approval'}
