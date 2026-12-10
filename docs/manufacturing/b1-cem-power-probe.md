# B1.2 일반 PCIe 슬롯 전원 계측 카드 P1

P1은 B1.2의 일반 PCIe 소켓 JC1에 꽂아 실제 접점을 통해 12 V, 3.3 V, 3.3 Vaux를 부하 시험하는 2층 x1 형상 기판이다. 세 전원은 각각 분리되어 있고, GND는 공통이다. A1과 B17은 전용 배선으로 연결하고 GND 접점과 분리했다. PERST#와 WAKE#는 고입력 임피던스 계측기로 읽는다. REFCLK와 데이터 레인 등 14개 접점은 각각 NC로 처리했다. Linux 열거와 링크 시험에는 별도의 검증된 PCIe Endpoint를 사용한다. [CEM §3.2 Presence Detect](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=39) · [벡터 회로도](../../review/b1-cem-power-p1/P1-schematic.pdf) · [KiCad와 제조 검토 ZIP](../../review/b1-cem-power-p1/B1-CEM-P1-ENGINEERING.zip)

B1.9에서 12 V 접점과 REFCLK를 PERST#와 함께 기록할 때는 [P2 계측 카드](b1-cem-power-probe-p2.md)를 사용한다.

## 접점과 부하

| 전원·신호 | P1 단자 | JC1 접점 | B1.2 계측 | 초기 시험의 실측 상한 |
| --- | --- | --- | --- | --- |
| 12 V | TP1 / TP2 GND | A2, A3, B1, B2, B3 | R10, TP14→TP15 | 0.50 A |
| 3.3 V | TP3 / TP4 GND | A9, A10, B8 | R9, TP12→TP13 | 1.00 A |
| 3.3 Vaux | TP5 / TP6 GND | B10 | R11, TP16→TP17 | 0.075 A |
| PERST# | TP7 하면 | A11 | TP5 | 고입력 임피던스 |
| WAKE# | TP8 상면 | B11 | TP6의 Pi 쪽 파형과 비교 | 고입력 임피던스 |
| GND | TP9 상면 | A4, A12, A15, A18, B4, B7, B13, B16, B18 | TP18 | 세 부하의 합 |
| Presence | P1 내부의 A1–B17 전용 배선 | A1, B17 | TP7 | 분리 시 풀업 / 삽입 시 LOW |

P1은 세 상한을 명목 전압에서 동시에 적용할 때 부하 합계 9.5475 W, 공통 귀환 1.575 A의 정지 시험 프로파일이다. B1 자체 소비분을 포함한 실제 션트 전류가 표의 상한을 넘지 않도록 부하를 조정한다. 10 W 슬롯의 레일별 공급 조건은 CEM 표 3에 있다. 예를 들어 CEM 표의 3.3 V 한계는 3.0 A이고 B1.2의 시험 상한은 1.00 A다. [CEM Rev. 4 v0.9 표 3](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=41)

## 계측 순서

1. JP2의 1번에 공통 귀환, 2번에 3.3 V, 3번에 12 V, 4번에 AUX를 연결한다. 공급원은 레일별 전류 제한을 사용한다. B1.2 션트는 10 mΩ이며, 차동 전압차 10 mV가 1 A에 해당한다. 3.3 V 및 AUX의 입력은 3.35 V ±1%로 조정하고 JP2에서 읽는다. 12 V는 JP2에서 명목 12 V로 조정한다. 전자부하는 전류 싱크 모드로 사용하고, 연결선은 삽입부에 힘이 걸리지 않도록 지그에 고정한다. [B1.2 전원 배선과 제한 조건](../bench-routing.md)
2. Pi와 세 공급원을 모두 끈 상태로 P1을 삽입한다. 처음에는 Pi와 FFC를 분리하고 부하를 0으로 둔다. 소켓에 안착했는지, 전선이 카드나 커넥터를 당기는지, 반대 면 TP7에 접근할 수 있는지 확인한다. 전원을 다시 켜고 각 전원의 역극성, 이웃 전원으로의 역급전, 0 A에서의 전압을 확인한다. Presence는 JP2의 주 3.3 V가 R6에 공급된 상태에서 P1을 뺀 콜드 상태와 장착한 콜드 상태를 따로 비교한다.
3. 레일마다 목표 상한의 25%, 50%, 75%까지 올려 JP2와 P1의 같은 레일을 각자의 로컬 GND 기준 차동으로 읽는다. 션트 차동 전압, 정상상태 P1 전압, 부하를 바꿀 때의 최저·최고 전압, 접점·터미널·션트 주변 온도를 기록한다. 개별 시험이 통과하면 세 레일을 함께 올려 100% 상한까지 확인한다. 전압이 벗어나거나 전류 제한이 동작하면 하위 단계에서 원인을 찾는다.
4. 절대 전압은 P1에서 주전원 3.003–3.597 V, 12 V 11.04–12.96 V, AUX 3.003–3.597 V를 초기 비교 경계로 사용한다. JP2→P1 전체 손실에는 소켓, P1, 공통 GND가 포함된다. 표의 CEM 범위 내에 있는 동안에도 온도 상승과 전압 강하를 단계별로 기록해 접촉 불량을 구별한다. 채널 접지를 션트 양단에 각각 걸지 않는다. 접지형 계측기 사용 시 공통 GND 한 곳으로 기준을 잡고 션트에는 절연 차동 입력을 쓴다. [CEM Rev. 4 v0.9 표 3](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=41)
5. 전원을 전부 끈 뒤, 호스트 측 시험에는 JH2에만 FFC를 연결한다. 전원 유효, Pi RST_B·PWR_EN, JC1 PERST# 및 P1 측 PERST#를 같은 시간축에서 읽는다. AUX가 켜진 상태에서 TP8의 WAKE# 풀업과 B1 TP6을 관찰한다. P1에는 WAKE#를 능동으로 구동하는 회로가 없으며, 링크가 필요한 REFCLK/복귀 시험은 검증된 Endpoint로 수행한다. [B1.2 브링업](../a3-b1-bring-up.md)

B1.2 PCB의 기존 전압 강하 모델은 3.3 V 93.39 mV, 12 V 29.22 mV, AUX 12.71 mV였다. P1 양의 경로 상한은 같은 순서로 28.91 mV, 18.37 mV, 3.05 mV다. P1의 실제 동박 트랙과 비아를 레일별로 모두 직렬 합산했다. 60 °C, 최소 외층 구리 30 µm, 폭 5% 감소, 비아 벽 20 µm를 가정한다. 접점·공통 GND 포어·리드는 현장 전압차에 포함해 측정한다. [B1.2 PCB 계산 조건](../bench-routing.md) · [P1 계산과 CAM 대조](../../review/b1-cem-power-p1/validation.json)

## B1.8 및 B1.9 리셋 시간 측정

B1.8에서 전압을 급히 내리거나 PSU를 개방할 때, 해당 레일의 P1 전원·GND 쌍과 P1 하면 TP7(PERST#)을 동시 기록한다. 리셋 판정에는 B1 자체의 TP5와 P1의 TP7 가운데 DUT 쪽에 해당하는 P1 TP7을 사용한다. 12 V 11.04 V 및 3.3 V·AUX 3.003 V 교차 시점, 소켓 PERST# LOW, 실제 레일 하강률을 저장한다. [B1.8 계측 순서와 CSV 분석](b1-cem-low-overdrive.md#전원-차단-파형과-판정) · [B1.9 JG1 선행 경보 시험](b1-source-power-good.md#입력-계산과-실측)

## 기구와 제작

기판 외곽은 29.70 × 34.05 mm다. 삽입 끝에서 양쪽 어깨까지 8.65 mm이며, 1.90 mm 폭의 키와 0.50 mm × 45° 평면 모서리를 포함한다. 접점간 피치는 1.00 mm, 폭은 0.70 mm다. 일반 접점의 길이는 3.91 mm이며 끝에서 1.69 mm 물린다. A1과 B17은 3.20 mm, 끝에서 2.40 mm 물린다. KiCad 기본 풋프린트의 일반 접점 4.30 mm를 CEM Rev. 4 치수로 변경해 프로젝트 로컬 라이브러리에 포함했다. 도금과 양면 20° 삽입 베벨은 가공 사양을 따르며, STEP에는 FR-4 본체와 홀을 담았다. 초도품에서는 JC1 키·후면 샤시 간섭, 삽입 깊이, 접점 흔적 및 마감 상태를 확인한다. [CEM Figure 37](https://whycan.com/files/members/1761/PCIe_CEM_SPEC_R4_V9_12072018_NCB.pdf#page=94) · [Samtec JC1](https://www.samtec.com/products/pcie-164-02-f-d-th) · [가공 사양](b1-cem-power-probe-fab.txt)

P1에는 실장 부품이 없으므로 조립 BOM과 CPL은 헤더만 있다. 외부 부하 연결에는 Ø1.20 mm 도금 홀 6개를 사용한다. 0.90 mm와 0.85 mm를 각각 12 V와 3.3 V 주 배선에 유지했다. 한 접점의 12 V 짧은 탈출부는 0.25 mm이며 곧 0.60 mm로 이어진다. AUX는 0.45 mm다. 전원·제어 동박은 0°/45°/90° 방향으로 구성하고 하면 GND는 포어로 채웠다. 제조 가공 승인과 실물 부하 측정은 남아 있다. [상면 Gerber 재읽기](../../review/b1-cem-power-p1/P1-top-gerber.png) · [하면 Gerber 재읽기](../../review/b1-cem-power-p1/P1-bottom-gerber.png)

PCBWay 공개 공정에 20° 베벨과 금도금이 있으며, 분리 베벨 최소 간격은 5 mm다. P1 키는 1.90 mm이므로 핑거 끝을 한 번에 베벨한 뒤 키를 CNC 가공하는 순서와 버 제거·도금 손상 검사 조건을 견적 도면에서 확인해야 한다. JLCPCB 공개 골드핑거 공정 각도는 30°와 45°다. P1 치수를 적용한 가공 승인과 가격은 아직 없다. [PCBWay Advanced 공정표](https://www.pcbway.com/advanced-pcb-capabilities.html) · [JLCPCB 골드핑거 공정](https://jlcpcb.com/help/article/jlcpcb-gold-fingers)
