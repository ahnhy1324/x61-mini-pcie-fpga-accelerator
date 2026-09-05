"""Build an offline environmental geometry/calculation review, without editing CAD.

Python 3 scripts/build_environment_review.py
Refresh audit_card_environment.py and calculate_card_thermal.py first when needed.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def display_precision(value):
    """Round display data only; source audit retains its original precision."""
    if isinstance(value, float):
        assert math.isfinite(value)
        return round(value, 6)
    if isinstance(value, list):
        return [display_precision(v) for v in value]
    if isinstance(value, dict):
        return {k: display_precision(v) for k, v in value.items()}
    return value


def build(emi_path, thermal_path, live_path, output):
    source_bytes = {path: path.read_bytes() for path in (emi_path, thermal_path)}
    emi, thermal = (json.loads(source_bytes[p].decode('utf-8-sig')) for p in (emi_path, thermal_path))
    assert emi['read_only'] and emi['schema_version'] == 1
    assert emi['status'] == 'GEOMETRY_SCREEN_ONLY_NOT_EMC_OR_THERMAL_QUALIFICATION'
    assert 'pcb_overlay' in emi, 'Re-run audit_card_environment.py to add PCB overlay geometry'
    assert thermal['status'] == 'DESIGN_ENVELOPE_NOT_PHYSICAL_QUALIFICATION'
    heat = thermal['fpga_maximum_dc_rail_heat_w']
    assert heat > 0
    for row in thermal['allowable_effective_thermal_resistance']:
        for target, key in [(thermal['fpga_recommended_junction_c'][1], 'maximum_effective_rtheta_for_85C_K_per_W'),
                            (thermal['project_junction_target_c'], 'maximum_effective_rtheta_for_75C_target_K_per_W')]:
            assert abs(row[key] - (target - row['ambient_c']) / heat) < 1e-8
    candidate = Path(emi['candidate'])
    # Stored absolute paths can originate from another checkout. Prefer a local
    # repo-relative suffix if it is present, without substituting a different PCB.
    if not candidate.is_file():
        normalized = str(candidate).replace('\\', '/')
        for prefix in ('/build/', '/hardware/'):
            if prefix in normalized:
                fallback = ROOT / (prefix.strip('/') + '/' + normalized.split(prefix, 1)[1])
                if fallback.is_file():
                    candidate = fallback
                    break
    candidate_actual = sha(candidate) if candidate.is_file() else None
    if candidate_actual is not None:
        assert candidate_actual == emi['candidate_sha256'], 'Audit candidate has changed: refresh the audit JSON before building'
    live_hash = sha(live_path) if live_path.is_file() else None
    assert live_hash, 'Current live PCB is required for an explicit build-time freshness comparison'
    # A routed candidate differs from its placement source by construction.
    # Prove that relationship using both hashes instead of calling every
    # staged candidate an older design merely because its copper changed.
    parent_source=None;parent_report=None
    for report_path in (ROOT/'build/card-routing/prerouted-report.json',ROOT/'build/card-routing/routed-report.json'):
        if not report_path.is_file():continue
        report=json.loads(report_path.read_text(encoding='utf-8'))
        if report.get('candidate_sha256')==emi['candidate_sha256']:
            parent_source=report['source_sha256'];parent_report=relative(report_path);break
    relevant_keys = ('date', 'status', 'candidate_sha256', 'counts', 'pcb_overlay', 'switching_nodes',
                     'input_commutation_enclosures', 'kelvin_sense_paths', 'local_ground_returns',
                     'connector_to_esd_paths', 'sensitive_nets_without_tracks', 'findings',
                     'sensitive_reference_plane_windows', 'thermal_ground_land_geometry', 'package_height_metadata', 'sources')
    payload = {'emi': {k: emi[k] for k in relevant_keys}, 'thermal': thermal,
               'provenance': {'generatedUtc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                              'candidatePath': relative(candidate), 'candidateFileRechecked': candidate_actual is not None,
                              'livePath': relative(live_path), 'liveSha256AtBuild': live_hash,
                              'sameBoardAtBuild': live_hash == emi['candidate_sha256'],
                              'candidateFromCurrentPlacement': parent_source == live_hash,
                              'candidatePlacementSha256':parent_source,'candidateParentReport':parent_report,
                              'sourceHashes': {relative(p): hashlib.sha256(raw).hexdigest() for p, raw in source_bytes.items()}}}
    payload = display_precision(payload)
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template_path = ROOT / 'scripts/environment_template.html'
    template = template_path.read_text(encoding='utf-8')
    assert template.count('@@DATA@@') == 1
    # All visuals are inline; loading this page must cause no remote requests.
    assert not re.search(r'<(?:script|img|iframe|link)\b[^>]*(?:src|href)=', template, re.I)
    assert not re.search(r'\b(?:fetch|XMLHttpRequest|WebSocket)\s*\(', template)
    links = re.findall(r'href="([^"#]+)"', template.split('<script id="environment-data"', 1)[0])
    for link in links:
        if not link.startswith(('https://', 'http://')):
            assert (output.parent / link).is_file(), link
    assert all(p.read_bytes() == raw for p, raw in source_bytes.items()), 'Source JSON changed during build'
    assert sha(live_path) == live_hash, 'Live PCB changed during build; retry'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('@@DATA@@', encoded), encoding='utf-8', newline='\n')
    report = {'output': relative(output), 'sizeBytes': output.stat().st_size, 'localLinksChecked': len(links),
              'externalLoadDependencies': 0, 'sameBoardAtBuild': payload['provenance']['sameBoardAtBuild'],
              'candidateSha256': emi['candidate_sha256'], 'liveSha256AtBuild': live_hash,
              'sensitiveCopperPolygons': len(emi['pcb_overlay']['sensitive_copper']),
              'thermalEquationRowsChecked': len(thermal['allowable_effective_thermal_resistance'])}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--emi', type=Path, default=ROOT / 'docs/emi-noise-layout.json')
    ap.add_argument('--thermal', type=Path, default=ROOT / 'docs/thermal-environment-calculation.json')
    ap.add_argument('--live', type=Path, default=ROOT / 'hardware/x61_accel/x61_accel.kicad_pcb')
    ap.add_argument('--output', type=Path, default=ROOT / 'review/environment.html')
    args = ap.parse_args()
    build(args.emi, args.thermal, args.live, args.output)
