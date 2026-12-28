# A3 EMI·노이즈·환경 기하 검토

## P2E E.1e · 현재 검토판

[수정 전후 거버 12개 확대도](../review/a3-ntc-push-pull/A3-P2E-planes.svg) · [층간 정렬 시뮬레이션](../review/environment.html#reg-audit) · [비아 가공 여유](../review/environment.html#via-audit) · [77개 구간 대조 결과](data/a3-p2e-planes.json) · [열과 재기동](manufacturing/a3-p2e-cycle.md)

### 8층 배선과 기준면

E.1 회로와 부품 위치, 홀 651개의 지름, 골드핑거와 보드 외형을 유지했다. E.1c의 접지층별 주 영역과 그 위에 겹치던 국부 포어를 In1과 In6의 주 영역 2개로 통합했다. 다른 넷과의 영역 이격은 E.1d의 0.140 mm에서 0.136 mm로 바꿨다. 최소 채움 폭은 0.150 mm다. 드릴을 제외한 각 층의 연속 접지 동박은 1,024.751 mm²와 1,047.548 mm²다. In4의 IO_1V8 최소 채움 폭은 0.100 mm에서 0.110 mm로 늘렸다. 전역 배선·홀 간격 규칙은 유지했다.

- B.Cu REFCLK의 긴 평행부를 카드 키 홈에서 16.5 µm 더 떨어뜨렸다. 양쪽 끝의 대각선도 함께 조정했다. 폭 0.125 mm, 최소 간격 0.200 mm, 길이 P 21.116994 mm와 N 21.117000 mm다. 이 길이는 패키지와 수직 비아 전파 지연을 포함하지 않는다. D.2와 대조한 고속 신호의 배선·비아 188개 중 REFCLK 12개 선분만 달라졌다.
- U20에서 C140으로 향하는 CT_U20_1의 수평부를 U20 쪽으로 바꿔 ALL_RAILS_OK 비아 개구를 피했다. CT_U8_RESET, SENSE_TX_1V1, SENSE_CORE_1V1과 켈빈 감지선은 해당 구간만 다시 그렸다. U1 아래 AUX 2.5 V 수평부는 Y 100.000에서 99.980 mm로 옮겼다. 다른 볼과의 간격이 0.1042 mm까지 좁아지는 SerDes 2.5 V 앞면 이동안은 제외했다. 감지점과 넷타이 7개는 유지했다.
- [거버 판독 코드](../scripts/check_p2e_planes.py)는 각 층의 동박을 합치고 도금·비도금 홀을 뺀 뒤 가장 큰 연속 영역에 모든 GND 비아의 링이 닿는지 확인한다. 배선 선분마다 아퍼처 폭을 적용하고 끝단을 합친다. 해당 신호 비아 반경 0.55 mm를 제외하고 PCIe와 REFCLK은 Y 118.05 mm 이후의 접점도 제외한다. 인출부와 같은 층의 신호·접지 간격은 별도 검토한다.

D.2 대비 중심선 공백이 사라진 7개 구간을 아래에 정리했다. E.1c에서는 이들의 중심선이 모두 기준면 안에 들어왔으나, 배선 폭 전체를 반영하면 77개 중 27개에 공백이 남았다. E.1e에서 명목 선폭이 기준면을 벗어난 면적은 모두 0 mm²다. 앞면 AUX 배선의 폭은 구간별로 0.1016 mm와 0.125 mm를 각각 적용했다.

| 배선 | 신호 / 기준면 | D.2 중심선 공백 mm | E.1e 중심선 공백 mm | E.1e 가장자리 여유 µm |
|---|---|---:|---:|---:|
| AUX_CT | F / In1 | 0.3135 | 0 | 11.0 |
| THERM_COLD_REF | F / In1 | 0.1784 | 0 | 177.5 |
| THERM_HOT_REF | B / In6 | 0.4397 | 0 | 96.03 |
| KELVIN_AUX_2V5 | F / In1 | 1.3225 | 0 | 10.2 |
| KELVIN_RX_1V1 | F / In1 | 0.4626 | 0 | 9.5 |
| KELVIN_TX_1V1 | F / In1 | 0.4626 | 0 | 53.75 |
| KELVIN_SERDES_1V1 | F / In1 | 0.8985 | 0 | 11.0 |

### 인출부 제외와 층간 정렬 여유

77개 구간을 다음과 같이 나눴다. [거버 판독 자료](data/a3-p2e-planes.json)의 registration에서 각 위치와 경계에 닿는 데 필요한 X, Y 이동량을 확인할 수 있다. 드릴을 뺀 접지면을 평행 이동하고 배선과 제외 영역을 고정했다. 각 구간별 최악 방향을 쓰므로 동시 발생 수와 실제 불량률은 이 표로 구할 수 없다. 드릴의 독립 오차, 회전과 식각 변화도 포함하지 않았다.

- 6개는 제외 영역 밖에 중심선이 없다. FB_U4, HOST_RX_P, KELVIN_TX_1V1, PG_AUX, SENSE_SERDES_1V1의 B.Cu와 THERM_NTC의 F.Cu다. 이 구간은 비아와 패드 인출부를 직접 확인한다.
- 71개 중 2개는 In4에서 In6로의 비인접 투영이다. 인접층 69개 중 HOST_RX_P, HOST_TX_N/P, REFCLK_N/P의 F.Cu는 Y 118.05 mm의 접점 경계에 닿아 여유가 0이다. 중심선이 경계 밖으로 나간 길이는 0 mm다.
- 나머지 64개는 인접층 내부 구간이다. 중심선 여유가 가장 작은 곳은 AUX와 SerDes 2.5 V의 앞면으로 각각 61 µm다. 앞면 KELVIN_IO_1V8의 (113.4515, 102.7527) mm와 KELVIN_RX_1V1의 (118.6473, 103.1485) mm에서 배선 가장자리 여유가 9.5 µm로 가장 작다. B.Cu REFCLK_N은 11.714 µm, FPGA_TX_P/N은 각각 약 28.82 µm다.

| 상대 이동 반경 가정 | 0 µm | 10 µm | 25 µm | 50 µm | 75 µm |
|---|---:|---:|---:|---:|---:|
| E.1e 중심선에 닿을 수 있는 구간 | 0 | 0 | 0 | 0 | 7 |
| E.1e 가장자리에 닿을 수 있는 구간 | 0 | 2 | 9 | 19 | 26 |
| E.1d 가장자리에 닿을 수 있는 구간 | 0 | 1 | 11 | 21 | 26 |

가장 작은 여유는 7 µm에서 9.5 µm로 늘었다. 다만 10 µm에서 경계에 닿을 수 있는 구간은 한 곳 늘었다. 두 감지선의 전압과 비교기 출력은 기동 및 부하 변화 중에 함께 측정한다.

### 비아 가공과 잔여 링

E.1d와 E.1e의 KiCad 보드에서 비아 645개의 좌표, 홀과 최소 랜드 지름을 대조했다. 공구 확대를 가정해도 접속부에 동박이 남도록 다음과 같이 변경했다.

- 0.15 mm 홀 162개는 최소 랜드 지름을 0.395 mm, 0.20 mm 홀 279개는 0.445 mm로 키웠다. 나머지 204개는 그대로다. 홀 지름을 줄이는 안은 채택하지 않았다.
- 랜드만 키운 곳은 334개다. 107개는 간격 제약으로 계산한 후보를 검토한 뒤 [개별 좌표](../scripts/p2e_via_positions.csv)로 고정했다. 가장 많이 옮긴 IO_OK의 이동량은 15.52 µm다. X 107.780, Y 112.350에서 X 107.795, Y 112.346 mm로 이동했다. 충전·평탄화·동도금 검토 대상은 186개이며 이 중 27개를 옮겼다.
- 16개 넷의 49개 선분에서 폭을 유지하고 꺾이는 위치를 지정했다. 고속 신호 선분 169개와 비아 19개, 풋프린트 341개와 패드 1,470개의 위치는 그대로다. D.2와 비교하는 위 REFCLK 변경은 E.1d까지의 변경이다.
- [가공 검사](../scripts/check_p2e_drill.py)에서 실제 8층 거버의 5,160개 비아 랜드를 드릴과 대조했다. [비아별 기록](data/a3-p2e-drill.json)과 ZIP의 `Checks/RAMP-vias.csv`에서 설계 좌표와 드릴 좌표를 구분한다. `Checks/Lands.json`에는 변경한 비아의 층별 지름이 있다.

[PCBWay 고사양 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html)의 잔여 링 3 mil은 76.2 µm다. 잔여 링은 (최소 랜드 지름 − 설계 홀 지름 − 공구 지름 증가량) / 2에서 CAD와 드릴 파일의 중심 차이와 추가 반경 손실을 뺀 값이다. 추가 반경 손실은 아래 세 경우 모두 20 µm로 가정했다. 공구 지름, 손실 수치는 제조사 보증값이 아니다.

| 공구 지름 증가 | E.1d 최소 링 | E.1e 최소 링 | 3 mil 미달 E.1d → E.1e | 공구와 타 넷 동박 | 공구 사이 |
|---|---:|---:|---:|---:|---:|
| 32 µm | 80.825 µm | 85.825 µm | 0 → 0 | 233.90 µm | 300.14 µm |
| 40 µm | 76.825 µm | 81.825 µm | 0 → 0 | 229.90 µm | 292.14 µm |
| 50 µm | 71.825 µm | 76.825 µm | 441 → 0 | 224.90 µm | 282.14 µm |

뒤 두 열에는 공구 지름 증가만 반영했다. 각 접지층에서 타 넷 비아 477개를 PTH와 대응시켰다. 공칭 홀과 연속 GND 사이는 In1과 In6 모두 최소 0.250475 mm다. 위치는 X 127.050, Y 77.050 mm의 USB_CC2다. 랜드와 GND 사이는 최소 0.127979 mm다.

**발주 전 확인할 공차**

1. 가장 작은 링은 GND 비아 X 119.598477, Y 79.486522 mm에 있다. 지름 +50 µm에서 남는 여유는 0.625 µm에 불과하다. 추가 반경 손실 25 µm라면 +40 µm에서는 전부 3 mil 이상이지만 +50 µm에서는 645개 모두 미달한다. 드릴 중심 오차, 도금과 식각을 반영한 잔여 링과 단면 확인이 필요하다.
2. [PCBWay의 0.45 mm 이하 비아 간격 표](https://www.pcbway.com/capabilities.html)에서 11 mil을 279.4 µm로 환산했다. 공구끼리의 거리에도 이 기준을 적용해 207,690쌍을 비교했다. 지름 +50 µm라면 E.1d의 CORE_1V1 두 홀은 276.83 µm였다. E.1e는 드릴 좌표 (105.194, 78.980)와 (105.706, 78.835) mm의 GND 두 홀이 282.14 µm로 가장 가깝다. 두 홀의 상대 오차가 간격을 2.74 µm 이상 줄이면 기준에 못 미친다. 제조사에 공구 보정 전후 중 어느 치수를 적용하는지 확인한다.
3. 아래는 각 비아 쌍에서 두 중심 사이의 거리가 줄어드는 경우다. 두 드릴의 상대 변화량을 한 번만 뺀다. 잔여 링의 추가 반경 손실과 별개로 비교한다. 각 쌍별 최악 방향이 달라 동시에 발생할 불량 개수로 해석할 수 없다. [비아 지도](../review/environment.html#via-audit)에서 기준에 못 미치는 쌍을 선택하면 두 위치가 함께 표시된다.

| 지름 증가 / 두 중심 사이 거리 감소 | 0 µm | 5 µm | 10 µm | 15 µm | 20 µm | 25 µm | 50 µm |
|---|---:|---:|---:|---:|---:|---:|---:|
| +32 µm에서 11 mil 미만인 쌍 | 0 | 0 | 0 | 0 | 0 | 2 | 12 |
| +40 µm | 0 | 0 | 0 | 2 | 2 | 5 | 12 |
| +50 µm | 0 | 2 | 2 | 5 | 7 | 11 | 34 |

지름 +50 µm에서 두 중심 사이가 5 µm 좁아지면 GND 쌍은 277.14 µm, CORE_1V1 쌍은 277.52 µm다. CORE_1V1 드릴 좌표는 (118.667, 82.154)와 (118.964, 82.596) mm다. 두 경우 모두 같은 넷이지만 홀 사이 절연재와 도금 품질을 확인해야 한다.

기준면 여유는 층간 투영 거리다. 실제 임피던스와 귀환 전류, 노이즈, 단락 위험은 별도 검증한다.

### 남은 확인 순서

주요 전환부의 실물 단면과 임피던스를 확인하고 REFCLK 파형, PCIe·USB 신호 품질과 전도·방사 노이즈를 측정한다. PCIe 접점 경계 5곳과 BGA 비아 인출부를 먼저 확인한다.

1. 열 차단과 복귀 전후에 감지 저항의 입력과 실제 커패시터 양단, 비교기 출력과 TP1을 동시 기록한다. 감지 대상 전압이 허용 범위 안에 있는 동안 리셋이 흔들리면 열 출력과 감지 경로를 분리해 본다. KELVIN_IO_1V8과 KELVIN_RX_1V1을 먼저 본다.
2. SW_U5와 PG_AUX의 최소 0.200 mm는 U5의 5번과 2번 패드 사이다. 공칭 패키지 외곽을 제외한 두 동박의 최단 거리는 1.500 mm다. R14.2와 TP39에서 가성 허가가 발생하는지 검사한다. C172와 C173에 일반 프로브를 직접 대면 시간 상수가 바뀐다.
3. 분리된 USB 시험에서 U32의 VOS 인출과 스위칭 동박 간격은 0.275 mm다. 내부 검토 기준 0.30 mm에 걸리므로 부하 변동 시 출력 커패시터와 VOS를 함께 본다. [TPS62162 배치 지침](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=26)에 따른 노이즈 점검이다. USB-C는 슬롯에서 카드를 분리한 뒤 사용한다.

## A3 NTC 초도판 · 이전 설계 기록

초도 견적 ZIP에 들어 있는 8층 PCB에서 기준면 검사 창 **61곳**과 스위칭 동박–민감 신호 이격 **113곳**을 다시 계산했다. 이 절의 수치는 이전 초도 견적판 기준이다. 전압 감시선 SENSE_SERDES_2V5의 In5 인접 GND 중심선 공백은 **2.052 mm**다. In4에서 In6을 향한 **6.022 mm** 공백은 중간에 다른 동박층이 있는 투영값이다. U32 VOS의 패키지 외곽 인출은 스위칭 동박에 **0.275 mm**까지 접근한다. 시제품에서 전원 스텝과 외부 USB 공급 변화 시 이 부근의 감지 파형을 실측한다. [초도판 열 기록](../review/environment.html#a3-ntc-thermal) · [기하 원본](emi-noise-layout.json) · [NTC 초도 열 시험](manufacturing/a3-ntc-thermal-first-article.md)

[PCIe와 접지 수정](manufacturing/a3-ntc-returns.md) 후 같은 층 접지 그룹은 In1과 In6이 각각 하나다. 신호 비아와 접점 구간을 제외한 데이터·클럭 중심선은 기준면 위에 있다. 다만 F.Cu의 FPGA_TX_P 주변 접지 비율이 88.24%에서 88.04%로 줄었다. 신호 전환부와 보드 가장자리는 임피던스·리턴 경로의 실측 대상이다. 전압 감지선에는 인접 접지면 공백이 10곳 남아 있다. [USB 전원 변경 전후 61개 비교 창](data/a3-ntc-usb-feed.json)에서 공백 증가 없이 [C25 경로를 넓혔다](manufacturing/a3-ntc-usb-feed.md). · [고속선·접지 거버 비교](../review/a3-ntc-push-pull/A3-NTC-pcie-returns.png)

J3에서 D4로 이어지는 여섯 경로를 확인했다. CC1은 비아 두 개와 In5를 거쳐 J3.A5에서 D4.4에 닿으며 수평 동박 길이는 4.962 mm다. CC2와 USB 데이터 네 핀의 보호 경로는 각각 비아 한 개를 지난다. CC1은 PCB 동박 접촉 검사에서도 J3.A5·D4.4·D4.7·U12.1까지 연결됐다. 다층 경로의 면적·길이는 실물 ESD 응답과 함께 검토한다. [좌표와 층별 경로](emi-noise-layout.json)

## U32 입력 루프와 접지 인출 작업 기록

외부 USB 전원 벅 U32와 C132 사이의 5 V 입력선을 재배치하고, C132.2에서 U32.1로 돌아가는 접지 폭을 **0.30 → 0.42 mm**로 넓혔다. 패드 중심과 배선 중심선으로 둘러싼 입력 루프 투영 면적은 **2.585 → 2.105 mm²**다. C132·C133·C138의 접지 비아 네 곳에는 기존 비아 위치에서 수직으로 접근하며, 0.50 mm 선폭을 유지한다. PCB의 SW 영역과 VOS 경로는 기존 기하와 일치한다. [동일 배율 Gerber 전후 비교](../review/a3-direct-monitor/a3-u32-return-comparison.png) · [TI TPS62162 §11.1](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=26)

변경한 동박과 다른 넷 사이 최단 거리는 **0.140 mm**, 다른 넷의 홀과는 **0.291 mm**다. 독립 Gerber 판독에서 B.Cu의 국부 스트로크만 변경됐다. 홀·슬롯 656개, IPC-D-356 레코드 1,950개, 60개 기준면 검사 창, 381개 FPGA 볼 및 273개 조립 STEP 배치를 대조했다. 전체 비정형 선분은 415개에서 411개로 줄었다. 입력 루프의 실제 리플·링잉과 복사 노이즈는 외부 USB-C 시험에서 확인한다. [수치와 검증 범위](data/a3-u32-input-loop.json) · [외부 USB 시험](manufacturing/a3-usb-first-article.md)

In5.Cu의 CORE 1.1 V 인입을 구리 포어로 다시 그린 뒤 기준면 창 60곳과 동일층 GND 검사 창 한 곳을 대조했다. In1.Cu·In6.Cu의 저장된 접지 동박, 검사 창 수치와 스위칭 노드–민감 배선 최단 거리가 직전 판과 일치했다. [In5.Cu 전후 확대 및 검사](a3-track-angle-review.md#in5cu-core-11-v-인입-정리)

현행 저상형 A3는 R1·C4 근처의 REFCLK 차동 트랙 간격을 0.156 mm에서 0.200 mm로 넓혔다. In1.Cu와 In6.Cu의 저장된 동박, 16개 고속 신호 비아와 접지 귀환, 24개 기준면 검사창을 다시 대조했다. [수정 위치·검증 수치](a3-pcie-signal-review.md) · [현행 환경 시각화](../review/environment.html)

현행 저상형 A3에서 PCIe·REFCLK·USB 2.0 기준면 창 24곳을 대조했다. U44와 C169을 추가한 뒤 창 안의 동박 공백과 중심선 검사는 직전 시험판과 일치했다. 아래 U40과 U32 변경 수치는 TPS2553 기준판의 작업 기록이다. [현행 배선과 열 보호](data/a3-tmp303c-tps3898.json) · [U40 수정 당시 검사](data/a3-u40-sc70-review.json)

앞선 U31 변경에서 PCIe·REFCLK·USB 2.0 기준면 창 24곳이 직전 판과 동일했다. [U31 실측 대상과 동박 검토](data/a3-u31-wson-review.json)

앞선 U14 이설 후 PCIe·REFCLK·USB 2.0 기준면 창 24곳을 다시 계산했다. 21곳은 동일하며 나머지 3곳의 HOST_TX 창에서는 중심선 기준면 공백이 추가되지 않았다. 변화가 가장 큰 창의 인접 구리 커버리지는 92.47%에서 95.63%로 늘었다. 전원·신호 인출을 바꾼 뒤 USB_FT3V3의 20개 랜드와 GND의 340개 랜드가 각각 연결되는 것을 확인했다. [환경 검토 화면](../review/environment.html) · [측정 원자료](emi-noise-layout.json) · [U14 변경 내역](data/a3-u14-top-review.json)

In3 전원 배선 수정 뒤 `CORE_1V1` 포어를 다시 채웠다. PCIe·REFCLK·USB 2.0의 기준면 창 24곳과 U32 스위칭 배선 기하는 직전 판본과 일치한다. 전원 순시 여유와 X61 내부 온도는 시제품에서 측정한다. [배선·전원 모델 비교](data/a3-feed-corridor-review.json)

1.1 V 필터는 최신 PCB에서 동박 저항을 재추출해 부하 스텝 여유와 2.2 MHz 노이즈 전달을 함께 비교했다. FB4·FB5의 60 Ω 초도 시험안은 T7·T10의 강하가 작지만 RX·TX의 스위칭 성분 감쇠가 감소한다. 기본 조립과 시험 조립을 비교하는 계측 방법을 기록했다. [현행 PDN과 비드 비교](a3-current-pdn.md)

## U32 스위칭 노드와 VOS 배선 수정 이력

TI는 노이즈 결합을 줄이도록 TPS62162의 VOS를 짧게 연결하고 스위칭 노드와 인덕터에서 이격할 것을 권한다. B.Cu에서 U32.7–L4.1의 폭 0.30 mm 스위칭 배선과 U32.6–C138.1의 폭 0.15 mm 출력 감지선을 수평·수직·45°로 다시 그렸다. 감지점은 C138 출력 랜드다. 두 경로는 B.Cu 안에서 연결된다. [TPS62162 §11.1](https://www.ti.com/lit/ds/symlink/tps62162.pdf#page=26) · [동박 전후](../review/a3-direct-monitor/a3-u32-switch-sense-comparison.png)

| 기하 측정 | 직전 | 현재 |
|---|---:|---:|
| SW 트랙 길이 | 4.625 mm | 3.999 mm |
| SW 패드와 트랙의 동박 면적 | 2.065 mm² | 1.882 mm² |
| U32.6–C138.1 VOS 길이 | 7.017 mm | 6.609 mm |
| 전체 SW–VOS 최단 이격 | 0.275 mm | 0.275 mm |
| VOS 패드 출구를 벗어난 뒤 SW 동박까지 최단 이격 | 0.314 mm | 0.354 mm |
| 입력 커뮤테이션 루프의 외부 패드 중심 면적 | 2.306 mm² | 2.306 mm² |

패드 출구 제외 창은 (101.58, 78.95)–(102.19, 79.425) mm로 고정했다. VOS 구리에서만 이 창을 제외한 뒤 전체 SW 구리까지의 최근접 거리를 측정했다. 전체 최소값 0.275 mm는 환경 검토에 표시한다. 출력 리플과 방사 세기는 시제품에서 측정한다. ERC·DRC·미연결·회로도 대조는 0건이며 독립 Gerber 재확인에서 B.Cu 변경과 드릴·슬롯 657개를 대조했다. PCIe·REFCLK·USB 2.0 기준면 창 24개는 직전과 일치했다. [측정 좌표와 검증 원본](data/a3-u32-switch-sense-review.json)

## 일반 배선 전 98f0 검토 이력

원본 배치 `8ec413ad…`에서 생성한 `98f0b792cfdd9ac4288b45de6d91640460277359e17b33151f512d5133f541f0` 후보는 **808 track / 296 via / 미연결 338건**이다. U1 전원·GND 핀은 모두 같은 net의 비아까지 인출했고, 아래 상세 기준본에 더해 U8 리셋 CT와 U42 온도 센서의 로컬 전원·바이패스 배선을 연결했다. Native 검사에는 본선 연결을 기다리는 비아 경고 50개만 있으며 구리 간격·단락·sliver 오류는 없다. 전체 전원망과 일반 신호 배선은 아직 미완료다.

U8.4–C152.1은 B.Cu 0.125mm, 1.784924mm, 비아 없이 연결했다. U42의 VS–C151.1은 B.Cu 1.05mm이며 HYSTSET/TRIPSET 핀을 같은 전원에 묶었다. 센서 전원 인출 비아와 본선 사이 연결은 남아 있다. 짧은 CT 선의 기생 용량과 센서의 고주파 전류 루프는 아직 추출·실측하지 않았다. 이 후보에 track이 없는 민감 net은 Kelvin 8개와 SLOT_PRIORITY_SENSE의 9개다.

## 상세 비교 기준본과 변경 이력

검토일 2026-09-05. 아래 상세 측정 수치는 보관한 [25da 기준 JSON](data/emi-noise-layout-25da.json)의 **고속·USB·고정 전원·로컬 감시선·접지 지원 배선을 통합한 일반 배선 전 후보**를 읽은 결과다. U32 SW 개선과 USB/크리스털 GND 보완은 이 기준본에 함께 반영되어 있다. 최신 수치와 혼동하지 않도록 원본 SHA를 아래에 유지한다. 이 문서는 최종 PCB의 EMC·열 적합성을 선언하지 않는다.

| 검토 대상 | 식별값 |
|---|---|
| 검사 후보 | `build/card-routing/prerouted.kicad_pcb` |
| 후보 SHA-256 | `25da465e06367348a1f3dfb424dd1acbc71f9a46e3c693a10015145a836c36f1` |
| 생성에 사용한 source PCB SHA-256 | `8ec413adcd1a2238f2f830ecb2f4c0da6b9566ba4e9c3749aed8a7811e181d04` |
| 후보 구성 | 307 footprint: 부품·기능 패턴 299개와 구리 net-tie 8개, track 796개, via 287개, 6층 |
| 동일 후보의 배선 보고서 | `build/card-routing/prerouted-report.json`, 미연결 351건 |

**위 SHA와 통계는 특정 검토 snapshot의 값이다.** 같은 경로의 후보를 전원 우선 배선 등으로 재생성하더라도 이 수치가 새 후보에 자동 적용되지는 않는다. 이후 후보는 입력 SHA, zone fill, native DRC 및 연결 검사를 맞추어 다시 감사해야 한다.

[audit_card_environment.py](../scripts/audit_card_environment.py)는 실제 pad 구리 외형, track 폭, 비아, 저장된 GND zone fill을 사용한다. 보드나 zone을 저장·재채움하지 않고 입력 SHA가 검사 중 바뀌면 중단한다. 전류 파형·장 분포·실제 리플·방사 세기·온도를 계산하지 않는다. 입력 경로를 바꾸어 최종 보드에서도 재실행할 수 있다.

## 원자료와 적용 기준

- [TI TPS62825A §8.4.1 / Fig8-49](https://www.ti.com/lit/ds/symlink/tps62825a.pdf): 입력·출력 커패시터와 인덕터를 IC 가까이 놓고 전력 배선은 직접적이고 넓게 연결한다. FB는 SW에서 떨어뜨리고 출력 커패시터에서 감지한다.
- [TI TPS62162 §11.1 / Fig42](https://www.ti.com/lit/ds/symlink/tps62162.pdf): 큰 di/dt가 흐르는 루프 면적과 귀환 경로를 작게 하고, VOS는 인덕터 같은 노이즈 원에서 떨어뜨린다. AGND/PGND는 IC의 납땜된 exposed pad에서 연결한다.
- [FTDI AN146](https://www.ftdichip.com/Documents/AppNotes/AN_146_USB_Hardware_Design_Guidelines_for_FTDI_ICs.pdf): USB DP/DM의 제어 임피던스와 일관된 USB 신호 GND 기준면을 유지한다. [FT232H §6.3 / Fig6.4](https://ftdichip.com/wp-content/uploads/2024/09/DS_FT232H.pdf)의 크리스털·부하 커패시터 회로와 실제 배선을 함께 검토한다.
- [TI TPD4E05U06 §7.4.1](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf): TVS는 커넥터 가까이에 놓고 커넥터 쪽 ESD 에너지가 보호 대상 배선으로 결합하지 않도록 경로를 검토한다. 부품의 IEC 내성 표를 조립 PCB의 시험 결과로 사용하지 않는다.
- [Lattice High-Speed PCB Design Considerations](https://media.latticesemi.com/-/media/LatticeSemi/Documents/ApplicationNotes/EH/High-SpeedPCBDesignConsiderations.ashx?la=en): SERDES의 기준면·전송선 구조·층 전환 귀환 경로를 함께 유지한다. 이 일반 배치 지침은 ECP5의 실제 eye/jitter 측정이나 채널 시뮬레이션을 대신하지 않는다.

이 자료에서 임의의 SW–FB 최소거리, 전류 루프 최대면적, GND 노출 비율을 가져온 것으로 표시하지 않는다. 아래 수치는 개선 전후 비교와 시험 위치 선정을 위한 측정값이다.

## 스위칭 노드와 전원 루프

SW 면적은 해당 net의 **pad+track 실제 구리 합집합**이다. 서로 겹친 면적을 중복 합산하지 않는다. 입력 루프 면적은 IC VIN→Cin의 배선, Cin GND→IC GND 배선과 두 소자 내부를 잇는 직선 가정으로 닫은 외부 pad-center 영역이다. 실리콘 내부 스위치·커패시터 내부 전극·3차원 plane 전류 확산은 포함하지 않으므로 실제 자속 루프 면적 또는 인덕턴스로 해석하면 안 된다. SW→인덕터 노드를 이 입력 커뮤테이션 루프와 혼동하지 않는다.

| IC / 출력 | SW 구리면적 mm² | SW track 길이 mm | 외부 입력 루프 영역 mm² | Cin VIN / GND 경로 mm |
| --- | ---: | ---: | ---: | ---: |
| U4 / IO | 1.927389 | 3.275000 | 2.268750 | 1.685131 / 1.685131 |
| U3 / CORE | 1.927389 | 3.275000 | 2.268750 | 1.685131 / 1.685131 |
| U5 / AUX 원전원 | 1.927389 | 3.275000 | 2.268750 | 1.685131 / 1.685131 |
| U32 / USB 3.3V, 현재 검토본 | 2.064759 | 4.625000 | 2.306250 | 2.129163 / 1.782456 |

이 네 SW net에는 비아가 없다. TPS62825 세 개의 SW–FB 전체 구리 최소거리는0.307097mm이며 최근접 부분은 IC 본체 안의 단자 탈출부다. IC의1.5×1.5mm 본체 영역을 양쪽 구리에서 제외하면1.454519mm다. Cout→상단 divider의 독립 Kelvin 경로는 각각3.455333mm이고 SW 구리와2.200000mm 떨어져 있다. 별도의 [전원 배치 검토](card-power-layout.md)와 Kelvin 분기 검사를 유지한다.

U32의 **과거 수정 전 후보** `3a080a29229cf91a9c715fdbf86f268bed43222578a52b4835a7225dea2e40e6`에서는 7.410000mm VOS 선과 SW/L4 접근 대각선 사이 간격이 **0.127725mm**였다. 최근접 좌표는 SW `(101.199403,80.326003)`, VOS `(101.262500,80.214952)`이며 IC 본체 밖이었다. DRC 최소 간격 충족과 별개로 TI의 VOS 격리 지침에 따라 개선했다.

별도 수정 후보 `build/card-power/candidate.kicad_pcb`, SHA `6e36e7949536f8be1b7f7f0bf26b9fd17ee32557e906795e02ee152cbc872d22`에서 SW를 x100.70mm로 내리고 L4 pad1 높이에서 수평으로 접속했다. VOS 자체는 변경하지 않았다. 이 수정은 당시 25da 검토본에 통합됐다.

| U32 비교 | 과거 수정 전 | 현재 검토본 |
| --- | ---: | ---: |
| SW–VOS 최소 간격 mm | 0.127725 | 0.275000 |
| SW track 길이 mm | 3.865158 | 4.625000 |
| SW 구리면적 mm² | 1.914687 | 2.064759 |
| VOS 길이 mm | 7.410000 | 7.410000 |

간격은 약 2.15배 늘지만 SW 길이는 19.7%, 구리면적은 7.84% 늘어난다. 현재 최근접 부분은 IC 핀 탈출 경계다. JSON의 `VOS_near_switching_inductor` finding은 **0.3mm라는 프로젝트 검토 trigger** 때문에 남아 있으며, TI의 합격 한계나 미통합 수정이라는 뜻이 아니다. 핀 간격과 보드 위 긴 경로를 구분하여 검토한다. 실제 EMI·리플 개선량은 이 기하로 계산하지 않는다.

현재 U32 VOS는 C138.1에서 감지하고 길이는 7.410000mm다. Regulator 귀환용 네 경로는 통합 뒤 `kelvin_after_support`에서 지정 출력 커패시터 밖의 전력 구리 중첩 0으로 확인했다. 이 **regulator 귀환 네 경로**와 아래의 **부하 감시용 KELVIN_* 여덟 net**은 서로 다른 경로다.

## 클록·USB·FB·SENSE와 기준면

저장된 In1.Cu와 In4.Cu의 GND fill은 각각 **연결 영역 1개, 면적 1195.539095mm², hole 89개**다. 검사된 PCIe 데이터·REFCLK·USB·크리스털·FB 및 로컬 SENSE/CT centerline은 명시한 via/카드 edge launch를 제외한 구간에서 GND 기준면 공극 길이가 0이다. 이는 저장된 구리의 존재를 확인한 결과이며, 국부 목 폭·귀환 인덕턴스·GND 전압 차이·완전한 차폐를 보장하지 않는다.

추가로 trace 구리 폭 양쪽에 인접 유전체 두께의3배를 더한 공간창을 조사했다. 외층 유전체는 입력 PCB의 실제 stackup에서0.0994mm로 읽었다. 이 **3h 창은 프로젝트 비교용 공간창**이며 EMI 시험의 합격 기준이 아니다. signal via 주변0.55mm 및 Mini Card edge의 y≥118.05mm를 명시적으로 분리하고, 제외 전 공극도 JSON에 남긴다. 반대 극성 via나 다른 net의 antipad가 이 공간창 일부를 차지할 수 있다.

예를 들어 REFCLK_N의 B면 창은88.509%, USB_DP_PORT의 F면 창은76.772%가 GND fill 위에 있으며, 두 경우 centerline 공극은 명시한 launch 밖에서0이다. 이를 단순히 “88% 통과” 또는 “76% 실패”로 판정하지 않는다. JSON에 공극 polygon 좌표를 기록하므로 최종 배선 이후 void 위치와 주변 귀환 비아를 재검토할 수 있다.

크리스털 net과 USB2 구리의 최소 동층 간격은 **0.640mm**, USB_XO–USB_DM_PORT의 B면이며 최근접 좌표는 `(113.49,80.175)`–`(114.13,80.175)`다. 크리스털 XI/XO의 현재 배선 공간창은 GND fill100% 위에 있다. 긴 평행 구간의 결합량, 발진 여유 및 클록 jitter는 이 간격만으로 계산하지 않는다.

| 경로 | 이 검토본의 실제 상태 | 남은 검증 |
|---|---|---|
| U20/U21의 SENSE 8개 | Rtop.2–Rbottom.1–IC 입력 세 pad 모두 연결. B.Cu 0.125mm, via 0, 최대 총길이 4.678097mm | 최종 배선 후 연속성·기준면·SW 및 공격 신호 결합 재검사 |
| U20/U21의 CT 8개 | C140–C147과 해당 CT 핀 연결. 같은 폭·층, via 0, 최대 2.451346mm | 누설·기생·실제 충전 지연; CT_U21_4의 C147=12nF 포함 |
| 부하 KELVIN_* 8개 | NT1–NT8 부하 land 접촉 및 net membership 확인. **NT.pad2→Rtop.pad1 track은 아직 없음** | 여덟 장거리 경로의 실제 연결·독립성·SW 격리·GND 오차 |
| SLOT_PRIORITY_SENSE | U33.4, R134.2, R135.1 세 pad 존재. **track/via 0개, 각 pad의 연결 track 0개** | 슬롯 우선순위 분압의 실제 연결과 로컬 노이즈 검증 |
| CT_U8_RESET | U8.4와 C152.1 두 pad 존재. **track/via 0개, 각 pad의 연결 track 0개** | 짧은 CT 배선, 총 기생 용량 및 reset 지연 검증 |

로컬 SENSE+CT는 16개 net·60개 segment이며 지원 fanout 뒤 `local_sense_after_support`에서 native 연결 그래프로 전부 확인했다. 같은 snapshot을 읽어 SLOT_PRIORITY_SENSE와 CT_U8_RESET의 미배선을 별도로 확인했다. **로컬 16개가 연결됐다는 사실을 전체 감시·열 차단·reset 배선 완료로 확대하지 않는다.** JSON의 미배선 민감 net 10개는 KELVIN 8개와 위 두 net이다. [부하 감지와 로컬 배선](card-monitor-kelvin.md)

로컬 SENSE/CT의 3h 창은 모두 GND fill 100% 위에 있다. 같은 B면의 USB_BUCK_SW 간 최소 구리 간격은 CT가 13.703693mm, SENSE가 16.003900mm다. F면 buck와의 층간 결합이나 최종 일반 배선의 공격 신호까지 이 수치가 설명하는 것은 아니다. 고임피던스 분압·CT 주변 오염과 probe 부하도 별도로 관리한다.

전압 예산은 [8개 rail 강하 검토](card-rail-drop-budget.md)에 따라 분리한다. CORE 4.541mV는 **N9 감시점의 복귀 여유**이며 모든 CORE 볼의 동작 강하 한도가 아니다. 각 볼의 정상 동작 여유 68.806mV와 다른 볼까지 느린 저하 검출을 보장하는 공간적 차이 8.603mV를 별도로 확인한다. 공급·GND 전류 분포와 실제 ripple이 미검증인 상태에서 어느 숫자도 보드 전체의 합격으로 사용하지 않는다.

## 외부 USB ESD와 크리스털 접지 보완

DP/DM 네 개 커넥터 접점에서 D4의 실제 보호 핀까지 각 경로는 pad-center 기준 **2.759975mm 평면 구리 + 1.0mm 명목 관통비아**다. TI가 허용하는 선택적 NC pad의 straight-through 배선을 포함하며 TVS 내부 길이·클램프 동특성은 제외한다. CC1/CC2 커넥터→TVS 경로는 이 단계에서 완성되지 않아 JSON 값이null이다.

다음 세 점은 **과거 수정 전 후보**에서 출발 GND track 자체가 없었고 당시 지원 배선 보고서의 `failed` 목록과도 일치했다. 따라서 “근처 GND via가 보인다”는 이유로 연결됐다고 판단하지 않았다. 이후 접지 보완을 통합했으며, 아래는 이 개선의 위치와 목적이다.

| 우선 검토점 | PCB 좌표 mm | 보완 목적 |
| --- | --- | --- |
| D4 pad3 GND | 114.25,78.935 | TVS의 짧은 GND 귀환을 실제 연결된 GND plane via까지 구성 |
| D4 pad8 GND | 114.25,78.165 | 커넥터 쪽 TVS 귀환을 단순 유클리드 근접이 아닌 copper path로 확인 |
| C108 pad2 GND | 113.18,81.03 | XO 부하 커패시터의 국부 귀환을 완성하고 USB/크리스털 고정 구리 간격 유지 |

과거 접지 보완 후보 `build/card-fanout/ground-repair.kicad_pcb`의 SHA256은 `d268967e116a051d89aa62baff990fd3c4751504bc6cdf9d2abbd346719c3e56`이며 당시 track 649개·via 246개였다. 이 이력은 `build/card-environment-ground-repair.json`에 남겼다. **현재 기본 JSON에서도 통합된 세 경로의 실제 구리 graph와 via ring의 저장된 In4.Cu GND fill 접촉을 확인했다.** 세 GND 미연결 finding은 남아 있지 않다.

| 보완점 | GND via 좌표 mm | 실제 B.Cu 경로 mm | 폭 mm |
| --- | --- | ---: | ---: |
| D4 pad3 | 114.25,78.55 | 0.385000 | 0.15 |
| D4 pad8 | 114.25,78.55 | 0.385000 | 0.15 |
| C108 pad2 | 113.8,79.61 | 1.676812 | 0.15 |

D4의 공용 via는 패키지 아래 두 GND land 사이에 놓인 지름0.4mm / drill0.2mm 관통비아다. 두 land 사이 간격0.22mm에 대해 구멍 가장자리 여유가 작으므로 **수지 충진·구리 캡 도금 공정**에 포함한다. 단순 tenting으로 대체하지 않는다. C108의 via는 내부 다른 net 구리를 피하기 위해 pad 밖에 놓았고, `(113.18,81.03)`→`(113.8,80.41)`→`(113.8,79.61)` 경로를 사용한다. 현재 통합 검토본에서도 검사한 민감 신호의 launch 제외 인접 GND 중심선 공극은 0mm다.

과거의 접지 보완 전용 후보에는 종전 U32 SW가 남아 있었지만, **이 문서의 현재 검토본에는 U32 개선과 세 GND 보완이 함께 들어 있다.** 일반 배선 이후 변경된 후보에서는 동일 감사와 native DRC를 다시 수행한다.

Y1의 두 GND pad는 실제 graph에서 각각1.200001mm와1.000000mm, C107 GND는1.019170mm의0.15mm 폭 배선을 통해 GND plane에 접촉하는 via로 연결된다. 짧은 신호 ground lead의 DC 연결을 ESD 방전 전류 처리 능력으로 바꾸어 해석하지 않는다. D4에는 가능한 직접적이고 낮은 인덕턴스의 경로를 우선하며, 실제 clamp/ringing은 조립 후 측정한다.

J3의 네 SH shell pad는 모두 GND이고 실제 drill을 뺀 ring 구리가 두 GND plane의 fill과 접촉한다. 각 plane의 접촉면적은 앞쪽 두 pad 약0.863339mm², 뒤쪽 두 pad 약1.070093mm²다. 별도 chassis net 또는 실제 X61 chassis 접촉이 모델링되어 있다는 의미는 아니다. Shell 접촉과 D4의 국부 귀환은 각각 확인해야 한다.

## 높이·열·실제 사용 환경

이 snapshot의 `HeightMax_mm`는 **U42=0.6, C132/C133=0.95, C147=0.87, C152=0.55**를 확인했다. 조사한 다른 주요 IC·인덕터의 해당 필드는 비어 있으므로 0mm 또는 정격 확인 완료로 취급하지 않는다. [모델 출처·최대 높이](card-model-sources.md), [카드 MLCC 선정](card-capacitor-selection.md), [공급 부품 선정](card-source-selection.md), [USB 부품·클럭 선정](usb-c-hardware-design.md)과 함께 확인한다. 3D 명목 본체 높이는 납땜·절연·커버 공차를 포함한 조립 높이 인증이 아니다.

실제 GND land에서 U11 EP49는38.44mm²이고 내부에 GND through-via5개, U32 EP9는1.44mm²에2개가 있다. U13 EP5는0.318071mm²에 내부 via가 없으며1.272213mm/0.15mm lead로 GND plane via에 연결된다. 다른 면의 커패시터 때문에 생긴 via라도 반대면 EP에 겹치면 같은 filled/capped 공정 검토에 포함해야 한다. 이 면적·개수로 접합온도나 열저항을 산출하지 않는다.

**U42 TMP302ADRLR의 독립 과열 억제 회로와 새 세 부품은 source와 이 PCB 후보에 반영됐다.** 명목 60°C trip / 10°C hysteresis / 50°C 해제이며 VIN_PROTECTED에서 동작하고 OUT을 INPUT_OK에 open-drain wired-AND로 연결하도록 설계했다. Trip 오차 최대 ±2°C, hysteresis typical, 35ms 기동 출력 조건 및 열 응답의 한계는 [열·환경 설계](thermal-environment-design.md)에 따른다. 일반 배선이 남아 있으므로 전체 차단 경로의 구리 연결과 실물 보호 동작을 검증한 것으로 표현하지 않는다.

냉각 후 자동 재기동하며 호스트에는 예고 없는 PCIe link 소실·재등장이 생길 수 있다. INPUT_OK만으로 과열과 저전압을 구분하지 못하고 USB bridge는 FPGA rail 차단 뒤에도 켜질 수 있다. 정확한 상용 FPGA의 권장 Tj 상한은 85°C, 프로젝트 검증 목표는 불확도를 포함한 75°C 이하다. 60°C 센서 trip만으로 FPGA 접합온도를 고정 온도 차로 보증하지 않는다.

C147=12nF 및 C152=130pF를 적용한 입력 확인·세 rail 확인·U8 reset 지연 소계는 계산 상한 86.309ms다. U8 CT 기생을 포함한 engineering 할당은 86.459ms지만 **CT_U8_RESET 자체는 위 표처럼 아직 미배선**이다. 실제 rail ramp·FPGA 구성·호스트 reset 관계를 포함한 cold boot 적합성은 미검증이다. [전원 기동 시간](power-startup-timing.md)의 Mini Card PERST# 관계를 유지하며 Linux rescan으로 대체하지 않는다.

외부 USB 시험과 X61 내부 시험은 공기 흐름, 덮개, 케이블 귀환 및 전원 노이즈 조건이 다르다. 다음은 향후 조립품 시험 조건이며 측정 완료 기록이 아니다.

- 외부 벤치: 정해진 USB 전원 허용 조건에서 무부하/부하 변화, 네 regulator의 Cout에서 짧은 ground-spring 측정, USB/PCIe 트래픽 동작 상태 및 케이블 조건 기록.
- X61 내부: 실제 WWAN 슬롯 전원·BIOS reset 파형, chassis/필름 간격, 닫힌 덮개·팬 및 CPU 부하를 고정한다. 열린 커버의 IR 관찰은 hotspot 탐색용이며 닫힌 상태의 가는 열전대 계측과 구분한다. 카드 인근 35/50°C의 부하 조건과 60/70°C의 차단·뜨거운 기동 억제 조건은 [열 시험 절차](thermal-environment-design.md)에 따른다. USB-C는 카드를 X61에서 분리한 외부 시험에 사용한다.
- 독립 PCIe 벤치: Pi5·선택 FFC·MINI/CEM 한쪽 DUT·외부 PSU·베이스 및 케이블 귀환 조건을 [벤치 환경 검토](bench-environment-review.md)와 [기구 설계](bench-mechanical-design.md)에 맞춰 기록한다. 벤치의 배선/DRC 결과를 카드 EMC 통과 결과로 전용하지 않는다. [벤치 커패시터 선정](bench-capacitor-selection.md)의 전압·열·수명 조건도 유지한다.
- FPGA·LDO·buck·인덕터·MLCC·USB bridge의 온도와 접합온도 추정 불확도를 각 제조사 정격과 비교한다. [카드 커패시터 선정](card-capacitor-selection.md)의 X5R 몸체 85°C 제한과 [선정 USB crystal](usb-c-hardware-design.md)의 −20…70°C 조건을 별도로 지킨다.
- 초기 범위는 실내 비결로다. 10–85%RH와 가장 차가운 PCB 지점의 이슬점 대비 5°C 여유는 프로젝트 시험 목표다. flux·오염·probe가 분압/CT의 누설·기생을 바꾸는 영향을 확인한다.
- ESD·전도/방사 EMI·USB eye·PCIe eye/jitter는 준비된 시험 장비/치구와 명시한 조건에서 평가한다. 부품 데이터시트 내성, ERC/DRC0, 모델 그림 또는 이 기하 JSON을 시험 통과 자료로 사용하지 않는다.

이 기하 검토만을 근거로 GND plane을 분할하거나 USB 차동선에 감쇠 부품을 추가하지 않는다. 남은 Kelvin·slot sense·U8 CT·CC 및 일반 배선 이후 연속 기준면과 전원·감시 경로를 재확인하고 실제 노이즈·열·내성 측정으로 필요한 수정 범위를 정한다.

## 재실행

```powershell
& 'C:/Program Files/KiCad/9.0/bin/python.exe' scripts/audit_card_environment.py `
  --candidate hardware/x61_accel/x61_accel.kicad_pcb `
  --output docs/emi-noise-layout-final.json
```

위 명령은 실제 완성 후보를 저장한 뒤 사용할 예다. 결과의 `candidate_sha256`을 native DRC·regulator 귀환 검사·부하 Kelvin/로컬 SENSE 검사·USB/PCIe graph 검사와 대조한다. 저장 fill이 오래되었으면 설계 파이프라인에서 재채운 후보를 사용한다. 감사는 직선 track centerline을 지원하고 arc를 조용히 직선으로 바꾸지 않고 명시적으로 중단한다. 이 문서 정리에서는 JSON·CAD·생성기·배선 스크립트를 수정하지 않았다.
