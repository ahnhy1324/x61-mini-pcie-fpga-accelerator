"""A3 on-card USB-C/MPSSE hardware. No FPGA firmware is generated.

The add_to_design(c) API matches build_pcb_a2.py. Coordinates are initial
placements; the parent placement pass must resolve packing and routing.
CX90M footprint coordinates are the manufacturer's TOP-view PCB pattern.
"""
from pathlib import Path
import itertools
import json


def crystal_footprint(lib_root):
    """Stock 3225 land/model, with one silkscreen end shortened for FT pin 1.

    In the reviewed B/90-degree placement this trims only the rightmost
    0.61 mm of the lower crystal outline. Copper, courtyard, fab pin-1
    chamfer and the official stock 3D model remain byte-for-byte unchanged.
    """
    name='Crystal_SMD_3225-4Pin_3.2x2.5mm'
    source=(Path(lib_root)/'footprints/Crystal.pretty'/f'{name}.kicad_mod').read_text(encoding='utf-8')
    old='(start -2.06 -1.71)'
    if source.count(old)!=1:
        raise ValueError('Unreviewed KiCad crystal silkscreen geometry')
    out=source.replace(f'(footprint "{name}"', '(footprint "Crystal_ABM8N_3225_USB"', 1)
    return out.replace(old,'(start -2.06 -1.10)',1)

SOURCES = {
    'ftdi': 'https://www.ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT232H.pdf',
    'cc': 'https://www.ti.com/lit/ds/symlink/tusb320lai.pdf',
    'translator': 'https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf',
    'mux': 'https://www.ti.com/lit/ds/symlink/tmux1574.pdf',
    'ldo': 'https://www.ti.com/lit/ds/symlink/tps7a20.pdf',
    'slew_switch': 'https://www.ti.com/lit/ds/symlink/tps22918.pdf',
    'eeprom': 'https://ww1.microchip.com/downloads/en/DeviceDoc/20001749K.pdf',
    'esd': 'https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf',
    'vbus_esd': 'https://www.ti.com/lit/ds/symlink/tpd1e10b06.pdf',
    'and': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf',
    'nand': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf',
    'crystal': 'https://abracon.com/datasheets/ABM8N.pdf',
    'connector': 'https://www.hirose.com/en/product/p/CL0480-0513-0-00',
    'connector_guide': 'https://www.hirose.com/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=Guideline&lang=en&documentid=CX90M-16P_4800513000_Design%20Guide_En',
}
EEPROM = {
    'part': '93LC56BT-I/OT', 'organization': '128 x 16',
    'VID': '0x0403', 'PID': '0x6014', 'bus_powered': True,
    'bMaxPower_mA': 100, 'remote_wakeup': False,
    'serial_number': 'unique per manufactured card',
    'ACBUS8': 'PWREN#', 'ACBUS9': 'SLEEP#',
    'ACBUS0_7': 'default unused; MPSSE high-byte GPIO remain unused',
    'pull_down_IO_in_suspend': True, 'PWRSAV': 'disabled',
    'note': 'Factory-program and read back before FPGA USB power is permitted. '
            'A blank FT232H defaults to 500mA and AC8 is not PWREN#.',
}

CONNECTOR_ROW = ['MID1','A1','B12','A4','B9','A5','B8','A6','B7',
                 'B6','A7','B5','A8','B4','A9','B1','A12','MID2']

def connector_footprint():
    """CX90M-16P Design Guide rev4.10 p11; +Y faces the cable.

    Datum Y=0 is front anchor center. Board notch is NOT an independent closed
    rectangle: integrate x=+/-4.675, rear y=-3.10 into the board outer outline.
    PTH paste intentionally absent: stencil must be designed for 1.0mm PIP.
    """
    lines = ['(footprint "USB_C_Hirose_CX90M-16P" (version 20241229) (generator "x61_usb")',
        '(layer "F.Cu") (attr smd)',
        '(descr "Hirose CX90M-16P; Design Guide rev4.10 p11; 1.0mm PIP stencil adaptation required")',
        '(property "Reference" "J3" (at 0 -5.5 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '(property "Value" "CX90M-16P" (at 0 4 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    for i,n in enumerate(CONNECTOR_ROW):
        lines.append(f'(pad "{n}" smd rect (at {-4.25+i*.5:.3f} -3.85) (size 0.30 0.90) (layers "F.Cu" "F.Paste" "F.Mask"))')
    for x in (-5.4,5.4):
        for y,w,h,drillh in [(-3.23,1.0,2.55,2.05),(0,1.05,2.4,1.8)]:
            lines.append(f'(pad "SH" thru_hole oval (at {x} {y}) (size {w} {h}) (drill oval 0.50 {drillh}) (layers "*.Cu" "*.Mask"))')
    for a,b in [((-5.5,-4.10),(5.5,-4.10)),((5.5,-4.10),(5.5,2.45)),
                ((5.5,2.45),(-5.5,2.45)),((-5.5,2.45),(-5.5,-4.10))]:
        lines.append(f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.1) (type default)) (layer "F.Fab"))')
    lines.append('(fp_rect (start -6.2 -4.8) (end 6.2 3.0) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))')
    # Clearly identified milling guides only; parent must join the outer outline.
    for a,b in [((-4.675,2.62),(-4.675,-3.10)),((-4.675,-3.10),(4.675,-3.10)),((4.675,-3.10),(4.675,2.62))]:
        lines.append(f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width 0.1) (type default)) (layer "Dwgs.User"))')
    lines.append('(model "${KIPRJMOD}/../../review/3d/vendor/CX90M-16P-official.stp" (offset (xyz 0 2.20 -1.18)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    lines.append(')')
    return '\n'.join(lines)+'\n'

def g97(i0,i1,i2):
    return bool(i0 if i2 else i1)

def verify_logic():
    for arm,sleep,valid in itertools.product((False,True),repeat=3):
        selected=g97(arm,False,sleep)
        disabled=not g97(selected,False,valid)
        isolated=g97(False,True,valid)
        assert selected==(arm and sleep)
        assert disabled==not_bool(selected and valid)
        assert isolated==(not valid)
    return True

def not_bool(x):
    return not x

def add_to_design(c):
    verify_logic()
    c['save']('x61.pretty/USB_C_Hirose_CX90M-16P.kicad_mod',connector_footprint())
    c['save']('x61.pretty/Crystal_ABM8N_3225_USB.kicad_mod',crystal_footprint(c['LIB']))
    add,box,page,note=(c[k] for k in ('add','box','page','note'))
    port=page('usb_port','USB-C entry, CC detection and ESD')
    bridge=page('usb_bridge','FT232H USB bridge, clock and EEPROM')
    jtag=page('usb_jtag','1.8V JTAG isolation and port selection')
    for pg,a,b in [(port,'USB-C / CC / ESD','5V sink only; default current leaves FPGA USB main power off'),
                   (bridge,'USB MPSSE BRIDGE','Factory EEPROM configuration required; no FPGA firmware dependency'),
                   (jtag,'ISOLATED JTAG','USB arm + awake + all FPGA rails valid; default port is J2')]:
        c['pages'][pg].update(guide_title=a,guide_line1=b,guide_line2='See docs/usb-c-hardware-design.md for electrical and assembly constraints')
        note(pg,a,20,18,1.8); note(pg,b,20,26,1.0)
    def ic(pg,ref,name,pins,nets,fp,x,y,place,purpose):
        key=box(name,[(str(n),pn,t) for n,pn,t in pins],fp)
        add(pg,key,ref,{str(n):net for n,net in nets.items()},x,y,place=place,purpose=purpose)
    rfp='Resistor_SMD:R_0402_1005Metric'; cfp='Capacitor_SMD:C_0402_1005Metric'
    def passive(pg,key,ref,value,a,b,x,y,place,fp=None,purpose=''):
        add(pg,c[key],ref,{'1':a,'2':b},x,y,value=value,fp=fp or (rfp if key=='RES' else cfp),place=place,purpose=purpose)
    connnets={n:'GND' for n in ('MID1','MID2','A1','A12','B1','B12','SH')}
    connnets.update({n:'USB_VBUS_5V' for n in ('A4','A9','B4','B9')})
    connnets.update(A5='USB_CC1',B5='USB_CC2',A6='USB_DP_PORT',B6='USB_DP_PORT',A7='USB_DM_PORT',B7='USB_DM_PORT',A8=None,B8=None)
    ic(port,'J3','CX90M-16P',[(n,n,'passive') for n in CONNECTOR_ROW+['SH']],connnets,
       'x61:USB_C_Hirose_CX90M-16P',58.42,48.26,(115,72.62,180,'F'),
       'Hirose CX90M-16P mid-mount USB2 Type-C; removed-card bench use only; PIP stencil for 1.0mm PCB')
    ic(port,'U12','TUSB320LAIRWBR',[(1,'CC1','bidirectional'),(2,'CC2','bidirectional'),(3,'PORT_UFP','input'),(4,'VBUS_DET','input'),(5,'ADDR_GPIO_NC','input'),(6,'OUT3_AUDIO_N','open_collector'),(7,'OUT1_HIGH_CURRENT_N','open_collector'),(8,'OUT2_CURRENT','open_collector'),(9,'ID','open_collector'),(10,'GND','power_in'),(11,'EN_N','input'),(12,'VDD','power_in')],
       {1:'USB_CC1',2:'USB_CC2',3:'GND',4:'USB_VBUS_DET',5:None,6:None,7:'USB_CC_HIGH_N',8:'USB_CC_OUT2',9:None,10:'GND',11:'GND',12:'USB_AUX3V3'},
       'Package_DFN_QFN:Texas_X2QFN-12_1.6x1.6mm_P0.4mm',190.5,48.26,(109,75.5,0,'B'),
       'GPIO-mode UFP only, internal Rd on both CC pins; OUT1 low only for advertised 1.5A or 3A')
    ic(port,'U13','TPS7A2033PDQNR',[(1,'OUT','power_out'),(2,'GND','power_in'),(3,'EN','input'),(4,'IN','power_in'),(5,'EP','power_in')],
       {1:'USB_AUX3V3',2:'GND',3:'USB_VBUS_5V',4:'USB_VBUS_5V',5:'GND'},
       'Package_SON:Texas_X2SON-4_1x1mm_P0.65mm',325.12,48.26,(105,75.5,0,'B'),
       'Independent 3.3V USB auxiliary supply; avoids unquantified external loading of FT232H VCCD')
    ic(port,'U40','TPS22918DBVR',[(1,'VIN','power_in'),(2,'GND','power_in'),(3,'ON','input'),(4,'CT','passive'),(5,'QOD','passive'),(6,'VOUT','power_out')],
       {1:'USB_VBUS_5V',2:'GND',3:'USB_VBUS_5V',4:'USB_SLEW_CT',5:'USB_BRIDGE_QOD',6:'USB_BRIDGE_5V'},
       'Package_TO_SOT_SMD:SOT-23-6',190.5,129.54,(121.5,76,0,'F'),
       'Bridge-branch inrush slew control, CT=1nF; not a current limiter or DC overvoltage clamp')
    # TI explicitly permits using unbonded pins 6/7/9/10 for straight-through
    # PCB routing. They have no internal connection to the protected pins;
    # the layout must connect 10-1, 9-2, 7-4 and 6-5 in copper.
    ic(port,'D4','TPD4E05U06DQAR',[(1,'D1P','passive'),(2,'D1N','passive'),(3,'GND','passive'),(4,'D2P','passive'),(5,'D2N','passive'),(6,'NC6_FLOWTHRU','passive'),(7,'NC7_FLOWTHRU','passive'),(8,'GND','passive'),(9,'NC9_FLOWTHRU','passive'),(10,'NC10_FLOWTHRU','passive')],
       {1:'USB_DP_PORT',2:'USB_DM_PORT',3:'GND',4:'USB_CC1',5:'USB_CC2',6:'USB_CC2',7:'USB_CC1',8:'GND',9:'USB_DM_PORT',10:'USB_DP_PORT'},
       'Package_SON:USON-10_2.5x1.0mm_P0.5mm',58.42,129.54,(111,76.7,0,'F'),
       'ESD flow-through: PCB joins 10-1,9-2,7-4,6-5; pins6/7/9/10 unbonded internally; not CC DC OVP')
    ic(port,'D5','TPD1E10B06DYAR',[(1,'IO','passive'),(2,'GND','passive')],{1:'USB_VBUS_5V',2:'GND'},
       'Diode_SMD:D_SOD-523',325.12,129.54,(119,76.5,90,'F'),
       '5.5V working-voltage bidirectional VBUS ESD suppressor; ESD clamp exceeds 5.5V, no DC OVP claim')
    port_r=[('R40','887k 1%','USB_VBUS_5V','USB_VBUS_DET'),('R41','10k 1%','USB_AUX3V3','USB_CC_HIGH_N'),('R42','10k 1%','USB_AUX3V3','USB_CC_OUT2'),('R43','100R 1%','USB_BRIDGE_5V','USB_BRIDGE_QOD'),('R44','0R','USB_DP_PORT','USB_DP'),('R45','0R','USB_DM_PORT','USB_DM')]
    for i,args in enumerate(port_r): passive(port,'RES',*args,36.83+i*60.96,193.04,(103+i*2.2,78,0,'F'))
    port_c=[('C90','1u 16V X7R','USB_VBUS_5V','GND', 'Capacitor_SMD:C_0603_1608Metric'),('C91','2.2u 10V X7R','USB_AUX3V3','GND','Capacitor_SMD:C_0603_1608Metric'),('C92','100n 10V X7R','USB_AUX3V3','GND',cfp),('C93','1n 50V C0G','USB_SLEW_CT','GND',cfp)]
    for i,(*args,fp) in enumerate(port_c): passive(port,'CAP',*args,36.83+i*83.82,228.6,(105+i*3,77.5,0,'B'),fp)
    note(port,'D4 pins 6/7/9/10 are unbonded internally; PCB copper provides the straight-through path.',20,262,0.95)
    note(port,'Direct VBUS: C90 1uF + source C131 100nF; bridge bulk follows U40.',20,271,0.95)
    # FT232HQ QFN48 + exposed ground pad. Pin 37 and pin 38 are separate LDO outputs.
    ft_names=['OSCI','OSCO','VPHY','AGND','REF','DM','DP','VPLL','AGND','GND','GND','VCCIO','AD0_TCK','AD1_TDI','AD2_TDO','AD3_TMS','AD4','AD5','AD6','AD7_ARM','AC0','GND','GND','VCCIO','AC1','AC2','AC3','AC4','AC5','AC6','AC7','AC8_PWREN_N','AC9_SLEEP_N','RESET_N','GND','GND','VCCA_OUT','VCORE_OUT','VCCD_OUT','VREGIN','AGND','TEST','EEDATA','EECLK','EECS','VCCIO','GND','GND','EP']
    ft_net=['USB_XI','USB_XO','USB_VPHY3V3','GND','USB_REF','USB_DM','USB_DP','USB_VPLL3V3','GND','GND','GND','USB_FT3V3','FT_TCK','FT_TDI','FT_TDO','FT_TMS',None,None,None,'USB_JTAG_ARM',None,'GND','GND','USB_FT3V3',None,None,None,None,None,None,None,'FT_PWREN_N','USB_SLEEP_N','USB_FT_RESET_N','GND','GND','USB_FT_VCCA1V8','USB_FT_CORE1V8','USB_FT3V3','USB_BRIDGE_5V','GND','GND','USB_EEDATA','USB_EECLK','USB_EECS','USB_FT3V3','GND','GND','GND']
    powerin={3,8,12,24,40,46}; powerout={37,38,39}; outputs={2,13,14,16,20,32,33,44,45}; inputs={1,15,34,42}
    ftpins=[(i,n,'power_in' if i in powerin or ft_net[i-1]=='GND' and i!=42 else 'power_out' if i in powerout else 'output' if i in outputs else 'input' if i in inputs else 'bidirectional' if i in (6,7,43) else 'passive') for i,n in enumerate(ft_names,1)]
    ic(bridge,'U11','FT232HQ',ftpins,dict(enumerate(ft_net,1)),
       'Package_DFN_QFN:QFN-48-1EP_8x8mm_P0.5mm_EP6.2x6.2mm',63.5,48.26,(115,82,0,'B'),
       'FT232HQ USB2 high-speed MPSSE; 8x8mm, max0.9mm body; factory EEPROM settings required')
    ic(bridge,'U14','93LC56BT-I_OT',[(1,'DO','output'),(2,'GND','power_in'),(3,'DI','input'),(4,'CLK','input'),(5,'CS','input'),(6,'VCC','power_in')],
       {1:'USB_EEDO',2:'GND',3:'USB_EEDATA',4:'USB_EECLK',5:'USB_EECS',6:'USB_FT3V3'},
       'Package_TO_SOT_SMD:SOT-23-6',190.5,48.26,(123.5,80,0,'F'),
       'Microchip 93LC56BT-I/OT x16 EEPROM; production configure AC8 PWREN#, AC9 SLEEP#, 100mA descriptor')
    ic(bridge,'Y1','ABM8N-12.0000MHZ-8-B1U-T3',[(1,'XI','passive'),(2,'CASE','passive'),(3,'XO','passive'),(4,'CASE','passive')],
       {1:'USB_XI',2:'GND',3:'USB_XO',4:'GND'},
       'x61:Crystal_ABM8N_3225_USB',312.42,48.26,(121.8,83,0,'B'),
       '12MHz CL8pF, +/-10ppm initial + +/-10ppm -20..70C; max100ohm ESR; crystal load/drive to verify')
    ic(bridge,'U41','SN74LVC1G07DCKR',[(1,'NC','no_connect'),(2,'A','input'),(3,'GND','power_in'),(4,'Y_OD','open_collector'),(5,'VCC','power_in')],
       {1:None,2:'FT_PWREN_N',3:'GND',4:'USB_PWREN_N',5:'USB_FT3V3'},
       'Package_TO_SOT_SMD:SOT-353_SC-70-5',190.5,101.6,(126,82.5,0,'B'),
       'Ioff open-drain buffer holds main permission high from AUX even while FT internal LDO starts/stops')
    bridge_r=[('R46','12k 1%','USB_REF','GND'),('R47','10k 1%','USB_FT3V3','USB_FT_RESET_N'),('R48','2k 1%','USB_EEDO','USB_EEDATA'),('R49','10k 1%','USB_FT3V3','USB_EEDO'),('R50','10k 1%','USB_FT3V3','USB_EECLK'),('R51','10k 1%','USB_FT3V3','USB_EECS'),('R52','10k 1%','USB_FT3V3','FT_PWREN_N'),('R53','4.7k 1%','USB_SLEEP_N','GND'),('R54','4.7k 1%','USB_JTAG_ARM','GND'),('R55','10k 1%','USB_AUX3V3','USB_PWREN_N')]
    for i,args in enumerate(bridge_r): passive(bridge,'RES',*args,139.7+(i%4)*63.5,149.86+(i//4)*27.94,(106+(i%5)*2.2,88+(i//5)*1.4,0,'B'))
    bc=[('C94','4.7u 16V X7R','USB_BRIDGE_5V','GND','Capacitor_SMD:C_0805_2012Metric'),('C95','100n 10V X7R','USB_BRIDGE_5V','GND',cfp),('C96','4.7u 10V X7R','USB_FT3V3','GND','Capacitor_SMD:C_0603_1608Metric'),('C97','100n 10V X7R','USB_FT3V3','GND',cfp),('C98','100n 10V X7R','USB_FT_VCCA1V8','GND',cfp),('C99','100n 10V X7R','USB_FT_CORE1V8','GND',cfp),('C100','100n 10V X7R','USB_VPHY3V3','GND',cfp),('C101','100n 10V X7R','USB_VPLL3V3','GND',cfp),('C102','100n 10V X7R','USB_FT3V3','GND',cfp),('C103','100n 10V X7R','USB_FT3V3','GND',cfp),('C104','100n 10V X7R','USB_FT3V3','GND',cfp),('C105','100n 10V X7R','USB_FT3V3','GND',cfp),('C106','10n 10V X7R','USB_FT_RESET_N','GND',cfp),('C107','12p 50V C0G 1%','USB_XI','GND',cfp),('C108','12p 50V C0G 1%','USB_XO','GND',cfp),('C109','100n 10V X7R','USB_FT3V3','GND',cfp)]
    # The A3 title block begins at x300/y254. Keep the last two capacitors
    # above it rather than placing a full eight-column row across the block.
    for i,(*args,fp) in enumerate(bc):
        sx,sy=(330.2+(i-14)*48.26,208.28) if i>=14 else (25.4+(i%8)*48.26,238.76+(i//8)*29.21)
        passive(bridge,'CAP',*args,sx,sy,(107+(i%8)*2,90.5+(i//8)*1.5,0,'B'),fp)
    for i,(ref,net) in enumerate([('FB20','USB_VPHY3V3'),('FB21','USB_VPLL3V3')]):
        passive(bridge,'BEAD',ref,'BLM15AG601SN1D','USB_FT3V3',net,289.56+i*73.66,109.22,(121,86+i*1.5,0,'B'),'Inductor_SMD:L_0402_1005Metric','600ohm@100MHz; Murata BLM15AG601SN1D')
    note(bridge,'C107/C108: 12pF starting load for CL8pF + 2pF parasitics; verify frequency and drive.',20,282,0.9)
    # Target-side A bus, USB-side B bus. Three B->A outputs, one A->B return.
    u16fp='Package_DFN_QFN:UQFN-16_1.8x2.6mm_P0.4mm'
    ic(jtag,'U15','SN74AXC4T774RSVR',[(1,'A1_TCK','bidirectional'),(2,'A2_TMS','bidirectional'),(3,'A3_TDI','bidirectional'),(4,'A4_TDO','bidirectional'),(5,'DIR3','input'),(6,'DIR4','input'),(7,'OE_N','input'),(8,'GND','power_in'),(9,'B4_TDO','bidirectional'),(10,'B3_TDI','bidirectional'),(11,'B2_TMS','bidirectional'),(12,'B1_TCK','bidirectional'),(13,'VCCB','power_in'),(14,'VCCA','power_in'),(15,'DIR1','input'),(16,'DIR2','input')],
       {1:'USB_TCK_1V8_SRC',2:'USB_TMS_1V8_SRC',3:'USB_TDI_1V8_SRC',4:'USB_TDO_1V8',5:'GND',6:'IO_1V8',7:'USB_JTAG_OE_N',8:'GND',9:'FT_TDO',10:'FT_TDI',11:'FT_TMS',12:'FT_TCK',13:'USB_AUX3V3',14:'IO_1V8',15:'GND',16:'GND'},
       u16fp,63.5,48.26,(123,91,0,'B'),'Ioff dual-supply translation; A=target 1.8V class; B=USB3.3; outputs isolated if either supply <0.1V')
    ic(jtag,'U16','TMUX1574RSVR',[(1,'S1B_USB_TCK','passive'),(2,'D1_TCK','passive'),(3,'S2A_J2_TMS','passive'),(4,'S2B_USB_TMS','passive'),(5,'D2_TMS','passive'),(6,'GND','power_in'),(7,'D3_TDI','passive'),(8,'S3B_USB_TDI','passive'),(9,'S3A_J2_TDI','passive'),(10,'D4_TDO','passive'),(11,'S4B_USB_TDO','passive'),(12,'S4A_J2_TDO','passive'),(13,'EN_N','input'),(14,'VDD','power_in'),(15,'SEL','input'),(16,'S1A_J2_TCK','passive')],
       {1:'USB_TCK_1V8',2:'JTAG_TCK',3:'J2_TMS',4:'USB_TMS_1V8',5:'JTAG_TMS',6:'GND',7:'JTAG_TDI',8:'USB_TDI_1V8',9:'J2_TDI',10:'JTAG_TDO_MUX',11:'USB_TDO_1V8',12:'J2_TDO',13:'JTAG_ISOLATE_N',14:'IO_1V8',15:'USB_JTAG_SELECT',16:'J2_TCK'},
       u16fp,205.74,48.26,(123,94.5,0,'B'),'Power-off-protected 4x2:1 JTAG mux; A=J2 default; B=USB armed+awake; EN high disconnects both')
    gp=[(1,'IN1','input'),(2,'GND','power_in'),(3,'IN0','input'),(4,'Y','output'),(5,'VCC','power_in'),(6,'IN2','input')]
    gfp='Package_TO_SOT_SMD:SOT-363_SC-70-6'
    ic(jtag,'U17','SN74LVC1G97DCKR',gp,{1:'GND',2:'GND',3:'USB_JTAG_ARM',4:'USB_JTAG_SELECT',5:'USB_AUX3V3',6:'USB_SLEEP_N'},gfp,63.5,160.02,(125,97.5,0,'B'),'Schmitt AND: select = ARM AND SLEEP_N; default off even with blank EEPROM')
    ic(jtag,'U18','SN74LVC1G98DCKR',gp,{1:'GND',2:'GND',3:'USB_JTAG_SELECT',4:'USB_JTAG_OE_N',5:'IO_1V8',6:'ALL_RAILS_OK'},gfp,205.74,160.02,(122,98,0,'B'),'Schmitt NAND: translator enabled only when USB selected AND all target rails valid; 3.3V-tolerant inputs')
    ic(jtag,'U19','SN74LVC1G97DCKR',gp,{1:'IO_1V8',2:'GND',3:'GND',4:'JTAG_ISOLATE_N',5:'IO_1V8',6:'ALL_RAILS_OK'},gfp,340.36,48.26,(119,98,0,'B'),'Schmitt inverter: mux disabled unless ALL_RAILS_OK; input accepts 3.3V while target rail is 1.8V')
    jr=[('R56','33R 1%','USB_TCK_1V8_SRC','USB_TCK_1V8'),('R57','33R 1%','USB_TMS_1V8_SRC','USB_TMS_1V8'),('R58','33R 1%','USB_TDI_1V8_SRC','USB_TDI_1V8'),('R59','33R 1%','JTAG_TDO','JTAG_TDO_MUX'),('R60','10k 1%','IO_1V8','USB_JTAG_OE_N'),('R61','10k 1%','IO_1V8','JTAG_ISOLATE_N'),('R62','4.7k 1%','USB_JTAG_SELECT','GND')]
    for i,args in enumerate(jr): passive(jtag,'RES',*args,25.4+i*53.34,193.04,(110+i*2,96,0,'B'))
    jc=[('C110','USB_AUX3V3'),('C111','IO_1V8'),('C112','IO_1V8'),('C113','USB_AUX3V3'),('C114','IO_1V8'),('C115','IO_1V8')]
    for i,(ref,net) in enumerate(jc): passive(jtag,'CAP',ref,'100n 10V X7R',net,'GND',25.4+i*63.5,220.98,(111+i*2.5,99.5,0,'B'))
    for i,net in enumerate(['USB_VBUS_5V','USB_AUX3V3','USB_CC_HIGH_N','USB_CC_OUT2','USB_PWREN_N','USB_JTAG_ARM','USB_JTAG_SELECT','USB_JTAG_OE_N']):
        # TP14 is the manually reviewed fine-needle target; other probes keep their existing defaults.
        probe_fp = 'x61:TestPoint_Pad_D0.5mm_FineProbe' if i == 2 else 'TestPoint:TestPoint_Pad_D1.0mm'
        probe_place = (104.94,107.315,0,'F') if i == 2 else (105+i*2.5,102,0,'B')
        add(jtag,c['TEST'],'TP'+str(12+i),{'1':net},25.4+i*48.26,243.84,fp=probe_fp,place=probe_place,purpose='USB/JTAG hardware diagnostic')
    for i,(pg,net,x,y) in enumerate([(port,'USB_VBUS_5V',360.68,198.12),(bridge,'USB_VPHY3V3',342.9,132.08),(bridge,'USB_VPLL3V3',383.54,132.08)]):
        add(pg,c['FLAG'],'#FLG_USB'+str(i+1),{'1':net},x,y)
    note(jtag,'J2 VTREF remains a target-voltage sense output. External J2 programmer must be 1.8V-compatible.',20,279.4,0.95)
    # Rename only the J2 symbol's original pin labels, preserving FPGA-side pulls.
    p=c['parts']['J2']
    old={'3':'JTAG_TCK','4':'JTAG_TMS','5':'JTAG_TDI','6':'JTAG_TDO'}
    new={'3':'J2_TCK','4':'J2_TMS','5':'J2_TDI','6':'J2_TDO'}
    for n,net in old.items():
        assert p['pins'][n]==net,(n,p['pins'][n])
        p['pins'][n]=new[n]
    # The original readable configuration sheet has per-symbol J2 connection
    # segments. Rename labels nearest J2 by its recorded pin endpoints only.
    instance=c['instances'].get(('J2',1)) or c['instances'].get('J2')
    if instance is None:
        raise RuntimeError('J2 instance missing; do not silently leave two schematic nets on the same pin')
    _rewire_j2(c,instance,old,new)
    c['USB_CONNECTOR_NOTCH']={'center_x':115.0,'width':9.35,'rear_y':75.72,'front_y':70.0,'corner_radius':'check tool radius against vendor STEP; drawing R0.25 belongs to anchor drill, not notch','placement':(115,72.62,180,'F')}

def _rewire_j2(c,instance,old,new):
    """Split the legacy direct J2-to-FPGA wires into separate mux-side nets."""
    import re
    pg=next(name for name,p in c['pages'].items() if any('(reference "J2")' in s for s in p['body']))
    body=c['pages'][pg]['body']
    endpoints=instance['endpoints']
    fp=c['instances']['U1',1]['endpoints']
    fpins={'3':'T5','4':'U5','5':'R5','6':'V4'}
    uid=c['uid']
    for pin,net in old.items():
        x,y=endpoints[pin]; fx,fy=fp[fpins[pin]]
        assert abs(y-fy)<.001,(pin,(x,y),(fx,fy))
        removed=0
        for i,s in list(enumerate(body))[::-1]:
            if s.startswith('(wire '):
                coords=[tuple(map(float,p)) for p in re.findall(r'\(xy ([\d.-]+) ([\d.-]+)\)',s)]
                if (x,y) in coords and (fx,fy) in coords:
                    body.pop(i); removed+=1
                elif len(coords)==2 and coords[0][0]==coords[1][0] and x<coords[0][0]<fx and min(p[1] for p in coords)==round(y-2.54,4) and max(p[1] for p in coords)==y:
                    # Remove the old local() vertical net-label tap; retaining
                    # it would connect the new J2 stub back to the FPGA net.
                    body.pop(i)
            elif s.startswith('(global_label '+json.dumps(net)):
                m=re.search(r'\(at ([\d.-]+) ([\d.-]+)',s)
                if m and x<float(m[1])<fx and abs(float(m[2])-(y-2.54))<.001: body.pop(i)
            elif s.startswith('(junction '):
                m=re.search(r'\(at ([\d.-]+) ([\d.-]+)',s)
                if m and x<float(m[1])<fx and abs(float(m[2])-y)<.001: body.pop(i)
            elif s.startswith('(label '+json.dumps(net)):
                m=re.search(r'\(at ([\d.-]+) ([\d.-]+)',s)
                if m and x<float(m[1])<fx and abs(float(m[2])-y)<.001: body.pop(i)
        assert removed==1,('Expected one direct J2-to-FPGA wire',pin,removed)
        for a,b,n,angle,justify in [((x,y),(x+5.08,y),new[pin],0,'left'),((fx,fy),(fx-5.08,fy),net,180,'right')]:
            key='usb-split-j2-'+pin+n
            body.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid(key)}"))')
            body.append(f'(global_label {json.dumps(n)} (shape input) (at {b[0]} {b[1]} {angle}) (effects (font (size 0.85 0.85)) (justify {justify})) (uuid "{uid(key+"label")}"))')

if __name__=='__main__':
    verify_logic()
    print(json.dumps({'logic_verified':True,'eeprom':EEPROM,'sources':SOURCES,'connector_row':CONNECTOR_ROW},indent=2))
