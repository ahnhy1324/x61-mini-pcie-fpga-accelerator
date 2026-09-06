"""Requested eight-layer fabrication stack, not a factory-approved construction.

Historical six-layer generators remain in card_layout_rules. Conversion is
explicit, and review drawings always read the actual saved board instead.
"""
from card_stack_profiles import EIGHT_LAYER

DIELECTRICS = (
    (.0994, 'prepreg', '3313', 4.1),
    (.100, 'core', 'FR4', 4.23),
    (.120, 'prepreg', '2116', 4.45),
    (.100, 'core', 'FR4', 4.23),
    (.120, 'prepreg', '2116', 4.45),
    (.100, 'core', 'FR4', 4.23),
    (.0994, 'prepreg', '3313', 4.1),
)
NOMINAL_COPPER_MM = .035
NOMINAL_MASK_MM = .0152
NOMINAL_COPPER_DIELECTRIC_MM = 1.0188
NOMINAL_WITH_MASK_MM = 1.0492
FINISHED_CONTACT_MM = (1.00, .10)
PROCESS_CORNER = {'inner_copper_mm': .0249, 'outer_copper_mm': .028,
                  'via_wall_mm': .016, 'width_fraction': .95,
                  'temperature_C': 85}


def requested_eight_layer_stack():
    rows = ['(stackup',
            '(layer "F.SilkS" (type "Top Silk Screen"))',
            '(layer "F.Paste" (type "Top Solder Paste"))',
            '(layer "F.Mask" (type "Top Solder Mask") (thickness .0152) (epsilon_r 3.8))']
    for index, layer in enumerate(EIGHT_LAYER.copper_order):
        rows.append(f'(layer "{layer}" (type "copper") (thickness .035))')
        if index < len(DIELECTRICS):
            thickness, kind, material, dk = DIELECTRICS[index]
            rows.append(f'(layer "dielectric {index+1}" (type "{kind}") '
                        f'(thickness {thickness}) (material "{material}") (epsilon_r {dk}))')
    rows += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness .0152) (epsilon_r 3.8))',
             '(layer "B.Paste" (type "Bottom Solder Paste"))',
             '(layer "B.SilkS" (type "Bottom Silk Screen"))',
             '(copper_finish "Hard gold edge; body finish per manufacturing drawing")',
             '(dielectric_constraints yes))']
    return '\n'.join(rows)
