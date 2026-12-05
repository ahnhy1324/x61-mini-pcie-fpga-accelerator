"""Read and visualize the native DRC of the specified damper placement trial."""

import argparse
from collections import Counter
from html import escape
import hashlib
import json
from pathlib import Path

import pcbnew as p

from stage_card_damper_pcb import PLACEMENTS, SOURCE


def mm(point):
    return tuple(p.ToMM(v) for v in point)


def signature(track):
    if isinstance(track, p.PCB_VIA):
        return ('via', track.GetNetname(), mm(track.GetPosition()), track.GetDrillValue(),
                track.GetWidth(track.TopLayer()), track.TopLayer(), track.BottomLayer())
    return ('track', track.GetNetname(), track.GetLayer(), mm(track.GetStart()), mm(track.GetEnd()), track.GetWidth())


def rendered(board, drc, output):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="530" viewBox="0 0 1240 530">',
           '<rect width="1240" height="530" fill="white"/>',
           '<g font-family="Arial, sans-serif" fill="#182d3c">',
           '<text x="35" y="44" font-size="25" font-weight="bold">A3 8-layer damper placement trial</text>',
           '<text x="35" y="70" font-size="14">Front copper and candidate pads. KiCad found shorts at all three placements.</text>']
    for i, (ref, (net, center, angle)) in enumerate(PLACEMENTS.items()):
        x, y = center
        left = 35 + i * 397
        svg += [f'<text x="{left}" y="110" font-size="16" font-weight="bold">{ref} · {escape(net)}</text>',
                f'<svg x="{left}" y="127" width="370" height="323" viewBox="{x-3.5} {y-3} 7 6">',
                f'<rect x="{x-3.5}" y="{y-3}" width="7" height="6" fill="#f4f6f8"/>']
        for track in board.GetTracks():
            if not track.IsOnLayer(p.F_Cu):
                continue
            if isinstance(track, p.PCB_VIA):
                px, py = mm(track.GetPosition())
                if abs(px-x) < 3.3 and abs(py-y) < 3.3:
                    svg.append(f'<circle cx="{px}" cy="{py}" r="{p.ToMM(track.GetWidth(p.F_Cu))/2}" fill="#607488" opacity=".65"/>')
            else:
                ax, ay = mm(track.GetStart())
                bx, by = mm(track.GetEnd())
                if min(ax,bx) < x+3.3 and max(ax,bx) > x-3.3 and min(ay,by) < y+3.3 and max(ay,by) > y-3.3:
                    color = '#a22639' if track.GetNetname() in {'USB_FT3V3','PERST_N','USB_AUX3V3','AUX_GROUP_OK'} else '#a3adb7'
                    svg.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="{color}" '
                               f'stroke-width="{p.ToMM(track.GetWidth())}" stroke-linecap="round" '
                               f'opacity="{.86 if color == "#a22639" else .45}"/>')
        for pad in board.GetPads():
            if not pad.IsOnLayer(p.F_Cu):
                continue
            px, py = mm(pad.GetPosition())
            if abs(px-x) > 3.6 or abs(py-y) > 3.6:
                continue
            bbox = pad.GetBoundingBox()
            dw, dh = p.ToMM(bbox.GetWidth()), p.ToMM(bbox.GetHeight())
            target = pad.GetParentFootprint().GetReference() == ref
            color = '#00827f' if target else '#a3adb7'
            svg.append(f'<rect x="{px-dw/2}" y="{py-dh/2}" width="{dw}" height="{dh}" stroke="{color}" '
                       f'stroke-width=".042" fill="{"none" if target else color}" opacity="{.92 if target else .50}"/>')
            if target:
                svg.append(f'<circle cx="{px}" cy="{py}" r=".17" fill="white"/>')
                svg.append(f'<text x="{px}" y="{py+.09}" font-size=".24" text-anchor="middle" '
                           f'fill="#064541" font-weight="bold">{"+" if pad.GetNumber()=="1" else "−"}</text>')
        w,h = (4.26,2.30) if angle == 0 else (2.30,4.26)
        svg.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="none" '
                   'stroke="#00827f" stroke-width=".030" stroke-dasharray=".09 .065"/>')
        errors = sum(any(ref in e['description'] for e in issue['items']) for issue in drc['violations']
                     if issue['type'] == 'shorting_items')
        svg.extend(['</svg>', f'<text x="{left}" y="476" font-size="13">{errors} different-net contacts · center {x:g}, {y:g} mm</text>'])
    svg.extend(['<text x="35" y="510" font-size="13" fill="#00827f">Teal · proposed pads and courtyard</text>',
                '<text x="371" y="510" font-size="13" fill="#a22639">Red · existing nets involved in shorts</text>',
                '<text x="745" y="510" font-size="13" fill="#607488">Gray · other top copper</text>', '</g></svg>'])
    output.write_text('\n'.join(svg)+'\n', encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('pcb', 'drc', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--plot', type=Path)
    args = parser.parse_args()
    board = p.LoadBoard(str(args.pcb))
    baseline = p.LoadBoard(str(SOURCE))
    original = {f.GetReference(): f for f in baseline.GetFootprints()}
    trial = {f.GetReference(): f for f in board.GetFootprints()}
    unchanged = all(mm(f.GetPosition()) == mm(trial[ref].GetPosition()) and
                    f.GetOrientationDegrees() == trial[ref].GetOrientationDegrees() and
                    f.GetLayer() == trial[ref].GetLayer() for ref, f in original.items())
    assert unchanged and set(trial) - set(original) == set(PLACEMENTS)
    assert Counter(signature(t) for t in board.GetTracks()) == Counter(signature(t) for t in baseline.GetTracks())
    assert board.GetCopperLayerCount() == baseline.GetCopperLayerCount() == 8
    drc = json.loads(args.drc.read_bytes())
    issues = [row for row in drc['violations'] if row['type'] in ('shorting_items', 'hole_clearance', 'solder_mask_bridge')]
    assert len(drc['unconnected_items']) == 6 and len([x for x in issues if x['type']=='shorting_items']) == 8
    data = {'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'kicad_version': drc['kicad_version'], 'copper_layers': 8,
            'unchanged_existing_footprint_placements': len(original), 'unchanged_tracks_and_vias': len(list(board.GetTracks())),
            'scope': 'Native DRC of a placement-only negative result; standalone footprints, no candidate CAM or assembly export.',
            'placement_drc_counts': dict(sorted(Counter(row['type'] for row in drc['violations']).items())),
            'unconnected_items': len(drc['unconnected_items']),
            'copper_mask_and_hole_issues': [{'type': row['type'], 'items': [
                {'description': item['description'], 'position_mm': item['pos']} for item in row['items']]
            } for row in issues],
            'pads': {ref: [{'number': pad.GetNumber(), 'net': pad.GetNetname(), 'position_mm': mm(pad.GetPosition())}
                           for pad in trial[ref].Pads()] for ref in PLACEMENTS}}
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    if args.plot:
        rendered(board, drc, args.plot)


if __name__ == '__main__':
    main()
