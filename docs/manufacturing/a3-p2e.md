# P2E E.1h · X61 WWAN 절전 전원과 열 차단점 조정

**S2 소량 조립**은 S1에서 FB1, C173과 저항 8곳을 변경했다. [저항별 계산과 시험 조건](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-resistors.md)은 ZIP의 `P2E-resistors.md`와 같다. 기본 BOM·CPL은 300개 실장, 114품번이다. FB1 60 Ω, FB2 120 Ω, C173 8.2 nF, R180 309 kΩ, R181·R182 332 kΩ을 함께 적용한다. 이전 부품표와 섞지 않는다.

E.1h는 E.1g와 같은 8층, 부품 배치, 홀 수와 지름으로 비아 644개의 최소 랜드를 넓혔다. U2.8의 접지 비아를 패드에서 빼고 C23 부근의 SerDes 감지선을 포함해 23개 넷을 정리했다. ZIP의 `Drawings/P2E-spacing.svg`는 실제 거버와 드릴에서 읽은 18곳의 확대도다. 실장과 회로 시험 CSV에는 E.1 표기를 쓴다. `Drawings/P2E-planes.svg`와 `Checks/Reference.json`에 D.2와 비교한 77개 구간의 거버 판독 결과가 있다. [변경 내용과 실물 확인 항목](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/emi-noise-layout.md)

**8층 설계 검토판이며 제작과 X61 장착은 보류한다.** 호스트에서 1.5 V가 살아 있어야 기동하는 카드다. J1.48이 상시 무전원이거나, 정상 동작 중에 먼저 꺼지거나, 복귀 시 너무 늦게 켜지면 이 설계를 쓰지 않는다. 시험 대상 X61의 FRU와 실제 파형은 확보 전이다. USB-C는 카드를 모든 슬롯에서 분리한 뒤에만 사용한다.

[검토 화면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/index.html#p2e) · [배선 확대](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E.svg) · [카드 설계와 검사 자료](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip) · [수치와 열 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e.json)

[방전과 재기동 검증](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-cycle.md) · [두 저항 시험 위치도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-pair.svg) · [온도 오차와 재기동 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-cycle.json)

온도 조정은 R174가 10 kΩ인 기본 회로에서만 시행한다. 1.5 V 소실 후 TP7의 방전이 늦을 때 검토하는 2.87 kΩ / 499 Ω 조합은 별도 시험이다. 한쪽만 교체한 상태에서 전원을 넣지 않는다.

[기동 시간과 보호 여유](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.md) · [C144·C147 하면 교체도](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-P2E-timers.svg)

기본 BOM에서 C144는 100 pF, C147은 1 nF이고 C166은 미실장이다. 커패시터 대체는 보호 여유와 전류 중첩을 측정하는 지그 시험에 한정한다. 온도 설정과 혼용하지 않는다.

## E.1h 조립 전 대조

**구형 FT232H 시험판의 C172·C173에 대한 4.7 µF 작업표를 이 기판에 적용하지 않는다.** E.1h의 C172는 U47.5에 연결된 220 pF, C173은 U46.9에 연결된 8.2 nF다. 두 부품 모두 전원 인가 시간을 결정한다. FB20·FB21 뒤에는 C100·C101 100 nF가 실장되고 추가 4.7 µF 자리는 없다. U11 VCCD의 C96과 VREGIN의 C94는 각각 4.7 µF다. USB-C 단독 시험에서 두 필터 후단 리플과 재연결 동작을 확인한다.

| 검토 항목 | 현행 회로와 실장 | 확인할 사항 |
|---|---|---|
| U43 DVCC | 3번은 GND, 4번 전원은 VIN_PROTECTED다. 5번 오픈드레인 출력을 R118 100 kΩ이 TP37에서 VIN_PROTECTED로 당긴다. | [ADI 핀 설명](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=8)에 따른 접지 설정을 유지한다. TP37 실제 상승을 확인한다. |
| REFCLK | R1·R2는 BOM·CPL에서 제외하고 페이스트를 제거했다. J1.13과 .11에서 C3·C4를 거쳐 U1.Y11과 Y12로 간다. | 호스트 파형과 수신단 바이어스·종단을 함께 확인한다. |
| U15 전원 | U15.13 VCCB와 C110은 U13의 USB_AUX3V3, U11.12·24·46 VCCIO는 U11.39의 USB_FT3V3다. 두 전원은 분리된 상태다. | [TI 전원 순서](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf#page=24)는 변환기 자체에 적용된다. [FT232H의 VCCD](https://ftdichip.com/wp-content/uploads/2023/09/DS_FT232H.pdf#page=44) 부하와 U11.15 역급전을 확인하기 전에는 VCCB를 옮기지 않는다. TP13·C96.1·TP19·FT_TDO를 기동·절전·분리 때 관측한다. 전원 두 개를 단락하지 않는다. |
| JTAG 선택 | J2.3~6의 각 넷은 U16과만 이어진다. FPGA의 TDO는 R59를 거쳐 U16.10에 연결된다. | U16.13의 격리와 TP18 선택, TP19 출력 허가를 확인한다. |
| USB D−와 전류 광고 | R45.1은 USB_DM_PORT, .2는 U11.6의 USB_DM이다. VBUS는 별도 넷이다. U12.7 OUT1이 U30.1에 연결되고 OUT2는 TP15로 간다. | [TI TUSB320LAI 표 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf#page=12)에서 OUT1/OUT2는 접속 기본 H/L, 1.5 A L/H, 3 A L/L이다. OUT1과 TP16의 PWREN#이 모두 LOW일 때 TP30의 주전원 허가를 확인한다. |
| 입력 제한과 고장 진단 | U2는 TPS259470ARPWR, R13은 3.92 kΩ이다. TPS2553DRVT와 30.1 kΩ은 USB 분기 U31·R131이다. R15는 SELECTED_3V3에서 TP6을 풀업한다. | 두 입력 경로의 제한값을 섞지 않는다. U2가 차단되고 선택 전원이 살아 있을 때 TP6을 측정한다. |

ZIP 전체를 풀고 `Checks`에서 `python test_p2e_card.py`를 실행하면 위 넷과 실장, 18장 ERC, 일반·확장 DRC 및 시간 계산의 경계를 재검사한다. 입력 파일은 같은 ZIP의 `Checks/net.xml`, `Assembly`와 판정 자료다. 실물의 전압과 타이밍은 별도 측정한다.

## 선택 근거

공개된 X61 06216-1의 [CN10 접점](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=42), [기동 제어](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=72), [전원 스위치](https://www.informaticanapoli.it/download/SCHEMIELETTRICI/IBM-LENOVO/IBM_X61.pdf#page=73)를 대조했다. VCC1R5B는 U55, VCC3WAN은 Q75를 경유한다. 실장 옵션과 절전 제어에 따라 두 전원이 다르게 움직일 수 있다. SATA II BIOS 변경만으로 해당 기기의 전원 순서나 PCIe 열거를 판단할 수 없다.

[Mini Card CEM Rev 1.2 §3.2.4.2 및 §3.4.3](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf#page=55)에서 1.5 V 소실, 3.3 Vaux 유지, 깨우기 비활성인 D3cold의 1초 평균 한도는 5 mA다. D.2는 U2 EN이 입력에 묶여 있어 3.3 V가 유지되면 FPGA 전원이 계속 살아남을 수 있다. E.1은 전원 허가 경로를 분리한다. 이 변경에는 새 동박이 필요하다. D.2에서 R173만 바꿔도 되는 **온도 조정과 별개**다.

| 상태 | D6 입력 | 예상 결과와 판정 기준 |
|---|---|---|
| 정상 슬롯 | J1.48에 1.425~1.575 V, 슬롯 3.3 V 유효 | U48.4가 U2.1을 올려 기존 전원 순서 시작 |
| 절전 시험 | 슬롯 3.3 V만 유지 | U2.1이 내려가고 VIN_PROTECTED 방전. 잔류 전류 측정 필요 |
| 호스트 두 전원 모두 꺼짐 | USB 분리 | 역급전과 방전을 검사. 5 mA 판정은 적용하지 않음 |
| 카드 단독 USB-C | U30·U31·U32가 허가한 USB_MAIN_3V3 | D6.1을 통해 기동. VBUS 또는 USB_AUX3V3만으로는 기동하지 않음 |
| USB와 슬롯 동시 연결 | 전원 경합과 측정 왜곡 가능 | 시험 금지. U33의 우선 선택만으로 동시 사용을 허가하지 않음 |

## 회로와 수치 검토

- 1쪽 J1.48만 감지에 쓴다. 6·28과 WAKE#는 NC다. 10쪽 D6(BAV70M,315)의 A1은 USB 주전원, A2는 J1.48, 공통 캐소드 3번은 RUN_SENSE다. R185 100 kΩ이 내린다. 1.575 V에서 저항 분기 전류 상한은 15.91 µA다. 다이오드 역누설과 센서 입력 전류는 별도다. 두 전원 사이 DC 직결은 없다. 전원이 없는 쪽의 잔류전압을 측정한다.
- [BAV70M 표 7과 그림 7](https://assets.nexperia.com/documents/data-sheet/BAV70M.pdf)에서 25°C, 1 mA 시험의 순방향 강하 최대는 715 mV다. 실제 저전류·저온 한계에는 적용할 수 없다. 1.425 V에서 배선·접지 오차 30 mV와 U48 최대 상승 문턱 505 mV를 빼면 허용 강하는 890 mV다. 강하 850 mV 가정은 +40 mV, 900 mV 가정은 −10 mV다. 가장 추운 사용 조건에서 D6.3을 실측한다. 경계 근처에서 느린 전압 변화나 잡음으로 U2가 반복 전환되면 중지한다.
- [TPS3895A 6~7쪽](https://www.ti.com/lit/ds/symlink/tps3895.pdf#page=6)의 U48은 SELECTED_3V3로 전원과 ENABLE을 함께 구동한다. C175는 100 nF다. 5번 CT는 의도적으로 개방했다. [TPS259470A 8~9쪽](https://www.ti.com/lit/ds/symlink/tps25947.pdf#page=9)의 U2 공급 상승 문턱 하한 2.44 V에서 U48 VOH 하한 계산은 1.952 V다. U2 상승 문턱 상한 1.223 V보다 729 mV 높다. VOL 상한 0.30 V에서 최저 소비 모드 기준 0.45 V까지 여유는 150 mV다. 이는 정상 전원·지정 출력 부하에서의 정적 비교다. 기동 램프와 전원 소실 중 출력은 별도로 확인한다. 2쪽 U2.5 공급과 U2.1 허가 신호를 분리했다.
- 9쪽 D1의 R31을 1 kΩ에서 4.7 kΩ으로 올렸다. LED가 어두워질 수 있다. 입력 3.597 V와 저항 −1%에서 LED 전압을 0 V로 잡으면 0.773 mA 이하가 된다. R15와 R136이 모두 LOW로 당겨지고 R134·R135 분압기까지 더하면 네 분기의 단순 합은 약 1.19 mA다. U33·U2·U47·U48 자체 전류와 역누설, CLKREQ# 호스트 풀업 및 다른 신호 경로를 포함한 카드 총전류는 미확인이다. [TPS2117](https://www.ti.com/lit/ds/symlink/tps2117.pdf#page=6)의 개별 역전류 조건으로 완성품을 판정하지 않는다.
- Q1은 슬롯 3.3 V가 남으면 CLKREQ#를 계속 요청할 수 있다. 호스트의 실제 REFCLK 정지·재개, 호스트 소비전력과 PERST#를 함께 검사한다. 절전 진입 시 호스트가 링크를 정리하기 전에 1.5 V가 내려가면 Surprise Down 위험이 있다. 1.5 V가 남는 절전에서는 이 회로도 계속 켜진다. 소프트웨어 전력 관리나 ASPM 동작은 검증 범위 밖이다.

## 온도 때문에 다시 제작해야 하는 경우

[세 설정의 온도 여유와 기동 전류 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-limits.md)도 참고한다. ZIP에는 같은 문서가 `P2E-limits.md`로 들어 있다. 기본은 -8C와 57.6 kΩ이다. 조립 전에 산업용 -8I를 선택하면 `Assembly/U1-8I/`의 BOM과 CPL 한 쌍만 사용한다. U1만 바꿔도 접합 온도 설계 목표는 75°C로 유지한다.

| R173 | TH1 명목 차단 / 복귀 | 적용 |
|---|---|---|
| 49.9 kΩ RT0402BRD0749K9L | 56.1 / 46.0°C | 접합 온도가 뒤늦게 올라가는 시제품의 조기 차단 비교 |
| 57.6 kΩ RT0402BRD0757K6L | 59.8 / 49.8°C | 기본 실장 |
| 71.5 kΩ RT0402BRD0771K5L | 65.6 / 55.5°C | 열 여유를 증명한 시제품 한 장의 사후 교체 |

TH1은 PCB에 있는 NTC다. 위 온도는 FPGA 접합 온도나 부품의 정격 한계와 다르다. 비교 조립은 전원과 케이블을 모두 분리하고 하면 R173 0402 하나만 교체한다. 상면 좌표계 X 128.940, Y 95.740 mm다. ZIP의 `Rework/R173-location.svg`와 조기 차단용 `Rework/R173-earlier.csv` 또는 지연 차단용 `Rework/R173-only.csv`를 사용한다. 세 값의 ERC·DRC·대조 0건, 438개 넷과 300개 실장 위치 동일, 15개 거버 및 2개 드릴의 제조 형상 동일을 확인했다.

71.5 kΩ에서는 동박 전위차와 납땜 오차를 포함해 차단 온도 상한으로 68.85°C를 쓴다. 접합 목표 75°C까지 6.15°C가 남는다. **접합과 TH1의 온도차 상한, 차단 후 추가 상승, 측정 및 모델 오차의 합이 6.15°C 이내**이고 정상 운전 TH1 상한이 61.15°C 미만인 경우에만 비교한다. FPGA 표면 온도만으로 판정하지 않는다. 실제 과열은 전력·냉각·주변 온도를 먼저 개선한다. 방열 경로나 센서 위치를 변경해야 할 때 PCB 변경을 검토한다. 75~85°C 차단 설정은 채택하지 않았다.

### E.1 실물에서 차단과 복귀 확인

1. ZIP의 `Checks/P2E-thermal.csv`에 시험 식별자, 원본 파형, 온도·부하·냉각 조건, 실제 실장한 저항의 profile(`p2e_49k9`, `ntc_57k6`, `ntc_71k5`)을 적는다. 정상 TH1 상한과 정상 접합 상한, 차단 때의 접합−TH1 상한, 차단 뒤 추가 상승과 동적 불확도를 °C로 기록한다. 같은 폴더에서 `python measure_p2e_thermal.py P2E-thermal.csv thermal-report.json`을 실행한다. 서로 다른 실장의 온도차·추가 상승을 같은 값으로 간주하지 않는다.
2. 판정에는 공차 계산을 바깥 방향으로 넓힌 차단 구간을 쓴다. 조기 52.45~58.70°C, 기본 55.90~62.65°C, 지연 61.15~68.85°C다. 방전 시험용 pair_2870_499에는 55.85~62.65°C를 적용한다. 정상 TH1은 각 하한 미만, 정상 접합은 75°C 이하여야 한다. 차단 상한에 양의 온도차와 추가 상승·오차를 더한 값도 75°C 이하여야 한다. 이때 허용하는 합은 조기 16.30°C, 기본 12.35°C, 지연 6.15°C, 방전 시험 12.35°C다. 실측으로 상한을 입증할 수 없으면 기본값을 유지하고 부하를 제한한다.
3. 고온·저온·센서 단선·단락 상태에서 기동을 막는지도 확인한다. 전원과 케이블을 제거한 상태에서 검사선을 준비한다. `P2E-inhibit.csv`에 시간(µs), TP7, R178.1, R177.1, TP35, TP9의 전압을 TP11 기준으로 기록한다. `python check_a3_thermal_captures.py ntc-inhibit --help`에 따라 방전 기동과 전원 중단 후 재인가를 나눠 판정한다. 입력 유효 이후 15 ms 이상을 기록하고 채널별 오차와 실측한 IO 꺼짐 상한을 쓴다. 이 시험은 기동 금지만 확인한다. 동작 중 실제 차단·복귀 온도와 전원 하강, PCIe 재열거는 별도 파형으로 확인한다.

## 시험 순서

1. 실제 FRU에서 M1.2로 슬롯 3.3 V와 **48번의 1.5 V(TP14)**, 6번(TP3), 28번(TP15)을 각각 고임피던스로 확인한다. M1.2 TP2는 CLKREQ#, TP4는 PERST#다. M1.2는 무부하용이며 클럭을 요청하지 않는다. 가속카드와 동시에 꽂지 않는다.
2. 전원 차단 상태에서 [B1.14-ME](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/b1-14-me.md)에 삽입한다. 지그 R32 제거와 R30 19.1 kΩ 실장을 확인한다. 열거 시험은 TP11 하한 1.480 V 이상에서 한다. 호스트 FFC와 USB-C를 분리한다. D.2의 3.3 V 단독 기동 절차는 E.1에서 꺼짐 시험이다. JP1.3에서 R8·TP11·JM1.48로 이어지는 1.5 V를 확인하고 독립적으로 제어한다. 3.3 V만 공급한 상태, 1.5 V 상승, 하강, 순서 반전, 빠른 재인가를 기록한다. R7 측정 전류의 오차 포함 상한이 500 mA에 도달하면 지그 시험을 중지한다. 실제 X61 슬롯 한도는 별도로 확인한다.
3. J1.48, TP33, D6.3, U2.1, VIN_PROTECTED, TP1 PROGRAM_N, TP3 DONE과 호스트·카드 PERST#를 같은 시간 기준으로 기록한다. 초소형 패드에는 무전원에서 가는 측정선을 준비한다. U48 기동·ENABLE·CT 개방 지연 예산은 220 µs다. D6.3이 U33 상승보다 먼저 유효하면 X7R 19.4 MHz·163,840 B에서 96.0365 ms로 100 ms까지 약 3.964 ms가 남는다. D6.3이 3.3 V 유효 후 3.5 ms에 준비되면 약 96.874 ms다. 실제 1.5 V 지연, 신호 상승과 구성 시간을 포함한 상한이 아니다. 호스트가 100 ms를 보장한다고 가정하지 않는다. 실제 두 리셋 해제 전에 DONE 완료와 REFCLK 선행 시간을 확인한다.
4. USB 단독 기동에서는 소켓에서 분리한 상태로 USB_MAIN_3V3, CARD_RUN, 48번 역전압을 측정한다. 열 차단과 재기동 시 전원 시퀀스를 반복 검증한다. 장착은 기구와 전원 검증 후에만 검토한다.
5. 절전 판정에는 ZIP의 `Checks/P2E-sleep.csv`를 채우고 같은 폴더에서 `python measure_p2e.py P2E-sleep.csv`를 실행한다. 정상 진입·복귀 과도 구간을 따로 보관하고 안정 구간의 연속 전류를 같은 폴더에 `t_ns,slot_mA`로 기록한다. 0 ns부터 100000 ns를 정수로 나누는 5000 ns 이하 고정 간격을 사용한다. 1초 이상 기록하고 실제 슬롯 차단 기준과 계측 불확도를 입력한다. 전압은 동일 구간의 최솟값·최댓값이다. 상태 필드는 yes/no/unknown으로 기록한다. 1.5 V 감지 입력 및 VIN_PROTECTED 잔류 100 mV 이하는 프로젝트 시험 목표다. 호스트 조건 충족 시 최대 이동평균에 오차를 더해 5 mA와 비교한다. 결과 코드 0은 기록 범위 내 조건 충족, 1은 검토 필요, 2는 중지 또는 입력 오류다.

6. 기동·복귀는 ZIP의 `P2E-start.md`, `Drawings/P2E-probes.svg`, `Checks/P2E-start.csv`와 `measure_p2e_start.py`를 사용한다. E.1의 R5.1은 호스트 PERST#, U7.5는 FPGA PERST#다. R4.2와 U7.2는 GND다. Q1은 3.3 V에 유지해 PERST# 활성 중 클럭 요청을 유지한다. 두 전원의 유효 시점 중 늦은 쪽을 기준으로 요청까지 최대 100 µs, 호스트 리셋 해제까지 최소 1 ms를 적용한다. [기동과 복귀 절차](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-start.md)

## 소켓과 조립 간격

[양면 검사 도면](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-fit.svg) · [검사 STEP](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/review/a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E-clearance.step) · [301곳 실측표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-clearance.csv) · [수치 근거](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-p2e-fit.json)

M1.2와 E.1의 52개 접점 동박과 마스크, 삽입부 외곽 13개 선분과 체결홀 두 곳이 일치한다. J3를 양면으로 나누어 실장품 300개를 301곳에서 비교했다. 하면 R120 마스크는 끝단부터 5.795 mm다. 소켓 깊이를 5.60 mm로 가정하면 0.195 mm가 남는다. U22 풋프린트 시작은 5.580 mm, 실제 본체 검사 경계는 5.970 mm다. 0.20 mm를 더한 검사 공간은 기판 표면 기준 U1 위 2.0454 mm, U22 아래 1.485 mm, J3 위 1.865 mm와 아래 0.5512 mm다. 동박 및 실크 간격, 체결축 편심과 보드 가장자리를 고려해 나사 머리와 와셔 외경을 실측한다. J3 셸과 기판의 모델상 교집합은 0 mm³다. 실제 소켓·스탠드오프·노트북 내부 간격과 납땜 필렛은 미확인이다.

## 제작 자료와 검증 범위

영문 제조 검토서는 ZIP의 `P2E-rfq.md`다. 기존 초도판의 견적서와 쿠폰은 E.1h의 300개 실장 위치, 644개 비아, 186개 충전 대상에 맞지 않는다. 5·10·20장 조건을 비교하기 위한 미발송 초안이다. 0.05 mm 외곽선 폭을 포함한 거버 작업 파일의 30.05 × 51.00 mm와 외곽 중심선 기준 완성 목표 30.00 × 50.95 mm를 구분한다. 동박과 절연재의 두께 합계는 1.0188 mm다. 마스크가 있는 몸체에는 면당 15.2 µm를 더하고, 접점 두께는 금속 표면처리 후 따로 확인한다.

- `Checks/P2E-inner.csv`는 드릴 좌표 644곳 각각에서 공칭 홀 가장자리와 여섯 내층의 다른 넷 동박 사이의 최소 간격을 담는다. [PCBWay 8층 보정 전 기준](https://www.pcbway.com/capabilities.html) 9 mil과 비교하면 최소 252.98 µm로 24.38 µm가 남는다. 공구 지름 +50 µm 적용 후 23곳이 9 mil 미만인 것은 추가 민감도 계산이다.
- `Drawings/P2E-stencil.svg`에서 미실장 패드 여섯 곳과 주변 실장품을 함께 본다. 앞면 조립 개구 629개와 뒷면 670개를 확인했다. U2의 개구 12개에서 다른 개구까지 최단 거리 0.782 mm는 기존 양쪽 단차 검토 기준인 1.37 mm보다 작다. U2 부위만 두꺼운 스텐실을 사용할 수 있는지, 필렛을 어떻게 확보할지는 제조사와 검토한다.

ZIP에서 `Hardware/Card/x61_accel.kicad_pro`를 연다. `Drawings/P2E.pdf`는 18장 벡터 회로도 하나다. 변경은 1·2·9·10쪽에 있다. `Drawings/Layers`에 17개 층별 이미지, 양면 비교와 U1 중첩도가 있다. 실크 S는 TP34 SLOT_SELECTED, V는 TP35 INPUT_OK다. `Assembly`의 BOM·CPL·STEP는 실장품 300개다. R1·R2와 C166은 DNP다. 기본 CAM의 양면 페이스트는 `Assembly/Stencil-Review/`와 일치한다. 실장 검토에는 이 중 한 세트만 사용한다. 온도 조정과 산업용 조립 대안은 기본 BOM과 혼용하지 않는다. D6의 STEP는 외형 간섭 검토용 단순 모델이다. 조립 위치와 방향은 SOT-883 랜드와 핀맵을 기준으로 한다.

- 기본 및 무시 경고를 켠 추가 DRC, ERC, 넷 대조와 미연결 모두 0건이다. 배선 4,458개를 검사했다. 수정한 110개 선분은 좌표 기준으로 정확히 수평·수직·45°다. 전판에는 이전부터 대각선 X·Y 이동량이 1 nm 다른 선분 71개가 남아 있다. 1 nm를 넘는 이탈, 중복, 급격한 2선 꺾임, 지지되지 않는 끝은 0건이다. 이 중 100 µm 미만인 선분 173개는 길이 기준이다. 슬롯 감지·허가 배선은 0.127 mm, U2 입력 재배선은 0.40 mm다.
- `Checks/Etch.json`은 새 8층 거버의 동박을 합쳐 검사한 결과다. 같은 넷의 평행선 사이에서 폭 0.1016 mm 미만이고 빈 면적을 폭으로 나눈 길이가 0.15 mm 이상인 구간이 E.1f의 4곳에서 0곳으로 줄었다. 동박에 둘러싸인 빈 영역 중 경계를 0.05079 mm만큼 안으로 옮겼을 때 사라지는 곳은 12곳에서 0곳으로 줄었다. 두 검사에는 중복 위치가 있다. 열려 있는 예각과 공정 오차는 별도 검토한다.
- 8층 거버와 드릴에서 도금 648개와 비도금 2개를 확인했다. 438개 논리 넷과 켈빈 넷타이 7개를 반영한 431개 도체를 2,019개 위치에서 검사했다. 단선·단락 0건이다. U1의 구리·마스크·페이스트 중심은 각 381개 일치했다. `CAM/P2E.ipc`는 물리 도체별 시험 자료다. 형상 판독 중 G90 헤더 위치와 RoundRect 매크로 잉여 인수 경고가 있었다. 제조사 CAM 호환성은 미확인이다.
- E.1g의 고속 신호 169개 선분과 비아 19개 위치를 유지했다. 비아 랜드 지름은 0.400 → 0.406 mm다. D.2 대비 157개 선분이 같으며 B.Cu REFCLK의 12개 선분이 다르다. P와 N의 배선 길이는 각각 약 21.117 mm이며 이 층에서 선폭은 0.125 mm, 최소 쌍 간격은 0.200 mm다. In1·In6 접지면은 각각 한 영역으로 이어진다.
- 77개 거버 검사 구간 중 5개는 인출부를 제외하면 검사할 중심선이 없다. 나머지 72개는 전체 선폭이 기준면 안에 있다. 비인접 투영 2곳과 카드 접점 경계 5곳을 분리했다. 인접층 내부 65개 중 25 µm 이동 시 구간별 최악 방향으로 8곳이 가장자리에서 경계에 닿을 수 있다. 10 µm에서는 0곳이다. 개별 좌표와 이동 방향은 `Checks/Reference.json`의 registration에 기록했다.
- 각 접지층의 다른 넷 비아 476개를 PTH와 대조했다. 홀과 접지 동박의 최단 거리는 In1과 In6 모두 0.253172 mm다. 설정 0.25 mm와의 차이는 3.172 µm이므로 CAM에서 드릴·정렬 공차를 포함해 확인한다. VOS와 스위칭 인덕터의 근접 구간도 부하 과도 시험 대상이다. 실측 EMI, 부하 과도 응답과 아이 다이어그램은 미검증이다.
- 644개 중 186개는 충전·평탄화·동도금 검토 대상이다. 개수는 같아도 좌표가 달라졌으므로 반드시 동봉한 `CAM/A3-via-in-pad.csv`를 사용한다. 8개 층의 랜드 5,152개를 드릴과 대조했다. `Checks/Lands.json`의 spacing에 E.1g에서 바꾼 238개 좌표가 있다. `Checks/Drill-screen.json`에는 전체 비아의 전후 좌표와 슬롯·나사 홀을 포함한 가공 간격이 있다.
- 공구 지름 증가 50 µm에서 추가 반경 손실을 20 µm로 가정한 `Checks/CAM.json`의 최소 잔여 링은 82.307 µm다. 손실을 25 µm로 늘려도 최소 77.307 µm로 [PCBWay 공개 사양](https://www.pcbway.com/advanced-pcb-capabilities.html)의 3 mil 미달이 0개다. 손실 30 µm에서는 644개가 미달한다. 207,046쌍의 공구 간 최소 간격은 330.24 µm다. 두 중심이 추가로 50 µm 더 접근하면 280.24 µm로 [11 mil 비교 기준](https://www.pcbway.com/capabilities.html)과의 차이가 0.84 µm다. `Checks/Drill-screen.json`의 close_pairs는 공칭 간격이 385 µm 이하인 49쌍을 담고 있다. 각 쌍에서 두 중심의 상대 접근량을 한 번만 뺀다. 실제 적용 기준과 제조사의 보정, 잔여 링 보증을 확인하기 전에는 발주하지 않는다. 8층 적층과 임피던스, 스텐실, U2 필렛 및 조립 공정은 제조사 검토가 필요하다. 이전 가격표는 E.1 견적이 아니다.
- 재현에는 KiCad 9 Python에서 `scripts/package_a3_p2e.py <build 아래 새 경로> <kicad-cli> <OCP Python>`을 실행한다. 기존 routing-deps, fabrication-deps, ocpdeps와 Lattice 패키지 CSV 3개가 필요하다. D.2 기본 X7R 카드를 사용한다. D.2 전용 X5R 및 CORE 시험 BOM은 섞지 않는다.
