# E.1h S2 전원·감시 저항 선정

**2026-12-29 소량 조립 검토판.** 아트웍은 E.1h를 유지한다. S2는 기본 상용 FPGA와 선택 산업용 FPGA에 공통으로 적용한다. S1에서 0402 저항 4개, 0201 저항 4개, FB1과 C173을 변경했다. TH1 온도 회로와 지그는 변경하지 않았다. 아래 값은 계산이며 **제작과 X61 장착은 보류**한다.

[19품번 주문표](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/p2e-resistors.csv) · [수량별 원가](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/p2e-me-budget.md) · [계산 결과](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/p2e-resistance.json)

## 변경과 판정

같은 E.1h PCB의 S1 BOM과 S2 BOM을 섞지 않는다. 아래 10개 위치는 한 세트다. 주전원 경로와 GND를 변경하지 않았다. 28개 저항 중 13개가 0.1% 25 ppm/K, 6개가 0.1% 10 ppm/K, 4개가 0.01% 5 ppm/K, 5개가 1% 보정용이다.

| 위치 | S1 → S2 | 변경 목적 |
|---|---|---|
| FB1 | 120 → [60 Ω @ 100 MHz](https://www.digikey.com/en/products/detail/tdk/MPZ1608Y600BTD25/5040325) | 80 mA AUX의 직류 강하와 저장 에너지를 줄인다. FB2는 [120 Ω](https://www.digikey.com/en/products/detail/tdk/MPZ1608S121ATDH5/5040314)을 유지한다. |
| C173 | 10 nF ±5% → [8.2 nF ±2% 50 V C0G](https://www.digikey.com/en/products/detail/murata-electronics/GRM1555C1H822GE01D/16033819) | U46의 지연을 줄인다. R184 15 MΩ, C144 100 pF, C147 1 nF를 유지한다. |
| R180 | 390 → [309 kΩ](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07309KL/5280448) | R12와 병렬이다. 피크를 낮춰 확보한 여유 일부를 U20 복귀에 사용한다. |
| R106·R112 | 10 kΩ 0.01% 5 → [0.1% 10 ppm/K](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040210K0BYEP/8629086) | U20의 NT4·NT7 두 감시 채널 상단을 동일 품번으로 대체한다. |
| R181·R182 | 430 → [332 kΩ](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07332KL/5280465) | R107·R113 각각과 병렬로 감지 문턱을 높인다. |
| R6·R7·R138 | 20.5 kΩ / 10 kΩ / 523 kΩ → [20 kΩ](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040220K0BYEP/8629088) / 10 kΩ / [226 kΩ](https://www.digikey.com/en/products/detail/yageo/RC0201FR-07226KL/5281376) | R6·R7을 0.1% 10 ppm/K로 맞추고 R138은 1%로 둔다. R7은 R106·R112와 공용이다. |

기존 U20과 U43 및 각 켈빈 감지점은 유지했다. 0.01% 5 ppm/K는 R10·R11 [10 kΩ](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY10K0/5432232)과 R107·R113 [2 kΩ](https://www.digikey.com/en/products/detail/stackpole-electronics-inc/RNCF0402TKY2K00/7721876)에만 남는다. R104·R110은 2.4 kΩ 0.1% 10 ppm/K다. [Vishay 치수](https://www.vishay.com/docs/28758/tnpw_e3.pdf#page=15)에 따라 0402 저항은 STEP 공칭 0.35 mm, 최대 높이 0.40 mm를 적용한다. 비드는 동일 패드와 기존 최대 외형 모형을 사용한다.

## AUX의 부하 변동과 잡음

[부하·주파수·기동 계산](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/p2e-s2-checks.json)에서 FB1·FB2의 L, DCR, 각 벌크의 실효 용량과 ESR을 독립적으로 바꿨다. [TDK 제품 사양](https://product.tdk.com/en/system/files/dam/doc/product/emc/emc/beads/catalog/beads_automotive_power_mpz1608_en.pdf#page=2)에서 Y600과 S121의 상온 최대 DCR은 30·45 mΩ이다. [등가회로](https://product.tdk.com/system/files/dam/technicalsupport/tvcl/pdf/beads_automotive_power_mpz1608_ecm.pdf#page=1)의 대표 L은 각각 120·260 nH다. 100 MHz 표기 저항을 DC 저항으로 쓰지 않는다.

- 80·40 mA, 각 분기별 단일 부하 변화, 에지 100 ns, 전원 볼별 위치와 시차를 적용했다. FB1 80·180 nH와 13·39 mΩ, FB2 180·390 nH와 15·65 mΩ, C23·C24 각각 3·7 µF 및 ESR 4·25 mΩ, 동박 0.5·1배, 해상도 2종이다. 총 1,024개 조합이며 이 범위는 설계 가정이다.
- 상한은 2,625 − 2,595.278 − 리플 8 − 추가 오차 0.5 − 귀환 0.759 − 부하 제거 피크로 계산했다. U46은 피크에 0 mΩ, 복귀에 7 mΩ을 적용했다. U5 출력은 고정 전압원이다. 실제 제어 루프, 접지 인덕턴스, 반복 부하 공진과 온도별 특성은 실측한다.

| 조건 | S1 | S2 |
|---|---:|---:|
| AUX 3 µF, 동박 0.5배 부하 제거 피크 | 25.989 mV | 16.699 mV |
| AUX 상한 여유 | −1.331 mV | **+3.764 mV** |
| SerDes AUX 상한 여유 | +8.983 mV | +5.988 mV |
| AUX 저전압 검출 / 정상 복귀 | 1.000 / 0.654 mV | **1.806 / 1.767 mV** |
| 2.2 MHz 입력 전달, AUX F6 | −42.90 dB | −36.31 dB |
| 2.2 MHz 입력 전달, SerDes V11 | −46.86 dB | −46.86 dB |

2.2 MHz 대표 모델은 6 µF·70 nF, ESR 12·35 mΩ, ESL 1.5·0.8 nH, 비드 경로 3 nH다. AUX 감쇠가 6.59 dB 줄어든다. FB2도 60 Ω으로 바꾸면 V11이 −40.33 dB로 올라가므로 제외했다. 전력 인가·제거 시 C18, TP10, C23, C24와 FB1·FB2 출력을 동시에 관찰한다. 2.375~2.625 V 이내, 리플 피크 8 mV 이내, TP38 채터링과 재기동이 없는지 검사한다. 바이어스·온도에 따른 [실효 용량](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/data/a3-ntc-aux-bias.json)은 대표값만 있어 C23·C24 각각 4 µF 이상을 실측 목표로 유지한다.

## 전압과 차단점 산출

독립 오차를 상·하단에 반대 부호로 더했다. 저항별 오차 한계는 R × (초기 공차 + 65 K × TCR + 납땜 변화율) + 고정 Ω이다. 25°C 기준 최대 90°C까지의 부품 온도 변화 가정이다. FPGA 허용 접합온도는 별도로 관리한다. 공통 온도에서 오차가 상쇄된다는 가정은 쓰지 않았다.

- [Vishay TNPW e3 14쪽](https://www.vishay.com/docs/28758/tnpw_e3.pdf#page=14)은 납땜 시험 변화량 0.02% + 0.01 Ω을 적용했다. 25 ppm/K는 총 0.2825% + 0.01 Ω, 10 ppm/K는 0.185% + 0.01 Ω이다.
- R6·R7은 각각 20 kΩ, 10 kΩ이다. R7의 병렬 계산에는 0.05 Ω을 더해 보수적으로 잡았다.
- [Stackpole RNCF](https://stackpole-europe.com/specs/SEI-RNCF.pdf#page=3)의 0.01% 5 ppm/K는 0.0925% + 0.05 Ω을 배정했다. R10은 0.10%로 올려 계산했다. R114·R164에는 0.3125% + 0.05 Ω, 0201에는 2.8% + 0.05 Ω의 기존 설계 예산을 적용했다. R12·R107·R113 병렬 계산은 0.05 Ω을 일괄 사용해 보수적으로 잡았다. 장기 노화, 습도와 리워크 반복은 별도다.
- [TPS62825A](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=5)의 PWM 기준 594~606 mV와 FB ±50 nA를 적용한다. 식은 Vref × (1 + 상단/하단) ± 상단 × 입력 전류다. 상단과 하단은 각 부품의 오차 적용 후 직렬·병렬 합성한다. U3은 (8660 + 120)/10000, U4는 20000/(10000 ∥ 226000), U5는 10000/(3090 ∥ 309000)이다.
- 같은 식에 [TPS386000](https://www.ti.com/lit/ds/symlink/tps386000.pdf#page=7)은 396~404 mV, 복귀 최고 414 mV와 ±25 nA, [LTC2962](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc2962-2963-2964.pdf#page=3)는 497.5~502.5 mV 및 ±15 nA를 넣었다. RX 상단은 R108 + R164, AUX 하단은 2 kΩ ∥ 332 kΩ이다.

| PWM | 공칭 V | DC 최저~최고 V | 리플 피크 배정 |
|---|---:|---:|---:|
| CORE | 1.126800 | 1.112916~1.140732 | 4 mV |
| IO | 1.853097 | 1.827576~1.878777 | 8 mV |
| RAW AUX | 2.561165 | 2.527259~2.595278 | 8 mV |

| 감시점 | 하강 최저~최고 V | 복귀 최고 V | 저전압 검출 여유 mV | 정상 복귀 또는 부하 스텝 중 감시 여유 mV |
|---|---:|---:|---:|---:|
| CORE | 1.056480~1.073570 | 1.073570 | 6.610 | 3.802 |
| SERDES | 1.050219~1.066101 | 1.066101 | 1.185 | 3.510 |
| RX | 1.050502~1.067549 | 1.067549 | 1.456 | 3.882 |
| TX | 1.050219~1.066101 | 1.066101 | 0.672 | 2.599 |
| IO | 1.716759~1.769150 | 1.812912 | 2.336 | 2.033 |
| AUX | 2.381773~2.442456 | 2.502907 | 1.806 | 1.767 |
| SERDES AUX | 2.381773~2.442456 | 2.502907 | 3.711 | 3.054 |
| VIN | 2.689516~2.774840 | 2.843488 | 41.468, U5 입력 예산 | 83.878, 정상 부하 |

U5 입력은 NT8 검출 하한 2,689.516 mV에서 최대 DC 2,595.278 mV, 리플 8 mV, 120.71 mA × 150.22 mΩ, NT8~U5의 700 mA × 30.896 mΩ과 5.01 mV를 뺀 계산이다. 접점 3.003 V, 접점 3개 각각 50 mΩ의 정상 복귀 여유는 +83.878 mV, U5·U46 충전 완전 중첩은 +58.947 mV다. 상류 손실을 추가한 별도 low_extra 중첩 조건에서는 유지 여유가 −15.844 mV로 떨어진다.

[TPS62825A 식 5](https://www.ti.com/lit/ds/symlink/tps62825a.pdf#page=12)로 보상 커패시터도 다시 계산했다. 하단 합성 저항에 12 µs를 나누면 U4 1.253 nF, U5 3.922 nF다. 현재 C6 1.2 nF와 C15 3.9 nF의 공칭 시정수는 각각 11.49 µs와 11.93 µs다. 기존 부품을 유지하고 기동·부하 스텝의 링잉을 계측한다.

완만한 저전압 검출 여유는 하강 최저 문턱에서 FPGA 하한, 감지점과 최악 볼의 전위차 및 별도 배정치를 차감한 값이다. IO·AUX 복귀는 PWM 최저에서 복귀 최고, 리플과 동박·귀환·부품 강하를 뺀다. 1.1 V 그룹은 각 감시점의 최대 부하 스텝 강하를 사용했다. 추가 오차는 1.1 V에 1.5 mV, 나머지 출력에 0.5 mV다. 이는 가정값이며 계측 불확도가 해당 여유 이상이면 판정을 보류한다.

## 감시·피드백 회로의 추가 대체 검토

| S2에서 한 항목만 변경 | 계산 결과와 판단 |
|---|---|
| FB1만 S1 유지 | AUX 상한 −5.526 mV, 복귀 −0.318 mV |
| R181·R182만 430 kΩ 유지 | AUX 검출 −0.830 mV |
| R106·R112 25 ppm/K | 검출 −0.134 mV, 복귀 −0.265 mV |
| R107·R113 0.1% 25 ppm/K | 검출 −1.932 mV, 복귀 −2.188 mV |
| R11 0.1% 10 ppm/K | AUX 복귀 −0.016 mV |
| R10 0.1% 10 / 25 ppm/K | 5 µF 조건 CORE 상한 +0.096 / −0.427 mV. 10 ppm/K도 실측 불확도에 비해 여유가 작다. |
| R7 25 ppm/K | IO 복귀 +0.888 mV, 상한 +1.246 mV. 공용 10 ppm/K에서 +2.033 / +2.436 mV를 확보한다. |

U20의 하강 기준과 최대 히스테리시스가 복귀 문턱을 함께 제한한다. 두 채널을 묶으면 비드 이후의 단일 분기 이상을 놓칠 수 있어 별도 감시를 유지한다. 장기 드리프트와 측정 불확도를 확인하기 전에 남은 네 저항의 정밀도를 더 낮추지 않는다.

## 전원 기동과 검증

[U46 지연과 전류 비교](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/docs/manufacturing/a3-p2e-timers.md)에서 8.2 nF 조합은 D6.3 3.5 ms에 DONE 96.874 ms, 5 ms에 98.374 ms다. 지그 R7의 오차 포함 상한은 497.39 mA로 500 mA까지 2.61 mA만 남는다. C173은 50 V C0G ±2%를 지킨다. 실제 지연과 입력 돌입 전류, 양쪽 PERST#를 측정한다. 기동 파형과 2.2 MHz 노이즈가 확인되기 전에는 발주와 장착을 보류한다.

1. [E.1h 전원 동박 추출](https://github.com/ahnhy1324/x61-mini-pcie-fpga-accelerator/blob/a3-u2-low-profile/scripts/extract_p2e_precision.py)은 두 해상도에서 부하와 감지 위치를 구분한다. GND 14핀 공통 기준, U1 귀환 85볼 분배, 입력 2.75·3.45 V, 효율 70%, 기타 150 mW를 가정했다. IO 상한 여유는 2.436 mV다. 부하 제거와 결합 노이즈는 실측한다.
2. CORE 최대 310 mA, 21개 부하 위치, 소스 5·35·45 mΩ, 비드별 80·180 nH와 13·39 mΩ, 에지 0.5·10 µs, C25 17.61 µF를 적용했다. 국부 7.15 µF에서 감시·상한 여유 2.599·2.134 mV, 5 µF에서는 0.901·0.551 mV다. U3의 실제 제어 루프와 접지 과도 응답은 포함하지 않는다. TP8 및 FB3~5 후단에서 1.045~1.155 V를 확인한다.
3. KiCad 9에서 18장 ERC, 일반·확장 DRC, 미연결과 회로도 대조 위반은 0건이다. S1과 438개 넷의 핀 집합, 실장 300개 위치·회전·면, 15개 거버와 두 드릴의 가공 명령이 일치한다. ZIP의 `Checks/S2.json`과 `Checks/S2-load.json`은 계산 결과다.
4. S2의 5장분 저항 140개는 $61.77이다. 19품번 주문표는 전체 BOM의 부분집합이다. 중복 구매하지 않는다. 컷테이프 가격은 공개 자료이며 실제 재고와 납기는 구매 시 확인한다.

## 재현 절차

KiCad 9 Python과 저장소의 수치 계산 의존성을 사용한다. 저장소 루트에서 `scripts/p2e_resistance.py`로 E.1h의 저장된 동박 행렬에서 전압 여유를 구한다. `scripts/check_p2e_s2.py <slot-dc 경로>`로 두 비드와 U46 조합을 다시 계산한다. slot-dc는 `check_p2e_cycle.extract`가 같은 PCB로 생성한 디렉터리이며 fine.json과 coarse.json이 필요하다. `scripts/p2e_me_budget.py`가 현재 ZIP에 실린 BOM·CPL로 수량별 예산과 주문표를 만든다. `scripts/test_p2e_s2.py`는 두 FPGA 옵션과 ZIP 내 산출물을 대조한다.
