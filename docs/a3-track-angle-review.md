# A3 배선 각도 검토

## A3 R4.10

[리셋 배선과 거버 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-perst.svg)에서 R5는 입력 경로 위, R4는 U7 옆이다. 입력의 In4.Cu 분기 9.43 mm를 없앴다. 출력의 In4.Cu는 20.44 mm에서 2.12 mm로 줄었고 폭은 0.125 mm다. 배선은 수평·수직·45°로 지정했다.

[SPI 배선과 위치 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-spi.svg)에서 7개 넷의 선분 수는 203 → 76개다. [R4.7과 양면 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-io1.svg)에서 R23 사이로 지나던 IO1 분기가 없어졌다. IO_1V8과 HOST_RX_N의 간격은 0.308 → 0.278 mm로 줄었다. 다시 그린 CS#와 IO0~3은 모든 층에서 폭 0.125 mm이며 0.1 mm 미만 선분이 없다.

[분압기 전후 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-sense.svg)에서 주황색은 분압점, 청록색은 전압 감지점 쪽이다. V11에서 빠져나갈 때는 0.1016 mm, 비아 이후 내층은 0.125 mm다. INPUT_OK의 변경 구간은 0.125 mm다.

[Gerber X2 전후 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-copper.svg)에서 In2 전원과 D4·G4·K6·V5·W6 접지를 확인한다. [R4.10 In5.Cu 비교](../review/a3-ntc-push-pull/A3-NTC-RAMP-R4-edge.svg)의 IO_1V8 구간은 0.30 mm 폭을 유지하면서 선분 15개를 5개로 줄였다. 4,609개 직선 트랙의 방향은 수평·수직·45°다. 중복과 급각 접속, 지지 없는 끝은 각각 0개다. 100 µm 미만 225개에는 50 µm 미만 83개가 포함된다. 이 검사는 트랙 중심선 기준이다. 비아 사이 구리 영역의 실제 통과 폭은 [별도 가공 데이터 검사](manufacturing/a3-ntc-r4.md)로 확인했다.

### 채택하지 않은 1.1 V 분압기 이동안

R104·R105를 U43 옆으로 옮기고 분압점은 In3, 기존 접지층 경로는 전압을 감지하는 쪽으로 바꾼 시험판을 검토했다. 회로 대조·DRC·미연결은 0건이었다. SENSE_SERDES_1V1은 19.705 → 5.766 mm로 줄었지만 KELVIN_SERDES_1V1은 12.264 → 29.146 mm로 늘었다. 두 넷의 트랙 합계는 31.969 → 34.912 mm, In1의 비접지 트랙 합계는 110.813 → 113.196 mm로 늘었다. 접지면을 지나는 긴 배선이 그대로 남고 기준 전압을 감지하는 도체의 저항도 증가해 기본판에 반영하지 않았다. 이 결과는 2.5 V 이동안과 구분한다.

## 이전 A3 NTC 초도판

[PCIe와 접지 수정](manufacturing/a3-ntc-returns.md) 후 [USB 시험 전원과 SerDes C25 분기](manufacturing/a3-ntc-usb-feed.md)까지 반영한 **4,854개 중 각도 예외 0개**다. 4,749개는 수평·수직·45° 좌표에 정확히 맞고 105개는 정수 좌표 반올림으로 1 nm 차이가 난다. 별도로 거버를 확대해 직각에 가깝게 보이던 HOST_TX_N과 REFCLK_P의 짧은 모서리를 다시 그렸다. [PCIe 전후](../review/a3-ntc-push-pull/A3-NTC-pcie-returns.png) · [전원과 접지 전후](../review/a3-ntc-push-pull/A3-NTC-returns.png) · [각도 검사](data/a3-ntc-track-angles.json) · [정수 좌표와 연결 검사](data/a3-ntc-usb-feed.json)

### 앞선 내층과 중복 배선 수정

[서측 전원과 주변 신호](manufacturing/a3-ntc-west.md)에서 161개 선분을 60개와 전원 동박 영역 7개로 다시 그렸다. 새 선분은 전부 수평·수직·45°이며 25개 각도 예외를 해소했다. [수정 전후 Gerber](../review/a3-ntc-push-pull/A3-NTC-west.png)

이후 [전 층의 중복과 길이 0 트랙](manufacturing/a3-ntc-west.md#전-층-트랙-중복-및-선폭-재검사)을 정리했다. 당시 하면 Gerber는 1,423개 선분이었다. 현행 하면은 1,393개다. 358개 각도 예외의 좌표와 개수는 이 정리에서 유지됐다.

### 앞선 하면 JTAG와 C144 수정

U16·R62와 C144 주변의 하면 배선을 다시 그렸다. U16.1의 비아 옆에 가늘게 남던 삼각형 빈틈과 U16.2–4의 중복 경로를 없앴다. U16.9·12는 패드와 평행하게 빠져나온 뒤 45°로 비아에 들어간다. 이 단계의 선폭은 JTAG 0.100 mm, C144 0.125 mm였다. 이 범위의 트랙은 **31 → 26개**로 줄었다. 모든 부품·비아 위치와 PCIe·REFCLK·USB 데이터 배선 객체 187개를 유지했다.

| 점검 | JTAG 수정 전 | JTAG 수정 직후 |
|---|---:|---:|
| J2_TMS (126.75, 94.05)와 CT_CORE_GROUP (126.20, 98.65)에서의 꺾임 | 각각 90° | 각 경로의 굽힘 최대 45° |
| B.Cu 전체 선분 수, Gerber와 KiCad 대조 | 1,441 | 1,436 |
| B.Cu 플래시 수 | 1,327 | 1,327 |
| CT_CORE_GROUP 길이 | 5.6716 mm | 5.6468 mm |
| In6 접지면이 없는 CT 비교 창 면적 | 0.08098 mm² | 0.05638 mm² |
| CT 중심선에서 접지면이 없는 길이 | 0 mm | 0 mm |
| CT 비교 창 접지 비율 | 98.183% | 98.736% |

당시 나머지 60개 기준면 비교 창과 스위칭 노드 이격 113개를 유지했다. 이후 두 비아의 드릴과 U16.15의 `USB_JTAG_SELECT` 경로가 달라졌다.

현행 B.Cu 거버에서 이 선폭은 0.1016 mm다. J2_TCK(126.04, −90.80)와 JTAG_ISOLATE_N(126.29, −90.05)의 Ø0.400 mm 랜드까지 각각 0.13081 mm와 0.13089 mm다. Ø0.150 mm 설계 홀까지는 0.25581 mm와 0.25589 mm, Ø0.182 mm 공구를 가정하면 0.23981 mm와 0.23989 mm다. 이 위치의 식각·정합 공차 검토를 [제작사 요청서](manufacturing/a3-ntc-factory-rfq.md)에 포함했다.

### 전체 각도 검사의 범위

패드·비아 중심 및 분기를 제외하고 두 선분이 같은 좌표에서 만나는 곳에서 45.1°를 넘는 굽힘은 **2 → 0곳**이다. 별도로 개별 직선의 ΔX, ΔY, |ΔX−ΔY| 중 최솟값이 0.002 mm를 초과하는 선분은 상단 전원 수정 전 398개, 이후 393개, 하면 수정 후 383개, 서측 전원 수정 후 358개, [내층 재배선](manufacturing/a3-ntc-inner-width.md) 후 337개, [외층 재배선](manufacturing/a3-ntc-outer-width.md) 후 255개, [입력 전원 수정](manufacturing/a3-ntc-vin.md) 후 221개, PCIe와 접지 수정 후 **0개**다. 최종 확인에는 별도로 PCB 직선 좌표의 정수 nm 값을 사용했다.

[현행 전원 확대](../review/a3-ntc-push-pull/A3-NTC-returns.png) · [앞선 입력 전원 수정](../review/a3-ntc-push-pull/A3-NTC-vin.png) · [앞선 외층 확대](../review/a3-ntc-push-pull/A3-NTC-outer-width.png) · [이전 JTAG 수정 단계](../review/a3-ntc-push-pull/A3-NTC-jtag.png) · [당시 경로·간격·기준면](data/a3-ntc-jtag.json) · [전체 각도 예외 좌표](data/a3-ntc-track-angles.json) · [층별 Gerber와 드릴](../review/index.html#ntc-cam)

## 이전 A3 SPI 비교판

8층 A3 SPI 초도판에서 수평·수직·45° 기준을 0.002 mm 넘게 벗어나는 선분은 406개다. 최장 선분은 B.Cu GND의 0.996 mm다. 접점·비아·분기를 제외한 두 선분의 접합 중 45.1°를 넘는 굽힘은 0곳이다. [초도 KiCad ZIP](../review/a3-spi-bias/A3-SPI-FIRST-ARTICLE-RFQ.zip) · [검사 도구](../scripts/audit_pcb_track_angles.py)

## In5.Cu 중앙 AUX 2.5 V 공급부

FPGA 아래의 AUX_2V5에서 0.30–1.00 mm 폭의 트랙 20개를 제거하고 기존 비아 (111.4, 96.4)와 (118.6, 96.4) mm 사이를 수평·수직·45° 외곽의 구리 포어로 다시 그렸다. 채움 면적은 **6.284 mm²**다. 서쪽 접지 비아 인근 X=111.95–112.35 mm의 최소 수직 단면은 **0.300 → 0.492 mm**다. 포어가 다른 넷의 동박 및 드릴과 떨어진 최단 거리는 각각 **0.1505 mm와 0.2505 mm**다. 양쪽 가장자리를 0.15 mm씩 줄인 도형에서도 분기 양단을 연결하는 동박이 남는다. [같은 좌표의 전후 확대](../review/a3-direct-monitor/a3-aux-in5-comparison.png) · [검증 수치](data/a3-aux-in5-review.json)

85°C 동박 모델의 FB1.2–U1.F15 저항은 **40.581 → 39.172 mΩ**, 네 AUX 볼 중 최대 경로 저항은 **54.140 → 54.117 mΩ**다. 총 80.275 mA 부하에서 NT4 감지점 대비 볼의 최악 강하는 **2.112 → 2.122 mV**다. 이에 따라 최저 저전압 감시 여유는 **5.845 → 5.835 mV**다. [전원 감시 계산과 실측점](a3-power-monitor-review.md#실제-동박에서의-저전압-검출-여유)

17장 ERC와 8층 DRC, 미연결 및 회로도 대조는 각각 0건이다. 독립 거버 판독에서 In5.Cu만 달라졌고, 드릴·슬롯 656개, IPC-D-356 레코드 1,950개, 기준면 검사 창 60곳 및 BOM·CPL·STEP 273개 실장을 다시 대조했다. Type VII 비아 168개의 층별 플래시 반경 1,344개는 일치했다. 동쪽 C40.1 / U1.F15 비아의 In5 연결 동박 반경은 **0.4995 → 0.2687 mm**다. 공구 직경 +40 µm와 반경 손실 20 µm를 적용하면 연결 동박의 3 mil 기준 여유는 **+52.501 µm**다. 플래시만 적용한 이 비아의 가공 판정은 업체와 확인한다. [초도 ZIP의 층별 Type VII 검사표](../review/a3-60r-first-article-rfq.zip)

## In2.Cu 중앙 SERDES 1.1 V 공급부

FPGA 중앙의 In2.Cu에서 폭 0.18–1.50 mm의 연속 트랙 25개를 제거했다. Y=92.8–99.49 mm 구간을 수평·수직·45° 외곽의 구리 포어로 직접 다시 그렸다. 채움 면적은 **6.552 mm²**다. JTAG 격리 비아 옆 Y=94.9–95.6 mm에서 1 µm 간격으로 측정한 최소 수평 단면은 **0.300 → 0.387 mm**다. 이 분기는 계산상 동박 외곽을 양쪽에서 0.19 mm씩 줄인 경우에도 연결되며 0.20 mm에서 끊어진다. 다른 넷의 동박과 드릴까지 최단 이격은 각각 **0.1505 mm와 0.2705 mm**다. [같은 좌표의 전후 확대](../review/a3-direct-monitor/a3-serdes-in2-comparison.png) · [좌표와 검증 결과](data/a3-serdes-in2-review.json)

85°C 동박 모델의 FB3.2–U1.U6 저항은 미세 메시에서 **15.387 → 15.022 mΩ**다. 100 mA 하중에서 NT3과 U6 사이의 양전원 동박 강하 판정은 동일하다. 초도판 60 Ω 구성의 45 mΩ 소스 모델에서 네 레일 중 최저 저전압 감시 여유는 **0.727 mV**다. 조립 후 U43과 C81의 실제 전압 파형을 측정한다. [과도 계산](a3-current-pdn.md#비드의-전압과-노이즈-비교)

17장 ERC와 8층 DRC, 미연결 및 회로도 대조는 각각 0건이다. 슬리버 경고는 켜 둔 상태로 검사했다. 독립 거버 파서는 15개 레이어 중 In2.Cu의 형상 변경만 검출했다. 드릴·슬롯 656개, IPC-D-356 레코드 1,950개, Type VII 168개 비아의 층별 랜드 반경 1,344건을 대조했다. 고속 신호 주변 기준면 검사 창 60곳과 273개 실장의 CPL·STEP도 대조했다. [검토 화면](../review/environment.html#a3-serdes-in2) · [현행 초도 제작 ZIP](../review/a3-60r-first-article-rfq.zip)

## In5.Cu 서쪽 1.8 V 전원 배선

서쪽 `IO_1V8`의 0.45–1.00 mm 트랙 18개를 대각과 수직 구간으로 이어지는 포어 하나로 교체했다. 기존 비아 (105.061, 82.619) mm에서 기존 주선 (102.000, 88.445) mm까지 연결한다. 채움 면적은 4.544 mm²다. 저장된 동박 외곽에서 양쪽 가장자리를 0.15 mm씩 줄이는 검사에서도 연속 영역이 남는다. 다른 넷의 동박 및 드릴까지 최단 거리는 각각 0.1505 mm와 0.2505 mm다. 비정형 선분은 429 → 419개다. [같은 좌표의 전후 확대](../review/a3-direct-monitor/a3-io-in5-comparison.png) · [검증 수치](data/a3-io-in5-review.json) · [TI 전력 경로의 동박과 귀환 배치](https://www.ti.com/lit/an/slva963/slva963.pdf#page=2)

85°C 동박 모델에서 C8에서 FPGA 1.8 V 볼까지의 최악 저항은 41.943 → 42.183 mΩ다. 18개 볼에 100 mA를 배분했을 때 NT1 감지점에 대한 최악의 볼 전압차는 1.614 → 1.621 mV다. 두 메시에서 증가량이 모두 약 0.007 mV였다. 이 값은 양전원 동박의 정상상태 계산이며, 기존 접지 오차와 동적 리플을 포함한 계측은 초도 시험에서 한다. [전원 감지와 초도 시험](a3-power-monitor-review.md#실제-동박에서의-저전압-검출-여유)

17장 ERC와 8층 DRC, 미연결 및 회로도 대조는 모두 0건이다. 독립 CAM은 In5.Cu만 달라진 것을 확인했다. 656개 홀·슬롯과 IPC-D-356 접점·비아 레코드 1,950개, Type VII 실장 아래 비아의 1,344개 층별 링 수치를 대조했다. 접지 기준면과 고속 신호의 60개 검사 창은 유지됐다. 조립 STEP과 실장 좌표는 기판과 부품 외곽·부피·위치 대조로 확인했다. [초도 Gerber·Drill·BOM/CPL·STEP ZIP](../review/a3-60r-first-article-rfq.zip)

## In5.Cu CORE 1.1 V 인입 정리

U3 출력에서 FB3 방향으로 이어지는 In5.Cu의 0.60–2.00 mm 겹침 트랙 40개를 걷어냈다. 여유 공간을 따라 수평·수직·45° 외곽의 구리 포어를 직접 그렸다. 채움 면적은 18.575 mm²이며 기존 비아 세 곳과 연결된다. 수정 동박에서 다른 넷과 드릴까지 최단 이격은 0.1505 / 0.2685 mm다. 전체 PCB의 비정형 선분은 432 → 429개이며 두 트랙이 만나는 비분기점의 45.1° 초과 굽힘은 0곳이다. [수정 전후 같은 좌표 확대](../review/a3-direct-monitor/a3-core-in5-comparison.png) · [좌표·이격·각도 기록](data/a3-core-in5-review.json)

85°C 동박 모델에서 C12.1–U1.N9 사이 저항은 21.317 → 20.540 mΩ다. C12.1–FB3.1은 9.915 → 9.138 mΩ다. 저장된 In5의 인접 SERDES 포어도 채움 경계가 소폭 달라져 별도로 다시 계산했다. [전압 여유와 부하 스텝](a3-current-pdn.md)

ERC, DRC, 회로도 대조, 미연결은 각각 0건이다. 독립 파서에서 Gerber 15개와 PTH·NPTH를 읽었으며 형상 변경은 In5.Cu에 국한됐다. 홀·슬롯 656개와 IPC-D-356 레코드 1,950개, PCIe·REFCLK·USB 등을 포함한 기준면 검사 창 60곳을 대조했다. [현행 KiCad·CAM·실장 검토 ZIP](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip)

## 현행 저상형 A3의 상·하면 인출 정리

JTAG TMS·TDO, INIT, 구성 스트랩, USB OUT2 및 접지 인출 등 19곳을 같은 폭의 수평·수직·45° 배선으로 수정했다. 상면 6곳, 하면 13곳이다. 패드·비아 접점은 같은 좌표에서 연결되며, 비정형 선분은 **451 → 432개**다. 두 트랙이 만나는 비분기점의 45.1° 초과 굽힘은 0곳이다. 수정부의 다른 넷까지 최단 동박 간격은 **0.1457 mm**, 드릴까지는 **0.2601 mm**다. [수정 전후 확대](../review/a3-direct-monitor/a3-tps3898-escape-comparison.svg) · [좌표·이격·각도 검사 ZIP](../review/a3-direct-monitor/A3-TMP303C-TPS3898-ENGINEERING.zip)

기존 8층에서 상·하면 동박만 달라졌다. 내층 6개, 고속 기준면 창 24곳, 홀·슬롯 656개, IPC-D-356의 접점과 비아 레코드를 다시 대조했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 좁은 통로에서 배선과 비아 이격이 줄어드는 후보는 제외했다. [현행 검증 기록](data/a3-tmp303c-tps3898.json)

## TPS2553 기준판의 U40 USB 브리지 전원

U40과 C93 주변 전원·접지·방전 배선을 기존 8층에서 수평·수직·45°로 연결했다. 0.50 mm 상면 VBUS 분기와 0.30–0.35 mm 하면 전원 인출을 사용한다. 기존 비정형 선분은 462 → 461개, 새 비정형 선분과 45°를 초과하는 검사 대상 굽힘은 0개다. [하면 Gerber 확대](../review/a3-direct-monitor/a3-u40-cam.png) · [배선 검사](data/a3-u40-sc70-review.json)

## 이전 A3 U31 WSON 배선

U31 전원 인출은 0.30 mm로 연결했다. EN·FAULT와 JTAG 클럭 및 DONE LED는 접속 위치를 바꾸고 직각으로 접던 곳 세 군데를 정리했다. 새 비정형 선분과 45°를 초과하는 트랙 턴은 0개다. 기존 비정형 선분은 465 → 462개다. [하면 Gerber 확대](../review/a3-direct-monitor/a3-u31-cam.png) · [배선 검사](data/a3-u31-wson-review.json)

## 이전 A3 U14 상면 배선

EEPROM 네 신호와 3.3 V 공급, DONE LED 인출을 기존 8층에서 수평·수직·45°로 연결했다. 새 비정형 선분은 0개, 앞선 판본부터 남아 있던 비정형 선분은 468 → 465개다. 두 트랙의 급각 접합은 0곳이다. [전면 Gerber 확대](../review/a3-direct-monitor/a3-u14-cam.png) · [넷리스트·CAM 검사](data/a3-u14-top-review.json)

## 이전 A3 U8 WSON 전환

하면의 U8을 최대 0.80 mm WSON으로 바꾸고 C152를 U8 남서쪽에 옮겼다. CT는 비아 없이 B.Cu 0.125 mm, 1.930 mm이며 In6 접지 기준면을 따라간다. 전원·신호 배선을 기존 8층에서 직접 지정하고 수평·수직·45°로 그렸다. 비정형 선분은 471 → 468개다. [전후 확대](../review/a3-direct-monitor/a3-u8-wson-comparison.png) · [넷리스트·CAM 검사](data/a3-u8-wson-review.json)

## 이전 A3 JTAG·상태 신호 인출

고정된 패드와 비아 사이에서 `JTAG_TDO_MUX`, `JTAG_ISOLATE_N`, `FT_TCK`, `IO_OK`, `/debug/DONE_BUF`의 다섯 구간을 0.100 mm 폭의 수평·수직·45° 경로로 다시 그렸다. DONE LED 버퍼의 U10.6 랜드 위 중복 배선을 제거했다. 전체 비정형 선분은 478 → 471개이고 모두 1 mm 미만이다. 패드·비아·분기를 제외한 두 트랙 접합의 45.1° 초과 굽힘은 0곳이다. [같은 좌표의 수정 전후](../review/a3-direct-monitor/a3-debug-entries-comparison.png) · [당시 8층 잔여 위치](../review/a3-direct-monitor/a3-debug-entries-remaining.png)

수정 구리의 다른 넷 동박·드릴 최소 이격은 **0.150 / 0.250 mm**다. In3 `DONE`은 기존 비아 사이에서 각도를 맞추면 굽힘이 늘어 기존 통로를 유지했다. 새 Gerber는 F.Cu와 B.Cu에서만 형상이 달라졌다. 네 전원의 공급원 연결, 24개 PCIe·REFCLK·USB 기준면 창, 418개 넷, BGA의 동박·마스크 각 381곳, 홀·슬롯 657개를 대조했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. [좌표·이격·CAM 검증](data/a3-debug-entry-review.json)

## 이전 A3 외부 USB-C 전원

`USB_MAIN_3V3`의 F.Cu·In2.Cu·In5.Cu 트랙 네 곳을 넓히고 F.Cu·In2.Cu에 포어를 추가했다. 기존 8층에서 0.70 A 출력의 U32.VOS–U33.6 계산상 강하는 95.35 → 88.51 mV다. 비정형 선분 478개는 이전 지도와 동일하다. [전후 확대](../review/a3-direct-monitor/a3-usb-envelope-comparison.png) · [전압·전류 및 제조 출력 검증](data/a3-usb-envelope-review.json)

## 이전 A3 SERDES 1.1 V 전원

In5.Cu의 `SERDES_1V1` 상단과 하단에서 폭이 반복해서 바뀌던 트랙 35개를 걷어내고, 수평·수직·45° 트랙 15개와 구리 포어 두 곳으로 다시 그렸다. 상단 `AUX_2V5` 옆 인입을 0.125 → 0.220 mm로 넓혔다. 하단의 좁은 통로는 인접 접지 감지 비아와 CORE 비아 사이에서 0.180 mm 일정 폭이다. 수정 구리에서 다른 넷과 드릴까지 최단 이격은 0.130/0.230 mm다. [수정 전후 확대](../review/a3-direct-monitor/a3-serdes-fins-comparison.png) · [8층 잔여 위치](../review/a3-direct-monitor/a3-serdes-fins-remaining.png)

85°C 동박 모델에서 FB3.2–U1.U6의 저항은 15.312 → 15.404 mΩ다. 더 촘촘한 격자에서도 15.248 → 15.338 mΩ로 비슷한 증가가 확인됐다. 64조건 과도 모델의 SERDES 최저 저전압 감시 여유는 4.002 → 3.994 mV이며 네 레일 전체 최저는 0.683 mV다. `SERDES_1V1` 7패드의 연결과 기존 두 접지 기준면을 대조했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 거버 형상이 바뀐 층은 In5.Cu이며 BGA 381볼, 홀·슬롯 657개, 고속 기준면 창 24곳이 일치한다. 전체 비정형 선분은 501 → 478개이며 모두 1 mm 미만이다. [전압 모델·동박 좌표·거버 대조](data/a3-serdes-fins-review.json)

## 이전 A3 보호 입력 전원

In3.Cu의 상단과 남동쪽 `VIN_PROTECTED`를 기존 8층에서 다시 그렸다. 폭이 반복해서 바뀌던 트랙 57개를 수평·수직·45° 트랙 29개와 구리 포어 두 곳으로 교체했다. 남동쪽 목의 트랙 폭은 0.300 → 0.340/0.380 mm이고, 빈 공간에서만 포어로 단면을 넓혔다. 수정부의 최소 동박·드릴 이격은 0.132/0.232 mm다. 비정형 선분은 528 → 501개이며 모두 1 mm 미만이다. [같은 좌표의 수정 전후](../review/a3-direct-monitor/a3-vin-capsules-comparison.png) · [8층 잔여 지도](../review/a3-direct-monitor/a3-vin-capsules-remaining.png)

85°C 동박 모델에서 0.70 A의 NT8–U5 최대 강하는 30.594 → 31.037 mV다. 첫 상단 수정안의 34.674 mV에서 포어와 폭을 조정했다. 최종판의 입력 하강 여유는 20.271 mV이며 X61 세 접점의 부하 인가 복귀 여유는 5.480 mV다. `VIN_PROTECTED` 31패드와 인접 `CORE_1V1` 51패드의 공급원 연결을 확인했다. CORE 포어를 포함한 과도 모델의 최저 감시 여유는 0.682 mV다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 독립 파서에서 In3.Cu만 형상이 바뀌었으며, IPC-D-356 접점, BGA 381볼, 홀·슬롯 657개 및 고속 기준면 창 24곳을 대조했다. [좌표·전원 모델·거버 검증](data/a3-vin-capsule-review.json)

## 이전 A3 FPGA 중앙 접지

U1 중앙의 F.Cu 접지 트랙 59개를 구리 포어 3개와 수직·45° 트랙 4개로 다시 그렸다. 서쪽 볼은 기존 관통 비아 두 개를 함께 사용한다. 동쪽 M14는 J14와 남쪽 M16의 기존 접지 비아 양쪽으로 연결한다. L13과 L14 사이에서만 0.145 mm 폭을 사용하고 M14 인입은 0.300 mm 폭으로 넓혔다. 수정부에서 다른 넷의 동박까지 최소 0.128 mm, 드릴까지 최소 0.250 mm다. 보드는 8층이며 비정형 직선은 549 → 528개다. 모두 1 mm 미만이고 패드·비아·분기를 제외한 두 트랙 접합에서 45.1° 초과는 0곳이다. [수정 전후 확대](../review/a3-direct-monitor/a3-ground-mid-comparison.png) · [8층 잔여 지도](../review/a3-direct-monitor/a3-ground-mid-remaining.png)

85°C, 외층 동박 28 µm로 계산한 국부 DC 모델에서 각 볼에 100 mA씩 따로 흘렸을 때의 최대 강하는 서쪽 0.311 → 0.266 mV, 동쪽 0.657 → 0.273 mV다. 동일한 100 mA를 볼에 분배한 경우에도 두 구역의 최대 강하가 줄었다. 이 값은 볼의 동박에서 기존 접지 비아 랜드까지의 계산값이며 패키지, 비아 배럴, 내층 접지의 임피던스는 포함하지 않았다. 네 귀환 비아의 In1·In6 포어 접촉을 전후 확인했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. Gerber의 F.Cu만 형상이 바뀌었으며, IPC-D-356 접점과 657개 홀·슬롯, BGA 381볼 동박과 마스크, 고속 기준면 창 24곳이 일치한다. [수정 좌표·DC 모델·제조 출력 대조](data/a3-ground-mid-review.json)

## 이전 A3 FPGA 전면 접지

U1의 F7·F8과 G6–G10을 잇는 F.Cu 접지에서 겹친 트랙 32개를 걷어냈다. 상부 볼은 면적 3.147 mm²의 구리 포어로 묶고, H7·H8 사이 0.125 mm 인출과 J7·K7의 0.400 mm 인출을 기존 접지 비아에 연결했다. 새 트랙 5개는 수평·수직·45°로 그렸다. 수정 동박에서 다른 넷과 드릴까지의 최소 이격은 각각 0.138 mm와 0.250 mm다. [같은 배율의 수정 전후](../review/a3-direct-monitor/a3-ground-fanout-comparison.png)

비정형 선분은 563 → 549개다. 모두 1 mm 미만이며 45.1° 초과 두 트랙 접합은 0곳이다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 418개 넷과 IPC-D-356 접점, 657개 홀·슬롯, U1 동박·마스크 381곳씩을 대조했다. 독립 파서에서 F.Cu만 형상이 달랐다. 두 내부 접지 기준면과 PCIe·REFCLK·USB 비교 창 24개가 일치한다. [당시 8층 잔여 위치](../review/a3-direct-monitor/a3-ground-fanout-remaining.png) · [좌표와 검증 기록](data/a3-ground-fanout-review.json)

## 이전 A3 소구경 비아 랜드

기존 Ø0.150 mm 관통 비아 가운데 51개의 랜드를 동박 8층에서 Ø0.350 → Ø0.390 mm로 확대했다. 23개는 Type VII다. 트랙·드릴 형상은 이전판과 같고 ERC·DRC·미연결·회로도 대조는 각각 0건이다. 확대 랜드 51개를 각 동박층의 X2 플래시에서 확인했다. BGA 381볼의 동박·마스크, 드릴·슬롯 657개, 기존 PCIe·REFCLK·USB 인출 밖 기준면 공백을 대조했다. [검증과 확대 위치](../review/assets/manufacturing/a3-drill-envelope.svg) · [좌표·CAM·IO 전원 모델](data/a3-via-land-review.json)

## 이전 A3 드릴 보정과 비아 인출

8층 A3에서 기존 관통 비아 7개를 0.029–0.096 mm 옮기고 국부 트랙을 수평·수직·45°로 다시 그렸다. +32 µm 공구 보정 시 전체 최소 홀 간격은 0.23283 → **0.26800 mm**이며, 기준 0.250 mm보다 가까운 쌍은 **7 → 0쌍**이다. `USB_VBUS_5V`의 In2 인입에서만 짧은 대각부를 0.480 mm 폭으로 그리고 기존 0.600 mm 본선에 연결했다. [일곱 위치 전후 확대](../review/a3-direct-monitor/a3-hole-spacing-comparison.png) · [좌표·동박·전원 검증](data/a3-hole-spacing-review.json)

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 PTH와 IPC-D-356에 비아 7개의 이동이 반영됐다. 홀·슬롯 657개와 U1 랜드·마스크 각 381개를 대조했다. C133.1 아래의 충전 비아 1곳도 새 좌표로 갱신했다. 고속 기준면 비교 창 24곳에서 기존 인출 구간을 제외한 중심선 공백은 전후 동일하다. 1 mm 미만 비정형 선분은 566 → 563개다. [현행 8층 잔여 지도](../review/a3-direct-monitor/a3-hole-spacing-remaining.png)

## 이전 A3 상단 RAW_2V5

In2.Cu 상단에서 겹치던 `RAW_2V5` 배선 60개를 걷어내고 두 가지가 한 곳에서 합류하도록 다시 그렸다. 수평·수직·45° 트랙 16개를 사용했다. 폭은 기존 0.180–1.000 mm에서 0.270–0.420 mm로 정리하고 열린 곳에 실제 면적 3.225 mm²의 테이퍼형 구리 포어를 연결했다. 수정 구간의 다른 넷 동박과 드릴까지 최소 이격은 0.140 / 0.243 mm다. [같은 위치의 수정 전후](../review/a3-direct-monitor/a3-raw-feed-comparison.png) · [TI 전원 배치 지침](https://www.ti.com/lit/an/snva021c/snva021c.pdf)

85°C 동박 모델에서 `FB1.1`과 `FB2.1`에 각각 75 mA를 걸었을 때 L3.2에서 비드 앞까지의 최대 전압강하는 **8.823 → 9.133 mV**다. 두 격자 해상도의 증가량은 각각 0.306 / 0.310 mV다. 현행 부하 배분인 80.275 / 40.225 mA에서는 최대 **7.030 → 7.278 mV**다. 계산 범위는 동박과 비아이며 실물 부하 전이와 두 AUX 감시 채널의 복귀 여유는 조립 후 계측 대상이다. [전원 모델·동박·CAM 검증 원자료](data/a3-raw-feed-review.json)

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 Gerber와 Drill을 독립 파서로 대조했고 동박 형상 변경이 In2.Cu에만 있음을 확인했다. 418개 넷과 IPC-D-356 연결 좌표, U1 랜드·마스크 각 381개, 홀·슬롯 657개, PCIe·REFCLK·USB 2.0 기준면 비교 창 24곳이 일치한다. 1 mm 미만 비정형 선분은 571 → 566개다. [현행 층별 지도](../review/a3-direct-monitor/a3-raw-feed-remaining.png)

## 이전 A3 서쪽 VIN_PROTECTED

In3.Cu의 서쪽 전원 분기에서 폭 0.125–0.600 mm의 선분 11개를 걷어내고 5개로 다시 그렸다. 인접 CORE 비아 옆 중심선을 서쪽으로 0.015 mm 옮기고 비아 사이 통로를 0.180 mm 일정 폭의 수직·45° 경로로 이었다. 하단 열린 통로는 0.300 mm, 상단 접속부는 0.200 mm다. 실제 채운 동박과 드릴까지 최소 이격은 0.147 / 0.247 mm다. [같은 좌표의 수정 전후](../review/a3-direct-monitor/a3-west-input-comparison.png)

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 Gerber를 독립 파서로 대조해 In3.Cu에서만 도형 변경을 확인했다. 418개 넷, IPC-D-356 연결 좌표, 홀·슬롯 657개, U1 랜드와 마스크 각 381개, PCIe·REFCLK·USB 기준면 비교 창 24곳이 일치한다. 0.70 A 모델의 입력 감지점–U5 전압강하는 전후 모두 30.594 mV다. 1 mm 미만 비정형 선분은 572 → 571개다. [검증 원자료](data/a3-west-input-review.json) · [수정 후 층별 지도](../review/a3-direct-monitor/a3-west-input-remaining.png)

## 이전 A3 전원·접지·제어선 배선

GND, IO_1V8, AUX_2V5, FT_PWREN_N, JTAG_TMS의 남은 긴 비정형 선분과 인접 접속부를 기존 8층에서 수평·수직·45°로 다시 그렸다. C47·C70 접지는 C56 쪽에서 합류하며 C60 귀환은 C56 랜드 안쪽에서 인출했다. IO_1V8은 0.180 mm, FT_PWREN_N과 JTAG_TMS는 0.100 mm다. AUX_2V5는 기존 BGA 안쪽 0.300 mm와 바깥쪽 0.600·1.000 mm 구간의 폭과 전환점을 유지했다. [5개 구역 확대](../review/a3-direct-monitor/a3-five-spans-comparison.png)

JTAG_TDI 관통 비아 한 개를 (124.950, 94.150) mm에서 (124.950, 94.250) mm로 옮겼다. 0.400 mm 랜드와 0.200 mm 드릴은 기존 치수다. 이동한 드릴에서 다른 홀까지 최소 0.350 mm이고, 전체 수정 트랙의 다른 넷 동박·홀 최소 이격은 0.130/0.241 mm다. 새 PTH와 IPC-D-356에서 이 비아만 이동했음을 확인했다. In2 Gerber에서 트랙의 시작점과 끝점을 순서와 무관하게 대조하니 AUX_2V5의 수정 구간만 형상이 달랐다. [트랙·홀·Gerber 검증](data/a3-five-spans-review.json)

포어 재충전 후 PCIe·REFCLK·USB 2.0 기준면 비교 창 24곳의 수치가 일치한다. 85°C 동박과 100 mA를 각 FPGA 볼에 따로 적용한 모델에서 감지점 대비 최악의 강하는 IO_1V8 **1.318 mV**, AUX_2V5 **2.626 mV**로 각각 수정 전과 같은 반올림 값이다. AUX_2V5의 감지 기준은 NT4.1이며, 입력 0.70 A 조건의 하강 여유는 **20.713 mV**다. [입력 전원 계산](card-input-operating-envelope.md) · [볼별 모델과 연결 대조](data/a3-five-spans-review.json)

1 mm 이상 비정형 선분은 **5 → 0개**, 전체는 **583 → 572개**다. 45.1° 초과 두 트랙 접합, ERC, DRC, 회로도 대조, 미연결은 모두 0건이다. 418개 넷과 U1 랜드·개구 각 381개, 홀·슬롯 657개를 대조했다. [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-five-spans-remaining.png) · [KiCad와 제조 검토 묶음](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 PCIe 수신과 REFCLK 차동 배선

PCIe 수신쌍의 C1/C2 인출과 REFCLK의 커패시터·바이어스 랜드·비아 접근을 수평·수직·45°로 다시 그렸다. 기존 8층에서 0.125 mm 선폭, 패드·신호 및 접지 비아 위치, 동박 포어를 유지했다. REFCLK P의 기존 보정 구간을 조정해 추가 굽힘 없이 양극성 길이를 맞췄다. [같은 배율의 전후 확대](../review/a3-direct-monitor/a3-pair-approaches-comparison.png)

| 항목 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| PCIe 수신 P/N, J1에서 C1/C2까지 평면 중심선 | 각각 13.366 mm | 각각 13.458 mm |
| REFCLK P/N, J1에서 C3/C4까지 평면 중심선 | 각각 20.854 mm | 각각 21.120 mm |
| PCIe 수신 커패시터 인출 구간의 쌍간 최소 트랙 이격 | 0.200 mm | 0.200 mm |
| REFCLK 전면 바이어스 랜드 인접 쌍간 최소 트랙 이격 | 0.150 mm | 0.155 mm |
| 1 mm 이상 비정형 선분 | 12개 | 5개 |
| 전체 비정형 선분 | 592개 | 583개 |

두 차동쌍의 P/N 평면 중심선 길이 차는 각각 0.001 mm 미만이다. 24개 PCIe·USB 2.0·REFCLK 기준면 비교 창 중 18개 수치는 일치했고 수정 구간을 포함한 6곳의 중심선 기준면 공백은 비아·카드엣지 인출 밖에서 각각 0 mm다. 창의 동박 면적 비율은 REFCLK P 전면에서 96.07% → 94.87%, N 전면에서 85.64% → 87.94%다. PCIe 수신 N의 기존 비아 두 곳에서 가장 가까운 GND 비아까지는 각각 1.030 mm와 1.334 mm다. 이 값은 평면과 중심선의 기하 비교이며 링크 품질과 제조 임피던스는 측정으로 확인한다. [핀·비아·기준면 전체 기록](data/a3-pair-approaches-review.json) · [TI 고속 인터페이스 배치 가이드](https://www.ti.com/lit/an/spraar7j/spraar7j.pdf)

ERC·DRC·회로도 대조·미연결은 모두 0건이다. 수정 트랙의 다른 넷 동박·홀과의 최소 이격은 각각 0.153 mm와 0.262 mm다. 독립 재읽기에서 변경은 F.Cu·B.Cu의 트랙에 한정됐고 U1 랜드·마스크 각 381개, 드릴·슬롯 657개와 418개 넷의 핀 목록을 대조했다. 1 mm 이상 남은 다섯 선분은 GND, IO_1V8, AUX_2V5, FT_PWREN_N, JTAG_TMS에 있다. [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-pair-approaches-remaining.png) · [KiCad와 제조 검토 묶음](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 USB 전원과 FPGA 전원·접지 배선

기존 8층에서 USB 브리지 5 V와 메인 3.3 V, RX 1.1 V, CORE, VIN, 접지와 제어선 등 19개 구간을 각 구간의 기존 선폭으로 다시 그렸다. USB 전원 두 구간은 0.300 mm, RX 아날로그 공급은 0.300 mm, CORE 국부 공급은 1.000 mm, VIN 분기는 0.800 mm다. J3 MID1/MID2와 C11/C16의 접지 귀환도 정리했다. 수정 동박 최소 이격은 0.1345 mm, 드릴 최소 이격은 0.2345 mm다.

In3 CORE_1V1과 In4 IO_1V8 포어를 다시 채웠다. 85°C 모델의 0.70 A NT8–U5 전압차는 30.691 → 30.594 mV, 입력 하강 여유는 20.617 → 20.713 mV다. X61 세 접점 조건의 재기동 여유는 5.489 → 5.490 mV다. 두 USB 전원에 각각 100 mA를 나눠 걸어 비교한 모델에서 최대 패드 전압강하 변화량은 브리지 5 V 약 +0.025 mV, 메인 3.3 V 0.001 mV 미만이다. 64개 과도 모델의 최저 감시 여유는 0.682 mV다. [입력 전원 계산](card-input-operating-envelope.md) · [전체 검증 기록](data/a3-power-return-review.json)

1 mm 이상 비정형 선분은 **31 → 12개**, 전체는 **611 → 592개**다. 2 mm 이상 비정형 선분과 45.1° 초과 두 트랙 접합은 0개다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 변경한 다섯 동박층과 PCIe·REFCLK·USB 2.0 기준면 비교 창 24곳을 검증했다. U1 랜드·개구 각 381개와 드릴·슬롯 657개는 CAD와 일치한다. [대표 구간 수정 전후](../review/a3-direct-monitor/a3-power-return-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-power-return-remaining.png)

## 이전 A3 전원·접지·피드백 배선

8층에서 14개 넷의 25개 구간을 기존 선폭으로 다시 그렸다. C65–C76 접지는 C76 랜드에 수직으로 인입하고, FPGA의 W6·V14·P14 접지, VIN_PROTECTED의 1.50 mm 분기와 C19의 SELECTED_3V3 0.85 mm 인입을 수평·수직·45°로 정리했다. USB VBUS, 세 벅의 피드백·피드포워드 및 INIT·DONE·JTAG 일부 구간도 포함한다. 수정한 구간의 최소 동박·드릴 이격은 0.1375 mm와 0.2643 mm다.

세 벅 피드백에서 인접 접지 투영 창의 커버리지는 FB_U3 91.58 → 91.98%, FB_U4 96.57 → 97.06%, FB_U5 93.59 → 94.12%다. 인출 영역 밖의 중심선 기준면 공백은 세 넷 모두 0 mm이고, U3/U4/U5 Kelvin 감지 경로와 스위칭 동박 사이 최소 거리는 각각 2.20 mm다. U3의 첫 후보는 기준면을 벗어나는 중심선이 0.095 mm 생겨 폐기하고 접지 투영이 이어지는 쪽으로 배선을 바꿨다.

85°C 동박 면저항을 다시 계산한 결과 0.70 A 가정의 NT8–U5 최대 전압차는 30.6904 → 30.6905 mV다. SELECTED_3V3의 중심선 저항은 14.722 → 14.770 mΩ이며, 그 변화를 포함한 X61 세 접점 조건의 부하 재기동 여유는 5.512 → 5.489 mV다. I/O 동박 모델의 최악 전압강하는 1.318 mV, 64개 전원 과도 모델의 최저 감시 여유는 약 0.682 mV다. [입력 전원 계산](card-input-operating-envelope.md) · [전체 검증 기록](data/a3-straight-runs-review.json)

비정형 선분은 **636 → 611개**, 그중 1 mm 이상은 **55 → 31개**다. 2 mm 이상 비정형 선분 및 45.1° 초과 두 트랙 접합은 0개다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 Gerber에서 F.Cu·B.Cu·In3.Cu를 대조했고 드릴·슬롯 657개와 BGA 랜드·마스크 각 381개가 일치했다. [대표 구간 수정 전후](../review/a3-direct-monitor/a3-straight-runs-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-straight-runs-remaining.png)

## 이전 A3 In3 JTAG 선택선

USB_JTAG_SELECT의 76.24° 방향 전환을 0.100 mm 일정 폭의 수평·수직·45° 배선으로 바꿨다. SPI_IO0와 해당 신호의 비아는 기존 위치에 두고, C114에 연결된 IO_1V8 관통 비아를 (106.750, 114.7875) mm에서 (106.700, 114.8275) mm로 0.064 mm 옮겼다. 이 비아의 랜드·드릴은 0.400/0.200 mm이며 F.Cu의 기존 0.180 mm 인출은 두 선분으로 다시 이었다. 이동한 드릴과 C114.1 동박의 간격은 0.040 → 0.080 mm다.

수정한 JTAG 선의 최소 동박·드릴 이격은 **0.160/0.260 mm**다. 옮긴 I/O 비아의 타 홀과의 최소 간격은 0.398 mm다. 두 격자의 85°C 동박 모델에서 0.10 A를 각 U1 I/O 볼에 개별 적용할 때 NT1 대비 최악 전압강하는 정밀 격자에서 전후 모두 1.318 mV다. JTAG 넷의 5개 패드와 IO_1V8의 87개 물리 패드 접근성을 확인했다.

45.1° 초과 접합은 **1 → 0곳**이다. 이 검사는 패드·비아·분기점을 제외하고 두 트랙 중심선이 만나는 접합에 적용한다. 남은 비정형 선분은 636개이며 길이 1 mm 이상은 55개, 2 mm 이상은 0개다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. Gerber 동박 8층에서 이동한 관통 랜드를, PTH와 IPC-D-356에서 바뀐 홀 한 개를 대조했다. U1 랜드·마스크 각 381개와 전체 드릴·슬롯 657개도 확인했다. 포어를 다시 채운 In1·In6을 포함해 PCIe·REFCLK·USB 2.0의 기준면 수치 24개는 전후 동일하다. [수정 전후](../review/a3-direct-monitor/a3-jtag-neck-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-jtag-neck-remaining.png) · [검증 기록](data/a3-jtag-neck-review.json)

## 이전 A3 REFCLK와 FPGA 클록 차동 쌍

B.Cu에서 슬롯 측 REFCLK P/N 비아 인출의 57.72° 굽힘 두 곳을 45°로 바꿨다. 각 호스트 핑거에서 AC 커플링 커패시터까지의 기판 중심선은 두 극성 모두 20.88642 → 20.85389 mm다. 기존 신호 비아 4개 위치는 그대로며, 두 호스트 측 신호 비아와 가장 가까운 GND 비아의 중심 간 거리는 각각 0.566 mm다.

F.Cu에서 U1.Y11/Y12에서 C3/C4까지의 CLK_AC 차동 쌍을 다시 그렸다. 두 선 모두 2.90108 mm로 맞췄다. 이전 명목 길이는 P 2.71245 mm, N 2.70390 mm였다. N은 GND 평면의 인접 비아 안티패드에서 더 멀리 두었고, P는 C3 쪽에서 한 차례 폭을 유지한 길이 보상 굽힘을 뒀다. 두 구간의 선폭은 0.125 mm, 수정한 차동 동박 사이 최소 간격은 0.200 mm다.

거버에서 F.Cu와 B.Cu 형상 변경을 확인했다. 기준면 구리와 층 적층은 동일하다. REFCLK 계열의 수정된 네 투영 창에서는 기존 비아·카드엣지 인출 구간 밖에 중심선 기준면 공백이 없다. CLK_AC_N의 투영 창 커버리지는 88.7% → 93.4%, CLK_AC_P는 99.9998%다. B.Cu REFCLK P/N의 비아 인출을 포함한 중심선 공백은 각각 0.0325 mm 줄었다. 다른 PCIe·REFCLK·USB 2.0 투영 창 20개는 일치한다. 이 계산은 구리 형상 비교이며 실제 임피던스·REFCLK 파형·지터는 실물에서 확인한다.

45.1° 초과 접합은 **4 → 1곳**, 비정형 선분은 **645 → 637개**다. 이 단계에서 남았던 In3.Cu USB_JTAG_SELECT 굽힘은 위 현행판에서 수정했다. ERC·DRC·회로도 대조·미연결 모두 0건이며, 새 제조 출력에서 U1 랜드·개구 각 381개와 드릴·슬롯 657개를 대조했다. [수정 전후](../review/a3-direct-monitor/a3-refclk-finish-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-refclk-finish-remaining.png) · [차동 쌍과 CAM 검증 기록](data/a3-refclk-finish-review.json)

## 이전 A3 JTAG·SPI 제어선

F.Cu USB_TCK_1V8, In5.Cu USB_TMS_1V8, B.Cu USB_JTAG_SELECT와 In2.Cu SPI_CS_N의 굽힘을 정리했다. 수정 선폭은 모두 0.100 mm다. TCK는 GND와 I/O 비아 사이에서 간격을 확보하기 위해 두 번째 대각선과 수직 인입을 넣었다. TMS에는 J2_TDI와 USB_TDI_1V8 비아 사이를 지나도록 수평 구간을 뒀고, 별도의 일직선 대각선 두 쌍도 각각 하나로 합쳤다. SPI_CS_N은 IO_1V8과 DONE 비아 사이에서 굽힘과 수직 구간 위치를 함께 조정했다.

수정한 배선의 최소 동박 이격은 0.130 mm, 드릴 이격은 0.230 mm다. F.Cu TCK는 0.167 mm, In5.Cu TMS의 비아 인입은 0.168 mm, In2.Cu SPI_CS_N은 0.141 mm의 최소 동박 이격을 확보했다. B.Cu JTAG 선택선의 최소값은 J2_TCK 패드에서 이전과 같은 0.130 mm다. 수정한 여섯 구간의 선분 수는 20 → 25개로, 인접 비아에서 간격을 확보하는 직선 및 대각 구간을 포함한다.

전체 45.1° 초과 접합은 **8 → 4곳**, 비정형 선분은 **654 → 645개**다. 잔여 접합은 In3.Cu USB_JTAG_SELECT, B.Cu REFCLK 쌍, F.Cu CLK_AC_P다. In3 선택선의 45° 후보는 SPI_IO0 비아에서 0.129 mm까지 가까워졌고, SPI 비아 이동 후보는 In2·In5 이격도 줄여 보류했다. REFCLK와 CLK_AC_P는 차동 쌍의 길이·간격·기준면을 함께 검토할 항목으로 남아 있다.

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 모든 저장 포어와 GND·전원 형상이 일치했고, PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳을 대조했다. 독립 CAM 읽기에서 F.Cu·B.Cu·In2.Cu·In5.Cu 동박의 변경과 BGA 랜드·마스크 각 381개, 전체 드릴·슬롯 657개를 확인했다. [배선 수정 전후](../review/a3-direct-monitor/a3-jtag-spi-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-jtag-spi-remaining.png) · [검증 기록](data/a3-jtag-spi-review.json)

## 이전 A3 VIN_PROTECTED 전원 경로

In3.Cu의 83.15°, 66.62°, 45.82° 방향 전환을 수평·수직·45°로 정리했다. 중앙 구간의 0.50 mm 목을 0.60 mm로 넓혀 세 선분을 같은 폭으로 이어 붙였다. 북쪽 비아에서 1.50 mm 본선까지 겹친 두 경로를 0.50 mm 인입과 0.65 mm 대각선으로 다시 그렸다. 좌측 인입은 0.20 mm 일정 폭으로 바로잡았다. 세 구간에서 트랙 19개를 9개로 줄였으며 다른 넷까지의 최소 동박·드릴 이격은 각각 0.150 mm, 0.250 mm다.

85°C 동박 모델을 0.015 및 0.009 mm² 두 격자로 다시 계산했다. 정밀 격자에서 0.70 A 집중 부하의 NT8–U5 최대 전압차는 30.737 → 30.690 mV, 입력 하강 여유는 20.571 → 20.617 mV다. In3의 CORE_1V1 포어를 다시 채운 뒤 64개 과도 모델의 최저 감시 여유는 0.677 → 0.682 mV다. 실물 부하·온도·전원 파형은 측정 대상이다. [입력 전원 계산](card-input-operating-envelope.md) · [동박 면저항](data/a3-vin-sheet.json)

45.1° 초과 접합은 **11 → 8곳**, 비정형 선분은 **665 → 654개**다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 독립 CAM 읽기에서 실제 동박 형상 변경은 In3.Cu에서만 확인됐다. In4.Cu에는 같은 포어를 이루는 정점 1개의 표기 차이가 있었다. BGA 랜드·마스크 각 381개, 드릴·슬롯 657개와 PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳은 일치했다. [수정 전후](../review/a3-direct-monitor/a3-vin-corners-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-vin-corners-remaining.png) · [검증 기록](data/a3-vin-corners-review.json)

## 이전 A3 USB 전원 허가선과 인접 전원 비아

In4.Cu의 USB_PWREN_N에서 79.34° 방향 전환을 수평·수직·45° 배선으로 바꿨다. 일정 폭 0.100 mm이며 인접한 VIN_PROTECTED 및 USB_CC1 비아 사이를 통과한다. USB_AUX3V3 인출은 0.180 mm 일정 폭의 45°와 짧은 수직 인입으로 바꿨다. USB_FT3V3 관통 비아를 (127.050, 78.390) mm에서 (127.000, 78.390) mm로 옮기고 In4의 0.300 mm 두 가지와 B.Cu의 0.180 mm R52 인출을 다시 연결했다. 이동한 비아의 랜드와 드릴은 0.400/0.200 mm다.

USB_PWREN_N의 최소 동박 이격은 0.137987 mm, 드릴 이격은 0.237987 mm다. 이동한 비아는 8개 층에서 다른 넷 동박과 0.147 mm 이상 떨어져 있으며 타 드릴과의 최소 홀 간격은 0.409 mm다. 인접한 GND 포어(In1·In6)와 IO_1V8 포어(In4)를 다시 채웠다. PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳과 U1 BGA 랜드·마스크 각 381개가 일치한다.

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 넷리스트 418개와 수정한 세 넷의 패드 연결을 대조했다. Gerber 8개 동박층에서 이동한 랜드를 확인했다. PTH에서 옮긴 0.200 mm 홀 1개를 확인했고, IPC-D-356에서 같은 비아 좌표 1개가 바뀌었다. 전체 드릴·슬롯 657개는 CAD와 일치한다. 64개 전원 과도 모델의 최소 감시 여유는 0.67676 mV이며 실물 부하와 온도 계측이 남아 있다.

45.1° 초과 접합은 **12 → 11곳**, 비정형 선분은 **669 → 665개**다. 2 mm 이상 비정형 선분과 두 트랙 사이의 직각 접합은 각각 0개다. [수정 전후](../review/a3-direct-monitor/a3-in4-pwren-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-in4-pwren-remaining.png) · [검증 기록](data/a3-in4-pwren-review.json)

## 이전 A3 FT 전원 허가선과 EEPROM 클록

In3.Cu에서 FT_PWREN_N과 USB_EECLK의 경로를 함께 지정했다. FT_PWREN_N의 63.43° 방향 전환을 45° 이하로 정리하고 USB_EECLK의 0.025 mm 계단 구간을 없앴다. 기존 0.100 mm 폭을 유지한 수평·수직·45° 선분이며 FT_PWREN_N은 3 → 5개, USB_EECLK는 13 → 3개다. 비아 651개, 부품 위치와 8층 적층은 이전과 일치한다. 수정 구간의 최소 동박 이격은 0.1375 mm, 최소 드릴 이격은 0.2375 mm다.

ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 넷리스트의 418개 넷과 보관본의 핀 대응이 일치하며 수정한 두 넷의 물리 패드를 모두 대조했다. 독립 CAM 읽기에서 In3.Cu에만 형상 차이가 있었고, BGA 패드·마스크 381개씩과 드릴·슬롯 657개를 대조했다. PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳이 일치한다. In3 코어 포어를 다시 채운 뒤 재계산한 64개 과도 모델의 최소 저전압 감시 여유는 0.67676 mV다.

45.1° 초과 접합은 **13 → 12곳**, 비정형 선분은 **670 → 669개**다. 2 mm 이상 비정형 선분과 두 트랙 사이의 직각 접합은 각각 0개다. In4의 USB_PWREN_N은 시험 경로가 VIN_PROTECTED와 USB_AUX3V3 비아의 동박에 각각 약 0.095 mm와 0.089 mm까지 접근했다. 이 단계에서는 해당 후보를 보류했다. 현행 In4의 수정은 위에 기록했다. [수정 전후](../review/a3-direct-monitor/a3-compact-controls-comparison.png) · [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-compact-controls-remaining.png) · [검증 기록](data/a3-compact-controls-review.json)

## 이전 A3 상태 신호와 전원 분기

ALL_RAILS_OK와 전원 LED의 국부 배선을 0.125 mm 일정 폭, DONE LED를 0.100 mm 일정 폭으로 그렸다. USB 보조 전원의 비아 사이 목을 0.18 mm에서 0.30 mm로 넓혔다. IO_1V8은 0.30 mm를 유지하고 입력 및 원격 감지 비아 사이를 통과한다. TX_1V1은 기존 0.40 mm에서 0.50 mm로 바뀌는 위치를 조정했다. 수정 동박에서 다른 넷의 동박 및 드릴까지 최소 거리는 각각 0.1484 mm와 0.2484 mm다.

45.1° 초과 접합은 **19 → 13곳**, 비정형 선분은 676 → 670개다. 2 mm 이상인 비정형 선분과 두 트랙 사이의 직각 접합은 0개다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. 독립 Gerber·Drill 대조에서 F.Cu, In3.Cu, In4.Cu, In5.Cu의 배선 및 인접 포어 차이를 확인했다. PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳이 일치했다. IO 전원과 USB 보조 전원 계산값의 전후 변화는 각각 0.001 mV 미만이고, 64개 과도 모델의 최악 저전압 감시 여유는 약 0.677 mV다.

이 단계에서 USB_PWREN_N과 FT_PWREN_N 단독 수정은 인접 비아 이격 때문에 보류했다. [수정 전후](../review/a3-direct-monitor/a3-status-routes-comparison.png) · [잔여 위치](../review/a3-direct-monitor/a3-status-routes-remaining.png) · [검증 기록](data/a3-status-routes-review.json)

## 이전 A3 직각 접합 정리

In5 CORE_1V1, In2 RAW_2V5, B.Cu USB_TDI_1V8의 직각 접합을 각각 2.00 mm, 0.25 mm, 0.10 mm 일정 폭으로 다시 그렸다. 코어 경로는 짧은 2 mm 폭 트랙 8개를 수평·수직·45° 계열의 3개 구간으로 정리했다. RAW_2V5는 USB VBUS 비아 쪽 이격을 확보하기 위해 수직 구간을 0.050 mm 옮겼다. TDI는 R58의 반대편 패드와 접지 비아 사이를 지나도록 조정했다. 수정 구간의 최소 동박 이격은 0.140 mm, 최소 드릴 이격은 0.240 mm다.

두 트랙 사이의 직각 접합은 **3 → 0곳**, 45.1° 초과 접합은 **22 → 19곳**이다. 비정형 선분은 677 → 676개이며 길이 2 mm 이상은 0개다. 방향 검사는 패드·비아·분기점을 제외한 두 선분 접합에 적용한다. KiCad의 ERC·DRC·회로도 대조·미연결은 각각 0건이다. 새 Gerber·Drill 17개를 읽어 In2.Cu·In5.Cu·B.Cu의 배선 변화와 드릴 일치를 확인했다. 저장된 구리 포어와 PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳은 일치했다.

FB1·FB2에 각각 75 mA를 적용한 85°C 동박 모델에서 L3.2 대비 가장 큰 RAW_2V5 전압강하는 8.702 → 8.731 mV다. 재계산한 64개 과도 모델의 최악 저전압 감시 여유는 0.678 → 0.677 mV로, 실제 부하·온도 계측에서 확인이 필요한 범위다. [수정 전후](../review/a3-direct-monitor/a3-three-corners-comparison.png) · [잔여 각도 지도](../review/a3-direct-monitor/a3-three-corners-remaining.png) · [검증 기록](data/a3-three-corners-review.json)

## 이전 A3 접점 접지와 전원 분기 모서리

Mini PCIe J1.35·37 접지 스트랩, U43 주변 접지, R24의 1.8 V 바이어스, USB 3.3 V, 코어 1.1 V, C73의 보조 2.5 V 등 6개 구간을 기존 층에서 수평·수직·45°로 이어 그렸다. 새 스트랩 동박은 J1 핑거의 접점 시작선에서 기판 안쪽으로 최소 0.207 mm 떨어져 있으며 접점 구역의 동박은 이전과 일치한다. USB 3.3 V 분기는 0.60 mm 일정 폭이다. 본선 0.80–1.00 mm와 분기 상류의 폭은 그대로 두었다. 변경 동박에서 다른 넷 동박과 드릴까지 최소 거리는 각각 0.1375 mm와 0.2375 mm다.

45.1° 초과 접합은 **29 → 22곳**, 직각 접합은 **9 → 3곳**이다. 비정형 선분은 679 → 677개이며 2 mm 이상은 0개다. 여전히 직각인 세 곳은 RAW_2V5, USB_TDI_1V8, In5 CORE_1V1 서쪽 접속부다. ERC·DRC·회로도 대조·미연결은 각각 0건이다. Gerber·Drill 17개를 다시 대조해 F.Cu·In5.Cu·B.Cu의 동박 변화, U1의 동박·마스크 각 381개, 홀·슬롯 657개 및 고속 기준면 비교 위치 24곳을 확인했다. USB 3.3 V의 0.70 A 모델은 U32 VOS에서 U33 입력까지 93.84 mV였고, 수정 전후가 일치했다. 64개 과도 모델의 최악 저전압 감시 여유는 약 0.678 mV다. [수정 전후](../review/a3-direct-monitor/a3-miter-nine-comparison.png) · [잔여 각도 지도](../review/a3-direct-monitor/a3-miter-nine-remaining.png) · [검증 기록](data/a3-miter-nine-review.json)

## 이전 A3 접지 및 1.8 V 배선

F.Cu의 C7 접지에서 비아 연결과 U4 쪽 귀환을 각각 0.50 mm와 0.60 mm 일정 폭으로 정리했다. 기존 비아 세 곳의 직접 동박 접촉을 전후 대조했다. In3.Cu의 FPGA 1.8 V 경로는 0.50 mm 일정 폭으로 이어 그렸고 중간 비아의 접촉을 확인했다. 다른 넷의 동박 및 드릴까지 최소 이격은 각각 0.1475 mm와 0.2607 mm다.

비정형 선분은 **682 → 679개**, 2 mm 이상인 비정형 선분은 **2 → 0개**다. 45.1° 초과 접합은 29곳이다. 독립 파서가 F.Cu와 In3.Cu에서만 거버 도형 차이를 확인했다. 저장된 포어 중 In3 CORE_1V1이 다시 채워졌고, PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳은 일치했다. ERC·DRC·회로도 대조·미연결은 각각 0건이다.

85°C 양전원 동박 모델에서 1.8 V 최악 볼의 NT1 대비 0.10 A 단일 부하 전압강하는 0.05 mm² 메시에서 1.3198 → 1.3179 mV다. 0.15 mm² 메시 결과는 1.2938 → 1.2913 mV다. 판본 간 변화가 메시 차이보다 작다. [수정 전후](../review/a3-direct-monitor/a3-longest-power-comparison.png) · [잔여 각도 지도](../review/a3-direct-monitor/a3-longest-power-remaining.png) · [동박·전압강하·CAM 검증](data/a3-longest-power-review.json)

## 이전 A3 DONE·USB_MAIN_EN 배선

In5.Cu의 DONE과 USB_MAIN_EN에서 각각 2 mm 이상이던 비정형 선분을 제거했다. 두 경로 모두 기존 접속점과 선폭 0.100 mm를 사용한다. DONE은 SPI_IO3과 접지 비아 사이를 지난다. USB_MAIN_EN은 커넥터 실드 랜드 및 USB_EECS 사이에서 수평 구간 두 곳으로 경로 간격을 확보했다. 동박 이격은 DONE 0.1375 mm, USB_MAIN_EN 0.1475 mm이며, 두 경로의 최소 드릴 이격은 각각 0.250 mm다.

비정형 선분은 **684 → 682개**, 2 mm 이상은 **4 → 2개**다. 45.1° 초과 접합은 29곳이다. ERC·DRC·회로도 대조·미연결은 모두 0건이다. 새 Gerber·Drill 17개에서 형상 차이는 In5.Cu의 두 경로에 있다. 구리 포어와 GND가 일치하고, PCIe·REFCLK·USB 2.0 기준면 비교 위치 24곳도 일치한다. [수정 전후](../review/a3-direct-monitor/a3-fixed-corridors-comparison.png) · [잔여 각도 지도](../review/a3-direct-monitor/a3-fixed-corridors-remaining.png) · [검증 원자료](data/a3-fixed-corridors-review.json)

## 이전 A3 국부 배선 8구간

FT232H 전원, USB 보조 전원·CC2·EEPROM 선택선, 1.8 V 공급, PG 버퍼 등 8개 구간을 기존 접점 사이에서 수평·수직·45°로 다시 그렸다. PG 버퍼는 0.10/0.125 mm에서 0.125 mm 일정 폭으로 정리했다. 각 수정 구간의 중심선과 CAM 외곽을 같은 좌표에서 비교했다. 수정 동박과 다른 넷의 최소 이격은 0.145 mm, 드릴까지는 0.250 mm다. 외곽은 30 × 50.95 mm이며 Mini PCIe 키와 라운드, 8개 층, 651개 비아를 대조했다.

비정형 직선은 **692 → 684개**, 45.1° 초과 접합은 **32 → 29곳**이다. 1 mm 이상인 비정형 직선은 74 → 66개다. ERC·DRC·미연결·회로도 대조는 각각 0건이다. Gerber·Drill 17개를 다시 읽고 U1 동박·마스크 각 381개와 홀·슬롯 657개를 대조했다. PCIe·REFCLK·USB 2.0의 트랙 및 기준면 검사 창 24곳이 일치한다. 64개 과도 모델에서 최악의 저전압 감시 여유는 0.681 mV이고, 별도 입력 모델의 차단 여유는 20.571 mV다. [수정 전후](../review/a3-direct-monitor/a3-angle-priority-comparison.png) · [잔여 각도 지도](../review/a3-direct-monitor/a3-angle-priority-remaining.png) · [좌표·이격·검증](data/a3-angle-priority-review.json)

## 이전 A3 벅 입력 배선

U3·U4·U5 각 VIN 패드부터 입력 커패시터 또는 공급 비아까지 수평과 45°로 다시 연결했다. 좁은 패드 출구는 0.30 mm, 대각 전환부는 0.40 mm다. 다음 직선은 U3·U4에서 0.60 mm, U5에서 0.55 mm다. 최소 SW 동박 이격은 **0.150 mm**, 다른 넷 홀 이격은 **0.411 mm**다. 다른 층에 새 비아를 추가하지 않았고 구리 포어 형상과 고속 기준면 검사 창 24곳을 대조했다. [동일 배율 전후 확대](../review/a3-direct-monitor/a3-buck-input-comparison.png) · [좌표 및 독립 CAM 검증](data/a3-buck-input-review.json)

비정형 직선은 **698 → 692개**, 45.1° 초과 두 트랙 접합은 **32곳**이다. 17장 ERC, DRC, 회로도 대조와 미연결은 각 0건이다. 독립 거버 파서의 이번 변경은 F.Cu에서만 검출됐다. U1 동박과 마스크 각 381곳, 홀·슬롯 657개, 넷 418개를 다시 대조했다. R114의 품번과 저항값은 BOM에, 저항값은 CPL에 반영했다. [층별 잔여 위치](../review/a3-direct-monitor/a3-buck-input-remaining.png) · [전원 차단과 재기동 모델](card-input-operating-envelope.md)

## 이전 A3 In3 남동쪽 분기와 전원 여유 재검토

남동쪽 `VIN_PROTECTED` 분기의 1.00–1.50 mm 트랙 다섯 개를 **1.00 mm** 일정 폭으로 연결된 수평과 45° 트랙 두 개로 바꿨다. 길이는 4.487 → 4.567 mm이며, 실제 채운 동박까지 고려한 최소 다른 넷 동박·홀 이격은 **0.15560 / 0.25560 mm**다. 앞서 수정한 서쪽·동쪽 0.80 mm와 USB 보조전원 0.20 mm를 합쳐 이번 검토에서는 네 구간을 정리했다. [남동쪽 전후 확대](../review/a3-direct-monitor/a3-vin-southeast-comparison.png) · [서쪽·동쪽·USB 전후 확대](../review/a3-direct-monitor/a3-feed-corridor-comparison.png)

기존 중심선 저항 모델에서 0.70 A 조건의 NT8–U5 최대 전압차는 **16.143 mV**다. 동박 형상의 면저항과 실제 위치의 비아 배럴을 모델링하면 같은 조건에서 **약 30.70 mV**, 현재 전압 예산에서 **약 −6.30 mV**다. 남동쪽 수정 전후는 동일한 수치 범위다. 북쪽 후보는 같은 격자 비교에서 30.634 → 33.012 mV로 증가해 제외했다. X61 운전 범위를 확정하려면 보호 입력이 내려갈 때 NT8, U5 입력과 전류를 동시 측정해야 한다. [모델·격자·좌표 증빙](data/a3-vin-southeast-review.json) · [입력 모델과 브링업](card-input-operating-envelope.md#배선-완료판의-입력-여유)

전체 비정형 직선은 **714 → 698개**, 45.1° 초과 접합은 **34 → 32곳**이다. 남은 비정형 직선은 B.Cu 261개, F.Cu 200개, In3 79개, In5 74개, In2 46개, In4 38개다. 17장 ERC, DRC, 회로도 대조와 미연결은 각각 0건이다. Gerber·Drill 17개를 다시 파싱해 In3 동박의 국부 차이와 BGA 동박·마스크 각 381개, 홀·슬롯 657개, PCIe·REFCLK·USB 2.0 기준면 창 24곳을 대조했다. [현행 잔여 지도](../review/a3-direct-monitor/a3-vin-southeast-remaining.png) · [제조 검토용 KiCad·CAM·STEP·BOM/CPL](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 In3 서쪽·동쪽 및 USB 보조전원

In3.Cu의 `VIN_PROTECTED` 두 구간과 `USB_AUX3V3` 한 구간을 고정 폭으로 다시 그렸다. 기존 접속점과 비아를 사용했고 새 직선은 수평·수직·45°다. 수정 전후 확대는 같은 좌표와 배율로 비교한다. [세 구역의 전후 확대](../review/a3-direct-monitor/a3-feed-corridor-comparison.png) · [넷별 좌표와 이격](data/a3-feed-corridor-review.json)

| In3.Cu 수정 구간 | 수정 전 선폭 | 수정 후 선폭 | 중심선 길이 전 → 후 | 다른 넷 동박 / 홀 최소 이격 |
| --- | ---: | ---: | ---: | ---: |
| `VIN_PROTECTED` 서쪽 | 0.30–1.00 mm | **0.80 mm** | 5.350 → 5.075 mm | 0.15050 / 0.28000 mm |
| `VIN_PROTECTED` 동쪽 | 0.60–1.50 mm | **0.80 mm** | 4.830 → 5.173 mm | 0.15050 / 0.32000 mm |
| `USB_AUX3V3` CC 회로 옆 | 0.18 mm | **0.20 mm** | 3.619 → 3.776 mm | 0.15237 / 0.25237 mm |

VIN 동박에서 최단 이격은 다시 채운 `CORE_1V1` 포어까지의 거리다. `VIN_PROTECTED` 31패드, `USB_AUX3V3` 17패드, `CORE_1V1` 51패드의 공급원 연결을 전후 대조했다. 0.70 A 입력 모델에서 NT8–U5 최대 강하는 **16.143 mV**, X61 전압 하강 시 최저 여유는 **+8.260 mV**다. 85°C 동박의 USB 보조전원 DC 모델에서는 각 지점에 20 mA를 하나씩 걸었을 때 최대 강하가 두 판본 모두 약 **8.1 mV**였다. 64조건 과도 모델의 최저 감시 여유 **+0.681 mV**, 최저 상한 여유 **+0.717 mV**는 실물 부하 스텝에서 계측할 항목이다. [전원 모델 및 연결 대조](data/a3-feed-corridor-review.json)

| CAD 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 수평·수직·45°를 벗어난 직선 | 714 | **699** |
| 그중 1 mm 이상 | 81 | **78** |
| 그중 2 mm 이상 | 8 | **6** |
| 방향 변화가 45.1°를 넘는 두 트랙 접합 | 34 | **32** |
| 방향 변화가 89.99° 이상인 두 트랙 접합 | 10 | **10** |
| 전체 직선 트랙 | 5,524 | **5,521** |

직선 집계는 중심선 좌표 0.002 mm 허용치를 적용한다. 접합 집계는 패드·비아·분기점 외의 두 트랙 접속을 대상으로 한다. 남은 비정형 직선은 B.Cu 261개, F.Cu 200개, In3 80개, In5 74개, In2 46개, In4 38개다. 새 비정형 직선과 더 급해진 두 트랙 접합은 0개다. [8층 잔여 배선 지도](../review/a3-direct-monitor/a3-feed-corridor-remaining.png)

17장 ERC, DRC, 회로도 대조, 미연결은 각 0건이다. 독립 파서로 Gerber 15개와 PTH/NPTH Drill 두 파일을 비교했고 In3 동박에서만 형상 차이를 확인했다. BGA 동박·마스크 각 381개, 홀·슬롯 657개, 외곽 30.00 × 50.95 mm, PCIe·REFCLK·USB 2.0 기준면 창 24곳을 대조했다. BOM 301행, CPL 271행과 STEP 조립 269개도 새 PCB 판본으로 다시 출력했다. [통합 검토 화면](../review/index.html#current-a3) · [KiCad·CAM·STEP·넷리스트·검사 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 장거리 배선과 직각 수정

기존 8층에서 13개 넷의 14개 구간을 수정했다. In5 `INPUT_OK`의 2.858 mm 비스듬한 선분은 주변 비아를 피해 수직과 45°로 바꿨다. 그 구간을 포함한 수정 경로 길이는 4.091 → 4.291 mm이며, 0.125 mm 폭과 최소 이격 0.17793 mm를 확인했다. `FT_PWREN_N`의 V자 우회는 0.10 mm 폭의 45° 경로로 바꿔 5.891 → **5.167 mm**로 줄였다. `ALL_RAILS_OK`, PG LED와 JTAG 신호도 국부적으로 수정했다. [동일 배율 6개 구역 전후 확대](../review/a3-direct-monitor/a3-long-bend-comparison.png) · [KiCad 45° 배선 모드](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-corner-mode)

In3 슬롯 전원 서쪽의 1.00 mm 간선은 직각을 두 개의 45° 꺾임으로 바꿨다. 수정 구간 중심선 길이는 6.980 → **6.333 mm**다. In2 `CORE_1V1`은 1.00 mm 폭에서 수직 중심선으로 다시 그렸고 `RAW_2V5` 서쪽 굽힘은 0.25 mm 폭을 유지했다. FT232H의 크리스털 `USB_XI`·`USB_XO`는 각각 0.256 mm와 0.322 mm 짧아졌다. 두 신호는 B.Cu의 0.15 mm 트랙이며 Y1·U11 및 부하 커패시터 연결과 In6 접지 기준면을 확인했다. [좌표·이격·넷 연결](data/a3-long-bend-review.json) · [FT232H 크리스털 회로](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf)

| CAD 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 수평·수직·45°를 벗어난 직선 | 724 | **714** |
| 그중 1 mm 이상 | 90 | **81** |
| 그중 2 mm 이상 | 12 | **8** |
| 방향 변화가 45.1°를 넘는 두 트랙 접합 | 43 | **34** |
| 방향 변화가 89.99° 이상인 두 트랙 접합 | 17 | **10** |
| 전체 직선 트랙 | 5,509 | **5,524** |

새 비정형 직선과 더 급해진 두 트랙 접합은 0개다. 압축된 통로를 우회한 뒤 트랙이 15개 늘었다. 수정 구간의 다른 넷 동박·홀까지 최소 이격은 **0.13371 / 0.23500 mm**다. In3의 `USB_AUX3V3` 직선화 시험은 GND 비아와 겹쳤으며, `VIN_PROTECTED`의 0.80 mm 통로를 재배치한 후보도 주변 이격을 위반했다. 그 판본에서는 두 구역을 유지했다. [8층 잔여 지도](../review/a3-direct-monitor/a3-long-bend-remaining.png)

ERC·DRC·미연결·회로도 대조는 각각 0건이다. Gerber 15개와 드릴 2개를 재출력해 동박 5층의 변경, 외곽 30.00 × 50.95 mm, BGA 랜드·마스크 각 381개, 드릴·슬롯 657개와 고속 기준면 검사 창 24곳을 대조했다. BOM 301행, CPL 271행과 STEP을 같은 PCB 판본에 맞췄다. 64개 전원 모델의 최저 감시 여유는 **+0.681 mV**, 최저 상한 여유는 **+0.717 mV**다. 실물에서 부하 스텝과 전원·열·링크를 시험해야 한다. [검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [통합 검토](../review/index.html#current-a3)

## 이전 A3 코어·SERDES 전원 동박

F.Cu `CORE_1V1`의 C13·C14 인근에서 0.18 mm 분기 두 개를 제거했다. 같은 비아를 0.50 mm 수평 분기로 0.80 mm 전원 간선에 연결하고, 국부 구리 영역으로 연결부 폭을 확보했다. 이 구역에서 닫힌 동박 틈의 합계 면적이 **0.03881 → 0 mm²**다. L2와 출력 커패시터의 기존 간선 및 단자 위치를 유지했다. [상면과 내층 전후 확대](../review/a3-direct-monitor/a3-shaped-power-copper-comparison.png) · [TPS62825A §8.4.1 PCB 배치 지침](https://www.ti.com/lit/ds/symlink/tps62825a.pdf)

In5 `SERDES_1V1`의 0.30–1.50 mm 가변 폭 직선 29개를 **0.30 mm 트랙 10개와 테이퍼형 구리 영역 두 곳**으로 교체했다. 새 구리 영역의 최대 단면 폭은 각각 0.72 mm와 1.00 mm다. 넓은 대각 구간은 인접 코어 비아 반대쪽으로 비대칭 확폭했다. 채운 동박을 기준으로 수정 구간의 다른 넷 동박·홀까지 최소 이격은 **0.14970 / 0.24969 mm**다. [동박 좌표·연결 및 이격 증빙](data/a3-shaped-power-copper-review.json)

| 전원 동박 및 과도 모델 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| C12.1 → FB3.1 동박 저항 | 10.133 mΩ | **9.942 mΩ** |
| FB3.2 → U1.U6 동박 저항 | 15.001 mΩ | **15.312 mΩ** |
| 64개 모델의 최저 저전압 감시 여유 | +0.584 mV | **+0.677 mV** |
| 64개 모델의 최저 상한 여유 | +0.720 mV | **+0.717 mV** |

SERDES 경로의 저항 차이는 0.10 A에서 약 0.031 mV의 추가 강하다. 모델의 상·하한 여유가 모두 1 mV 미만이므로, 브링업에서 부하 스텝과 감시기 응답을 계측해야 한다. [64개 조건 원본](data/a3-routed-pdn-transient.json) · [A3·B1 측정 절차](a3-b1-bring-up.md)

비정형 직선은 726 → **724개**, 45.1° 초과 두 트랙 접합은 **43곳**이다. ERC·DRC·미연결·회로도 대조는 각각 0건이다. 독립 파서에서 F.Cu와 In5.Cu의 변경을 확인했다. Gerber 15개와 드릴 2개, 외곽 30.00 × 50.95 mm, BGA 랜드·마스크 각 381개, 드릴·슬롯 657개, 고속 기준면 24곳, 회로도 넷 418개, BOM 301행, CPL 271행 및 STEP을 대조했다. [층별 잔여 위치](../review/a3-direct-monitor/a3-shaped-power-copper-remaining.png) · [통합 검토](../review/index.html#current-a3) · [KiCad·제조 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 45° 배선과 기판 외곽

8층 A3에서 19개 넷의 104개 구간을 수정했다. `SPI_CS_N` 북쪽은 `USB_EEDATA` 비아 서쪽에서 대각선–수직–대각선 3개로 이었다. 선폭 0.10 mm에서 6.870 → 5.948 mm가 됐고, 다른 넷 동박과 홀까지 각각 0.17843 mm와 0.27843 mm다. USB-C의 `USB_VBUS_5V` 접점 주변 0.30 mm 굽힘 세 곳, F.Cu의 0.80 mm 코어 전원, In3의 1.00 mm 슬롯 전원, In5의 0.30 mm SERDES 전원 두 곳을 45° 중심선으로 고쳤다. [5개 구역 전후 확대](../review/a3-direct-monitor/a3-miter-comparison.png) · [KiCad 45° 배선 모드](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-corner-mode)

| 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 수평·수직·45°에서 벗어난 직선 | 818 | **726** |
| 그중 1 mm 이상 | 154 | **91** |
| 그중 2 mm 이상 | 15 | **13** |
| 두 트랙 접합에서 방향 변화 45.1° 초과 | 66 | **43** |
| 두 트랙 접합에서 방향 변화 89.99° 이상 | 35 | **17** |
| 최대 방향 변화 | 92.17° | **90.00°** |
| 전체 트랙 | 5,481 | **5,528** |

직선 판정은 좌표 허용 오차 0.002 mm를 사용한다. 꺾임 집계는 패드·비아 중심과 세 갈래 이상 분기를 제외한다. 새 비정형 직선과 더 급해진 접합은 0건이다. 새 직선 227개 중 일부는 직각을 두 번의 45° 꺾임으로 바꾸면서 생겼다. 비정형 직선은 B.Cu 263개, F.Cu 202개, In2 47개, In3 96개, In4 38개, In5 80개다. In3 `INIT_N`은 배선 금지 구역을 침범한 시험 경로를 제외하고 기존 배선을 유지했다. 상면 `CORE_1V1`의 같은 넷 동박 사이 삼각형 틈과 In5 `SERDES_1V1`의 잔여 선폭 전환은 확대 이미지와 좌표 증빙에서 확인할 수 있다. [층별 잔여 위치](../review/a3-direct-monitor/a3-miter-remaining.png) · [수정 좌표와 연결 검사](data/a3-miter-review.json)

기판 외곽을 구성하는 수평·수직 직선 15개와 원호 5개를 CAD에서 대조했다. 30.00 × 50.95 mm 크기, Mini PCIe 키 홈, USB-C 절개, 가공 반경이 Gerber `Edge.Cuts`와 일치한다. 패드, 비아 651개와 드릴·슬롯 657개를 대조했다. 바뀐 구간의 다른 넷 동박 및 홀까지 최소 이격은 0.13891 mm와 0.23891 mm다. 회로도 넷 418개, 변경 넷 19개의 저장 동박 연결, PCIe·REFCLK·USB 고속 객체 172개와 기준면 검사 창 24곳도 대조했다. [외곽·BGA·드릴 중첩](../review/a3-direct-monitor/a3-routed-cam-registration.png) · [가공 치수](data/a3-routed-fabrication-edge.json)

ERC·DRC·미연결·회로도 대조 각 0건이다. Gerber 15개와 드릴 2개를 독립 파서로 다시 읽었고, BGA 랜드와 마스크 각 381개, BOM 301행, CPL 271행과 STEP을 확인했다. 64개 수동 과도 모델의 최저 감시 여유는 +0.584 mV다. FPGA 1.8 V 볼 하나에 0.10 A를 부과한 85°C 동박 모델에서는 최악 감지점 대비 볼 강하가 1.29310 → 1.29392 mV다. 실물 전원·열·신호 검증과 제조사 CAM 검토가 남아 있다. [통합 검토](../review/index.html#current-a3) · [KiCad·제조 출력·검사 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 설정·LED·전원 접속부 45° 정리

기존 8층에서 국부 **13개 구간**을 고쳤다. `PG_BUF`는 U10.4의 패드에서 나오자마자 되꺾이던 형태를 없애고 `CORE_EN`과 `SPI_IO3` 비아 사이를 45°로 이었다. 이 구간은 기존 0.125/0.100 mm 폭을 쓰며 중심선 길이가 2.93 → 2.54 mm다. `SPI_CS_N` 남쪽 우회부는 폭 0.100 mm에서 4.40 → 4.09 mm로 줄였다. `USB_CC2`·`USB_JTAG_SELECT`·`LED_DONE_K`의 급한 굽힘과 C136 근처의 `SELECTED_3V3` 접속부도 정리했다. [같은 배율의 7개 구간 전후 확대](../review/a3-direct-monitor/a3-control-corner-comparison.png) · [KiCad 45° 배선 방식](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-corner-mode)

| CAD 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 비정형 직선 | 832 | **818** |
| 45.1° 초과 두 트랙 꺾임 | 74 | **66** |
| 90.01° 초과 두 트랙 꺾임 | 8 | **1** |
| 최대 방향 변화 | 106.04° | **92.17°** |
| 전체 트랙 | 5,486 | **5,481** |

90.01° 기준은 거의 정확한 직각과 그보다 큰 방향 변화를 구별하기 위한 집계 기준이다. 기존 패드·비아 651개 및 층 수를 유지했고, 새 45.1° 초과 꺾임은 0곳이다. 남은 최고각은 In2 `SPI_CS_N` 북쪽에 있다. 시험한 45° 후보는 `USB_EEDATA` 비아 동박에 0.0725 mm까지 접근했고 인접 `PERST_1V8_N`과의 이격도 부족해 제외했다. 수정한 동박과 다른 넷 사이의 최소 동박·홀 간격은 각각 **0.13583 / 0.23582 mm**다. [잔여 각도 지도](../review/a3-direct-monitor/a3-control-corner-remaining.png) · [좌표·이격·연결 증빙](data/a3-control-corner-review.json)

C136의 3.3 V 분기는 **0.50 mm**, 북쪽 두 비아 사이 `IO_1V8` 지선은 **0.18 mm**를 유지했다. 감지점 대비 FPGA 1.8 V 최악 볼의 85°C 동박 계산은, 동일한 0.15 mm² 메시와 단일 볼 0.10 A 조건에서 1.29247 → 1.29310 mV다. 이는 변경 영향 비교용 계산이다. `SELECTED_3V3`의 입력 모델상 동박 저항은 전후 모두 약 13.879 mΩ이며, 64개 전원 과도 모델의 최소 감시 여유는 +0.625 mV다. 8개 변경 관련 넷을 실제 PCB의 저장 동박을 따라 전수 대조했다. [전원 경로·넷 연결 원본](data/a3-control-corner-review.json)

ERC·DRC·미연결·회로도 대조 각 0건이다. 새 Gerber와 드릴을 독립 파서로 읽어 **30.00 × 50.95 mm** 외곽, U1 랜드·마스크 각 381곳, 홀·슬롯 657개, 고속 기준면 검사 창 24곳을 대조했다. BOM 301행, CPL 271행과 STEP을 현재 PCB에서 다시 확인했다. [조립·CAM 통합 검토](../review/index.html#current-a3) · [KiCad·Gerber·드릴·조립 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 USB 3.3 V 부하 전류 경로

앞서 다듬은 In4의 `USB_MAIN_3V3`는 TP32 분기다. U33 USB 입력에 0.70 A를 두고 계산하면 이 분기의 직류 전류는 사실상 0 A다. 전류가 지나는 F.Cu·In2·In5에서 13개 구간을 수정했다. F.Cu의 0.18 mm 연결은 **0.25 mm 일정 폭**으로 다시 배선했고, In2의 3.22 mm 구간 역시 0.18 → 0.25 mm로 넓혔다. In5의 폭이 반복해서 달라지던 19개 조각은 **0.30–0.65 mm의 6개 선분**으로 정리했다. 좁은 입구에서 0.30 mm를 유지하고 열린 쪽으로 갈수록 폭을 넓혔다. [세 층 전후 비교](../review/a3-direct-monitor/a3-usb-power-copper-comparison.png)

| 전원 동박 해석, 85°C·0.70 A | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| U32.6 VOS 대비 U33.6 입력 강하, 0.020 mm² 메시 | 102.3 mV | **94.9 mV** |
| 같은 강하, 0.008 mm² 메시 | 103.0 mV | **95.4 mV** |
| L4.2 출력에서 U33.6까지 저항, 0.008 mm² 메시 | 147.69 mΩ | **136.96 mΩ** |

추정 강하 개선 폭은 두 메시에서 7.4–7.5 mV다. 전류 경로의 동박과 비아에 대한 직류 해석이며, USB 입력 강하·스위치 손실·리플·실제 온도는 별도 계측 대상이다. 작은 단면이 남은 In2와 약 95 mV의 전체 강하는 외부 USB-C 부하 시험의 확인 항목이다. 기준 공차와 부품 위치를 유지하며 위 수정 구간의 다른 넷 동박 및 홀 이격 **0.135 mm / 0.235 mm**를 확보했다. [USB 전원 시험 절차](a3-b1-bring-up.md#3-외부-usb-c와-jtag) · [전류 경로·이격·전압 강하 원본](data/a3-usb-power-copper.json)

비정형 직선 **850 → 832개**, 45.1° 초과 꺾임 **74곳**, 전체 트랙 **5,498 → 5,486개**다. 신규 경로의 선분은 수평·수직·45°이며 더 급해진 꺾임은 0곳이다. 기존 중심선을 넓힌 짧은 비정형 선분도 좌표 목록에 표시했다. 제조 데이터의 변경은 F.Cu·In2.Cu·In5.Cu에서 확인했고 30.00 × 50.95 mm 외곽, 고속 기준면 검사 창 24곳과 드릴·슬롯 657개는 이전판과 일치한다. ERC, DRC, 미연결, 회로도 대조가 각각 0건이다. [잔여 각도 지도](../review/a3-direct-monitor/a3-usb-power-copper-remaining.png) · [조립·CAM 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 FPGA 설정선·전압 감지선·USB 전원선

같은 8층의 **23개 구간**을 수정해 135°급 꺾임 6곳을 모두 제거했다. `SPI_IO1`은 GND 비아와 `PERST_N` 사이에서 허용되는 통로로 들어가도록 배선했고, `CFG1`은 대각선 양끝의 짧은 역방향 선분을 제거했다. `KELVIN_SERDES_1V1`은 0.125 mm 폭을 유지하며 감지 구간을 10.07 → 9.31 mm로 줄였다. `SENSE_RX_1V1` 감시기 분기와 저항 사이 구간은 3.50 → 2.94 mm다. `USB_JTAG_SELECT`의 비아 진입부와 `PG_IO`의 되꺾임도 수정했다. [5개 구역 동일 배율 확대](../review/a3-direct-monitor/a3-corner-closure-comparison.png) · [TI 전원 감지선 배치 지침 §2](https://www.ti.com/lit/an/snva021c/snva021c.pdf#page=2)

| 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 비정형 직선 | 870 | **850** |
| 그중 1 mm 이상 | 165 | **161** |
| 45.1° 초과 두 트랙 꺾임 | 89 | **74** |
| 최대 방향 변화 | 135.0° | **106.0°** |
| 전체 트랙 | 5,498 | **5,498** |

수평·수직·45°로만 새 선분을 그렸고 새 45.1° 초과 꺾임은 0곳이다. `CFG1`과 감지 비아 사이에서 이번 변경의 최소 동박 간격 **0.13067 mm**, 홀 간격 **0.23067 mm**를 확인했다. 동일 규칙에서 동박 요구 이격은 0.125 mm다. 해당 구역의 좁은 이격은 제조사 CAM 확인 항목이다. 90°보다 큰 굽힘은 `PG_BUF`, `SPI_CS_N` 등의 잔여 지도에서 확인할 수 있다. [수정 좌표와 이격 원본](data/a3-corner-closure-review.json) · [8층 잔여 지도](../review/a3-direct-monitor/a3-corner-closure-remaining.png)

`USB_MAIN_3V3`는 In4의 **0.30 mm 간선과 0.18 mm 분기 폭을 유지**했고 구간 길이는 7.66 → 6.54 mm로 줄었다. 85°C, 동박 24.9 µm의 구간 추정 저항은 24.31 → 20.71 mΩ이다. 같은 PCB의 전체 전도 경로 전원 동박 해석에서 U32.6 감지점 대비 U33.6 입력은 0.70 A에서 수정 전후 모두 약 102 mV 낮게 계산됐다. 변경한 구간의 저항 감소는 두 지점 사이의 해석값을 개선하지 않았다. 실제 USB 외부 전원 시험에서는 두 지점을 동시에 측정한다. 새 경로에 맞춰 In4 `IO_1V8` 포어를 다시 채웠다. L4.2에서 U32.6 감지점과 U33.6 입력을 포함한 8개 패드, L1.2에서 FPGA 전원 볼 18개를 포함한 87개 패드의 연결을 전후 대조했다. 85°C 전원 동박 모형에서 최악 볼 단독 0.10 A의 감지점 대비 강하는 1.335 → 1.335 mV이고, 18볼 합계 0.10 A 균등 부하는 0.148 → 0.148 mV다. [전원 동박과 경로 계산](data/a3-corner-closure-review.json)

ERC·DRC·미연결·회로도 대조 각 0건이다. 15개 Gerber와 양쪽 드릴 파일을 독립 파서로 확인했다. 기판 외곽 30.00 × 50.95 mm, 비아 651개, 홀·슬롯 657개, U1 랜드와 마스크 각 381곳, 고속 기준면 검사 창 24곳이 이전판과 일치한다. 418개 넷, BOM 301행, CPL 271행, STEP도 현재 PCB와 대조했다. [조립·CAM 통합 검토](../review/index.html#current-a3) · [KiCad·검사·제조 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 A3 배선 형상 재검토

F.Cu·B.Cu·In2–In5의 **255개 구간**을 수정했다. U1.Y7–Y8에서 146.7°로 되꺾여 삼각형을 만들던 두 선분은 제거했고, 두 볼 사이에 이미 있던 0.125 mm 직결과 접지 비아는 유지했다. F.Cu `INPUT_OK`의 0.02 mm 되돌림과 불필요한 꼭짓점을 제거해 폭 0.100 mm의 두 선분으로 연결했다. B.Cu `USB_FT_RESET_N`은 패드에서 수직으로 나와 45°로 비아에 진입하도록 했다. In3 `SPI_IO0`은 비아 사이의 잔꺾임을 줄였고, In4 `CORE_GROUP_OK`의 135° 되꺾임도 정리했다. 새 배선은 해당 회로의 기존 폭을 사용한다. [5곳의 동일 배율 전후 확대](../review/a3-direct-monitor/a3-route-shape-comparison.png)

| 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 전체 직선 트랙 | 5,891 | **5,498** |
| 비정형 직선 | 1,068 | **870** |
| 그중 1 mm 이상 | 229 | **165** |
| 그중 2 mm 이상 | 24 | **15** |
| 45.1° 초과 두 트랙 꺾임 | 157 | **89** |
| 가장 큰 방향 변화 | 146.7° | **135.0°** |

폭은 접속 구간의 기존 값을 적용했다. 새 직선은 수평·수직·45°이고 새 45.1° 초과 꺾임은 0곳이다. 패드 위치, 비아 651개와 8층 단면, 30.00 × 50.95 mm 기판 외곽이 이전판과 일치한다. 두 트랙 검사에서 패드·비아 중심과 세 방향 이상 분기는 제외한다. 수정 동박과 다른 넷 사이의 최단 거리는 0.13486 mm이고 다른 넷 홀까지는 0.23486 mm다. 초기 후보 중 `INIT_N`은 배선 금지 구역, In2 `CORE_GROUP_OK`는 키 외곽 이격, `USB_VBUS_5V`는 접점 연결 문제로 제외했다. [층별 잔여 각도 지도](../review/a3-direct-monitor/a3-route-shape-remaining.png) · [변경 위치와 이격](data/a3-route-shape-review.json) · [KiCad 45° 배선 모드](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-corner-mode)

ERC, DRC, 미연결, 회로도 대조가 모두 0건이다. 제조 데이터 15개 Gerber와 PTH/NPTH 드릴을 독립 파서로 읽었다. 여섯 동박 층에서 변경을 확인했으며 In1/In6 기준면, 외곽, 마스크, 실크와 페이스트의 제조 형상은 이전판과 일치한다. 고속 데이터·클럭 배선 객체 172개와 기준면 검사 창 24곳을 대조했다. U1 랜드와 마스크 각 381곳, 드릴·슬롯 657개, 넷 418개, BOM 301행, CPL 271행도 확인했다. 64개 전원 과도 모델의 최소 감시 여유는 +0.625 mV다. Gerber와 STEP은 같은 PCB에서 다시 출력했다. [CAM 오버레이](../review/a3-direct-monitor/a3-routed-cam-registration.png) · [KiCad·CAM·STEP·검사 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

잔여 870개 중 B.Cu에 329개, F.Cu에 225개가 있다. 주로 남은 GND·VIN_PROTECTED·IO_1V8·CORE_1V1의 국부 접속과 기존 제어선 주변을 확인해야 한다. 135° 쪽의 `SPI_IO1`, `CFG1`, 전압 감지선은 같은 층의 주변 접속까지 포함해 재검토할 구간이다. 세부 좌표는 ZIP 안의 `Evidence/track-angle-inventory.json`과 `Evidence/track-corner-inventory.json`에 있다. [8층 전체 잔여 위치](../review/a3-direct-monitor/a3-route-shape-remaining.png)

## 이전 PCIe HOST_TX 골드핑거와 비아 진입부

F.Cu의 HOST_TX_P/N을 함께 수정했다. J1.33/31의 골드핑거를 향하는 두 선은 같은 Y 좌표에서 대칭 45°로 벌어지고, 각 접점 중앙에 수직으로 진입한다. 비아 쪽 두 선도 수직·45°로 다시 그렸다. P/N의 평행 본선은 선폭 **0.125 mm**, 동박 간격 **0.200 mm**다. FPGA 주변에서 이 차동쌍이 사용하는 두 비아와 J1 근처에서 사용하는 두 비아의 위치와 지름을 유지했다. [비아·골드핑거 전후 확대](../review/a3-direct-monitor/a3-tx-launch-comparison.png)

TX P/N의 CAD 전체 트랙 길이는 각각 **22.793 mm**이고 길이차는 **0.009 µm**, KiCad 제한은 127 µm다. 길이 보정 구간에서 두 트랙의 X축 동박 간격 최대값은 0.657 → **0.633 mm**로 줄었다. 골드핑거 진입부는 0.80 mm 접점 피치에 맞춰 국부적으로 벌어진다. 이 구간은 보드와 소켓을 포함한 채널 검증 대상이다. 이 차동쌍의 수정 구간 최소 이격은 다른 넷 동박까지 **0.150 mm**, 다른 넷 홀까지 **0.267 mm**다. [차동 간격·길이·시험 후보 데이터](data/a3-tx-launch-review.json) · [TI 차동쌍 배선 지침](https://www.ti.com/lit/an/spraar7j/spraar7j.pdf#page=9)

In1 기준면 검사의 TX P/N 두 구역 모두 비아·골드핑거 진입 영역 밖에서 중심선을 따라 끊기는 길이는 **0 mm**다. 기준면을 포함하는 비교 창에서 GND가 없는 면적은 P **0.187 → 0.178 mm²**, N **0.341 → 0.306 mm²**다. 당시 비교한 다른 PCIe·REFCLK·USB 기준면 구역 22곳도 일치했다. 실제 소켓을 포함한 임피던스와 파형은 측정이 필요하다.

ERC·DRC·미연결·회로도 대조는 각각 **0건**이다. 독립 파서에서 F.Cu 동박의 변경을 확인하고 외곽 **30.00 × 50.95 mm**, BGA 랜드와 마스크 각 381개, 홀·슬롯 657개를 대조했다. 전체 비정형 직선은 **1,072 → 1,068개**이고, 두 트랙의 45.1° 초과 꺾임은 157곳이다. [KiCad·Gerber·드릴·검사·조립 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [층별 잔여 배선 지도](../review/a3-direct-monitor/a3-tx-launch-remaining.png)

## 이전 In2 1.8 V 간선과 내층 되꺾임 정리

In2 IO_1V8의 **0.30–1.00 mm 가변 폭 트랙 31개**를 15개로 다시 그렸다. 두 비아 사이 출입부는 **0.40 mm**, 인접 배선과 비아 사이 세로 통로는 **0.34 mm**, 중간 통로는 **0.50 mm**로 배치했다. 좁은 통로에 0.34 mm를 유지하면서 중심선을 이동해 양쪽 이격을 확보했다. In3 RX_1V1의 135° 굽힘과 In2 USB_EEDO의 152° 되꺾임도 같은 폭과 층에서 정리했다. 새 구간의 방향 변화는 최대 45°다. [동일 배율의 전후 확대](../review/a3-direct-monitor/a3-rail-geometry-comparison.png)

| 검사 | 수정 전 | 수정 후 |
| --- | ---: | ---: |
| 비정형 직선 선분 | 1,084 | **1,072** |
| 두 트랙의 방향 변화가 45.1°를 넘는 곳 | 159 | **157** |
| 전체 트랙 | 5,900 | **5,883** |
| IO_1V8 감지점 대비 최악 볼 강하, 한 볼에 0.10 A | 1.336 mV | **1.336 mV** |
| IO_1V8 감지점 대비 최악 볼 강하, 18볼 합계 0.10 A | 0.148 mV | **0.148 mV** |

수정 구간의 최소 동박과 다른 넷 홀 이격은 각각 **0.135 mm**와 **0.235 mm**다. 1.8 V 강하는 85°C에서 계산한 양전원 동박 모형의 값이다. RX의 64개 과도 조건 중 최소 저전압 감시 여유는 +1.024 → **+1.035 mV**이고 가장 낮은 레일은 TX **+0.625 mV**다. [위치·선폭·볼별 계산](data/a3-rail-geometry-review.json) · [TI 전원 배치 지침](https://www.ti.com/lit/an/snva021c/snva021c.pdf#page=2)

KiCad ERC·DRC·미연결·회로도 대조는 모두 0건이다. Gerber에서 In2·In3의 변경을 확인하고 외곽과 657개 홀·슬롯, U1의 381개 랜드와 마스크, 고속 기준면 24곳을 재대조했다. 비교 도구의 각도 검사에서 새로 생긴 비정형 선분과 더 급해진 꺾임은 0건이다. [검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [8개 층 잔여 배선 지도](../review/a3-direct-monitor/a3-rail-geometry-remaining.png)

## 이전 내층 전원 되꺾임과 중복선 제거

In4 USB_BRIDGE_5V는 같은 0.30 mm 선폭에서 되꺾이는 지점을 없애고 수직·수평·45°로 이었다. 수정 구간의 중심선 합계는 **4.945 → 3.422 mm**다. In4 AUX_2V5도 0.30 mm 일정 폭의 세 선분으로 다시 그렸다. 네 개의 제어·감지 중복 선분은 동일 넷 동박에 겹쳐 있었고, 외곽으로 연장된 본선을 실제 분기점까지 잘라 연결했다. [내층 전원 전후 확대](../review/a3-direct-monitor/a3-corners-comparison.png) · [꼭짓점과 동박·홀 이격](data/a3-corners-review.json)

두 선분의 방향 변화가 45.1°를 넘는 곳은 **166 → 159개**, 비정형 직선은 **1,086 → 1,084개**다. PCB는 8층, 5,900개 트랙과 651개 비아다. 불필요한 178° 되꺾임은 사라졌고, 같은 방향으로 겹쳐 180°로 집계되던 지점 6개를 정리했다. 남은 후보의 층·넷·좌표는 검토 ZIP의 트랙 및 꼭짓점 목록에 있다. [8개 층의 잔여 위치](../review/a3-direct-monitor/a3-corners-remaining.png)

수정 구간의 최단 동박·홀 이격은 각각 **0.131 mm와 0.231 mm**다. ERC·DRC·미연결·회로도 대조는 각각 0건이다. CAD 외곽과 드릴·슬롯 657개, 381개 U1 랜드·마스크, 고속 신호 기준면 24곳, BOM·CPL을 다시 확인했다. Gerber는 F.Cu, In2.Cu, In4.Cu 트랙과 In3.Cu의 포어를 포함해 다시 출력했다. In3 CORE 포어의 면적 대칭차는 0.000000247 mm²이고 64개 모델의 최소 저전압 감시 여유는 **+0.625 mV**다. [KiCad·Gerber·Drill·BOM/CPL·STEP 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 45° 제어·상태 배선 정리

PCB 외곽은 30.00 × 50.95 mm이고, 15개의 수평·수직 직선과 키 및 USB-C 개구에 쓰이는 설계 원호 5개가 닫힌 윤곽을 이룬다. 이번 변경은 8층 내부의 배선에 적용했다. CAD와 독립 Gerber 파서에서 외곽, 드릴과 실장 랜드의 일치를 확인했다.

| 형상 검사 | 수정 전 | 수정 후 |
|---|---:|---:|
| 수평·수직·45° 중심선에서 좌표 편차 2 µm를 넘는 직선 | 1,170 | **1,086** |
| 그중 1 mm 이상 직선 | 272 | **235** |
| 그중 2 mm 이상 직선 | 40 | **27** |
| 두 직선이 잇는 지점의 방향 변화가 45.1°를 초과 | 193 | **166** |
| 전체 트랙 | 5,953 | **5,908** |

제어·상태 신호의 75개 구간에서 기존 216개 선분을 수평·수직·45°의 171개로 교체했다. 새 배선 내부와 두 트랙이 맞닿는 지점의 방향 변화는 최대 45°다. 각 구간의 선폭, 접속점, 과거에 확보한 651개 비아의 드릴과 위치를 유지했다. In3의 FT_PWREN_N 되꺾임을 제거했고 수정 구간의 중심선 합은 16.739 → 14.692 mm다. In2 SPI_CS_N의 계단형 우회 일부를 수직과 45°로 연결했고, B.Cu USB_CC2와 F.Cu DONE LED 유입부를 함께 정리했다. [동일 배율의 전후 확대](../review/a3-direct-monitor/a3-octilinear-comparison.png)

저장된 포어까지 포함한 수정 구역의 최소 동박 이격은 **0.135 mm**, 다른 넷의 홀 이격은 **0.2375 mm**다. KiCad ERC·DRC·미연결·회로도 대조는 각 0건이다. PCIe·REFCLK·USB 데이터 트랙 및 비아 164개와 해당 기준면 검사 24곳이 일치한다. 입력 모델의 X61 부하 복귀 여유는 **+37.881 mV**, 64개 과도 계산 중 최소 감시 여유는 TX **+0.625 mV**다. [좌표와 이격](data/a3-octilinear-review.json) · [전원 과도 계산](data/a3-routed-pdn-transient.json)

Gerber 15개와 PTH/NPTH 드릴을 독립 파서로 다시 읽었다. 6개 신호·전원층 동박에 변경이 있으며 주 기준면 In1·In6, 외곽·마스크·실크·페이스트의 형상이 일치한다. U1 랜드·마스크 각 381개와 홀·슬롯 657개, 넷 418개, BOM 301행, CPL 271행을 대조했다. 조립 STEP과 양면 3D도 같은 PCB에서 다시 출력했다. [Gerber 전면 등록도](../review/a3-direct-monitor/a3-routed-cam-registration.png) · [KiCad·Gerber·드릴·조립·검사 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

비정형 직선은 B.Cu 384개, F.Cu 264개, In5 137개, In3 140개, In2 105개, In4 56개다. In1과 In6은 0개다. 두 직선이 잇는 꼭짓점 검사는 패드·비아 중심과 세 방향 이상 분기를 제외하며, 큰 되꺾임 가운데 동일 넷의 겹친 가지도 포함한다. 남은 In2 VIN_PROTECTED·IO_1V8 전원 동박과 USB·SPI 밀집부는 주변 비아와 포어를 함께 검토해야 한다. [8개 층의 잔여 위치](../review/a3-direct-monitor/a3-octilinear-remaining.png) · [TI 고속 배선 지침 §2.2](https://www.ti.com/lit/an/slaae45/slaae45.pdf#page=3)

## 이전 In2·In4 전원 간선

끝이 둥근 가변 폭 트랙을 연속으로 붙였던 `RAW_2V5`와 `SERDES_1V1`의 두 구간을 다시 그렸다. In2 `RAW_2V5`의 중첩 배선을 정리하고 보호 입력 비아 옆에는 **0.40 mm**, 이후에는 **0.65 mm**를 적용했다. In4 `SERDES_1V1`은 비아 사이의 세로 통로 **0.44 mm**, 중앙 우회부 **0.50 mm**, 열린 통로 **1.48 mm**로 그렸다. 이 두 구간에서 기존 **62개 트랙을 9개**로 줄였고 새 경로의 내부 방향 변화는 최대 45°다. 보드 전체의 비정형 직선은 **1,179 → 1,170개**다. [전후 확대](../review/a3-direct-monitor/a3-inner-feed-shape-comparison.png) · [층별 잔여 선분](../review/a3-direct-monitor/a3-inner-feed-shape-remaining.png) · [좌표·이격·전원 모델 결과](data/a3-inner-feed-shape-review.json)

85°C 양전원 동박 모델에서 `C17.1`부터 `FB1.1`과 `FB2.1`까지의 강하는 각각 **3.918 → 4.516 mV**, **4.035 → 4.633 mV**다. 모델에 80 mA와 40 mA를 동시에 넣었으며 비드·접지 귀환·레귤레이터 오차는 포함하지 않았다. `RAW_2V5`와 `VIN_PROTECTED` 비아 사이는 동박 이격 **0.13033 mm**와 홀 이격 **0.23033 mm**로, CAD의 0.130 mm 동박 기준에 가깝다. 이 위치는 공급사 CAM에서 드릴 보정과 함께 확인한다. In5 `CORE_1V1`까지 수정한 후보는 DRC를 통과했으나 64개 과도 조건 중 TX 감시 여유가 **−0.243 mV**까지 내려가 제외했다. 적용판의 최소 TX 감시 여유는 **+0.625 mV**다. [과도 모델](data/a3-routed-pdn-transient.json) · [TI 스위칭 전원 배치 지침](https://www.ti.com/lit/an/snva021c/snva021c.pdf)

ERC·DRC·미연결·회로도 대조는 각각 0건이다. Gerber 재확인에서 변경은 In2·In4 동박에 있으며 고속 신호 기준면 검사 24개가 일치했다. U1 랜드·마스크 각 381개, 홀·슬롯 657개와 BOM·CPL을 재대조했다. [KiCad·CAM·드릴·조립 STEP·검증 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 45° 재배선과 외곽

전원·리셋·JTAG·상태 표시 등 **29개 경로**의 꼭짓점을 직접 지정했다. 기존 트랙 50개를 수평·수직·45° 트랙 76개로 교체했다. 새 경로 내부와 기존 단일 트랙에 이어지는 곳의 방향 변화는 최대 45°다. 선폭과 시작·종료 접속점을 유지했다. 가까운 비아를 피하기 위해 F.Cu `USB_VBUS_5V`에 0.50 mm 폭의 수평 구간과 45° 전환을 배치했다. 이 구간의 최단 이격은 `SELECTED_3V3` 동박까지 **0.135 mm**, 다른 넷의 비아 홀까지 **0.247 mm**다. 전체 수정 구간에서 다른 넷의 홀까지 가장 가까운 곳은 B.Cu `SPI_IO1`–`PERST_N` 비아 사이 **0.238 mm**다. [수정 전후 확대](../review/a3-direct-monitor/a3-artwork-45-comparison.png) · [좌표·길이·이격 원본](data/a3-artwork-45-review.json)

| 중심선 좌표 편차가 2 µm를 넘는 직선 | 직전 | 현행 |
|---|---:|---:|
| 전체 | 1,220 | **1,179** |
| 길이 1 mm 이상 | 306 | 273 |
| 길이 2 mm 이상 | 71 | 40 |
| 길이 2.5 mm 이상 | 23 | 12 |
| In6.Cu 전체 | 8 | **0** |

남은 1,179개는 B.Cu 401개, F.Cu 281개, In5 162개, In3 147개, In2 126개, In4 62개다. 전원 동박과 패드·비아 접근부에도 남아 있다. 3 mm 길이 기준으로 판정을 끝내지 않는다. 레이어 지도와 ZIP의 `Evidence/track-angle-inventory.json`에 전체 위치를 기록했다. 각도 감사 도구는 `--baseline`을 지정하면 기준 PCB 대비 새로 생기거나 변경된 비정형 직선에서 실패한다. [잔여 선분 레이어 지도](../review/a3-direct-monitor/a3-artwork-45-remaining.png) · [감사 도구](../scripts/audit_pcb_track_angles.py)

보드 치수 **30.00 × 50.95 mm**를 CAD와 Gerber에서 확인했다. `Edge.Cuts`는 수평·수직 직선 15개와 USB-C 개구 및 Mini PCIe 삽입부의 설계 원호 5개로 이어진 닫힌 윤곽이다. 8층 적층, 부품과 비아의 위치, 모든 고속 트랙·비아 164개는 이전 PCB와 일치한다. 기준면 24개 중 23개 기록은 정확히 일치하고, 나머지 한 창의 면적 대칭차는 약 0.0000000007 mm²이며 판정 수치는 같다.

ERC·DRC·미연결·회로도 대조는 모두 0건이다. 새 Gerber 15개와 PTH/NPTH 2개를 독립 파서로 다시 읽었다. 동박 7개 층의 변경을 확인했고 외곽·실크·마스크·페이스트, U1 랜드와 마스크 각 381개, 홀·슬롯 657개를 대조했다. BOM 301행과 CPL 271행은 직전판과 일치한다. X61 세 접점 입력 모델의 부하 복귀 여유는 **+37.881 mV**, 64개 과도 조건의 최소 레일 감시 여유는 TX **+0.598 mV**다. [동일 PCB의 KiCad·거버·드릴·STEP·검증 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [전원 모델](data/a3-routed-pdn-transient.json)

## 이전 보호 입력의 In3·In4 병렬 간선

동쪽 `VIN_PROTECTED`에서 In3·In4에 각각 남아 있던 두 개의 가변 폭 구간을 수직·45° 배선으로 정리했다. 위쪽 구간에는 **0.85 mm**, 아래쪽 구간에는 **0.70 mm**를 적용했다. 수정 전 두 구간의 폭 범위는 각각 0.50–1.50 mm였으며, 42개 선분을 18개로 줄였다. In3의 기존 가로 분기 접속점과 두 층 사이의 일치하는 중심선 좌표를 유지했다. 아래쪽을 0.75 mm로 넓힌 시험은 GND 및 IO 비아에서 이격을 위반했다. 적용본의 최소 동박 이격은 0.142 mm, 최소 홀 이격은 0.242 mm다. [두 층의 수정 전후 확대](../review/a3-direct-monitor/a3-vin-parallel-width-comparison.png) · [좌표·구간별 이격·전원 계산](data/a3-vin-parallel-width-review.json)

X61의 3접점 모델에서 부하 복귀 여유는 +39.143 → **+37.881 mV**다. 0.70 A 집중 조건에서 감지점과 U5 사이 동박 최대 강하는 16.932 mV, 느린 차단 여유는 **+7.471 mV**였다. 비정형 직선 선분은 1,248 → 1,220개이며 모두 3 mm 미만이다. ERC·DRC·미연결·회로도 대조는 모두 0건이다. 제조 출력 재검사에서 In3·In4 변경과 홀·슬롯 657개를 대조했고, 고속 신호 기준면 24개가 직전 판본과 일치했다. [입력 계산](data/a3-routed-input.json) · [KiCad·Gerber·Drill·STEP 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 CORE·TX·슬롯·선택 전원 간선

전류가 흐르는 내층 네 구간의 반복 폭 전환을 정리해 41개 트랙을 17개로 줄였다. 아래 폭은 재작업한 구간 기준이다. 각 구간 양끝에는 기존 패드·비아 또는 다른 폭의 간선이 이어진다.

| 전원 | 층 | 기존 폭 범위 (mm) | 적용한 일정 폭 (mm) | 인접 다른 넷 최소 동박 이격 (mm) |
|---|---|---:|---:|---:|
| CORE_1V1 | In2 | 1.00–2.00 | 1.15 | 0.143 |
| TX_1V1 | In3 | 0.45–1.00 | 0.50 | 0.150 |
| SELECTED_3V3 | In4 | 0.50–1.00 | 0.60 | 0.138 |
| SLOT_3V3 | In3 | 0.60–1.00 | 0.70 | 0.150 |

내층에서 일정 폭으로 넓힌 후보 중 CORE 1.20 mm, TX 0.60 mm, 선택 입력 0.65 mm, 슬롯 0.80 mm는 각각 주변 신호나 비아의 이격을 줄여 적용하지 않았다. 실제 적용본의 비정형 직선은 1,260 → 1,248개이며 모두 3 mm 미만이다. [네 구간 전후 확대](../review/a3-direct-monitor/a3-inner-power-width-comparison.png) · [좌표·이격·전원 모델 변화](data/a3-inner-power-width-review.json)

넓었던 동박 일부가 줄어 `SELECTED_3V3` 동박의 계산 저항은 10.919 → 13.879 mΩ, X61 세 접점의 부하 복귀 여유는 +40.787 → **+39.143 mV**가 됐다. 0.70 A 집중 조건의 느린 차단 여유는 **+7.471 mV**다. 64개 과도 모델에서 가장 작은 감시 여유는 TX **+0.593 mV**였다. ERC·DRC·미연결·회로도 대조는 0건이며, Gerber/Drill 재검사에서 홀·슬롯 657개와 고속 기준면 24개를 대조했다. [입력 전원 계산](data/a3-routed-input.json) · [KiCad·CAM·STEP 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 SERDES 전원 선폭과 CFG1 이격

In4 `SERDES_1V1`의 0.30–1.20 mm 가변 폭 트랙 15개를 일정 폭 **0.40 mm**인 수평·45° 트랙 4개로 바꿨다. 총 중심선 길이는 6.589 mm로 같다. 인접 `CFG1`을 함께 옮겨 두 배선 사이의 최소 동박 간격을 **0.12625 → 0.25043 mm**로 늘렸다. 이 간선에서 가장 가까운 다른 비아 동박까지는 0.14023 mm다. 0.60 mm 균일 폭 후보는 주변 비아 이격을 위반했다. [수정 전후 확대](../review/a3-direct-monitor/a3-copper-shape-comparison.png) · [좌표·길이·이격](data/a3-copper-shape-review.json)

선폭을 균일하게 바꾸면서 `FB3.2` 기준 `U1.U6`까지의 양전원 동박 저항은 **13.459 → 13.994 mΩ**로 증가했다. 64개 수동 과도 모형에서 SERDES 1.1 V의 최소 감시 여유는 **+3.987 mV**, 네 레일 중 최저는 TX **+0.594 mV**다. 입력 전원 복귀 여유는 표시 자릿수에서 같다. [갱신된 과도 모형](data/a3-routed-pdn-transient.json)

F.Cu `PG_CORE`는 겹친 패드 진입 선분을 없애고 0.125 mm의 수평·45°로 정리했다. B.Cu `LED_DONE_K`와 In4 `USB_VBUS_5V`의 짧은 사선도 정리했다. In5 `USB_CC_HIGH_N`은 일부 꼭짓점을 정리했으며, `USB_EECS`와 가장 가까운 곳은 여전히 0.12604 mm다. 비정형 직선은 1,264 → 1,260개이며 모두 3 mm 미만이다.

KiCad ERC·DRC·미연결·회로도 대조는 모두 0건이다. 독립 Gerber/Excellon 재확인에서 F.Cu, B.Cu, In4.Cu, In5.Cu의 동박 변경을 확인했다. 고속 기준면 24개와 홀·슬롯 657개를 대조했다. [KiCad·CAM·STEP과 검증 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 내층 장거리 배선과 USB 전원 허가 분기

남은 **3 mm 이상 비정형 직선 선분 9개**를 포함해 내층 8개 경로를 다시 그렸다. In2의 `USB_TDI_1V8_SRC`와 `USB_JTAG_OE_N`은 비아 사이에서 같은 방향으로 꺾이도록 두 경로를 함께 조정했다. In4 `USB_PWREN_N`의 삼각형 중복 경로를 없애 비아로 연결되는 분기 하나로 정리했다. 이 구간의 트랙 중심선 길이 합은 5.944 → 4.425 mm다. In3의 `USB_JTAG_SELECT`, `USB_FT3V3`, In4의 `CFG1`, `SELECTED_3V3`, In5의 `FT_TMS`도 포함한다. 각 수정 구간의 기존 선폭과 비아 위치를 유지했다. [내층 배선 전후](../review/a3-direct-monitor/a3-inner-layer-route-comparison.png) · [좌표·길이·최소 이격](data/a3-inner-layer-route-review.json)

| 비정형 직선 선분 | 정리 전 | 정리 후 |
|---|---:|---:|
| 3 mm 이상 | 9 | 0 |
| 전체 | 1,276 | 1,264 |

가장 긴 잔여 선분은 F.Cu `PG_CORE`의 2.980 mm다. 수정 구간 중 최소 동박 간격은 In4 `CFG1`–`SERDES_1V1`에서 0.12625 mm이며 KiCad 규칙은 0.125 mm다. 새 In2 `USB_JTAG_OE_N`은 `J2_TCK` 비아 동박까지 0.140 mm다. JTAG 두 선의 단계적인 꺾임은 해당 비아를 통과하기 위해 남겼다. 전체 잔여 좌표는 검토 ZIP의 `Evidence/track-angle-inventory.json`에 있다.

ERC·DRC·미연결·회로도 대조는 모두 0건이다. Gerber를 독립 파서로 다시 읽어 In2–In5의 변경을 확인했고 BGA 패드, 마스크, 드릴과 슬롯 657개 및 고속 신호 기준면 24개를 다시 대조했다. 입력 전원 모델의 X61 3개 접점 기준 부하 복귀 여유는 +40.787 mV다. [KiCad·Gerber·Drill·STEP 검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [전원 모델](data/a3-routed-input.json)

## 이전 PCIe 리셋과 상태 표시 배선

F.Cu의 `PERST_N`은 패드 위쪽에서 뾰족하게 되꺾였다. 패드 중심에서 수직으로 나오도록 하고, 폭 0.10 mm의 수평·수직·45° 구간으로 다시 연결했다. 국부 경로는 6.369 → 5.194 mm, 주변 배선과의 최소 동박 이격은 0.153 mm다. In4의 `PERST_N`은 주변 신호와 비아를 피해 수평·수직·45°로 다시 그렸으며 최소 동박 이격은 0.139 mm다. In3의 상태 LED 신호 `PG_BUF`, In2의 `DONE`과 `USB_CC1`을 포함해 5개 경로를 수정했다. [리셋선과 LED 배선 전후](../review/a3-direct-monitor/a3-reset-debug-route-comparison.png) · [좌표와 이격](data/a3-reset-debug-route-review.json)

| 비정형 직선 선분 | 최초 비교판 | 전원 배선 정리 후 | 리셋선 정리 후 |
|---|---:|---:|---:|
| 5 mm 이상 | 0 | 0 | 0 |
| 3 mm 이상 | 40 | 15 | 9 |
| 전체 | 1,317 | 1,285 | 1,276 |

당시 남은 3 mm 이상 9개는 JTAG·CFG1·USB 전원/제어선 및 `SELECTED_3V3`에 있다. `USB_TDI_1V8_SRC`와 `USB_JTAG_OE_N`의 45° 시험 경로에서 주변 비아 이격 위반을 확인해 시험안을 제외했다. 전체 검사와 잔여 좌표는 검토 ZIP 내 `Evidence/track-angle-inventory.json`에 있다. ERC·DRC·미연결·회로도 대조는 모두 0건이며, 고속 기준면 24개, BGA 패드 및 드릴·슬롯 657개를 다시 대조했다. [KiCad·STEP·Gerber·Drill 및 검증 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

## 이전 전원 간선과 감지선의 45° 배선

A3의 전원·감지·제어 배선 24개 경로를 좌표를 지정해 다시 그렸다. `VIN_PROTECTED` 동쪽은 In3·In4의 폭 1.50 mm 구간을 나란히 맞췄고, 서쪽의 1.50 mm 배선도 정리했다. In3 `RX_1V1`은 직전 경로에서 되돌아가던 부분을 줄여 같은 폭 0.30 mm로 5.3378 → 3.2231 mm가 됐다. `SERDES_2V5` 두 구간과 `KELVIN_TX_1V1`도 포함했다. 이번에 배치한 선분은 수평·수직·45°이고, 수정 구간 내부 방향 전환은 45° 이하다. [수정 전후 확대](../review/a3-direct-monitor/a3-power-corridor-comparison.png) · [좌표·길이·이격 측정 원본](data/a3-power-corridor-review.json)

| 비정형 직선 선분 | 정리 전 | 정리 후 |
|---|---:|---:|
| 5 mm 이상 | 0 | 0 |
| 3 mm 이상 | 40 | 15 |
| 전체 | 1,317 | 1,285 |

각도 집계는 PCB 중심선 좌표에서 수평·수직·45°까지 2 µm를 초과하는 직선 세그먼트를 셌다. 이번에 수정한 구간의 최소 이격은 In5 `USB_CC_HIGH_N`과 `USB_EECS` 사이의 0.1260 mm로, 설정된 0.125 mm에 가깝다. `VIN_PROTECTED`는 재충전한 포어까지 최소 0.1505 mm다. 전수 목록은 검토 ZIP 내 `Evidence/track-angle-inventory.json`에 있다.

DRC·ERC·미연결·회로도 대조 모두 0건이다. 독립 Gerber/Excellon 파서로 다시 읽은 제조 형상에서 동박 6개 레이어의 수정과 드릴·슬롯 657개 일치를 확인했다. PCIe·REFCLK·USB 2.0 기준면 비교 24개가 일치한다. 전원 동박 재계산에서 X61 세 접점 모델의 부하 복귀 여유는 +40.787 mV, 0.70 A 집중 부하의 느린 차단 여유는 +7.471 mV였다. 64개 수동 전원 과도조건 모형에서 최소 감시 여유는 +0.593 mV다. [제조 데이터와 검사 원본](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip) · [입력 전원 계산](data/a3-routed-input.json) · [전원 과도조건 모형](data/a3-routed-pdn-transient.json)

## 이전 장거리 선분 정리

직전 판본에 남은 **5 mm 이상 비정형 선분 12개를 모두 수정했다.** USB_VBUS_DET·USB_EEDATA·USB_EECS, INPUT_OK 두 구간, DONE, JTAG TMS 두 경로, SPI CS, PERST, USB CC 및 SERDES 2.5 V 감지선이 포함된다. 인접한 JTAG 세 경로와 USB 브리지 5 V를 함께 정리해 총 16개 경로를 다시 그렸다. 수정한 경로 내부의 방향 전환은 모두 45°다. [장거리 주요 구간 전후 확대](../review/a3-direct-monitor/a3-long-track-angle-comparison.png) · [넷별 좌표와 검증](data/a3-long-track-angle-review.json)

| 각도 검사 | 정리 전 | 정리 후 |
|---|---:|---:|
| 5 mm 이상 | 12 | 0 |
| 3 mm 이상 | 57 | 40 |
| 전수 | 1,335 | 1,317 |

동박 이격이 가장 작은 새 구간은 In5 USB_EECS–USB_MAIN_EN의 **0.1275 mm**이며 KiCad 규칙은 0.125 mm다. 좁은 통로에는 여러 45° 전환이 남는다. 독립 파서에서 F.Cu, In2–In5의 동박 형상 변경을 확인했다. BGA 랜드와 마스크 각 381개, 홀·슬롯 657개, 고속 기준면 검사 구간 24개가 이전 판본과 일치한다. ERC, DRC, 미연결, 회로도–PCB 불일치는 모두 0건이다. [장거리 배선 검사 원본](data/a3-long-track-angle-review.json)

## 이전 전원 간선과 PCIe RX 수정

배선 중심선을 전수 검사했다. 수평·수직 또는 45° 대각선에서 좌표 차이가 2 µm를 넘는 선분은 1,369 → 1,335개다. 길이 5 mm 이상인 선분은 24 → 12개이며, SLOT_3V3는 19 → 9개다. 좌표 허용치는 KiCad의 반올림 오차와 의미 있는 경로 편차를 구별하기 위한 검사 기준이다. ERC·DRC·미연결·회로도 대조는 모두 0건이다. [정량 검사](data/a3-track-angle-review.json) · [배선 전후 확대](../review/a3-direct-monitor/a3-track-angle-comparison.png)

| 변경 | 검증 |
|---|---|
| In3 SLOT_3V3 | 1.00 mm 폭의 골드핑거 양전원 간선은 길게 비스듬했던 부분을 수평·수직과 45°로 다시 이었다. 두 접점과 기존 비아를 연결했고, 새 비아를 추가하지 않았다. |
| 나머지 전원·저속 신호 | VIN_PROTECTED, RAW_2V5, USB_AUX3V3, CORE_EN과 기타 제어선의 국부 구간을 정리했다. 전체 23개 경로에서 기존 46개 선분을 92개로 다시 그렸다. 수정 구간의 폭과 모든 기존 비아 좌표를 확인했다. |
| 전면 PCIe HOST_RX | 본선의 P/N을 함께 이동했다. 각 선폭 0.125 mm, 동박 간격 0.200 mm, 수정 구간의 P/N 길이 차 1 µm 미만이다. 두 선의 경로 길이는 각각 약 0.318 mm 증가했다. |
| 기준면 | PCIe·REFCLK·USB의 24개 검사 구간을 전후 대조했다. HOST_RX 중심선의 커넥터·비아 진입부 외 접지 단절은 0 mm다. RX_N의 인접 기준면 검사 폭 내 접지 없는 면적은 0.171 → 0.197 mm²다. 실제 채널 파형과 임피던스는 실물 검증 대상이다. |
| 제조 데이터 | 8층 동박과 모든 제조 레이어를 다시 출력했다. 드릴·슬롯 657개와 U1의 381개 구리 랜드·마스크가 CAD와 대조됐다. 독립 파서에서 동박 6장의 형상 변경을 확인했다. |

남은 1,335개에는 패드·비아 진입부, 고속 차동쌍, 전원 간선이 함께 들어 있다. 5 mm 이상 남은 경로는 USB_VBUS_DET, USB_EEDATA, USB_EECS, INPUT_OK, JTAG 신호 등이다. PCB의 모든 비정형 배선이 정리됐다는 판정은 아직 할 수 없다. ZIP의 `Evidence/track-angle-inventory.json`에 전수 목록의 층·넷·폭·좌표를 넣었다. [검토 ZIP](../review/a3-direct-monitor/A3-8L-ROUTED-REVIEW-ONLY.zip)

새 연결의 경로 선택은 KiCad의 H/V/45 방식을 따른다. 고속 차동쌍 검토에서는 길이, P/N 간격과 아래 기준면도 함께 본다. [KiCad PCB Editor](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html#track-corner-mode) · [TI High Speed Layout Guidelines](https://www.ti.com/lit/an/scaa082a/scaa082a.pdf#page=14)
