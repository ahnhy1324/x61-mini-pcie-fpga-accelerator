# A3 디버깅 LED, NC, 카드 내 USB-C 시험

USB-C는 **X61에서 분리한 카드 자체에 케이블을 연결하여 전원 공급·프로그래밍·디버깅**하는 포트다. A3 CAD에는 Hirose CX90M-16P, FT232HQ, CC 검출, EEPROM, 전원 선택과 JTAG 격리 회로가 들어 있다. 회로도에 추가되었다는 사실과 최종 배선·제조·USB 적합성 검증 완료는 구분한다. 실제 상세 설계는 [USB-C 하드웨어](usb-c-hardware-design.md), [정밀 전원 감시](card-power-design.md), 현재 전체 상태는 [검증 결과](validation-results.md)를 참조한다.

## LED가 나타내는 것

| 표시 | 부품 | 켜짐의 의미 | 꺼졌을 때 확인 |
|---|---|---|---|
| PWR | D1 / R31 | 슬롯 또는 허가된 USB에서 선택한 main 입력 존재 | SELECTED_3V3, source mux, 입력 제한 |
| PG | D2 / R32 | 입력과 일곱 FPGA 전원 측정점이 모두 정상으로 확인됨 | ALL_RAILS_OK, TP35–38, 각 rail |
| DONE | D3 / R33 | FPGA 구성 DONE 노드 high | PROGRAM_N, INIT_N, 플래시/JTAG |

U10 SN74LVC2G17은 DONE 및 ALL_RAILS_OK를 Schmitt 입력으로 받으며 U9 SN74LVC2G06이 LED cathode를 sink한다. LED 부하는 FPGA 구성 핀이나 감시기 pull-up에 직접 연결하지 않는다. IO 전원의 명목 조정값은 1.848V이고 LED 공급은 보호된 main 입력이다. [TI Schmitt 버퍼](https://www.ti.com/lit/ds/symlink/sn74lvc2g17.pdf), [TI open-drain 드라이버](https://www.ti.com/lit/ds/symlink/sn74lvc2g06.pdf)

PWR와 PG는 FPGA 코드 없이 관찰할 수 있다. A3 PG 표시는 이전의 raw PG_AUX 표시에서 **정밀 ALL_RAILS_OK 표시**로 변경했다. 다만 LED와 DC 문턱 계산은 모든 과도 전압·단락 보호의 합격 판정이 아니다. DONE 역시 PCIe 링크나 사용자 연산 성공을 뜻하지 않는다. 미실장 FPGA의 pull-up, 전원 상승 중 변화 등은 실제 rail·reset 파형과 함께 해석한다.

D1–D3은 **Kingbright APT1608LSECK/J3-PRV**, 저전류 Hyper Red 0603으로 선정했다. 몸체 높이는 0.75±0.10mm, 최대 **0.85mm**다. 25°C/2mA에서 Vf는 1.5/1.8/2.1V(min/typ/max)이고, CIE127-2007 기준 광도는 20/40mcd(min/typ)다. 같은 표의 일반 측정값 50/100mcd와 섞어 쓰지 않는다. 기존 1kΩ에서 3.3V와 Vf typ를 사용한 전류는 PWR 약1.5mA이며, PG/DONE은 U9의 sink 전압만큼 조금 작다. 2mA 광도 규격으로 실제1.5mA 밝기를 보증하지 않고, 조립품의 주위 조명·관찰 각도·온도에서 PWR/PG/DONE 식별성을 확인한다. [Kingbright V6A, pp.1–3](https://www.kingbrightusa.com/images/catalog/SPEC/APT1608LSECK-J3-PRV.pdf)

LED에는 제조사 권장 치수의 local footprint `x61:LED_Kingbright_APT1608LSECK_J3-PRV`를 적용한다. **직사각형 pad 0.8×0.8mm, 중심 x=±0.825mm, 안쪽 간격0.85mm**이며 pad1=cathode, pad2=anode다. [card_led_design.py](../scripts/card_led_design.py)는 이 land를 생성하고 기존 cathode 표시·courtyard·silk·stock 3D 바인딩을 유지한다. KiCad parser로 두 pad의 치수와 위치를 확인했다. 기존 stock의 0.875×0.95mm/gap0.70mm와 달라진 부분이며, 최종 배선은 변경된 pad 위치로 재생성해야 한다. 3D 모델은 패키지 참고 모델이고 제조사 검증 CAD라는 뜻은 아니다.

## NC와 미배선 구분

의도적으로 연결하지 않은 핀은 회로도의 `no_connect` 표시와 [핀별 NC 목록](../hardware/x61_accel/nc-audit.csv)에 이유를 남긴다. 미사용 FPGA I/O·NC/RESERVED·미사용 카드 기능과 IC의 지정된 개방 설정을 포함한다. 회로에서 연결하도록 정한 두 pad 사이에 아직 copper가 없는 **미배선**과 다르다.

부품 교체와 USB 추가로 전체 NC 수가 달라지므로 과거 A2의 252개를 A3의 고정 수치로 사용하지 않는다. 생성된 audit 파일 및 검사 결과를 기준으로 한다. 미사용 SERDES RX의 지정된 접지는 유지하며 일반 미사용 I/O 전체를 임의로 접지하지 않는다.

## 측정 지점

| 패드 | 신호 | 용도 |
|---|---|---|
| TP11 | GND | 저속 측정 기준 |
| TP7 | VIN_PROTECTED | source 선택·제한 이후 입력 |
| TP8 / TP9 / TP10 | CORE_1V1 / IO_1V8 / RAW_2V5 | 명목 1.1322 / 1.848 / 2.568V |
| TP4 | PG_IO | IO buck의 raw PG 관찰 |
| TP5 | ALL_RAILS_OK | 입력·일곱 FPGA 측정점 최종 확인 |
| TP35 / TP36 / TP37 / TP38 | INPUT_OK / IO_OK / CORE_GROUP_OK / AUX_GROUP_OK | 어느 단계에서 기동·복귀가 막혔는지 확인 |
| TP6 | INPUT_FAULT_N | 입력 제한기 고장을 LOW로 표시. SELECTED_3V3의 10 kΩ 풀업으로 IO_1V8이 꺼진 상태에서도 선택 입력이 유효하면 측정 가능 |
| TP1 / TP2 / TP3 | PROGRAM_N / INIT_N / DONE | 구성 리셋 및 상태; TP1은 아래의 0.5mm 미세 프로브 대상 |
| TP12–19 | USB VBUS·AUX·CC·PWREN·ARM·SELECT·OE | 상세 핀 대응은 USB 문서 참조; TP14는 아래의 0.5mm 미세 프로브 대상 |
| TP30–34 | USB main 허용·fault·3.3V·선택 입력·슬롯 선택 | source 회로 측정 |

최종 실크에서 **VB5 화살표는 TP12 / USB_VBUS_5V**, **3V3 화살표는 TP13 / USB_AUX3V3**를 가리킨다. TP13의 이전 실크 별칭 `U33`을 `3V3`로 명확히 했으며, 부품 번호 **U33(TPS2117)**은 그대로다. [프로브 매핑 데이터](data/card-probe-legends.json)는 해당 TP·net·실크 drawing UUID를 연결한다. 조립 지도는 입력 PCB에 실제 저장된 글자를 표시하므로 이전 PCB의 TP13은 `U33`, 최종 실크를 반영한 PCB는 `3V3`로 검색·확인한다.

**TP14 / CC1은 USB_CC_HIGH_N 측정점**이며, 승인된 수동 배치에서 전면 좌표 `(104.94, 107.315)mm`로 옮겼다. 노출 원형 패드는 **지름 0.5mm**, courtyard 외경은 선폭을 포함해 1.05mm이며 미세 침형 프로브를 사용한다. `x61:TestPoint_Pad_D0.5mm_FineProbe`는 부품이 없는 PCB 구리 패드로 paste·구매 MPN·실장 높이를 부여하지 않는다. CC1 리더선이 새 패드를 가리킨다. 실제 조립품에서 인접 핀에 닿지 않는 접촉성과 접근 공간을 확인해야 하며, 기존 1mm 패드와 같은 프로브 접촉 허용폭을 가정하지 않는다.

**TP1 / PRG는 PROGRAM_N 측정점**이며, R20의 수동 배치 조정과 함께 전면 `(102.75, 108.1)mm`의 지름 0.5mm 미세 침형 프로브 패드로 옮겼다. TP14와 같은 전용 land `x61:TestPoint_Pad_D0.5mm_FineProbe`를 사용하며, paste·구매 MPN·실장 높이가 없는 노출 구리다. PRG 글자는 `(104.15, 108.3)mm`에 있다. R20은 기존 10kΩ/0402를 유지하고, TP1 및 FPGA PROGRAM_N과 같은 기존 via로 연결된다. 이 프로브는 제거한 카드의 외부 벤치 디버깅용이며 실제 조립품에서 접촉·접근성을 확인한다.

일곱 FPGA 전원 측정점에는 비드 뒤 SERDES·RX·TX·AUX 부하점이 포함된다. raw regulator 출력 한 곳만 측정해서 필터 뒤 전압까지 정상이라고 판정하지 않는다. 노트북 장착 상태에서 probe와 케이블을 사용할 공간이 있다고 가정하지 않는다.

## 카드 내 USB-C와 JTAG

경로는 `USB-C → FT232HQ MPSSE → SN74AXC4T774 → TMUX1574 → FPGA JTAG`다. TUSB320LAI의 내부 Rd와 GPIO 출력을 사용하므로 외부 5.1kΩ Rd를 중복 연결하지 않는다. CC가 1.5A 이상을 광고하고 브리지가 구성·awake 상태일 때만 USB FPGA main 경로를 켠다. 기본 전류/A-to-C 연결은 브리지 전용이며, USB 브리지 열거와 PCIe 링크 시험은 서로 다른 동작이다.

EEPROM은 필수다. 생산 시 100mA descriptor와 AC8=PWREN#, AC9=SLEEP# 등 [명시한 설정](usb-c-hardware-design.md)을 기록하고 재접속 후 read-back한다. 비어 있는 EEPROM의 기본 상태에서는 FPGA USB main 전원이 꺼진다. 이것은 USB 브리지 설정이고 이번 범위에서 FPGA bitstream이나 호스트 MPSSE 프로그램을 작성한 것은 아니다.

USB JTAG는 ARM과 SLEEP_N으로 선택하며, ALL_RAILS_OK가 없으면 target 쪽을 격리한다. 기존 J2는 TMUX의 기본 선택 경로로 유지한다. J2의 1=VTREF, 2=GND, 3=TCK, 4=TMS, 5=TDI, 6=TDO이고 **1.8V 계열 대응 프로그래머**를 사용한다. VTREF는 감지 출력이며 카드 전원 입력이 아니다. USB와 J2의 출력이 FPGA에서 동시에 연결되지 않도록 mux와 전원 차단 격리를 회로에 구현했다.

## 조립 후 시험 절차

1. 배선·제조 검토를 마친 조립품에서 무전원 단락, 부품 방향, 입력 극성과 source 분리를 확인한다.
2. 전류 제한된 입력으로 PWR, 각 rail의 실제 전압, INPUT→IO→CORE→AUX 순서, PROGRAM_N 해제를 관찰한다. 저전압을 각 단계에 가했을 때 하위 enable 차단과 리셋 유지도 확인한다.
3. 분리한 카드에서 C-to-C 양 방향, A-to-C, 빈/설정된 EEPROM, USB suspend/resume을 구분하여 입력 전류와 main 허가 상태를 기록한다.
4. target off 상태의 JTAG 무구동·누설을 확인한 뒤, 한 프로그래머를 선택해 낮은 TCK부터 IDCODE/체인 검출 및 구성 접근을 확인한다. PROGRAM_N은 open-drain으로만 low로 구동한다.
5. PCIe 호스트 시험은 USB 단독 시험과 별도로 슬롯 또는 [독립 시험 벤치](interface-bench.md)에서 수행한다. DONE과 USB 열거만으로 PCIe 합격을 판단하지 않는다.

현재 문서는 회로에 구현한 디버그 기능과 시험 방법을 설명한다. 실제 기기에서 위 측정·프로그래밍·PCIe 열거를 이미 수행했다는 보고가 아니다.
