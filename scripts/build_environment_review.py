"""Build an offline environmental geometry/calculation review, without editing CAD.

Python 3 scripts/build_environment_review.py
Refresh audit_card_environment.py and calculate_card_thermal.py first when needed.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import csv
import io
import hashlib
import json
import math
import os
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from card_stack_display import read_stack, stack_note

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


def reference_display(candidate, emi):
    """Bind display roles to the exact saved PCB, never to a default layer count."""
    assert candidate.is_file(), 'Saved audited PCB is required to derive display layer roles'
    reported = emi.get('stack_profile')
    stack = read_stack(candidate, expected_layers=reported['copper_order'] if reported else None)
    assert stack['source_sha256'] == emi['candidate_sha256'], 'Stack and geometry SHA differ'
    if reported:
        for audit_key, stack_key in [('name', 'profile'), ('ground', 'ground_layers'),
                                     ('core', 'core_layer'), ('io', 'io_layer'),
                                     ('adjacent_reference', 'adjacent_reference'),
                                     ('nonadjacent_projection', 'nonadjacent_projection')]:
            # JSON turns tuple pairs into lists; compare their serialized form.
            assert json.dumps(reported[audit_key]) == json.dumps(stack[stack_key]), audit_key
    references = {}
    for key, relationship in [('adjacent_reference', 'adjacent_ground'),
                              ('nonadjacent_projection', 'nonadjacent_ground_projection')]:
        for signal, ground in stack[key]:
            assert signal not in references
            references[signal] = {'plane': ground, 'relationship': relationship}
    layers = [n for n in stack['copper_order'] if n not in stack['ground_layers']]
    assert set(references) == set(layers)
    assert {q['layer'] for q in emi['pcb_overlay']['reference_planes']} == set(stack['ground_layers'])
    for row in emi['sensitive_reference_plane_windows']:
        expected = references[row['signal_layer']]
        assert row['reference_layer'] == expected['plane'], 'Audit reference layer contradicts saved stack'
        assert row.get('reference_relationship', expected['relationship']) == expected['relationship']
    for row in emi['local_ground_returns']:
        assert row['reference_plane'] == references[row['layer']]['plane'], 'Ground return uses another stack profile'
    return {**stack, 'display_layers': layers, 'display_references': references,
            'note': stack_note(stack)}


def build(emi_path, thermal_path, live_path, output, *, packaged=None):
    source_bytes = {path: path.read_bytes() for path in (emi_path, thermal_path)}
    emi, thermal = (json.loads(source_bytes[p].decode('utf-8-sig')) for p in (emi_path, thermal_path))
    assert emi['read_only'] and emi['schema_version'] in (1, 2)
    assert emi['status'] == 'GEOMETRY_SCREEN_ONLY_NOT_EMC_OR_THERMAL_QUALIFICATION'
    assert 'pcb_overlay' in emi, 'Re-run audit_card_environment.py to add PCB overlay geometry'
    assert thermal['status'] == 'DESIGN_ENVELOPE_NOT_PHYSICAL_QUALIFICATION'
    installed = [row for row in thermal['thermal_inhibit']['trip_screen'] if row['installed']]
    assert len(installed) == 1 and installed[0]['trip_nominal_c'] == thermal['thermal_inhibit']['trip_nominal_c']
    timing = thermal['startup_timing']
    timing_stages = ('u20_input_model_max_ms', 'u20_io_ct1_model_max_ms', 'u43_estimated_max_ms',
                     'u20_aux_group_ct_model_max_ms', 'u8_max_ms')
    assert math.isclose(sum(timing[key] for key in timing_stages), timing['serial_subtotal_with_u43_estimate_ms'])
    heat = thermal['fpga_maximum_dc_rail_heat_w']
    assert heat > 0
    for row in thermal['allowable_effective_thermal_resistance']:
        for target, key in [(thermal['fpga_recommended_junction_c'][1], 'maximum_effective_rtheta_for_85C_K_per_W'),
                            (thermal['project_junction_target_c'], 'maximum_effective_rtheta_for_75C_target_K_per_W')]:
            assert abs(row[key] - (target - row['ambient_c']) / heat) < 1e-8
    if packaged is None and '!/' in emi['candidate']:
        archive, member = emi['candidate'].split('!/', 1)
        with TemporaryDirectory(prefix='a3-environment-') as folder:
            saved_pcb = Path(folder) / Path(member).name
            with ZipFile(ROOT / archive) as packet:
                saved_pcb.write_bytes(packet.read(member))
            return build(emi_path, thermal_path, live_path or saved_pcb, output, packaged=saved_pcb)
    candidate = packaged or Path(emi['candidate'])
    if not candidate.is_absolute():
        candidate = ROOT / candidate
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
    stack = reference_display(candidate, emi)
    if packaged:
        stack['source'] = emi['candidate']
    live_path = live_path or ROOT / 'hardware/x61_accel_a3/x61_accel.kicad_pcb'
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
    payload = {'emi': {k: emi[k] for k in relevant_keys}, 'thermal': thermal, 'stack': stack,
               'provenance': {'generatedUtc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                              'candidatePath': emi['candidate'] if packaged else relative(candidate),
                              'candidateFileRechecked': candidate_actual is not None,
                              'livePath': emi['candidate'] if live_path == packaged else relative(live_path),
                              'liveSha256AtBuild': live_hash,
                              'sameBoardAtBuild': live_hash == emi['candidate_sha256'],
                              'candidateFromCurrentPlacement': parent_source == live_hash,
                              'candidatePlacementSha256':parent_source,'candidateParentReport':parent_report,
                              'sourceHashes': {relative(p): hashlib.sha256(raw).hexdigest() for p, raw in source_bytes.items()}}}
    # Historical schema1 rows did not name the relationship. Add display-only
    # labels from the SHA-checked stack; the audit file itself stays unchanged.
    payload['emi']['sensitive_reference_plane_windows'] = [
        {**row, 'reference_relationship': stack['display_references'][row['signal_layer']]['relationship']}
        for row in emi['sensitive_reference_plane_windows']]
    payload = display_precision(payload)
    if 'A3-NTC-RAMP-R4-P2E.zip!/' in emi['candidate']:
        references = json.loads((ROOT/'docs/data/a3-p2e-planes.json').read_bytes())
        with ZipFile(ROOT / emi['candidate'].split('!/',1)[0]) as packaged_card:
            assert references == json.loads(packaged_card.read("Checks/Reference.json"))
            vias = list(csv.DictReader(io.StringIO(packaged_card.read("Checks/RAMP-vias.csv").decode())))
            cam = json.loads(packaged_card.read("Checks/CAM.json"))
            assert len(vias) == 645 and sum(v["Type VII"] == "True" for v in vias) == 186
            evidence = json.loads(packaged_card.read("Checks/Drill-screen.json"))
            assert evidence == json.loads((ROOT / "docs/data/a3-p2e-drill.json").read_bytes())
            assert evidence["layout"]=="E.1f" and evidence["via_flashes"]==5160
            inner_bytes = packaged_card.read("Checks/P2E-inner.csv")
            assert inner_bytes == (ROOT / "docs/manufacturing/a3-p2e-inner.csv").read_bytes()
            inner = {(float(p["CAM X mm"]), -float(p["CAM Y mm"])): p
                     for p in csv.DictReader(io.StringIO(inner_bytes.decode()))}
            assert len(inner) == 645
            for v in evidence["records"]:
                p = inner.pop(tuple(v["drill_mm"]))
                assert p["net"] == v["net"] and float(p["design hole mm"]) == v["hole_mm"]
                v["inner"] = [p["nearest inner"], p["foreign net"], float(p["gap +0um (mm)"]) * 1000]
            assert not inner
            payload["emi"]["via_map"]=evidence
            drill = {}
            for tool in ("32", "40", "50"):
                ring = "ring + " + tool + "um"
                worst = min(vias, key=lambda v: float(v[ring]))
                minimum = float(worst[ring]) * 1000
                assert abs(minimum - 20 - cam["tool"][tool]["ring_um"]) < .0001
                drill[tool] = dict(
                    minimum=minimum, gap=cam["tool"][tool]["gap_um"],
                    hole_um=float(worst["design d mm"])*1000, net=worst["net"], x=float(worst["CAD x mm"]), y=float(worst["CAD y mm"]),
                    losses={str(loss):sum(float(v[ring])*1000-loss < 76.2 for v in vias)
                            for loss in (0,10,15,20,25,30)})
            payload["emi"]["via_screen"] = drill
        gaps = {(r['net'],r['layer']+'.Cu') for r in references['windows'] if r['CAM_mm']>0.00001}
        payload['emi']['registration']=references['registration']
        payload['emi']['edge_checks']=sorted(
            [r for r in references['windows'] if r['projected_trace_gap_mm2']>0],
            key=lambda r:(r['kind']!='adjacent_ground',-r['projected_trace_gap_mm2']))
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template_path = ROOT / 'scripts/environment_template.html'
    template = template_path.read_text(encoding='utf-8')
    if 'A3-NTC-RAMP-R4-P2E.zip!/' in emi['candidate']:
        hits = [x for x in emi['sensitive_reference_plane_windows']
                if x['centerline_gap_outside_explicit_launches_mm']>0]
        assert len(emi['sensitive_reference_plane_windows'])==77
        assert not hits and not gaps and references["layout"]=="E.1f"
        assert len(payload["emi"]["edge_checks"])==references["edge_windows"]==0
        nearest = emi['switch_to_sensitive_clearance'][0]
        assert (nearest['net1'],nearest['net2'],nearest['pin_gap_mm'],nearest['outside_body_clearance_mm']) == ('SW_U5','PG_AUX',.2,1.5)
        from measure_p2e_thermal import PROFILES
        for profile in ('ntc_57k6','ntc_71k5','p2e_49k9'):
            low,high=PROFILES[profile]
            assert f'{low:.2f}°C 미만</td><td>{75-high:.2f}°C' in template
    assert template.count('@@DATA@@') == 1
    # Keep the page offline. Linked board images are local review artifacts.
    assert not re.search(r'<(?:script|iframe|link)\b[^>]*(?:src|href)=', template, re.I)
    assert not re.search(r'\b(?:fetch|XMLHttpRequest|WebSocket)\s*\(', template)
    # --output may be an isolated build preview. Keep static navigation pointing
    # to the same real review/docs files, rather than inventing preview artifacts.
    report_links = {
        '../docs/emi-noise-layout.json': emi_path,
        '../docs/thermal-environment-calculation.json': thermal_path,
    }

    def relocate(match):
        attribute, link = match.groups()
        if attribute == 'src':
            assert not re.match(r'^(?:[a-z][\w+.-]*:|//)', link, re.I), link
        elif link.startswith(('https://', 'http://', '#')):
            return match[0]
        target = report_links.get(link, ROOT / 'review' / link)
        return attribute + '="' + Path(os.path.relpath(target, output.parent)).as_posix() + '"'
    static, marker, dynamic = template.partition('<script id="environment-data"')
    template = re.sub(r'\b(href|src)="([^"#]+)"', relocate, static) + marker + dynamic
    links = re.findall(r'\b(?:href|src)="([^"#]+)"', template.split('<script id="environment-data"', 1)[0])
    for link in links:
        if not link.startswith(('https://', 'http://')):
            assert (output.parent / link).is_file(), link
    assert all(p.read_bytes() == raw for p, raw in source_bytes.items()), 'Source JSON changed during build'
    assert sha(live_path) == live_hash, 'Live PCB changed during build; retry'
    assert sha(candidate) == candidate_actual, 'Audited PCB changed during build; retry'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('@@DATA@@', encoded), encoding='utf-8', newline='\n')
    report = {'output': relative(output), 'sizeBytes': output.stat().st_size, 'localLinksChecked': len(links),
              'externalLoadDependencies': 0, 'sameBoardAtBuild': payload['provenance']['sameBoardAtBuild'],
              'candidateSha256': emi['candidate_sha256'], 'liveSha256AtBuild': live_hash,
              'stackProfile': stack['profile'], 'displayReferences': stack['display_references'],
              'sensitiveCopperPolygons': len(emi['pcb_overlay']['sensitive_copper']),
              'thermalEquationRowsChecked': len(thermal['allowable_effective_thermal_resistance'])}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--emi', type=Path, default=ROOT / 'docs/data/a3-p2e-emi.json')
    ap.add_argument('--thermal', type=Path, default=ROOT / 'docs/thermal-environment-calculation.json')
    ap.add_argument('--live', type=Path, help='Compare against a specific PCB instead of the audited archive')
    ap.add_argument('--output', type=Path, default=ROOT / 'review/environment.html')
    args = ap.parse_args()
    build(args.emi, args.thermal, args.live, args.output)
