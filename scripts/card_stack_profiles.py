"""Explicit card layer roles, independent of KiCad's numeric layer enums.

The historical six-layer card and the eight-layer routing candidate have
different inner-layer roles. Selecting a profile does not alter a board,
accept a factory stackup, or imply controlled impedance on inner layers.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class CardStackProfile:
    name: str
    copper_order: tuple
    ground: tuple
    core: str
    io: str
    adjacent_reference: tuple
    nonadjacent_projection: tuple = ()

    @property
    def routing(self):
        return tuple(layer for layer in self.copper_order if layer not in self.ground)

    def ids(self, board, names):
        return tuple(board.GetLayerID(name) for name in names)

    def reference_ids(self, board, *, include_nonadjacent=False):
        pairs = self.adjacent_reference
        if include_nonadjacent:
            pairs += self.nonadjacent_projection
        return {board.GetLayerID(a): board.GetLayerID(b) for a, b in pairs}


SIX_LAYER = CardStackProfile(
    'a3_6l', ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu'),
    ('In1.Cu', 'In4.Cu'), 'In2.Cu', 'In3.Cu',
    (('F.Cu', 'In1.Cu'), ('B.Cu', 'In4.Cu'),
     ('In2.Cu', 'In1.Cu'), ('In3.Cu', 'In4.Cu')),
)
EIGHT_LAYER = CardStackProfile(
    'a3_8l_custom_1oz_v1',
    ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu'),
    ('In1.Cu', 'In6.Cu'), 'In3.Cu', 'In4.Cu',
    (('F.Cu', 'In1.Cu'), ('B.Cu', 'In6.Cu'),
     ('In2.Cu', 'In1.Cu'), ('In5.Cu', 'In6.Cu')),
    # Another copper routing layer intervenes. These are spatial projections,
    # never adjacent-plane transmission-line or impedance qualifications.
    (('In3.Cu', 'In1.Cu'), ('In4.Cu', 'In6.Cu')),
)


def is_local_copper_zone(net, layer, name):
    """Distinguish a routed copper zone from a stackup plane."""
    if net == 'GND':
        return layer in ('F.Cu', 'B.Cu') and name.startswith('GND local fanout ')
    return net in ('CORE_1V1', 'IO_1V8') and name.startswith(f'{net} {layer} shaped feed ')


def card_profile(board, *, require_power_planes=False):
    count = board.GetCopperLayerCount()
    profiles = {6: SIX_LAYER, 8: EIGHT_LAYER}
    if count not in profiles:
        raise ValueError(f'Unsupported card copper-layer count: {count}')
    profile = profiles[count]
    actual = tuple(board.GetLayerName(layer)
                   for layer in board.GetEnabledLayers().CuStack())
    if actual != profile.copper_order:
        raise ValueError(f'Card physical copper order mismatch: {actual}')
    zones = [zone for zone in board.Zones() if not zone.GetIsRuleArea()]
    ground = {board.GetLayerName(zone.GetLayer()) for zone in zones
              if zone.GetNetname() == 'GND'
              and not is_local_copper_zone('GND', zone.GetLayerName(), zone.GetZoneName())}
    if ground != set(profile.ground):
        raise ValueError(f'Card ground-layer role mismatch: {ground}')
    for net, expected in (('CORE_1V1', profile.core), ('IO_1V8', profile.io)):
        actual = set()
        for zone in zones:
            if zone.GetNetname() != net:
                continue
            layer = board.GetLayerName(zone.GetLayer())
            if not is_local_copper_zone(net, layer, zone.GetZoneName()):
                actual.add(layer)
        if (actual or require_power_planes) and actual != {expected}:
            raise ValueError(f'{net} plane-layer role mismatch: {actual}')
    return profile
