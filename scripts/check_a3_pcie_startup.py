"""Audit the A3 and B1 startup paths or evaluate synchronized bring-up timestamps."""

import argparse
import csv
import hashlib
from io import BytesIO, StringIO
import json
from math import isclose, isfinite
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from audit_b1_perst_release import EXACT as B1_RESET_NETS, REQUIRED as B1_RESET_SUPPLIES, audit as audit_b1_reset
from check_card_core_monitor_connectivity import read_netlist
from card_power_design import threshold_limits
from b1_mini_startup import CONTROL, EXTRA, gate_capture, thresholds, timer
from check_card_direct_monitor import resistance_corner, startup_timing, threshold_from_resistances


ROOT = Path(__file__).resolve().parents[1]
PROJECTS = {
    'A3': ROOT / 'hardware/x61_accel_a3/x61_accel',
    'B1': ROOT / 'hardware/b1-12v-monitor/pcie_interface_bench',
}
A3_QUOTE = ROOT / 'review/a3-60r-first-article-rfq.zip'
A3_NTC_QUOTE = ROOT / 'review/a3-ntc-push-pull/A3-NTC-FIRST-ARTICLE-RFQ.zip'
B1_ENGINEERING = ROOT / 'review/b1-12v-monitor/B1.10-CEM-ENGINEERING.zip'
B1_11 = ROOT / 'review/b1-cem-release-timer/B1.11-POPULATION-OPTIONS.zip'
B1_PREFIX = 'MINI-3V3-CEM-AUX/'
SPI_NETS = {
    'SPI_CLK_SRC': 'R16.1 R24.2 U1.U3',
    '/configuration/SPI_CLK': 'R16.2 U6.6',
    '/configuration/SPI_IO0': 'U1.W2 U6.5',
    '/configuration/SPI_IO1': 'U1.V2 U6.2',
    'SPI_IO2': 'R25.2 U1.Y2 U6.3',
    'SPI_IO3': 'R26.2 U1.W1 U6.7',
}
CFG_LOW_RESISTOR_MPN = 'RC0402FR-07470RL'
CFG_LOW_REFS = ('R17', 'R19')
COMPACT_FLASH_MPN = 'W25Q32JWUUIQ'
FAST_CT_MPN = 'GRM0335C1E331GA01D'
FAST_CT_VALUE = '330p 25V C0G 2%'
FAST_CT_REFS = ('C140', 'C143', 'C146')
SPI_PULLUP_MPN = 'RC0402FR-0710KL'
A3_QUOTE_BEADS = ('FB3', 'FB4', 'FB5')
CAPACITORS = {
    'CT_VIN_MONITOR': ('U20.4', {
        'C147': ('GRM1555C1H222GA01D', 2200), 'C166': ('GRM1555C1H682GE01D', 6800)}),
    'CT_U20_1': ('U20.5', {'C140': ('GRM0335C1H102JE01D', 1000)}),
    'CT_SERDES_AUX_MONITOR': ('U20.3', {'C146': ('GRM0335C1H102JE01D', 1000)}),
    'CT_U20_4': ('U20.2', {'C143': ('GRM0335C1H102JE01D', 1000)}),
    'CT_CORE_GROUP': ('U43.7', {'C144': ('GRT1555C1H471FA02D', 470)}),
    'CT_U8_RESET': ('U8.3', {'C152': ('GRT1555C1H131FA02D', 130)}),
}
DIVIDERS = (
    ('IO_1V8', 'NT1', 'U20.10', ('R100',), 'R101'),
    ('VIN_PROTECTED', 'NT8', 'U20.9', ('R114',), 'R115'),
    ('CORE_1V1', None, 'U43.14', ('R102',), 'R103'),
    ('SERDES_1V1', 'NT3', 'U43.15', ('R104',), 'R105'),
    ('RX_1V1', 'NT5', 'U43.16', ('R108', 'R164'), 'R109'),
    ('TX_1V1', 'NT6', 'U43.13', ('R110',), 'R111'),
    ('AUX_2V5', 'NT4', 'U20.7', ('R106',), 'R107'),
    ('SERDES_2V5', 'NT7', 'U20.8', ('R112',), 'R113'),
)
A3_NETS = {
    '/CLKREQ_N': 'J1.7 R3.1',
    '/REFCLK_P': 'J1.13 C3.1 R1.1',
    '/REFCLK_N': 'J1.11 C4.1 R2.1',
    '/FPGA_TX_P': 'U1.W4 C1.1',
    '/FPGA_TX_N': 'U1.W5 C2.1',
    '/HOST_RX_P': 'C1.2 J1.25',
    '/HOST_RX_N': 'C2.2 J1.23',
    '/HOST_TX_P': 'J1.33 U1.Y5',
    '/HOST_TX_N': 'J1.31 U1.Y6',
    '/CLK_AC_P': 'C3.2 U1.Y11',
    '/CLK_AC_N': 'C4.2 U1.Y12',
    'GND': 'R1.2 R2.2 R3.2 R5.2 R13.2 R17.1 R19.1 U2.2 U2.8 U8.5 U8.7 U20.6 U42.2 U42.4 U43.3 U43.6 U43.17 '
           'U44.1 U44.2 C169.2',
    'VIN_PROTECTED': 'C151.1 TP7.1 U2.6 R116.1 R117.1 R118.1 R119.1 R167.1 U20.1 U20.14 U22.14 '
                     'U42.1 U42.5 U42.6 U43.1 U43.2 U43.4 U44.6 C169.1 U8.1',
    '/power/ILIM': 'R13.1 U2.9',
    'SELECTED_3V3': 'TP33.1 R15.1 U2.1 U2.5',
    'INPUT_FAULT_N': 'TP6.1 R15.2 U2.4',
    'THERMAL_FAULT_H': 'U42.3 U44.3 R167.2',
    'unconnected-(U44-CT-Pad5)': 'U44.5',
    'SENSE_VIN_PROTECTED': 'U20.9 R114.2 R115.1',
    'IO_1V8': 'TP9.1 U6.8 U7.5 U8.2 R4.1 R18.1 R20.1 R21.1 R22.1 R23.1',
    'CORE_1V1': 'TP8.1 C71.1',
    'RAW_2V5': 'TP10.1',
    'MONITOR_PG_REF': 'U43.8 U43.9 U43.10 U43.11 U43.12',
    'INPUT_OK': 'R116.2 TP35.1 U20.16 U44.4 U4.1 U22.1',
    'IO_OK': 'R117.2 TP36.1 U20.15 U22.2',
    'CORE_EN': 'R120.1 U22.3 U22.4 U3.1',
    'CORE_GROUP_OK': 'R118.2 TP37.1 U43.5 U22.5',
    'AUX_EN': 'R121.1 U22.6 U22.9 U5.1',
    'AUX_GROUP_OK': 'R119.2 TP38.1 U20.17 U20.18 U22.10',
    'ALL_RAILS_OK': 'R122.1 TP5.1 U22.8 U8.4',
    'PROGRAM_N': 'R20.2 U8.6 TP1.1 U1.W3',
    'INIT_N': 'R21.2 TP2.1 U1.V3',
    'DONE': 'R22.2 TP3.1 U1.Y3 U10.1',
    'PERST_N': 'J1.22 R5.1 U7.2',
    'PERST_1V8_N': 'R4.2 U7.4 U1.R1',
    'SPI_CS_N': 'R23.2 U6.1 U1.R2',
    'CFG0': 'R19.2 U1.U4',
    'CFG1': 'R18.2 U1.T4',
    'CFG2': 'R17.2 U1.R4',
}
A3_EXACT = {
    '/CLKREQ_N', '/REFCLK_P', '/REFCLK_N', '/CLK_AC_P', '/CLK_AC_N',
    '/HOST_RX_P', '/HOST_RX_N', '/HOST_TX_P', '/HOST_TX_N', '/FPGA_TX_P', '/FPGA_TX_N',
    'MONITOR_PG_REF', 'INPUT_OK', 'IO_OK', 'CORE_EN', 'CORE_GROUP_OK', 'AUX_EN',
    'AUX_GROUP_OK', 'PROGRAM_N', 'INIT_N', 'DONE', 'PERST_N', 'PERST_1V8_N', 'SPI_CS_N',
    'THERMAL_FAULT_H', 'INPUT_FAULT_N', '/power/ILIM', 'unconnected-(U44-CT-Pad5)', 'SENSE_VIN_PROTECTED',
}
MPNS = {
    'U1': 'LFE5UM-25F-8BG381C', 'U2': 'TPS259470ARPWR', 'U6': 'W25Q32JWZPIQ', 'U7': 'SN74LVC1G07DCKR',
    'U8': 'TPS3808G18DRVR', 'U20': 'TPS386000RGPR', 'U22': 'SN74HCS08PWR',
    'U42': 'TMP303CDRLR', 'U43': 'LTC2962HUD#PBF', 'U44': 'TPS3898ADRYR',
}
THERMAL_SENSOR_PINS = 'C151.1 R167.1 U42.1 U42.5 U42.6'
THERMAL_WINDOW_PINS = {
    'THERMAL_1V8': f'{THERMAL_SENSOR_PINS} C171.1 R168.1 U45.1',
    'THERMAL_UV_SENSE': 'R168.2 R169.1 U46.4',
    'THERMAL_OV_SENSE': 'R169.2 R170.1 U46.3',
}
NTC_ONLY_NETS = {
    'CT_THERMAL_OK': 'C171.1 U44.5',
    'THERM_NTC': 'C170.1 R167.2 R172.2 TH1.1 U45.3 U45.6',
    'THERM_COOL': 'R172.1 R178.1 U44.3 U45.1',
    'THERM_WARM': 'R177.1 R179.1 U44.1 U45.7',
    'THERM_HOT_REF': 'R173.2 R174.1 U45.2',
    'THERM_COLD_REF': 'R175.2 R176.1 R177.2 U45.5',
}
PROFILES = {
    'x61_mini_a3': (1.0, True),
    'b1_mini_a3': (1.0, True),
    'b1_mini_reference': (1.0, False),
    'b1_cem_reference': (100.0, False),
}
CYCLES = {'cold', 'power_cycle', 'brownout', 'thermal_recovery', 'warm'}
TIME_FIELDS = (
    'connector_power_valid_ms', 'vin_at_1p4v_ms', 'input_ok_ms', 'io_ok_ms',
    'core_group_ok_ms', 'aux_group_ok_ms', 'all_rails_ok_ms', 'flash_1p7v_ms',
    'program_release_ms', 'init_release_ms', 'spi_cs_first_low_ms', 'done_release_ms',
    'clkreq_assert_ms', 'refclk_valid_ms', 'host_perst_release_ms',
    'endpoint_perst_release_ms', 'detect_ms', 'flash_below_0p8v_duration_ms',
)
CSV_FIELDS = ('run_id', 'profile', 'cycle', 'capture', 'interval_error_ms', 'detect_method',
              'enumerated', *TIME_FIELDS)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dnp_refs(xml):
    return {comp.get('ref') for comp in ElementTree.fromstring(xml).findall('./components/comp')
            if comp.find("property[@name='dnp']") is not None}


def pin_names(pins):
    return {'.'.join(pin) for pin in pins}


def require_pins(nets, name, pins, *, exact=False):
    expected = set(pins.split()) if isinstance(pins, str) else set(pins)
    actual = pin_names(nets.get(name, ()))
    if expected - actual or (exact and actual != expected):
        raise ValueError(f'{name}: expected {sorted(expected)}, observed {sorted(actual)}')
    return sorted(expected)


def resistance(parts, ref):
    token = parts[ref][0].split()[0]
    if token.endswith('k'):
        return 1000 * float(token[:-1])
    return float(token.removesuffix('R'))


def trimmed_leg(r, tolerance, shunt):
    # Assembly shift includes 50 milliohms per part, including the shunt.
    nominal = 1 / (1 / r + 1 / shunt)
    error = max(abs(1 / (1 / (r * (1 + a * tolerance) + a * .05) +
                         1 / (shunt * (1 + a * .028) + a * .05)) / nominal - 1)
                for a in (-1, 1))
    return nominal, error


def aux_monitor_limits(shunt=332000):
    bottom, error = trimmed_leg(2000, .000925, shunt)
    return threshold_limits(10000, bottom, .000925 + .05 / 10000, error)


def divider_thresholds(parts, upper, lower, *, u20):
    # Reuse the project's 65 K screen with a 0.05% + 0.05 ohm
    # solder-shift allocation per resistor. This is a design budget.
    def corner(ref, sign):
        _, tolerance, tcr = parts[ref][0].split()
        return resistance_corner(resistance(parts, ref), float(tolerance.removesuffix('%')),
                                 float(tcr.removesuffix('ppm')), sign)

    rtop, rbottom = sum(resistance(parts, ref) for ref in upper), resistance(parts, lower)
    if u20:
        return threshold_limits(rtop, rbottom,
                                top_error=corner(upper[0], 1) / rtop - 1,
                                bottom_error=corner(lower, 1) / rbottom - 1)
    limits = {}
    for sign, key in ((-1, 'minimum_fall'), (1, 'maximum_fall')):
        limits[key] = threshold_from_resistances(sum(corner(ref, sign) for ref in upper),
                                                corner(lower, -sign), sign)
    return {'nominal_fall': .5 * (1 + rtop / rbottom), **limits,
            'maximum_release': limits['maximum_fall']}


def check_ntc(parts, dnp, expected, *, r173_rework=False):
    from a3_ntc_thermal_model import CMP, FILTER_MPN, MON, RESISTORS, THERMISTOR, analyze

    devices = {'U44': MON, 'U45': CMP, 'TH1': THERMISTOR, 'C170': FILTER_MPN, 'C171': FILTER_MPN}
    for ref, mpn in devices.items():
        if ref in dnp or parts[ref][2] != mpn:
            raise ValueError(f'{ref}: expected fitted {mpn} in NTC protection')
    for ref, (_, mpn, ohms, _, _) in RESISTORS.items():
        if ref == 'R173' and r173_rework:
            mpn, ohms = 'RT0402BRD0771K5L', 71500
        if ref in dnp or parts[ref][2] != mpn or resistance(parts, ref) != ohms:
            raise ValueError(f'{ref}: unexpected NTC resistance or fitted component')
    for ref in ('C170', 'C171'):
        if parts[ref][0] != '330p 50V C0G 1%':
            raise ValueError(f'{ref}: expected the 330 pF ±1% NTC protection capacitor')
    expected['GND'] = set(expected['GND'].split()) - {'U42.2', 'U42.4', 'U44.1'}
    expected['GND'].update('C151.2 C170.2 C171.2 TH1.2 U45.4 U45.9 R174.2 R176.2 R178.2 R179.2'.split())
    expected['VIN_PROTECTED'] = set(expected['VIN_PROTECTED'].split()) - {'U42.1', 'U42.5', 'U42.6'}
    expected['VIN_PROTECTED'].update('U45.8 R173.1 R175.1'.split())
    for retired in ('THERMAL_FAULT_H', 'unconnected-(U44-CT-Pad5)'):
        del expected[retired]
    expected.update(NTC_ONLY_NETS)
    return analyze(hot_feedback_ohms=resistance(parts, 'R172'), hot_divider_top_ohms=resistance(parts, 'R173'))


SMALL_LOT_PARTS = {
    'U1': 'LFE5UM-25F-7BG381I', 'R9': 'ERA-2ARB8661X',
    'R104': 'TNPW04022K70BYEP', 'R105': 'TNPW04022K40BYEP',
    'R110': 'TNPW04022K70BYEP', 'R111': 'TNPW04022K40BYEP',
}


def inspect_a3(nets, parts, dnp, *, require_updated_straps=True, r173_rework=False, small_lot=False,
               aux_trim=False, aux_ramp=False):
    compact_flash = (parts['U6'][2] or parts['U6'][0]) == COMPACT_FLASH_MPN
    ntc = 'TH1' in parts
    mpns = {**MPNS, 'U6': COMPACT_FLASH_MPN} if compact_flash else MPNS
    if ntc:
        if 'U42' in parts or ('U46' in parts and not aux_ramp):
            raise ValueError('Mixed A3 thermal protection assemblies')
        mpns = {ref: mpn for ref, mpn in mpns.items() if ref != 'U42'}
        mpns['U44'] = 'TPS3897ADRYR'
    if small_lot:
        if not ntc or not compact_flash or r173_rework or set(SMALL_LOT_PARTS) & dnp:
            raise ValueError('Small-lot analysis requires the fitted NTC alternate population')
        if any(parts[ref][2] != 'GRM0335C1H102JE01D' for ref in FAST_CT_REFS):
            raise ValueError('Small-lot release requires the three 1 nF timers')
        for ref, ohm in [('R9', 8660), ('R104', 2700), ('R105', 2400), ('R110', 2700), ('R111', 2400)]:
            if resistance(parts, ref) != ohm or parts[ref][0].split()[1:] != ['0.10%', '10ppm']:
                raise ValueError(f'{ref}: incorrect small-lot resistor specification')
        mpns.update(SMALL_LOT_PARTS)
    gated = aux_ramp and 'C173' in parts
    if gated:
        mpns.update(U7='74AUP1G07GW,125', R5='RC0402FR-07560KL')
        if {'U7', 'C5', 'R4', 'R5'} & dnp:
            raise ValueError('Incomplete PERST# assembly')
    for ref, mpn in mpns.items():
        value, _, fitted_mpn = parts[ref]
        if (fitted_mpn or value) != mpn:
            raise ValueError(f'{ref}: expected {mpn}, observed {fitted_mpn or value}')
    if gated and ('R3' in parts or 'Q1' in dnp or parts.get('Q1', ('', '', ''))[2] != 'SSM3K15ACT,L3F'):
        raise ValueError('Incorrect open-drain CLKREQ assembly')
    if not {'R1', 'R2'} <= dnp or any(ref in dnp for ref in ('C1', 'C2', 'C3', 'C4', 'R3')):
        raise ValueError('A3 requires fitted coupling capacitors and CLKREQ circuit, with R1/R2 unpopulated')
    if any(parts[ref][0].split()[0] != '100n' for ref in ('C1', 'C2', 'C3', 'C4')):
        raise ValueError('A3 expects 100 nF for each data TX and reference clock coupling capacitor')
    for ref, expected in {'R1': 49.9, 'R2': 49.9, 'R3': 0, 'R4': 4700, 'R5': 560000 if gated else 100000,
                          'R13': 3920, 'R15': 10000, 'R20': 10000, 'R23': 4700,
                          'R116': 91000, 'R117': 100000, 'R118': 100000, 'R119': 100000,
                          'R167': 180000 if ntc else 100000}.items():
        if gated and ref == 'R3':
            continue
        if resistance(parts, ref) != expected:
            raise ValueError(f'{ref}: expected {expected} ohms')
    expected = dict(A3_NETS)
    if gated:
        expected['/CLKREQ_N'] = 'J1.7 Q1.3'
        expected['GND'] = expected['GND'].replace('R3.2 ', 'Q1.2 ', 1)
        expected['IO_1V8'] = expected['IO_1V8'].replace('U7.5 ', '')
        expected['SLOT_3V3'] = 'U7.5 C5.1 Q1.1 J1.2 J1.24 J1.39 J1.41 J1.52 C134.1 U33.3 U33.5 R134.1'
    if aux_ramp:
        if not ntc or not aux_trim or small_lot or dnp.intersection({'U46', 'C172', 'R183', 'R14'}):
            raise ValueError('Ramp trial requires the complete NTC AUX assembly')
        adjustable = 'C173' in parts or 'R184' in parts
        population = {'U46': 'TPS22998RYZR', 'C172': 'GRM1555C1H682GE01D', 'R183': 'RC0201FR-074K7L'}
        if adjustable:
            population = dict(U46='TPS22997RYZR', C173='GRM1555C1H103JE01D', R14='RC0402FR-0710KL',
                              U47='TPS3895ADRYR', C172='GRM0335C1H101GA01D', C174='GRM033R61A104ME15D')
            if dnp.intersection(population) or {'R183','R184'}.intersection(parts):
                raise ValueError('Incomplete U47 timer or residual U46 gate divider')
        if resistance(parts, 'R14') != (10000 if adjustable else 100000):
            raise ValueError('Unexpected R14 PG pull-up')
        for ref, mpn in population.items():
            if parts.get(ref, ('', '', ''))[2] != mpn:
                raise ValueError(f'{ref} must be {mpn}')
        expected.update({'RAW_2V5':'L3.2 R11.1 C15.1 C17.1 C18.1 U46.1 U46.2 U46.3 U46.4',
                         'RAMP_2V5':'TP10.1 FB1.1 FB2.1 U46.6 U46.7 U46.8',
                         '/filters/AUX_GATE':'R183.2 C172.1 U46.10', 'PG_AUX':'R14.2 U5.2 R183.1'})
        if adjustable:
            if parts['C23'][2] != 'GRM188Z71A106KA73D' or 'C23' in dnp:
                raise ValueError('R4 AUX requires the specified C23 bulk capacitor')
            expected['RAW_2V5'] = 'L3.2 R11.1 C15.1 C17.1 C18.1 U46.1 U46.2 U46.3'
            expected['/filters/AUX_GATE'] = 'U47.4 U46.10'
            expected['PG_AUX'] = 'U5.2 R14.2 U47.3'
            require_pins(nets, '/filters/CT_AUX_PG', 'C172.1 U47.5', exact=True)
            require_pins(nets, 'SELECTED_3V3', 'U47.1 U47.6 C174.1')
            require_pins(nets, '/filters/AUX_CT', 'C173.1 U46.9', exact=True)
            require_pins(nets, 'unconnected-(U46-PG-Pad4)', 'U46.4', exact=True)
            require_pins(nets, 'GND', 'C172.2 U46.5 C173.2 U47.2 C174.2')
        else:
            require_pins(nets, 'GND', 'C172.2 U46.5 U46.9')
        require_pins(nets, 'IO_1V8', 'R14.1')
    thermal_window = not ntc and ('U45' in parts or 'U46' in parts)
    if r173_rework and not aux_trim and (not ntc or any(
            parts[ref][2] != 'GRM0335C1H102JE01D' for ref in FAST_CT_REFS)):
        raise ValueError('R173 rework requires the 1 nF NTC first article or the complete AUX evaluation build')
    ntc_thermal = check_ntc(parts, dnp, expected, r173_rework=r173_rework) if ntc else None
    if thermal_window:
        from stage_a3_thermal_window import LOADED_RESISTORS, RESISTORS, thresholds as window_thresholds

        thermal_parts = {
            'U45': 'LP5912Q1.8DRVRQ1', 'U46': 'TPS3700DSER',
            'C170': 'GRM155R61A106ME21D',
            'C171': 'GRM155R61A106ME21D', 'C172': 'C0402C104K8RACTU',
        }
        for ref, mpn in thermal_parts.items():
            if ref not in parts or parts[ref][2] != mpn or ref in dnp:
                raise ValueError(f'{ref}: expected fitted {mpn} in the U46 thermal window')
        for thermal_divider in (RESISTORS, LOADED_RESISTORS):
            if all(ref in parts and ref not in dnp and parts[ref][2] == mpn
                   and isclose(resistance(parts, ref), ohms, abs_tol=1e-6)
                   for ref, ohms, mpn in thermal_divider):
                break
        else:
            raise ValueError('Unexpected U46 divider parts or values')
        direct_supply_pins = set(THERMAL_SENSOR_PINS.split())
        if direct_supply_pins & pin_names(nets.get('VIN_PROTECTED', ())):
            raise ValueError('U46 sensor load and pickup must be supplied by the 1.8 V LDO')
        expected['VIN_PROTECTED'] = set(expected['VIN_PROTECTED'].split()) - direct_supply_pins
        expected['VIN_PROTECTED'].update('C170.1 C172.1 U45.4 U45.6 U46.2'.split())
        expected['INPUT_OK'] += ' U45.3 U46.1 U46.6'
        expected['GND'] += ' C151.2 C170.2 C171.2 C172.2 R170.2 U45.2 U45.5 U45.7 U46.5'
        expected.update(THERMAL_WINDOW_PINS)

    exact_nets = A3_EXACT | THERMAL_WINDOW_PINS.keys() | NTC_ONLY_NETS.keys()
    if aux_ramp:
        exact_nets |= {'RAW_2V5', 'RAMP_2V5', '/filters/AUX_GATE', 'PG_AUX'}
    connections = {net: require_pins(nets, net, pins, exact=net in exact_nets)
                   for net, pins in expected.items()}
    spi_nets = dict(SPI_NETS)
    if compact_flash:
        spi_nets['/configuration/SPI_IO0'] += ' R170.2'
        spi_nets['/configuration/SPI_IO1'] += ' R171.2'
        require_pins(nets, 'IO_1V8', 'R170.1 R171.1')
        require_pins(nets, 'GND', 'U6.9')
        for ref in ('R25', 'R26', 'R170', 'R171'):
            if ref in dnp or (resistance(parts, ref), parts[ref][2]) != (10000, SPI_PULLUP_MPN):
                raise ValueError(f'{ref}: expected fitted 10 kΩ Master SPI pull-up')
    for net, pins in spi_nets.items():
        connections[net] = require_pins(nets, net, pins, exact=True)
    require_pins(nets, 'GND', 'U6.4 R17.1 R19.1')
    require_pins(nets, 'IO_1V8', 'R18.1 R23.1 R24.1 R25.1 R26.1')
    straps = [('R16', 33), ('R18', 4700), ('R24', 1000)]
    if not compact_flash:
        straps.extend((('R25', 4700), ('R26', 4700)))
    for ref, expected_ohms in straps:
        if ref in dnp or resistance(parts, ref) != expected_ohms:
            raise ValueError(f'{ref}: SPI configuration strap or termination differs')
    for ref in CFG_LOW_REFS:
        if require_updated_straps and (ref in dnp or
                                       (resistance(parts, ref), parts[ref][2]) != (470, CFG_LOW_RESISTOR_MPN)):
            raise ValueError(f'{ref}: expected fitted 470 Ω CFGMDN pull-down')
    if aux_trim:
        if (not ntc or small_lot
                or any(parts[r][2] != FAST_CT_MPN for r in FAST_CT_REFS)
                or parts.get('R180', ('', '', ''))[2] != ('RC0201FR-07316KL' if aux_ramp and not adjustable else 'RC0201FR-07348KL')
                or parts['R12'][2] != 'RNCF0402TKW3K09'
                or dnp.intersection({'R180', 'R11', 'R12'})):
            raise ValueError('Expected the 330 pF AUX evaluation assembly')
        require_pins(nets, '/power/FB_U5', 'R11.2 R12.1 R180.1 C15.2 U5.3', exact=True)
        require_pins(nets, 'GND', 'R180.2 R12.2')
    fast_ct = any(parts[ref][2] == FAST_CT_MPN for ref in FAST_CT_REFS)
    if fast_ct and (not compact_flash or thermal_window):
        raise ValueError('330 pF timer trial requires the compact-flash A3 without a TPS3700 thermal window')
    downstream_nf, downstream_tolerance = (.330, .02) if fast_ct else (1, .05)
    timing_parts = {}
    for net, (pin, capacitors) in CAPACITORS.items():
        connections[net] = require_pins(nets, net, {pin, *(f'{ref}.1' for ref in capacitors)}, exact=True)
        for ref, (mpn, pf) in capacitors.items():
            if aux_ramp and adjustable and ref == 'C144':
                mpn, pf = 'GRM1555C1H221FA01D', 220
                if parts[ref][0] != '220p C0G 1%':
                    raise ValueError('Check U43 RT population for R4.10')
            if aux_ramp and ref == 'C147':
                mpn, pf = 'GRM1555C1H102GA01D', 1000
                if parts[ref][0] != '1n 50V C0G 2%':
                    raise ValueError('C147 must be 1 nF in RAMP R2')
            if fast_ct and ref in FAST_CT_REFS:
                mpn, pf = FAST_CT_MPN, 330
                if parts[ref][0] != FAST_CT_VALUE:
                    raise ValueError(f'{ref}: expected value {FAST_CT_VALUE}, observed {parts[ref][0]}')
            require_pins(nets, 'GND', {f'{ref}.2'})
            if parts[ref][2] != mpn:
                raise ValueError(f'{ref}: expected {mpn}, observed {parts[ref][2]}')
            if (ref in dnp) != (ref == 'C166'):
                raise ValueError(f'{ref}: unexpected assembly status')
            timing_parts[ref] = {'part': mpn, 'capacitance_pf': pf, 'net': net, 'fitted': ref not in dnp}
    dividers = {}
    for rail, tie, pin, upper, lower in DIVIDERS:
        if dnp.intersection((*upper, lower)):
            raise ValueError(f'{rail}: the voltage divider must be fitted')
        sense = f'SENSE_{rail}'
        shunt = {'R107': 'R181', 'R113': 'R182'}.get(lower) if aux_trim else None
        taps = {pin, f'{upper[-1]}.2', f'{lower}.1'}
        if shunt:
            if (not ntc or small_lot or not fast_ct or shunt in dnp
                    or parts[shunt][2] != 'RC0201FR-07332KL' or resistance(parts, shunt) != 332000
                    or parts[upper[0]][2] != 'RNCF0402TKY10K0' or parts[lower][2] != 'RNCF0402TKY2K00'):
                raise ValueError(f'{sense}: incompatible AUX evaluation assembly')
            taps.add(f'{shunt}.1')
            require_pins(nets, 'GND', {f'{shunt}.2'})
        require_pins(nets, sense, taps, exact=True)
        require_pins(nets, 'GND', {f'{lower}.2'})
        if tie:
            require_pins(nets, rail, {f'{tie}.1'})
            require_pins(nets, f'KELVIN_{rail}', {f'{tie}.2', f'{upper[0]}.1'}, exact=True)
        else:
            require_pins(nets, rail, {f'{upper[0]}.1'})
        if len(upper) == 2:
            require_pins(nets, f'Net-({upper[0]}-Pad2)', {f'{upper[0]}.2', f'{upper[1]}.1'}, exact=True)
        if shunt:
            if (resistance(parts, upper[0]), resistance(parts, lower)) != (10000, 2000):
                raise ValueError(f'{sense}: incorrect AUX divider')
            thresholds = aux_monitor_limits()
        else:
            thresholds = divider_thresholds(parts, upper, lower, u20=pin.startswith('U20.'))
        dividers[rail] = {'sense_pin': pin, 'pickup': tie or 'CORE_1V1, R102.1',
                          'upper': {ref: resistance(parts, ref) for ref in upper},
                          'lower': {r: resistance(parts, r) for r in ([lower, shunt] if shunt else [lower])},
                          'nominal_fall_v': thresholds['nominal_fall'],
                          'corner_fall_v': [thresholds['minimum_fall'], thresholds['maximum_fall']],
                          'corner_release_max_v': thresholds['maximum_release']}
    input_cap_nf = sum(row['capacitance_pf'] for row in timing_parts.values()
                       if row['net'] == 'CT_VIN_MONITOR' and row['fitted']) / 1000
    timing = startup_timing(nets, supervisor_mr_pin='4', input_nominal_nF=input_cap_nf,
                            downstream_nominal_nF=downstream_nf, downstream_tolerance=downstream_tolerance,
                            rt_pf=timing_parts['C144']['capacitance_pf'])
    del timing['tmp302_typical_startup_ms']
    sensor_valid_min, sensor_valid_max = 20, 35  # TMP303 짠7.5, after U42 VS crosses 1.4 V.
    later_stages = timing['serial_subtotal_with_u43_estimate_ms'] - timing['u20_input_model_max_ms']
    # The clocks run in parallel and start at different voltage thresholds. This
    # comparison aligns their start times and excludes U44 propagation/settling.
    thermal_hold_ms = sensor_valid_max
    if ntc:
        thermal_hold_ms = (ntc_thermal['comparator_por_after_2p4_V_ms']
                           + ntc_thermal['open_sensor_fixed_rail_rc_screen_ms']
                           + ntc_thermal['u44_ct_charge_screen_ms'][1])
    aligned_subtotal = max(thermal_hold_ms, timing['u20_input_model_max_ms']) + later_stages
    # Keep prior boards reproducible against the archived B1.11 comparison.
    sizes = (4.45, 5.42)
    if aux_ramp and adjustable:
        from a3_config_transfer import MEGABITS
        sizes = MEGABITS
    quad_examples = [bits / (62 * .8 * 4) * 1000 for bits in sizes]
    comparison = [aligned_subtotal + 1 + flash for flash in quad_examples]
    result = {
        'connections': connections, 'timing_parts': timing_parts, 'undervoltage_dividers': dividers,
        'configuration_straps': {'CFGMDN_2_to_0': '010', 'mode': 'Master SPI',
                                 'low_nominal_ohm': {ref: resistance(parts, ref) for ref in CFG_LOW_REFS},
                                 '470_ohm_part_positive_corner_ohm': round(470 * (1 + .01 + 65*.0001), 3),
                                 'lattice_requires_below_ohm': 500},
        'divider_corner_basis': 'Fitted resistance and schematic tolerance/TCR, 65 K excursion, '
                                '0.05% + 0.05 ohm solder-shift allowance per element, comparator '
                                'threshold and sense current. Excludes spatial PCB voltage drops and transient filtering.',
        'overvoltage': {'U20_SENSE4H': 'grounded', 'U43_inputs': 'four +ADJ undervoltage channels',
                        'U2_OVLO': 'grounded', 'independent_board_cutoff': False,
                        'VIN_PROTECTED_operating_ceiling_v': 3.6,
                        'voltage_ceiling_basis': 'TMP303C recommended operating supply maximum'},
        'timer_model_ms': {
            **{key: value for key, value in timing.items() if not key.startswith('serial_subtotal')},
            'u20_nominal_from_eq8_ct2_ct1_aux_parallel_ms': [
                .5 + c / .242 for c in (input_cap_nf, downstream_nf, downstream_nf)
            ],
            'u43_nominal_estimate_ms': timing_parts['C144']['capacitance_pf'] / 83,
            'tmp303_first_conversion_ms_after_1p4v': [sensor_valid_min, sensor_valid_max],
            'stages_after_input_ok_model_ms': later_stages,
            'aligned_start_analog_comparison_ms': aligned_subtotal,
            'aligned_start_with_later_u20_offset_sensitivity_ms': aligned_subtotal + 2 * .5,
            'flash_payload_only_example_ms': quad_examples,
            'power_to_payload_aligned_start_example_ms': comparison,
            'detect_budget_remaining_at_illustrative_host_perst_ms': {
                str(perst): [round(perst+20-payload, 6) for payload in reversed(comparison)]
                for perst in (1, 100)
            },
        },
        'input_ok_release_model': 'U20 CT2 and U42/U44 thermal permission must both release. '
                                  'Their start voltages differ. Capture U42 OUT, TP7, TP35 and IO enable.',
        'flash_characterized_limits': {'read_supply_min_v': 1.7, 'supply_valid_to_first_cs_min_us': 20,
                                       'power_cycle_below_v': .8, 'power_cycle_min_us': 100},
        'reset_relationship': 'U7 follows host PERST_N when powered; U8 PROGRAM_N independently '
                              'follows IO_1V8 SENSE and ALL_RAILS_OK at MR.',
    }
    if aux_ramp and adjustable:
        dvdt = {'GRM1555C1H681JA01D': (680, 5), 'GRM1555C1H821GA01D': (820, 2), 'GRM1555C1H102GA01D': (1000, 2)}
        if 'C167' in dnp or parts.get('C167', ('', '', ''))[2] not in dvdt:
            raise ValueError('Unsupported U2 dVdt population')
        pf, tol = dvdt[parts['C167'][2]]
        expected = '1n' if pf == 1000 else f'{pf}p'
        if parts['C167'][0] != f'{expected} 50V C0G {tol}%':
            raise ValueError('C167 inconsistent value or tolerance')
        require_pins(nets, '/power/U2_DVDT', {'C167.1', 'U2.7'}, exact=True)
        from a3_config_transfer import SCOPE
        result['frame_model'] = SCOPE
        result['dvdt_pf'] = pf
    if compact_flash:
        result['flash_part'] = COMPACT_FLASH_MPN
        result['master_spi_data_pullups_ohm'] = dict.fromkeys(('R170', 'R171', 'R25', 'R26'), 10000)
    if ntc:
        timer = result['timer_model_ms']
        del timer['tmp303_first_conversion_ms_after_1p4v']
        timer['ntc_thermal_fixed_rail_path_model_ms'] = thermal_hold_ms
        timer['parallel_input_release_model_ms'] = max(thermal_hold_ms, timing['u20_input_model_max_ms'])
        timer['lattice_tICFG_full_addition_sensitivity_ms'] = [round(value + 33, 6) for value in comparison]
        timer['earliest_host_perst_for_payload_with_20ms_window_example_ms'] = [
            round(value - 20, 6) for value in comparison]
        timer['board_model_scope'] = ('Aligned, stationary supply. Excludes actual rail ramps, part propagation, '
                                      'configuration startup clocks and link readiness. The separate 33 ms example '
                                      'adds Lattice tICFG in full as a sensitivity case without assuming measured overlap.')
        result['ntc_thermal_window'] = ntc_thermal
        result['input_ok_release_model'] = ('The U20 input supervisor and the U44 NTC supervisor both release INPUT_OK. '
                                            'Capture TP7, R178.1, R179.1, TP35 and U4 EN.')
        del result['overvoltage']['VIN_PROTECTED_operating_ceiling_v']
        del result['overvoltage']['voltage_ceiling_basis']
        result['overvoltage']['VIN_PROTECTED_analyzed_upper_V'] = ntc_thermal['input_range_V'][1]
        result['timing_parts']['C171'] = {'part': parts['C171'][2], 'capacitance_pf': 330,
                                             'net': 'CT_THERMAL_OK', 'fitted': True}
    if thermal_window:
        window = window_thresholds(thermal_divider)
        result['thermal_window'] = window
        result['overvoltage'] = {
            'U20_SENSE4H': 'grounded', 'U43_inputs': 'four +ADJ undervoltage channels',
            'U2_OVLO': 'grounded', 'independent_board_cutoff': False,
            'independent_sensor_window_cutoff': True,
            'voltage_ceiling_basis': 'U46 inhibits FPGA start on sensor-rail OV. U45 does not clamp a failed regulator.',
        }
        result['timer_model_ms']['C151_1p4v_to_flash_payload_completion_example_ms'] = [
            aligned_subtotal + flash for flash in quad_examples]
        result['input_ok_release_model'] = (
            'U20 CT2, U44 temperature permission, LP5912 PG and the U46 window must all release. '
            'C151.1 crossing 1.4 V starts the temperature conversion. The unmeasured '
            'VIN-to-C151 delay, rail ramps and SERDES readiness are outside the subtotal.')
    return result


def ntc_host_comparison(a3, b1):
    timer = a3['timer_model_ms']
    low, high = timer['power_to_payload_aligned_start_example_ms']
    detect_budget = 20.0
    mini_minimum = PROFILES['x61_mini_a3'][0]
    earliest_u6, latest_u6 = b1['reset_timers_ms']['Mini_U6_5pct_cap_linear_screen']
    return {
        'mini_spec_perst_ms': mini_minimum,
        'gen1_detect_budget_after_fundamental_reset_ms': detect_budget,
        'mini_spec_example_payload_margin_ms': [round(mini_minimum + detect_budget - value, 6)
                                                for value in (high, low)],
        'B1_Mini_U6_timer_only_ms': [earliest_u6, latest_u6],
        'B1_Mini_payload_margin_if_U6_timer_alone_controls_ms': [
            round(earliest_u6 + detect_budget - high, 6), round(latest_u6 + detect_budget - low, 6)],
        'B1_Mini_condition': ('Illustrative common start time. Actual socket PERST# also waits for Pi RST_B '
                              'and PWR_EN, and U6 can begin before the socket rails reach their valid range.'),
        'X61_CN10_actual_host_perst_ms': None,
        'actual_cold_boot_measured': False,
    }


def verify_ntc_assembly(archive, inspection, parts, *, prefix=''):
    with ZipFile(archive) as shipped:
        reworked = 'Rework/R173-only.csv' in shipped.namelist()
        def table(name, key):
            data = shipped.read('Rework/' + name + '-after.csv' if reworked else
                                prefix + 'Assembly/A3-NTC-' + name + '-QUOTATION.csv')
            return {row[key]: row for row in csv.DictReader(StringIO(data.decode('utf-8-sig')))}

        bom, cpl = table('BOM', 'Reference'), table('CPL', 'Ref')
        if reworked:
            rows = list(csv.DictReader(StringIO(shipped.read('Rework/R173-only.csv').decode('utf-8-sig'))))
            if rows != [bom['R173']]:
                raise ValueError('R173-only rework order disagrees with the reworked BOM')
    result = {}
    refs = inspection['timing_parts'].keys() | {
        'R1', 'R2', 'R17', 'R19', 'R172', 'R173', 'R174', 'U6', 'U7', 'U8', 'U20', 'U22',
        'U43', 'U44', 'U45', 'TH1',
    }
    if prefix:
        refs.update(SMALL_LOT_PARTS)
    for ref in sorted(refs):
        value, _, schematic_mpn = parts[ref]
        fitted = ref not in ('R1', 'R2', 'C166')
        if (ref in cpl) != fitted or (ref in bom) != fitted:
            raise ValueError(f'{ref}: NTC assembly option disagrees with the audited schematic')
        if not fitted:
            result[ref] = {'fitted': False, 'value': value}
            continue
        row = bom[ref]
        if row['DNP'] or row['Value'] != value or cpl[ref]['Val'] != value:
            raise ValueError(f'{ref}: NTC fitted value disagrees with the schematic')
        if schematic_mpn and row['Quote MPN'] != schematic_mpn:
            raise ValueError(f'{ref}: NTC fitted ordering part disagrees with the schematic')
        result[ref] = {'fitted': True, 'quote_mpn': row['Quote MPN'], 'value': value}
    return result


def inspect_b1(nets, parts, xml, *, combined=False):
    by_name = {name.rsplit('/', 1)[-1]: pins for name, pins in nets.items()}
    if len(by_name) != len(nets):
        raise ValueError('B1 has ambiguous net names')
    exact = B1_RESET_NETS.copy()
    if combined:
        del exact['C_RESTART_CT']
        exact.update({'C_RESTART_OK': 'U13.6 U22.6', 'C_RESTART_POR_OK': 'R52.2 U12.1 U22.1',
                      'C_TIMER_SET': 'R66.1 U22.3', 'C_TIMER_DIV': 'R67.2 R68.1 U22.4',
                      'unconnected-(U12-CT-Pad4)': 'U12.4', 'M_MON_REF': 'U6.8 U6.9 U6.10 U6.11 U6.12'})
        if dnp_refs(xml) != {'R30','R35','R46'} or (parts['C12'][0], parts['C12'][2]) != CONTROL:
            raise ValueError('Expected the B1.11 combined 1.5 nF population')
        for ref, mpn in {'U6':'LTC2962HUD#PBF', 'U3':'SN74LVC1G11DBVR',
                         'U22':'LTC6994IS6-1#TRMPBF', 'U12':'TPS3808G01DBVR',
                         'R32':'RT0603BRD0710KL', 'R33':'RT0603BRD0747K5L', 'R47':'RC0603FR-071KL'}.items():
            if parts[ref][2] != mpn:
                raise ValueError(f'B1.11 {ref}: expected {mpn}')
        reset = {'timers_ms': {'Mini_U6_5pct_cap_linear_screen': timer(1500,.05)},
                 'Mini_U6_under_voltage_thresholds': thresholds(parts)}
    else:
        reset = audit_b1_reset(BytesIO(xml), ROOT / 'docs/data')
    extra = {
        'M_CLKREQ_N': 'JH1.15 JM1.7', 'M_DUT_WAKE_N': 'JM1.1 R16.2 U1.2',
        'M_DET_WAKE': 'JH1.14 R2.2 R14.1 TP3.1 U1.4',
        'C_DUT_WAKE_N': 'JC1.B11 R17.2 U2.2',
        'C_DET_WAKE': 'JH2.14 R4.2 R15.1 TP6.1 U2.4',
        'C_SENSE_ENABLE': 'R65.1 U21.1 U7.1 U7.4 U7.10',
    }
    supplies = {**B1_RESET_SUPPLIES,
                'PI5V_M':'JH1.1 JH1.2 R2.1',
                'M_3V3':B1_RESET_SUPPLIES['M_3V3']+' TP9.1 JM1.2 U1.5 R16.1 C6.1',
                'C_3V3':B1_RESET_SUPPLIES['C_3V3']+' TP13.1 JC1.A9',
                'C_12V':'TP15.1 JC1.A2',
                'C_AUX':'TP17.1 JC1.B10 U2.5 R17.1 C7.1',
                'PI5V_C':B1_RESET_SUPPLIES['PI5V_C']+' JH2.1 JH2.2 R4.1 U7.14 U21.2 C29.1',
                'GND':B1_RESET_SUPPLIES['GND']+' U1.3 U2.3 R14.2 R15.2 U21.3 R65.2 C29.2'}
    if combined:
        supplies['PI5V_C'] = supplies['PI5V_C'].replace('R51.1', 'U22.5 R67.1 C30.1')
        supplies['GND'] += ' U22.2 R66.2 R68.2 C30.2 U3.2 U6.17'
    for ref, mpn in (('U1','74LVC1G07GV,125'), ('U2','74LVC1G07GV,125'),
                     ('U7','TMUX1511PWR'), ('U21','TPS3840PL43DBVR')):
        if parts[ref][2] != mpn:
            raise ValueError(f'B1 {ref}: expected {mpn}')
    return {'revision':'B1.11 combined' if combined else 'B1.10', 'reset_timers_ms': reset['timers_ms'],
            'mini_uv_thresholds': reset['Mini_U6_under_voltage_thresholds'],
            'signal_paths': {name: require_pins(by_name, name, pins, exact=True)
                             for name, pins in (exact | extra).items()},
            'supply_paths': {name: require_pins(by_name, name, pins) for name, pins in supplies.items()}}


def audit(cli, a3_project=None, a3_quote=None, *, small_lot=False):
    if small_lot and (a3_quote is None or a3_project is not None):
        raise ValueError('Small-lot mode reads its own KiCad files from the NTC package')
    prefix = 'Small-Lot/' if small_lot else ''
    result = {}
    with TemporaryDirectory() as temp:
        staging = Path(temp)
        if a3_quote is not None and a3_project is None:
            with ZipFile(a3_quote) as release:
                members = [name for name in release.namelist()
                           if name.startswith(prefix + 'Hardware/Card/') and not name.endswith('/')]
                release.extractall(staging, members)
        # Select the host from the verified A3 circuit, including renamed archives.
        for key in ('A3', 'B1'):
            project = PROJECTS[key]
            combined = key == 'B1' and 'ntc_thermal_window' in result['A3']
            if combined:
                native = B1_PREFIX + 'hardware/b1-cem-release-timer/'
                with ZipFile(B1_11) as release:
                    release.extractall(staging, [k for k in release.namelist() if k.startswith(native)])
                project = staging / native / 'pcie_interface_bench'
            if key == 'A3' and a3_project is not None:
                project = a3_project.resolve().with_suffix('')
                if not project.is_relative_to(ROOT):
                    raise ValueError('Extract the A3 KiCad project inside the repository before auditing')
            elif key == 'A3' and a3_quote is not None:
                project = staging / prefix / 'Hardware/Card/x61_accel'
            xml = staging / (key + '.xml')
            subprocess.run([cli, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(xml),
                            str(project.with_suffix('.kicad_sch'))], check=True)
            live = xml.read_bytes()
            archive, member = ((a3_quote or A3_QUOTE, prefix + 'Checks/net.xml') if key == 'A3'
                               else (B1_ENGINEERING, 'Verification/net.xml'))
            if key == 'B1' and combined:
                archive, member = B1_11, B1_PREFIX + 'Verification/net.xml'
            if key != 'A3' or a3_project is None or a3_quote is not None:
                with ZipFile(archive) as release:
                    packaged = release.read(member)
                    reworked = 'Rework/R173-only.csv' in release.namelist()
                packaged_nets, packaged_parts = read_netlist(BytesIO(packaged))
                live_nets, live_parts = read_netlist(BytesIO(live))
                if packaged_nets != live_nets:
                    raise ValueError(f'{key}: native and packaged net connections differ')
                if key == 'A3':
                    for ref in A3_QUOTE_BEADS:
                        if packaged_parts[ref] != ('MPZ1608Y600BTD25', live_parts[ref][1], 'MPZ1608Y600BTD25'):
                            raise ValueError(f'{key} {ref}: unexpected RFQ bead or footprint')
                        if a3_quote is None:
                            live_parts[ref] = packaged_parts[ref]
                if live_parts != packaged_parts:
                    raise ValueError(f'{key}: native and packaged part details differ')
                if dnp_refs(packaged) != dnp_refs(live):
                    raise ValueError(f'{key}: native and packaged DNP references differ')
            else:
                packaged = live
                reworked = False
            nets, parts = read_netlist(BytesIO(packaged))
            if key == 'A3':
                inspection = inspect_a3(nets, parts, dnp_refs(packaged),
                                        r173_rework=reworked, small_lot=small_lot,
                                        require_updated_straps=a3_project is None or a3_quote is not None)
                if 'ntc_thermal_window' in inspection and a3_quote is not None:
                    label = 'verified_rework_assembly' if reworked else 'verified_quote_assembly'
                    inspection[label] = verify_ntc_assembly(archive, inspection, parts, prefix=prefix)
            else:
                inspection = inspect_b1(nets, parts, packaged, combined=combined)
            canonical = {name: sorted(pin_names(pins)) for name, pins in nets.items()}
            sources = sorted([*project.parent.glob('*.kicad_sch'), *project.parent.glob('*.kicad_sym'),
                              project.parent / 'sym-lib-table'])
            source_base = staging if project.is_relative_to(staging) else ROOT
            result[key] = {
                'schematic_sources_sha256': {
                    p.relative_to(source_base).as_posix(): sha(p.read_bytes()) for p in sources
                },
                'pcb_sha256': sha(project.with_suffix('.kicad_pcb').read_bytes()),
                'net_membership_sha256': sha(json.dumps(canonical, sort_keys=True).encode()),
                'net_count': len(nets),
                'netlist_source': archive.name + ':' + member if packaged is not live else project.name,
                **inspection,
            }
    if 'ntc_thermal_window' in result['A3']:
        result['A3_NTC_mini_host_comparison'] = ntc_host_comparison(result['A3'], result['B1'])
    return result


def evaluate(row):
    profile = row['profile']
    cycle = row['cycle']
    method = row['detect_method']
    if (not row['run_id'] or not row['capture'] or profile not in PROFILES or cycle not in CYCLES
            or method not in ('ltssm', 'endpoint_activity', '')
            or row['enumerated'] not in ('yes', 'no', '')):
        raise ValueError('invalid mode, result, or capture identification')
    error = float(row['interval_error_ms'])
    events = {field: float(row[field]) for field in TIME_FIELDS if row[field] != ''}
    if not isfinite(error) or error < 0 or any(not isfinite(v) for v in events.values()):
        raise ValueError('timestamps must be finite and interval_error_ms must be nonnegative')
    if events.get('flash_below_0p8v_duration_ms', 0) < 0:
        raise ValueError('flash discharge duration must be nonnegative')
    power_minimum, is_a3 = PROFILES[profile]
    checks = {}

    def bound(name, measured, limit, is_minimum, *, upper_bound_only=False):
        margin = measured - limit if is_minimum else limit - measured
        status = 'pass' if margin >= error - 1e-9 else (
            'fail' if margin < -error - 1e-9 and not upper_bound_only else 'not_verified')
        checks[name] = {'state': status, 'measured_ms': round(measured, 9), 'limit_ms': limit,
                        'margin_ms': round(margin, 9), 'interval_error_ms': error}

    def interval(name, start, end, limit, is_minimum=True, **kwargs):
        if start not in events or end not in events:
            checks[name] = {'state': 'not_verified', 'missing': [x for x in (start, end) if x not in events]}
        else:
            bound(name, events[end] - events[start], limit, is_minimum, **kwargs)

    if cycle in ('cold', 'power_cycle'):
        interval('connector_power_to_host_perst', 'connector_power_valid_ms',
                 'host_perst_release_ms', power_minimum)
        if 'mini' in profile:
            interval('mini_clkreq_assertion', 'connector_power_valid_ms', 'clkreq_assert_ms', .100, False)
    if is_a3 and cycle in ('cold', 'power_cycle'):
        for earlier, later in zip(
            ('vin_at_1p4v_ms', 'input_ok_ms', 'io_ok_ms', 'core_group_ok_ms', 'aux_group_ok_ms'),
            ('input_ok_ms', 'io_ok_ms', 'core_group_ok_ms', 'aux_group_ok_ms', 'all_rails_ok_ms'),
        ):
            interval(f'{earlier}_before_{later}', earlier, later, 0)
    interval('refclk_setup_at_host_perst', 'refclk_valid_ms', 'host_perst_release_ms', .100)
    end_of_reset = 'endpoint_perst_release_ms' if is_a3 else 'host_perst_release_ms'
    if is_a3:
        interval('host_to_fpga_perst_order', 'host_perst_release_ms', end_of_reset, 0)
        if cycle != 'warm' or 'spi_cs_first_low_ms' in events:
            interval('flash_power_to_cs', 'flash_1p7v_ms', 'spi_cs_first_low_ms', .020)
            interval('program_after_rails', 'all_rails_ok_ms', 'program_release_ms', 0)
            interval('first_spi_after_init', 'init_release_ms', 'spi_cs_first_low_ms', 0)
            interval('first_spi_after_program', 'program_release_ms', 'spi_cs_first_low_ms', 0)
            interval('done_after_first_spi', 'spi_cs_first_low_ms', 'done_release_ms', 0)
            interval('endpoint_detect_after_done', 'done_release_ms', 'detect_ms', 0)
        if cycle in ('cold', 'power_cycle') or 'flash_below_0p8v_duration_ms' in events:
            if 'flash_below_0p8v_duration_ms' in events:
                bound('flash_power_cycle_discharge', events['flash_below_0p8v_duration_ms'], .100, True)
            else:
                checks['flash_power_cycle_discharge'] = {
                    'state': 'not_verified', 'missing': ['flash_below_0p8v_duration_ms']}
    if method:
        interval('detect_after_fundamental_reset', end_of_reset, 'detect_ms', 20, False,
                 upper_bound_only=method == 'endpoint_activity')
        interval('reset_before_detect_evidence', end_of_reset, 'detect_ms', 0)
        if is_a3:
            interval('detect_in_host_window', 'host_perst_release_ms', 'detect_ms', 20, False,
                     upper_bound_only=method == 'endpoint_activity')
    else:
        checks['detect_after_fundamental_reset'] = {'state': 'not_verified', 'missing': ['detect_method']}
    checks['enumeration'] = {'state': {'yes': 'pass', 'no': 'fail', '': 'not_verified'}[row['enumerated']]}
    if 'b1_c12_pf' in row:
        checks['B1_U3_release_order'] = gate_capture(row, error)
    states = {check['state'] for check in checks.values()}
    state = next(value for value in ('fail', 'not_verified', 'pass') if value in states)
    return {'run_id': row['run_id'], 'profile': profile, 'cycle': cycle, 'capture': row['capture'],
            'detect_method': method, 'events_ms': events, 'state': state, 'checks': checks}


def assess(path):
    rows = []
    used_ids = set()
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) not in (CSV_FIELDS, CSV_FIELDS+EXTRA):
            raise ValueError('CSV does not match the startup capture template')
        for line, raw in enumerate(reader, 2):
            try:
                if None in raw or None in raw.values():
                    raise ValueError('wrong number of columns')
                record = evaluate({key: value.strip() for key, value in raw.items()})
                if record['run_id'] in used_ids:
                    raise ValueError(f'duplicate run_id {record["run_id"]!r}')
            except ValueError as exc:
                raise ValueError(f'CSV row {line}: {exc}') from exc
            rows.append(record)
            used_ids.add(record['run_id'])
    if not rows:
        raise ValueError('no captured runs in CSV')
    return {'input_sha256': sha(path.read_bytes()), 'runs': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    hardware = commands.add_parser('audit', help='export and check current KiCad netlists')
    hardware.add_argument('--kicad-cli', default='kicad-cli')
    hardware.add_argument('--a3-project', type=Path,
                          help='A3 KiCad project or root schematic extracted from a review ZIP')
    hardware.add_argument('--a3-quote', type=Path,
                          help='A3 archive to verify against its own KiCad files or an explicit --a3-project')
    hardware.add_argument('--ntc', action='store_true', help='Audit the A3 NTC RFQ with B1.11 combined')
    hardware.add_argument('--small-lot', action='store_true', help='Use with --ntc to inspect Small-Lot/')
    hardware.add_argument('output', type=Path)
    capture = commands.add_parser('assess', help='evaluate an instrumented startup capture')
    capture.add_argument('csv', type=Path)
    capture.add_argument('output', type=Path)
    template = commands.add_parser('template', help='write only the capture CSV header')
    template.add_argument('--mini-gates', action='store_true', help='Include B1.11 C12 and U3 inputs')
    template.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'template':
            with args.output.open('w', encoding='utf-8', newline='') as stream:
                csv.writer(stream, lineterminator='\n').writerow(CSV_FIELDS + (EXTRA if args.mini_gates else ()))
            return
        if args.command == 'audit':
            if args.ntc and (args.a3_quote or args.a3_project):
                raise ValueError('--ntc selects the current quote project')
            if args.small_lot and not args.ntc:
                raise ValueError('--small-lot requires --ntc')
            result = audit(args.kicad_cli, args.a3_project, A3_NTC_QUOTE if args.ntc else args.a3_quote,
                           small_lot=args.small_lot)
        else:
            result = assess(args.csv)
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
        if args.command == 'assess':
            states = {run['state'] for run in result['runs']}
            parser.exit(1 if 'fail' in states else 2 if 'not_verified' in states else 0)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
