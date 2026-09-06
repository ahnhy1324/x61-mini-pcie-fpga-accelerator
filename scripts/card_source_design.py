"""On-card USB/slot source selection, independent of FPGA application firmware.

add_to_design(c) uses the build_pcb_a2 component API. Apply after the legacy
schematic rework so the new functional sheet and net edits are not overwritten.
PCB positions are initial locations; the placement stage must resolve conflicts.
"""

SOURCES = {
    'mux': 'https://www.ti.com/lit/ds/symlink/tps2117.pdf',
    'buck': 'https://www.ti.com/lit/ds/symlink/tps62160.pdf',
    'gate': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf',
    'limiter': 'https://www.ti.com/lit/ds/symlink/tps2553.pdf',
    'inductor': 'https://www.murata.com/~/media/webrenewal/products/inductor/chip/tokoproducts/wirewoundmetalalloychiptype/m_dfe201610p.ashx',
}

def add_to_design(c):
    add, box, page, note = (c[k] for k in ('add', 'box', 'page', 'note'))
    pg = page('source_selection', 'USB main power and source mux')
    note(pg, 'USB MAIN POWER: CC >= 1.5 A AND configured, not suspended', 20, 18, 1.8)
    note(pg, 'USB-C is for the removed card. Slot power has priority; do not connect a cable inside X61.', 20, 27, 1.1)
    gate = box('SN74LVC1G98DCKR', [
        ('1','IN1_CC_HIGH_N','input'), ('2','GND','power_in'),
        ('3','IN0_HIGH','input'), ('4','Y','output'),
        ('5','VCC','power_in'), ('6','IN2_PWREN_N','input')],
        'Package_TO_SOT_SMD:SOT-363_SC-70-6')
    buck = box('TPS62162DSGR', [
        ('1','PGND','power_in'), ('2','VIN','power_in'), ('3','EN','input'),
        ('4','AGND','power_in'), ('5','FB_GND_FIXED','input'),
        ('6','VOS','input'), ('7','SW','power_out'), ('8','PG','open_collector'),
        ('9','EP','power_in')],
        'Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm')
    mux = box('TPS2117DRLR', [
        ('1','GND','power_in'), ('2','VOUT','power_out'),
        ('3','VIN1_SLOT','power_in'), ('4','PR1','input'),
        ('5','MODE','input'), ('6','VIN2_USB','power_in'),
        ('7','VOUT_PARALLEL','passive'), ('8','ST_SLOT_SELECTED','open_collector')],
        'Package_TO_SOT_SMD:SOT-583-8')
    add(pg, gate, 'U30', {'1':'USB_CC_HIGH_N','2':'GND','3':'USB_AUX3V3',
        '4':'USB_MAIN_EN','5':'USB_AUX3V3','6':'USB_PWREN_N'}, 58.42, 43.18,
        place=(104,84,0,'F'), purpose='Schmitt NOR, In0 high: main only with CC high-current AND PWREN low')
    add(pg, c['SWITCH'], 'U31', {'1':'USB_VBUS_5V','2':'GND','3':'USB_MAIN_EN',
        '4':'USB_MAIN_FAULT_N','5':'USB_ILIM','6':'USB_SWITCHED_5V'}, 184.15,43.18,
        place=(104,87.5,0,'F'), purpose='Grant-gated USB main branch; bridge bypasses this load switch')
    add(pg, buck, 'U32', {'1':'GND','2':'USB_SWITCHED_5V','3':'USB_SWITCHED_5V',
        '4':'GND','5':'GND','6':'USB_MAIN_3V3','7':'USB_BUCK_SW','8':'USB_BUCK_PG','9':'GND'},
        312.42,43.18, place=(104,91,0,'B'), purpose='Fixed 3.3V 1A USB converter; EN tied to local VIN, not an externally biased GPIO')
    add(pg, mux, 'U33', {'1':'GND','2':'SELECTED_3V3','3':'SLOT_3V3','4':'SLOT_PRIORITY_SENSE',
        '5':'SLOT_3V3','6':'USB_MAIN_3V3','7':'SELECTED_3V3','8':'SLOT_SELECTED'},
        96.52,170.18, place=(125.5,112,0,'B'), purpose='Slot-priority mux with reverse-current blocking on both inputs')
    c['parts']['U33'].update(manufacturer='Texas Instruments',mpn='TPS2117DRLR',
        datasheet=SOURCES['mux'],component_height_max_mm=.6)

    def two(key, ref, val, a, b, x, y, place, fp, purpose=''):
        add(pg,c[key],ref,{'1':a,'2':b},x,y,value=val,fp=fp,place=place,purpose=purpose)
    rfp='Resistor_SMD:R_0402_1005Metric'
    cfp='Capacitor_SMD:C_0402_1005Metric'
    for args in [
        ('R130','4.7k 1%','USB_MAIN_EN','GND',36.83,111.76,(102,84,0,'F')),
        ('R131','30.1k 1%','USB_ILIM','GND',166.37,111.76,(102,87.5,0,'F')),
        ('R132','100k 1%','USB_AUX3V3','USB_MAIN_FAULT_N',210.82,111.76,(106,87.5,0,'F')),
        ('R133','100k 1%','USB_AUX3V3','USB_BUCK_PG',360.68,111.76,(106,91,0,'B')),
        ('R134','150k 1%','SLOT_3V3','SLOT_PRIORITY_SENSE',30.48,213.36,(123,113.5,0,'B')),
        ('R135','100k 1%','SLOT_PRIORITY_SENSE','GND',68.58,236.22,(123,115,0,'B')),
        ('R136','100k 1%','SELECTED_3V3','SLOT_SELECTED',162.56,213.36,(128,112,0,'B')),
        ('R137','10k 1%','USB_MAIN_3V3','GND',276.86,226.06,(108.5,91,0,'B')),
    ]: two('RES',*args,rfp)
    for args in [
        ('C130','100n 10V X7R','USB_AUX3V3','GND',80.01,111.76,(106,84,0,'F'),cfp),
        ('C131','100n 10V X7R','USB_VBUS_5V','GND',248.92,111.76,(104,85.8,0,'F'),cfp),
        ('C132','10u 16V X7R','USB_SWITCHED_5V','GND',289.56,111.76,(102,91,0,'B'),'Capacitor_SMD:C_0805_2012Metric'),
        ('C133','22u 10V X7R','USB_MAIN_3V3','GND',319.4,165.1,(106.8,94,90,'B'),'Capacitor_SMD:C_0805_2012Metric'),
        ('C134','100n 10V X7R','SLOT_3V3','GND',30.48,170.18,(123,111.8,0,'B'),cfp),
        ('C135','100n 10V X7R','USB_MAIN_3V3','GND',205.74,190.5,(127,114.5,0,'B'),cfp),
        ('C136','1u 10V X7R','SELECTED_3V3','GND',239.9,190.5,(127,110,0,'B'),cfp),
    ]: two('CAP',*args)
    two('IND','L4','DFE201610P-2R2M=P2','USB_BUCK_SW','USB_MAIN_3V3',
        359.41,157.48,(104,94,0,'B'),'Inductor_SMD:L_Murata_DFE201610P',
        '2.2uH +/-20%, 168mOhm max; 2A saturation / 1.4A thermal catalogue ratings')
    for i,net in enumerate(['USB_MAIN_EN','USB_MAIN_FAULT_N','USB_MAIN_3V3','SELECTED_3V3','SLOT_SELECTED']):
        add(pg,c['TEST'],'TP'+str(30+i),{'1':net},30.48+i*50.8,259.08,
            fp='TestPoint:TestPoint_Pad_D1.0mm', place=(104+i*4,116,0,'B'),purpose='USB source / permission test')
    add(pg,c['FLAG'],'#FLG_SOURCE_USB',{'1':'USB_MAIN_3V3'},359.41,196.85)
    note(pg,'U30 truth table (CC_HIGH_N, PWREN_N -> MAIN_EN): 00 -> 1; 01/10/11 -> 0.',20,276.86,1)
    note(pg,'Blank bridge EEPROM, suspend, default-current USB or USB absent: FPGA USB main branch OFF.',20,282,1)
    # The original readable sheets use global labels; update only the source
    # identities there. J1 SLOT_3V3 remains the physical connector input.
    c['parts']['U2']['pins']['1']='SELECTED_3V3'
    c['parts']['U2']['pins']['3']='SELECTED_3V3'
    c['parts']['C19']['pins']['1']='SELECTED_3V3'
    c['parts']['R31']['pins']['1']='SELECTED_3V3'
    for name in ('power','debug'):
        c['pages'][name]['body']=[s.replace('SLOT_3V3','SELECTED_3V3') for s in c['pages'][name]['body']]
    c['parts']['D1']['purpose']='Selected main input present, from slot or permitted USB'
