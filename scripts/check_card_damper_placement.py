"""Find no-move footprints for candidate SERDES dampers on the A3 artwork."""

import argparse
from collections import defaultdict
import hashlib
import json
from math import dist
from pathlib import Path

import pcbnew
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree


TARGETS = {'C81': 'SERDES_1V1', 'C79': 'RX_1V1', 'C80': 'TX_1V1'}
REGION = (100.50, 86, 129.50, 115)
SIDES = {'B.Cu': pcbnew.B_Cu, 'F.Cu': pcbnew.F_Cu}
COURTYARD_MARGIN_MM = .06
CLEARANCE_MM = .15
LIMIT_MM = 8.50
GRID_MM = .10


def mm(point):
    return tuple(pcbnew.ToMM(v) for v in point)


def bounds(rect):
    return box(*(pcbnew.ToMM(n) for n in (rect.GetLeft(), rect.GetTop(), rect.GetRight(), rect.GetBottom())))


def geometry(board, layer):
    courtyards, copper, nets = [], [], []
    for footprint in board.GetFootprints():
        courtyard = footprint.GetCourtyard(layer)
        if courtyard.OutlineCount():
            courtyards.append(bounds(courtyard.BBox()))
        for pad in footprint.Pads():
            if pad.IsOnLayer(layer):
                copper.append(bounds(pad.GetBoundingBox()))
                nets.append(pad.GetNetname())
    for track in board.GetTracks():
        if isinstance(track, pcbnew.PCB_VIA):
            if not track.IsOnLayer(layer):
                continue
            copper.append(Point(mm(track.GetPosition())).buffer(pcbnew.ToMM(track.GetWidth(layer)) / 2))
        elif track.GetLayer() == layer:
            width = pcbnew.ToMM(track.GetWidth())
            # A box is conservative for arc items. Ordinary straight segments
            # use round joins and ends to represent the actual track envelope.
            copper.append(bounds(track.GetBoundingBox()) if isinstance(track, pcbnew.PCB_ARC) else
                          LineString((mm(track.GetStart()), mm(track.GetEnd()))).buffer(width / 2))
        else:
            continue
        nets.append(track.GetNetname())
    return STRtree(courtyards), STRtree(copper), nets


def placements_at(anchor, net, shapes, package, used, check_copper):
    courtyard, copper, copper_nets = shapes
    length, width, pad_l, pad_w, pitch = package
    area = box(*REGION)
    candidates = []
    n = round(LIMIT_MM / GRID_MM)
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            center = (round(anchor[0] + i * GRID_MM, 4), round(anchor[1] + j * GRID_MM, 4))
            distance = dist(anchor, center)
            if distance <= LIMIT_MM:
                candidates.append((distance, center))
    for distance, (x, y) in sorted(candidates):
        for angle in (0, 90, 180, 270):
            horizontal = angle in (0, 180)
            half_w, half_h = (length/2, width/2) if horizontal else (width/2, length/2)
            outline = box(x-half_w, y-half_h, x+half_w, y+half_h)
            if not area.covers(outline) or len(courtyard.query(outline, predicate='dwithin', distance=COURTYARD_MARGIN_MM)):
                continue
            if any(other.distance(outline) < COURTYARD_MARGIN_MM for other in used):
                continue
            direction = -1 if angle in (0, 90) else 1
            pad_x, pad_y = (pad_l/2, pad_w/2) if horizontal else (pad_w/2, pad_l/2)
            pads = []
            for sign in (direction, -direction):
                px, py = (x+sign*pitch/2, y) if horizontal else (x, y+sign*pitch/2)
                pads.append(box(px-pad_x, py-pad_y, px+pad_x, py+pad_y))
            if check_copper and any(copper_nets[k] != pad_net for pad, pad_net in zip(pads, (net, 'GND'))
                                    for k in copper.query(pad, predicate='dwithin', distance=CLEARANCE_MM)):
                continue
            return distance, angle, (x, y), outline
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pcb', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    board = pcbnew.LoadBoard(str(args.pcb))
    references = {f.GetReference(): f for f in board.GetFootprints()}
    anchors = {ref: mm(next(p for p in references[ref].Pads() if p.GetNumber() == '1').GetPosition()) for ref in TARGETS}
    output = {'pcb_sha256': hashlib.sha256(args.pcb.read_bytes()).hexdigest(),
              'region_mm': REGION, 'grid_mm': GRID_MM, 'radius_mm': LIMIT_MM, 'anchors_mm': anchors,
              'courtyard_clearance_mm': COURTYARD_MARGIN_MM, 'copper_clearance_mm': CLEARANCE_MM, 'packages': {}}
    shapes = {side: geometry(board, layer) for side, layer in SIDES.items()}
    for name, package in {'Vishay T58 W9': (3.10, 1.95, .74, .89, 1.79),
                          'Vishay T58 A0': (4.26, 2.30, 1.06, 1.19, 2.71)}.items():
        screens = {}
        for check_copper in (False, True):
            result = {}
            used = defaultdict(list)
            for ref, net in TARGETS.items():
                candidates = [(placement[0], side, placement) for side, data in shapes.items()
                              if (placement := placements_at(anchors[ref], net, data, package, used[side], check_copper))]
                if not candidates:
                    result[ref] = None
                    continue
                distance, side, (_, angle, center, outline) = min(candidates)
                used[side].append(outline)
                result[ref] = {'layer': side, 'center_mm': center, 'angle_deg': angle,
                               'center_distance_from_anchor_mm': round(distance, 3)}
            screens['pad_copper_and_courtyard' if check_copper else 'courtyard_only'] = result
        output['packages'][name] = {'length_width_pad_length_pad_width_pad_pitch_mm': package, **screens}
    args.output.write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
