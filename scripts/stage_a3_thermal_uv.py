"""Stage the tighter U46 alternate divider for the A3 60-ohm thermal prototype."""
import argparse
from itertools import product
from pathlib import Path
from zipfile import ZipFile

from stage_a3_loaded_thermal_window import ROOT, update_pcb
from stage_a3_thermal_window import LOADED_RESISTORS, thresholds
from stage_card_serdes_compact_filter import update_schematic

BASE = ROOT/'review/a3-direct-monitor/A3-thermal-window-loaded-60r-review.zip'
PARTS = {
    'R168': (1050., '1.05k', 'RT0402BRD071K05L',
             'https://www.digikey.com/en/products/detail/yageo/RT0402BRD071K05L/6616344'),
    'R169': (49.9, '49.9R', 'RT0402BRD0749R9L',
             'https://www.digikey.com/en/products/detail/yageo/RT0402BRD0749R9L/1069298'),
    'R170': (274., '274R', 'RT0402BRD07274RL',
             'https://www.digikey.ca/en/products/detail/yageo/RT0402BRD07274RL/1069165'),
}


def margins():
    # Independent initial tolerance, 65 K of temperature variation, and
    # 0.05% plus 0.05 ohm at each land. Add a separate 1-ohm path allowance.
    rel = .001 + 65*25e-6 + .0005
    endpoints = [(r*(1-rel)-.05,r*(1+rel)+.05) for r, *_ in PARTS.values()]
    lookup = {'uv_fall':(.387,.400), 'uv_rise':(.396,.404),
              'ov_rise':(.396,.404), 'ov_fall_conservative':(.384,.404)}
    values = {key:[] for key in lookup}
    limits = [1.746, 1.854]
    path_r = 1.
    for r, m, l in product(*endpoints):
        total = r+m+l
        for a,b in product((-25e-9,25e-9),(-15e-9,15e-9)):
            v_a = (a*r*(m+l)+b*r*l)/total
            v_b = (a*r*l+b*(r+m)*l)/total
            for key, span in lookup.items():
                drop, leg = (v_a,m+l) if key.startswith('uv') else (v_b,l)
                values[key].extend((v + drop)*total/leg for v in span)
    results = {key:[round(min(items),6),round(max(items),6)] for key,items in values.items()}
    current = (limits[0]/(sum(a[1] for a in endpoints)+path_r)-40e-9,
               limits[1]/sum(a[0] for a in endpoints)+40e-9)
    path_drop = current[1]*path_r
    # The 1.6 V boundary is relevant for a future LM26LV trial. TMP303C
    # remains fitted here. The slew budget is illustrative, not a delay claim.
    reserve = results['uv_fall'][0] - path_drop - 1.6
    assert reserve > .03 and current[0] > .001
    release = [limits[0]-path_drop-results['uv_rise'][1],
               results['ov_fall_conservative'][0]-limits[1]-path_drop]
    assert min(release) > .02
    return {
        'reference_loaded_divider_threshold_V':thresholds(LOADED_RESISTORS)['thermal_rail_thresholds_v'],
        'alternate_divider_threshold_V':results,
        'parts':{ref:{'ohms':r,'MPN':mpn,'source':url} for ref,(r,_,mpn,url) in PARTS.items()},
        'resistor_model':{'relative':rel,'absolute_ohm':.05,'path_resistance_ohm':path_r},
        'divider_current_mA':[round(1000*i,4) for i in current],
        'normal_start_and_release_margin_mV':{
            'undervoltage':round(1000*release[0],3),'overvoltage':round(1000*release[1],3)},
        'sense_path_drop_allowance_mV':round(1000*path_drop,3),
        'static_uv_before_1p6_V_mV':round(1000*reserve,3),
        'time_to_use_static_margin_us_at_example_fall_rates':{
            str(rate):round(1000*reserve/rate,2) for rate in (.1,1,10)},
        'time_table_fall_rate_units':'V/ms. Constant-rate illustrations; measure propagation at actual overdrive.',
        'TMP303C_temperature_settings_C':{'trip':60,'rearm':50},
    }


def stage(directory):
    with ZipFile(BASE) as package:
        for name in package.namelist():
            if name.startswith(('Hardware/Card/','review/3d/vendor/')) and not name.endswith('/'):
                package.extract(name,directory)
    project = directory/'Hardware/Card'
    changes = {ref:{'Value':value+' 0.1%','MPN':mpn,
                    'Datasheet':'https://www.yageogroup.com/component-documentation/download/specsheet/'+mpn}
               for ref,(_,value,mpn,_) in PARTS.items()}
    sheet = project/'power_sequence.kicad_sch'
    update_schematic(sheet,changes)
    source = sheet.read_text(encoding='utf-8')
    old = 'R168-R170 also supply the 1 mA minimum load for U45 output accuracy.'
    assert source.count(old) == 1
    sheet.write_text(source.replace(old, 'U46 sets the sensor undervoltage threshold. R168-R170 also load U45.'),
                     encoding='utf-8',newline='\n')
    update_pcb(project/'x61_accel.kicad_pcb',changes,None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT/'build'):
        parser.error('Choose the output directory under build/')
    stage(output)
