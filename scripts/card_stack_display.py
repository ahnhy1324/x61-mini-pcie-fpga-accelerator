"""Read the saved PCB stack for review drawings, without changing the CAD.

Layer roles come from card_stack_profiles; physical thicknesses come from
the particular PCB being reviewed, including historical six-layer boards.
This module deliberately does not infer factory approval or inner impedance.
"""
from pathlib import Path
import hashlib
import re

from card_stack_profiles import SIX_LAYER, EIGHT_LAYER, is_local_copper_zone


def _expression(text, start):
    depth = 0
    quoted = escaped = False
    for at in range(start, len(text)):
        char = text[at]
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 0:
                return text[start:at + 1]
    raise ValueError('Unclosed native PCB expression')


def read_stack(path, *, card=True, expected_layers=None):
    path = Path(path)
    text = path.read_text(encoding='utf-8-sig')
    match = re.search(r'\(stackup\s', text)
    if not match:
        raise ValueError(f'No explicit saved stackup: {path}')
    block = _expression(text, match.start())
    rows = []
    for match in re.finditer(r'\(layer "([^"]+)"', block):
        item = _expression(block, match.start())
        thickness = re.search(r'\(thickness ([0-9.eE+-]+)\)', item)
        if not thickness:
            continue
        def string(key):
            result = re.search(r'\(' + key + r' "([^"]*)"\)', item)
            return result[1] if result else None
        dk = re.search(r'\(epsilon_r ([0-9.eE+-]+)\)', item)
        rows.append({'name': match[1], 'type': string('type'),
                     'material': string('material'),
                     'thickness_mm': float(thickness[1]),
                     'Dk': float(dk[1]) if dk else None})
    copper = tuple(row['name'] for row in rows if row['name'].endswith('.Cu'))
    if expected_layers is not None and copper != tuple(expected_layers):
        raise ValueError(f'Saved stack/report copper order mismatch: {copper} != {expected_layers}')
    profile = next((p for p in (SIX_LAYER, EIGHT_LAYER) if p.copper_order == copper), None)
    if card and profile is None:
        raise ValueError(f'Unsupported card stack copper order: {copper}')
    if not card and copper != ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'):
        raise ValueError(f'Unsupported bench stack copper order: {copper}')
    plane_layers = {}
    for match in re.finditer(r'\(zone\s', text):
        zone = _expression(text, match.start())
        net = re.search(r'\(net_name "([^"]*)"\)', zone)
        layer = re.search(r'\(layers?\s+((?:"[^"]+"\s*)+)\)', zone)
        if net and layer and net[1] in ('GND', 'CORE_1V1', 'IO_1V8'):
            name = re.search(r'\(name "([^"]*)"\)', zone)
            for layer_name in re.findall(r'"([^"]+)"', layer[1]):
                if not is_local_copper_zone(net[1], layer_name, name[1] if name else ''):
                    plane_layers.setdefault(net[1], set()).add(layer_name)
    if profile:
        if plane_layers.get('GND', set()) != set(profile.ground):
            raise ValueError(f'Saved GND plane roles do not match {profile.name}: {plane_layers}')
        for net, expected in (('CORE_1V1', profile.core), ('IO_1V8', profile.io)):
            if plane_layers.get(net) and plane_layers[net] != {expected}:
                raise ValueError(f'Saved {net} plane role mismatch: {plane_layers[net]}')
    for row in rows:
        name = row['name']
        if profile and name in profile.ground:
            row['role'] = 'GND'
        elif profile and name == profile.core:
            row['role'] = 'CORE_1V1 / signal'
        elif profile and name == profile.io:
            row['role'] = 'IO_1V8 / signal'
        elif name.endswith('.Cu'):
            row['role'] = 'Outer Cu' if name in ('F.Cu', 'B.Cu') else 'Signal'
        else:
            row['role'] = row['material'] or row['type'] or name
    metal = sum(row['thickness_mm'] for row in rows if not row['name'].endswith('.Mask'))
    mask = sum(row['thickness_mm'] for row in rows)
    return {'source': str(path), 'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'profile': profile.name if profile else 'bench_4l',
            'copper_order': list(copper), 'layer_count': len(copper), 'rows': rows,
            'ground_layers': list(profile.ground) if profile else [n for n in copper if n in plane_layers.get('GND', set())],
            'core_layer': profile.core if profile else None,
            'io_layer': profile.io if profile else None,
            'adjacent_reference': list(profile.adjacent_reference) if profile else [],
            'nonadjacent_projection': list(profile.nonadjacent_projection) if profile else [],
            'metal_to_metal_mm': round(metal, 7),
            'mask_inclusive_model_mm': round(mask, 7),
            'finished_plated_contact_thickness_mm': [0.9, 1.1] if card else None,
            'manufacturer_approved': False, 'status': 'RECORDED_DESIGN_STACK_NOT_FACTORY_APPROVAL'}


def stack_note(stack, *, card=True):
    if not card:
        return ('JLC04161H-3313 / 4층 1.6 mm. Mini PCIe·REFCLK 100Ω, CEM 데이터·FFC·USB 90Ω 기준 배선입니다. '
                '제조사 계산과 경로별 길이·비아 검사는 별도 보고서에 기록했습니다.')
    extra = (' In3/In4와 GND 사이에는 다른 신호층이 있으므로 해당 투영을 인접 기준면이나 내층 임피던스 보증으로 해석하지 않습니다.'
             if stack['nonadjacent_projection'] else '')
    return (f"이 PCB는 {stack['layer_count']}층 설계 단면({stack['profile']})입니다. "
            f"실제 저장된 Cu+유전체 합계 {stack['metal_to_metal_mm']:.4f} mm, "
            f"양면 mask 포함 모델 {stack['mask_inclusive_model_mm']:.4f} mm. "
            f"GND는 {' / '.join(stack['ground_layers'])}입니다. "
            '도금 포함 접점 완성 두께 1.00±0.10 mm는 별도 제조 요구입니다. '
            'PCBWay 맞춤 단면·공정 공차·100Ω/90Ω 외층 임피던스와 쿠폰은 아직 제조사 승인 전입니다.' + extra)
