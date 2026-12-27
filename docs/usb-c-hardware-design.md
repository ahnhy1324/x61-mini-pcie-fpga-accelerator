# A3 카드 내 USB-C 하드웨어 설계

2026-09-05. 이 문서는 [card_usb_design.py](../scripts/card_usb_design.py)의 부품·핀·전원 계약을 설명한다. USB-C는 **X61에서 분리한 카드 자체에 케이블을 연결하는 시험·프로그래밍 포트**다. USB 브리지의 열거에는 FPGA bitstream이 필요하지 않으며, 이번 작업은 FPGA 소프트웨어를 포함하지 않는다. USB를 통한 구성 접근과 PCIe 호스트 링크 시험은 별도 시험이다.

## 확정한 회로

| 회로 | 실제 부품 | 연결과 기본 상태 |
|---|---|---|
| USB2 Type-C | J3 Hirose CX90M-16P | USB2 D+/D− 양 방향 결합, SBU NC, shield/MID 접지, mid-mount |
| CC 검출 | U12 TUSB320LAIRWBR | PORT=GND(UFP), ADDR=NC(GPIO), EN_N=GND, 내부 Rd 사용 |
| 독립 보조전원 | U13 TPS7A2033PDQNR | VBUS→USB_AUX3V3, CC·제어 회로 공급 |
| 브리지 돌입 완화 | U40 TPS22919DCKR | VBUS→USB_BRIDGE_5V, 고정 소프트스타트, QOD–출력 100Ω |
| USB MPSSE | U11 FT232HQ | USB2 High-Speed, QFN48+EP 8×8mm, 내부 3.3V/1.8V 전원 사용 |
| 생산 설정 | U14 93LC56BT-E/MNY | x16 EEPROM, AC8 PWREN#, AC9 SLEEP#, 100mA descriptor |
| 클럭 | Y1 ABM8N-12.0000MHZ-8-B1U-T3 | 12MHz, CL8pF, C107/C108 각 12pF C0G 1% |
| 레벨 변환 | U15 SN74AXC4T774RSVR | A=IO_1V8, B=USB_AUX3V3, TCK/TMS/TDI B→A, TDO A→B |
| JTAG 선택 | U16 TMUX1574RSVR | A=기존 J2, B=USB; 전원 유효하지 않으면 모두 분리 |
| 느린 입력 처리 | U17/U19 SN74LVC1G97DCKR, U18 SN74LVC1G98DCKR | Schmitt AND/NAND/inverter; target 전원 차단 시 Ioff |
| 열거상태 전달 | U41 SN74LVC1G07DCKR | FT 전원의 PWREN#를 AUX pull-up의 open-drain으로 전달 |
| ESD | D4 TPD4E05U06DQAR, D5 TPD1E10B06DYAR | D+/D−/CC1/CC2 및 VBUS의 ESD 귀환 |

위의 핀 번호와 모든 수동소자 값은 생성 모듈에 명시한다. R44/R45는 **0Ω** 기본값이다. FT232H의 내부 USB 종단을 사용한다. VCCD에는 C96 4.7 µF와 C97 100 nF를, VPHY/VPLL에는 각각 BLM15AG601SN1D와 C100/C101 100 nF를 사용한다. FTDI v1.82의 5 V 버스 전원 예에서 VPHY와 VPLL의 4.7 µF 위치는 미실장이고, Adafruit의 공개 FT232H 브레이크아웃은 각 필터 뒤에 10 µF를 사용한다. [FTDI 버스 전원 도면](https://datasheet.lcsc.com/datasheet/pdf/a5477c06d1b04eeabd99a41787031fb7.pdf?productCode=C82158#page=52) · [Adafruit 브레이크아웃 원본 회로도](https://github.com/adafruit/Adafruit-FT232H-Breakout-PCB/blob/master/Adafruit%20FT232H.sch)

FTDI의 VPHY/VPLL 동작 범위는 **3.0–3.6 V**다. 고속 PHY 전류 최대 60 mA와 비드 저항 0.62 Ω을 적용하면 FB20의 보수적인 DC 강하는 **37.2 mV**이며, PCB 강하와 고속 과도응답은 계측에 포함한다. 최신 조립품에서 C96/C100/C101 양단의 외곽 접근점 여유는 각각 **0.213/0.130/0.130 mm**다. J3 전원과 세 지점을 함께 측정해 480 Mb/s USB 통신과 FPGA 주전원 투입 중 동작 범위를 확인한다. 100 nF 회로를 우선 시험하고, 벌크 추가 여부는 주전원 투입 때의 강하와 비드 뒤 링잉 파형으로 판단한다. [FTDI 전기 특성 표 5.4](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=43) · [Murata 비드 사양](https://www.murata.com/products/productdata/8796740059166/ENFA0018.pdf?1641439816000=#page=1) · [프로브 좌표](data/a3-usb-probe-map.json) · [초도 시험](manufacturing/a3-usb-first-article.md)

## 전원 허용 조건과 전류

VBUS는 5V sink 용도이며 USB PD 고전압을 요청하지 않는다. `USB_VBUS_5V`는 D5 ESD 소자 뒤의 공통 입력 이름이다. D5의 ESD clamp 전압은 IC의 5.5V 동작 상한보다 높으므로 이 회로를 지속적인 DC 과전압 보호로 표현하지 않는다. 유효한 USB2 장치 측 VBUS 하한 4.4V에서도 FT232H VREGIN의 3.6V 하한에 여유가 있다. [FT232H §5](https://www.ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT232H.pdf), [TPD1E10B06](https://www.ti.com/lit/ds/symlink/tpd1e10b06.pdf).

CC controller의 OUT1=`USB_CC_HIGH_N`은 기본 전류·분리 상태에서 high, 1.5A 또는 3A 광고에서 low다. R40=887kΩ 1%로 VBUS_DET를 연결한다. 별도 5.1kΩ Rd를 병렬로 달지 않는다. NTC 초도판에서는 TP14의 실크가 `OUT1`이고 이전 SPI판에서는 `CC1`이다. TP14는 전면 `(104.94, 107.315)mm`의 지름 0.5mm 노출 패드이며 미세 침형 프로브가 필요하다. 부품이 없는 전용 land `x61:TestPoint_Pad_D0.5mm_FineProbe`를 사용하고, 실제 접촉·접근성은 조립품에서 확인한다. TP15에서 OUT2를 관찰하며 NTC판의 표기는 `OUT2`다. USB 보조전원은 FT232H VCCD의 정량적인 외부 부하 한도가 데이터시트에 명시되지 않은 점을 고려하여 독립 LDO로 공급한다. FT VCCD에는 FTDI가 안내한 내부 VCCIO/PHY/PLL와 외부 EEPROM만 직접 연결한다. [TUSB320LAI 전류 검출·GPIO 모드](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf), [TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf).

FPGA 주전원 경로는 별도 [card_source_design.py](../scripts/card_source_design.py)가 구현한다. 경계는 다음과 같다.

| CC_HIGH_N | PWREN_N | USB_MAIN_EN | 상태 |
|---:|---:|---:|---|
| 1 | 1 | 0 | 분리, 열거 전 또는 기본 전류 |
| 1 | 0 | 0 | 열거되어도 기본/A-to-C 전류이면 브리지만 동작 |
| 0 | 1 | 0 | Type-C 고전류 광고가 있어도 미구성·suspend이면 주전원 차단 |
| 0 | 0 | 1 | Type-C ≥1.5A 광고이며 USB 구성·awake인 경우 주전원 허용 |

주전원은 TPS2553 제한기→TPS62162 3.3V buck→TPS2117의 U33.6 USB 입력으로 연결된다. FPGA rail 예산, TPS2553 한계, 슬롯 우선 및 역류 조건은 해당 전원 문서와 회로를 따른다. 500mA USB 열거 자체를 FPGA 전원 허가로 사용하지 않는다.

현행 회로에서 VBUS에 직접 연결된 C90 2.2 µF, C93 1.0 µF와 C131 0.1 µF의 명목 합계는 **3.3 µF**다. 브리지 전원은 U40 뒤의 C94 4.7 µF와 C95 0.1 µF로 **4.8 µF**, 주전원은 U31 뒤의 C132·C137·C139 각 22 µF로 **66 µF**다. U32의 VIN과 EN은 같은 스위칭 후 5 V 넷에 연결돼 주전원 시동과 벌크 충전이 겹칠 수 있다. TPS22919의 5 V 전형 슬루율 3.2 V/ms와 4.8 µF를 곱한 커패시터 충전 전류는 15.4 mA다. 이 수치는 전형 특성으로 케이블 연결 순간의 직접 충전과 FT232H 부하 전류가 추가된다. R43 100 Ω와 내부 QOD 공칭 24 Ω에서 스위치가 바이어스된 동안의 90→10% 무부하 방전은 약 1.31 ms다. VBUS를 뽑으면 내부 방전 경로가 약해질 수 있으므로 재연결 전 잔류 전압을 측정한다. 새 동박과 온저항 0.25 Ω, 100 mA 브리지 예산, 40 mV 귀환 여유로 계산한 U11.40은 J3 4.40 V에서 약 4.326 V다. FT232H의 5 V 모드 입력 하한은 3.6 V다. [TI 스위칭과 방전 특성](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=5) · [FT232H 전기 특성](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=42) · [계산 원자료](data/a3-u40-sc70-review.json)

U32의 VOS는 L4 출력 쪽에 있다. 전면·In2에 포어를 추가하고 트랙 네 곳을 넓힌 뒤, 85°C·0.70 A 동박 모델에서 VOS–U33.6 전압강하는 **95.35 → 88.51 mV**다. 수정 동박과 다른 넷·드릴까지의 최소 이격은 각각 0.135/0.235 mm다. [수정 전후 확대](../review/a3-direct-monitor/a3-usb-envelope-comparison.png) · [전류 경로와 거버 검증](data/a3-usb-envelope-review.json)

현행판의 U32–C132 입력 배선은 루프의 배치 투영 면적을 2.105 mm²로 줄였고 C132–U32 PGND 인출은 0.42 mm다. B.Cu 국부 접지 인출은 C132·C133·C138에서 비아로 수직 진입한다. 저전압 기동과 실제 리플은 슬롯에서 분리한 카드의 외부 USB-C 시험에 포함한다. [현행 배선과 근거](emi-noise-layout.md#현행-u32-입력-루프와-접지-인출)

U31은 WSON `TPS2553DRVT`이며 온저항 최대 150 mΩ을 계산에 적용했다. U31의 R131 30.1 kΩ ±1%와 TI 식으로 계산한 전류 제한은 **최소 0.786 A, 공칭 0.860 A, 최대 0.945 A**다. 별도 브리지·CC 할당 0.100 A를 더한 정적 상한은 **1.045 A**다. 75% 벅 효율과 0.70 A 출력 부하를 가정하면, 커넥터 입력 4.75 V에서 주 분기 0.696 A, 포트 합계 0.796 A, U32 입력 4.555 V다. 커넥터 4.40 V에서는 주 분기 0.757 A, 포트 합계 0.857 A로 계산되지만, U32 입력 4.192 V는 PWM 출력 정확도 표의 `VIN ≥ VOUT + 1 V` 조건에 못 미친다. 같은 이유로 4.50 V에서도 U33.6 전압을 실측해야 한다. GPIO의 1.5 A에서 OUT1/OUT2는 LOW/HIGH, 3.0 A에서는 LOW/LOW다. 기본 전류에서는 OUT1이 HIGH다. U30은 OUT1과 FT232H PWREN#을 함께 사용한다. 광고 하향과 절전은 실제 CC·전류 파형을 기준으로 판정한다. [TI TPS2553 §8.3.4](https://www.ti.com/lit/ds/symlink/tps2553.pdf#page=16) · [TI TPS62162 전기적 특성](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=6)

MLCC의 실제 DC 바이어스 곡선으로 계산한 전하량과 파형별 판정은 [외부 USB 초도 전원 시험](manufacturing/a3-usb-first-article.md)에 있다.

4.40 V 입력, 0.70 A 출력, 70% 벅 효율의 민감도 계산에서 U31 최저 한계 대비 여유는 R131 30.1 kΩ에서 −27 mA, 27.4 kΩ에서 +52 mA다. 이 조건에서 U32 입력은 PWM 출력 정확도의 보증 조건보다 낮으므로 부하가 걸린 U33.6을 확인한다. 방전 상태에서 부하 인가 지연을 포함한 모델은 두 값 모두 UVLO 차단 없이 기동했다. 0.70 A를 일찍 가한 스트레스 조건은 두 값 모두 5 ms 안에 3.3 V의 99%에 도달하지 못했다. 표준 초도 조립은 30.1 kΩ이며 별도 시험기에서 27.4 kΩ을 비교한다. [계산 파형](../review/assets/manufacturing/a3-usb-charge-overlap.svg) · [비교 부품과 시험 절차](manufacturing/a3-usb-r131-rework.md)

U32 출력의 실장 커패시터는 C133·C138 각 22 µF와 C135 2.2 µF로 명목 **46.2 µF**다. 데이터시트의 약 25 mV/µs 전형 상승률을 그대로 대입하면 커패시터 충전에만 출력 측 **1.155 A**가 필요하다. 실제 MLCC 실효 용량과 입력 제한기에 따라 달라진다. 외부 시험에서는 VBUS·U31 OUT·U32 VOS·U33 VIN2와 포트 전류를 함께 기록해 U32 반복 기동, U31 전류 제한과 브리지 재열거를 확인한다. [TI TPS62162 소프트스타트](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=11) · [검토 수치와 계산 입력](data/a3-usb-envelope-review.json)

열거 전 예산은 브리지와 CC/EEPROM/제어 회로를 합쳐 100mA 이하, suspend는 USB2 허용 범위 이내로 검증해야 한다. FT232H의 54mA 등 전형 전류를 최대 보증치로 바꾸어 계산하지 않는다. 실제 부품·온도·USB 상태에 따른 최대 입력전류가 아직 측정되지 않았으므로 이 문서의 전원 정책만으로 USB 적합성 시험 통과를 주장하지 않는다. `USB_PWREN_N`은 AUX에서 pull-up하고 U41 Ioff open-drain으로 받으므로, FT 내부 전원 기동 전에 주전원 허가가 잘못 low가 되는 경로를 방지한다.

## EEPROM과 클럭

FT232H는 EEPROM이 없으면 기본 USB descriptor가 **500mA**이며 AC8이 자동으로 PWREN#가 되는 것도 아니다. 따라서 U14는 필수 실장이다. 생산 과정에서 VID 0403/PID 6014, bus-powered, 최대100mA descriptor, 고유 serial, AC8=PWREN#, AC9=SLEEP#, USB suspend 시 I/O pull-down, remote wakeup off, PWRSAV off를 기록하고 전원 재접속 후 read-back한다. EEPROM 이미지의 검증 전 기본 상태는 FPGA USB 주전원 off다. 이는 USB 브리지 생산 설정이며 FPGA 펌웨어가 아니다. FTDI VID/PID는 FTDI 칩과 해당 사용 조건을 따르며 별도 제품 VID를 발급했다고 주장하지 않는다. [FT232H §7·§8](https://www.ftdichip.cn/Support/Documents/DataSheets/ICs/DS_FT232H.pdf).

현행 U14는 **93LC56BT-E/MNY**, 8핀 TDFN의 x16 고정 조직이다. U14의 CS는 1번, CLK는 2번, DI는 3번, DO는 4번이다. DO는 R48 2 kΩ을 거쳐 U11.43 EEDATA 및 U14.3 DI의 공통 노드에 연결된다. DO·CLK·CS에는 각각 10 kΩ 풀업을 사용한다. U14.8 VCC는 C109 100 nF로 바이패스하며 U14.5와 노출 패드 9는 GND, 6·7은 NC다. [Microchip 93xx56 패키지 핀 배치](https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/93AA56X-93LC56X-93C56X-2-Kbit-Microwire-Compatible-Serial-EEPROM-Data-Sheet.pdf#page=2) · [현행 넷리스트 검사](data/a3-usb-startup.json)

선택 crystal은 초기 ±10ppm, −20…70°C에서 ±10ppm 등급, 첫해 aging ±2ppm의 조합이다. FTDI의 ±30ppm 요구를 만족하도록 부하 오차까지 확인한다. 12pF 두 개는 기생용량 2pF 가정으로 CL≈8pF가 되는 시작값이며 실제 발진 주파수·기동·drive를 확인해야 한다. 늘 켜진 외부 oscillator를 사용해 suspend 전류를 소모하는 구조는 채택하지 않았다. [ABM8N 데이터시트와 부품번호 옵션](https://abracon.com/datasheets/ABM8N.pdf).

## FT232H PHY·PLL 바이패스 시험판

**[현재 R4.10](manufacturing/a3-ntc-r4.md)에서는 C172와 C173에 USB용 부품을 넣으면 안 된다.** C172는 U47 지연용 100 pF, C173은 U46 기동용 10 nF다. FB20 후단은 U11.3과 C100, FB21 후단은 U11.8과 C101에만 이어진다. 아래 4.7 µF 시험 조합은 별도 PCB에만 적용한다.

이전 A3 NTC 초도판을 바탕으로 C172·C173을 기본 미실장으로 둔 시험판을 별도 제작용 데이터 세트로 정리했다. NTC판 하면에서 C172를 옮겨 열린 비아 홀과의 겹침을 없앴고, 상면 C173도 옮겨 랜드와 드릴 사이 여유를 확보했다. [이전 NTC 배치·검증 및 외부 시험](manufacturing/a3-ntc-ftdi-options.md)

### 이전 SPI 비교판

SPI 초도 기준에서 **C172(VPHY, FB20 후단)**와 **C173(VPLL, FB21 후단)**을 추가한 8층 KiCad 시험판을 만들었다. 둘 다 기본 미실장이다. 시험용 부품은 0402 Murata `GRM155R61A475MEAAJ`, 4.7 µF/10 V X5R, 최대 높이 0.65 mm다. 실제 3.3 V 유효 용량은 DC 바이어스, 온도와 부품 공차에 따라 달라진다. C100/C101 100 nF는 기존 자리에서 고주파 바이패스를 담당한다. [부품 도면](https://www.mouser.com/datasheet/2/281/1/GRM155R61A475MEAA_01A-1983870.pdf) · [FTDI 전원 예제](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=45) · [시험판 KiCad·CAM·BOM/CPL·STEP ZIP](../review/a3-ftdi-bypass/A3-FTDI-BYPASS-ENGINEERING.zip)

| 변경 | 실제 배선과 조립 공간 |
| --- | --- |
| C172 하면 `(108.70, 84.10)` | C100.1까지 1.119 mm, 기존 접지 비아까지 0.519 mm. 가장 가까운 코트야드는 C100이며 간격 0.190 mm. [하면 거버 확대](../review/a3-ftdi-bypass/A3-FTDI-PHY-CAM.png) |
| C173 상면 `(120.10, 83.10)` | 상면 0.408 mm와 In4 3.504 mm로 기존 PLL 전원선에 접속한다. 접지선 0.957 mm는 기존 스티칭 비아에 닿는다. 가장 가까운 코트야드는 L2이며 간격 0.150 mm다. 옵션 실장 때 벅 리플 결합 여부를 비교한다. [상면 거버 확대](../review/a3-ftdi-bypass/A3-FTDI-PLL-CAM.png) |

추가 트랙 10개는 폭 0.15 mm로 수평·수직·45°로 배선했다. C173 전원 전환에만 **Ø0.39 mm 랜드 / Ø0.15 mm 완성 홀**을 추가했다. 보정 공구 Ø0.182 mm와 반경 공정 예산 20 µm를 적용한 링은 **84 µm**이며 최소 이종 동박 이격은 **0.248 mm**, 인접 홀 보정 이격은 **0.683 mm**다. 이 수치는 PCB 형상 모델이며 보정 조건과 실제 도금은 제조사 DFM에서 확인한다.

ERC·DRC·미연결·회로도 대조는 각각 0건이다. 넷리스트에서 기존 425개 넷에 옵션 캐패시터 핀 네 개만 추가됐다. 기존 트랙·풋프린트는 위치를 유지했고, 접지 기준면 60개 구간 및 스위칭 노드와 기존 민감 넷 이격 112개 비교가 일치했다. 독립 CAM에서 15개 거버, 선택 랜드 네 곳, 기존 드릴·슬롯 656개와 추가 PTH 한 곳을 대조했다. 기본 조립의 CPL 275개 및 양면 스텐실 개구는 기준판과 일치한다. ZIP의 STEP은 두 옵션을 실장한 국부 형상 비교용이다.

USB-C 시험은 X61에서 카드를 분리해 수행한다. 기본 미실장, C172만, C173만, 두 개 실장을 각각 비교한다. USB 480 Mb/s 전송 및 FPGA 전원 분기 투입 중 VPHY/VPLL이 **3.0–3.6 V**를 유지하고 재열거가 없는지 기록한다. 연결 직후 과도 전류, 스위칭 리플과 suspend 전류도 함께 본다. SPI 초도 견적판과 이 시험판의 제작 데이터는 각각의 ZIP에 있다. [외부 USB 브링업](manufacturing/a3-usb-first-article.md) · [FTDI 표 5.4](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf#page=43)

## JTAG 격리와 시험

FT232H 핀은 AD0=TCK, AD1=TDI, AD2=TDO, AD3=TMS, AD7=ARM이다. AD7은 reset 기본 입력 상태에서 4.7kΩ pull-down으로 low다. 표준 호스트 MPSSE 명령으로 신호 방향·초기 출력값을 설정한 뒤 ARM을 high로 해야 USB 경로가 선택된다. 이 작업에서는 호스트 코드나 FPGA bitstream을 작성하지 않는다.

`USB_JTAG_SELECT = ARM AND SLEEP_N`, `USB_JTAG_OE_N = NOT(SELECT AND ALL_RAILS_OK)`, `JTAG_ISOLATE_N = NOT(ALL_RAILS_OK)`다. `ALL_RAILS_OK`는 전체 FPGA rail 정밀 감시 회로의 3.3V push-pull 출력이다. target 쪽 LVC 입력은 이 3.3V를 허용하며 target의 IO_1V8 전원 차단 시 Ioff를 제공한다. IO_1V8는 회로의 1.8V 계열 이름이며 A3 조정 명목값은 약1.848V다. [LVC1G97](https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf), [LVC1G98](https://www.ti.com/lit/ds/symlink/sn74lvc1g98.pdf).

TMUX의 기본 선택 A는 J2다. USB가 선택되면 J2의 네 신호가 FPGA에서 분리된다. 기존 J2 핀3…6은 J2_TCK/TMS/TDI/TDO로 분리하고, FPGA의 JTAG_T* pull-up/down은 그대로 target 측에 둔다. U15의 방향 제어는 DIR1/2/3=GND, DIR4=IO_1V8이다. TCK/TMS/TDI에는 각33Ω, TDO에는 FPGA 출력 직후33Ω를 둔다. TDO는 선택된 한 포트로만 전달한다. [AXC4T774 전원 차단 격리](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf), [TMUX1574 fail-safe control 및 power-off protection](https://www.ti.com/lit/ds/symlink/tmux1574.pdf).

TP12…TP19는 VBUS, AUX3V3, CC_HIGH_N, CC_OUT2, PWREN_N, ARM, SELECT, OE_N 순서다. 하드웨어 시험은 C-to-C 양 방향, A-to-C bridge-only, blank/configured EEPROM, USB suspend/resume, target off 상태에서 JTAG 전압과 누설, 낮은 TCK의 IDCODE 순서로 실시한다. J2 VTREF는 감지 출력이고 전원 입력이 아니다. USB와 J2를 물리적으로 함께 연결해도 mux 선택이 확인되기 전 두 프로그래머의 동시 조작을 시험 조건으로 삼지 않는다.

## 기구·제조 제약

CX90M-16P는 11.00×6.55mm, 전체 높이 약2.96mm의 mid-mount다. 제조사 top-view PCB pattern을 custom KiCad footprint로 구현했다. 좌표 원점은 전방 고정탭 중심이고 +Y가 케이블 방향이다. 패드열 Y=−3.85, 컷아웃 뒤쪽 Y=−3.10, 컷아웃 폭9.35±0.05mm, 고정탭 X=±5.40mm, 후방탭 Y=−3.23이다. 포트 쪽 고정탭 drill은0.50×1.80mm, 후방은0.50×2.05mm의 plated slot이다. 원본 그림의 R0.25/R0.55는 **고정탭 slot/pad의 반경**이며 보드 컷아웃 코너 반경의 지시로 혼동하지 않는다. 컷아웃 코너는 제조 공구와 실제 shell 간섭을 추가 검증한다. [Hirose 설계 지침 rev4.10 §3.3·§4.2](https://www.hirose.com/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=Guideline&lang=en&documentid=CX90M-16P_4800513000_Design%20Guide_En).

표준 추천 PCB는0.8mm이지만 제조사 §4.4는 더 두꺼운 PCB에서 PIP 홀의 solder 부족을 피하도록 stencil opening을 조정하라고 안내한다. 카드 PCB는1.0mm를 유지한다. 신호 SMT paste는 footprint에 있고, PTH paste는 의도적으로 자동 생성하지 않는다. 조립업체가0.1mm stencil 기준의 PIP paste량·개구를1.0mm PCB에 맞춰 승인해야 한다. 포트 몸체는 nominal 높이만으로 Mini Card 상면2.4mm/하면1.35mm와 실제 X61 간섭 검사를 대체할 수 없다. U11의 패키지는 최대 0.90 mm다. 현행 조립 STEP과 CPL에서 U14 EEPROM은 상면에 있고 도면 최대 높이는 0.80 mm다. 하면 U40 도면 상한은 1.10 mm이며 하면 한도까지 0.25 mm를 확보했다. X61 실측이 남아 있다. [현행 하면 높이 검사](a3-x61-fit.md)

전방 고정탭 copper 폭은 제조사1.10±0.05mm 범위의 하단인 **1.05mm**로 정했다. drill 0.50mm와 중심을 유지하여 slot의 좌우 copper 폭은0.275mm이고, 공칭 보드 컷아웃과 copper 간격은0.20mm다. 이는 선택한 제조 간격을 확보하기 위한 조정이며 stencil 수정과 함께 조립 검토에 기록한다. Y=+2.62는 추천 PCB edge 위치이고, 부품 입구는 전방탭에서+2.45±0.10mm이므로 혼동하지 않는다. [Hirose 2D 도면 EDC-632317](https://www.hirose.com/en/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=2DDrawing&lang=en&documentid=D174082_en).

공식 STEP은 [vendor/CX90M-16P-official.stp](../review/3d/vendor/CX90M-16P-official.stp)에 원본 그대로 보관했다. KiCad 결합은 offset(0,2.20,−1.18)mm, rotation(0,0,0)이다. Open CASCADE가 원본 STEP 조립 변환을 적용한 뒤 18개 solder flat이 각0.30×0.90mm pad 안에 들어가는 것을 계산했고, 4개 고정탭 및 cable 방향을 확인했다. 1.0mm 시험 PCB의 실제 KiCad 앞사선·뒷면 렌더도 확인했다. 모델상 상면 높이는1.58mm, PCB하면 돌출은0.385mm다. 이 값은 명목 형상이며 공차·solder fillet·실제 X61 bracket 간섭의 합격 판정은 아니다. [기계 검증 수치](../review/3d/vendor/CX90M-model-check.json), [공식 3D 다운로드](https://www.hirose.com/en/product/document?clcode=CL0480-0513-0-00&productname=CX90M-16P&series=CX&documenttype=3DDrawing_STEP&lang=en&documentid=CX90M-16P_4800513000_3D_STEP).

60 Ω 초도판에 적용한 조립 STEP에서는 네 고정탭 끝이 하부 절연면보다 0.564–0.614 mm 위에 있다. 공장에는 슬롯의 도금 후 치수와 별도 납 공급 방법을 요청하고, 초도품에서는 탭과 슬롯 벽 양쪽의 납 젖음을 확인한다. [슬롯 가공 및 납땜 절차](manufacturing/a3-j3-assembly.md) · [Gerber와 STEP 중첩도](../review/assets/manufacturing/a3-j3-slot-process.svg)

USB2 배선은 D+/D− 90Ω 차동, 연속 기준면, ESD를 커넥터에 밀착, A/B 접점의 짧은 합류, 불필요한 stub·via 최소화가 목표다. JTAG 직렬저항은 구동원 바로 옆에 둔다. U11 EP의 접지 및 전원 bypass를 우선하며 oscillator 배선과 스위칭 노드를 분리한다. 현재 생성기의 초기 부품 좌표는 배치·배선 완성 검증을 대신하지 않는다.
