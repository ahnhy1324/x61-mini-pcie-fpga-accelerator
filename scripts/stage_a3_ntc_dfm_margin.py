"""Stage reviewed A3 NTC inner-land edits and a local IO_OK route adjustment."""

import argparse
from pathlib import Path
from zipfile import ZipFile

import pcbnew as pcb

from audit_card_environment import xy
from build_a3_ntc_rfq import PCB, OUTPUT as RFQ, json_bytes
from check_a3_ntc_routes import high_speed
from route_card_a3 import fill_zones_guarded, pad_keys, track_key


LANDS = {
    (114.1875, 111.855): {'In1.Cu': (.350, .381), 'In2.Cu': (.350, .372)},
    (103.05, 109.2125): {'In3.Cu': (.400, .430)},
    (117.92, 79.125): {'In4.Cu': (.400, .426)},
    (124.64, 93.45): {'In5.Cu': (.400, .426)},
}
IO_OK_BEFORE = [(103.425, 106.85), (103.45, 106.875), (103.45, 111.3), (103.75, 111.6)]
IO_OK_AFTER = [(103.425, 106.85), (103.464, 106.889), (103.464, 111.314), (103.75, 111.6)]


def stage(output, source):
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
    for center, edits in LANDS.items():
        via = vias[center]
        sizes = {name: pcb.ToMM(via.GetWidth(layer)) for name, layer in layers.items()}
        for name, (old, new) in edits.items():
            assert sizes[name] == old
            sizes[name] = new
        via.Padstack().SetMode(pcb.PADSTACK.MODE_CUSTOM)
        for name, layer in layers.items():
            via.SetWidth(layer, pcb.FromMM(sizes[name]))
        changes.append({'xy_mm': center, 'net': via.GetNetname(), 'layers': edits})

    route = []
    for (a, b), (m, n) in zip(zip(IO_OK_BEFORE, IO_OK_BEFORE[1:]), zip(IO_OK_AFTER, IO_OK_AFTER[1:]), strict=True):
        track, = [item for item in board.GetTracks()
                  if not isinstance(item, pcb.PCB_VIA) and item.GetLayer() == pcb.In3_Cu
                  and item.GetNetname() == 'IO_OK' and {xy(item.GetStart()), xy(item.GetEnd())} == {a, b}]
        assert pcb.ToMM(track.GetWidth()) == .125
        if xy(track.GetStart()) != a:
            m, n = n, m
        track.SetStart(pcb.VECTOR2I(*map(pcb.FromMM, m)))
        track.SetEnd(pcb.VECTOR2I(*map(pcb.FromMM, n)))
        route.append(track.m_Uuid.AsString())
    fill_zones_guarded(board)
    assert pads == pad_keys(board) and stable_speed == high_speed(board)
    after = {item.m_Uuid.AsString(): track_key(item) for item in board.GetTracks()}
    assert prior.keys() == after.keys() and {key for key in prior if prior[key] != after[key]} == set(route)
    pcb.SaveBoard(str(path), board)
    project.write_bytes(original_settings)
    (output / 'edits.json').write_bytes(json_bytes({'changes': changes, 'IO_OK': {'old': IO_OK_BEFORE,
                                                                                   'new': IO_OK_AFTER, 'width_mm': .125}}))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    cli.add_argument('--source', type=Path, default=RFQ)
    args = cli.parse_args()
    stage(args.output.resolve(), args.source)
