"""Stage reviewed A3 NTC inner via lands and constant-width track edits."""

import argparse
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import xy
from build_a3_ntc_rfq import PCB, SOURCE, json_bytes
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key


LANDS = {
    (114.1875, 111.855): {'In1.Cu': (.350, .381), 'In2.Cu': (.350, .372)},
    (103.05, 109.2125): {'In3.Cu': (.400, .430)},
    (117.92, 79.125): {'In4.Cu': (.400, .426)},
    (124.64, 93.45): {'In5.Cu': (.400, .426)},
    (125.338477, 98.838477): {'In5.Cu': (.400, .430)},
    (100.7625, 103.48): {'In4.Cu': (.400, .430)},
    (103.4575, 88.85): {'In2.Cu': (.400, .430)},
    (117.8, 98.8): {'In4.Cu': (.400, .430)},
    (115.5125, 91.85): {'In3.Cu': (.400, .430)},
    (118.4, 81.325): {'In2.Cu': (.400, .430)},
}
ROUTES = (
    ('In3.Cu', 'IO_OK', .125,
     [(103.425, 106.85), (103.45, 106.875), (103.45, 111.3), (103.75, 111.6)],
     [(103.425, 106.85), (103.464, 106.889), (103.464, 111.314), (103.75, 111.6)]),
    ('In5.Cu', 'SENSE_CORE_1V1', .125,
     [(123.38, 99.65), (124.605, 98.425), (125.48, 98.425), (125.755, 98.7), (125.755, 101.025)],
     [(123.38, 99.65), (124.640, 98.390), (125.480, 98.390), (125.755, 98.665), (125.755, 101.025)]),
    ('In4.Cu', 'SENSE_SERDES_2V5', .125,
     [(100.786, 102.5), (100.786, 102.948), (101.266, 103.428), (101.266, 106.644)],
     [(100.786, 102.5), (100.786, 102.913), (101.266, 103.393), (101.266, 106.644)]),
    ('In2.Cu', '/debug/LED_DONE_K', .100,
     [(103.2, 88.1), (103.25, 88.1), (104.35, 89.199999), (104.35, 90.55)],
     [(103.2, 88.1), (103.275, 88.1), (104.35, 89.175), (104.35, 90.55)]),
    ('In4.Cu', 'CORE_GROUP_OK', .100,
     [(117.72, 98.0), (117.41, 98.31), (117.41, 99.2), (117.36, 99.25)],
     [(117.72, 98.0), (117.395, 98.325), (117.395, 99.215), (117.36, 99.25)]),
    ('In3.Cu', 'FT_PWREN_N', .100,
     [(115.4, 91.1), (115.9, 91.6), (115.9, 91.85), (117.35, 93.3)],
     [(115.4, 91.1), (115.915, 91.615), (115.915, 91.865), (117.35, 93.3)]),
    ('In2.Cu', 'PG_CORE', .100,
     [(116.85, 81.95), (118.25, 81.95), (118.5, 81.7), (120.5, 81.7)],
     [(116.85, 81.95), (118.277, 81.95), (118.527, 81.7), (120.5, 81.7)]),
)


def stage(output, source, *, lands=LANDS, routes=ROUTES):
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if (name.startswith('Hardware/Card/') or name.startswith('review/3d/vendor/')) and not name.endswith('/'):
                archive.extract(name, output)
    path = output / PCB
    project = path.with_suffix('.kicad_pro')
    original_settings = project.read_bytes()
    pcb.GetSettingsManager().LoadProject(str(project))
    board = pcb.LoadBoard(str(path))
    layers = {board.GetLayerName(layer): layer for layer in board.GetEnabledLayers().CuStack()}
    vias = {xy(item.GetPosition()): item for item in board.GetTracks() if isinstance(item, pcb.PCB_VIA)}
    stable_speed = high_speed(board)
    pads = pad_keys(board)
    prior = {item.m_Uuid.AsString(): track_key(item) for item in board.GetTracks()}
    changes = []
    for center, edits in lands.items():
        via = vias[center]
        sizes = {name: pcb.ToMM(via.GetWidth(layer)) for name, layer in layers.items()}
        for name, (old, new) in edits.items():
            assert sizes[name] == old
            sizes[name] = new
        via.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for name, layer in layers.items():
            via.SetWidth(layer, pcb.FromMM(sizes[name]))
        changes.append({'xy_mm': center, 'net': via.GetNetname(), 'layers': edits})

    route_tracks = set()
    route_report = {}
    for layer, net, width, before, after in routes:
        assert before[0] == after[0] and before[-1] == after[-1]
        originals = []
        for a, b in zip(before, before[1:]):
            track, = [item for item in board.GetTracks()
                      if not isinstance(item, pcb.PCB_VIA) and item.GetLayer() == layers[layer]
                      and item.GetNetname() == net and {xy(item.GetStart()), xy(item.GetEnd())} == {a, b}]
            assert pcb.ToMM(track.GetWidth()) == width
            originals.append(track)
        if len(originals) != len(after) - 1:
            for track in originals:
                route_tracks.add(track.m_Uuid.AsString())
                board.Delete(track)
            originals = []
        for i, (m, n) in enumerate(zip(after, after[1:])):
            start, stop = [pcb.VECTOR2I(*map(pcb.FromMM, point)) for point in (m, n)]
            dx, dy = abs(stop.x - start.x), abs(stop.y - start.y)
            assert max(dx, dy) and min(dx, dy, abs(dx - dy)) <= 1, (net, m, n)
            if originals:
                track = originals[i]
                if xy(track.GetStart()) != before[i]:
                    start, stop = stop, start
            else:
                track = pcb.PCB_TRACK(board)
                track.SetLayer(layers[layer])
                track.SetNetCode(board.FindNet(net).GetNetCode())
                track.SetWidth(pcb.FromMM(width))
            track.SetStart(start)
            track.SetEnd(stop)
            if not originals:
                board.Add(track)
            route_tracks.add(track.m_Uuid.AsString())
        route_report[net] = {'layer': layer, 'old': before, 'new': after, 'width_mm': width}
    fill_zones_guarded(board)
    assert pads == pad_keys(board) and stable_speed == high_speed(board)
    after = {item.m_Uuid.AsString(): track_key(item) for item in board.GetTracks()}
    unchanged_before = {key: value for key, value in prior.items() if key not in route_tracks}
    unchanged_after = {key: value for key, value in after.items() if key not in route_tracks}
    assert unchanged_before == unchanged_after
    pcb.SaveBoard(str(path), board)
    project.write_bytes(original_settings)
    (output / 'edits.json').write_bytes(json_bytes({'changes': changes, 'routes': route_report}))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    cli.add_argument('--source', type=Path, default=SOURCE, help='Original NTC native layout before local DFM edits')
    args = cli.parse_args()
    stage(args.output.resolve(), args.source)
