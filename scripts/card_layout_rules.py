"""Explicit A3 routing/DFM constraints and requested PCBWay custom 1 oz stack.

Outer reference gaps/core dielectrics retain the original JLC design geometry.
The central 2116 dielectric is 0.109 mm; all inner Cu is nominal 0.035 mm.
Use 0.0249 mm minimum inner Cu for process-corner PI, not the nominal value.
Metal-to-metal/model-with-mask sums are 1.0178/1.0482 mm, respectively.
Finished plated contact thickness must be 0.9..1.1 mm. This is a design
request; factory stack/material/impedance-coupon approval remains required.
See docs/card-stackup-selection.md and docs/card-fabrication-requirements.md.
"""
import copy

STACKUP = '''(stackup
  (layer "F.SilkS" (type "Top Silk Screen"))
  (layer "F.Paste" (type "Top Solder Paste"))
  (layer "F.Mask" (type "Top Solder Mask") (thickness 0.0152) (epsilon_r 3.8))
  (layer "F.Cu" (type "copper") (thickness 0.035))
  (layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1))
  (layer "In1.Cu" (type "copper") (thickness 0.035))
  (layer "dielectric 2" (type "core") (thickness 0.25) (material "FR4") (epsilon_r 4.23))
  (layer "In2.Cu" (type "copper") (thickness 0.035))
  (layer "dielectric 3" (type "prepreg") (thickness 0.109) (material "2116") (epsilon_r 4.45))
  (layer "In3.Cu" (type "copper") (thickness 0.035))
  (layer "dielectric 4" (type "core") (thickness 0.25) (material "FR4") (epsilon_r 4.23))
  (layer "In4.Cu" (type "copper") (thickness 0.035))
  (layer "dielectric 5" (type "prepreg") (thickness 0.0994) (material "3313") (epsilon_r 4.1))
  (layer "B.Cu" (type "copper") (thickness 0.035))
  (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.0152) (epsilon_r 3.8))
  (layer "B.Paste" (type "Bottom Solder Paste"))
  (layer "B.SilkS" (type "Bottom Silk Screen"))
  (copper_finish "Hard gold edge; body finish per manufacturing drawing")
  (dielectric_constraints yes))'''

def board_text(text):
    assert '(stackup' not in text, 'Do not overwrite a previously chosen stackup'
    return text.replace('(setup','(setup\n'+STACKUP,1)

def project_settings(project):
    r=project['board']['design_settings']['rules']
    r.update(min_clearance=.125,min_track_width=.1,min_via_diameter=.4,
        min_through_hole_diameter=.2,min_via_annular_width=.1,
        min_silk_clearance=.15,min_text_height=.8,min_text_thickness=.1)
    default=project['net_settings']['classes'][0]
    default.update(clearance=.125,track_width=.125,via_diameter=.4,via_drill=.2)
    classes=[]
    for name,width,gap in [('PCIE_GEN1_100R',.125,.20),('REFCLK_100R',.125,.20),('USB2_90R',.143,.15),('POWER',.5,.25),('LOCAL_SUPPLY',.3,.25)]:
        c=copy.deepcopy(default);c.update(name=name,priority=len(classes),diff_pair_width=width,diff_pair_gap=gap,track_width=width)
        classes.append(c)
    project['net_settings']['classes']=[default]+classes
    project['net_settings']['netclass_patterns']=[
        {'netclass':'PCIE_GEN1_100R','pattern':pat} for pat in ('*HOST_TX_*','*HOST_RX_*','*FPGA_TX_*')]+[
        {'netclass':'REFCLK_100R','pattern':pat} for pat in ('*REFCLK_*','*CLK_AC_*')]+[
        {'netclass':'USB2_90R','pattern':pat} for pat in ('*USB_DP*','*USB_DM*')]+[
        {'netclass':'POWER','pattern':pat} for pat in ('SLOT_3V3','SELECTED_3V3','VIN_PROTECTED','USB_VBUS_5V','USB_SWITCHED_5V','USB_MAIN_3V3','CORE_1V1','IO_1V8','RAW_2V5')]+[
        {'netclass':'LOCAL_SUPPLY','pattern':pat} for pat in ('AUX_2V5','SERDES_1V1','RX_1V1','TX_1V1','SERDES_2V5','USB_AUX3V3','USB_BRIDGE_5V','USB_FT3V3','USB_VPHY3V3','USB_VPLL3V3','USB_FT_VCCA1V8','USB_FT_CORE1V8')]
    return project

DRU='''(version 1)
(rule "TI DQN0004A solder-mask-defined internal copper lands"
  (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U13') && B.memberOfFootprint('U13')")
  (constraint clearance (min 0.11mm)))
(rule "Hirose recommended connector land to board cutout"
  (condition "A.Type == 'Pad' && A.memberOfFootprint('J3')")
  (constraint edge_clearance (min 0.20mm)))
(rule "A3 differential-pair skew 5 mil"
  (condition "A.NetClass == 'PCIE_GEN1_100R' || A.NetClass == 'REFCLK_100R'")
  (constraint skew (max 0.127mm) (within_diff_pairs)))
(rule "FT232H DP DM segment skew 5 mil"
  (condition "A.NetName == 'USB_DP' || A.NetName == 'USB_DM'")
  (constraint skew (max 0.127mm)))
(rule "A3 no unpaired high-speed layer jumps"
  (condition "A.NetClass == 'PCIE_GEN1_100R' || A.NetClass == 'REFCLK_100R' || A.NetClass == 'USB2_90R'")
  (constraint via_count (max 2)))
'''
